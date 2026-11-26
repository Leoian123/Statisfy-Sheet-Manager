"""Le risposte D105 e D106 applicate al codice (docs/migrazione/D105_D106.md):
- D105: una specializzazione modifica solo ciò che un'azione legge per chi agisce con il suo nodo; l'editor rifiuta i
  bonus a statistiche, massimi di risorsa e difese, e gli usi di un'abilità fuori dal nodo, spiegando l'alternativa
  (la passiva generale); una passiva generale vale qualunque nodo si usi, e anche quando si viene attaccati; le righe
  di prima restano nel database e tacciono;
- D106: fuori dalle proprie azioni vale solo ciò che è generale; l'attacco base riceve solo le passive generali; uno
  status creato da un'azione porta le specializzazioni con cui è stata compiuta, per id, finché dura (i tre test di
  D106, con i loro nomi);
- gli elenchi di migrazione (`scripts/d105_d106.py`), sola lettura;
- la revisione 0030 avanti e indietro, su un database vuoto, rieseguita."""
import copy
import json
import random
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import calcolo, config, rules
from app import engine as E
from app import modificatori as MOD
from app import pg_abilita as PA
from app import status_istanze as SI
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import (Character, Modificatore, Particolarita, PgAbilita, StatusIstanza,
                        StatusIstanzaSpecializzazione)
from app.routers.scontri import uso_azione
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from scripts import d105_d106 as ELENCHI
from test_engine import ab, base_state
from test_passo7b import conosciute, dai, nuova, particolare, scheda
from test_passo7c import azione
from test_scontri import start as _start
from test_passo8 import derivata, ris_id, specializza, stat_id

API = "/api/abilita"
pytestmark = pytest.mark.usefixtures("senza_esempi")

# «Riflette il 10% del danno subito»: quando chi lo ha viene colpito, chi lo ha colpito subisce il 10% del danno
RIFLETTE = EFF("danno", F("pct_danno", tipo="puro", pct=10), lato="nemico", evento="quando_colpito")
MORSO = M(EFF("danno", F("fissa", tipo="fisico", min=100)), tipo="attacco", mp=0, tiro_colpire=False)
# «Scudo»: lascia addosso a chi lo lancia uno status che dura tre turni (e non assorbe nulla: i numeri restano interi)
SCUDO = M(EFF("stat_mod", lato="se", stat="difesaMag", valore=10, turni=3), tipo="skill", mp=0, tiro_colpire=False)
SCHERMA = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False, etichette=["Arma"])


def start(client, master, pg_ids=(1,)):
    """Uno scontro con un lupo debole: i suoi colpi si leggono e non abbattono nessuno."""
    return _start(client, master, pg_ids=pg_ids, creature=[{"name": "Lupo", "count": 1, "level": 1}])


def passiva(*effetti, **altro) -> dict:
    return {"v": 1, "tipo": "passiva", "effetti": list(effetti), **altro}


def del_catalogo(nome, mech, istanza, abilita) -> dict:
    """Un'abilità del catalogo come la riceve il motore: un nodo, o una passiva generale posseduta dal personaggio."""
    return {**ab(nome, mech), "id": f"ist:{istanza}", "istanza_id": istanza, "abilita_id": abilita}


def specializzazione(nome, mech, pid, istanza, abilita) -> dict:
    """La passiva di un nodo come la riceve il motore (`uso.per_motore`)."""
    return {**ab(nome, mech), "id": f"spec:{pid}", "particolarita_id": pid, "istanza_id": istanza, "abilita_id": abilita}


def colpisci(s, chi="n1", bersaglio="p1", abilita="Morso", **uso) -> dict:
    """Un nemico colpisce: è il suo turno d'azione, non quello del personaggio."""
    return E.act(s, {"attore": chi, "abilita": abilita, "bersagli": [bersaglio], "forza": True, **uso}, random.Random(3),
                 reactions=False)


def hp(s, cid) -> float:
    return s["combattenti"][cid]["hp"]


# ================================================================ D106: i tre test della decisione

def test_d106_a_when_hit_passive_of_scherma_does_not_fire_without_acting_with_scherma():
    """Passiva del nodo «Scherma» di tipo «quando vieni colpito»: il personaggio viene colpito senza aver agito con
    Scherma → non scatta."""
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, 10),
                    specializzazione("Scherma: specializzazione del ciclo 1", passiva(RIFLETTE), 7, 1, 10)],
                   enemy_abilities=[ab("Morso", MORSO)])
    colpisci(s)
    assert hp(s, "p1") == 1900 and hp(s, "n1") == 1000
    assert not [r for r in s["registro"] if r["k"] == "trigger"]
    # nemmeno a inizio turno, né quando lo scontro comincia: nessuno sta agendo
    for _ in range(4):
        E.next_turn(s, random.Random(2))
    assert hp(s, "n1") == 1000 and not [r for r in s["registro"] if r["k"] == "trigger"]


def test_d106_a_general_passive_that_reflects_always_fires():
    """Passiva generale «riflette 10% del danno fisico» → scatta sempre."""
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, 10), del_catalogo("Pelle di spine", passiva(RIFLETTE), 9, 90)],
                   enemy_abilities=[ab("Morso", MORSO)])
    colpisci(s)
    assert hp(s, "p1") == 1900 and hp(s, "n1") == 990
    assert [r["t"] for r in s["registro"] if r["k"] == "trigger"] == ["Pelle di spine di Eric si attiva."]
    # e vale anche dopo aver agito con un nodo qualunque, e dopo l'attacco base
    E.act(s, {"attore": "p1", "abilita": "ist:1", "bersagli": ["n2"], "forza": True}, random.Random(3), reactions=False)
    colpisci(s)
    assert hp(s, "n1") == 980


@pytest.mark.parametrize("uso", [None, {"grado": 10, "efficacia": 10, "note": [], "sfere": {}, "esclusi": [1]}],
                         ids=["senza paradigma", "con il paradigma"])
def test_d106_scudo_cast_with_the_reflect_specialization_reflects_on_an_opponents_turn(uso):
    """Scudo lanciato con la specializzazione «riflette 10%»: il personaggio viene colpito nel turno di un avversario
    → il danno viene riflesso. Lo status porta la specializzazione, per id, finché dura."""
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, 10),
                    specializzazione("Scherma: specializzazione del ciclo 1", passiva(RIFLETTE), 7, 1, 10),
                    del_catalogo("Scudo", SCUDO, 2, 20),
                    specializzazione("Scudo: specializzazione del ciclo 1", passiva(RIFLETTE), 8, 2, 20)],
                   enemy_abilities=[ab("Morso", MORSO)])
    colpisci(s)                                                                  # prima di lanciarlo: nulla
    assert hp(s, "n1") == 1000
    E.act(s, {"attore": "p1", "abilita": "ist:2", "bersagli": ["p1"], "forza": True, **({"uso": uso} if uso else {})},
          random.Random(3), reactions=False)
    [st] = s["combattenti"]["p1"]["status"]
    assert st["specializzazioni"] == [8] and st["abilita"] == {"istanza": 2, "voce": 20}   # solo quella del nodo usato
    colpisci(s)                                                                  # nel turno di un avversario
    assert hp(s, "n1") == 990
    assert [r["t"] for r in s["registro"] if r["k"] == "trigger"] == ["Scudo: specializzazione del ciclo 1 di Eric si attiva."]
    colpisci(s)
    assert hp(s, "n1") == 980                                                    # finché lo status dura
    s["combattenti"]["p1"]["status"] = []                                        # lo status è finito
    colpisci(s)
    assert hp(s, "n1") == 980
    json.dumps(s)                                                                # lo stato resta un dato semplice


# ================================================================ D106: il resto della regola

def test_d106_the_basic_attack_gets_only_the_general_passives():
    """L'attacco base non usa nessun nodo: riceve solo le passive generali."""
    lama = lambda n: {"rider": [{"etichetta": "Arma", "effetto": EFF("danno", F("fissa", tipo="fisico", min=n))}]}  # noqa: E731
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, 10),
                    specializzazione("Scherma: specializzazione del ciclo 1", passiva(**lama(7)), 7, 1, 10),
                    del_catalogo("Mano ferma", passiva(**lama(3)), 9, 90)])
    E.act(s, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "forza": True}, mode="max", reactions=False)
    assert hp(s, "n1") == 1000 - 50 - 3                                          # la passiva di Scherma tace
    E.act(s, {"attore": "p1", "abilita": "ist:1", "bersagli": ["n2"], "forza": True}, mode="max", reactions=False)
    assert hp(s, "n2") == 1000 - 10 - 7 - 3                                      # con Scherma valgono tutte e due


def test_d106_an_always_effect_of_a_specialization_never_holds_and_a_general_passive_does():
    """Quando lo scontro comincia nessuno sta agendo: l'effetto «sempre» di una specializzazione (rimasta da prima)
    non si applica; quello di una passiva generale sì."""
    sempre = EFF("stat_mod", lato="se", evento="passivo", stat="precisione", valore=5)
    s = base_state([del_catalogo("Scherma", SCHERMA, 1, 10),
                    specializzazione("Scherma: specializzazione del ciclo 1", passiva(sempre), 7, 1, 10)])
    assert s["combattenti"]["p1"]["status"] == []
    s = base_state([del_catalogo("Occhio allenato", passiva(sempre), 9, 90)])
    assert [(x["stat"], x["valore"]) for x in s["combattenti"]["p1"]["status"]] == [("precisione", 5)]
    assert "specializzazioni" not in s["combattenti"]["p1"]["status"][0]         # non nasce da un'azione
    # entrando a scontro iniziato vale lo stesso
    nuovo = E.combatant("p9", "Nuovo", "alleati", 100, abilita=[
        specializzazione("Scherma: specializzazione del ciclo 1", passiva(sempre), 7, 1, 10)], rif="pg:9")
    E.add_combatants(s, [nuovo], random.Random(1), tiri={"ini:p9": 10})
    assert s["combattenti"]["p9"]["status"] == []


def test_d106_what_an_action_creates_keeps_the_specialization_awake():
    """Una specializzazione agisce sull'azione e su tutto ciò che l'azione crea: un effetto mantenuto la tiene sveglia
    finché dura, e uno status rubato non porta con sé le specializzazioni di chi lo aveva lanciato."""
    guardia = M(EFF("stat_mod", lato="se", stat="difesaMag", valore=10), tipo="skill", mp=0, tiro_colpire=False,
                durata={"tipo": "mantenuto"})
    s = base_state([del_catalogo("Guardia", guardia, 2, 20),
                    specializzazione("Guardia: specializzazione del ciclo 1", passiva(RIFLETTE), 8, 2, 20)],
                   enemy_abilities=[ab("Morso", MORSO)])
    p1 = s["combattenti"]["p1"]
    guardia_ab, spec = E.ability(p1, "ist:2"), E.ability(p1, "spec:8")
    assert not E.portata(p1, spec)
    E.act(s, {"attore": "p1", "abilita": "ist:2", "bersagli": ["p1"], "forza": True}, random.Random(3), reactions=False)
    assert E.portata(p1, spec) and [m["abilita"] for m in p1["mantenuti"]] == ["ist:2"]
    p1["status"] = []                                                            # resta solo l'effetto mantenuto
    colpisci(s)
    assert hp(s, "n1") == 990
    E.toggle_off(s, "p1", "ist:2")
    colpisci(s)
    assert hp(s, "n1") == 990 and not E.portata(p1, spec)
    # le funzioni che lo decidono, da sole
    ctx = E.Ctx(s, None, random.Random(1))
    generale = {"nome": "Generale", "id": "ist:9", "istanza_id": 9, "abilita_id": 90}
    assert E.tace(ctx, p1, spec) and not E.tace(ctx, p1, generale) and E.specializzazioni_attive(ctx, p1) == []
    with ctx.agisce(p1, guardia_ab):
        assert not E.tace(ctx, p1, spec) and E.specializzazioni_attive(ctx, p1) == [8]
        with ctx.agisce(p1, E.basic_attack([1, 1])):                             # l'attacco base: nessun nodo
            assert E.tace(ctx, p1, spec) and E.specializzazioni_attive(ctx, p1) == []
        assert not E.tace(ctx, p1, spec)
    assert E.tace(ctx, p1, spec) and ctx.azione == {} and ctx.valori == {}
    with ctx.agisce(p1, guardia_ab, {"esclusi": [2], "valori": {"stat": {"critico": 9}}}):   # un altro nodo in uso
        assert E.tace(ctx, p1, spec) and ctx.valori_di(p1) == {"stat": {"critico": 9}}
    # un effetto mantenuto tiene i valori dell'azione, e un client non li riceve
    p1["mantenuti"] = [{"abilita": "ist:2", "nome": "Guardia", "turni": 0, "bersagli": [], "resta": 0,
                        "uso": {"grado": 2, "esclusi": [], "valori": {"stat": {"critico": 9}}}}]
    assert E.public(s)["combattenti"]["p1"]["mantenuti"][0]["uso"] == {"grado": 2, "esclusi": []}
    assert "valori" in p1["mantenuti"][0]["uso"]
    # rubato, lo status non porta le specializzazioni di chi lo aveva lanciato
    st = E.add_status(ctx, p1, p1, "Spine", turni=3, valore=1)
    st["specializzazioni"] = [8]
    ladro = M(EFF("ruba_buff"), tipo="skill", mp=0, tiro_colpire=False)
    s["combattenti"]["n1"]["abilita"].append(ab("Furto", ladro))
    colpisci(s, abilita="Furto")
    [rubato] = [x for x in s["combattenti"]["n1"]["status"] if x["nome"] == "Spine"]
    assert "specializzazioni" not in rubato


# ================================================================ D105: l'editor

def scudo_e_scherma(client, master) -> dict:
    spada = nuova(client, master, "skill", "Spada", mech=SCHERMA)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada, mech=SCHERMA)
    scudo = nuova(client, master, "skill", "Scudo", mech=SCUDO)
    return {"spada": spada, "scherma": scherma, "scudo": scudo,
            "i_spada": dai(client, master, spada, grado=10)["id"], "i_scherma": dai(client, master, scherma, grado=10)["id"],
            "i_scudo": dai(client, master, scudo, grado=10)["id"]}


