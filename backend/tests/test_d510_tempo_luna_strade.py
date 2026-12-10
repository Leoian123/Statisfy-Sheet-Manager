"""D510: il tempo, la luna e le strade (tavolo simulato del 7 dicembre, risposte dell'8 dicembre).

- «Il tempo passa» parte con i PG al tavolo: quelli della sessione, o quelli che contano nel tempo (D470);
- la luna del calendario: la fase di una data, la prossima nuova e la prossima piena;
- le distanze fra possedimenti in ore per mezzo, la riga del ritorno facoltativa, la proposta per un viaggio;
- le attività «Veglia» e «Viaggio» rigenerano di partenza come «Fuori combattimento»."""
from sqlalchemy import select

from app import calendari as CAL
from app import sessioni
from app.db import SessionLocal
from app.models import Character
from conftest import rettifica
from test_passo8 import pg_id
from test_regni import citta

T = "/api/tempo/contesti"
V = "/api/viaggi"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _tutti_i_pg() -> list[int]:
    with SessionLocal() as db:
        return list(db.scalars(select(Character.id).order_by(Character.id)))


# ---------------------------------------------------------------- chi è al tavolo

def test_il_tempo_passa_propone_i_presenti_della_sessione(client, master):
    kid = pg_id(client, master, "Kelvin")
    with SessionLocal() as db:
        sessioni.imposta_presenti(db, sessioni.corrente(db), [kid])
        db.commit()
    r = _ok(client.get(T, headers=master))
    assert r["proposti"] == [kid] and r["proposti_origine"] == "sessione"


def test_senza_sessione_propone_chi_conta_nel_tempo(client, master):
    tutti = _tutti_i_pg()
    assert len(tutti) > 1
    r = _ok(client.get(T, headers=master))
    assert r["proposti_origine"] == "conta"
    prima = set(r["proposti"])
    fuori = sorted(prima)[0]
    _ok(client.put(f"/api/presenti/{fuori}/conta", json={"in_conta": False}, headers=master))
    r = _ok(client.get(T, headers=master))
    assert fuori not in r["proposti"] and set(r["proposti"]) == prima - {fuori}


# ---------------------------------------------------------------- la luna

def _cal(num=1, den=1) -> dict:
    return {"id": 1, "rapporto": {"num": num, "den": den}}


def test_la_fase_della_luna_e_la_prossima_nuova_e_piena():
    d, luna = _cal(), {"ciclo_giorni": 8, "fase_zero": 0, "fasi": None}
    g = 86400
    assert CAL.fase(d, luna, 0)["nome"] == "Luna nuova"
    assert CAL.fase(d, luna, 2 * g)["nome"] == "Primo quarto"
    assert CAL.fase(d, luna, 4 * g)["nome"] == "Luna piena"
    assert CAL.prossima(d, luna, 0, CAL.PIENA) == 4 * g
    assert CAL.prossima(d, luna, 0, CAL.NUOVA) == 8 * g  # mai l'ora stessa: la prossima
    assert CAL.prossima(d, luna, 5 * g, CAL.NUOVA) == 8 * g
    # la fase all'apertura conta; i nomi scritti dal Master valgono al posto di quelli di partenza
    piena = {"ciclo_giorni": 8, "fase_zero": 0.5, "fasi": ["Buia", "Chiara"]}
    assert CAL.fase(d, piena, 0)["nome"] == "Chiara"
    assert CAL.prossima(d, piena, 0, CAL.NUOVA) == 4 * g
    # il ciclo è in giorni del calendario: con 1/3 un giorno del calendario sono tre giorni di gioco
    assert CAL.prossima(_cal(1, 3), luna, 0, CAL.PIENA) == 12 * g


def test_le_lune_si_scrivono_nel_calendario_e_si_leggono(client, master, p1):
    cal = _ok(client.get("/api/calendari", headers=master))[0]
    assert cal["lune"] == []
    assert client.patch(f"/api/calendari/{cal['id']}", json={"lune": [{"nome": "Selene", "ciclo_giorni": 30, "fase_zero": 1}]},
                        headers=master).status_code == 422
    c = _ok(client.patch(f"/api/calendari/{cal['id']}", json={"lune": [{"nome": "Selene", "ciclo_giorni": 29.5, "fase_zero": 0.25}]},
                         headers=master))
    assert [(x["nome"], x["ciclo_giorni"], x["fase_zero"], x["fasi"]) for x in c["lune"]] == [("Selene", 29.5, 0.25, None)]
    lid = c["lune"][0]["id"]
    # ogni utente legge la luna a una data
    r = _ok(client.get("/api/calendari/luna?ora=0", headers=p1))
    x = next(x for x in r["lune"] if x["luna_id"] == lid)
    assert x["fase"]["nome"] == "Primo quarto" and x["prossima_piena"] < x["prossima_nuova"]
    # rinominata resta la stessa riga; con l'elenco vuoto si toglie
    c = _ok(client.patch(f"/api/calendari/{cal['id']}", json={"lune": [{"id": lid, "nome": "Mene", "ciclo_giorni": 29.5,
                                                                       "fase_zero": 0.25, "fasi": ["Nuova", "Piena"]}]},
                         headers=master))
    assert c["lune"][0]["id"] == lid and c["lune"][0]["fasi"] == ["Nuova", "Piena"]
    c = _ok(client.patch(f"/api/calendari/{cal['id']}", json={"lune": []}, headers=master))
    assert c["lune"] == []
    assert _ok(client.get("/api/calendari/luna", headers=p1))["lune"] == []


