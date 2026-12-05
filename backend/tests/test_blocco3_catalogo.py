"""Le risposte del 5 dicembre, blocco 3 — il catalogo (D464–D467; revisione 0107).

- D464: la rarità si indica per id (le nove colonne `rarita` diventano `rarita_id`); alla soglia dell'API valgono anche
  la chiave e il nome, il file del catalogo scrive la chiave.
- D465: costo e ricarica di un incantesimo non scritti vengono dalla regola, da ogni via (l'editor, la modifica, la
  creazione diretta della Forgia e delle richieste, l'import JSON); «gratis» è uno 0 scritto.
- D466: predefiniti che il Master corregge: la rarità tipica del livello per una specie senza rarità, i numeri della
  rarità precedente per una rarità nuova, «neutro» per uno status senza polarità.
- D467: il seed di un DB nuovo legge il catalogo da `app/seme/catalogo.json`, con gli id del file.
"""
import copy
import re
import sqlite3
from collections import Counter

from alembic import command
from sqlalchemy import MetaData, Table, create_engine, inspect, pool, select
from sqlalchemy.orm import Session

from app import abilita as AB
from app import catalogo_json, config, creature, dei, quadro, riferimenti, rules, seed, sfere, status
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Creatura, Dio, Rarita, Status, Titolo
from migrations.runner import _config, prepara, verifica

V = "/api/catalogo/voci"
ANNOTAZIONE = "L'autore (05/12)"
SENZA_COSTO = M(EFF("danno", F("fissa", tipo="Vis", min=7)), tiro_colpire=False, mp=0)  # niente costo, niente ricarica


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _crea(client, h, atteso=201, **corpo) -> dict:
    return _ok(client.post(V, json=corpo, headers=h), atteso)


def _rarita(db, chiave: str) -> Rarita:
    return db.scalar(select(Rarita).where(Rarita.chiave == chiave))


# ================================================================ D464: la rarità per id

def test_la_rarita_si_indica_per_id_chiave_o_nome(client, master):
    with SessionLocal() as db:
        epico = _rarita(db, "epico")
        for v in (epico.id, "epico", "Epico", " EPICO "):
            assert riferimenti.rarita(db, v) == epico.id, v
        assert riferimenti.rarita(db, None) is None and riferimenti.rarita(db, "") is None
        try:
            riferimenti.rarita(db, "Epicissimo")
            raise AssertionError("una rarità che non c'è va rifiutata")
        except riferimenti.RiferimentoNonValido as ex:
            assert f"id {epico.id}" in str(ex)
        eid = epico.id
    # alla soglia: il nome, oppure l'id; la risposta dice la chiave e l'id
    per_nome = _crea(client, master, tipo="titolo", nome="Spaccapietre", rarita="Epico")["voce"]
    per_id = _crea(client, master, tipo="titolo", nome="Rompiscudi", rarita=eid)["voce"]
    for v in (per_nome, per_id):
        assert (v["rarita"], v["rarita_id"]) == ("epico", eid)
    assert "Epicissimo" in _crea(client, master, 422, tipo="titolo", nome="X", rarita="Epicissimo")["detail"]
    with SessionLocal() as db:
        t = db.get(Titolo, per_nome["id"])
        assert (t.rarita_id, t.rarita) == (eid, "epico")
        cols = {c["name"] for c in inspect(db.connection()).get_columns("titolo")}
        assert "rarita_id" in cols and "rarita" not in cols


def test_il_file_del_catalogo_scrive_la_chiave_e_la_legge(client, master):
    with SessionLocal() as db:
        esportato = catalogo_json.esporta(db)
    cinghiale = next(v for v in esportato["voci"] if v["nome"] == "Cinghiale")
    assert cinghiale["dati"]["rarita_id"] == "comune"
    # un file scritto prima della 0107 (la colonna «rarita») o con il nome della rarità si legge uguale
    nuova = copy.deepcopy(cinghiale)
    nuova.pop("id")
    nuova["nome"] = "Cinghiale nero"
    nuova["dati"].pop("rarita_id")
    nuova["dati"]["rarita"] = "Raro"
    nuova.pop("righe")
    with SessionLocal() as db:
        rap = catalogo_json.importa(db, {"formato": esportato["formato"], "versione": esportato["versione"],
                                         "voci": [nuova]}, applica=True)
        assert rap["contatori"]["errori"] == 0, rap["errori"]
        c = db.scalar(select(Creatura).where(Creatura.voce.has(nome="Cinghiale nero")))
        assert c.rarita_id == _rarita(db, "raro").id


