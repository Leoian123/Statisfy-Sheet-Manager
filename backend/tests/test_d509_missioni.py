"""D509: le missioni dopo il tavolo simulato del 7 dicembre (revisione 0123).
- L'EXP del finale (in % di un livello) arriva da sola alla chiusura, intera a ogni PG che incassa, con il level up,
  la riga nel registro della plancia e la riga di ricompensa con la missione (le novità: «dalla missione …»).
- La missione offerta a un PG da parte di un PNG: fra le Offerte del giocatore, «Accetta» come «Me la prendo» (D280),
  «Rifiuta» la toglie e il Master vede il rifiuto; il Master la offre di nuovo.
- Gli obiettivi aperti alla chiusura: non fatti, fatti, o in una missione nuova.
- La revisione 0123 avanti e indietro."""
from alembic import command
from alembic.script import ScriptDirectory
import pytest
from sqlalchemy import inspect, select

from app import config, regole, rules
from app.db import SessionLocal, engine
from app.models import Character, Ricompensa
from conftest import id_gruppo, login
from migrations.runner import _config, prepara, verifica
from test_missioni import ERIC, KELVIN, M, _ok, apri, chiudi, crea, dettaglio, finale, obiettivo, part, spunta


def _imposta(pid: int, livello: int, exp_pct: float) -> None:
    with SessionLocal() as db:
        c = db.get(Character, pid)
        c.level, c.exp_pct = livello, exp_pct
        db.commit()


def _stato(pid: int) -> tuple[int, float]:
    with SessionLocal() as db:
        c = db.get(Character, pid)
        return c.level, rules.num(c.exp_pct)


def _png(client, master, nome="Piero") -> int:
    return _ok(client.post("/api/npcs", json={"name": nome}, headers=master), 201)["id"]


# ---------------------------------------------------------------- l'EXP del finale

def test_l_exp_del_finale_e_un_dato_che_si_copia(client, master):
    m = crea(client, master, titolo="Il pane del re")
    f = finale(client, master, missione_id=m["id"], titolo="Il re è salvo", exp_pct=15)
    assert f["finali"][0]["exp_pct"] == 15
    fid = f["finali"][0]["id"]
    assert _ok(client.patch(f"{M}/finali/{fid}", json={"exp_pct": 40}, headers=master))["finali"][0]["exp_pct"] == 40
    d = apri(client, master, m["id"])
    assert part(d, d["partecipazione_id"])["finali"][0]["exp_pct"] == 40  # copiata nella partecipazione
    assert _ok(client.patch(f"{M}/finali/{fid}", json={"exp_pct": 0}, headers=master))["finali"][0]["exp_pct"] is None
    _ok(client.patch(f"{M}/finali/{fid}", json={"exp_pct": -1}, headers=master), 422)


def test_l_exp_arriva_intera_a_ogni_pg_con_il_level_up(client, master, p1):
    _imposta(KELVIN, 3, 40)
    _imposta(ERIC, 5, 90)
    m = crea(client, master, titolo="La bestia del guado")
    finale(client, master, missione_id=m["id"], titolo="Abbattuta", exp_pct=75)
    gid = id_gruppo()
    d = apri(client, master, m["id"], tipo="gruppo", tid=gid)
    pid = d["partecipazione_id"]
    pg_del_gruppo = [x["id"] for x in part(d, pid)["membri_apertura"] if x["tipo"] == "pg"]
    assert {KELVIN, ERIC} <= set(pg_del_gruppo)
    _ok(client.get("/api/novita", params={"pg_id": KELVIN}, headers=p1))  # l'istantanea di partenza
    with SessionLocal() as db:
        atteso = {k: rules.gain_exp(lv, e, 75, regole.exp(db)) for k, (lv, e) in ((KELVIN, (3, 40)), (ERIC, (5, 90)))}
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"])
    exp = {x["pg"]["id"]: x for x in r["exp"]}
    assert set(exp) == set(pg_del_gruppo)  # intera a ognuno, non divisa
    for k in (KELVIN, ERIC):
        assert exp[k]["pct"] == 75
        assert _stato(k) == (atteso[k]["level"], atteso[k]["exp_pct"])
    assert exp[ERIC]["saliti"] == 1 and "LEVEL UP" in exp[ERIC]["riga"]
    assert part(r, pid)["resoconto"]["exp"][0]["pct"] == 75
    with SessionLocal() as db:
        righe = list(db.scalars(select(Ricompensa).where(Ricompensa.partecipazione_id == pid)))
        assert {x.pg_id for x in righe} == set(pg_del_gruppo) and all(x.exp_pct == 75 for x in righe)
        log = " ".join(str(x) for x in (db.get(Character, KELVIN).combat or {}).get("log") or [])
    assert "Missione «La bestia del guado» chiusa con «Abbattuta»: +75% EXP." in log
    nov = _ok(client.get("/api/novita", params={"pg_id": KELVIN}, headers=p1))["novita"]
    testo = next(n for n in nov if n["sezione"] == "exp")["testo"]
    assert "dalla missione «La bestia del guado»" in testo, testo


