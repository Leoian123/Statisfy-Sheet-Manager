"""Passo 6c-2 della migrazione a entità: le risposte D42 e D47–D54 applicate al codice dei passi 4–6
(docs/migrazione/DECISIONI.md, docs/migrazione/archivio/PASSO6C2.md).

- D42: «Bagnato» è uno status del catalogo;
- D47: gli status di partenza hanno una durata suggerita;
- D48 (e D39 per gli status): danni e cure a turno agiscono anche fuori dagli scontri, un po' per ogni turno
  trascorso, e il risultato non dipende da come il tempo viene diviso;
- D49: gli status di controllo restano dopo lo scontro; D51: Legame e Provocato finiscono con lo scontro;
- D50: la morte toglie gli status (tranne quelli che persistono) e applica i suoi due;
- D52: un solo elenco di status, anche per le abilità usate dalla scheda e per il danno dato a mano;
- D53: gli status nascosti non arrivano mai al giocatore, da nessuna rotta e in nessun registro;
- D54: il valore di una risorsa si scrive per difetto;
- la revisione 0011 su un DB di prima di Alembic, su uno alla 0010 e su uno vuoto."""
from conftest import id_classe
import json
import logging
import random

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, func, inspect, select, update
from sqlalchemy.orm.attributes import flag_modified

from app import catalogo, config, engine as E, risorse, rules, status, tempo
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M, TEMPLATES
from app.models import Character, Npc, Status, StatusIstanza, Ticket, VoceFlag
from app.serialize import rules_input
from conftest import STATUS_PASSO9, chiave, istanza, login, pre_alembic, senza_id_risorse, senza_titoli_di_esempio, status_seed
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from test_scontri import give, start
from test_status import regola, sid
from test_status_istanze import addosso, azione, chiudi, dai, fine_turno, nomi, passa, scheda

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}
HP_KELVIN, HP_MAX = 2410, 2890  # i punti vita di Kelvin nel seed di prova e il suo massimo


def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0011").module


def hp(client, master, i=1):
    return scheda(client, master, i)["resources"]["hp"]


def metti_hp(valore, i=1):
    """Scrive gli HP esatti di un PG (anche con i decimali), come li lascerebbe una rigenerazione."""
    with SessionLocal() as db:
        c = db.get(Character, i)
        risorse.scrivi(c, {"hp": valore}, rules_input(c))
        db.commit()


def registro(client, h, i=1):
    return [x.split(" · ", 1)[1] for x in scheda(client, h, i)["combat"]["log"]]


def togli_tutto(client, master, i=1):
    for s in scheda(client, master, i)["status"]:
        assert client.delete(f"/api/status/istanze/{s['id']}", headers=master).status_code == 200


def usa(client, h, i, abilita, bersaglio=None, atteso=200):
    # passo 7c: si usa l'istanza del catalogo, per id; il nome lo traduce qui il test
    r = client.post(f"/api/characters/{i}/abilita", headers=h,
                    json={"istanza_id": istanza(client, i, abilita) or 0, **({"bersaglio": bersaglio} if bersaglio else {})})
    assert r.status_code == atteso, r.text
    return r.json()


# ================================================================ D42: «Bagnato»

def test_bagnato_is_a_catalog_status_and_the_example_rule_works(client, master):
    with SessionLocal() as db:
        d = next(x for x in status.definizioni(db) if x["nome"] == "Bagnato")
        assert (d["polarita"], d["flags"], d["parent_id"], d["durata_suggerita_s"], d["archiviata"]) == ("cattivo", [], None, 30, False)
        tab = status.per_scontro(db)
        assert status.risolvi(tab, "bagnato") == status.risolvi(tab, "  BAGNATO ") == d["id"]
    # il modello 54 della Forgia («danno extra se il bersaglio è Bagnato») indica lo status del catalogo
    cond = next(e for e in TPL[54]["effetti"][0]["figli"])["condizioni"][0]
    assert cond["status"] == "Bagnato" and status.risolvi(status_seed(), cond["status"]) is not None
    # in uno scontro è un'istanza salvata come le altre, non più un'etichetta
    give(client, master, 1, "Secchiata", M(EFF("status_applica", lato="se", status="Bagnato", turni=3), mp=0))
    sc = start(client, master)
    sc = azione(client, master, sc, "Secchiata", "p1")
    st = sc["state"]["combattenti"]["p1"]["status"][0]
    assert (st["nome"], st["status_id"], st["polarita"], "istanza" in st) == ("Bagnato", sid("Bagnato"), "cattivo", True)
    chiudi(client, master, sc)
    assert addosso(client, master) == [("Bagnato", 1, 18, 3, 0)]
    # la regola d'esempio «Bagnato + Gelo → Congelato» (D12): ora si può scrivere, e propone la combinazione
    regola(client, master, "Bagnato", "Gelo", "Congelato")
    out = dai(client, master, "Gelo", durata_s=60)
    assert len(out["richieste"]) == 1
    r = client.post(f"/api/tickets/{out['richieste'][0]}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    # D45: il risultato dura quanto suggerisce la sua definizione (Congelato: un turno)
    assert addosso(client, master) == [("Congelato", 1, 6, 1, 0)]


# ================================================================ D47: durate suggerite

def test_seed_statuses_have_a_suggested_duration_and_the_master_gets_it_by_default(client, master):
    cat = client.get("/api/status", headers=master).json()
    assert cat["turno_secondi"] == 6
    # «All In» (passo 9) ha la sua durata, 10 turni: si prova in tests/test_passo9.py
    durate = {d["nome"]: d["durata_suggerita_s"] for d in cat["status"] if d["nome"] not in STATUS_PASSO9}
    assert {k: v for k, v in durate.items() if v is not None} == status.SEED_DURATE == revisione().DURATE
    assert [k for k, v in durate.items() if v is None] == ["Neutrale", "Salvavita", "Forma"]
    assert (durate["Stordito"], durate["Veleno"], durate["Scudo"], durate["Silenzio"]) == (6, 18, 18, 12)
    assert (durate["Debolezza post-mortem"], durate["Slancio di rinascita"]) == (3600, 1800)
    # senza indicare la durata vale quella suggerita; chi non ne ha resta finché non viene rimosso
    dai(client, master, "Stordito")
    dai(client, master, "Salvavita")
    dai(client, master, "Scudo", valore=10, perenne=True)   # il Master decide comunque
    dai(client, master, "Marchio", valore=10, durata_s=600)
    assert addosso(client, master) == [("Stordito", 1, 6, 1, 0), ("Salvavita", 1, None, 0, 0), ("Scudo", 1, None, 0, 10),
                                       ("Marchio", 1, 600, 100, 10)]
    # è solo un suggerimento: cambiarlo sulla definizione non tocca le istanze (D4)
    with SessionLocal() as db:
        db.get(Status, sid("Stordito")).durata_suggerita_s = 12
        db.commit()
    assert addosso(client, master)[0] == ("Stordito", 1, 6, 1, 0)
    dai(client, master, "Stordito", i=2)
    assert addosso(client, master, 2) == [("Stordito", 1, 12, 2, 0)]


# ================================================================ D48: danni e cure a turno fuori dagli scontri

def test_poison_acts_once_for_every_turn_that_passes_until_it_expires(client, master):
    dai(client, master, "Veleno", valore=10, durata_s=18)
    # nel contesto del turno gli HP non si rigenerano: restano solo gli scatti
    out = passa(client, master, 18, contesto="turno")[0]
    assert out["resources"]["hp"] == HP_KELVIN - 30 and out["scaduti"] == ["Veleno"] and out["a_terra"] is False
    assert out["scatti"] == [{"nome": "Veleno", "scatti": 3, "hp": -30, "nascosto": False}]
    assert addosso(client, master) == []
    riga = registro(client, master)[-1]
    assert riga.startswith("Passano 18 s (Combattimento): ") and "Veleno −30 HP, status terminati: Veleno" in riga
    # 3 turni rimasti = 3 scatti, contati dalla durata che resta: qualche secondo non basta, il turno intero sì
    dai(client, master, "Veleno", valore=10, durata_s=18)
    h = hp(client, master)
    for secondi, perso, resta in ((5, 0, 13), (1, 10, 12), (11, 10, 1), (1, 10, None)):
        out = passa(client, master, secondi, contesto="turno")[0]
        h -= perso
        assert out["resources"]["hp"] == h, (secondi, out)
        assert [x[2] for x in addosso(client, master)] == ([resta] if resta else [])
    # gli stack moltiplicano, come in uno scontro; con intensità zero lo status scade e basta
    dai(client, master, "Veleno", valore=4, stack=3, durata_s=12)
    dai(client, master, "Bruciatura", durata_s=12)
    out = passa(client, master, 6, contesto="turno")[0]
    assert out["scatti"] == [{"nome": "Veleno", "scatti": 1, "hp": -12, "nascosto": False}]
    assert addosso(client, master) == [("Veleno", 3, 6, 1, 4), ("Bruciatura", 1, 6, 1, 0)]


def test_tick_maths_is_the_one_of_a_fight(client, master):
    """Resistenze, scudi e anti-cura valgono come all'inizio del turno in uno scontro: è lo stesso codice."""
    metti_hp(1000)
    dai(client, master, "Sanguinamento", valore=8, durata_s=12)
    dai(client, master, "Resistente", valore=50, durata_s=6)        # a tutti i tipi: vale per il primo scatto soltanto
    out = passa(client, master, 12, contesto="turno")[0]
    assert out["resources"]["hp"] == 1000 - 4 - 8 and out["scaduti"] == ["Resistente", "Sanguinamento"]
    # lo scudo assorbe anche il danno a turno, e si consuma
    dai(client, master, "Veleno", valore=10, durata_s=12)
    dai(client, master, "Scudo", valore=15, perenne=True)
    out = passa(client, master, 12, contesto="turno")[0]
    assert out["resources"]["hp"] == 988 - 5 and out["scatti"][0]["hp"] == -5
    assert addosso(client, master) == []  # lo scudo esaurito si toglie
    # la cura a turno non supera il massimo, e la «Ferita grave» la riduce
    metti_hp(HP_MAX - 3)
    dai(client, master, "Rigenerazione", valore=10, durata_s=12)
    out = passa(client, master, 12, contesto="turno")[0]
    assert out["resources"]["hp"] == HP_MAX and out["scatti"] == [{"nome": "Rigenerazione", "scatti": 2, "hp": 3, "nascosto": False}]
    metti_hp(100)
    dai(client, master, "Rigenerazione", valore=10, durata_s=6)
    dai(client, master, "Ferita grave", valore=50, durata_s=60)
    assert passa(client, master, 6, contesto="turno")[0]["resources"]["hp"] == 105
    # lo stesso numero di uno scontro: tre turni di Veleno a inizio turno, con lo stesso catalogo
    with SessionLocal() as db:
        tab = status.per_scontro(db)
    cb = E.combatant("x", "Prova", "alleati", 1000)
    s = E.new_state([cb], status=tab)
    E.add_status(E.Ctx(s, None, None), cb, cb, "Veleno", valore=7, turni=3)
    for _ in range(5):
        E.start_turn(E.Ctx(s, None, random.Random(1)), cb)
        E.end_turn_of(E.Ctx(s, None, random.Random(1)), cb)
    togli_tutto(client, master)
    metti_hp(1000)
    dai(client, master, "Veleno", valore=7, durata_s=18)
    assert passa(client, master, 30, contesto="turno")[0]["resources"]["hp"] == cb["hp"] == 1000 - 21


def _prova(client, master, pezzi, hp_iniziale, contesto="fuori"):
    """Kelvin con veleno, rigenerazione, scudo e un'emorragia perenne: fa passare il tempo a pezzi e dice come
    finisce (HP esatti, status con durata e intensità, e quanti HP ha tolto o dato in tutto ogni status)."""
    togli_tutto(client, master)
    metti_hp(hp_iniziale)
    dai(client, master, "Veleno", valore=10, durata_s=18)
    dai(client, master, "Rigenerazione", valore=4, durata_s=20)   # in un'altra fase: scatta a 2, 8, 14 e 20 secondi
    dai(client, master, "Scudo", valore=7, perenne=True)
    dai(client, master, "Sanguinamento", valore=1.5, perenne=True)
    fatto = {}
    for secondi in pezzi:
        for x in passa(client, master, secondi, contesto=contesto)[0]["scatti"]:
            fatto[x["nome"]] = fatto.get(x["nome"], 0) + x["hp"]
    c = scheda(client, master)
    return c["resources"], [(x["nome"], x["durata_s"], x["valore"]) for x in c["status"]],         {k: round(v, 6) for k, v in fatto.items()}


@pytest.mark.parametrize("hp_iniziale", [1500, HP_MAX - 0.5, 9, 0.4])
def test_result_does_not_depend_on_how_time_is_split(client, master, hp_iniziale):
    """D38 vale anche per gli status: 18 secondi in una volta = 6 secondi per tre volte, anche quando gli HP toccano
    il massimo o lo zero, anche con pezzi che non sono turni interi. Fuori dal combattimento gli HP si rigenerano
    intanto (Kelvin: 18,6 al minuto), quindi rigenerazione e scatti si intrecciano."""
    atteso = _prova(client, master, [24], hp_iniziale)
    for pezzi in ([6, 6, 6, 6], [18, 6], [5, 5, 8, 6], [1] * 24, [23, 1], [2, 22], [7, 7, 7, 3]):
        assert _prova(client, master, pezzi, hp_iniziale) == atteso, pezzi
    risorse_fine, addosso_fine, fatto = atteso
    if hp_iniziale == 1500:
        # in 24 secondi: tre scatti di Veleno (10, i primi 7 sullo scudo), quattro di emorragia (1,5), quattro cure (4),
        # e la rigenerazione fuori combattimento (18,6 al minuto)
        assert fatto == {"Veleno": -23, "Sanguinamento": -6, "Rigenerazione": 16}
        assert risorse_fine["hp"] == pytest.approx(1500 - 23 - 6 + 16 + 18.6 * 24 / 60)
        assert addosso_fine == [("Sanguinamento", None, 1.5)]  # veleno e cura scaduti, scudo esaurito, il perenne resta
    assert [x[0] for x in addosso_fine if x[1] is None][-1] == "Sanguinamento"


def test_perennial_tick_counts_seconds_since_its_last_tick(client, master):
    dai(client, master, "Veleno", valore=2, perenne=True)
    perso = []
    for secondi in (5, 5, 2, 6, 3, 3, 13):
        prima = hp(client, master)
        passa(client, master, secondi, contesto="turno")
        perso.append(prima - hp(client, master))
    assert perso == [0, 2, 2, 2, 0, 2, 4]   # uno scatto ogni 6 secondi trascorsi, comunque arrivino
    with SessionLocal() as db:
        assert [r.scatto_s for r in db.scalars(select(StatusIstanza))] == [1]  # 37 secondi: sei scatti e un secondo
    assert addosso(client, master) == [("Veleno", 1, None, 0, 2)]


def test_a_long_time_with_a_tick_status_is_handled(client, master, monkeypatch):
    """Una situazione ferma (a terra con un veleno perenne, o al massimo con una rigenerazione perenne) si salta in un
    passo: un anno non costa un anno di calcoli. Una che non si ferma, oltre un limite, va fatta passare in più volte."""
    metti_hp(50)
    dai(client, master, "Veleno", valore=1000, perenne=True)
    out = passa(client, master, 366 * 24 * 3600, contesto="turno")[0]
    assert out["resources"]["hp"] == 0 and out["a_terra"] is True
    # a zero HP uno status non ha più nulla su cui agire: conta solo lo scatto che ha tolto gli ultimi 50
    assert out["scatti"] == [{"nome": "Veleno", "scatti": 1, "hp": -50, "nascosto": False}]
    assert "Veleno −50 HP, HP a zero" in registro(client, master)[-1]
    # fuori dal combattimento gli HP risalgono fra uno scatto e l'altro (1,86 a turno) e il veleno li riazzera
    out = passa(client, master, 3600)[0]
    assert out["resources"]["hp"] == 0 and out["scatti"][0]["scatti"] == 600 and out["scatti"][0]["hp"] == pytest.approx(-1116)
    assert out["recuperato"]["hp"] == pytest.approx(1116)
    togli_tutto(client, master)
    metti_hp(HP_MAX)
    dai(client, master, "Rigenerazione", valore=5, perenne=True)
    out = passa(client, master, 30 * 24 * 3600)[0]
    assert out["resources"]["hp"] == HP_MAX and out["scatti"] == []  # nessun HP cambiato: niente da raccontare
    # oltre il limite: errore chiaro e nulla di scritto
    togli_tutto(client, master)
    dai(client, master, "Veleno", valore=1, perenne=True)
    monkeypatch.setattr(tempo, "MAX_SCATTI", 5)
    with SessionLocal() as db:
        ctx = next(c["id"] for c in risorse.contesti(db) if c["turno_scontro"])
    prima = scheda(client, master)
    r = client.post("/api/tempo/avanza", json={"char_ids": [1], "secondi": 60, "contesto_id": ctx}, headers=master)
    assert r.status_code == 422 and "in più volte" in r.json()["detail"]
    assert scheda(client, master) == prima
    assert passa(client, master, 30, contesto="turno")[0]["resources"]["hp"] == HP_MAX - 5


def test_time_ticks_for_any_bearer_and_end_turn_on_the_sheet_is_time(client, master, p1):
    # un PNG con i suoi HP: stessa operazione
    with SessionLocal() as db:
        npc = Npc(name="Oste", level=3)
        db.add(npc)
        db.flush()
        risorse.assegna(db, npc, risorse.per_codice(db, "HP")["id"], attuale=40)
        SI.applica_con_regole(db, npc, "Veleno", durata_s=12, valore=6)
        ctx = next(c["id"] for c in risorse.contesti(db) if c["turno_scontro"])
        esito = tempo.avanza_tempo(db, [npc], 12, ctx)[0]
        assert [(t["nome"], t["scatti"], t["hp"]) for t in esito["durata_status"]["scatti"]] == [("Veleno", 2, -12)]
        assert [r.attuale for r in risorse._righe(db, npc)] == [28] and SI.di(db, npc) == []
        db.rollback()
    # la «Fine turno» della plancia è un turno che passa: lo status scatta e scala (lo fa il giocatore stesso)
    dai(client, master, "Rigenerazione", valore=25, durata_s=12)
    r = client.post("/api/characters/1/combat/end-turn", headers=p1).json()
    assert r["resources"]["hp"] == HP_KELVIN + 25 and [(s["nome"], s["turni"]) for s in r["status"]] == [("Rigenerazione", 1)]
    assert r["combat"]["log"][-1].endswith("Rigenerazione: +25 HP.")


# ================================================================ D49 e D51: cosa resta dopo lo scontro

def test_control_statuses_stay_and_bond_and_taunt_end_with_the_fight(client, master):
    give(client, master, 1, "Stordisciti", M(EFF("status_applica", lato="se", status="Stordito", turni=4), mp=0))
    give(client, master, 1, "Taci", M(EFF("status_applica", lato="alleato", status="Silenzio", turni=4), mp=0))
    give(client, master, 1, "Sfida", M(EFF("status_applica", lato="se", status="Provocato", turni=5), mp=0))
    give(client, master, 1, "Vincolo", M(EFF("legame", lato="alleato", pct=50, turni=5), mp=0))
    with SessionLocal() as db:  # un derivato eredita il flag: finisce anche lui con lo scontro
        # D122: qui il genitore e il derivato devono convivere: il ramo lo dichiara
        status.modifica(db, status.id_di(db, "Provocato"), unibile=True)
        status.crea(db, "Provocato a morte", parent_id=status.id_di(db, "Provocato"))
        assert status.ha_flag(db, status.id_di(db, "Provocato a morte"), "termina_con_scontro")
        assert [d["nome"] for d in status.definizioni(db) if "termina_con_scontro" in d["flags"]] == [
            "Provocato", "Legame", "Provocato a morte"]
        db.commit()
    dai(client, master, "Provocato a morte", durata_s=600)        # dati dal Master prima dello scontro
    dai(client, master, "Sonno", i=2, durata_s=600)
    dai(client, master, "Congelato", i=2, durata_s=120)
    sc = start(client, master)
    for ab, su in (("Sfida", "p1"), ("Vincolo", "p2"), ("Taci", "p2"), ("Stordisciti", "p1")):
        sc = azione(client, master, sc, ab, su)
    assert [n for n, _ in nomi(sc["state"]["combattenti"]["p1"])] == ["Provocato a morte", "Provocato", "Stordito"]
    assert [n for n, _ in nomi(sc["state"]["combattenti"]["p2"])] == ["Sonno", "Congelato", "Legame", "Silenzio"]
    chiuso = chiudi(client, master, sc)
    # D49: gli status di controllo restano addosso; D51: Legame e Provocato (e chi ne deriva) no
    assert addosso(client, master) == [("Stordito", 1, 24, 4, 0)]
    assert [x[0] for x in addosso(client, master, 2)] == ["Sonno", "Congelato", "Silenzio"]
    testi = [r["t"] for r in chiuso["state"]["registro"]]
    assert testi[-3:] == ["Finiscono con lo scontro su Kelvin: Provocato a morte, Provocato.",
                          "Finiscono con lo scontro su Eric: Legame.", "Scontro chiuso."]
    # il Master fa passare il tempo, o li toglie a mano (D49)
    assert [p["scaduti"] for p in passa(client, master, 24, ids=(1, 2))] == [["Stordito"], ["Silenzio"]]
    assert addosso(client, master) == [] and [x[0] for x in addosso(client, master, 2)] == ["Sonno", "Congelato"]
    # nello scontro successivo chi è ancora addormentato entra addormentato, e non può agire
    sc = start(client, master)
    assert [n for n, _ in nomi(sc["state"]["combattenti"]["p2"])] == ["Sonno", "Congelato"]
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=master, json={
        "version": sc["version"], "attore": "p2", "abilita": "Attacco", "bersagli": ["n1"], "forza": True})
    assert r.status_code == 422 and "non può agire (Sonno, Congelato)" in r.json()["detail"]


# ================================================================ D50: morte e rinascita

def test_death_clears_statuses_except_the_persistent_ones_and_applies_its_two(client, master, p1):
    with SessionLocal() as db:
        # D122: «unibile» perché la maledizione e la sua forma antica convivano
        m = status.crea(db, "Maledizione", polarita="cattivo", flags=["persiste_alla_morte"], unibile=True)
        status.crea(db, "Maledizione antica", parent_id=m.voce_id)  # il flag si eredita per derivazione
        db.commit()
    for nome, kw in (("Veleno", dict(valore=5, durata_s=600)), ("Scudo", dict(valore=100, perenne=True)),
                     ("Maledizione", dict(perenne=True)), ("Maledizione antica", dict(durata_s=9000)),
                     ("Stordito", dict(durata_s=60, visibile=False)), ("Forma", dict(perenne=True))):
        dai(client, master, nome, **kw)
    # «Nuovo scontro» non tocca gli status
    r = client.post("/api/characters/1/combat/reset", headers=p1).json()
    assert [s["nome"] for s in r["status"]] == ["Veleno", "Scudo", "Maledizione", "Maledizione antica", "Forma"]
    r = client.post("/api/characters/1/death", json={"hubris": False, "respawn": "checkpoint"}, headers=p1).json()
    # benefici e dannosi spariscono allo stesso modo; restano le maledizioni; arrivano i due status della morte
    assert [(s["nome"], s["durata_s"]) for s in r["status"]] == [
        ("Maledizione", None), ("Maledizione antica", 9000), ("Debolezza post-mortem", 3600), ("Slancio di rinascita", 1800)]
    d = r["death"]
    assert d["persi"] == ["Veleno", "Scudo", "Forma"]  # lo Stordito nascosto è sparito, ma al giocatore non si nomina
    assert [(s["nome"], s["descrizione"], s["durata_s"]) for s in d["status"]] == [
        ("Debolezza post-mortem", "−10% a tutte le statistiche.", 3600), ("Slancio di rinascita", "+50% EXP.", 1800)]
    assert (d["malus"], d["bonus"]) == ("−10% a tutte le statistiche per 1 ora", "+50% EXP per 30 minuti")
    testi = [x.split(" · ", 1)[1] for x in r["combat"]["log"]]
    assert testi[1:3] == ["Status persi con la morte: Veleno, Scudo, Forma.",
                          "Status ricevuti: Debolezza post-mortem (1 ora), Slancio di rinascita (30 minuti)."]
    assert [s["nome"] for s in scheda(client, master)["status"]] == [s["nome"] for s in r["status"]]  # nessuno nascosto rimasto
    # sono status come gli altri: scadono con il tempo (finché non ci sono i modificatori non cambiano i numeri)
    assert passa(client, master, 1800)[0]["scaduti"] == ["Slancio di rinascita"]
    assert ("Debolezza post-mortem", 1, 1800, 300, 0) in addosso(client, master)
    # una seconda morte non li cancella: il malus si somma (D57, passo 6c-3) e torna alla durata piena; il bonus,
    # che era scaduto, arriva di nuovo
    r = client.post("/api/characters/1/death", json={"hubris": True, "respawn": "here"}, headers=p1).json()
    assert [(s["nome"], s["stack"], s["durata_s"]) for s in r["status"]] == [
        ("Maledizione", 1, None), ("Maledizione antica", 1, 7200), ("Debolezza post-mortem", 2, 3600), ("Slancio di rinascita", 1, 1800)]
    assert r["death"]["persi"] == []
    # un livello protetto: gli status si perdono lo stesso, ma malus e bonus non arrivano
    body = {"name": "Nuovo1", "classe_id": id_classe("Mago"), "stats": {"STR": 10, "DEX": 10, "VIT": 10, "INT": 30}, "regno_id": "qadesh"}
    nid = client.post("/api/characters", json=body, headers=p1).json()["id"]
    dai(client, master, "Veleno", i=nid, valore=1, durata_s=60)
    r = client.post(f"/api/characters/{nid}/death", json={"hubris": True, "respawn": "checkpoint"}, headers=p1).json()
    assert r["status"] == [] and r["death"] == {"lost": 0, "malus": "", "bonus": "", "protected": True, "status": [], "persi": ["Veleno"]}
    # il Master ha archiviato lo status del malus: la morte non lo applica più (e non si rompe)
    with SessionLocal() as db:
        catalogo.archivia(db, db.get(Status, status.id_di(db, "Debolezza post-mortem")).voce)
        db.commit()
    r = client.post("/api/characters/2/death", json={"hubris": False, "respawn": "checkpoint"}, headers=master).json()
    assert [s["nome"] for s in r["status"]] == ["Slancio di rinascita"]
    assert (r["death"]["malus"], r["death"]["bonus"]) == ("", "+50% EXP per 30 minuti")


def test_death_statuses_are_found_by_flag_not_by_name(client, master):
    with SessionLocal() as db:
        v = db.get(Status, status.id_di(db, "Debolezza post-mortem")).voce
        catalogo.rinomina(db, v, "Spossatezza")
        v.descrizione = "−20% a tutte le statistiche."
        db.get(Status, v.id).durata_suggerita_s = 7200
        db.commit()
        assert SI.di_base(db, "malus_morte")["nome"] == "Spossatezza" and SI.di_base(db, "bonus_morte")["nome"] == "Slancio di rinascita"
    r = client.post("/api/characters/1/death", json={"hubris": False, "respawn": "checkpoint"}, headers=master).json()
    assert r["death"]["malus"] == "−20% a tutte le statistiche per 2 ore"
    assert [(s["nome"], s["durata_s"]) for s in r["status"]] == [("Spossatezza", 7200), ("Slancio di rinascita", 1800)]


# ================================================================ D52: un solo elenco di status

def test_ability_used_from_the_sheet_applies_statuses_on_the_bearer(client, master, p1):
    give(client, master, 1, "Autoveleno", M(EFF("status_applica", F("fissa", min=5), lato="se", status="Veleno", turni=3), mp=0))
    give(client, master, 1, "Guardia", TPL[9])                    # Scudo 150, tre turni, su un alleato
    give(client, master, 1, "Pugno", M(EFF("danno", F("fissa", min=40, tipo="fisico"), lato="alleato"), mp=0, tiro_colpire=False))
    give(client, master, 1, "Gela", M(EFF("status_applica", lato="alleato", status="Gelo", turni=3), mp=0))
    out = usa(client, p1, 1, "Autoveleno")
    assert "effects" not in out["character"]["combat"]
    assert [(s["nome"], s["stack"], s["durata_s"], s["valore"]) for s in out["character"]["status"]] == [("Veleno", 1, 18, 5)]
    # la seconda volta valgono le regole di uno scontro: gli stack si sommano sulla stessa istanza
    out = usa(client, p1, 1, "Autoveleno")
    assert [(s["nome"], s["stack"], s["durata_s"]) for s in out["character"]["status"]] == [("Veleno", 2, 18)]
    with SessionLocal() as db:
        riga = db.scalar(select(StatusIstanza))
        assert (riga.pg_id, riga.stack, riga.applicata_da) == (1, 2, db.get(Character, 1).owner_id)
    # su un altro PG: lo status finisce addosso a lui, e lo scudo che ha addosso assorbe il colpo successivo
    usa(client, master, 1, "Guardia", {"tipo": "pg", "id": 2})
    assert addosso(client, master, 2) == [("Scudo", 1, 18, 3, 150)]
    prima = hp(client, master, 2)
    out = usa(client, master, 1, "Pugno", {"tipo": "pg", "id": 2})
    (nome, _, _, _, resto), = addosso(client, master, 2)
    assert hp(client, master, 2) == prima and nome == "Scudo" and 0 < resto < 150
    assert any(x.startswith("Scudo di Eric assorbe") for x in out["eventi"])
    # il tempo li fa scadere e scattare come ogni altro status
    assert passa(client, master, 18, contesto="turno")[0]["scatti"] == [{"nome": "Veleno", "scatti": 3, "hp": -30, "nascosto": False}]
    # una combinazione riconosciuta apre la richiesta al Master, come in uno scontro
    regola(client, master, "Bagnato", "Gelo", "Congelato")
    dai(client, master, "Bagnato", i=2)
    usa(client, master, 1, "Gela", {"tipo": "pg", "id": 2})
    with SessionLocal() as db:
        tk = db.scalar(select(Ticket).where(Ticket.decisione_tipo == status.TIPO_DECISIONE))
        assert tk is not None and tk.contenuto["pg_id"] == 2 and tk.contenuto["scontro_id"] is None
    # chi è stordito non usa abilità nemmeno dalla scheda, finché il Master non fa passare il tempo o lo toglie
    dai(client, master, "Stordito", durata_s=60)
    assert "non può agire (Stordito)" in usa(client, p1, 1, "Autoveleno", atteso=422)["detail"]
    passa(client, master, 60)
    usa(client, p1, 1, "Autoveleno")


def test_manual_damage_goes_through_shield_statuses_in_order(client, master, p1):
    dai(client, master, "Scudo", valore=30, durata_s=60)
    with SessionLocal() as db:  # un secondo scudo, derivato: si riconosce dal flag, non dal nome
        status.modifica(db, status.id_di(db, "Scudo"), unibile=True)  # D122: i due scudi convivono
        status.crea(db, "Barriera", parent_id=status.id_di(db, "Scudo"))
        db.commit()
    dai(client, master, "Barriera", valore=50, perenne=True)
    url = "/api/characters/1/combat/action"
    r = client.post(url, json={"type": "damage", "amount": 45}, headers=p1).json()
    assert r["resources"]["hp"] == HP_KELVIN and [(s["nome"], s["valore"]) for s in r["status"]] == [("Barriera", 35)]
    assert [x.split(" · ", 1)[1] for x in r["combat"]["log"][-2:]] == ["Scudo assorbe 30 danni e si dissolve.", "Barriera assorbe 15 danni."]
    r = client.post(url, json={"type": "damage", "amount": 100}, headers=p1).json()
    assert r["resources"]["hp"] == HP_KELVIN - 65 and r["status"] == []
    # un altro status, per quanto intenso, non assorbe
    dai(client, master, "Potenziato", valore=500, durata_s=60)
    r = client.post(url, json={"type": "damage", "amount": 10}, headers=p1).json()
    assert r["resources"]["hp"] == HP_KELVIN - 75


def test_master_sees_statuses_already_on_before_a_fight_and_on_the_board(client, master, p1):
    dai(client, master, "Marchio", valore=10, durata_s=30)
    dai(client, master, "Scudo", valore=20, perenne=True, visibile=False)
    cand = client.get("/api/scontri/candidati", headers=master).json()
    k = next(c for c in cand["characters"] if c["id"] == 1)
    assert [(s["nome"], s["durata_s"], s["turni"], s["visibile"]) for s in k["status"]] == [("Marchio", 30, 5, True), ("Scudo", None, 0, False)]
    assert next(c for c in cand["characters"] if c["id"] == 2)["status"] == []
    assert client.get("/api/scontri/candidati", headers=p1).status_code == 403
    board = client.get("/api/forge/board", headers=master).json()
    pc = next(p for p in board["party"] if p["id"] == 1)
    assert [(s["nome"], s["visibile"]) for s in pc["status"]] == [("Marchio", True), ("Scudo", False)] and "effects" not in pc
    # è solo un'informazione: avviando lo scontro nulla si toglie, e chi entra li porta con sé
    sc = start(client, master)
    assert [n for n, _ in nomi(sc["state"]["combattenti"]["p1"])] == ["Marchio", "Scudo"]
    assert [x[0] for x in addosso(client, master)] == ["Marchio", "Scudo"]


# ================================================================ D53: status nascosti

def cieco(risposta, nome="Veleno"):
    """Il nome dello status nascosto non compare in nessun punto di ciò che un giocatore riceve."""
    testo = json.dumps(risposta, ensure_ascii=False)
    assert nome not in testo, testo[max(0, testo.index(nome) - 200):testo.index(nome) + 200]


def test_hidden_status_acts_but_never_reaches_the_player_on_the_sheet(client, master, p1):
    out = dai(client, master, "Veleno", valore=5, durata_s=24, visibile=False)
    assert out["registro"] == ["Kelvin: Veleno (4 turni)."] and [(s["nome"], s["visibile"]) for s in out["status"]] == [("Veleno", False)]
    # il Master lo vede (scheda, rotte degli status, plancia di comando); il giocatore no, su nessuna rotta
    assert [(s["nome"], s["visibile"]) for s in scheda(client, master)["status"]] == [("Veleno", False)]
    assert client.get("/api/status/portatori/pg/1", headers=master).json()["status"][0]["nome"] == "Veleno"
    assert scheda(client, p1)["status"] == []
    assert client.get("/api/status/portatori/pg/1", headers=p1).status_code == 403
    assert client.get("/api/status", headers=p1).status_code == 403
    for metodo, url, corpo in (
            ("GET", "/api/characters/1", None), ("GET", "/api/characters", None),
            ("PATCH", "/api/characters/1", {"resources": {"mp": 100}}),
            ("POST", "/api/characters/1/combat/action", {"type": "damage", "amount": 1}),
            ("POST", "/api/characters/1/combat/action", {"type": "heal", "amount": 1}),
            ("POST", "/api/characters/1/combat/action", {"type": "spend_mp", "amount": 1}),
            ("POST", "/api/characters/1/combat/reset", None),
            ("POST", "/api/characters/1/combat/end-turn", None),
            ("GET", "/api/characters/1/abilita", None),
            ("POST", "/api/characters/1/level-up", None),
            ("GET", "/api/tickets", None)):
        r = client.request(metodo, url, headers=p1, json=corpo)
        assert r.status_code == 200, (url, r.text)
        cieco(r.json())
    # agisce comunque: la «Fine turno» ha tolto 5 HP, e il registro lo dice senza il nome
    assert hp(client, p1) == HP_KELVIN - 5 and "−5 HP." in registro(client, p1)
    # il tempo fatto passare dal Master: a lui la risposta nomina tutto, il registro del PG no
    out = passa(client, master, 18, contesto="turno")[0]
    assert out["scatti"] == [{"nome": "Veleno", "scatti": 3, "hp": -15, "nascosto": True}] and out["scaduti"] == ["Veleno"]
    riga = registro(client, p1)[-1]
    assert "altro −15 HP" in riga and "terminati" not in riga
    cieco(scheda(client, p1))
    assert hp(client, p1) == HP_KELVIN - 20 and scheda(client, master)["status"] == []
    # il Master lo modifica e lo toglie senza che il registro del giocatore lo nomini
    iid = dai(client, master, "Veleno", valore=5, durata_s=600, visibile=False)["status"][0]["id"]
    assert client.patch(f"/api/status/istanze/{iid}", json={"stack": 2, "durata_s": 60}, headers=master).status_code == 200
    cieco(scheda(client, p1))
    # uno scudo nascosto assorbe il danno dato a mano, senza dire come si chiama
    dai(client, master, "Scudo", valore=10, perenne=True, visibile=False)
    r = client.post("/api/characters/1/combat/action", json={"type": "damage", "amount": 4}, headers=p1).json()
    assert r["resources"]["hp"] == HP_KELVIN - 20 and r["status"] == [] and r["combat"]["log"][-1].endswith("Uno scudo assorbe 4 danni.")
    cieco([r["status"], r["combat"]], "Scudo")   # (uno scudo vero, nell'inventario, Kelvin lo ha)
    # la morte lo toglie senza nominarlo
    r = client.post("/api/characters/1/death", json={"respawn": "here"}, headers=p1).json()
    cieco(r)
    cieco([r["status"], r["combat"], r["death"]], "Scudo")
    assert r["death"]["persi"] == [] and [s["nome"] for s in r["status"]] == ["Debolezza post-mortem", "Slancio di rinascita"]
    # il Master può mostrarlo e nasconderlo quando vuole
    iid = next(x["id"] for x in dai(client, master, "Marchio", valore=10, durata_s=600, visibile=False)["status"] if x["nome"] == "Marchio")
    assert "Marchio" not in [s["nome"] for s in scheda(client, p1)["status"]]
    r = client.patch(f"/api/status/istanze/{iid}", json={"visibile": True}, headers=master).json()
    assert [s["visibile"] for s in r["status"] if s["nome"] == "Marchio"] == [True]
    assert "Marchio" in [s["nome"] for s in scheda(client, p1)["status"]]
    client.patch(f"/api/status/istanze/{iid}", json={"visibile": False}, headers=master)
    assert "Marchio" not in [s["nome"] for s in scheda(client, p1)["status"]]


def test_hidden_status_in_a_fight_is_not_in_the_state_nor_in_the_log_of_a_player(client, master, p1, p2):
    dai(client, master, "Veleno", valore=5, durata_s=6, visibile=False)        # scatta all'inizio del turno, poi scade
    dai(client, master, "Potenziato", valore=10, durata_s=600, visibile=False)
    dai(client, master, "Stordito", i=2, durata_s=600, visibile=False)
    dai(client, master, "Marchio", i=2, valore=30, durata_s=600)                # uno visibile, per confronto
    sc = start(client, master)                                                  # il Master riceve tutto
    assert [(s["nome"], s.get("nascosto")) for s in sc["state"]["combattenti"]["p1"]["status"]] == [("Veleno", True), ("Potenziato", True)]
    testi_m = [r["t"] for r in sc["state"]["registro"]]
    assert "Veleno su Kelvin." in testi_m and "Kelvin subisce 5 danni Veleno. HP 2.405." in testi_m
    assert "Kelvin subisce 5 danni. HP 2.405." not in testi_m                   # la riga scritta per i giocatori

    def vista(h):
        r = client.get("/api/scontri/attivo", headers=h)
        assert r.status_code == 200, r.text
        return r.json()["scontro"]

    for h in (p1, p2):
        g = vista(h)
        for nome in ("Veleno", "Potenziato", "Stordito"):
            cieco(g, nome)
        assert g["state"]["combattenti"]["p1"]["status"] == []
        assert [s["nome"] for s in g["state"]["combattenti"]["p2"]["status"]] == ["Marchio"]
        testi = [r["t"] for r in g["state"]["registro"]]
        assert "Kelvin subisce 5 danni. HP 2.405." in testi and all("per" not in r or r["per"] == "giocatori" for r in g["state"]["registro"])
        assert g["state"]["combattenti"]["p1"]["hp"] == HP_KELVIN - 5           # agisce comunque
    # uno scudo nascosto su un nemico: assorbe il colpo del giocatore, che non ne legge il nome né in anteprima né dopo
    lupo = sc["state"]["combattenti"]["n1"]["creatura_id"]
    r = client.post(f"/api/status/portatori/creatura/{lupo}", headers=master,
                    json={"status": "Scudo", "valore": 100000, "durata_s": 600, "visibile": False})
    assert r.status_code == 201, r.text
    r = client.post(f"/api/status/portatori/creatura/{lupo}", headers=master,
                    json={"status": "Invulnerabile", "durata_s": 6, "visibile": False})
    assert r.status_code == 201, r.text
    ant = client.post(f"/api/scontri/{sc['id']}/anteprima", headers=p1, json={"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"]})
    assert ant.status_code == 200, ant.text
    for nome in ("Scudo", "nvulnerabile", "Veleno", "Potenziato"):
        cieco({k: v for k, v in ant.json().items() if k != "passi"}, nome)
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=p1, json={
        "version": vista(p1)["version"], "attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "tiri": {"colpo:n1": 1}})
    assert r.status_code == 200, r.text
    g = r.json()
    for nome in ("Scudo", "nvulnerabile", "Veleno", "Potenziato"):
        cieco({**g, "result": {k: v for k, v in g["result"].items() if k != "passi"}}, nome)
    assert g["state"]["combattenti"]["n1"]["status"] == [] and "Lupo A non subisce danni." in [e["t"] for e in g["result"]["eventi"]]
    m = vista(master)
    assert [s["nome"] for s in m["state"]["combattenti"]["n1"]["status"]] == ["Scudo", "Invulnerabile"]
    assert "Lupo A è invulnerabile." in [x["t"] for x in m["state"]["registro"]]
    # tolta l'invulnerabilità, è lo scudo nascosto ad assorbire: il giocatore legge il colpo, non lo scudo
    iid = next(s["istanza"] for s in m["state"]["combattenti"]["n1"]["status"] if s["nome"] == "Invulnerabile")
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/n1", headers=master, json={"version": m["version"], "rimuovi_istanza": iid})
    assert r.status_code == 200, r.text
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=master, json={
        "version": r.json()["version"], "attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "tiri": {"colpo:n1": 1}, "forza": True})
    assert r.status_code == 200, r.text
    assert any(e["t"].startswith("Scudo di Lupo A assorbe") for e in r.json()["result"]["eventi"])   # il Master lo legge
    g = vista(p1)
    cieco(g, "Scudo")
    cieco(g, "nvulnerabile")
    sc = vista(master)
    # il giocatore chiude il suo turno: il Veleno scade, Eric (stordito di nascosto) salta il turno
    r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=p1)
    assert r.status_code == 200, r.text
    g = r.json()
    for nome in ("Veleno", "Potenziato", "Stordito"):
        cieco(g, nome)
    assert "Eric salta il turno." in [e["t"] for e in g["result"]["eventi"]]
    m = vista(master)
    testi_m = [r["t"] for r in m["state"]["registro"]]
    assert "Terminati su Kelvin: Veleno." in testi_m and "Eric salta il turno (Stordito)." in testi_m
    assert "Eric salta il turno." not in testi_m
    # il Master toglie il Potenziato nascosto e imposta gli HP: i giocatori leggono solo la parte che possono vedere
    iid = next(s["istanza"] for s in m["state"]["combattenti"]["p1"]["status"] if s["nome"] == "Potenziato")
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/p1", headers=master,
                    json={"version": m["version"], "rimuovi_istanza": iid, "hp": 99.6})
    assert r.status_code == 200, r.text
    assert r.json()["state"]["registro"][-1]["t"] == "Master: Kelvin — HP 99, rimosso Potenziato."   # per difetto (D54)
    g = vista(p1)
    cieco(g, "Potenziato")
    assert g["state"]["registro"][-1]["t"] == "Master: Kelvin — HP 99."
    # uno status nascosto che si combina, o che un'abilità somma a se stesso, resta nascosto
    with SessionLocal() as db:
        c = db.get(Character, 1)
        SI.applica_con_regole(db, c, "Gelo", durata_s=600, visibile=False)
        SI.applica_con_regole(db, c, "Gelo", durata_s=600)                      # si somma a quello nascosto: resta com'era
        assert [(x["nome"], x["stack"], x["visibile"]) for x in SI.di(db, c, nascosti=True)] == [("Gelo", 2, False)]
        assert SI.di(db, c) == []
        esito = SI.applica_con_regole(db, c, "Gelo", durata_s=600)              # terzo stack: diventa Congelato, nascosto anche lui
        assert [(x["nome"], x["visibile"]) for x in SI.di(db, c, nascosti=True)] == [("Congelato", False)]
        assert esito["registro_pubblico"] == [] and len(esito["registro"]) == 3
        db.rollback()


def test_hidden_status_and_abilities_used_from_the_sheet(client, master, p1):
    give(client, master, 1, "Sparisci", M(EFF("status_applica", lato="se", status="Invisibile", turni=3), mp=0))
    give(client, master, 1, "Autoveleno", M(EFF("status_applica", F("fissa", min=5), lato="se", status="Veleno", turni=3), mp=0))
    dai(client, master, "Rivelato", perenne=True, visibile=False)
    # il Master legge perché non è successo nulla; il giocatore no, né nella risposta né nel registro del PG
    out = usa(client, master, 1, "Sparisci")
    assert "Kelvin è rivelato: niente invisibilità." in out["eventi"] and [s["nome"] for s in out["character"]["status"]] == ["Rivelato"]
    with SessionLocal() as db:  # la riga è andata nel registro del PG solo se pubblica: qui no
        assert not any("rivelato" in x for x in db.get(Character, 1).combat["log"])
    out = usa(client, p1, 1, "Sparisci")
    cieco(out, "ivelato")
    assert out["character"]["status"] == [] and out["eventi"] == ["Kelvin usa Sparisci su Kelvin."]
    # un'abilità che somma uno stack a uno status nascosto non lo rivela
    dai(client, master, "Veleno", valore=5, durata_s=600, visibile=False)
    out = usa(client, p1, 1, "Autoveleno")
    cieco([out["eventi"], out["character"]["status"], out["character"]["combat"]])  # (l'abilità stessa lo nomina, è sua)
    assert [(s["nome"], s["stack"], s["visibile"]) for s in scheda(client, master)["status"]] == [("Rivelato", 1, False), ("Veleno", 2, False)]
    # stordito di nascosto: non può agire, e l'errore non dice perché
    dai(client, master, "Stordito", durata_s=60, visibile=False)
    assert usa(client, p1, 1, "Autoveleno", atteso=422)["detail"] == "Kelvin non può agire."


# ================================================================ D54: le risorse si scrivono per difetto

def test_resource_values_are_written_rounded_down_and_kept_exact(client, master, p1):
    with SessionLocal() as db:
        c = db.get(Character, 1)
        risorse.scrivi(c, {"hp": 99.6, "mp": 99.6}, rules_input(c))
        db.commit()
    url = "/api/characters/1/combat/action"
    # il costo si confronta con il valore esatto, e ciò che si legge è ciò che si può spendere
    r = client.post(url, json={"type": "spend_mp", "amount": 100}, headers=p1)
    assert r.status_code == 422 and r.json()["detail"] == "MP insufficienti: servono 100, disponibili 99."
    r = client.post(url, json={"type": "spend_mp", "amount": 99}, headers=p1).json()
    assert r["resources"]["mp"] == pytest.approx(0.6) and r["combat"]["log"][-1].endswith("Spesi 99 MP. MP 0.")
    r = client.post(url, json={"type": "damage", "amount": 10}, headers=p1).json()
    assert r["resources"]["hp"] == 89.6 and r["combat"]["log"][-1].endswith("Subiti 10 danni. HP 89.")
    r = client.post(url, json={"type": "heal", "amount": 5}, headers=p1).json()
    assert r["resources"]["hp"] == 94.6 and r["combat"]["log"][-1].endswith("Cura: +5 HP. HP 94.")
    # nel motore: una quantità si arrotonda, il valore di una risorsa si scrive per difetto
    assert (E.fmt(99.6), E.fmt_res(99.6), E.fmt_res(100), E.fmt_res(0.1 + 0.2 + 99.7), E.fmt_res(2410.9)) == ("100", "99", "100", "100", "2.410")
    cb = E.combatant("x", "Prova", "alleati", 100)
    s = E.new_state([cb])
    E.deal(E.Ctx(s, None, None), cb, cb, 10.4, "puro", can_crit=False)
    E.heal(E.Ctx(s, None, None), cb, cb, 5.2)
    assert [r["t"] for r in s["registro"]] == ["Prova subisce 10 danni puro. HP 89.", "Prova recupera 5 HP. HP 94."]
    assert cb["hp"] == pytest.approx(94.8)
    assert rules.resource_errors({"hp": 3000.7}, {"hp": 2890}) == ["HP oltre il massimo (3.000 su 2.890)."]


# ================================================================ revisione 0011

def colonne(tabella):
    return {c["name"] for c in inspect(engine).get_columns(tabella)}


def controlla_0011(db):
    defs = {d["nome"]: d for d in status.definizioni(db) if d["nome"] not in STATUS_PASSO9}  # «All In»: passo 9
    assert len(defs) == 38 and list(defs)[-3:] == ["Bagnato", "Debolezza post-mortem", "Slancio di rinascita"]
    assert {k: d["durata_suggerita_s"] for k, d in defs.items() if d["durata_suggerita_s"] is not None} == revisione().DURATE
    assert sorted(k for k, d in defs.items() if "termina_con_scontro" in d["flags"]) == ["Legame", "Provocato"]
    assert sorted(k for k, d in defs.items() if "persiste_alla_morte" in d["flags"]) == ["Debolezza post-mortem", "Slancio di rinascita"]
    assert (SI.di_base(db, "malus_morte")["nome"], SI.di_base(db, "bonus_morte")["nome"]) == ("Debolezza post-mortem", "Slancio di rinascita")
    assert {"visibile_al_giocatore", "scatto_s"} <= colonne("status_istanza")


def test_revision_on_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = [scheda(client, master, i) for i in (1, 2, 3)]
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and esito["a"] == ultima_revisione() and verifica(engine) == []
    with SessionLocal() as db:
        controlla_0011(db)
    engine.dispose()
    dopo = [scheda(client, master, i) for i in (1, 2, 3)]
    senza = senza_id_risorse  # id del catalogo: risorse e statistiche dei contributi
    assert [senza(c) for c in dopo] == [senza(c) for c in prima]  # nessun valore dei personaggi cambia


def test_revision_on_a_0010_db_and_back(client, master, caplog):
    dai(client, master, "Veleno", valore=2, perenne=True, visibile=False)
    dai(client, master, "Scudo", valore=10, durata_s=60)
    dai(client, master, "Bagnato", i=2)
    passa(client, master, 4, contesto="turno")                 # il veleno perenne conta 4 secondi verso il suo scatto
    with SessionLocal() as db:
        assert [(r.visibile_al_giocatore, r.scatto_s) for r in db.scalars(select(StatusIstanza).order_by(StatusIstanza.id))] \
            == [(False, 4), (True, 0), (True, 0)]
        ultimo = SI.applica(db, db.get(Character, 3), sid("Veleno"))  # un id usato e poi cancellato non si riusa mai
        ultimo_id = ultimo.id
        SI.rimuovi(db, ultimo)
        c = db.get(Character, 3)  # un «effetto» scritto a mano, com'era prima: non si converte, si elenca
        c.combat = {**(c.combat or {}), "effects": [{"name": "Emorragia", "kind": "bad", "text": "−3 HP/turno", "turns": 2, "hpPerTurn": -3},
                                                    {"name": "Scudo Magico", "kind": "good", "turns": 3, "absorb": 50}]}
        flag_modified(c, "combat")
        db.commit()
        nome3 = c.name
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0010")
    engine.dispose()
    assert not {"visibile_al_giocatore", "scatto_s"} & colonne("status_istanza")
    with engine.connect() as c:
        st, vf, si = (Table(n, MetaData(), autoload_with=c) for n in ("status", "voce_flag", "status_istanza"))
        # le voci non si cancellano mai, tranne la «Sfortuna», che nasce con la 0039 e se ne va con lei (scelta 2578)
        assert c.scalar(select(func.count()).select_from(st)) == 38 + len(STATUS_PASSO9) - 1
        # «All In» (passo 9) tiene la sua durata: non è fra quelle della 0011
        assert c.scalar(select(func.count()).select_from(st).where(st.c.durata_suggerita_s.is_not(None))) == len(STATUS_PASSO9) - 1
        assert c.scalar(select(func.count()).select_from(vf).where(vf.c.flag.in_(
            ("termina_con_scontro", "persiste_alla_morte", "malus_morte", "bonus_morte")))) == 0
        assert c.scalar(select(func.count()).select_from(si)) == 3                 # gli status addosso restano
        # il Master di allora aveva già scritto una durata sua: la revisione non la tocca
        c.execute(update(st).where(st.c.voce_id == sid_grezzo(c, "Veleno")).values(durata_suggerita_s=60))
        c.commit()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0010" and verifica(engine) == []
    assert "Emorragia" in caplog.text and "Scudo Magico" in caplog.text and nome3 in caplog.text
    with SessionLocal() as db:
        defs = {d["nome"]: d for d in status.definizioni(db)}
        assert defs["Veleno"]["durata_suggerita_s"] == 60 and defs["Bruciatura"]["durata_suggerita_s"] == 18
        db.get(Status, defs["Veleno"]["id"]).durata_suggerita_s = 18
        db.commit()
        controlla_0011(db)
        # tutto ciò che c'era è visibile (tornando indietro il «nascosto» si perde: il programma di prima non lo conosceva)
        assert [(r.visibile_al_giocatore, r.scatto_s) for r in db.scalars(select(StatusIstanza).order_by(StatusIstanza.id))] \
            == [(True, 0), (True, 0), (True, 0)]
        nuovo = SI.applica(db, db.get(Character, 3), sid("Veleno"))
        assert nuovo.id > ultimo_id
        db.rollback()
        # gli effetti scritti a mano sono rimasti dov'erano
        assert [e["name"] for e in db.get(Character, 3).combat["effects"]] == ["Emorragia", "Scudo Magico"]
    engine.dispose()
    assert [e["name"] for e in scheda(client, master, 3)["combat"]["effects"]] == ["Emorragia", "Scudo Magico"]
    rev = revisione()
    with engine.begin() as c:  # rieseguire la semina non cambia nulla, e l'elenco degli effetti è quello
        assert rev.semina(c) == {"status": 0, "flag": 0, "durate": 0}
        assert [(e["pg"], e["nome"], e["turni"], e["hp_a_turno"], e["assorbe"]) for e in rev.effetti_rimasti(c)] == [
            (nome3, "Emorragia", 2, -3, None), (nome3, "Scudo Magico", 3, None, 50)]
    engine.dispose()


def sid_grezzo(conn, nome):
    voce = Table("voce", MetaData(), autoload_with=conn)
    return conn.scalar(select(voce.c.id).where(voce.c.tipo == "status", voce.c.nome == nome))


def test_revision_keeps_a_status_the_master_already_made_by_hand(client, master):
    """Se a mano esiste già un «Bagnato» (o uno status per il malus della morte), la revisione lo riusa e non lo
    riscrive: riceve solo ciò che gli manca per fare il suo lavoro."""
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0010")
        st, vf = Table("status", MetaData(), autoload_with=c), Table("voce_flag", MetaData(), autoload_with=c)
        bagnato = sid_grezzo(c, "Bagnato")
        c.execute(update(st).where(st.c.voce_id == bagnato).values(polarita="buono", stack_max=4))
        c.commit()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0010" and verifica(engine) == []
    with SessionLocal() as db:
        b = db.get(Status, bagnato)
        assert (b.polarita, b.stack_max, b.durata_suggerita_s) == ("buono", 4, 30)  # suo com'era; la durata era vuota
        # più «All In» (passo 9). Non la «Sfortuna»: scendendo sotto la 0017 «All In» perde la sua riga (la 0018, risalendo,
        # lo riusa com'è), e senza la riga la 0039 non lo riconosce (scelta 2576)
        assert db.scalar(select(func.count()).select_from(Status)) == 38 + len(STATUS_PASSO9) - 1
        assert status.flag_di(db, status.id_di(db, "Debolezza post-mortem")) == ["malus_morte", "persiste_alla_morte"]
        assert db.scalar(select(func.count()).select_from(VoceFlag).where(VoceFlag.flag == "malus_morte")) == 1
    engine.dispose()


def test_revision_on_an_empty_db(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        st, v, vf = (Table(n, MetaData(), autoload_with=c) for n in ("status", "voce", "voce_flag"))
        righe = [r for r in c.execute(select(v.c.nome, st.c.polarita, st.c.durata_suggerita_s).join(st, st.c.voce_id == v.c.id)
                                      .order_by(v.c.id)).all() if r.nome not in STATUS_PASSO9]  # «All In»: passo 9
        assert len(righe) == 38 and righe[-3:] == [("Bagnato", "cattivo", 30), ("Debolezza post-mortem", "cattivo", 3600),
                                                    ("Slancio di rinascita", "buono", 1800)]
        assert c.scalar(select(func.count()).select_from(vf).where(vf.c.flag == "termina_con_scontro")) == 2
        assert revisione().effetti_rimasti(c) == []
    assert verifica(eng) == []
    eng.dispose()
