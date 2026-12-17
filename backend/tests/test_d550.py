"""D550: una correzione del Master porta un motivo facoltativo, e il registro dello scontro lo mostra in coda alla riga,
al Master e ai giocatori; anche nella riga senza il numero, per chi non vede la vita esatta (D354)."""
from test_scontri import start


def _righe(client, h):
    st = client.get("/api/scontri/attivo", headers=h).json()["scontro"]["state"]
    return [x["t"] for x in st["registro"] if x["t"].startswith("Master:")]


def test_d550_il_motivo_della_correzione_sta_nel_registro(client, master, p1):
    sc = start(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/p1",
                    json={"version": sc["version"], "vivo": True, "hp": 40, "motivo": "  si rialza: pozione di Mey.  "},
                    headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/n1",
                    json={"version": sc["version"], "hp": 37, "motivo": "errore di calcolo"}, headers=master)
    assert r.status_code == 200, r.text
    nome = sc["state"]["combattenti"]["n1"]["nome"]
    m, g = _righe(client, master), _righe(client, p1)
    assert any(t.endswith("Motivo: si rialza: pozione di Mey.") and "HP 40" in t for t in m)
    assert any(t == f"Master: {nome} — HP 37. Motivo: errore di calcolo." for t in m)
    # il giocatore legge il motivo anche dove il numero gli è nascosto
    assert any(t == f"Master: {nome} — HP corretti. Motivo: errore di calcolo." for t in g)
    # senza motivo la riga è quella di prima; un motivo troppo lungo non passa
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/n1",
                    json={"version": r.json()["version"], "hp": 30}, headers=master)
    assert r.status_code == 200 and _righe(client, master)[-1] == f"Master: {nome} — HP 30."
    assert client.post(f"/api/scontri/{sc['id']}/combattenti/n1",
                       json={"version": r.json()["version"], "hp": 30, "motivo": "x" * 201}, headers=master).status_code == 422
