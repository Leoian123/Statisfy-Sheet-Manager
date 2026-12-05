"""Passo 6b della migrazione a entità: gli status salvati sul portatore, le durate in secondi e le creature come
esemplari (docs/migrazione/SCHEMA.md §4.6 e §4.6b; D4, D12, D15, D19; scelta tecnica 14).

La revisione 0009 su un DB di prima di Alembic e su uno alla 0008; le tre operazioni (applica, rimuovi, modifica) su
PG, PNG ed esemplari di creatura; il vincolo «un solo portatore»; il Master che dà uno status fuori da uno scontro con
le regole di uno scontro; gli status che restano addosso dopo la chiusura; le durate che scalano con `avanza_tempo`
dentro e fuori dal combattimento (6 secondi = 1 turno) e i perenni che non scadono; le creature di un incontro come
esemplari con PV e status; la richiesta di combinazione fuori da uno scontro."""
import pytest
from alembic import command
from sqlalchemy import MetaData, Table, func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import config, creature, engine as E, risorse, status, tempo
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, Creatura, CreaturaIstanza, Npc, PgRisorsa, Scontro, StatusIstanza, Ticket, User, Voce
from conftest import BESTIARIO_SEED, chiave, pre_alembic, senza_gilda_e_reputazione as SGR, senza_id_regni, senza_titoli_di_esempio
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from test_scontri import give, start
from test_status import applica, regola, sid

TABELLE = ("creatura", "creatura_istanza", "status_istanza")
T = "/api/tickets"
PG = "/api/status/portatori/pg"


# ---------------------------------------------------------------- aiuti

# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def scheda(client, master, i=1):
    r = client.get(f"/api/characters/{i}", headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def addosso(client, master, i=1):
    """Gli status sulla scheda del PG, senza ciò che cambia a ogni prova (id e orario)."""
    return [(x["nome"], x["stack"], x["durata_s"], x["turni"], x["valore"]) for x in scheda(client, master, i)["status"]]


def dai(client, master, nome, i=1, atteso=201, **kw):
    r = client.post(f"{PG}/{i}", json={"status": nome, **kw}, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def azione(client, master, sc, abilita, bersaglio="n1", attore="p1"):
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": attore, "abilita": chiave(client, attore, abilita), "bersagli": [bersaglio], "forza": True}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def fine_turno(client, master, sc):
    r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def chiudi(client, master, sc):
    r = client.post(f"/api/scontri/{sc['id']}/chiudi", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def nomi(cb):
    return [(x["nome"], x["turni"]) for x in cb["status"]]


def passa(client, master, secondi, ids=(1,), contesto="fuori"):
    with SessionLocal() as db:
        ctx = next(c["id"] for c in risorse.contesti(db) if (contesto == "turno") == c["turno_scontro"])
    r = client.post("/api/tempo/avanza", json={"char_ids": list(ids), "secondi": secondi, "contesto_id": ctx}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()["personaggi"]


def righe_risorsa(c):
    t = Table("pg_risorsa", MetaData(), autoload_with=c)
    return c.execute(select(t.c.id, t.c.pg_id, t.c.npc_id, t.c.risorsa_id, t.c.attuale).order_by(t.c.id)).all()


def sql_di(c, tabella: str) -> str:
    master = Table("sqlite_master", MetaData(), autoload_with=c)
    return c.scalar(select(master.c.sql).where(master.c.name == tabella))


# ---------------------------------------------------------------- revisione 0009

def test_revision_on_a_pre_alembic_db_adds_empty_tables(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = [scheda(client, master, i) for i in (1, 2)]
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    assert not set(TABELLE + ("pg_risorsa",)) & set(inspect(engine).get_table_names())
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and esito["a"] == ultima_revisione() and verifica(engine) == []
    with engine.connect() as c:
        for t in TABELLE:  # nessun dato da trasformare: nascono vuote
            assert c.scalar(select(func.count()).select_from(Table(t, MetaData(), autoload_with=c))) == 0
        assert len(righe_risorsa(c)) > 0
    dopo = [scheda(client, master, i) for i in (1, 2)]
    def senza_id(c: dict) -> dict:  # gli id del catalogo rinascono: anche quelli delle statistiche nei contributi (D113)
        c = SGR(senza_id_regni(c))  # D291, D298: i regni rinascono con id nuovi (0067); D330, D333: le gilde no (0071)
        return {**c, "risorse": None, "derived": [{**d, "contributi": [{k: v for k, v in t.items() if k != "statistica_id"}
                                                                       for t in d.get("contributi") or []]}
                                                  for d in c["derived"]]}
    assert [senza_id(d) for d in dopo] == [senza_id(p) for p in prima]
    assert all(d["status"] == [] for d in dopo)


def test_revision_on_a_0008_db_keeps_every_resource_row(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = [scheda(client, master, i) for i in (1, 2)]
    sc = start(client, master)  # un esemplare di creatura con i suoi PV: tornando indietro non ha più un posto
    chiudi(client, master, sc)
    engine.dispose()
    with engine.connect() as c:
        con_creature = righe_risorsa(c)
        t = Table("pg_risorsa", MetaData(), autoload_with=c)
        assert c.scalar(select(func.count()).select_from(t).where(t.c.creatura_id.is_not(None))) == 2
        command.downgrade(_config(c), "0008")
    engine.dispose()
    assert not set(TABELLE) & set(inspect(engine).get_table_names())
    with engine.connect() as c:
        alla_0008 = righe_risorsa(c)
        assert "creatura_id" not in sql_di(c, "pg_risorsa") and "(pg_id IS NULL) <> (npc_id IS NULL)" in sql_di(c, "pg_risorsa")
    assert alla_0008 == [r for r in con_creature if r.pg_id is not None or r.npc_id is not None] and len(alla_0008) > 0
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0008" and verifica(engine) == []
    with engine.connect() as c:
        assert righe_risorsa(c) == alla_0008  # la tabella è stata ricostruita: le righe sono le stesse
        assert "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1" in sql_di(c, "pg_risorsa")
        assert "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1" in sql_di(c, "status_istanza")
    engine.dispose()
    assert [SGR(senza_id_regni(scheda(client, master, i))) for i in (1, 2)] == [SGR(senza_id_regni(p)) for p in prima]


@pytest.mark.storico  # scende fino alla 0008 e risale: una prova delle revisioni congelate (tests/conftest.py)
def test_closed_fights_are_frozen_snapshots(client, master):
    """Uno scontro chiuso è un'istantanea (D4): riaprire il programma o farlo ripartire non lo tocca."""
    give(client, master, 1, "Tossina", applica("Veleno", valore=5, turni=3))
    sc = chiudi(client, master, azione(client, master, start(client, master), "Tossina"))
    with SessionLocal() as db:
        prima = db.get(Scontro, sc["id"]).state
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0008")
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    with SessionLocal() as db:
        assert db.get(Scontro, sc["id"]).state == prima
        assert [x["nome"] for x in prima["combattenti"]["n1"]["status"]] == ["Veleno"]


# ---------------------------------------------------------------- portatori e vincoli

def test_exactly_one_bearer_is_enforced_by_the_database(client):
    veleno = sid("Veleno")
    with SessionLocal() as db:
        npc = Npc(name="Oste", level=3)
        db.add(npc)
        specie = creature.trova_o_crea(db, "Lupo")
        lupo = creature.nuovo_esemplare(db, specie, nome="Lupo A", livello=4)
        db.commit()
        npc_id, lupo_id, hp = npc.id, lupo.id, risorse.codici(db)["HP"]
    for portatori in ({}, {"pg_id": 1, "npc_id": npc_id}, {"pg_id": 1, "creatura_id": lupo_id},
                      {"pg_id": 1, "npc_id": npc_id, "creatura_id": lupo_id}):
        with SessionLocal() as db, pytest.raises(IntegrityError):
            db.add(StatusIstanza(status_id=veleno, **portatori))
            db.commit()
        with SessionLocal() as db, pytest.raises(IntegrityError):
            db.add(PgRisorsa(risorsa_id=hp, attuale=1, **{"pg_id": None, **portatori}))
            db.commit()
    for portatori in ({"pg_id": 1}, {"npc_id": npc_id}, {"creatura_id": lupo_id}):
        with SessionLocal() as db:
            db.add(StatusIstanza(status_id=veleno, **portatori))
            db.commit()
    with SessionLocal() as db:  # durata, stack e polarità hanno i loro vincoli
        for campi in ({"durata_s": 0}, {"stack": 0}, {"polarita": "strano"}):
            db.add(StatusIstanza(status_id=veleno, pg_id=1, **campi))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
        with pytest.raises(IntegrityError):  # lo status è una FK vera: niente status liberi
            db.add(StatusIstanza(status_id=999999, pg_id=1))
            db.commit()


def test_three_operations_on_every_kind_of_bearer(client):
    veleno, scudo = sid("Veleno"), sid("Scudo")
    with SessionLocal() as db:
        npc = Npc(name="Oste", level=3)
        db.add(npc)
        lupo = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), livello=4)
        db.commit()
        for p in (db.get(Character, 1), npc, lupo):
            assert SI.di(db, p) == []
            a = SI.applica(db, p, veleno, durata_s=18, stack=2, valore=5, applicata_da=1)
            b = SI.applica(db, p, scudo, valore=100)  # senza durata: perenne; senza origine: l'ha applicato il Master
            assert (a.origine_voce_id, b.durata_s, a.applicata_at != "") == (None, None, True)
            assert [(x["nome"], x["durata_s"], x["turni"], x["stack"], x["valore"], x["polarita"]) for x in SI.di(db, p)] \
                == [("Veleno", 18, 3, 2, 5, "cattivo"), ("Scudo", None, 0, 1, 100, "buono")]
            SI.modifica(db, a, durata_s=60)            # allunga
            SI.modifica(db, a, durata_s=7, stack=4)    # accorcia e cambia gli stack: 7 secondi sono ancora due turni
            SI.modifica(db, b, durata_s=600)           # un perenne riceve una scadenza
            assert [(x["durata_s"], x["turni"], x["stack"]) for x in SI.di(db, p)] == [(7, 2, 4), (600, 100, 1)]
            SI.modifica(db, a, durata_s=None)          # rendi perenne
            SI.rimuovi(db, b)
            assert [(x["nome"], x["durata_s"]) for x in SI.di(db, p)] == [("Veleno", None)]
            assert SI.portatore_di(db, a) is p and SI.chiave_di(p) in ({"pg_id": 1}, {"npc_id": npc.id}, {"creatura_id": lupo.id})
            for sbagliato in (dict(durata_s=0), dict(durata_s=-6), dict(durata_s=1.5), dict(stack=0), dict(stack=100)):
                with pytest.raises(SI.IstanzaNonValida):
                    SI.modifica(db, a, **sbagliato)
            with pytest.raises(SI.IstanzaNonValida, match="catalogo"):
                SI.applica(db, p, 999999)
        db.commit()
        # modificare un'istanza non tocca la definizione né le altre istanze (D4)
        assert db.scalar(select(func.count()).select_from(StatusIstanza)) == 3
        assert next(d for d in status.definizioni(db) if d["id"] == veleno)["durata_suggerita_s"] == 18  # D47


def test_deleting_the_bearer_removes_its_instances_and_users_are_forgotten(client, master):
    dai(client, master, "Veleno", durata_s=60)
    with SessionLocal() as db:
        u = User(username="passante", password_hash="x", display_name="Passante", role="player")
        db.add(u)
        db.flush()
        SI.applica(db, db.get(Character, 2), sid("Scudo"), applicata_da=u.id)
        db.commit()
        db.delete(u)
        db.commit()
        assert [r.applicata_da for r in db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 2))] == [None]
    assert client.delete("/api/characters/1", headers=master).status_code in (200, 204)
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(StatusIstanza).where(StatusIstanza.pg_id == 1)) == 0


# ---------------------------------------------------------------- il Master, in qualunque momento (D4)

def test_master_applies_from_the_catalog_outside_a_fight(client, master, p1):
    assert scheda(client, master)["status"] == []
    out = dai(client, master, "Veleno", durata_s=18, valore=5)
    assert out["portatore"] == {"pg_id": 1, "nome": "Kelvin"} and out["turno_secondi"] == 6 and out["richieste"] == []
    assert out["registro"] == ["Kelvin: Veleno (3 turni)."]
    assert addosso(client, master) == [("Veleno", 1, 18, 3, 5)]
    s = scheda(client, p1)["status"][0]  # il giocatore lo vede sulla scheda, con il testo del catalogo
    assert (s["status_id"], s["descrizione"], s["polarita"], s["origine_voce_id"]) \
        == (sid("Veleno"), "Danno a inizio turno per ogni stack.", "cattivo", None)
    assert scheda(client, master)["combat"]["log"][-1].endswith("Master: Kelvin: Veleno (3 turni).")
    # con l'id dello status, perenne: resta finché non si toglie (senza indicare nulla varrebbe la durata suggerita)
    dai(client, master, sid("Scudo"), valore=100, perenne=True)
    assert addosso(client, master) == [("Veleno", 1, 18, 3, 5), ("Scudo", 1, None, 0, 100)]
    # solo dal catalogo (D4): un nome libero viene rifiutato e non nasce nessuna voce
    assert "non è uno status del catalogo" in dai(client, master, "Fradicio", atteso=422)["detail"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Voce).where(Voce.nome == "Fradicio")) == 0
    assert dai(client, master, "Veleno", atteso=422, durata_s=6, perenne=True)["detail"].startswith("Indica la durata")
    assert client.post(f"{PG}/99999", json={"status": "Veleno"}, headers=master).status_code == 404
    # solo il Master
    for chiamata in (lambda h: client.get(f"{PG}/1", headers=h), lambda h: client.post(f"{PG}/1", json={"status": "Veleno"}, headers=h),
                     lambda h: client.patch(f"/api/status/istanze/{s['id']}", json={"perenne": True}, headers=h),
                     lambda h: client.delete(f"/api/status/istanze/{s['id']}", headers=h)):
        assert chiamata(p1).status_code == 403 and chiamata({}).status_code == 401
    assert client.get(f"{PG}/1", headers=master).json()["status"] == scheda(client, master)["status"]


def test_same_rules_as_in_a_fight_when_the_master_applies(client, master):
    dai(client, master, "Veleno", durata_s=18, valore=5)
    dai(client, master, "Veleno", durata_s=12, valore=3, stack=2)  # gli stack si sommano, restano durata e intensità maggiori
    assert addosso(client, master) == [("Veleno", 3, 18, 3, 5)]
    dai(client, master, "Veleno", durata_s=600, stack=20)  # mai oltre gli stack massimi dello status
    assert addosso(client, master) == [("Veleno", 10, 600, 100, 5)]
    dai(client, master, "Scudo", valore=100, perenne=True)
    dai(client, master, "Scudo", valore=50, perenne=True)  # gli scudi si sommano
    assert addosso(client, master)[1] == ("Scudo", 2, None, 0, 150)
    # la soglia resta automatica (D12): al terzo Gelo diventa Congelato per un turno, che nasce dal Gelo
    for _ in range(2):
        dai(client, master, "Gelo", i=2, durata_s=60)
    assert addosso(client, master, 2) == [("Gelo", 2, 60, 10, 0)]
    out = dai(client, master, "Gelo", i=2, durata_s=60)
    assert addosso(client, master, 2) == [("Congelato", 1, 6, 1, 0)]
    assert out["registro"][1:] == ["Eric: 3 stack di Gelo → Congelato.", "Eric: Congelato (1 turni)."]
    assert scheda(client, master, 2)["status"][0]["origine_voce_id"] == sid("Gelo")
    # chi è rivelato non diventa invisibile: lo dice il registro e non si applica nulla
    dai(client, master, "Rivelato", i=2, perenne=True)
    out = dai(client, master, "Invisibile", i=2, durata_s=18)
    assert out["registro"] == ["Eric è rivelato: niente invisibilità."]
    assert [x[0] for x in addosso(client, master, 2)] == ["Congelato", "Rivelato"]


def test_master_modifies_and_removes(client, master):
    dai(client, master, "Veleno", durata_s=18, valore=5)
    i = scheda(client, master)["status"][0]["id"]
    cambia = lambda corpo, atteso=200: client.patch(f"/api/status/istanze/{i}", json=corpo, headers=master)  # noqa: E731
    assert [(x["durata_s"], x["stack"]) for x in cambia({"durata_s": 3600, "stack": 4}).json()["status"]] == [(3600, 4)]
    assert cambia({"durata_s": 6}).json()["status"][0]["turni"] == 1              # accorcia
    assert cambia({"perenne": True}).json()["status"][0]["durata_s"] is None      # rendi perenne
    assert cambia({"valore": 9}).json()["status"][0]["valore"] == 9
    assert addosso(client, master) == [("Veleno", 4, None, 0, 9)]
    assert cambia({}).status_code == 422 and cambia({"durata_s": 0}).status_code == 422
    assert cambia({"durata_s": 6, "perenne": True}).status_code == 422 and cambia({"stack": 0}).status_code == 422
    assert client.patch("/api/status/istanze/999999", json={"perenne": True}, headers=master).status_code == 404
    r = client.delete(f"/api/status/istanze/{i}", headers=master)
    assert r.status_code == 200 and r.json()["status"] == [] and addosso(client, master) == []
    assert client.delete(f"/api/status/istanze/{i}", headers=master).status_code == 404
    assert [x[-18:] for x in scheda(client, master)["combat"]["log"][-2:]] == ["Veleno modificato.", "r: Veleno rimosso."]


# ---------------------------------------------------------------- dentro e fuori dallo scontro

def test_statuses_stay_on_the_bearer_after_the_fight_closes(client, master):
    give(client, master, 1, "Autoveleno", M(EFF("status_applica", F("fissa", min=5), lato="se", status="Veleno", turni=5), mp=0))
    with SessionLocal() as db:  # D122: una forma è uno status derivato da «Forma»
        status.crea(db, "Lupo", parent_id=status.id_di(db, "Forma"))
        db.commit()
    give(client, master, 1, "Lupo", M(EFF("status_applica", lato="se", status="Lupo", turni=0), mp=0))
    give(client, master, 1, "Fiacca", M(EFF("stat_mod", lato="se", stat="precisione", valore=-20, turni=4), mp=0))
    sc = start(client, master)
    for ab in ("Autoveleno", "Lupo", "Fiacca"):
        sc = azione(client, master, sc, ab, "p1")
    kelvin = sc["state"]["combattenti"]["p1"]
    assert nomi(kelvin) == [("Veleno", 5), ("Lupo", 0), ("Modifica: precisione", 4)]
    assert [(x["durata_s"], "istanza" in x) for x in kelvin["status"]] == [(30, True), (None, True), (24, True)]
    # durante lo scontro sono già sulla scheda (un'abilità del catalogo non può più applicare un'etichetta libera:
    # uno status si sceglie dal catalogo, D4)
    assert addosso(client, master) == [("Veleno", 1, 30, 5, 5), ("Lupo", 1, None, 0, 0), ("Modifica: precisione", 1, 24, 4, -20)]
    assert [x["polarita"] for x in scheda(client, master)["status"]] == ["cattivo", "buono", "cattivo"]
    chiuso = chiudi(client, master, sc)
    assert nomi(chiuso["state"]["combattenti"]["p1"]) == nomi(kelvin)  # lo scontro chiuso resta un'istantanea
    assert addosso(client, master) == [("Veleno", 1, 30, 5, 5), ("Lupo", 1, None, 0, 0), ("Modifica: precisione", 1, 24, 4, -20)]
    # nello scontro successivo Kelvin entra con gli status che ha addosso, e funzionano (precisione −20%)
    sc2 = start(client, master)
    k2 = sc2["state"]["combattenti"]["p1"]
    assert nomi(k2) == [("Veleno", 5), ("Lupo", 0), ("Modifica: precisione", 4)]
    assert [(x["stat"], x["valore"], x["mod"], x["fonte"]) for x in k2["status"]] == [
        ("Veleno", 5, {"tick_danno": True}, ""), ("", 0, {}, ""), ("precisione", -20, {"stat_mod": True}, "")]
    with SessionLocal() as db:
        assert E.stat(db.get(Scontro, sc2["id"]).state["combattenti"]["p1"], "precisione") \
            == pytest.approx(E.num(k2["stat"]["precisione"]) * 0.8)
        assert db.scalar(select(func.count()).select_from(StatusIstanza).where(StatusIstanza.pg_id == 1)) == 3


def test_duration_drops_six_seconds_at_each_turn_end_in_a_fight(client, master):
    give(client, master, 1, "Autoveleno", M(EFF("status_applica", lato="se", status="Veleno", turni=3), mp=0))
    give(client, master, 1, "Tossina", applica("Veleno", turni=2))
    sc = azione(client, master, azione(client, master, start(client, master), "Autoveleno", "p1"), "Tossina", "n1")
    assert addosso(client, master) == [("Veleno", 1, 18, 3, 0)]
    viste = []
    for _ in range(4):  # un giro intero: ogni combattente chiude il suo turno una volta
        sc = fine_turno(client, master, sc)
        viste.append((nomi(sc["state"]["combattenti"]["p1"]), nomi(sc["state"]["combattenti"]["n1"])))
    # lo status perde un turno (6 secondi) alla fine del turno di chi lo porta, non degli altri: come prima
    assert viste[0] == ([("Veleno", 2)], [("Veleno", 2)]) and viste[-1] == ([("Veleno", 2)], [("Veleno", 1)])
    assert addosso(client, master) == [("Veleno", 1, 12, 2, 0)]
    with SessionLocal() as db:  # sulla creatura la stessa cosa, sul suo esemplare
        lupo = db.get(CreaturaIstanza, sc["state"]["combattenti"]["n1"]["creatura_id"])
        assert [(x["nome"], x["durata_s"]) for x in SI.di(db, lupo)] == [("Veleno", 6)]
    for _ in range(8):
        sc = fine_turno(client, master, sc)
    assert sc["state"]["combattenti"]["p1"]["status"] == [] and addosso(client, master) == []
    assert any(r["t"] == "Terminati su Kelvin: Veleno." for r in sc["state"]["registro"])
    # stessa strada dentro e fuori: le due reazioni al tempo, nello stesso ordine
    assert [r.__name__ for r in E.REAZIONI_TURNO] == ["rigenera", "scadenze"]
    assert [n for n, _ in tempo.REAZIONI] == ["rigenerazione", "durata_status", "ricariche"]  # la terza è di D39


