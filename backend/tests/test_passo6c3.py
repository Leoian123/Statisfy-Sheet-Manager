"""Passo 6c-3 della migrazione a entità: le risposte D55, D56 e D57 applicate al codice
(docs/migrazione/DECISIONI.md, docs/migrazione/archivio/PASSO6C3.md).

- D55: applica, rimuovi e modifica usate a mano sono solo del Master, per qualsiasi portatore, e lo verifica il
  server; un giocatore cambia gli status solo con le abilità del proprio PG, e solo come dice la loro meccanica;
  ogni istanza ricorda la sua origine (a mano, da un'abilità e di chi, dal programma);
- D56: il riposo del gruppo fa passare il tempo nel contesto del riposo e poi toglie gli status con il flag
  `rimosso_dal_riposo`;
- D57: il malus della morte si somma a ogni morte; il bonus resta com'era;
- la revisione 0012 su un DB di prima di Alembic, su uno alla 0011 e su uno vuoto."""
from conftest import id_classe, id_regno
import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, delete, func, inspect, select, update

from app import catalogo, config, models, risorse, status
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, Contesto, Npc, PgAbilita, Status, StatusIstanza, User, Voce, VoceFlag
from conftest import chiave, istanza, pre_alembic, senza_id_risorse, senza_titoli_di_esempio, STATUS_AGGIUNTI, STATUS_PASSO9
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from test_scontri import current, give, start
from test_status import applica, regola, sid
from test_status_istanze import addosso, chiudi, dai, fine_turno, passa, scheda

PG, NPC, CR, IST = "/api/status/portatori/pg", "/api/status/portatori/npc", "/api/status/portatori/creatura", "/api/status/istanze"
RIFIUTO = "Operazione riservata al Master."


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0012").module


def utente(nome: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.username == nome))


def righe(pg_id: int | None = None) -> list[tuple]:
    """Le istanze salvate, con la loro origine: (status, veicolo, abilità, PG che l'ha usata, utente)."""
    with SessionLocal() as db:
        q = select(StatusIstanza).order_by(StatusIstanza.id)
        if pg_id is not None:
            q = q.where(StatusIstanza.pg_id == pg_id)
        # passo 7c: l'origine è l'istanza dell'abilità (una foreign key); il nome si legge dal catalogo
        def abilita(r):
            ist = db.get(PgAbilita, r.origine_pg_abilita_id) if r.origine_pg_abilita_id is not None else None
            return db.get(Voce, ist.abilita_id).nome if ist is not None else None
        return [(db.get(Status, r.status_id).voce.nome, r.veicolo, abilita(r), r.usata_da_pg_id, r.applicata_da)
                for r in db.scalars(q)]


def usa(client, h, i, abilita, bersaglio=None, atteso=200, **extra):
    # passo 7c: si usa l'istanza del catalogo, per id; il nome lo traduce qui il test
    r = client.post(f"/api/characters/{i}/abilita", headers=h,
                    json={"istanza_id": istanza(client, i, abilita) or 0, **({"bersaglio": bersaglio} if bersaglio else {}), **extra})
    assert r.status_code == atteso, r.text
    return r.json()


def azione(client, h, sc, abilita, bersaglio="n1", attore="p1", atteso=200, **extra):
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=h, json={
        "version": sc["version"], "attore": attore, "abilita": chiave(client, attore, abilita), "bersagli": [bersaglio], **extra})
    assert r.status_code == atteso, r.text
    return r.json()


def al_turno_di(client, master, sc, cid="p1"):
    for _ in range(12):
        if current(sc) == cid:
            return sc
        sc = fine_turno(client, master, sc)
    raise AssertionError(f"il turno di {cid} non arriva")


