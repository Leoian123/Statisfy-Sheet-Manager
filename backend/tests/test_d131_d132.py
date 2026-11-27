"""D131 («alla scadenza applica» contiene un'applicazione di status completa) e D132 (un effetto aggiunto non porta le
concessioni). docs/migrazione/archivio/D131_D132.md.

Il caso di D131: «Veleno» che alla scadenza applica «Debolezza», intensità 20%, durata un'ora. Alla fine del veleno
il portatore ha Debolezza al 20% per un'ora, in uno scontro e fuori (il tempo che passa)."""
import logging
import random

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, inspect, select

from app import applicazione as AP
from app import concessioni as CONC
from app import config
from app import engine as E
from app import passive_status as PS
from app import status as ST
from app import status_istanze as SI
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, Status, StatusAllaScadenza
from conftest import dai_abilita
from migrations.runner import _config, prepara, verifica
from test_d113_d import arriva, passa, status_di, tab_a_mano, ALL_IN, SFORTUNA
from test_status import sid
from test_status_istanze import azione
from test_scontri import start

S = "/api/status"
ORA = 3600
PIENA = {"perenne": False, "finche_origine": False, "stack": 1, "valore": 0.0, "probabilita": 100.0}


def revisione(quale: str):
    return ScriptDirectory.from_config(_config()).get_revision(quale).module


def nuovo(client, master, nome: str, **campi) -> int:
    r = client.post(S, json={"nome": nome, "polarita": "cattivo", **campi}, headers=master)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def alla_scadenza(client, master, sid_: int, corpo, atteso=200) -> dict:
    r = client.patch(f"{S}/{sid_}", json={"alla_scadenza": corpo}, headers=master)
    assert r.status_code == atteso, r.text
    return next(x for x in r.json()["status"] if x["id"] == sid_) if atteso == 200 else r.json()


@pytest.fixture
def veleno(client, master):
    """«Veleno» (del seed) che alla scadenza applica «Debolezza» al 20% per un'ora. Ritorna (veleno, debolezza)."""
    deb = nuovo(client, master, "Debolezza")
    v = sid("Veleno")
    d = alla_scadenza(client, master, v, {"status_id": deb, "valore": 20, "durata_s": ORA})
    assert d["alla_scadenza"] == {"status_id": deb, "nome": "Debolezza", **PIENA, "durata_s": ORA, "valore": 20.0}
    return v, deb


def istanze(pid=1) -> dict:
    with SessionLocal() as db:
        return {x["status_id"]: x for x in SI.di(db, db.get(Character, pid), nascosti=True)}


def scontro_dal_catalogo() -> dict:
    with SessionLocal() as db:
        tab = ST.per_scontro(db)
    io = E.combatant("p1", "Dante", "alleati", 1000, stat_vals={"iniziativa": 50}, rif="pg:1")
    lupo = E.combatant("n1", "Lupo", "nemici", 1000, stat_vals={"iniziativa": 1})
    s = E.new_state([io, lupo], status=tab)
    E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:n1": 1})
    return s


def fino_alla_fine(s, cid: str, sid_: int, giri: int = 40) -> None:
    for _ in range(giri):
        if not any(x["status_id"] == sid_ for x in s["combattenti"][cid]["status"]):
            return
        E.next_turn(s, random.Random(1))
    raise AssertionError("lo status non è scaduto")


# ================================================================ D131 — il caso della decisione

def test_poison_then_weakness_at_20_percent_for_an_hour_in_a_fight(client, master, veleno):
    v, deb = veleno
    s = scontro_dal_catalogo()
    io, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    E.add_status(E.Ctx(s, None, None), lupo, io, v, durata_s=18)
    fino_alla_fine(s, "p1", v)
    [st] = [x for x in io["status"] if x["status_id"] == deb]
    assert (st["valore"], st["durata_s"], st["stack"]) == (20, ORA, 1)
    assert st["fonte"] == "n1"                                                   # l'origine è quella del veleno
    assert [r for r in s["registro"] if "Debolezza" in r["t"]]


def test_poison_then_weakness_out_of_a_fight_while_time_passes(client, master, veleno):
    v, deb = veleno
    with SessionLocal() as db:
        SI.applica_con_regole(db, db.get(Character, 1), v, durata_s=60)
        db.commit()
    esito = passa(client, master, 90)                                            # 30 secondi oltre la scadenza
    x = istanze()
    assert v not in x and (x[deb]["valore"], x[deb]["durata_s"], x[deb]["stack"]) == (20, ORA - 30, 1)
    assert x[deb]["veicolo"] == "mano"                                           # l'origine del veleno: il Master
    assert esito
    passa(client, master, ORA - 30)
    assert deb not in istanze()


