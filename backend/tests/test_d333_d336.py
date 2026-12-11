"""D333–D336: la reputazione di un PG verso un'entità, per id (revisione 0071, docs/migrazione/REGOLE/
reputazione.md)."""
import logging

from alembic import command
import pytest
from sqlalchemy import MetaData, Table, inspect, select, update

from app import config
from app.db import SessionLocal, engine
from app.models import Character, Npc, Reputazione
from conftest import id_regno, login
from migrations.runner import _config, prepara, verifica

P, M = "/api/reputazione", "/api/missioni"
KELVIN, ERIC = 1, 2


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def reps(client, h, pg=KELVIN) -> dict:
    return {r["target"]: r for r in _ok(client.get(f"{P}/pg/{pg}", headers=h))}


def npc(nome="Marta la Locandiera") -> int:
    with SessionLocal() as db:
        return db.scalar(select(Npc.id).where(Npc.name == nome))


def dio(client, master, nome="Luxor") -> int:
    return next(d["id"] for d in _ok(client.get("/api/catalogo/magia", headers=master))["dei"] if d["nome"] == nome)


def rettifica(client, master, tipo, bid, atteso=200, pg=KELVIN, **kw):
    return _ok(client.post(f"{P}/pg/{pg}", json={"bersaglio": {"tipo": tipo, "id": bid}, **kw}, headers=master),
               atteso)


def test_d333_la_reputazione_e_verso_un_entita_per_id(client, master, p1, p2):
    r = reps(client, p1)
    assert set(r) == {"Valeria", "Marta la Locandiera", "Luxor"}
    assert r["Valeria"]["bersaglio"] == {"tipo": "organizzazione", "id": id_regno("valeria"), "nome": "Valeria"}
    assert r["Marta la Locandiera"]["bersaglio"]["tipo"] == "npc" and r["Luxor"]["bersaglio"]["tipo"] == "dio"
    # il «tipo» viene dal bersaglio: il tipo dell'organizzazione, PNG, Dio
    assert {k: x["scope"] for k, x in r.items()} == {"Valeria": "Regno",
                                                      "Marta la Locandiera": "PNG", "Luxor": "Dio"}
    # la scheda le porta nella forma di sempre
    scheda = _ok(client.get(f"/api/characters/{KELVIN}", headers=p1))
    assert {x["target"]: x["value"] for x in scheda["reputation"]} == {k: x["value"] for k, x in r.items()}
    _ok(client.get(f"{P}/pg/{KELVIN}", headers=p2), 404)
    # la reputazione e la gilda non si scrivono più sulla scheda
    for body in ({"reputation": []}, {"gilda": {"nome": "X", "ruolo": ""}}):
        assert "non esiste più" in _ok(client.patch(f"/api/characters/{KELVIN}", json=body, headers=master),
                                       422)["detail"]
    # la gilda di sempre è un'appartenenza
    assert _ok(client.get(f"/api/characters/{ERIC}", headers=master))["gilda"] == {"nome": "Eclissi", "ruolo": "Capo"}


def test_d334_scala_e_fasce_per_tipo_di_bersaglio(client, master):
    marta = npc()
    assert rettifica(client, master, "npc", marta, valore=6)["riga"]["fascia"] == "Venerato"
    assert rettifica(client, master, "npc", marta, valore=50)["riga"]["valore"] == 10  # la portata dei PNG è ±10
    assert reps(client, master)["Valeria"]["range"] == 1000 and reps(client, master)["Valeria"]["label"] == "Amico"
    assert reps(client, master)["Luxor"]["label"] == "Ignoto"  # i dei hanno le loro fasce
    # il Master cambia le fasce, non la riga: l'etichetta emerge dal valore
    png = next(s for s in _ok(client.get(f"{P}/scale", headers=master)) if s["bersaglio"] == "png")
    _ok(client.patch(f"{P}/scale/{png['id']}", json={"fasce": [{"nome": "Nemico", "da": -10},
                                                               {"nome": "Leale", "da": 5}]}, headers=master))
    assert reps(client, master)["Marta la Locandiera"]["label"] == "Leale"
    _ok(client.patch(f"{P}/scale/{png['id']}", json={"fasce": [{"nome": "X", "da": 99}]}, headers=master), 422)
    # una scala per un tipo di organizzazione
    t = next(t for t in _ok(client.get("/api/organizzazioni/tipi", headers=master)) if t["nome"] == "Casato")
    _ok(client.post(f"{P}/scale", json={"nome": "Reputazione verso i casati", "bersaglio": "organizzazione",
                                        "tipo_organizzazione_id": t["id"], "portata": 50,
                                        "fasce": [{"nome": "Sconosciuto", "da": -50}]}, headers=master), 201)
    casa = _ok(client.post("/api/organizzazioni", json={"nome": "Casa Nera", "tipo_id": t["id"]}, headers=master), 201)
    assert rettifica(client, master, "organizzazione", casa["id"], delta=80)["riga"]["valore"] == 50


