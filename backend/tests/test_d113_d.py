"""D113–D119, pacchetto D, fase 1 (docs/migrazione/PIANO_D113.md §8.2, §8.3, §9, §12, §13.1; docs/migrazione/D113_D.md).

- D117: il Bonus Fortuna di chi agisce entra nel tiro per colpire (senza tetto) e nel tiro del critico (tetto del 75%
  come ultimo passo), con il suo segno; per una creatura nulla cambia;
- §13.1 (al posto della scelta 2411): consumare lo scudo o il salvavita di una passiva è un uso della passiva, che si
  ricarica come dice la sua meccanica; senza ricarica torna intero subito;
- §8: «alla scadenza applica», scritto sul contratto `def["alla_scadenza"] = {status_id, secondi}` (la fase 2 lo
  riempie dalle colonne nuove di `status`): qui la definizione si scrive a mano;
- D114: uno status potenziato resta com'è nato."""
import random

import pytest

from app import engine as E
from app import status as ST
from app import status_istanze as SI
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character
from app.routers.scontri import pg_combatant, push
from conftest import status_seed
from test_d112_b import c, incantesimo, lancia, morde, per_motore, scontro
from test_d112_c import sid
from test_d112_e import nuovo_status, vincolata
from test_passo7b import nuova
from test_passo8 import imposta_stat, pg_id
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo

pytestmark = pytest.mark.usefixtures("senza_esempi")

COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=100)), tipo="attacco", mp=0)                # con il tiro per colpire
SICURO = M(EFF("danno", F("fissa", tipo="fisico", min=100)), tipo="attacco", mp=0, tiro_colpire=False)
COLPO_CRITICO = M(EFF("danno", F("fissa", tipo="fisico", min=100), critico=10), tipo="attacco", mp=0, tiro_colpire=False)


# ================================================================ D117: il Bonus Fortuna nei tiri di chi agisce

def duello(fortuna: float = 0, critico: float = 0, tetto: float | None = 75, **altro) -> dict:
    """Uno scontro senza database: chi agisce ha precisione 60, il bersaglio evasione 10 (soglia di base 50)."""
    def ab(nome, mech):
        return {"nome": nome, "grado": 5, "efficacia": 5, "mech": mech}
    io = E.combatant("p1", "Dante", "alleati", 1000, stat_vals={"precisione": 60, "critico": critico, "iniziativa": 50,
                                                                 "bonusFortuna": fortuna, **altro},
                     abilita=[ab("Colpo", COLPO), ab("Colpo sicuro", SICURO), ab("Colpo mirato", COLPO_CRITICO)])
    if tetto is not None:
        io["tetti"] = {"critico": tetto}
    lupo = E.combatant("n1", "Lupo", "nemici", 100000, stat_vals={"evasione": 10, "iniziativa": 1})
    s = E.new_state([io, lupo], status=status_seed())
    E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:n1": 1})
    return s


def colpisce(s, tiro: int, abilita="Colpo") -> bool:
    prima = s["combattenti"]["n1"]["hp"]
    E.act(s, {"attore": "p1", "abilita": abilita, "bersagli": ["n1"], "forza": True}, random.Random(1),
          tiri={"colpo:n1": tiro}, reactions=False)
    return s["combattenti"]["n1"]["hp"] < prima


def soglia_critico(s, abilita="Colpo sicuro") -> int:
    r = E.act(s, {"attore": "p1", "abilita": abilita, "bersagli": ["n1"], "forza": True}, random.Random(1),
              reactions=False)
    [x] = [q for q in r["richieste"] if q["key"].startswith("crit:")]
    return x["soglia"]


@pytest.mark.parametrize(("fortuna", "tiro", "colpito"), [
    (0, 50, True), (0, 51, False),                   # soglia di base 50
    (30.2, 80, True), (30.2, 81, False),             # con il titolo: +30,2
    (1510, 100, True),                               # «All In»: colpisce sempre, nessun tetto dopo la somma
    (-1510, 1, False),                               # «Sfortuna»: non colpisce mai
])
def test_d117_the_luck_bonus_joins_the_actors_hit_roll(fortuna, tiro, colpito):
    s = duello(fortuna)
    assert colpisce(s, tiro) is colpito
    passi = E.act(s, {"attore": "p1", "abilita": "Colpo", "bersagli": ["n1"], "forza": True}, random.Random(1),
                  reactions=False)["passi"]
    assert bool([p for p in passi if "Bonus Fortuna" in p]) is bool(fortuna)