def riposo(client, master, atteso=200, **corpo):
    r = client.post("/api/forge/party/rest", json=corpo, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def muori(client, h, i=1, **kw):
    r = client.post(f"/api/characters/{i}/death", json={"hubris": False, "respawn": "checkpoint", **kw}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


# ================================================================ D55: chi tocca gli status

def test_player_calling_the_status_operations_directly_is_refused(client, master, p1):
    """Applica, rimuovi e modifica a mano sono solo del Master: per il proprio PG, per quello di un altro, per un PNG
    e per una creatura. Il rifiuto arriva dal server, non dai pulsanti nascosti."""
    sc = start(client, master)
    lupo = sc["state"]["combattenti"]["n1"]["creatura_id"]
    with SessionLocal() as db:
        npc = db.scalars(select(Npc).order_by(Npc.id)).first().id
    mio = dai(client, master, "Veleno", i=1, valore=5, durata_s=600)["status"][0]["id"]   # sul PG del giocatore 1
    altrui = dai(client, master, "Scudo", i=2, valore=50, durata_s=600)["status"][0]["id"]  # sul PG di un altro
    prima = righe()
    corpo = {"status": "Stordito", "durata_s": 60}
    for url in (f"{PG}/1", f"{PG}/2", f"{NPC}/{npc}", f"{CR}/{lupo}"):
        r = client.post(url, json=corpo, headers=p1)                       # applica
        assert (r.status_code, r.json()["detail"]) == (403, RIFIUTO), url
        assert client.get(url, headers=p1).status_code == 403              # nemmeno l'elenco per il Master
        assert client.post(url, json=corpo).status_code == 401            # e senza accesso, nulla
    for iid in (mio, altrui):
        for metodo, kw in (("patch", {"json": {"durata_s": 6}}), ("patch", {"json": {"stack": 5}}),
                           ("patch", {"json": {"perenne": True}}), ("patch", {"json": {"visibile": False}}),
                           ("delete", {})):
            r = getattr(client, metodo)(f"{IST}/{iid}", headers=p1, **kw)  # modifica e rimuovi
            assert (r.status_code, r.json()["detail"]) == (403, RIFIUTO), (iid, metodo, kw)
    # nemmeno dentro uno scontro: la correzione del Master su un combattente toglie uno status per id
    st = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    r = client.post(f"/api/scontri/{st['id']}/combattenti/p1", json={"version": st["version"], "rimuovi_istanza": mio}, headers=p1)
    assert r.status_code == 403
    # né il catalogo e le regole di combinazione
    assert client.get("/api/status", headers=p1).status_code == 403
    assert client.post("/api/status/combinazioni", json={"status_a": "Veleno", "status_b": "Scudo", "risultato": "Gelo"},
                       headers=p1).status_code == 403
    # nulla è cambiato; il giocatore vede gli status del suo PG, e il Master continua a poterli toccare
    assert righe() == prima
    assert addosso(client, p1, 1) == [("Veleno", 1, 600, 100, 5)]
    assert client.patch(f"{IST}/{mio}", json={"stack": 2}, headers=master).status_code == 200
    assert client.delete(f"{IST}/{altrui}", headers=master).status_code == 200
    assert client.post(f"{NPC}/{npc}", json=corpo, headers=master).status_code == 201
    assert client.post(f"{CR}/{lupo}", json=corpo, headers=master).status_code == 201


def test_an_ability_changes_statuses_only_as_its_mechanics_say(client, master, p1):
    """Status, intensità, durata e status rimossi sono quelli scritti nella meccanica: la richiesta sceglie solo
    l'abilità e il bersaglio. Un campo in più è rifiutato; un tiro fuori dall'intervallo vale il suo estremo."""
    give(client, master, 1, "Tossina", M(EFF("status_applica", F("intervallo", min=5, max=8), lato="alleato", status="Veleno", turni=3), mp=0))
    give(client, master, 1, "Antidoto", M(EFF("status_rimuovi", lato="alleato", status="Veleno"), mp=0))
    eric = {"tipo": "pg", "id": 2}
    # campi scelti al momento: non esistono, né sulla richiesta né sul bersaglio
    for extra in ({"status": "Stordito"}, {"durata_s": 99999}, {"turni": 50}, {"valore": 999}, {"stack": 9},
                  {"rimuovi": "Scudo"}, {"mech": {"effetti": []}}, {"forza": True}):
        usa(client, p1, 1, "Tossina", eric, atteso=422, **extra)
        usa(client, p1, 1, "Tossina", {**eric, **extra}, atteso=422)
        r = client.post("/api/characters/1/abilita/anteprima", headers=p1, json={"istanza_id": istanza(client, 1, "Tossina"), "bersaglio": eric, **extra})
        assert r.status_code == 422, extra
    assert addosso(client, master, 2) == []
    # il tiro lo può dire il giocatore (i dadi sono sul tavolo), ma resta dentro l'intervallo della meccanica
    chiavi = [x["key"] for x in client.post("/api/characters/1/abilita/anteprima", headers=p1,
                                           json={"istanza_id": istanza(client, 1, "Tossina"), "bersaglio": eric}).json()["richieste"]]
    assert chiavi
    usa(client, p1, 1, "Tossina", eric, tiri={k: 999 for k in chiavi})
    assert addosso(client, master, 2) == [("Veleno", 1, 18, 3, 8)]   # status, durata e intensità massima della meccanica
    usa(client, p1, 1, "Tossina", eric, tiri={k: -50 for k in chiavi})
    assert addosso(client, master, 2) == [("Veleno", 2, 18, 3, 8)]   # si somma con le regole di sempre
    # togliere: solo lo status che la meccanica nomina, lasciando gli altri
    dai(client, master, "Scudo", i=2, valore=50, durata_s=600)
    usa(client, p1, 1, "Antidoto", eric)
    assert addosso(client, master, 2) == [("Scudo", 1, 600, 100, 50)]
    # nello scontro è lo stesso: la richiesta ha solo attore, abilità, bersagli e tiri
    give(client, master, 1, "Morso", applica("Veleno", valore=5, turni=3))
    sc = al_turno_di(client, master, start(client, master))
    for extra in ({"status": "Stordito"}, {"durata_s": 99999}, {"valore": 999}, {"rimuovi_istanza": 1}):
        azione(client, p1, sc, "Morso", atteso=422, **extra)
    assert azione(client, p1, sc, "Morso", atteso=403, forza=True)["detail"] == "Solo il Master può forzare un'azione."
    sc = azione(client, p1, sc, "Morso")
    st = sc["state"]["combattenti"]["n1"]["status"]
    assert [(x["nome"], x["stack"], x["turni"], x["valore"]) for x in st] == [("Veleno", 1, 3, 5)]


def test_a_player_uses_only_the_abilities_of_his_own_pg(client, master, p1, p2):
    give(client, master, 1, "Tossina", M(EFF("status_applica", F("fissa", min=5), lato="alleato", status="Veleno", turni=3), mp=0))
    give(client, master, 2, "Colpo di Eric", applica("Stordito", turni=2))
    # dalla scheda: non il PG di un altro, e non un'abilità che il proprio PG non ha
    assert usa(client, p1, 2, "Colpo di Eric", atteso=404)["detail"] == "Personaggio non trovato."
    assert usa(client, p1, 1, "Colpo di Eric", atteso=404)["detail"] == "Kelvin non conosce questa abilità."
    di_eric = istanza(client, 2, "Colpo di Eric")  # l'istanza di Eric indicata passando dal proprio PG: rifiutata
    r = client.post("/api/characters/1/abilita", json={"istanza_id": di_eric}, headers=p1)
    assert r.status_code == 404 and r.json()["detail"] == "Kelvin non conosce questa abilità."
    assert usa(client, p2, 1, "Tossina", atteso=404)["detail"] == "Personaggio non trovato."
    assert client.post("/api/characters/2/abilita/anteprima", json={"istanza_id": di_eric}, headers=p1).status_code == 404
    assert client.get("/api/characters/2/abilita", headers=p1).status_code == 404
    assert "Colpo di Eric" not in [a["nome"] for a in client.get("/api/characters/1/abilita", headers=p1).json()["abilita"]]
    # nello scontro: non con il combattente di un altro, non con un nemico, non con un'abilità altrui
    sc = al_turno_di(client, master, start(client, master))
    prima = righe()
    for attore in ("p2", "n1"):
        assert azione(client, p1, sc, "Colpo di Eric", attore=attore, atteso=403)["detail"] == "Puoi agire solo con i tuoi personaggi."
        r = client.post(f"/api/scontri/{sc['id']}/anteprima", json={"attore": attore, "abilita": "Colpo di Eric", "bersagli": ["n1"]}, headers=p1)
        assert r.status_code == 403
    assert "solo le abilità del catalogo che conosce" in azione(client, p1, sc, "Colpo di Eric", atteso=422)["detail"]
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=p1, json={
        "version": sc["version"], "attore": "p1", "abilita": chiave(client, "p2", "Colpo di Eric"), "bersagli": ["n1"]})
    assert r.status_code == 422 and r.json()["detail"] == "Kelvin non conosce questa abilità."
    assert righe() == prima
    # con le proprie sì, anche su un altro PG (D55): Eric riceve il Veleno di Kelvin
    usa(client, p1, 1, "Tossina", {"tipo": "pg", "id": 2})
    assert [x[0] for x in righe(2)] == ["Veleno"]


def test_every_instance_records_where_it_comes_from(client, master, p1):
    """L'origine (D55): a mano dal Master, da un'abilità (quale, e quale PG l'ha usata), dal programma. Un'origine
    vuota non vuol dire più «il Master»: lo dice il veicolo."""
    m, g1 = utente("master"), utente("giocatore1")
    give(client, master, 1, "Autoveleno", M(EFF("status_applica", F("fissa", min=5), lato="se", status="Veleno", turni=3), mp=0))
    give(client, master, 1, "Tossina", M(EFF("status_applica", F("fissa", min=5), lato="alleato", status="Veleno", turni=3), mp=0))
    give(client, master, 1, "Gela", M(EFF("status_applica", lato="alleato", status="Gelo", turni=3), mp=0))
    give(client, master, 2, "Morso", applica("Veleno", valore=5, turni=3))
    # a mano
    dai(client, master, "Scudo", i=1, valore=10, durata_s=600)
    assert righe(1) == [("Scudo", "mano", None, None, m)]
    # da un'abilità usata dalla scheda, dal giocatore: su di sé e su un altro PG
    usa(client, p1, 1, "Autoveleno")
    usa(client, p1, 1, "Tossina", {"tipo": "pg", "id": 2})
    assert righe(1)[1] == ("Veleno", "abilita", "Autoveleno", 1, g1)
    assert righe(2) == [("Veleno", "abilita", "Tossina", 1, g1)]
    # la scheda lo mostra, anche al giocatore
    s = scheda(client, p1, 1)["status"]
    assert [(x["nome"], x["veicolo"], x["origine_abilita"], x["usata_da_pg_id"], x["usata_da"]) for x in s] == [
        ("Scudo", "mano", None, None, None), ("Veleno", "abilita", "Autoveleno", 1, "Kelvin")]
    # uno status che si somma a uno già addosso resta quello di prima, con la sua origine
    dai(client, master, "Veleno", i=1, valore=5, durata_s=18)
    assert righe(1)[1] == ("Veleno", "abilita", "Autoveleno", 1, g1) and len(righe(1)) == 2
    # la soglia: tre Gelo diventano Congelato; nasce dall'abilità, e la voce che l'ha causato è il Gelo
    for _ in range(3):
        usa(client, master, 1, "Gela", {"tipo": "pg", "id": 3})  # il Master usa l'abilità di Kelvin: resta di Kelvin
    assert righe(3) == [("Congelato", "abilita", "Gela", 1, m)]
    with SessionLocal() as db:
        assert db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 3)).one().origine_voce_id == sid("Gelo")
    # in uno scontro: sull'esemplare di una creatura, da un PG mosso dal Master
    sc = start(client, master)
    sc = azione(client, master, sc, "Morso", attore="p2", forza=True)
    lupo = sc["state"]["combattenti"]["n1"]["creatura_id"]
    with SessionLocal() as db:
        r = db.scalars(select(StatusIstanza).where(StatusIstanza.creatura_id == lupo)).one()
        morso = istanza(client, 2, "Morso")
        assert (r.veicolo, r.origine_pg_abilita_id, r.usata_da_pg_id, r.applicata_da) == ("abilita", morso, 2, m)
        assert r.origine_voce_id == db.get(PgAbilita, morso).abilita_id
    assert sc["state"]["combattenti"]["n1"]["status"][0]["abilita"]["istanza"] == morso
    chiudi(client, master, sc)
    # dal programma: i due status della morte, chiunque segni la morte
    muori(client, p1)
    assert righe(1) == [("Debolezza post-mortem", "sistema", None, None, g1), ("Slancio di rinascita", "sistema", None, None, g1)]
    # e una combinazione accettata dal Master (D12): è una regola del gioco, non un gesto a mano
    regola(client, master, "Bagnato", "Gelo", "Congelato")
    dai(client, master, "Bagnato", i=4, durata_s=60)
    out = dai(client, master, "Gelo", i=4, durata_s=60)
    assert client.post(f"/api/tickets/{out['richieste'][0]}/decisione", json={"esito": "accettata"}, headers=master).status_code == 200
    assert [x[:4] for x in righe(4)] == [("Congelato", "sistema", None, None)]
    # il vocabolario è chiuso, nel servizio e nel database
    with SessionLocal() as db:
        try:
            SI.applica(db, db.get(Character, 1), sid("Veleno"), veicolo="magia")
            raise AssertionError("veicolo sconosciuto accettato")
        except SI.IstanzaNonValida:
            db.rollback()
        assert SI.VEICOLI == models._VEICOLI_STATUS == revisione().VEICOLI


