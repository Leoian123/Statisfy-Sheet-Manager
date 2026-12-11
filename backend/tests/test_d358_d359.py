"""D358: un innesco solo per tutti i sistemi; D359: sciogliere un party lo archivia (revisione 0075,
docs/migrazione/REGOLE/regni.md, reputazione.md, associazioni.md)."""
import logging

from alembic import command
import pytest
from sqlalchemy import MetaData, Table, inspect, select

from app import config, gruppi, inneschi
from app.db import SessionLocal, engine
from app.models import Character, Innesco
from conftest import id_regno
from migrations.runner import _config, prepara, testa as _testa, verifica

I, R = "/api/inneschi", "/api/regni"
KELVIN, ERIC = 1, 2
ANNO = 360 * 86400  # D315


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def ora(client, master) -> int:
    return _ok(client.get(I, headers=master))["ora_gioco"]


def orologio(client, master, a: int) -> None:
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": a}, headers=master))


def dio(client, master, nome="Luxor") -> int:
    return next(d["id"] for d in _ok(client.get("/api/catalogo/magia", headers=master))["dei"] if d["nome"] == nome)


def crea(client, master, atteso=201, **corpo) -> dict:
    return _ok(client.post(I, json=corpo, headers=master), atteso)


def torneo(client, master, **kw) -> dict:
    return crea(client, master, azione="avviso", proprietario={"tipo": "organizzazione", "id": id_regno("valeria")},
                testo="Il torneo del re", ogni_s=ANNO, **kw)


def tempio(client, master, **kw) -> dict:
    return crea(client, master, azione="reputazione", proprietario={"tipo": "pg", "id": KELVIN},
                bersaglio={"tipo": "dio", "id": dio(client, master)}, delta=-3, testo="Il tempio dimenticato",
                ogni_s=ANNO, **kw)


# ================================================================ D358

def test_d358_un_innesco_solo_per_regni_e_reputazione(client, master, p1):
    t, r = torneo(client, master), tempio(client, master)
    assert (t["azione"], t["proprietario"]["nome"], r["azione"], r["bersaglio"]["nome"]) == \
        ("avviso", "Valeria", "reputazione", "Luxor")
    tutti = _ok(client.get(I, headers=master))
    assert {"avviso", "dovuto", "reputazione"} <= set(tutti["azioni"])
    assert {i["id"] for i in tutti["inneschi"]} >= {t["id"], r["id"]}
    # le viste filtrano la stessa tabella: la reputazione per azione, il regno per chi lo possiede
    assert [i["id"] for i in _ok(client.get(f"{I}?azione=reputazione", headers=master))["inneschi"]] == [r["id"]]
    assert [i["id"] for i in _ok(client.get(f"{R}/{id_regno('valeria')}", headers=master))["inneschi"]] == [t["id"]]
    assert [i["id"] for i in _ok(client.get(f"{I}?pg_id={KELVIN}", headers=master))["inneschi"]] == [r["id"]]
    # il motore: scattati sono avvisi, uno per innesco, con il testo della sua azione
    orologio(client, master, ora(client, master) + 2 * ANNO)
    avv = {a["id"]: a for a in _ok(client.get(I, headers=master))["avvisi"]}
    assert avv[t["id"]]["avviso"] == "Valeria: Il torneo del re (2 volte)."
    assert avv[r["id"]]["avviso"] == "Kelvin: reputazione verso Luxor -6 (2 volte). Il tempio dimenticato"
    assert any(a.get("innesco_id") == t["id"] for a in _ok(client.get(f"{R}/avvisi", headers=master)))
    assert not any(a.get("innesco_id") == r["id"] for a in _ok(client.get(f"{R}/avvisi", headers=master)))
    # registrarli: ognuno fa la sua azione
    prima = next(x["valore"] for x in _ok(client.get(f"/api/reputazione/pg/{KELVIN}", headers=master))
                 if x["target"] == "Luxor")
    out = _ok(client.post(f"{I}/{r['id']}/registra", json={}, headers=master))
    assert out["scatti"] == 2 and out["riga"]["valore"] == prima - 6
    out = _ok(client.post(f"{I}/{t['id']}/registra", json={"nota": "vinto da Kelvin"}, headers=master))
    assert out["scatti"] == 2 and out["innesco"]["scattato"] == 0
    storia = _ok(client.get(f"{R}/storia?regno_id={id_regno('valeria')}", headers=master))
    assert storia[-1]["innesco_id"] == t["id"] and storia[-1]["nota"] == "vinto da Kelvin"
    # solo il Master
    assert client.get(I, headers=p1).status_code == 403


