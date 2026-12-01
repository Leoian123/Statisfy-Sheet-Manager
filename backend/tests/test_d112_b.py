"""D112, pacchetto B: la specializzazione come fonte, e il motore (docs/migrazione/archivio/PIANO_D112.md §9.2,
docs/migrazione/archivio/D112_B.md).

- una specializzazione concede un'abilità del catalogo, scelta o creata nello stesso gesto, e non rifiuta nulla
  «perché è una specializzazione»;
- due fonti che concedono la stessa abilità: una sola istanza, come per le concessioni;
- il costo dell'azione, l'intensità di uno status applicato, gli effetti «al lancio» aggiunti, il contrattacco,
  l'attacco base: nel motore, con le abilità come le prepara `uso.per_motore`;
- D100 (il nodo fuso), D84 (gli antenati), D98 (gli usi per ricarica) detti con la condizione d'uso;
- la richiesta di specializzazione porta l'abilità;
- la revisione 0034: converte una specializzazione di prima e il comportamento in scontro è lo stesso.
Il motore da solo (`engine.vale`, uno scontro salvato prima di D112) è in tests/test_d105_d106.py."""
import json
import logging
import random
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, func, inspect, pool, select

from app import config, risorse
from app import engine as E
from app import status as ST
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, Modificatore, Particolarita, PgAbilita, Ticket, User
from app.routers.scontri import pg_combatant, uso_azione
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_api import kelvin_id
from test_d61_d73 import riapprendi, usa
from test_engine import ab
from test_passo7a import cat, modifica, sfera, sid, una
from test_passo7b import conosciute, dai, imposta, nuova, scheda
from test_passo7c import conoscenza
from test_passo7d import chiedi, contesto, decidi
from test_passo8 import derivata, ris_id, stat_id, voc

API = "/api/abilita"
pytestmark = pytest.mark.usefixtures("senza_esempi")

DARDO = M(EFF("danno", F("fissa", tipo="Vis", min=10)), etichette=["Proiettile"], tiro_colpire=False)          # 30 MP
SCINTILLA = M(EFF("danno", F("fissa", tipo="Vis", min=1)), mp=5, tiro_colpire=False)                            # 5 MP
VELENOSO = M(EFF("status_applica", status="Veleno", valore=50, turni=5), tiro_colpire=False)
SCUDO = M(EFF("stat_mod", lato="alleato", stat="difesaMag", valore=10, turni=3), tipo="skill", mp=0, tiro_colpire=False)
SCHERMA = M(EFF("danno", F("fissa", tipo="fisico", min=10)), tipo="skill", mp=0, tiro_colpire=False, etichette=["Arma"])
MORSO = M(EFF("danno", F("fissa", tipo="fisico", min=100)), tipo="attacco", mp=0, tiro_colpire=False)
RIFLETTE = EFF("danno", F("pct_danno", tipo="puro", pct=10), lato="nemico", evento="quando_colpito")
SPINE = EFF("status_applica", lato="alleato", status="Spine", valore=10, turni=3)


def critico(v) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": v}


def lama(n) -> dict:
    return {"rider": [{"etichetta": "Arma", "effetto": EFF("danno", F("fissa", tipo="fisico", min=n))}]}


def passiva(*effetti, **altro) -> dict:
    return {"v": 1, "tipo": "passiva", "effetti": list(effetti), **altro}


