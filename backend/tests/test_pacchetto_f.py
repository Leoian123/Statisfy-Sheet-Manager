"""Pacchetto F: lo scudo di una passiva è uno solo, in scontro e fuori (D219); il danno di uno status senza autore fa
scattare solo «quando vieni colpito» (D220); «inizio turno» e «fine turno» solo in scontro (D221); fuori dagli
scontri un innesco cambia ogni risorsa e legge le statistiche di combattimento, uno status che è un tratto scatta e
agisce, e le righe degli inneschi tornano con «Il tempo passa» (D198, D202, D214); la revisione 0057."""
import logging

import pytest

from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config, rules
from app import engine as E
from app.db import SessionLocal, engine
from app.models import Character, TrattoScatto
from app.serialize import maxes_of, rules_input
from migrations.runner import _config, prepara, verifica
from test_d112_b import scontro
from test_d112_e import vincolata
from test_d113_d import passiva_con
from test_pacchetto_c import _hp, _imposta_hp, _passa
from test_pacchetto_d import _a_kelvin, _applica
from test_pacchetto_e import _innesco, _ricarica, _spesa
from test_passo7b import nuova
from test_status import sid

pytestmark = pytest.mark.usefixtures("senza_esempi")

SC = "/api/scontri"


def _risorse(client, master, pid=1) -> dict:
    return client.get(f"/api/characters/{pid}", headers=master).json()["resources"]


def _barriera(client, master, valore=100) -> int:
    """Kelvin riceve dal titolo «Protetto» uno scudo innato da `valore`, con la ricarica di un'ora."""
    barriera = passiva_con(client, master, "Barriera innata", "scudo", {"valore": 1, "unita": "ore"})
    _a_kelvin(client, master, "Protetto", vincolata(barriera, valore))
    return barriera


