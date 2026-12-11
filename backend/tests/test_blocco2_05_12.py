"""Le risposte dell'autore del 5 dicembre, blocco 2: i pezzi nuovi (D446–D448; revisione 0104). Un test per ogni punto.

- D446: la fusione sceglie parte per parte da quale fonte prendere (default il più favorevole; livello e rischio il
  più alto); solo valori delle fonti; due fonti di base, di più con una capacità concessa.
- D447: il grimorio insegna a creare un incantesimo: le parole del giocatore, la definizione del Master, lo slot; il
  «Grimorio Basilare» è Epico.
- D448: al X il giocatore propone la sua specializzazione a parole; il Master la contestualizza.
"""
import logging

from alembic import command
import pytest
from sqlalchemy import inspect, select

from app import config, regole
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Oggetto, PgAbilita, SlotGrimorio, Ticket, Voce
from migrations.runner import _config, prepara, verifica
from test_d401_d405 import _grimorio
from test_passo7a import cat, crea, sfera
from test_passo7b import BONUS, concessa_nuova, dai, nuova
from test_passo7d import R, chiedi, contesto, decidi

VIS = M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False, mp=0)
IGNIS = M(EFF("danno", F("fissa", tipo="Ignis", min=5)), EFF("cura", F("fissa", min=3), lato="se"), mp=0)


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _bozza(client, h, fonti=(), atteso=200, visti=(), **scelte):
    return _ok(client.post("/api/improvvisati/bozza", json={"pg_id": 1, "fonti": list(fonti), "visti": list(visti),
                                                            "scelte": scelte}, headers=h), atteso)


def _incanto(client, master, nome, sfere, mech, livello, rischio=0) -> int:
    c = cat(client, master)
    aid = crea(client, master, tipo="incantesimo", nome=nome, mech={**mech, "rischio": rischio},
               sfere=[sfera(c, s) for s in sfere], livello_lancio=livello)["id"]
    dai(client, master, aid)
    return aid


# ================================================================ D446: la fusione parte per parte

def test_d446_ogni_parte_parte_dalla_piu_favorevole_e_si_sceglie_fra_le_fonti(client, master, p1):
    c = cat(client, master)
    a = _incanto(client, master, "Saetta di forza", ["Vis"], VIS, 2, rischio=5)
    b = _incanto(client, master, "Fiamma che cura", ["Ignis"], IGNIS, 4, rischio=20)
    d = _bozza(client, p1, [a, b])
    parti = {x["chiave"]: x for x in d["parti"]}
    assert {"sfere", "livello", "rischio", "colpire", "azione", "durata", "effetto:danno", "bersaglio:danno",
            "effetto:cura", "bersaglio:cura"} <= set(parti)
    # i valori di partenza: le sfere e gli effetti dello stesso tipo uniti, il livello e il rischio più alti, colpisce
    # sempre se una fonte colpisce sempre
    assert parti["sfere"]["default"] == "tutte" and d["sfere"] == [sfera(c, "Vis"), sfera(c, "Ignis")]
    assert (parti["livello"]["default"], d["livello_lancio"]) == (1, 4)
    assert (parti["rischio"]["default"], d["mech"]["rischio"]) == (1, 20)
    assert (parti["colpire"]["default"], d["mech"]["tiro_colpire"]) == (0, False)
    assert parti["effetto:danno"]["default"] == "tutte" and len(d["mech"]["effetti"]) == 3
    assert [o["valore"] for o in parti["effetto:cura"]["opzioni"]] == [1]  # solo la fonte che ce l'ha
    assert d["fonti_massime"] == 2 and [s["nome"] for s in d["sorgenti"]] == ["Saetta di forza", "Fiamma che cura"]
    # il giocatore sceglie da quale fonte prendere ogni parte
    d = _bozza(client, p1, [a, b], livello=0, rischio=0, sfere=1, colpire=1, **{"effetto:danno": 0})
    assert (d["livello_lancio"], d["mech"]["rischio"], d["sfere"], d["mech"]["tiro_colpire"]) == (2, 5, [sfera(c, "Ignis")], True)
    danni = [e for e in d["mech"]["effetti"] if e["azione"]["op"] == "danno"]
    assert len(danni) == 1 and danni[0]["formula"]["min"] == 10
    assert d["scelte"]["livello"] == 0 and next(x for x in d["parti"] if x["chiave"] == "livello")["scelta"] == 0
    # solo i valori delle fonti: una parte che non c'è, una fonte che non ha la parte, «tutte» dove non si unisce
    assert "non ha la parte" in _bozza(client, p1, [a, b], 422, colore=0)["detail"]
    assert "valori delle fonti" in _bozza(client, p1, [a, b], 422, livello=5)["detail"]
    assert "valori delle fonti" in _bozza(client, p1, [a, b], 422, **{"effetto:cura": 0})["detail"]
    assert "valori delle fonti" in _bozza(client, p1, [a, b], 422, livello="tutte")["detail"]


