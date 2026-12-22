"""D589, D590: le personalità di un PNG (app/personalita.py). Chi ne incontra una non sa delle altre; il corpo, le
statistiche e la memoria sono uno solo; alla rivelazione, PG per PG, nella mappa diventano una persona sola."""
import json

import pytest
from conftest import dai_abilita, login, tipo_legame
from sqlalchemy import select

from app import fonti_mondo, gruppi, organizzazioni, persone, sessioni, visione
from app import portatore as PT
from app import status_istanze as SI
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, Npc, PngIncontrato, Ricordo, Status, StatusIstanza, UsoAbilita, Visione

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
KELVIN, ERIC = 1, 2
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=5)), tipo="skill", mp=0, tiro_colpire=False)


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


@pytest.fixture
def robin(client, master) -> tuple[int, int]:
    """Robin Rassolf, che ha il corpo, e Diapason."""
    from app import risorse
    with SessionLocal() as db:
        n = Npc(name="Robin Rassolf", level=3)
        db.add(n)
        db.flush()
        risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=400)
        db.commit()
        rid = n.id
    out = _ok(client.post(f"/api/png/schede/{rid}/personalita", headers=master, json={"nome": "Diapason"}), 201)
    return rid, out["npc"]["id"]


def _scena(client, master, npc):
    return _ok(client.put(f"/api/png/schede/{npc}/in-scena", headers=master))


def _scontro(client, master, npc, pg=(KELVIN, ERIC)):
    return _ok(client.post("/api/scontri", headers=master, json={
        "pg_ids": list(pg), "png": [{"id": npc, "lato": "nemici"}]}))


def _gesto(client, h, chi, abilita, bersagli, atteso=200):
    return _ok(client.post("/api/gesto", headers=h, json={
        "chi": chi, "abilita": abilita, "bersagli": bersagli, "modo": "applica"}), atteso)


def _mappa(client, h, pg=None):
    return _ok(client.get("/api/legami" + (f"?char_id={pg}" if pg else ""), headers=h))


def _png(m):
    return {n["key"]: n["nome"] for n in m["nodi"] if n["tipo"] == "png"}


def _sa(client, master, npc, pg, ids, atteso=200):
    return _ok(client.put(f"/api/png/schede/{npc}/identita", headers=master, json={"pg_id": pg, "npc_ids": ids}), atteso)


def _incontrati(pg):
    with SessionLocal() as db:
        return set(db.scalars(select(PngIncontrato.npc_id).where(PngIncontrato.pg_id == pg)))


# ---------------------------------------------------------------- il corpo è uno

def test_d590_il_corpo_e_uno_e_l_identita_no(client, master, robin):
    rid, did = robin
    _ok(client.patch(f"/api/npcs/{did}", headers=master, json={"level": 12, "role": "palmo della mano"}))
    npcs = {n["id"]: n for n in _ok(client.get("/api/npcs", headers=master))}
    assert (npcs[rid]["level"], npcs[did]["level"]) == (12, 12)
    assert (npcs[rid]["role"], npcs[did]["role"]) == ("", "palmo della mano")
    assert [x["nome"] for x in npcs[did]["personalita"]["tutte"]] == ["Robin Rassolf", "Diapason"]
    with SessionLocal() as db:
        st = db.scalars(select(Status)).first().voce_id
    with SessionLocal() as db:
        diapason = db.get(Npc, did)
        db.add(StatusIstanza(portatore_id=diapason.portatore_id, status_id=st, stack=1))
        db.commit()
        assert [r.status_id for r in SI._righe(db, db.get(Npc, rid))] == [st]
        assert db.scalar(select(StatusIstanza).where(StatusIstanza.portatore_id == diapason.portatore_id)) is None


def test_d590_una_persona_non_ha_due_volte_lo_stesso_nome_ne_catene(client, master, robin, altro_png):
    rid, did = robin
    _ok(client.post(f"/api/png/schede/{did}/personalita", headers=master, json={"nome": "Robin Rassolf"}), 409)
    _ok(client.post(f"/api/png/schede/{altro_png}/personalita", headers=master, json={"npc_id": rid}), 409)
    _ok(client.post(f"/api/png/schede/{rid}/personalita", headers=master, json={"npc_id": did}), 409)
    _ok(client.post(f"/api/png/schede/{rid}/personalita", headers=master, json={}), 422)
    terza = _ok(client.post(f"/api/png/schede/{did}/personalita", headers=master, json={"npc_id": altro_png}), 201)
    assert terza["npc"]["personalita"]["corpo"]["id"] == rid  # sempre sul corpo, mai una catena