# ================================================================ D466: i predefiniti

def test_una_specie_senza_rarita_ha_quella_tipica_del_suo_livello(client, master):
    v = _crea(client, master, tipo="creatura", nome="Lupo grigio", livello_base=40)["voce"]
    tipica = rules.rarity_for_level(40)
    assert v["rarita"] is None and v["scala"]["rarita"] == tipica
    with SessionLocal() as db:
        c = creature.specie(db, v["id"])
        assert creature.rarita_della_specie(c) == tipica
        assert creature.rarita_della_specie(c, 400) == rules.rarity_for_level(400)
    # scritta dal Master, vale la sua
    v = _crea(client, master, tipo="creatura", nome="Lupo d'argento", livello_base=40, rarita="Leggendario")["voce"]
    assert v["scala"]["rarita"] == "leggendario"


def test_una_rarita_nuova_copia_i_numeri_della_precedente(client, master):
    with SessionLocal() as db:
        ultima = db.scalars(select(Rarita).order_by(Rarita.ordine.desc())).first()
        numeri = (ultima.arma_base_min, ultima.arma_base_max, ultima.molt_creatura, ultima.valore_oggetto)
        chiave = ultima.chiave
    v = _crea(client, master, tipo="rarita", nome="Oltre", molt_creatura=7)["voce"]
    assert v["copiata_da"] == chiave and v["molt_creatura"] == 7
    assert (v["arma_base_min"], v["arma_base_max"], v["valore_oggetto"]) == (numeri[0], numeri[1], numeri[3])
    assert {"arma_base_min", "arma_base_max", "valore_oggetto"} <= set(v["dalla_regola"])
    assert "molt_creatura" not in v["dalla_regola"]


def test_uno_status_senza_polarita_e_neutro(client, master):
    tipi = {t["tipo"]: t for t in _ok(client.get(f"{V}/tipi", headers=master))["tipi"]}
    assert tipi["status"]["obbligatori"] == ["nome"]
    calma = _crea(client, master, tipo="status", nome="Calma")["voce"]
    assert calma["polarita"] == "neutro"
    with SessionLocal() as db:
        figlio = status.crea(db, "Calma profonda", parent_id=calma["id"])
        veleno = status.crea(db, "Veleno lento", parent_id=status.id_di(db, "Veleno"))
        assert (figlio.polarita, veleno.polarita) == ("neutro", "cattivo")  # il genitore la dà, se c'è
        db.commit()
    # il catalogo lo dice
    assert {s["nome"]: s["polarita"] for s in _ok(client.get("/api/status", headers=master))["status"]}["Calma"] \
        == "neutro"


def test_un_dio_senza_dominio_non_ne_ha_finche_non_si_scrive(client, master):
    """D466 (rivede D158): il dio nasce dal solo nome, senza dominio; nessun nome si inventa."""
    tipi = {t["tipo"]: t for t in _ok(client.get(f"{V}/tipi", headers=master))["tipi"]}
    assert tipi["dio"]["obbligatori"] == ["nome"]
    g = _crea(client, master, tipo="dio", nome="Il Muto")["voce"]
    assert (g["dominio_id"], g["dominio"]) == (None, "")


# ================================================================ D465: dalla regola, da ogni via

def _sfera_vis(client, master) -> int:
    return next(s["id"] for s in _ok(client.get("/api/abilita", headers=master))["sfere"] if s["codice"] == "Vis")


def test_l_editor_prende_costo_e_ricarica_dalla_regola(client, master):
    vis = _sfera_vis(client, master)
    out = _ok(client.post("/api/abilita", json={"tipo": "incantesimo", "nome": "Lampo", "sfere": [vis],
                                                "livello_lancio": 4, "mech": SENZA_COSTO}, headers=master), 201)
    v = next(a for a in out["abilita"] if a["id"] == out["id"])
    assert v["costo_dalla_regola"] and v["ricarica_dalla_regola"]
    assert v["mech"]["costi"][0]["valore"] == rules.spell_cost(4) and v["mech"]["cooldown"]["valore"] == rules.spell_cd(4)
    # il Master riscrive la meccanica con «gratis»: 0 scritto, resta suo
    gratis = {**SENZA_COSTO, "costi": [{"risorsa": "MP", "valore": 0}], "cooldown": {"valore": 0, "unita": "turni"}}
    _ok(client.patch(f"/api/abilita/{out['id']}", json={"mech": gratis}, headers=master))
    with SessionLocal() as db:
        a = db.get(Abilita, out["id"])
        assert (a.costo_dalla_regola, a.ricarica_dalla_regola) == (False, False)
        assert a.mech["costi"][0]["valore"] == 0 and a.mech["cooldown"]["valore"] == 0
    # li toglie: tornano dalla regola
    _ok(client.patch(f"/api/abilita/{out['id']}", json={"mech": SENZA_COSTO}, headers=master))
    with SessionLocal() as db:
        a = db.get(Abilita, out["id"])
        assert a.costo_dalla_regola and a.ricarica_dalla_regola
        assert AB.mech_letta(db, a)["costi"][0]["valore"] == rules.spell_cost(4)


