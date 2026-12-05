"""Le risposte del 5 dicembre, blocco 2: l'editor delle fasce del backlash (D449) e il racconto della sessione con
cadute e rialzi, improvvisati, backlash avvenuti e il diario nella sessione della sua data (D450)."""
import copy
import random

from sqlalchemy import select

from app import engine as E
from app import regole
from app.db import SessionLocal
from app.models import Scontro
from test_backlash import _dardo, _lancia, _seme
from test_d401_d405 import _def, _gesto
from test_d406_d409 import _scontro, _specie
from test_passo7a import cat

C = "/api/calendario"
F = "/api/backlash/fasce"
GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100, alla sessione 15


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _fascia(fasce, k):
    return next(f for f in fasce if f["chiave"] == k)


# ================================================================ D449: l'editor delle fasce

def test_d449_il_master_legge_e_cambia_le_fasce(client, master, p1):
    _seme()
    _ok(client.get(F, headers=p1), 403)
    _ok(client.put(F, json={"fasce": [{"chiave": "minore", "soglia": 9}]}, headers=p1), 403)
    fasce = _ok(client.get(F, headers=master))["fasce"]
    assert [f["chiave"] for f in fasce] == ["minore", "moderato", "maggiore", "grave", "catastrofico"]
    assert _fascia(fasce, "moderato")["effetto"] == {"lancio": 0.5, "danno": 1, "a_terra": False}
    assert _fascia(fasce, "catastrofico")["soglia"] is None and _fascia(fasce, "minore")["soglia"] == 8
    assert all(f["status_id"] for f in fasce)
    # un cambio valido: l'effetto di una fascia (anche in parte) e una soglia
    out = _ok(client.put(F, json={"fasce": [{"chiave": "moderato", "effetto": {"lancio": 0.25}},
                                            {"chiave": "minore", "soglia": 10}]}, headers=master))["fasce"]
    assert _fascia(out, "moderato")["effetto"] == {"lancio": 0.25, "danno": 1, "a_terra": False}
    assert _fascia(out, "minore")["soglia"] == 10
    # il motore legge gli stessi dati
    from app import backlash as BL
    with SessionLocal() as db:
        r = BL.regole_di(db)
        assert _fascia(r["fasce"], "moderato")["effetto"]["lancio"] == 0.25 and _fascia(r["fasce"], "minore")["max"] == 10
        # D419: la soglia lascia la traccia con chi l'ha cambiata
        (cambio,) = [x for x in regole.storia(db) if x["chiave"] == "backlash_fascia_minore_max"]
        assert (cambio["prima"], cambio["dopo"], cambio["utente_id"]) == (8, 10, 1)


def test_d449_le_fasce_si_validano_tutte_prima_di_scrivere(client, master):
    _seme()
    prima = _ok(client.get(F, headers=master))["fasce"]
    for corpo, parola in (
            ({"chiave": "moderato", "effetto": {"lancio": 1.5}}, "Lancio"),
            ({"chiave": "moderato", "effetto": {"danno": -1}}, "Danno"),
            ({"chiave": "moderato", "effetto": {"a_terra": "forse"}}, "A terra"),
            ({"chiave": "moderato", "effetto": {"colore": 1}}, "solo lancio"),
            ({"chiave": "catastrofico", "soglia": 40}, "ultima"),
            ({"chiave": "enorme", "soglia": 40}, "non è una fascia"),
            ({"chiave": "maggiore", "soglia": 12}, "salgono")):  # sotto il moderato (15)
        r = client.put(F, json={"fasce": [{"chiave": "minore", "soglia": 9}, corpo]}, headers=master)
        assert r.status_code == 422 and parola in r.json()["detail"], (corpo, r.text)
    # nessuna scrittura a metà: la soglia del minore (valida) non è cambiata
    assert _ok(client.get(F, headers=master))["fasce"] == prima
    # a terra per una fascia: un sì/no
    out = _ok(client.put(F, json={"fasce": [{"chiave": "grave", "effetto": {"a_terra": True}}]}, headers=master))
    assert _fascia(out["fasce"], "grave")["effetto"]["a_terra"] is True


# ================================================================ D450: il racconto

