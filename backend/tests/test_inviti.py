"""D487 (revisione 0111): si entra con un link d'invito. Il Master lo genera, chi lo apre sceglie nome utente e
password e l'account nasce giocatore; il link vale una volta sola e scade; il Master lo può ritirare."""
from datetime import datetime, timedelta, timezone

import pytest

from app import config, inviti
from app.db import SessionLocal
from app.models import Invito
from conftest import login

A = "/api/admin"
H = lambda tok: {"Authorization": f"Bearer {tok}"}  # noqa: E731
NON_VALIDO = "Invito non valido o scaduto."


def invita(client, master, **kw):
    r = client.post(f"{A}/inviti", json=kw, headers=master)
    assert r.status_code == 201, r.text
    return r.json()


def usa(client, segreto, username="nuova", password="una-bella-frase", **kw):
    return client.post(f"/api/auth/invito/{segreto}", json={"username": username, "password": password, **kw})


def test_il_master_crea_un_invito_e_il_giocatore_entra(client, master):
    out = invita(client, master, nome_suggerito="  Sara  la  Ranger ")
    segreto, inv = out["segreto"], out["invito"]
    assert out["percorso"] == f"/invito/{segreto}" and len(segreto) >= 40
    assert inv["stato"] == "aperto" and inv["nome_suggerito"] == "Sara la Ranger"
    assert inv["creato_da"]["username"] == "master" and inv["account"] is None
    scade = datetime.fromisoformat(inv["scade_at"]) - datetime.fromisoformat(inv["creato_at"])
    assert scade == timedelta(days=7)
    assert "segreto" not in inv and "segreto_hash" not in inv
    # del segreto si conserva solo l'impronta
    with SessionLocal() as db:
        riga = db.get(Invito, inv["id"])
        assert riga.segreto_hash == inviti.impronta(segreto) and segreto not in riga.segreto_hash

    info = client.get(f"/api/auth/invito/{segreto}")
    assert info.status_code == 200 and info.json()["nome_suggerito"] == "Sara la Ranger"

    r = usa(client, segreto, "sara", "frecce-nel-vento")
    assert r.status_code == 201, r.text
    user = r.json()["user"]
    assert user["role"] == "player" and user["must_change_password"] is False
    assert user["display_name"] == "Sara la Ranger"  # senza nome scelto vale il suggerito
    h = H(r.json()["token"])
    assert client.get("/api/auth/me", headers=h).json()["username"] == "sara"
    assert client.get("/api/characters", headers=h).status_code == 200  # niente cambio password obbligato
    assert client.get(f"{A}/users", headers=h).status_code == 403  # è un giocatore
    login(client, "sara", "frecce-nel-vento")

    # il Master vede da quale invito è nato l'account, e l'invito non è più aperto
    utenti = client.get(f"{A}/users", headers=master).json()
    sara = next(u for u in utenti if u["username"] == "sara")
    assert sara["invito"]["id"] == inv["id"] and sara["last_login_at"]
    assert client.get(f"{A}/inviti", headers=master).json() == []
    tutti = client.get(f"{A}/inviti?tutti=true", headers=master).json()
    assert tutti[0]["stato"] == "usato" and tutti[0]["account"]["username"] == "sara"
    # un account creato dal Master non viene da un invito
    assert next(u for u in utenti if u["username"] == "giocatore1")["invito"] is None


def test_il_nome_mostrato_scelto_vale_sul_suggerito(client, master):
    segreto = invita(client, master, nome_suggerito="Sara")["segreto"]
    r = usa(client, segreto, "sara2", display_name=" Sara   di Vento ")
    assert r.status_code == 201 and r.json()["user"]["display_name"] == "Sara di Vento"
    # senza suggerito né scelto: il nome utente
    r = usa(client, invita(client, master)["segreto"], "piero")
    assert r.json()["user"]["display_name"] == "piero"


def test_un_invito_si_usa_una_volta_sola(client, master):
    segreto = invita(client, master)["segreto"]
    assert usa(client, segreto, "primo").status_code == 201
    for r in (usa(client, segreto, "secondo"), client.get(f"/api/auth/invito/{segreto}")):
        assert r.status_code == 404 and r.json()["detail"] == NON_VALIDO
    assert client.post("/api/auth/login", json={"username": "secondo", "password": "una-bella-frase"}).status_code == 401


def test_sconosciuto_scaduto_ritirato_la_stessa_risposta(client, master):
    scaduto = invita(client, master)
    with SessionLocal() as db:
        riga = db.get(Invito, scaduto["invito"]["id"])
        riga.scade_at = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(timespec="seconds")
        db.commit()
    ritirato = invita(client, master)
    r = client.post(f"{A}/inviti/{ritirato['invito']['id']}/ritira", headers=master)
    assert r.status_code == 200 and r.json()["stato"] == "ritirato" and r.json()["ritirato_at"]
    for segreto in ("non-esiste", scaduto["segreto"], ritirato["segreto"], "x" * 500):
        for r in (client.get(f"/api/auth/invito/{segreto}"), usa(client, segreto, "furbo")):
            assert (r.status_code, r.json()["detail"]) == (404, NON_VALIDO), segreto
    stati = {i["id"]: i["stato"] for i in client.get(f"{A}/inviti?tutti=true", headers=master).json()}
    assert stati[scaduto["invito"]["id"]] == "scaduto" and stati[ritirato["invito"]["id"]] == "ritirato"
    assert client.get(f"{A}/inviti", headers=master).json() == []  # né lo scaduto né il ritirato sono aperti


def test_ritirare(client, master):
    segreto = invita(client, master)
    iid = segreto["invito"]["id"]
    assert client.post(f"{A}/inviti/{iid}/ritira", headers=master).status_code == 200
    r = client.post(f"{A}/inviti/{iid}/ritira", headers=master)
    assert r.status_code == 409 and "già ritirato" in r.json()["detail"]
    assert client.post(f"{A}/inviti/9999/ritira", headers=master).status_code == 404
    usato = invita(client, master)
    assert usa(client, usato["segreto"], "luisa").status_code == 201
    r = client.post(f"{A}/inviti/{usato['invito']['id']}/ritira", headers=master)
    assert r.status_code == 409 and "già usato" in r.json()["detail"]


def test_scadenza_scelta_dal_master(client, master):
    inv = invita(client, master, giorni=30)["invito"]
    assert datetime.fromisoformat(inv["scade_at"]) - datetime.fromisoformat(inv["creato_at"]) == timedelta(days=30)
    inv = invita(client, master, giorni=1)["invito"]
    assert datetime.fromisoformat(inv["scade_at"]) - datetime.fromisoformat(inv["creato_at"]) == timedelta(days=1)
    for giorni in (0, 31, -1):
        r = client.post(f"{A}/inviti", json={"giorni": giorni}, headers=master)
        assert r.status_code == 422, giorni
    assert client.post(f"{A}/inviti", json={"segreto": "scelto-io"}, headers=master).status_code == 422


def test_un_giocatore_non_gestisce_gli_inviti(client, master, p1):
    iid = invita(client, master)["invito"]["id"]
    for method, url, body in (("GET", f"{A}/inviti", None), ("POST", f"{A}/inviti", {}),
                              ("POST", f"{A}/inviti/{iid}/ritira", None)):
        assert client.request(method, url, json=body, headers=p1).status_code == 403, url
        assert client.request(method, url, json=body).status_code == 401, url


def test_le_regole_di_nome_utente_e_password_sono_quelle_degli_account(client, master):
    segreto = invita(client, master)["segreto"]
    casi = [("ab", "una-bella-frase", "Nome utente"), ("con spazi", "una-bella-frase", "Nome utente"),
            ("giocatore1", "una-bella-frase", "Esiste già"), ("GIOCATORE1", "una-bella-frase", "Esiste già"),
            ("marta", "corta", "almeno 8"), ("marta", "        ", "solo di spazi"), ("marta", "MARTA", "almeno 8"),
            ("martina1", "martina1", "uguale al nome utente"), ("marta", "é" * 40, "al massimo 72 byte")]
    for username, password, msg in casi:
        r = usa(client, segreto, username, password)
        assert r.status_code == 422 and msg in r.json()["detail"], (username, r.text)
    # un errore di validazione non consuma l'invito
    assert usa(client, segreto, "marta").status_code == 201
    assert usa(client, segreto, "x", "y", ruolo="master").status_code == 422  # campi in più rifiutati


def test_limite_ai_tentativi_sulla_rotta_pubblica(client, master):
    for n in range(config.LOGIN_MAX_FAILS):
        assert client.get(f"/api/auth/invito/sbagliato-{n}").status_code == 404
    r = client.get("/api/auth/invito/sbagliato-ancora")
    assert r.status_code == 429 and "Retry-After" in r.headers
    # anche un link giusto aspetta: il limite è per chi prova, non per il link
    segreto = invita(client, master)["segreto"]
    assert usa(client, segreto, "paziente").status_code == 429


def test_il_registro_dice_chi_ha_fatto_cosa_senza_segreti(client, master):
    out = invita(client, master, nome_suggerito="Ada")
    segreto, iid = out["segreto"], out["invito"]["id"]
    assert usa(client, segreto, "ada", "segreto-di-ada").status_code == 201
    altro = invita(client, master)["invito"]["id"]
    client.post(f"{A}/inviti/{altro}/ritira", headers=master)
    log = client.get(f"{A}/log", headers=master).json()
    azioni = [(e["actor"], e["action"], e["target"]) for e in log[:3]]
    assert azioni == [("master", "ritira", f"invito #{altro}"), ("master", "invita", f"invito #{altro}"),
                      ("ada", "iscrive", "ada")]
    assert f"#{iid} di master" in log[2]["detail"]
    nascita = next(e for e in log if e["action"] == "invita" and e["target"] == f"invito #{iid}")
    assert "Ada" in nascita["detail"]
    testo = str(log)
    assert segreto not in testo and "segreto-di-ada" not in testo and inviti.impronta(segreto) not in testo


def test_l_account_nato_da_un_invito_crea_il_suo_pg(client, master):
    r = usa(client, invita(client, master)["segreto"], "nina")
    h = H(r.json()["token"])
    assert client.get("/api/characters", headers=h).json() == []  # nessun PG: il frontend lo porta a /crea


@pytest.mark.revisione
def test_revisione_0111_avanti_e_indietro(client, master):
    """Indietro la tabella degli inviti si toglie (gli account nati da un invito restano); avanti torna vuota e lo
    schema coincide con i modelli."""
    from alembic import command
    from sqlalchemy import inspect
    from app.db import engine
    from migrations.runner import _config, prepara, verifica
    assert usa(client, invita(client, master)["segreto"], "resto").status_code == 201
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0110")
    with engine.begin() as conn:
        assert "invito" not in set(inspect(conn).get_table_names())
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0110"
    assert verifica(engine) == []
    login(client, "resto", "una-bella-frase")
    assert client.get(f"{A}/inviti?tutti=true", headers=master).json() == []