def test_d117_the_crit_roll_gets_the_luck_bonus_and_stops_at_the_cap():
    assert soglia_critico(duello(0, critico=8.475)) == 8                         # come prima
    assert soglia_critico(duello(30.2, critico=8.475)) == 39                     # 38,675
    assert soglia_critico(duello(1510, critico=8.475)) == 75                     # «All In»: 75, non 1518,475
    assert soglia_critico(duello(-1510, critico=8.475)) == 0                     # «Sfortuna»: con il segno
    # il bonus al critico di un effetto sta anche lui sotto il tetto (D69: il tetto è l'ultimo passo)
    assert soglia_critico(duello(0, critico=70), "Colpo mirato") == 75           # +10% critico: 75, non 80
    assert soglia_critico(duello(0, critico=70, tetto=None), "Colpo mirato") == 80  # senza tetto (una creatura)


def test_d117_a_creature_without_luck_does_not_change():
    lupo = E.combatant("n9", "Lupo", "nemici", 100)
    assert "bonusFortuna" not in lupo["stat"] and E.stat(lupo, "bonusFortuna") == 0  # 0 per chi non lo porta (2560)
    s = duello(0)
    s["combattenti"]["p1"]["stat"].pop("bonusFortuna")                           # uno stato salvato prima di D117
    assert colpisce(s, 50) and not colpisce(s, 51)


def test_d117_a_character_brings_the_luck_bonus_of_the_sheet_into_combat(client, master):
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "LCK", 1510)
    with SessionLocal() as db:
        cb = pg_combatant(db.get(Character, did))
    assert cb["stat"]["bonusFortuna"] == pytest.approx(15.1)                     # Fortuna / 100, com'è sulla scheda


# ================================================================ §13.1: scudo e salvavita di una passiva

def passiva_con(client, master, nome, flag, cooldown=None, **campi) -> int:
    mech = {"v": 1, "tipo": "passiva", "effetti": [], **({"cooldown": cooldown} if cooldown else {})}
    return nuova(client, master, "passiva", nome, flags=[flag], mech=mech, **campi)


def scudi(s) -> list[float]:
    return [x["valore"] for x in E.statuses(c(s), "scudo")]


def test_a_shield_with_a_3_turn_cooldown_comes_back_after_its_cooldown(client, master):
    barriera = passiva_con(client, master, "Barriera innata", "scudo", {"valore": 3, "unita": "turni"})
    dai_titolo(client, master, 1, titolo(client, master, "Protetto", concessioni=[vincolata(barriera, 150)])["id"])
    s = scontro()
    assert scudi(s) == [150]
    morde(s)
    assert c(s)["hp"] == 2000 and scudi(s) == [50]                               # assorbe 100
    morde(s)
    assert c(s)["hp"] == 1950 and scudi(s) == []                                 # assorbe 50: esaurito, è un uso
    for _ in range(3):                                                           # tre giri: niente scudo
        for _ in range(4):
            E.next_turn(s, random.Random(1))
        morde(s)
    assert c(s)["hp"] == 1950 - 300
    for _ in range(4):                                                           # finita la ricarica: di nuovo 150
        E.next_turn(s, random.Random(1))
    assert scudi(s) == [150]
    morde(s)
    assert c(s)["hp"] == 1650 and scudi(s) == [50]


def test_a_shield_with_a_one_day_cooldown_stays_spent_in_the_next_fight(client, master):
    barriera = passiva_con(client, master, "Barriera innata", "scudo", {"valore": 1, "unita": "giorni"})
    dai_titolo(client, master, 1, titolo(client, master, "Protetto", concessioni=[vincolata(barriera, 150)])["id"])
    s = scontro()
    morde(s)
    morde(s)
    assert scudi(s) == [] and c(s)["ricarica_lunga"]
    with SessionLocal() as db:                                                   # chi salva lo scontro (D73)
        push(db, s)
        db.commit()
    s = scontro()                                                                # lo scontro dopo: ancora in ricarica
    assert scudi(s) == []
    morde(s)
    assert c(s)["hp"] == 1900


def test_a_shield_without_a_cooldown_is_whole_again_at_the_next_hit(client, master):
    barriera = passiva_con(client, master, "Barriera innata", "scudo")
    dai_titolo(client, master, 1, titolo(client, master, "Protetto", concessioni=[vincolata(barriera, 150)])["id"])
    s = scontro()
    morde(s)
    morde(s)
    assert c(s)["hp"] == 1950 and scudi(s) == [150]                              # esaurito e subito intero
    morde(s)
    assert c(s)["hp"] == 1950 and scudi(s) == [50]