def test_d446_due_fonti_di_base_di_piu_con_una_capacita(client, master, p1):
    ids = [_incanto(client, master, n, ["Vis"], VIS, 1) for n in ("Uno", "Due", "Tre")]
    assert "al massimo 2" in _bozza(client, p1, ids, 422)["detail"]
    _ok(client.put("/api/regole/fusione_fonti_base", json={"valore": 3}, headers=master))  # la regola è un dato
    assert _bozza(client, p1, ids)["fonti_massime"] == 3
    _ok(client.put("/api/regole/fusione_fonti_base", json={"valore": 2}, headers=master))
    # la capacità concessa da una fonte (una passiva con il flag), senza valore: nessun limite oltre il tetto tecnico
    aid = nuova(client, master, "passiva", "Mente che intreccia", flags=["fusione_ampia"])
    dai(client, master, aid)
    assert _bozza(client, p1, ids)["fonti_massime"] == 20
    # con un numero scritto nel flag, quel numero
    with SessionLocal() as db:
        from app import catalogo
        catalogo.imposta_flag(db, db.get(Voce, aid), "fusione_ampia", 3)
        db.commit()
    assert _bozza(client, p1, ids)["fonti_massime"] == 3


# ================================================================ D447: il grimorio insegna

def _definizione_del_master(c) -> dict:
    """Le sfere, il livello e ciò che fa: costo e ricarica non li scrive (vengono dalla regola)."""
    return {"sfere": [{"sfera_id": sfera(c, "Vis")}], "livello_lancio": 2,
            "mech": {"v": 1, "tipo": "incantesimo", "tiro_colpire": False,
                     "effetti": [EFF("danno", F("fissa", tipo="Vis", min=10))]}}


def test_d447_dalle_parole_del_giocatore_il_master_fa_un_incantesimo_nel_grimorio(client, master, p1):
    c = cat(client, master)
    g = _grimorio(client, master)
    with SessionLocal() as db:
        gid = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Grimorio Basilare"))
        assert db.get(Oggetto, gid).rarita == "epico"  # si trova difficilmente: una rarità alta
    corpo = {"pg_id": 1, "oggetto_istanza_id": g, "descrizione": "Una lama di vento che taglia le corde",
             "nome": "Lama di vento"}
    t = _ok(client.post("/api/improvvisati/grimorio", json=corpo, headers=p1), 201)
    assert t["decisione_tipo"] == "incantesimo" and t["autore_tipo"] == "giocatore"
    with SessionLocal() as db:
        tk = db.get(Ticket, t["id"])
        assert tk.contenuto["sfere"] == [] and tk.contenuto["oggetto_istanza_id"] == g and tk.contenuto["mech"] is None
    k = contesto(client, master, t["id"])
    assert k["grimorio"] is True and k["sfere"] and ["Le parole del giocatore", corpo["descrizione"]] in k["righe"]
    gr = _ok(client.get("/api/improvvisati/pg/1", headers=p1))["grimori"][0]
    assert (gr["liberi"], gr["in_attesa"]) == (1, 1)
    # così com'è non si accetta: la definizione la scrive il Master
    assert "chiede la definizione" in decidi(client, master, t["id"], "accettata", 422)["detail"]
    finale = {**tk.contenuto, **_definizione_del_master(c), "nome": "Lama di vento"}
    out = decidi(client, master, t["id"], "accettata_modificata", contenuto=finale)["esito"]["risultato"]
    assert out["grimorio"] == g
    with SessionLocal() as db:
        ist = db.get(PgAbilita, out["istanza_id"])
        assert (ist.grado, float(ist.pct)) == (1, 1.0)
        slot = db.scalars(select(SlotGrimorio).where(SlotGrimorio.oggetto_istanza_id == g)).one()
        assert slot.abilita_id == out["abilita_id"] and slot.uso_id is None
        from app import abilita as AB
        a = AB.per_id(db, out["abilita_id"])
        assert a.costo_dalla_regola and a.ricarica_dalla_regola  # costo e ricarica non scritti: dalla regola (D427)
    # le parole senza un grimorio con slot liberi non diventano una richiesta
    _ok(client.post("/api/improvvisati/grimorio", json={**corpo, "nome": "Seconda"}, headers=p1), 201)
    r = _ok(client.post("/api/improvvisati/grimorio", json={**corpo, "nome": "Terza"}, headers=p1), 422)
    assert "slot liberi" in r["detail"]
    g2 = _grimorio(client, master, pg_id=2)
    _ok(client.post("/api/improvvisati/grimorio", json={**corpo, "oggetto_istanza_id": g2}, headers=p1), 422)


