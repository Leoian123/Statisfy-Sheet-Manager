"""D153–D158: risposte ai punti da rivedere di D145–D152 (docs/migrazione/archivio/D153_D158.md).

- D153: una richiesta che si chiude da sola perché il suo motivo non c'è più è «ritirata» (anche in
  test_d145_d151.py, D150);
- D154: ogni ritorno sotto X chiude la richiesta di specializzazione, anche il Master che abbassa il grado a mano;
  restare a X no;
- D155: il flag «originario» dei dei non c'è più: lo dice l'albero dei domini; la revisione 0048 avanti e indietro;
- D156: dio e dominio si archiviano separati;
- D157: un dio nuovo deriva da «Luce» se c'è e non è archiviata, altrimenti da un'altra radice non archiviata;
- D158: senza il nome del dominio il dio non si salva. Rivista da D466: si salva senza dominio, finché il Master non
  lo scrive."""
import logging

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, inspect, select

from app import dei
from app.db import SessionLocal, engine
from app.models import Dominio
from migrations.runner import _config, prepara, verifica
from app import config
from test_d145_d151 import _grado, _insight, _richieste
from test_d88_d90 import consegna
from test_passo7b import dai as dai_abilita
from test_passo7b import imposta, nuova

pytestmark = pytest.mark.usefixtures("senza_esempi")
C = "/api/catalogo"


def chiedi(client, h, metodo, percorso, atteso, **corpo):
    r = client.request(metodo, percorso, headers=h, json=corpo)
    assert r.status_code == atteso, f"{metodo} {percorso}: {r.status_code} {r.text}"
    return r.json()


def una(lista, **criteri):
    return next(x for x in lista if all(x.get(k) == v for k, v in criteri.items()))


# ================================================================ D153, D154

