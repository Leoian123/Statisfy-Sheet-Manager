"""Studio sull'inserimento (docs/migrazione/STUDIO_INSERIMENTO.md, piano A e C): un titolo, un talento o un oggetto
creato al volo da un nome scritto altrove nasce **abbozzo** (D6), compare fra i «da completare» del suo elenco e diventa
definito quando il Master lo salva dal catalogo. Senza `abbozzo` nasce definito, come prima. Nessuna tabella nuova:
è lo `stato` della voce che c'era già."""


def _crea(client, h, url, **campi) -> dict:
    r = client.post(url, json=campi, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def _voce(dati: dict, chiave: str, vid: int) -> dict:
    return next(v for v in dati[chiave] if v["id"] == vid)


def test_titolo_creato_al_volo_e_abbozzo_finche_non_lo_salvi(client, master):
    d = _crea(client, master, "/api/titoli", nome="Ammazzadraghi", abbozzo=True)
    assert _voce(d, "titoli", d["id"])["stato"] == "abbozzo"
    tid = d["id"]
    r = client.patch(f"/api/titoli/{tid}", json={"descrizione": "Chi ha ucciso un drago."}, headers=master)
    assert r.status_code == 200, r.text
    assert _voce(r.json(), "titoli", tid)["stato"] == "definita"
    # dal catalogo, senza `abbozzo`, nasce definito come prima
    d2 = _crea(client, master, "/api/titoli", nome="Cavaliere")
    assert _voce(d2, "titoli", d2["id"])["stato"] == "definita"


def test_abbozzo_vale_solo_alla_creazione(client, master):
    d = _crea(client, master, "/api/titoli", nome="Nomade")
    r = client.patch(f"/api/titoli/{d['id']}", json={"abbozzo": True}, headers=master)
    assert r.status_code == 200, r.text
    assert _voce(r.json(), "titoli", d["id"])["stato"] == "definita"


def test_talento_creato_al_volo_e_abbozzo(client, master):
    d = _crea(client, master, "/api/talenti", nome="Orecchio fino", abbozzo=True)
    assert _voce(d, "talenti", d["id"])["stato"] == "abbozzo"
    r = client.patch(f"/api/talenti/{d['id']}", json={"rarita": None}, headers=master)
    assert r.status_code == 200, r.text
    assert _voce(r.json(), "talenti", d["id"])["stato"] == "definita"


def test_oggetto_creato_al_volo_e_abbozzo_e_lo_stato_si_legge(client, master):
    d = _crea(client, master, "/api/catalogo/oggetti", nome="Fiala di luce", abbozzo=True)
    assert _voce(d, "oggetti", d["id"])["stato"] == "abbozzo"
    r = client.patch(f"/api/catalogo/oggetti/{d['id']}", json={"peso": 0.2}, headers=master)
    assert r.status_code == 200, r.text
    assert _voce(r.json(), "oggetti", d["id"])["stato"] == "definita"
    d2 = _crea(client, master, "/api/catalogo/oggetti", nome="Corda")
    assert _voce(d2, "oggetti", d2["id"])["stato"] == "definita"


def test_un_nome_gia_usato_resta_rifiutato_anche_al_volo(client, master):
    _crea(client, master, "/api/titoli", nome="Eroe")
    r = client.post("/api/titoli", json={"nome": "eroe", "abbozzo": True}, headers=master)
    assert r.status_code in (409, 422), r.text
