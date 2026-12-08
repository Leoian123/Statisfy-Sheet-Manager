"""D502: la libreria della Forgia si modifica. `PUT /api/forge/entries/{id}` riscrive un incontro con la bozza del
wizard, validata come `POST /entries`; l'id e la storia restano; un incontro avviato o chiuso non si riscrive; solo il
Master. Il wizard non sceglie più tutti i PG: «Tutto il gruppo» legge `meta.gruppo`."""
from test_forge import encounter_draft, save


def put(client, h, eid, kind, draft):
    return client.put(f"/api/forge/entries/{eid}", json={"kind": kind, "draft": draft}, headers=h)


def _incontro(client, master):
    chars = client.get("/api/forge/meta", headers=master).json()["characters"]
    r = save(client, master, "encounters", encounter_draft([chars[0]["id"]]))
    assert r.status_code == 201, r.text
    return r.json()["entry"], chars


def test_modifica_tiene_id_e_cambia_contenuto(client, master):
    e, chars = _incontro(client, master)
    d = {**encounter_draft([chars[0]["id"], chars[1]["id"]]), "name": "Agguato al ponte", "place": "Ponte vecchio",
         "masterDiff": "Difficile", "hooks": "Un collare con lo stemma"}
    d["creatures"][0]["count"] = 1
    r = put(client, master, e["id"], "encounters", d)
    assert r.status_code == 200, r.text
    nuova = r.json()["entry"]
    assert nuova["id"] == e["id"] and nuova["name"] == "Agguato al ponte"
    assert nuova["data"]["party"] == [chars[0]["id"], chars[1]["id"]] and nuova["data"]["creatures"][0]["count"] == 1
    assert nuova["data"]["difficulty"]["label"] == "Difficile" and nuova["data"]["difficulty"]["byMaster"]
    assert " · 1 creatura · " in nuova["summary"] and nuova["created_at"] == e["created_at"]
    # la storia resta e si allunga: l'evento della creazione e quello della modifica
    testi = [x["text"] for x in nuova["data"]["events"]]
    assert len(testi) == 2 and "modificato" in testi[-1]
    lib = client.get("/api/forge/library?kind=encounters", headers=master).json()
    assert [x["id"] for x in lib] == [e["id"]] and lib[0]["name"] == "Agguato al ponte"


def test_modifica_valida_come_il_salvataggio(client, master):
    e, chars = _incontro(client, master)
    senza_pg = encounter_draft([])
    assert save(client, master, "encounters", senza_pg).status_code == 422
    r = put(client, master, e["id"], "encounters", senza_pg)
    assert r.status_code == 422 and "Passo 2" in r.text
    assert put(client, master, e["id"], "encounters", {**encounter_draft([chars[0]["id"]]), "name": ""}).status_code == 422
    assert put(client, master, e["id"], "encounters", {"nope": 1} | encounter_draft([chars[0]["id"]])).status_code == 200  # come POST: la bozza è libera
    assert client.put(f"/api/forge/entries/{e['id']}", json={"kind": "encounters", "draft": {}, "extra": 1},
                      headers=master).status_code == 422  # il corpo è quello di POST (extra vietati)
    assert put(client, master, e["id"], "npcs", encounter_draft([chars[0]["id"]])).status_code == 422  # il tipo non cambia
    assert put(client, master, 999999, "encounters", encounter_draft([chars[0]["id"]])).status_code == 404
    # la voce resta com'era dopo i rifiuti
    lib = client.get("/api/forge/library?kind=encounters", headers=master).json()
    assert lib[0]["name"] == "Imboscata al guado"


def test_solo_il_master(client, master, p1):
    e, chars = _incontro(client, master)
    assert put(client, p1, e["id"], "encounters", encounter_draft([chars[0]["id"]])).status_code == 403
    assert client.put(f"/api/forge/entries/{e['id']}", json={"kind": "encounters", "draft": {}}).status_code == 401


def test_incontro_avviato_o_chiuso_non_si_riscrive(client, master):
    e, chars = _incontro(client, master)
    assert client.post(f"/api/forge/encounters/{e['id']}/live", json={"action": "start"}, headers=master).status_code == 200
    assert put(client, master, e["id"], "encounters", encounter_draft([chars[0]["id"]])).status_code == 409
    # sospeso: gli esemplari ci sono già, con le loro ferite
    assert client.post(f"/api/forge/encounters/{e['id']}/live", json={"action": "stop"}, headers=master).status_code == 200
    assert put(client, master, e["id"], "encounters", encounter_draft([chars[0]["id"]])).status_code == 409
    e2, _ = _incontro(client, master)
    assert client.post(f"/api/forge/encounters/{e2['id']}/close", json={"mode": "intera"}, headers=master).status_code == 200
    assert put(client, master, e2["id"], "encounters", encounter_draft([chars[0]["id"]])).status_code == 409


def test_le_voci_di_un_catalogo_non_si_riscrivono_qui(client, master):
    race = {"name": "Nani di prova", "origin": "Montagne", "desc": "Artigiani della forgia, resistenza leggendaria.",
            "traits": [], "mods": [{"code": "VIT", "val": 30}], "langs": "Comune", "life": 300, "rel": []}
    r = save(client, master, "races", race)
    assert r.status_code == 201, r.text
    r = put(client, master, r.json()["entry"]["id"], "races", {**race, "name": "Nani riscritti"})
    assert r.status_code == 422 and "catalogo" in r.text


def test_meta_gruppo_sono_id_di_pg(client, master):
    meta = client.get("/api/forge/meta", headers=master).json()
    ids = {c["id"] for c in meta["characters"]}
    assert isinstance(meta["gruppo"], list) and set(meta["gruppo"]) <= ids
