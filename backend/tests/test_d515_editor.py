"""D515, blocco 3 (P-6): l'editor dei preset (`/api/preset`) e le rotte di Mondo › PNG per id."""
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Voce


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _id(tipo, nome):
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == tipo, Voce.nome == nome))


def test_il_catalogo_dei_png_da_gli_id(client, master):
    cat = _ok(client.get("/api/png/catalogo", headers=master))
    fabbro = next(r for r in cat["ruoli"] if r["chiave"] == "fabbro")
    assert fabbro["id"] == _id("preset", "Fabbro") and fabbro["nome"] == "Fabbro"
    assert fabbro["eredita_id"] == _id("preset", "Cittadino")
    nano = next(r for r in cat["razze"] if r["chiave"] == "nano")
    assert nano["id"] == _id("razza", "Nano")
    assert next(r for r in cat["insediamenti"] if r["chiave"] == "citta")["id"] == _id("tipo_possedimento", "Città")
    zona = next(z for z in cat["zone"] if z["chiave"] == "alba-chiara")
    assert zona["id"] and zona["nome"] == "Alba Chiara"
    assert all(r["id"] for r in cat["regni"])


def test_componi_e_nuovo_per_id_come_per_chiave(client, master):
    cat = _ok(client.get("/api/png/catalogo", headers=master))
    ids = {k: {r["chiave"]: r["id"] for r in cat[k]} for k in ("ruoli", "eta", "razze", "regni", "insediamenti", "zone")}
    per_chiave = _ok(client.post("/api/png/componi", headers=master, json={
        "ruolo": "fabbro", "eta": "anziano", "razza": "nano", "regno": "valeria", "insediamento": "citta"}))
    per_id = _ok(client.post("/api/png/componi", headers=master, json={
        "ruolo_id": ids["ruoli"]["fabbro"], "eta_id": ids["eta"]["anziano"], "razza_id": ids["razze"]["nano"],
        "regno_id": ids["regni"]["valeria"], "insediamento_id": ids["insediamenti"]["citta"]}))
    assert per_id == per_chiave
    a = _ok(client.post("/api/png/nuovo", headers=master, json={"ruolo": "guardia", "zona": "alba-chiara", "seme": 7}))
    b = _ok(client.post("/api/png/nuovo", headers=master, json={
        "ruolo_id": ids["ruoli"]["guardia"], "zona_id": ids["zone"]["alba-chiara"], "seme": 7}))
    assert a["scheda"] == b["scheda"]
    # l'id vince sulla chiave; un id che non è del suo aspetto è un rifiuto
    c = _ok(client.post("/api/png/componi", headers=master, json={"ruolo": "fabbro", "ruolo_id": ids["ruoli"]["guardia"],
                                                                   "zona_id": ids["zone"]["alba-chiara"]}))
    assert c["strati"]["ruolo"] == "guardia"
    r = client.post("/api/png/componi", headers=master, json={"ruolo_id": ids["eta"]["adulto"]})
    assert r.status_code == 422 and "ruolo_id" in r.text
    assert client.post("/api/png/componi", headers=master, json={"eta": "adulto"}).status_code == 422
    v = _ok(client.get(f"/api/png/confronta/{ids['ruoli']['fabbro']}", headers=master))
    assert v["ruolo"] == "fabbro" and "nano" in v["varianti"]
    co = _ok(client.post("/api/png/comparse", headers=master, json={
        "zona_id": ids["zone"]["alba-chiara"], "quante": 3, "ruoli_id": [ids["ruoli"]["contadino"]], "seme": 3}))
    assert {x["ruolo"] for x in co["comparse"]} == {"contadino"}