@pytest.fixture
def altro_png() -> int:
    with SessionLocal() as db:
        n = Npc(name="Il Conte", level=9)
        db.add(n)
        db.commit()
        return n.id


def test_d589_unire_e_separare_ridanno_a_ognuno_il_suo(client, master, robin, altro_png):
    rid, _ = robin
    out = _ok(client.post(f"/api/png/schede/{rid}/personalita", headers=master, json={"npc_id": altro_png}), 201)
    assert out["npc"]["level"] == 3 and len(out["npc"]["personalita"]["tutte"]) == 3
    _scena(client, master, altro_png)
    _sa(client, master, rid, KELVIN, [rid, altro_png])
    out = _ok(client.delete(f"/api/png/schede/{altro_png}/personalita", headers=master))
    assert out["npc"]["level"] == 9 and out["npc"]["personalita"] is None
    with SessionLocal() as db:
        assert db.get(Npc, rid).in_scena_id is None
        assert db.scalar(select(Visione).where(Visione.di_identita_id == altro_png)) is None
    _ok(client.delete(f"/api/png/schede/{rid}/personalita", headers=master), 409)


def test_d590_unire_e_separare_nello_scontro_no(client, master, robin, altro_png):
    rid, did = robin
    _scontro(client, master, rid)
    _ok(client.post(f"/api/png/schede/{rid}/personalita", headers=master, json={"npc_id": altro_png}), 409)
    _ok(client.delete(f"/api/png/schede/{did}/personalita", headers=master), 409)


# ---------------------------------------------------------------- chi si incontra

def test_d590_nello_scontro_si_incontra_la_personalita_in_scena(client, master, robin):
    rid, did = robin
    p1 = login(client, "giocatore1")
    s = _scontro(client, master, did)
    assert _incontrati(KELVIN) == {did}
    b = _ok(client.get("/api/scontri/attivo", headers=p1))["scontro"]
    testo = json.dumps(b, ensure_ascii=False)
    assert "Diapason" in testo and "Robin" not in testo
    cb = next(c for c in b["state"]["combattenti"].values() if c["nome"] == "Diapason")
    assert cb["rif"] == f"npc:{did}" and cb["portatore"] == {"npc_id": did} and "volto" not in cb
    # le ferite sono del corpo
    with SessionLocal() as db:
        assert PT.volto(db.get(Npc, rid)).id == did
    _ok(client.post(f"/api/scontri/{s['id']}/aggiungi", headers=master, json={
        "version": s["version"], "png": [{"id": rid, "lato": "nemici"}]}), 422)  # il corpo è già in campo


def test_d590_cambiare_personalita_a_meta_scontro(client, master, robin):
    """Chi c'era ha incontrato tutte e due, e il registro di prima nomina chi si vedeva allora."""
    rid, did = robin
    p1 = login(client, "giocatore1")
    s = _scontro(client, master, rid)
    _scena(client, master, did)
    s = _ok(client.get("/api/scontri/attivo", headers=p1))["scontro"]
    nomi = [c["nome"] for c in s["state"]["combattenti"].values()]
    assert "Diapason" in nomi and "Robin Rassolf" not in nomi
    s = _ok(client.post(f"/api/scontri/{s['id']}/fine-turno", headers=master, json={"version": s["version"]}))
    assert _incontrati(KELVIN) == {rid, did}
    _ok(client.post(f"/api/scontri/{s['id']}/chiudi", headers=master, json={"version": s["version"]}))
    r = _ok(client.get(f"/api/ricordi?tipo=pg&id={KELVIN}", headers=p1))
    assert {(x["su"]["id"], x["nome"]) for x in r if x["su"]["tipo"] == "npc"} == {
        (rid, "Robin Rassolf"), (did, "Diapason")}


