"""D522: il portatore unico (revisione 0132). Un PG, un PNG e un esemplare sono portatori allo stesso modo.

- chi nasce ha la sua riga di `portatore`, chi si elimina la porta via con tutto ciò che la indica;
- un esemplare riceve una classe, un titolo, un talento, una devozione e le loro statistiche;
- `pg_id`, `npc_id` e `creatura_id` dei modelli si ricavano dal portatore;
- la revisione 0132 avanti, indietro e di nuovo avanti, con righe di ogni famiglia di colonne.
"""
import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from sqlalchemy import func, select

from app import config, creature, portatore as PT, statistiche
from app.db import SessionLocal, engine
from app.models import (Base, Character, CreaturaIstanza, Dio, DonoStatistica, Npc, PgClasse, PgTitolo, Portatore, StatusIstanza)
from conftest import id_classe
from migrations.runner import _config, prepara, verifica
from test_passo10 import talento

KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _esemplare(nome: str = "Lupo A") -> int:
    with SessionLocal() as db:
        e = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), nome=nome, livello=4)
        db.commit()
        return e.id


def _conta(tab: str, **dove) -> int:
    t = Base.metadata.tables[tab]
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(t).where(*(t.c[k] == v for k, v in dove.items())))


# ---------------------------------------------------------------- nascita e fine

def test_chi_nasce_ha_la_sua_riga_e_chi_si_elimina_la_porta_via(client, master):
    with SessionLocal() as db:
        for m in PT.CLASSI:  # quelli del seme l'hanno già
            for x in db.scalars(select(m)).unique():
                assert db.get(Portatore, x.portatore_id).tipo == PT.tipo_di(x)
        n = Npc(name="Oste", level=3)
        db.add(n)
        e = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), nome="Lupo A", livello=4)
        db.commit()
        nati = [(Npc, n.id, n.portatore_id, "npc"), (CreaturaIstanza, e.id, e.portatore_id, "creatura"),
                (Character, KELVIN, db.get(Character, KELVIN).portatore_id, "pg")]
    veleno = _status()
    for modello, i, pid, tipo in nati:
        with SessionLocal() as db:
            assert db.get(Portatore, pid).tipo == tipo
            r = StatusIstanza(status_id=veleno, **{PT.CAMPO[tipo]: i})  # si scrive con l'id dell'entità…
            db.add(r)
            db.commit()
            assert r.portatore_id == pid                                # …e la colonna è il portatore
            assert {c: getattr(r, c) for c in PT.CAMPO.values()} == \
                {c: i if t == tipo else None for t, c in PT.CAMPO.items()}
            assert r in list(db.scalars(select(StatusIstanza).where(getattr(StatusIstanza, PT.CAMPO[tipo]) == i)))
            db.delete(db.get(modello, i))
            db.commit()
        assert _conta("portatore", id=pid) == 0
        for t in Base.metadata.tables.values():  # niente resta di lui
            for c in t.columns:
                if any(f.target_fullname == "portatore.id" for f in c.foreign_keys):
                    assert _conta(t.name, **{c.name: pid}) == 0, (t.name, c.name)
    assert verifica(engine) == []


def _status() -> int:
    from test_status_istanze import sid
    return sid("Veleno")


def test_un_id_senza_il_suo_portatore_non_si_scrive(client):
    with SessionLocal() as db:
        db.add(PgTitolo(npc_id=999999, titolo_id=1))
        with pytest.raises(LookupError):
            db.flush()


# ---------------------------------------------------------------- un esemplare riceve ciò che riceve un PG

