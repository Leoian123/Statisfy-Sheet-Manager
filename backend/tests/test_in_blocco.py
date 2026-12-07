"""D495: un cambio su più righe insieme. Tutto o niente; un evento solo nella storia."""
R = "/api/regni"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def _regni(client, master):
    return {r["nome"]: r for r in _ok(client.get(R, headers=master))}


def test_nascondere_piu_regni_con_un_solo_evento(client, master, p1):
    regni = _regni(client, master)
    scelti = [regni[n]["id"] for n in ("Abyssos", "Raijin", "Libertaria")]
    prima = len(_ok(client.get(f"{R}/storia", headers=master)))
    out = _ok(client.patch(f"{R}/in-blocco", json={"ids": scelti, "campi": {"accesso": "nascosto"}}, headers=master))
    assert out["cambiati"] == 3 and out["testo"] == "3 regni: accesso Nascosto"
    for rid in scelti:
        assert _ok(client.get(f"{R}/{rid}", headers=master))["accesso"] == "nascosto"
    storia = _ok(client.get(f"{R}/storia", headers=master))
    assert len(storia) == prima + 1
    e = storia[-1]
    assert e["dati"]["in_blocco"]["ids"] == scelti and e["dati"]["in_blocco"]["nomi"] == ["Abyssos", "Raijin", "Libertaria"]
    # solo il Master
    assert client.patch(f"{R}/in-blocco", json={"ids": scelti, "campi": {"accesso": "aperto"}}, headers=p1).status_code == 403


def test_tutto_o_niente(client, master):
    regni = _regni(client, master)
    a, b = regni["Abyssos"]["id"], regni["Raijin"]["id"]
    prima = len(_ok(client.get(f"{R}/storia", headers=master)))
    r = client.patch(f"{R}/in-blocco", json={"ids": [a, b, 999999], "campi": {"accesso": "chiuso"}}, headers=master)
    assert r.status_code == 404 and "Nessuna riga è cambiata" in r.text and "Riga 3 di 3" in r.text
    assert _ok(client.get(f"{R}/{a}", headers=master))["accesso"] == regni["Abyssos"]["accesso"]
    assert _ok(client.get(f"{R}/{b}", headers=master))["accesso"] == regni["Raijin"]["accesso"]
    assert len(_ok(client.get(f"{R}/storia", headers=master))) == prima


def test_solo_i_campi_a_pochi_valori(client, master):
    rid = next(iter(_regni(client, master).values()))["id"]
    r = client.patch(f"{R}/in-blocco", json={"ids": [rid], "campi": {"nome": "X"}}, headers=master)
    assert r.status_code == 422 and "solo" in r.text
    assert client.patch(f"{R}/in-blocco", json={"ids": [], "campi": {"accesso": "aperto"}}, headers=master).status_code == 422


def test_possedimenti_in_blocco(client, master):
    ps = _ok(client.get(f"{R}/possedimenti", headers=master))[:2]
    tipo = next(t for t in _ok(client.get(f"{R}/pezzi", headers=master))["tipo_possedimento"] if t["id"] != ps[0]["tipo"]["id"])
    out = _ok(client.patch(f"{R}/possedimenti/in-blocco", json={"ids": [p["id"] for p in ps], "campi": {"tipo_id": tipo["id"]}},
                           headers=master))
    assert out["testo"] == f"2 possedimenti: tipo {tipo['nome']}"
    for p in ps:
        assert _ok(client.get(f"{R}/possedimenti/{p['id']}", headers=master))["tipo"]["id"] == tipo["id"]


# ---------------------------------------------------------------- catalogo, PNG, membri (D495)
C = "/api/catalogo"
O = "/api/organizzazioni"