def test_l_exp_scelta_alla_chiusura_vince_su_quella_del_finale(client, master):
    _imposta(KELVIN, 3, 0)
    m = crea(client, master, titolo="Una consegna")
    finale(client, master, missione_id=m["id"], titolo="Consegnata", exp_pct=50)
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"], exp_pct=0)
    assert r["exp"] == [] and _stato(KELVIN) == (3, 0)


# ---------------------------------------------------------------- la missione offerta da un PNG

def test_l_offerta_da_un_png_accettata(client, master, p1):
    piero = _png(client, master)
    m = crea(client, master, titolo="Il lavoro di Piero")
    finale(client, master, missione_id=m["id"], titolo="Fatto")
    # prima dell'offerta Kelvin non la conosce
    assert m["id"] not in [x["id"] for x in _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))["missioni"]]
    out = _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": piero,
                                                               "nota": "Ti pago bene"}, headers=master), 201)
    oid = out["offerta_png_id"]
    assert [(o["id"], o["stato"], o["da"]["nome"]) for o in out["offerte_png"]] == [(oid, "aperta", "Piero")]
    # due volte no
    _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": piero}, headers=master), 409)
    vista = _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))
    o = next(x for x in vista["offerte_png"] if x["id"] == oid)
    assert o["missione"]["titolo"] == "Il lavoro di Piero" and o["da"] == {**o["da"], "tipo": "npc", "id": piero}
    assert o["nota"] == "Ti pago bene"
    assert m["id"] in [x["id"] for x in vista["missioni"]]  # finché è aperta la conosce
    # solo il suo giocatore la decide
    _ok(client.post(f"{M}/offerte-png/{oid}", json={"esito": "accetta"}, headers=login(client, "giocatore2")), 404)
    _ok(client.post(f"{M}/offerte-png/{oid}", json={"esito": "ritira"}, headers=p1), 404)  # ritira solo il Master
    r = _ok(client.post(f"{M}/offerte-png/{oid}", json={"esito": "accetta"}, headers=p1))
    assert r["stato"] == "accettata" and r["partecipazione_id"]
    p = part(dettaglio(client, master, m["id"]), r["partecipazione_id"])
    assert p["titolare"]["id"] == KELVIN and p["stato"] == "aperta"
    assert _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))["offerte_png"] == []
    _ok(client.post(f"{M}/offerte-png/{oid}", json={"esito": "rifiuta"}, headers=p1), 409)  # già decisa
    # con la missione in corso non si offre di nuovo
    _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": piero}, headers=master), 409)


