"""D503, i difetti dello scontro dal tavolo simulato del 7 dicembre: la lettura dello scontro rilegge le tabelle senza
avanzare la versione (N27); la durata di uno status si legge con l'unità della plancia («60 min», non «600 turni»);
ogni status porta ciò che fa in numeri (i modificatori del catalogo); «Passa» lascia la sua riga nel registro;
l'ordine dice il d20 del tiro d'iniziativa."""
from sqlalchemy import select

from conftest import login

from app import status as ST
from app.db import SessionLocal
from app.models import PgRisorsa, Risorsa

S = "/api/status"


def start(client, master):
    body = {"pg_ids": [1, 2], "creature": [{"name": "Lupo", "count": 1, "level": 1}],
            "tiri": {"ini:p1": 20, "ini:p2": 19, "ini:n1": 1}}
    r = client.post("/api/scontri", json=body, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def attivo(client, h) -> dict:
    r = client.get("/api/scontri/attivo", headers=h)
    assert r.status_code == 200, r.text
    return r.json()["scontro"]


def stat_id(client, h, codice: str) -> int:
    r = client.get("/api/catalogo/modificatori", headers=h)
    assert r.status_code == 200, r.text
    return next(s["id"] for s in r.json()["statistiche"] if s["codice"] == codice)


def torpore(client, master) -> dict:
    """Uno status con un modificatore vero: DEX −5, e un'ora di durata suggerita."""
    dex = stat_id(client, master, "DEX")
    r = client.post(S, json={"nome": "Torpore", "polarita": "cattivo", "durata_suggerita_s": 3600,
                             "modificatori": [{"bersaglio_tipo": "statistica", "statistica_id": dex, "tipo": "somma",
                                               "valore": -5}]}, headers=master)
    assert r.status_code == 201, r.text
    return r.json()


def mp_di(sc, cid):
    return sc["state"]["combattenti"][cid].get("mp")


def scrivi_mp(pg_id: int, valore: float) -> None:
    with SessionLocal() as db:
        mp = db.scalar(select(Risorsa).where(Risorsa.codice == "MP"))
        riga = db.scalar(select(PgRisorsa).where(PgRisorsa.pg_id == pg_id, PgRisorsa.risorsa_id == mp.voce_id))
        riga.attuale = valore
        db.commit()


def test_la_lettura_rilegge_le_tabelle_senza_avanzare_la_versione(client, master):
    sc = start(client, master)
    v = sc["version"]
    assert mp_di(sc, "p1") and mp_di(sc, "p1") > 10
    # fra due azioni: Mana speso dalla scheda e uno status dato dalla plancia del PG (fuori dallo scontro)
    scrivi_mp(1, 3)
    r = client.post(f"{S}/portatori/pg/1", json={"status": "Veleno", "durata_s": 60}, headers=master)
    assert r.status_code == 201, r.text
    letto = attivo(client, master)
    assert letto["version"] == v  # una lettura non è una scrittura: il blocco ottimistico resta quello
    assert mp_di(letto, "p1") == 3
    assert "Veleno" in [x["nome"] for x in letto["state"]["combattenti"]["p1"]["status"]]
    # anche il giocatore lo vede, e un'azione con la versione letta passa
    g = attivo(client, login(client, "giocatore1"))
    assert mp_di(g, "p1") == 3
    r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": letto["version"]}, headers=master)
    assert r.status_code == 200, r.text


def test_la_durata_si_legge_con_l_unita_della_plancia(client, master):
    assert ST.durata_leggibile(3600) == "60 min"
    assert ST.durata_leggibile(6) == "1 turno"
    assert ST.durata_leggibile(18) == "3 turni"
    assert ST.durata_leggibile(3 * 3600) == "3 ore"
    assert ST.durata_leggibile(5400 * 2) == "3 ore"
    assert ST.durata_leggibile(3 * 86400) == "3 giorni"
    assert ST.durata_leggibile(None) == "finché non viene rimosso"
    t = torpore(client, master)
    sc = start(client, master)
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/p1/status",
                    json={"version": sc["version"], "status": t["id"]}, headers=master)
    assert r.status_code == 200, r.text
    righe = [x["t"] for x in r.json()["state"]["registro"]]
    assert any("Torpore (60 min)" in x for x in righe), righe
    assert not any("600 turni" in x for x in righe)
    st = next(x for x in r.json()["state"]["combattenti"]["p1"]["status"] if x["nome"] == "Torpore")
    assert st["durata"] == "60 min"


def test_lo_status_dice_che_cosa_fa(client, master):
    t = torpore(client, master)
    r = client.post(f"{S}/portatori/pg/1", json={"status": t["id"]}, headers=master)
    assert r.status_code == 201, r.text
    riga = next(x for x in r.json()["status"] if x["nome"] == "Torpore")
    assert riga["effetti"] == ["DEX −5"]
    # sulla scheda del PG
    scheda = client.get("/api/characters/1", headers=master).json()
    assert next(x for x in scheda["status"] if x["nome"] == "Torpore")["effetti"] == ["DEX −5"]
    # e nello scontro
    sc = start(client, master)
    st = next(x for x in sc["state"]["combattenti"]["p1"]["status"] if x["nome"] == "Torpore")
    assert st["effetti"] == ["DEX −5"]
    # uno status senza modificatori non ne inventa
    assert ST.effetti_testi(None) == [] and ST.effetti_testi({"modificatori": []}, 4) == []


def test_un_modificatore_che_vale_l_intensita_si_legge_con_quella_dell_istanza(client, master):
    dex = stat_id(client, master, "DEX")
    r = client.post(S, json={"nome": "Intorpidito", "polarita": "cattivo",
                             "modificatori": [{"bersaglio_tipo": "statistica", "statistica_id": dex, "tipo": "somma",
                                               "valore": None, "fattore_intensita": -1}]}, headers=master)
    assert r.status_code == 201, r.text
    r = client.post(f"{S}/portatori/pg/1", json={"status": r.json()["id"], "valore": 7, "perenne": True},
                    headers=master)
    assert r.status_code == 201, r.text
    assert next(x for x in r.json()["status"] if x["nome"] == "Intorpidito")["effetti"] == ["DEX −7"]


def test_passa_lascia_la_sua_riga(client, master):
    sc = start(client, master)
    chi = sc["state"]["combattenti"][sc["state"]["ordine"][sc["state"]["turno"]]]["nome"]
    r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    assert any(x["t"] == f"{chi} passa e chiude il turno." for x in r.json()["state"]["registro"])


def test_l_ordine_dice_il_d20_del_tiro(client, master):
    sc = start(client, master)
    p1 = sc["state"]["combattenti"]["p1"]
    assert p1["iniziativa_dado"] == 20
    assert sc["state"]["combattenti"]["n1"]["iniziativa_dado"] == 1