def chiudi(client, h, iid, atteso=201, **corpo) -> dict:
    """Chiude il ciclo dell'istanza con una specializzazione: `abilita_id` (del catalogo) oppure `nuova` (da creare)."""
    r = client.post(f"{API}/istanze/{iid}/specializzazioni", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def togli_particolarita(client, h, pid) -> dict:
    r = client.delete(f"{API}/particolarita/{pid}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def istanze(client, h, abilita_id, pid=1) -> list[dict]:
    return [a for a in conosciute(client, h, pid=pid) if a["abilita_id"] == abilita_id]


def incantesimo(client, h, nome, mech, grado=10) -> tuple[int, int]:
    aid = nuova(client, h, "incantesimo", nome, sfere=[sfera(cat(client, h), "Vis")], mech=mech)
    return aid, dai(client, h, aid, grado=grado)["id"]


def skill(client, h, nome, mech=None, grado=10, **campi) -> tuple[int, int]:
    aid = nuova(client, h, "skill", nome, **({"mech": mech} if mech else {}), **campi)
    return aid, dai(client, h, aid, grado=grado)["id"]


def scontro(pg_id=1) -> dict:
    """Lo stato di uno scontro con il PG come lo prepara l'app (`pg_combatant`: le sue abilità vengono da
    `uso.per_motore`), un alleato e due lupi che mordono. Risorse piene e numeri tondi, per leggere i conti."""
    with SessionLocal() as db:
        me = pg_combatant(db.get(Character, pg_id))
        me.update(id="p1", hp=2000, hp_max=2000, mp=1000, mp_max=1000, sp=1000, sp_max=1000)
        me["stat"] = {"precisione": 100, "evasione": 0, "critico": 0, "blocco": 0, "difesa": 0, "difesaMag": 0,
                      "moltFis": 1, "moltMag": 1, "iniziativa": 50}
        me.pop("calcolo", None), me.pop("tetti", None), me.pop("resistenze", None)
        for e in me["risorse"].values():                                         # niente rigenerazione a fine turno
            e["regen"] = None
        amico = E.combatant("a1", "Corax", "alleati", 1500, arma=[40, 40], rif="x:1",
                            stat_vals={"precisione": 100, "evasione": 0, "critico": 0, "iniziativa": 40})
        lupi = [E.combatant(f"n{i}", f"Lupo {i}", "nemici", 1000, arma=[30, 30], abilita=[ab("Morso", MORSO)],
                            stat_vals={"precisione": 100, "evasione": 0, "critico": 0, "iniziativa": 30 - i})
                for i in (1, 2)]
        s = E.new_state([me, amico, *lupi], risorse.codici(db), ST.per_scontro(db))
    E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:a1": 10, "ini:n1": 10, "ini:n2": 10})
    assert E.current(s)["id"] == "p1"
    return s


def uso_di(iid: int, nodi=None, pg_id=1) -> dict:
    """Ciò che l'app manda al motore con l'azione: il paradigma verificato, con `attivi` e i valori di chi agisce."""
    with SessionLocal() as db:
        pg = db.get(Character, pg_id)
        return uso_azione(db, pg, USO.paradigma(db, pg, db.get(PgAbilita, iid), nodi))


def lancia(s, iid, bersagli=("n1",), nodi=None, **kw) -> dict:
    return E.act(s, {"attore": "p1", "abilita": f"ist:{iid}", "bersagli": list(bersagli), "forza": True,
                     "uso": uso_di(iid, nodi)}, random.Random(3), reactions=False, **kw)


def morde(s, chi="n1", bersaglio="p1") -> dict:
    return E.act(s, {"attore": chi, "abilita": "Morso", "bersagli": [bersaglio], "forza": True}, random.Random(3),
                 reactions=False)


def c(s, cid="p1") -> dict:
    return s["combattenti"][cid]


def in_azione(iid: int, chiave: str, nodi=None):
    valori = uso_di(iid, nodi).get("valori")
    return None if valori is None else valori["stat"][chiave]


def per_motore(pg_id=1) -> list[dict]:
    with SessionLocal() as db:
        return USO.per_motore(db, db.get(Character, pg_id))


# ================================================================ la specializzazione concede un'abilità

def test_a_specialization_grants_a_catalog_ability_and_closes_the_cycle(client, master):
    spada, iid = skill(client, master, "Spada")
    filo = nuova(client, master, "passiva", "Filo perfetto", modificatori=[critico(5)], vale_usando_id=spada)
    r = chiudi(client, master, iid, abilita_id=filo)
    assert r["abilita_id"] == filo
    nodo = next(a for a in r["abilita"] if a["id"] == iid)
    assert (nodo["grado"], nodo["cicli_chiusi"], nodo["ciclo_chiuso"]) == (10, 1, True)
    [sp] = nodo["specializzazioni"]
    assert sp["id"] == r["id"] and sp["tipo"] == "specializzazione" and sp["abilita_id"] == filo
    assert sp["mech"] == {"v": 1, "effetti": [], "interazioni": [], "rider": [], "etichette": []}   # non ha effetti propri
    assert (sp["abilita"]["nome"], sp["abilita"]["tipo"], sp["abilita"]["vale_usando"]) == \
        ("Filo perfetto", "passiva", {"id": spada, "nome": "Spada"})
    assert [m["testo"] for m in sp["modificatori"]] == [m["testo"] for m in sp["abilita"]["modificatori"]] != []
    # il personaggio ha l'abilità, fra le sue, e la scheda dice da dove viene
    [data] = istanze(client, master, filo)
    assert sp["concessa_istanza_id"] == data["id"] and sp["tiene_istanza"] is True
    assert data["particolarita_id"] == sp["id"] and data["concessione_id"] is None
    assert data["concessa_da"] == {"concessione_id": None, "fonte_id": None, "fonte": "Specializzazione di Spada, ciclo 1",
                                   "fonte_tipo": "specializzazione", "vincolata": True, "particolarita_id": sp["id"],
                                   "nodo_abilita_id": spada, "nodo_istanza_id": iid, "ciclo": 1}
    assert data["vale_usando"] == {"id": spada, "nome": "Spada"}
    # la spiegazione del numero mostra il bonus sotto la sua fonte, con il motivo per cui sulla scheda tace
    [riga] = [x for x in derivata(scheda(client, master), "critico")["modificatori"]["scartati"] if x["origine"] == "abilita"]
    assert riga["nome"] == "Filo perfetto" and "usando «Spada»" in riga["motivo"]
    assert riga["condizione"] == {"abilita_id": spada, "nome": "Spada"}
    # un'istanza chiude un ciclo solo
    assert "ha già chiuso il suo ciclo" in chiudi(client, master, iid, 422, abilita_id=filo)["detail"]
    # non si toglie da sola: è della specializzazione
    r = client.delete(f"{API}/istanze/{data['id']}", headers=master)
    assert r.status_code in (409, 422) and "togliendo la specializzazione" in r.json()["detail"]


def test_what_a_specialization_can_grant(client, master):
    spada, iid = skill(client, master, "Spada")
    _, dardo_i = incantesimo(client, master, "Dardo Arcano", DARDO)
    with SessionLocal() as db:
        passive_prima = db.scalar(select(func.count()).select_from(Abilita).where(Abilita.sottotipo == "passiva"))
    # un'abilità passiva o un'abilità attiva del catalogo: non un incantesimo, non una skill, non una che non c'è
    altro = nuova(client, master, "skill", "Ascia")
    assert "passiva o un'abilità attiva" in chiudi(client, master, iid, 422, abilita_id=altro)["detail"]
    assert "«passiva» oppure «attiva»" in chiudi(client, master, iid, 422, nuova={"nome": "Fendente alto", "tipo": "skill"})["detail"]
    assert "Non è un'abilità del catalogo" in chiudi(client, master, iid, 422, abilita_id=999999)["detail"]
    # una sola fra `abilita_id` e `nuova`, e una delle due
    for corpo in ({}, {"abilita_id": altro, "nuova": {"nome": "Doppia", "tipo": "passiva"}}):
        assert client.post(f"{API}/istanze/{iid}/specializzazioni", json=corpo, headers=master).status_code == 422
    # i campi di prima non esistono più
    assert client.post(f"{API}/istanze/{iid}/specializzazioni", json={"mech": lama(1)}, headers=master).status_code == 422
    # nulla è nato
    assert next(a for a in conosciute(client, master) if a["id"] == iid)["cicli_chiusi"] == 0
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Particolarita)) == 0
        assert db.scalar(select(func.count()).select_from(Abilita).where(Abilita.sottotipo == "passiva")) == passive_prima
    # ciò che l'abilità fa non è mai rifiutato «perché è una specializzazione» (D105 non c'è più): bonus a una
    # statistica, al massimo di una risorsa, a una difesa, un effetto «sempre», gli usi di un'altra abilità
    tutto = [{"bersaglio_tipo": "statistica", "statistica_id": stat_id(client, master, "STR"), "tipo": "somma", "valore": 2},
             {"bersaglio_tipo": "risorsa_max", "risorsa_id": ris_id(client, master, "HP"), "tipo": "somma", "valore": 20},
             {"bersaglio_tipo": "derivata", "derivata": "blocco", "tipo": "somma", "valore": 5},
             {"bersaglio_tipo": "usi_ricarica", "abilita_id": altro, "tipo": "somma", "valore": 1}]
    sempre = EFF("stat_mod", lato="se", evento="passivo", stat="precisione", valore=5)
    r = chiudi(client, master, dardo_i, nuova={"nome": "Corpo temprato", "tipo": "passiva", "mech": passiva(sempre),
                                               "modificatori": tutto})
    assert len(una({"abilita": cat(client, master)["abilita"], "id": r["abilita_id"]})["modificatori"]) == 4
    # il vocabolario dell'editor non ha più un blocco per le specializzazioni
    v = voc(client, master)
    assert "specializzazione" not in v and {"costo", "intensita_status"} <= set(v["in_azione"]["bersagli"])
    assert spada


