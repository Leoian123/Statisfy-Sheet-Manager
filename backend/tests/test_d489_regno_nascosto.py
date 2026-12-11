"""D489, risposte dell'autore del 7 dicembre dopo la revisione 0113: un regno nascosto resta «????» per chi non ne
conosce l'esistenza, anche fuori dalla creazione; chi la conosce lo vede. Conoscerlo è la visione (D354, D373): il
regno è un dato narrativo sì/no (revisione 0114, `visione.di_regno_id`)."""
import logging

import pytest
from alembic import command
from sqlalchemy import MetaData, Table, inspect, select

from app import config
from app import regni as RG
from app import visione as V
from app.db import SessionLocal, engine
from app.models import Character, Regno, Visione
from conftest import id_regno
from migrations.runner import _config, prepara, verifica

KELVIN, ERIC = 1, 2  # di p1 e di p2, cittadini di Valeria
R, VIS = "/api/regni", "/api/visione"

pytestmark = pytest.mark.usefixtures("client")


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _nascondi(client, master, chiave="frostland", accesso="nascosto"):
    _ok(client.patch(f"{R}/{id_regno(chiave)}", json={"accesso": accesso}, headers=master))


def _visione(client, master, pg, grado, chiave="frostland", tipo="pg", fonte="master"):
    return _ok(client.put(VIS, json={"osservatore": {"tipo": tipo, "id": pg},
                                     "dato": {"tipo": "regno", "id": id_regno(chiave)}, "grado": grado,
                                     "fonte": fonte}, headers=master))


def _vede(client, h, pg) -> bool:
    """Il PG `pg` vede Frostland? Nell'elenco dei pubblici, nel suo dettaglio e nelle relazioni di Valeria."""
    elenco = _ok(client.get(f"{R}/pubblici?pg_id={pg}", headers=h))
    uno = client.get(f"{R}/pubblici/{id_regno('frostland')}?pg_id={pg}", headers=h)
    valeria = _ok(client.get(f"{R}/pubblici/{id_regno('valeria')}?pg_id={pg}", headers=h))
    nell_elenco = "Frostland" in str(elenco)
    assert nell_elenco == (uno.status_code == 200) == ("Frostland" in str(valeria)), (elenco, uno.text, valeria)
    return nell_elenco


# ---------------------------------------------------------------- non conosciuto: «????» e 404

def test_un_regno_nascosto_non_conosciuto_e_un_posto_senza_nome(client, master, p1):
    prima = _ok(client.get(f"{R}/pubblici", headers=p1))
    _nascondi(client, master)
    elenco = _ok(client.get(f"{R}/pubblici", headers=p1))
    assert "Frostland" not in str(elenco) and "Ironhold" not in str(elenco)
    assert len(elenco) == len(prima)
    ignoto = elenco[-1]  # in fondo: l'ordine alfabetico non dice il nome
    assert ignoto == RG.PUBBLICO_IGNOTO and (ignoto["id"], ignoto["nome"], ignoto["nascosto"]) == (None, "????", True)
    # il dettaglio è un 404 come un regno che non c'è
    r = client.get(f"{R}/pubblici/{id_regno('frostland')}", headers=p1)
    assert r.status_code == 404 and r.json()["detail"] == client.get(f"{R}/pubblici/999999", headers=p1).json()["detail"]
    # le relazioni di Valeria (pubbliche) verso Frostland non ne dicono il nome né l'id
    valeria = _ok(client.get(f"{R}/pubblici/{id_regno('valeria')}", headers=p1))
    altri = [x["altro"] for x in valeria["relazioni"]]
    assert {"id": None, "nome": "????", "nascosto": True, "archiviato": False} in altri
    assert id_regno("frostland") not in [a["id"] for a in altri]


def test_senza_pg_e_come_uno_spettatore(client, master):
    _nascondi(client, master)
    with SessionLocal() as db:
        assert RG.ignoti_a(db, []) == {id_regno("frostland"): "Frostland"}
        assert RG.ignoti_a(db, [], master=True) == {}


# ---------------------------------------------------------------- esserne parte

