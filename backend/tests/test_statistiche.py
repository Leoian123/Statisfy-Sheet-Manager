"""Passo 3 della migrazione a entità: `statistica` e `pg_statistica` (docs/migrazione/SCHEMA.md §3.1, §4.1; D6, D9).

La revisione 0005 su un DB di prima di Alembic, il servizio app/statistiche.py, il Master che aggiunge e toglie
una statistica, Fortuna e Fede riconosciute dal flag, le spiegazioni delle formule rimaste uguali."""
from conftest import id_classe, id_regno
import pytest
from sqlalchemy import func, select, update
from sqlalchemy.orm.exc import StaleDataError

from app import catalogo, rules, statistiche
from app.db import SessionLocal
from app.models import Character, PgStatistica, Statistica, Voce
from conftest import con_risorse

# passo 9 (D21): `titoli` si calcola in lettura. Il numero scritto a mano prima non c'è più (revisione 0035, D107)
FORMA = {"stat_id", "code", "name", "kind", "iniziale", "creazione", "investiti", "levelup", "altro", "titoli", "note",
         "oggetti", "total"}


def cid(client, h, name):
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == name)


def get(client, h, i):
    r = client.get(f"/api/characters/{i}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def der(c):
    return {d["key"]: d for d in c["derived"]}


def codici(db):
    return {s.codice: s for s in db.scalars(select(Statistica))}


# ---------------------------------------------------------------- revisione 0005


# ---------------------------------------------------------------- servizio

def test_service_gives_the_rows_in_todays_shape(client, master):
    with SessionLocal() as db:
        dante = db.scalar(select(Character).where(Character.name == "Dante"))
        rows = statistiche.righe(dante)
        assert [r["code"] for r in rows] == ["STR", "DEX", "VIT", "INT", "LCK"]
        # passo 9 (D21): `titoli` si calcola in lettura; il numero scritto prima non c'è più (revisione 0035)
        assert list(rows[0]) == ["code", "name", "kind", "iniziale", "creazione", "investiti", "levelup", "altro",
                                 "titoli", "oggetti", "note", "stat_id", "flags"]  # D164: «Oggetti» in lettura
        assert [r["kind"] for r in rows] == ["base"] * 4 + ["avanzata"]
        assert rows[4]["flags"] == ["fortuna"] and rows[0]["flags"] == ["di_sistema"]
        assert all(isinstance(r[k], int) for r in rows for k in statistiche.COLONNE)  # 10, non 10.0
        assert rows[4]["stat_id"] == statistiche.per_codice(db, "LCK").voce_id
    api = get(client, master, cid(client, master, "Dante"))["stats"]
    assert all(set(r) == FORMA for r in api)  # i campi interni non escono dalle API


def test_service_round_trip_and_version(client):
    with SessionLocal() as db:
        c = db.scalar(select(Character).where(Character.name == "Kelvin"))
        v0, rows = c.version, statistiche.righe(c)
        assert statistiche.salva(db, c, rows) is False and c.version == v0  # nulla da cambiare: nessuna scrittura
        rows[0]["investiti"] += 3
        rows[1]["note"] = "prova"
        rows.reverse()  # anche l'ordine della scheda si salva
        assert statistiche.salva(db, c, rows) is True
        db.commit()
        cid_, attesa = c.id, [statistiche.pubblica(r) for r in rows]
    with SessionLocal() as db:
        c = db.get(Character, cid_)
        assert c.version == v0 + 1  # le righe stanno in un'altra tabella, ma la versione del PG avanza
        assert [statistiche.pubblica(r) for r in statistiche.righe(c)] == attesa


def test_two_sessions_changing_stats_conflict(client):
    """Blocco ottimistico: due sessioni leggono lo stesso PG e cambiano solo le statistiche; la seconda fallisce."""
    with SessionLocal() as a, SessionLocal() as b:
        ca = a.scalar(select(Character).where(Character.name == "Kelvin"))
        cb = b.get(Character, ca.id)
        ra, rb = statistiche.righe(ca), statistiche.righe(cb)
        ra[0]["altro"] = 1
        rb[0]["altro"] = 2
        statistiche.salva(a, ca, ra)
        statistiche.salva(b, cb, rb)
        a.commit()
        with pytest.raises(StaleDataError):
            b.commit()
        b.rollback()
    with SessionLocal() as db:
        assert statistiche.righe(db.get(Character, ca.id))[0]["altro"] == 1


def test_the_four_system_stats_always_exist(client, master, p1):
    r = client.post("/api/characters", headers=p1, json={
        "name": "Nuovo", "classe_id": id_classe("Guerriero"), "regno_id": id_regno("valeria"),
        "stats": {"STR": 15, "DEX": 15, "VIT": 15, "INT": 15}})
    assert r.status_code == 201, r.text
    c = r.json()
    assert [(s["code"], s["kind"], s["total"]) for s in c["stats"]] == [(k, "base", 15) for k in rules.BASE_STATS]
    with SessionLocal() as db:
        pg = db.get(Character, c["id"])
        with pytest.raises(statistiche.StatisticaNonValida, match="STR non si può rimuovere"):
            statistiche.salva(db, pg, statistiche.righe(pg)[1:])
        assert {s.codice for s in db.scalars(select(Statistica)) if s.di_sistema} == set(rules.BASE_STATS)
    senza = [s for s in c["stats"] if s["code"] != "VIT"]
    assert client.patch(f"/api/characters/{c['id']}", json={"stats": senza}, headers=master).status_code == 422
    # eliminato il PG, le sue righe spariscono con lui; le voci del catalogo restano
    assert client.delete(f"/api/characters/{c['id']}", headers=master).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PgStatistica).where(PgStatistica.pg_id == c["id"])) == 0
        assert set(rules.BASE_STATS) <= set(codici(db))