def test_the_poison_applied_by_an_ability_gives_its_origin_to_the_weakness(client, master, veleno):
    """D131: l'origine dello status che arriva è quella dello status scaduto (D55): l'abilità e chi l'ha usata."""
    v, deb = veleno
    morso = dai_abilita(client, master, 1, "Morso velenoso", M(EFF("status_applica", lato="alleato", status="Veleno",
                                                                   turni=3), mp=0, tiro_colpire=False))
    sc = start(client, master)
    azione(client, master, sc, "Morso velenoso", bersaglio="p2", attore="p1")
    [prima] = [x for x in istanze(2).values() if x["status_id"] == v]
    assert prima["origine_pg_abilita_id"] == morso["istanza_id"]
    passa(client, master, 60, pid=2)
    dopo = istanze(2)[deb]
    assert (dopo["veicolo"], dopo["origine_pg_abilita_id"], dopo["usata_da_pg_id"]) == (
        "abilita", morso["istanza_id"], 1)
    assert (dopo["valore"], dopo["durata_s"]) == (20, ORA - 42)


# ================================================================ D131 — la forma completa

def test_empty_fields_are_one_stack_intensity_zero_and_the_suggested_duration(client, master):
    """I campi vuoti valgono come in ogni applicazione; senza durata, quella suggerita dallo status che arriva (e, se
    non ne ha, perenne): la stessa regola del Master che applica a mano."""
    con = nuovo(client, master, "Con durata", durata_suggerita_s=120)
    senza = nuovo(client, master, "Senza durata")
    a, b = nuovo(client, master, "Prima A"), nuovo(client, master, "Prima B")
    assert alla_scadenza(client, master, a, {"status_id": con})["alla_scadenza"] == {
        "status_id": con, "nome": "Con durata", "durata_s": None, **PIENA}
    alla_scadenza(client, master, b, {"status_id": senza})
    with SessionLocal() as db:
        for x in (a, b):
            SI.applica_con_regole(db, db.get(Character, 1), x, durata_s=10)
        db.commit()
    passa(client, master, 10)
    x = istanze()
    assert (x[con]["durata_s"], x[con]["stack"], x[con]["valore"]) == (120, 1, 0)
    assert x[senza]["durata_s"] is None and not x[senza]["finche_origine"]      # perenne
    passa(client, master, 10 ** 6)
    assert con not in istanze() and senza in istanze()


def test_stack_perennial_and_the_shape_is_the_one_of_every_application(client, master):
    dopo = nuovo(client, master, "Marchio del presagio")
    prima = nuovo(client, master, "Presagio")
    d = alla_scadenza(client, master, prima, {"status_id": dopo, "perenne": True, "stack": 3, "valore": -5})
    assert d["alla_scadenza"] == {"status_id": dopo, "nome": "Marchio del presagio", **PIENA, "perenne": True, "stack": 3,
                                  "valore": -5.0, "durata_s": None}
    for corpo in ({"status_id": dopo, "perenne": True, "finche_origine": True},
                  {"status_id": dopo, "durata_s": 5, "finche_origine": True}, {"status_id": dopo, "stack": 100},
                  {"status_id": dopo, "probabilita": 0}, {"status_id": dopo, "probabilita": 100.5},
                  {"status_id": dopo, "secondi": 60}, {"status_id": dopo, "visibile": False}):
        alla_scadenza(client, master, prima, corpo, atteso=422)
    with pytest.raises(ValueError, match="una durata sola"):
        AP.Applicazione(status_id=1, perenne=True, durata_s=4)
    with SessionLocal() as db:
        SI.applica_con_regole(db, db.get(Character, 1), prima, durata_s=6)
        db.commit()
    passa(client, master, 6)
    x = istanze()[dopo]
    assert (x["durata_s"], x["stack"], x["valore"]) == (None, 3, -5)


