"""Le risposte del 5 dicembre, blocco 3: le costanti rimaste nel codice diventano dati (D461–D463; revisione 0106).

- D461: la durata del turno, i valori del motore per chi non li scrive, il grado X di partenza e gli usi per ricarica
  sono regole, seminate con il valore di prima.
- D462: le tabelle di nomi (gradi di potere, profili del bottino, zone magiche, linee di potere, metamagie, scala del
  favore) sono un catalogo per chiave, `tabella_nomi`, che viaggia nell'import JSON.
- Il comportamento è quello di prima finché il Master non cambia un dato; cambiato, cambia anche il gioco.
"""
import json
import logging
import random

from alembic import command
import pytest
from sqlalchemy import inspect, select

from app import abilita, calcolo, catalogo_json, config, engine as E, mech as MECH, quadro, regole, rules, tabelle_nomi
from app.db import SessionLocal, engine
from app.models import Regola, TabellaNomi
from migrations.runner import _config, prepara, verifica

ANNOTAZIONE = "L'autore (05/12)"
# I valori che il codice aveva scritti prima di D461–D462 (scelta 5304)
PRIMA_STATS = {"precisione": 75, "evasione": 10, "critico": 5, "blocco": 0, "difesa": 0, "difesaMag": 0,
               "moltFis": 1, "moltMag": 1, "iniziativa": 10}
PRIMA_GRADI = [{"min": 1, "name": "Soldato Semplice"}, {"min": 100, "name": "Guerriero Scelto"},
               {"min": 200, "name": "Guerriero Importante"}, {"min": 300, "name": "Eroe"},
               {"min": 400, "name": "Leggenda"}, {"min": 500, "name": "Mito"}, {"min": 600, "name": "Divinità"}]


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _importa(client, h, dati, *, applica=True) -> dict:
    r = client.post("/api/catalogo/import", files={"file": ("catalogo.json", json.dumps(dati), "application/json")},
                    data={"applica": "true" if applica else "false"}, headers=h)
    return _ok(r)


def _file(**sezioni) -> dict:
    return {"formato": catalogo_json.FORMATO, "versione": catalogo_json.VERSIONE, **sezioni}


def _imposta(chiave: str, valore: float) -> None:
    with SessionLocal() as db:
        regole.imposta(db, chiave, valore)
        db.commit()


# ================================================================ D461: le costanti numeriche sono regole

def test_le_costanti_sono_regole_seminate_con_il_valore_di_prima(client):
    with SessionLocal() as db:
        scritte = dict(db.execute(select(Regola.chiave, Regola.valore)).all())
    assert {k: scritte[k] for k in regole.COSTANTI_COME_DATI} == \
        {k: float(v[0]) for k, v in regole.COSTANTI_COME_DATI.items()}
    # il seme e il file del seme dicono gli stessi numeri
    assert {k: quadro.file_del_seme()["regole"][k] for k in regole.COSTANTI_COME_DATI} == \
        {k: float(v[0]) for k, v in regole.COSTANTI_COME_DATI.items()}
    # il comportamento di prima
    assert rules.turno_secondi() == MECH.turno_secondi() == 6 == rules.TURNO_SECONDI_SEME
    assert MECH.cd_secondi({"valore": 3, "unita": "turni"}) == 18 and rules.durata_circa(12) == "2 turni"
    assert E.default_stats() == PRIMA_STATS and E.arma_predefinita() == [10, 10]
    c = E.combatant("x", "X", "a", 100)
    assert c["stat"] == PRIMA_STATS and c["arma"] == [10, 10]
    assert c["abilita"][0]["mech"]["effetti"][0]["formula"]["min"] == 10
    assert abilita.x_predefinito() == 10 and calcolo.usi_per_ricarica()["usi"] == 1


