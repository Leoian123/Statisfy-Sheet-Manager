"""D96, D97, D98 (docs/migrazione/archivio/D96_D98.md; DECISIONI.md).

- D96: con più usi per ricarica, la ricarica parte al primo uso fatto quando gli usi sono tutti disponibili. Gli altri
  restano disponibili mentre scorre; alla fine tornano tutti. Vale sul tempo di gioco e sui turni di uno scontro.
- D97: la ricarica (e gli usi spesi) resta al personaggio anche se perde l'abilità, e continua a scorrere.
- D98: una specializzazione può portare il modificatore sugli usi per ricarica, se il Master la definisce così.
"""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import calcolo, config, rules
from app import engine as E
from app import mech as MECH
from app import modificatori as MOD
from app import ricariche as RIC
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F
from app.models import Character, Modificatore, Particolarita, PgAbilita, Ricarica
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_d61_d73 import riapprendi, usa
from test_d81 import applica as applica_status
from test_d81 import di as istanze_di
from test_d81 import nuovo_status as status_che_concede
from test_d81 import togli_status
from test_d84_d86 import DUE_TURNI, dardo_arcano, fine_turno, lista, passiva, ricariche_di, usi_mod
from test_engine import base_state
from test_passo7b import dai, imposta, nuova, scheda
from test_passo7c import azione, start
from test_passo8 import specializza
from test_status_istanze import chiudi, passa

pytestmark = pytest.mark.usefixtures("senza_esempi")
UN_GIORNO = {"valore": 1, "unita": "giorni"}
GIORNO = 86400
MINUTO = 60


def stato(client, h, iid) -> tuple:
    """Ciò che il pannello dice di un'abilità: (turni che mancano, secondi che mancano, usi per ricarica, usi fatti,
    usi disponibili)."""
    a = lista(client, h)[iid]
    return a["ricarica"], a["ricarica_secondi"], a["usi_per_ricarica"], a["usi_fatti"], a["usi_disponibili"]


def due_usi(client, master, abilita_id, nome="Doppio dardo") -> int:
    """Una passiva che porta a 2 gli usi per ricarica di quell'abilità, data al PG 1: l'id della sua definizione."""
    p = passiva(client, master, nome, [usi_mod(abilita_id)])["id"]
    dai(client, master, p)
    return p