def test_a_life_saver_with_two_uses_per_cooldown_saves_twice(client, master):
    chance = passiva_con(client, master, "Ultima occasione", "salvavita", {"valore": 1, "unita": "giorni"})
    # una passiva che dà un uso in più per ricarica all'altra, scritta dall'editor (scelta 2567, tolta all'unione: il
    # bersaglio «usi per ricarica» può indicare una passiva)
    seconda = nuova(client, master, "passiva", "Seconda occasione")
    r = client.patch(f"/api/abilita/{seconda}", headers=master, json={"modificatori": [
        {"bersaglio_tipo": "usi_ricarica", "abilita_id": chance, "tipo": "somma", "valore": 1}]})
    assert r.status_code == 200, r.text
    # e una passiva può dichiarare gli usi per ricarica suoi
    sola = passiva_con(client, master, "Ostinazione", "salvavita", {"valore": 1, "unita": "giorni"})
    r = client.patch(f"/api/abilita/{sola}", headers=master, json={"modificatori": [
        {"bersaglio_tipo": "usi_ricarica", "abilita_id": sola, "tipo": "imposta", "valore": 2}]})
    assert r.status_code == 200, r.text
    dai_titolo(client, master, 1, titolo(client, master, "Fortunato",
                                         concessioni=[vincolata(chance), vincolata(seconda)])["id"])
    s = scontro()
    for _ in range(2):
        c(s)["hp"] = 60
        morde(s)
        assert c(s)["hp"] == 1 and c(s)["vivo"]
    assert not E.has(c(s), "salvavita")
    c(s)["hp"] = 60
    morde(s)
    assert c(s)["hp"] == 0 and not c(s)["vivo"]


# ================================================================ §8: «alla scadenza applica»

ALL_IN, SFORTUNA, DOPO = 9001, 9002, 9003


def tab_a_mano(**dopo) -> dict:
    """Una tabella del motore scritta a mano, con il contratto che la fase 2 riempirà dalle colonne di `status`."""
    tab = status_seed()

    def d(i, nome, polarita, alla=None):
        tab["def"][str(i)] = {"id": i, "nome": nome, "polarita": polarita, "stack_max": 1, "soglia": None,
                              "diventa_id": None, "dispellabile": True, "durata_suggerita_s": None, "tipo": "",
                              "categoria": None, "flags": [], "catena": [i], "condizioni": {}, "modificatori": [],
                              **({"alla_scadenza": alla} if alla else {})}
        tab["nomi"][nome.lower()] = i
    d(ALL_IN, "All In", "buono", {"status_id": SFORTUNA, "secondi": 86400})
    d(SFORTUNA, "Sfortuna", "cattivo", dopo.get("sfortuna"))
    d(DOPO, "Dopo", "cattivo")
    return tab


def test_alla_scadenza_is_one_calculation_with_the_time_past_the_expiry():
    tab = tab_a_mano()
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 0}]) == [
        {"status_id": SFORTUNA, "secondi": 86400, "da": ALL_IN, "nascosto": False}]
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 400, "nascosto": True}]) == [
        {"status_id": SFORTUNA, "secondi": 86000, "da": ALL_IN, "nascosto": True}]
    assert ST.alla_scadenza(tab, [{"status_id": SFORTUNA, "oltre": 0}]) == []    # senza la coppia, nulla
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 86400}]) == []  # nasce e scade nello stesso tempo
    # una catena: il tempo che avanza passa da uno all'altro
    catena = tab_a_mano(sfortuna={"status_id": DOPO, "secondi": 100})
    assert ST.alla_scadenza(catena, [{"status_id": ALL_IN, "oltre": 86430}]) == [
        {"status_id": DOPO, "secondi": 70, "da": SFORTUNA, "nascosto": False}]
    # la Sfortuna già addosso: il nuovo si somma a quella (vince la durata più lunga) e la catena si ferma
    assert ST.alla_scadenza(catena, [{"status_id": ALL_IN, "oltre": 90000}], [{"status_id": SFORTUNA}]) == [
        {"status_id": SFORTUNA, "secondi": 1, "da": ALL_IN, "nascosto": False}]
    # uno status che indica sé stesso con una durata minuscola non gira all'infinito
    giro = tab_a_mano(sfortuna={"status_id": SFORTUNA, "secondi": 1})
    assert ST.alla_scadenza(giro, [{"status_id": ALL_IN, "oltre": 10 ** 9}]) == []


def test_status_passa_says_how_far_past_the_expiry():
    rimaste, scadute = ST.passa([{"durata_s": 60}, {"durata_s": 100}, {"durata_s": None}], 70)
    assert [x["oltre"] for x in scadute] == [10] and len(rimaste) == 2