def test_d450_il_racconto_dice_improvvisati_e_backlash(client, master, p1, p2):
    _seme()
    c = cat(client, master)
    _gesto(client, master, _def(c), modo="applica")
    iid = _dardo(client, master)
    _lancia(client, master, iid, tiro=1)  # il backlash avviene
    m = _ok(client.get(f"{C}/sessioni/15/racconto", headers=master))
    (imp,) = m["improvvisati"]
    assert (imp["chi"], imp["abilita"], imp["livello"]) == ("Kelvin", "Lampo improvviso", 3)
    (bl,) = [x for x in m["backlash"] if x["abilita"] == "Saetta Arcana"]  # l'improvvisato tira il suo
    assert bl["chi"] == "Kelvin" and bl["abilita"] == "Saetta Arcana" and bl["fascia"] and bl["fascia_nome"]
    # il giocatore di Kelvin li legge; un altro giocatore, senza PG al tavolo, no
    g1 = _ok(client.get(f"{C}/sessioni/15/racconto", headers=p1))
    assert len(g1["improvvisati"]) == 1 and len(g1["backlash"]) == len(m["backlash"])
    g2 = _ok(client.get(f"{C}/sessioni/15/racconto", headers=p2))
    assert g2["improvvisati"] == [] and g2["backlash"] == []


def test_d450_le_cadute_e_i_rialzi(client, master, p1):
    topo = _specie(client, master, "Topo gigante")
    sid = _scontro(client, master, [1], {"creatura_id": topo})["id"]
    v = _ok(client.get("/api/scontri/attivo", headers=master))["scontro"]["version"]
    # D425: il Master porta a 0 la vita di Kelvin: cade come per un colpo
    _ok(client.post(f"/api/scontri/{sid}/combattenti/p1", json={"version": v, "hp": 0}, headers=master))
    with SessionLocal() as db:
        s = db.get(Scontro, sid)
        assert [(x["ev"], x["chi"]) for x in s.state["cadute"]] == [("a_terra", "p1")]
        # una cura lo rialza (D399), dal motore: chi lo rialza resta scritto
        st = copy.deepcopy(s.state)
        ctx = E.Ctx(st, None, random.Random(1))
        lupo = next(cid for cid, cb in st["combattenti"].items() if cb["lato"] != "alleati")
        E.heal(ctx, st["combattenti"][lupo], st["combattenti"]["p1"], 10, rialza=True)
        assert st["combattenti"]["p1"]["vivo"] and st["cadute"][-1] == {"r": st.get("round", 1), "ev": "rialzato",
                                                                         "chi": "p1", "da": lupo}
        s.state = st
        db.commit()
    m = _ok(client.get(f"{C}/sessioni/15/racconto", headers=master))
    assert [(x["evento"], x["chi"], x["da"]) for x in m["cadute"]] == [("a_terra", "Kelvin", None),
                                                                       ("rialzato", "Kelvin", "Topo gigante")]
    assert len(_ok(client.get(f"{C}/sessioni/15/racconto", headers=p1))["cadute"]) == 2


def test_d450_il_diario_va_nella_sessione_della_sua_data(client, master, p1):
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + GIORNO}, headers=master))
    _ok(client.post("/api/campaign/session", headers=master))  # la 16, dal giorno 101
    # scritte nella 16: una con la data della 15, una senza data esplicita (vale adesso: la 16)
    _ok(client.post("/api/journal", json={"title": "Ricordo del granaio", "visibility": "gruppo",
                                          "ora_gioco": T0 + 3600}, headers=p1), 201)
    _ok(client.post("/api/journal", json={"title": "Oggi", "visibility": "gruppo"}, headers=p1), 201)
    # una pagina con una data che nessuna sessione contiene resta in quella in cui è scritta
    _ok(client.post("/api/journal", json={"title": "Antichità", "visibility": "gruppo", "ora_gioco": 5},
                    headers=p1), 201)
    s15 = _ok(client.get(f"{C}/sessioni/15/racconto", headers=p1))["diario"]
    s16 = _ok(client.get(f"{C}/sessioni/16/racconto", headers=p1))["diario"]
    assert [(d["titolo"], d.get("scritta_nella_sessione")) for d in s15] == [("Ricordo del granaio", 16)]
    assert {d["titolo"] for d in s16} == {"Oggi", "Antichità"}
