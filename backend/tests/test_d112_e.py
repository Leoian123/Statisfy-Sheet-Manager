"""D112, pacchetto E: i comportamenti di un'abilità passiva agiscono in scontro **qualunque sia la fonte**
(docs/migrazione/PIANO_D112.md §4.3 e §10, docs/migrazione/D112_E.md).

- un titolo che concede una passiva «Non subisce danni» → nessun danno in scontro; tolto il titolo, il danno torna;
- la stessa passiva con «usando Scudo» → solo mentre chi la possiede agisce usando Scudo;
- uno status che concede una passiva (Stordito → «Salta il turno», Marchio) agisce come prima e **non conta due
  volte**, anche se il personaggio ha l'istanza vincolata della passiva;
- uno status che concede una passiva con una condizione d'uso: comportamento, riga su una statistica di
  combattimento e riga sul costo valgono solo durante quell'uso; su una creatura (che non agisce mai «usando») mai;
- un contrattacco «quando vieni colpito» concesso da un talento scatta;
- una creatura, che non ha abilità del catalogo, con il Veleno subisce ancora il danno;
- ciò che un comportamento consuma (scudo, salvavita) non torna a ogni lettura;
- l'azione in corso non resta mai scritta nello stato."""
import json
import random

import pytest

from app import engine as E
from app import status as ST
from app import status_istanze as SI
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from test_d112_b import (DARDO, RIFLETTE, SCHERMA, SCINTILLA, c, incantesimo, lancia, morde, passiva, per_motore, scontro,
                         skill)
from test_d112_c import sid
from test_d80_d82 import dai_talento, talento
from test_passo7b import nuova
from test_passo8 import applica, ris_id, togli
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo
from test_status import ctx

S = "/api/status"
pytestmark = pytest.mark.usefixtures("senza_esempi")

# un'abilità che fa 50 danni a chi la usa: il solo modo di subire un danno **mentre** si agisce
SU_DI_SE = M(EFF("danno", F("fissa", tipo="fisico", min=50), lato="se"), tipo="skill", mp=0, tiro_colpire=False)


def vincolata(abilita_id: int, valore=None) -> dict:
    return {"oggetto_id": abilita_id, "vincolata": True, **({"parametri": {"valore": valore}} if valore is not None else {})}


def con_status(pg_id=1) -> dict:
    """Lo scontro di `test_d112_b.scontro`, con gli status che il personaggio ha addosso letti dalle tabelle."""
    s = scontro(pg_id)
    with SessionLocal() as db:
        SI.carica(db, s)
    return s


