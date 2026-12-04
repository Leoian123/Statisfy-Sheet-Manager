"""D383 (studio del calendario, passo 3; revisione 0088): gli eventi. Un evento è un innesco «evento», anche del mondo
(senza proprietario), con una durata; non avvisa il Master salvo che lo chieda; pubblico lo sanno tutti. Il giocatore
scrive gli eventi personali dei suoi PG e propone eventi del mondo (decisione «evento»): accettato, il PG lo sa."""
from conftest import login

C = "/api/calendario"
E = "/api/calendario/eventi"
I = "/api/inneschi"
GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100 (D269)


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _voci(client, h, **q):
    q.setdefault("da", T0 - 10 * GIORNO)
    q.setdefault("a", T0 + 60 * GIORNO)
    return _ok(client.get(C, params=q, headers=h))["voci"]


def _di(voci, i):
    return [v for v in voci if v["dato"] == {"tipo": "innesco", "id": i}]


def _orologio(client, master, a):
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": a}, headers=master))


def test_un_evento_del_mondo_con_durata_non_avvisa(client, master):
    p1 = login(client, "giocatore1")
    ev = _ok(client.post(I, json={"azione": "evento", "proprietario": {"tipo": "mondo"}, "testo": "La fiera d'autunno",
                                  "prossima_ora": T0 - 3 * GIORNO, "durata_s": 5 * GIORNO, "ogni_s": 30 * GIORNO},
                         headers=master), 201)
    assert ev["proprietario"] == {"tipo": "mondo", "id": None, "nome": "il mondo"}
    assert ev["avvisa"] is False and ev["pubblico"] is False and ev["durata_s"] == 5 * GIORNO
    assert ev["scattato"] == 0
    # nessun avviso, niente da registrare
    assert not [a for a in _ok(client.get(I, headers=master))["avvisi"] if a["id"] == ev["id"]]
    assert client.post(f"{I}/{ev['id']}/registra", headers=master).status_code == 409
    # nel calendario: genere evento, intervalli; quello cominciato prima della finestra c'è ancora
    vm = _voci(client, master, da=T0, genere="evento")
    voci = _di(vm, ev["id"])
    assert [v["ora"] for v in voci] == [T0 - 3 * GIORNO, T0 + 27 * GIORNO, T0 + 57 * GIORNO]
    assert voci[0]["quando"] == "in_corso" and voci[0]["fine"] == T0 + 2 * GIORNO and voci[0]["stato"] == ""
    assert voci[0]["entita"] == [] and voci[0]["testo"] == "il mondo: La fiera d'autunno"
    # il giocatore non lo sa finché non è pubblico
    assert not _di(_voci(client, p1), ev["id"])
    _ok(client.patch(f"{I}/{ev['id']}", json={"pubblico": True}, headers=master))
    assert _di(_voci(client, p1), ev["id"])
    spiega = _ok(client.post("/api/visione/spiega", json={"osservatore": {"tipo": "pg", "id": 1},
                                                           "dato": {"tipo": "innesco", "id": ev["id"]}},
                             headers=master))
    assert "evento pubblico" in str(spiega)
    # il mondo solo per gli eventi; la durata solo per gli eventi
    assert client.post(I, json={"azione": "avviso", "proprietario": {"tipo": "mondo"}, "tra_s": 10},
                       headers=master).status_code == 422
    assert client.post(I, json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": 1}, "tra_s": 10,
                                "durata_s": 10}, headers=master).status_code == 422


def test_avvisami_e_gli_inneschi_di_prima(client, master):
    rid = _ok(client.get("/api/regni", headers=master))[0]["id"]
    ev = _ok(client.post(I, json={"azione": "evento", "proprietario": {"tipo": "organizzazione", "id": rid},
                                  "testo": "Il torneo", "tra_s": GIORNO, "avvisa": True}, headers=master), 201)
    vecchio = _ok(client.post(I, json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": 1},
                                       "testo": "Promemoria", "tra_s": GIORNO}, headers=master), 201)
    assert ev["avvisa"] is True and vecchio["avvisa"] is True
    _orologio(client, master, T0 + 2 * GIORNO)
    avvisi = {a["id"]: a for a in _ok(client.get(I, headers=master))["avvisi"]}
    assert ev["id"] in avvisi and vecchio["id"] in avvisi
    assert _di(_voci(client, master, genere="evento"), ev["id"])[0]["stato"] == "scattato"
    _ok(client.post(f"{I}/{ev['id']}/registra", json={"nota": "Vinto da Kelvin"}, headers=master))
    # spento «avvisami», un innesco non avvisa più
    _ok(client.patch(f"{I}/{vecchio['id']}", json={"avvisa": False}, headers=master))
    assert not [a for a in _ok(client.get(I, headers=master))["avvisi"] if a["id"] == vecchio["id"]]


