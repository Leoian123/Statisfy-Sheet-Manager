"""D112, pacchetto C — lo status come fonte (docs/migrazione/PIANO_D112.md §4 e §9.2, docs/migrazione/D112_C.md).

Uno status non porta né modificatori né comportamenti propri: concede abilità passive, in modo vincolato, e sono
loro a portarli. I numeri non cambiano.

- i sette casi di D17 su «Re dei Giochi» e «All In» danno gli stessi numeri; un'abilità avuta per uno status conta
  come effetto attivo;
- due «Debolezza post-mortem» → −20% a ogni statistica, e la spiegazione nomina l'abilità e lo status; «Slancio di
  rinascita» → +50 al Bonus EXP;
- nessuna riga di `modificatore` appartiene a uno status, nessun flag di comportamento sta su uno status;
- in scontro Stordito fa saltare il turno, Veleno fa danno a ogni turno, Spine riflette, Marchio al 30% vale 30%;
- su una creatura, che non ha abilità del catalogo, lo status agisce;
- uno status derivato eredita ciò che il genitore concede;
- l'editor: `modificatori` non vuoti → 422 con la spiegazione; i due gesti rapidi; un comportamento fra i flag → 422;
- una passiva con una riga senza valore concessa da un titolo con `parametri.valore`;
- database dalle revisioni e database dal seed: stesso catalogo;
- uno status nascosto (D53) non dice al giocatore né il suo nome né quello dell'abilità che concede;
- la revisione 0033: costanti uguali al seed, idempotente, avanti e indietro, uno status non previsto;
- `passive.ricomponi`: comportamenti e modificatori di un insieme di abilità passive, da qualunque fonte vengano."""
import random
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, func, inspect, pool, select
from sqlalchemy.orm import Session

from app import abilita as AB
from app import catalogo, config, creature, passive, seed, status, titoli
from app import concessioni as CONC
from app import engine as E
from app import modificatori as MOD
from app import status_istanze as SI
from app.db import Base, SessionLocal, engine
from app.models import Abilita, Character, Concessione, Modificatore, PgAbilita, Status, Voce, VoceFlag
from migrations.runner import _config, prepara, verifica
from test_passo7b import dai, nuova, scheda
from test_passo8 import (applica, derivata, div, imposta_stat, nuovo_status, pct_fortuna, pg_id, riga, stat_id,
                         status_di, togli)
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo
from test_status import ctx, stato

S = "/api/status"
A = "/api/abilita"


# ---------------------------------------------------------------- aiuti

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0033").module


def sid(nome: str) -> int:
    with SessionLocal() as db:
        i = status.id_di(db, nome)
    assert i is not None, nome
    return i


def passiva_id(nome: str) -> int:
    with SessionLocal() as db:
        a = AB.per_nome(db, "passiva", nome)
    assert a is not None, nome
    return a.voce_id


def catalogo_status(client, h) -> dict:
    r = client.get(S, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def per_nome(risposta: dict, nome: str) -> dict:
    return next(s for s in risposta["status"] if s["nome"] == nome)


def dello_status(c: dict, chiave_riga: str = "STR") -> list[dict]:
    """Le righe della spiegazione di una statistica che vengono da uno status."""
    return [x for x in riga(c, chiave_riga)["modificatori"]["applicati"] if x["origine"] == "status"]


def scontro():
    """Uno scontro del motore con il catalogo vero: Eric (p1) e un lupo (n1), che è una creatura."""
    with SessionLocal() as db:
        return stato(db)


def fotografia(db) -> dict:
    """Il catalogo di ciò che gli status danno, senza id: per confrontare due database."""
    defs = status.definizioni(db)
    nomi = {d["id"]: d["nome"] for d in defs}
    passive_ = {v.nome: (v.descrizione, sorted(f for f in catalogo.flag_di(db, [v.id]).get(v.id, ())))
                for v in db.scalars(select(Voce).where(Voce.tipo == "abilita", Voce.sottotipo == "passiva"))}
    return {
        "status": {d["nome"]: {
            "flags": d["flags"], "flags_propri": sorted(d["flags_propri"]),
            "comportamenti": sorted((c["flag"], c["abilita"], nomi[c["da_id"]]) for c in d["comportamenti"]),
            "modificatori": sorted((m["passiva"]["nome"], m["testo"], m["effetto"]) for m in d["modificatori"])}
            for d in defs},
        "passive": passive_,
        "concessioni": sorted((nomi[sid_], c["oggetto"], c["vincolata"], str(c["parametri"]))
                              for sid_, righe in CONC.di_fonti(db, list(nomi)).items() for c in righe),
        "righe_su_status": db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id.in_(list(nomi)))),
    }


# ================================================================ D17: i sette casi, alla lettera

