"""D145–D151 applicate al codice (docs/migrazione/archivio/D145_D151.md):
- D145: un dio può concedere il miracolo di un altro dio; il miracolo resta del suo dio;
- D146, D148: la devozione la assegna e la toglie solo il Master, e solo lui gestisce gli dei; il giocatore vede a chi
  è devoto il suo PG, senza poterlo cambiare. Nessuna richiesta di devozione;
- D147: devozione e favore del dio (la reputazione della scheda) restano separati;
- D149: una richiesta di specializzazione alla volta per istanza; dopo un rifiuto la scrittura successiva del grado
  la riapre;
- D150: un insight tolto che riporta l'istanza sotto X chiude da sé la sua richiesta; tornata a X, se ne apre una nuova;
- D151: la richiesta che il programma apre da solo è intestata al Master che ha agito, o in mancanza al primo Master."""
import pytest
from sqlalchemy import select

from app import decisioni
from app import pg_abilita as PA
from app import richieste_abilita as RA
from app.db import SessionLocal
from app.models import PgAbilita, Ticket, User
from test_admin import H, first_login, make
from test_api import kelvin_id
from test_d88_d90 import consegna
from test_d137 import D, DEI, concedi, cura, devoto, dio_id, istanze
from test_passo7a import cat as cat_abilita
from test_passo7b import dai as dai_abilita
from test_passo7b import imposta, nuova, scheda
from test_passo7d import aperte, decidi
from test_passo8 import pg_id

pytestmark = pytest.mark.usefixtures("senza_esempi")
SPEC = "specializzazione"


def _richieste(istanza_id: int, stati=decisioni.APERTE) -> list[Ticket]:
    with SessionLocal() as db:
        return [t for t in db.scalars(select(Ticket).where(Ticket.decisione_tipo == SPEC, Ticket.status.in_(stati))
                                      .order_by(Ticket.id))
                if (t.contenuto or {}).get("istanza_id") == istanza_id]


def _grado(iid: int) -> int:
    with SessionLocal() as db:
        return db.get(PgAbilita, iid).grado


def _insight(client, h, istanza_id: int) -> dict:
    return next(i for i in client.get("/api/insight", headers=h).json()["insight"] if i["istanza_id"] == istanza_id)


def _master_id(username: str = "master") -> int:
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.username == username))


# ================================================================ D145

def test_a_god_can_grant_the_miracle_of_another_god(client, master):
    """«Cura» è di Luxor: Solaria la concede ai suoi devoti, e il miracolo resta di Luxor (D16, D119)."""
    did = pg_id(client, master, "Dante")
    luxor, solaria = dio_id(client, master, "Luxor"), dio_id(client, master, "Solaria")
    miracolo = cura(client, master)
    assert next(a for a in cat_abilita(client, master)["abilita"] if a["id"] == miracolo)["dio_id"] == luxor
    concedi(client, master, solaria, concessioni=[{"oggetto_id": miracolo, "vincolata": True}])
    c = devoto(client, master, did, solaria)["character"]
    [m] = istanze(c, miracolo)
    assert (m["concessa_da"]["fonte_tipo"], m["concessa_da"]["fonte"]) == ("dio", "Solaria")
    assert next(a for a in cat_abilita(client, master)["abilita"] if a["id"] == miracolo)["dio_id"] == luxor


# ================================================================ D146, D148

