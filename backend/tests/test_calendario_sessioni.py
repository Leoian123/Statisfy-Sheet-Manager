"""D389 (studio del calendario, passo 8, C11; revisione 0093): le sessioni del tavolo ricordano l'ora di gioco a cui
sono cominciate; il Master la scrive o la corregge, anche per le passate; il calendario ne mostra l'inizio a tutti;
una porzione può essere una sessione o «l'ultima»; una pagina del diario ha la sua data di gioco, che l'autore
corregge."""
C = "/api/calendario"
GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100 (D269), alla sessione 15
KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _orologio(client, master, a):
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": a}, headers=master))


def _sessione(elenco, n):
    return next(s for s in elenco if s["numero"] == n)


def test_le_sessioni_ricordano_l_ora_e_il_master_le_corregge(client, master, p1):
    el = _ok(client.get(f"{C}/sessioni", headers=p1))  # le legge anche il giocatore
    assert [s["numero"] for s in el] == list(range(1, 16))
    s15 = _sessione(el, 15)
    assert s15["ora_inizio"] == T0 and s15["corrente"] and s15["fine"] is None and s15["data"]["secondi"] == T0
    assert _sessione(el, 14)["ora_inizio"] is None  # le passate non hanno l'ora finché il Master non la scrive
    # «Nuova sessione» comincia all'ora di adesso
    _orologio(client, master, T0 + GIORNO)
    assert _ok(client.post("/api/campaign/session", headers=master))["session"] == 16
    el = _ok(client.get(f"{C}/sessioni", headers=master))
    assert _sessione(el, 16)["ora_inizio"] == T0 + GIORNO and _sessione(el, 16)["corrente"]
    assert _sessione(el, 15)["fine"] == T0 + GIORNO
    # il Master scrive l'ora di una sessione passata; il giocatore no
    _ok(client.patch(f"{C}/sessioni/14", json={"ora_inizio": T0 - 3 * GIORNO}, headers=p1), 403)
    el = _ok(client.patch(f"{C}/sessioni/14", json={"ora_inizio": T0 - 3 * GIORNO}, headers=master))
    assert _sessione(el, 14)["ora_inizio"] == T0 - 3 * GIORNO and _sessione(el, 14)["fine"] == T0
    _ok(client.patch(f"{C}/sessioni/17", json={"ora_inizio": T0}, headers=master), 404)  # non c'è ancora
    _ok(client.patch(f"{C}/sessioni/14", json={"ora_inizio": -1}, headers=master), 422)
    # toglierla: la 13 (senza ora) non c'entra, la fine della 14 resta la 15
    el = _ok(client.patch(f"{C}/sessioni/15", json={"ora_inizio": None}, headers=master))
    assert _sessione(el, 14)["fine"] == T0 + GIORNO and _sessione(el, 15)["fine"] is None
    # il calendario mostra l'inizio delle sessioni a tutti
    voci = _ok(client.get(C, params={"da": T0 - 5 * GIORNO, "a": T0 + 2 * GIORNO}, headers=p1))["voci"]
    assert [v["testo"] for v in voci if v["genere"] == "sessione"] == ["Sessione 14", "Sessione 16"]


def test_una_porzione_e_una_sessione_o_l_ultima(client, master):
    _orologio(client, master, T0 + 3600)
    _ok(client.post(f"/api/reputazione/pg/{KELVIN}", json={"bersaglio": {"tipo": "npc", "id": 1}, "delta": 2},
                    headers=master))
    _orologio(client, master, T0 + GIORNO)
    _ok(client.post("/api/campaign/session", headers=master))  # la 16
    s15 = _ok(client.post(f"{C}/porzioni", json={"nome": "La 15", "sessione": 15}, headers=master), 201)
    assert (s15["modo"], s15["sessione"], s15["da"], s15["a"]) == ("sessione", 15, T0, T0 + GIORNO - 1)
    lettura = _ok(client.get(f"{C}/porzioni/{s15['id']}/lettura", headers=master))
    assert any(v["genere"] == "reputazione" and v["ora"] == T0 + 3600 for v in lettura["voci"])
    ultima = _ok(client.post(f"{C}/porzioni", json={"nome": "L'ultima", "sessione_ultima": True}, headers=master), 201)
    assert (ultima["sessione"], ultima["da"], ultima["a"]) == (16, T0 + GIORNO, T0 + GIORNO)
    _orologio(client, master, T0 + 2 * GIORNO)  # l'ultima arriva fino ad adesso…
    _ok(client.post("/api/campaign/session", headers=master))  # …e segue la sessione nuova
    ultima = next(p for p in _ok(client.get(f"{C}/porzioni", headers=master)) if p["id"] == ultima["id"])
    assert (ultima["sessione"], ultima["da"], ultima["a"]) == (17, T0 + 2 * GIORNO, T0 + 2 * GIORNO)
    # una sessione senza ora: la porzione c'è, ma non si legge finché il Master non la scrive
    s13 = _ok(client.post(f"{C}/porzioni", json={"nome": "La 13", "sessione": 13}, headers=master), 201)
    assert s13["da"] is None and s13["data_da"] is None
    _ok(client.get(f"{C}/porzioni/{s13['id']}/lettura", headers=master), 409)
    _ok(client.patch(f"{C}/sessioni/13", json={"ora_inizio": T0 - 10 * GIORNO}, headers=master))
    lettura = _ok(client.get(f"{C}/porzioni/{s13['id']}/lettura", headers=master))
    assert (lettura["porzione"]["da"], lettura["porzione"]["a"]) == (T0 - 10 * GIORNO, T0 - 1)  # fino alla 15
    # scritte male
    _ok(client.post(f"{C}/porzioni", json={"nome": "Rotta", "sessione": 99}, headers=master), 422)
    _ok(client.post(f"{C}/porzioni", json={"nome": "Rotta", "sessione": 3, "da_ora": 0, "a_ora": 1}, headers=master), 422)
    _ok(client.post(f"{C}/porzioni", json={"nome": "Rotta", "sessione_ultima": False}, headers=master), 422)
    _ok(client.post(f"{C}/porzioni", json={"nome": "Rotta", "sessione": 3, "sessione_ultima": True}, headers=master),
        422)
    # da sessione a relativa: la sessione si toglie
    ch = _ok(client.patch(f"{C}/porzioni/{s15['id']}", json={"prima_s": GIORNO, "dopo_s": 0}, headers=master))
    assert ch["modo"] == "relativa" and ch["sessione"] is None and not ch["sessione_ultima"]


def test_una_pagina_del_diario_ha_la_sua_data_di_gioco(client, master, p1, p2):
    _orologio(client, master, T0 + 7200)
    e = _ok(client.post("/api/journal", json={"title": "La cantina"}, headers=p1), 201)
    assert e["ora_gioco"] == T0 + 7200 and e["data_gioco"]["secondi"] == T0 + 7200
    # l'autore la corregge (racconta un giorno passato); un altro no
    e = _ok(client.patch(f"/api/journal/{e['id']}", json={"ora_gioco": T0 - GIORNO}, headers=p1))
    assert e["ora_gioco"] == T0 - GIORNO
    _ok(client.patch(f"/api/journal/{e['id']}", json={"ora_gioco": -5}, headers=p1), 422)
    e = _ok(client.post("/api/journal", json={"title": "Ieri", "ora_gioco": T0 - 2 * GIORNO, "visibility": "gruppo"},
                        headers=p1), 201)
    assert e["ora_gioco"] == T0 - 2 * GIORNO
    assert client.patch(f"/api/journal/{e['id']}", json={"ora_gioco": T0}, headers=p2).status_code == 403
