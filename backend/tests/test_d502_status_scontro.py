"""D502, il lato del Master: dal segnalino di un combattente il Master mette uno status
(`POST /api/scontri/{sid}/combattenti/{cid}/status`), con le stesse regole di `/api/status`; lo scontro si rilegge,
la versione avanza e il registro lo dice. Chi non è un portatore salvato non può riceverlo da qui."""
from sqlalchemy import select
from sqlalchemy.orm.attributes import flag_modified

from conftest import login

from app.db import SessionLocal
from app.models import Scontro, StatusIstanza


def start(client, master):
    body = {"pg_ids": [1, 2], "creature": [{"name": "Lupo", "count": 2, "level": 1}],
            "tiri": {"ini:p1": 20, "ini:p2": 20}}
    r = client.post("/api/scontri", json=body, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def metti(client, headers, sc, cid, **body):
    return client.post(f"/api/scontri/{sc['id']}/combattenti/{cid}/status",
                       json={"version": sc["version"], **body}, headers=headers)


def nomi(sc, cid):
    return [x["nome"] for x in sc["state"]["combattenti"][cid].get("status") or []]


def istanze(**portatore):
    with SessionLocal() as db:
        return db.scalars(select(StatusIstanza).filter_by(**portatore)).all()


def test_status_a_un_pg_dalla_plancia(client, master):
    sc = start(client, master)
    r = metti(client, master, sc, "p1", status="Veleno", valore=4, stack=2)
    assert r.status_code == 200, r.text
    sc2 = r.json()
    assert sc2["version"] == sc["version"] + 1
    assert "Veleno" in nomi(sc2, "p1")
    veleno = next(x for x in sc2["state"]["combattenti"]["p1"]["status"] if x["nome"] == "Veleno")
    assert veleno.get("stack") == 2
    assert any(x.get("k") == "master" and "Veleno" in x["t"] for x in sc2["state"]["registro"])
    assert any(i.pg_id == 1 for i in istanze(pg_id=1))  # nelle tabelle, non solo nello stato
    # la versione vecchia non passa
    assert metti(client, master, sc, "p1", status="Gelo").status_code == 409


def test_status_a_una_creatura(client, master):
    sc = start(client, master)
    cid = sc["state"]["combattenti"]["n1"].get("creatura_id")
    assert cid is not None
    r = metti(client, master, sc, "n1", status="Stordito")
    assert r.status_code == 200, r.text
    assert "Stordito" in nomi(r.json(), "n1")
    assert istanze(creatura_id=cid)
    # uno status nascosto: il registro lo mostra solo al Master (D53)
    r2 = metti(client, master, r.json(), "n2", status="Veleno", visibile=False)
    assert r2.status_code == 200, r2.text
    nuove = r2.json()["state"]["registro"][len(r.json()["state"]["registro"]):]
    assert nuove and all(x.get("per") == "master" for x in nuove)


def test_solo_il_master(client, master):
    sc = start(client, master)
    p1 = login(client, "giocatore1")
    assert metti(client, p1, sc, "p1", status="Veleno").status_code in (403, 404)


def test_status_che_non_esiste_e_combattente_sconosciuto(client, master):
    sc = start(client, master)
    assert metti(client, master, sc, "p1", status="Inesistente").status_code == 422
    assert metti(client, master, sc, "zz", status="Veleno").status_code == 404


def test_senza_portatore_422(client, master):
    sc = start(client, master)
    with SessionLocal() as db:  # un bersaglio «a voce»: nessun portatore salvato
        s = db.get(Scontro, sc["id"])
        state = dict(s.state)
        cb = dict(state["combattenti"]["n2"])
        cb.pop("creatura_id", None)
        cb.pop("portatore", None)
        cb["rif"] = "voce"
        state["combattenti"] = {**state["combattenti"], "n2": cb}
        s.state = state
        flag_modified(s, "state")
        db.commit()
        versione = s.version
    r = metti(client, master, {**sc, "version": versione}, "n2", status="Veleno")
    assert r.status_code == 422, r.text
    assert "portatore" in r.json()["detail"]