def test_la_creazione_diretta_forgia_e_richieste_prende_dalla_regola(client):
    """`abilita.crea` è la via della Forgia, delle richieste e delle varianti: lo stesso meccanismo."""
    with SessionLocal() as db:
        vis = sfere.per_codice(db, "Vis").voce_id
        a = AB.crea(db, "incantesimo", "Scintilla doppia", mech=SENZA_COSTO, sfere=[vis], livello_lancio=2)
        assert a.costo_dalla_regola and a.ricarica_dalla_regola
        assert a.mech["cooldown"] == {"valore": rules.spell_cd(2), "unita": "turni"}
        # senza livello di lancio non c'è regola: nulla si aggiunge
        b = AB.crea(db, "incantesimo", "Scintilla senza livello", mech=SENZA_COSTO, sfere=[vis])
        assert (b.costo_dalla_regola, b.ricarica_dalla_regola) == (False, False)
        assert not b.mech["costi"] and not b.mech["cooldown"]["valore"]
        # una skill non è un incantesimo: nulla cambia
        s = AB.crea(db, "skill", "Colpo secco", mech=M(EFF("danno", F("fissa", min=3)), tipo="skill", mp=0))
        assert not s.costo_dalla_regola and not (s.mech or {}).get("costi")
        db.rollback()


def test_l_import_json_prende_dalla_regola(client):
    with SessionLocal() as db:
        esportato = catalogo_json.esporta(db)
    dardo = next(v for v in esportato["voci"] if v["nome"] == "Dardo arcano")
    nuova = copy.deepcopy(dardo)
    nuova.pop("id")
    nuova["nome"] = "Dardo del file"
    nuova["alias"] = []
    for k in ("costi", "cooldown"):
        nuova["dati"]["mech"].pop(k, None)
    nuova["dati"].update(costo_dalla_regola=False, ricarica_dalla_regola=False)
    gratis = copy.deepcopy(dardo)
    gratis.pop("id")
    gratis["nome"] = "Dardo gratis del file"
    gratis["alias"] = []
    gratis["dati"]["mech"]["costi"][0]["valore"] = 0
    gratis["dati"]["mech"]["cooldown"] = {"valore": 0, "unita": "turni"}
    gratis["dati"].update(costo_dalla_regola=False, ricarica_dalla_regola=False)
    with SessionLocal() as db:
        rap = catalogo_json.importa(db, {"formato": esportato["formato"], "versione": esportato["versione"],
                                         "voci": [nuova, gratis]}, applica=True)
        assert rap["contatori"]["errori"] == 0, rap["errori"]
        a = db.scalar(select(Abilita).where(Abilita.voce.has(nome="Dardo del file")))
        livello = a.livello_lancio
        assert a.costo_dalla_regola and a.ricarica_dalla_regola
        assert AB.mech_letta(db, a)["cooldown"]["valore"] == rules.spell_cd(livello)
        g = db.scalar(select(Abilita).where(Abilita.voce.has(nome="Dardo gratis del file")))
        assert (g.costo_dalla_regola, g.ricarica_dalla_regola) == (False, False)
        assert g.mech["costi"][0]["valore"] == 0 and g.mech["cooldown"]["valore"] == 0


# ================================================================ D467: il seed dal file del seme

_ORA = re.compile(r"'\d{4}-\d\d-\d\dT[\d:.]+\+00:00'")


def _righe(file: str) -> dict[str, tuple[list[str], Counter]]:
    """Ogni tabella: le colonne e le righe (senza l'id surrogato e senza gli istanti)."""
    out = {}
    with sqlite3.connect(file) as c:
        for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"):
            info = list(c.execute(f"PRAGMA table_info('{t}')"))
            righe = c.execute(f"SELECT * FROM '{t}'").fetchall()
            if info and info[0][1] == "id" and info[0][5]:
                righe = [r[1:] for r in righe]
            out[t] = ([i[1] for i in info], Counter(_ORA.sub("''", repr(r)) for r in righe))
    return out