def scontro_a_mano() -> dict:
    io = E.combatant("p1", "Dante", "alleati", 1000, stat_vals={"iniziativa": 50})
    lupo = E.combatant("n1", "Lupo", "nemici", 1000, stat_vals={"iniziativa": 1})
    s = E.new_state([io, lupo], status=tab_a_mano())
    E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:n1": 1})
    return s


def addosso(cb) -> dict:
    return {x["status_id"]: x.get("durata_s") for x in cb.get("status") or []}


def test_in_combat_all_in_expires_and_sfortuna_arrives_by_itself():
    s = scontro_a_mano()
    io = s["combattenti"]["p1"]
    E.add_status(E.Ctx(s, None, None), io, io, ALL_IN, durata_s=60)
    for _ in range(9 * 2):                                                       # nove fine turno di chi lo porta
        E.next_turn(s, random.Random(1))
    assert addosso(io) == {ALL_IN: 6}
    E.next_turn(s, random.Random(1))                                             # il decimo
    assert addosso(io) == {SFORTUNA: 86400}
    [st] = io["status"]
    assert st["origine"] == ALL_IN and st["fonte"] == "p1"
    assert [r for r in s["registro"] if "Sfortuna" in r["t"]]


@pytest.mark.parametrize("come", ["a mano", "dissolto"])
def test_in_combat_all_in_removed_early_gives_nothing(come):
    s = scontro_a_mano()
    io = s["combattenti"]["p1"]
    E.add_status(E.Ctx(s, None, None), io, io, ALL_IN, durata_s=60)
    if come == "a mano":
        E.remove_status(io, lambda x: x["status_id"] == ALL_IN)
    else:
        lupo = s["combattenti"]["n1"]
        lupo["abilita"].append({"nome": "Dissolvi", "grado": 5, "efficacia": 5,
                                "mech": M(EFF("dispel", lato="nemico", modo="buoni", stack=5), tipo="skill", mp=0,
                                          tiro_colpire=False)})
        E.act(s, {"attore": "n1", "abilita": "Dissolvi", "bersagli": ["p1"], "forza": True}, random.Random(1),
              reactions=False)
        assert not io["status"]
    for _ in range(30):
        E.next_turn(s, random.Random(1))
    assert io["status"] == []


# ---------------------------------------------------------------- fuori dagli scontri

@pytest.fixture
def azzardo(client, master, monkeypatch):
    """Due status del catalogo, «Azzardo» e «Debito»: la definizione di Azzardo dice, alla scadenza, «Debito per un
    giorno». La coppia la scrive qui il test nella tabella del motore (la fase 2 la leggerà dalle colonne)."""
    az = nuovo_status(client, master, "Azzardo")
    de = nuovo_status(client, master, "Debito")
    originale = ST.per_scontro

    def con_la_coppia(db):
        tab = originale(db)
        tab["def"][str(az)]["alla_scadenza"] = {"status_id": de, "secondi": 86400}
        return tab
    monkeypatch.setattr(ST, "per_scontro", con_la_coppia)
    return az, de


def contesto(client, master) -> int:
    return client.get("/api/tempo/contesti", headers=master).json()["contesti"][0]["id"]


def passa(client, master, secondi, pid=1) -> dict:
    r = client.post("/api/tempo/avanza", json={"char_ids": [pid], "secondi": secondi, "contesto_id": contesto(client, master)},
                    headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def dai_status(sid_: int, durata_s: int | None, pid=1) -> None:
    with SessionLocal() as db:
        SI.applica_con_regole(db, db.get(Character, pid), sid_, durata_s=durata_s)
        db.commit()


def status_di(pid=1) -> dict:
    with SessionLocal() as db:
        return {x["status_id"]: x["durata_s"] for x in SI.di(db, db.get(Character, pid), nascosti=True)}


@pytest.mark.parametrize("a_scatti", [False, True], ids=["passa_tempo", "Scorrere"])
def test_out_of_combat_all_in_expires_and_the_debt_arrives(client, master, azzardo, a_scatti):
    az, de = azzardo
    if a_scatti:                                                                 # un danno a turno: il tempo va a pezzi
        dai_status(sid("Rigenerazione"), None)
    dai_status(az, 60)
    passa(client, master, 60)
    st = status_di()
    assert st.get(de) == 86400 and az not in st
    with SessionLocal() as db:
        [riga] = [x for x in SI.di(db, db.get(Character, 1), nascosti=True) if x["status_id"] == de]
    assert (riga["veicolo"], riga["origine_voce_id"]) == ("sistema", az)
    # il tempo oltre la scadenza passa anche sul nuovo status
    dai_status(az, 60)
    passa(client, master, 100)
    assert status_di()[de] == 86400 - 40


def test_out_of_combat_two_days_at_once_leave_neither(client, master, azzardo):
    az, de = azzardo
    dai_status(az, 60)
    passa(client, master, 2 * 86400)
    st = status_di()
    assert az not in st and de not in st


def test_out_of_combat_all_in_removed_by_hand_gives_nothing(client, master, azzardo):
    az, de = azzardo
    dai_status(az, 60)
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        [r] = [r for r in SI._righe(db, pg) if r.status_id == az]
        SI.rimuovi(db, r)
        db.commit()
    passa(client, master, 120)
    assert de not in status_di()


def test_all_in_used_again_during_the_debt(client, master, azzardo):
    """§8.4, il caso naturale: uso a 0; All In scade a 60; Debito fino a 86460; a 86400 si usa di nuovo; a 86460
    scadono insieme il vecchio Debito e All In: un Debito solo, con 86400 secondi."""
    az, de = azzardo
    dai_status(az, 60)
    passa(client, master, 60)
    passa(client, master, 86340)                                                 # t = 86400
    assert status_di() == {de: 60}
    dai_status(az, 60)
    passa(client, master, 60)                                                    # t = 86460
    assert status_di() == {de: 86400}
    passa(client, master, 86400)
    assert status_di() == {}


def test_all_in_used_again_after_the_master_cleared_the_cooldown(client, master, azzardo):
    """§8.4, la ricarica tolta dal Master: a 3600 All In di nuovo; a 3660 scade, e il Debito già addosso (82800
    secondi rimasti) prende la durata più lunga, 86400."""
    az, de = azzardo
    dai_status(az, 60)
    passa(client, master, 60)
    passa(client, master, 3540)                                                  # t = 3600
    assert status_di() == {de: 82860}
    dai_status(az, 60)
    passa(client, master, 60)                                                    # t = 3660
    assert status_di() == {de: 86400}


# ================================================================ D114: uno status potenziato resta com'è nato

def test_d114_a_strengthened_status_stays_as_it_was_born(client, master):
    veleno = sid("veleno")
    forte = nuova(client, master, "passiva", "Veleno concentrato",
                  modificatori=[{"bersaglio_tipo": "intensita_status", "status_id": veleno, "tipo": "aumenta", "valore": 20}])
    tid = titolo(client, master, "Avvelenatore", concessioni=[vincolata(forte)])["id"]
    dai_titolo(client, master, 1, tid)
    _, nube = incantesimo(client, master, "Nube tossica", M(EFF("status_applica", status="Veleno", valore=10, turni=5),
                                                           tiro_colpire=False))
    s = scontro()
    with SessionLocal() as db:                                                   # il bersaglio è un PG: ha una scheda
        bersaglio = pg_combatant(db.get(Character, 2))
    bersaglio.update(id="p2", lato="nemici", hp=1000, hp_max=1000)
    bersaglio.pop("resistenze", None)
    s["combattenti"]["p2"] = bersaglio
    s["ordine"].append("p2")
    lancia(s, nube, ["p2"])
    assert [x["valore"] for x in E.portati(s, bersaglio, veleno)] == [12]       # 10 + 20%
    with SessionLocal() as db:
        SI.salva(db, s)
        db.commit()
    togli_titolo(client, master, 1, tid)                                         # chi l'ha lanciato perde la passiva
    with SessionLocal() as db:                                                   # sulla scheda del bersaglio
        assert [x["valore"] for x in SI.di(db, db.get(Character, 2), nascosti=True) if x["status_id"] == veleno] == [12]
        SI.carica(db, s)                                                         # nello scontro, riletto dalle tabelle
    assert [x["valore"] for x in E.portati(s, bersaglio, veleno)] == [12]
    for _ in range(len(s["ordine"])):                                            # a ogni scatto
        prima = bersaglio["hp"]
        E.next_turn(s, random.Random(1))
        if E.current(s)["id"] == "p2":
            assert prima - bersaglio["hp"] == pytest.approx(12)
    assert [x["valore"] for x in E.portati(s, bersaglio, veleno)] == [12]
    # riapplicato senza la passiva (10): resta 12, il più alto fra i due
    c(s)["abilita"] = [x for x in c(s)["abilita"] if x.get("base")] + per_motore()
    lancia(s, nube, ["p2"])
    assert [x["valore"] for x in E.portati(s, bersaglio, veleno)] == [12]