def _scontro(client, master) -> dict:
    r = client.post(SC, json={"pg_ids": [1]}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def _fine_turno(client, master, sc) -> dict:
    r = client.post(f"{SC}/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def _chiudi(client, master, sc) -> None:
    r = client.post(f"{SC}/{sc['id']}/chiudi", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text


# ================================================================ D219 — lo scudo è uno solo

def test_a_fight_starts_with_the_shield_left_and_saves_what_it_spends(client, master):
    """D219: lo scudo da 100 ha assorbito 30 di Veleno fuori. Lo scontro comincia con i 70 che restano: ogni morso
    del Veleno lo cala, e ciò che lo scontro ha speso resta speso anche dopo, fuori, finché non torna con la ricarica."""
    veleno = sid("Veleno")
    barriera = _barriera(client, master)
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=600, valore=10)
    _passa(client, master, 18)
    assert _spesa(barriera) == 30
    sc = _scontro(client, master)
    assert _spesa(barriera) == 40  # il Veleno morde all'inizio del primo turno: i 70 che restano assorbono
    sc = _fine_turno(client, master, sc)
    assert _spesa(barriera) == 50 and _hp(client, master) == 100
    _chiudi(client, master, sc)
    assert _spesa(barriera) == 50
    _passa(client, master, 6)
    assert _spesa(barriera) == 60 and _hp(client, master) == 100


def test_a_shield_exhausted_in_a_fight_comes_back_only_with_its_recharge(client, master):
    """D219: lo scudo da 25 ha assorbito 20 fuori; nello scontro il Veleno lo esaurisce (è un uso: parte la ricarica
    di un'ora, che resta al personaggio) e fuori dallo scontro non torna intero finché la ricarica non finisce."""
    veleno = sid("Veleno")
    barriera = _barriera(client, master, 25)
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=600, valore=10)
    _passa(client, master, 12)
    assert _spesa(barriera) == 20 and _hp(client, master) == 100
    sc = _scontro(client, master)  # il Veleno morde all'inizio del primo turno: 5 allo scudo, 5 alla vita
    assert _spesa(barriera) is None and _hp(client, master) == 95
    r = _ricarica(barriera)
    assert r is not None and r.lunga
    _chiudi(client, master, sc)
    _passa(client, master, 6)  # in ricarica: nessuno scudo
    assert _hp(client, master) == 85 and _spesa(barriera) is None


def test_undoing_a_fight_action_gives_back_the_shield_it_spent(client, master):
    """D219: «Annulla» riporta sui portatori lo stato di prima, anche lo scudo speso."""
    veleno = sid("Veleno")
    barriera = _barriera(client, master)
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=600, valore=10)
    sc = _scontro(client, master)
    prima = _spesa(barriera)
    assert prima == 10
    sc = _fine_turno(client, master, sc)
    assert _spesa(barriera) == 20
    r = client.post(f"{SC}/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    assert _spesa(barriera) == prima


# ================================================================ D220 — senza autore non si colpisce

def test_out_of_fights_a_status_without_author_does_not_fire_when_you_hit(client, master):
    """D220: il Veleno dato dal Master a mano non ha un autore. Il suo morso fa scattare «quando vieni colpito: cura
    3» del portatore, non il suo «quando colpisci: cura 5»: 2 turni × (−10 + 3)."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Duellante",
              vincolata(nuova(client, master, "passiva", "Sete di sangue", mech=_innesco("quando_colpisce", "cura", min=5))),
              vincolata(nuova(client, master, "passiva", "Carne viva", mech=_innesco("quando_colpito", "cura", min=3))))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=12, valore=10)
    _passa(client, master, 12)
    assert abs(_hp(client, master) - (100 - 2 * (10 - 3))) < 1e-6


def test_in_a_fight_a_status_whose_author_is_not_there_does_not_make_the_bearer_hit(client, master):
    """D220 in scontro: lo scatto di un Veleno il cui autore non è nello scontro non fa scattare il «quando colpisci»
    del portatore; quello del Veleno che il portatore si è messo da sé sì (l'autore è lui)."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Duellante",
              vincolata(nuova(client, master, "passiva", "Sete di sangue", mech=_innesco("quando_colpisce", "cura", min=5))))
    s = scontro()
    me = s["combattenti"]["p1"]
    ctx = E.Ctx(s, None, None)
    st = E.add_status(ctx, me, me, veleno, turni=5, valore=10)
    hp = me["hp"] = 1000
    st["fonte"] = "chi_non_c_e"
    E.scatto_status(ctx, me, st)
    E.drain(ctx)
    assert me["hp"] == hp - 10
    assert not any("Sete di sangue" in r["t"] for r in s["registro"])
    st["fonte"] = "p1"
    ctx = E.Ctx(s, None, None)
    E.scatto_status(ctx, me, st)
    E.drain(ctx)
    assert me["hp"] == hp - 10 - 10 + 5


def test_the_author_of_a_status_is_found_by_who_caused_it():
    """D220: l'autore è il combattente `fonte`; altrimenti il portatore che l'istanza ricorda come chi l'ha causata;
    il danno a turno di una passiva è del portatore; altrimenti non si sa."""
    a = E.combatant("a", "A", "alleati", 10)
    a["portatore"] = {"pg_id": 1}
    b = E.combatant("b", "B", "nemici", 10)
    b["portatore"] = {"pg_id": 2}
    s = E.new_state([a, b])
    assert E.autore_di(s, a, {"fonte": "b"}) is b
    assert E.autore_di(s, a, {"fonte": "", "usata_da_pg": 2}) is b
    assert E.autore_di(s, a, {"fonte": "", "usata_da_pg": 1}) is a
    assert E.autore_di(s, a, {"fonte": "", "usata_da": {"pg_id": 2}}) is b
    assert E.autore_di(s, a, {"fonte": "", "passiva": "voce:9"}) is a
    assert E.autore_di(s, a, {"fonte": ""}) is None
    assert E.autore_di(s, a, {"fonte": "x", "usata_da_pg": 3}) is None


def test_without_author_nobody_kills():
    """D222: se uno status di cui non si sa chi l'ha messo uccide il portatore, nessuno ha ucciso: non si accoda
    «uccide» e nessuno lo ricorda; «muore» sì."""
    a = E.combatant("a", "A", "alleati", 10)
    s = E.new_state([a, E.combatant("b", "B", "nemici", 10)])
    ctx = E.Ctx(s, None, None)
    a["hp"] = 0
    E.check_death(ctx, a, a, 10, autore=False)
    assert a["vivo"] is False
    assert "uccide" not in [e[0] for e in ctx.queue] and "muore" in [e[0] for e in ctx.queue]
    assert not any(x["ev"] == "uccide" for x in a.get("storico") or [])


# ================================================================ D221 — inizio e fine turno solo in scontro

def test_turn_start_and_turn_end_triggers_do_not_fire_when_time_passes_out_of_fights(client, master):
    """D221: fuori dagli scontri il tempo scorre a turni per i danni a turno, ma «a inizio turno: cura 5» e «a fine
    turno: cura 5» non scattano: 3 morsi del Veleno, nessuna cura."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Rigenerante",
              vincolata(nuova(client, master, "passiva", "Alba", mech=_innesco("inizio_turno", "cura", min=5))),
              vincolata(nuova(client, master, "passiva", "Tramonto", mech=_innesco("fine_turno", "cura", min=5))))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=18, valore=10)
    _passa(client, master, 18)
    assert _hp(client, master) == 70


# ================================================================ fuori dagli scontri: risorse, statistiche, tratti

def _innesco_mp(evento="quando_colpito", **formula) -> dict:
    return {"v": 1, "tipo": "passiva", "effetti": [{"trigger": {"evento": evento}, "bersaglio": {"lato": "se"},
                                                    "azione": {"op": "risorsa", "risorsa": "mp", "modo": "dai"},
                                                    "formula": {"base": "fissa", **formula}}]}


def test_out_of_fights_a_trigger_changes_every_resource_and_reads_the_combat_stats(client, master):
    """Pacchetto F (D202, D214; prima la scelta 3553): «quando vieni colpito: dai 4 MP × molt. magico» cambia gli MP
    del portatore a ogni morso del Veleno, con il molt. magico della sua scheda."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Fonte arcana",
              vincolata(nuova(client, master, "passiva", "Mana dal dolore", mech=_innesco_mp(min=4, molt="moltMag"))))
    with SessionLocal() as db:
        molt = rules.valori_scheda(rules_input(db.get(Character, 1)))[0]["moltMag"]
    _imposta_hp(client, master, 100)
    r = client.patch("/api/characters/1", json={"resources": {"mp": 0}}, headers=master)
    assert r.status_code == 200, r.text
    _applica(client, master, veleno, durata_s=12, valore=10)
    [p] = _passa(client, master, 12)
    atteso = p["recuperato"].get("mp", 0) + 2 * 4 * molt
    assert abs(_risorse(client, master)["mp"] - atteso) < 1e-6
    assert any("Mana dal dolore" in t for t in p["registro"])


def test_out_of_fights_a_trigger_reads_the_bearer_max_life(client, master):
    """Pacchetto F: la formula «5% della vita massima di chi ha l'abilità» legge il massimo della scheda (prima lo
    stato di lavoro non aveva un massimo: valeva 0)."""
    veleno = sid("Veleno")
    mech = {"v": 1, "tipo": "passiva", "effetti": [{"trigger": {"evento": "quando_colpito"}, "bersaglio": {"lato": "se"},
                                                    "azione": {"op": "cura"},
                                                    "formula": {"base": "pct_hp", "pct": 5, "di": "se", "quale": "max"}}]}
    _a_kelvin(client, master, "Tenace", vincolata(nuova(client, master, "passiva", "Carne che ricorda", mech=mech)))
    with SessionLocal() as db:
        mx = maxes_of(rules_input(db.get(Character, 1)))["hp"]
    _imposta_hp(client, master, 50)
    _applica(client, master, veleno, durata_s=6, valore=10)
    _passa(client, master, 6)
    assert abs(_hp(client, master) - min(mx, 50 - 10 + mx * 5 / 100)) < 1e-6


def test_a_status_held_as_a_trait_ticks_out_of_fights_however_time_is_split(client, master):
    """D48, D198, D202 per un tratto: il Veleno che il titolo «Maledetto» dà come tratto morde anche fuori dagli
    scontri, ogni 6 secondi finché si ha il titolo; i secondi dall'ultimo morso si contano fra un passaggio di tempo e
    l'altro (3 + 3 secondi = un morso), come per uno status perenne."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Maledetto", {"oggetto_id": veleno, "vincolata": True, "parametri": {"valore": 10}})
    _imposta_hp(client, master, 100)
    _passa(client, master, 18)
    assert _hp(client, master) == 70
    _passa(client, master, 3)
    assert _hp(client, master) == 70
    with SessionLocal() as db:
        [r] = db.scalars(select(TrattoScatto).where(TrattoScatto.pg_id == 1)).all()
        assert (r.status_id, r.scatto_s) == (veleno, 3)
    _passa(client, master, 3)
    assert _hp(client, master) == 60
    with SessionLocal() as db:
        assert db.scalars(select(TrattoScatto)).all() == []


def test_the_same_status_applied_to_who_has_it_as_a_trait_is_an_instance_of_its_own(client, master):
    """Pacchetto F: ora che lo stato di lavoro porta i tratti, lo stesso status applicato dal Master a chi lo ha come
    tratto nasce accanto al tratto, come prima (non si somma al tratto, che non ha una riga e lo perderebbe)."""
    from test_d4_d41_d131 import addosso
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Maledetto", {"oggetto_id": veleno, "vincolata": True, "parametri": {"valore": 10}})
    _applica(client, master, veleno, durata_s=60, valore=5)
    tratti = sorted((x["id"] is None, x["valore"]) for x in addosso(client, master, veleno))
    assert tratti == [(False, 5), (True, 10)]


def test_a_status_held_as_a_trait_acts_out_of_fights(client, master):
    """D202 per un tratto: «Invulnerabile» dato come tratto da un titolo ferma il morso del Veleno anche fuori dagli
    scontri, come in scontro."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Intoccabile", {"oggetto_id": sid("Invulnerabile"), "vincolata": True})
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=12, valore=10)
    _passa(client, master, 12)
    assert _hp(client, master) == 100


def test_the_trigger_lines_come_back_with_time_passing(client, master):
    """D214, pacchetto F: le righe che gli inneschi scrivono fuori dagli scontri tornano nella risposta di «Il tempo
    passa» (`registro`, per il Master) e nel registro della plancia con la fine turno sulla scheda."""
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Tenace", vincolata(nuova(client, master, "passiva", "Carne che si richiude",
                                                        mech=_innesco("quando_colpito", "cura", min=5))))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=600, valore=10)
    [p] = _passa(client, master, 12)
    assert sum("Carne che si richiude" in t and "si attiva" in t for t in p["registro"]) == 2
    r = client.post("/api/characters/1/combat/end-turn", headers=master)
    assert r.status_code == 200, r.text
    log = r.json()["combat"]["log"]
    assert any("Carne che si richiude" in str(x) for x in log)


# ================================================================ la revisione 0057

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0057").module


def test_revision_0057_goes_back_and_forth(client, master, caplog):
    """La 0057 crea la tabella dei secondi dall'ultimo scatto dei tratti; tornando indietro la toglie, con il registro;
    rieseguita non fa nulla."""
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0057", "0056")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    veleno = sid("Veleno")
    with SessionLocal() as db:
        db.add(TrattoScatto(pg_id=1, status_id=veleno, scatto_s=4))
        db.commit()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0056")
    assert "1 tratti" in caplog.text
    with engine.connect() as conn:
        assert "tratto_scatto" not in inspect(conn).get_table_names()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0056"
    assert verifica(engine) == []
    with engine.connect() as conn:
        assert "tratto_scatto" in inspect(conn).get_table_names()
        with Operations.context(MigrationContext.configure(conn)):  # rieseguita: c'è già, nulla da fare
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