def test_d17_seven_cases_on_re_dei_giochi_and_all_in(client, master):
    """LCK 1500, base LCK / 100. La passiva è «Re dei Giochi»; «All In» è lo status del catalogo, che dà il suo
    divisore con l'abilità passiva «Tutto sul piatto» concessa in modo vincolato. Un'abilità avuta per uno status
    conta come effetto **attivo**, attivato quando lo status è stato applicato."""
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "LCK", 1500)
    bf = lambda: derivata(scheda(client, master, did), "bonusFortuna")  # noqa: E731
    # 1. nessun modificatore → 15
    assert bf()["value"] == 15 and "modificatori" not in bf()
    # 2. passiva «Re dei Giochi» (imposta divisore 50) → 30
    dai(client, master, passiva_id("Re dei Giochi"), pid=did)
    assert bf()["value"] == 30 and bf()["formula"] == "LCK / 50"
    # 3. più «All In» (imposta divisore 1, attivo) → 1500, con la passiva scartata
    all_in = sid("All In")
    ist = applica(client, master, did, all_in)
    d = bf()
    assert d["value"] == 1500
    [scartata] = d["modificatori"]["scartati"]
    assert (scartata["nome"], scartata["effetto_tipo"], scartata["valore"]) == ("Re dei Giochi", "permanente", 50)
    assert scartata["motivo"] == "un effetto in corso prevale su uno permanente: Tutto sul piatto"
    [applicata] = d["modificatori"]["applicati"]
    assert (applicata["nome"], applicata["concessa_da"], applicata["concessa_da_tipo"], applicata["effetto_tipo"],
            applicata["effetto"], applicata["origine"]) == ("Tutto sul piatto", "All In", "status", "in_corso", "= 1", "status")
    # 4. «All In» scade → 30
    togli(client, master, ist)
    assert bf()["value"] == 30
    # 5. passiva più due status +20% e +30% → 45
    piu20 = nuovo_status(client, master, "Fortuna +20", [pct_fortuna(20)])["id"]
    piu30 = nuovo_status(client, master, "Fortuna +30", [pct_fortuna(30)])["id"]
    a, b = applica(client, master, did, piu20), applica(client, master, did, piu30)
    assert bf()["value"] == 45
    togli(client, master, a), togli(client, master, b)
    # 6. «All In» più un +50% → 2250
    piu50 = nuovo_status(client, master, "Fortuna +50", [pct_fortuna(50)])["id"]
    ist, c = applica(client, master, did, all_in), applica(client, master, did, piu50)
    assert bf()["value"] == 2250
    togli(client, master, ist), togli(client, master, c)
    # 7. due status attivi che impostano il divisore a 1 e poi a 10 → vince il secondo: 150
    dieci = nuovo_status(client, master, "Azzardo prudente", [div(10)])["id"]
    applica(client, master, did, all_in), applica(client, master, did, dieci)
    d = bf()
    assert d["value"] == 150
    assert {(x["nome"], x["motivo"]) for x in d["modificatori"]["scartati"]} == {
        ("Tutto sul piatto", "vince l'ultimo attivato: Azzardo prudente"),
        ("Re dei Giochi", "un effetto in corso prevale su uno permanente: Azzardo prudente")}


# ================================================================ i tre status di partenza

def test_two_death_weaknesses_lower_every_stat_by_twenty_percent_and_the_explanation_names_both(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    deb = sid("Debolezza post-mortem")
    ist = applica(client, master, kid, deb)
    una = scheda(client, p1, kid)
    for codice, v in prima["totals"].items():
        assert una["totals"][codice] == pytest.approx(v * 0.9), codice
    [x] = dello_status(una)
    assert (x["nome"], x["concessa_da"], x["concessa_da_id"], x["vincolata"], x["effetto_tipo"], x["effetto"]) == (
        "Corpo provato dalla morte", "Debolezza post-mortem", deb, True, "in_corso", "−10%")
    togli(client, master, ist)
    applica(client, master, kid, deb, stack=2)
    due = scheda(client, p1, kid)
    for codice, v in prima["totals"].items():
        assert due["totals"][codice] == pytest.approx(v * 0.8), codice
    [x] = dello_status(due)
    assert (x["nome"], x["concessa_da"], x["effetto"]) == ("Corpo provato dalla morte", "Debolezza post-mortem ×2", "−20%")
    # chi lo porta ha l'abilità, finché lo status è addosso, e la scheda dice da dove viene; non si conta due volte
    [a] = [a for a in due["abilita"] if a["nome"] == "Corpo provato dalla morte"]
    assert (a["tipo"], a["concessa_da"]["fonte"], a["concessa_da"]["fonte_tipo"], a["concessa_da"]["vincolata"]) == (
        "passiva", "Debolezza post-mortem", "status", True)


def test_rebirth_momentum_gives_fifty_bonus_exp(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    ist = applica(client, master, kid, sid("Slancio di rinascita"))
    c = scheda(client, p1, kid)
    assert derivata(c, "bonusExp")["value"] == pytest.approx(derivata(prima, "bonusExp")["value"] + 50)
    [x] = [x for x in derivata(c, "bonusExp")["modificatori"]["applicati"] if x["origine"] == "status"]
    assert (x["nome"], x["concessa_da"], x["effetto"]) == ("Esperienza della rinascita", "Slancio di rinascita", "+50")
    togli(client, master, ist)
    dopo = scheda(client, p1, kid)
    assert derivata(dopo, "bonusExp")["value"] == derivata(prima, "bonusExp")["value"]
    assert not [a for a in dopo["abilita"] if a["nome"] == "Esperienza della rinascita"]  # finito lo status, finita l'abilità


# ================================================================ nulla resta sullo status

def test_no_modifier_row_and_no_behaviour_flag_belongs_to_a_status(client, master):
    with SessionLocal() as db:
        ids = list(db.scalars(select(Status.voce_id)))
        assert len(ids) == 39
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id.in_(ids))) == 0
        scritti = {f for ff in catalogo.flag_di(db, ids).values() for f in ff}
        assert scritti and scritti <= set(status.FLAG_PROPRI) and not scritti & set(catalogo.COMPORTAMENTI)
        assert not hasattr(Status, "mech") and "mech" not in {c["name"] for c in inspect(db.connection()).get_columns("status")}
        # ogni comportamento ha la sua abilità passiva: una per comportamento, non una per status
        passive_ = status.passive_dei_comportamenti(db)
        assert set(passive_) == set(catalogo.COMPORTAMENTI) == set(status.SEED_PASSIVE)
        assert len({p["id"] for p in passive_.values()}) == len(catalogo.COMPORTAMENTI) == 27
        nomi = {f: p["nome"] for f, p in passive_.items()}
        # il nome proposto, tranne dove era già di uno status: «Furto di vita (passiva)»
        assert nomi == {**status.SEED_PASSIVE, "furto_vita": "Furto di vita (passiva)"}
        # i tre status che si dividono «Danno a ogni turno» concedono la stessa abilità, in modo vincolato
        conc = CONC.di_fonti(db, ids)
        tick = {status.id_di(db, n) for n in ("Veleno", "Bruciatura", "Sanguinamento")}
        assert {(c["oggetto_id"], c["vincolata"]) for s in tick for c in conc[s]} == {(passive_["tick_danno"]["id"], True)}
        # i flag che descrivono lo status restano suoi
        assert catalogo.flag_di(db, [status.id_di(db, "Sonno")]) == {status.id_di(db, "Sonno"): ["si_rompe_colpito"]}
        assert catalogo.flag_di(db, [status.id_di(db, "Indebolito")]) == {status.id_di(db, "Indebolito"): ["valore_negativo"]}
    # l'editor riceve le concessioni e, in sola lettura, comportamenti e modificatori ricomposti
    cat = catalogo_status(client, master)
    # `modificatore` separa i comportamenti (vero) dai flag dello status (falso)
    assert {f["key"] for f in cat["flags"] if not f["modificatore"]} == set(status.FLAG_PROPRI)
    assert {f["key"] for f in cat["flags"] if f["modificatore"]} == set(catalogo.COMPORTAMENTI)
    voc = client.get("/api/catalogo/modificatori", headers=master).json()
    assert {"id": status.id_di(SessionLocal(), "Veleno"), "nome": "Veleno", "archiviata": False} in voc["status"]
    assert "salta_turno" in {f["v"] for f in client.get(A, headers=master).json()["flag"]}
    assert [c["key"] for c in cat["comportamenti"]] == list(catalogo.COMPORTAMENTI)
    assert all(c["abilita_id"] and c["abilita"] and c["testo"] == catalogo.FLAGS[c["key"]] for c in cat["comportamenti"])
    sonno = per_nome(cat, "Sonno")
    assert sonno["flags"] == ["salta_turno", "si_rompe_colpito"] and sonno["flags_propri"] == ["si_rompe_colpito"]
    [c] = sonno["comportamenti"]
    assert (c["flag"], c["abilita"], c["da_id"], c["testo"]) == ("salta_turno", "Turno saltato", sonno["id"], "Salta il turno")
    assert [(x["oggetto"], x["oggetto_sottotipo"], x["vincolata"]) for x in sonno["concessioni"]] == [("Turno saltato", "passiva", True)]
    deb = per_nome(cat, "Debolezza post-mortem")
    assert len(deb["modificatori"]) == 11 and {m["passiva"]["nome"] for m in deb["modificatori"]} == {"Corpo provato dalla morte"}
    assert {m["testo"].split(" ", 1)[1] for m in deb["modificatori"]} == {"−10%"} and deb["comportamenti"] == []
    all_in = per_nome(cat, "All In")
    assert [(m["passiva"]["nome"], m["testo"]) for m in all_in["modificatori"]] == [
        ("Tutto sul piatto", "Bonus Fortuna sui tiri: divisore = 1")]
    assert all_in["flags_propri"] == ["avvisa_scadenza"]


# ================================================================ in scontro nulla cambia

def test_stun_poison_thorns_and_a_thirty_percent_mark_still_act_in_a_fight(client):
    # Stordito: il lupo salta il turno
    s = scontro()
    eric, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    st = E.add_status(ctx(s), eric, lupo, "Stordito", turni=2)
    assert st["mod"] == {"salta_turno": True} and E.has(lupo, "salta_turno")
    E.next_turn(s, random.Random(1))
    assert E.current(s)["id"] == "p1"  # il turno del lupo è stato saltato
    # Veleno: 7 danni a inizio turno, per ogni stack
    s = scontro()
    eric, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    st = E.add_status(ctx(s), eric, lupo, "Veleno", stack=2, turni=3, valore=7)
    assert st["mod"] == {"tick_danno": True}
    E.next_turn(s, random.Random(1))
    assert E.current(s)["id"] == "n1" and lupo["hp"] == 1000 - 14
    # Spine: il 10% del danno subito torna a chi colpisce
    s = scontro()
    eric, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    assert E.add_status(ctx(s), eric, eric, "Spine", turni=3, valore=10)["mod"] == {"riflesso": True}
    E.next_turn(s, random.Random(1))
    E.act(s, {"attore": "n1", "abilita": "Attacco", "bersagli": ["p1"]}, random.Random(1))
    subito = 2000 - eric["hp"]
    assert subito > 0 and lupo["hp"] == pytest.approx(1000 - subito * 0.10)
    # Marchio al 30%: il lupo subisce il 30% in più
    senza, con = scontro(), scontro()
    E.act(senza, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"]}, random.Random(1))
    assert E.add_status(ctx(con), con["combattenti"]["p1"], con["combattenti"]["n1"], "Marchio", turni=3,
                        valore=30)["mod"] == {"marchio": True}
    E.act(con, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"]}, random.Random(1))
    base = 1000 - senza["combattenti"]["n1"]["hp"]
    assert base > 0 and 1000 - con["combattenti"]["n1"]["hp"] == pytest.approx(base * 1.3)


def test_the_engine_table_is_recomposed_from_what_statuses_grant(client):
    """Il motore riceve la tabella di sempre: `flags` e `modificatori` di ogni status, ricomposti dalle abilità
    passive che lo status concede in modo vincolato."""
    with SessionLocal() as db:
        tab = status.per_scontro(db)
        d = lambda nome: status.definizione(tab, status.id_di(db, nome))  # noqa: E731
        assert d("Invisibile")["flags"] == ["invisibilita", "non_bersagliabile", "si_rompe_agisce"]
        assert d("Indebolito")["flags"] == ["danno_bonus", "valore_negativo"]
        assert d("Legame")["flags"] == ["legame", "termina_con_scontro"] and d("Bagnato")["flags"] == []
        assert len(d("Debolezza post-mortem")["modificatori"]) == 11
        assert [(m["bersaglio_tipo"], m["derivata"], m["parametro"], m["tipo"], m["valore"])
                for m in d("All In")["modificatori"]] == [("derivata", "bonusFortuna", "divisore", "imposta", 1.0)]
        assert set(d("All In")["modificatori"][0]) == set(status.MOD_CAMPI)
        # gli status che il motore applica da solo si trovano ancora dal comportamento
        assert {k: status.definizione(tab, v)["nome"] for k, v in tab["base"].items()} == {
            "scudo": "Scudo", "salvavita": "Salvavita", "legame": "Legame", "riflesso": "Spine", "rivelato": "Rivelato",
            "stat_mod": "Modifica", "malus_morte": "Debolezza post-mortem", "bonus_morte": "Slancio di rinascita"}
        # tolta la concessione, lo status non dà più quel comportamento
        veleno = status.id_di(db, "Veleno")
        status.imposta_concessioni(db, veleno, [])
        assert status.definizione(status.per_scontro(db), veleno)["flags"] == []
        db.rollback()


# ================================================================ una creatura non ha abilità del catalogo

def test_a_status_acts_on_a_creature_that_has_no_catalog_abilities(client, master):
    # in scontro: il lupo è una creatura, e il Veleno gli fa danno a ogni turno
    s = scontro()
    lupo = s["combattenti"]["n1"]
    assert not str(lupo.get("rif")).startswith("pg:")
    E.add_status(ctx(s), s["combattenti"]["p1"], lupo, "Veleno", turni=3, valore=9)
    E.next_turn(s, random.Random(1))
    assert lupo["hp"] == 1000 - 9
    # fuori dallo scontro: l'esemplare di una creatura con la «Debolezza post-mortem» ha le sue undici righe, attive,
    # lette dalla definizione; nessuna istanza di abilità nasce per lui
    with SessionLocal() as db:
        esemplare = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), nome="Lupo A", livello=4)
        db.flush()
        SI.applica(db, esemplare, status.id_di(db, "Debolezza post-mortem"), stack=2)
        mods = MOD.del_portatore(db, esemplare)
        assert len(mods) == 11 and {(m["effetto"], m["tipo"], m["valore"]) for m in mods} == {("in_corso", "aumenta", -20.0)}
        assert {(m["origine"]["nome"], m["origine"]["fonte_nome"]) for m in mods} == {
            ("Corpo provato dalla morte", "Debolezza post-mortem ×2")}
        SI.applica(db, esemplare, status.id_di(db, "Veleno"), valore=5)
        assert "tick_danno" in next(x for x in SI.di(db, esemplare, nascosti=True) if x["nome"] == "Veleno")["flags"]
        db.rollback()


