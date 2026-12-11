"""Risorsa KI (decisa dal Master): KI max = 100 + KI×8, solo per i PG con la statistica avanzata KI.
Dal passo 4 il KI è una risorsa del catalogo come le altre: queste prove verificano che al tavolo sia rimasto uguale."""
from conftest import rettifica, id_classe, id_regno
from conftest import login
from test_api import kelvin_id

from app import rules


def char_id(client, h, name):
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == name)


def get(client, h, cid):
    return client.get(f"/api/characters/{cid}", headers=h).json()


def der(c, key):
    return next((d for d in c["derived"] if d["key"] == key), None)


def test_ki_max_corax(client, master):
    c = get(client, master, char_id(client, master, "Corax"))
    assert c["totals"]["KI"] == 729
    ki = der(c, "ki")
    assert ki["value"] == 5932 and ki["formula"] == "100 + KI×8" and ki["fmt"] == "int"
    assert c["resources"]["ki"] == 5932


def test_pg_without_ki_unchanged(client, master):
    for name in ("Kelvin", "Eric", "Deniel", "Connor", "Dante"):
        c = get(client, master, char_id(client, master, name))
        assert der(c, "ki") is None and der(c, "kiCombat") is None
        assert set(c["resources"]) == {"hp", "mp", "sp"}
    kid = kelvin_id(client, master)
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=master).json()
    assert "ki" not in r["resources"] and "KI" not in r["combat"]["log"][-1]
    # Un KI inviato a chi non ha la statistica è un errore
    r = client.patch(f"/api/characters/{kid}", json={"resources": {"hp": 1, "mp": 1, "sp": 1, "ki": 5}}, headers=master)
    assert r.status_code == 422 and "KI" in r.json()["detail"]


def test_ki_end_turn_regen(client, master):  # D225: le risorse a mano le rettifica il Master
    h = login(client, "giocatore3")
    cid = char_id(client, h, "Corax")
    c = get(client, h, cid)
    regen = der(c, "kiCombat")["value"]  # VIT 505 / 30 = 16,83: si salva esatto (D38), a schermo 17
    assert c["totals"]["VIT"] == 505 and rules.js_round(regen) == 17
    res = {**c["resources"], "ki": 5000}
    assert client.patch(f"/api/characters/{cid}", json={"resources": res}, headers=master).status_code == 200
    r = client.post(f"/api/characters/{cid}/combat/end-turn", headers=h).json()
    assert r["resources"]["ki"] == rules.clean(5000 + 505 / 30) and "KI +17" in r["combat"]["log"][-1]
    # Senza superare il massimo
    client.patch(f"/api/characters/{cid}", json={"resources": {**res, "ki": 5925}}, headers=master)
    r = client.post(f"/api/characters/{cid}/combat/end-turn", headers=h).json()
    assert r["resources"]["ki"] == 5932 and "KI +7" in r["combat"]["log"][-1]


def test_ki_patch_validation(client, master):  # D225: le risorse a mano le rettifica il Master
    h = login(client, "giocatore3")
    cid = char_id(client, h, "Corax")
    c = get(client, h, cid)
    r = client.patch(f"/api/characters/{cid}", json={"resources": {**c["resources"], "ki": 6000}}, headers=master)
    assert r.status_code == 422 and "KI oltre il massimo" in r.json()["detail"]
    r = client.patch(f"/api/characters/{cid}", json={"resources": {**c["resources"], "ki": -1}}, headers=master)
    assert r.status_code == 422
    # Senza ki nel corpo il KI salvato resta
    client.patch(f"/api/characters/{cid}", json={"resources": {**c["resources"], "ki": 100}}, headers=master)
    r = client.patch(f"/api/characters/{cid}", json={"resources": {"hp": 10, "mp": 10, "sp": 10}}, headers=master)
    assert r.status_code == 200 and r.json()["resources"] == {"hp": 10, "mp": 10, "sp": 10, "ki": 100}


def test_ki_death(client, master):  # D225: le risorse a mano le rettifica il Master
    h = login(client, "giocatore3")
    cid = char_id(client, h, "Corax")
    c = get(client, h, cid)
    client.patch(f"/api/characters/{cid}", json={"resources": {**c["resources"], "ki": 300}}, headers=master)
    r = client.post(f"/api/characters/{cid}/death", json={"respawn": "here", "hubris": False}, headers=master).json()
    assert r["resources"]["hp"] == 1 and r["resources"]["ki"] == 300
    r = client.post(f"/api/characters/{cid}/death", json={"respawn": "checkpoint", "hubris": False}, headers=master).json()
    # Passo 8 (D50, D57): due morti, −20% a ogni statistica, anche a quella del KI: il massimo scende da 5932 a 4765,6
    # e al checkpoint se ne riceve la metà (prima: 2966)
    assert r["resources"]["ki"] == 2383 and "KI 2.383" in r["combat"]["log"][-1]


