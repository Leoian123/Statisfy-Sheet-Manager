"""Finestra del Master «Mappa dei legami»: i tipi di legame (voci del catalogo, D519) e chi vede i legami nuovi."""
from tests.test_legami import _post, mondo  # noqa: F401
from conftest import tipo_legame

U = "/api/legami/impostazioni"


def _tipi(client, h):
    return {t["id"]: t for t in client.get("/api/legami", headers=h).json()["tipi"]}


def _per_nome(st, nome):
    return next(t for t in st["tipi"] if t["nome"] == nome)


def test_solo_master(client, p1):
    assert client.get(U, headers=p1).status_code == 403
    assert client.post(f"{U}/tipi", json={"nome": "Patto"}, headers=p1).status_code == 403


def test_nuovo_tipo_rinomina_nascondi(client, master, p1, mondo):
    a, b = mondo["a"], mondo["b"]
    amicizia = tipo_legame("amicizia")
    r = client.post(f"{U}/tipi", json={"nome": "  Patto  di sangue ", "tono": "teso"}, headers=master)
    assert r.status_code == 201, r.text
    assert [t["tono"] for t in r.json()["toni"]] == ["positivo", "neutro", "teso", "negativo"]
    patto = _per_nome(r.json(), "Patto di sangue")["id"]
    assert r.json()["tipi"][-1]["id"] == patto
    assert client.post(f"{U}/tipi", json={"nome": "patto di SANGUE"}, headers=master).status_code == 422
    assert client.post(f"{U}/tipi", json={"nome": "Amicizia"}, headers=master).status_code == 422
    assert client.post(f"{U}/tipi", json={"nome": "Altro", "tono": "viola"}, headers=master).status_code == 422
    # il giocatore lo vede e lo usa
    assert _tipi(client, p1)[patto]["tono"] == "teso"
    r = _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo_id=patto)
    assert r.status_code == 201, r.text
    lid = r.json()["id"]
    assert _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo_id=999999).status_code == 422
    # rinomina un tipo di partenza e nascondilo: i legami esistenti restano, i nuovi non lo scelgono
    r = client.patch(f"{U}/tipi/{amicizia}", json={"nome": "Amico fidato", "archiviata": True}, headers=master)
    assert r.status_code == 200, r.text
    t = _tipi(client, p1)[amicizia]
    assert t["nome"] == "Amico fidato" and t["archiviata"]
    assert _post(client, p1, char_id=a, da=f"pg:{b}", a=f"pg:{a}", tipo_id=amicizia).status_code == 422
    assert client.patch(f"/api/legami/{lid}", json={"tipo_id": amicizia}, headers=p1).status_code == 422
    assert client.patch(f"/api/legami/{lid}", json={"nota": "ok", "tipo_id": patto}, headers=p1).status_code == 200
    # e si riattiva
    r = client.patch(f"{U}/tipi/{amicizia}", json={"archiviata": False}, headers=master)
    assert not _per_nome(r.json(), "Amico fidato")["archiviata"]
    # riordino
    ids = [t["id"] for t in client.patch(f"{U}/tipi/{patto}", json={"sposta": -1}, headers=master).json()["tipi"]]
    assert ids.index(patto) == len(ids) - 2
    # non si nascondono tutti
    for k in ids:
        r = client.patch(f"{U}/tipi/{k}", json={"archiviata": True}, headers=master)
    assert r.status_code == 422
    assert client.patch(f"{U}/tipi/999999", json={"tono": "teso"}, headers=master).status_code == 404


def test_unisci_e_sposta(client, master, mondo):
    a, b, n1 = mondo["a"], mondo["b"], mondo["n1"]
    amicizia, lavoro = tipo_legame("amicizia"), tipo_legame("lavoro")
    compare = _per_nome(client.post(f"{U}/tipi", json={"nome": "Compare"}, headers=master).json(), "Compare")["id"]
    l1 = _post(client, master, da=f"pg:{a}", a=f"pg:{b}", tipo_id=compare, nota="dal porto").json()["id"]
    l2 = _post(client, master, da=f"pg:{b}", a=f"pg:{a}", tipo_id=amicizia, nota="vecchi tempi").json()["id"]
    l3 = _post(client, master, da=f"png:{n1}", a=f"pg:{a}", tipo_id=lavoro).json()["id"]
    s = client.post("/api/legami/segreti", json={"legame_id": l1, "nota": "è una spia"}, headers=master).json()["id"]
    s3 = client.post("/api/legami/segreti", json={"legame_id": l3, "tipo_id": compare}, headers=master).json()["id"]
    st = client.get(U, headers=master).json()
    assert _per_nome(st, "Compare")["usati"] == 1 and _per_nome(st, "Compare")["segreti"] == 1
    assert client.delete(f"{U}/tipi/{compare}", headers=master).status_code == 409
    assert client.delete(f"{U}/tipi/{compare}?sposta_in={compare}", headers=master).status_code == 422
    r = client.delete(f"{U}/tipi/{compare}?sposta_in={amicizia}", headers=master)
    assert r.status_code == 200, r.text
    # la voce non si cancella: resta archiviata, senza legami
    x = _per_nome(r.json(), "Compare")
    assert x["archiviata"] and x["usati"] == 0 and x["segreti"] == 0
    m = client.get("/api/legami", headers=master).json()
    ids = {l["id"]: l for l in m["legami"]}
    # l1 era il doppione di l2: la nota e il segreto passano a l2
    assert l1 not in ids and "dal porto" in ids[l2]["nota"] and "vecchi tempi" in ids[l2]["nota"]
    assert ids[l2]["segreto"]["id"] == s
    assert ids[l3]["segreto"]["tipo_id"] == amicizia and ids[l3]["segreto"]["id"] == s3
    # un tipo che nessuno usa si toglie senza `sposta_in`
    vuoto = _per_nome(client.post(f"{U}/tipi", json={"nome": "Vuoto"}, headers=master).json(), "Vuoto")["id"]
    assert _per_nome(client.delete(f"{U}/tipi/{vuoto}", headers=master).json(), "Vuoto")["archiviata"]


def test_chi_vede_i_legami_nuovi(client, master, p1, p2, mondo):
    """D370: un legame è di chi lo prova. Nasce visibile solo all'autore e al Master, anche quello del Master e anche
    quando punta al PG di un altro giocatore; non è più un'impostazione, e «tutti» non c'è."""
    a, b = mondo["a"], mondo["b"]
    st = client.get(U, headers=master).json()
    assert "vis_master" not in st and "vis_giocatori" not in st
    assert client.put(U, json={"vis_master": "tutti"}, headers=master).status_code == 405
    assert _post(client, master, da=f"pg:{a}", a=f"pg:{b}").json()["visibilita"] == "nessuno"
    assert _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo_id=tipo_legame("amore")).json()["visibilita"] == "nessuno"
    assert _post(client, master, da=f"pg:{b}", a=f"pg:{a}", tipo_id=tipo_legame("lavoro"), visibilita="tutti").status_code == 422
    assert client.get(f"/api/legami?char_id={b}", headers=p2).json()["legami"] == []  # né del Master né di Kelvin
    rie = client.get(U, headers=master).json()["riepilogo"]
    assert rie["legami"] == 2 and rie["legami_giocatori"] == 1 and rie["legami_giocatori_privati"] == 1