def test_create_and_grant_in_one_gesture(client, master):
    """«Crea e concedi»: l'abilità nasce nel catalogo e la specializzazione la concede, in una sola richiesta. Se la
    specializzazione non può nascere, l'abilità non resta nel catalogo."""
    spada, iid = skill(client, master, "Spada", grado=9)
    nuova_ab = {"nome": "Polso sciolto", "descrizione": "Il taglio segue il polso.", "tipo": "passiva",
                "mech": passiva(**lama(7)), "modificatori": [critico(5)], "vale_usando_id": spada}
    assert "è al grado 9" in chiudi(client, master, iid, 422, nuova=nuova_ab)["detail"]
    assert [a for a in cat(client, master)["abilita"] if a["nome"] == "Polso sciolto"] == []
    imposta(client, master, iid, grado=10)
    # i controlli sono quelli di ogni abilità: nulla resta a metà
    assert "solo una passiva porta modificatori" in chiudi(
        client, master, iid, 422, nuova={**nuova_ab, "tipo": "attiva", "mech": None, "vale_usando_id": None})["detail"]
    assert "abilità passiva" in chiudi(client, master, iid, 422, nuova={
        "nome": "Colpo netto", "tipo": "attiva", "vale_usando_id": spada})["detail"]
    assert [a for a in cat(client, master)["abilita"] if a["nome"] in ("Polso sciolto", "Colpo netto")] == []
    r = chiudi(client, master, iid, nuova=nuova_ab)
    a = una({"abilita": cat(client, master)["abilita"], "id": r["abilita_id"]})
    assert (a["nome"], a["tipo"], a["descrizione"], a["vale_usando"]) == \
        ("Polso sciolto", "passiva", "Il taglio segue il polso.", {"id": spada, "nome": "Spada"})
    assert [m["derivata"] for m in a["modificatori"]] == ["critico"] and a["mech"]["rider"]
    assert [x["abilita_id"] for x in istanze(client, master, r["abilita_id"])] == [r["abilita_id"]]
    # «Vale usando» è un dato come gli altri: si cambia e si toglie dall'abilità, e la specializzazione non lo sa
    assert una(modifica(client, master, a["id"], vale_usando_id=None))["vale_usando"] is None
    # un nome già nel catalogo: si sceglie quella, non se ne crea un'altra
    _, altra = skill(client, master, "Ascia")
    assert "c'è già" in chiudi(client, master, altra, 422, nuova={"nome": "Polso sciolto", "tipo": "passiva"})["detail"]


def test_a_specialization_granting_plus_20_max_hp_is_accepted_and_the_max_rises(client, master):
    _, iid = skill(client, master, "Corsa")
    hp_max = lambda: next(r for r in scheda(client, master)["risorse"] if r["codice"] == "HP")["max"]  # noqa: E731
    prima = hp_max()
    r = chiudi(client, master, iid, nuova={"nome": "Fiato lungo", "tipo": "passiva", "modificatori": [
        {"bersaglio_tipo": "risorsa_max", "risorsa_id": ris_id(client, master, "HP"), "tipo": "somma", "valore": 20}]})
    assert hp_max() == pytest.approx(prima + 20)
    # con una condizione d'uso lo stesso bonus è accettato, e sulla scheda tace (nessuna azione legge i PF massimi)
    modifica(client, master, r["abilita_id"], vale_usando_id=nuova(client, master, "skill", "Salto"))
    assert hp_max() == pytest.approx(prima)


# ================================================================ due fonti, la stessa abilità

def test_removing_the_specialization_removes_the_granted_instance(client, master):
    spada, iid = skill(client, master, "Spada")
    filo = nuova(client, master, "passiva", "Filo perfetto", modificatori=[critico(5)])
    prima = derivata(scheda(client, master), "critico")["value"]
    r = chiudi(client, master, iid, abilita_id=filo)
    assert derivata(scheda(client, master), "critico")["value"] == prima + 5 and len(istanze(client, master, filo)) == 1
    togli_particolarita(client, master, r["id"])
    assert istanze(client, master, filo) == [] and derivata(scheda(client, master), "critico")["value"] == prima
    assert next(a for a in conosciute(client, master) if a["id"] == iid)["cicli_chiusi"] == 1   # li corregge il Master
    # togliere l'abilità del nodo toglie le sue specializzazioni e ciò che concedevano
    _, altra = skill(client, master, "Ascia")
    chiudi(client, master, altra, abilita_id=filo)
    assert len(istanze(client, master, filo)) == 1
    assert client.delete(f"{API}/istanze/{altra}", headers=master).status_code == 200
    assert istanze(client, master, filo) == []
    assert spada


