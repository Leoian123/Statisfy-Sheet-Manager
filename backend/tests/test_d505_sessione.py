"""D505: la sessione resta aperta finché si usa (7 giorni senza uso, poi si rientra) e il link di rientro che il Master
genera per un account esistente (24 ore, una volta sola, password nuova scelta da chi lo apre, altre sessioni chiuse)."""
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy import select

from app import config, rientri
from app.db import SessionLocal
from app.models import Rientro, User
from conftest import login

A = "/api/admin"
H = lambda tok: {"Authorization": f"Bearer {tok}"}  # noqa: E731
NON_VALIDO = "Link di rientro non valido o scaduto."


def _tok(h: dict) -> str:
    return h["Authorization"].split(" ", 1)[1]


def _claims(tok: str) -> dict:
    return jwt.decode(tok, config.SECRET, algorithms=["HS256"])


def _invecchia(tok: str, giorni: float) -> str:
    """Lo stesso token come se fosse stato emesso `giorni` fa (stessa firma, stessa sessione)."""
    c = _claims(tok)
    c["iat"] -= int(giorni * 86400)
    c["exp"] -= int(giorni * 86400)
    return jwt.encode(c, config.SECRET, algorithm="HS256")


def _uid(username: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.username == username))


# ---------------------------------------------------------------- la sessione che si rinnova

def test_il_token_vale_sette_giorni_e_il_rinnovo_li_riparte(client, p1):
    c = _claims(_tok(p1))
    assert c["exp"] - c["iat"] == config.SESSIONE_GIORNI * 86400 and c["sid"]
    vecchio = _invecchia(_tok(p1), 6)  # usato l'ultima volta 6 giorni fa: vale ancora per un giorno
    assert client.get("/api/auth/me", headers=H(vecchio)).status_code == 200
    r = client.post("/api/auth/rinnova", headers=H(vecchio))
    assert r.status_code == 200, r.text
    nuovo = _claims(r.json()["token"])
    adesso = datetime.now(timezone.utc).timestamp()
    assert abs(nuovo["exp"] - (adesso + 7 * 86400)) < 60  # di nuovo 7 giorni da adesso
    assert nuovo["sid"] == _claims(vecchio)["sid"] and nuovo["jti"] != _claims(vecchio)["jti"]
    assert r.json()["user"]["username"] == "giocatore1"
    # il token di prima resta valido fino alla sua scadenza (le richieste già partite non cadono)
    assert client.get("/api/auth/me", headers=H(vecchio)).status_code == 200


def test_dopo_sette_giorni_senza_uso_si_rientra(client, p1):
    scaduto = _invecchia(_tok(p1), 7 + 1 / 1440)
    for r in (client.get("/api/auth/me", headers=H(scaduto)), client.post("/api/auth/rinnova", headers=H(scaduto))):
        assert r.status_code == 401  # il limite lo tiene il server: un token scaduto non si rinnova


def test_le_sessioni_revocate_restano_revocate(client, master, p1):
    # «Esci» chiude il token e la sua sessione: anche i token di prima del rinnovo e quello rinnovato
    prima = _tok(p1)
    rinnovato = client.post("/api/auth/rinnova", headers=p1).json()["token"]
    assert client.post("/api/auth/logout", headers=H(rinnovato)).status_code == 204
    for t in (prima, rinnovato):
        assert client.get("/api/auth/me", headers=H(t)).status_code == 401
        assert client.post("/api/auth/rinnova", headers=H(t)).status_code == 401
    # un altro dispositivo resta dentro
    altro = login(client, "giocatore1")
    assert client.post("/api/auth/rinnova", headers=altro).status_code == 200
    # «Disconnetti ovunque» del Master (token_version): nemmeno il rinnovo riapre
    uid = _uid("giocatore1")
    assert client.post(f"{A}/users/{uid}/logout-all", headers=master).status_code == 204
    assert client.post("/api/auth/rinnova", headers=altro).status_code == 401
    # la password provvisoria chiude le sessioni allo stesso modo
    terzo = login(client, "giocatore1")
    assert client.post(f"{A}/users/{uid}/reset-password", headers=master).status_code == 200
    assert client.post("/api/auth/rinnova", headers=terzo).status_code == 401


def test_con_la_password_provvisoria_si_rinnova_ma_non_si_gioca(client, master):
    uid = _uid("giocatore1")
    temp = client.post(f"{A}/users/{uid}/reset-password", headers=master).json()["temporary_password"]
    h = login(client, "giocatore1", temp)
    assert client.post("/api/auth/rinnova", headers=h).status_code == 200
    assert client.get("/api/characters", headers=h).status_code == 403


# ---------------------------------------------------------------- il link di rientro

def _link(client, master, username="giocatore1"):
    r = client.post(f"{A}/users/{_uid(username)}/rientro", headers=master)
    assert r.status_code == 201, r.text
    return r.json()


def _usa(client, segreto, password="una-frase-nuova"):
    return client.post(f"/api/auth/rientro/{segreto}", json={"password": password})


def test_il_link_di_rientro_fa_scegliere_la_password_e_fa_entrare(client, master, p1):
    out = _link(client, master)
    segreto = out["segreto"]
    assert out["percorso"] == f"/rientro/{segreto}" and len(segreto) >= 40
    scade = datetime.fromisoformat(out["rientro"]["scade_at"]) - datetime.fromisoformat(out["rientro"]["creato_at"])
    assert scade == timedelta(hours=24)
    assert out["user"]["rientro"]["id"] == out["rientro"]["id"]
    with SessionLocal() as db:  # del segreto si conserva solo l'impronta
        assert db.get(Rientro, out["rientro"]["id"]).segreto_hash == rientri.impronta(segreto)
    # creare il link non chiude le sessioni: le chiude usarlo
    assert client.get("/api/auth/me", headers=p1).status_code == 200

    info = client.get(f"/api/auth/rientro/{segreto}")
    assert info.status_code == 200 and info.json()["username"] == "giocatore1"
    assert "segreto" not in info.json()

    assert _usa(client, segreto, "corta").status_code == 422  # le regole delle password di sempre
    r = _usa(client, segreto)
    assert r.status_code == 200, r.text
    assert r.json()["user"]["username"] == "giocatore1" and r.json()["user"]["must_change_password"] is False
    h = H(r.json()["token"])
    assert client.get("/api/characters", headers=h).status_code == 200  # è dentro, senza altri passi
    assert client.get("/api/auth/me", headers=p1).status_code == 401  # le altre sessioni si sono chiuse
    login(client, "giocatore1", "una-frase-nuova")  # la password nuova vale per accedere
    assert client.post("/api/auth/login", json={"username": "giocatore1", "password": "giocatore1"}).status_code == 401
    # il Master lo vede nel registro, mai il segreto
    log = client.get(f"{A}/log", headers=master).json()
    assert any(e["action"] == "rientra" and e["target"] == "giocatore1" for e in log)
    assert not any(segreto in (e["detail"] + e["target"]) for e in log)
    utenti = client.get(f"{A}/users", headers=master).json()
    assert next(u for u in utenti if u["username"] == "giocatore1")["rientro"] is None


def test_il_link_di_rientro_si_usa_una_volta_sola(client, master):
    segreto = _link(client, master)["segreto"]
    assert _usa(client, segreto).status_code == 200
    for r in (_usa(client, segreto, "un-altra-frase"), client.get(f"/api/auth/rientro/{segreto}")):
        assert r.status_code == 404 and r.json()["detail"] == NON_VALIDO
    login(client, "giocatore1", "una-frase-nuova")


def test_il_link_di_rientro_scade(client, master):
    out = _link(client, master)
    with SessionLocal() as db:
        riga = db.get(Rientro, out["rientro"]["id"])
        riga.scade_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(timespec="seconds")
        db.commit()
    r = _usa(client, out["segreto"])
    assert r.status_code == 404 and r.json()["detail"] == NON_VALIDO
    login(client, "giocatore1")  # la password di prima vale ancora


def test_un_link_nuovo_ritira_quello_aperto(client, master):
    primo = _link(client, master)["segreto"]
    secondo = _link(client, master)["segreto"]
    assert _usa(client, primo).status_code == 404
    assert _usa(client, secondo).status_code == 200


def test_sconosciuto_e_account_disattivato_sono_uguali(client, master):
    assert client.get("/api/auth/rientro/inventato").json()["detail"] == NON_VALIDO
    assert client.get(f"/api/auth/rientro/{'x' * 200}").status_code == 404
    segreto = _link(client, master)["segreto"]
    uid = _uid("giocatore1")
    assert client.patch(f"{A}/users/{uid}", json={"active": False}, headers=master).status_code == 200
    assert _usa(client, segreto).status_code == 404
    # e a un account disattivato il link non si dà
    r = client.post(f"{A}/users/{uid}/rientro", headers=master)
    assert r.status_code == 409


def test_solo_il_master_crea_link_di_rientro_e_mai_per_se(client, master, p1):
    uid = _uid("giocatore2")
    assert client.post(f"{A}/users/{uid}/rientro", headers=p1).status_code == 403
    assert client.post(f"{A}/users/{uid}/rientro").status_code == 401
    assert client.post(f"{A}/users/{_uid('master')}/rientro", headers=master).status_code == 409
    assert client.post(f"{A}/users/999999/rientro", headers=master).status_code == 404
