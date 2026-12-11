"""D355: import ed export JSON del catalogo (app/catalogo_json.py, routers/catalogo_json.py). Regola:
docs/migrazione/REGOLE/import_export.md.

- L'export del seed, importato su un DB che non ha quel catalogo, ridà lo stesso export (salvo gli id).
- La prova a secco dice che cosa crea, che cosa cambia e che cosa non trova, e non scrive nulla.
- Una voce indicata che non c'è nasce abbozzo (D6); un alias vale come il nome.
- Un errore resta nella sua voce; con un errore l'applicazione non scrive nulla.
- Solo il Master."""
import copy
import json

from sqlalchemy import create_engine, event, func, pool, select
from sqlalchemy.orm import Session

from app import catalogo_json as CJ
from app.db import Base
from app.models import Concessione, Voce

from conftest import login


def _esporta(client, h) -> dict:
    r = client.get("/api/catalogo/export", headers=h)
    assert r.status_code == 200, r.text
    assert "attachment" in r.headers.get("content-disposition", "")
    return r.json()


def _importa(client, h, dati, *, applica=False, modo=None, atteso=200) -> dict:
    form = {"applica": "true" if applica else "false", **({"modo": modo} if modo else {})}
    r = client.post("/api/catalogo/import", files={"file": ("catalogo.json", json.dumps(dati), "application/json")},
                    data=form, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def _voce(exp: dict, tipo: str, nome: str) -> dict:
    return next(v for v in exp["voci"] if v["tipo"] == tipo and v["nome"] == nome)


def _rif(tipo: str, nome: str, **extra) -> dict:
    return {"tipo": tipo, "nome": nome, **extra}


def _file(*voci, **altro) -> dict:
    return {"formato": CJ.FORMATO, "versione": CJ.VERSIONE, "voci": list(voci), **altro}


def _sessione(url: str) -> tuple:
    eng = create_engine(url, poolclass=pool.NullPool)

    @event.listens_for(eng, "connect")
    def _fk(c, _r):
        c.execute("PRAGMA foreign_keys=ON")
    return eng, Session(eng, autoflush=False, expire_on_commit=False)


def test_ogni_tabella_e_catalogo_oppure_no():
    """Una tabella nuova obbliga a scegliere se è catalogo: nessuna resta fuori dai due elenchi."""
    tutte = set(Base.metadata.tables)
    assert CJ.CATALOGO.isdisjoint(CJ.FUORI)
    assert tutte == CJ.CATALOGO | CJ.FUORI, sorted(tutte ^ (CJ.CATALOGO | CJ.FUORI))


def test_andata_e_ritorno_su_un_db_senza_quel_catalogo(client, master, tmp_path):
    exp = _esporta(client, master)
    assert exp["formato"] == CJ.FORMATO and exp["versione"] == CJ.VERSIONE
    tipi = {v["tipo"] for v in exp["voci"]}
    assert {"statistica", "risorsa", "sfera", "dio", "dominio", "status", "titolo", "classe", "razza", "oggetto",
            "categoria_oggetto", "abilita", "tipo_organizzazione", "tipo_possedimento"} <= tipi
    assert "regno" not in tipi  # le organizzazioni sono istanze
    assert exp["regole"]
    # riferimenti per nome: la formula del massimo di MP indica le statistiche per tipo e nome
    mp = _voce(exp, "risorsa", "Mana")["dati"]["formula_max_id"]
    assert all(t["statistica_id"] is None or set(t["statistica_id"]) >= {"tipo", "nome"} for t in mp["termini"])

    from migrations.runner import prepara
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    prepara(url, copia=False)  # solo lo schema (D539): niente seed
    eng, db = _sessione(url)
    try:
        prima = db.scalar(select(func.count()).select_from(Voce))
        r = CJ.importa(db, copy.deepcopy(exp), applica=True)
        assert r["applicato"] and not r["errori"], r["errori"][:5]
        assert r["contatori"]["crea"] > 0 and r["contatori"]["abbozzi"] == 0
        assert db.scalar(select(func.count()).select_from(Voce)) > prima
        dopo = CJ.esporta(db)
        assert CJ.uguali(exp, dopo)
        # rifatto, non cambia nulla
        r2 = CJ.importa(db, copy.deepcopy(exp), applica=False)
        assert r2["contatori"]["invariata"] == len(exp["voci"]) and not r2["errori"]
    finally:
        db.close()
        eng.dispose()


def test_prova_a_secco_dice_cosa_fa_e_non_scrive(client, master):
    exp = _esporta(client, master)
    f = copy.deepcopy(exp)
    _voce(f, "status", "Veleno")["descrizione"] = "Il sangue brucia."
    f["voci"].append({"tipo": "talento", "nome": "Sangue freddo", "descrizione": "Non trema.", "alias": ["Calma"]})
    r = _importa(client, master, f)
    assert r["applicato"] is False
    c = r["contatori"]
    assert (c["crea"], c["aggiorna"], c["errori"]) == (1, 1, 0)
    assert c["invariata"] == len(exp["voci"]) - 1
    veleno = next(v for v in r["voci"] if v["nome"] == "Veleno")
    assert veleno["esito"] == "aggiorna" and veleno["cambia"] == ["descrizione"]
    assert CJ.uguali(_esporta(client, master), exp)  # nulla è stato scritto
    r = _importa(client, master, f, applica=True)
    assert r["applicato"] is True
    dopo = _esporta(client, master)
    assert _voce(dopo, "status", "Veleno")["descrizione"] == "Il sangue brucia."
    assert _voce(dopo, "talento", "Sangue freddo")["alias"] == ["Calma"]
    assert _voce(dopo, "talento", "Sangue freddo")["stato"] == "definita"


def test_le_voci_che_mancano_nascono_abbozzi(client, master):
    f = _file({
        "tipo": "classe", "nome": "Lama del vespro",
        "dati": {"parent_id": _rif("classe", "Ombra errante")},
        "righe": {"concessione": [{"oggetto_id": _rif("abilita", "Passo d'ombra", sottotipo="attiva"),
                                    "vincolata": True}]},
    }, {
        "tipo": "status", "nome": "Veleno del vespro", "dati": {"parent_id": _rif("status", "Veleno")},
    })
    r = _importa(client, master, f)
    assert {(a["tipo"], a["nome"]) for a in r["abbozzi"]} == {("classe", "Ombra errante"), ("abilita", "Passo d'ombra")}
    assert all(a["da"] == "classe «Lama del vespro»" for a in r["abbozzi"])
    assert r["contatori"]["crea"] == 2 and not r["errori"]
    r = _importa(client, master, f, applica=True)
    assert r["applicato"]
    exp = _esporta(client, master)
    assert _voce(exp, "classe", "Ombra errante")["stato"] == "abbozzo"
    passo = _voce(exp, "abilita", "Passo d'ombra")
    assert passo["stato"] == "abbozzo" and passo["sottotipo"] == "attiva"
    lama = _voce(exp, "classe", "Lama del vespro")
    assert lama["dati"]["parent_id"]["nome"] == "Ombra errante"
    assert lama["righe"]["concessione"][0]["oggetto_id"]["nome"] == "Passo d'ombra"
    # «Veleno» c'era già: il derivato punta a lui, nessun abbozzo
    assert _voce(exp, "status", "Veleno del vespro")["dati"]["parent_id"]["id"] == _voce(exp, "status", "Veleno")["id"]


def test_un_alias_vale_come_il_nome(client, master):
    r = client.post("/api/abilita", json={"tipo": "passiva", "nome": "Occhio di falco", "alias": ["Vista acuta"]}, headers=master)
    assert r.status_code == 201, r.text
    f = _file({"tipo": "classe", "nome": "Arciere del nord",
               "righe": {"concessione": [{"oggetto_id": _rif("abilita", "vista ACUTA", sottotipo="passiva")}]}})
    r = _importa(client, master, f, applica=True)
    assert r["applicato"] and not r["abbozzi"]
    arciere = _voce(_esporta(client, master), "classe", "Arciere del nord")
    assert arciere["righe"]["concessione"][0]["oggetto_id"]["nome"] == "Occhio di falco"


def test_un_errore_resta_nella_sua_voce_e_blocca_l_applicazione(client, master):
    prima = _esporta(client, master)
    f = _file(
        {"tipo": "talento", "nome": "Buono"},
        {"tipo": "talento", "nome": "Rarità sbagliata", "dati": {"rarita_id": "nessuna_rarita"}},  # D464: per chiave
        {"tipo": "titolo", "nome": "Colonna inventata", "dati": {"potere": 1}},
        {"tipo": "status", "nome": "Flag inventato", "righe": {"voce_flag": [{"flag": "vola"}]}},
        {"tipo": "regno", "nome": "Un regno"},
        {"tipo": "talento", "nome": "Buono"},
        {"tipo": "classe", "nome": "Figlio", "dati": {"parent_id": _rif("talento", "Buono")}},
    )
    r = _importa(client, master, f, applica=True)
    assert r["applicato"] is False
    esiti = [(v["nome"], v["esito"]) for v in r["voci"]]
    assert esiti == [("Buono", "crea"), ("Rarità sbagliata", "errore"), ("Colonna inventata", "errore"),
                     ("Flag inventato", "errore"), ("Un regno", "errore"), ("Buono", "errore"), ("Figlio", "errore")]
    errori = {v["nome"] + str(i): v["errori"] for i, v in enumerate(r["voci"])}
    assert "non è una rarità" in errori["Rarità sbagliata1"][0]
    assert "colonna sconosciuta" in errori["Colonna inventata2"][0]
    assert "Flag sconosciuto" in errori["Flag inventato3"][0]
    assert "non sono catalogo" in errori["Un regno4"][0]
    assert "due volte" in errori["Buono5"][0]
    assert "serve una voce di tipo classe" in errori["Figlio6"][0]
    assert r["contatori"]["errori"] == 6
    assert CJ.uguali(_esporta(client, master), prima)  # nulla scritto


def test_l_import_controlla_come_gli_editor(client, master):
    """I controlli degli editor che non sono vincoli del database fermano anche l'import."""
    casi = [
        ("non può derivare da se stessa", [
            {"tipo": "status", "nome": "Gelo A", "dati": {"parent_id": _rif("status", "Gelo B")}},
            {"tipo": "status", "nome": "Gelo B", "dati": {"parent_id": _rif("status", "Gelo A")}}]),
        ("Non può essere vincolata", [
            {"tipo": "titolo", "nome": "Portatore d'acqua", "righe": {"concessione": [
                {"oggetto_id": _rif("oggetto", "Carne"), "vincolata": True}]}}]),
        ("chiede", [
            {"tipo": "abilita", "sottotipo": "passiva", "nome": "Pelle dura",
             "righe": {"voce_flag": [{"flag": "resistenza"}]}}]),
        ("Solo un'abilità passiva", [
            {"tipo": "abilita", "sottotipo": "attiva", "nome": "Grido",
             "righe": {"voce_flag": [{"flag": "resistenza"}]}}]),
    ]
    for atteso, voci in casi:
        r = _importa(client, master, _file(*voci))
        assert any(atteso in e for e in r["errori"]), (atteso, r["errori"], r["voci"])


def test_modo_salta_lascia_le_voci_che_ci_sono(client, master):
    exp = _esporta(client, master)
    f = copy.deepcopy(exp)
    _voce(f, "status", "Veleno")["descrizione"] = "Cambiata"
    r = _importa(client, master, f, modo="salta", applica=True)
    assert r["applicato"] and r["contatori"]["salta"] == len(exp["voci"])
    assert _voce(_esporta(client, master), "status", "Veleno")["descrizione"] == _voce(exp, "status", "Veleno")["descrizione"]


def test_reimportare_lascia_le_righe_con_il_loro_id(client, master):
    """Le concessioni che i personaggi hanno ricevuto puntano alla riga: reimportare lo stesso file non la cambia."""
    from app.db import SessionLocal
    with SessionLocal() as db:
        prima = sorted(db.scalars(select(Concessione.id)))
    exp = _esporta(client, master)
    r = _importa(client, master, exp, applica=True)
    assert r["applicato"] and r["contatori"]["invariata"] == len(exp["voci"])
    with SessionLocal() as db:
        assert sorted(db.scalars(select(Concessione.id))) == prima


def test_l_import_non_tocca_cio_che_i_personaggi_hanno_ricevuto(client, master):
    """Il Guerriero del seed ha già consegnato il suo equipaggiamento: toglierne una concessione dal file è un errore
    della voce (lo fa il suo editor, che riallinea chi lo possiede), e nulla si scrive."""
    exp = _esporta(client, master)
    f = copy.deepcopy(exp)
    guerriero = _voce(f, "classe", "Guerriero")
    assert guerriero["righe"]["concessione"]
    guerriero["righe"]["concessione"] = guerriero["righe"]["concessione"][1:]
    r = _importa(client, master, f, applica=True)
    assert r["applicato"] is False
    riga = next(v for v in r["voci"] if v["nome"] == "Guerriero")
    assert riga["esito"] == "errore" and "già stata data" in riga["errori"][0]
    assert CJ.uguali(_esporta(client, master), exp)


def test_file_non_valido(client, master):
    assert "formato" in _importa(client, master, {"voci": []}, atteso=422)["detail"]
    assert "Versione" in _importa(client, master, {**_file(), "versione": 99}, atteso=422)["detail"]
    r = client.post("/api/catalogo/import", files={"file": ("x.json", "non json", "application/json")}, headers=master)
    assert r.status_code == 422 and "JSON" in r.json()["detail"]


def test_solo_il_master(client):
    h = login(client, "giocatore1")
    assert client.get("/api/catalogo/export", headers=h).status_code == 403
    r = client.post("/api/catalogo/import", files={"file": ("c.json", json.dumps(_file()), "application/json")},
                    headers=h)
    assert r.status_code == 403