def test_two_sources_granting_the_same_ability_follow_the_rule_of_concessions(client, master):
    """Di un'abilità passiva il personaggio ha una sola istanza, chiunque gliela conceda (una passiva contata due volte
    darebbe due volte il suo bonus). Nessun rifiuto: la specializzazione nasce e il ciclo si chiude."""
    filo = nuova(client, master, "passiva", "Filo perfetto", modificatori=[critico(5)])
    prima = derivata(scheda(client, master), "critico")["value"]
    _, s1 = skill(client, master, "Spada")
    _, s2 = skill(client, master, "Ascia")
    _, s3 = skill(client, master, "Lancia")
    # 1) la ha già di suo: la specializzazione nasce, l'istanza resta la sua
    mia = dai(client, master, filo)["id"]
    r1 = chiudi(client, master, s1, abilita_id=filo)
    [sp] = next(a for a in r1["abilita"] if a["id"] == s1)["specializzazioni"]
    assert (sp["concessa_istanza_id"], sp["tiene_istanza"]) == (mia, False)
    assert [(x["id"], x["particolarita_id"]) for x in istanze(client, master, filo)] == [(mia, None)]
    assert derivata(scheda(client, master), "critico")["value"] == prima + 5                    # una volta sola
    # tolta la specializzazione, la sua resta
    togli_particolarita(client, master, r1["id"])
    assert [x["id"] for x in istanze(client, master, filo)] == [mia]
    # 2) tolta la sua mentre una specializzazione la concede: l'istanza rinasce da quella
    r2 = chiudi(client, master, s2, abilita_id=filo)
    assert client.delete(f"{API}/istanze/{mia}", headers=master).status_code == 200
    [x] = istanze(client, master, filo)
    assert x["id"] != mia and x["particolarita_id"] == r2["id"]
    # 3) due specializzazioni la concedono: un'istanza sola, tenuta dalla più vecchia; quando quella se ne va passa
    #    all'altra, e sparisce solo quando non la concede più nessuno
    r3 = chiudi(client, master, s3, abilita_id=filo)
    assert [y["particolarita_id"] for y in istanze(client, master, filo)] == [r2["id"]]
    assert derivata(scheda(client, master), "critico")["value"] == prima + 5
    togli_particolarita(client, master, r2["id"])
    assert [y["particolarita_id"] for y in istanze(client, master, filo)] == [r3["id"]]
    assert derivata(scheda(client, master), "critico")["value"] == prima + 5
    # 4) il Master gliela dà come sua: l'istanza che ha diventa sua, e resta quando la specializzazione se ne va
    [y] = istanze(client, master, filo)
    assert dai(client, master, filo)["id"] == y["id"]
    assert [(z["id"], z["particolarita_id"]) for z in istanze(client, master, filo)] == [(y["id"], None)]
    togli_particolarita(client, master, r3["id"])
    assert [z["id"] for z in istanze(client, master, filo)] == [y["id"]]


def test_a_specialization_is_removed_not_corrected(client, master):
    """Ciò che una specializzazione fa è l'abilità che concede, e quella si corregge nel catalogo. La specializzazione
    si toglie; `PATCH` resta per le varianti."""
    spada, iid = skill(client, master, "Spada")
    filo = nuova(client, master, "passiva", "Filo perfetto", modificatori=[critico(5)])
    r = chiudi(client, master, iid, abilita_id=filo)
    for corpo in ({"mech": lama(1)}, {"contesto_dio": None}):
        p = client.patch(f"{API}/particolarita/{r['id']}", json=corpo, headers=master)
        assert p.status_code == 422 and "non si corregge" in p.json()["detail"], p.text
    assert client.patch(f"{API}/particolarita/{r['id']}", json={"abilita_id": filo}, headers=master).status_code == 422
    # correggere l'abilità nel catalogo vale subito per chi la ha
    base = derivata(scheda(client, master), "critico")["value"]
    modifica(client, master, filo, modificatori=[critico(9)])
    assert derivata(scheda(client, master), "critico")["value"] == base + 4
    [sp] = next(a for a in conosciute(client, master) if a["id"] == iid)["specializzazioni"]
    assert sp["abilita"]["testo"] == sp["abilita"]["mech_testo"] and [m["valore"] for m in sp["modificatori"]] == [9]
    assert [m["valore"] for m in istanze(client, master, filo)[0]["modificatori"]] == [9]
    # il database lo garantisce: una specializzazione ha sempre la sua abilità, una variante mai
    from sqlalchemy.exc import IntegrityError
    with SessionLocal() as db:
        db.get(Particolarita, r["id"]).abilita_id = None
        with pytest.raises(IntegrityError):
            db.commit()
    assert spada


# ================================================================ il costo dell'azione

def test_dardo_arcano_costs_10_mp_less_and_a_cost_of_5_does_not_go_below_zero(client, master):
    """Chiudendo un ciclo di Dardo Arcano con la passiva «Dardo Arcano costa 10 MP in meno» (condizione: usando Dardo
    Arcano): il lancio costa 10 in meno; un altro incantesimo costa il suo; un costo di 5 non scende sotto 0."""
    mp = ris_id(client, master, "MP")
    dardo, d = incantesimo(client, master, "Dardo Arcano", DARDO)
    _globo, g = incantesimo(client, master, "Globo", DARDO)
    scintilla, sc = incantesimo(client, master, "Scintilla", SCINTILLA)
    meno = lambda usando: {"tipo": "passiva", "vale_usando_id": usando, "modificatori": [  # noqa: E731
        {"bersaglio_tipo": "costo", "risorsa_id": mp, "tipo": "somma", "valore": -10}]}
    chiudi(client, master, d, nuova={"nome": "Dardo Arcano costa meno", **meno(dardo)})
    chiudi(client, master, sc, nuova={"nome": "Scintilla costa meno", **meno(scintilla)})
    # al motore arriva una passiva fatta solo di quella riga, con la sua condizione d'uso
    [p] = [x for x in per_motore() if x["nome"] == "Dardo Arcano costa meno"]
    assert p["mech"]["tipo"] == "passiva" and p["vale_usando"] == {"abilita_id": dardo, "nome": "Dardo Arcano"}
    assert [(m["bersaglio_tipo"], m["risorsa_id"], m["valore"]) for m in p["modificatori"]] == [("costo", mp, -10)]
    assert not [x for x in per_motore() if str(x["id"]).startswith("spec:")]
    s = scontro()
    lancia(s, d)
    assert c(s)["mp"] == 1000 - 20
    lancia(s, g)
    assert c(s)["mp"] == 980 - 30                                                # un altro incantesimo costa il suo
    lancia(s, sc)
    assert c(s)["mp"] == 950                                                     # 5 − 10 non è un guadagno: 0
    # la plancia mostra il costo che vale per lui, e quello scritto
    costi = {a["nome"]: a["costi"] for a in E.public(s)["combattenti"]["p1"]["abilita"] if a["tipo"] != "passiva"}
    assert [(k["valore"], k.get("valore_base")) for k in costi["Dardo Arcano"]] == [(20, 30)]
    assert [(k["valore"], k.get("valore_base")) for k in costi["Globo"]] == [(30, None)]
    assert [(k["valore"], k.get("valore_base")) for k in costi["Scintilla"]] == [(0, 5)]
    # «può usarla?» guarda il costo cambiato
    c(s)["mp"] = 25
    lancia(s, d)
    assert c(s)["mp"] == 5
    with pytest.raises(E.EngineError, match="insufficienti"):
        lancia(s, g)
    # e da «Usa abilità», fuori dagli scontri: anche lì costa 10 in meno
    prima = scheda(client, master)["resources"]["mp"]
    assert usa(client, master, d)["character"]["resources"]["mp"] == prima - 20


def test_a_cost_row_without_a_resource_and_a_maintenance_cost(client, master):
    """Una riga sul costo senza risorsa vale per ogni costo dell'azione; mantenere è ancora quell'azione."""
    aura = M(EFF("stat_mod", lato="se", stat="difesaMag", valore=10), durata={"tipo": "mantenuto"}, tiro_colpire=False,
             costi=[{"risorsa": "MP", "valore": 40, "per": "lancio"}, {"risorsa": "MP", "valore": 40, "per": "turno"}])
    aid, a = incantesimo(client, master, "Aura", aura)
    chiudi(client, master, a, nuova={"nome": "Aura leggera", "tipo": "passiva", "vale_usando_id": aid, "modificatori": [
        {"bersaglio_tipo": "costo", "tipo": "aumenta", "valore": -50}]})
    s = scontro()
    lancia(s, a, ["p1"])
    assert c(s)["mp"] == 1000 - 20
    for _ in range(4):                                                           # il giro torna al personaggio
        E.next_turn(s, random.Random(2))
    assert E.current(s)["id"] == "p1" and c(s)["mp"] == 980 - 20 and c(s)["mantenuti"]


# ================================================================ l'intensità di uno status applicato

def test_dardo_velenoso_poisons_20_percent_harder_and_only_through_that_ability(client, master):
    """«Dardo Velenoso»: passiva con `intensita_status` Veleno +20%, condizione «usando Dardo Velenoso». Su un nemico
    il veleno fa il 20% in più a ogni turno, anche nei turni altrui; lo stesso veleno applicato da un'altra abilità
    no. Il numero è scritto nello status: non dipende più da chi lo ha lanciato."""
    veleno = sid("veleno")
    aid, v = incantesimo(client, master, "Dardo Velenoso", VELENOSO)
    _, n = incantesimo(client, master, "Nube tossica", VELENOSO)
    r = chiudi(client, master, v, nuova={"nome": "Veleno concentrato", "tipo": "passiva", "vale_usando_id": aid,
                                         "modificatori": [{"bersaglio_tipo": "intensita_status", "status_id": veleno,
                                                           "tipo": "aumenta", "valore": 20}]})
    s = scontro()
    lancia(s, v, ["n1"])
    lancia(s, n, ["n2"])
    forte, normale = [next(x for x in c(s, k)["status"] if x["status_id"] == veleno) for k in ("n1", "n2")]
    assert (forte["valore"], normale["valore"]) == (60, 50)
    # il personaggio perde l'abilità: lo status già addosso resta com'è (il numero si fissa quando nasce)
    togli_particolarita(client, master, r["id"])
    c(s)["abilita"] = [x for x in c(s)["abilita"] if x.get("base")] + per_motore()
    for _ in range(3):                                                           # i turni degli altri
        E.next_turn(s, random.Random(2))
    persi = [1000 - c(s, k)["hp"] for k in ("n1", "n2")]
    assert persi[1] > 0 and persi[0] == pytest.approx(persi[1] * 1.2)
    # senza più la passiva, lo stesso incantesimo avvelena come gli altri
    c(s, "n2")["status"] = []
    lancia(s, v, ["n2"])
    assert next(x for x in c(s, "n2")["status"] if x["status_id"] == veleno)["valore"] == 50


# ================================================================ gli effetti «al lancio» aggiunti all'azione

def test_scudo_riflettente_cast_on_an_ally_makes_the_ally_reflect(client, master):
    """«Scudo riflettente»: passiva con effetto «al lancio: applica Spine 10%» e condizione «usando Scudo». Lanciato
    su un alleato: l'alleato colpito riflette il 10%."""
    scudo, sc = skill(client, master, "Scudo", SCUDO)
    _, sp = skill(client, master, "Scherma", SCHERMA)
    chiudi(client, master, sc, nuova={"nome": "Scudo riflettente", "tipo": "passiva", "mech": passiva(SPINE),
                                      "vale_usando_id": scudo})
    s = scontro()
    lancia(s, sp, ["n2"])                                                        # con un'altra abilità: niente Spine
    assert not [x for x in c(s, "a1")["status"] if x["nome"] == "Spine"]
    morde(s, bersaglio="a1")
    assert c(s, "n1")["hp"] == 1000
    lancia(s, sc, ["a1"])
    [st] = [x for x in c(s, "a1")["status"] if x["nome"] == "Spine"]
    assert st["valore"] == 10 and "specializzazioni" not in st
    morde(s, bersaglio="a1")                                                     # nel turno di un avversario
    assert c(s, "n1")["hp"] == 990 and c(s, "a1")["hp"] == 1300
    json.dumps(s)


# ================================================================ il contrattacco e l'attacco base

@pytest.mark.parametrize("con_condizione", [False, True], ids=["senza condizione d'uso", "usando Scherma"])
def test_a_counterattack_granted_by_a_specialization_of_scherma(client, master, con_condizione):
    """Passiva «quando vieni colpito» concessa da una specializzazione di Scherma. Senza condizione d'uso: il
    personaggio viene colpito senza aver agito → scatta. Con «usando Scherma»: colpito nel turno altrui → non scatta."""
    scherma, iid = skill(client, master, "Scherma", SCHERMA)
    chiudi(client, master, iid, nuova={"nome": "Risposta", "tipo": "passiva", "mech": passiva(RIFLETTE),
                                       "vale_usando_id": scherma if con_condizione else None})
    s = scontro()
    morde(s)
    assert c(s)["hp"] == 1900 and c(s, "n1")["hp"] == (1000 if con_condizione else 990)
    lancia(s, iid, ["n2"])                                                       # anche dopo aver agito con Scherma
    morde(s)
    assert c(s, "n1")["hp"] == (1000 if con_condizione else 980)
    assert bool([r for r in s["registro"] if r["k"] == "trigger"]) is not con_condizione


