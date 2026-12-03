"""D234–D237: gli esemplari dell'incontro (app/incontri.py).
- D234: «Avvia» fa nascere un esemplare salvato per ogni creatura delle righe, con la sua vita; sono bersagli del gesto
  e della rettifica come ogni entità; la vita per riga e i suoi ± non ci sono più.
- D235: al tavolo solo gli esemplari di un incontro in corso; sospeso → lasciano la lista e tornano con le stesse
  ferite; chiuso → restano salvati come storia, mai più bersagli.
- D236: uno scontro aperto da un incontro avviato usa i suoi esemplari, con le ferite: nessun doppione.
- D237: «Turno successivo» fa passare 6 secondi per i PG del gruppo e gli esemplari, con il tempo che passa."""
from sqlalchemy import func, select

from conftest import rettifica
from test_forge import save
from test_gesto import COLPO, chiave, gesto

from app.db import SessionLocal
from app.models import CreaturaIstanza

MX = (40 + 110 * 20) * 216  # la vita di un Lupo grigio Leggendario di livello 110 (la scala, come nello scontro)


def _incontro(client, master, party=(1,), count=2) -> int:
    d = {"name": "Imboscata al guado", "place": "Guado", "env": "Foresta", "party": list(party), "level": 100,
         "creatures": [{"name": "Lupo grigio", "level": 110, "rarity": "Leggendario", "size": "Normale", "count": count}]}
    return save(client, master, "encounters", d).json()["entry"]["id"]


def _live(client, master, eid, action, atteso=200) -> dict:
    r = client.post(f"/api/forge/encounters/{eid}/live", json={"action": action}, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def _esemplari(client, master, eid) -> list[dict]:
    b = client.get("/api/forge/board", headers=master).json()
    return next((e["esemplari"] for e in b["encounters"] if e["id"] == eid), [])


def _al_tavolo(client, h) -> set[int]:
    return {x["id"] for x in client.get("/api/gesto/entita", headers=h).json()["bersagli"] if x["tipo"] == "creatura"}


def _quanti() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(CreaturaIstanza))


def test_d234_avvia_fa_nascere_un_esemplare_per_creatura(client, master):
    eid = _incontro(client, master, count=3)
    assert _esemplari(client, master, eid) == []  # prima dell'«Avvia» non ce ne sono
    msg = _live(client, master, eid, "start")["message"]
    assert "Lupo grigio A, Lupo grigio B, Lupo grigio C" in msg
    es = _esemplari(client, master, eid)
    assert [(x["nome"], x["hp"], x["hp_max"]) for x in es] == [(f"Lupo grigio {c}", MX, MX) for c in "ABC"]
    with SessionLocal() as db:
        assert {x.incontro_id for x in db.scalars(select(CreaturaIstanza))} == {eid}
    # bersagli del gesto e della rettifica come ogni entità
    a, b = es[0]["id"], es[1]["id"]
    assert {a, b} <= _al_tavolo(client, master)
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=[{"tipo": "creatura", "id": a}], modo="applica")
    rettifica(client, master, b, "HP", 100, tipo="creatura")
    es = _esemplari(client, master, eid)
    assert es[0]["hp"] < MX and es[1]["hp"] == 100 and es[2]["hp"] == MX
    # la vita per riga e i suoi ± non ci sono più
    r = client.post(f"/api/forge/encounters/{eid}/live", json={"action": "damage", "index": 0, "amount": 5},
                    headers=master)
    assert r.status_code == 422


def test_d235_sospeso_lascia_il_tavolo_chiuso_per_sempre(client, master):
    eid = _incontro(client, master)
    _live(client, master, eid, "start")
    a, b = (x["id"] for x in _esemplari(client, master, eid))
    rettifica(client, master, a, "HP", 321, tipo="creatura")
    _live(client, master, eid, "stop")
    assert not {a, b} & _al_tavolo(client, master)
    rettifica(client, master, a, "HP", 1, tipo="creatura", atteso=404)  # non è al tavolo
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    gesto(client, master, 404, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=[{"tipo": "creatura", "id": a}],
          modo="applica")
    n = _quanti()
    _live(client, master, eid, "start")  # alla ripresa tornano, con le stesse ferite, senza nascere di nuovo
    assert _quanti() == n and {a, b} <= _al_tavolo(client, master)
    assert [x["hp"] for x in _esemplari(client, master, eid)] == [321, MX]
    # un altro incontro avviato sospende questo
    altro = _incontro(client, master, count=1)
    _live(client, master, altro, "start")
    assert not {a, b} & _al_tavolo(client, master)
    _live(client, master, eid, "start")
    r = client.post(f"/api/forge/encounters/{eid}/close", json={"mode": "intera"}, headers=master)
    assert r.status_code == 200, r.text
    assert not {a, b} & _al_tavolo(client, master)
    rettifica(client, master, a, "HP", 1, tipo="creatura", atteso=404)
    with SessionLocal() as db:  # restano salvati come storia
        assert {x.id for x in db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.incontro_id == eid))} == {a, b}