def test_l_offerta_rifiutata_la_vede_il_master_e_la_rioffre(client, master, p1):
    piero = _png(client, master)
    m = crea(client, master, titolo="La cantina di Piero")
    oid = _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": piero},
                          headers=master), 201)["offerta_png_id"]
    assert _ok(client.post(f"{M}/offerte-png/{oid}", json={"esito": "rifiuta"}, headers=p1))["stato"] == "rifiutata"
    vista = _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))
    assert vista["offerte_png"] == []
    # D525: resta conosciuta, ferma a com'era al rifiuto
    assert next(x for x in vista["missioni"] if x["id"] == m["id"])["ferma_al"] is not None
    mm = dettaglio(client, master, m["id"])
    assert [(o["id"], o["stato"]) for o in mm["offerte_png"]] == [(oid, "rifiutata")]
    # il Master la offre di nuovo: una riga nuova, la vecchia resta come storia
    nuova = _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": piero},
                            headers=master), 201)
    assert [o["stato"] for o in nuova["offerte_png"]] == ["aperta", "rifiutata"]
    assert len(_ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))["offerte_png"]) == 1
    # il Master la ritira
    nid = nuova["offerta_png_id"]
    assert _ok(client.post(f"{M}/offerte-png/{nid}", json={"esito": "ritira"}, headers=master))["stato"] == "ritirata"
    assert _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))["offerte_png"] == []


def test_l_offerta_accettata_per_il_gruppo_segue_le_regole_di_me_la_prendo(client, master, p1, p2):
    piero = _png(client, master)
    m = crea(client, master, titolo="La scorta di Piero")
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    oid = _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": piero},
                          headers=master), 201)["offerta_png_id"]
    r = client.post(f"{M}/offerte-png/{oid}", json={"esito": "accetta", "per_gruppo": True}, headers=p1)
    assert r.status_code == 409 and "Eric" in r.json()["detail"]  # D278: per il gruppo decide il capogruppo
    assert _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))["offerte_png"][0]["stato"] == "aperta"
    r = _ok(client.post(f"{M}/offerte-png/{oid}", json={"esito": "accetta"}, headers=p1))  # per sé sì
    assert r["stato"] == "accettata"


def test_l_offerta_non_valida(client, master, p1):
    m = crea(client, master, titolo="Nessuno")
    _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": 9999, "da_npc_id": _png(client, master)},
                    headers=master), 422)
    _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": 9999}, headers=master), 422)
    _ok(client.post(f"{M}/{m['id']}/offerte-png", json={"a_pg_id": KELVIN, "da_npc_id": 1}, headers=p1), 403)
    _ok(client.post(f"{M}/offerte-png/9999", json={"esito": "accetta"}, headers=p1), 404)


# ---------------------------------------------------------------- gli obiettivi aperti alla chiusura

def _con_tre_obiettivi(client, master, titolo):
    m = crea(client, master, titolo=titolo, rarita="raro", livello_consigliato=4)
    for t in ("Trovare il pane", "Fermare Merrow", "Salvare la catenella", "Parlare con il re"):
        obiettivo(client, master, missione_id=m["id"], testo=t)
    finale(client, master, missione_id=m["id"], titolo="Il re è salvo")
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    p = part(d, pid)
    return m, pid, [o["id"] for o in p["obiettivi"]], p["finali"][0]["id"]


def test_gli_obiettivi_aperti_alla_chiusura(client, master, p1):
    m, pid, (o1, o2, o3, o4), fid = _con_tre_obiettivi(client, master, "Il pane del re")
    spunta(client, master, o1)
    r = chiudi(client, master, pid, fid, obiettivi_aperti=[
        {"obiettivo_id": o2, "esito": "fatto"}, {"obiettivo_id": o3, "esito": "nuova"}])  # o4 non detto: non fatto
    p = part(r, pid)
    spunte = {o["id"]: o["spuntato"] for o in p["obiettivi"]}
    assert spunte == {o1: True, o2: True, o3: False, o4: False}
    res = p["resoconto"]
    assert set(res["obiettivi_fatti"]) == {o1, o2}
    nuova = r["nuova"]
    assert [(x["id"], x["esito"]) for x in res["obiettivi_aperti"]] == [(o2, "fatto"), (o3, "nuova"), (o4, "non_fatto")]
    assert res["obiettivi_aperti"][1]["missione_id"] == nuova["id"]
    n = dettaglio(client, master, nuova["id"])
    assert n["titolo"] == "Il pane del re (seguito)" and n["rarita"] == "raro" and n["livello_consigliato"] == 4
    assert [o["testo"] for o in n["obiettivi"]] == ["Salvare la catenella"]
    # aperta subito per lo stesso titolare: Kelvin la vede in corso
    q = part(n, nuova["partecipazione_id"])
    assert q["titolare"]["id"] == KELVIN and [o["testo"] for o in q["obiettivi"]] == ["Salvare la catenella"]
    assert nuova["id"] in [x["id"] for x in _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))["missioni"]]