def test_gli_eventi_personali_del_giocatore(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    pg2 = _ok(client.get(C, headers=p2))["pg"]["id"]
    ev = _ok(client.post(E, json={"pg_id": 1, "testo": "Compleanno di Kelvin", "tra_s": 3 * GIORNO,
                                  "ogni_s": 360 * GIORNO}, headers=p1), 201)
    assert ev["azione"] == "evento" and ev["pg"]["id"] == 1 and ev["avvisa"] is False
    assert client.post(E, json={"pg_id": pg2, "testo": "Mio", "tra_s": 1}, headers=p1).status_code == 404
    assert client.post(E, json={"pg_id": 1, "testo": "   ", "tra_s": 1}, headers=p1).status_code == 422
    assert [x["id"] for x in _ok(client.get(E, headers=p1))] == [ev["id"]]
    assert _ok(client.get(E, headers=p2)) == []
    # lo vede lui (è del suo PG), non l'altro giocatore
    v = _di(_voci(client, p1, genere="evento"), ev["id"])
    assert v and v[0]["ora"] == T0 + 3 * GIORNO and v[0]["stato"] == "ricorre"
    assert not _di(_voci(client, p2), ev["id"])
    # lo cambia e lo toglie lui; l'altro no; avvisa e pubblico non si toccano da qui
    assert client.patch(f"{E}/{ev['id']}", json={"testo": "X"}, headers=p2).status_code == 404
    assert client.patch(f"{E}/{ev['id']}", json={"avvisa": True}, headers=p1).status_code == 422
    cambiato = _ok(client.patch(f"{E}/{ev['id']}", json={"testo": "Festa di Kelvin", "durata_s": GIORNO},
                                headers=p1))
    assert cambiato["testo"] == "Festa di Kelvin" and cambiato["durata_s"] == GIORNO
    # un innesco del Master che non è un evento non si tocca da qui
    altro = _ok(client.post(I, json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": 1}, "tra_s": 10},
                            headers=master), 201)
    assert client.delete(f"{E}/{altro['id']}", headers=p1).status_code == 404
    assert client.delete(f"{E}/{ev['id']}", headers=p2).status_code == 404
    assert client.delete(f"{E}/{ev['id']}", headers=p1).status_code == 204
    assert _ok(client.get(E, headers=p1)) == []


def test_la_richiesta_di_un_evento_del_mondo(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    pg2 = _ok(client.get(C, headers=p2))["pg"]["id"]
    assert client.post(f"{E}/proposte", json={"pg_id": pg2, "testo": "No", "tra_s": 1},
                       headers=p1).status_code == 404
    assert client.post(f"{E}/proposte", json={"pg_id": 1, "testo": "Quando?"}, headers=p1).status_code == 422
    tk = _ok(client.post(f"{E}/proposte", json={"pg_id": 1, "testo": "La luna rossa", "tra_s": 10 * GIORNO,
                                                 "durata_s": GIORNO, "motivazione": "per la trama"},
                         headers=p1), 201)
    assert tk["kind"] == "decisione" and tk["decisione_tipo"] == "evento"
    assert tk["contenuto"]["prossima_ora"] == T0 + 10 * GIORNO  # fissata quando la propone
    assert not _voci(client, master, genere="evento")
    # il Master la accetta ritoccata
    _ok(client.post(f"/api/tickets/{tk['id']}/decisione", json={
        "esito": "accettata_modificata", "contenuto": {**tk["contenuto"], "testo": "La luna di sangue"}},
        headers=master))
    vm = _voci(client, master, genere="evento")
    assert len(vm) == 1 and vm[0]["testo"] == "il mondo: La luna di sangue" and vm[0]["fine"] == T0 + 11 * GIORNO
    iid = vm[0]["dato"]["id"]
    # chi l'ha proposto lo sa, l'altro no
    assert _di(_voci(client, p1), iid)
    assert not _di(_voci(client, p2), iid)
    ev = [i for i in _ok(client.get(I, params={"azione": "evento"}, headers=master))["inneschi"] if i["id"] == iid][0]
    assert ev["proprietario"]["tipo"] == "mondo" and ev["avvisa"] is False
    # una proposta pubblica: accettata, la sanno tutti
    tk2 = _ok(client.post(f"{E}/proposte", json={"pg_id": 1, "testo": "Il giubileo", "prossima_ora": T0 + 20 * GIORNO,
                                                  "pubblico": True}, headers=p1), 201)
    _ok(client.post(f"/api/tickets/{tk2['id']}/decisione", json={"esito": "accettata"}, headers=master))
    assert any(v["testo"] == "il mondo: Il giubileo" for v in _voci(client, p2, genere="evento"))