def correggi(client, h, mods, atteso=200) -> dict:
    """Il Master corregge, nel catalogo, i modificatori dell'abilità passiva concessa dall'ultima specializzazione
    nata (D112: una specializzazione non ha righe sue)."""
    with SessionLocal() as db:
        aid = db.get(Particolarita, db.scalar(select(func.max(Particolarita.id)))).abilita_id
    r = client.patch(f"/api/abilita/{aid}", json={"modificatori": mods}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


RIDER = {"rider": [{"etichetta": "Vis", "effetto": EFF("danno", F("fissa", tipo="Vis", min=1))}]}


# ================================================================ D96: la ricarica parte dal primo uso

def test_d96_the_count_starts_the_cooldown_at_the_first_use_with_all_uses_available():
    # senza una ricarica in corso gli usi sono tutti disponibili, e il primo la fa partire
    assert calcolo.conta_uso(0, 2, False) == (1, True) and calcolo.conta_uso(None, None, False) == (1, True)
    assert calcolo.conta_uso(1, 2, True) == (2, False)                    # il secondo non la tocca
    assert calcolo.conta_uso(0, 1, False) == (1, True)                    # con un uso è la regola di sempre
    assert calcolo.conta_uso(5, 2, False) == (1, True)                    # un conto rimasto senza ricarica non vale
    assert [calcolo.usi_disponibili(n, 2, True) for n in (1, 2, 3)] == [1, 0, 0]
    assert calcolo.usi_disponibili(1, 2, False) == 2 == calcolo.usi_disponibili(None, 2, False)
    assert calcolo.usi_disponibili(1, 1, True) == 0 and calcolo.usi_disponibili(0, 1, False) == 1
    # una ricarica in corso senza un conto è di prima di D96: partiva a usi finiti
    assert calcolo.usi_spesi(0, 3, True) == 3 and calcolo.usi_disponibili(None, 3, True) == 0
    assert calcolo.usi_spesi(2, 3, True) == 2 and calcolo.usi_spesi(2, 3, False) == 0


def test_d96_two_uses_one_day_cast_at_midnight_and_at_2359_then_two_uses_at_midnight(client, master):
    """Il test di D96: 2 usi, ricarica di un giorno. Lancio alle 0:00 e alle 23:59; alle 0:00 del giorno dopo ci sono
    2 usi."""
    dardo = dardo_arcano(client, master, UN_GIORNO)
    d1 = dai(client, master, dardo)["id"]
    due_usi(client, master, dardo)
    assert stato(client, master, d1) == (0, 0, 2, 0, 2)
    r = usa(client, master, d1)                                           # le 0:00: la ricarica parte adesso
    assert any("uso 1 di 2, la ricarica parte" in x for x in r["eventi"])
    assert ricariche_di() == [(dardo, float(GIORNO), True, 1)]
    assert stato(client, master, d1) == (0, GIORNO, 2, 1, 1)              # scorre, e resta un uso: la scheda lo dice
    assert [(x["secondi"], x["usi"]) for x in r["character"]["combat"]["cooldowns"] if x.get("abilita_id") == dardo] == [(GIORNO, 1)]
    assert "Dardo Arcano" not in passa(client, master, GIORNO - MINUTO)[0]["pronte"]   # le 23:59
    assert stato(client, master, d1) == (0, MINUTO, 2, 1, 1)
    r = usa(client, master, d1)                                           # il secondo uso non tocca la ricarica
    assert any("uso 2 di 2 in questa ricarica" in x for x in r["eventi"])
    assert ricariche_di() == [(dardo, float(MINUTO), True, 2)]
    assert stato(client, master, d1) == (0, MINUTO, 2, 2, 0)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    assert "Dardo Arcano" in passa(client, master, MINUTO)[0]["pronte"]   # le 0:00 del giorno dopo
    assert ricariche_di() == [] and stato(client, master, d1) == (0, 0, 2, 0, 2)
    # l'effetto voluto: chi ha tenuto un uso fino alla fine ne concatena 2N − 1 = 3, senza limiti aggiunti
    usa(client, master, d1)
    usa(client, master, d1)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    assert ricariche_di() == [(dardo, float(GIORNO), True, 2)]


def test_d96_with_one_use_nothing_chains(client, master):
    dardo = dardo_arcano(client, master, UN_GIORNO)
    d1 = dai(client, master, dardo)["id"]
    r = usa(client, master, d1)
    assert not any("uso 1 di" in x for x in r["eventi"])                  # con un uso non c'è nulla da dire
    assert ricariche_di() == [(dardo, float(GIORNO), True, 1)] and stato(client, master, d1) == (0, GIORNO, 1, 1, 0)
    passa(client, master, GIORNO - MINUTO)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    passa(client, master, MINUTO)
    usa(client, master, d1)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    # gli usi salgono mentre la ricarica scorre: contano quelli di adesso meno quelli fatti, e la ricarica non cambia
    due_usi(client, master, dardo)
    assert stato(client, master, d1) == (0, GIORNO, 2, 1, 1)
    usa(client, master, d1)
    assert ricariche_di() == [(dardo, float(GIORNO), True, 2)]
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]


def test_d96_holds_for_a_cooldown_in_turns_on_the_sheet(client, master):
    dardo = dardo_arcano(client, master, DUE_TURNI)
    d1 = dai(client, master, dardo)["id"]
    d2 = riapprendi(client, master, d1)["id"]                             # un'altra istanza: stessa ricarica, stessi usi
    due_usi(client, master, dardo)
    usa(client, master, d1)
    assert ricariche_di() == [(dardo, 12.0, False, 1)] and stato(client, master, d2) == (2, 0, 2, 1, 1)
    fine_turno(client, master)
    usa(client, master, d2)                                               # mentre scorre, con l'altra istanza
    assert ricariche_di() == [(dardo, 6.0, False, 2)]
    for iid in (d1, d2):
        assert "è in ricarica" in usa(client, master, iid, atteso=422)["detail"]
    fine_turno(client, master)                                            # finita: tornano tutti e due
    assert ricariche_di() == [] and stato(client, master, d1) == (0, 0, 2, 0, 2)
    usa(client, master, d1)
    usa(client, master, d1)
    assert "è in ricarica" in usa(client, master, d1, atteso=422)["detail"]
    # gli usi scendono mentre la ricarica scorre (la passiva se ne va): nessuno resta bloccato oltre la ricarica
    fine_turno(client, master)
    fine_turno(client, master)
    usa(client, master, d1)
    passiva_iid = next(a["id"] for a in scheda(client, master)["abilita"] if a["nome"] == "Doppio dardo")
    assert client.delete(f"/api/abilita/istanze/{passiva_iid}", headers=master).status_code == 200
    assert stato(client, master, d1) == (2, 0, 1, 1, 0)
    assert "è in ricarica" in usa(client, master, d1, atteso=422)["detail"]
    fine_turno(client, master)
    fine_turno(client, master)
    assert stato(client, master, d1) == (0, 0, 1, 0, 1)