# ---------------------------------------------------------------- il Master aggiunge e toglie una statistica

def test_master_adds_a_new_stat_with_one_gesture_and_removes_it(client, master):
    kid, eid = cid(client, master, "Kelvin"), cid(client, master, "Eric")
    stats = get(client, master, kid)["stats"]
    nuova = {"code": "WIL", "name": "Volontà", "kind": "avanzata", "iniziale": 5, "altro": 2, "note": "sbloccata ora"}
    r = client.patch(f"/api/characters/{kid}", json={"stats": stats + [nuova]}, headers=master)
    assert r.status_code == 200, r.text
    c = r.json()
    assert c["stats"][-1] == {"stat_id": c["stats"][-1]["stat_id"], "code": "WIL", "name": "Volontà", "kind": "avanzata",
                              "iniziale": 5, "creazione": 0, "investiti": 0, "levelup": 0, "altro": 2, "titoli": 0, "note": "sbloccata ora",
                              "oggetti": 0, "total": 7}
    assert c["totals"]["WIL"] == 7
    with SessionLocal() as db:  # la voce del catalogo è nata con lo stesso gesto
        st = statistiche.per_codice(db, "WIL")
        assert (st.voce.tipo, st.voce.nome, st.voce.stato, st.di_sistema) == ("statistica", "Volontà", "definita", False)
        assert st.voce.creata_da == client.get("/api/auth/me", headers=master).json()["id"]
    # la Forgia la propone subito; le altre schede non cambiano
    meta = client.get("/api/forge/meta", headers=master).json()
    assert {"code": "WIL", "name": "Volontà"} in meta["stats"] and "WIL" in meta["stat_codes"]
    assert "WIL" not in get(client, master, eid)["totals"]
    # un'altra scheda la riceve: stessa voce, nessun doppione
    es = get(client, master, eid)["stats"]
    assert client.patch(f"/api/characters/{eid}", json={"stats": es + [nuova]}, headers=master).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Statistica).where(Statistica.codice == "WIL")) == 1
        assert db.scalar(select(func.count()).select_from(PgStatistica)
                         .where(PgStatistica.statistica_id == statistiche.per_codice(db, "WIL").voce_id)) == 2
    # toglierla da una scheda non la toglie dall'altra né dal catalogo
    r = client.patch(f"/api/characters/{kid}", json={"stats": c["stats"][:-1]}, headers=master)
    assert r.status_code == 200 and [s["code"] for s in r.json()["stats"]] == [s["code"] for s in stats]
    assert get(client, master, eid)["totals"]["WIL"] == 7
    with SessionLocal() as db:
        assert statistiche.per_codice(db, "WIL") is not None


