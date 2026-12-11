"""D340–D343: il Maleficium e le maledizioni come status (revisione 0073, docs/migrazione/REGOLE/maledizioni.md)."""
import logging

from alembic import command
import pytest
from sqlalchemy import MetaData, Table, inspect, select, update

from app import config, dei
from app import status as ST
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, M
from app.models import Dio, Dominio, StatusIstanza, Voce
from migrations.runner import _config, prepara, testa as _testa, verifica
from test_missioni import ERIC, KELVIN, apri, chiudi, crea, finale, part
from test_passo6c3 import muori, riposo, usa
from test_scontri import give

PG = "/api/status/portatori/pg"
BRACCIO = "Braccio degli antichi"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def scheda(client, h, i=KELVIN) -> dict:
    return _ok(client.get(f"/api/characters/{i}", headers=h))


def maledizioni(client, h, i=KELVIN) -> list[str]:
    return [m["nome"] for m in scheda(client, h, i)["maledizioni"]]


def sid(nome: str) -> int:
    with SessionLocal() as db:
        return ST.id_di(db, nome)


def nuova(client, master, nome, **kw) -> int:
    """Una maledizione nuova nel catalogo: uno status derivato da «Maledizione»."""
    return _ok(client.post("/api/status", json={"nome": nome, "parent_id": sid("Maledizione"), **kw},
                           headers=master), 201)["id"]


# ================================================================ D340

def test_d340_il_maleficium_e_un_dominio_senza_dio(client, master):
    magia = _ok(client.get("/api/catalogo/magia", headers=master))
    mal = next(d for d in magia["domini"] if d["nome"] == "Maleficium")
    assert (mal["dio_id"], mal["dio"], mal["genitore_id"]) == (None, "", None)
    # è un tipo di danno, come ogni dominio (D41), e lo è lo status «Maledizione»
    cat = _ok(client.get("/api/status", headers=master))
    assert "Maleficium" in {t["nome"] for t in cat["tipi_danno"]}
    radice = next(s for s in cat["status"] if s["nome"] == "Maledizione")
    assert radice["tipo_danno"] == f"voce:{mal['id']}" and radice["polarita"] == "cattivo"
    # un dio nuovo non deriva dal Maleficium (non è dell'albero degli dei)
    with SessionLocal() as db:
        assert dei.dominio_di_partenza(db) != mal["id"]
        assert db.scalar(select(Dio.voce_id).where(Dio.dominio_id == mal["id"])) is None
    # il Master crea un altro dominio senza dio dal catalogo; un nome già preso no
    r = _ok(client.post("/api/catalogo/domini", json={"nome": "Malia antica", "genitore_id": mal["id"]},
                        headers=master), 201)
    nuovo = next(d for d in r["domini"] if d["nome"] == "Malia antica")
    assert (nuovo["dio_id"], nuovo["genitore_id"]) == (None, mal["id"])
    _ok(client.post("/api/catalogo/domini", json={"nome": "maleficium"}, headers=master), 422)


# ================================================================ D341, D343

def test_d341_la_scheda_mostra_gli_status_del_ramo(client, master, p1):
    m = scheda(client, p1)["maledizioni"]
    assert [x["nome"] for x in m] == [BRACCIO]
    # D343: bonus e malus sono nella descrizione
    assert m[0]["descrizione"] == ("Il braccio destro è posseduto da uno spirito antico.\n"
                                   "Bonus: +20% FOR nelle prove con il braccio posseduto\n"
                                   "Malus: −2 livelli di skill nei lavori di precisione")
    assert {"maledizione", "persiste_alla_morte", "non_dissolvibile"} <= set(m[0]["flags"])
    assert m[0]["durata_s"] is None and (m[0]["effetti"], m[0]["concede"]) == ([], [])
    # è anche fra gli status addosso; uno status fuori dal ramo non è una maledizione
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": "Veleno", "valore": 5, "durata_s": 600}, headers=master), 201)
    assert BRACCIO in [s["nome"] for s in scheda(client, p1)["status"]]
    assert maledizioni(client, p1) == [BRACCIO]
    # D53: una maledizione nascosta la vede solo il Master
    malocchio = nuova(client, master, "Malocchio")
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": malocchio, "perenne": True, "visibile": False},
                    headers=master), 201)
    assert maledizioni(client, p1) == [BRACCIO]
    assert maledizioni(client, master) == [BRACCIO, "Malocchio"]
    # una maledizione derivata da un'altra resta del ramo (il flag si eredita)
    nipote = _ok(client.post("/api/status", json={"nome": "Malocchio antico", "parent_id": malocchio},
                             headers=master), 201)["id"]
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": nipote, "perenne": True}, headers=master), 201)
    assert maledizioni(client, p1) == [BRACCIO, "Malocchio antico"]
    # `curses` non si scrive più sulla scheda: 422 che dice dove si cambia
    for h in (master, p1):
        d = _ok(client.patch(f"/api/characters/{KELVIN}", json={"curses": []}, headers=h), 422)["detail"]
        assert "«curses» non esiste più" in d and "Maledizione" in d