def test_d96_the_cooldown_service_never_restarts_nor_stretches_a_running_cooldown(client, master):
    dardo = dardo_arcano(client, master, UN_GIORNO)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        assert RIC.usa(db, pg, dardo, UN_GIORNO, 3) is True               # parte
        RIC.passa(db, pg, 1000)
        assert RIC.usa(db, pg, dardo, UN_GIORNO, 3) is False              # scorre: si conta soltanto
        assert RIC.usa(db, pg, dardo, {"valore": 5, "unita": "anni"}, 3) is False   # la meccanica cambiata non la allunga
        riga = db.scalar(select(Ricarica).where(Ricarica.pg_id == 1))
        assert (riga.secondi, riga.lunga, riga.usi) == (GIORNO - 1000, True, 3)
        assert RIC.usi_fatti(db, pg) == {dardo: 3}
        assert RIC.per_motore(db, pg) == ({}, {dardo: float(GIORNO - 1000)}, {dardo: 3})
        assert RIC.passa(db, pg, GIORNO) == ["Dardo Arcano"] and RIC.usi_fatti(db, pg) == {}
        assert RIC.usa(db, pg, dardo, None, 3) is False and db.scalar(select(func.count()).select_from(Ricarica)) == 0
        # una riga non esiste senza una ricarica che scorre
        RIC.imposta(db, pg, dardo, 0, usi=2)
        assert db.scalar(select(func.count()).select_from(Ricarica)) == 0
        db.rollback()


def _mech(cooldown: dict) -> dict:
    return MECH.dump(MECH.parse({"v": 1, "tipo": "skill", "tiro_colpire": False, "cooldown": cooldown,
                                 "effetti": [EFF("danno", F("fissa", tipo="fisico", min=1))]})[0])


def _due(abilita_id: int) -> dict:
    """Il modificatore di una passiva che dà un uso in più, come arriva al motore con l'abilità."""
    return {"mods": [{"tipo": "somma", "valore": 1, "effetto": "permanente", "ordine": ["", 0], "bersaglio_tipo": "usi_ricarica",
                      "abilita_id": abilita_id, "origine": {"tipo": "abilita", "nome": "Doppio"}}]}


def _agisci(s, chiave="ist:9"):
    return E.act(s, {"attore": "p1", "abilita": chiave, "bersagli": ["n1"], "forza": True})


def _pubblica(s, chiave="ist:9") -> tuple:
    a = next(x for x in E.public(s)["combattenti"]["p1"]["abilita"] if x["id"] == chiave)
    return a.get("usi_per_ricarica"), a.get("usi_disponibili")


def test_d96_in_a_fight_the_turn_cooldown_starts_at_the_first_use_and_the_others_stay():
    ab = {"id": "ist:9", "istanza_id": 9, "abilita_id": 40, "nome": "Fendente", "grado": 1, "efficacia": 1,
          "mech": _mech(DUE_TURNI), "usi_ricarica": _due(40)}
    libera = {"id": "ist:8", "istanza_id": 8, "abilita_id": 41, "nome": "Pugno", "grado": 1, "efficacia": 1,
              "mech": _mech({})}
    s = base_state([ab, libera])
    p1 = s["combattenti"]["p1"]
    assert _pubblica(s) == (2, 2) and _pubblica(s, "ist:8") == (None, None)   # senza ricarica non si contano usi
    _agisci(s)
    assert p1["cooldown"] == {"voce:40": 3} and p1["usi_ricarica"] == {"voce:40": 1} and _pubblica(s) == (2, 1)
    E.end_turn_of(E.Ctx(s, None, None), p1)
    _agisci(s)                                                            # mentre scorre: la ricarica non cambia
    assert p1["cooldown"] == {"voce:40": 2} and p1["usi_ricarica"] == {"voce:40": 2} and _pubblica(s) == (2, 0)
    with pytest.raises(E.EngineError, match=r"è in ricarica \(2 turni\)"):
        _agisci(s)
    E.end_turn_of(E.Ctx(s, None, None), p1)
    E.end_turn_of(E.Ctx(s, None, None), p1)                               # finita: il conto sparisce con lei
    assert p1["cooldown"] == {} and p1["usi_ricarica"] == {} and _pubblica(s) == (2, 2)
    _agisci(s)
    _agisci(s)
    with pytest.raises(E.EngineError, match="è in ricarica"):
        _agisci(s)
    _agisci(s, "ist:8")
    assert "voce:41" not in p1["usi_ricarica"]
    # una ricarica in corso senza un conto (uno scontro salvato prima di D96) vale come usi finiti
    p1["usi_ricarica"] = {}
    assert _pubblica(s) == (2, 0)
    with pytest.raises(E.EngineError, match="è in ricarica"):
        _agisci(s)
    # un conto rimasto senza ricarica non vale: il primo uso la fa partire e lo riscrive
    p1["cooldown"], p1["usi_ricarica"] = {}, {"voce:40": 2}
    assert _pubblica(s) == (2, 2)
    _agisci(s)
    assert p1["cooldown"] == {"voce:40": 3} and p1["usi_ricarica"] == {"voce:40": 1}


