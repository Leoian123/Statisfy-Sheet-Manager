"""D543: l'incantesimo improvvisato del giocatore è una richiesta al Master (precisa D401).

Il giocatore compone e chiede; la richiesta `improvvisato` porta definizione, bersagli e paradigma. Il Master la
accetta (l'incantesimo parte come se lo lanciasse lui), la accetta modificata (un altro livello richiesto) o la
rifiuta. Vale l'ultima richiesta dello stesso combattente; uno scontro chiuso ritira le sue.
"""
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Ticket, UsoAbilita
from test_d401_d405 import _def
from test_passo7a import cat
from test_passo7b import dai
from test_passo7c import conoscenza, start


def _pronto(client, master):
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Vis"), grado=3)
    return c, start(client, master)


def _chiedi(client, h, sc, definizione, atteso=200, attore="p1", bersagli=("n1",)):
    r = client.post(f"/api/scontri/{sc['id']}/improvvisato/chiedi",
                    json={"attore": attore, "improvvisato": definizione, "bersagli": list(bersagli)}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def _decidi(client, master, tid, esito, **extra):
    with SessionLocal() as db:
        v = db.get(Ticket, tid).version
    return client.post(f"/api/tickets/{tid}/decisione", json={"version": v, "esito": esito, **extra}, headers=master)


def _registro(client, h):
    return [x["t"] for x in client.get("/api/scontri/attivo", headers=h).json()["scontro"]["state"]["registro"]]


def test_il_giocatore_chiede_e_il_master_accetta(client, master, p1):
    c, sc = _pronto(client, master)
    b = _chiedi(client, p1, sc, _def(c))
    assert [x["nome"] for x in b["improvvisati"]] == ["Lampo improvviso"]
    tid = b["improvvisati"][0]["ticket_id"]
    with SessionLocal() as db:
        t = db.get(Ticket, tid)
        assert t.decisione_tipo == "improvvisato" and t.autore_tipo == "giocatore" and t.char_id == 1
        assert t.contenuto["bersagli"] == ["n1"] and t.contenuto["combattente_id"] == "p1"
    vista = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    assert [x["ticket_id"] for x in vista["improvvisati"]] == [tid]
    assert not any("Lampo improvviso" in t for t in _registro(client, master))  # chiederlo non lo lancia
    r = _decidi(client, master, tid, "accettata")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "risolta"
    assert any("Lampo improvviso" in t for t in _registro(client, p1))
    assert client.get("/api/scontri/attivo", headers=p1).json()["scontro"]["improvvisati"] == []
    with SessionLocal() as db:
        u = db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None))).one()
        assert u.scontro_id == sc["id"] and u.pg_id == 1 and u.definizione["livello_lancio"] == 3


def test_il_master_cambia_il_livello_richiesto(client, master, p1):
    c, sc = _pronto(client, master)
    tid = _chiedi(client, p1, sc, _def(c))["improvvisati"][0]["ticket_id"]
    with SessionLocal() as db:
        contenuto = dict(db.get(Ticket, tid).contenuto)
    contenuto["definizione"] = {**contenuto["definizione"], "livello_lancio": 2}
    r = _decidi(client, master, tid, "accettata_modificata", contenuto=contenuto)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        u = db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None))).one()
        assert u.definizione["livello_lancio"] == 2


def test_rifiutata_non_lancia_nulla(client, master, p1):
    c, sc = _pronto(client, master)
    tid = _chiedi(client, p1, sc, _def(c))["improvvisati"][0]["ticket_id"]
    r = _decidi(client, master, tid, "rifiutata", motivazione="Non ora.")
    assert r.status_code == 200, r.text
    assert not any("Lampo improvviso" in t for t in _registro(client, master))


def test_vale_l_ultima_e_lo_scontro_chiuso_le_ritira(client, master, p1):
    c, sc = _pronto(client, master)
    prima = _chiedi(client, p1, sc, _def(c))["improvvisati"][0]["ticket_id"]
    dopo = _chiedi(client, p1, sc, _def(c, nome="Secondo lampo"))["improvvisati"]
    assert [x["nome"] for x in dopo] == ["Secondo lampo"]
    with SessionLocal() as db:
        assert db.get(Ticket, prima).status == "ritirata"
    v = client.get("/api/scontri/attivo", headers=master).json()["scontro"]["version"]
    r = client.post(f"/api/scontri/{sc['id']}/chiudi", json={"version": v}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        assert db.get(Ticket, dopo[0]["ticket_id"]).status == "ritirata"


def test_cio_che_non_si_puo_lanciare_non_diventa_richiesta(client, master, p1):
    c, sc = _pronto(client, master)
    _chiedi(client, p1, sc, {**_def(c), "livello_lancio": 0}, atteso=422)
    altro = next(k for k, x in sc["state"]["combattenti"].items() if x["lato"] == "alleati" and k != "p1")
    _chiedi(client, p1, sc, _def(c), atteso=403, attore=altro)  # solo con i propri personaggi
    with SessionLocal() as db:
        assert not db.scalars(select(Ticket).where(Ticket.decisione_tipo == "improvvisato")).all()


# ---------- nel gesto, fuori dagli scontri ----------

GOLEM = [{"tipo": "voce", "nome": "Golem", "hp": 1000}]


def _chiedi_gesto(client, h, definizione, atteso=200, chi=1):
    r = client.post("/api/gesto/improvvisato/chiedi", json={"chi": {"tipo": "pg", "id": chi}, "improvvisato": definizione,
                                                            "bersagli": GOLEM}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def test_nel_gesto_il_giocatore_chiede_e_il_master_accetta(client, master, p1):
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Vis"), grado=3)
    tid = _chiedi_gesto(client, p1, _def(c))["ticket_id"]
    with SessionLocal() as db:
        t = db.get(Ticket, tid)
        assert t.decisione_tipo == "improvvisato" and t.char_id == 1 and t.contenuto["scontro_id"] is None
        assert t.contenuto["chi"] == {"tipo": "pg", "id": 1} and t.contenuto["bersagli_gesto"][0]["nome"] == "Golem"
        assert not db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None))).all()  # chiederlo non lo lancia
    r = _decidi(client, master, tid, "accettata")
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        u = db.scalars(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None))).one()
        assert u.pg_id == 1 and u.scontro_id is None and u.definizione["nome"] == "Lampo improvviso"


def test_nel_gesto_vale_l_ultima_e_solo_per_i_propri_pg(client, master, p1):
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Vis"), grado=3)
    prima = _chiedi_gesto(client, p1, _def(c))["ticket_id"]
    dopo = _chiedi_gesto(client, p1, _def(c, nome="Secondo lampo"))["ticket_id"]
    with SessionLocal() as db:
        assert db.get(Ticket, prima).status == "ritirata" and db.get(Ticket, dopo).status == "aperta"
    _chiedi_gesto(client, p1, _def(c), atteso=403, chi=2)