def test_chi_ne_e_partito_lo_conosce(client, master, p2):
    """Risposta dell'autore del 07/12: partire da un regno nascosto basta a conoscerlo («Ne è partito»)."""
    _nascondi(client, master)
    assert not _vede(client, p2, ERIC)
    _ok(client.patch(f"/api/characters/{ERIC}", json={"regno_di_partenza_id": id_regno("frostland")}, headers=master))
    assert _vede(client, p2, ERIC)
    assert "Frostland" in str(_ok(client.get(f"/api/characters/{ERIC}", headers=p2)))
    with SessionLocal() as db:
        assert RG.parte_del_regno(db, db.get(Character, ERIC), db.get(Regno, id_regno("frostland"))) == "Ne è partito"


def test_chi_ne_e_parte_lo_vede(client, master, p1, p2):
    _nascondi(client, master)
    assert not _vede(client, p2, ERIC)
    # cittadino (il Master cambia la cittadinanza dopo: resta libera, D489)
    _ok(client.patch(f"/api/characters/{ERIC}", json={"cittadinanza_id": id_regno("frostland")}, headers=master))
    assert _vede(client, p2, ERIC)
    scheda = _ok(client.get(f"/api/characters/{ERIC}", headers=p2))
    assert scheda["cittadinanza"]["nome"] == "Frostland"
    assert _ok(client.get(f"{R}/pg/{ERIC}", headers=p2))["cittadinanza"]["nome"] == "Frostland"
    # un altro PG (Kelvin) non lo vede
    assert not _vede(client, p1, KELVIN)


def test_parte_per_seggio_possedimento_vassallaggio_e_membro(client, master):
    _nascondi(client, master)
    fr = id_regno("frostland")
    with SessionLocal() as db:
        k, r = db.get(Character, KELVIN), db.get(Regno, fr)
        assert RG.parte_del_regno(db, k, r) == "" and not V.Lettore(db, k).conosce(r)
    # un possedimento dentro Ironhold (la capitale delle Frostland)
    iron = next(p for p in _ok(client.get(f"{R}/possedimenti", headers=master)) if p["nome"] == "Ironhold")
    tipo = iron["tipo"]["id"] if isinstance(iron.get("tipo"), dict) else iron["tipo_id"]
    casa = _ok(client.post(f"{R}/possedimenti", json={"nome": "Casa al gelo", "tipo_id": tipo,
                                                      "contenitore_id": iron["id"],
                                                      "titolare": {"tipo": "pg", "id": KELVIN}}, headers=master), 201)
    with SessionLocal() as db:
        assert RG.parte_del_regno(db, db.get(Character, KELVIN), db.get(Regno, fr)) == "Ha un possedimento nelle sue terre"
        f = V.spiega(db, db.get(Character, KELVIN), db.get(Regno, fr))["fonti"][0]
        assert (f["fonte"], f["grado"]) == ("parte", V.ESATTO)
    _ok(client.delete(f"{R}/possedimenti/{casa['id']}", headers=master), 204) if False else \
        client.delete(f"{R}/possedimenti/{casa['id']}", headers=master)
    # vassallo del regno
    v = _ok(client.post(f"{R}/vassallaggi", json={"vassallo": {"tipo": "pg", "id": KELVIN},
                                                 "signore": {"tipo": "regno", "id": fr}}, headers=master), 201)
    with SessionLocal() as db:
        assert RG.parte_del_regno(db, db.get(Character, KELVIN), db.get(Regno, fr)) == "Ne è vassallo"
    assert client.delete(f"{R}/vassallaggi/{v['id']}", headers=master).status_code == 204
    # un seggio
    s = _ok(client.post(f"{R}/{fr}/seggi", json={"nome": "Jarl del ghiaccio"}, headers=master), 201)
    _ok(client.post(f"{R}/seggi/{s['id']}/insedia", json={"occupante": {"tipo": "pg", "id": KELVIN}}, headers=master))
    with SessionLocal() as db:
        assert RG.parte_del_regno(db, db.get(Character, KELVIN), db.get(Regno, fr)) == "Siede in un suo seggio"
    # membro dell'organizzazione
    _ok(client.post(f"{R}/seggi/{s['id']}/insedia", json={"occupante": None}, headers=master))
    _ok(client.post(f"/api/organizzazioni/{fr}/membri", json={"tipo": "pg", "id": KELVIN, "forza": True},
                    headers=master))
    with SessionLocal() as db:
        assert RG.parte_del_regno(db, db.get(Character, KELVIN), db.get(Regno, fr)) == "Ne è membro"