def test_una_costante_cambiata_cambia_il_gioco(client, master):
    # la durata del turno: la vedono le rotte e i calcoli delle durate
    _ok(client.put("/api/regole/turno_secondi", json={"valore": 10}, headers=master))
    assert _ok(client.get("/api/tempo/contesti", headers=master))["turno_secondi"] == 10
    with SessionLocal() as db, quadro.con(db):
        assert rules.turno_secondi() == MECH.turno_secondi() == 10
        assert MECH.cd_secondi({"valore": 3, "unita": "turni"}) == 30 and rules.durata_circa(20) == "2 turni"
    # i valori del motore per chi non li scrive, e l'arma di chi non ne ha
    _imposta("motore_precisione", 60)
    _imposta("motore_arma_max", 14)
    _imposta("abilita_x_predefinito", 12)
    _imposta("abilita_usi_per_ricarica", 2)
    with SessionLocal() as db, quadro.con(db):
        c = E.combatant("x", "X", "a", 100)
        assert c["stat"]["precisione"] == 60 and c["stat"]["evasione"] == 10 and c["arma"] == [10, 14]
        assert abilita.x_predefinito() == 12 and calcolo.usi_per_ricarica()["usi"] == 2
    # fuori da una richiesta (senza il DB) vale il seme
    assert E.default_stats()["precisione"] == 75 and rules.turno_secondi() == 6


def test_le_regole_nuove_hanno_i_loro_limiti(client, master):
    r = client.put("/api/regole/turno_secondi", json={"valore": 0}, headers=master)
    assert r.status_code == 422
    r = client.put("/api/regole/abilita_usi_per_ricarica", json={"valore": 0}, headers=master)
    assert r.status_code == 422


# ================================================================ D462: le tabelle di nomi sono catalogo

def test_le_tabelle_di_nomi_sono_seminate_uguali_a_prima(client):
    with SessionLocal() as db:
        chiavi = set(db.scalars(select(TabellaNomi.chiave)))
    assert chiavi == set(tabelle_nomi.SCHEMI)
    assert rules.power_ranks() == PRIMA_GRADI and rules.power_rank(250) == "Guerriero Importante"
    assert [m["key"] for m in rules.metamagic()][:3] == ["extend", "empower", "maximize"]
    assert rules.spell_levels([{"s": "Ignis"}], 3, ["empower"], zone="vulcano", ley=2)["eff"] == 3 + 2 + 2
    assert rules.spell_levels([{"s": "Ignis"}], 3, ["empower"])["cast"] == 5
    assert [x["surge"] for x in rules.ley_lines()] == [0, 0, 10, 25]
    assert [x["name"] for x in rules.drop_kinds()] == ["Avaro", "Normale", "Generoso", "Tesoro"]
    cfg = rules.rules_config()
    assert cfg["power_ranks"] == PRIMA_GRADI


def test_una_tabella_cambiata_dall_import_cambia_il_gioco(client, master):
    gradi = [{"min": 1, "name": "Recluta"}, {"min": 50, "name": "Veterano"}]
    zone = [{"key": "", "name": "Nessuna zona particolare"}, {"key": "palude", "name": "Palude", "plus": "Aqua"}]
    rap = _importa(client, master, _file(tabelle=[{"chiave": "gradi_di_potere", "nome": "Gradi di potere",
                                                   "righe": gradi},
                                                  {"chiave": "zone_magiche", "righe": zone}]))
    assert rap["contatori"]["tabelle"] == 2 and rap["contatori"]["errori"] == 0, rap
    assert _ok(client.get("/api/rules"))["power_ranks"] == gradi
    meta = _ok(client.get("/api/forge/meta", headers=master))
    assert meta["zones"] == zone and meta["magia_regole"]["lancio_divisore"] == 3
    with SessionLocal() as db, quadro.con(db):
        assert rules.power_rank(60) == "Veterano"
        assert rules.zone_mod(["Aqua"], "palude")["mod"] == 2 and rules.zone_mod(["Ignis"], "vulcano")["mod"] == 0
    # l'export la porta, e l'import dello stesso file non cambia nulla
    exp = _ok(client.get("/api/catalogo/export", headers=master))
    assert next(t for t in exp["tabelle"] if t["chiave"] == "gradi_di_potere")["righe"] == gradi
    assert _importa(client, master, exp, applica=False)["contatori"]["tabelle"] == 0