def test_d358_ogni_azione_ha_i_suoi_dati_e_i_suoi_proprietari(client, master):
    v = id_regno("valeria")
    crea(client, master, 422, azione="miracolo", proprietario={"tipo": "pg", "id": KELVIN}, ogni_s=10)
    crea(client, master, 422, azione="avviso", proprietario={"tipo": "organizzazione", "id": v}, ogni_s=10, delta=4)
    crea(client, master, 422, azione="reputazione", proprietario={"tipo": "organizzazione", "id": v}, ogni_s=10,
         bersaglio={"tipo": "dio", "id": dio(client, master)}, delta=4)
    crea(client, master, 422, azione="reputazione", proprietario={"tipo": "pg", "id": KELVIN}, ogni_s=10, delta=4)
    crea(client, master, 422, azione="avviso", proprietario={"tipo": "organizzazione", "id": v})  # quando?
    crea(client, master, 404, azione="avviso", proprietario={"tipo": "pg", "id": 999}, ogni_s=10)
    # non ancora scattato: 409; fermo, non scatta
    r = tempio(client, master)
    _ok(client.post(f"{I}/{r['id']}/registra", json={}, headers=master), 409)
    _ok(client.patch(f"{I}/{r['id']}", json={"attivo": False, "delta": 5}, headers=master))
    orologio(client, master, ora(client, master) + 3 * ANNO)
    assert not any(a["id"] == r["id"] for a in _ok(client.get(I, headers=master))["avvisi"])
    _ok(client.patch(f"{I}/{r['id']}", json={"delta": 0}, headers=master), 422)
    _ok(client.delete(f"{I}/{r['id']}", headers=master), 204)
    _ok(client.get(I, headers=master))  # nessuna riga orfana


def test_d358_un_sistema_nuovo_aggiunge_un_azione_non_una_tabella(client, master):
    """Un tipo di azione nuovo (qui uno di prova) si registra e funziona con la stessa tabella, rotta e motore."""
    contati = []
    prova = inneschi.Azione("prova", ("pg",), (), lambda db, i: None, lambda db, i, n: f"prova {n}",
                            lambda db, i, n, nota: contati.append(n) or {"contato": n})
    inneschi.nuova_azione(prova)
    try:
        i = crea(client, master, azione="prova", proprietario={"tipo": "pg", "id": ERIC}, tra_s=0)
        assert _ok(client.post(f"{I}/{i['id']}/registra", json={}, headers=master))["contato"] == 1 and contati == [1]
        assert _ok(client.get(f"{I}?azione=prova", headers=master))["inneschi"][0]["attivo"] is False  # una volta
    finally:
        inneschi.AZIONI.pop("prova", None)


def test_d358_il_tempo_che_passa_dice_gli_inneschi_scattati(client, master):
    t = torneo(client, master)
    contesto = _ok(client.get("/api/tempo/contesti", headers=master))["contesti"][0]["id"]
    passa = lambda s: _ok(client.post("/api/tempo/avanza", json={"char_ids": [KELVIN], "secondi": s,  # noqa: E731
                                                                  "contesto_id": contesto}, headers=master))
    assert passa(60)["inneschi"] == []
    out = passa(ANNO)["inneschi"]
    assert [(x["id"], x["scatti"], x["avviso"]) for x in out] == [(t["id"], 1, "Valeria: Il torneo del re.")]
    assert passa(60)["inneschi"] == []  # già scattato: non lo ripete


def test_d358_un_organizzazione_archiviata_non_da_avvisi(client, master):
    v = id_regno("valeria")
    t = torneo(client, master)
    orologio(client, master, ora(client, master) + ANNO)
    _ok(client.patch(f"/api/organizzazioni/{v}", json={"archiviata": True}, headers=master))
    assert not any(a["id"] == t["id"] for a in _ok(client.get(I, headers=master))["avvisi"])
    _ok(client.post(f"{I}/{t['id']}/registra", json={}, headers=master), 409)


# ================================================================ D359

def _membri(client, master, oid) -> set[str]:
    return {m["nome"] for m in _ok(client.get(f"/api/organizzazioni/{oid}", headers=master))["membri"]}