# ---------------------------------------------------------------- il Master rivela, nega; saperlo da un altro

def test_rivelato_lo_vede_negato_no_anche_se_parte(client, master, p1, p2):
    _nascondi(client, master)
    _visione(client, master, KELVIN, V.ESATTO)
    assert _vede(client, p1, KELVIN)
    # Eric è cittadino, ma il Master glielo nega: vince su tutto, come per gli altri dati narrativi
    _ok(client.patch(f"/api/characters/{ERIC}", json={"cittadinanza_id": id_regno("frostland")}, headers=master))
    riga = _visione(client, master, ERIC, V.NULLA)
    assert not _vede(client, p2, ERIC)
    scheda = _ok(client.get(f"/api/characters/{ERIC}", headers=p2))
    assert scheda["cittadinanza"] == {"id": None, "nome": "????", "nascosto": True, "archiviato": False}
    assert "Frostland" not in str(_ok(client.get(f"{R}/pg/{ERIC}", headers=p2)))
    assert "Frostland" not in str(_ok(client.get("/api/characters", headers=p2)))
    # il Master vede la scheda intera; tolta la riga, la cittadinanza torna a valere
    assert _ok(client.get(f"/api/characters/{ERIC}", headers=master))["cittadinanza"]["nome"] == "Frostland"
    assert client.delete(f"{VIS}/{riga['id']}", headers=master).status_code == 204
    assert _vede(client, p2, ERIC)


