"""Passo 10 della migrazione a entità: talenti
(docs/migrazione/SCHEMA.md §3.7, §4.5b; DECISIONI.md D6, D18, D59; docs/migrazione/PASSO10.md).

- il catalogo dei talenti (`/api/talenti`) nasce vuoto: una voce con descrizione e rarità, per id;
- `pg_talento`: il talento posseduto, con la rarità a cui lo si possiede; il portatore è un PG o un PNG, e lo dice
  anche il database;
- un talento di suo è una descrizione; ciò che fa sono le sue concessioni, le stesse dei titoli (un bonus è una
  passiva concessa: D82); si riceve alla rarità della definizione, mai sotto (D76);
- nessun talento si riconosce dal nome: tiri, scontri e diario indicano un talento con il suo id;
- i talenti scritti sulle schede (D18, D59) restano da leggere e non si convertono;
- la revisione 0019 avanti e indietro, su un database vuoto, rieseguita."""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import catalogo, concessioni, config, models, rules, talenti
from app import modificatori as MOD
from app.db import SessionLocal, engine
from app.models import (Character, Concessione, Modificatore, Npc, PgAbilita, PgTalento, RollTalento, Talento, Voce)
from app.routers import scontri
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_journal import new as pagina
from test_passo7b import nuova, scheda
from test_passo8 import derivata, div, pg_id, riga, stat_id
from test_passo9 import bonus_di, nuovo_status, somma_stat
from test_scontri import TPL

T = "/api/talenti"


# ---------------------------------------------------------------- aiuti