def test_the_basic_attack_gets_only_the_passives_without_a_usage_condition(client, master):
    scherma, iid = skill(client, master, "Scherma", SCHERMA)
    _, altra = skill(client, master, "Ascia")
    chiudi(client, master, iid, nuova={"nome": "Polso sciolto", "tipo": "passiva", "mech": passiva(**lama(7)),
                                       "vale_usando_id": scherma})
    chiudi(client, master, altra, nuova={"nome": "Mano ferma", "tipo": "passiva", "mech": passiva(**lama(3))})
    s = scontro()
    arma = c(s)["arma"][1]
    base = lambda bersaglio: E.act(s, {"attore": "p1", "abilita": "Attacco", "bersagli": [bersaglio], "forza": True},  # noqa: E731
                                   mode="max", reactions=False)
    base("n1")
    solo_arma = 1000 - c(s, "n1")["hp"] - 3
    assert solo_arma > 0 and arma > 0
    lancia(s, iid, ["n2"], mode="max")
    assert 1000 - c(s, "n2")["hp"] == 10 + 7 + 3                                 # con Scherma valgono tutte e due
    c(s)["abilita"] = [x for x in c(s)["abilita"] if x["nome"] != "Mano ferma"]
    c(s, "n1")["hp"] = 1000
    base("n1")
    assert 1000 - c(s, "n1")["hp"] == solo_arma                                  # «usando Scherma» tace con l'attacco base


# ================================================================ un'attiva concessa

def test_a_specialization_granting_an_active_ability_that_is_used_with_its_cooldown(client, master):
    _, iid = skill(client, master, "Spada")
    colpo = {"v": 1, "tipo": "attacco", "tiro_colpire": False, "cooldown": {"valore": 2, "unita": "turni"},
             "effetti": [EFF("danno", F("fissa", tipo="fisico", min=40))]}
    r = chiudi(client, master, iid, nuova={"nome": "Colpo del maestro", "tipo": "attiva", "mech": colpo})
    [data] = istanze(client, master, r["abilita_id"])
    assert data["tipo"] == "attiva" and data["concessa_da"]["fonte_tipo"] == "specializzazione"
    s = scontro()
    [a] = [x for x in E.public(s)["combattenti"]["p1"]["abilita"] if x["nome"] == "Colpo del maestro"]
    assert a["tipo"] != "passiva" and a["cd"]["valore"] == 2
    lancia(s, data["id"], ["n1"], mode="max")
    assert c(s, "n1")["hp"] == 960
    with pytest.raises(E.EngineError, match="in ricarica"):
        lancia(s, data["id"], ["n1"])
    # tolta la specializzazione non la ha più
    togli_particolarita(client, master, r["id"])
    assert not [x for x in per_motore() if x["nome"] == "Colpo del maestro"]


# ================================================================ D100, D84, D98 con la condizione d'uso

def test_d100_two_paths_of_one_node_each_grant_their_passive(client, master):
    """Spada X (passiva A) e Spada X (passiva B), A e B con «usando Spada» → un nodo Spada XX; usando Iaido valgono A
    e B; se A dice «usando Iaido», usando Scherma A tace."""
    spada, s1 = skill(client, master, "Spada")
    iaido, i = skill(client, master, "Spada: Iaido", deriva_da_id=spada)
    _, sc = skill(client, master, "Spada: Scherma", deriva_da_id=spada)
    base = derivata(scheda(client, master), "critico")["value"]
    a = chiudi(client, master, s1, nuova={"nome": "Passiva A", "tipo": "passiva", "modificatori": [critico(3)], "vale_usando_id": spada})
    s2 = riapprendi(client, master, s1)["id"]
    imposta(client, master, s2, grado=10)
    chiudi(client, master, s2, nuova={"nome": "Passiva B", "tipo": "passiva", "modificatori": [critico(5)], "vale_usando_id": spada})
    [nodo] = istanze(client, master, spada)
    assert (nodo["id"], nodo["grado_nodo"], [p["id"] for p in nodo["percorsi"]]) == (s1, 20, [s1, s2])
    assert [(x["percorso_id"], x["abilita"]["nome"]) for x in nodo["specializzazioni"]] == [(s1, "Passiva A"), (s2, "Passiva B")]
    assert derivata(scheda(client, master), "critico")["value"] == base          # sulla scheda tacciono
    assert in_azione(i, "critico") == in_azione(sc, "critico") == in_azione(s1, "critico") == base + 8
    modifica(client, master, a["abilita_id"], vale_usando_id=iaido)              # A: «usando Iaido»
    assert in_azione(i, "critico") == base + 8 and in_azione(sc, "critico") == base + 5 == in_azione(s1, "critico")


def test_d84_a_passive_using_vis_holds_casting_with_a_branch_of_vis(client, master):
    """«Vis» a X con una passiva «usando Vis», «Vis: Fisica quantica» al grado II → lanciando con il ramo la passiva
    vale e il grado usato è II."""
    vis = conoscenza(client, master, "Vis")
    v = dai(client, master, vis, grado=10)["id"]
    _, ramo = skill(client, master, "Vis: Fisica quantica", grado=2, deriva_da_id=vis)
    _, d = incantesimo(client, master, "Dardo Arcano", DARDO, grado=1)
    base = derivata(scheda(client, master), "critico")["value"]
    chiudi(client, master, v, nuova={"nome": "Mente arcana", "tipo": "passiva", "modificatori": [critico(4)],
                                     "vale_usando_id": vis})
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        par = USO.paradigma(db, pg, db.get(PgAbilita, d), [ramo])
    assert par["alberi"][0]["grado"] == 2 and vis in par["attivi"] and "esclusi" not in par
    assert set(USO.per_azione(par)) == {"grado", "efficacia", "note", "sfere", "attivi"}
    assert in_azione(d, "critico", [ramo]) == base + 4 == in_azione(d, "critico")   # con il ramo e con la radice
    _, altro = skill(client, master, "Spada")
    assert in_azione(altro, "critico") is None                                   # con un'altra abilità tace


def test_d98_uses_per_recharge_come_from_the_granted_passive(client, master):
    """Due istanze di Dardo Arcano a X senza modificatori → 1 uso; una specializzazione che concede «usi per ricarica
    di Dardo Arcano = 2» → 2 usi."""
    dardo, d1 = incantesimo(client, master, "Dardo Arcano", {**DARDO, "cooldown": {"valore": 2, "unita": "turni"}})
    chiudi(client, master, d1, nuova={"nome": "Mano sicura", "tipo": "passiva", "mech": passiva(**lama(1))})
    d2 = riapprendi(client, master, d1)["id"]
    imposta(client, master, d2, grado=10)
    usi = lambda: {E.usi_per_ricarica(None, {}, a) for a in per_motore() if a["abilita_id"] == dardo}  # noqa: E731
    assert usi() == {1}
    chiudi(client, master, d2, nuova={"nome": "Doppio dardo", "tipo": "passiva", "vale_usando_id": dardo, "modificatori": [
        {"bersaglio_tipo": "usi_ricarica", "abilita_id": dardo, "tipo": "imposta", "valore": 2}]})
    assert usi() == {2}                                                          # si legge usando Dardo Arcano
    s = scontro()
    lancia(s, d1, mode="max")
    lancia(s, d1, mode="max")
    with pytest.raises(E.EngineError, match="in ricarica"):
        lancia(s, d1)