def test_d590_il_giocatore_ha_davanti_solo_chi_e_in_scena(client, master, robin):
    rid, did = robin
    p1 = login(client, "giocatore1")
    k = dai_abilita(client, master, KELVIN, "Fendente di prova", COLPO)["chiave"]
    io = {"tipo": "pg", "id": KELVIN}
    visti = {b["id"]: b["nome"] for b in _ok(client.get("/api/gesto/entita", headers=p1))["bersagli"]
             if b["tipo"] == "npc"}
    assert visti.get(rid) == "Robin Rassolf" and did not in visti
    assert "PNG non trovato" in json.dumps(_gesto(client, p1, io, k, [{"tipo": "npc", "id": did}], 404))
    _scena(client, master, did)
    r = _gesto(client, p1, io, k, [{"tipo": "npc", "id": did}])
    assert "Diapason" in json.dumps(r, ensure_ascii=False) and "Robin" not in json.dumps(r, ensure_ascii=False)
    assert _incontrati(KELVIN) == {did}
    with SessionLocal() as db:
        u = db.scalars(select(UsoAbilita).order_by(UsoAbilita.id.desc())).first()
        assert u.bersagli == [{"npc_id": rid, "volto_id": did}]
        kelvin, d, r_ = db.get(Character, KELVIN), db.get(Npc, did), db.get(Npc, rid)
        assert db.scalar(select(Ricordo).where(Ricordo.portatore_id == kelvin.portatore_id,
                                               Ricordo.di_portatore_id == d.portatore_id)) is not None
        assert db.scalar(select(Ricordo).where(Ricordo.di_portatore_id == r_.portatore_id)) is None
        # il corpo ricorda chi ha incontrato, qualunque nome portasse
        assert db.scalar(select(Ricordo).where(Ricordo.portatore_id == r_.portatore_id,
                                               Ricordo.di_portatore_id == kelvin.portatore_id)) is not None
    # la cronaca resta con chi si aveva davanti, anche quando torna in scena Robin
    _scena(client, master, rid)
    with SessionLocal() as db:
        n = sessioni.corrente(db)
    gesti = _ok(client.get(f"/api/calendario/sessioni/{n}/racconto?pg_id={KELVIN}", headers=p1))["gesti"]
    assert gesti[-1]["bersagli"] == ["Diapason"] and "Robin" not in json.dumps(gesti, ensure_ascii=False)
    ricordi = _ok(client.get(f"/api/ricordi?tipo=pg&id={KELVIN}", headers=p1))
    assert {x["nome"] for x in ricordi if x["su"] == {"tipo": "npc", "id": did}} == {"Diapason"}


def test_d590_il_gesto_del_master_mette_in_scena(client, master, robin):
    rid, did = robin
    k = dai_abilita(client, master, KELVIN, "Fendente di prova", COLPO)["chiave"]
    _ok(client.post("/api/gesto", headers=master, json={"chi": {"tipo": "pg", "id": KELVIN}, "abilita": k,
                                                        "bersagli": [{"tipo": "npc", "id": did}], "modo": "stima"}))
    with SessionLocal() as db:
        assert db.get(Npc, rid).in_scena_id is None  # la stima non cambia nulla
    _gesto(client, master, {"tipo": "pg", "id": KELVIN}, k, [{"tipo": "npc", "id": did}])
    with SessionLocal() as db:
        assert db.get(Npc, rid).in_scena_id == did


# ---------------------------------------------------------------- la mappa e la rivelazione

def _presenta(client, master, npc, pg):
    _ok(client.post("/api/legami/incontri", headers=master, json={"npc_id": npc, "pg": [pg]}), 201)


