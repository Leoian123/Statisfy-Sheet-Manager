"""D519: i tipi di legame della mappa come voci del catalogo (revisione 0129; mappa A001, tema T3). La conversione dei
dati di prima (scelta dell'utente, 10/12): ogni tipo, di partenza o aggiunto, rinominato, nascosto o riordinato,
diventa una voce, e legami e segreti prendono il suo id."""
from alembic import command
import pytest
from sqlalchemy import MetaData, Table, insert, select, update

from app import config
from app import tipi_legame as TL
from app.db import SessionLocal, engine
from app.models import Legame, SegretoLegame, TipoLegame, Voce
from conftest import revisione, tipo_legame
from migrations.runner import _config, prepara, verifica

L, U = "/api/legami", "/api/legami/impostazioni"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def test_i_tipi_di_partenza_sono_voci_del_catalogo(client, master):
    m = _ok(client.get(L, headers=master))
    nomi = [n for n, _ in revisione("0129").BASE.values()]
    assert [t["nome"] for t in m["tipi"]] == nomi
    with SessionLocal() as db:
        for t in m["tipi"]:
            v = db.get(Voce, t["id"])
            assert v.tipo == TL.TIPO and db.get(TipoLegame, t["id"]).tono == t["tono"]
    assert [t["tono"] for t in m["toni"]] == list(TL.TONI)


@pytest.mark.revisione
def test_revisione_0129_converte_e_torna_indietro(client, master):
    pg = [c["id"] for c in _ok(client.get("/api/characters", headers=master))][:2]
    compare = next(t for t in _ok(client.post(f"{U}/tipi", json={"nome": "Compare", "tono": "teso"}, headers=master),
                                  201)["tipi"] if t["nome"] == "Compare")["id"]
    l1 = _ok(client.post(L, json={"tipo_id": compare, "da": f"pg:{pg[0]}", "a": f"pg:{pg[1]}"}, headers=master), 201)["id"]
    l2 = _ok(client.post(L, json={"tipo_id": tipo_legame("amicizia"), "da": f"pg:{pg[1]}", "a": f"pg:{pg[0]}"},
                         headers=master), 201)["id"]
    s2 = _ok(client.post(f"{L}/segreti", json={"legame_id": l2, "tipo_id": tipo_legame("rivalita")}, headers=master),
             201)["id"]
    _ok(client.patch(f"{U}/tipi/{compare}", json={"archiviata": True}, headers=master))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0128")
    with engine.begin() as conn:
        leg = Table("legami", MetaData(), autoload_with=conn)
        seg = Table("segreti_legami", MetaData(), autoload_with=conn)
        imp = Table("legami_impostazioni", MetaData(), autoload_with=conn)
        voce = Table("voce", MetaData(), autoload_with=conn)
        assert conn.scalar(select(leg.c.tipo).where(leg.c.id == l2)) == "amicizia"
        assert conn.scalar(select(seg.c.tipo).where(seg.c.id == s2)) == "rivalita"
        k = conn.scalar(select(leg.c.tipo).where(leg.c.id == l1))
        tipi = conn.scalar(select(imp.c.tipi))
        assert {"key": k, "label": "Compare", "tono": "teso", "nascosto": True} in tipi
        assert not conn.scalar(select(voce.c.id).where(voce.c.tipo == TL.TIPO))
        # il programma di prima: il Master rinomina «Amicizia», e un legame ha una chiave che nessun elenco conosce
        for t in tipi:
            if t["key"] == "amicizia":
                t["label"] = "Amico fidato"
        conn.execute(update(imp).values(tipi=tipi))
        l3 = conn.execute(insert(leg).values(char_id=None, autore_id=1, da=f"pg:{pg[0]}", a=f"pg:{pg[1]}", tipo="zio",
                                             nota="", reciproco=False, created_at="", updated_at="", version=1)
                          ).inserted_primary_key[0]
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0128"
    assert verifica(engine) == []
    with SessionLocal() as db:
        nome = lambda lid: db.get(Voce, db.get(Legame, lid).tipo_id).nome  # noqa: E731
        assert (nome(l1), nome(l2), nome(l3)) == ("Compare", "Amico fidato", "zio")
        assert db.get(Voce, db.get(Legame, l1).tipo_id).stato == "archiviata"
        assert db.get(Voce, db.get(SegretoLegame, s2).tipo_id).nome == "Rivalità"
        t = TL.tipi(db)
        assert [x["nome"] for x in t.values()][:3] == ["Famiglia", "Amore", "Amico fidato"]
        assert t[db.get(Legame, l1).tipo_id]["tono"] == "teso"