def test_d105_the_editor_rejects_plus_20_max_hp_on_a_specialization(client, master):
    """L'editor rifiuta «+20 PF massimi» su una specializzazione, spiegando l'alternativa."""
    d = scudo_e_scherma(client, master)
    pf, s_str = ris_id(client, master, "HP"), stat_id(client, master, "STR")
    r = specializza(client, master, d["i_spada"], [{"bersaglio_tipo": "risorsa_max", "risorsa_id": pf, "tipo": "somma", "valore": 20}],
                    atteso=422)
    assert "non porta un bonus al massimo di una risorsa («HP max»)" in r["detail"]
    assert "passiva generale" in r["detail"] and "anche alla chiusura di un ciclo" in r["detail"]
    # lo stesso per una statistica, una difesa e ogni altro valore della scheda
    for riga, cosa in (({"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 5}, "una statistica («STR»)"),
                       ({"bersaglio_tipo": "derivata", "derivata": "difesa", "tipo": "somma", "valore": 5}, "«Difesa»"),
                       ({"bersaglio_tipo": "derivata", "derivata": "blocco", "tipo": "somma", "valore": 5}, "«Prob. blocco»"),
                       ({"bersaglio_tipo": "derivata", "derivata": "iniziativa", "tipo": "somma", "valore": 5}, "«Iniziativa»")):
        r = specializza(client, master, d["i_spada"], [riga], atteso=422)
        assert cosa in r["detail"] and "passiva generale" in r["detail"]
    # gli usi per ricarica di un'abilità che non sta sotto il nodo: non varrebbero mai
    usi = lambda aid: {"bersaglio_tipo": "usi_ricarica", "abilita_id": aid, "tipo": "somma", "valore": 1}  # noqa: E731
    for fuori in (d["spada"], d["scudo"]):
        assert "non sta sotto quel nodo" in specializza(client, master, d["i_scherma"], [usi(fuori)], atteso=422)["detail"]
    # un effetto «sempre» nella meccanica: non è di nessuna azione
    sempre = {"effetti": [EFF("stat_mod", lato="se", evento="passivo", stat="difesa", valore=5)]}
    r = particolare(client, master, d["i_spada"], "specializzazioni", sempre, 422)
    assert "Sempre (passivo)" in r["detail"] and "passiva generale" in r["detail"]
    # nulla è nato: i cicli sono ancora da chiudere
    assert [a["cicli_chiusi"] for a in conosciute(client, master)] == [0, 0, 0]
    # ciò che un'azione legge per chi agisce è ammesso; gli usi del nodo e di un suo ramo anche
    ammesse = [{"bersaglio_tipo": "derivata", "derivata": k, "tipo": "somma", "valore": 1} for k in calcolo.DERIVATE_DI_AZIONE]
    specializza(client, master, d["i_spada"], [*ammesse, usi(d["spada"]), usi(d["scherma"])])
    specializza(client, master, d["i_scudo"], [], mech={"effetti": [RIFLETTE]})
    # il vocabolario dice all'editor che cosa proporre
    voc = client.get("/api/catalogo/modificatori", headers=master).json()
    assert voc["specializzazione"] == {"bersagli": ["derivata", "potenza", "usi_ricarica"],
                                       "derivate": ["precisione", "critico", "moltFis", "moltMag"]}
    assert {a["id"]: a["antenati"] for a in voc["abilita"] if a["id"] in (d["spada"], d["scherma"])} == \
        {d["spada"]: [], d["scherma"]: [d["spada"]]}


def test_d105_the_allowed_set_is_what_an_action_reads_for_the_actor():
    ammesso = calcolo.ammesso_su_specializzazione
    assert calcolo.DERIVATE_DI_AZIONE == ("precisione", "critico", "moltFis", "moltMag")
    assert calcolo.BERSAGLI_DI_AZIONE == ("potenza", "usi_ricarica")
    assert all(ammesso({"bersaglio_tipo": "derivata", "derivata": k}) for k in calcolo.DERIVATE_DI_AZIONE)
    assert ammesso({"bersaglio_tipo": "derivata", "derivata": "critico", "parametro": "tetto"})   # il tetto lo vieta D69
    assert ammesso({"bersaglio_tipo": "potenza"}) and ammesso({"bersaglio_tipo": "usi_ricarica", "abilita_id": 1})
    assert not ammesso({"bersaglio_tipo": "statistica", "statistica_id": 1})
    assert not ammesso({"bersaglio_tipo": "risorsa_max", "risorsa_id": 1})
    # ogni altro valore derivato è della scheda: difese, blocco, evasione, iniziativa, resistenze…
    altre = set(rules.DERIVATE) - set(calcolo.DERIVATE_DI_AZIONE)
    assert {"difesa", "difesaMag", "blocco", "iniziativa"} <= altre
    assert not any(ammesso({"bersaglio_tipo": "derivata", "derivata": k}) for k in altre)
    # le righe già salvate: una sola funzione dice perché non valgono
    madri = {1: [], 2: [1], 9: []}
    assert MOD.non_ammesso(madri, 1, {"bersaglio_tipo": "statistica", "statistica_id": 1}) == calcolo.MOTIVO_NON_AMMESSO
    assert MOD.non_ammesso(madri, 1, {"bersaglio_tipo": "usi_ricarica", "abilita_id": 9}) == calcolo.MOTIVO_FUORI_DAL_NODO
    assert MOD.non_ammesso(madri, 1, {"bersaglio_tipo": "usi_ricarica", "abilita_id": 2}) is None
    assert MOD.non_ammesso(madri, 1, {"bersaglio_tipo": "derivata", "derivata": "critico"}) is None


def test_d105_a_general_passive_plus_5_block_holds_whatever_node_is_used_and_when_attacked(client, master):
    """Una passiva generale «+5% blocco» vale qualunque nodo si usi, e anche quando il personaggio viene attaccato.
    Il Master la concede quando vuole, come ogni altra abilità del catalogo."""
    d = scudo_e_scherma(client, master)
    specializza(client, master, d["i_spada"], [{"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 3}])
    prima = derivata(scheda(client, master), "blocco")["value"]
    guardia = nuova(client, master, "passiva", "Guardia alta",
                    modificatori=[{"bersaglio_tipo": "derivata", "derivata": "blocco", "tipo": "somma", "valore": 5}])
    dai(client, master, guardia)
    riga = derivata(scheda(client, master), "blocco")
    assert riga["value"] == prima + 5
    assert [(x["nome"], x["effetto"]) for x in riga["modificatori"]["applicati"] if x["origine"] == "abilita"] == [("Guardia alta", "+5")]
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        # non è la passiva di un nodo: non tace mai, con nessun nodo in uso e con qualunque nodo
        for in_uso in (None, [d["spada"]], [d["scherma"], d["spada"]], [d["scudo"]]):
            [m] = [x for x in MOD.del_portatore(db, pg, in_uso=in_uso) if x["derivata"] == "blocco"]
            assert not m.get("tace") and "nodo" not in m and m["origine"]["tipo"] == "abilita"
        # i valori di chi agisce con un nodo la comprendono
        par = USO.paradigma(db, pg, db.get(PgAbilita, d["i_spada"]))
        assert uso_azione(db, pg, par)["valori"]["stat"]["blocco"] == prima + 5
    # nello scontro: è il valore con cui il motore tira il blocco quando il personaggio viene attaccato
    sc = start(client, master, pg_ids=(1,))
    with SessionLocal() as db:
        from app.models import Scontro
        stato = db.get(Scontro, sc["id"]).state
    p1 = stato["combattenti"]["p1"]
    assert E.stat(p1, "blocco", stato) == prima + 5
    copia = copy.deepcopy(stato)
    res = E.act(copia, {"attore": "n1", "abilita": "Attacco", "bersagli": ["p1"], "forza": True}, random.Random(1),
                tiri={"colpo:p1": 1}, reactions=False)
    [blocco] = [x for x in res["richieste"] if x["key"].startswith("blocco:")]
    assert blocco["soglia"] == prima + 5


# ================================================================ D106 con il database: lo status porta la specializzazione

def test_d106_a_status_carries_the_specializations_of_its_action_with_real_foreign_keys(client, master):
    d = scudo_e_scherma(client, master)
    particolare(client, master, d["i_scudo"], "specializzazioni", {"effetti": [RIFLETTE]})
    particolare(client, master, d["i_spada"], "specializzazioni", {"effetti": [RIFLETTE]})
    with SessionLocal() as db:
        pid = db.scalar(select(Particolarita.id).where(Particolarita.istanza_id == d["i_scudo"]))
    sc = start(client, master, pg_ids=(1,))
    lupo = lambda x: x["state"]["combattenti"]["n1"]["hp"]  # noqa: E731
    sc = azione(client, master, sc, "Attacco", bersagli=["p1"], attore="n1", tiri={"colpo:p1": 1})
    assert lupo(sc) == sc["state"]["combattenti"]["n1"]["hp_max"]                # senza aver agito: nulla
    sc = azione(client, master, sc, f"ist:{d['i_scudo']}", bersagli=["p1"])
    [st] = sc["state"]["combattenti"]["p1"]["status"]
    assert st["specializzazioni"] == [pid]                                       # solo quella di Scudo, non quella di Spada
    with SessionLocal() as db:
        [riga] = db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)).all()
        assert (riga.veicolo, riga.origine_pg_abilita_id) == ("abilita", d["i_scudo"])
        assert db.execute(select(StatusIstanzaSpecializzazione.status_istanza_id, StatusIstanzaSpecializzazione.particolarita_id)).all() == [(riga.id, pid)]
        assert SI.specializzazioni_di(db, [riga.id]) == {riga.id: [pid]}
        assert SI.portate_da(db, db.get(Character, 1)) == [{
            "status_istanza_id": riga.id, "status_id": riga.status_id, "particolarita_id": pid, "istanza_id": d["i_scudo"],
            "abilita_id": d["scudo"]}]
    prima = lupo(sc)
    sc = azione(client, master, sc, "Attacco", bersagli=["p1"], attore="n1", tiri={"colpo:p1": 1})
    assert lupo(sc) < prima                                                      # nel turno di un avversario: riflesso
    assert any("specializzazione del ciclo 1 di" in r["t"] and "si attiva" in r["t"] for r in sc["state"]["registro"])
    # tolta la specializzazione, lo status resta e smette di portarla (ON DELETE CASCADE); il motore lo rilegge
    assert client.delete(f"{API}/particolarita/{pid}", headers=master).status_code == 200
    with SessionLocal() as db:
        assert db.scalars(select(StatusIstanzaSpecializzazione)).all() == []
        assert len(db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)).all()) == 1
    prima = lupo(sc)
    sc = azione(client, master, sc, "Attacco", bersagli=["p1"], attore="n1", tiri={"colpo:p1": 1})
    assert lupo(sc) == prima and "specializzazioni" not in sc["state"]["combattenti"]["p1"]["status"][0]
    # finito lo status, finisce anche il legame
    particolare_id = None
    with SessionLocal() as db:
        nuova_spec = PA.specializza  # (solo per dire che il servizio resta quello: qui si scrive a mano il legame)
        assert nuova_spec is not None
        altra = db.scalar(select(Particolarita.id).where(Particolarita.istanza_id == d["i_spada"]))
        [riga] = db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)).all()
        SI._lega_specializzazioni(db, riga, [altra, 999999, "x", True])            # solo ciò che esiste ed è una specializzazione
        db.commit()
        assert SI.specializzazioni_di(db, [riga.id]) == {riga.id: [altra]}
        SI.rimuovi(db, riga)
        db.commit()
        assert db.scalars(select(StatusIstanzaSpecializzazione)).all() == []
        particolare_id = altra
    assert particolare_id


# ================================================================ le righe di prima e gli elenchi di migrazione

def righe_di_prima(d) -> dict:
    """Ciò che un database di prima di D105 può avere: una specializzazione con bonus alla scheda, usi fuori dal
    nodo ed effetti che scattano fuori dalle azioni. Si scrive direttamente nelle tabelle: l'editor non lo accetta più."""
    with SessionLocal() as db:
        from app.models import Risorsa, Statistica, User
        master_id = db.scalar(select(User.id).where(User.role == "master"))
        s_str = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "STR"))
        pf = db.scalar(select(Risorsa.voce_id).where(Risorsa.codice == "HP"))
        sempre = {"trigger": {"evento": "passivo"}, "bersaglio": {"lato": "se", "forma": "singolo"},
                  "azione": {"op": "stat_mod", "stat": "precisione", "valore": 5}}
        colpito = {"trigger": {"evento": "quando_colpito"}, "bersaglio": {"lato": "nemico", "forma": "singolo"},
                   "azione": {"op": "danno"}, "formula": {"base": "pct_danno", "pct": 10, "tipo": "puro"}}
        base = {"v": 1, "interazioni": [], "etichette": []}
        spada = Particolarita(istanza_id=d["i_spada"], tipo="specializzazione", concessa_da=master_id, grado_nascita=10, ciclo=1,
                              mech={**base, "effetti": [sempre, colpito],
                                    "rider": [{"etichetta": "Arma", "grado": 0, "effetto": {
                                        "azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 7, "tipo": "fisico"}}}]})
        scudo = Particolarita(istanza_id=d["i_scudo"], tipo="specializzazione", concessa_da=master_id, grado_nascita=10, ciclo=1,
                              mech={**base, "effetti": [colpito], "rider": []})
        db.add_all([spada, scudo])
        db.flush()
        comuni = {"particolarita_id": spada.id, "fonte": "passiva"}
        db.add_all([Modificatore(**comuni, bersaglio_tipo="statistica", statistica_id=s_str, tipo="somma", valore=5),
                    Modificatore(**comuni, bersaglio_tipo="risorsa_max", risorsa_id=pf, tipo="somma", valore=20),
                    Modificatore(**comuni, bersaglio_tipo="derivata", derivata="difesa", tipo="somma", valore=4),
                    Modificatore(**comuni, bersaglio_tipo="usi_ricarica", abilita_id=d["scudo"], tipo="somma", valore=1),
                    Modificatore(**comuni, bersaglio_tipo="derivata", derivata="critico", tipo="somma", valore=3)])
        db.commit()
        return {"spada": spada.id, "scudo": scudo.id, "str": s_str, "pf": pf}


def test_d105_rows_from_before_load_stay_silent_and_are_reported(client, master):
    """Una riga rimasta da prima di D105 non rompe nulla: resta nel database, tace sempre, e si legge con il motivo."""
    d = scudo_e_scherma(client, master)
    prima = scheda(client, master)
    p = righe_di_prima(d)
    c = scheda(client, master)                                                   # la scheda si carica
    assert c["totals"] == prima["totals"]
    assert derivata(c, "difesa")["value"] == derivata(prima, "difesa")["value"]
    assert next(r for r in c["risorse"] if r["codice"] == "HP")["max"] == next(r for r in prima["risorse"] if r["codice"] == "HP")["max"]
    riga = next(s for s in c["stats"] if s["code"] == "STR")["modificatori"]
    assert [(x["effetto"], x["motivo"]) for x in riga["scartati"]] == [("+5", calcolo.MOTIVO_NON_AMMESSO)] and riga["applicati"] == []
    assert [x["motivo"] for x in derivata(c, "difesa")["modificatori"]["scartati"]] == [calcolo.MOTIVO_NON_AMMESSO]
    # la specializzazione dice quali righe non valgono più, e che ha un effetto «sempre»
    spec = next(a for a in conosciute(client, master) if a["id"] == d["i_spada"])["specializzazioni"][0]
    assert [(m["testo"], m["non_ammesso"], m["sotto_il_nodo"]) for m in spec["modificatori"]] == [
        ("STR +5", calcolo.MOTIVO_NON_AMMESSO, False), ("HP max +20", calcolo.MOTIVO_NON_AMMESSO, False),
        ("Difesa +4", calcolo.MOTIVO_NON_AMMESSO, False),
        ("Usi per ricarica di «Scudo» +1", calcolo.MOTIVO_FUORI_DAL_NODO, False), ("Prob. critico +3", None, True)]
    assert spec["fuori_dalle_azioni"] == 1
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        mods = [m for m in MOD.del_portatore(db, pg, in_uso=[d["spada"]]) if m["origine"]["tipo"] == "specializzazione"]
        assert [(m["bersaglio_tipo"], bool(m.get("tace")), bool(m.get("non_ammesso"))) for m in mods] == [
            ("statistica", True, True), ("risorsa_max", True, True), ("derivata", True, True), ("usi_ricarica", True, True),
            ("derivata", False, False)]                                          # anche usando il nodo: tacciono sempre
        assert db.get(Modificatore, mods[0]["id"]) is not None                   # nulla è stato tolto
    # lo scontro comincia senza l'effetto «sempre»
    sc = start(client, master, pg_ids=(1,))
    assert sc["state"]["combattenti"]["p1"]["status"] == []
    # chi la corregge deve togliere le righe non ammesse: il resto si salva
    r = client.patch(f"{API}/particolarita/{p['spada']}", headers=master, json={"modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": p["str"], "tipo": "somma", "valore": 5}]})
    assert r.status_code == 422 and "passiva generale" in r.json()["detail"]
    r = client.patch(f"{API}/particolarita/{p['spada']}", headers=master, json={"modificatori": [
        {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 3}]})
    assert r.status_code == 200, r.text
    assert "modificatori" not in next(s for s in scheda(client, master)["stats"] if s["code"] == "STR")


def test_the_migration_lists_are_read_only_and_propose_the_right_form(client, master, capsys):
    d = scudo_e_scherma(client, master)
    dai(client, master, nuova(client, master, "passiva", "Maestria di Spada"))    # un nome che c'è già
    with SessionLocal() as db:
        assert ELENCHI.elenca(db) == {"specializzazioni": 0, "bonus_alla_scheda": [], "fuori_dalle_azioni": []}
    p = righe_di_prima(d)
    specializza(client, master, d["i_scherma"], [{"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": 1}])
    with SessionLocal() as db:
        prima = (db.scalar(select(Modificatore.id).order_by(Modificatore.id.desc())), len(db.scalars(select(Particolarita)).all()))
        esito = ELENCHI.elenca(db)
        assert not db.dirty and not db.new and not db.deleted
        assert prima == (db.scalar(select(Modificatore.id).order_by(Modificatore.id.desc())), len(db.scalars(select(Particolarita)).all()))
    assert esito["specializzazioni"] == 3
    # 1. i bonus alla scheda, con la passiva generale proposta
    [x] = esito["bonus_alla_scheda"]
    assert (x["particolarita_id"], x["abilita"], x["ciclo"], x["portatore_tipo"], x["portatore_id"]) == (p["spada"], "Spada", 1, "pg", 1)
    assert [(r["testo"], r["motivo"]) for r in x["righe"]] == [
        ("STR +5", calcolo.MOTIVO_NON_AMMESSO), ("HP max +20", calcolo.MOTIVO_NON_AMMESSO), ("Difesa +4", calcolo.MOTIVO_NON_AMMESSO),
        ("Usi per ricarica di «Scudo» +1", calcolo.MOTIVO_FUORI_DAL_NODO)]
    prop = x["proposta"]
    assert prop["forma"] == "passiva generale" and prop["nome"] == f"Maestria di Spada ({x['portatore']})"   # non ripete un nome
    assert prop["testo"] == "STR +5 · HP max +20 · Difesa +4 · Usi per ricarica di «Scudo» +1" and prop["nota"]
    assert [(m["bersaglio_tipo"], m["tipo"], m["valore"]) for m in prop["modificatori"]] == [
        ("statistica", "somma", 5), ("risorsa_max", "somma", 20), ("derivata", "somma", 4), ("usi_ricarica", "somma", 1)]
    with SessionLocal() as db:                                                   # le righe proposte sono righe valide per una passiva
        from app import abilita as AB
        voce = AB.crea(db, tipo="passiva", nome=prop["nome"], descrizione=prop["descrizione"])
        assert len(MOD.imposta_di_voce(db, voce.voce_id, prop["modificatori"])) == 4
        db.rollback()
    # 2. gli effetti fuori dalle azioni, con la forma proposta
    per = {y["particolarita_id"]: y for y in esito["fuori_dalle_azioni"]}
    assert set(per) == {p["spada"], p["scudo"]}
    assert [(e["quando"], e["forma"]) for e in per[p["spada"]]["effetti"]] == [
        ("sempre", "passiva generale"), ("quando il personaggio viene colpito", "passiva generale"),
        ("sull'attacco base", "passiva generale")]
    assert not per[p["spada"]]["abilita_crea_qualcosa_che_dura"] and "non scatterebbe mai" in per[p["spada"]]["effetti"][1]["perche"]
    assert [(e["quando"], e["forma"]) for e in per[p["scudo"]]["effetti"]] == [
        ("quando il personaggio viene colpito", "effetto dello status creato dall'abilità")]
    assert per[p["scudo"]]["abilita_crea_qualcosa_che_dura"] and "vale già finché dura" in per[p["scudo"]]["effetti"][0]["perche"]
    assert all(e["testo"] for y in per.values() for e in y["effetti"])
    # da leggere, e dalla riga di comando: il database è obbligatorio e si apre in sola lettura
    testo = ELENCHI.racconta(esito)
    assert "Proposta: passiva generale «Maestria di Spada" in testo and "Decide l'autore" in testo
    with pytest.raises(SystemExit):
        ELENCHI.main([])
    percorso = config.DATABASE_URL.removeprefix("sqlite:///")
    engine.dispose()
    assert ELENCHI.main(["--db", percorso, "--json"]) == 0
    letto = json.loads(capsys.readouterr().out)
    assert letto["specializzazioni"] == 3 and [y["particolarita_id"] for y in letto["bonus_alla_scheda"]] == [p["spada"]]
    assert "mode=ro" in ELENCHI._url(percorso)
    with pytest.raises(SystemExit):
        ELENCHI._url(percorso + ".non-esiste")


def test_the_migration_lists_on_a_db_without_specializations(tmp_path, capsys):
    """Sulla copia dei dati reali non c'è nessuna specializzazione: lo script funziona e dice «nessuna»."""
    from sqlalchemy import create_engine
    vuoto = tmp_path / "vuoto.db"
    assert prepara(f"sqlite:///{vuoto.as_posix()}")["a"] == ultima_revisione()
    assert ELENCHI.main(["--db", str(vuoto)]) == 0
    testo = capsys.readouterr().out
    assert "Specializzazioni nel database: 0" in testo and testo.count("Nessuna.") == 2
    # un database che non ha ancora le tabelle delle abilità: lo dice, senza errori
    nudo = tmp_path / "nudo.db"
    create_engine(f"sqlite:///{nudo.as_posix()}").connect().close()
    assert ELENCHI.main(["--db", f"sqlite:///{nudo.as_posix()}"]) == 0
    assert "non ha ancora le tabelle delle abilità" in capsys.readouterr().out


# ================================================================ la revisione 0030

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0030").module


def test_revision_0030_matches_the_model(client):
    rev = revisione()
    t = StatusIstanzaSpecializzazione.__table__
    assert rev.revision == "0030" and rev.TABELLA == t.name
    assert {c.name for c in t.columns} == {c.name for c in rev.legami.columns} == {"status_istanza_id", "particolarita_id"}
    assert {(f.column.table.name, f.ondelete) for f in t.foreign_keys} == {("status_istanza", "CASCADE"), ("particolarita", "CASCADE")}
    assert verifica(engine) == []


def test_revision_0030_back_and_forth(client, master):
    rev = revisione()
    d = scudo_e_scherma(client, master)
    particolare(client, master, d["i_scudo"], "specializzazioni", {"effetti": [RIFLETTE]})
    sc = start(client, master, pg_ids=(1,))
    azione(client, master, sc, f"ist:{d['i_scudo']}", bersagli=["p1"])
    with SessionLocal() as db:
        assert len(db.scalars(select(StatusIstanzaSpecializzazione)).all()) == 1
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    assert rev.TABELLA not in inspect(engine).get_table_names()
    with engine.begin() as conn:                                                 # lo status e la specializzazione restano
        from sqlalchemy import func, table
        assert conn.scalar(select(func.count()).select_from(table("status_istanza"))) == 1
        assert conn.scalar(select(func.count()).select_from(table("particolarita"))) == 1
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        assert db.scalars(select(StatusIstanzaSpecializzazione)).all() == []      # il legame si è perso: lo dice la revisione
        assert len(db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1)).all()) == 1
    assert prepara(config.DATABASE_URL, copia=False)["a"] == ultima_revisione()   # rieseguita


def test_revision_0030_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    rev = revisione()
    with eng.connect() as c:
        assert {x["name"] for x in inspect(c).get_columns(rev.TABELLA)} == {"status_istanza_id", "particolarita_id"}
        assert {x["name"] for x in inspect(c).get_foreign_keys(rev.TABELLA)} == {
            "fk_status_istanza_specializzazione_status_istanza_id_status_istanza",
            "fk_status_istanza_specializzazione_particolarita_id_particolarita"}
    assert verifica(eng) == []
    with eng.connect() as c:
        command.downgrade(_config(c), rev.down_revision)
    with eng.connect() as c:
        assert rev.TABELLA not in inspect(c).get_table_names()
        command.downgrade(_config(c), rev.down_revision)                         # rieseguita non fa nulla
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []
    eng.dispose()


def test_revision_0030_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0030_status_specializzazioni.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo


def test_only_the_status_module_touches_the_new_table():
    """Un modulo per tabella: `status_istanza_specializzazione` la legge e la scrive solo app/status_istanze.py."""
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        if f.name not in ("status_istanze.py", "models.py"):
            assert "StatusIstanzaSpecializzazione" not in f.read_text(encoding="utf-8"), f.name