# ================================================================ la richiesta di specializzazione

def test_the_specialization_request_carries_the_ability(client, master, p1):
    kid = kelvin_id(client, master)
    spada = nuova(client, master, "skill", "Spada")
    r = dai(client, master, spada, pid=kid, grado=10)
    iid, tid = r["id"], r["richiesta_id"]
    t = client.get(f"/api/tickets/{tid}", headers=p1).json()
    assert t["contenuto"] == {"istanza_id": iid, "abilita_id": None, "nuova": None, "contesto_dio": None}
    assert ["Concede", "da definire: scegli l'abilità, o creala, e accetta «con modifiche»"] in contesto(client, master, tid)["righe"]
    assert "con modifiche" in decidi(client, master, tid, "accettata", 422)["detail"]
    # un contenuto scritto prima di D112 (`mech`, `modificatori`) si legge: quei due campi si ignorano
    assert "con modifiche" in decidi(client, master, tid, "accettata_modificata", 422, contenuto={
        "istanza_id": iid, "mech": lama(1), "modificatori": [critico(1)]})["detail"]
    assert "passiva o un'abilità attiva" in decidi(client, master, tid, "accettata_modificata", 422,
                                                  contenuto={"istanza_id": iid, "abilita_id": spada})["detail"]
    nuova_ab = {"nome": "Polso sciolto", "tipo": "passiva", "mech": passiva(**lama(7)), "modificatori": [critico(5)],
                "vale_usando_id": spada}
    # il Master la propone a mano, con l'abilità da creare: il contesto la mostra con il suo testo
    with SessionLocal() as db:
        db.get(Ticket, tid).contenuto = {"istanza_id": iid, "nuova": nuova_ab}
        db.commit()
    k = contesto(client, master, tid)
    assert k["nuova"]["nome"] == "Polso sciolto" and k["nuova"]["vale_usando"] == {"id": spada, "nome": "Spada"}
    assert k["nuova"]["modificatori_testi"] and k["avviso"] in (None, "")
    assert k["abilita_proposta"] == {"id": None, "nome": "Polso sciolto", "tipo": "passiva", "testo": k["nuova"]["mech_testo"]}
    assert k["nodo_abilita_id"] == spada
    assert ["Vale", "usando «Spada» o un suo discendente"] in k["righe"]
    assert any(x[0] == "Concede" and "da creare nel catalogo" in x[1] for x in k["righe"])
    assert [a for a in cat(client, master)["abilita"] if a["nome"] == "Polso sciolto"] == []     # non esiste ancora
    fatta = decidi(client, master, tid, "accettata")
    esito = fatta["esito"]["risultato"]
    assert esito["definizione_creata"] is True and esito["ciclo"] == 1
    [data] = istanze(client, master, esito["abilita_id"], pid=kid)
    assert data["nome"] == "Polso sciolto" and data["particolarita_id"] == esito["particolarita_id"]
    k = contesto(client, master, tid)                                            # decisa: mostra l'abilità del catalogo
    assert k["abilita"]["nome"] == "Polso sciolto" and k["nuova"] is None
    assert k["abilita_proposta"]["id"] == esito["abilita_id"] and set(k["abilita_proposta"]) == {"id", "nome", "tipo", "testo"}
    # il giocatore non la propone
    _, altra = skill(client, master, "Ascia")
    with SessionLocal() as db:
        db.get(PgAbilita, altra).pg_id = kid
        db.commit()
    assert "definisce il Master" in chiedi(client, p1, "specializzazione", 422, istanza_id=altra,
                                           abilita_id=esito["abilita_id"])["detail"]


# ================================================================ la revisione 0034

FILE_REVISIONE = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0034_d112_specializzazione_fonte.py"
TABELLA_LEGAMI = "status_istanza_specializzazione"


def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0034").module


def torna_indietro(eng=engine) -> None:
    eng.dispose()
    with eng.connect() as conn:
        command.downgrade(_config(conn), revisione().down_revision)
    eng.dispose()


