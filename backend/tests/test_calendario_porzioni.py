"""D387 (studio del calendario, passo 6, C6; revisione 0091): le porzioni del calendario e il confronto delle voci.
Una porzione è una finestra (fissa o relativa all'adesso) più un filtro, con un nome, del Master; la sua lettura ha
il riepilogo per entità con i delta che le fonti conoscono (reputazione, possedimenti passati di mano, obiettivi
spuntati all'ora di gioco); due porzioni si confrontano entità per entità."""
from app import porzioni as PZ
from conftest import id_regno

C = "/api/calendario"
GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100 (D269)
KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _orologio(client, master, a):
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": a}, headers=master))


def _porzione(client, master, atteso=201, **kw):
    return _ok(client.post(f"{C}/porzioni", json=kw, headers=master), atteso)


def _riga(riep, tipo, i):
    return next((r for r in riep if r["entita"] and (r["entita"]["tipo"], r["entita"]["id"]) == (tipo, i)), None)


def test_riepilogo_conta_le_voci_e_somma_i_delta():
    pg = {"tipo": "pg", "id": 1, "nome": "Kelvin"}
    verso = {"tipo": "npc", "id": 7, "nome": "Marta"}
    voci = [
        {"ora": 10, "fine": None, "genere": "reputazione", "entita": [pg],
         "delta": [{"entita": pg, "misura": "reputazione", "verso": verso, "valore": 5}]},
        {"ora": 20, "fine": None, "genere": "reputazione", "entita": [pg],
         "delta": [{"entita": pg, "misura": "reputazione", "verso": verso, "valore": -2}]},
        {"ora": 5, "fine": 15, "genere": "missione", "entita": [pg], "delta": []},  # cominciata prima, finita dentro
        {"ora": 12, "fine": None, "genere": "evento", "entita": [], "delta": []},  # del mondo
    ]
    r = PZ.riepilogo(voci, 8, 30)
    k = _riga(r, "pg", 1)
    assert k["generi"]["reputazione"] == {"voci": 2, "cominciate": 2, "finite": 0}
    assert k["generi"]["missione"] == {"voci": 1, "cominciate": 0, "finite": 1}
    assert k["misure"] == [{"misura": "reputazione", "verso": verso, "valore": 3}]
    assert r[-1]["entita"] is None and r[-1]["generi"]["evento"]["voci"] == 1  # nessuno in fondo
    assert PZ.riepilogo(voci, 8, 30, [{"tipo": "npc", "id": 7}]) == []  # con un filtro, solo quelle entità
    d = PZ.differenza(None, k)
    assert d["generi"]["reputazione"] == 2 and d["misure"][0] == {"misura": "reputazione", "verso": verso, "a": 0,
                                                                  "b": 3, "differenza": 3}


def test_le_porzioni_si_scrivono_e_si_controllano(client, master, p1):
    _ok(client.get(f"{C}/porzioni", headers=p1), 403)  # solo il Master
    f = _porzione(client, master, nome="La prima settimana", da_ora=T0, a_ora=T0 + 7 * GIORNO,
                  generi=["reputazione"], entita=[{"tipo": "pg", "id": KELVIN}])
    assert f["modo"] == "fissa" and f["entita"] == [{"tipo": "pg", "id": KELVIN, "nome": "Kelvin"}]
    assert (f["da"], f["a"]) == (T0, T0 + 7 * GIORNO)
    _porzione(client, master, 409, nome="la prima settimana", prima_s=0, dopo_s=0)  # nome già usato
    _porzione(client, master, 422, nome="Rotta", da_ora=T0, a_ora=T0 - 1)
    _porzione(client, master, 422, nome="Rotta", da_ora=T0, a_ora=T0 + 1, prima_s=1)
    _porzione(client, master, 422, nome="Rotta", prima_s=0, dopo_s=0, generi=["boh"])
    _porzione(client, master, 422, nome="Rotta", prima_s=0, dopo_s=0, entita=[{"tipo": "pg", "id": 999999}])
    _porzione(client, master, 422, nome="Rotta")  # senza finestra
    # relativa: segue l'orologio
    rel = _porzione(client, master, nome="Gli ultimi 10 giorni", prima_s=10 * GIORNO, dopo_s=0)
    assert (rel["da"], rel["a"]) == (T0 - 10 * GIORNO, T0)
    _orologio(client, master, T0 + 5 * GIORNO)
    rel = next(p for p in _ok(client.get(f"{C}/porzioni", headers=master)) if p["id"] == rel["id"])
    assert (rel["da"], rel["a"]) == (T0 - 5 * GIORNO, T0 + 5 * GIORNO)
    # da relativa a fissa: l'altra si toglie
    ch = _ok(client.patch(f"{C}/porzioni/{rel['id']}", json={"da_ora": 0, "a_ora": GIORNO}, headers=master))
    assert ch["modo"] == "fissa" and ch["prima_s"] is None
    assert client.delete(f"{C}/porzioni/{rel['id']}", headers=master).status_code == 204
    _ok(client.get(f"{C}/porzioni/{rel['id']}/lettura", headers=master), 404)