def test_d590_due_persone_finche_non_lo_si_sa_e_poi_una_sola(client, master, robin, altro_png):
    rid, did = robin
    p1 = login(client, "giocatore1")
    for pg in (KELVIN, ERIC):
        for n in (rid, did, altro_png):
            _presenta(client, master, n, pg)
    tipo = tipo_legame("amicizia")
    for a in (rid, did):
        _ok(client.post("/api/legami", headers=p1, json={"char_id": KELVIN, "da": f"png:{a}", "a": f"png:{altro_png}",
                                                         "tipo_id": tipo}), 201)
    # il sospetto: il giocatore scrive da sé un legame fra le due, e il programma non commenta
    _ok(client.post("/api/legami", headers=p1, json={"char_id": KELVIN, "da": f"png:{rid}", "a": f"png:{did}",
                                                     "tipo_id": tipo}), 201)
    m = _mappa(client, p1, KELVIN)
    assert _png(m) == {f"png:{rid}": "Robin Rassolf", f"png:{did}": "Diapason", f"png:{altro_png}": "Il Conte"}
    assert len(m["legami"]) == 3 and not any("personalita" in n for n in m["nodi"])

    _sa(client, master, rid, KELVIN, [rid, did])
    m = _mappa(client, p1, KELVIN)
    assert _png(m) == {f"png:{rid}": "Robin Rassolf / Diapason", f"png:{altro_png}": "Il Conte"}
    assert {(l["da"], l["a"]) for l in m["legami"]} == {(f"png:{rid}", f"png:{altro_png}")} and len(m["legami"]) == 2
    # gli altri ne vedono ancora due; nella mappa del Master i nodi restano distinti, con chi è chi
    assert {f"png:{rid}", f"png:{did}"} <= _png(_ok(client.get(f"/api/legami?come={ERIC}", headers=master))).keys()
    assert any(n.get("personalita") for n in _mappa(client, master)["nodi"])
    # lo ricorda; e ciò che ha scritto prima resta
    r = _ok(client.get(f"/api/ricordi?tipo=pg&id={KELVIN}", headers=p1))
    assert {x["testo"] for x in r} >= {"È la stessa persona di Diapason.", "È la stessa persona di Robin Rassolf."}
    # e si può tornare indietro
    _sa(client, master, rid, KELVIN, [])
    assert len(_png(_mappa(client, p1, KELVIN))) == 3
    _sa(client, master, rid, KELVIN, [rid], 409)
    _sa(client, master, rid, KELVIN, [rid, altro_png], 409)


def test_d590_rivelare_solo_una_personalita_non_unisce(client, master, robin):
    rid, did = robin
    _presenta(client, master, rid, KELVIN)
    _ok(client.put("/api/visione", headers=master, json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                                         "dato": {"tipo": "identita", "id": did}, "grado": 3}))
    p1 = login(client, "giocatore1")
    assert _png(_mappa(client, p1, KELVIN)) == {f"png:{rid}": "Robin Rassolf"}
    v = _ok(client.get("/api/visione/scelte", headers=master))["dati"]
    assert {d["id"] for d in v if d["tipo"] == "identita"} == {rid, did}


# ---------------------------------------------------------------- la visione, la memoria, le organizzazioni

def test_d590_ciò_che_si_sa_di_una_non_si_sa_dell_altra(client, master, robin):
    rid, did = robin
    with SessionLocal() as db:
        kelvin, r, d = db.get(Character, KELVIN), db.get(Npc, rid), db.get(Npc, did)
        visione.rivela(db, kelvin, d, "vita", visione.ESATTO)
        db.flush()
        assert visione.grado(db, kelvin, d, "vita") == visione.ESATTO
        assert visione.grado(db, kelvin, r, "vita") < visione.ESATTO
        # ciò che sa una lo sa anche l'altra: la memoria è del corpo
        visione.rivela(db, d, kelvin, "vita", visione.ESATTO)
        db.flush()
        assert visione.grado(db, r, kelvin, "vita") == visione.ESATTO
        assert visione.grado(db, r, d, "statistiche") == visione.INTERO  # è lui stesso


def test_d590_l_organizzazione_e_della_personalita_e_ciò_che_concede_del_corpo(client, master, robin):
    rid, did = robin
    with SessionLocal() as db:
        r, d, kelvin = db.get(Npc, rid), db.get(Npc, did), db.get(Character, KELVIN)
        g = gruppi.gruppo_di(db, kelvin)
        organizzazioni.entra(db, g, d, forza=True)
        db.flush()
        assert [m.name for m in organizzazioni.membri(db, g) if isinstance(m, Npc)] == ["Diapason"]
        assert r in gruppi.membri(db, g) and d not in gruppi.membri(db, g)  # viaggia il corpo
        assert organizzazioni.di(db, r) == []
        assert gruppi.insieme(db, kelvin, r, None)
        # del compagno si vede la vita; dell'altra personalità no
        assert visione.grado(db, kelvin, d, "vita") == visione.ESATTO
        assert visione.grado(db, kelvin, r, "vita") < visione.ESATTO
        assert fonti_mondo._chi_riceve(db, r) == [rid, did] and fonti_mondo._chi_riceve(db, d) == []


def test_d590_una_promozione_non_tocca_le_personalita(client, master, robin):
    """Le colonne verso `portatore` si leggono dallo schema: `volto_id` e `corpo_id` indicano un PNG, non un portatore."""
    assert not {c for _, c in persone._colonne_del_portatore()} & {"volto_id", "corpo_id", "in_scena_id"}