def test_the_master_lowering_the_grade_below_x_withdraws_the_request(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iid = dai_abilita(client, master, spada, grado=10)["id"]
    [t] = _richieste(iid)
    imposta(client, master, iid, grado=7)
    assert _grado(iid) == 7 and _richieste(iid) == []
    [chiusa] = _richieste(iid, ("ritirata",))
    assert (chiusa.id, chiusa.status, chiusa.esito, chiusa.deciso_da) == (t.id, "ritirata", None, None)  # D153
    assert chiusa.closed_at and "D154" in chiusa.answer
    # tornata a X se ne apre una nuova (D149)
    assert imposta(client, master, iid, grado=10)["richiesta_id"] != t.id
    assert len(_richieste(iid)) == 1


def test_staying_at_x_keeps_the_request_open(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iid = dai_abilita(client, master, spada, grado=10)["id"]
    [t] = _richieste(iid)
    imposta(client, master, iid, pct=40)  # il grado non cambia
    imposta(client, master, iid, grado=10)  # riscritto uguale
    assert _grado(iid) == 10 and [x.id for x in _richieste(iid)] == [t.id]
    # un'altra istanza sotto X non tocca la sua richiesta
    altra = nuova(client, master, "skill", "Lancia")
    lancia = dai_abilita(client, master, altra, grado=3)["id"]
    imposta(client, master, lancia, grado=2)
    assert [x.id for x in _richieste(iid)] == [t.id]


def test_an_undone_insight_still_withdraws_the_request(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=9)["id"]
    consegna(client, master, spada, 9, "Scuola di scherma")
    [t] = _richieste(mia)
    ins = _insight(client, master, mia)
    assert client.post(f"/api/insight/{ins['id']}/annulla", headers=master).status_code == 200
    assert _grado(mia) == 9 and [x.status for x in _richieste(mia, ("ritirata",))] == ["ritirata"]
    assert _richieste(mia, ("ritirata",))[0].id == t.id


# ================================================================ D155

def test_gods_have_no_original_flag_the_domain_tree_says_it(client, master):
    assert "originario" not in {c["name"] for c in inspect(engine).get_columns("dio")}
    m = chiedi(client, master, "GET", f"{C}/magia", 200)
    assert all("originario" not in g for g in m["dei"])
    radici = {g["nome"] for g in m["dei"] if una(m["domini"], id=g["dominio_id"])["genitore_id"] is None}
    assert radici == {"Luxor", "Umbranis"}
    forgia = client.get("/api/forge/meta", headers=master).json()["gods"]
    assert all("origin" not in g for g in forgia)
    assert {g["name"] for g in forgia if g["domain_root"] == g["domain"]} == {"Luxor", "Umbranis"}
    assert all("origin" not in g for g in dei.SEED_DEI)
    chiedi(client, master, "POST", f"{C}/dei", 422, nome="Nessuno", dominio="Vuoto", originario=True)


def _revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0048").module


def test_revision_0048_goes_back_and_forth(client, master, caplog):
    rev = _revisione()
    assert (rev.revision, rev.down_revision) == ("0048", "0047")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    # Solaria staccata da Luce: tornando indietro è originaria anche lei, perché lo dice l'albero
    m = chiedi(client, master, "GET", f"{C}/magia", 200)
    sole = una(m["domini"], nome="Sole")["id"]
    chiedi(client, master, "PATCH", f"{C}/domini/{sole}", 200, genitore_id=None)
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0047")
    dio = Table("dio", MetaData(), autoload_with=engine)
    with engine.connect() as c:
        flag = dict(c.execute(select(dio.c.chiave, dio.c.originario)).all())
    assert {k for k, v in flag.items() if v} == {"luxor", "umbranis", "solaria"} and len(flag) == 8
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0047" and verifica(engine) == []
    assert "l'albero dice lo stesso" in caplog.text
    assert "originario" not in {c["name"] for c in inspect(engine).get_columns("dio")}
    with SessionLocal() as db:
        assert db.get(Dominio, sole).genitore_id is None and len(dei.definizioni(db)) == 8


# ================================================================ D156

def test_god_and_domain_are_archived_separately(client, master):
    m = chiedi(client, master, "GET", f"{C}/magia", 200)
    solaria = una(m["dei"], nome="Solaria")
    sole = solaria["dominio_id"]
    m = chiedi(client, master, "POST", f"{C}/dei/{solaria['id']}/archivia", 200)
    assert una(m["dei"], id=solaria["id"])["archiviata"] and not una(m["domini"], id=sole)["archiviata"]
    m = chiedi(client, master, "POST", f"{C}/domini/{sole}/archivia", 200)
    assert una(m["domini"], id=sole)["archiviata"]
    m = chiedi(client, master, "POST", f"{C}/dei/{solaria['id']}/ripristina", 200)
    assert not una(m["dei"], id=solaria["id"])["archiviata"] and una(m["domini"], id=sole)["archiviata"]
    m = chiedi(client, master, "POST", f"{C}/domini/{sole}/ripristina", 200)
    assert not una(m["domini"], id=sole)["archiviata"]


# ================================================================ D157

def test_a_new_god_derives_from_light_or_else_from_another_root(client, master):
    m = chiedi(client, master, "GET", f"{C}/magia", 200)
    luce, ombra = una(m["domini"], nome="Luce")["id"], una(m["domini"], nome="Ombra")["id"]
    assert m["dominio_di_partenza"] == luce
    m = chiedi(client, master, "POST", f"{C}/dei", 201, nome="Aurora", dominio="Alba")
    assert una(m["domini"], nome="Alba")["genitore_id"] == luce
    # Luce archiviata: la prima radice non archiviata, per id (Ombra)
    m = chiedi(client, master, "POST", f"{C}/domini/{luce}/archivia", 200)
    assert m["dominio_di_partenza"] == ombra
    m = chiedi(client, master, "POST", f"{C}/dei", 201, nome="Nox", dominio="Crepuscolo")
    assert una(m["domini"], nome="Crepuscolo")["genitore_id"] == ombra
    # il Master sceglie un altro genitore
    m = chiedi(client, master, "POST", f"{C}/dei", 201, nome="Fulgor", dominio="Lampo", dominio_genitore_id=luce)
    assert una(m["domini"], nome="Lampo")["genitore_id"] == luce
    # nessuna radice non archiviata: non deriva da nessuno
    with SessionLocal() as db:
        for d in db.scalars(select(Dominio).where(Dominio.genitore_id.is_(None))):
            dei.archivia_dominio(db, d.voce_id)
        assert dei.dominio_di_partenza(db) is None
        g = dei.crea(db, "vuoto", "Vuoto", dominio="Niente")
        assert g.dominio_rif.genitore_id is None
        db.rollback()
    # Luce ripristinata torna la scelta di partenza, anche rinominata (si trova per chiave di Luxor)
    chiedi(client, master, "POST", f"{C}/domini/{luce}/ripristina", 200)
    m = chiedi(client, master, "PATCH", f"{C}/domini/{luce}", 200, nome="Splendore")
    assert m["dominio_di_partenza"] == luce


# ================================================================ D158

def test_without_the_name_of_its_domain_a_god_has_none_until_written(client, master):
    """D466 (rivede D158): senza il nome del dominio il dio si salva senza dominio; nessun nome si inventa. Il Master
    glielo scrive poi, per nome o scegliendone uno di nessuno."""
    domini_prima = len(chiedi(client, master, "GET", f"{C}/magia", 200)["domini"])
    for i, corpo in enumerate(({}, {"dominio": ""}, {"dominio": "   "}, {"dominio": None})):
        m = chiedi(client, master, "POST", f"{C}/dei", 201, nome=f"Senza {i}", **corpo)
        g = una(m["dei"], nome=f"Senza {i}")
        assert (g["dominio_id"], g["dominio"]) == (None, "")
    m = chiedi(client, master, "GET", f"{C}/magia", 200)
    assert len(m["domini"]) == domini_prima
    gid = una(m["dei"], nome="Senza 0")["id"]
    m = chiedi(client, master, "PATCH", f"{C}/dei/{gid}", 200, dominio="Silenzio")
    assert una(m["dei"], id=gid)["dominio"] == "Silenzio"
    assert "ha già il suo dominio" in chiedi(client, master, "PATCH", f"{C}/dei/{gid}", 422, dominio="Altro")["detail"]
    libero = una(chiedi(client, master, "POST", f"{C}/domini", 201, nome="Eco")["domini"], nome="Eco")["id"]
    gid1 = una(m["dei"], nome="Senza 1")["id"]
    m = chiedi(client, master, "PATCH", f"{C}/dei/{gid1}", 200, dominio_id=libero)
    assert una(m["dei"], id=gid1)["dominio"] == "Eco"
    with SessionLocal() as db:
        assert dei.crea(db, "senza", "Senza").dominio_id is None
        db.rollback()