def test_d359_sciogliere_un_party_lo_archivia(client, master):
    g = _ok(client.post("/api/gruppi", json={"nome": "I viandanti", "membri": [{"tipo": "pg", "id": KELVIN},
                                                                              {"tipo": "pg", "id": ERIC}]},
                        headers=master), 201)
    gid = g["id"]
    with SessionLocal() as db:
        assert gruppi.insieme(db, db.get(Character, KELVIN), db.get(Character, ERIC))
    out = _ok(client.post(f"/api/gruppi/{gid}/sciogli", headers=master))
    # esce dagli elenchi dei gruppi, ma c'è: archiviata, con i membri di allora
    assert gid not in {x["id"] for x in out["gruppi"]}
    org = _ok(client.get(f"/api/organizzazioni/{gid}", headers=master))
    assert org["archiviata"] and _membri(client, master, gid) == {"Kelvin", "Eric"}
    with SessionLocal() as db:
        assert not gruppi.insieme(db, db.get(Character, KELVIN), db.get(Character, ERIC))
        assert gruppi.gruppo_di(db, db.get(Character, KELVIN)) is None
    _ok(client.post(f"/api/gruppi/{gid}/sciogli", headers=master), 404)  # già sciolto
    # i membri di allora possono entrare in un altro party (il tipo è esclusivo)
    nuovo = _ok(client.post("/api/gruppi", json={"nome": "I nuovi", "membri": [{"tipo": "pg", "id": KELVIN}]},
                            headers=master), 201)
    assert nuovo["spostati"] == []  # dal party sciolto non si esce: ne resta membro di allora
    # nel party sciolto non entra nessuno; tornare fra gli attivi con Kelvin in un altro party esclusivo è un 409
    _ok(client.post(f"/api/organizzazioni/{gid}/membri", json={"tipo": "pg", "id": 3, "forza": True},
                    headers=master), 409)
    _ok(client.patch(f"/api/organizzazioni/{gid}", json={"archiviata": False}, headers=master), 409)
    _ok(client.post(f"/api/organizzazioni/{nuovo['id']}/membri/esce", json={"tipo": "pg", "id": KELVIN},
                    headers=master))
    _ok(client.patch(f"/api/organizzazioni/{gid}", json={"archiviata": False}, headers=master))
    assert gid in {x["id"] for x in _ok(client.get("/api/gruppi", headers=master))["gruppi"]}
    with SessionLocal() as db:
        assert gruppi.insieme(db, db.get(Character, KELVIN), db.get(Character, ERIC))


# ================================================================ la revisione 0075

@pytest.mark.revisione
def test_revisione_0075_converte_gli_inneschi_e_torna_indietro(client, master, caplog):
    t = torneo(client, master)
    r = tempio(client, master)
    orologio(client, master, ora(client, master) + ANNO)
    _ok(client.post(f"{I}/{t['id']}/registra", json={"nota": "fatto"}, headers=master))
    solo_pg = crea(client, master, azione="avviso", proprietario={"tipo": "pg", "id": ERIC}, ogni_s=10)
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0074")
    assert f"l'innesco {solo_pg['id']}" in caplog.text and "1 inneschi persi" in caplog.text
    with engine.begin() as conn:
        tab = set(inspect(conn).get_table_names())
        assert "innesco" not in tab and {"innesco_regno", "innesco_reputazione"} <= tab
        ir = Table("innesco_regno", MetaData(), autoload_with=conn)
        rp = Table("innesco_reputazione", MetaData(), autoload_with=conn)
        assert [(x.id, x.regno_id, x.testo) for x in conn.execute(select(ir)).all()] == \
            [(t["id"], id_regno("valeria"), "Il torneo del re")]
        assert [(x.pg_id, x.dio_id, x.delta) for x in conn.execute(select(rp)).all()] == \
            [(KELVIN, r["bersaglio"]["id"], -3)]
        assert {f["referred_table"] for f in inspect(conn).get_foreign_keys("regno_evento")
                if f["constrained_columns"] == ["innesco_id"]} == {"innesco_regno"}
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0074"
    assert "1 inneschi di regni, 0 contratti di vassallaggio e 1 inneschi di reputazione" in caplog.text
    assert verifica(engine) == []
    with SessionLocal() as db:
        righe = list(db.scalars(select(Innesco).order_by(Innesco.id)))
        assert [(x.id, x.azione) for x in righe][0] == (t["id"], "avviso")  # lo stesso id: la storia lo indica
        assert [x.azione for x in righe] == ["avviso", "reputazione"]
    storia = _ok(client.get(f"{R}/storia?regno_id={id_regno('valeria')}", headers=master))
    assert storia[-1]["innesco_id"] == t["id"]
    # una seconda volta non cambia nulla; andata e ritorno di nuovo
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == _testa()
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0074")
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == []
