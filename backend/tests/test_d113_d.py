"""D113–D119, pacchetto D, fase 1 (docs/migrazione/archivio/PIANO_D113.md §8.2, §8.3, §9, §12, §13.1; docs/migrazione/archivio/D113_D.md).

- D117: il Bonus Fortuna di chi agisce entra nel tiro per colpire (senza tetto) e nel tiro del critico (tetto del 75%
  come ultimo passo), con il suo segno; per una creatura nulla cambia;
- §13.1 (al posto della scelta 2411): consumare lo scudo o il salvavita di una passiva è un uso della passiva, che si
  ricarica come dice la sua meccanica; senza ricarica torna intero subito;
- §8: «alla scadenza applica», scritto sul contratto `def["alla_scadenza"] = {status_id, secondi}`: nel motore la
  definizione si scrive a mano, fuori dagli scontri viene dalle colonne di `status` (fase 2);
- D114: uno status potenziato resta com'è nato."""
import logging
import random
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, func, inspect, pool, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import abilita as AB_
from app import catalogo, config, seed, titoli
from app import engine as E
from app import modificatori as MOD
from app import status as ST
from app import status_istanze as SI
from app.db import Base, SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, Statistica, Status, StatusAllaScadenza
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from app.routers.scontri import pg_combatant, push
from conftest import status_seed
from test_d112_b import c, incantesimo, lancia, morde, per_motore, scontro
from test_d112_c import sid
from test_d112_e import nuovo_status, vincolata
from test_passo7b import nuova, scheda
from test_passo8 import derivata, imposta_stat, pg_id
from test_passo9 import dai as dai_titolo
from test_passo9 import re_dei_giochi, titolo, togli_titolo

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
    # D69: anche chi non arriva da una scheda (una creatura) ha il tetto, per la stessa via
    assert soglia_critico(duello(0, critico=70, tetto=None), "Colpo mirato") == 75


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
    # esaurito al 1° turno del PG: la ricarica di 3 turni conta quel turno (D229) e torna al suo 4°
    for _ in range(2):                                                           # 2° e 3° turno: niente scudo
        for _ in range(4):
            E.next_turn(s, random.Random(1))
        assert scudi(s) == []
        morde(s)
    assert c(s)["hp"] == 1950 - 200
    for _ in range(4):                                                           # 4° turno: di nuovo 150
        E.next_turn(s, random.Random(1))
    assert scudi(s) == [150]
    morde(s)
    assert c(s)["hp"] == 1750 and scudi(s) == [50]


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
    d(ALL_IN, "All In", "buono", {"status_id": SFORTUNA, "durata_s": 86400})
    d(SFORTUNA, "Sfortuna", "cattivo", dopo.get("sfortuna"))
    d(DOPO, "Dopo", "cattivo")
    return tab


def arriva(sid_: int, secondi: int, da: int, nascosto: bool = False, **altro) -> dict:
    """Ciò che `status.alla_scadenza` dice di applicare (D131: l'applicazione completa e l'origine dello scaduto)."""
    return {"status_id": sid_, "secondi": secondi, "finche_origine": False, "stack": 1, "valore": 0.0, "da": da,
            "nascosto": nascosto, "origine": {}, **altro}


def test_alla_scadenza_is_one_calculation_with_the_time_past_the_expiry():
    tab = tab_a_mano()
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 0}]) == [
        arriva(SFORTUNA, 86400, ALL_IN, False)]
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 400, "nascosto": True}]) == [
        arriva(SFORTUNA, 86000, ALL_IN, True)]
    assert ST.alla_scadenza(tab, [{"status_id": SFORTUNA, "oltre": 0}]) == []    # senza la coppia, nulla
    assert ST.alla_scadenza(tab, [{"status_id": ALL_IN, "oltre": 86400}]) == []  # nasce e scade nello stesso tempo
    # una catena: il tempo che avanza passa da uno all'altro
    catena = tab_a_mano(sfortuna={"status_id": DOPO, "durata_s": 100})
    assert ST.alla_scadenza(catena, [{"status_id": ALL_IN, "oltre": 86430}]) == [
        arriva(DOPO, 70, SFORTUNA, False)]
    # la Sfortuna già addosso: il nuovo si somma a quella (vince la durata più lunga) e la catena si ferma
    assert ST.alla_scadenza(catena, [{"status_id": ALL_IN, "oltre": 90000}], [{"status_id": SFORTUNA}]) == [
        arriva(SFORTUNA, 1, ALL_IN, False)]
    # uno status che indica sé stesso con una durata minuscola non gira all'infinito
    giro = tab_a_mano(sfortuna={"status_id": SFORTUNA, "durata_s": 1})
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
    assert "origine" not in st and st["fonte"] == "p1"                          # D131: l'origine di All In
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
def azzardo(client, master):
    """Due status del catalogo, «Azzardo» e «Debito»: Azzardo dice, alla scadenza, «Debito per un giorno». Dalla fase 2
    la coppia è nelle colonne di `status`, scritta dall'editor (`POST /api/status`)."""
    de = nuovo_status(client, master, "Debito")
    r = client.post("/api/status", json={"nome": "Azzardo", "polarita": "buono",
                                         "alla_scadenza": {"status_id": de, "durata_s": 86400}}, headers=master)
    assert r.status_code == 201, r.text
    return r.json()["id"], de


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
    assert (riga["veicolo"], riga["origine_voce_id"]) == ("mano", None)          # D131: l'origine dell'Azzardo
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


def test_a_status_that_applies_itself_on_expiry(client, master):
    """D119 (scelta 2575 rivista): «Ciclo» dice, alla scadenza, «Ciclo per 60 secondi». Si salva dall'editor; scaduto
    ritorna, con il tempo oltre la scadenza già passato; saltando molto tempo in una volta la catena si ferma a
    `MAX_SCADENZE` passaggi e non gira all'infinito."""
    r = client.post(S, json={"nome": "Ciclo", "polarita": "buono"}, headers=master)
    assert r.status_code == 201, r.text
    ci = r.json()["id"]
    r = client.patch(f"{S}/{ci}", json={"alla_scadenza": {"status_id": ci, "durata_s": 60}}, headers=master)
    assert r.status_code == 200, r.text
    assert next(x for x in r.json()["status"] if x["id"] == ci)["alla_scadenza"] == {"status_id": ci, "nome": "Ciclo",
                                                                                      "durata_s": 60, "perenne": False, "finche_origine": False, "stack": 1, "valore": 0.0, "probabilita": 100.0}
    dai_status(ci, 60)
    passa(client, master, 70)                                                    # scade a 60, ritorna con 10 già passati
    assert status_di() == {ci: 50}
    passa(client, master, 50)
    assert status_di() == {ci: 60}
    # un salto enorme: al più MAX_SCADENZE passaggi, poi il resto non si applica (nessun giro infinito)
    passa(client, master, 60 * (ST.MAX_SCADENZE + 10))
    assert ci not in status_di()
    # il calcolo del motore, a mano: la stessa coppia su sé stesso
    tab = tab_a_mano(sfortuna={"status_id": SFORTUNA, "durata_s": 100})
    assert ST.alla_scadenza(tab, [{"status_id": SFORTUNA, "oltre": 30}]) == [
        arriva(SFORTUNA, 70, SFORTUNA, False)]
    assert ST.alla_scadenza(tab, [{"status_id": SFORTUNA, "oltre": 250}]) == [
        arriva(SFORTUNA, 50, SFORTUNA, False)]


def test_a_new_debt_on_an_existing_one_keeps_the_longest_duration(client, master, azzardo):
    """§8.4: a 3600 All In di nuovo (lo status dato a mano: nessuna ricarica in gioco); a 3660 scade, e il Debito già
    addosso (82800 secondi rimasti) prende la durata più lunga, 86400."""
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


# ================================================================ fase 2: Re dei Giochi, All In, Sfortuna (§7.5, §7.6, §8.4)

S = "/api/status"


def lck(d: dict) -> float:
    """Il contributo della Fortuna in una derivata, letto dai suoi termini (`contributi`)."""
    [t] = [t for t in d["contributi"] if t["codice"] == "LCK"]
    return t["contributo"]


def fortuna(client, master, pid) -> tuple[float, float]:
    """(contributo della Fortuna nel Bonus Fortuna, contributo della Fortuna nell'Evasione)."""
    c = scheda(client, master, pid)
    bf = derivata(c, "bonusFortuna")
    assert bf["value"] == pytest.approx(lck(bf))                                 # il Bonus Fortuna è il solo termine
    return lck(bf), lck(derivata(c, "evasione"))


@pytest.fixture
def dante(client, master) -> int:
    """Dante con Fortuna 1500, senza titoli."""
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "LCK", 1500)
    return did


def col_titolo(client, master, did) -> None:
    dai_titolo(client, master, did, re_dei_giochi(client, master)["id"])


def test_d113_table_the_luck_contribution_with_the_seed_catalog(client, master, dante):
    """D113 §7 (piano §7.6): Fortuna 1500, più 10 dal titolo. Bonus Fortuna: divisore 100; Evasione: divisore 20."""
    all_in, sfortuna = sid("All In"), sid("Sfortuna")
    assert fortuna(client, master, dante) == pytest.approx((15, 75))             # senza titolo
    col_titolo(client, master, dante)
    assert scheda(client, master, dante)["totals"]["LCK"] == 1510                 # Fortuna +10 dal titolo
    assert fortuna(client, master, dante) == pytest.approx((30.2, 151))          # 1510 × 2 / 100; 1510 × 2 / 20
    dai_status(all_in, 60, pid=dante)
    assert fortuna(client, master, dante) == pytest.approx((1510, 1510))         # fattore 1 in corso, divisore 1
    passa(client, master, 60, pid=dante)                                          # «All In» scade: arriva la Sfortuna
    assert status_di(dante) == {sfortuna: 86400}
    assert fortuna(client, master, dante) == pytest.approx((-1510, -1510))       # fattore −1, divisore 1
    passa(client, master, 86400, pid=dante)                                       # dopo 24 ore
    assert status_di(dante) == {}
    assert fortuna(client, master, dante) == pytest.approx((30.2, 151))          # torna il fattore 2 permanente
    # le spiegazioni: chi ha cambiato il termine
    dai_status(all_in, 60, pid=dante)
    [t] = [t for t in derivata(scheda(client, master, dante), "bonusFortuna")["contributi"] if t["codice"] == "LCK"]
    assert (t["fattore"], t["divisore"], t["divisore_formula"]) == (1, 1, 100)
    assert [x["effetto_tipo"] for x in t["esiti"]["fattore"]["scartati"]] == ["permanente"]


def test_d117_with_the_title_all_in_and_sfortuna_in_the_rolls(client, master, dante):
    """D117 con il titolo: per colpire +30,2; con «All In» +1510; con «Sfortuna» −1510; il critico con «All In» si
    ferma al 75%. Il Bonus Fortuna viene dalla scheda (`pg_combatant`), con gli status addosso."""
    col_titolo(client, master, dante)

    def bonus() -> float:
        with SessionLocal() as db:
            return pg_combatant(db.get(Character, dante))["stat"]["bonusFortuna"]
    assert bonus() == pytest.approx(30.2)
    assert colpisce(duello(bonus()), 80) and not colpisce(duello(bonus()), 81)
    dai_status(sid("All In"), 60, pid=dante)
    assert bonus() == pytest.approx(1510)
    assert colpisce(duello(bonus()), 100)
    assert soglia_critico(duello(bonus(), critico=8.475)) == 75                  # non 1518,475
    passa(client, master, 60, pid=dante)
    assert bonus() == pytest.approx(-1510)
    assert not colpisce(duello(bonus()), 1)


def test_all_in_used_again_during_sfortuna_the_last_activated_wins(client, master, dante):
    """§8.4, il caso naturale, con l'attiva vera (ricarica 24 ore, «All In» per 60 secondi): uso a 0; «All In» scade a
    60; «Sfortuna» fino a 86460; la ricarica finisce a 86400 e si usa di nuovo: vince l'ultimo attivato (1510). A
    86460 scadono insieme la vecchia «Sfortuna» e «All In»: una «Sfortuna» sola, con 86400 secondi. A 172860: 30,2."""
    col_titolo(client, master, dante)
    all_in, sfortuna = sid("All In"), sid("Sfortuna")
    ist = next(a for a in scheda(client, master, dante)["abilita"] if a["nome"] == "All In")["id"]

    def usa():
        return client.post(f"/api/characters/{dante}/abilita", json={"istanza_id": ist}, headers=master)
    r = usa()                                                                     # t = 0
    assert r.status_code == 200, r.text
    assert status_di(dante) == {all_in: 60}
    passa(client, master, 60, pid=dante)                                          # t = 60
    assert status_di(dante) == {sfortuna: 86400}
    passa(client, master, 86340, pid=dante)                                       # t = 86400: la ricarica è finita
    assert status_di(dante) == {sfortuna: 60}
    assert fortuna(client, master, dante)[0] == pytest.approx(-1510)
    r = usa()
    assert r.status_code == 200, r.text
    assert fortuna(client, master, dante) == pytest.approx((1510, 1510))         # l'ultimo attivato
    passa(client, master, 60, pid=dante)                                          # t = 86460
    assert status_di(dante) == {sfortuna: 86400}
    assert fortuna(client, master, dante)[0] == pytest.approx(-1510)
    passa(client, master, 86400, pid=dante)                                       # t = 172860
    assert status_di(dante) == {}
    assert fortuna(client, master, dante)[0] == pytest.approx(30.2)