def test_time_out_of_combat_wears_statuses_and_never_the_perennial_ones(client, master):
    dai(client, master, "Veleno", durata_s=18)
    dai(client, master, "Scudo", valore=100, perenne=True)
    dai(client, master, "Potenziato", durata_s=3600, valore=10)
    dai(client, master, "Veleno", i=2, durata_s=6)
    out = passa(client, master, 6, ids=(1, 2))                # sei secondi sono un turno, in qualsiasi contesto
    assert [p["scaduti"] for p in out] == [[], ["Veleno"]]
    assert addosso(client, master) == [("Veleno", 1, 12, 2, 0), ("Scudo", 1, None, 0, 100), ("Potenziato", 1, 3594, 599, 10)]
    assert addosso(client, master, 2) == []
    assert scheda(client, master, 2)["combat"]["log"][-1].endswith("status terminati: Veleno.")
    passa(client, master, 8)                                  # 4 secondi rimasti: è ancora un turno
    assert addosso(client, master)[0] == ("Veleno", 1, 4, 1, 0)
    assert passa(client, master, 6, contesto="turno")[0]["scaduti"] == ["Veleno"]  # anche nel contesto del turno
    out = passa(client, master, 366 * 24 * 3600)[0]           # un anno: il perenne resta
    assert out["scaduti"] == ["Potenziato"] and addosso(client, master) == [("Scudo", 1, None, 0, 100)]
    # anche la «Fine turno» della plancia è tempo che passa (D15); la plancia non ha più «effetti» suoi (D52)
    dai(client, master, "Sonno", durata_s=6)
    r = client.post("/api/characters/1/combat/end-turn", headers=master)
    assert r.status_code == 200, r.text
    assert [x["nome"] for x in r.json()["status"]] == ["Scudo"] and "effects" not in r.json()["combat"]
    assert r.json()["combat"]["log"][-1].endswith("Status terminati: Sonno.")
    with SessionLocal() as db:  # la funzione è una sola, per il motore e per `avanza_tempo`
        veleno = [{"nome": "Veleno", "turni": 3, "durata_s": 18}, {"nome": "Scudo", "turni": 0, "durata_s": None}]
        rimaste, scadute = status.passa(veleno, 10)
        assert [(x["durata_s"], x["turni"]) for x in rimaste] == [(8, 2), (None, 0)] and scadute == []
        assert [x["nome"] for x in status.passa(rimaste, 8)[1]] == ["Veleno"]
        assert SI.passa_tempo(db, db.get(Character, 1), 10 ** 9) == {"scaduti": [], "rimasti": 1, "scatti": [], "a_terra": False}


def test_fight_sees_what_the_master_does_outside_and_removes_by_instance(client, master):
    give(client, master, 1, "Tossina", applica("Veleno", valore=5, turni=3))
    sc = azione(client, master, start(client, master), "Tossina")
    dai(client, master, "Potenziato", durata_s=600, valore=10)       # fuori dallo scontro, a scontro aperto
    passa(client, master, 60, ids=(2,))                              # e il tempo passa per un altro PG: nulla cambia
    sc = azione(client, master, sc, "Tossina", "n2")                 # alla prossima azione lo scontro lo vede
    kelvin = sc["state"]["combattenti"]["p1"]
    assert nomi(kelvin) == [("Potenziato", 100)] and kelvin["status"][0]["mod"] == {"danno_bonus": True}
    # il Master toglie uno status con l'id dell'istanza; il testo mostrato resta per etichette ed evocazioni
    veleno = sc["state"]["combattenti"]["n1"]["status"][0]
    adj = lambda cid, corpo: client.post(f"/api/scontri/{sc['id']}/combattenti/{cid}", json={"version": sc["version"], **corpo}, headers=master)  # noqa: E731
    assert adj("n2", {"rimuovi_istanza": veleno["istanza"]}).status_code == 404  # non è di questo combattente
    r = adj("n1", {"rimuovi_istanza": veleno["istanza"]})
    assert r.status_code == 200 and r.json()["state"]["combattenti"]["n1"]["status"] == []
    assert r.json()["state"]["registro"][-1]["t"] == "Master: Lupo A — rimosso Veleno."
    with SessionLocal() as db:
        assert db.get(StatusIstanza, veleno["istanza"]) is None
    # «Annulla» riporta anche le tabelle a com'erano: il Veleno torna sul lupo
    sc = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": r.json()["version"]}, headers=master).json()
    assert nomi(sc["state"]["combattenti"]["n1"]) == [("Veleno", 3)]
    with SessionLocal() as db:
        lupo = db.get(CreaturaIstanza, sc["state"]["combattenti"]["n1"]["creatura_id"])
        assert [(x["id"], x["nome"], x["valore"]) for x in SI.di(db, lupo)] \
            == [(sc["state"]["combattenti"]["n1"]["status"][0]["istanza"], "Veleno", 5)]
    # togliere dalla scheda uno status di chi è in uno scontro: lo scontro lo perde alla prossima azione
    client.delete(f"/api/status/istanze/{scheda(client, master)['status'][0]['id']}", headers=master)
    assert fine_turno(client, master, sc)["state"]["combattenti"]["p1"]["status"] == []