def test_voci_del_catalogo_archiviate_insieme_con_le_regole_di_ogni_tipo(client, master):
    a = _ok(client.post(f"{C}/statistiche", json={"codice": "BLA", "nome": "Blocco A"}, headers=master), 201)
    b = _ok(client.post(f"{C}/statistiche", json={"codice": "BLB", "nome": "Blocco B"}, headers=master), 201)
    ida = next(s["id"] for s in a["statistiche"] if s["codice"] == "BLA")
    idb = next(s["id"] for s in b["statistiche"] if s["codice"] == "BLB")
    out = _ok(client.patch(f"{C}/in-blocco", json={"ids": [ida, idb], "campi": {"archiviata": True}}, headers=master))
    assert out["testo"] == "2 voci: archiviate"
    stat = {s["id"]: s for s in _ok(client.get(f"{C}/statistiche", headers=master))["statistiche"]}
    assert stat[ida]["archiviata"] and stat[idb]["archiviata"]
    # una statistica di sistema non si archivia: tutto o niente
    sistema = next(s["id"] for s in stat.values() if s["di_sistema"])
    r = client.patch(f"{C}/in-blocco", json={"ids": [ida, sistema], "campi": {"archiviata": False}}, headers=master)
    assert r.status_code == 422 and "Riga 2 di 2" in r.text
    assert {s["id"]: s for s in _ok(client.get(f"{C}/statistiche", headers=master))["statistiche"]}[ida]["archiviata"]
    assert client.patch(f"{C}/in-blocco", json={"ids": [ida], "campi": {"nome": "x"}}, headers=master).status_code == 422


def test_png_nello_stesso_luogo(client, master):
    c = _ok(client.post("/api/png/comparse", headers=master, json={"zona": "alba-chiara", "quante": 3, "salva": True}))
    ids = [n["id"] for n in c["npc"]]
    out = _ok(client.patch("/api/png/schede/in-blocco", json={"ids": ids, "campi": {"luogo": "Alba Chiara, la piazza", "fiducia": "Buono"}},
                           headers=master))
    assert out["testo"] == "3 PNG: luogo Alba Chiara, la piazza, fiducia Buono"
    schede = {n["id"]: n for n in _ok(client.get("/api/png/schede", headers=master))}
    for i in ids:
        assert schede[i]["place"] == "Alba Chiara, la piazza" and schede[i]["trust"] == "Buono"
    r = client.patch("/api/png/schede/in-blocco", json={"ids": [ids[0], 999999], "campi": {"fiducia": "Scarso"}}, headers=master)
    assert r.status_code == 404 and "Nessuna riga è cambiata" in r.text
    assert {n["id"]: n for n in _ok(client.get("/api/png/schede", headers=master))}[ids[0]]["trust"] == "Buono"


def test_membri_con_lo_stesso_rango_e_un_evento(client, master):
    tipo = next(t for t in _ok(client.get(f"{O}/tipi", headers=master)) if t["nome"] == "Associazione")
    org = _ok(client.post(O, json={"nome": "Gilda dei pastori", "tipo_id": tipo["id"]}, headers=master), 201)
    oid = org["id"]
    for pg in (1, 2, 3):
        _ok(client.post(f"{O}/{oid}/membri", json={"tipo": "pg", "id": pg}, headers=master))
    org = _ok(client.post(f"{O}/{oid}/ranghi", json={"nome": "Pastore", "max_membri": 2}, headers=master), 201)
    rango = org["ranghi"][0]["id"]
    prima = len(_ok(client.get(f"{R}/storia", params={"regno_id": oid}, headers=master)))
    out = _ok(client.patch(f"{O}/{oid}/membri/in-blocco", json={"membri": [{"tipo": "pg", "id": 1}, {"tipo": "pg", "id": 2}],
                                                                "rango_id": rango}, headers=master))
    assert out["in_blocco"]["testo"] == "2 membri di «Gilda dei pastori»: rango Pastore"
    assert len(_ok(client.get(f"{R}/storia", params={"regno_id": oid}, headers=master))) == prima + 1
    # il rango è pieno (al più 2): il terzo è rifiutato e nessuno cambia
    r = client.patch(f"{O}/{oid}/membri/in-blocco", json={"membri": [{"tipo": "pg", "id": 1}, {"tipo": "pg", "id": 3}],
                                                          "rango_id": None}, headers=master)
    assert r.status_code == 200  # togliere il rango a chi ce l'ha e a chi no va bene
    r = client.patch(f"{O}/{oid}/membri/in-blocco", json={"membri": [{"tipo": "pg", "id": 1}, {"tipo": "pg", "id": 2},
                                                                      {"tipo": "pg", "id": 3}], "rango_id": rango}, headers=master)
    assert r.status_code in (409, 422) and "Nessuna riga è cambiata" in r.text
    # com'era prima del rifiuto: solo il 2 è Pastore
    membri = {m["id"]: m for m in _ok(client.get(f"{O}/{oid}", headers=master))["membri"]}
    assert [i for i, m in sorted(membri.items()) if m["rango"]] == [2]