def test_revision_0034_converts_an_old_specialization_and_the_fight_is_the_same(client, master, caplog):
    """Una specializzazione di prima (meccanica e modificatori propri) diventa un'abilità passiva concessa, con la
    condizione «usando l'abilità di cui era la specializzazione»: in scontro si comporta come prima."""
    rev = revisione()
    kid = 2
    with SessionLocal() as db:
        altro_nome = db.get(Character, kid).name
    spada, iid = skill(client, master, "Spada", SCHERMA)
    iid_k = dai(client, master, spada, pid=kid, grado=10)["id"]
    base = derivata(scheda(client, master), "critico")["value"]
    forza = stat_id(client, master, "STR")
    with SessionLocal() as db:
        il_master = db.scalar(select(User.id).where(User.role == "master"))
        ultimo_mod = db.scalar(select(func.max(Modificatore.id))) or 0
    torna_indietro()
    assert TABELLA_LEGAMI in inspect(engine).get_table_names()
    assert "particolarita_id" in {x["name"] for x in inspect(engine).get_columns("modificatore")}
    # com'era prima di D112: la specializzazione porta effetti e modificatori suoi
    with engine.begin() as conn:
        md = MetaData()
        part, mod, pa = (Table(n, md, autoload_with=conn) for n in ("particolarita", "modificatore", "pg_abilita"))
        vecchia = {"v": 1, "effetti": [], "interazioni": [], "etichette": [], **lama(7)}
        pid = conn.execute(part.insert().values(istanza_id=iid, tipo="specializzazione", mech=vecchia, mech_versione=1,
                                                concessa_da=il_master, grado_nascita=10, ciclo=1)).inserted_primary_key[0]
        pid_k = conn.execute(part.insert().values(istanza_id=iid_k, tipo="specializzazione", mech=vecchia, mech_versione=1,
                                                  concessa_da=il_master, grado_nascita=10, ciclo=1)).inserted_primary_key[0]
        riga = {"particolarita_id": pid, "tipo": "somma", "fonte": "passiva"}
        mid = conn.execute(mod.insert().values(**riga, bersaglio_tipo="derivata", derivata="critico", valore=5)).inserted_primary_key[0]
        conn.execute(mod.insert().values(**riga, bersaglio_tipo="statistica", statistica_id=forza, valore=2))
        conn.execute(pa.update().where(pa.c.id.in_([iid, iid_k])).values(cicli_chiusi=1))
    assert mid == ultimo_mod + 1
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    registro = " ".join(r.getMessage() for r in caplog.records)
    assert "Spada: maestria del ciclo 1" in registro and "DA RIVEDERE" in registro and "2 convertite" in registro
    # 1-4) l'abilità passiva nata dalla specializzazione, con la sua meccanica, le sue righe e la condizione d'uso
    [mia] = [a for a in conosciute(client, master) if a["particolarita_id"] == pid]
    assert mia["nome"] == "Spada: maestria del ciclo 1" and mia["tipo"] == "passiva"
    assert mia["vale_usando"] == {"id": spada, "nome": "Spada"} and mia["mech"]["rider"]
    [sua] = [a for a in conosciute(client, master, pid=kid) if a["particolarita_id"] == pid_k]
    assert sua["nome"] == f"Spada: maestria del ciclo 1 ({altro_nome})"                 # il nome c'era già
    nodo = next(a for a in conosciute(client, master) if a["id"] == iid)
    [sp] = nodo["specializzazioni"]
    assert sp["abilita_id"] == mia["abilita_id"] and sp["tiene_istanza"] and not any(sp["mech"][k] for k in ("effetti", "rider"))
    with SessionLocal() as db:   # le righe sono le stesse, con il loro id: ora sono dell'abilità
        righe = db.scalars(select(Modificatore).where(Modificatore.voce_id == mia["abilita_id"]).order_by(Modificatore.id)).all()
        assert [m.id for m in righe] == [mid, mid + 1] and [m.bersaglio_tipo for m in righe] == ["derivata", "statistica"]
        assert db.scalars(select(Modificatore).where(Modificatore.voce_id == sua["abilita_id"])).all() == []
    assert "particolarita_id" not in {x["name"] for x in inspect(engine).get_columns("modificatore")}
    assert TABELLA_LEGAMI not in inspect(engine).get_table_names()
    # si comporta come prima: sulla scheda il bonus tace, usando Spada vale; il rider scatta con Spada e non con
    # l'attacco base
    assert derivata(scheda(client, master), "critico")["value"] == base and in_azione(iid, "critico") == base + 5
    s = scontro()
    lancia(s, iid, ["n1"], mode="max")
    assert 1000 - c(s, "n1")["hp"] == 10 + 7
    E.act(s, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n2"], "forza": True}, mode="max", reactions=False)
    senza = 1000 - c(s, "n2")["hp"]
    c(s)["abilita"] = [x for x in c(s)["abilita"] if x.get("base")]
    c(s, "n2")["hp"] = 1000
    E.act(s, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n2"], "forza": True}, mode="max", reactions=False)
    assert 1000 - c(s, "n2")["hp"] == senza
    # tornando indietro: colonna, vincoli e tabella tornano, vuoti; le specializzazioni restano convertite
    torna_indietro()
    assert TABELLA_LEGAMI in inspect(engine).get_table_names()
    with engine.begin() as conn:
        md = MetaData()
        part, mod, pa = (Table(n, md, autoload_with=conn) for n in ("particolarita", "modificatore", "pg_abilita"))
        assert conn.scalar(select(func.count()).select_from(mod).where(mod.c.particolarita_id.is_not(None))) == 0
        assert conn.scalar(select(mod.c.voce_id).where(mod.c.id == mid)) == mia["abilita_id"]
        assert conn.scalar(select(part.c.abilita_id).where(part.c.id == pid)) == mia["abilita_id"]
        assert conn.scalar(select(func.count()).select_from(pa).where(pa.c.particolarita_id == pid)) == 1
    engine.dispose()
    # e di nuovo avanti: nulla da convertire, nessun doppione
    assert prepara(config.DATABASE_URL, copia=False)["a"] == ultima_revisione() and verifica(engine) == []
    assert len([a for a in cat(client, master)["abilita"] if a["nome"].startswith("Spada: maestria")]) == 2
    assert prepara(config.DATABASE_URL, copia=False)["a"] == ultima_revisione()   # rieseguita


def test_revision_0034_on_an_empty_db_and_run_twice(tmp_path):
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url, poolclass=pool.NullPool)
    rev = revisione()
    assert verifica(eng) == []
    with eng.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    with eng.begin() as conn:                                                    # il downgrade, rieseguito a mano
        with Operations.context(MigrationContext.configure(conn)):
            rev.downgrade()
    assert TABELLA_LEGAMI in inspect(eng).get_table_names()
    assert "ck_particolarita_abilita" not in {x["name"] for x in inspect(eng).get_check_constraints("particolarita")}
    with eng.connect() as conn:
        command.upgrade(_config(conn), "head")
    assert verifica(eng) == []
    with eng.begin() as conn:                                                    # le sue istruzioni, rieseguite
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
    assert verifica(eng) == [] and TABELLA_LEGAMI not in inspect(eng).get_table_names()
    eng.dispose()


def test_revision_0034_has_no_app_imports_and_no_textual_sql():
    testo = FILE_REVISIONE.read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo


def test_the_words_of_d112_only(client):
    """Ciò che questo pacchetto scrive usa solo «abilità passiva», «abilità attiva», «specializzazione»."""
    radice = Path(__file__).resolve().parent.parent
    vietate = ("passiva generale", "passive generali", "passiva di nodo", "passive di nodo", "passiva di fine ciclo")
    suoi = [FILE_REVISIONE, radice.parent / "docs" / "migrazione" / "archivio" / "D112_B.md",
            *(radice / "app" / f for f in ("pg_abilita.py", "uso.py", "engine.py", "richieste_abilita.py", "modificatori.py",
                                           "calcolo.py", "status_istanze.py", "concessioni.py", "models.py")),
            *(radice / "app" / "routers" / f for f in ("pg_abilita.py", "richieste_abilita.py", "scontri.py", "combat.py"))]
    for f in suoi:
        testo = f.read_text(encoding="utf-8").lower()
        assert not any(v in testo for v in vietate), f.name
