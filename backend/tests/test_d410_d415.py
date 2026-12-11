"""D410–D415 (revisione 0101): le ottimizzazioni TRIZ approvate dall'autore il 04/12.

- D410: i numeri del gioco ancora nel codice sono regole (`regola`), lette nel quadro della richiesta.
- D412: le derivate sono voci del catalogo, con la formula come albero di dati (niente `eval`).
- D413: le rarità sono un catalogo; le colonne `rarita` sono foreign key verso `rarita.chiave`.
- D414: il seme è un file JSON solo, app/seme/catalogo.json, e coincide con il seed di un DB nuovo.
"""
import json
import logging

import pytest
from alembic import command
from sqlalchemy import MetaData, Table, inspect, select
from sqlalchemy.exc import IntegrityError

from app import catalogo, catalogo_json, config, riferimenti, derivate, quadro, rarita, regole, rules
from app.db import SessionLocal, engine
from app.models import Derivata, Rarita, Regola, Talento
from migrations.runner import _config, prepara, verifica

ANNOTAZIONE = "L'autore (04/12)"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _kelvin(client, h) -> int:
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == "Kelvin")


def _importa(client, h, dati, *, applica=True) -> dict:
    form = {"applica": "true" if applica else "false"}
    r = client.post("/api/catalogo/import", files={"file": ("catalogo.json", json.dumps(dati), "application/json")},
                    data=form, headers=h)
    return _ok(r)


def _file(**sezioni) -> dict:
    return {"formato": catalogo_json.FORMATO, "versione": catalogo_json.VERSIONE, **sezioni}


# ================================================================ D410: i numeri del gioco sono regole

def test_i_numeri_del_gioco_sono_regole_seminate_con_il_valore_di_prima(client):
    with SessionLocal() as db:
        scritte = dict(db.execute(select(Regola.chiave, Regola.valore)).all())
    assert {k: scritte[k] for k in regole.NUMERI_DEL_GIOCO} == {k: float(v[0]) for k, v in regole.NUMERI_DEL_GIOCO.items()}
    # i valori di prima, quelli che il codice aveva scritti
    assert rules.spell_cost(3) == 120 and rules.spell_max_level() == 10 and rules.talent_levels()[:2] == [5, 10]
    assert rules.creation() == {"base": 10, "bonus_points": 20, "min": 1, "name_min": 3, "name_max": 15}
    assert rules.death_penalty(2, 0, False)["protected"] and rules.death_penalty(10, 0, True)["level"] == 7


def test_una_regola_cambiata_dal_master_vale_dalla_richiesta_dopo(client, master):
    assert _ok(client.get("/api/rules"))["creation"]["bonus_points"] == 20
    _ok(client.put("/api/regole/creazione_punti_bonus", json={"valore": 30}, headers=master))
    assert _ok(client.get("/api/rules"))["creation"]["bonus_points"] == 30
    # la morte: con 3 livelli persi invece di 1,5, Kelvin (77, 0%) torna al 74
    kid = _kelvin(client, master)
    _ok(client.put("/api/regole/morte_livelli_persi", json={"valore": 3}, headers=master))
    _ok(client.post(f"/api/characters/{kid}/death", json={}, headers=master))
    assert _ok(client.get(f"/api/characters/{kid}", headers=master))["level"] == 74
    # fuori da una richiesta vale il seme
    assert rules.creation()["bonus_points"] == 20


# ================================================================ D412: le derivate sono catalogo

def test_le_derivate_sono_righe_del_catalogo_con_la_formula_come_albero(client):
    with SessionLocal() as db:
        righe = db.scalars(select(Derivata).order_by(Derivata.ordine)).all()
        assert [d.chiave for d in righe] == rules.derived_keys()
        assert db.scalar(select(Derivata).where(Derivata.chiave == "carico")).formula == \
            {"somma": [50, {"stat": "STR", "molt": 2}]}
    # niente codice nei dati: un nodo che non è della grammatica, o un albero troppo profondo, si rifiuta
    with pytest.raises(derivate.FormulaNonValida):
        derivate.valida({"__import__": "os"}, {})
    with pytest.raises(derivate.FormulaNonValida):
        derivate.valida({"parametro": "manca"}, {})
    profondo: dict | int = 1
    for _ in range(20):
        profondo = {"giu": profondo}
    with pytest.raises(derivate.FormulaNonValida):
        derivate.valida(profondo, {})


def test_una_derivata_cambiata_dal_catalogo_cambia_la_scheda(client, master):
    kid = _kelvin(client, master)
    prima = {d["key"]: d for d in _ok(client.get(f"/api/characters/{kid}", headers=master))["derived"]}
    riga = next(r for r in quadro.sezione("derivate") if r["chiave"] == "lettura")
    riga["parametri"] = {"base": 20, "divisore": 10}
    assert _importa(client, master, _file(derivate=[riga]))["contatori"]["derivate"] == 1
    dopo = {d["key"]: d for d in _ok(client.get(f"/api/characters/{kid}", headers=master))["derived"]}
    assert dopo["lettura"]["value"] == prima["lettura"]["value"] + 10
    assert dopo["lettura"]["formula"] == "20 + INT/10"
    # una derivata nuova, scritta solo nei dati, compare nella scheda
    nuova = {"chiave": "tenacia", "nome": "Tenacia", "formato": "int1", "ordine": 30, "parametri": {},
             "formula": {"somma": [{"stat": "VIT", "div": 10, "sep": "/"}, {"stat": "STR", "div": 20, "sep": "/"}]}}
    _importa(client, master, _file(derivate=[nuova]))
    d = {x["key"]: x for x in _ok(client.get(f"/api/characters/{kid}", headers=master))["derived"]}
    assert d["tenacia"]["formula"] == "VIT/10 + STR/20" and d["tenacia"]["label"] == "Tenacia"