def test_le_organizzazioni_archiviate_dal_catalogo_passano_dalle_loro_regole(client, master):
    """Un party archiviato in blocco è sciolto come da solo (D359): i membri tornano liberi per un altro party."""
    g = _ok(client.post("/api/gruppi", json={"nome": "Viandanti in blocco", "membri": [{"tipo": "pg", "id": 1}]}, headers=master), 201)
    gid = g["id"]
    _ok(client.patch(f"{C}/in-blocco", json={"ids": [gid], "campi": {"archiviata": True}}, headers=master))
    assert _ok(client.get(f"{O}/{gid}", headers=master))["archiviata"]
    _ok(client.post("/api/gruppi", json={"nome": "Nuovi in blocco", "membri": [{"tipo": "pg", "id": 1}]}, headers=master), 201)


def test_archiviare_dalla_scheda_del_regno_passa_dalle_regole_dell_organizzazione(client, master):
    """Il party archiviato da `PATCH /api/regni/{id}` è sciolto come dalla scheda dell'organizzazione (D359)."""
    g = _ok(client.post("/api/gruppi", json={"nome": "Viandanti dalla scheda", "membri": [{"tipo": "pg", "id": 2}]}, headers=master), 201)
    _ok(client.patch(f"{R}/{g['id']}", json={"archiviato": True}, headers=master))
    _ok(client.post("/api/gruppi", json={"nome": "Nuovi dalla scheda", "membri": [{"tipo": "pg", "id": 2}]}, headers=master), 201)
    # e tornando: l'esclusiva si riscrive, Eric è già in un altro party (409)
    assert client.patch(f"{R}/{g['id']}", json={"archiviato": False}, headers=master).status_code == 409


def test_il_luogo_del_png_e_un_possedimento(client, master, p1):
    """D496: il luogo per id è un possedimento, facoltativo; la sua scheda dice chi ci vive."""
    ps = _ok(client.get(f"{R}/possedimenti", headers=master))[:2]
    c = _ok(client.post("/api/png/comparse", headers=master, json={"zona": "alba-chiara", "quante": 2, "salva": True}))
    a, b = [n["id"] for n in c["npc"]]
    # uno solo, dalla scheda dell'archivio
    out = _ok(client.patch(f"/api/png/schede/{a}", json={"possedimento_id": ps[0]["id"]}, headers=master))
    assert out["npc"]["possedimento"] == {"id": ps[0]["id"], "nome": ps[0]["nome"]}
    assert client.patch(f"/api/png/schede/{a}", json={"possedimento_id": 999999}, headers=master).status_code == 404
    # in blocco, con un evento solo per i PNG (nessuna storia) e tutto o niente
    out = _ok(client.patch("/api/png/schede/in-blocco", json={"ids": [a, b], "campi": {"possedimento_id": ps[1]["id"]}}, headers=master))
    assert out["testo"] == f"2 PNG: vive a {ps[1]['nome']}"
    r = client.patch("/api/png/schede/in-blocco", json={"ids": [a, b], "campi": {"possedimento_id": 999999}}, headers=master)
    assert r.status_code == 404 and "Nessuna riga è cambiata" in r.text
    abitanti = _ok(client.get(f"{R}/possedimenti/{ps[1]['id']}", headers=master))["abitanti"]
    assert {x["id"] for x in abitanti} >= {a, b}
    # dall'editor del Master, e null lo toglie
    _ok(client.patch(f"/api/npcs/{a}", json={"possedimento_id": None}, headers=master))
    schede = {n["id"]: n for n in _ok(client.get("/api/png/schede", headers=master))}
    assert schede[a]["possedimento"] is None and schede[b]["possedimento"]["id"] == ps[1]["id"]
    assert a not in {x["id"] for x in _ok(client.get(f"{R}/possedimenti/{ps[1]['id']}", headers=master))["abitanti"]}
    # un possedimento eliminato lascia il PNG senza luogo, non lo cancella (ON DELETE SET NULL): coperto dalla migrazione 0115
    assert client.patch(f"/api/png/schede/{a}", json={"possedimento_id": ps[0]["id"]}, headers=p1).status_code == 403