def test_only_the_master_manages_gods_and_devotions_and_the_player_only_sees_them(client, master, p1):
    kid = kelvin_id(client, master)  # il PG di giocatore1
    luxor = dio_id(client, master, "Luxor")
    # nessuna richiesta di devozione: non è un tipo di decisione (D146)
    assert not [t for t in decisioni.TIPI if "devoz" in t]
    # il giocatore non rende devoto il suo PG, né lo toglie
    assert client.post(f"{D}/pg/{kid}", json={"dio_id": luxor}, headers=p1).status_code == 403
    devoto(client, master, kid, luxor)
    assert client.delete(f"{D}/pg/{kid}/{luxor}", headers=p1).status_code == 403
    # …e vede a chi è devoto, dalla sua scheda
    assert [d["nome"] for d in scheda(client, p1, kid)["devozioni"]] == ["Luxor"]
    # non gestisce gli dei (D148)
    assert client.patch(f"{DEI}/{luxor}", json={"nome": "Luxor il Grande"}, headers=p1).status_code == 403
    assert client.post(DEI, json={"nome": "Nuovo dio"}, headers=p1).status_code == 403
    assert client.post(f"{DEI}/{luxor}/archivia", headers=p1).status_code == 403
    # né le devozioni dei PNG
    from test_passo7b import npc_id
    assert client.post(f"{D}/png/{npc_id()}", json={"dio_id": luxor}, headers=p1).status_code == 403
    assert [d["nome"] for d in scheda(client, p1, kid)["devozioni"]] == ["Luxor"]


# ================================================================ D147

def test_devotion_and_the_favour_of_the_god_stay_separate(client, master):
    """Un personaggio serve un dio con cui è in conflitto: la devozione non tocca la reputazione, e viceversa."""
    kid = kelvin_id(client, master)
    luxor = dio_id(client, master, "Luxor")
    rep = [{**r, "value": -900, "range": 1000, "label": "Maledizione divina"} if r["target"] == "Luxor" else r
           for r in scheda(client, master, kid)["reputation"]]
    r = client.patch(f"/api/characters/{kid}", json={"reputation": rep}, headers=master)
    assert r.status_code == 200, r.text
    prima = scheda(client, master, kid)["reputation"]
    assert [x["label"] for x in prima if x["target"] == "Luxor"] == ["Maledizione divina"]
    c = devoto(client, master, kid, luxor)["character"]           # devoto lo stesso
    assert c["reputation"] == prima and [d["nome"] for d in c["devozioni"]] == ["Luxor"]
    rep = [{**x, "value": 500, "label": "Benedetto"} if x["target"] == "Luxor" else x for x in prima]
    c = client.patch(f"/api/characters/{kid}", json={"reputation": rep}, headers=master).json()
    assert [d["nome"] for d in c["devozioni"]] == ["Luxor"]       # il favore cambia, la devozione no
    c = client.delete(f"{D}/pg/{kid}/{luxor}", headers=master).json()["character"]
    assert [x["label"] for x in c["reputation"] if x["target"] == "Luxor"] == ["Benedetto"]


# ================================================================ D149