def test_il_confronto_di_due_porzioni_con_i_delta_delle_fonti(client, master):
    valeria = id_regno("valeria")
    a = _porzione(client, master, nome="Prima", da_ora=T0, a_ora=T0 + GIORNO - 1)
    b = _porzione(client, master, nome="Dopo", da_ora=T0 + GIORNO, a_ora=T0 + 2 * GIORNO - 1)
    def verso_valeria(pid):
        k = _riga(_ok(client.get(f"{C}/porzioni/{pid}/lettura", headers=master))["riepilogo"], "pg", KELVIN) or {}
        return sum(x["valore"] for x in k.get("misure", []) if x["misura"] == "reputazione"
                   and x["verso"]["id"] == valeria)
    base = verso_valeria(a["id"])  # la campagna di esempio ha già la sua storia al giorno 100
    # nella prima: la reputazione verso Valeria scende di 10
    _orologio(client, master, T0 + 3600)
    _ok(client.post(f"/api/reputazione/pg/{KELVIN}", json={"bersaglio": {"tipo": "regno", "id": valeria},
                                                           "delta": -10, "motivo": "Uno sgarbo"}, headers=master))
    # nella seconda: sale di 4 e di 3, un possedimento passa a Kelvin, un obiettivo è spuntato
    _orologio(client, master, T0 + GIORNO + 3600)
    for d in (4, 3):
        _ok(client.post(f"/api/reputazione/pg/{KELVIN}", json={"bersaglio": {"tipo": "regno", "id": valeria},
                                                               "delta": d}, headers=master))
    pos = next(p for p in _ok(client.get("/api/regni/possedimenti", headers=master)) if p["titolare"])
    prima = pos["titolare"]
    _ok(client.post(f"/api/regni/possedimenti/{pos['id']}/passaggio",
                    json={"titolare": {"tipo": "pg", "id": KELVIN}, "motivo": "conquista"}, headers=master))
    m = _ok(client.post("/api/missioni", json={"titolo": "La cantina", "rarita": "comune"}, headers=master), 201)
    _ok(client.post("/api/missioni/obiettivi", json={"missione_id": m["id"], "testo": "Scaccia i topi"},
                    headers=master), 201)
    pid = _ok(client.post(f"/api/missioni/{m['id']}/partecipazioni", json={"titolare": {"tipo": "pg", "id": KELVIN}},
                          headers=master), 201)["partecipazione_id"]
    part = next(x for x in _ok(client.get(f"/api/missioni/{m['id']}", headers=master))["partecipazioni"]
                if x["id"] == pid)
    ob = part["obiettivi"][0]
    _orologio(client, master, T0 + GIORNO + 7200)
    ob = _ok(client.patch(f"/api/missioni/obiettivi/{ob['id']}", json={"spuntato": True}, headers=master))
    ob = next(x for x in _ok(client.get(f"/api/missioni/{m['id']}", headers=master))["partecipazioni"]
              if x["id"] == pid)["obiettivi"][0]
    assert ob["spuntato_ora"] == T0 + GIORNO + 7200
    # la lettura della seconda: l'obiettivo è una voce, i delta sono sommati
    lb = _ok(client.get(f"{C}/porzioni/{b['id']}/lettura", headers=master))
    assert any(v["genere"] == "obiettivo" and v["dato"] == {"tipo": "obiettivo", "id": ob["id"]} for v in lb["voci"])
    k = _riga(lb["riepilogo"], "pg", KELVIN)
    rep = next(x for x in k["misure"] if x["misura"] == "reputazione")
    assert rep["valore"] == 7 and rep["verso"]["id"] == valeria
    assert next(x for x in k["misure"] if x["misura"] == "possedimenti")["valore"] == 1
    assert k["generi"]["obiettivo"]["voci"] == 1
    perde = _riga(lb["riepilogo"], prima["tipo"], prima["id"])
    assert next(x for x in perde["misure"] if x["misura"] == "possedimenti")["valore"] == -1
    # il confronto: B − A
    c = _ok(client.get(f"{C}/confronto", params={"a": a["id"], "b": b["id"]}, headers=master))
    r = _riga(c["righe"], "pg", KELVIN)
    rep = next(x for x in r["differenza"]["misure"] if x["misura"] == "reputazione" and x["verso"]["id"] == valeria)
    assert (rep["a"], rep["b"], rep["differenza"]) == (base - 10, 7, 7 - (base - 10))
    assert r["b"]["generi"]["reputazione"]["voci"] == 2
    assert r["differenza"]["generi"]["reputazione"] == 2 - r["a"]["generi"]["reputazione"]["voci"]
    # togliere la spunta toglie l'ora di gioco
    _ok(client.patch(f"/api/missioni/obiettivi/{ob['id']}", json={"spuntato": False}, headers=master))
    lb = _ok(client.get(f"{C}/porzioni/{b['id']}/lettura", headers=master))
    assert not any(v["genere"] == "obiettivo" for v in lb["voci"])
    # come un PG: la porzione vede ciò che il PG sa
    _ok(client.patch(f"{C}/porzioni/{b['id']}", json={"pg_id": KELVIN}, headers=master))
    assert _ok(client.get(f"{C}/porzioni/{b['id']}/lettura", headers=master))["porzione"]["pg"]["id"] == KELVIN