# ================================================================ un derivato eredita ciò che il genitore concede

def test_a_derived_status_inherits_what_its_parent_grants(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)["totals"]["STR"]
    deb, veleno = sid("Debolezza post-mortem"), sid("Veleno")
    r = client.post(S, json={"nome": "Debolezza profonda", "parent_id": deb, "comportamenti": ["anti_cura"]}, headers=master)
    assert r.status_code == 201, r.text
    figlia = status_di(r.json())
    assert figlia["modificatori"] == [] and len(figlia["modificatori_ereditati"]) == 11
    assert {(m["passiva"]["nome"], m["da_id"]) for m in figlia["modificatori_ereditati"]} == {("Corpo provato dalla morte", deb)}
    assert [(c["flag"], c["da_id"]) for c in figlia["comportamenti"]] == [("anti_cura", figlia["id"])]
    assert [x["oggetto"] for x in figlia["concessioni"]] == ["Cure ridotte"]
    assert [(x["oggetto"], x["da_id"]) for x in figlia["concessioni_ereditate"]] == [("Corpo provato dalla morte", deb)]
    assert figlia["flags"] == ["anti_cura", "malus_morte", "persiste_alla_morte"] and figlia["flags_propri"] == []
    applica(client, master, kid, figlia["id"])
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == pytest.approx(prima * 0.9)
    [x] = dello_status(c)
    assert (x["nome"], x["concessa_da"]) == ("Corpo provato dalla morte", "Debolezza profonda")
    # chi lo porta ha le abilità concesse da lui e quelle concesse dal genitore
    assert {a["nome"] for a in c["abilita"] if (a["concessa_da"] or {}).get("fonte_tipo") == "status"} == {
        "Corpo provato dalla morte", "Cure ridotte"}
    # un derivato di Veleno fa danno a ogni turno senza concedere nulla di suo, anche nel motore
    r = client.post(S, json={"nome": "Veleno di vipera", "parent_id": veleno}, headers=master)
    vipera = status_di(r.json())
    assert vipera["flags"] == ["tick_danno"] and vipera["concessioni"] == []
    assert [(c["flag"], c["da_id"]) for c in vipera["comportamenti"]] == [("tick_danno", veleno)]
    s = scontro()
    st = E.add_status(ctx(s), s["combattenti"]["p1"], s["combattenti"]["n1"], "Veleno di vipera", turni=2, valore=4)
    assert st["mod"] == {"tick_danno": True}


# ================================================================ l'editor: rifiuti e gesti rapidi