def test_l_editor_crea_modifica_e_archivia_un_preset(client, master):
    sez = _ok(client.get("/api/preset", headers=master))
    assert len(sez["preset"]) == 57 and sez["telaio"]["mestiere"] == "mestiere"
    fabbro = next(p for p in sez["preset"] if p["nome"] == "Fabbro")
    assert fabbro["aspetto"] == "Ruolo" and fabbro["eredita"] == "Cittadino"
    assert any(x["nome"] == "Forgia" and x["grado_min"] == 6 and x["elenco"] == "mestiere" for x in fabbro["pezzi"])
    villaggio = next(p for p in sez["preset"] if p["nome"] == "Guardia (villaggio)")
    assert {a["tipo"] for a in villaggio["ambiti"]} == {"preset", "tipo_possedimento"}
    ruolo = next(e["id"] for e in sez["etichette"] if e["nome"] == "Ruolo")
    forgia = next(x["id"] for x in sez["pezzi"] if x["nome"] == "Forgia")
    corpo = {"nome": "Mugnaio", "descrizione": "macina il grano del paese", "aspetto_id": ruolo,
             "eredita_id": fabbro["eredita_id"],
             "dati": {"corporatura": "robusta", "livello": [5, 30], "nomi": {"stile": "di paese", "m": ["Ugo"], "f": ["Ida"]},
                      "gruppi": {"Attrezzi": 1}},
             "fonti": {"livello": "PROPOSTA: come un contadino"},
             "pezzi": [{"nome": "la farina buona", "elenco": "vuole"},
                       {"voce_id": forgia, "elenco": "mestiere", "grado_min": 2, "grado_max": 4}]}
    out = _ok(client.post("/api/preset", headers=master, json=corpo), 201)
    pid = out["id"]
    m = next(p for p in out["preset"] if p["id"] == pid)
    assert m["dati"]["livello"] == [5, 30] and m["fonti"]["livello"].startswith("PROPOSTA")
    spunto = _id("spunto", "la farina buona")
    assert spunto and any(x["voce_id"] == spunto and x["elenco"] == "vuole" for x in m["pezzi"])
    # il motore lo legge subito: è un ruolo da scegliere, per id
    cat = _ok(client.get("/api/png/catalogo", headers=master))
    assert any(r["id"] == pid for r in cat["ruoli"])
    s = _ok(client.post("/api/png/nuovo", headers=master, json={"ruolo_id": pid, "zona": "alba-chiara", "seme": 2}))
    assert s["scheda"]["corporatura"] == "robusta" and s["scheda"]["mestiere"]["nome"] == "Forgia"
    # modifica: cambiano solo i campi indicati
    m2 = next(p for p in _ok(client.patch(f"/api/preset/{pid}", headers=master, json={"dati": {"corporatura": "fragile"}}))["preset"]
              if p["id"] == pid)
    assert m2["dati"] == {"corporatura": "fragile"} and m2["fonti"] and len(m2["pezzi"]) == 2
    # ciò che il motore non sa leggere non si salva
    for male, testo in (({"dati": {"corporatra": "x"}}, "corporatra"), ({"dati": {"Vita": 5}}, "derivato"),
                        ({"dati": {"corporatura": "titanica"}}, "titanica"), ({"eredita_id": pid}, "giro"),
                        ({"pezzi": [{"voce_id": forgia, "elenco": "vuole", "grado_min": 9, "grado_max": 3}]}, "grado"),
                        ({"ambiti": [{"voce_id": pid}]}, "sé stesso"),
                        ({"ambiti": [{"voce_id": forgia}]}, "non trovata")):
        r = client.patch(f"/api/preset/{pid}", headers=master, json=male)
        assert r.status_code == 422 and testo in r.text, (male, r.text)
    # un ambito per id: il Mugnaio vale solo per i nani (non è più un ruolo da scegliere)
    nano = _id("razza", "Nano")
    _ok(client.patch(f"/api/preset/{pid}", headers=master, json={"ambiti": [{"voce_id": nano}]}))
    assert not any(r["id"] == pid for r in _ok(client.get("/api/png/catalogo", headers=master))["ruoli"])
    # archiviato: il motore non lo legge più
    _ok(client.patch(f"/api/preset/{pid}", headers=master, json={"ambiti": []}))
    _ok(client.post(f"/api/preset/{pid}/archivia", headers=master))
    assert not any(r["id"] == pid for r in _ok(client.get("/api/png/catalogo", headers=master))["ruoli"])
    assert client.post("/api/preset/999999/archivia", headers=master).status_code == 404


def test_le_rotte_dei_preset_sono_del_master(client, p1):
    assert client.get("/api/preset", headers=p1).status_code == 403
    assert client.post("/api/preset", headers=p1, json={"nome": "x"}).status_code == 403