def test_probability_is_a_roll_and_a_failed_roll_gives_nothing():
    tab = tab_a_mano()
    tab["def"][str(ALL_IN)]["alla_scadenza"] = {"status_id": SFORTUNA, "durata_s": 100, "probabilita": 25}
    tiri = []

    def riesce(da, nuovo, p):
        tiri.append((da, nuovo, p))
        return False
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 0}], riesce=riesce) == []
    assert tiri == [(ALL_IN, SFORTUNA, 25)]
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 0}], riesce=lambda *_: True) == [
        arriva(SFORTUNA, 100, ALL_IN)]
    # al 100% non si tira
    tab["def"][str(ALL_IN)]["alla_scadenza"]["probabilita"] = 100
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 0}], riesce=lambda *_: 1 / 0)
    # nel motore il tiro è una richiesta come le altre: con il tiro scelto, l'esito è quello
    s = E.new_state([E.combatant("p1", "Dante", "alleati", 100)], status=tab)
    io = s["combattenti"]["p1"]
    tab["def"][str(ALL_IN)]["alla_scadenza"]["probabilita"] = 25
    for tiro, arrivato in ((80, False), (10, True)):
        io["status"] = []
        ctx = E.Ctx(s, {f"scadenza:p1:{ALL_IN}:{SFORTUNA}": tiro}, None)
        assert bool(E.alla_scadenza(ctx, io, [{"status_id": ALL_IN, "oltre": 0}])) is arrivato


def test_the_origin_carries_over_and_the_chain_keeps_it():
    tab = tab_a_mano(sfortuna={"status_id": 9003, "durata_s": 100})
    origine = {"fonte": "n1", "abilita": {"istanza": 7, "voce": 70}, "veicolo": "abilita", "usata_da_pg": None}
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 86430, **origine, "durata_s": 4}]) == [
        arriva(9003, 70, SFORTUNA, origine=origine)]


def test_while_the_origin_maintains_it_in_a_fight_and_it_ends_when_the_origin_falls(client, master, veleno):
    """Durata «finché l'origine lo mantiene» (D124): l'origine è quella del veleno (il lupo che l'ha applicato)."""
    v, deb = veleno
    alla_scadenza(client, master, v, {"status_id": deb, "valore": 20, "finche_origine": True})
    s = scontro_dal_catalogo()
    io, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    E.add_status(E.Ctx(s, None, None), lupo, io, v, durata_s=12)
    fino_alla_fine(s, "p1", v)
    [st] = [x for x in io["status"] if x["status_id"] == deb]
    assert st["durata_s"] is None and st["finche_origine"]["cb"] == "n1" and st["valore"] == 20
    for _ in range(10):                                                          # il tempo non lo fa scadere
        E.next_turn(s, random.Random(1))
    assert any(x["status_id"] == deb for x in io["status"])
    E.deal(E.Ctx(s, None, random.Random(0)), io, lupo, 1e9, TD.PURO, can_crit=False)
    assert not lupo["vivo"] and not any(x["status_id"] == deb for x in io["status"])


def test_while_the_origin_maintains_it_without_an_origin_it_is_perennial(client, master, veleno):
    """Lo status scaduto non ricorda nessuna origine (il Master a mano, senza «finché»): nessuno lo mantiene, resta
    perenne finché qualcuno non lo toglie."""
    v, deb = veleno
    alla_scadenza(client, master, v, {"status_id": deb, "finche_origine": True})
    with SessionLocal() as db:
        SI.applica_con_regole(db, db.get(Character, 1), v, durata_s=6)
        db.commit()
    passa(client, master, 6)
    x = istanze()[deb]
    assert x["durata_s"] is None and not x["finche_origine"]


def test_the_status_editor_still_takes_itself(client, master):
    """D119: lo status che arriva può essere lo stesso, con la forma completa."""
    ciclo = nuovo(client, master, "Ciclo")
    d = alla_scadenza(client, master, ciclo, {"status_id": ciclo, "durata_s": 60, "stack": 2})
    assert d["alla_scadenza"]["status_id"] == ciclo and d["alla_scadenza"]["stack"] == 2


# ================================================================ D131 — la revisione 0045

