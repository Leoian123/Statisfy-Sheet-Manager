"""D105 e D106 riscritte nei termini di D112 (docs/migrazione/archivio/PIANO_D112.md §6, docs/migrazione/archivio/D112_B.md).

D105 («una specializzazione non porta bonus alla scheda») e D106 («fuori dalle proprie azioni valgono solo…») non sono
più regole a parte: **quando un'abilità passiva agisce lo dice la sua condizione**, e il motore la legge in un punto
solo (`engine.vale`). Qui il motore da solo, sullo stato di uno scontro:
- una passiva con una condizione d'uso vale solo nelle azioni compiute con quell'abilità o un suo discendente;
- una passiva senza condizione d'uso vale sempre: quando si viene colpiti, a inizio turno, con l'attacco base;
- l'azione comprende ciò che crea (un effetto mantenuto la riapre);
- ciò che un'azione dà allo status che crea è scritto nello status quando nasce: lo status non ricorda da quali
  abilità passive viene;
- uno scontro salvato prima di D112 (`esclusi`, `spec:`, `status.specializzazioni`) si carica e quei dati si ignorano.
Ciò che passa dalle tabelle e dalle API (la specializzazione come fonte, il costo, la revisione 0034) è in
tests/test_d112_b.py."""
import copy
import json
import random
from pathlib import Path

import pytest
from sqlalchemy import inspect

from app import engine as E
from app import models
from app import status_istanze as SI
from app.db import engine
from app.mech_templates import E as EFF, F, M
from test_engine import ab, base_state

# «Riflette il 10% del danno subito»: quando chi lo ha viene colpito, chi lo ha colpito subisce il 10% del danno
RIFLETTE = EFF("danno", F("pct_danno", tipo="puro", pct=10), lato="nemico", evento="quando_colpito")
MORSO = M(EFF("danno", F("fissa", tipo="fisico", min=100)), tipo="attacco", mp=0, tiro_colpire=False)
SCUDO = M(EFF("stat_mod", lato="alleato", stat="difesaMag", valore=10, turni=3), tipo="skill", mp=0, tiro_colpire=False)
SCHERMA = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False, etichette=["Arma"])
SPADA_ID, SCHERMA_ID, IAIDO_ID, SCUDO_ID = 5, 10, 11, 20


def passiva(*effetti, **altro) -> dict:
    return {"v": 1, "tipo": "passiva", "effetti": list(effetti), **altro}


def del_catalogo(nome, mech, istanza, abilita, *, usando=None, antenati=(), **altro) -> dict:
    """Un'abilità del catalogo come la riceve il motore (`uso.per_motore`). `usando` = (id, nome) della condizione
    d'uso di un'abilità passiva; senza, vale sempre."""
    return {**ab(nome, mech), "id": f"ist:{istanza}", "istanza_id": istanza, "abilita_id": abilita,
            "antenati": list(antenati),
            "vale_usando": {"abilita_id": usando[0], "nome": usando[1]} if usando else None, **altro}


def colpisci(s, chi="n1", bersaglio="p1", abilita="Morso", **uso) -> dict:
    """Un nemico colpisce: è il suo turno d'azione, non quello del personaggio."""
    return E.act(s, {"attore": chi, "abilita": abilita, "bersagli": [bersaglio], "forza": True, **uso}, random.Random(3),
                 reactions=False)


def usa(s, chiave, bersagli=("n2",), **extra) -> dict:
    return E.act(s, {"attore": "p1", "abilita": chiave, "bersagli": list(bersagli), "forza": True, **extra},
                 random.Random(3), reactions=False)


def hp(s, cid) -> float:
    return s["combattenti"][cid]["hp"]


def scatti(s) -> list[str]:
    return [r["t"] for r in s["registro"] if r["k"] == "trigger"]


# ================================================================ quando vieni colpito

def test_a_when_hit_passive_using_scherma_does_not_fire_when_hit_on_someone_elses_turn():
    """«Quando vieni colpito» con la condizione «usando Scherma»: colpito nel turno di un altro → non scatta. La
    condizione d'uso è falsa fuori dalle proprie azioni, anche subito dopo aver agito con Scherma."""
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, SCHERMA_ID),
                    del_catalogo("Risposta", passiva(RIFLETTE), 7, 70, usando=(SCHERMA_ID, "Scherma"))],
                   enemy_abilities=[ab("Morso", MORSO)])
    colpisci(s)
    assert hp(s, "p1") == 1900 and hp(s, "n1") == 1000 and scatti(s) == []
    usa(s, "ist:1")                                                              # ha agito con Scherma…
    colpisci(s)                                                                  # …ma ora agisce il nemico
    assert hp(s, "n1") == 1000 and scatti(s) == []
    for _ in range(4):                                                           # nemmeno a inizio turno
        E.next_turn(s, random.Random(2))
    assert hp(s, "n1") == 1000 and scatti(s) == []