def test_il_seed_dal_file_e_quello_del_codice_danno_lo_stesso_db(client, tmp_path):
    """Il DB dei test è seminato dal file (D467). Seminato dai passi del codice, un DB nuovo ha lo stesso catalogo con
    gli stessi id, e gli stessi dati di esempio. Cambiano solo gli id dei regni (non sono catalogo: nascono dopo) e ciò
    che li indica, e le password (il sale)."""
    file = tmp_path / "dal_codice.db"
    prepara(f"sqlite:///{file.as_posix()}", copia=False)
    dal_codice = create_engine(f"sqlite:///{file.as_posix()}", poolclass=pool.NullPool)
    try:
        with Session(dal_codice) as db:
            seed.seed(db, dal_codice=True)
            esportato = catalogo_json.esporta(db)
    finally:
        dal_codice.dispose()
    with SessionLocal() as db:
        assert catalogo_json.uguali(esportato, catalogo_json.esporta(db))
    assert catalogo_json.uguali(esportato, quadro.file_del_seme())
    # gli id delle voci del catalogo sono quelli del file
    assert {(v["tipo"], v["nome"]): v["id"] for v in esportato["voci"]} == \
        {(v["tipo"], v["nome"]): v["id"] for v in quadro.file_del_seme()["voci"]}
    engine.dispose()
    a, b = _righe(str(file)), _righe(engine.url.database)
    diverse = {t for t in set(a) | set(b) if a.get(t) != b.get(t)}
    assert diverse <= {"users", "voce", "voce_alias", "regno", "regno_cambio", "regno_culto", "regno_mercato",
                       "regno_popolo", "regno_relazione", "seggio", "rango", "appartenenza", "possedimento",
                       "reputazione", "reputazione_evento", "characters"}, diverse
    for t in diverse:  # stesse righe, quante erano
        assert sum(a[t][1].values()) == sum(b[t][1].values()), t
    # nella tabella delle voci cambiano solo i regni
    voci_a = {r for r in a["voce"][1] if "'regno'" not in r}
    voci_b = {r for r in b["voce"][1] if "'regno'" not in r}
    assert voci_a == voci_b


# ================================================================ la revisione 0107

def test_revisione_0107_avanti_e_indietro(client, master):
    """Indietro: ogni id ridiventa la chiave nella colonna `rarita`, gli status neutri tornano «cattivo», un dio senza
    dominio ne riceve uno con il suo nome. Avanti di nuovo: gli stessi id."""
    with SessionLocal() as db:
        quiete = status.crea(db, "Quiete")
        muto = dei.crea(db, "muto", "Il Muto")
        db.commit()
        qid, mid = quiete.voce_id, muto.voce_id
        prima = {c.voce_id: c.rarita_id for c in db.scalars(select(Creatura))}
        chiavi = {r.id: r.chiave for r in db.scalars(select(Rarita))}
    assert any(prima.values())
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0106")
    with engine.begin() as conn:
        assert "rarita_id" not in {c["name"] for c in inspect(conn).get_columns("creatura")}
        cr = Table("creatura", MetaData(), autoload_with=conn)
        assert {r.voce_id: r.rarita for r in conn.execute(select(cr.c.voce_id, cr.c.rarita))} == \
            {k: chiavi.get(v) for k, v in prima.items()}
        st = Table("status", MetaData(), autoload_with=conn)
        assert conn.scalar(select(st.c.polarita).where(st.c.voce_id == qid)) == "cattivo"
        d = Table("dio", MetaData(), autoload_with=conn)
        assert conn.scalar(select(d.c.dominio_id).where(d.c.voce_id == mid)) is not None
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0106"
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert {c.voce_id: c.rarita_id for c in db.scalars(select(Creatura))} == prima
        assert db.get(Status, qid).polarita == "cattivo"  # il dato tornato indietro resta quello
        assert db.get(Dio, mid).dominio_rif.voce.nome == "Il Muto"
        assert dei.crea(db, "muto2", "Il Muto due").dominio_id is None
        assert status.crea(db, "Quiete nuova").polarita == "neutro"
        db.rollback()


# ================================================================ le decisioni

def test_le_decisioni_sono_scritte(client):
    testo = (config.BACKEND_DIR.parent / "docs" / "migrazione" / "DECISIONI.md").read_text(encoding="utf-8")
    for d in ("D464", "D465", "D466", "D467"):
        i = testo.index(f"## {d}")
        assert ANNOTAZIONE in testo[i:i + 3000], d