def test_d447_la_rarita_e_un_dato_dell_oggetto(client, master):
    o = _ok(client.post("/api/catalogo/oggetti", json={"nome": "Tomo raro", "rarita": "raro"}, headers=master), 201)
    voce = next(x for x in o["oggetti"] if x["nome"] == "Tomo raro") if "oggetti" in o else None
    with SessionLocal() as db:
        oid = db.scalar(select(Voce.id).where(Voce.nome == "Tomo raro"))
        assert db.get(Oggetto, oid).rarita == "raro"
    assert voce is None or voce["rarita"] == "raro"
    assert "non è una rarità" in _ok(client.patch(f"/api/catalogo/oggetti/{oid}", json={"rarita": "boh"},
                                                  headers=master), 422)["detail"]


# ================================================================ D448: la specializzazione proposta dal giocatore

def test_d448_al_x_il_giocatore_propone_la_specializzazione_e_il_master_la_contestualizza(client, master, p1):
    aid = nuova(client, master, "skill", "Lancia")
    iid = dai(client, master, aid, grado=10)["id"]
    with SessionLocal() as db:  # la richiesta nata da sola al X: il Master la rifiuta (resta da definire)
        aperta = db.scalar(select(Ticket).where(Ticket.decisione_tipo == "specializzazione",
                                                Ticket.status.in_(("aperta", "in_esame"))))
    decidi(client, master, aperta.id, "rifiutata", motivazione="Prima la proposta del giocatore")
    o = _ok(client.get(f"{R}/opzioni/{iid}", headers=p1))
    assert o["specializzazione"]["puo"] is True and o["specializzazione"]["in_attesa"] is None
    t = chiedi(client, p1, "specializzazione", istanza_id=iid, proposta="Colpi che passano fra le maglie")
    assert t["autore_tipo"] == "giocatore" and t["contenuto"]["proposta"] == "Colpi che passano fra le maglie"
    k = contesto(client, master, t["id"])
    assert ["La proposta del giocatore", "Colpi che passano fra le maglie"] in k["righe"]
    assert _ok(client.get(f"{R}/opzioni/{iid}", headers=p1))["specializzazione"]["proposta"] == t["contenuto"]["proposta"]
    # il giocatore non sceglie l'abilità; il Master la contestualizza accettando con modifiche
    assert "a parole" in chiedi(client, p1, "specializzazione", 422, istanza_id=iid, proposta="x" * 5,
                                abilita_id=aid)["detail"]
    fatta = decidi(client, master, t["id"], "accettata_modificata",
                   contenuto={"istanza_id": iid, **concessa_nuova(iid, BONUS, nome="Fra le maglie")})
    r = fatta["esito"]["risultato"]
    assert r["ciclo"] == 1 and r["definizione_creata"] is True


# ================================================================ la revisione

@pytest.mark.revisione
def test_revisione_0104_avanti_e_indietro(client, master, caplog):
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0103")
    with engine.begin() as conn:
        assert "rarita" not in {c["name"] for c in inspect(conn).get_columns("oggetto")}
    assert any("rarità di" in m for m in caplog.messages)
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0103"
    assert verifica(engine) == []
    with SessionLocal() as db:
        gid = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Grimorio Basilare"))
        assert db.get(Oggetto, gid).rarita == "epico"
        assert regole.valore(db, regole.FUSIONE_FONTI_BASE) == 2