def test_d96_in_a_fight_with_one_use_the_engine_behaves_as_before():
    ab = {"id": "ist:9", "istanza_id": 9, "abilita_id": 40, "nome": "Fendente", "grado": 1, "efficacia": 1,
          "mech": _mech(DUE_TURNI)}
    s = base_state([ab])
    p1 = s["combattenti"]["p1"]
    eventi = _agisci(s).get("eventi") or []
    assert not any("uso 1 di" in str(e.get("t")) for e in eventi)
    assert p1["cooldown"] == {"voce:40": 3} and _pubblica(s) == (1, 0)
    with pytest.raises(E.EngineError, match="è in ricarica"):
        _agisci(s)


def test_d96_a_long_cooldown_enters_and_leaves_a_fight_with_its_uses(client, master):
    raro = dardo_arcano(client, master, {"valore": 2, "unita": "mesi"}, "Colpo Raro")
    r1 = dai(client, master, raro)["id"]
    due_usi(client, master, raro, "Due colpi rari")
    sc = start(client, master)
    sc = azione(client, master, sc, f"ist:{r1}")                          # il primo uso: la ricarica parte nello scontro
    p1 = sc["state"]["combattenti"]["p1"]
    assert p1["ricarica_lunga"] == {f"voce:{raro}": 60 * GIORNO} and p1["usi_ricarica"] == {f"voce:{raro}": 1}
    ab = next(a for a in p1["abilita"] if a["id"] == f"ist:{r1}")
    assert (ab["usi_per_ricarica"], ab["usi_disponibili"]) == (2, 1)
    assert ricariche_di() == [(raro, 60.0 * GIORNO, True, 1)]             # chi salva lo scontro la riporta con il conto
    assert stato(client, master, r1) == (0, 60 * GIORNO, 2, 1, 1)         # e la scheda lo dice
    chiudi(client, master, sc)
    # un nuovo scontro la ritrova com'è: resta un uso, poi è ferma
    sc2 = start(client, master, pg_ids=(1,))
    p1 = sc2["state"]["combattenti"]["p1"]
    assert p1["ricarica_lunga"] == {f"voce:{raro}": 60 * GIORNO} and p1["usi_ricarica"] == {f"voce:{raro}": 1}
    sc2 = azione(client, master, sc2, f"ist:{r1}")
    assert sc2["state"]["combattenti"]["p1"]["usi_ricarica"] == {f"voce:{raro}": 2}
    assert ricariche_di() == [(raro, 60.0 * GIORNO, True, 2)]
    assert "manca ancora 2 mesi" in azione(client, master, sc2, f"ist:{r1}", atteso=422)["detail"]
    assert "manca ancora 2 mesi" in usa(client, master, r1, atteso=422)["detail"]     # anche dalla scheda


# ================================================================ D97: la ricarica resta al personaggio

