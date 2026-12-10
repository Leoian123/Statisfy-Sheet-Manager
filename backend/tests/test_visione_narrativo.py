"""La visione del narrativo (D354 passo 4, D373; app/visione.py, revisione 0083): legami, segreti, missioni e
relazioni fra regni sono dati della visione, sì/no. Il Master li rivela o li nega con una riga (anche a
un'organizzazione); chi ne è parte e il grado di partenza li dice il modulo del dato; si guarda con un PG, niente
unione (D371)."""
import logging

import pytest
from alembic import command
from sqlalchemy import MetaData, Table, insert, inspect, select, update

from app import config
from app import visione as V
from app.db import SessionLocal, engine
from app.models import Character, Legame, Missione, RegnoRelazione, SegretoLegame, User, Visione
from conftest import id_gruppo, id_regno, login, tipo_legame
from migrations.runner import _config, prepara, verifica

KELVIN, ERIC = 1, 2
M, R, L = "/api/missioni", "/api/regni", "/api/legami"

pytestmark = pytest.mark.usefixtures("client")  # il database dei test, con il seme


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _npc(client, master) -> int:
    return client.get("/api/npcs", headers=master).json()[0]["id"]


def _missione(client, master, **kw) -> dict:
    return _ok(client.post(M, json={"titolo": "Prova", "rarita": "comune", **kw}, headers=master), 201)


def test_legame_e_segreto_sono_visioni(client, master, p1, p2):
    n = _npc(client, master)
    lid = _ok(client.post(L, json={"tipo_id": tipo_legame("amicizia"), "da": f"png:{n}", "a": f"pg:{KELVIN}", "visibilita": "alcuni",
                                   "visibile_a": [ERIC]}, headers=master), 201)["id"]
    sid = _ok(client.post(f"{L}/segreti", json={"legame_id": lid, "nota": "vero", "rivelato_a": [ERIC]},
                          headers=master), 201)["id"]
    with SessionLocal() as db:
        righe = {(r.pg_id, r.di_legame_id, r.di_segreto_id, r.grado) for r in db.scalars(select(Visione))}
        assert {(ERIC, lid, None, V.ESATTO), (ERIC, None, sid, V.ESATTO)} <= righe
        e, k, l = db.get(Character, ERIC), db.get(Character, KELVIN), db.get(Legame, lid)
        assert V.grado(db, e, l) == V.ESATTO and V.grado(db, k, l) == V.NULLA
        assert V.spiega(db, e, l)["fonti"][0]["fonte"] == "master"
    # «nessuno» toglie le righe; il Master lo rivela a un'organizzazione con la visione: i membri lo vedono (D371)
    _ok(client.patch(f"{L}/{lid}", json={"visibilita": "nessuno"}, headers=master))
    assert client.get(f"{L}?char_id={ERIC}", headers=p2).json()["legami"] == []
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "organizzazione", "id": id_gruppo()},
                                         "dato": {"tipo": "legame", "id": lid}, "grado": V.ESATTO}, headers=master))
    assert [x["id"] for x in client.get(f"{L}?char_id={KELVIN}", headers=p1).json()["legami"]] == [lid]
    # il narrativo è sì/no
    r = client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN}, "dato": {"tipo": "legame", "id": lid},
                                         "grado": V.MINIMO}, headers=master)
    assert r.status_code == 422
    # sparito il legame, spariscono le sue visioni
    assert client.delete(f"{L}/{lid}", headers=master).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(Visione).where((Visione.di_legame_id == lid) | (Visione.di_segreto_id == sid))) is None


def test_l_autore_ne_e_parte(client, p1):
    altro = _ok(client.post(L, json={"tipo_id": tipo_legame("amicizia"), "char_id": KELVIN, "da": f"pg:{KELVIN}", "a": f"pg:{ERIC}"},
                            headers=p1), 201)["id"]
    with SessionLocal() as db:
        k, e, l = db.get(Character, KELVIN), db.get(Character, ERIC), db.get(Legame, altro)
        assert V.spiega(db, k, l)["fonti"][0]["fonte"] == "parte" and V.grado(db, e, l) == V.NULLA


def test_missioni_conoscenza_nella_visione(client, master, p1):
    m = _missione(client, master, pubblica=True)
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": KELVIN, "missione_id": m["id"], "conosce": False}, headers=master))
    with SessionLocal() as db:
        r = db.scalar(select(Visione).where(Visione.di_missione_id == m["id"]))
        assert (r.pg_id, r.grado, r.fonte) == (KELVIN, V.NULLA, V.MASTER)
        k, e, x = db.get(Character, KELVIN), db.get(Character, ERIC), db.get(Missione, m["id"])
        assert V.grado(db, k, x) == V.NULLA  # «tutti tranne lui»
        assert V.grado(db, e, x) == V.ESATTO and V.spiega(db, e, x)["fonti"][0]["fonte"] == "parte"  # pubblica
    assert all(x["id"] != m["id"] for x in _ok(client.get(M, headers=p1))["missioni"])
    riga = next(x for x in _ok(client.get(f"{M}/{m['id']}", headers=master))["conoscenza"])
    assert (riga["pg"]["id"], riga["conosce"]) == (KELVIN, False)
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": KELVIN, "missione_id": m["id"], "conosce": None}, headers=master))
    assert any(x["id"] == m["id"] for x in _ok(client.get(M, headers=p1))["missioni"])