# ================================================================ D413: le rarità sono catalogo

def test_le_rarita_sono_un_catalogo_e_le_colonne_lo_indicano(client, master):
    with SessionLocal() as db:
        assert [r.chiave for r in db.scalars(select(Rarita).order_by(Rarita.ordine))] == list(rules.rarita_chiavi())
        v = catalogo.crea(db, "talento", "Talento arcano", stato="definita")
        db.add(Talento(voce_id=v.id, rarita_id=9))  # non c'è ancora (D464: per id)
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
    nuova = {"chiave": "arcano", "nome": "Arcano", "ordine": 9, "arma_base_min": 2000, "arma_base_max": 4000,
             "molt_creatura": 729, "fino_al_livello": None}
    _importa(client, master, _file(rarita=[nuova]))
    assert "arcano" in [r["chiave"] for r in _ok(client.get("/api/rules"))["rarita"]]
    with SessionLocal() as db:
        v = catalogo.crea(db, "talento", "Talento arcano", stato="definita")
        t = Talento(voce_id=v.id, rarita_id=riferimenti.rarita(db, "arcano"))
        db.add(t)
        db.commit()
        assert t.rarita == "arcano"  # D464: la chiave si legge dall'id
    # una rarità non valida si rifiuta
    with pytest.raises(rarita.RaritaNonValida):
        rarita.riga_valida("Non Valida!", {"nome": "x", "ordine": 1})


# ================================================================ D414: il seme è un file JSON

def test_il_seed_di_un_db_nuovo_coincide_con_il_file_del_seme(client):
    file = quadro.file_del_seme()
    assert set(file) >= {"formato", "versione", "voci", "combinazioni_status", "regole", "rarita", "derivate"}
    with SessionLocal() as db:
        esportato = catalogo_json.esporta(db)
    assert catalogo_json.uguali(esportato, file), "app/seme/catalogo.json non è aggiornato: python -m scripts.seme_json"
    # le regole del file sono i valori di partenza dell'elenco delle regole
    assert file["regole"] == {k: d["seed"] for k, d in regole.REGOLE.items()}


def test_il_file_del_seme_si_importa_su_se_stesso_senza_cambiare_nulla(client, master):
    c = _importa(client, master, quadro.file_del_seme(), applica=False)["contatori"]
    assert c["errori"] == 0 and c["crea"] == c["aggiorna"] == c["abbozzi"] == 0, c
    assert c["regole"] == c["rarita"] == c["derivate"] == c["combinazioni"] == 0, c


# ================================================================ la revisione 0101

@pytest.mark.revisione
def test_revisione_0101_avanti_e_indietro(client, master, caplog):
    """Indietro: tornano i CHECK delle otto rarità (una rarità nuova diventa vuota, con un avviso), si tolgono
    `rarita`, `derivata` e le regole nuove. Avanti di nuovo: il seme non nasce due volte."""
    with SessionLocal() as db:
        db.add(Rarita(chiave="arcano", nome="Arcano", ordine=9, arma_base_min=1, arma_base_max=2, molt_creatura=1))
        db.flush()
        v = catalogo.crea(db, "talento", "Talento arcano", stato="definita")
        db.add(Talento(voce_id=v.id, rarita_id=db.scalar(select(Rarita.id).where(Rarita.chiave == "arcano"))))
        db.commit()
        tid = v.id
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0100")
    assert "righe di talento" in caplog.text and "fuori dalla scala di prima" in caplog.text
    with engine.begin() as conn:
        tabelle = set(inspect(conn).get_table_names())
        assert not {"rarita", "derivata"} & tabelle
        assert "ck_talento_rarita" in {c["name"] for c in inspect(conn).get_check_constraints("talento")}
        regole_dopo = {r[0] for r in conn.execute(select(Regola.chiave))}
        assert not set(regole.NUMERI_DEL_GIOCO) & regole_dopo
        t = Table("talento", MetaData(), autoload_with=conn)  # alla 0100 la colonna è `rarita` (D464: la 0107)
        assert conn.execute(select(t.c.rarita).where(t.c.voce_id == tid)).scalar() is None
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0100"
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert db.scalar(select(Rarita.chiave).where(Rarita.chiave == "comune")) == "comune"
        assert len(db.scalars(select(Derivata)).all()) == len(quadro.sezione("derivate"))
        assert {r.chiave: r.valore for r in db.scalars(select(Regola).where(Regola.chiave.in_(regole.NUMERI_DEL_GIOCO)))} \
            == {k: float(v[0]) for k, v in regole.NUMERI_DEL_GIOCO.items()}


# ================================================================ le decisioni

def test_le_decisioni_sono_scritte(client):
    testo = "".join((config.BACKEND_DIR.parent / "docs" / "migrazione" / f).read_text(encoding="utf-8") for f in ("DECISIONI_GAME_DESIGN.md", "DECISIONI_TECNICHE.md"))
    for d in ("D410", "D411", "D412", "D413", "D414", "D415"):
        i = testo.index(f"## {d}")
        assert ANNOTAZIONE in testo[i:i + 3000], d