def test_d97_a_cooldown_survives_losing_the_status_that_grants_the_ability(client, master):
    """Il test di D97: abilità concessa da uno status, ricarica di un giorno. Usata, status tolto e riapplicato subito
    → ancora in ricarica. Riapplicato dopo più di un giorno → pronta."""
    dardo = dardo_arcano(client, master, UN_GIORNO)
    sid = status_che_concede(client, master, "Possessione",
                             concessioni=[{"oggetto_id": dardo, "vincolata": True, "parametri": {"grado": 3}}])["id"]
    istanza = applica_status(client, master, sid, perenne=True)
    concessa = istanze_di(client, master, dardo)["concessa"]["id"]
    usa(client, master, concessa)
    assert ricariche_di() == [(dardo, float(GIORNO), True, 1)]
    togli_status(client, master, istanza)                                 # l'abilità non c'è più; la ricarica sì
    assert istanze_di(client, master, dardo)["concessa"] is None
    assert ricariche_di() == [(dardo, float(GIORNO), True, 1)]
    assert [x for x in scheda(client, master)["combat"]["cooldowns"] if x.get("abilita_id") == dardo] == []
    istanza = applica_status(client, master, sid, perenne=True)           # riapplicato subito: ancora in ricarica
    concessa = istanze_di(client, master, dardo)["concessa"]["id"]
    assert stato(client, master, concessa) == (0, GIORNO, 1, 1, 0)
    assert "manca ancora 1 giorno" in usa(client, master, concessa, atteso=422)["detail"]
    togli_status(client, master, istanza)
    passa(client, master, GIORNO // 2)                                    # scorre anche mentre non la ha
    assert ricariche_di() == [(dardo, GIORNO / 2, True, 1)]
    istanza = applica_status(client, master, sid, perenne=True)           # togliere e riapplicare non la accorcia
    concessa = istanze_di(client, master, dardo)["concessa"]["id"]
    assert stato(client, master, concessa) == (0, GIORNO // 2, 1, 1, 0)
    togli_status(client, master, istanza)
    passa(client, master, GIORNO // 2 + MINUTO)                           # in tutto più di un giorno
    assert ricariche_di() == []
    applica_status(client, master, sid, perenne=True)
    concessa = istanze_di(client, master, dardo)["concessa"]["id"]
    assert stato(client, master, concessa) == (0, 0, 1, 0, 1)
    usa(client, master, concessa)                                         # pronta


def test_d97_the_spent_uses_stay_too(client, master):
    dardo = dardo_arcano(client, master, UN_GIORNO)
    due_usi(client, master, dardo)
    sid = status_che_concede(client, master, "Possessione",
                             concessioni=[{"oggetto_id": dardo, "vincolata": True, "parametri": {"grado": 3}}])["id"]
    istanza = applica_status(client, master, sid, perenne=True)
    usa(client, master, istanze_di(client, master, dardo)["concessa"]["id"])
    togli_status(client, master, istanza)
    passa(client, master, 3600)
    applica_status(client, master, sid, perenne=True)
    concessa = istanze_di(client, master, dardo)["concessa"]["id"]
    assert stato(client, master, concessa) == (0, GIORNO - 3600, 2, 1, 1)  # l'uso speso è rimasto speso
    usa(client, master, concessa)
    assert "manca ancora" in usa(client, master, concessa, atteso=422)["detail"]


def test_d97_in_a_fight_cooldown_and_uses_stay_with_the_fighter_who_loses_the_ability():
    ab = {"id": "ist:9", "istanza_id": 9, "abilita_id": 40, "nome": "Fendente", "grado": 1, "efficacia": 1,
          "mech": _mech(DUE_TURNI), "usi_ricarica": _due(40)}
    lunga = {"id": "ist:7", "istanza_id": 7, "abilita_id": 42, "nome": "Colpo Raro", "grado": 1, "efficacia": 1,
             "mech": _mech(UN_GIORNO), "usi_ricarica": _due(42)}
    s = base_state([ab, lunga])
    p1 = s["combattenti"]["p1"]
    _agisci(s)
    _agisci(s, "ist:7")
    assert E.usi_lunghi(p1) == {"voce:42": 1}                             # solo le ricariche lunghe tornano al personaggio
    tolte, p1["abilita"] = p1["abilita"], []                              # la fonte se ne va: le abilità spariscono
    E.end_turn_of(E.Ctx(s, None, None), p1)                               # il tempo passa lo stesso
    assert p1["cooldown"] == {"voce:40": 2} and p1["usi_ricarica"] == {"voce:40": 1, "voce:42": 1}
    assert p1["ricarica_lunga"] == {"voce:42": GIORNO - rules.TURNO_SECONDI}
    assert E.usi_lunghi(p1) == {"voce:42": 1}                             # chi salva lo scontro li riporta comunque
    p1["abilita"] = tolte                                                 # la fonte torna: tutto è dov'era
    assert _pubblica(s) == (2, 1) and _pubblica(s, "ist:7") == (2, 1)
    _agisci(s)
    _agisci(s, "ist:7")
    for chiave in ("ist:9", "ist:7"):
        with pytest.raises(E.EngineError, match="è in ricarica"):
            _agisci(s, chiave)


def test_d97_saving_a_fight_brings_back_a_long_cooldown_of_a_lost_ability(client, master):
    dardo = dardo_arcano(client, master, UN_GIORNO)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        assert db.scalar(select(func.count()).select_from(PgAbilita).where(PgAbilita.pg_id == 1, PgAbilita.abilita_id == dardo)) == 0
        RIC.dallo_scontro(db, pg, {dardo: 500.0}, {dardo: 2})            # il PG non la possiede: la riga nasce lo stesso
        riga = db.scalar(select(Ricarica).where(Ricarica.pg_id == 1))
        assert (riga.abilita_id, riga.secondi, riga.lunga, riga.usi) == (dardo, 500.0, True, 2)
        assert RIC.di(db, pg) == []                                       # non si mostra finché non la possiede
        RIC.dallo_scontro(db, pg, {dardo: 0.0}, {})                       # finita durante lo scontro
        assert db.scalar(select(func.count()).select_from(Ricarica)) == 0
        db.rollback()


# ================================================================ D98: una specializzazione e gli usi per ricarica

def test_d98_two_mastered_instances_give_one_use_and_a_specialization_can_declare_two(client, master):
    """Il test di D98: due istanze di Dardo Arcano a X senza modificatori → 1 uso; una specializzazione con «usi per
    ricarica = 2» → 2 usi."""
    dardo = dardo_arcano(client, master, DUE_TURNI)
    d1 = dai(client, master, dardo, grado=10)["id"]
    # la prima chiude il ciclo con una specializzazione senza quel modificatore: di per sé non aumenta gli usi
    specializza(client, master, d1, [], mech=RIDER)
    d2 = riapprendi(client, master, d1)["id"]
    imposta(client, master, d2, grado=10)                                 # due istanze a X, nessun modificatore
    # D100: due istanze a X sono un nodo solo, «Dardo Arcano XX», con i suoi due percorsi
    [nodo] = istanze_di(client, master, dardo)["sue"]
    assert d1 != d2 and (nodo["id"], nodo["grado_nodo"], [g["id"] for g in nodo["percorsi"]]) == (d1, 20, [d1, d2])
    d3 = riapprendi(client, master, d1)["id"]                             # e una terza, ancora in apprendimento
    assert stato(client, master, d1) == stato(client, master, d3) == (0, 0, 1, 0, 1)
    usa(client, master, d1)
    for iid in (d1, d2, d3):                                              # né il nodo, né il suo secondo percorso, né la terza
        assert "è in ricarica" in usa(client, master, iid, atteso=422)["detail"]
    fine_turno(client, master)
    fine_turno(client, master)
    # il Master definisce la specializzazione della seconda (il percorso appena fuso) con «usi per ricarica = 2»
    r = specializza(client, master, d2, [usi_mod(dardo, 2, "imposta")])
    assert "Usi per ricarica di «Dardo Arcano» = 2" in str(r)
    assert stato(client, master, d1) == stato(client, master, d3) == (0, 0, 2, 0, 2)
    usa(client, master, d1)
    usa(client, master, d2)                                               # chi indica il percorso usa il nodo
    for iid in (d1, d2, d3):
        assert "è in ricarica" in usa(client, master, iid, atteso=422)["detail"]
    assert ricariche_di() == [(dardo, 12.0, False, 2)]
    # nello scontro vale lo stesso: il modificatore arriva al motore con l'abilità
    fine_turno(client, master)
    fine_turno(client, master)
    sc = start(client, master, pg_ids=(1,))
    ab = next(a for a in sc["state"]["combattenti"]["p1"]["abilita"] if a["id"] == f"ist:{d1}")
    assert (ab["usi_per_ricarica"], ab["usi_disponibili"]) == (2, 2)
    assert f"ist:{d2}" not in {a["id"] for a in sc["state"]["combattenti"]["p1"]["abilita"]}   # il percorso fuso non è una voce
    sc = azione(client, master, sc, f"ist:{d1}")
    sc = azione(client, master, sc, f"ist:{d3}")
    assert "è in ricarica" in azione(client, master, sc, f"ist:{d1}", atteso=422)["detail"]


def test_d98_d100_the_uses_of_a_specialization_count_only_under_its_node(client, master):
    """D98 con D100: gli usi per ricarica dati da una specializzazione valgono se l'abilità indicata è il suo nodo o
    un suo discendente. Per un ramo fratello, per la madre e per un altro albero tacciono."""
    colpo = _mech(DUE_TURNI)
    spada = nuova(client, master, "skill", "Spada", mech=colpo)
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada, mech=colpo)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada, mech=colpo)
    s = dai(client, master, spada, grado=10)["id"]
    i = dai(client, master, iaido, grado=10)["id"]
    f = dai(client, master, scherma)["id"]
    usi = lambda: tuple(stato(client, master, x)[2] for x in (s, i, f))  # noqa: E731
    # D112: la specializzazione di Iaido concede una passiva «usando Iaido» con gli usi di Iaido, del ramo fratello e
    # della madre. Nulla è rifiutato; gli usi di un'abilità si leggono usandola, e usando Scherma o Spada la
    # condizione «usando Iaido» è falsa: quelle due righe non contano
    assert usi() == (1, 1, 1)
    specializza(client, master, i, [usi_mod(iaido, 2, "imposta"), usi_mod(scherma, 2, "imposta"), usi_mod(spada, 2, "imposta")])
    [sp] = istanze_di(client, master, iaido)["sue"][0]["specializzazioni"]
    assert sp["abilita"]["vale_usando"] == {"id": iaido, "nome": "Spada: Iaido"} and len(sp["modificatori"]) == 3
    assert usi() == (1, 2, 1)
    # la specializzazione della Spada: un discendente sta sotto il suo nodo → vale
    specializza(client, master, s, [usi_mod(scherma, 3, "imposta")])
    assert usi() == (1, 2, 3)
    # il motore dice lo stesso
    sc = start(client, master, pg_ids=(1,))
    per = {a["istanza_id"]: a["usi_per_ricarica"] for a in sc["state"]["combattenti"]["p1"]["abilita"] if str(a["id"]).startswith("ist:")}
    assert per == {s: 1, i: 2, f: 3}


def test_d98_the_same_rules_hold_for_a_specialization_as_for_any_passive(client, master):
    dardo = dardo_arcano(client, master, DUE_TURNI)
    altro = dardo_arcano(client, master, DUE_TURNI, "Dardo di Ghiaccio")
    iid = dai(client, master, dardo, grado=10)["id"]
    a2 = dai(client, master, altro)["id"]
    # l'abilità è obbligatoria, è del catalogo, e gli usi sono almeno uno: come per una passiva del catalogo (una
    # passiva indicata è ammessa: D113 §13.1, tests/test_d84_d86.py)
    assert specializza(client, master, iid, [{"bersaglio_tipo": "usi_ricarica", "tipo": "somma", "valore": 1}], atteso=422)
    assert "almeno 1" in specializza(client, master, iid, [usi_mod(dardo, 0, "imposta")], atteso=422)["detail"]
    buona = passiva(client, master, "Mano lesta", [usi_mod(dardo)])["id"]
    assert "del catalogo" in specializza(client, master, iid, [usi_mod(10 ** 6)], atteso=422)["detail"]
    # la passiva concessa vale «usando Dardo Arcano»: gli usi di un'altra abilità, scritti lì, non contano (D112)
    specializza(client, master, iid, [usi_mod(dardo, 2), usi_mod(altro, 2)])
    assert stato(client, master, a2)[2] == 1 and stato(client, master, iid)[2] == 3
    # si somma alle altre fonti con le regole di sempre (D17)
    dai(client, master, buona)
    assert "almeno 1" in correggi(client, master, [usi_mod(dardo, 0, "imposta")], atteso=422)["detail"]
    correggi(client, master, [usi_mod(dardo, 3, "imposta")])
    assert stato(client, master, iid)[2] == 4                             # imposta 3, poi la somma della passiva
    # una richiesta di specializzazione tiene l'abilità scelta fino alla decisione del Master
    with SessionLocal() as db:
        r = db.get(PgAbilita, iid)
        assert r is not None and MOD.valide_per_nuova(db, [usi_mod(dardo, 2, "imposta")]) == [
            {"id": None, "bersaglio_tipo": "usi_ricarica", "abilita_id": dardo, "statistica_id": None, "risorsa_id": None,
             "status_id": None, "derivata": None, "parametro": None, "tipo": "imposta", "valore": 2.0}]
        # il database dice lo stesso: sull'abilità concessa la riga è accettata, senza abilità indicata no
        pid = db.get(Particolarita, db.scalar(select(func.max(Particolarita.id)))).abilita_id

        def rifiutata(**campi) -> bool:
            db.add(Modificatore(**{"tipo": "aumenta", "valore": 1, "bersaglio_tipo": "usi_ricarica", **campi}))
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                return True
            db.rollback()
            return False
        assert not rifiutata(voce_id=pid, abilita_id=dardo)
        assert rifiutata(voce_id=pid) and rifiutata(voce_id=pid, abilita_id=dardo, derivata="evasione")


# ================================================================ la revisione 0029

FILE_REVISIONE = "0029_ricariche_d96_d98.py"


def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0029").module


def _vincolo(conn) -> str:
    return " ".join(str(next(c["sqltext"] for c in inspect(conn).get_check_constraints("modificatore")
                             if c["name"] == "ck_modificatore_bersaglio")).split())


def test_revision_0029_constants_equal_the_app(client):
    rev = revisione()
    from app import models
    assert rev.revision == "0029"
    # D112 (revisione 0032) aggiunge in coda due bersagli, `costo` e `intensita_status`: questa revisione conosce gli altri
    assert rev.BERSAGLI == models._BERSAGLI_MODIFICATORE[:5] == calcolo.BERSAGLI[:5] and rev.USI_RICARICA == calcolo.USI_RICARICA
    assert models._BERSAGLI_MODIFICATORE[5:] == calcolo.BERSAGLI[5:] == ("costo", "intensita_status", "contributo")  # D113: + `contributo` (0037)
    assert models._BERSAGLIO_COERENTE.startswith(rev.BERSAGLIO_COERENTE + " OR ")   # la 0032 aggiunge due casi in coda
    prima = ScriptDirectory.from_config(_config()).get_revision("0025").module
    assert rev.BERSAGLIO_COERENTE_PRIMA == prima.BERSAGLIO_COERENTE
    assert rev.SOLO_VOCE in rev.BERSAGLIO_COERENTE_PRIMA and rev.SOLO_VOCE not in rev.BERSAGLIO_COERENTE


def test_revision_0029_back_and_forth(client, master):
    rev = revisione()
    dardo = dardo_arcano(client, master, UN_GIORNO)
    d1 = dai(client, master, dardo, grado=10)["id"]
    doppio = passiva(client, master, "Doppio dardo", [usi_mod(dardo)])["id"]
    concessa = specializza(client, master, d1, [usi_mod(dardo, 2, "imposta")])["abilita_id"]
    usa(client, master, d1)                                               # la ricarica scorre, con un uso di due
    assert ricariche_di() == [(dardo, float(GIORNO), True, 1)]
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    tabella = rev._riflessa(engine.connect(), "ricarica")
    with engine.begin() as conn:
        # il vincolo torna quello di prima. D112: il modificatore non è più della specializzazione ma della passiva
        # che lei concede, quindi resta, come quello di ogni passiva
        assert rev.solo_voce(conn) and rev.SOLO_VOCE in _vincolo(conn)
        assert sorted(conn.execute(select(rev.modificatore.c.voce_id, rev.modificatore.c.particolarita_id)
                                   .where(rev.modificatore.c.bersaglio_tipo == "usi_ricarica")).all()) == \
            sorted([(doppio, None), (concessa, None)])
        # la ricarica in corso resta, e per il programma di prima blocca: il conto torna a zero
        assert conn.execute(select(rev.ricarica.c.secondi, rev.ricarica.c.usi)).all() == [(float(GIORNO), 0)]
        # un conto di prima di D96: usi contati di una ricarica mai partita
        conn.execute(tabella.insert().values(pg_id=2, abilita_id=dardo, secondi=0, lunga=True, usi=1))
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    # in avanti: il conto senza ricarica si toglie; la ricarica in corso senza conto vale come usi finiti
    assert ricariche_di() == [(dardo, float(GIORNO), True, 0)] and ricariche_di(2) == []
    # D112: gli usi per ricarica restano 2, perché la riga è dell'abilità passiva concessa e non si è persa
    assert stato(client, master, d1) == (0, GIORNO, 2, 2, 0)
    assert "manca ancora" in usa(client, master, d1, atteso=422)["detail"]
    with engine.connect() as conn:
        assert not rev.solo_voce(conn) and "voce_id" not in _vincolo(conn).split("usi_ricarica")[1]
    # rieseguita non cambia nulla
    with engine.begin() as conn:
        righe = conn.execute(select(rev.modificatore.c.id, rev.modificatore.c.bersaglio_tipo)).all()
    engine.dispose()
    with engine.connect() as conn:
        command.stamp(_config(conn), rev.down_revision)
    with engine.connect() as conn:
        command.upgrade(_config(conn), "head")
    engine.dispose()
    assert verifica(engine) == [] and ricariche_di() == [(dardo, float(GIORNO), True, 0)]
    with engine.begin() as conn:
        assert conn.execute(select(rev.modificatore.c.id, rev.modificatore.c.bersaglio_tipo)).all() == righe
    # il programma funziona: la specializzazione può di nuovo dichiarare gli usi
    correggi(client, master, [usi_mod(dardo, 2, "imposta")])
    dai(client, master, doppio)
    assert stato(client, master, d1)[2] == 3


def test_revision_0029_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    rev = revisione()
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        # all'ultima revisione il vincolo è quello della 0029 più i due casi che la 0032 aggiunge in coda (D112)
        assert not rev.solo_voce(c) and _vincolo(c).startswith(" ".join(rev.BERSAGLIO_COERENTE.split()) + " OR ")
    assert verifica(eng) == []
    assert prepara(url, copia=False)["a"] == ultima_revisione() and verifica(eng) == []   # rieseguita
    with eng.connect() as c:
        command.downgrade(_config(c), rev.down_revision)
    with eng.connect() as c:
        assert rev.solo_voce(c) and _vincolo(c) == " ".join(rev.BERSAGLIO_COERENTE_PRIMA.split())
    with eng.connect() as c:
        command.downgrade(_config(c), rev.down_revision)                  # indietro due volte: nulla da fare
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    with eng.connect() as c:
        assert not rev.solo_voce(c)
    assert verifica(eng) == []
    eng.dispose()


def test_revision_0029_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / FILE_REVISIONE).read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo
