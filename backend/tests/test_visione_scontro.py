"""D354, passo 2: lo scontro e il gesto mostrano a ognuno ciò che vede il PG con cui guarda (app/visione.py,
`engine.Vista`). Il Master vede tutto; un giocatore vede interi i suoi combattenti, dei compagni di gruppo vita e
risorse esatte, degli altri il nome, la fascia e la vita a parole (D371)."""
import re

import pytest
from conftest import dai_abilita, login

from app import engine as E
from app.mech_templates import E as EFF, F, M

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=50)), tipo="skill", mp=0, tiro_colpire=False)
HP = re.compile(r"HP \d")


# ---------------------------------------------------------------- il motore (puro)

def test_la_vita_a_parole():
    assert [E.stato_vita(h, 100) for h in (100, 80, 51, 50, 1, 0)] == [
        "Illeso", "Ferito", "Ferito", "Gravemente ferito", "Gravemente ferito", "Inerme"]
    assert E.stato_vita(30, 100, soglia_grave=25) == "Ferito"


def test_righe_passi_e_soglie_secondo_la_vista():
    s = E.new_state([E.combatant("a", "Kelvin", "alleati", 100), E.combatant("n1", "Lupo", "nemici", 200)])
    ctx = E.Ctx(s, None, None)
    ctx.log("Lupo subisce 30 danni fisici.", "danno", vita={**s["combattenti"]["n1"], "hp": 40})
    ctx.step("Difesa −7", di=s["combattenti"]["n1"], alt="La difesa del bersaglio riduce il danno")
    ctx.step("Critico ×2")
    ctx.check("colpo:n1", "Colpire Lupo (≤ 61)", 61, di=s["combattenti"]["n1"], alt="Colpire Lupo")
    res = {"passi": ctx.steps, "passi_vista": ctx.steps_vista}
    tutto = E.Vista(partenza={k: E.INTERO for k in E.CAMPI_VISTA})
    poco = E.Vista(partenza={"vita": E.MINIMO})
    niente = E.Vista()
    riga = s["registro"][0]
    assert riga["t"] == "Lupo subisce 30 danni fisici. HP 40."  # chi non passa una vista legge tutto (il Master)
    assert E.testo_riga(riga, tutto) == riga["t"]
    assert E.testo_riga(riga, poco) == "Lupo subisce 30 danni fisici. Gravemente ferito."
    assert E.testo_riga(riga, niente) == "Lupo subisce 30 danni fisici."
    assert "v" not in E.righe(s["registro"], False, poco)[0]
    assert E.passi(res, tutto) == ["Difesa −7", "Critico ×2"]
    assert E.passi(res, poco) == ["La difesa del bersaglio riduce il danno", "Critico ×2"]
    r = E.richieste(ctx.requests, poco)[0]
    assert r["label"] == "Colpire Lupo" and r["soglia"] is None and "_vista" not in r
    assert E.richieste(ctx.requests, None)[0]["soglia"] == 61


def test_un_combattente_ridotto():
    s = E.new_state([E.combatant("n1", "Lupo", "nemici", 200, mp=30, stat_vals={"precisione": 80, "evasione": 12},
                                 resistenze={"fisico": 10})])
    s["combattenti"]["n1"]["hp"] = 150
    v = E.Vista(partenza={"vita": E.MINIMO, "status": E.ESATTO})
    c = E.public(s, vista=v)["combattenti"]["n1"]
    assert c["hp"] is None and c["hp_max"] is None and c["stato_vita"] == "Ferito"
    assert c["mp"] is None and c["stat"] == {} and c["resistenze"] == {} and c["abilita"] == []
    assert c["vista"]["vita"] == E.MINIMO
    pieno = E.public(s)["combattenti"]["n1"]  # senza vista: tutto, come prima
    assert pieno["hp"] == 150 and pieno["stat"]["evasione"] == 12 and "vista" not in pieno


# ---------------------------------------------------------------- lo scontro

