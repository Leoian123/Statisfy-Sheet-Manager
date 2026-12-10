"""D496: PNG, segnaposto, legami e membri in una richiesta sola; tutto o niente; la prova non lascia niente."""
from conftest import tipo_legame

O = "/api/organizzazioni"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _org(client, master, nome="Bottega dei Ferraguto"):
    tipo = next(t for t in _ok(client.get(f"{O}/tipi", headers=master)) if t["nome"] == "Associazione")
    org = _ok(client.post(O, json={"nome": nome, "tipo_id": tipo["id"]}, headers=master), 201)
    return org["id"]


def _famiglia(pos_id, oid, pg):
    return {
        "png": [
            {"rif": "fabbro", "ruolo": "fabbro", "zona": "alba-chiara", "nome": "Bram Ferraguto", "livello": 6, "genere": "m",
             "possedimento_id": pos_id, "campi": {"vuole": "un apprendista che resti"}},
            {"rif": "figlia", "ruolo": "cittadino", "regno": "valeria", "insediamento": "villaggio", "eta": "ragazzo", "nome": "Lia Ferraguto", "genere": "f"},
        ],
        "persone": [{"rif": "madre", "nome": "la madre di Bram", "nota": "morta da anni; idea di parentela"}],
        "legami": [
            {"da": "@figlia", "a": "@fabbro", "tipo_id": tipo_legame("amicizia"), "nota": "padre e figlia", "reciproco": True},
            {"da": "@fabbro", "a": "@madre", "tipo_id": tipo_legame("debito")},
            {"da": "@fabbro", "a": f"pg:{pg}", "tipo_id": tipo_legame("amicizia"), "visibile_a": [pg]},
            {"da": "@fabbro", "a": f"org:{oid}", "tipo_id": tipo_legame("amicizia")},
        ],
        "membri": [{"chi": "@fabbro", "organizzazione_id": oid}, {"chi": "@figlia", "organizzazione_id": oid}],
    }


def test_una_famiglia_in_una_richiesta(client, master, p1):
    pg = client.get("/api/characters", headers=p1).json()[0]["id"]
    pos = _ok(client.get("/api/regni/possedimenti", headers=master))[0]
    oid = _org(client, master)
    prima = len(_ok(client.get("/api/png/schede", headers=master)))
    # la prova controlla tutto e non lascia niente
    prova = _ok(client.post("/api/png/in-blocco", json=_famiglia(pos["id"], oid, pg) | {"prova": True}, headers=master))
    assert prova["prova"] and prova["testo"].startswith("Prova riuscita")
    assert len(_ok(client.get("/api/png/schede", headers=master))) == prima
    assert "la madre di Bram" not in str(_ok(client.get("/api/legami", headers=master)))
    out = _ok(client.post("/api/png/in-blocco", json=_famiglia(pos["id"], oid, pg), headers=master))
    assert out["testo"] == "Creati 2 PNG, 1 persone, 4 legami, 2 membri"
    fabbro = out["png"][0]
    assert fabbro["nome"] == "Bram Ferraguto" and fabbro["livello"] == 6 and fabbro["possedimento"]["id"] == pos["id"]
    assert out["legami"][1]["a"] == out["persone"][0]["key"]
    m = _ok(client.get("/api/legami", headers=master))
    keys = {n["key"] for n in m["nodi"]}
    assert {fabbro["key"], out["png"][1]["key"], out["persone"][0]["key"], f"org:{oid}"} <= keys
    # il giocatore vede solo il legame che gli è stato mostrato
    v = _ok(client.get(f"/api/legami?char_id={pg}", headers=p1))
    assert [(l["da"], l["a"]) for l in v["legami"]] == [(fabbro["key"], f"pg:{pg}")]
    membri = {x["nome"] for x in _ok(client.get(f"{O}/{oid}", headers=master))["membri"]}
    assert {"Bram Ferraguto", "Lia Ferraguto"} <= membri
    scheda = next(n for n in _ok(client.get("/api/png/schede", headers=master)) if n["id"] == fabbro["id"])
    assert scheda["scheda"]["vuole"] == "un apprendista che resti"


def test_tutto_o_niente(client, master, p1):
    pg = client.get("/api/characters", headers=p1).json()[0]["id"]
    pos = _ok(client.get("/api/regni/possedimenti", headers=master))[0]
    oid = _org(client, master, "Gilda dei vetrai")
    prima = len(_ok(client.get("/api/png/schede", headers=master)))
    corpo = _famiglia(pos["id"], oid, pg)
    corpo["legami"][2]["tipo_id"] = 999999
    r = client.post("/api/png/in-blocco", json=corpo, headers=master)
    assert r.status_code == 422 and "Niente è stato creato. Legame 3 di 4" in r.text
    assert len(_ok(client.get("/api/png/schede", headers=master))) == prima
    assert "la madre di Bram" not in str(_ok(client.get("/api/legami", headers=master)))
    # rif sconosciuto, rif ripetuto, organizzazione che non c'è, possedimento che non c'è
    for guasto, attesa in (
        (lambda c: c["legami"][0].update(da="@zio"), "«@zio» non è un rif"),
        (lambda c: c["persone"][0].update(rif="fabbro"), "già usato"),
        (lambda c: c["membri"][1].update(organizzazione_id=999999), "Membro 2 di 2"),
        (lambda c: c["png"][1].update(possedimento_id=999999), "PNG 2 di 2"),
    ):
        c = _famiglia(pos["id"], oid, pg)
        guasto(c)
        r = client.post("/api/png/in-blocco", json=c, headers=master)
        assert r.status_code == 422 and attesa in r.text, r.text
    assert len(_ok(client.get("/api/png/schede", headers=master))) == prima
    # solo il Master
    assert client.post("/api/png/in-blocco", json=_famiglia(pos["id"], oid, pg), headers=p1).status_code == 403


def test_il_vocabolario_per_chi_scrive_la_richiesta(client, master, p1):
    oid = _org(client, master)
    v = _ok(client.get("/api/png/in-blocco/vocabolario", headers=master))
    assert "fabbro" in v["ruoli"] and "ragazzo" in v["eta"] and "valeria" in v["regni"] and v["insediamenti"]
    assert {"tipo_id": tipo_legame("amicizia"), "nome": "Amicizia"} in v["tipi_legame"]
    assert any(o["organizzazione_id"] == oid and o["key"] == f"org:{oid}" for o in v["organizzazioni"])
    assert v["possedimenti"] and v["pg"] and all(x["key"].startswith("png:") for x in v["png"])
    assert client.get("/api/png/in-blocco/vocabolario", headers=p1).status_code == 403