def test_status_with_modifiers_is_rejected_and_the_two_quick_gestures_create_grants(client, master, p1):
    s_str = stat_id(client, master, "STR")
    piu5 = {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 5}
    # `modificatori` non vuoti: 422, con la spiegazione di D82
    r = client.post(S, json={"nome": "Furia", "polarita": "buono", "modificatori": [piu5]}, headers=master)
    assert r.status_code == 422
    assert "non porta modificatori diretti" in r.json()["detail"] and "abilità passiva" in r.json()["detail"] and "«bonus»" in r.json()["detail"]
    with SessionLocal() as db:
        assert catalogo.trova(db, "status", "Furia") is None
        with pytest.raises(MOD.ModificatoreNonValido, match="non porta modificatori diretti"):  # il servizio dei modificatori
            MOD.imposta_di_voce(db, status.id_di(db, "Veleno"), [piu5])
        db.rollback()
    # un comportamento fra i flag: 422, con la spiegazione
    r = client.post(S, json={"nome": "Furia", "polarita": "buono", "flags": ["salta_turno"]}, headers=master)
    assert r.status_code == 422 and "è un comportamento" in r.json()["detail"] and "«comportamenti»" in r.json()["detail"]
    r = client.post(S, json={"nome": "Furia", "polarita": "buono", "comportamenti": ["avvisa_scadenza"]}, headers=master)
    assert r.status_code == 422 and "non è un comportamento" in r.json()["detail"]
    # il gesto «aggiungi un bonus»: nasce la passiva e la concessione, vincolata
    r = client.post(S, json={"nome": "Furia", "polarita": "buono", "flags": ["avvisa_scadenza"],
                             "bonus": [{"nome": "Sangue caldo", "modificatori": [piu5]}]}, headers=master)
    assert r.status_code == 201, r.text
    furia = status_di(r.json())
    [c] = furia["concessioni"]
    assert (c["oggetto"], c["oggetto_tipo"], c["oggetto_sottotipo"], c["vincolata"]) == ("Sangue caldo", "abilita", "passiva", True)
    assert [(m["testo"], m["passiva"]["nome"], m["concessione_id"]) for m in furia["modificatori"]] == [("STR +5", "Sangue caldo", c["id"])]
    assert furia["flags_propri"] == ["avvisa_scadenza"] and furia["comportamenti"] == []
    with SessionLocal() as db:
        a = db.get(Abilita, c["oggetto_id"])
        assert a.sottotipo == "passiva" and a.voce.descrizione == "Bonus di «Furia»."
        assert len(db.scalars(select(Modificatore).where(Modificatore.voce_id == a.voce_id)).all()) == 1
    # il gesto «aggiungi un comportamento»: lo status concede la passiva di quel comportamento, che c'è già
    stordito = per_nome(catalogo_status(client, master), "Stordito")
    r = client.patch(f"{S}/{furia['id']}", json={"comportamenti": ["salta_turno", "scudo"]}, headers=master)
    assert r.status_code == 200, r.text
    furia = status_di(r.json(), furia["id"])
    assert [(x["flag"], x["abilita"]) for x in furia["comportamenti"]] == [("salta_turno", "Turno saltato"), ("scudo", "Assorbimento dei danni")]
    assert furia["flags"] == ["avvisa_scadenza", "salta_turno", "scudo"] and furia["flags_propri"] == ["avvisa_scadenza"]
    assert furia["comportamenti"][0]["abilita_id"] == stordito["comportamenti"][0]["abilita_id"]   # una per comportamento
    assert [(x["oggetto"], x["vincolata"]) for x in furia["concessioni"]] == [
        ("Sangue caldo", True), ("Turno saltato", True), ("Assorbimento dei danni", True)]
    # ripetuto non aggiunge nulla; un secondo bonus si aggiunge agli altri
    r = client.patch(f"{S}/{furia['id']}", json={"comportamenti": ["scudo"], "bonus": [{"modificatori": [
        {"bersaglio_tipo": "derivata", "derivata": "evasione", "tipo": "aumenta", "valore": None}]}]}, headers=master)
    assert r.status_code == 200, r.text
    furia = status_di(r.json(), furia["id"])
    assert len(furia["concessioni"]) == 4 and [m["testo"] for m in furia["modificatori"]] == ["STR +5", "Evasione +valore%"]
    # cambiare i flag dello status non tocca ciò che concede; un comportamento si toglie togliendo la concessione
    r = client.patch(f"{S}/{furia['id']}", json={"flags": []}, headers=master)
    furia = status_di(r.json(), furia["id"])
    assert furia["flags"] == ["salta_turno", "scudo"] and furia["flags_propri"] == []
    tenute = [{k: x[k] for k in ("id", "oggetto_id", "vincolata", "parametri")} for x in furia["concessioni"]
              if x["oggetto"] != "Turno saltato"]
    r = client.patch(f"{S}/{furia['id']}", json={"concessioni": tenute}, headers=master)
    furia = status_di(r.json(), furia["id"])
    assert furia["flags"] == ["scudo"] and [x["flag"] for x in furia["comportamenti"]] == ["scudo"]
    # su chi porta lo status: +5 alla STR, e l'evasione sale dell'intensità dell'istanza (la riga senza valore)
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    applica(client, master, kid, furia["id"], valore=20)
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == prima["totals"]["STR"] + 5
    [x] = [x for x in derivata(c, "evasione")["modificatori"]["applicati"] if x["origine"] == "status"]
    assert (x["effetto"], x["concessa_da"]) == ("+20%", "Furia")


