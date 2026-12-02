"""Passo 3 della migrazione a entità: `statistica` e `pg_statistica` (docs/migrazione/SCHEMA.md §3.1, §4.1; D6, D9).

La revisione 0005 su un DB di prima di Alembic, il servizio app/statistiche.py, il Master che aggiunge e toglie
una statistica, Fortuna e Fede riconosciute dal flag, le spiegazioni delle formule rimaste uguali."""
from conftest import id_classe, id_regno
import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, func, inspect, select, update
from sqlalchemy.orm.exc import StaleDataError

from app import catalogo, config, rules, statistiche
from app.db import SessionLocal, engine
from app.models import Character, PgStatistica, Statistica, Voce, VoceAlias, VoceFlag
from conftest import con_risorse, pre_alembic, senza_id_risorse, senza_titoli_di_esempio
from migrations.runner import _config, prepara, verifica

# passo 9 (D21): `titoli` si calcola in lettura. Il numero scritto a mano prima non c'è più (revisione 0035, D107)
FORMA = {"code", "name", "kind", "iniziale", "creazione", "investiti", "levelup", "altro", "titoli", "note",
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

def _vecchio_db(client, master):
    """Il DB di test riportato a prima di Alembic, con le statistiche di nuovo nel JSON `characters.stats`.
    Ritorna (uscite API di prima, tabella characters)."""
    prima = {c["id"]: get(client, master, c["id"]) for c in client.get("/api/characters", headers=master).json()}
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    return prima, Table("characters", MetaData(), autoload_with=engine)


def test_revision_moves_json_stats_of_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima, chars = _vecchio_db(client, master)
    with engine.connect() as c:
        vecchie = dict(c.execute(select(chars.c.name, chars.c.stats)).all())
    assert not {"statistica", "pg_statistica", "voce", "alembic_version"} & set(inspect(engine).get_table_names())
    assert [r["code"] for r in vecchie["Dante"]] == ["STR", "DEX", "VIT", "INT", "LCK"]  # il JSON di prima del passo 3
    assert vecchie["Kelvin"][0] == {"code": "STR", "name": "Forza", "kind": "base", "iniziale": 10, "creazione": 0,
                                    "investiti": 84, "levelup": 76, "altro": 0, "titoli": 0, "note": None}
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and verifica(engine) == []
    with SessionLocal() as db:
        cat = codici(db)
        # una voce per codice trovato sulle schede; di sistema solo le quattro
        assert set(cat) == {"STR", "DEX", "VIT", "INT", "FIN", "AUT", "CHA", "WIS", "SHA", "KI", "LCK"}
        assert {k for k, s in cat.items() if s.di_sistema} == set(rules.BASE_STATS)
        assert all(s.voce.tipo == "statistica" and s.voce.stato == "definita" for s in cat.values())
        assert cat["LCK"].voce.nome == "Fortuna" and cat["VIT"].voce.nome_norm == catalogo.norm("Vitalità") == "vitalita"
        # flag: Fortuna su LCK; la Fede non ce l'ha nessuno
        assert db.execute(select(VoceFlag.voce_id, VoceFlag.flag).where(VoceFlag.flag.in_(("fortuna", "fede")))).all() \
            == [(cat["LCK"].voce_id, "fortuna")]
        assert db.scalar(select(func.count()).select_from(PgStatistica)) == sum(len(v) for v in vecchie.values())
        assert db.scalar(select(func.count()).select_from(VoceAlias).join(Voce, Voce.id == VoceAlias.voce_id)
                         .where(Voce.tipo == "statistica")) == 0
    # per ogni PG l'uscita delle API è quella di prima. Il JSON vecchio non c'è più: lo toglie la revisione 0031 (D107)
    for i, c in prima.items():
        assert senza_id_risorse(get(client, master, i)) == senza_id_risorse(c)
    assert "stats" not in {x["name"] for x in inspect(engine).get_columns("characters")}


def test_revision_handles_names_flags_and_is_idempotent(client, master):
    _, chars = _vecchio_db(client, master)
    riga = lambda code, name, **kw: {"code": code, "name": name, "kind": "avanzata", "iniziale": 5, **kw}
    with engine.begin() as c:
        ids = dict(c.execute(select(chars.c.name, chars.c.id)).all())
        stats = dict(c.execute(select(chars.c.id, chars.c.stats)).all())
        # Eric: stesso codice di Kelvin con un altro nome, e una Fede riconosciuta dal codice
        c.execute(update(chars).where(chars.c.id == ids["Eric"]).values(
            stats=[*stats[ids["Eric"]], riga("FIN", "Finezza"), riga("FEDE", "Devozione", investiti="12", altro=None)]))
        # Deniel: una Fede riconosciuta dal nome, numeri scritti male
        c.execute(update(chars).where(chars.c.id == ids["Deniel"]).values(
            stats=[*stats[ids["Deniel"]], {"code": "FTH", "name": "Fede", "levelup": float("nan")}]))
    engine.dispose()
    # la trasformazione si riesegue alla sua revisione, dove il JSON c'è ancora (la 0031 poi lo toglie, D107): non
    # aggiunge e non cambia nulla
    rev = ScriptDirectory.from_config(_config()).get_revision("0005").module
    conta = lambda c: [c.scalar(select(func.count()).select_from(Table(t, MetaData(), autoload_with=c)))
                       for t in ("voce", "voce_alias", "voce_flag", "statistica", "pg_statistica")]
    with engine.connect() as c:
        command.upgrade(_config(c), "0005")
    engine.dispose()
    with engine.begin() as c:
        prima = conta(c)
        assert rev.trasforma(c) == {"voci": 0, "righe": 0}
        assert conta(c) == prima
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == []
    with SessionLocal() as db:
        cat = codici(db)
        assert cat["FIN"].voce.nome == "Finesse"  # vale il primo nome; l'altro resta come alias per la ricerca
        assert db.scalars(select(VoceAlias.testo).where(VoceAlias.voce_id == cat["FIN"].voce_id)).all() == ["Finezza"]
        assert catalogo.trova(db, "statistica", "finezza").id == cat["FIN"].voce_id
        flags = catalogo.flag_di(db, [s.voce_id for s in cat.values()])
        # risalendo fino in testa la 0076 dà il flag «autorita» all'AUT (D364)
        assert flags == {cat["LCK"].voce_id: ["fortuna"], cat["FEDE"].voce_id: ["fede"], cat["FTH"].voce_id: ["fede"],
                         cat["AUT"].voce_id: ["autorita"]}
        eric = {r["code"]: r for r in statistiche.righe(db.get(Character, ids["Eric"]))}
        assert eric["FEDE"]["investiti"] == 12 and eric["FEDE"]["altro"] == 0 and eric["FIN"]["name"] == "Finesse"
        lock = statistiche.righe(db.get(Character, ids["Deniel"]))
        assert [r["code"] for r in lock] == ["STR", "DEX", "VIT", "INT", "FTH"]  # l'ordine della scheda
        assert lock[-1]["levelup"] == 0 and lock[-1]["kind"] == "avanzata" and rules.char_fede(lock) == 0
        assert rules.char_fede(list(eric.values())) == 17


def test_revision_on_an_empty_db_creates_the_four_system_stats(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    prepara(url)
    eng = create_engine(url)
    with eng.connect() as c:
        st = Table("statistica", MetaData(), autoload_with=c)
        assert sorted(c.execute(select(st.c.codice, st.c.di_sistema).where(st.c.di_sistema)).all()) \
            == sorted((k, True) for k in rules.BASE_STATS)
    eng.dispose()


def test_revision_stops_on_a_sheet_with_a_duplicated_code(client, master):
    _, chars = _vecchio_db(client, master)
    with engine.begin() as c:
        i, stats = c.execute(select(chars.c.id, chars.c.stats).where(chars.c.name == "Connor")).one()
        c.execute(update(chars).where(chars.c.id == i).values(stats=[*stats, stats[0]]))
    engine.dispose()
    with pytest.raises(RuntimeError, match="STR compare due volte"):
        prepara(config.DATABASE_URL, copia=False)
    assert "statistica" not in inspect(engine).get_table_names() and verifica(engine, schema=False) == []  # niente a metà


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
        assert rows[4]["flags"] == ["fortuna"] and rows[0]["flags"] == []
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
        "name": "Nuovo", "classe_id": id_classe(rules.CLASSES[0]["name"]), "regno_id": id_regno("valeria"),
        "stats": {"STR": 15, "DEX": 15, "VIT": 15, "INT": 15}})
    assert r.status_code == 201, r.text
    c = r.json()
    assert [(s["code"], s["kind"], s["total"]) for s in c["stats"]] == [(k, "base", 15) for k in rules.BASE_STATS]
    with SessionLocal() as db:
        pg = db.get(Character, c["id"])
        with pytest.raises(statistiche.StatisticaNonValida, match="STR non si può rimuovere"):
            statistiche.salva(db, pg, statistiche.righe(pg)[1:])
        assert all(s.di_sistema for s in statistiche.assicura_sistema(db))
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
    assert c["stats"][-1] == {"code": "WIL", "name": "Volontà", "kind": "avanzata", "iniziale": 5, "creazione": 0,
                              "investiti": 0, "levelup": 0, "altro": 2, "titoli": 0, "note": "sbloccata ora",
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
