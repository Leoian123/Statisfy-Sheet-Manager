"""Pacchetto E: fuori dagli scontri scattano anche gli inneschi delle passive (D214); lo scudo di una passiva speso
fuori dagli scontri resta speso finché non torna con la sua ricarica (D215); un'immunità con condizione d'uso toglie lo
status mentre vale (D216); uno status che è un tratto resta anche diventando immuni (D217); le copie di una pila
divisa partono con tutte le cariche (D218); la revisione 0056."""
import logging

import pytest

from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config, ricariche
from app import engine as E
from app.db import SessionLocal, engine
from app.models import Character, OggettoIstanza, PassivaSpesa, Ricarica
from migrations.runner import _config, prepara, verifica
from test_d112_b import SCHERMA, lancia, scontro, skill
from test_d112_e import con_status, vincolata
from test_d113_d import passiva_con
from test_d4_d41_d131 import ST_PG, addosso, immune_kelvin, veleno_forte
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_oggetti_b import BERE, PG, comportamenti
from test_pacchetto_c import _hp, _imposta_hp, _passa
from test_pacchetto_d import _a_kelvin, _applica
from test_passo7b import nuova
from test_status import sid

pytestmark = pytest.mark.usefixtures("senza_esempi")


def _innesco(evento: str, op: str, lato: str = "se", **formula) -> dict:
    trigger = {"evento": evento, **({"soglia": formula.pop("soglia")} if "soglia" in formula else {})}
    return {"v": 1, "tipo": "passiva", "effetti": [{"trigger": trigger, "bersaglio": {"lato": lato},
                                                    "azione": {"op": op}, "formula": {"base": "fissa", **formula}}]}


def _hp_max(client, master, pid=1) -> float:
    from app.serialize import maxes_of, rules_input
    with SessionLocal() as db:
        return maxes_of(rules_input(db.get(Character, pid)))["hp"]


def _spesa(abilita_id: int, pg_id: int = 1) -> float | None:
    with SessionLocal() as db:
        r = db.scalar(select(PassivaSpesa).where(PassivaSpesa.pg_id == pg_id, PassivaSpesa.abilita_id == abilita_id))
        return None if r is None else r.scudo


def _ricarica(abilita_id: int, pg_id: int = 1) -> Ricarica | None:
    with SessionLocal() as db:
        return db.scalar(select(Ricarica).where(Ricarica.pg_id == pg_id, Ricarica.abilita_id == abilita_id))


# ================================================================ D214 — gli inneschi fuori dagli scontri

def test_out_of_fights_a_when_hit_trigger_fires_on_the_poison_tick(client, master):
    """D214: fuori da uno scontro lo scatto del Veleno è un colpo come all'inizio di un turno in scontro: la passiva
    «quando vieni colpito: cura 5» risponde a ogni scatto (3 turni × (−10 + 5))."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Tenace", vincolata(nuova(client, master, "passiva", "Carne che si richiude",
                                                        mech=_innesco("quando_colpito", "cura", min=5))))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=18, valore=10)
    _passa(client, master, 18)
    assert abs(_hp(client, master) - (100 - 3 * (10 - 5))) < 1e-6


def test_out_of_fights_a_life_threshold_trigger_fires(client, master):
    """D214: la soglia di vita scatta quando il Veleno porta il PG sotto la metà: la passiva cura 40 una volta (al
    turno dopo il PG è già sotto la soglia e non la attraversa più)."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Ostinato", vincolata(nuova(client, master, "passiva", "Ultimo respiro",
                                                          mech=_innesco("soglia_hp", "cura", min=40, soglia=50))))
    mx = _hp_max(client, master)
    partenza = mx / 2 + 5
    _imposta_hp(client, master, partenza)
    _applica(client, master, veleno, durata_s=12, valore=10)
    _passa(client, master, 12)
    assert abs(_hp(client, master) - (partenza - 10 + 40 - 10)) < 1e-6