def test_a_stale_fight_version_writes_nothing_on_the_bearers(client, master):
    give(client, master, 1, "Tossina", applica("Veleno", valore=5, turni=3))
    sc = start(client, master)
    azione(client, master, sc, "Tossina")
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p1", "abilita": "Tossina", "bersagli": ["n2"], "forza": True}, headers=master)
    assert r.status_code == 409
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(StatusIstanza)) == 1


def test_a_fight_left_open_before_the_revision_still_works(client, master):
    """D4 chiede di chiudere gli scontri prima della revisione. Se uno resta aperto, il suo stato è quello di prima:
    status in turni e senza riga salvata, creature senza esemplare. Deve continuare a funzionare."""
    from sqlalchemy import delete
    from sqlalchemy.orm.attributes import flag_modified
    give(client, master, 1, "Autoveleno", M(EFF("status_applica", lato="se", status="Veleno", turni=2), mp=0))
    give(client, master, 1, "Tossina", applica("Veleno", valore=5, turni=2))
    sc = azione(client, master, azione(client, master, start(client, master), "Autoveleno", "p1"), "Tossina", "n1")
    with SessionLocal() as db:  # riporta lo stato e le tabelle a com'erano con il programma di prima
        s = db.get(Scontro, sc["id"])
        stato = s.state
        for cb in stato["combattenti"].values():
            cb.pop("creatura_id", None)
            for st in cb["status"]:
                st.pop("durata_s"), st.pop("istanza")
        flag_modified(s, "state")
        s.history = []
        db.execute(delete(StatusIstanza))
        db.execute(delete(PgRisorsa).where(PgRisorsa.creatura_id.is_not(None)))
        db.execute(delete(CreaturaIstanza))
        db.commit()
        versione = s.version
    sc = {**sc, "version": versione}
    for _ in range(4):  # un giro: ognuno chiude il suo turno una volta
        sc = fine_turno(client, master, sc)
    assert addosso(client, master) == [("Veleno", 1, 6, 1, 0)]  # il PG ha una scheda: lo status diventa una riga salvata
    lupo = sc["state"]["combattenti"]["n1"]
    assert nomi(lupo) == [("Veleno", 1)] and "istanza" not in lupo["status"][0] and "creatura_id" not in lupo
    for _ in range(4):
        sc = fine_turno(client, master, sc)
    assert sc["state"]["combattenti"]["n1"]["status"] == [] and addosso(client, master) == []
    chiudi(client, master, sc)


# ---------------------------------------------------------------- creature come esemplari (D19, scelta tecnica 14)

def incontro(client, master, creature_, party=(1,)):
    draft = {"name": "Imboscata", "place": "Bosco", "party": list(party), "level": 50, "creatures": creature_}
    r = client.post("/api/forge/entries", json={"kind": "encounters", "draft": draft}, headers=master)
    assert r.status_code in (200, 201), r.text
    return r.json()["entry"]["id"]


def test_encounter_creatures_become_saved_exemplars_with_hp_and_statuses(client, master):
    give(client, master, 1, "Tossina", applica("Veleno", valore=5, turni=3))
    give(client, master, 1, "Botta", M(EFF("danno", F("fissa", min=40, tipo="puro")), mp=0, tiro_colpire=False))
    eid = incontro(client, master, [{"name": "Bandito", "count": 2, "rarity": "Comune", "level": 5, "size": "Normale"},
                                    {"name": "  capo   BANDITO ", "count": 1, "rarity": "Raro", "level": 9, "size": "Normale"}])
    r = client.post("/api/scontri", json={"encounter_id": eid, "tiri": {"ini:p1": 20}}, headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    cs = sc["state"]["combattenti"]
    assert [(k, cs[k]["nome"], cs[k]["rif"]) for k in ("n1", "n2", "n3")] == [
        ("n1", "Bandito A", f"creatura:{eid}:1"), ("n2", "Bandito B", f"creatura:{eid}:2"), ("n3", "capo   BANDITO", f"creatura:{eid}:3")]
    with SessionLocal() as db:
        specie = {c.voce.nome: c for c in db.scalars(select(Creatura)) if c.voce.nome not in BESTIARIO_SEED}  # D407
        # il nome libero della riga è diventato una voce del bestiario: un abbozzo, una per specie (D6)
        assert sorted(specie) == ["Bandito", "capo BANDITO"]
        assert all(c.voce.tipo == "creatura" and c.voce.stato == "abbozzo" and c.livello_base is None and c.rarita is None
                   and c.voce.creata_da == 1 for c in specie.values())
        es = {k: db.get(CreaturaIstanza, cs[k]["creatura_id"]) for k in ("n1", "n2", "n3")}
        assert [(e.creatura.voce.nome, e.nome, e.livello, e.scontro_id, e.viva) for e in es.values()] == [
            ("Bandito", "Bandito A", 5, sc["id"], True), ("Bandito", "Bandito B", 5, sc["id"], True),
            ("capo BANDITO", None, 9, sc["id"], True)]  # il nome dell'esemplare si salva solo se non è quello della specie
        hp = risorse.codici(db)["HP"]
        for k, e in es.items():  # i PV dell'esemplare stanno fra le risorse, come quelli di un PG
            assert risorse.leggi_esemplare(db, e) == {hp: cs[k]["hp"]} and cs[k]["hp"] == cs[k]["hp_max"] > 0
    sc = azione(client, master, azione(client, master, sc, "Tossina", "n1"), "Botta", "n1")
    lupo = sc["state"]["combattenti"]["n1"]
    assert lupo["hp"] in (lupo["hp_max"] - 40, lupo["hp_max"] - 80)  # 40 danni, 80 con un critico
    with SessionLocal() as db:
        e = db.get(CreaturaIstanza, lupo["creatura_id"])
        assert risorse.leggi_esemplare(db, e) == {hp: lupo["hp"]}
        assert [(x["nome"], x["durata_s"], x["valore"]) for x in SI.di(db, e)] == [("Veleno", 18, 5)]
        assert db.scalar(select(StatusIstanza.applicata_da).where(StatusIstanza.creatura_id == e.id)) == 1
    # il Master agisce su un esemplare come su un PG, con le stesse rotte
    r = client.post(f"/api/status/portatori/creatura/{lupo['creatura_id']}", json={"status": "Stordito", "durata_s": 6}, headers=master)
    assert r.status_code == 201 and r.json()["portatore"] == {"creatura_id": lupo["creatura_id"], "nome": "Bandito A"}
    sc = azione(client, master, sc, "Botta", "n2")
    assert nomi(sc["state"]["combattenti"]["n1"]) == [("Veleno", 3), ("Stordito", 1)]
    # a terra: l'esemplare lo sa
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/n2", json={"version": sc["version"], "hp": 0, "vivo": False}, headers=master)
    sc = chiudi(client, master, r.json())
    with SessionLocal() as db:
        assert [e.viva for e in creature.dello_scontro(db, sc["id"])] == [True, False, True]
        assert db.scalar(select(func.count()).select_from(Creatura)) == 2 + len(BESTIARIO_SEED)
    # un secondo scontro con lo stesso nome riusa la voce del bestiario (anche scritto in un altro modo)
    sc2 = start(client, master, creature=[{"name": "bandito", "count": 1, "level": 2}])
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Creatura)) == 2 + len(BESTIARIO_SEED)
        nuovo = db.get(CreaturaIstanza, sc2["state"]["combattenti"]["n1"]["creatura_id"])
        assert (nuovo.creatura.voce.nome, nuovo.nome, nuovo.scontro_id) == ("Bandito", None, sc2["id"])
        assert SI.di(db, nuovo) == []  # un esemplare nuovo: gli status dell'altro scontro non lo riguardano


def test_adding_creatures_and_undo_keep_exemplars_in_step(client, master):
    sc = start(client, master, creature=[{"name": "Lupo", "count": 1, "level": 1}])
    r = client.post(f"/api/scontri/{sc['id']}/aggiungi", json={
        "version": sc["version"], "creature": [{"name": "Orso", "count": 2, "level": 3}]}, headers=master)
    assert r.status_code == 200, r.text
    sc2 = r.json()
    with SessionLocal() as db:
        assert [creature.nome_di(e) for e in creature.dello_scontro(db, sc["id"])] == ["Lupo", "Orso A", "Orso B"]
        assert all("creatura_id" in c for k, c in sc2["state"]["combattenti"].items() if k.startswith("n"))
    r = client.post(f"/api/scontri/{sc['id']}/annulla", json={"version": sc2["version"]}, headers=master)
    assert r.status_code == 200 and set(r.json()["state"]["combattenti"]) == {"p1", "p2", "n1"}
    with SessionLocal() as db:
        assert [creature.nome_di(e) for e in creature.dello_scontro(db, sc["id"])] == ["Lupo"]
        assert db.scalar(select(func.count()).select_from(PgRisorsa).where(PgRisorsa.creatura_id.is_not(None))) == 1
        assert sorted(c.voce.nome for c in db.scalars(select(Creatura)) if c.voce.nome not in BESTIARIO_SEED) == ["Lupo", "Orso"]  # la voce resta: non si cancella


def test_the_estimate_on_a_spoken_creature_saves_no_creature(client, master):
    """Una creatura «a voce» (inventata sul momento, D224) è solo numeri: la stima non salva esemplari né specie."""
    r = client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1},
                                        "bersagli": [{"tipo": "voce", "nome": "Lupo", "livello": 20, "rarita": "Raro"}]},
                    headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(CreaturaIstanza)) == 0
        assert db.scalar(select(func.count()).select_from(Creatura)) == len(BESTIARIO_SEED)  # D407: solo quelle di partenza


def test_summons_keep_their_statuses_in_the_fight_state(client, master):
    give(client, master, 1, "Evoca", M(EFF("evoca", F("intervallo", min=5, max=9), lato="se", nome="Spirito", hp=200, turni=5), mp=0))
    give(client, master, 1, "Tossina", M(EFF("status_applica", lato="alleato", status="Veleno", turni=3), mp=0))
    sc = azione(client, master, start(client, master), "Evoca", "p1")
    spirito = next(k for k, c in sc["state"]["combattenti"].items() if c.get("evocazione"))
    sc = azione(client, master, sc, "Tossina", spirito)
    st = sc["state"]["combattenti"][spirito]["status"]
    assert [(x["nome"], x["turni"], x["durata_s"], "istanza" in x) for x in st] == [("Veleno", 3, 18, False)]
    with SessionLocal() as db:  # nessun esemplare e nessuna istanza salvata: le evocazioni arrivano al passo 7
        assert db.scalar(select(func.count()).select_from(StatusIstanza)) == 0
        assert db.scalar(select(func.count()).select_from(CreaturaIstanza)) == 2
    r = client.post(f"/api/scontri/{sc['id']}/combattenti/{spirito}", json={"version": sc["version"], "remove_status": "Veleno"}, headers=master)
    assert r.status_code == 200 and r.json()["state"]["combattenti"][spirito]["status"] == []


# ---------------------------------------------------------------- combinazioni (D12) fuori dagli scontri

def decisioni_aperte(client, master):
    r = client.get(f"{T}?kind=decisione&status=aperta", headers=master)
    assert r.status_code == 200, r.text
    return r.json()["items"]


def test_combination_request_when_the_master_applies_outside_a_fight(client, master):
    regola(client, master, "Bruciatura", "Gelo", "Stordito")
    bruciatura, gelo, stordito = sid("Bruciatura"), sid("Gelo"), sid("Stordito")
    assert dai(client, master, "Bruciatura", durata_s=600, valore=5)["richieste"] == []
    out = dai(client, master, "Gelo", durata_s=600)
    assert len(out["richieste"]) == 1 and "combinazione possibile" in out["registro"][-1]
    assert [x[0] for x in addosso(client, master)] == ["Bruciatura", "Gelo"]  # lo status si applica comunque
    t = decisioni_aperte(client, master)[0]
    assert t["id"] == out["richieste"][0] and t["autore_tipo"] == "sistema" and "Kelvin" in t["title"]
    regola_id = t["contenuto"]["alternative"][0]["regola_id"]
    assert t["contenuto"] == {
        "pg_id": 1, "npc_id": None, "creatura_id": None, "scontro_id": None, "combattente_id": None, "in_arrivo_id": gelo,
        "alternative": [{"regola_id": regola_id, "presente_id": bruciatura, "risultato_id": stordito}],
        "presente_id": bruciatura, "risultato_id": stordito, "regola_id": None, "durata_s": None, "valore": 0.0}
    assert dai(client, master, "Gelo", durata_s=6)["richieste"] == []  # la stessa richiesta, ancora aperta, non si ripete
    r = client.post(f"{T}/{t['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["esito"]["risultato"] == {"pg_id": 1, "applicato_id": stordito, "durata_s": 6}
    assert addosso(client, master) == [("Stordito", 1, 6, 1, 0)]  # tolti i due, applicato il risultato per un turno
    # con modifiche: il Master sceglie durata e risultato; se i due status non ci sono più non cambia nulla
    dai(client, master, "Bruciatura", i=2, durata_s=600)
    dai(client, master, "Gelo", i=2, durata_s=600)
    t2 = decisioni_aperte(client, master)[0]
    finale = {**t2["contenuto"], "risultato_id": sid("Sonno"), "durata_s": 0}
    client.delete(f"/api/status/istanze/{scheda(client, master, 2)['status'][0]['id']}", headers=master)
    r = client.post(f"{T}/{t2['id']}/decisione", json={"esito": "accettata_modificata", "contenuto": finale}, headers=master)
    assert r.status_code == 422 and "non ha più addosso" in r.json()["detail"] and len(decisioni_aperte(client, master)) == 1
    dai(client, master, "Bruciatura", i=2, durata_s=600)
    r = client.post(f"{T}/{t2['id']}/decisione", json={"esito": "accettata_modificata", "contenuto": finale}, headers=master)
    assert r.status_code == 200, r.text
    assert addosso(client, master, 2) == [("Sonno", 1, None, 0, 0)]  # durata 0: finché non viene rimosso


def test_fight_request_names_the_bearer_and_survives_the_fight(client, master):
    regola(client, master, "Bruciatura", "Gelo", "Stordito")
    give(client, master, 1, "Scottati", M(EFF("status_applica", lato="se", status="Bruciatura", turni=9), mp=0))
    give(client, master, 1, "Gelati", M(EFF("status_applica", lato="se", status="Gelo", turni=9), mp=0))
    sc = azione(client, master, azione(client, master, start(client, master), "Scottati", "p1"), "Gelati", "p1")
    t = decisioni_aperte(client, master)[0]
    assert (t["contenuto"]["pg_id"], t["contenuto"]["scontro_id"], t["contenuto"]["combattente_id"]) == (1, sc["id"], "p1")
    chiudi(client, master, sc)
    # lo scontro è chiuso ma gli status sono rimasti addosso a Kelvin: la richiesta si può ancora accettare
    r = client.post(f"{T}/{t['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    assert addosso(client, master) == [("Stordito", 1, 6, 1, 0)]


def test_content_needs_a_bearer_or_a_fighter(client):
    from app import decisioni
    alt = [{"regola_id": 1, "presente_id": 2, "risultato_id": 3}]
    with SessionLocal() as db:
        for sbagliato in ({}, {"pg_id": 1, "npc_id": 1}, {"scontro_id": 1}):
            with pytest.raises(decisioni.DecisioneNonValida, match="Contenuto non valido"):
                decisioni.proponi(db, "combinazione_status", {**sbagliato, "in_arrivo_id": 2, "alternative": alt},
                                  autore_tipo="sistema", autore_id=1, titolo="x")
        assert db.scalar(select(func.count()).select_from(Ticket).where(Ticket.decisione_tipo == "combinazione_status")) == 0
