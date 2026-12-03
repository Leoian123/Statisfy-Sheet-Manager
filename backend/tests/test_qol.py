"""Riposo del gruppo (POST /api/forge/party/rest), solo Master. Dal passo 6c-3 (D56) il riposo fa passare il tempo nel
contesto del riposo, per la durata indicata dal Master: le risorse si rigenerano con le regole di quel contesto (i
valori di partenza le riportano al massimo in 8 ore), gli status scalano e scadono, le ricariche tornano pronte.
Gli status che non scadono restano: li toglie il riposo solo se la loro definizione lo dice (tests/test_passo6c3.py)."""
import pytest
from app import ricariche as RIC
from app.db import SessionLocal
from app.models import Character
from conftest import rettifica
from test_ki import char_id, der, get
from test_passo7b import dai, nuova


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def hurt(client, h, cid, amount=500):
    """Il Master toglie `amount` HP con una rettifica (D225; prima: «Danno» della plancia)."""
    return rettifica(client, h, cid, "HP", get(client, h, cid)["resources"]["hp"] - amount)["character"]


def add_effect(client, h, cid, **kw):
    r = client.post(f"/api/status/portatori/pg/{cid}", json={"status": "Veleno", "durata_s": 18, "valore": 10, **kw}, headers=h)
    assert r.status_code == 201, r.text


def test_rest_whole_party(client, master):
    kid, cid = char_id(client, master, "Kelvin"), char_id(client, master, "Corax")
    hurt(client, master, kid)
    add_effect(client, master, kid)
    rettifica(client, master, cid, "KI", get(client, master, cid)["resources"]["ki"] - 100)
    client.post(f"/api/characters/{kid}/combat/end-turn", headers=master)
    aid, altra = (nuova(client, master, "skill", nome) for nome in ("Colpo secco", "Colpo raro"))
    for x in (aid, altra):
        dai(client, master, x, pid=kid)
    with SessionLocal() as db:  # due ricariche che otto ore consumano: una a turni e una lunga di sei ore
        pg = db.get(Character, kid)
        RIC.imposta(db, pg, aid, 12)
        RIC.imposta(db, pg, altra, 6 * 3600, lunga=True)
        db.commit()
    assert len(get(client, master, kid)["combat"]["cooldowns"]) == 2

    r = client.post("/api/forge/party/rest", json={}, headers=master)
    assert r.status_code == 200, r.text
    out = r.json()
    assert {x["name"] for x in out["rested"]} >= {"Kelvin", "Corax"}
    assert out["secondi"] == 8 * 3600 and out["contesto"]["nome"] == "Riposo"  # la durata proposta dal catalogo

    k = get(client, master, kid)
    assert k["resources"]["hp"] == der(k, "hp")["value"]
    assert k["combat"]["cooldowns"] == [] and k["combat"]["turn"] == 1 and "effects" not in k["combat"]
    # in otto ore il Veleno ha agito nei due turni che gli restavano ed è terminato; le ricariche sono tornate pronte
    riga = k["combat"]["log"][-1].split(" · ", 1)[1]
    assert riga.startswith("Riposo di 8 h: HP +") and "Veleno −20 HP" in riga and "status terminati: Veleno" in riga
    assert k["status"] == []
    c = get(client, master, cid)
    assert c["resources"]["ki"] == der(c, "ki")["value"]
    # chi non ha la statistica KI non riceve una risorsa KI
    assert "ki" not in k["resources"]


def test_rest_selected_keeps_what_does_not_expire(client, master):
    kid, eid = char_id(client, master, "Kelvin"), char_id(client, master, "Eric")
    hurt(client, master, kid)
    r = client.post(f"/api/status/portatori/pg/{kid}", json={"status": "Marchio", "perenne": True, "valore": 10}, headers=master)
    assert r.status_code == 201, r.text
    before_eric = get(client, master, eid)["resources"]["hp"]
    hurt(client, master, eid, 100)

    r = client.post("/api/forge/party/rest", json={"char_ids": [kid]}, headers=master)
    assert r.status_code == 200, r.text
    assert [x["id"] for x in r.json()["rested"]] == [kid]
    k = get(client, master, kid)
    assert k["resources"]["hp"] == der(k, "hp")["value"]
    assert [s["nome"] for s in k["status"]] == ["Marchio"]  # uno status perenne resta: il riposo non lo toglie
    # Eric non era tra i scelti: resta ferito
    assert get(client, master, eid)["resources"]["hp"] < before_eric


def test_rest_clears_death_outcome(client, master):
    kid = char_id(client, master, "Kelvin")
    r = client.post(f"/api/characters/{kid}/death", json={"hubris": False, "respawn": "checkpoint"}, headers=master)
    assert r.status_code == 200, r.text
    assert get(client, master, kid)["death"]
    client.post("/api/forge/party/rest", json={"char_ids": [kid]}, headers=master)
    assert not get(client, master, kid)["death"]


def test_rest_is_master_only(client, p1):
    kid = char_id(client, p1, "Kelvin")
    r = client.post("/api/forge/party/rest", json={"char_ids": [kid]}, headers=p1)
    assert r.status_code == 403


def test_rest_validation(client, master):
    assert client.post("/api/forge/party/rest", json={"char_ids": [999999]}, headers=master).status_code == 404
    assert client.post("/api/forge/party/rest", json={"char_ids": "tutti"}, headers=master).status_code == 422
    assert client.post("/api/forge/party/rest", json={"extra": 1}, headers=master).status_code == 422
    assert client.post("/api/forge/party/rest", json={"char_ids": list(range(201))}, headers=master).status_code == 422
    # la durata è un numero intero di secondi maggiore di zero, al massimo un anno; `clear_effects` non esiste più
    for corpo in ({"secondi": 0}, {"secondi": -5}, {"secondi": 1.5}, {"secondi": "otto ore"}, {"secondi": 367 * 86400},
                  {"clear_effects": True}):
        assert client.post("/api/forge/party/rest", json=corpo, headers=master).status_code == 422, corpo
    # elenco vuoto: nessuno riposa, nessun errore
    r = client.post("/api/forge/party/rest", json={"char_ids": []}, headers=master)
    assert r.status_code == 200 and r.json()["rested"] == []