def test_out_of_fights_a_trigger_without_a_valid_target_does_not_act(client, master):
    """D214: fuori da uno scontro non c'è un nemico. L'innesco «quando vieni colpito: danno al nemico» non trova un
    bersaglio valido e non agisce; il tempo passa lo stesso."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Spinoso", vincolata(nuova(client, master, "passiva", "Spine vive",
                                                         mech=_innesco("quando_colpito", "danno", lato="nemico",
                                                                       min=7, tipo="fisico"))))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=12, valore=10)
    _passa(client, master, 12)
    assert _hp(client, master) == 80


# ================================================================ D215 — lo scudo speso resta speso

def test_a_passive_shield_spent_out_of_fights_stays_spent_until_its_recharge(client, master):
    """D215: lo scudo da 100 di una passiva assorbe il Veleno scatto dopo scatto e ciò che ha assorbito resta fra un
    passaggio di tempo e l'altro. Esaurito è un uso: parte la ricarica di un'ora, e solo quando finisce torna intero."""
    veleno = sid("Veleno")
    barriera = passiva_con(client, master, "Barriera innata", "scudo", {"valore": 1, "unita": "ore"})
    _a_kelvin(client, master, "Protetto", vincolata(barriera, 100))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=600, valore=10)
    _passa(client, master, 18)
    assert _hp(client, master) == 100 and _spesa(barriera) == 30
    _passa(client, master, 18)  # prima di D215 lo scudo tornava intero a ogni passaggio
    assert _hp(client, master) == 100 and _spesa(barriera) == 60
    _passa(client, master, 30)  # quattro scatti lo esauriscono, il quinto arriva alla vita
    assert _hp(client, master) == 90 and _spesa(barriera) is None
    r = _ricarica(barriera)
    assert r is not None and r.lunga and r.secondi > 3600 - 60
    _passa(client, master, 6)  # in ricarica: nessuno scudo
    assert _hp(client, master) == 80
    [v] = addosso(client, master, veleno)
    assert client.delete(f"/api/status/istanze/{v['id']}", headers=master).status_code == 200
    _passa(client, master, 3600)
    assert _ricarica(barriera) is None
    _applica(client, master, veleno, durata_s=600, valore=10)
    _passa(client, master, 6)
    assert _hp(client, master) == 80 and _spesa(barriera) == 10  # di nuovo intero: assorbe


def test_what_a_passive_spent_comes_back_when_its_recharge_ends(client, master):
    """D215: lo scudo speso in parte torna con la ricarica di quell'abilità, qualunque cosa la faccia finire."""
    barriera = passiva_con(client, master, "Barriera lenta", "scudo", {"valore": 1, "unita": "ore"})
    with SessionLocal() as db:
        p = db.get(Character, 1)
        ricariche.imposta(db, p, barriera, 60, lunga=True, usi=1)
        ricariche.scrivi_spese(db, p, {barriera: 25})
        assert ricariche.spese(db, p) == {barriera: 25}
        ricariche.passa(db, p, 30)
        assert ricariche.spese(db, p) == {barriera: 25}  # la ricarica scorre ancora
        ricariche.passa(db, p, 30)
        assert ricariche.spese(db, p) == {}
        ricariche.imposta(db, p, barriera, 6, usi=1)
        ricariche.scrivi_spese(db, p, {barriera: 5})
        ricariche.azzera_turni(db, p)  # «Nuovo scontro», la morte
        assert ricariche.spese(db, p) == {}
        db.commit()


# ================================================================ D216 — l'immunità con condizione d'uso toglie

def test_an_immunity_with_a_usage_condition_removes_the_status_while_it_holds(client, master):
    """D216 con D203: «immune al Veleno usando Spada». Fuori dall'azione il Veleno resta (D213); usando Spada
    l'immunità vale e toglie il Veleno e il suo derivato; gli altri status restano, e dopo l'azione non tornano."""
    veleno, forte, bagnato = sid("Veleno"), veleno_forte(), sid("Bagnato")
    spada, iid = skill(client, master, "Spada", mech=SCHERMA)
    furia = nuova(client, master, "passiva", "Furia pura", flags=["immunita"], vale_usando_id=spada,
                  dati={"immunita": [{"status_id": veleno}]})
    _a_kelvin(client, master, "Furioso", vincolata(furia))
    s = scontro()
    me = s["combattenti"]["p1"]
    for x in (veleno, forte, bagnato):
        assert E.add_status(E.Ctx(s, None, None), me, me, x, turni=5) is not None  # non sta agendo: arrivano
    lancia(s, iid)
    assert [x["status_id"] for x in me["status"]] == [bagnato]
    assert any("ora è immune" in r["t"] and "Veleno" in r["t"] for r in s["registro"])


# ================================================================ D217 — lo status che è un tratto resta

def test_a_status_held_as_a_trait_stays_when_immune_and_does_no_damage(client, master):
    """D217: il Veleno che il titolo «Maledetto» dà come tratto resta finché si ha il titolo, anche diventando immuni
    al Veleno; l'immunità ne ferma il danno."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Maledetto", {"oggetto_id": veleno, "vincolata": True, "parametri": {"valore": 10}})
    immune_kelvin(client, master, veleno)
    [t] = addosso(client, master, veleno)
    assert t["id"] is None and t["tratto"]["fonte"] == "Maledetto"
    s = con_status()
    me = s["combattenti"]["p1"]
    [st] = [x for x in me["status"] if x["status_id"] == veleno]
    ctx = E.Ctx(s, None, None)
    assert E.togli_per_immunita(ctx, me) == [] and st in me["status"]
    hp = me["hp"]
    E.scatto_status(ctx, me, st)
    assert me["hp"] == hp
    assert any("immune" in r["t"] for r in s["registro"])


# ================================================================ D218 — le copie partono piene

def test_the_copies_of_a_split_stack_start_with_all_their_charges(client, master):
    """D218: dare le cariche a un oggetto che si impilava divide la pila in copie da 1, ognuna con tutte le sue
    cariche, anche se la pila ne aveva spese."""
    bere = nuova(client, master, "attiva", "Sorso 218", mech=BERE)
    oid = nuovo(client, master, nome="Fiala 218", impilabile=True)["id"]
    [pila] = dai_oggetto(client, master, oid, "pg", 1, 3)["ids"]
    with SessionLocal() as db:  # una pila che porta ancora un conto di cariche (ad esempio di un uso tolto)
        ist = db.get(OggettoIstanza, pila)
        ist.cariche_spese, ist.ricarica_s = 1, 30.0
        db.commit()
    comportamenti(client, master, oid, uso={"abilita_id": bere, "cariche": 2})
    mie = [x for x in istanze(client, master, "pg", 1) if x["oggetto_id"] == oid]
    assert [x["quantita"] for x in mie] == [1, 1, 1]
    assert [x["uso"]["cariche_istanza"]["disponibili"] for x in mie] == [2, 2, 2]
    with SessionLocal() as db:
        assert {(c.cariche_spese, c.ricarica_s) for c in db.scalars(
            select(OggettoIstanza).where(OggettoIstanza.oggetto_id == oid))} == {(0, None)}
    r = client.post(f"{PG}/1/oggetti/{pila}/usa", json={}, headers=master)
    assert r.status_code == 200, r.text


# ================================================================ la revisione 0056

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0056").module


def test_revision_0056_goes_back_and_forth(client, master, caplog):
    """La 0056 crea la tabella dello scudo speso; tornando indietro la toglie e gli scudi spesi tornano interi, con il
    registro; rieseguita non fa nulla."""
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0056", "0055")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    barriera = passiva_con(client, master, "Barriera 0056", "scudo")
    with SessionLocal() as db:
        ricariche.scrivi_spese(db, db.get(Character, 1), {barriera: 40})
        db.commit()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0055")
    assert "1 scudi di passive" in caplog.text
    with engine.connect() as conn:
        assert "passiva_spesa" not in inspect(conn).get_table_names()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0055"
    assert verifica(engine) == []
    with engine.connect() as conn:
        assert "passiva_spesa" in inspect(conn).get_table_names()
        with Operations.context(MigrationContext.configure(conn)):  # rieseguita: c'è già, nulla da fare
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
    assert _spesa(barriera) is None