def cat(client, h) -> dict:
    r = client.get(T, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def talento(client, h, nome, atteso=201, **campi) -> dict:
    r = client.post(T, json={"nome": nome, **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def definizione(risposta: dict, tid: int | None = None) -> dict:
    return next(t for t in risposta["talenti"] if t["id"] == (tid if tid is not None else risposta["id"]))


def dai(client, h, pid, tid, atteso=201, **corpo) -> dict:
    r = client.post(f"{T}/pg/{pid}", json={"talento_id": tid, **corpo}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def togli(client, h, pid, tid, atteso=200) -> dict:
    r = client.delete(f"{T}/pg/{pid}/{tid}", headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def tira(client, h, pid, mods, atteso=201) -> dict:
    r = client.post(f"/api/table/characters/{pid}/rolls", headers=h, json={"call": "sopra", "mods": mods})
    assert r.status_code == atteso, r.text
    return r.json()


# ---------------------------------------------------------------- il catalogo

def test_the_talent_catalog_starts_empty_and_nothing_is_converted(client, master):
    """D18, D59: i talenti scritti sulle schede non diventano voci, e nessun PG possiede un talento del catalogo."""
    assert cat(client, master)["talenti"] == []
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Voce).where(Voce.tipo == "talento")) == 0
        assert db.scalar(select(func.count()).select_from(PgTalento)) == 0
        scritti = {c.name: len(c.talents or []) for c in db.scalars(select(Character)).unique() if c.talents}
    assert scritti["Kelvin"] == 8 and "Dante" in scritti  # restano dove sono, da leggere
    assert scheda(client, master, 1)["talenti"] == []


def test_talent_catalog_crud_by_id(client, master, p1):
    assert client.get(T, headers=p1).status_code == 403
    assert client.post(T, json={"nome": "X"}, headers=p1).status_code == 403
    c = cat(client, master)
    assert c["rarita"] == rules.rarita_vocabolario() and set(c["concedibili"]) == {"abilita", "status"}
    r = talento(client, master, "Segugio", rarita="non_comune", descrizione="Segue le tracce di creature fino a 24 ore.",
                alias=["Fiuto"])
    t = definizione(r)
    assert (t["nome"], t["rarita"], t["rarita_nome"], t["alias"], t["stato"]) == ("Segugio", "non_comune", "Non comune", ["Fiuto"], "definita")
    assert (t["descrizione"], t["concessioni"], t["possessori"]) == ("Segue le tracce di creature fino a 24 ore.", [], [])
    assert "modificatori" not in t  # D82: un talento non ha modificatori suoi
    # bastano id e nome (D6): rarità e descrizione possono arrivare dopo
    vuoto = definizione(talento(client, master, "Da decidere"))
    assert (vuoto["rarita"], vuoto["rarita_nome"], vuoto["descrizione"]) == (None, "", "")
    # il nome è unico fra i talenti, anche attraverso un altro nome; una rarità è una chiave
    assert talento(client, master, "segugio", 422)["detail"]
    assert talento(client, master, "Fiuto", 422)["detail"]
    assert "rarità" in talento(client, master, "Altro", 422, rarita="Non Comune")["detail"]
    assert client.post(T, json={"nome": "Altro", "unico": True}, headers=master).status_code == 422  # campo dei titoli
    # un talento può chiamarsi come un titolo: sono entità diverse, ognuna con il suo id
    omonimo = talento(client, master, "Re dei Giochi")["id"]
    with SessionLocal() as db:
        assert {v.tipo for v in db.scalars(select(Voce).where(Voce.nome == "Re dei Giochi"))} >= {"talento", "titolo"}
        assert db.get(Voce, omonimo).tipo == "talento"
    # la modifica cambia solo i campi indicati
    r = client.patch(f"{T}/{t['id']}", json={"nome": "Segugio esperto", "rarita": None}, headers=master)
    assert r.status_code == 200, r.text
    t2 = definizione(r.json(), t["id"])
    assert (t2["nome"], t2["rarita"], t2["descrizione"], t2["alias"]) == ("Segugio esperto", None, t["descrizione"], ["Fiuto"])
    assert client.patch(f"{T}/{t['id']}", json={"nome": None}, headers=master).status_code == 422
    assert client.patch(f"{T}/999999", json={"descrizione": "x"}, headers=master).status_code == 404
    # archiviato: non si dà più, e si riporta nel catalogo. Nulla si cancella
    assert definizione(client.post(f"{T}/{t['id']}/archivia", headers=master).json(), t["id"])["archiviata"]
    assert "archiviato" in dai(client, master, 1, t["id"], 422)["detail"]
    assert not definizione(client.post(f"{T}/{t['id']}/ripristina", headers=master).json(), t["id"])["archiviata"]
    assert client.post(f"{T}/999999/archivia", headers=master).status_code == 404


def test_the_database_keeps_only_keys_as_talent_rarity(client):
    with SessionLocal() as db:
        v = catalogo.crea(db, "talento", "Talento strano", stato="definita")
        db.add(Talento(voce_id=v.id, rarita="Leggendaria"))  # il nome mostrato non è una chiave
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
    assert models._RARITA == rules.RARITA_CHIAVI


# ---------------------------------------------------------------- il talento posseduto

def test_give_change_rarity_and_remove(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    tid = talento(client, master, "Scudo", rarita="comune", descrizione="Sblocca l'incantesimo Scudo.")["id"]
    assert client.post(f"{T}/pg/{kid}", json={"talento_id": tid}, headers=p1).status_code == 403
    prima = scheda(client, master, kid)
    out = dai(client, master, kid, tid)
    [mio] = out["character"]["talenti"]
    # la rarità a cui lo possiede parte da quella della definizione (D18)
    assert (mio["talento_id"], mio["nome"], mio["rarita"], mio["rarita_nome"], mio["descrizione"], mio["archiviato"]) == \
        (tid, "Scudo", "comune", "Comune", "Sblocca l'incantesimo Scudo.", False)
    assert mio["acquisito_at"] and out["note"] == []
    # un talento senza righe è una descrizione: nessun numero cambia
    assert out["character"]["totals"] == prima["totals"] and out["character"]["derived"] == prima["derived"]
    assert "ha già il talento" in dai(client, master, kid, tid, 422)["detail"]
    assert dai(client, master, 999999, tid, 404)["detail"] and dai(client, master, kid, 999999, 404)["detail"]
    # il giocatore lo vede sulla sua scheda
    assert [t["nome"] for t in scheda(client, p1, kid)["talenti"]] == ["Scudo"]
    # la rarità posseduta è del personaggio: alzarla non tocca la definizione
    r = client.patch(f"{T}/pg/{kid}/{tid}", json={"rarita": "epico"}, headers=master)
    assert r.status_code == 200 and r.json()["character"]["talenti"][0]["rarita"] == "epico"
    assert definizione(cat(client, master), tid)["rarita"] == "comune"
    assert definizione(cat(client, master), tid)["possessori"] == \
        [{"tipo": "pg", "id": kid, "nome": "Kelvin", "rarita": "epico", "rarita_nome": "Epico"}]
    assert client.patch(f"{T}/pg/{kid}/{tid}", json={"rarita": "Raro"}, headers=master).status_code == 422
    assert client.patch(f"{T}/pg/{kid}/{tid}", json={"rarita": "raro"}, headers=p1).status_code == 403
    # D76: la rarità della definizione è la minima. Il Master la cambia dopo, mai sotto e mai vuota
    client.patch(f"{T}/{tid}", json={"rarita": "raro"}, headers=master)
    assert scheda(client, master, kid)["talenti"][0]["rarita"] == "epico"  # chi è più in alto resta dov'è
    assert client.patch(f"{T}/pg/{kid}/{tid}", json={"rarita": "raro"}, headers=master).status_code == 200
    r = client.patch(f"{T}/pg/{kid}/{tid}", json={"rarita": "comune"}, headers=master)
    assert r.status_code == 422 and "Raro" in r.json()["detail"]
    assert client.patch(f"{T}/pg/{kid}/{tid}", json={"rarita": None}, headers=master).status_code == 422
    assert scheda(client, master, kid)["talenti"][0]["rarita"] == "raro"
    # chi lo riceve lo riceve alla rarità della definizione; più in alto se il Master lo indica; sotto è rifiutato
    eid = pg_id(client, master, "Eric")
    assert dai(client, master, eid, tid, rarita="mitico")["character"]["talenti"][0]["rarita_nome"] == "Mitico"
    did = pg_id(client, master, "Dante")
    assert dai(client, master, did, tid, rarita=None)["character"]["talenti"][0]["rarita"] == "raro"
    cid = pg_id(client, master, "Corax")
    assert "rarità" in dai(client, master, cid, tid, 422, rarita="Mitica")["detail"]
    assert "Raro" in dai(client, master, cid, tid, 422, rarita="non_comune")["detail"]
    # se la definizione sale, chi era sotto sale con lei: nessuno possiede un talento sotto la sua rarità minima
    r = client.patch(f"{T}/{tid}", json={"rarita": "leggendario"}, headers=master)
    assert any("2 possessori salgono" in n for n in r.json()["note"])
    assert {p["nome"]: p["rarita"] for p in definizione(r.json(), tid)["possessori"]} == \
        {"Kelvin": "leggendario", "Eric": "mitico", "Dante": "leggendario"}
    # una definizione senza rarità (abbozzo): il Master la indica quando lo assegna
    senza = talento(client, master, "Ancora da definire")["id"]
    assert "indica a quale rarità" in dai(client, master, cid, senza, 422)["detail"]
    assert "indica a quale rarità" in dai(client, master, cid, senza, 422, rarita=None)["detail"]
    assert dai(client, master, cid, senza, rarita="comune")["character"]["talenti"][0]["rarita"] == "comune"
    assert client.patch(f"{T}/pg/{cid}/{senza}", json={"rarita": "raro"}, headers=master).status_code == 200
    assert client.patch(f"{T}/pg/{cid}/{senza}", json={"rarita": None}, headers=master).status_code == 422
    # rinominato nel catalogo, chi lo possiede lo segue: è indicato per id
    client.patch(f"{T}/{tid}", json={"nome": "Scudo arcano"}, headers=master)
    assert scheda(client, master, kid)["talenti"][0]["nome"] == "Scudo arcano"
    # tolto
    assert togli(client, master, kid, tid)["character"]["talenti"] == []
    assert "non ha questo talento" in togli(client, master, kid, tid, 422)["detail"]
    assert client.patch(f"{T}/pg/{kid}/{tid}", json={"rarita": "mitico"}, headers=master).status_code == 422
    assert client.delete(f"{T}/pg/{eid}/{tid}", headers=p1).status_code == 403


def test_the_database_guards_the_holder_and_the_pair(client, master):
    tid = talento(client, master, "Memoria Eidetica", rarita="unico")["id"]
    dai(client, master, 1, tid)
    with SessionLocal() as db:
        nid = db.scalar(select(Npc.id).order_by(Npc.id))
        casi = [PgTalento(pg_id=1, talento_id=tid),                       # lo ha già: UNIQUE(pg_id, talento_id)
                PgTalento(talento_id=tid),                                # nessun portatore
                PgTalento(pg_id=2, npc_id=nid, talento_id=tid),           # due portatori
                PgTalento(pg_id=2, talento_id=tid, rarita="Unico"),       # una rarità è una chiave
                PgTalento(pg_id=2, talento_id=999999),                    # un talento che non esiste
                PgTalento(pg_id=999999, talento_id=tid)]                  # un personaggio che non esiste
        for r in casi:
            db.add(r)
            with pytest.raises(IntegrityError):
                db.flush()
            db.rollback()
        # il servizio lo dice prima, con un messaggio leggibile
        with pytest.raises(talenti.TalentoNonValido, match="ha già il talento"):
            talenti.dai(db, db.get(Character, 1), tid)
        with pytest.raises(talenti.TalentoNonValido, match="non trovato"):
            talenti.dai(db, db.get(Character, 1), True)
        with pytest.raises(talenti.TalentoNonValido, match="Solo un personaggio o un PNG"):
            talenti.dai(db, object(), tid)


def test_an_npc_holds_talents_too_and_rows_go_with_the_holder(client, master):
    """SCHEMA §4.5b: il portatore è un PG o un PNG. Per i PNG c'è il servizio, non ancora una schermata."""
    s_str = stat_id(client, master, "STR")
    tid = talento(client, master, "Pelle dura", rarita="comune", bonus=[{"vincolata": True, "modificatori": [somma_stat(s_str, 3)]}])["id"]
    with SessionLocal() as db:
        png = db.scalars(select(Npc).order_by(Npc.id)).first()
        r, note = talenti.dai(db, png, tid, rarita="raro")
        db.commit()
        assert (r.npc_id, r.pg_id, r.rarita, note) == (png.id, None, "raro", [])
        assert [t["nome"] for t in talenti.di(db, png)] == ["Pelle dura"]
        # è una fonte anche per lui: la passiva che il talento concede entra nella raccolta della funzione unica
        [m] = [x for x in MOD.del_portatore(db, png) if x["origine"].get("fonte_tipo") == "talento"]
        assert (m["fonte"], m["tipo"], m["valore"], m["origine"]["fonte_id"], m["origine"]["nome"], m["origine"]["vincolata"]) == \
            ("passiva", "somma", 3, tid, "Pelle dura", True)
        assert [f["voce_id"] for f in concessioni.detenute(db, png) if f["tipo"] == "talento"] == [tid]  # il PNG di esempio ha anche una razza (passo 11)
        nome = png.name
    assert definizione(cat(client, master), tid)["possessori"] == \
        [{"tipo": "png", "id": png.id, "nome": nome, "rarita": "raro", "rarita_nome": "Raro"}]
    # eliminato il portatore, le sue righe spariscono con lui (ON DELETE CASCADE)
    dai(client, master, 2, tid)
    with SessionLocal() as db:
        db.delete(db.get(Npc, png.id))
        db.delete(db.get(Character, 2))
        db.commit()
        assert db.scalar(select(func.count()).select_from(PgTalento)) == 0
        assert db.get(Talento, tid) is not None  # la definizione resta


# ---------------------------------------------------------------- modificatori e concessioni: i meccanismi dei titoli

def test_talent_modifiers_enter_the_single_calculation_as_passive(client, master):
    did = pg_id(client, master, "Dante")
    s_str = stat_id(client, master, "STR")
    prima = scheda(client, master, did)
    tid = talento(client, master, "Forza bruta", rarita="comune", bonus=[{"vincolata": True, "modificatori": [somma_stat(s_str, 10)]}])["id"]
    [conc] = definizione(cat(client, master), tid)["concessioni"]
    [m] = conc["modificatori"]
    assert (m["statistica_id"], m["tipo"], m["fonte"], m["valore"]) == (s_str, "somma", "passiva", 10)
    c = dai(client, master, did, tid)["character"]
    r = riga(c, "STR")
    assert c["totals"]["STR"] == prima["totals"]["STR"] + 10
    # la colonna «Titoli» resta dei titoli (D21): il bonus di un talento si legge nella spiegazione del totale
    assert r["titoli"] == riga(prima, "STR")["titoli"]
    [x] = [v for v in r["modificatori"]["applicati"] if v["origine"] == "abilita"]
    assert (x["nome"], x["fonte"], x["effetto"], x["origine_id"]) == ("Forza bruta", "passiva", "+10", conc["oggetto_id"])
    assert (x["concessa_da"], x["concessa_da_id"], x["concessa_da_tipo"]) == ("Forza bruta", tid, "talento")
    assert bonus_di(c["talenti"][0])[0]["valore"] == 10
    # cambiare i numeri della passiva vale subito per chi la ha; il bonus è vincolato: toglierlo lo toglie
    assert client.patch(f"/api/abilita/{conc['oggetto_id']}", json={"modificatori": [somma_stat(s_str, 4)]}, headers=master).status_code == 200
    assert scheda(client, master, did)["totals"]["STR"] == prima["totals"]["STR"] + 4
    assert togli(client, master, did, tid)["character"]["totals"] == prima["totals"]
    # una riga non valida è rifiutata come per i titoli, e i modificatori diretti non ci sono più (D82)
    assert client.patch(f"{T}/{tid}", json={"bonus": [{"modificatori": [{"bersaglio_tipo": "statistica", "statistica_id": 999999,
                                                                        "tipo": "somma", "valore": 1}]}]}, headers=master).status_code == 422
    assert client.patch(f"{T}/{tid}", json={"modificatori": [somma_stat(s_str, 1)]}, headers=master).status_code == 422
    with SessionLocal() as db:  # il bonus rifiutato non ha lasciato una passiva a metà
        assert db.scalar(select(func.count()).select_from(Concessione).where(Concessione.fonte_id == tid)) == 1


def test_a_status_beats_a_talent_that_sets_the_same_value(client, master):
    """D17 senza casi speciali: un talento è una fonte passiva come un titolo; uno status attivo prevale."""
    did = pg_id(client, master, "Dante")
    base = derivata(scheda(client, master, did), "bonusFortuna")["value"]
    tid = talento(client, master, "Baro nato", rarita="comune", bonus=[{"modificatori": [div(50)]}])["id"]
    c = dai(client, master, did, tid)["character"]
    assert derivata(c, "bonusFortuna")["value"] == pytest.approx(base * 2)
    sid = nuovo_status(client, master, "Mano calda", [div(10)])
    r = client.post(f"/api/status/portatori/pg/{did}", json={"status": sid, "perenne": True}, headers=master)
    assert r.status_code == 201, r.text
    d = derivata(scheda(client, master, did), "bonusFortuna")
    assert d["value"] == pytest.approx(base * 10)
    assert [x["nome"] for x in d["modificatori"]["scartati"]] == ["Baro nato"]


def test_trait_grants_follow_the_talent_and_an_endowment_stays(client, master):
    did = pg_id(client, master, "Dante")
    s_dex = stat_id(client, master, "DEX")
    spada = nuova(client, master, "skill", "Spada")
    rabbia = nuova(client, master, "attiva", "Berserker Rage")
    agile = nuovo_status(client, master, "Agilità innata", [somma_stat(s_dex, 7)])
    prima = scheda(client, master, did)
    r = talento(client, master, "Schermidore", rarita="raro", concessioni=[
        {"oggetto_id": spada, "parametri": {"grado": 3}},
        {"oggetto_id": rabbia, "vincolata": True}, {"oggetto_id": agile, "vincolata": True}])
    tid = r["id"]
    assert [(c["oggetto"], c["vincolata"]) for c in definizione(r)["concessioni"]] == \
        [("Spada", False), ("Berserker Rage", True), ("Agilità innata", True)]
    out = dai(client, master, did, tid)
    c = out["character"]
    assert any("Spada" in n and "grado 3" in n for n in out["note"])
    [dot] = [a for a in c["abilita"] if a["abilita_id"] == spada]
    [tr] = [a for a in c["abilita"] if a["abilita_id"] == rabbia]
    assert (dot["grado"], dot["concessione_id"]) == (3, None)
    assert tr["concessa_da"] == {"concessione_id": tr["concessione_id"], "fonte_id": tid, "fonte": "Schermidore", "fonte_tipo": "talento",
                                 "vincolata": True}
    [st] = [s for s in c["status"] if s["status_id"] == agile]
    assert st["id"] is None and st["tratto"]["fonte"] == "Schermidore" and c["totals"]["DEX"] == prima["totals"]["DEX"] + 7
    # l'abilità di tratto non si toglie a mano: si perde con il talento
    r = client.delete(f"/api/abilita/istanze/{tr['id']}", headers=master)
    assert r.status_code == 409 and "Schermidore" in r.json()["detail"]
    # cambiare ciò che concede riallinea chi lo possiede (D6)
    lancia = nuova(client, master, "skill", "Lancia")
    conc = definizione(cat(client, master), tid)["concessioni"]
    r = client.patch(f"{T}/{tid}", json={"concessioni": [{"id": conc[0]["id"], "oggetto_id": spada, "parametri": {"grado": 3}},
                                                         {"oggetto_id": lancia, "vincolata": True}]}, headers=master)
    assert r.status_code == 200, r.text
    c = scheda(client, master, did)
    assert {a["abilita_id"] for a in c["abilita"]} >= {spada, lancia} and rabbia not in {a["abilita_id"] for a in c["abilita"]}
    assert not [s for s in c["status"] if s["status_id"] == agile] and c["totals"]["DEX"] == prima["totals"]["DEX"]
    # tolto il talento: i tratti spariscono, la dotazione resta
    c = togli(client, master, did, tid)["character"]
    assert [a["grado"] for a in c["abilita"] if a["abilita_id"] == spada] == [3]
    assert lancia not in {a["abilita_id"] for a in c["abilita"]}
    # un talento non concede una statistica, né se stesso: le regole sono quelle delle concessioni
    assert client.patch(f"{T}/{tid}", json={"concessioni": [{"oggetto_id": s_dex, "vincolata": True}]}, headers=master).status_code == 422
    assert client.patch(f"{T}/{tid}", json={"concessioni": [{"oggetto_id": tid, "vincolata": True}]}, headers=master).status_code == 422
    with SessionLocal() as db:  # la rarità di una concessione resta nel contratto: sempre vuota
        assert db.scalars(select(Concessione.rarita).where(Concessione.fonte_id == tid)).all() == [None, None]


def test_a_title_and_a_talent_granting_the_same_ability_hand_it_over(client, master):
    did = pg_id(client, master, "Dante")
    occhio = nuova(client, master, "passiva", "Occhio di falco")
    tal = talento(client, master, "Vista acuta", rarita="comune", concessioni=[{"oggetto_id": occhio, "vincolata": True}])["id"]
    r = client.post("/api/titoli", json={"nome": "Sentinella", "concessioni": [{"oggetto_id": occhio, "vincolata": True}]}, headers=master)
    assert r.status_code == 201, r.text
    tit = r.json()["id"]
    dai(client, master, did, tal)
    assert client.post(f"/api/titoli/pg/{did}", json={"titolo_id": tit}, headers=master).status_code == 201
    [a] = [x for x in scheda(client, master, did)["abilita"] if x["abilita_id"] == occhio]
    assert a["concessa_da"]["fonte_tipo"] == "talento"  # vale la fonte più vecchia
    c = togli(client, master, did, tal)["character"]
    [b] = [x for x in c["abilita"] if x["abilita_id"] == occhio]
    assert (b["id"], b["concessa_da"]["fonte_tipo"], b["concessa_da"]["fonte"]) == (a["id"], "titolo", "Sentinella")


# ---------------------------------------------------------------- entità, non nomi

def test_no_talent_is_recognised_by_name(client, master):
    """Prima il suggerimento del tiro riconosceva «Re dei Giochi» dal nome. Un talento con quel nome è un talento
    come gli altri: non cambia il Bonus Fortuna e non porta nulla che la sua definizione non dica."""
    did = pg_id(client, master, "Dante")
    prima = scheda(client, master, did)
    assert any(t["name"] == "Re dei Giochi" for t in prima["talents"])  # quello scritto sulla scheda, da leggere
    tid = talento(client, master, "Re dei Giochi", rarita="epico", descrizione="Fortuna +25.")["id"]
    c = dai(client, master, did, tid)["character"]
    assert c["derived"] == prima["derived"] and c["totals"] == prima["totals"] and c["abilita"] == prima["abilita"]
    assert c["titoli"] == prima["titoli"]  # e non è il titolo che si chiama allo stesso modo
    with SessionLocal() as db:
        assert talenti.per_nome(db, "re dei giochi").voce_id == tid  # il solo punto in cui un nome diventa un talento
        assert talenti.per_nome(db, "Nessuno") is None and talenti.per_nome(db, "") is None


def test_a_roll_attaches_a_held_talent_by_id(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    tid = talento(client, master, "Fiuto", rarita="comune", descrizione="Sente gli odori.")["id"]
    altro = talento(client, master, "Non suo")["id"]
    dai(client, master, kid, tid)
    b = tira(client, p1, kid, [{"kind": "Talento", "talento_id": tid, "mod": 4, "text": " naso "}])
    assert b["total"] == b["natural"] + 4
    assert b["mods"] == [{"kind": "Talento", "talento_id": tid, "name": "Fiuto", "mod": 4, "text": "naso"}]
    with SessionLocal() as db:
        [r] = db.scalars(select(RollTalento)).all()
        assert (r.roll_id, r.talento_id, r.mod, r.testo) == (b["id"], tid, 4, "naso")
        assert db.get(models.Roll, b["id"]).mods == []  # nel tiro non resta nessun nome
    # rinominato, il tiro mostra il nome di adesso
    client.patch(f"{T}/{tid}", json={"nome": "Fiuto fine"}, headers=master)
    [t] = [x for x in client.get("/api/table/rolls", headers=p1).json() if x["id"] == b["id"]]
    assert t["mods"][0]["name"] == "Fiuto fine"
    # ciò che non si allega: senza id, per nome (anche un talento scritto sulla scheda), uno che non possiede, due volte
    for mods in ([{"kind": "Talento", "name": "Fiuto fine", "mod": 1}],
                 [{"kind": "Talento", "name": "Segugio", "mod": 1}],
                 [{"kind": "Talento", "talento_id": altro, "mod": 1}],
                 [{"kind": "Talento", "talento_id": 999999, "mod": 1}],
                 [{"kind": "Talento", "talento_id": tid, "mod": 1}, {"kind": "Talento", "talento_id": tid, "mod": 2}]):
        assert isinstance(tira(client, p1, kid, mods, 422)["detail"], str), mods
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(RollTalento)) == 1  # un tiro rifiutato non lascia nulla
    # tolto il talento non si allega più; il tiro di prima conserva il suo allegato
    togli(client, master, kid, tid)
    assert tira(client, p1, kid, [{"kind": "Talento", "talento_id": tid, "mod": 1}], 422)["detail"]
    assert [x for x in client.get("/api/table/rolls", headers=p1).json() if x["id"] == b["id"]][0]["mods"][0]["talento_id"] == tid


def test_sheet_talents_bring_nothing_into_a_fight(client, master):
    """Prima un talento scritto sulla scheda con una meccanica passiva entrava nello scontro. Ora ci entra solo ciò
    che viene dal catalogo: un talento agisce con i modificatori e con le abilità che concede."""
    kid = pg_id(client, master, "Kelvin")
    with SessionLocal() as db:
        c = db.get(Character, kid)
        prima = scontri.abilities_of(c)
        c.talents = [*c.talents, {"name": "Talento con meccanica", "rarity": "Raro", "origin": "", "effect": "", "lvl": 5,
                                  "mech": TPL[23]}]  # una passiva vera: prima sarebbe entrata
        db.commit()
        db.refresh(c)
        assert scontri.abilities_of(c) == prima
        assert "Talento con meccanica" not in {a.get("nome") for a in scontri.abilities_of(c)}
    # un talento del catalogo che concede un'abilità la porta: è un'istanza, come ogni altra
    colpo = nuova(client, master, "attiva", "Colpo basso", mech=TPL[14])
    tid = talento(client, master, "Scorretto", rarita="comune", concessioni=[{"oggetto_id": colpo, "vincolata": True}])["id"]
    dai(client, master, kid, tid)
    with SessionLocal() as db:
        assert "Colpo basso" in {a.get("nome") for a in scontri.abilities_of(db.get(Character, kid))}


def test_the_journal_attaches_a_held_talent_by_id(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    tid = talento(client, master, "Linguistica", rarita="non_comune", descrizione="Apprendimento lingue raddoppiato.")["id"]
    scelte = client.get(f"/api/journal/attachables?char_id={kid}", headers=p1).json()["talent"]
    assert scelte == []  # quelli scritti sulla scheda non si propongono più
    dai(client, master, kid, tid, rarita="raro")
    [s] = client.get(f"/api/journal/attachables?char_id={kid}", headers=p1).json()["talent"]
    assert s == {"ref": str(tid), "label": "Linguistica", "rarity": "Raro", "detail": "Apprendimento lingue raddoppiato."}
    r = pagina(client, p1, char_id=kid, attachments=[{"kind": "talent", "ref": str(tid)}])
    assert r.status_code == 201, r.text
    [a] = r.json()["attachments"]
    assert a == {"kind": "talent", "ref": str(tid), "label": "Linguistica", "detail": "Apprendimento lingue raddoppiato.", "rarity": "Raro"}
    # un nome non è un riferimento: né quello del catalogo, né quello di un talento scritto sulla scheda
    for ref in ("Linguistica", "Segugio", "999999", "1e3", f"{tid} "):
        rr = pagina(client, p1, char_id=kid, attachments=[{"kind": "talent", "ref": ref}])
        assert rr.status_code == (201 if ref.strip() == str(tid) else 422), ref
    assert pagina(client, p1, attachments=[{"kind": "talent", "ref": str(tid)}]).status_code == 422  # senza personaggio


def test_old_sheet_talents_stay_readable_and_are_not_converted(client, master, p1):
    c = scheda(client, master, 1)
    assert c["talents"] and all("name" in t for t in c["talents"])
    r = client.patch("/api/characters/1", json={"talents": c["talents"]}, headers=master)
    assert r.status_code == 422 and "talento del catalogo" in r.json()["detail"]
    assert client.patch("/api/characters/1", json={"talents": c["talents"]}, headers=p1).status_code == 403
    assert scheda(client, master, 1)["talents"] == c["talents"]


def test_one_module_writes_each_table():
    """«Una funzione per tabella»: nessun altro modulo dell'app nomina i modelli dei talenti."""
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        if f.name in ("talenti.py", "models.py") and f.parent == app:
            continue
        testo = f.read_text(encoding="utf-8")
        assert not any(n in testo for n in ("PgTalento", "RollTalento", "Talento,", "import Talento")), f.name
    # e nessun punto del programma legge più i talenti scritti sulla scheda per farne qualcosa
    for nome in ("routers/table.py", "routers/scontri.py", "routers/journal.py", "engine.py", "uso.py"):
        assert ".talents" not in (app / nome).read_text(encoding="utf-8"), nome


# ---------------------------------------------------------------- la revisione 0019

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0019").module


def test_revision_constants_equal_the_app():
    rev = revisione()
    assert rev.RARITA == rules.RARITA_CHIAVI and rev.TIPO in models._TIPI_VOCE
    assert (rev.revision, rev.down_revision) == ("0019", "0018")


def _fotografia(db, tid: int) -> dict:
    t = db.get(Talento, tid)
    return {"voce": (t.voce.nome, t.voce.descrizione, t.voce.stato, t.voce.tipo),
            "alias": catalogo.alias_di(db, [tid]).get(tid, []),
            "mods": [(m.bersaglio_tipo, m.statistica_id, m.tipo, m.fonte, m.valore)
                     for m in db.scalars(select(Modificatore).where(Modificatore.voce_id == tid).order_by(Modificatore.id))],
            "conc": [(c.id, c.oggetto_id, c.parametri)
                     for c in db.scalars(select(Concessione).where(Concessione.fonte_id == tid).order_by(Concessione.id))]}


def test_revision_0019_back_and_forth(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    s_str = stat_id(client, master, "STR")
    colpo = nuova(client, master, "attiva", "Colpo basso")
    tid = talento(client, master, "Scorretto", rarita="raro", descrizione="Colpisce sotto la cintura.", alias=["Sleale"],
                  bonus=[{"vincolata": True, "modificatori": [somma_stat(s_str, 2)]}],
                  concessioni=[{"oggetto_id": colpo, "vincolata": True}])["id"]
    prima_di_averlo = scheda(client, master, kid)["totals"]
    dai(client, master, kid, tid)
    b = tira(client, p1, kid, [{"kind": "Talento", "talento_id": tid, "mod": 1}])
    scritti = scheda(client, master, kid)["talents"]
    with SessionLocal() as db:
        foto = _fotografia(db, tid)
        istanza = db.scalar(select(PgAbilita.id).where(PgAbilita.pg_id == kid, PgAbilita.abilita_id == colpo))
        assert db.get(PgAbilita, istanza).concessione_id is not None
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0018")
    engine.dispose()
    assert not {"talento", "pg_talento", "roll_talento"} & set(inspect(engine).get_table_names())
    with engine.begin() as conn:
        v, pa = Table("voce", MetaData(), autoload_with=conn), Table("pg_abilita", MetaData(), autoload_with=conn)
        # la definizione resta come voce; l'abilità che il talento concedeva resta al personaggio come sua
        assert conn.scalar(select(v.c.nome).where(v.c.id == tid)) == "Scorretto"
        assert conn.execute(select(pa.c.pg_id, pa.c.concessione_id).where(pa.c.id == istanza)).one() == (kid, None)
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0018", ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        # la definizione ritrova la sua riga, senza la rarità; altri nomi e concessioni sono quelli di prima. Risalendo
        # dalla 0018 la revisione 0021 le rende tutte non vincolate (D80: vincolate nascono solo quelle di «Re dei Giochi»)
        assert db.get(Talento, tid).rarita is None and _fotografia(db, tid) == foto
        assert db.scalars(select(Concessione.vincolata).where(Concessione.fonte_id == tid)).all() == [False, False]
        # i talenti dati e quelli allegati ai tiri si perdono (D59: nessuna conversione)
        assert db.scalar(select(func.count()).select_from(PgTalento)) == 0
        assert db.scalar(select(func.count()).select_from(RollTalento)) == 0
        assert db.get(models.Roll, b["id"]) is not None
        prima = [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Talento, Concessione, Modificatore)]
    engine.dispose()
    with engine.begin() as conn:  # rieseguita, la trasformazione non aggiunge nulla
        assert revisione().righe_mancanti(conn) == 0
    with SessionLocal() as db:
        assert [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Talento, Concessione, Modificatore)] == prima
    # i talenti scritti sulla scheda non sono stati toccati, né all'andata né al ritorno
    c = scheda(client, master, kid)
    # ciò che il talento concedeva (l'attiva e la passiva del bonus) è rimasto al personaggio come suo
    assert c["talents"] == scritti and c["talenti"] == [] and c["totals"]["STR"] == prima_di_averlo["STR"] + 2
    assert [a["concessa_da"] for a in c["abilita"] if a["abilita_id"] == colpo] == [None]
    # il programma funziona: il talento ritrovato si dà di nuovo (la definizione ha perso la rarità: va indicata, D76),
    # e le sue abilità restano quelle che il PG ha già
    c = dai(client, master, kid, tid, rarita="raro")["character"]
    assert c["talenti"][0]["nome"] == "Scorretto" and c["totals"]["STR"] == prima_di_averlo["STR"] + 2
    assert [a["id"] for a in c["abilita"] if a["abilita_id"] == colpo] == [istanza]


def test_revision_0019_creates_the_missing_rows_once(client, master):
    """Il percorso di creazione: una voce di tipo talento senza la sua riga la riceve, una volta sola."""
    with SessionLocal() as db:
        v = catalogo.crea(db, "talento", "Rimasto senza riga", stato="definita")
        db.commit()
        vid = v.id
        assert db.get(Talento, vid) is None
    engine.dispose()
    with engine.begin() as conn:
        assert revisione().righe_mancanti(conn) == 1
        assert revisione().righe_mancanti(conn) == 0
    with SessionLocal() as db:
        assert db.get(Talento, vid).rarita is None
    assert [t["nome"] for t in cat(client, master)["talenti"]] == ["Rimasto senza riga"]


def test_revision_0019_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        isp = inspect(c)
        assert {"talento", "pg_talento", "roll_talento"} <= set(isp.get_table_names())
        assert {x["name"] for x in isp.get_check_constraints("pg_talento")} == {"ck_pg_talento_portatore", "ck_pg_talento_rarita"}
        assert {x["name"] for x in isp.get_check_constraints("talento")} == {"ck_talento_rarita"}
        assert {x["name"] for x in isp.get_unique_constraints("pg_talento")} == \
            {"uq_pg_talento_pg_id_talento_id", "uq_pg_talento_npc_id_talento_id"}
        assert {(tuple(f["constrained_columns"]), f["referred_table"], f["options"].get("ondelete")) for f in isp.get_foreign_keys("pg_talento")} == \
            {(("pg_id",), "characters", "CASCADE"), (("npc_id",), "npcs", "CASCADE"), (("talento_id",), "talento", None)}
        assert {(tuple(f["constrained_columns"]), f["referred_table"], f["options"].get("ondelete")) for f in isp.get_foreign_keys("roll_talento")} == \
            {(("roll_id",), "rolls", "CASCADE"), (("talento_id",), "talento", None)}
        t = Table("talento", MetaData(), autoload_with=c)
        assert c.scalar(select(func.count()).select_from(t)) == 0  # il catalogo nasce vuoto (D18)
    assert verifica(eng) == []
    # e torna indietro anche da vuoto
    with eng.connect() as c:
        command.downgrade(_config(c), "0018")
    assert not {"talento", "pg_talento", "roll_talento"} & set(inspect(eng).get_table_names())
    eng.dispose()


def test_revision_0019_has_no_app_imports_and_no_textual_sql():
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0019_talenti.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo and "execute(\"" not in testo


def test_revision_0019_does_not_touch_sheet_talents(client, master):
    """D59: all'andata e al ritorno `characters.talents` resta byte per byte."""
    with SessionLocal() as db:
        prima = {c.id: list(c.talents or []) for c in db.scalars(select(Character)).unique()}
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0018")
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    with SessionLocal() as db:
        assert {c.id: list(c.talents or []) for c in db.scalars(select(Character)).unique()} == prima
        assert db.scalar(select(func.count()).select_from(Talento)) == 0