def test_a_when_hit_passive_without_a_condition_always_fires():
    """Il contrattacco: la stessa passiva senza condizione d'uso scatta sempre, senza aver agito prima."""
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, SCHERMA_ID), del_catalogo("Risposta", passiva(RIFLETTE), 7, 70)],
                   enemy_abilities=[ab("Morso", MORSO)])
    colpisci(s)
    assert hp(s, "p1") == 1900 and hp(s, "n1") == 990
    assert scatti(s) == ["Risposta di Eric si attiva."]
    usa(s, "ist:1")
    usa(s, "Attacco")
    colpisci(s)
    assert hp(s, "n1") == 980


# ================================================================ ciò che un'azione dà allo status che crea

@pytest.mark.parametrize("uso", [None, {"grado": 10, "efficacia": 10, "note": [], "sfere": {}, "attivi": [SCUDO_ID]}],
                         ids=["senza paradigma", "con il paradigma"])
def test_scudo_cast_with_a_passive_that_adds_spine_reflects_on_an_opponents_turn(uso):
    """«Scudo riflettente»: passiva con «al lancio: applica Spine 10%» e condizione «usando Scudo». Lanciato su un
    alleato, l'alleato colpito riflette il 10%: l'effetto è nello status, e vale per chi lo porta."""
    spine = EFF("status_applica", lato="alleato", status="Spine", valore=10, turni=3)
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, SCHERMA_ID),
                    del_catalogo("Scudo", SCUDO, 2, SCUDO_ID),
                    del_catalogo("Scudo riflettente", passiva(spine), 8, 80, usando=(SCUDO_ID, "Scudo"))],
                   enemy_abilities=[ab("Morso", MORSO)])
    colpisci(s, bersaglio="p2")                                                  # prima di lanciarlo: nulla
    assert hp(s, "n1") == 1000
    usa(s, "ist:1")                                                              # con un'altra abilità: nulla
    assert not [x for x in s["combattenti"]["p2"]["status"] if x["nome"] == "Spine"]
    usa(s, "ist:2", ["p2"], **({"uso": uso} if uso else {}))
    [st] = [x for x in s["combattenti"]["p2"]["status"] if x["nome"] == "Spine"]
    assert st["valore"] == 10 and st["abilita"] == {"istanza": 8, "voce": 80}    # l'origine è la passiva (D55)
    assert "specializzazioni" not in st                                          # lo status non ricorda altro
    assert "Scudo riflettente: effetto aggiunto a Scudo." in scatti(s)
    colpisci(s, bersaglio="p2")                                                  # nel turno di un avversario
    assert hp(s, "p2") == 1300 and hp(s, "n1") == 990
    s["combattenti"]["p2"]["status"] = []                                        # lo status è finito
    colpisci(s, bersaglio="p2")
    assert hp(s, "n1") == 990
    json.dumps(s)                                                                # lo stato resta un dato semplice


def test_a_stolen_status_keeps_its_effect_for_whoever_carries_it():
    """Uno status agisce per chi lo porta: rubato, riflette per il ladro."""
    s = base_state([del_catalogo("Scudo", SCUDO, 2, SCUDO_ID)], enemy_abilities=[ab("Morso", MORSO)])
    ctx = E.Ctx(s, None, random.Random(1))
    st = E.add_status(ctx, s["combattenti"]["p1"], s["combattenti"]["p1"], "Spine", turni=3, valore=10)
    st["specializzazioni"] = [8]                                                 # un dato di prima di D112
    s["combattenti"]["n1"]["abilita"].append(ab("Furto", M(EFF("ruba_buff"), tipo="skill", mp=0, tiro_colpire=False)))
    colpisci(s, abilita="Furto")
    [rubato] = [x for x in s["combattenti"]["n1"]["status"] if x["nome"] == "Spine"]
    assert "specializzazioni" not in rubato and rubato["valore"] == 10


# ================================================================ l'attacco base, «sempre», ciò che l'azione crea