def test_la_missione_nuova_senza_aprirla_e_le_scelte_non_valide(client, master):
    m, pid, (o1, o2, o3, o4), fid = _con_tre_obiettivi(client, master, "Il pozzo")
    chiudi(client, master, pid, fid, atteso=422, obiettivi_aperti=[{"obiettivo_id": o1, "esito": "fatto"},
                                                                   {"obiettivo_id": o1, "esito": "nuova"}])
    chiudi(client, master, pid, fid, atteso=422, obiettivi_aperti=[{"obiettivo_id": 99999, "esito": "fatto"}])
    # un rifiuto non lascia nulla spuntato
    assert not any(o["spuntato"] for o in part(dettaglio(client, master, m["id"]), pid)["obiettivi"])
    r = chiudi(client, master, pid, fid, apri_nuova=False,
               obiettivi_aperti=[{"obiettivo_id": o, "esito": "nuova"} for o in (o1, o2)])
    assert r["nuova"]["partecipazione_id"] is None
    n = dettaglio(client, master, r["nuova"]["id"])
    assert [o["testo"] for o in n["obiettivi"]] == ["Trovare il pane", "Fermare Merrow"] and n["partecipazioni"] == []


def test_una_condizione_mandata_altrove_non_chiude_il_finale(client, master):
    m = crea(client, master, titolo="La condizione")
    obiettivo(client, master, missione_id=m["id"], testo="Serve")
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    oid = part(d, pid)["obiettivi"][0]["id"]
    f = finale(client, master, partecipazione_id=pid, titolo="Riuscita", condizioni=[oid])
    fid = next(x for x in part(f, pid)["finali"] if x["titolo"] == "Riuscita")["id"]
    chiudi(client, master, pid, fid, atteso=409, obiettivi_aperti=[{"obiettivo_id": oid, "esito": "nuova"}])
    r = chiudi(client, master, pid, fid, obiettivi_aperti=[{"obiettivo_id": oid, "esito": "fatto"}])
    assert part(r, pid)["stato"] == "chiusa"


# ---------------------------------------------------------------- la revisione 0123

@pytest.mark.revisione
def test_revisione_0123_avanti_e_indietro(client, master):
    rev = ScriptDirectory.from_config(_config()).get_revision("0123").module
    assert rev.revision == "0123"
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo and "sa.text(" not in testo
    m = crea(client, master, titolo="Con EXP")
    finale(client, master, missione_id=m["id"], titolo="Fatto", exp_pct=10)
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    with engine.connect() as conn:
        ins = inspect(conn)
        assert "missione_offerta_png" not in ins.get_table_names()
        assert "exp_pct" not in {c["name"] for c in ins.get_columns("missione_finale")}
        assert "partecipazione_id" not in {c["name"] for c in ins.get_columns("ricompensa")}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == rev.down_revision
    assert verifica(engine) == []
    # i finali restano (senza EXP), e gli id nuovi non riusano quelli di prima
    m2 = dettaglio(client, master, m["id"])
    assert [(f["titolo"], f["exp_pct"]) for f in m2["finali"]] == [("Fatto", None)]
    f2 = finale(client, master, missione_id=m["id"], titolo="Dopo", exp_pct=5)
    assert max(f["id"] for f in f2["finali"]) > m2["finali"][0]["id"]