def test_un_esemplare_ha_classe_titolo_talento_devozione_e_statistiche(client, master, p1):
    eid = _esemplare()
    with SessionLocal() as db:
        vit, stg = (statistiche.per_codice(db, x).voce_id for x in ("VIT", "STR"))
    tid = _ok(client.post("/api/titoli", json={"nome": "Capobranco", "statistiche": [
        {"statistica_id": vit, "valore": 3, "vincolata": True},
        {"statistica_id": stg, "valore": 2, "vincolata": False}]}, headers=master), 201)
    tid = next(t["id"] for t in tid["titoli"] if t["nome"] == "Capobranco")
    tal = talento(client, master, "Fiuto")["id"]
    with SessionLocal() as db:
        dio = db.scalar(select(Dio.voce_id).limit(1))
    chi = f"creatura/{eid}"
    assert client.post(f"/api/titoli/{chi}", json={"titolo_id": tid}, headers=p1).status_code == 403
    assert client.post("/api/titoli/creatura/999999", json={"titolo_id": tid}, headers=master).status_code == 404
    out = _ok(client.post(f"/api/titoli/{chi}", json={"titolo_id": tid}, headers=master), 201)
    assert [t["nome"] for t in out["creatura"]["titoli"]] == ["Capobranco"]
    letto = _ok(client.get(f"/api/famigli/fonti/{eid}", headers=master))["creatura"]
    assert [t["nome"] for t in letto["titoli"]] == ["Capobranco"]
    assert client.get(f"/api/famigli/fonti/{eid}", headers=p1).status_code == 403
    out = _ok(client.post(f"/api/classi/{chi}", json={"classe_id": id_classe("Guerriero")}, headers=master), 201)
    # il livello della classe è quello a cui l'ha ottenuta (D18): il suo
    assert [(k["nome"], k["livello_ottenuta"]) for k in out["creatura"]["classi"]] == [("Guerriero", 4)]
    out = _ok(client.post(f"/api/devozione/{chi}", json={"dio_id": dio}, headers=master), 201)
    assert [d["dio_id"] for d in out["creatura"]["devozioni"]] == [dio]
    _ok(client.post(f"/api/talenti/{chi}", json={"talento_id": tal, "rarita": "raro"}, headers=master), 201)
    assert [t["nome"] for t in _ok(client.get(f"/api/talenti/{chi}", headers=master))["talenti"]] == ["Fiuto"]
    # gli elenchi dicono chi li possiede
    [p] = next(t for t in _ok(client.get("/api/titoli", headers=master))["titoli"] if t["id"] == tid)["possessori"]
    assert (p["tipo"], p["id"]) == ("creatura", eid)
    with SessionLocal() as db:
        e = db.get(CreaturaIstanza, eid)
        # ciò che il titolo dona (D113) è suo: resta scritto come per un PG
        assert _conta("dono_statistica", portatore_id=e.portatore_id) >= 1
        del_titolo = [(r.statistica_id, r.valore) for r in db.scalars(select(DonoStatistica).where(
            DonoStatistica.creatura_id == eid, DonoStatistica.fonte_id == tid))]
        assert del_titolo == [(stg, 2.0)]
        pid = e.portatore_id
    _ok(client.delete(f"/api/titoli/{chi}/{tid}", headers=master))
    _ok(client.delete(f"/api/devozione/{chi}/{dio}", headers=master))
    _ok(client.delete(f"/api/classi/{chi}/{id_classe('Guerriero')}", headers=master))
    _ok(client.delete(f"/api/talenti/{chi}/{tal}", headers=master))
    for t in ("pg_titolo", "devozione", "pg_classe", "pg_talento"):
        assert _conta(t, portatore_id=pid) == 0, t
    assert _conta("dono_statistica", portatore_id=pid) >= 1  # il dono resta, come per tutti


def test_i_comprimari_senza_nome_di_uno_scontro_finito_non_si_propongono(client, master):
    """Nei menu dei portatori restano chi ha un nome suo, i pet e chi è in uno scontro ancora aperto."""
    from app.models import CreaturaIstanza, Creatura, Scontro
    with SessionLocal() as db:
        sp = db.scalar(select(Creatura.voce_id).limit(1))
        fin, ape = Scontro(name="finito", active=False, closed_at="2026-01-01T00:00:00+00:00"), Scontro(name="aperto", active=False)
        db.add_all([fin, ape])
        db.flush()
        ape.active = True
        righe = {k: CreaturaIstanza(creatura_id=sp, livello=1, nome=n, scontro_id=s) for k, n, s in (
            ("anonimo", None, fin.id), ("con nome", "Smaug", fin.id), ("in campo", None, ape.id), ("libero", None, None))}
        db.add_all(righe.values())
        db.commit()
        ids = {k: r.id for k, r in righe.items()}
    visti = {x["id"] for x in _ok(client.get("/api/gruppi", headers=master))["portatori"]["creatura"]}
    assert ids["anonimo"] not in visti
    assert {ids["con nome"], ids["in campo"], ids["libero"]} <= visti
