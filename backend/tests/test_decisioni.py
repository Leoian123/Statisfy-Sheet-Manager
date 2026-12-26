"""Passo 2 (D13, D16, D24): richieste di decisione sul canale unico delle richieste.

Qui si prova il contratto, non un tipo: i test mettono uno schema di prova al posto di quello vero di
`voce_catalogo` (passo 11, provato in test_passo11.py) e alla fine rimettono quello vero."""
import pytest
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import decisioni
from app.db import SessionLocal
from app.models import Ticket, User

T = "/api/tickets"
ESEGUITE: list[dict] = []


class Prova(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voce_id: int
    note: str = ""


def _esegui(db, tk, c: Prova):
    if c.note == "esplodi":
        raise RuntimeError("esecutore fallito")
    ESEGUITE.append({"ticket": tk.id, **c.model_dump()})
    return {"voce_id": c.voce_id}


@pytest.fixture
def tipo_prova():
    ESEGUITE.clear()
    vero = decisioni._REGISTRO.get("voce_catalogo")
    decisioni.registra("voce_catalogo", Prova, _esegui)
    yield
    decisioni._REGISTRO.pop("voce_catalogo", None)
    if vero is not None:
        decisioni._REGISTRO["voce_catalogo"] = vero


def _uid(username):
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.username == username))


def _proponi(contenuto=None, autore_tipo="sistema", autore="master", char_id=None):
    with SessionLocal() as db:
        tk = decisioni.proponi(db, "voce_catalogo", contenuto or {"voce_id": 7}, autore_tipo=autore_tipo,
                               autore_id=_uid(autore), titolo="Nuova voce: Monaco", testo="Proposta", char_id=char_id)
        db.commit()
        return tk.id


def test_only_registered_types_are_active(client):
    # `combinazione_status` dal passo 6a; i quattro sulle abilità dal passo 7d (app/richieste_abilita.py)
    # … e `voce_catalogo` dal passo 11 (app/richieste_catalogo.py); `incantesimo` dal pacchetto B (D6, D13); `missione` (D254); `evento` (D383); `routine` (D390); `ramo` (D515); `improvvisato` (D543); `passo_missione` (D558); `pagamento` (D624); `lavoro` e `ricetta` (D645, D644)
    assert decisioni.attivi() == ["combinazione_status", "evento", "evoluzione", "improvvisato", "incantesimo", "lavoro", "miracolo", "missione", "pagamento", "passo_missione", "progresso_routine", "ramo", "recupero", "ricetta", "routine", "specializzazione", "variante",
                                  "voce_catalogo"]
    with SessionLocal() as db, pytest.raises(decisioni.DecisioneNonValida, match="non sono ancora attive"):
        decisioni.proponi(db, "class_up", {}, autore_tipo="giocatore", autore_id=_uid("giocatore1"), titolo="x")
    with pytest.raises(decisioni.DecisioneNonValida, match="sconosciuto"):
        decisioni.registra("inventato", Prova, _esegui)


def test_proposal_is_validated(client, tipo_prova):
    with SessionLocal() as db:
        for bad in ({}, {"voce_id": "Monaco"}, {"voce_id": 1, "nome": "Monaco"}):
            with pytest.raises(decisioni.DecisioneNonValida, match="Contenuto non valido"):
                decisioni.proponi(db, "voce_catalogo", bad, autore_tipo="sistema", autore_id=1, titolo="x")
        with pytest.raises(decisioni.DecisioneNonValida, match="Autore"):
            decisioni.proponi(db, "voce_catalogo", {"voce_id": 1}, autore_tipo="robot", autore_id=1, titolo="x")


def test_accept_runs_the_effect_once(client, master, tipo_prova):
    tid = _proponi()
    t = client.get(f"{T}/{tid}", headers=master).json()
    assert (t["kind"], t["decisione_tipo"], t["autore_tipo"], t["status"]) == ("decisione", "voce_catalogo", "sistema", "aperta")
    assert t["contenuto"] == {"voce_id": 7, "note": ""} and t["esito"] is None
    r = client.post(f"{T}/{tid}/decisione", json={"esito": "accettata", "motivazione": "Va bene"}, headers=master)
    assert r.status_code == 200, r.text
    t = r.json()
    assert t["status"] == "risolta" and t["answer"] == "Va bene" and t["deciso_da_name"] == "Il Narratore"
    assert t["esito"] == {"esito": "accettata", "contenuto": None, "risultato": {"voce_id": 7}, "motivazione": "Va bene"}
    assert ESEGUITE == [{"ticket": tid, "voce_id": 7, "note": ""}]
    again = client.post(f"{T}/{tid}/decisione", json={"esito": "accettata"}, headers=master)
    assert again.status_code == 409 and len(ESEGUITE) == 1