# ================================================================ D342

def test_d342_resta_alla_morte_al_riposo_e_al_dissolvi(client, master, p1):
    muori(client, master)
    assert maledizioni(client, master) == [BRACCIO]
    riposo(client, master, char_ids=[KELVIN], secondi=3600 * 24)
    assert maledizioni(client, master) == [BRACCIO]
    # la definizione dice «non dissolvibile», anche se il derivato ha la colonna sua accesa
    with SessionLocal() as db:
        defs = {d["nome"]: d for d in ST.definizioni(db)}
    assert defs[BRACCIO]["dispellabile"] is False and defs["Maledizione"]["dispellabile"] is False
    assert defs["Veleno"]["dispellabile"] is True
    # un «dissolvi» generico toglie il Veleno, non la maledizione
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": "Veleno", "valore": 5, "durata_s": 600}, headers=master), 201)
    give(client, master, KELVIN, "Dissolvi", M(EFF("dispel", lato="alleato", modo="cattivi", stack=5), mp=0,
                                                tiro_colpire=False))
    usa(client, p1, KELVIN, "Dissolvi", {"tipo": "pg", "id": KELVIN})
    nomi = [s["nome"] for s in scheda(client, master)["status"]]
    assert "Veleno" not in nomi and BRACCIO in nomi


def test_d342_la_toglie_chi_toglie_le_maledizioni(client, master, p1):
    # un'abilità che nomina il ramo (la Purificazione) toglie ogni maledizione, e non il resto
    give(client, master, KELVIN, "Purificazione", M(EFF("status_rimuovi", lato="alleato", status="Maledizione"),
                                                     mp=0, tiro_colpire=False))
    altra = nuova(client, master, "Iattura")
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": altra, "perenne": True}, headers=master), 201)
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": "Veleno", "valore": 5, "durata_s": 600}, headers=master), 201)
    assert maledizioni(client, master) == [BRACCIO, "Iattura"]
    usa(client, p1, KELVIN, "Purificazione", {"tipo": "pg", "id": KELVIN})
    assert maledizioni(client, master) == []
    assert "Veleno" in [s["nome"] for s in scheda(client, master)["status"]]
    # il Master a mano
    _ok(client.post(f"{PG}/{ERIC}", json={"status": altra, "perenne": True}, headers=master), 201)
    [m] = scheda(client, master, ERIC)["maledizioni"]
    _ok(client.delete(f"/api/status/istanze/{m['id']}", headers=master))
    assert maledizioni(client, master, ERIC) == []


def test_d342_una_missione_toglie_la_maledizione(client, master):
    braccio = sid(BRACCIO)
    voci = {v["id"]: v for v in _ok(client.get("/api/missioni/voci", headers=master))["voci"]}
    assert voci[braccio]["si_toglie"] is True
    assert not any(v["si_toglie"] for v in voci.values() if v["tipo"] != "status")
    m = crea(client, master, titolo="Lo spirito del braccio")
    # una ricompensa che toglie non ha durata né quantità, e toglie solo ciò che si toglie
    _ok(client.post("/api/missioni/finali", json={"missione_id": m["id"], "titolo": "X", "ricompense": [
        {"voce_id": braccio, "toglie": True, "durata_s": 60}]}, headers=master), 422)
    _ok(client.post("/api/missioni/finali", json={"missione_id": m["id"], "titolo": "X", "ricompense": [
        {"testo": "Gloria", "toglie": True}]}, headers=master), 422)
    finale(client, master, missione_id=m["id"], titolo="Esorcizzato",
           ricompense=[{"voce_id": sid("Maledizione"), "toglie": True}])
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    p = part(_ok(client.get(f"/api/missioni/{m['id']}", headers=master)), pid)
    fid = p["finali"][0]["id"]
    assert p["finali"][0]["ricompense"][0]["toglie"] is True  # copiata nella partecipazione
    r = chiudi(client, master, pid, fid, ricompense=[{"voce_id": sid("Maledizione"), "toglie": True}])
    [c] = r["consegne"]
    assert c["consegnata"] is True and c["toglie"] is True and f"«{BRACCIO}»" in " ".join(c["note"])
    assert maledizioni(client, master) == []


# ================================================================ la revisione 0073

@pytest.mark.revisione
def test_revisione_0073_converte_le_maledizioni_e_torna_indietro(client, master, caplog):
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0072")
    with engine.begin() as conn:
        t = set(inspect(conn).get_table_names())
        ch = Table("characters", MetaData(), autoload_with=conn)
        kelvin = conn.execute(select(ch.c.curses).where(ch.c.id == KELVIN)).scalar()
        assert [(x["name"], x["bonus"], x["malus"]) for x in kelvin] == [
            (BRACCIO, "+20% FOR nelle prove con il braccio posseduto",
             "−2 livelli di skill nei lavori di precisione")]
        assert "toglie" not in {c["name"] for c in inspect(conn).get_columns("missione_ricompensa")}
        assert "missione_ricompensa" in t
        # dati scritti a mano: lo stesso nome su due PG, uno doppio, uno senza nome, un nome già di uno status
        conn.execute(update(ch).where(ch.c.id == ERIC).values(curses=[
            {"name": BRACCIO, "desc": "", "bonus": "", "malus": "Trema"},
            {"name": "  Sete   di sangue ", "desc": "Ha sempre sete.", "bonus": "", "malus": ""},
            {"name": "Sete di sangue", "desc": "", "bonus": "", "malus": ""},
            {"name": "", "desc": "vuota"},
            {"name": "Veleno", "desc": "Il sangue avvelenato", "bonus": "", "malus": "PV −1"}]))
    with SessionLocal() as db:
        assert db.scalar(select(Voce.id).where(Voce.nome == "Maleficium")) is None
        # a 0072 il modello (con le colonne nuove, come `modificatore.fattore_intensita` della 0097) non si carica
        assert db.scalar(select(Voce.id).where(Voce.nome == "Maledizione")) is None
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0072"
    assert "4 maledizioni convertite (3 status nuovi nel ramo Maledizione)" in caplog.text
    assert "«Veleno» è già uno status fuori dal ramo Maledizione" in caplog.text
    assert f"«{BRACCIO}» di Eric ha una descrizione diversa" in caplog.text
    assert verifica(engine) == []
    with SessionLocal() as db:
        defs = {d["nome"]: d for d in ST.definizioni(db)}
        mal = db.scalar(select(Voce.id).where(Voce.nome == "Maleficium"))
        assert db.get(Dominio, mal).genitore_id is None
        for nome in (BRACCIO, "Sete di sangue", "Veleno (maledizione)"):
            assert defs[nome]["parent_id"] == defs["Maledizione"]["id"] and "maledizione" in defs[nome]["flags"]
            assert defs[nome]["dispellabile"] is False and "persiste_alla_morte" in defs[nome]["flags"]
        assert defs["Veleno (maledizione)"]["descrizione"] == "Il sangue avvelenato\nMalus: PV −1"
        assert "maledizione" not in defs["Veleno"]["flags"]
        addosso = {(r.pg_id, db.get(Voce, r.status_id).nome, r.durata_s, r.visibile_al_giocatore)
                   for r in db.scalars(select(StatusIstanza).where(StatusIstanza.status_id.in_(
                       [defs[n]["id"] for n in (BRACCIO, "Sete di sangue", "Veleno (maledizione)")])))}
        assert addosso == {(KELVIN, BRACCIO, None, True), (ERIC, BRACCIO, None, True),
                           (ERIC, "Sete di sangue", None, True), (ERIC, "Veleno (maledizione)", None, True)}
    with engine.connect() as conn:
        assert "curses" not in {c["name"] for c in inspect(conn).get_columns("characters")}
    assert maledizioni(client, master, ERIC) == [BRACCIO, "Sete di sangue", "Veleno (maledizione)"]
    # una seconda volta non cambia nulla
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == _testa()
    # indietro: le maledizioni tornano sulla scheda (la descrizione si riapre), una ricompensa che toglie è un testo
    m = crea(client, master, titolo="Esorcismo")
    finale(client, master, missione_id=m["id"], titolo="Fatto", ricompense=[{"voce_id": sid(BRACCIO), "toglie": True}])
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0072")
    with engine.connect() as conn:
        ch = Table("characters", MetaData(), autoload_with=conn)
        eric = conn.execute(select(ch.c.curses).where(ch.c.id == ERIC)).scalar()
        assert [(x["name"], x["desc"], x["malus"]) for x in eric] == [
            (BRACCIO, "Il braccio destro è posseduto da uno spirito antico.",
             "−2 livelli di skill nei lavori di precisione"),
            ("Sete di sangue", "Ha sempre sete.", ""), ("Veleno (maledizione)", "Il sangue avvelenato", "PV −1")]
        ric = Table("missione_ricompensa", MetaData(), autoload_with=conn)
        assert conn.execute(select(ric.c.testo, ric.c.voce_id).where(ric.c.testo.like("Toglie%"))).all() == [
            (f"Toglie: {BRACCIO}", None)]
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == []
