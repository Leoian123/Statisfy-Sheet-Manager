"""D516: il nome del mondo della campagna («Aethermoor»), un dato del Master.

- ogni utente lo legge con il nome della campagna; il seed lo scrive come la revisione 0128;
- solo il Master lo cambia; vuoto lo toglie (non definito); il cambio lascia un segno nel registro dell'amministrazione."""
from app import seed


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def test_il_mondo_arriva_a_ogni_utente(client, p1):
    c = _ok(client.get("/api/table/campagna", headers=p1))
    assert c["nome"] and c["mondo"] == seed.MONDO_DI_PARTENZA


def test_solo_il_master_lo_cambia(client, master, p1):
    assert client.patch("/api/table/campagna", json={"mondo": "Altrove"}, headers=p1).status_code == 403
    assert client.patch("/api/table/campagna", json={"mondo": "Altrove"}).status_code == 401
    assert _ok(client.get("/api/table/campagna", headers=p1))["mondo"] == seed.MONDO_DI_PARTENZA


def test_il_master_lo_scrive_e_lo_toglie(client, master, p1):
    c = _ok(client.patch("/api/table/campagna", json={"mondo": "  Valheim  "}, headers=master))
    assert c["mondo"] == "Valheim"
    assert _ok(client.get("/api/table/campagna", headers=p1))["mondo"] == "Valheim"
    log = _ok(client.get("/api/admin/log", headers=master))
    assert log[0]["action"] == "mondo" and "Valheim" in log[0]["detail"]
    # vuoto = non definito
    assert _ok(client.patch("/api/table/campagna", json={"mondo": "   "}, headers=master))["mondo"] is None
    assert _ok(client.patch("/api/table/campagna", json={"mondo": None}, headers=master))["mondo"] is None
    # troppo lungo: rifiutato
    assert client.patch("/api/table/campagna", json={"mondo": "x" * 121}, headers=master).status_code == 422
    _ok(client.patch("/api/table/campagna", json={"mondo": seed.MONDO_DI_PARTENZA}, headers=master))
