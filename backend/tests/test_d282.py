"""D282: anche un PNG può avere titoli e classi, come già devozioni e talenti (revisione 0066; scelte tecniche
3937–3949).
- il Master dà e toglie a un PNG un titolo e una classe (`/api/titoli/png/{id}`, `/api/classi/png/{id}`), con la
  risposta del PNG (`npc`: titoli, classi, devozioni) e le note;
- un titolo unico resta unico fra PG e PNG insieme (lo ferma il servizio, e comunque il database);
- il motore legge titoli e classi di un PNG come per un PG: le statistiche che danno e ciò che concedono;
- la revisione 0066 avanti e indietro, con il registro."""
import logging

import pytest
from alembic import command
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from app import concessioni as CN
from app import config
from app import modificatori as MOD
from app.db import SessionLocal, engine
from app.models import Npc, PgTitolo
from migrations.runner import _config, prepara, verifica
from test_passo7b import conosciute, npc_id, nuova
from test_passo8 import stat_id

KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _titolo(client, master, nome, **campi) -> int:
    r = _ok(client.post("/api/titoli", json={"nome": nome, **campi}, headers=master), 201)
    return next(t["id"] for t in r["titoli"] if t["nome"] == nome)


def _classe(client, master, nome, **campi) -> int:
    r = _ok(client.post("/api/classi", json={"nome": nome, **campi}, headers=master), 201)
    return next(k["id"] for k in r["classi"] if k["nome"] == nome)


def _mods_di(nid: int, fonte_id: int) -> list[tuple[int, float]]:
    with SessionLocal() as db:
        return sorted((m["statistica_id"], m["valore"]) for m in MOD.del_portatore(db, db.get(Npc, nid))
                      if m["origine"].get("fonte_id") == fonte_id)


def test_d282_un_png_riceve_un_titolo_e_ne_ha_le_statistiche(client, master, p1):
    nid, s_str = npc_id(), stat_id(client, master, "STR")
    tid = _titolo(client, master, "Custode del ponte", statistiche=[{"statistica_id": s_str, "valore": 4,
                                                                     "vincolata": True}])
    out = _ok(client.post(f"/api/titoli/png/{nid}", json={"titolo_id": tid}, headers=master), 201)
    assert [t["nome"] for t in out["npc"]["titoli"]] == ["Custode del ponte"] and "note" in out
    assert _mods_di(nid, tid) == [(s_str, 4.0)]  # il motore lo legge come per un PG
    cat = _ok(client.get("/api/titoli", headers=master))["titoli"]
    assert next(t for t in cat if t["id"] == tid)["possessori"] == [{"tipo": "png", "id": nid,
                                                                    "nome": out["npc"]["name"]}]
    # di nuovo: già lo ha; il giocatore no
    _ok(client.post(f"/api/titoli/png/{nid}", json={"titolo_id": tid}, headers=master), 422)
    assert client.post(f"/api/titoli/png/{nid}", json={"titolo_id": tid}, headers=p1).status_code == 403
    out = _ok(client.delete(f"/api/titoli/png/{nid}/{tid}", headers=master))
    assert out["npc"]["titoli"] == [] and _mods_di(nid, tid) == []
    _ok(client.delete(f"/api/titoli/png/{nid}/{tid}", headers=master), 422)


def test_d282_un_titolo_unico_resta_unico_fra_pg_e_png(client, master):
    nid = npc_id()
    tid = _titolo(client, master, "Il Primo", unico=True)
    _ok(client.post(f"/api/titoli/png/{nid}", json={"titolo_id": tid}, headers=master), 201)
    r = client.post(f"/api/titoli/pg/{KELVIN}", json={"titolo_id": tid}, headers=master)
    assert r.status_code == 422 and "unico" in r.json()["detail"]
    _ok(client.delete(f"/api/titoli/png/{nid}/{tid}", headers=master))
    _ok(client.post(f"/api/titoli/pg/{KELVIN}", json={"titolo_id": tid}, headers=master), 201)
    r = client.post(f"/api/titoli/png/{nid}", json={"titolo_id": tid}, headers=master)
    assert r.status_code == 422 and "Kelvin" in r.json()["detail"]
    # anche il database: una seconda riga unica, di un PNG, non entra
    with SessionLocal() as db:
        db.add(PgTitolo(npc_id=nid, titolo_id=tid, unico_blocco=tid))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
        db.add(PgTitolo(pg_id=KELVIN, npc_id=nid, titolo_id=tid))  # un portatore solo
        with pytest.raises(IntegrityError):
            db.flush()