# ---------------------------------------------------------------- le distanze

def test_mezzi_e_distanze_con_la_proposta_del_viaggio(client, master, p1):
    mezzi = {m["nome"]: m["id"] for m in _ok(client.get(f"{V}/mezzi", headers=master))}
    assert {"A piedi", "A cavallo"} <= set(mezzi)
    assert client.get(f"{V}/mezzi", headers=p1).status_code == 403
    a, b = citta(client, master, "Borgo d'Andata")["id"], citta(client, master, "Rocca del Ritorno")["id"]
    piedi = mezzi["A piedi"]
    # nessuna distanza: la proposta è vuota
    assert _ok(client.get(f"{V}/proposta?da_id={a}&a_id={b}&mezzo_id={piedi}", headers=master))["ore"] is None
    d = _ok(client.put(f"{V}/distanze", json={"da_id": a, "a_id": b, "mezzo_id": piedi, "ore": 6}, headers=master))
    assert d["ore"] == 6 and d["ritorno"] == 6 and not d["ritorno_scritto"]
    assert client.put(f"{V}/distanze", json={"da_id": a, "a_id": a, "mezzo_id": piedi, "ore": 1}, headers=master).status_code == 422
    # all'andata la riga, al ritorno la stessa riga finché il ritorno non è scritto
    p = _ok(client.get(f"{V}/proposta?da_id={a}&a_id={b}&mezzo_id={piedi}", headers=master))
    assert (p["ore"], p["secondi"], p["diretta"]) == (6, 6 * 3600, True)
    p = _ok(client.get(f"{V}/proposta?da_id={b}&a_id={a}&mezzo_id={piedi}", headers=master))
    assert (p["ore"], p["diretta"]) == (6, False)
    _ok(client.put(f"{V}/distanze", json={"da_id": b, "a_id": a, "mezzo_id": piedi, "ore": 8.5}, headers=master))
    p = _ok(client.get(f"{V}/proposta?da_id={b}&a_id={a}&mezzo_id={piedi}", headers=master))
    assert (p["ore"], p["diretta"]) == (8.5, True)
    righe = _ok(client.get(f"{V}/distanze?possedimento_id={a}", headers=master))
    andata = next(x for x in righe if x["da"]["id"] == a)
    assert andata["ritorno"] == 8.5 and andata["ritorno_scritto"]
    # un mezzo usato non si toglie; uno nuovo sì
    assert client.delete(f"{V}/mezzi/{piedi}", headers=master).status_code == 409
    nave = _ok(client.post(f"{V}/mezzi", json={"nome": "In nave"}, headers=master), 201)["id"]
    assert client.post(f"{V}/mezzi", json={"nome": "in nave"}, headers=master).status_code == 422
    assert client.delete(f"{V}/mezzi/{nave}", headers=master).status_code == 204
    # togliere una riga; eliminare un possedimento toglie le sue distanze
    assert client.delete(f"{V}/distanze/{andata['id']}", headers=master).status_code == 204
    assert client.delete(f"/api/regni/possedimenti/{a}", headers=master).status_code == 204
    assert _ok(client.get(f"{V}/distanze", headers=master)) == []


# ---------------------------------------------------------------- veglia e viaggio

def test_veglia_e_viaggio_rigenerano_come_fuori_combattimento(client, master):
    r = _ok(client.get(T, headers=master))
    per_nome = {c["nome"]: c for c in r["contesti"]}
    fuori = per_nome["Fuori combattimento"]
    regole = sorted((x["risorsa"], x["formula"], x["ogni_secondi"]) for x in fuori["rigenerazioni"])
    assert regole
    for nome in ("Veglia", "Viaggio"):
        assert sorted((x["risorsa"], x["formula"], x["ogni_secondi"]) for x in per_nome[nome]["rigenerazioni"]) == regole
    kid = pg_id(client, master, "Kelvin")
    recuperi = {}
    for nome in ("Fuori combattimento", "Veglia", "Viaggio"):
        rettifica(client, master, kid, "HP", 1)
        out = _ok(client.post("/api/tempo/avanza", json={"char_ids": [kid], "secondi": 600, "contesto_id": per_nome[nome]["id"],
                                                         "muove_orologio": False}, headers=master))
        recuperi[nome] = out["personaggi"][0]["recuperato"].get("hp")
    assert recuperi["Fuori combattimento"] and recuperi["Veglia"] == recuperi["Viaggio"] == recuperi["Fuori combattimento"]