def _scontro(client, master, pg_ids=(1, 2)):
    body = {"pg_ids": list(pg_ids), "creature": [{"name": "Lupo", "count": 1, "level": 30}], "tiri": {"ini:p1": 20}}
    r = client.post("/api/scontri", json=body, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def test_il_giocatore_vede_come_il_suo_pg(client, master):
    _scontro(client, master)
    p1 = login(client, "giocatore1")  # Kelvin, p1; Eric (p2) è un compagno del suo gruppo
    sc = client.get("/api/scontri/attivo", headers=p1).json()["scontro"]
    cs = sc["state"]["combattenti"]
    assert sc["come"] == "p1"
    io, eric, lupo = cs["p1"], cs["p2"], cs["n1"]
    assert io["hp"] > 0 and io["stat"] and io["abilita"]  # sé stesso: tutto
    assert eric["hp"] > 0 and eric["stat"] == {} and eric["abilita"] == []  # un compagno: vita e risorse, non altro
    assert lupo["hp"] is None and lupo["stato_vita"] == "Illeso" and lupo["stat"] == {} and lupo["abilita"] == []
    m = client.get("/api/scontri/attivo", headers=master).json()["scontro"]["state"]["combattenti"]["n1"]
    assert m["hp"] > 0 and m["stat"] and "vista" not in m


def test_registro_e_passi_dell_azione(client, master):
    sc = _scontro(client, master, (1,))
    p1 = login(client, "giocatore1")
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=p1, json={
        "version": sc["version"], "attore": "p1", "abilita": "Attacco", "bersagli": ["n1"],
        "tiri": {"colpo:n1": 1, "crit:att.0.n1": 100, "blocco:att.0.n1": 100}})
    assert r.status_code == 200, r.text
    righe = r.json()["result"]["eventi"]
    colpi = [x["t"] for x in righe if "subisce" in x["t"]]
    assert colpi and not any(HP.search(t) for t in colpi)
    assert all(t.endswith(("Illeso.", "Ferito.", "Gravemente ferito.", "Inerme.")) for t in colpi)
    assert not any(re.search(r"Difesa −\d|Resistenza \d", p) for p in r.json()["result"]["passi"])
    assert not any("≤" in x["t"] for x in righe)  # «Tiri dati a mano» senza la soglia per colpire
    reg = client.get("/api/scontri/attivo", headers=p1).json()["scontro"]["state"]["registro"]
    assert not any("subisce" in x["t"] and HP.search(x["t"]) for x in reg)
    # l'ordine d'apertura senza l'iniziativa del Lupo (una sua statistica)
    assert any(x["t"] == "Inizia lo scontro. Ordine: Kelvin, Lupo." for x in reg), reg
    reg_m = client.get("/api/scontri/attivo", headers=master).json()["scontro"]["state"]["registro"]
    assert any("subisce" in x["t"] and HP.search(x["t"]) for x in reg_m)  # il Master legge la vita


def test_d588_il_master_rivela_e_le_righe_di_prima_restano_com_erano(client, master):
    """D588 (corregge la prova di D354, per cui anche il registro vecchio si svelava): una rivelazione vale da allora in
    poi. I combattenti mostrano la vita, la riga di prima resta a parole, quella dopo porta il numero."""
    sc = _scontro(client, master, (1,))
    p1 = login(client, "giocatore1")
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=p1, json={
        "version": sc["version"], "attore": "p1", "abilita": "Attacco", "bersagli": ["n1"],
        "tiri": {"colpo:n1": 1, "crit:att.0.n1": 100, "blocco:att.0.n1": 100}})
    assert r.status_code == 200, r.text
    eid = sc["state"]["combattenti"]["n1"]["creatura_id"]
    v = client.put("/api/visione", headers=master, json={"osservatore": {"tipo": "pg", "id": 1},
                                                        "dato": {"tipo": "creatura", "id": eid}, "campo": "vita",
                                                        "grado": 3})
    assert v.status_code == 200, v.text
    st = client.get("/api/scontri/attivo", headers=p1).json()["scontro"]["state"]
    assert st["combattenti"]["n1"]["hp"] > 0
    prima = [x["t"] for x in st["registro"] if "subisce" in x["t"]]
    assert prima and not any(HP.search(t) for t in prima)
    sc = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/n1", headers=master, json={"version": sc["version"], "hp": 1})
    assert r.status_code == 200, r.text
    st = client.get("/api/scontri/attivo", headers=p1).json()["scontro"]["state"]
    assert any(x["t"].startswith("Master:") and "HP 1" in x["t"] for x in st["registro"])
    assert [x["t"] for x in st["registro"] if "subisce" in x["t"]] == prima


def test_la_soglia_per_colpire_non_dice_l_evasione(client, master):
    sc = _scontro(client, master, (1,))
    p1 = login(client, "giocatore1")
    st = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    k = next(a["id"] for a in st["state"]["combattenti"]["p1"]["abilita"] if a["nome"] == "Attacco")
    pl = client.post(f"/api/scontri/{sc['id']}/anteprima", headers=p1, json={"attore": "p1", "abilita": k,
                                                                             "bersagli": ["n1"]}).json()
    colpo = next(x for x in pl["richieste"] if x["key"].startswith("colpo:"))
    assert colpo["soglia"] is None and "≤" not in colpo["label"]
    pm = client.post(f"/api/scontri/{sc['id']}/anteprima", headers=master, json={"attore": "p1", "abilita": k,
                                                                                 "bersagli": ["n1"]}).json()
    assert next(x for x in pm["richieste"] if x["key"].startswith("colpo:"))["soglia"] is not None


# ---------------------------------------------------------------- il gesto

def _esemplare(client, master) -> int:
    r = client.post("/api/scontri", json={"pg_ids": [3], "creature": [{"name": "Bandito", "level": 80}]},
                    headers=master)
    assert r.status_code == 200, r.text
    return next(c["creatura_id"] for c in r.json()["state"]["combattenti"].values() if c.get("creatura_id"))


