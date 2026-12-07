"""D499: il tiro che mostra la sua matematica — soglia e dichiarazione sulla richiesta, esito calcolato, rettifiche
del Master, oggetti posseduti e valori derivati allegati."""
from app.esito_tiro import esito
from conftest import login
from test_api import kelvin_id
from test_table import fixed_dice


def _oggetto(client, master, nome: str, pg_id: int) -> int:
    oid = client.post("/api/catalogo/oggetti", json={"nome": nome, "rarita": "comune"}, headers=master)
    assert oid.status_code == 201, oid.text
    r = client.post("/api/oggetti/dai", json={"oggetto_id": oid.json()["id"], "portatore": {"tipo": "pg", "id": pg_id}},
                    headers=master)
    assert r.status_code == 200, r.text
    return r.json()["ids"][0]


def test_esito_puro():
    assert esito(70, 45, "sopra") == {"riuscito": True, "margine": 25}
    assert esito(45, 45, "sopra")["riuscito"] and esito(45, 45, "sotto")["riuscito"]
    assert esito(46, 45, "sotto") == {"riuscito": False, "margine": 1}
    assert esito(70, None, "sopra") is None and esito(70, 45, None) is None


def test_richiesta_con_soglia_ed_esito(client, master, p1, monkeypatch):
    kid = kelvin_id(client, p1)
    q = client.post("/api/table/requests", headers=master,
                    json={"char_id": kid, "what": "Scassinare", "soglia": 45, "call": "sopra"}).json()
    assert (q["soglia"], q["call"]) == (45, "sopra")
    # la dichiarazione chiesta dal Master vale: un tiro «sotto» non risponde
    r = client.post(f"/api/table/characters/{kid}/rolls", headers=p1, json={"call": "sotto", "request_id": q["id"]})
    assert r.status_code == 422
    ist = _oggetto(client, master, "Kit da Scasso di prova", kid)
    der = client.get(f"/api/characters/{kid}", headers=p1).json()["derived"][0]
    fixed_dice(monkeypatch, 6, 8)  # 68
    r = client.post(f"/api/table/characters/{kid}/rolls", headers=p1, json={
        "call": "sopra", "request_id": q["id"],
        "mods": [{"kind": "Oggetto", "istanza_id": ist, "mod": 2, "text": "Scasso"},
                 {"kind": "Derivata", "key": der["key"], "mod": 3}]})
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["total"] == 73 and b["soglia"] == 45 and b["esito"] == {"riuscito": True, "margine": 28}
    kinds = {m["kind"]: m for m in b["mods"]}
    assert kinds["Oggetto"]["name"] == "Kit da Scasso di prova" and kinds["Oggetto"]["istanza_id"] == ist
    assert kinds["Derivata"]["name"] == der["label"]
    req = client.get("/api/table/requests", headers=p1).json()[0]
    assert req["roll_esito"] == {"riuscito": True, "margine": 28}

    # la rettifica del Master: il calcolo di allora resta, l'esito cambia
    url = f"/api/table/rolls/{b['id']}/rettifiche"
    assert client.post(url, headers=p1, json={"mod": -5, "motivo": "Buio"}).status_code == 403
    assert client.post(url, headers=master, json={"motivo": "Niente"}).status_code == 422
    out = client.post(url, headers=master, json={"mod": -10, "soglia": 70, "motivo": "La serratura è nanica"})
    assert out.status_code == 201, out.text
    o = out.json()
    assert o["total"] == 73 and o["totale_finale"] == 63 and o["soglia_finale"] == 70
    assert o["esito"] == {"riuscito": False, "margine": 7}
    assert [x["motivo"] for x in o["rettifiche"]] == ["La serratura è nanica"]
    visto = client.get("/api/table/rolls", headers=p1).json()[0]
    assert visto["esito"]["riuscito"] is False and visto["rettifiche"][0]["mod"] == -10
    assert client.get("/api/table/requests", headers=p1).json()[0]["roll_esito"]["riuscito"] is False


def test_allegati_non_validi(client, master, p1, p2):
    kid = kelvin_id(client, p1)
    altrui = _oggetto(client, master, "Lanterna di prova", next(
        c["id"] for c in client.get("/api/characters", headers=p2).json() if c["name"] == "Eric"))
    mio = _oggetto(client, master, "Corda di prova", kid)
    url = f"/api/table/characters/{kid}/rolls"
    post = lambda mods: client.post(url, headers=p1, json={"call": "sopra", "mods": mods})
    assert post([{"kind": "Oggetto", "istanza_id": altrui, "mod": 1}]).status_code == 422
    assert post([{"kind": "Oggetto", "mod": 1}]).status_code == 422
    assert post([{"kind": "Oggetto", "istanza_id": mio, "mod": 1}] * 2).status_code == 422
    assert post([{"kind": "Derivata", "key": "nonesiste", "mod": 1}]).status_code == 422
    # tiro libero: nessuna soglia, nessun esito
    b = post([{"kind": "Oggetto", "istanza_id": mio, "mod": 1}]).json()
    assert b["soglia"] is None and b["esito"] is None and b["rettifiche"] == []
