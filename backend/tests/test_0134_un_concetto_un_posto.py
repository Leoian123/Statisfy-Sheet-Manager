"""La revisione 0134 (D534): rarità e slot nel catalogo, doppioni e doppi modelli (mappa A001, T5 e T6)."""
import pytest
from alembic import command
from sqlalchemy import MetaData, Table, inspect, select

from app import config, rarita, riferimenti
from app.db import SessionLocal, engine
from app import abilita as AB
from app.models import Creatura, Rarita, Slot, Statistica, Voce
from migrations.runner import _config, prepara, verifica

PRIMA = "0133"


def indietro() -> None:
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), PRIMA)
    engine.dispose()


def avanti() -> None:
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == PRIMA
    assert verifica(engine) == []


def righe(nome: str) -> list[dict]:
    with engine.connect() as conn:
        t = Table(nome, MetaData(), autoload_with=conn, resolve_fks=False)
        return [dict(r) for r in conn.execute(select(t)).mappings()]


# ================================================================ rarità e slot

@pytest.mark.revisione
def test_rarita_e_slot_avanti_indietro_avanti(client, master, caplog):
    with SessionLocal() as db:
        rarita.imposta(db, "arcano", {"nome": "Arcano", "ordine": 9, "arma_base_min": 1, "molt_creatura": 729})
        db.commit()
    r = client.post("/api/catalogo/voci", headers=master, json={
        "tipo": "oggetto", "nome": "Lancia arcana", "rarita": "arcano",
        "slot": [["manoPrincipale", "manoSecondaria"], ["manoPrincipale"]]})
    assert r.status_code == 201, r.text
    oid = r.json()["id"]
    client.post("/api/catalogo/voci", headers=master, json={"tipo": "slot", "nome": "Coda"})
    client.post("/api/catalogo/voci", headers=master, json={"tipo": "oggetto", "nome": "Anello di coda", "slot": [["coda"]]})
    with SessionLocal() as db:
        prima = {c.voce_id: c.rarita for c in db.scalars(select(Creatura))}
        chiavi = [(x.chiave, x.nome, x.ordine, x.molt_creatura) for x in db.scalars(select(Rarita).order_by(Rarita.ordine))]
    slot_prima = len(righe("oggetto_slot"))
    with caplog.at_level("WARNING", logger="alembic.runtime.migration"):
        indietro()
    assert "slot aggiunto dal Master" in caplog.text
    per_id = {r["id"]: r for r in righe("rarita")}
    assert {r["voce_id"]: per_id[r["rarita_id"]]["chiave"] if r["rarita_id"] else None for r in righe("creatura")} == prima
    assert per_id[next(o for o in righe("oggetto") if o["voce_id"] == oid)["rarita_id"]]["nome"] == "Arcano"
    assert {(r["alternativa"], r["slot"]) for r in righe("oggetto_slot") if r["oggetto_id"] == oid} == \
        {(1, "manoPrincipale"), (1, "manoSecondaria"), (2, "manoPrincipale")}
    assert len(righe("oggetto_slot")) == slot_prima - 1
    assert not [v for v in righe("voce") if v["tipo"] in ("rarita", "slot")]
    avanti()
    with SessionLocal() as db:
        assert {c.voce_id: c.rarita for c in db.scalars(select(Creatura))} == prima
        assert [(x.chiave, x.nome, x.ordine, x.molt_creatura)
                for x in db.scalars(select(Rarita).order_by(Rarita.ordine))] == chiavi
        assert db.get(Voce, riferimenti.rarita(db, "arcano")).tipo == "rarita"
        assert [x.chiave for x in db.scalars(select(Slot).order_by(Slot.ordine))][:2] == ["testa", "collo"]
    with engine.connect() as conn:
        fk = [f for f in inspect(conn).get_foreign_keys("missione") if f["constrained_columns"] == ["rarita_id"]]
        assert fk[0]["referred_columns"] == ["voce_id"]
        assert conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall() == []
    o = next(x for x in client.get("/api/catalogo/oggetti", headers=master).json()["oggetti"] if x["id"] == oid)
    assert o["slot"] == [["manoPrincipale", "manoSecondaria"], ["manoPrincipale"]] and o["rarita"] == "arcano"


# ================================================================ D526: abilità, flag, avvisi

@pytest.mark.revisione
def test_campi_abilita_flag_e_avvisi_avanti_indietro_avanti(client, master, caplog):
    skill = client.post("/api/abilita", headers=master, json={"tipo": "skill", "nome": "Colpo di coda", "potenza_a": 5,
                                                              "livello_lancio": 3}).json()["id"]
    viverna = client.post("/api/catalogo/creature", headers=master, json={"nome": "Viverna grigia", "cavalcabile": True})
    assert viverna.status_code == 201, viverna.text
    vid = viverna.json()["id"]
    opz = client.get("/api/avvisi-combinazione", headers=master).json()
    classe, regno = opz["classi"][0]["id"], opz["regni"][0]["id"]
    razza = next(v["id"] for v in opz["voci"] if v["tipo"] == "razza")
    A = "/api/avvisi-combinazione"
    coppia = client.post(A, headers=master, json={"classe_id": classe, "regno_id": regno, "testo": "coppia"}).json()["id"]
    solo = client.post(A, headers=master, json={"regno_id": regno, "testo": "solo il regno"}).json()["id"]
    client.post(A, headers=master, json={"voci": [classe, razza], "testo": "una razza"})
    sistema = {tab: sorted(r["codice"] for r in righe(tab)) for tab in ("statistica", "risorsa")}
    with caplog.at_level("WARNING", logger="alembic.runtime.migration"):
        indietro()
    assert "potenza_a" in caplog.text and "livello_lancio" in caplog.text and "1 avvisi" in caplog.text
    a = next(r for r in righe("abilita") if r["voce_id"] == skill)
    assert (a["potenza_a"], a["livello_lancio"]) == (None, None)
    assert {r["codice"] for r in righe("statistica") if r["di_sistema"]} == {"STR", "DEX", "VIT", "INT"}
    assert {r["codice"] for r in righe("risorsa") if r["di_sistema"]} == {"HP", "MP", "SP"}
    assert [r["voce_id"] for r in righe("creatura") if r["cavalcabile"]] == [vid]
    assert not [r for r in righe("voce_flag") if r["flag"] in ("di_sistema", "cavalcabile")]
    assert [(r["id"], r["classe_id"], r["regno_id"]) for r in righe("avviso_combinazione")] == \
        [(coppia, classe, regno), (solo, None, regno)]
    avanti()
    assert {tab: sorted(r["codice"] for r in righe(tab)) for tab in sistema} == sistema
    assert len([r for r in righe("voce_flag") if r["flag"] == "di_sistema"]) == 7
    assert [(r["voce_id"], r["altra_id"]) for r in righe("avviso_combinazione")] == [(classe, regno), (regno, None)]
    nuovo = client.post(A, headers=master, json={"classe_id": classe, "testo": "nuovo"}).json()["id"]
    assert nuovo == solo + 2  # gli id già usati non tornano
    c = next(x for x in client.get("/api/catalogo/creature", headers=master).json()["creature"] if x["id"] == vid)
    assert c["cavalcabile"] is True
    with SessionLocal() as db:
        assert set(db.scalars(select(Statistica.codice).where(Statistica.di_sistema))) == {"STR", "DEX", "VIT", "INT"}


def test_cio_che_usa_il_motore_resta_protetto(client, master):
    """D526: il flag «usata dal motore» non si tocca dall'editor e protegge dall'archiviazione."""
    stat = next(s for s in client.get("/api/catalogo/statistiche", headers=master).json()["statistiche"] if s["codice"] == "STR")
    assert stat["di_sistema"] is True and "di_sistema" not in stat["flags"]
    r = client.post(f"/api/catalogo/statistiche/{stat['id']}/archivia", headers=master)
    assert r.status_code == 422 and "non si archivia" in r.text


def test_i_campi_di_un_abilita_valgono_per_ogni_sottotipo(client, master):
    """D526: un'attiva con una sfera, un livello di lancio e la potenza della Fede."""
    cat = client.get("/api/abilita", headers=master).json()
    vis = next(s["id"] for s in cat["sfere"] if s["codice"] == "Vis")
    r = client.post("/api/abilita", headers=master, json={
        "tipo": "attiva", "nome": "Onda runica", "sfere": [vis], "livello_lancio": 2, "potenza_a": 10, "potenza_b": 1,
        "mech": None})
    assert r.status_code == 201, r.text
    d = next(x for x in r.json()["abilita"] if x["nome"] == "Onda runica")
    assert [s["codice"] for s in d["sfere"]] == ["Vis"] and len(d["tipi_danno"]) == 1
    with SessionLocal() as db:
        a = AB.per_id(db, d["id"])
        assert AB.potenza(a, 5)["valore"] == 15


# ================================================================ T5: un fatto in un posto solo

@pytest.mark.revisione
def test_doppioni_avanti_indietro_avanti(client, master):
    from sqlalchemy import update
    from app.models import Dio, ForgeEntry, Insight, Npc, PgAbilita
    r = client.post("/api/png/comparse", headers=master, json={"quante": 1, "salva": True, "regno": "valeria", "insediamento": "villaggio"})
    assert r.status_code == 200, r.text
    nid = r.json()["npc"][0]["id"]
    with SessionLocal() as db:
        a = db.scalar(select(PgAbilita).order_by(PgAbilita.id))
        ins = Insight(istanza_id=a.id, grado_concesso=1, grado_prima=1, pct_prima=0, grado_dopo=1, pct_dopo=5)
        voce = ForgeEntry(kind="skills", name="Colpo", summary="", abilita_id=a.abilita_id, data={}, created_at="")
        libera = ForgeEntry(kind="skills", name="Da fare", summary="scritto a mano", data={}, created_at="")
        db.add_all([ins, voce, libera])
        db.flush()
        assert (ins.portatore_id, ins.abilita_id, ins.pg_id) == (a.portatore_id, a.abilita_id, a.pg_id)
        assert db.scalars(select(Insight.id).where(Insight.pg_id == a.pg_id, Insight.abilita_id == a.abilita_id)).all() == [ins.id]
        n = db.get(Npc, nid)
        assert not {"ruolo", "luogo"} & set(n.scheda)
        ids, chi = (ins.id, voce.id, libera.id), (a.portatore_id, a.abilita_id)
        ruolo, luogo = n.role, n.place
        db.commit()
        dio = db.scalar(select(Dio).order_by(Dio.voce_id)).voce_id
        dominio = db.get(Voce, db.get(Dio, dio).dominio_id).nome
    indietro()
    assert [(x["portatore_id"], x["abilita_id"]) for x in righe("insight") if x["id"] == ids[0]] == [chi]
    assert next(x for x in righe("dio") if x["voce_id"] == dio)["dominio"] == dominio
    assert len(next(x for x in righe("tabella_nomi") if x["chiave"] == "scala_del_favore")["righe"]) == 8
    scheda = next(x for x in righe("npcs") if x["id"] == nid)["scheda"]
    assert (scheda["ruolo"], scheda["luogo"]) == (ruolo, luogo)
    with engine.begin() as conn:  # com'era un DB di prima: la copia diversa dalla colonna, il riepilogo salvato
        t = Table("npcs", MetaData(), autoload_with=conn, resolve_fks=False)
        conn.execute(update(t).where(t.c.id == nid).values(role="Nuovo ruolo", place=""))
        f = Table("forge_entries", MetaData(), autoload_with=conn, resolve_fks=False)
        conn.execute(update(f).where(f.c.id == ids[1]).values(summary="vecchio riepilogo"))
    avanti()
    n = next(x for x in righe("npcs") if x["id"] == nid)
    assert (n["role"], n["place"]) == ("Nuovo ruolo", luogo) and not {"ruolo", "luogo"} & set(n["scheda"])
    visto = client.get("/api/png/schede", headers=master).json()
    s = next(x for x in visto if x["id"] == nid)["scheda"]
    assert (s["ruolo"], s["luogo"]) == ("Nuovo ruolo", luogo)
    assert {x["id"]: x["summary"] for x in righe("forge_entries") if x["id"] in ids[1:]} == \
        {ids[1]: "", ids[2]: "scritto a mano"}
    assert "scala_del_favore" not in {x["chiave"] for x in righe("tabella_nomi")}  # T6: è la reputazione verso gli dei
    assert {"portatore_id", "abilita_id"} & set(righe("insight")[0]) == set() and "dominio" not in righe("dio")[0]
    with SessionLocal() as db:
        i = db.get(Insight, ids[0])
        assert (i.portatore_id, i.abilita_id) == chi
    with engine.connect() as conn:
        assert conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall() == []


# ================================================================ D536: fiducia, «cosa sa» e debiti sono note del Master

@pytest.mark.revisione
def test_le_note_dei_png_avanti_indietro_avanti(client, master):
    from sqlalchemy import update
    from app.models import Npc
    with SessionLocal() as db:
        db.add_all([Npc(name="Con testi"), Npc(name="Senza"), Npc(name="Già annotato", note="Appunto mio")])
        db.commit()
    indietro()
    prima = {x["name"]: x for x in righe("npcs")}
    assert (prima["Già annotato"]["trust"], prima["Già annotato"]["knows"]) == ("Neutrale", "")
    assert prima["Già annotato"]["note"] == "Appunto mio"  # il testo resta
    with engine.begin() as conn:
        t = Table("npcs", MetaData(), autoload_with=conn, resolve_fks=False)
        conn.execute(update(t).where(t.c.name == "Con testi").values(trust="Buono", knows="Il nome di Kelvin.", debts="Due notti."))
        conn.execute(update(t).where(t.c.name == "Già annotato").values(trust="Scarso", debts="—"))
    avanti()
    for _ in range(2):
        note = {x["name"]: x["note"] for x in righe("npcs")}
        assert note["Con testi"] == "Fiducia: Buono\nSa: Il nome di Kelvin.\nDebiti: Due notti."
        assert (note["Senza"], note["Già annotato"]) == ("", "Appunto mio\nFiducia: Scarso")
        assert not {"trust", "knows", "debts"} & set(righe("npcs")[0])
        indietro()
        assert {x["name"]: x["note"] for x in righe("npcs")} == note
        avanti()


def test_le_note_dei_png_le_vede_solo_il_master(client, master, p1):
    """Nessuna rotta di lettura dice a un giocatore che cosa il Master si è annotato su un PNG."""
    from app.main import app
    from app.models import Npc
    with SessionLocal() as db:
        for n in db.scalars(select(Npc)):
            n.note = "NOTASEGRETA"
        db.commit()
        nid = db.scalar(select(Npc.id))
    sue = next(n for n in client.get("/api/npcs", headers=master).json() if n["id"] == nid)
    assert sue["note"] == "NOTASEGRETA"
    lette = 0
    for path, metodi in app.openapi()["paths"].items():
        if "get" not in metodi or not path.startswith("/api/"):
            continue
        url = path.replace("{npc_id}", str(nid)).replace("{cid}", "1").replace("{tipo}", "npc")
        for pezzo in [x for x in url.split("/") if x.startswith("{")]:
            url = url.replace(pezzo, "1")
        risposta = client.get(url, headers=p1)
        lette += risposta.status_code == 200
        assert "NOTASEGRETA" not in risposta.text, url
    assert lette > 30