# ================================================================ D56: il riposo del gruppo fa passare il tempo

def metti(client, master, i, **risorse_):
    r = client.patch(f"/api/characters/{i}", json={"resources": risorse_}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def test_rest_is_time_passing_in_the_rest_context(client, master):
    r = client.get("/api/tempo/contesti", headers=master).json()
    rip = r["riposo"]
    assert (rip["nome"], rip["secondi"]) == ("Riposo", 8 * 3600)
    ctx = next(c for c in r["contesti"] if c["id"] == rip["contesto_id"])
    assert ctx["riposo"] is True and [c["nome"] for c in r["contesti"] if c["riposo"]] == ["Riposo"]
    assert ctx["rigenerazioni"] == [{"risorsa": k, "ogni_secondi": 3600, "formula": f"{k} max / 8"} for k in ("HP", "MP", "SP", "KI")]
    k = metti(client, master, 1, hp=100, mp=0, sp=10.5)
    mx = {d["key"]: d["value"] for d in k["derived"] if d["key"] in ("hp", "mp", "sp")}
    # un'ora di riposo: un ottavo del massimo, con i decimali (D38); non «tutto al massimo»
    out = riposo(client, master, char_ids=[1], secondi=3600)
    assert out["secondi"] == 3600 and out["contesto"] == {"id": rip["contesto_id"], "nome": "Riposo"}
    p = out["personaggi"][0]
    assert p["recuperato"] == pytest.approx({"hp": mx["hp"] / 8, "mp": mx["mp"] / 8, "sp": mx["sp"] / 8})
    assert p["resources"] == pytest.approx({"hp": 100 + mx["hp"] / 8, "mp": mx["mp"] / 8, "sp": 10.5 + mx["sp"] / 8})
    assert (p["tolti"], p["scaduti"], p["a_terra"]) == ([], [], False)
    assert scheda(client, master)["combat"]["log"][-1].split(" · ", 1)[1].startswith("Riposo di 1 h: HP +361, MP +")
    # è lo stesso risultato di «Il tempo passa» nel contesto del riposo: nessuna regola in più
    metti(client, master, 2, hp=100, mp=0, sp=0)
    metti(client, master, 3, hp=100, mp=0, sp=0, ki=0)
    riposo(client, master, char_ids=[2], secondi=5400)
    client.post("/api/tempo/avanza", json={"char_ids": [2], "secondi": 5400, "contesto_id": rip["contesto_id"]}, headers=master)
    due = scheda(client, master, 2)
    riposo(client, master, char_ids=[3], secondi=10800)
    tre = scheda(client, master, 3)
    for c, ore in ((due, 3), (tre, 3)):
        m = {d["key"]: d["value"] for d in c["derived"]}
        assert c["resources"]["mp"] == pytest.approx(m["mp"] * ore / 8) and c["resources"]["hp"] == pytest.approx(100 + m["hp"] * ore / 8)
    assert tre["resources"]["ki"] == pytest.approx({d["key"]: d["value"] for d in tre["derived"]}["ki"] * 3 / 8)
    # senza durata vale quella proposta dal catalogo (8 ore): tutto al massimo, come il riposo di prima
    out = riposo(client, master)
    assert out["secondi"] == 8 * 3600 and len(out["rested"]) == len(out["personaggi"]) >= 3
    for p in out["personaggi"]:
        assert p["resources"] == p["maxes"], p["name"]
    # la durata proposta è un dato del catalogo: cambiarla lì cambia il riposo
    with SessionLocal() as db:
        db.get(VoceFlag, (rip["contesto_id"], "riposo")).valore = {"secondi": 1800}
        db.commit()
    metti(client, master, 1, hp=100)
    out = riposo(client, master, char_ids=[1])
    assert out["secondi"] == 1800 and out["personaggi"][0]["recuperato"] == pytest.approx({"hp": mx["hp"] / 16})
    # e così le regole: senza la regola degli HP nel riposo, riposando gli HP non tornano
    with SessionLocal() as db:
        risorse.togli_rigenerazione(db, db.get(models.Risorsa, risorse.per_codice(db, "HP")["id"]), rip["contesto_id"])
        db.commit()
    assert riposo(client, master, char_ids=[1], secondi=8 * 3600)["personaggi"][0]["recuperato"] == {}
    # se il Master archivia il contesto del riposo, il riposo lo dice invece di inventarne uno
    with SessionLocal() as db:
        catalogo.archivia(db, db.get(Contesto, rip["contesto_id"]).voce)
        db.commit()
        assert risorse.contesto_riposo(db) is None
    assert "contesto per il riposo" in riposo(client, master, atteso=409)["detail"]
    assert client.get("/api/tempo/contesti", headers=master).json()["riposo"] is None


def test_rest_lets_statuses_run_and_removes_only_the_flagged_ones(client, master, p1):
    with SessionLocal() as db:
        # nessuno status di partenza è «tolto dal riposo»: il flag c'è, lo usa chi crea lo status
        assert [d["nome"] for d in status.definizioni(db) if "rimosso_dal_riposo" in d["flags"]] == []
        f = status.crea(db, "Fatica", polarita="cattivo", flags=["rimosso_dal_riposo"], unibile=True)  # D122: convivono
        status.crea(db, "Sfinimento", polarita="cattivo", parent_id=f.voce_id)  # il flag si eredita per derivazione
        db.commit()
        assert status.ha_flag(db, status.id_di(db, "Sfinimento"), "rimosso_dal_riposo")
        assert "rimosso_dal_riposo" in status.FLAG_INTERNI and "rimosso_dal_riposo" in catalogo.FLAGS
    for nome, kw in (("Fatica", dict(perenne=True)), ("Sfinimento", dict(durata_s=30 * 86400, visibile=False)),
                     ("Veleno", dict(valore=1, perenne=True)), ("Marchio", dict(valore=10, durata_s=86400)),
                     ("Stordito", dict(durata_s=60)), ("Rigenerazione", dict(valore=7, durata_s=12))):
        dai(client, master, nome, **kw)
    k = metti(client, master, 1, hp=1000)
    hp_max = next(d["value"] for d in k["derived"] if d["key"] == "hp")
    out = riposo(client, master, char_ids=[1], secondi=3600)
    p = out["personaggi"][0]
    # il tempo ha fatto il suo: lo Stordito e la Rigenerazione sono terminati, il Veleno perenne ha agito a ogni turno
    assert sorted(p["scaduti"]) == ["Rigenerazione", "Stordito"]
    scatti = {x["nome"]: (x["scatti"], x["hp"]) for x in p["scatti"]}
    assert scatti["Rigenerazione"] == (2, 14) and scatti["Veleno"][0] == 600 and scatti["Veleno"][1] < 0
    # poi il riposo toglie solo ciò che la definizione dice (anche lo Sfinimento nascosto, per derivazione)
    assert p["tolti"] == ["Fatica", "Sfinimento"]
    assert addosso(client, master) == [("Veleno", 1, None, 0, 1), ("Marchio", 1, 86400 - 3600, 13800, 10)]
    assert p["resources"]["hp"] < hp_max   # un PG avvelenato resta avvelenato, e il veleno gli ha tolto ciò che recuperava
    # il registro del PG lo legge anche il giocatore: lo status nascosto non è nominato (D53)
    riga = scheda(client, p1)["combat"]["log"][-1].split(" · ", 1)[1]
    assert riga.startswith("Riposo di 1 h: ") and riga.endswith(", tolti dal riposo: Fatica.")
    assert "Stordito" in riga and "Rigenerazione" in riga and "Sfinimento" not in riga
    # chi non ha status con il flag non perde nulla; il turno della plancia torna a 1
    dai(client, master, "Marchio", i=2, valore=5, perenne=True)
    client.post("/api/characters/2/combat/end-turn", headers=master)
    out = riposo(client, master, char_ids=[2], secondi=60)
    assert out["personaggi"][0]["tolti"] == [] and addosso(client, master, 2) == [("Marchio", 1, None, 0, 5)]
    assert scheda(client, master, 2)["combat"]["turn"] == 1


# ================================================================ D57: morire di nuovo

def test_dying_again_stacks_the_malus_and_only_renews_the_bonus(client, master, p1):
    with SessionLocal() as db:
        defs = {d["nome"]: d for d in status.definizioni(db)}
        assert (defs["Debolezza post-mortem"]["stack_max"], defs["Slancio di rinascita"]["stack_max"]) == (None, 1)
    r = muori(client, p1)
    assert [(s["nome"], s["stack"], s["durata_s"]) for s in r["status"]] == [
        ("Debolezza post-mortem", 1, 3600), ("Slancio di rinascita", 1, 1800)]
    assert (r["death"]["malus"], r["death"]["bonus"]) == ("−10% a tutte le statistiche per 1 ora", "+50% EXP per 30 minuti")
    assert [s["stack"] for s in r["death"]["status"]] == [1, 1]
    # venti minuti dopo muore di nuovo: due morti nell'ora, il malus si somma (−20%) e torna alla durata piena per
    # tutti e due gli stack; il bonus non raddoppia, torna solo alla durata piena
    passa(client, master, 1200)
    assert [(s[0], s[1], s[2]) for s in addosso(client, master)] == [("Debolezza post-mortem", 1, 2400), ("Slancio di rinascita", 1, 600)]
    r = muori(client, p1, respawn="here")
    assert [(s["nome"], s["stack"], s["durata_s"]) for s in r["status"]] == [
        ("Debolezza post-mortem", 2, 3600), ("Slancio di rinascita", 1, 1800)]
    d = r["death"]
    assert (d["malus"], d["bonus"]) == ("−10% a tutte le statistiche (×2) per 1 ora", "+50% EXP per 30 minuti")
    assert [(s["nome"], s["stack"], s["durata_s"]) for s in d["status"]] == [
        ("Debolezza post-mortem", 2, 3600), ("Slancio di rinascita", 1, 1800)]
    testi = [x.split(" · ", 1)[1] for x in r["combat"]["log"]]
    assert "Status ricevuti: Debolezza post-mortem ×2 (1 ora), Slancio di rinascita (30 minuti)." in testi
    assert len(righe(1)) == 2   # una sola istanza per status: gli stack stanno sull'istanza
    # una terza
    assert muori(client, p1)["status"][0]["stack"] == 3
    # passata l'ora senza morire il malus finisce tutto insieme
    assert sorted(passa(client, master, 3600)[0]["scaduti"]) == ["Debolezza post-mortem", "Slancio di rinascita"]
    assert muori(client, p1)["status"][0]["stack"] == 1
    # il limite è un dato della definizione: se il Master lo mette a 2, la terza morte non aggiunge
    with SessionLocal() as db:
        db.get(Status, sid("Debolezza post-mortem")).stack_max = 2
        db.commit()
    assert [muori(client, p1)["status"][0]["stack"] for _ in range(2)] == [2, 2]
    # a un livello protetto non si riceve nulla di nuovo, ma ciò che si ha addosso resta
    body = {"name": "Nuovo1", "classe_id": id_classe("Mago"), "stats": {"STR": 10, "DEX": 10, "VIT": 10, "INT": 30}, "regno_id": id_regno("qadesh")}
    nid = client.post("/api/characters", json=body, headers=p1).json()["id"]
    r = muori(client, p1, i=nid)
    assert r["status"] == [] and r["death"]["protected"] is True


# ================================================================ revisione 0012

def colonne(tabella):
    return {c["name"] for c in inspect(engine).get_columns(tabella)}


ORIGINE = {"veicolo", "origine_pg_abilita_id", "usata_da_pg_id"}  # passo 7c: l'abilità è una foreign key, non un nome


def controlla_0012(db):
    assert ORIGINE <= colonne("status_istanza")
    rip = risorse.contesto_riposo(db)
    rev = revisione()
    assert (rip["nome"], rip["secondi"]) == (rev.RIPOSO, rev.RIPOSO_SECONDI) == ("Riposo", 28800)
    nomi = [c["nome"] for c in risorse.contesti(db)]
    # D510 (revisione 0124): dopo, «Veglia» e «Viaggio»
    assert nomi[:4] == ["Combattimento", "Fuori combattimento", "Meditazione", "Riposo"] and set(nomi[4:]) <= {"Veglia", "Viaggio"}
    assert risorse.contesto_turno(db) != rip["id"]
    for d in risorse.definizioni(db):
        g = [g for g in d["regen"] if g["contesto_id"] == rip["id"]]
        assert len(g) == 1 and (g[0]["ogni"], g[0]["chiave"], g[0]["formula"]["fonte"]) == (3600, None, rev.FONTE)
        assert g[0]["formula"]["termini"] == [{"stat_id": None, "risorsa_id": d["id"], "ref": d["codice"], "molt": 1, "div": 8}]
    # «All In»: passo 9; il ramo delle maledizioni: revisione 0073 (D341)
    defs = {d["nome"]: d for d in status.definizioni(db) if d["nome"] not in STATUS_PASSO9 + STATUS_AGGIUNTI}
    assert len(defs) == 38
    assert (defs["Debolezza post-mortem"]["stack_max"], defs["Slancio di rinascita"]["stack_max"]) == (None, 1)
    assert defs["Debolezza post-mortem"]["descrizione"] == "−10% a tutte le statistiche."
    assert not any("rimosso_dal_riposo" in d["flags"] for d in defs.values())


def test_seed_of_dev_db_equals_the_revision(client, master):
    rev, s = revisione(), risorse.SEED_RIPOSO
    assert (s["nome"], s["secondi"], (s["molt"], s["div"], s["ogni"]), s["fonte"]) == (rev.RIPOSO, rev.RIPOSO_SECONDI, rev.RIGENERA, rev.FONTE)
    with SessionLocal() as db:
        controlla_0012(db)
        # tolto il contesto del riposo, il seed dell'app lo ricrea uguale
        rip = risorse.contesto_riposo(db)
        for r in db.scalars(select(models.Risorsa)):
            risorse.togli_rigenerazione(db, r, rip["id"])
        db.execute(delete(VoceFlag).where(VoceFlag.voce_id == rip["id"]))
        db.execute(delete(Contesto).where(Contesto.voce_id == rip["id"]))
        db.execute(delete(models.Voce).where(models.Voce.id == rip["id"]))
        db.flush()
        db.expire_all()
        assert risorse.contesto_riposo(db) is None
        risorse.assicura_riposo(db)
        controlla_0012(db)
        risorse.assicura_riposo(db)  # una seconda volta non aggiunge nulla
        controlla_0012(db)
        db.rollback()


def test_revision_on_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = [scheda(client, master, i) for i in (1, 2, 3)]
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and esito["a"] == ultima_revisione() and verifica(engine) == []
    with SessionLocal() as db:
        controlla_0012(db)
    engine.dispose()
    dopo = [scheda(client, master, i) for i in (1, 2, 3)]
    senza = senza_id_risorse  # id del catalogo: risorse e statistiche dei contributi
    assert [senza(c) for c in dopo] == [senza(c) for c in prima]  # nessun valore dei personaggi cambia


def test_revision_on_a_0011_db_and_back(client, master, p1):
    give(client, master, 1, "Tossina", M(EFF("status_applica", F("fissa", min=5), lato="se", status="Veleno", turni=3), mp=0))
    usa(client, p1, 1, "Tossina")                      # un'istanza con la sua origine
    dai(client, master, "Scudo", valore=10, durata_s=600)
    muori(client, master, 2)
    muori(client, master, 2)                           # il malus due volte su Eric
    with SessionLocal() as db:
        f = status.crea(db, "Fatica", polarita="cattivo", flags=["rimosso_dal_riposo"], unibile=True)  # D122: convivono
        db.commit()
        fatica = f.voce_id
        ultimo = SI.applica(db, db.get(Character, 3), sid("Veleno"))  # un id usato e poi cancellato non si riusa mai
        ultimo_id = ultimo.id
        SI.rimuovi(db, ultimo)
        db.commit()
        rip = risorse.contesto_riposo(db)["id"]
    assert [x[1] for x in righe()] == ["abilita", "mano", "sistema", "sistema"]
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0011")
    engine.dispose()
    assert not ORIGINE & colonne("status_istanza")
    with engine.connect() as c:
        st, vf, si, ctx, rr, v = (Table(n, MetaData(), autoload_with=c) for n in (
            "status", "voce_flag", "status_istanza", "contesto", "risorsa_rigenerazione", "voce"))
        assert c.scalar(select(func.count()).select_from(vf).where(vf.c.flag.in_(("riposo", "rimosso_dal_riposo")))) == 0
        assert c.scalar(select(func.count()).select_from(si)) == 4                # gli status addosso restano
        malus = c.scalar(select(vf.c.voce_id).where(vf.c.flag == "malus_morte"))
        assert c.scalar(select(st.c.stack_max).where(st.c.voce_id == malus)) == 1  # com'era alla 0011
        assert c.scalars(select(si.c.stack).where(si.c.status_id == malus)).all() == [1]  # e chi lo aveva due volte, una
        # il contesto «Riposo» resta nel catalogo con le sue regole: per il programma di prima è un contesto qualsiasi
        assert c.scalar(select(func.count()).select_from(ctx).where(ctx.c.voce_id == rip)) == 1
        assert c.scalar(select(func.count()).select_from(rr).where(rr.c.contesto_id == rip)) == 4
        assert c.scalar(select(v.c.stato).where(v.c.id == fatica)) == "definita"   # le voci non si cancellano mai
        # il Master di allora cambia una regola del «suo» contesto Riposo e ne toglie un'altra
        ris = Table("risorsa", MetaData(), autoload_with=c)
        hp, mp = (c.scalar(select(ris.c.voce_id).where(ris.c.codice == k)) for k in ("HP", "MP"))
        c.execute(update(rr).where(rr.c.contesto_id == rip, rr.c.risorsa_id == hp).values(ogni_secondi=1800))
        c.execute(delete(rr).where(rr.c.contesto_id == rip, rr.c.risorsa_id == mp))
        c.commit()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0011" and verifica(engine) == []
    with SessionLocal() as db:
        # il contesto è stato riusato (stesso id): la regola cambiata resta com'era, quella che mancava è tornata
        assert risorse.contesto_riposo(db) == {"id": rip, "nome": "Riposo", "secondi": 28800}
        regole = {d["codice"]: next(g["ogni"] for g in d["regen"] if g["contesto_id"] == rip) for d in risorse.definizioni(db)}
        assert regole == {"HP": 1800, "MP": 3600, "SP": 3600, "KI": 3600}
        assert db.get(Status, sid("Debolezza post-mortem")).stack_max is None
        # le righe di prima non hanno un'origine registrata: vuoto, non «il Master»
        assert [(r.veicolo, r.origine_pg_abilita_id, r.usata_da_pg_id) for r in db.scalars(select(StatusIstanza).order_by(StatusIstanza.id))] \
            == [(None, None, None)] * 4
        nuovo = SI.applica(db, db.get(Character, 3), sid("Veleno"), veicolo="mano")
        assert nuovo.id > ultimo_id
        db.rollback()
    engine.dispose()
    assert [x["veicolo"] for x in scheda(client, master, 1)["status"]] == [None, None]
    rev = revisione()
    with engine.begin() as c:  # rieseguire la semina non cambia nulla
        assert rev.semina(c) == {"contesti": 0, "regole": 0, "status": 0}
    engine.dispose()


def test_revision_on_an_empty_db(tmp_path):
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        v, vf, rr, st = (Table(n, MetaData(), autoload_with=c) for n in ("voce", "voce_flag", "risorsa_rigenerazione", "status"))
        rip = c.execute(select(vf.c.voce_id, vf.c.valore).where(vf.c.flag == "riposo")).one()
        assert c.scalar(select(v.c.nome).where(v.c.id == rip.voce_id)) == "Riposo" and rip.valore == {"secondi": 28800}
        assert c.scalars(select(rr.c.ogni_secondi).where(rr.c.contesto_id == rip.voce_id)).all() == [3600] * 4
        malus = c.scalar(select(vf.c.voce_id).where(vf.c.flag == "malus_morte"))
        assert c.scalar(select(st.c.stack_max).where(st.c.voce_id == malus)) is None
        assert c.scalar(select(func.count()).select_from(vf).where(vf.c.flag == "rimosso_dal_riposo")) == 0
        assert revisione().semina(c) == {"contesti": 0, "regole": 0, "status": 0}
    assert verifica(eng) == []
    eng.dispose()