def test_a_behaviour_passive_is_born_on_first_use_and_a_passive_can_carry_a_behaviour(client, master):
    """Il comportamento è un flag di un'abilità passiva: il Master può metterlo su una passiva sua, e uno status che
    la concede in modo vincolato dà quel comportamento."""
    r = client.post(A, json={"tipo": "passiva", "nome": "Pelle di pietra", "flags": ["invulnerabile"]}, headers=master)
    assert r.status_code == 201, r.text
    pietra = r.json()["id"]
    assert next(a for a in r.json()["abilita"] if a["id"] == pietra)["flags"] == ["invulnerabile"]
    # su un'abilità che non è passiva un comportamento non ci sta
    assert client.post(A, json={"tipo": "attiva", "nome": "Colpo", "flags": ["invulnerabile"]}, headers=master).status_code == 422
    r = client.post(S, json={"nome": "Statua", "polarita": "buono",
                             "concessioni": [{"oggetto_id": pietra, "vincolata": True}]}, headers=master)
    assert r.status_code == 201, r.text
    statua = status_di(r.json())
    assert statua["flags"] == ["invulnerabile"] and statua["comportamenti"][0]["abilita"] == "Pelle di pietra"
    # non vincolata, la passiva viene consegnata e resta: non è «finché lo status è addosso», e lo status non la legge
    r = client.patch(f"{S}/{statua['id']}", json={"concessioni": [{"oggetto_id": pietra, "vincolata": False,
                                                                 "limite_consegne": 1}]}, headers=master)
    assert status_di(r.json(), statua["id"])["flags"] == []
    # un comportamento senza ancora una passiva: nasce al primo uso, con il nome proposto
    with SessionLocal() as db:
        vecchia = status.passive_dei_comportamenti(db)["confuso"]["id"]
        db.execute(VoceFlag.__table__.delete().where(VoceFlag.voce_id == vecchia, VoceFlag.flag == "confuso"))
        db.commit()
        assert "confuso" not in status.passive_dei_comportamenti(db)
    assert next(c for c in catalogo_status(client, master)["comportamenti"] if c["key"] == "confuso")["abilita_id"] is None
    r = client.patch(f"{S}/{statua['id']}", json={"comportamenti": ["confuso"]}, headers=master)
    assert r.status_code == 200, r.text
    [c] = status_di(r.json(), statua["id"])["comportamenti"]
    assert c["flag"] == "confuso" and c["abilita"] == "Bersagli a caso (passiva)" and c["abilita_id"] != vecchia


# ================================================================ l'intensità di un'abilità concessa da un'altra fonte