def test_the_basic_attack_gets_only_the_passives_without_a_usage_condition():
    """L'attacco base non usa nessuna abilità: con lui valgono solo le passive senza condizione d'uso."""
    lama = lambda n: {"rider": [{"etichetta": "Arma", "effetto": EFF("danno", F("fissa", tipo="fisico", min=n))}]}  # noqa: E731
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, SCHERMA_ID),
                    del_catalogo("Polso sciolto", passiva(**lama(7)), 7, 70, usando=(SCHERMA_ID, "Scherma")),
                    del_catalogo("Mano ferma", passiva(**lama(3)), 9, 90)])
    E.act(s, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "forza": True}, mode="max", reactions=False)
    assert hp(s, "n1") == 1000 - 50 - 3                                          # «usando Scherma» tace
    E.act(s, {"attore": "p1", "abilita": "ist:1", "bersagli": ["n2"], "forza": True}, mode="max", reactions=False)
    assert hp(s, "n2") == 1000 - 10 - 7 - 3                                      # con Scherma valgono tutte e due


def test_an_always_effect_holds_only_without_a_usage_condition():
    """Quando lo scontro comincia nessuno sta agendo: l'effetto «sempre» di una passiva con una condizione d'uso non
    si applica; quello di una passiva senza condizione sì."""
    sempre = EFF("stat_mod", lato="se", evento="passivo", stat="precisione", valore=5)
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, SCHERMA_ID),
                    del_catalogo("Occhio da duello", passiva(sempre), 7, 70, usando=(SCHERMA_ID, "Scherma"))])
    assert s["combattenti"]["p1"]["status"] == []
    s = base_state([del_catalogo("Occhio allenato", passiva(sempre), 9, 90)])
    assert [(x["stat"], x["valore"]) for x in s["combattenti"]["p1"]["status"]] == [("precisione", 5)]
    # entrando a scontro iniziato vale lo stesso
    nuovo = E.combatant("p9", "Nuovo", "alleati", 100, abilita=[
        del_catalogo("Occhio da duello", passiva(sempre), 7, 70, usando=(SCHERMA_ID, "Scherma"))], rif="pg:9")
    E.add_combatants(s, [nuovo], random.Random(1), tiri={"ini:p9": 10})
    assert s["combattenti"]["p9"]["status"] == []


def test_vale_is_the_only_decision_and_the_action_includes_what_it_creates():
    """`engine.vale`, da sola: senza condizione sempre; con «usando X» solo dentro un'azione che ha X fra le abilità
    in uso (l'abilità, i suoi antenati, i nodi del paradigma). Un effetto mantenuto riapre la stessa azione."""
    guardia = M(EFF("stat_mod", lato="se", stat="difesaMag", valore=10),
                EFF("danno", F("fissa", tipo="puro", min=1), evento="inizio_turno"),
                tipo="skill", mp=0, tiro_colpire=False, durata={"tipo": "mantenuto"})
    in_guardia = passiva(rider=[{"etichetta": "Arma", "effetto": EFF("danno", F("fissa", tipo="puro", min=7))}])
    s = base_state([del_catalogo("Guardia", guardia, 2, SCUDO_ID),
                    del_catalogo("Iaido", SCHERMA, 3, IAIDO_ID, antenati=[SPADA_ID]),
                    del_catalogo("Scherma", SCHERMA, 4, SCHERMA_ID, antenati=[SPADA_ID])])
    p1 = s["combattenti"]["p1"]
    ctx = E.Ctx(s, None, random.Random(1))
    sempre = {"nome": "Sempre", "vale_usando": None}
    con_spada = {"nome": "Con la spada", "vale_usando": {"abilita_id": SPADA_ID, "nome": "Spada"}}
    con_iaido = {"nome": "Con Iaido", "vale_usando": {"abilita_id": IAIDO_ID, "nome": "Iaido"}}
    assert E.vale(ctx, p1, sempre) and E.vale(None, p1, sempre) and E.vale(ctx, p1, {"nome": "Di prima"})
    assert not E.vale(ctx, p1, con_spada) and not E.vale(None, p1, con_spada)    # non sta agendo
    with ctx.agisce(p1, E.ability(p1, "ist:3")):                                 # usando Iaido: vale anche «usando Spada»
        assert E.vale(ctx, p1, con_spada) and E.vale(ctx, p1, con_iaido) and E.vale(ctx, p1, sempre)
        with ctx.agisce(p1, E.basic_attack([1, 1])):                             # l'attacco base: nulla in uso
            assert not E.vale(ctx, p1, con_spada) and E.vale(ctx, p1, sempre)
        assert E.vale(ctx, p1, con_spada)
    with ctx.agisce(p1, E.ability(p1, "ist:4")):                                 # usando Scherma: «usando Iaido» tace
        assert E.vale(ctx, p1, con_spada) and not E.vale(ctx, p1, con_iaido)
    assert ctx.azione == {} and ctx.valori == {}
    # il paradigma dice che cosa è in uso; i valori dell'azione viaggiano con lei
    with ctx.agisce(p1, E.ability(p1, "ist:2"), {"attivi": [IAIDO_ID, SPADA_ID], "valori": {"stat": {"critico": 9}}}):
        assert E.vale(ctx, p1, con_iaido) and ctx.valori_di(p1) == {"stat": {"critico": 9}}
    assert E.attivi_di(E.ability(p1, "ist:3")) == {IAIDO_ID, SPADA_ID}
    assert E.attivi_di(E.basic_attack([1, 1])) == frozenset() and E.attivi_di(None) == frozenset()
    # un effetto mantenuto tiene l'uso dell'azione (e un client non riceve i valori)
    usa(s, "ist:2", ["p1"], uso={"grado": 5, "efficacia": 5, "note": [], "sfere": {}, "attivi": [SCUDO_ID],
                                "valori": {"stat": {"critico": 9}}})
    assert p1["mantenuti"][0]["uso"]["attivi"] == [SCUDO_ID] and "valori" in p1["mantenuti"][0]["uso"]
    assert "valori" not in E.public(s)["combattenti"]["p1"]["mantenuti"][0]["uso"]
    assert in_guardia  # (la meccanica è valida)


