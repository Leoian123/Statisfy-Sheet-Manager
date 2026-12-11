"""La revisione 0134 (D534): rarità e slot nel catalogo, doppioni e doppi modelli (mappa A001, T5 e T6)."""
import pytest
from alembic import command
from sqlalchemy import MetaData, Table, inspect, select

from app import config, rarita, riferimenti
from app.db import SessionLocal, engine
from app import abilita as AB
from app.models import Creatura, Rarita, Slot, Statistica, Voce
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


# ================================================================ D526: abilità, flag, avvisi

@pytest.mark.revisione
def test_campi_abilita_flag_e_avvisi_avanti_indietro_avanti(client, master, caplog):
    skill = client.post("/api/abilita", headers=master, json={"tipo": "skill", "nome": "Colpo di coda", "potenza_a": 5,
                                                              "livello_lancio": 3}).json()["id"]
    viverna = client.post("/api/catalogo/creature", headers=master, json={"nome": "Viverna grigia", "cavalcabile": True})
    assert viverna.status_code == 201, viverna.text
    vid = viverna.json()["id"]
    opz = client.get("/api/avvisi-combinazione", headers=master).json()
    classe, regno = opz["classi"][0]["id"], opz["regni"][0]["id"]
    razza = next(v["id"] for v in opz["voci"] if v["tipo"] == "razza")
    A = "/api/avvisi-combinazione"
    coppia = client.post(A, headers=master, json={"classe_id": classe, "regno_id": regno, "testo": "coppia"}).json()["id"]
    solo = client.post(A, headers=master, json={"regno_id": regno, "testo": "solo il regno"}).json()["id"]
    client.post(A, headers=master, json={"voci": [classe, razza], "testo": "una razza"})
    sistema = {tab: sorted(r["codice"] for r in righe(tab)) for tab in ("statistica", "risorsa")}
    with caplog.at_level("WARNING", logger="alembic.runtime.migration"):
        indietro()
    assert "potenza_a" in caplog.text and "livello_lancio" in caplog.text and "1 avvisi" in caplog.text
    a = next(r for r in righe("abilita") if r["voce_id"] == skill)
    assert (a["potenza_a"], a["livello_lancio"]) == (None, None)
    assert {r["codice"] for r in righe("statistica") if r["di_sistema"]} == {"STR", "DEX", "VIT", "INT"}
    assert {r["codice"] for r in righe("risorsa") if r["di_sistema"]} == {"HP", "MP", "SP"}
    assert [r["voce_id"] for r in righe("creatura") if r["cavalcabile"]] == [vid]
    assert not [r for r in righe("voce_flag") if r["flag"] in ("di_sistema", "cavalcabile")]
    assert [(r["id"], r["classe_id"], r["regno_id"]) for r in righe("avviso_combinazione")] == \
        [(coppia, classe, regno), (solo, None, regno)]
    avanti()
    assert {tab: sorted(r["codice"] for r in righe(tab)) for tab in sistema} == sistema
    assert len([r for r in righe("voce_flag") if r["flag"] == "di_sistema"]) == 7
    assert [(r["voce_id"], r["altra_id"]) for r in righe("avviso_combinazione")] == [(classe, regno), (regno, None)]
    nuovo = client.post(A, headers=master, json={"classe_id": classe, "testo": "nuovo"}).json()["id"]
    assert nuovo == solo + 2  # gli id già usati non tornano
    c = next(x for x in client.get("/api/catalogo/creature", headers=master).json()["creature"] if x["id"] == vid)
    assert c["cavalcabile"] is True
    with SessionLocal() as db:
        assert set(db.scalars(select(Statistica.codice).where(Statistica.di_sistema))) == {"STR", "DEX", "VIT", "INT"}


def test_cio_che_usa_il_motore_resta_protetto(client, master):
    """D526: il flag «usata dal motore» non si tocca dall'editor e protegge dall'archiviazione."""
    stat = next(s for s in client.get("/api/catalogo/statistiche", headers=master).json()["statistiche"] if s["codice"] == "STR")
    assert stat["di_sistema"] is True and "di_sistema" not in stat["flags"]
    r = client.post(f"/api/catalogo/statistiche/{stat['id']}/archivia", headers=master)
    assert r.status_code == 422 and "non si archivia" in r.text


def test_i_campi_di_un_abilita_valgono_per_ogni_sottotipo(client, master):
    """D526: un'attiva con una sfera, un livello di lancio e la potenza della Fede."""
    cat = client.get("/api/abilita", headers=master).json()
    vis = next(s["id"] for s in cat["sfere"] if s["codice"] == "Vis")
    r = client.post("/api/abilita", headers=master, json={
        "tipo": "attiva", "nome": "Onda runica", "sfere": [vis], "livello_lancio": 2, "potenza_a": 10, "potenza_b": 1,
        "mech": None})
    assert r.status_code == 201, r.text
    d = next(x for x in r.json()["abilita"] if x["nome"] == "Onda runica")
    assert [s["codice"] for s in d["sfere"]] == ["Vis"] and len(d["tipi_danno"]) == 1
    with SessionLocal() as db:
        a = AB.per_id(db, d["id"])
        assert AB.potenza(a, 5)["valore"] == 15