def test_d335_rettifica_missione_e_inneschi(client, master):
    marta, valeria = npc(), id_regno("valeria")
    prima = reps(client, master)
    # la rettifica del Master, con il motivo e la storia
    rettifica(client, master, "regno", valeria, delta=-40, motivo="Ha insultato il re")
    storia = _ok(client.get(f"{P}/pg/{KELVIN}/storia", headers=master))
    assert storia[0]["motivo"] == "Ha insultato il re" and storia[0]["delta"] == -40 and storia[0]["origine"] == "master"
    rettifica(client, master, "regno", valeria, atteso=422, delta=1, valore=1)  # uno dei due
    # la ricompensa di una missione: il finale verso il committente, un obiettivo verso un'altra entità
    m = _ok(client.post(M, json={"titolo": "La cantina", "rarita": "comune"}, headers=master), 201)
    o = _ok(client.post(f"{M}/obiettivi", json={"missione_id": m["id"], "testo": "Scaccia i topi",
                                                "reputazione": [{"verso": "regno", "id": valeria, "valore": 15}]},
                        headers=master), 201)["obiettivo_id"]
    _ok(client.post(f"{M}/obiettivi", json={"missione_id": m["id"], "testo": "Non fatto",
                                            "reputazione": [{"verso": "npc", "id": marta, "valore": -5}]},
                    headers=master), 201)
    f = _ok(client.post(f"{M}/finali", json={"missione_id": m["id"], "titolo": "Fatto", "condizioni": [o],
                                             "committente": {"tipo": "npc", "id": marta},
                                             "reputazione": [{"verso": "committente", "valore": 2}]},
                        headers=master), 201)["finale_id"]
    _ok(client.post(f"{M}/finali", json={"missione_id": m["id"], "titolo": "Rotto",
                                         "reputazione": [{"verso": "dio", "id": 999999, "valore": 1}]},
                    headers=master), 422)
    pid = _ok(client.post(f"{M}/{m['id']}/partecipazioni", json={"titolare": {"tipo": "pg", "id": KELVIN}},
                          headers=master), 201)["partecipazione_id"]
    d = _ok(client.get(f"{M}/{m['id']}", headers=master))
    p = next(x for x in d["partecipazioni"] if x["id"] == pid)
    fc = next(x for x in p["finali"] if x["titolo"] == "Fatto")
    oc = next(x for x in p["obiettivi"] if x["testo"] == "Scaccia i topi")
    assert fc["reputazione"][0]["verso"] == "committente" and oc["reputazione"][0]["valore"] == 15  # copiate
    _ok(client.patch(f"{M}/obiettivi/{oc['id']}", json={"spuntato": True}, headers=master))
    out = _ok(client.post(f"{M}/partecipazioni/{pid}/chiudi", json={"finale_id": fc["id"]}, headers=master))
    # scelta 4281: la risposta della chiusura porta i cambi di reputazione, gli stessi del resoconto
    assert out["reputazione"] == next(x for x in out["partecipazioni"] if x["id"] == pid)["resoconto"]["reputazione"]
    cambi = {(e["da"], a["pg"]["id"], a["bersaglio"]["nome"]) for e in out["reputazione"] for a in e["a"]}
    assert cambi == {("finale «Fatto»", KELVIN, "Marta la Locandiera"), ("obiettivo «Scaccia i topi»", KELVIN, "Valeria")}
    assert all("fascia" in a and "valore" in a for e in out["reputazione"] for a in e["a"])
    dopo = reps(client, master)
    assert dopo["Marta la Locandiera"]["value"] == min(10, prima["Marta la Locandiera"]["value"] + 2)
    assert dopo["Valeria"]["value"] == prima["Valeria"]["value"] - 40 + 15  # l'obiettivo non fatto non conta
    assert {e["origine"] for e in _ok(client.get(f"{P}/pg/{KELVIN}/storia", headers=master))} >= {"missione"}
    # gli inneschi: avvisi che il Master registra
    # D358: gli inneschi unici, l'azione «reputazione»; la vista della reputazione li filtra
    I = "/api/inneschi"
    ora = _ok(client.get(f"{I}?azione=reputazione", headers=master))["ora_gioco"]
    i = _ok(client.post(I, json={"azione": "reputazione", "proprietario": {"tipo": "pg", "id": KELVIN},
                                 "bersaglio": {"tipo": "dio", "id": dio(client, master)}, "delta": -3,
                                 "prossima_ora": ora + 10, "ogni_s": 10, "testo": "Il tempio dimenticato"},
                        headers=master), 201)
    _ok(client.post(f"{I}/{i['id']}/registra", headers=master), 409)  # non ancora scattato
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": ora + 25}, headers=master))
    avv = _ok(client.get(f"{I}?azione=reputazione", headers=master))["avvisi"]
    assert [(a["id"], a["scattato"]) for a in avv] == [(i["id"], 2)]
    r = _ok(client.post(f"{I}/{i['id']}/registra", headers=master))
    assert r["riga"]["valore"] == prima["Luxor"]["value"] - 6 and r["innesco"]["prossima_ora"] == ora + 30
    assert _ok(client.get(f"{I}?azione=reputazione", headers=master))["avvisi"] == []