def test_d282_un_png_riceve_una_classe_come_un_pg(client, master):
    nid, s_vit = npc_id(), stat_id(client, master, "VIT")
    guardia = nuova(client, master, "skill", "Guardia del ponte")
    madre = _classe(client, master, "Sentinella", statistiche=[{"statistica_id": s_vit, "valore": 3, "vincolata": True}],
                    concessioni=[{"oggetto_id": guardia, "vincolata": True}])
    figlia = _classe(client, master, "Sentinella anziana", parent_id=madre)
    out = _ok(client.post(f"/api/classi/png/{nid}", json={"classe_id": figlia}, headers=master), 201)
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        livello = n.level
        # la specializzazione eredita le vincolate della madre (D80), come per un PG
        assert {f["voce_id"] for f in CN.vincolanti(db, n) if f["tipo"] == "classe"} == {madre, figlia}
    k = out["npc"]["classi"]
    assert [(x["nome"], x["attuale"], x["livello_ottenuta"]) for x in k] == [("Sentinella anziana", True, livello)]
    assert _mods_di(nid, madre) == [(s_vit, 3.0)]
    assert [a["abilita_id"] for a in conosciute(client, master, "npc", nid) if a["abilita_id"] == guardia] == [guardia]
    out = _ok(client.patch(f"/api/classi/png/{nid}/{figlia}", json={"livello": 7}, headers=master))
    assert out["npc"]["classi"][0]["livello_ottenuta"] == 7
    out = _ok(client.delete(f"/api/classi/png/{nid}/{figlia}", headers=master))
    assert out["npc"]["classi"] == [] and _mods_di(nid, madre) == []
    assert not [a for a in conosciute(client, master, "npc", nid) if a["abilita_id"] == guardia]
    # i nomi delle classi attuali degli elenchi dei PG non confondono un PNG con un PG con lo stesso id
    _ok(client.post(f"/api/classi/png/{nid}", json={"nome": "Mercante"}, headers=master), 201)
    with SessionLocal() as db:
        from app import classi
        assert classi.nomi_attuali(db).get(nid) != "Mercante"
        assert classi.nome_attuale(db, db.get(Npc, nid)) == "Mercante"


# ---------------------------------------------------------------- la revisione 0066

@pytest.mark.revisione
def test_revisione_0066_avanti_e_indietro(client, master, caplog):
    nid = npc_id()
    tid = _titolo(client, master, "Di un PNG")
    _ok(client.post(f"/api/titoli/png/{nid}", json={"titolo_id": tid}, headers=master), 201)
    _ok(client.post(f"/api/classi/png/{nid}", json={"nome": "Oste"}, headers=master), 201)
    _ok(client.post(f"/api/titoli/pg/{KELVIN}", json={"titolo_id": tid}, headers=master), 201)
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0065")
    assert "1 titoli dei PNG si perdono" in caplog.text and "1 classi dei PNG si perdono" in caplog.text
    with engine.connect() as conn:
        for tab in ("pg_titolo", "pg_classe"):
            cols = {c["name"]: c for c in inspect(conn).get_columns(tab)}
            assert "npc_id" not in cols and not cols["pg_id"]["nullable"]
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0065"
    assert verifica(engine) == []
    with SessionLocal() as db:  # il titolo del PG è rimasto; quello del PNG no
        assert [(r.pg_id, r.npc_id) for r in db.scalars(select(PgTitolo).where(PgTitolo.titolo_id == tid))] == [
            (KELVIN, None)]
    _ok(client.post(f"/api/titoli/png/{nid}", json={"titolo_id": tid}, headers=master), 201)