def test_stat_name_belongs_to_the_catalog(client, master):
    eid, cnid = cid(client, master, "Eric"), cid(client, master, "Connor")
    stats = get(client, master, eid)["stats"]
    next(s for s in stats if s["code"] == "CHA")["name"] = "Fascino"
    assert client.patch(f"/api/characters/{eid}", json={"stats": stats}, headers=master).status_code == 200
    assert next(s for s in get(client, master, cnid)["stats"] if s["code"] == "CHA")["name"] == "Fascino"
    # un nome già usato da un'altra statistica è rifiutato, sia rinominando sia creando
    next(s for s in stats if s["code"] == "WIS")["name"] = "Fascino"
    r = client.patch(f"/api/characters/{eid}", json={"stats": stats}, headers=master)
    assert r.status_code == 422 and "Fascino" in r.json()["detail"]
    stats = get(client, master, eid)["stats"] + [{"code": "FAS", "name": "fascino", "kind": "avanzata"}]
    r = client.patch(f"/api/characters/{eid}", json={"stats": stats}, headers=master)
    assert r.status_code == 422 and "CHA" in r.json()["detail"]
    with SessionLocal() as db:
        assert statistiche.per_codice(db, "FAS") is None  # niente resta a metà


# ---------------------------------------------------------------- formule: Fortuna e Fede dal flag (D6, D9)

def test_one_lookup_for_emergent_stats():
    rows = [{"code": "STR", "iniziale": 10, "stat_id": 1, "flags": []},
            {"code": "XX", "iniziale": 7, "altro": 3, "stat_id": 9, "flags": ["fortuna"]}]
    assert rules.emergent(rows, flag="fortuna") is rows[1] and rules.emergent(rows, stat_id=9) is rows[1]
    assert rules.emergent(rows, flag="fede") is None and rules.emergent(rows, stat_id=2) is None  # assente
    assert rules.emergent(None, flag="fede") is None and rules.emergent([{"code": "LCK"}], flag="fortuna") is None
    assert rules.emergent_total({"stats": rows}, flag="fortuna") == 10 and rules.emergent_total({}, flag="fortuna") == 0
    assert rules.char_fede(rows) == 0 and rules.char_fede([{"code": "ZZ", "iniziale": 4, "flags": ["fede"]}]) == 4
    # senza flag il codice non basta: né LCK né FED hanno un trattamento speciale nelle formule
    d = rules.derived_values({"stats": [{"code": "DEX", "iniziale": 100}, {"code": "LCK", "iniziale": 100}]})
    assert d["evasione"] == 5 and "bonusFortuna" not in d
    assert rules.char_fede([{"code": "FED", "name": "Fede", "iniziale": 50}]) == 0
    d = rules.derived_values({"stats": [{"code": "DEX", "iniziale": 100}, {"code": "QQ", "iniziale": 100, "flags": ["fortuna"]}]})
    assert d["evasione"] == 10 and d["bonusFortuna"] == 1


def test_luck_works_through_the_flag_not_the_code(client, master):
    did = cid(client, master, "Dante")
    d = der(get(client, master, did))
    assert (d["evasione"]["formula"], d["evasione"]["explain"], d["evasione"]["value"]) == ("DEX / 20 + LCK / 20 %", "139 / 20 + 1333 / 20", 73.6)
    assert (d["bonusFortuna"]["formula"], d["bonusFortuna"]["explain"], d["bonusFortuna"]["value"]) == ("LCK / 100", "1333 / 100", 13.33)
    with SessionLocal() as db:  # il Master cambia il codice: la Fortuna resta la Fortuna
        st = statistiche.per_codice(db, "LCK")
        st.codice = "FOR"
        db.commit()
    c = get(client, master, did)
    d = der(c)
    assert c["totals"]["FOR"] == 1333 and "LCK" not in c["totals"]
    assert (d["evasione"]["formula"], d["evasione"]["value"]) == ("DEX / 20 + FOR / 20 %", 73.6)
    assert (d["bonusFortuna"]["formula"], d["bonusFortuna"]["value"]) == ("FOR / 100", 13.33)
    with SessionLocal() as db:  # senza il flag è una statistica qualsiasi
        catalogo.togli_flag(db, statistiche.per_codice(db, "FOR").voce, "fortuna")
        db.commit()
    d = der(get(client, master, did))
    assert "bonusFortuna" not in d and (d["evasione"]["formula"], d["evasione"]["explain"]) == ("DEX / 20 %", "139 / 20")