def test_gesto_entita_altri_pg_e_rivelazione(client, master):
    p1 = login(client, "giocatore1")
    voci = {(e["tipo"], e["id"]): e for e in client.get("/api/gesto/entita", headers=p1).json()["bersagli"]}
    io, eric = voci[("pg", 1)], voci[("pg", 2)]
    assert io["livello"] is not None and io["hp"] is not None
    # D371: un altro PG non è più esatto nel gesto: un compagno ha la vita esatta, ma il livello è la fascia
    assert eric["livello"] is None and eric["fascia"] and eric["hp"] is not None and eric["sotto"] == ""
    eid = _esemplare(client, master)
    k = dai_abilita(client, master, 1, "Colpo secco", COLPO, grado=3)["chiave"]
    corpo = {"chi": {"tipo": "pg", "id": 1}, "abilita": k, "bersagli": [{"tipo": "creatura", "id": eid}],
             "modo": "stima"}
    assert client.post("/api/gesto", json=corpo, headers=p1).json()["lanci"] is None
    client.put("/api/visione", headers=master, json={"osservatore": {"tipo": "pg", "id": 1},
                                                     "dato": {"tipo": "creatura", "id": eid}, "campo": "vita",
                                                     "grado": 3})
    b = next(e for e in client.get("/api/gesto/entita", headers=p1).json()["bersagli"]
             if e["tipo"] == "creatura" and e["id"] == eid)
    assert b["hp"] > 0 and "stato_vita" not in b
    assert client.post("/api/gesto", json=corpo, headers=p1).json()["lanci"] > 0
    # nascosto del tutto: non è fra i bersagli
    client.put("/api/visione", headers=master, json={"osservatore": {"tipo": "pg", "id": 1},
                                                     "dato": {"tipo": "creatura", "id": eid}, "grado": 0})
    assert not any(e["tipo"] == "creatura" and e["id"] == eid
                   for e in client.get("/api/gesto/entita", headers=p1).json()["bersagli"])


def test_gesto_applica_scrive_la_vita_a_parole(client, master):
    eid = _esemplare(client, master)
    k = dai_abilita(client, master, 1, "Colpo secco", COLPO, grado=3)["chiave"]
    p1 = login(client, "giocatore1")
    out = client.post("/api/gesto", headers=p1, json={"chi": {"tipo": "pg", "id": 1}, "abilita": k,
                                                       "bersagli": [{"tipo": "creatura", "id": eid}],
                                                       "modo": "applica"})
    assert out.status_code == 200, out.text
    colpi = [t for t in out.json()["eventi"] if "subisce" in t]
    assert colpi and not any(HP.search(t) for t in colpi)
    log = client.get("/api/characters/1", headers=master).json()["combat"]["log"]
    assert not any("Bandito" in line and HP.search(line) for line in log)  # la plancia di Kelvin, letta dal giocatore


def test_le_righe_del_paradigma_seguono_la_visione_delle_abilita(client, master):
    """Prova «Magia», B2: le righe «Paradigma» e «Overcast» dicono le sfere e i gradi di chi lancia. Le legge chi
    vede esatte le sue abilità (sé stesso, il Master); chi le vede a «nulla» non le legge (D354)."""
    from test_passo7a import cat, crea, sfera
    from test_passo7b import dai
    from test_passo7c import DARDO
    c = cat(client, master)
    dardo = crea(client, master, tipo="incantesimo", nome="Saetta Arcana", mech=DARDO, sfere=[sfera(c, "Vis")],
                 livello_lancio=3)["id"]
    iid = dai(client, master, dardo, pid=2)["id"]  # a Eric (p2), compagno di Kelvin
    sc = _scontro(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=master, json={
        "version": sc["version"], "attore": "p2", "abilita": f"ist:{iid}", "bersagli": ["n1"], "forza": True})
    assert r.status_code == 200, r.text
    reg_m = client.get("/api/scontri/attivo", headers=master).json()["scontro"]["state"]["registro"]
    assert any(x["t"].startswith("Paradigma:") for x in reg_m) and any(x["t"].startswith("Overcast:") for x in reg_m)
    p1 = login(client, "giocatore1")  # Kelvin non vede le abilità di Eric
    st = client.get("/api/scontri/attivo", headers=p1).json()["scontro"]["state"]
    assert st["combattenti"]["p2"]["abilita"] == []
    assert not any(x["t"].startswith(("Paradigma:", "Overcast:")) or not x["t"] for x in st["registro"])
    assert any("Eric usa Saetta Arcana" in x["t"] for x in st["registro"])
    p2 = login(client, "giocatore2")  # Eric legge le sue
    reg2 = client.get("/api/scontri/attivo", headers=p2).json()["scontro"]["state"]["registro"]
    assert any(x["t"].startswith("Paradigma:") for x in reg2)