# ================================================================ uno scontro salvato prima di D112

def test_a_fight_saved_before_d112_loads_and_the_obsolete_data_is_ignored():
    """`esclusi` nell'uso, una voce `spec:` fra le abilità, `specializzazioni` su uno status: nessun errore, e non
    contano. Un uso senza `attivi` vale con l'abilità e i suoi antenati."""
    guardia = M(EFF("stat_mod", lato="se", stat="difesaMag", valore=10), tipo="skill", mp=0, tiro_colpire=False,
                durata={"tipo": "mantenuto"})
    di_prima = {**ab("Scherma: specializzazione del ciclo 1", passiva(RIFLETTE)), "id": "spec:7", "particolarita_id": 7,
                "istanza_id": 1, "abilita_id": SCHERMA_ID}
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, SCHERMA_ID), di_prima, del_catalogo("Guardia", guardia, 2, SCUDO_ID),
                    del_catalogo("In guardia", passiva(RIFLETTE), 8, 80, usando=(SCUDO_ID, "Guardia"))],
                   enemy_abilities=[ab("Morso", MORSO)])
    p1 = s["combattenti"]["p1"]
    vecchio_uso = {"grado": 5, "efficacia": 5, "note": [], "sfere": {}, "esclusi": [1, 2]}
    usa(s, "ist:2", ["p1"], uso=vecchio_uso)
    assert p1["mantenuti"][0]["uso"] == {"grado": 5, "efficacia": 5, "sfere": {}}  # `esclusi` non resta
    p1["mantenuti"][0]["uso"]["esclusi"] = [2]                                    # com'era in uno stato salvato
    for st in p1["status"]:
        st["specializzazioni"] = [7]
    stato = json.loads(json.dumps(s))                                            # salvato e ricaricato
    colpisci(stato)
    for _ in range(4):
        E.next_turn(stato, random.Random(2))
    E.public(stato), E.public(stato, master=True)
    # la voce `spec:` non ha una condizione d'uso: per il motore è una passiva che vale sempre, finché le abilità non
    # si rileggono dal catalogo (a ogni azione: `scontri.pull`), dove le voci `spec:` non esistono più
    assert E.vale(E.Ctx(stato, None, None), stato["combattenti"]["p1"], di_prima)
    assert E.attivi_di({"abilita_id": SCHERMA_ID, "antenati": [SPADA_ID], "_uso": vecchio_uso}) == {SCHERMA_ID, SPADA_ID}


def test_the_status_no_longer_remembers_specializations(client):
    """La tabella, il modello e le funzioni che legavano status e specializzazioni non ci sono più (revisione 0034)."""
    assert "status_istanza_specializzazione" not in inspect(engine).get_table_names()
    assert not hasattr(models, "StatusIstanzaSpecializzazione")
    for nome in ("specializzazioni_di", "_lega_specializzazioni", "_specializzazioni_vere", "portate_da"):
        assert not hasattr(SI, nome), nome
    for nome in ("tace", "ascolta", "portata", "specializzazioni_attive", "_vale_con"):
        assert not hasattr(E, nome), nome
    assert not (Path(__file__).resolve().parent.parent / "scripts" / "d105_d106.py").exists()
    assert copy.copy(E.ORIGINE_IGNOTA) == {"istanza": None, "voce": None}