def test_master_adds_and_removes_ki(client, master):
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    stats = c["stats"] + [{"code": "KI", "name": "KI", "kind": "avanzata", "iniziale": 5, "creazione": 0,
                           "investiti": 0, "levelup": 0, "altro": 0, "titoli": 0, "note": None}]
    r = client.patch(f"/api/characters/{kid}", json={"stats": stats}, headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["resources"]["ki"] == 140  # 100 + 5×8, parte dal massimo
    r = client.patch(f"/api/characters/{kid}", json={"stats": c["stats"]}, headers=master).json()
    assert "ki" not in r["resources"]


def test_ki_never_touched_is_at_max(client, master):
    """Chi ha il KI ma non ne ha mai avuto un valore salvato parte dal massimo (prima lo faceva `seed.migrate`)."""
    from app import risorse
    from app.db import SessionLocal
    from app.models import Character, PgRisorsa
    from sqlalchemy import select
    cid = char_id(client, master, "Corax")
    with SessionLocal() as db:
        corax = db.get(Character, cid)
        ki = risorse.per_codice(db, "ki")["id"]
        riga = db.scalar(select(PgRisorsa).where(PgRisorsa.pg_id == cid, PgRisorsa.risorsa_id == ki))
        riga.attuale = None
        for r in corax.righe_risorsa:
            if r.risorsa_id != ki:
                r.attuale = 10
        db.commit()
    assert get(client, master, cid)["resources"] == {"hp": 10, "mp": 10, "sp": 10, "ki": 5932}
    # e senza la riga è lo stesso: possiede il KI perché ha la statistica
    with SessionLocal() as db:
        db.delete(db.scalar(select(PgRisorsa).where(PgRisorsa.pg_id == cid, PgRisorsa.risorsa_id == ki)))
        db.commit()
    assert get(client, master, cid)["resources"]["ki"] == 5932
    # D225: un numero deciso al tavolo è una rettifica del Master (prima: «Spendi KI» della plancia)
    assert rettifica(client, master, cid, "KI", 5900)["character"]["resources"]["ki"] == 5900


def test_preview_gives_the_numbers_of_the_created_character(client, p1):
    """D486: con `classe_id` l'anteprima è il PG che nascerebbe (la classe data e la dotazione indossata, D485): le
    derivate coincidono con quelle del PG creato davvero. Senza classe resta la scheda nuda (level up)."""
    stats = [{"code": c, "iniziale": 10, "creazione": v} for c, v in (("STR", 10), ("DEX", 5), ("VIT", 5), ("INT", 0))]
    nuda = {x["key"]: x["value"] for x in client.post("/api/rules/preview", headers=p1, json={"stats": stats}).json()["derived"]}
    assert nuda["blocco"] == 0  # senza scudo
    assert nuda["difesa"] == rules.clean(15 / 10)  # VIT/10, nessuna armatura
    guerriero = id_classe("Guerriero")
    r = client.post("/api/rules/preview", headers=p1, json={"stats": stats, "classe_id": guerriero})
    assert r.status_code == 200, r.text
    d = {x["key"]: x["value"] for x in r.json()["derived"]}
    h = login(client, "giocatore2")
    body = {"name": "Prova", "classe_id": guerriero, "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
            "regno_id": id_regno("valeria")}
    c = client.post("/api/characters", json=body, headers=h).json()
    assert {x["key"]: x["value"] for x in c["derived"]} == d
    assert d["blocco"] > 0 and d["difesa"] > nuda["difesa"]
    # l'anteprima non lascia nulla: niente PG in più, e la si può ripetere con gli stessi numeri
    assert client.post("/api/rules/preview", headers=p1, json={"stats": stats, "classe_id": guerriero}).json()["derived"] == r.json()["derived"]
    assert not [x for x in client.get("/api/characters", headers=p1).json() if x["name"] == "Anteprima"]
    assert client.post("/api/rules/preview", headers=p1, json={"stats": stats, "classe_id": 999999}).status_code == 422


def test_correct_ki(client, master):
    """D225 (prima: «Spendi KI» della plancia, con «KI insufficienti»): la rettifica del Master porta il KI al valore
    deciso, mai oltre il massimo; chi non possiede il KI non lo riceve così."""
    cid = char_id(client, master, "Corax")
    assert rettifica(client, master, cid, "KI", 5000)["character"]["resources"]["ki"] == 5000
    assert rettifica(client, master, cid, "KI", 99999)["character"]["resources"]["ki"] == 5932
    kid = char_id(client, master, "Kelvin")
    assert "non possiede questa risorsa" in rettifica(client, master, kid, "KI", 1, atteso=422)["detail"]
    rettifica(client, login(client, "giocatore3"), cid, "KI", 1, atteso=403)