def test_accept_modified_uses_the_final_content(client, master, tipo_prova):
    tid = _proponi()
    url = f"{T}/{tid}/decisione"
    assert client.post(url, json={"esito": "accettata_modificata"}, headers=master).status_code == 422
    assert client.post(url, json={"esito": "accettata_modificata", "contenuto": {"voce_id": "x"}},
                       headers=master).status_code == 422
    assert client.post(url, json={"esito": "accettata", "contenuto": {"voce_id": 9}}, headers=master).status_code == 422
    r = client.post(url, json={"esito": "accettata_modificata", "contenuto": {"voce_id": 9, "note": "dal dio"}},
                    headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["esito"]["contenuto"] == {"voce_id": 9, "note": "dal dio"}
    assert r.json()["contenuto"] == {"voce_id": 7, "note": ""}  # la proposta originale resta com'era
    assert ESEGUITE == [{"ticket": tid, "voce_id": 9, "note": "dal dio"}]


def test_reject_changes_nothing_else(client, master, tipo_prova):
    tid = _proponi()
    r = client.post(f"{T}/{tid}/decisione", json={"esito": "rifiutata"}, headers=master)
    assert r.status_code == 200 and r.json()["status"] == "respinta" and r.json()["answer"] == "Rifiutata."
    assert ESEGUITE == []


def test_failing_effect_leaves_the_request_open(client, master, tipo_prova):
    tid = _proponi({"voce_id": 1, "note": "esplodi"})
    with SessionLocal() as db:
        tk = db.get(Ticket, tid)
        with pytest.raises(RuntimeError):
            decisioni.risolvi(db, tk, "accettata", decisore=db.get(User, _uid("master")))
        db.rollback()
    t = client.get(f"{T}/{tid}", headers=master).json()
    assert t["status"] == "aperta" and t["esito"] is None and t["deciso_da"] is None


def test_changed_schema_requires_modified_acceptance(client, master, tipo_prova):
    tid = _proponi()
    decisioni.registra("voce_catalogo", Prova, _esegui, versione=2)
    r = client.post(f"{T}/{tid}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 422 and "schema" in r.json()["detail"]
    r = client.post(f"{T}/{tid}/decisione", json={"esito": "accettata_modificata", "contenuto": {"voce_id": 7}},
                    headers=master)
    assert r.status_code == 200


def test_only_the_decision_route_closes_it(client, master, p1, tipo_prova):
    tid = _proponi()
    for status in ("risolta", "respinta"):
        r = client.patch(f"{T}/{tid}", json={"status": status, "answer": "x"}, headers=master)
        assert r.status_code == 422 and "Decidi" in r.json()["detail"]
    assert client.patch(f"{T}/{tid}", json={"status": "ritirata"}, headers=master).status_code == 422  # del sistema
    assert client.post(f"{T}/{tid}/decisione", json={"esito": "accettata"}, headers=p1).status_code == 403
    # una proposta scritta da un giocatore la può ritirare lui
    mine = _proponi(autore_tipo="giocatore", autore="giocatore1")
    r = client.patch(f"{T}/{mine}", json={"status": "ritirata"}, headers=p1)
    assert r.status_code == 200 and r.json()["status"] == "ritirata"
    assert client.post(f"{T}/{mine}/decisione", json={"esito": "accettata"}, headers=master).status_code == 409


def test_ordinary_requests_cannot_be_decided(client, p1, master):
    r = client.post(T, json={"kind": "funzione", "title": "Idea", "body": "x"}, headers=p1)
    assert client.post(f"{T}/{r.json()['id']}/decisione", json={"esito": "accettata"}, headers=master).status_code == 422


def test_database_enforces_the_contract(client):
    base = dict(author_id=1, title="x", body="", status="aperta", messages=[], answer="")
    for bad in (dict(kind="decisione"),                                     # senza tipo
                dict(kind="funzione", decisione_tipo="miracolo"),           # tipo su una richiesta normale
                dict(kind="decisione", decisione_tipo="inventato"),
                dict(kind="decisione", decisione_tipo="miracolo", autore_tipo="robot"),
                dict(kind="funzione", char_id=999),                          # PG inesistente
                dict(kind="funzione", recipient_id=999)):
        with SessionLocal() as db:
            db.add(Ticket(**base, **bad))
            with pytest.raises(IntegrityError):
                db.commit()


def test_deleting_users_respects_tickets(client, master):
    A = "/api/admin"
    nuovo = client.post(f"{A}/users", json={"username": "lettore", "display_name": "Lettore", "role": "player",
                                            "password": "password-lettore"}, headers=master).json()["user"]["id"]
    with SessionLocal() as db:  # una comunicazione del Master a lui
        db.add(Ticket(author_id=_uid("master"), recipient_id=nuovo, kind="comunicazione", title="Ciao", body="",
                      status="aperta", messages=[], answer=""))
        db.commit()
    assert client.delete(f"{A}/users/{nuovo}", headers=master).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(Ticket).where(Ticket.title == "Ciao")).recipient_id is None
    # chi ha preso decisioni non si elimina: si disattiva
    vice = client.post(f"{A}/users", json={"username": "vice", "display_name": "Vice", "role": "master",
                                           "password": "password-vice"}, headers=master).json()["user"]["id"]
    with SessionLocal() as db:
        db.add(Ticket(author_id=_uid("master"), kind="funzione", title="Decisa", body="", status="risolta",
                      messages=[], answer="", deciso_da=vice))
        db.commit()
    r = client.delete(f"{A}/users/{vice}", headers=master)
    assert r.status_code == 409 and "decisioni" in r.json()["detail"]