def test_no_second_pending_request_for_the_same_instance(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iid = dai_abilita(client, master, spada, grado=10)["id"]
    [t] = _richieste(iid)
    assert imposta(client, master, iid, grado=10).get("richiesta_id") is None
    with SessionLocal() as db:
        r = db.get(PgAbilita, iid)
        assert RA.alla_chiusura(db, r) is None
        with pytest.raises(RA.RichiestaNonValida, match="già una specializzazione"):
            RA.proponi_specializzazione(db, db.get(User, _master_id()), {"istanza_id": iid})
    assert [x.id for x in _richieste(iid)] == [t.id]


def test_after_a_rejection_the_next_grade_write_reopens_the_request(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iid = dai_abilita(client, master, spada, grado=10)["id"]
    [t] = _richieste(iid)
    decidi(client, master, t.id, "rifiutata", motivazione="Non ancora")
    assert _richieste(iid) == []
    nuova_id = imposta(client, master, iid, grado=10)["richiesta_id"]  # ancora a X: ne ha di nuovo diritto
    [t2] = _richieste(iid)
    assert t2.id == nuova_id != t.id and t2.autore_tipo == "sistema"


# ================================================================ D150

def test_an_undone_insight_closes_its_request_and_reaching_x_again_opens_a_new_one(client, master, p1):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=9)["id"]
    consegna(client, master, spada, 9, "Scuola di scherma")  # stesso grado: un grado intero (D88), IX → X
    assert _grado(mia) == 10
    [t] = _richieste(mia)
    ins = _insight(client, master, mia)
    assert client.post(f"/api/insight/{ins['id']}/annulla", headers=master).status_code == 200
    assert _grado(mia) == 9 and _richieste(mia) == []
    [chiusa] = _richieste(mia, ("ritirata",))
    assert chiusa.status == "ritirata"  # D153: chiusa da sola perché il suo motivo non c'è più
    assert chiusa.id == t.id and chiusa.esito is None and chiusa.closed_at and "D150" in chiusa.answer and "D154" in chiusa.answer
    # la vede chiusa anche il giocatore, che la riceveva
    vista = client.get(f"/api/tickets/{t.id}", headers=p1)
    assert vista.status_code == 200 and vista.json()["status"] == "ritirata"
    # tornata a X se ne apre una nuova
    assert imposta(client, master, mia, grado=10)["richiesta_id"] != t.id
    assert len(_richieste(mia)) == 1


def test_changing_an_insight_keeps_the_request_at_x_and_closes_it_below(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=9)["id"]
    consegna(client, master, spada, 9, "Scuola di scherma")
    [t] = _richieste(mia)
    ins = _insight(client, master, mia)
    # cambiato ma ancora a X: la stessa richiesta resta aperta
    assert client.patch(f"/api/insight/{ins['id']}", json={"punti": 120}, headers=master).status_code == 200
    assert _grado(mia) == 10 and [x.id for x in _richieste(mia)] == [t.id]
    # cambiato e tornato sotto X: si chiude
    assert client.patch(f"/api/insight/{ins['id']}", json={"punti": 50}, headers=master).status_code == 200
    assert _grado(mia) == 9 and _richieste(mia) == [] and [x.id for x in _richieste(mia, ("ritirata",))] == [t.id]


# ================================================================ D151

def _vice(client, master) -> dict:
    make(client, master, "vice", password="vice-password-1", role="master")
    tok = first_login(client, "vice", "vice-password-1")["token"]
    r = client.post("/api/auth/password", json={"current_password": "vice-password-1", "new_password": "vice-password-2"},
                    headers=H(tok))
    assert r.status_code == 200, r.text
    return H(r.json()["token"])


def test_a_request_opened_by_itself_goes_to_the_master_who_acted_or_to_the_first(client, master, p1):
    vice = _vice(client, master)
    primo, secondo = _master_id(), _master_id("vice")
    assert primo < secondo
    # il secondo Master porta un'abilità a X: la richiesta è sua
    a = dai_abilita(client, vice, nuova(client, master, "skill", "Spada"), grado=10)["id"]
    [t] = _richieste(a)
    assert (t.author_id, t.autore_tipo) == (secondo, "sistema")
    # il primo Master: è sua
    b = dai_abilita(client, master, nuova(client, master, "skill", "Lancia"), grado=10)["id"]
    assert _richieste(b)[0].author_id == primo
    # senza un Master che agisce (fuori da una rotta), o con un id che non è di un Master: il primo Master
    ascia, mazza = nuova(client, master, "skill", "Ascia"), nuova(client, master, "skill", "Mazza")
    with SessionLocal() as db:
        c = PA.dai(db, PA.portatore_di(db, db.get(PgAbilita, a)), ascia, grado=10)
        assert _aperta_autore(db, c.id) == primo
        d = PA.dai(db, PA.portatore_di(db, c), mazza, grado=10)
        giocatore = db.scalar(select(User.id).where(User.username == "giocatore1"))
        decisioni.ritira(db, RA.specializzazione_in_attesa(db, d), "prova")
        assert RA.alla_chiusura(db, d, master_id=giocatore).author_id == primo
        decisioni.ritira(db, RA.specializzazione_in_attesa(db, d), "prova")
        assert RA.alla_chiusura(db, d, master_id=secondo).author_id == secondo
        db.rollback()


def _aperta_autore(db, iid: int) -> int:
    return RA.specializzazione_in_attesa(db, db.get(PgAbilita, iid)).author_id