def nuovo_status(client, h, nome, *concessioni) -> int:
    r = client.post(S, json={"nome": nome, "polarita": "buono", "concessioni": list(concessioni)}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def pulito(s) -> None:
    """Nello stato non resta nulla dell'azione in corso, e si salva com'è."""
    assert not [x for x in s["combattenti"].values() if "_attivi" in x]
    json.dumps(s)


# ================================================================ un titolo: «Non subisce danni»

def test_a_title_granting_no_damage_makes_the_holder_take_no_damage(client, master):
    pietra = nuova(client, master, "passiva", "Pelle di pietra", flags=["invulnerabile"])
    tid = titolo(client, master, "Statua vivente", concessioni=[vincolata(pietra)])["id"]
    s = scontro()
    morde(s)
    assert c(s)["hp"] == 1900                                                    # senza il titolo il morso fa 100
    dai_titolo(client, master, 1, tid)
    # al motore arriva la passiva, fatta solo del suo comportamento: non è uno status e non sta fra gli status
    [p] = [x for x in per_motore() if x["nome"] == "Pelle di pietra"]
    assert p["mech"]["tipo"] == "passiva" and p["comportamenti"] == {"flags": ["invulnerabile"], "valore": 0.0}
    s = scontro()
    assert c(s)["status"] == [] and E.has(c(s), "invulnerabile")
    [x] = E.statuses(c(s), "invulnerabile")
    assert x["nome"] == "Pelle di pietra" and x["status_id"] is None and x["dispellabile"] is False
    morde(s)
    assert c(s)["hp"] == 2000 and c(s)["status"] == []
    assert [r for r in s["registro"] if "invulnerabile" in r["t"]]
    pulito(s)
    togli_titolo(client, master, 1, tid)                                         # perso il titolo, persa la passiva
    s = scontro()
    morde(s)
    assert c(s)["hp"] == 1900 and not E.has(c(s), "invulnerabile")


def test_the_same_passive_using_scudo_holds_only_while_using_scudo(client, master):
    scudo, sc = skill(client, master, "Scudo", SU_DI_SE)
    _, altra = skill(client, master, "Autolesione", SU_DI_SE)
    pietra = nuova(client, master, "passiva", "Pelle di pietra", flags=["invulnerabile"], vale_usando_id=scudo)
    dai_titolo(client, master, 1, titolo(client, master, "Statua vivente", concessioni=[vincolata(pietra)])["id"])
    [p] = [x for x in per_motore() if x["nome"] == "Pelle di pietra"]
    assert p["vale_usando"] == {"abilita_id": scudo, "nome": "Scudo"} and p["comportamenti"]["flags"] == ["invulnerabile"]
    s = scontro()
    assert not E.has(c(s), "invulnerabile")                                      # non sta agendo
    morde(s)
    assert c(s)["hp"] == 1900                                                    # colpito nel turno di un altro
    lancia(s, altra, ["p1"])
    assert c(s)["hp"] == 1850                                                    # agisce, ma non usando Scudo
    lancia(s, sc, ["p1"])
    assert c(s)["hp"] == 1850                                                    # usando Scudo: nessun danno
    morde(s)
    assert c(s)["hp"] == 1750                                                    # finita l'azione, finito
    pulito(s)


# ================================================================ uno status: come prima, e una volta sola

def test_a_status_granting_a_passive_still_acts_and_is_not_counted_twice(client, master):
    stordito, marchio = sid("Stordito"), sid("Marchio")
    applica(client, master, 1, marchio, valore=30)
    ist = applica(client, master, 1, stordito)
    # il personaggio ha le istanze vincolate delle passive; al motore non portano comportamenti: li porta lo status
    passive_sue = [x for x in per_motore() if x.get("tipo_abilita") == "passiva"]
    assert not [x for x in passive_sue if x.get("comportamenti")]
    s = con_status()
    io = c(s)
    assert len(E.statuses(io, "salta_turno")) == 1 and len(E.statuses(io, "marchio")) == 1
    assert [x["mod"] for x in io["status"]] == [{"marchio": True}, {"salta_turno": True}]
    morde(s)
    assert io["hp"] == 2000 - 130                                                # Marchio 30%: una volta, non due
    for _ in range(4):                                                           # il giro torna a lui: salta il turno
        E.next_turn(s, random.Random(1))
    assert E.current(s)["id"] != "p1" and [r for r in s["registro"] if "salta il turno" in r["t"]]
    togli(client, master, ist)
    s = con_status()
    assert not E.has(c(s), "salta_turno") and E.has(c(s), "marchio")
    pulito(s)


def test_a_status_granting_a_passive_with_a_usage_condition_holds_only_during_that_use(client, master):
    scudo, sc = skill(client, master, "Scudo", SU_DI_SE)
    _, altra = skill(client, master, "Autolesione", SU_DI_SE)
    pietra = nuova(client, master, "passiva", "Pelle di pietra", flags=["invulnerabile"], vale_usando_id=scudo)
    guardia = nuovo_status(client, master, "Guardia alta", vincolata(pietra))
    with SessionLocal() as db:
        d = ST.definizione(ST.per_scontro(db), guardia)
    assert d["flags"] == ["invulnerabile"] and d["condizioni"] == {"invulnerabile": [scudo]}
    assert ST.mod_di(d) == {"invulnerabile": [scudo]}
    applica(client, master, 1, guardia)
    assert not [x for x in per_motore() if x.get("comportamenti")]               # la passiva è avuta per lo status
    s = con_status()
    [st] = c(s)["status"]
    assert st["mod"] == {"invulnerabile": [scudo]} and not E.has(c(s), "invulnerabile")
    morde(s)
    assert c(s)["hp"] == 1900
    lancia(s, altra, ["p1"])
    assert c(s)["hp"] == 1850
    lancia(s, sc, ["p1"])
    assert c(s)["hp"] == 1850                                                    # solo usando Scudo
    # una creatura con lo stesso status non agisce mai «usando Scudo»: il comportamento per lei non c'è
    lupo = c(s, "n1")
    assert E.add_status(ctx(s), c(s), lupo, guardia, turni=3)["mod"] == {"invulnerabile": [scudo]}
    lancia(s, sc, ["p1"])
    c(s)["hp"] = 2000
    E.deal(ctx(s), c(s), lupo, 40, "puro", key="x", label="x", can_crit=False)
    assert lupo["hp"] == 960
    # basta una passiva concessa che lo porta senza condizione, e lo status lo dà sempre
    sempre = nuova(client, master, "passiva", "Pelle di ferro", flags=["invulnerabile"])
    r = client.patch(f"{S}/{guardia}", json={"concessioni": [vincolata(pietra), vincolata(sempre)]}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        d = ST.definizione(ST.per_scontro(db), guardia)
    assert d["condizioni"] == {} and ST.mod_di(d) == {"invulnerabile": True}
    pulito(s)


def test_a_status_row_with_a_usage_condition_reaches_the_engine_and_is_gated(client, master):
    """Le righe di una passiva con una condizione d'uso concessa da uno status: prima non arrivavano al motore
    (le avrebbe applicate sempre). Ora arrivano con la condizione: il critico usando Scherma, il costo usando Dardo."""
    mp = ris_id(client, master, "MP")
    scherma, sp = skill(client, master, "Scherma", SCHERMA)
    _, ascia = skill(client, master, "Ascia", SCHERMA)
    dardo, d = incantesimo(client, master, "Dardo Arcano", DARDO)
    _, sc = incantesimo(client, master, "Scintilla", SCINTILLA)
    occhio = nuova(client, master, "passiva", "Occhio del duellante", vale_usando_id=scherma, modificatori=[
        {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 100}])
    sconto = nuova(client, master, "passiva", "Dardo leggero", vale_usando_id=dardo, modificatori=[
        {"bersaglio_tipo": "costo", "risorsa_id": mp, "tipo": "somma", "valore": -10}])
    stato = nuovo_status(client, master, "Concentrazione", vincolata(occhio), vincolata(sconto))
    with SessionLocal() as db:
        righe = ST.definizione(ST.per_scontro(db), stato)["modificatori"]
    assert [(m["bersaglio_tipo"], m["valore"], m["condizione"]["abilita_id"]) for m in righe] == [
        ("derivata", 100.0, scherma), ("costo", -10.0, dardo)]
    applica(client, master, 1, stato)
    s = con_status()
    assert E.stat(c(s), "critico", s) == 0                                       # fuori da un'azione la riga tace
    lancia(s, ascia, ["n1"])
    assert c(s, "n1")["hp"] == 990                                               # con un'altra abilità: nessun critico
    lancia(s, sp, ["n2"])
    assert c(s, "n2")["hp"] == 980                                               # usando Scherma: critico sicuro, ×2
    lancia(s, sc)
    assert c(s)["mp"] == 1000 - 5                                                # Scintilla costa il suo
    lancia(s, d)
    assert c(s)["mp"] == 1000 - 5 - 20                                           # Dardo Arcano: 30 − 10
    # sulla creatura, che non agisce usando Scherma, la riga non vale mai
    lupo = c(s, "n1")
    E.add_status(ctx(s), c(s), lupo, stato, turni=3)
    assert E.stat(lupo, "critico", s) == lupo["stat"]["critico"]
    pulito(s)


# ================================================================ un talento: il contrattacco

def test_a_counterattack_granted_by_a_talent_fires_when_hit(client, master):
    risposta = nuova(client, master, "passiva", "Risposta", mech=passiva(RIFLETTE))
    tid = talento(client, master, "Riflessi pronti", concessioni=[vincolata(risposta)])["id"]
    s = scontro()
    morde(s)
    assert c(s, "n1")["hp"] == 1000                                              # senza il talento nessuna risposta
    dai_talento(client, master, 1, tid)
    s = scontro()
    morde(s)                                                                     # colpito nel turno di un altro
    assert c(s)["hp"] == 1900 and c(s, "n1")["hp"] == 990
    assert [r for r in s["registro"] if r["k"] == "trigger" and "Risposta" in r["t"]]
    pulito(s)


# ================================================================ una creatura non ha abilità del catalogo

def test_a_creature_with_poison_still_takes_damage(client, master):
    s = scontro()
    lupo = c(s, "n1")
    assert not lupo.get("rif", "").startswith("pg:") and not [a for a in lupo["abilita"] if a.get("comportamenti")]
    st = E.add_status(ctx(s), c(s), lupo, "Veleno", stack=2, turni=5, valore=7)
    assert st["mod"] == {"tick_danno": True}
    for _ in range(4):                                                           # un giro intero: tocca anche a lui
        E.next_turn(s, random.Random(1))
    assert lupo["hp"] == 1000 - 14
    E.add_status(ctx(s), c(s), lupo, "Stordito", turni=2)
    assert E.has(lupo, "salta_turno")
    pulito(s)


# ================================================================ ciò che un comportamento consuma

def test_what_a_behaviour_consumes_does_not_come_back_at_every_reading(client, master):
    """Uno scudo e un salvavita avuti da un titolo, **senza una ricarica nella meccanica** (D119, piano di D113 §13.1,
    al posto della scelta 2411): lo scudo assorbito in parte resta scritto fra un colpo e l'altro; esaurito è un uso
    della passiva, che senza ricarica torna intera subito. Il salvavita salva ogni volta. Con una ricarica:
    tests/test_d113_d.py."""
    barriera = nuova(client, master, "passiva", "Barriera innata", flags=["scudo"])
    chance = nuova(client, master, "passiva", "Ultima occasione", flags=["salvavita"])
    dai_titolo(client, master, 1, titolo(client, master, "Protetto", concessioni=[vincolata(barriera, 150),
                                                                                  vincolata(chance)])["id"])
    s = scontro()
    assert [x["valore"] for x in E.statuses(c(s), "scudo")] == [150]
    morde(s)
    assert c(s)["hp"] == 2000 and [x["valore"] for x in E.statuses(c(s), "scudo")] == [50]  # non torna a ogni lettura
    morde(s)
    assert c(s)["hp"] == 1950 and [x["valore"] for x in E.statuses(c(s), "scudo")] == [150]  # 50 assorbiti, poi intero
    morde(s)
    assert c(s)["hp"] == 1950
    c(s)["abilita"] = [x for x in c(s)["abilita"] if x["nome"] != "Barriera innata"]  # il salvavita, da solo
    for _ in range(2):                                                           # senza ricarica salva ogni volta
        c(s)["hp"] = 60
        morde(s)
        assert c(s)["hp"] == 1 and c(s)["vivo"] and E.has(c(s), "salvavita")
    pulito(s)


def test_a_per_turn_tick_and_an_extra_action_from_a_title(client, master):
    """Gli altri comportamenti passano dallo stesso punto: una cura a turno e un'azione in più avute da un titolo."""
    rigenera = nuova(client, master, "passiva", "Sangue di troll", flags=["tick_cura"])
    svelto = nuova(client, master, "passiva", "Mano svelta", flags=["azioni_extra"])
    dai_titolo(client, master, 1, titolo(client, master, "Troll", concessioni=[vincolata(rigenera, 25),
                                                                               vincolata(svelto, 1)])["id"])
    s = scontro()
    c(s)["hp"] = 1000
    for _ in range(4):                                                           # il giro torna a lui
        E.next_turn(s, random.Random(1))
    assert E.current(s)["id"] == "p1" and c(s)["hp"] == 1025 and c(s)["azioni"]["principale"] == 2
    pulito(s)