def test_new_luck_and_faith_stats_are_born_with_their_flag(client, master):
    """Come finora: aggiungere LCK o FED a una scheda dà Fortuna e Fede. Dopo la nascita conta solo il flag."""
    kid = cid(client, master, "Kelvin")
    stats = get(client, master, kid)["stats"] + [
        {"code": "LCK", "name": "Fortuna", "kind": "avanzata", "iniziale": 100},
        {"code": "FED", "name": "Fede", "kind": "avanzata", "iniziale": 50}]
    r = client.patch(f"/api/characters/{kid}", json={"stats": stats}, headers=master)
    assert r.status_code == 200, r.text
    d = der(r.json())
    assert d["evasione"]["explain"] == "492 / 20 + 100 / 20" and d["bonusFortuna"]["value"] == 1
    with SessionLocal() as db:
        assert catalogo.ha_flag(db, statistiche.per_codice(db, "FED").voce_id, "fede")
        assert rules.char_fede(statistiche.righe(db.get(Character, kid))) == 50
    # l'anteprima delle regole riceve le righe dal client con il solo codice: i flag vengono dal catalogo
    body = {"stats": [{"code": "DEX", "iniziale": 100}, {"code": "LCK", "iniziale": 100}]}
    pv = client.post("/api/rules/preview", json=body, headers=master).json()
    assert der(pv)["evasione"]["value"] == 10 and "bonusFortuna" in der(pv)


def test_explain_output_is_unchanged(client, master):
    """Tolta la regex con l'elenco dei codici: i testi sono quelli di prima (valori del seed)."""
    k = der(get(client, master, cid(client, master, "Kelvin")))
    assert (k["hp"]["formula"], k["hp"]["explain"]) == ("100 + VIT×15", "100 + 186×15")
    assert (k["carico"]["formula"], k["carico"]["explain"]) == ("50 + STR×2 kg", "50 + 170×2 kg")
    assert (k["regen"]["formula"], k["regen"]["explain"]) == ("VIT / 10 HP/min", "186 / 10 HP/min")
    assert (k["evasione"]["formula"], k["evasione"]["explain"]) == ("DEX / 20 %", "492 / 20")
    assert k["sp"]["explain"] == "50 + (170+492)×5" and k["critico"]["explain"] == "5 + 492/40"
    assert "ki" not in k and "bonusFortuna" not in k
    c = der(get(client, master, cid(client, master, "Corax")))
    assert (c["ki"]["formula"], c["ki"]["explain"], c["ki"]["value"]) == ("100 + KI×8", "100 + 729×8", 5932)
    assert (c["kiCombat"]["formula"], c["kiCombat"]["explain"]) == ("VIT / 30 a turno", "505 / 30 a turno")
    assert (c["hp"]["explain"], c["evasione"]["explain"]) == ("100 + 505×15", "740 / 20")
    # una statistica emergente con il codice di una parola della formula non la tocca
    rows = [{"code": "VIT", "iniziale": 20}, {"code": "HP", "iniziale": 999}, {"code": "KI", "iniziale": 5}]
    by = {d["key"]: d for d in rules.derived(con_risorse({"stats": rows}))}
    assert by["regen"]["explain"] == "20 / 10 HP/min" and by["ki"]["explain"] == "100 + 5×8"


# ---------------------------------------------------------------- Forgia

def test_forge_offers_system_stats_plus_the_whole_catalog(client, master):
    meta = client.get("/api/forge/meta", headers=master).json()
    with SessionLocal() as db:
        emergenti = [s.codice for s in db.scalars(select(Statistica).order_by(Statistica.voce_id)) if not s.di_sistema]
    assert set(emergenti) == {"FIN", "AUT", "CHA", "WIS", "SHA", "KI", "LCK"}
    assert [s["code"] for s in meta["stats"]] == rules.BASE_STATS + emergenti == meta["stat_codes"]
    assert meta["stats"][:4] == [{"code": k, "name": rules.STAT_NAMES[k]} for k in rules.BASE_STATS]
    with SessionLocal() as db:  # una voce archiviata non si propone più; FIN e AUT non hanno un trattamento speciale
        catalogo.archivia(db, statistiche.per_codice(db, "FIN").voce)
        db.execute(update(Voce).where(Voce.id == statistiche.per_codice(db, "STR").voce_id).values(stato="archiviata"))
        db.commit()
        codes = [s["code"] for s in statistiche.elenco(db)]
    assert "FIN" not in codes and "AUT" in codes and codes[:4] == rules.BASE_STATS  # le quattro di sistema sempre
    assert not hasattr(rules, "FORGE_STATS")