def test_in_combat_the_real_all_in_brings_sfortuna_after_ten_end_turns(client):
    with SessionLocal() as db:
        tab = ST.per_scontro(db)
    all_in, sfortuna = sid("All In"), sid("Sfortuna")
    assert tab["def"][str(all_in)]["alla_scadenza"] == {"status_id": sfortuna, "durata_s": 86400, "perenne": False, "finche_origine": False, "stack": 1, "valore": 0.0, "probabilita": 100.0}
    assert tab["def"][str(sfortuna)]["alla_scadenza"] is None
    io = E.combatant("p1", "Dante", "alleati", 1000, stat_vals={"iniziativa": 50})
    lupo = E.combatant("n1", "Lupo", "nemici", 1000, stat_vals={"iniziativa": 1})
    s = E.new_state([io, lupo], status=tab)
    E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:n1": 1})
    io = s["combattenti"]["p1"]
    E.add_status(E.Ctx(s, None, None), io, io, all_in, durata_s=60)
    for _ in range(10 * 2):
        E.next_turn(s, random.Random(1))
    assert addosso(io) == {sfortuna: 86400}


# ---------------------------------------------------------------- l'editor degli status

def test_the_status_editor_writes_reads_and_checks_alla_scadenza(client, master):
    de = nuovo_status(client, master, "Debito")
    r = client.post(S, json={"nome": "Azzardo", "polarita": "buono", "alla_scadenza": {"status_id": de, "durata_s": 3600}},
                    headers=master)
    assert r.status_code == 201, r.text
    az = r.json()["id"]
    d = next(x for x in r.json()["status"] if x["id"] == az)
    assert d["alla_scadenza"] == d["propri"]["alla_scadenza"] == {"status_id": de, "nome": "Debito", "durata_s": 3600, "perenne": False, "finche_origine": False, "stack": 1, "valore": 0.0, "probabilita": 100.0}
    # un derivato che la lascia vuota la eredita, intera
    r = client.post(S, json={"nome": "Azzardo forte", "parent_id": az}, headers=master)
    forte = next(x for x in r.json()["status"] if x["id"] == r.json()["id"])
    assert forte["alla_scadenza"] == {"status_id": de, "nome": "Debito", "durata_s": 3600, "perenne": False, "finche_origine": False, "stack": 1, "valore": 0.0, "probabilita": 100.0} and forte["propri"]["alla_scadenza"] is None
    with SessionLocal() as db:
        tab = ST.per_scontro(db)
    assert tab["def"][str(forte["id"])]["alla_scadenza"] == {"status_id": de, "durata_s": 3600, "perenne": False, "finche_origine": False, "stack": 1, "valore": 0.0, "probabilita": 100.0}
    assert tab["def"][str(de)]["alla_scadenza"] is None
    # i controlli: lo status esiste, i secondi da 1 in su. Lo status stesso va bene (D119: scelta 2575 rivista)
    # D131: la forma di ogni applicazione; una durata sola, i campi che non esistono rifiutati
    for corpo, frase in (({"status_id": 999999, "durata_s": 60}, "non è uno status del catalogo"),
                         ({"status_id": de, "durata_s": 0}, ""), ({"status_id": de, "secondi": 60}, ""),
                         ({"status_id": de, "durata_s": 60, "perenne": True}, "alla_scadenza"),
                         ({"status_id": de, "probabilita": 0}, ""), ({"status_id": de, "stack": 0}, "")):
        r = client.patch(f"{S}/{az}", json={"alla_scadenza": corpo}, headers=master)
        assert r.status_code == 422 and frase in str(r.json()["detail"]), (corpo, r.text)
    with SessionLocal() as db:
        with pytest.raises(ST.StatusNonValido, match="durata_s"):
            ST.modifica(db, az, alla_scadenza={"status_id": de, "durata_s": 0})
        ST.modifica(db, az, alla_scadenza={"status_id": az, "durata_s": 5})       # sé stesso: si salva
        db.flush()
        assert db.get(StatusAllaScadenza, az).applica_status_id == az
        db.rollback()
    # cambiare e togliere
    r = client.patch(f"{S}/{az}", json={"alla_scadenza": {"status_id": de, "durata_s": 7200}}, headers=master)
    assert next(x for x in r.json()["status"] if x["id"] == az)["alla_scadenza"]["durata_s"] == 7200
    r = client.patch(f"{S}/{az}", json={"alla_scadenza": None}, headers=master)
    assert next(x for x in r.json()["status"] if x["id"] == az)["alla_scadenza"] is None
    # il database (D131, `status_alla_scadenza`): una durata sola, da 1 in su; stack da 1; probabilità fra 0 e 100
    for valori in ({"durata_s": 0}, {"durata_s": 5, "perenne": True}, {"perenne": True, "finche_origine": True},
                   {"stack": 0}, {"probabilita": 0}, {"probabilita": 101}):
        with SessionLocal() as db:
            db.add(StatusAllaScadenza(status_id=az, applica_status_id=de, **valori))
            with pytest.raises(IntegrityError):
                db.flush()


# ---------------------------------------------------------------- la revisione 0039 e il seed

def rev39():
    return ScriptDirectory.from_config(_config()).get_revision("0039").module


def giu(a: str = "0038") -> None:
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), a)
    engine.dispose()


def su() -> None:
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0038"
    assert verifica(engine) == []


def catalogo_rdg(db) -> dict:
    """«Re dei Giochi» con ciò che dà, concede e applica, trovato per struttura e senza id: per confrontare due
    database. Dal titolo alle sue abilità, dall'attiva allo status che applica, da quello al suo «alla scadenza»."""
    [t] = [t for t in titoli.definizioni(db) if t["unico"] and t["concessioni"]]
    defs = {d["id"]: d for d in ST.definizioni(db)}

    def righe(vid):
        return sorted((m["testo"], m["effetto"]) for m in MOD.di_voci(db, [vid]).get(vid, []))

    def stato(sid_):
        d = defs[sid_]
        return {k: d[k] for k in ("nome", "descrizione", "polarita", "stack_max", "durata_suggerita_s", "dispellabile",
                                  "flags")} | {"modificatori": righe(sid_),
                                               "alla_scadenza": d["alla_scadenza"] and (d["alla_scadenza"]["nome"],
                                                                                        d["alla_scadenza"]["durata_s"])}
    out = {"titolo": (t["nome"], t["descrizione"], [(x["codice"], x["valore"], x["vincolata"]) for x in t["statistiche"]]),
           "abilita": {}, "status": []}
    for conc in t["concessioni"]:
        a = db.get(Abilita, conc["oggetto_id"])
        voce = {"tipo": a.sottotipo, "descrizione": a.voce.descrizione, "vincolata": conc["vincolata"],
                "modificatori": righe(a.voce_id)}
        for e in (a.mech or {}).get("effetti") or []:
            if e["azione"]["op"] == "status_applica":
                ap = e["azione"]["applicazione"]  # D131: la forma comune di ogni applicazione
                applicato = ap["status_id"]
                voce["applica"] = (defs[applicato]["nome"], ap["durata_s"], a.mech["cooldown"])
                out["status"].append(stato(applicato))
                dopo = defs[applicato]["alla_scadenza"]
                if dopo:
                    out["status"].append(stato(dopo["status_id"]))
        out["abilita"][a.voce.nome + "/" + a.sottotipo] = voce
    return out


