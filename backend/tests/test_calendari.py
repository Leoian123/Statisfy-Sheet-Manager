"""D380 (studio del calendario, passo 1; revisione 0086): i calendari, letture dell'orologio della campagna.

`app/calendari.py` legge l'orologio (`data`, `secondi`) ed è gemella di `frontend/src/lib/calendario.ts`: i casi comuni
(`frontend/tests/calendario.casi.json`) li verificano tutte e due. Le rotte: `/api/calendari` (app/routers/calendari.py).
"""
import json
from pathlib import Path

from conftest import login

from app import calendari as CAL
from app.db import SessionLocal

C = "/api/calendari"
CASI = json.loads((Path(__file__).resolve().parents[2] / "frontend" / "tests" / "calendario.casi.json")
                  .read_text(encoding="utf-8"))
GIORNO = 86400


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _per(cid):
    return next(c for c in CASI["calendari"] if c["id"] == cid)


def test_i_casi_comuni_con_lo_schermo():
    assert len(CASI["date"]) > 40 and len(CASI["inverse"]) > 40
    for c in CASI["date"]:
        assert CAL.data(_per(c["calendario"]), c["ora"]) == c["atteso"], c
    for c in CASI["inverse"]:
        assert CAL.secondi(_per(c["calendario"]), c["anno"], c["mese"], c["giorno"], c["ora"], c["minuto"]) \
            == c["atteso"], c


def test_i_calendari_di_partenza_e_l_orologio(client, master):
    p1 = login(client, "giocatore1")
    cs = _ok(client.get(C, headers=p1))
    assert [c["nome"] for c in cs] == ["Calendario di Aethermoor", "Calendario del mondo reale"]
    aeth, reale = cs
    assert aeth["principale"] and not reale["principale"]
    assert aeth["apertura"]["testo"] == "1 Primo mese 1844 · 00:00" and aeth["apertura"]["era"]["nome"] == "Era dei Regni"
    assert reale["apertura"]["testo"] == "domenica 1 gennaio 2045 · 00:00"
    assert reale["rapporto"] == {"num": 1, "den": 3} and len(reale["mesi"]) == 12 and len(reale["settimana"]) == 7
    # la campagna di esempio è al giorno 100 (D269): l'orologio si legge in tutti e due
    o = _ok(client.get("/api/tempo/orologio", headers=master))
    assert o["calendario"]["testo"] == "11 Quarto mese 1844 · 00:00"
    assert [d["testo"] for d in o["calendario"]["date"]] == ["11 Quarto mese 1844 · 00:00",
                                                             "venerdì 3 febbraio 2045 · 08:00"]
    # solo il Master vede gli archiviati e cambia i calendari
    assert client.get(f"{C}?archiviati=true", headers=p1).status_code == 403
    assert client.patch(f"{C}/{aeth['id']}", json={"nome": "X"}, headers=p1).status_code == 403
    with SessionLocal() as db:
        assert CAL.assicura_seed(db) == 0  # il seme non rifà ciò che c'è


def test_il_master_cambia_i_mesi_e_gli_id_restano(client, master):
    aeth = _ok(client.get(C, headers=master))[0]
    mesi = [{"id": m["id"], "nome": m["nome"], "giorni": m["giorni"]} for m in aeth["mesi"]]
    primo, quarto = mesi[0]["id"], mesi[3]["id"]
    mesi[3]["nome"] = "Mese del Germoglio"
    mesi[0], mesi[1] = mesi[1], mesi[0]  # scambiati: l'ordine è quello dell'elenco
    c = _ok(client.patch(f"{C}/{aeth['id']}", json={"mesi": mesi}, headers=master))
    assert c["mesi"][3] == {"id": quarto, "nome": "Mese del Germoglio", "giorni": 30}
    assert c["mesi"][1]["id"] == primo
    o = _ok(client.get("/api/tempo/orologio", headers=master))
    assert o["calendario"]["testo"] == "11 Mese del Germoglio 1844 · 00:00"
    # un mese in più senza id nasce; l'apertura resta dov'era
    c = _ok(client.patch(f"{C}/{aeth['id']}", json={"mesi": [*mesi, {"nome": "Mese bianco", "giorni": 5}]},
                         headers=master))
    assert len(c["mesi"]) == 13 and c["apertura"]["testo"] == "1 Secondo mese 1844 · 00:00"
    # due mesi con lo stesso nome no; nessun mese no
    r = client.patch(f"{C}/{aeth['id']}", json={"mesi": [*mesi, {"nome": "mese del germoglio", "giorni": 5}]},
                     headers=master)
    assert r.status_code == 422 and "stesso nome" in r.json()["detail"]
    assert client.patch(f"{C}/{aeth['id']}", json={"mesi": []}, headers=master).status_code == 422


