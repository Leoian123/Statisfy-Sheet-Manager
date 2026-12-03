"""Finestra del Master «Mappa dei legami»: tipi configurabili e chi vede i legami nuovi."""
from tests.test_legami import _post, mondo  # noqa: F401

U = "/api/legami/impostazioni"


def _tipi(client, h):
    return {t["key"]: t for t in client.get("/api/legami", headers=h).json()["tipi"]}


def test_solo_master(client, p1):
    assert client.get(U, headers=p1).status_code == 403
    assert client.post(f"{U}/tipi", json={"label": "Patto"}, headers=p1).status_code == 403


def test_nuovo_tipo_rinomina_nascondi(client, master, p1, mondo):
    a, b = mondo["a"], mondo["b"]
    r = client.post(f"{U}/tipi", json={"label": "  Patto  di sangue ", "tono": "teso"}, headers=master)
    assert r.status_code == 201, r.text
    nuovo = r.json()["tipi"][-1]
    assert nuovo["label"] == "Patto di sangue" and nuovo["key"] == "x_patto_di_sangue" and not nuovo["base"]
    assert client.post(f"{U}/tipi", json={"label": "patto di SANGUE"}, headers=master).status_code == 409
    assert client.post(f"{U}/tipi", json={"label": "Amicizia"}, headers=master).status_code == 409
    # il giocatore lo vede e lo usa
    assert _tipi(client, p1)["x_patto_di_sangue"]["tono"] == "teso"
    r = _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo="x_patto_di_sangue")
    assert r.status_code == 201, r.text
    lid = r.json()["id"]
    assert _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo="inventato").status_code == 422
    # rinomina un tipo di base e nascondilo: i legami esistenti restano, i nuovi non lo scelgono
    r = client.patch(f"{U}/tipi/amicizia", json={"label": "Amico fidato", "nascosto": True}, headers=master)
    assert r.status_code == 200, r.text
    t = _tipi(client, p1)["amicizia"]
    assert t["label"] == "Amico fidato" and t["nascosto"]
    assert _post(client, p1, char_id=a, da=f"pg:{b}", a=f"pg:{a}", tipo="amicizia").status_code == 422
    assert client.patch(f"/api/legami/{lid}", json={"tipo": "amicizia"}, headers=p1).status_code == 422
    assert client.patch(f"/api/legami/{lid}", json={"nota": "ok", "tipo": "x_patto_di_sangue"}, headers=p1).status_code == 200
    # riordino
    keys = [t["key"] for t in client.patch(f"{U}/tipi/x_patto_di_sangue", json={"sposta": -1}, headers=master).json()["tipi"]]
    assert keys.index("x_patto_di_sangue") == len(keys) - 2
    # non si nascondono tutti
    for k in keys:
        r = client.patch(f"{U}/tipi/{k}", json={"nascosto": True}, headers=master)
    assert r.status_code == 422
    assert client.patch(f"{U}/tipi/nessuno", json={"tono": "teso"}, headers=master).status_code == 404


def test_elimina_e_sposta(client, master, mondo):
    a, b, n1 = mondo["a"], mondo["b"], mondo["n1"]
    client.post(f"{U}/tipi", json={"label": "Compare"}, headers=master)
    assert client.delete(f"{U}/tipi/amicizia", headers=master).status_code == 422   # di base
    l1 = _post(client, master, da=f"pg:{a}", a=f"pg:{b}", tipo="x_compare", nota="dal porto").json()["id"]
    l2 = _post(client, master, da=f"pg:{b}", a=f"pg:{a}", tipo="amicizia", nota="vecchi tempi").json()["id"]
    l3 = _post(client, master, da=f"png:{n1}", a=f"pg:{a}", tipo="lavoro").json()["id"]
    s = client.post("/api/legami/segreti", json={"legame_id": l1, "nota": "è una spia"}, headers=master).json()["id"]
    s3 = client.post("/api/legami/segreti", json={"legame_id": l3, "tipo": "x_compare"}, headers=master).json()["id"]
    st = client.get(U, headers=master).json()
    assert next(t for t in st["tipi"] if t["key"] == "x_compare")["usati"] == 1
    assert client.delete(f"{U}/tipi/x_compare", headers=master).status_code == 409
    assert client.delete(f"{U}/tipi/x_compare?sposta_in=x_compare", headers=master).status_code == 422
    r = client.delete(f"{U}/tipi/x_compare?sposta_in=amicizia", headers=master)
    assert r.status_code == 200, r.text
    assert "x_compare" not in {t["key"] for t in r.json()["tipi"]}
    m = client.get("/api/legami", headers=master).json()
    ids = {l["id"]: l for l in m["legami"]}
    # l1 era il doppione di l2: la nota e il segreto passano a l2
    assert l1 not in ids and "dal porto" in ids[l2]["nota"] and "vecchi tempi" in ids[l2]["nota"]
    assert ids[l2]["segreto"]["id"] == s
    assert ids[l3]["segreto"]["tipo"] == "amicizia" and ids[l3]["segreto"]["id"] == s3


def test_chi_vede_i_legami_nuovi(client, master, p1, p2, mondo):
    """D370: un legame è di chi lo prova. Nasce visibile solo all'autore e al Master, anche quello del Master e anche
    quando punta al PG di un altro giocatore; non è più un'impostazione, e «tutti» non c'è."""
    a, b = mondo["a"], mondo["b"]
    st = client.get(U, headers=master).json()
    assert "vis_master" not in st and "vis_giocatori" not in st
    assert client.put(U, json={"vis_master": "tutti"}, headers=master).status_code == 405
    assert _post(client, master, da=f"pg:{a}", a=f"pg:{b}").json()["visibilita"] == "nessuno"
    assert _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo="amore").json()["visibilita"] == "nessuno"
    assert _post(client, master, da=f"pg:{b}", a=f"pg:{a}", tipo="lavoro", visibilita="tutti").status_code == 422
    assert client.get(f"/api/legami?char_id={b}", headers=p2).json()["legami"] == []  # né del Master né di Kelvin
    rie = client.get(U, headers=master).json()["riepilogo"]
    assert rie["legami"] == 2 and rie["legami_giocatori"] == 1 and rie["legami_giocatori_privati"] == 1
