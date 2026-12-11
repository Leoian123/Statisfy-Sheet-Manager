"""La revisione 0134 (D534): rarità e slot nel catalogo, doppioni e doppi modelli (mappa A001, T5 e T6)."""
import pytest
from alembic import command
from sqlalchemy import MetaData, Table, inspect, select

from app import config, rarita, riferimenti
from app.db import SessionLocal, engine
from app.models import Creatura, Rarita, Slot, Voce
from migrations.runner import _config, prepara, verifica

PRIMA = "0132"


def indietro() -> None:
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), PRIMA)
    engine.dispose()


def avanti() -> None:
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == PRIMA
    assert verifica(engine) == []


def righe(nome: str) -> list[dict]:
    with engine.connect() as conn:
        t = Table(nome, MetaData(), autoload_with=conn, resolve_fks=False)
        return [dict(r) for r in conn.execute(select(t)).mappings()]


# ================================================================ rarità e slot

@pytest.mark.revisione
def test_rarita_e_slot_avanti_indietro_avanti(client, master, caplog):
    with SessionLocal() as db:
        rarita.imposta(db, "arcano", {"nome": "Arcano", "ordine": 9, "arma_base_min": 1, "molt_creatura": 729})
        db.commit()
    r = client.post("/api/catalogo/voci", headers=master, json={
        "tipo": "oggetto", "nome": "Lancia arcana", "rarita": "arcano",
        "slot": [["manoPrincipale", "manoSecondaria"], ["manoPrincipale"]]})
    assert r.status_code == 201, r.text
    oid = r.json()["id"]
    client.post("/api/catalogo/voci", headers=master, json={"tipo": "slot", "nome": "Coda"})
    client.post("/api/catalogo/voci", headers=master, json={"tipo": "oggetto", "nome": "Anello di coda", "slot": [["coda"]]})
    with SessionLocal() as db:
        prima = {c.voce_id: c.rarita for c in db.scalars(select(Creatura))}
        chiavi = [(x.chiave, x.nome, x.ordine, x.molt_creatura) for x in db.scalars(select(Rarita).order_by(Rarita.ordine))]
    slot_prima = len(righe("oggetto_slot"))
    with caplog.at_level("WARNING", logger="alembic.runtime.migration"):
        indietro()
    assert "slot aggiunto dal Master" in caplog.text
    per_id = {r["id"]: r for r in righe("rarita")}
    assert {r["voce_id"]: per_id[r["rarita_id"]]["chiave"] if r["rarita_id"] else None for r in righe("creatura")} == prima
    assert per_id[next(o for o in righe("oggetto") if o["voce_id"] == oid)["rarita_id"]]["nome"] == "Arcano"
    assert {(r["alternativa"], r["slot"]) for r in righe("oggetto_slot") if r["oggetto_id"] == oid} == \
        {(1, "manoPrincipale"), (1, "manoSecondaria"), (2, "manoPrincipale")}
    assert len(righe("oggetto_slot")) == slot_prima - 1
    assert not [v for v in righe("voce") if v["tipo"] in ("rarita", "slot")]
    avanti()
    with SessionLocal() as db:
        assert {c.voce_id: c.rarita for c in db.scalars(select(Creatura))} == prima
        assert [(x.chiave, x.nome, x.ordine, x.molt_creatura)
                for x in db.scalars(select(Rarita).order_by(Rarita.ordine))] == chiavi
        assert db.get(Voce, riferimenti.rarita(db, "arcano")).tipo == "rarita"
        assert [x.chiave for x in db.scalars(select(Slot).order_by(Slot.ordine))][:2] == ["testa", "collo"]
    with engine.connect() as conn:
        fk = [f for f in inspect(conn).get_foreign_keys("missione") if f["constrained_columns"] == ["rarita_id"]]
        assert fk[0]["referred_columns"] == ["voce_id"]
        assert conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall() == []
    o = next(x for x in client.get("/api/catalogo/oggetti", headers=master).json()["oggetti"] if x["id"] == oid)
    assert o["slot"] == [["manoPrincipale", "manoSecondaria"], ["manoPrincipale"]] and o["rarita"] == "arcano"