def test_d336_il_giocatore_vede_fascia_e_numero(client, master, p1):
    rettifica(client, master, "npc", npc(), valore=-7, motivo="Segreto del Master")
    x = reps(client, p1)["Marta la Locandiera"]
    assert x["fascia"] == "Ostile" and x["valore"] == -7 and x["label"] == "Ostile" and x["value"] == -7
    # scelta 4260: la fascia successiva, per il dettaglio della scheda; in cima non ce n'è
    assert x["portata"] == 10 and x["prossima_fascia"] == {"nome": "Diffidente", "da": -6}
    rettifica(client, master, "npc", npc(), valore=10)
    assert reps(client, p1)["Marta la Locandiera"]["prossima_fascia"] is None
    _ok(client.get(f"{P}/pg/{KELVIN}/storia", headers=p1), 403)  # i motivi sono del Master
    _ok(client.post(f"{P}/pg/{KELVIN}", json={"bersaglio": {"tipo": "npc", "id": npc()}, "delta": 1}, headers=p1),
        403)


@pytest.mark.revisione
def test_revisione_0071_converte_la_scheda_e_torna_indietro(client, master, caplog):
    rettifica(client, master, "npc", npc(), valore=-3)
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0070")
    with engine.begin() as conn:
        assert not {"reputazione", "scala_reputazione"} & set(inspect(conn).get_table_names())
        ch = Table("characters", MetaData(), autoload_with=conn)
        kelvin = conn.execute(select(ch.c.reputation, ch.c.gilda).where(ch.c.id == KELVIN)).one()
        assert {r["target"]: (r["value"], r["label"]) for r in kelvin.reputation}["Marta la Locandiera"] == (
            -3, "Diffidente")
        eric = conn.execute(select(ch.c.gilda).where(ch.c.id == ERIC)).scalar()
        assert eric == {"nome": "Eclissi", "ruolo": "Capo"}
        # dati che il programma non sa collegare: un bersaglio che non c'è, una gilda che non è un'organizzazione
        conn.execute(update(ch).where(ch.c.id == ERIC).values(
            gilda={"nome": "Atlantidei", "ruolo": "Ombra"},
            reputation=[{"scope": "Regionale", "target": "Atlantide", "value": 12, "range": 100, "label": "Noto"},
                        {"scope": "Gruppo", "target": "Gilda dei Conciatori", "value": 42, "range": 100, "label": "A"},
                        {"scope": "PNG", "target": "Marta la Locandiera", "value": 4, "range": 10, "label": "X"}]))
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0070"
    assert "reputazioni 4 convertite, 2 da collegare; gilde 1 convertite, 1 da collegare" in caplog.text
    assert "1 annotazioni di gruppi non più validi tolte (D339)" in caplog.text
    assert verifica(engine) == []
    with SessionLocal() as db:
        eric = db.get(Character, ERIC)
        assert "Reputazione (da collegare): Atlantide — Regionale 12/100 Noto" in eric.profile["alleanze"]
        assert "Gilda (da collegare): Atlantidei — Ombra" in eric.profile["alleanze"]
        assert "Conciatori" not in eric.profile["alleanze"]  # D339: un gruppo non più valido si toglie
        assert db.scalar(select(Reputazione.valore).where(Reputazione.pg_id == ERIC,
                                                          Reputazione.npc_id == npc())) == 4
    # e indietro ancora: le annotazioni tornano righe e lasciano il profilo
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0070")
    with engine.connect() as conn:
        ch = Table("characters", MetaData(), autoload_with=conn)
        e = conn.execute(select(ch.c.reputation, ch.c.gilda, ch.c.profile).where(ch.c.id == ERIC)).one()
        assert {r["target"] for r in e.reputation} == {"Atlantide", "Marta la Locandiera"}
        assert e.gilda == {"nome": "Atlantidei", "ruolo": "Ombra"} and "da collegare" not in (e.profile or {}).get(
            "alleanze", "")
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