def test_the_seed_catalog_of_re_dei_giochi(client):
    """Il seed scrive il catalogo di §7.5."""
    with SessionLocal() as db:
        c = catalogo_rdg(db)
    assert c["titolo"] == ("Re dei Giochi", "Spetta a chi per primo ha sbloccato la Fortuna come statistica.",
                           [("LCK", 10, True)])
    assert c["abilita"]["Re dei Giochi/passiva"]["modificatori"] == [("Contributo di LCK: fattore = 2", "permanente")]
    assert c["abilita"]["All In/attiva"]["applica"] == (("All In", 60, {"valore": 1, "unita": "giorni"}))
    all_in, sfortuna = c["status"]
    assert all_in["modificatori"] == [("Contributo di LCK: divisore = 1", "in_corso"), ("Contributo di LCK: fattore = 1", "in_corso")]
    assert all_in["flags"] == [] and all_in["alla_scadenza"] == ("Sfortuna", 86400) and all_in["durata_suggerita_s"] == 60
    assert sfortuna["modificatori"] == [("Contributo di LCK: divisore = 1", "in_corso"), ("Contributo di LCK: fattore = −1", "in_corso")]
    assert (sfortuna["polarita"], sfortuna["stack_max"], sfortuna["durata_suggerita_s"], sfortuna["dispellabile"]) == (
        "cattivo", 1, 86400, False)
    assert sfortuna["alla_scadenza"] is None


def test_revision_0039_constants_are_the_seed_before_and_after():
    rev, r18 = rev39(), ScriptDirectory.from_config(_config()).get_revision("0018").module
    assert (rev.revision, rev.down_revision) == ("0039", "0038")
    assert (rev.PRIMA["passiva"], rev.PRIMA["attiva"], rev.PRIMA["status"]) == (
        r18.SEED_PASSIVA["descrizione"], r18.SEED_ATTIVA["descrizione"], r18.SEED_STATUS["descrizione"])
    assert (rev.DIVISORE_R, rev.DIVISORE_A, rev.FLAG_AVVISO) == (r18.SEED_PASSIVA["divisore"], r18.SEED_STATUS["divisore"],
                                                                 r18.FLAG_AVVISO)
    s = titoli.SEED
    assert (rev.DOPO["passiva"], rev.DOPO["attiva"], rev.DOPO["status"]) == (
        s["passiva"]["descrizione"], s["attiva"]["descrizione"], s["status"]["descrizione"])
    sf = s["sfortuna"]
    assert {k: rev.SFORTUNA[k] for k in ("nome", "polarita", "stack_max", "durata_suggerita_s", "dispellabile", "descrizione")} == \
        {k: sf[k] for k in ("nome", "polarita", "stack_max", "durata_suggerita_s", "dispellabile", "descrizione")}
    assert tuple((r["parametro"], r["valore"]) for r in sf["modificatori"]) == rev.SFORTUNA["righe"]
    assert tuple((r["parametro"], r["valore"]) for r in s["status"]["modificatori"]) == rev.RIGHE_A
    assert [(r["parametro"], r["valore"]) for r in s["passiva"]["modificatori"]] == [("fattore", rev.FATTORE_R)]
    assert s["titolo"]["statistiche"] == [{"valore": rev.FORTUNA_TITOLO, "vincolata": True}]
    assert (rev.SECONDI_SFORTUNA, rev.RICARICA_ALL_IN, rev.TURNI_ALL_IN) == (
        titoli.SEED_SECONDI_SFORTUNA, titoli.SEED_RICARICA_ALL_IN, titoli.SEED_TURNI_ALL_IN)
    assert rev.norm("  Sfòrtuna  ") == catalogo.norm("  Sfòrtuna  ")
    testo = Path(rev.__file__).read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo


def test_revision_0039_back_and_forth_and_idempotent(client, master):
    """Indietro: com'era il seed di prima (righe sul Bonus Fortuna, il flag, nessuna Sfortuna, nessuna Fortuna +10, le
    colonne via). Avanti: lo stesso catalogo del seed. Rieseguita: nulla da fare."""
    with SessionLocal() as db:
        dal_seed = catalogo_rdg(db)
    giu()
    md = MetaData()
    voce, mod_ = Table("voce", md, autoload_with=engine), Table("modificatore", md, autoload_with=engine)
    flag, fs = Table("voce_flag", md, autoload_with=engine), Table("fonte_statistica", md, autoload_with=engine)
    assert "alla_scadenza_status_id" not in {c["name"] for c in inspect(engine).get_columns("status")}
    with engine.connect() as c:
        def vid(tipo, nome, sottotipo=""):
            return c.scalar(select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo, voce.c.nome == nome))
        R, A, T = vid("abilita", "Re dei Giochi", "passiva"), vid("status", "All In"), vid("titolo", "Re dei Giochi")
        righe = lambda v: c.execute(select(mod_.c.bersaglio_tipo, mod_.c.derivata, mod_.c.parametro, mod_.c.tipo,  # noqa: E731
                                           mod_.c.valore).where(mod_.c.voce_id == v)).all()
        assert righe(R) == [("derivata", "bonusFortuna", "divisore", "imposta", 50.0)]
        assert righe(A) == [("derivata", "bonusFortuna", "divisore", "imposta", 1.0)]
        assert c.scalar(select(flag.c.flag).where(flag.c.voce_id == A)) == "avvisa_scadenza"
        assert vid("status", "Sfortuna") is None
        assert c.scalar(select(func.count()).select_from(fs).where(fs.c.fonte_id == T)) == 0
        assert c.scalar(select(voce.c.descrizione).where(voce.c.id == R)) == rev39().PRIMA["passiva"]
    su()
    with SessionLocal() as db:
        assert catalogo_rdg(db) == dal_seed
    engine.dispose()
    with engine.begin() as c:
        esito = rev39().trasforma(c)
    assert [esito[k] for k in ("passiva", "titolo", "attiva", "status", "sfortuna")] == [None] * 5
    with SessionLocal() as db:
        assert catalogo_rdg(db) == dal_seed


def test_revision_0039_with_a_missing_piece_leaves_it_and_says_so(client, master, caplog):
    """La passiva non la concede più nessuno: la passiva, il titolo e l'attiva restano come sono (il registro lo dice);
    lo status «All In» si trova da solo e si converte, con la sua «Sfortuna»."""
    giu()
    md = MetaData()
    voce, conc = Table("voce", md, autoload_with=engine), Table("concessione", md, autoload_with=engine)
    with engine.begin() as c:
        R = c.scalar(select(voce.c.id).where(voce.c.tipo == "abilita", voce.c.sottotipo == "passiva",
                                             voce.c.nome == "Re dei Giochi"))
        c.execute(conc.delete().where(conc.c.oggetto_id == R))
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        su()
    assert "nessuno la concede" in caplog.text and "non c'è: quel pezzo non si tocca" in caplog.text
    with SessionLocal() as db:
        [r] = MOD.di_voci(db, [R])[R]
        assert (r["bersaglio_tipo"], r["derivata"], r["valore"]) == ("derivata", "bonusFortuna", 50)
        assert db.get(Abilita, R).voce.descrizione == rev39().PRIMA["passiva"]
        t = next(t for t in titoli.definizioni(db) if t["nome"] == "Re dei Giochi")
        assert t["statistiche"] == []
        attiva = AB_.per_nome(db, "attiva", "All In")
        assert attiva.voce.descrizione == rev39().PRIMA["attiva"]
        d = next(d for d in ST.definizioni(db) if d["nome"] == "All In")
        assert d["alla_scadenza"]["nome"] == "Sfortuna" and "avvisa_scadenza" not in d["flags"]


def test_an_empty_db_from_the_revisions_and_one_from_the_seed_have_the_same_re_dei_giochi(tmp_path):
    """Un DB nuovo dalle revisioni (la 0018 scrive «Re dei Giochi» com'era, la 0039 lo porta a §7.5, facendo nascere la
    Fortuna che ancora non c'è) e uno dai modelli con il seed: lo stesso catalogo."""
    url = f"sqlite:///{(tmp_path / 'dalle_revisioni.db').as_posix()}"
    assert prepara(url, copia=False)["a"] == ultima_revisione()
    dalle_revisioni = create_engine(url, poolclass=pool.NullPool)
    dal_seed = create_engine(f"sqlite:///{(tmp_path / 'dal_seed.db').as_posix()}", poolclass=pool.NullPool)
    try:
        assert verifica(dalle_revisioni) == []
        Base.metadata.create_all(dal_seed)
        with Session(dalle_revisioni) as a, Session(dal_seed) as b:
            seed.seed(b)
            assert catalogo_rdg(a) == catalogo_rdg(b)
            [f] = catalogo.con_flag(a, "statistica", "fortuna")
            assert a.get(Statistica, f).codice == "LCK" and a.get(Statistica, f).voce.nome == "Fortuna"
    finally:
        dalle_revisioni.dispose()
        dal_seed.dispose()