def test_saperlo_da_un_altro_e_dall_organizzazione(client, master, p1):
    _nascondi(client, master)
    _ok(client.put(VIS, json={"osservatore": {"tipo": "pg", "id": KELVIN},
                              "dato": {"tipo": "regno", "id": id_regno("frostland")}, "grado": V.ESATTO,
                              "fonte": "altri", "da": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert _vede(client, p1, KELVIN)
    with SessionLocal() as db:
        f = V.spiega(db, db.get(Character, KELVIN), db.get(Regno, id_regno("frostland")))["fonti"][0]
        assert f["fonte"] == "altri" and "Eric" in f["perche"]
        # la riga si scrive sì/no
        with pytest.raises(V.VisioneNonValida):
            V.rivela(db, db.get(Character, KELVIN), db.get(Regno, id_regno("frostland")), "", V.MINIMO)
        with pytest.raises(V.VisioneNonValida):
            V.rivela(db, db.get(Character, KELVIN), db.get(Regno, id_regno("frostland")), "vita", V.ESATTO)


# ---------------------------------------------------------------- il Master vede tutto

def test_il_master_vede_tutto(client, master):
    _nascondi(client, master)
    elenco = _ok(client.get(f"{R}/pubblici", headers=master))
    assert "Frostland" in [x["nome"] for x in elenco]
    assert _ok(client.get(f"{R}/pubblici/{id_regno('frostland')}", headers=master))["nome"] == "Frostland"
    assert _ok(client.get(f"{R}/{id_regno('frostland')}", headers=master))["nome"] == "Frostland"
    # il Master che guarda con un PG vede come il PG
    assert not _vede(client, master, KELVIN)
    # fra ciò che si può rivelare c'è il regno nascosto (gli altri no: lo sanno tutti)
    dati = _ok(client.get(f"{VIS}/scelte", headers=master))["dati"]
    regni = [d for d in dati if d["tipo"] == "regno"]
    assert regni == [{"tipo": "regno", "id": id_regno("frostland"), "nome": "Frostland"}]


# ---------------------------------------------------------------- un regno non nascosto: nulla cambia

@pytest.mark.parametrize("accesso", ["aperto", "consigliato", "chiuso"])
def test_un_regno_non_nascosto_non_cambia(client, master, p1, accesso):
    prima = _ok(client.get(f"{R}/pubblici", headers=p1))
    _nascondi(client, master, accesso=accesso)
    assert _ok(client.get(f"{R}/pubblici", headers=p1)) == prima
    assert _vede(client, p1, KELVIN)
    with SessionLocal() as db:
        f = V.spiega(db, db.get(Character, KELVIN), db.get(Regno, id_regno("frostland")))["fonti"][0]
        assert (f["fonte"], f["grado"]) == ("partenza", V.ESATTO)
        assert RG.ignoti_a(db, [db.get(Character, KELVIN)]) == {}


# ---------------------------------------------------------------- le altre uscite per il giocatore

def test_calendario_reputazione_e_missioni(client, master, p1):
    fr = id_regno("frostland")
    _ok(client.post(f"/api/reputazione/pg/{KELVIN}", json={"bersaglio": {"tipo": "regno", "id": fr}, "delta": 5},
                    headers=master))
    cal_prima = _ok(client.get("/api/calendario", headers=p1))
    assert "Frostland" in str(cal_prima)  # le relazioni pubbliche con Frostland
    _nascondi(client, master)
    # D521: la reputazione basta a conoscere il regno; qui il Master lo nega con una sua riga, che vince ancora
    assert "Frostland" in str(_ok(client.get(f"/api/reputazione/pg/{KELVIN}", headers=p1)))
    _visione(client, master, KELVIN, V.NULLA)
    cal =_ok(client.get("/api/calendario", headers=p1))
    assert "Frostland" not in str(cal) and len(cal["voci"]) == len(cal_prima["voci"])
    ents = [e for v in cal["voci"] for e in v["entita"] if e["tipo"] == "regno"]
    assert {"tipo": "regno", "id": None, "nome": "????", "nascosto": True} in ents
    assert fr not in [e["id"] for e in ents]
    # cercare per entità un regno che non conosce non trova nulla
    assert _ok(client.get(f"/api/calendario?entita=regno:{fr}", headers=p1))["voci"] == []
    # il Master lo vede
    assert "Frostland" in str(_ok(client.get("/api/calendario", headers=master)))
    # la reputazione verso un regno che non conosce: «????»
    rep = _ok(client.get(f"/api/reputazione/pg/{KELVIN}", headers=p1))
    assert "Frostland" not in str(rep)
    riga = next(x for x in rep if x["bersaglio"]["nome"] == "????")
    assert (riga["bersaglio"]["id"], riga["target"]) == (None, "????")
    assert "Frostland" not in str(_ok(client.get(f"/api/characters/{KELVIN}", headers=p1))["reputation"])
    assert "Frostland" in str(_ok(client.get(f"/api/reputazione/pg/{KELVIN}", headers=master)))
    # le missioni
    assert "Frostland" not in str(_ok(client.get("/api/missioni", headers=p1)))


def test_maschera(client):
    ignoti = {7: "Frostland"}
    x = {"a": {"id": 7, "nome": "Frostland", "archiviato": False}, "b": {"id": 7, "nome": "Altro"},
         "t": ["Fra Valeria e Frostland", "Frostlandia resta", "Ironhold (Frostland)"], "n": 7}
    assert RG.maschera(x, ignoti) == {
        "a": {"id": None, "nome": "????", "nascosto": True, "archiviato": False}, "b": {"id": 7, "nome": "Altro"},
        "t": ["Fra Valeria e ????", "Frostlandia resta", "Ironhold (????)"], "n": 7}
    assert RG.maschera(x, {}) is x


# ---------------------------------------------------------------- la revisione 0114

@pytest.mark.revisione
def test_revisione_0114_avanti_e_indietro(client, master, caplog):
    _nascondi(client, master)
    _visione(client, master, KELVIN, V.ESATTO)
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0113")
    assert any("0114" in r.getMessage() for r in caplog.records)
    with engine.begin() as conn:
        assert "di_regno_id" not in {c["name"] for c in inspect(conn).get_columns("visione")}
        v = Table("visione", MetaData(), autoload_with=conn)
        assert "di_regno_id" not in str(v.c.keys())
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0113"
    assert verifica(engine) == []
    with engine.begin() as conn:
        assert "di_regno_id" in {c["name"] for c in inspect(conn).get_columns("visione")}
        assert "ix_visione_di_regno_id" in {i["name"] for i in inspect(conn).get_indexes("visione")}
    # una seconda volta avanti non fa nulla (idempotente): si parte dall'ultima revisione
    assert prepara(config.DATABASE_URL, copia=False)["da"] >= "0114"
    # la riga di prima non c'è più: Kelvin non lo conosce
    with SessionLocal() as db:
        assert db.scalar(select(Visione).where(Visione.di_regno_id.is_not(None))) is None
        assert not V.Lettore(db, db.get(Character, KELVIN)).conosce(db.get(Regno, id_regno("frostland")))
