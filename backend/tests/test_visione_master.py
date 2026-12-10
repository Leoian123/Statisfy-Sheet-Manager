"""D354 passo 5 (D374): l'interfaccia del Master. «Rivela a…»: le scelte con i nomi e l'elenco delle righe su un dato
(`/api/visione/scelte`, `?dato_tipo=&dato_id=`); «guarda come»: lo scontro e il gesto come li vede un PG scelto
(`guarda_pg`, `come`), con i comandi che restano del Master."""
import pytest
from conftest import login, tipo_legame

from app import visione as V

KELVIN, ERIC = 1, 2
L = "/api/legami"

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _scontro(client, master):
    return _ok(client.post("/api/scontri", json={"pg_ids": [1, 2], "creature": [{"name": "Lupo", "count": 1, "level": 30}],
                                                 "tiri": {"ini:p1": 20}}, headers=master))


def test_le_scelte_hanno_i_nomi(client, master):
    s = _ok(client.get("/api/visione/scelte", headers=master))
    oss = {(o["tipo"], o["id"]): o["nome"] for o in s["osservatori"]}
    assert oss[("pg", KELVIN)] and any(t == "organizzazione" for t, _ in oss)
    assert all(d["nome"] for d in s["dati"]) and any(d["tipo"] == "npc" for d in s["dati"])
    assert client.get("/api/visione/scelte", headers=login(client, "giocatore1")).status_code == 403


def test_l_elenco_su_un_dato(client, master):
    n = client.get("/api/npcs", headers=master).json()[0]["id"]
    lid = _ok(client.post(L, json={"tipo_id": tipo_legame("amicizia"), "da": f"png:{n}", "a": f"pg:{KELVIN}", "visibilita": "alcuni",
                                   "visibile_a": [ERIC]}, headers=master), 201)["id"]
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN}, "dato": {"tipo": "npc", "id": n},
                                         "campo": "vita", "grado": V.ESATTO}, headers=master))
    righe = _ok(client.get(f"/api/visione?dato_tipo=legame&dato_id={lid}", headers=master))["visioni"]
    assert [(r["osservatore"]["id"], r["dato"]["tipo"], r["grado"]) for r in righe] == [(ERIC, "legame", V.ESATTO)]
    assert "→" in righe[0]["dato"]["nome"]  # il legame ha un nome leggibile
    tutte = _ok(client.get("/api/visione", headers=master))["visioni"]
    assert {r["dato"]["tipo"] for r in tutte} >= {"legame", "npc"}


def test_il_master_guarda_lo_scontro_come_un_pg(client, master):
    _scontro(client, master)
    pieno = _ok(client.get("/api/scontri/attivo", headers=master))["scontro"]
    assert pieno["guarda_come"] is None and pieno["state"]["combattenti"]["n1"]["hp"] > 0
    sc = _ok(client.get(f"/api/scontri/attivo?guarda_pg={KELVIN}", headers=master))["scontro"]
    cs = sc["state"]["combattenti"]
    assert sc["guarda_come"]["id"] == KELVIN and sc["master"] is True and sc["tiri_a_mano"] is True
    assert cs["p1"]["stat"] and cs["n1"]["hp"] is None and cs["n1"]["stato_vita"] == "Illeso"
    # un giocatore non può guardare come un altro: il parametro non vale per lui
    p1 = login(client, "giocatore1")
    assert _ok(client.get(f"/api/scontri/attivo?guarda_pg={ERIC}", headers=p1))["scontro"]["guarda_come"] is None


def test_il_master_guarda_i_bersagli_come_un_pg(client, master):
    eid = next(c["creatura_id"] for c in _scontro(client, master)["state"]["combattenti"].values() if c.get("creatura_id"))
    voce = lambda r: next(e for e in r["bersagli"] if e["tipo"] == "creatura" and e["id"] == eid)
    assert voce(_ok(client.get("/api/gesto/entita", headers=master)))["hp"] > 0
    come = _ok(client.get(f"/api/gesto/entita?come={KELVIN}", headers=master))
    v = voce(come)
    assert v["hp"] is None and v["livello"] is None and v["fascia"]
    kelvin = next(e for e in come["bersagli"] if e["tipo"] == "pg" and e["id"] == KELVIN)
    assert kelvin["hp"] > 0  # i PG del suo giocatore restano interi
    assert {(e["tipo"], e["id"]) for e in come["chi"]} >= {("creatura", eid), ("pg", ERIC)}  # agisce con chiunque