def test_a_valueless_row_takes_the_intensity_from_the_grant(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    s_str = stat_id(client, master, "STR")
    prima = scheda(client, p1, kid)["totals"]["STR"]
    vigore = nuova(client, master, "passiva", "Vigore", modificatori=[
        {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": None}])
    # il titolo la concede con `parametri.valore = 20`: vale 20
    t = titolo(client, master, "Braccio di ferro", concessioni=[{"oggetto_id": vigore, "vincolata": True,
                                                                 "parametri": {"valore": 20}}])
    tid = t["id"]
    [conc] = next(x for x in t["titoli"] if x["id"] == tid)["concessioni"]
    assert conc["parametri"] == {"valore": 20} and "intensità 20" in conc["testo"]
    dai_titolo(client, master, kid, tid)
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == prima + 20
    [x] = [x for x in riga(c, "STR")["modificatori"]["applicati"] if x["nome"] == "Vigore"]
    assert (x["effetto"], x["effetto_tipo"], x["concessa_da"], x["concessa_da_tipo"]) == ("+20", "permanente", "Braccio di ferro", "titolo")
    togli_titolo(client, master, kid, tid)
    # senza `valore` non dà nulla, e la spiegazione lo dice
    t2 = titolo(client, master, "Braccio stanco", concessioni=[{"oggetto_id": vigore, "vincolata": True}])["id"]
    dai_titolo(client, master, kid, t2)
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == prima
    [x] = [x for x in riga(c, "STR")["modificatori"]["scartati"] if x["nome"] == "Vigore"]
    assert "manca l'intensità" in x["motivo"] and x["concessa_da"] == "Braccio stanco"
    # un'intensità che non è un numero è rifiutata
    r = client.post("/api/titoli", json={"nome": "Storto", "concessioni": [
        {"oggetto_id": vigore, "vincolata": True, "parametri": {"valore": "tanto"}}]}, headers=master)
    assert r.status_code == 422 and "intensità" in r.json()["detail"]


# ================================================================ D53

def test_a_hidden_status_shows_the_player_neither_its_name_nor_the_ability_it_grants(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    applica(client, master, kid, sid("Stordito"), visibile=False)
    applica(client, master, kid, sid("Debolezza post-mortem"), visibile=False)
    del_master, del_giocatore = scheda(client, master, kid), scheda(client, p1, kid)
    # agiscono: −10% anche per il giocatore
    assert del_giocatore["totals"]["STR"] == del_master["totals"]["STR"] == pytest.approx(prima["totals"]["STR"] * 0.9)
    # il Master legge tutto
    assert {a["nome"] for a in del_master["abilita"] if (a["concessa_da"] or {}).get("fonte_tipo") == "status"} == {
        "Turno saltato", "Corpo provato dalla morte"}
    [vede] = dello_status(del_master)
    assert (vede["nome"], vede["concessa_da"]) == ("Corpo provato dalla morte", "Debolezza post-mortem")
    # il giocatore no: né lo status, né l'abilità che concede, in nessun punto della scheda
    testo = str(del_giocatore)
    for parola in ("Stordito", "Turno saltato", "Debolezza post-mortem", "Corpo provato dalla morte"):
        assert parola not in testo, parola
    [non_vede] = dello_status(del_giocatore)
    assert (non_vede["nome"], non_vede["origine_id"], non_vede["concessa_da"], non_vede["concessa_da_id"], non_vede["effetto"]) == (
        "Effetto nascosto", None, "un effetto nascosto", None, "−10%")
    # mostrato lo status, il giocatore legge anche l'abilità
    visibile = sid("Marchio")
    applica(client, master, kid, visibile)
    assert "Danni subiti aumentati" in {a["nome"] for a in scheda(client, p1, kid)["abilita"]}


# ================================================================ seed e revisione: lo stesso catalogo

def test_a_database_from_the_revisions_and_one_from_the_seed_have_the_same_catalog(client, tmp_path):
    with SessionLocal() as db:
        dalle_revisioni = fotografia(db)
    assert dalle_revisioni["righe_su_status"] == 0
    assert len(dalle_revisioni["passive"]) >= 27 + 3 and len(dalle_revisioni["concessioni"]) == 33 + 3
    # un database nato dai modelli, riempito dal seed dell'app
    dal_seed = create_engine(f"sqlite:///{(tmp_path / 'dal_seed.db').as_posix()}", poolclass=pool.NullPool)
    try:
        Base.metadata.create_all(dal_seed)
        with Session(dal_seed) as db:
            seed.seed(db)
            assert fotografia(db) == dalle_revisioni
            # rieseguito, il seed non aggiunge nulla
            status.assicura_seed(db), MOD.assicura_seed(db), titoli.assicura_seed(db)
            assert fotografia(db) == dalle_revisioni
    finally:
        dal_seed.dispose()


def test_revision_0033_constants_equal_the_app_seed():
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0033", "0032")
    assert tuple(rev.COMPORTAMENTI) == catalogo.COMPORTAMENTI
    assert {f: n for f, (n, _) in rev.COMPORTAMENTI.items()} == status.SEED_PASSIVE
    assert {f: t for f, (_, t) in rev.COMPORTAMENTI.items()} == {f: catalogo.FLAGS[f] for f in catalogo.COMPORTAMENTI}
    assert rev.PASSIVE_PER_FLAG == {f: (s["nome"], s["descrizione"]) for f, s in MOD.SEED_PASSIVE_MORTE.items()}
    [bonus] = titoli.SEED["status"]["bonus"]
    assert rev.STATUS_ALL_IN == titoli.SEED["status"]["nome"] and rev.PASSIVA_ALL_IN == (bonus["nome"], bonus["descrizione"])
    assert (rev.SUFFISSO, rev.PASSIVA) == (status.SUFFISSO_PASSIVA, status.PASSIVA)
    assert rev.norm("  Dàrdo   Arcano ") == catalogo.norm("  Dàrdo   Arcano ")
    # ciò che resta sullo status e ciò che passa a un'abilità non si sovrappongono
    assert set(status.FLAG_PROPRI) | set(catalogo.COMPORTAMENTI) == set(status.FLAG_STATUS)
    assert not set(status.FLAG_PROPRI) & set(catalogo.COMPORTAMENTI)
    assert set(status.FLAG_PROPRI) == {"si_rompe_colpito", "si_rompe_agisce", "invisibilita", "valore_negativo",
                                       "termina_con_scontro", "persiste_alla_morte", "malus_morte", "bonus_morte",
                                       "rimosso_dal_riposo", "avvisa_scadenza"}


def test_revision_0033_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0033_d112_status_come_fonte.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo


def test_revision_0033_is_idempotent_and_goes_back_and_forth(client, master):
    with SessionLocal() as db:
        prima = fotografia(db)
    engine.dispose()
    with engine.begin() as c:  # rieseguita non trova nulla da fare
        assert revisione().trasforma(c) == {"modificatori": [], "comportamenti": {"nate": [], "concessioni": 0, "flag": 0}}
    with SessionLocal() as db:
        assert fotografia(db) == prima
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0032")
    voce_flag, voce = Table("voce_flag", MetaData(), autoload_with=engine), Table("voce", MetaData(), autoload_with=engine)
    with engine.connect() as c:
        assert "mech" in {x["name"] for x in inspect(c).get_columns("status")}
        # i comportamenti sono tornati flag degli status: il programma di prima li legge lì
        sugli_status = c.execute(select(voce.c.nome, voce_flag.c.flag).join(voce, voce.c.id == voce_flag.c.voce_id)
                                 .where(voce.c.tipo == "status", voce_flag.c.flag.in_(catalogo.COMPORTAMENTI))).all()
        assert len(sugli_status) == 33 and ("Stordito", "salta_turno") in sugli_status and ("Veleno", "tick_danno") in sugli_status
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0032" and verifica(engine) == []
    with SessionLocal() as db:  # risalendo ritrova passive e concessioni: nessun doppione
        assert fotografia(db) == prima


def test_revision_0033_moves_an_unforeseen_status_to_a_passive_named_after_it(client, master):
    """Uno status creato a mano prima della 0033, con righe proprie e un comportamento: le righe passano a «Effetto
    di ‹nome›» con il loro id, il comportamento alla passiva che lo porta già."""
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0032")
    md = MetaData()
    voce, st = Table("voce", md, autoload_with=engine), Table("status", md, autoload_with=engine)
    voce_flag, mod = Table("voce_flag", md, autoload_with=engine), Table("modificatore", md, autoload_with=engine)
    stat = Table("statistica", md, autoload_with=engine)
    with engine.begin() as c:
        s_str = c.scalar(select(stat.c.voce_id).where(stat.c.codice == "STR"))
        furia = c.execute(voce.insert().values(tipo="status", sottotipo="", nome="Furia", nome_norm="furia",
                                               stato="definita", created_at="", updated_at="", version=1)).inserted_primary_key[0]
        c.execute(st.insert().values(voce_id=furia, polarita="buono", dispellabile=True))
        c.execute(voce_flag.insert().values(voce_id=furia, flag="salta_turno"))
        c.execute(voce_flag.insert().values(voce_id=furia, flag="rimosso_dal_riposo"))
        riga_id = c.execute(mod.insert().values(voce_id=furia, bersaglio_tipo="statistica", statistica_id=s_str,
                                                tipo="aumenta", fonte="attiva", valore=None)).inserted_primary_key[0]
        # uno status che si chiama come la passiva proposta: il nome è già preso
        c.execute(st.insert().values(voce_id=c.execute(voce.insert().values(
            tipo="status", sottotipo="", nome="Effetto di Furia", nome_norm="effetto di furia", stato="definita",
            created_at="", updated_at="", version=1)).inserted_primary_key[0], polarita="buono", dispellabile=True))
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0032" and verifica(engine) == []
    with SessionLocal() as db:
        d = next(x for x in status.definizioni(db) if x["nome"] == "Furia")
        assert d["flags"] == ["rimosso_dal_riposo", "salta_turno"] and d["flags_propri"] == ["rimosso_dal_riposo"]
        [m] = d["modificatori"]
        assert (m["id"], m["passiva"]["nome"], m["testo"], m["effetto"], m["valore"]) == (
            riga_id, "Effetto di Furia (passiva)", "STR +valore%", "permanente", None)
        assert [(c["flag"], c["abilita"]) for c in d["comportamenti"]] == [("salta_turno", "Turno saltato")]
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id == furia)) == 0
        assert {(c.vincolata, db.get(Voce, c.oggetto_id).nome) for c in db.scalars(
            select(Concessione).where(Concessione.fonte_id == furia))} == {(True, "Effetto di Furia (passiva)"), (True, "Turno saltato")}
        # una sola passiva «Turno saltato» in tutto il catalogo
        assert db.scalar(select(func.count()).select_from(VoceFlag).where(VoceFlag.flag == "salta_turno")) == 1
    # la riga senza valore vale l'intensità dell'istanza, come prima
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, master, kid)["totals"]["STR"]
    applica(client, master, kid, furia, valore=50)
    assert scheda(client, master, kid)["totals"]["STR"] == pytest.approx(prima * 1.5)


def test_revision_0033_on_an_empty_db(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    prepara(url)
    eng = create_engine(url)
    try:
        assert verifica(eng) == []
        with Session(eng) as db:
            f = fotografia(db)
            assert f["righe_su_status"] == 0 and len(f["concessioni"]) == 36
            assert f["status"]["Stordito"]["comportamenti"] == [("salta_turno", "Turno saltato", "Stordito")]
    finally:
        eng.dispose()


# ================================================================ la ricomposizione, a partire dalle abilità

def test_ricomponi_reads_behaviours_and_modifiers_from_abilities_whatever_grants_them(client, master):
    s_str = stat_id(client, master, "STR")
    spada = nuova(client, master, "skill", "Spada")
    guardia = nuova(client, master, "passiva", "Guardia alta", flags=["scudo", "riflesso"], vale_usando_id=spada,
                    modificatori=[{"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 3}])
    attiva = nuova(client, master, "attiva", "Colpo netto")
    with SessionLocal() as db:
        saltato = status.passive_dei_comportamenti(db)["salta_turno"]["id"]
        corpo = AB.per_nome(db, "passiva", "Corpo provato dalla morte").voce_id
        r = passive.ricomponi(db, [guardia, saltato, attiva, corpo, 10 ** 6, guardia])
        # i comportamenti di tutte, una volta ciascuno, nell'ordine del vocabolario
        assert r["flags"] == ["salta_turno", "riflesso", "scudo"]
        assert list(r["per_abilita"]) == [guardia, saltato, corpo]  # un'attiva e un id che non c'è non danno nulla
        g = r["per_abilita"][guardia]
        assert (g["nome"], g["flags"], g["condizione"]) == ("Guardia alta", ["riflesso", "scudo"], {"abilita_id": spada, "nome": "Spada"})
        [m] = g["modificatori"]
        assert (m["testo"], m["passiva"], m["condizione"]) == ("STR +3", {"id": guardia, "nome": "Guardia alta"},
                                                              {"abilita_id": spada, "nome": "Spada"})
        assert len(r["modificatori"]) == 1 + 11 and r["modificatori"][0] == m
        assert r["per_abilita"][saltato]["modificatori"] == [] and r["per_abilita"][corpo]["flags"] == []
        assert passive.ricomponi(db, []) == {"flags": [], "modificatori": [], "per_abilita": {}}
        # una passiva con una condizione d'uso concessa da uno status: il motore riceve le sue righe e i suoi
        # comportamenti **con la condizione** (pacchetto E: li applica solo durante quell'uso); la scheda le mostra
        # con il motivo
        s = status.crea(db, "Postura", polarita="buono")
        status.imposta_concessioni(db, s.voce_id, [{"oggetto_id": guardia, "vincolata": True}])
        d = next(x for x in status.definizioni(db) if x["id"] == s.voce_id)
        assert d["flags"] == ["riflesso", "scudo"] and len(d["modificatori"]) == 1
        per_motore = status.definizione(status.tabella([d]), s.voce_id)
        [riga_motore] = per_motore["modificatori"]
        assert riga_motore["condizione"] == {"abilita_id": spada, "nome": "Spada"} and riga_motore["valore"] == 3
        assert per_motore["condizioni"] == {"riflesso": [spada], "scudo": [spada]}
        assert status.mod_di(per_motore) == {"riflesso": [spada], "scudo": [spada]}
        pg = db.get(Character, 1)
        SI.applica(db, pg, s.voce_id)
        [riga_] = [m for m in MOD.del_portatore(db, pg) if m["origine"].get("abilita_id") == guardia]
        assert riga_["tace"] == "vale solo usando «Spada» o un suo discendente" and riga_["effetto"] == "in_corso"
        [riga_] = [m for m in MOD.del_portatore(db, pg, in_uso=[spada]) if m["origine"].get("abilita_id") == guardia]
        assert not riga_.get("tace") and riga_["valore"] == 3
        # l'istanza che il personaggio ha per lo status non si conta una seconda volta fra le sue passive
        assert db.scalar(select(func.count()).select_from(PgAbilita).where(
            PgAbilita.pg_id == 1, PgAbilita.abilita_id == guardia, PgAbilita.concessione_id.is_not(None))) == 1
        db.rollback()