def test_revision_0045_converts_the_columns_and_goes_back_and_forth(client, master, caplog):
    """Avanti: le due colonne della 0039 diventano righe con i campi vuoti («All In» → «Sfortuna», 86400). Indietro:
    le colonne tornano con le righe in secondi; quelle perenni, mantenute o senza durata si perdono, e il registro lo
    dice. Rieseguita non fa nulla."""
    all_in, sfortuna = sid("All In"), sid("Sfortuna")
    with SessionLocal() as db:
        assert {(r.status_id, r.applica_status_id, r.durata_s, r.stack, r.valore, r.probabilita)
                for r in db.scalars(select(StatusAllaScadenza))} == {(all_in, sfortuna, 86400, 1, 0, 100)}
    perenne = nuovo(client, master, "Presagio")
    alla_scadenza(client, master, perenne, {"status_id": sfortuna, "perenne": True})
    forte = nuovo(client, master, "Presagio forte")
    alla_scadenza(client, master, forte, {"status_id": sfortuna, "durata_s": 10, "stack": 2})
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0044")
    assert "senza una durata in secondi si perdono" in caplog.text and "perdono stack" in caplog.text
    with engine.connect() as conn:
        assert "status_alla_scadenza" not in inspect(conn).get_table_names()
        st = Table("status", MetaData(), autoload_with=conn)
        righe = {r.voce_id: (r.alla_scadenza_status_id, r.alla_scadenza_secondi)
                 for r in conn.execute(select(st).where(st.c.alla_scadenza_status_id.is_not(None)))}
    assert righe == {all_in: (sfortuna, 86400), forte: (sfortuna, 10)}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0044" and verifica(engine) == []
    with SessionLocal() as db:
        assert {(r.status_id, r.applica_status_id, r.durata_s, r.perenne, r.stack, r.valore, r.probabilita)
                for r in db.scalars(select(StatusAllaScadenza))} == {
            (all_in, sfortuna, 86400, False, 1, 0, 100), (forte, sfortuna, 10, False, 1, 0, 100)}
        assert "alla_scadenza_status_id" not in {c["name"] for c in inspect(engine).get_columns("status")}
    with engine.begin() as conn:
        assert revisione("0045").converti(conn) == []                            # rieseguita: nulla da convertire


def test_revision_0045_follows_the_rules_and_the_empty_fields_are_the_application_ones():
    rev = revisione("0045")
    assert (rev.revision, rev.down_revision) == ("0045", "0044")
    a = AP.Applicazione(status_id=1)
    assert (rev.STACK_VUOTO, rev.VALORE_VUOTO, rev.PROBABILITA_VUOTA) == (a.stack, a.valore, a.probabilita)
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo


def test_only_the_status_module_reads_and_writes_the_new_table():
    from pathlib import Path
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        if f.name not in ("models.py", "status.py"):
            assert "StatusAllaScadenza" not in f.read_text(encoding="utf-8"), f.name


# ================================================================ D132 — un effetto aggiunto non porta le concessioni

def test_an_added_effect_brings_what_the_status_does_but_not_what_it_grants(client, master):
    """«Benedizione» concede (vincolata) l'abilità «Smite». Una passiva fa portare a ogni «Scudo» che il personaggio
    applica anche ciò che fa «Benedizione»: chi riceve lo Scudo non ha Smite. Applicata come status vero, sì."""
    r = client.post("/api/abilita", json={"tipo": "attiva", "nome": "Smite"}, headers=master)
    assert r.status_code == 201, r.text
    smite = r.json()["id"]
    bened = nuovo(client, master, "Benedizione", concessioni=[{"oggetto_id": smite, "vincolata": True}])
    scudo = sid("Scudo")
    barriera = dai_abilita(client, master, 1, "Barriera", M(EFF("status_applica", F("fissa", min=10), lato="alleato",
                                                                status="Scudo", turni=5), mp=0, tiro_colpire=False))
    dai_abilita(client, master, 1, "Scudo benedetto", tipo="passiva", vale_usando_id=barriera["abilita_id"],
                aggiunte=[{"status_id": scudo, "aggiunge_status_id": bened, "valore": None}])
    sc = start(client, master)
    azione(client, master, sc, "Barriera", bersaglio="p2", attore="p1")
    [riga] = [x for x in istanze(2).values() if x["status_id"] == scudo]
    assert [a["status_id"] for a in riga["aggiunte"]] == [bened]

    def ha_smite(pid) -> bool:
        with SessionLocal() as db:
            p = db.get(Character, pid)
            return any(f["voce_id"] == bened for f in CONC.vincolanti(db, p))
    assert not ha_smite(2)
    with SessionLocal() as db:                                                   # come secondo status, sì
        SI.applica_con_regole(db, db.get(Character, 2), bened)
        db.commit()
    assert ha_smite(2)


def test_the_editor_is_told_which_statuses_grant_something(client, master):
    r = client.post("/api/abilita", json={"tipo": "attiva", "nome": "Smite"}, headers=master)
    smite = r.json()["id"]
    bened = nuovo(client, master, "Benedizione", concessioni=[{"oggetto_id": smite, "vincolata": True}])
    figlio = nuovo(client, master, "Benedizione minore", parent_id=bened)
    cat = client.get("/api/abilita", headers=master).json()
    per = {s["id"]: s for s in cat["status"]}
    assert per[bened]["concede"] and per[figlio]["concede"] and not per[sid("Veleno")]["concede"]
    assert cat["avviso_aggiunta"] == PS.AVVISO_CONCESSIONI == "le abilità concesse da questo status non verranno trasmesse"