def test_si_guarda_con_un_pg_niente_unione(client, master):
    m = _missione(client, master)
    with SessionLocal() as db:  # giocatore1 gioca anche il PG 3, che conosce la missione
        g1 = db.scalar(select(User.id).where(User.username == "giocatore1"))
        db.execute(update(Character).where(Character.id == 3).values(owner_id=g1))
        db.commit()
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": 3, "missione_id": m["id"], "conosce": True}, headers=master))
    p1 = login(client, "giocatore1")
    assert all(x["id"] != m["id"] for x in _ok(client.get(M, headers=p1))["missioni"])  # guarda Kelvin, il primo
    assert client.get(f"{M}/{m['id']}", headers=p1).status_code == 404
    assert any(x["id"] == m["id"] for x in _ok(client.get(f"{M}?pg_id=3", headers=p1))["missioni"])
    assert _ok(client.get(f"{M}/{m['id']}?pg_id=3", headers=p1))["id"] == m["id"]


def test_relazioni_fra_regni_per_pg(client, master, p1):
    v, my = id_regno("valeria"), id_regno("mysteria")
    tipo = next(x["id"] for x in _ok(client.get(f"{R}/pezzi", headers=master))["tipo_relazione"] if x["nome"] == "Alleanza")
    segreta = _ok(client.post(f"{R}/{v}/relazioni", json={"altro_id": my, "tipo_id": tipo, "pubblica": False},
                              headers=master), 201)["id"]
    pub = lambda h, q="": {r["id"] for r in _ok(client.get(f"{R}/pubblici/{v}{q}", headers=h))["relazioni"]}
    assert segreta not in pub(p1)
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                         "dato": {"tipo": "relazione", "id": segreta}, "grado": V.ESATTO}, headers=master))
    assert segreta in pub(p1) and segreta in pub(p1, f"?pg_id={KELVIN}")
    assert client.get(f"{R}/pubblici/{v}?pg_id={ERIC}", headers=p1).status_code == 404  # non è un suo PG
    assert segreta not in pub(master) and segreta in pub(master, f"?pg_id={KELVIN}")  # il Master guarda come Kelvin
    assert any(segreta in {r["id"] for r in x["relazioni"]} for x in _ok(client.get(f"{R}/pubblici", headers=p1)))
    with SessionLocal() as db:
        x = db.get(RegnoRelazione, segreta)
        x.pubblica = True
        db.commit()
        e = db.get(Character, ERIC)
        assert V.spiega(db, e, x)["fonti"][0]["fonte"] == "partenza" and V.grado(db, e, x) == V.ESATTO
        V.rivela(db, e, x, "", V.NULLA)  # una pubblica, negata a lui
        assert V.grado(db, e, x) == V.NULLA
        db.rollback()


def test_revisione_0083_avanti_e_indietro(client, master, caplog):
    n = _npc(client, master)
    lid = _ok(client.post(L, json={"tipo_id": tipo_legame("amicizia"), "da": f"png:{n}", "a": f"pg:{KELVIN}", "visibilita": "alcuni",
                                   "visibile_a": [ERIC]}, headers=master), 201)["id"]
    sid = _ok(client.post(f"{L}/segreti", json={"legame_id": lid, "nota": "vero", "rivelato_a": [KELVIN]},
                          headers=master), 201)["id"]
    m = _missione(client, master)
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": KELVIN, "missione_id": m["id"], "conosce": False}, headers=master))
    _ok(client.put(f"{M}/conoscenza", json={"gruppo_id": id_gruppo(), "missione_id": m["id"], "conosce": True},
                   headers=master))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0082")
    with engine.begin() as conn:
        assert "missione_conoscenza" in inspect(conn).get_table_names()
        leg = Table("legami", MetaData(), autoload_with=conn)
        seg = Table("segreti_legami", MetaData(), autoload_with=conn)
        mc = Table("missione_conoscenza", MetaData(), autoload_with=conn)
        assert conn.execute(select(leg.c.visibilita, leg.c.visibile_a).where(leg.c.id == lid)).one() == ("alcuni", [ERIC])
        assert conn.scalar(select(seg.c.rivelato_a).where(seg.c.id == sid)) == [KELVIN]
        assert {(r.pg_id, r.regno_id, r.conosce) for r in conn.execute(select(mc).where(mc.c.missione_id == m["id"]))} == {(KELVIN, None, False),
                                                                                       (None, id_gruppo(), True)}
        # il programma di prima scrive un'altra rivelazione, anche con un id che non c'è più
        conn.execute(update(leg).where(leg.c.id == lid).values(visibile_a=[ERIC, KELVIN, 999]))
        conn.execute(insert(mc).values(pg_id=ERIC, missione_id=m["id"], conosce=True))
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0082"
    assert verifica(engine) == []
    with engine.connect() as conn:
        t = set(inspect(conn).get_table_names())
        assert "missione_conoscenza" not in t
        assert not {"visibilita", "visibile_a"} & {c["name"] for c in inspect(conn).get_columns("legami")}
    with SessionLocal() as db:
        righe = {(r.pg_id, r.regno_id, r.di_legame_id, r.di_segreto_id, r.di_missione_id, r.grado)
                 for r in db.scalars(select(Visione))}
        assert righe >= {(ERIC, None, lid, None, None, V.ESATTO), (KELVIN, None, lid, None, None, V.ESATTO),
                         (KELVIN, None, None, sid, None, V.ESATTO), (KELVIN, None, None, None, m["id"], V.NULLA),
                         (None, id_gruppo(), None, None, m["id"], V.ESATTO), (ERIC, None, None, None, m["id"], V.ESATTO)}
        assert db.get(SegretoLegame, sid) is not None