def test_il_profilo_del_bottino_viene_dalla_tabella(client, master):
    profili = [{"name": "Unico", "text": "Sempre lo stesso.", "up": 0, "same": 100, "down": 0}]
    _importa(client, master, _file(tabelle=[{"chiave": "profili_bottino", "righe": profili}]))
    with SessionLocal() as db, quadro.con(db):
        p = rules.make_drop_profile([{"name": "Lupo", "count": 1, "rarity": "Comune"}], random.Random(1))
    assert p["kind"] == "Unico" and p["rows"][1]["to"] == 100


def test_la_scala_del_favore_di_un_file_di_prima_si_salta(client, master):
    """D534: la scala del favore divino è la reputazione verso gli dei; un file che la porta ancora si importa."""
    rap = _importa(client, master, _file(tabelle=[{"chiave": "scala_del_favore", "righe": [{"v": 0, "name": "N"}]}]))
    assert rap["contatori"]["tabelle"] == 0 and rap["contatori"]["errori"] == 0
    assert "scala_del_favore" not in tabelle_nomi.SCHEMI


def test_una_tabella_sbagliata_non_si_scrive(client, master):
    casi = [
        ({"chiave": "inventata", "righe": [{"name": "x"}]}, "sconosciuta"),
        ({"chiave": "gradi_di_potere", "righe": [{"min": 10, "name": "A"}, {"min": 5, "name": "B"}]}, "salgono"),
        ({"chiave": "linee_di_potere", "righe": [{"v": 0, "name": "Nessuna"}]}, "manca «surge»"),
        ({"chiave": "metamagie", "righe": [{"key": "x", "name": "X", "en": "X", "lv": 1.5, "text": ""}]}, "intero"),
        ({"chiave": "profili_bottino", "righe": [{"name": "A", "text": "", "up": 60, "same": 30, "down": 20}]}, "d100"),
        ({"chiave": "linee_di_potere", "righe": [{"v": 0, "name": "N", "surge": 0, "colore": "blu"}]}, "sconosciuti"),
        ({"chiave": "zone_magiche", "righe": []}, "elenco"),
    ]
    for t, msg in casi:
        rap = _importa(client, master, _file(tabelle=[t]))
        assert rap["contatori"]["errori"] == 1 and msg in rap["errori"][0], (t, rap["errori"])
    assert rules.power_ranks() == PRIMA_GRADI
    with SessionLocal() as db, quadro.con(db):
        assert rules.power_ranks() == PRIMA_GRADI


# ================================================================ la revisione 0106

@pytest.mark.revisione
def test_revisione_0106_avanti_e_indietro(client, master, caplog):
    """Indietro: si tolgono `tabella_nomi` e le regole nuove. Avanti di nuovo: tornano come nel seme, una volta."""
    _ok(client.put("/api/regole/turno_secondi", json={"valore": 8}, headers=master))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0105")
    with engine.begin() as conn:
        assert "tabella_nomi" not in set(inspect(conn).get_table_names())
        assert not set(regole.COSTANTI_COME_DATI) & {r[0] for r in conn.execute(select(Regola.chiave))}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0105"
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert {t.chiave: t.righe for t in db.scalars(select(TabellaNomi))} == \
            {t["chiave"]: t["righe"] for t in quadro.sezione("tabelle")}
        assert {r.chiave: r.valore for r in db.scalars(select(Regola).where(Regola.chiave.in_(regole.COSTANTI_COME_DATI)))} \
            == {k: float(v[0]) for k, v in regole.COSTANTI_COME_DATI.items()}
    # idempotente: una seconda semina non scrive nulla
    rev = __import__("alembic.script", fromlist=["ScriptDirectory"]).ScriptDirectory.from_config(_config()) \
        .get_revision("0106").module
    with engine.begin() as conn:
        assert rev.semina(conn) == {"tabelle": 0, "regole": 0}


# ================================================================ le decisioni

def test_le_decisioni_sono_scritte(client):
    testo = "".join((config.BACKEND_DIR.parent / "docs" / "migrazione" / f).read_text(encoding="utf-8") for f in ("DECISIONI_GAME_DESIGN.md", "DECISIONI_TECNICHE.md"))
    for d in ("D461", "D462", "D463"):
        i = testo.index(f"## {d}")
        assert ANNOTAZIONE in testo[i:i + 3000], d
