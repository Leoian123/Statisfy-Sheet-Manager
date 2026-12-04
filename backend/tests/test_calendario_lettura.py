"""D382 (studio del calendario, passo 2; revisione 0087): la lettura unica di ciò che è datato e la visione dei fatti
nel tempo. `app/calendario.py` raccoglie le fonti (missioni, inneschi, regni, reputazione); un PG vede ciò di cui è
parte e i suoi inneschi, il resto finché il Master non lo rivela (`/api/visione`)."""
from conftest import login

C = "/api/calendario"
GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100 (D269)


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _voci(client, h, **q):
    q.setdefault("da", T0 - 10 * GIORNO)
    q.setdefault("a", T0 + 60 * GIORNO)
    return _ok(client.get(C, params=q, headers=h))["voci"]


def _di(voci, tipo, i):
    return [v for v in voci if v["dato"] == {"tipo": tipo, "id": i}]


def _regno(client, master):
    return _ok(client.get("/api/regni", headers=master))[0]["id"]


def test_la_lettura_unica_e_le_date(client, master):
    d = _ok(client.get(C, headers=master))
    assert d["pg"] is None and d["adesso"]["testo"] == "11 Quarto mese 1844 · 00:00"
    assert d["da"] == T0 - 30 * GIORNO and d["a"] == T0 + 90 * GIORNO  # la finestra di partenza
    generi = {v["genere"] for v in d["voci"]}
    assert {"missione", "relazione", "reputazione"} <= generi
    rel = next(v for v in d["voci"] if v["genere"] == "relazione")
    assert rel["quando"] == "in_corso" and rel["fine"] is None and rel["data"]["testo"].endswith("1844 · 00:00")
    # i filtri
    assert {v["genere"] for v in _voci(client, master, genere="relazione")} == {"relazione"}
    con_kelvin = _voci(client, master, entita="pg:1")
    assert con_kelvin and all(any(e["tipo"] == "pg" and e["id"] == 1 for e in v["entita"]) for v in con_kelvin)
    assert client.get(C, params={"entita": "pg"}, headers=master).status_code == 422
    assert client.get(C, params={"genere": "festa"}, headers=master).status_code == 422
    assert client.get(C, params={"da": 10, "a": 5}, headers=master).status_code == 422
    assert client.get(C, params={"da": 0, "a": 60 * 360 * GIORNO}, headers=master).status_code == 422


def test_il_giocatore_guarda_con_un_suo_pg(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    d1 = _ok(client.get(C, headers=p1))
    assert d1["pg"] == {"id": 1, "nome": "Kelvin"}
    pg2 = _ok(client.get(C, headers=p2))["pg"]["id"]
    assert client.get(C, params={"pg_id": pg2}, headers=p1).status_code == 404
    # la reputazione: solo la propria
    assert [v for v in d1["voci"] if v["genere"] == "reputazione"]
    assert not [v for v in _voci(client, p2) if v["genere"] == "reputazione"]
    # il Master guarda come un PG
    come = _ok(client.get(C, params={"pg_id": 1}, headers=master))
    assert come["pg"]["id"] == 1 and len(come["voci"]) == len(d1["voci"])


def test_gli_inneschi_suoi_si_vedono_quelli_del_master_finche_non_li_rivela(client, master):
    p1 = login(client, "giocatore1")
    rid = _regno(client, master)
    suo = _ok(client.post("/api/inneschi", json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": 1},
                                                  "testo": "Allenamento", "tra_s": 2 * GIORNO, "ogni_s": 7 * GIORNO},
                          headers=master), 201)
    segreto = _ok(client.post("/api/inneschi", json={"azione": "avviso",
                                                      "proprietario": {"tipo": "organizzazione", "id": rid},
                                                      "testo": "La congiura", "tra_s": 5 * GIORNO}, headers=master), 201)
    vm = _voci(client, master, genere="innesco")
    assert len(_di(vm, "innesco", suo["id"])) == 9  # dal giorno 102, ogni 7 giorni fino al 160
    assert _di(vm, "innesco", segreto["id"])[0]["testo"].endswith("La congiura")
    v1 = _voci(client, p1, genere="innesco")
    prima = _di(v1, "innesco", suo["id"])[0]
    assert prima["data"]["testo"] == "13 Quarto mese 1844 · 00:00" and prima["stato"] == "ricorre"
    assert not _di(v1, "innesco", segreto["id"])
    spiega = _ok(client.post("/api/visione/spiega", json={"osservatore": {"tipo": "pg", "id": 1},
                                                           "dato": {"tipo": "innesco", "id": suo["id"]}},
                             headers=master))
    assert "innesco del suo PG" in str(spiega)
    # il Master lo rivela: ora lo sa
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": 1},
                                          "dato": {"tipo": "innesco", "id": segreto["id"]}, "grado": 3},
                   headers=master))
    assert _di(_voci(client, p1, genere="innesco"), "innesco", segreto["id"])
    # nelle scelte del Master
    scelte = _ok(client.get("/api/visione/scelte", headers=master))["dati"]
    assert {"tipo": "innesco", "id": segreto["id"]} in [{"tipo": d["tipo"], "id": d["id"]} for d in scelte]


def test_vassallaggi_mandati_e_storia_di_cui_e_parte(client, master):
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    pg2 = _ok(client.get(C, headers=p2))["pg"]["id"]
    rid = _regno(client, master)
    mio = _ok(client.post("/api/regni/vassallaggi", json={"vassallo": {"tipo": "pg", "id": 1},
                                                           "signore": {"tipo": "regno", "id": rid}},
                          headers=master), 201)
    altro = _ok(client.post("/api/regni/vassallaggi", json={"vassallo": {"tipo": "pg", "id": pg2},
                                                             "signore": {"tipo": "regno", "id": rid}},
                            headers=master), 201)
    seggio = _ok(client.post(f"/api/regni/{rid}/seggi", json={"nome": "Consigliere del Mare",
                                                               "mandato_s": 30 * GIORNO}, headers=master), 201)
    sid = seggio["id"] if "id" in seggio else seggio["seggio"]["id"]
    _ok(client.post(f"/api/regni/seggi/{sid}/insedia", json={"occupante": {"tipo": "pg", "id": 1}}, headers=master))
    v1 = _voci(client, p1)
    vass = _di(v1, "vassallaggio", mio["id"])[0]
    assert vass["quando"] == "in_corso" and vass["fine"] is None
    assert not _di(v1, "vassallaggio", altro["id"])
    mandato = _di(v1, "seggio", sid)[0]
    assert mandato["genere"] == "mandato" and mandato["ora"] == T0 + 30 * GIORNO
    assert any(v["genere"] == "storia" and "siede in Consigliere del Mare" in v["testo"] for v in v1)
    # l'altro giocatore vede il suo vassallaggio, non quello di Kelvin né il suo mandato
    v2 = _voci(client, p2)
    assert _di(v2, "vassallaggio", altro["id"])
    assert not _di(v2, "seggio", sid) and not _di(v2, "vassallaggio", mio["id"])
    # il Master vede tutto
    vm = _voci(client, master)
    assert _di(vm, "vassallaggio", altro["id"]) and _di(vm, "seggio", sid)