def test_apertura_settimana_ed_ere(client, master):
    aeth = _ok(client.get(C, headers=master))[0]
    c = _ok(client.patch(f"{C}/{aeth['id']}", json={
        "inizio": {"anno": 1843, "mese": 11, "giorno": 20, "ora": 6, "minuto": 30},
        "settimana": [{"nome": "Lunare"}, {"nome": "Solare"}, {"nome": "Stellare"}], "settimana_apertura": 2},
        headers=master))
    assert c["apertura"]["testo"] == "Stellare 20 Dodicesimo mese 1843 · 06:30"
    # cambiare la settimana tiene il giorno dell'apertura, se c'è ancora
    sett = [{"id": g["id"], "nome": g["nome"]} for g in c["settimana"]]
    c = _ok(client.patch(f"{C}/{aeth['id']}", json={"settimana": [*sett, {"nome": "Vuoto"}]}, headers=master))
    assert c["apertura"]["settimana"]["nome"] == "Stellare"
    # l'orologio non cambia: cambia come si legge (giorno 100 dall'apertura)
    o = _ok(client.get("/api/tempo/orologio", headers=master))
    assert o["calendario"]["secondi"] == 100 * GIORNO
    assert o["calendario"]["testo"].endswith("1844 · 06:30")
    # le ere non si sovrappongono
    ere = [{"nome": "Prima", "dall_anno": 0, "all_anno": 100}, {"nome": "Seconda", "dall_anno": 99}]
    r = client.patch(f"{C}/{aeth['id']}", json={"ere": ere}, headers=master)
    assert r.status_code == 422 and "si sovrappongono" in r.json()["detail"]
    # la fine è esclusa: l'era dopo comincia nell'anno in cui la prima finisce («0–500, 500–800»)
    c = _ok(client.patch(f"{C}/{aeth['id']}", json={"ere": [ere[0], {"nome": "Seconda", "dall_anno": 100}]},
                         headers=master))
    assert c["apertura"]["era"]["nome"] == "Seconda"


def test_principale_archivio_e_un_calendario_nuovo(client, master):
    aeth, reale = _ok(client.get(C, headers=master))
    r = client.patch(f"{C}/{aeth['id']}", json={"archiviato": True}, headers=master)
    assert r.status_code == 422 and "principale" in r.json()["detail"]
    r = client.patch(f"{C}/{aeth['id']}", json={"principale": False}, headers=master)
    assert r.status_code == 422
    _ok(client.patch(f"{C}/{reale['id']}", json={"principale": True}, headers=master))
    cs = _ok(client.get(C, headers=master))
    assert [c["nome"] for c in cs] == ["Calendario del mondo reale", "Calendario di Aethermoor"]
    o = _ok(client.get("/api/tempo/orologio", headers=master))
    assert o["calendario"]["testo"] == "venerdì 3 febbraio 2045 · 08:00"
    _ok(client.patch(f"{C}/{aeth['id']}", json={"archiviato": True}, headers=master))
    assert [c["nome"] for c in _ok(client.get(C, headers=master))] == ["Calendario del mondo reale"]
    assert len(_ok(client.get(f"{C}?archiviati=true", headers=master))) == 2
    # un calendario nuovo: Raijin, che conta da un altro anno
    nuovo = _ok(client.post(C, json={"nome": "Calendario di Raijin", "rapporto": {"num": 1, "den": 1},
                                     "inizio": {"anno": 812, "mese": 0, "giorno": 1},
                                     "mesi": [{"nome": "Mese del Drago", "giorni": 180},
                                              {"nome": "Mese della Tempesta", "giorni": 180}]},
                            headers=master), 201)
    assert nuovo["principale"] is False and nuovo["apertura"]["testo"] == "1 Mese del Drago 812 · 00:00"
    r = client.post(C, json={"nome": "calendario di raijin", "rapporto": {"num": 1, "den": 1},
                             "inizio": {"anno": 1, "mese": 0, "giorno": 1}, "mesi": [{"nome": "A", "giorni": 1}]},
                    headers=master)
    assert r.status_code == 422 and "Esiste già" in r.json()["detail"]
    r = client.post(C, json={"nome": "Senza giorno", "rapporto": {"num": 1, "den": 1},
                             "inizio": {"anno": 1, "mese": 0, "giorno": 31}, "mesi": [{"nome": "A", "giorni": 30}]},
                    headers=master)
    assert r.status_code == 422 and "giorno dell'apertura" in r.json()["detail"]


def test_le_scadenze_portano_la_data(client, master):
    """Le rotte che già davano `calendario` accanto a un'ora (scelta 3888) ora danno la data letta."""
    r = _ok(client.post("/api/inneschi", json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": 1},
                                               "testo": "Promemoria", "tra_s": 2 * GIORNO}, headers=master), 201)
    assert r["calendario"]["testo"] == "13 Quarto mese 1844 · 00:00"