def test_d236_lo_scontro_usa_gli_esemplari_dell_incontro(client, master):
    eid = _incontro(client, master)
    _live(client, master, eid, "start")
    a, b = (x["id"] for x in _esemplari(client, master, eid))
    rettifica(client, master, a, "HP", 500, tipo="creatura")
    n = _quanti()
    r = client.post("/api/scontri", json={"encounter_id": eid}, headers=master)
    assert r.status_code == 200, r.text
    sc = r.json()
    cs = [c for c in sc["state"]["combattenti"].values() if c.get("creatura_id")]
    assert sorted(c["creatura_id"] for c in cs) == [a, b] and _quanti() == n  # nessun doppione
    assert {c["creatura_id"]: c["hp"] for c in cs} == {a: 500, b: MX}  # con le ferite che hanno
    # aggiungere di nuovo lo stesso incontro non fa entrare doppioni
    r = client.post(f"/api/scontri/{sc['id']}/aggiungi", json={"version": sc["version"], "encounter_id": eid},
                    headers=master)
    assert r.status_code == 422 and _quanti() == n
    # ciò che succede nello scontro resta all'esemplare dell'incontro
    r = client.post(f"/api/scontri/{sc['id']}/chiudi", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    assert [x["hp"] for x in _esemplari(client, master, eid)] == [500, MX]
    assert {a, b} <= _al_tavolo(client, master)  # l'incontro è ancora in corso


def test_d236_uno_scontro_da_un_incontro_non_avviato_lo_avvia(client, master):
    eid = _incontro(client, master)
    r = client.post("/api/scontri", json={"encounter_id": eid}, headers=master)
    assert r.status_code == 200, r.text
    ids = sorted(c["creatura_id"] for c in r.json()["state"]["combattenti"].values() if c.get("creatura_id"))
    assert [x["id"] for x in _esemplari(client, master, eid)] == ids
    b = client.get("/api/forge/board", headers=master).json()
    assert b["active_encounter_id"] == eid


def test_d237_turno_successivo_fa_passare_6_secondi(client, master):
    eid = _incontro(client, master, party=(1,))
    _live(client, master, eid, "start")
    a, b = (x["id"] for x in _esemplari(client, master, eid))
    for tipo, pid in (("creatura", a), ("pg", 1)):
        r = client.post(f"/api/status/portatori/{tipo}/{pid}", json={"status": "Veleno", "durata_s": 60, "valore": 1},
                        headers=master)
        assert r.status_code == 201, r.text
    out = _live(client, master, eid, "next_turn")
    assert out["entry"]["data"]["live"]["turn"] == 2
    assert {(p["tipo"], p["id"]) for p in out["personaggi"]} == {("pg", 1), ("creatura", a), ("creatura", b)}
    veleno = lambda tipo, pid: next(s for s in client.get(f"/api/status/portatori/{tipo}/{pid}", headers=master)
                                    .json()["status"] if s["nome"] == "Veleno")
    assert veleno("creatura", a)["durata_s"] == 54 and veleno("pg", 1)["durata_s"] == 54
    da = next(p for p in out["personaggi"] if p["id"] == a and p["tipo"] == "creatura")
    assert da["scatti"] and da["scatti"][0]["nome"] == "Veleno"  # il danno a turno ha agito
    es = _esemplari(client, master, eid)
    assert es[0]["hp"] < MX and es[1]["hp"] == MX
    # con uno scontro aperto da questo incontro, i turni li conta lo scontro
    assert client.post("/api/scontri", json={"encounter_id": eid}, headers=master).status_code == 200
    _live(client, master, eid, "next_turn", atteso=409)


def test_d238_a_specimen_out_of_a_fight_has_the_numbers_of_its_level(client, master):
    """D238 (come D233): un esemplare non ha statistiche; fuori dallo scontro il gesto gli dà precisione, evasione e
    danno della scala del suo livello, e la vita resta la sua."""
    from app import rules
    eid = _incontro(client, master, count=1)
    _live(client, master, eid, "start")
    lupo = _esemplari(client, master, eid)[0]["id"]
    sc = rules.scala_del_livello(110)
    s = gesto(client, master, chi={"tipo": "creatura", "id": lupo}, abilita="Attacco",
              bersagli=[{"tipo": "pg", "id": 1, "lato": "nemico"}], modo="stima")
    assert s["colpire"] > 0 and s["max"] > 0
    from app.portatore_motore import carica
    with SessionLocal() as db:
        cb, _ = carica(db, db.get(CreaturaIstanza, lupo), cid="x")
        assert cb["stat"]["evasione"] == sc["stat_vals"]["evasione"] and cb["arma"] == sc["arma"]
        assert cb["hp_max"] == MX
