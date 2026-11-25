"""«Usa abilità» dalla plancia, senza scontro: costi, ricarica, bersagli (a voce, PG, creatura dell'incontro), permessi.
Dal passo 7c si usano solo le abilità del catalogo che il PG conosce (D59), indicate con l'id dell'istanza."""
from conftest import dai_abilita, login

from app.mech_templates import TEMPLATES

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}


def give(client, master, char_id, name, mech=None, grado=3, **extra):
    """Dà al PG un'abilità del catalogo con quella meccanica: ritorna l'id dell'istanza."""
    return dai_abilita(client, master, char_id, name, mech, grado=grado, **extra)["istanza_id"]


def test_list_and_preview_and_use_on_spoken_target(client, master):
    iid = give(client, master, 1, "Dardo", {**TPL[1], "cooldown": {"valore": 2, "unita": "turni"}})
    out = client.get("/api/characters/1/abilita", headers=master).json()
    abs_ = out["abilita"]
    dardo = next(a for a in abs_ if a["nome"] == "Dardo")
    assert dardo["istanza_id"] == iid and dardo["id"] == f"ist:{iid}"
    assert dardo["costi"][0]["risorsa"] == "MP"  # a schermo il codice, non il riferimento
    assert not any(a["base"] for a in abs_)  # solo le abilità del catalogo: l'attacco base è dello scontro
    assert any(p["nome"] == "Eric" for p in out["bersagli"]["pg"])
    body = {"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem", "difesa": 0}}
    p = client.post("/api/characters/1/abilita/anteprima", json=body, headers=master).json()
    assert p["stima"]["Golem"]["danno"][0] > 0 and p["colpire"] is not None
    mp0 = client.get("/api/characters/1", headers=master).json()["resources"]["mp"]
    r = client.post("/api/characters/1/abilita", json={**body, "tiri": {"colpo:bersaglio": 1}}, headers=master)
    assert r.status_code == 200, r.text
    c = r.json()["character"]
    assert c["resources"]["mp"] == mp0 - 30
    # la ricarica è dell'abilità (D86): una riga con il tempo di gioco che manca (app/ricariche.py)
    assert {"name": "Dardo", "turns": 2, "abilita_id": dardo["abilita_id"], "secondi": 12, "lunga": False, "usi": 1} in c["combat"]["cooldowns"]
    assert any("Golem" in line for line in c["combat"]["log"])
    assert not any("999" in line for line in c["combat"]["log"])  # vita fittizia del bersaglio a voce
    assert not any("voce:" in line for line in c["combat"]["log"])  # nel registro i nomi, mai i riferimenti
    # in ricarica: non si riusa finché il turno non scala
    r = client.post("/api/characters/1/abilita", json=body, headers=master)
    assert r.status_code == 422 and "ricarica" in r.json()["detail"]


def test_heal_another_pg_and_damage_forbidden_to_player(client, master):
    cura = give(client, master, 2, "Cura", TPL[5])
    give(client, master, 2, "Dardo", TPL[1])
    client.patch("/api/characters/1", json={"resources": {"hp": 100}}, headers=master)
    p2 = login(client, "giocatore2")  # Eric
    r = client.post("/api/characters/2/abilita", json={"istanza_id": cura, "bersaglio": {"tipo": "pg", "id": 1}}, headers=p2)
    assert r.status_code == 200, r.text
    assert client.get("/api/characters/1", headers=master).json()["resources"]["hp"] > 100
    # un giocatore non usa le abilità di altri PG
    p1 = login(client, "giocatore1")
    assert client.post("/api/characters/2/abilita", json={"istanza_id": cura}, headers=p1).status_code == 404
    # e nemmeno un'abilità di un altro PG passando dal proprio
    assert client.post("/api/characters/1/abilita", json={"istanza_id": cura}, headers=p1).status_code == 404


def test_shield_on_self_becomes_a_status_on_the_bearer(client, master):
    """D52: l'abilità usata dalla scheda applica lo status sul personaggio, non un «effetto» della plancia."""
    iid = give(client, master, 1, "Scudo", TPL[9])
    r = client.post("/api/characters/1/abilita", json={"istanza_id": iid, "bersaglio": {"tipo": "pg", "id": 1}}, headers=master)
    assert r.status_code == 200, r.text
    c = r.json()["character"]
    assert "effects" not in c["combat"]
    assert [(s["nome"], "scudo" in s["flags"], s["valore"] > 0, s["durata_s"] is not None) for s in c["status"]] == [("Scudo", True, True, True)]
    # l'origine dello status è l'istanza usata, per id (passo 7c): il nome si legge dal catalogo
    s = c["status"][0]
    assert (s["veicolo"], s["origine_pg_abilita_id"], s["origine_abilita"], s["usata_da_pg_id"]) == ("abilita", iid, "Scudo", 1)


def test_damage_creature_of_live_encounter(client, master):
    draft = {"name": "Imboscata", "place": "Bosco", "party": [1], "level": 50,
             "creatures": [{"name": "Bandito", "count": 2, "rarity": "Comune", "level": 5, "size": "Normale"}]}
    e = client.post("/api/forge/entries", json={"kind": "encounters", "draft": draft}, headers=master).json()["entry"]
    client.post(f"/api/forge/encounters/{e['id']}/live", json={"action": "start"}, headers=master)
    iid = give(client, master, 1, "Dardo", TPL[1])
    cr = client.get("/api/characters/1/abilita", headers=master).json()["bersagli"]["creature"]
    assert cr and cr[0]["nome"] == "Bandito" and cr[0]["count"] == 2
    body = {"istanza_id": iid, "bersaglio": {"tipo": "creatura", "id": e["id"], "index": 0}, "tiri": {"colpo:bersaglio": 1}}
    r = client.post("/api/characters/1/abilita", json=body, headers=master)
    assert r.status_code == 200, r.text
    lib = client.get("/api/forge/library", headers=master).json()
    hp = next(x for x in lib if x["id"] == e["id"])["data"]["live"]["hp"][0]
    full = next(x for x in lib if x["id"] == e["id"])["data"]["creatures"][0]["hp"] * 2
    assert hp < full


def test_old_sheet_abilities_are_not_offered_and_cannot_be_used(client, master):
    """D59: un'abilità scritta sulla scheda non si usa. Non è nell'elenco, e la richiesta non ha modo di indicarla:
    vale solo l'id di un'istanza del catalogo."""
    c = client.get("/api/characters/1", headers=master).json()
    vecchia = {"name": "Richiamo", "effect": "Chiama un animale", "lvl": 3, "pct": 0, "cost": "20 MP", "cd": 0,
               "mech": TPL[1]}
    assert client.patch("/api/characters/1", json={"active_skills": c["active_skills"] + [vecchia]}, headers=master).status_code == 200
    nomi = [a["nome"] for a in client.get("/api/characters/1/abilita", headers=master).json()["abilita"]]
    assert "Richiamo" not in nomi and nomi == []
    # il vecchio modo (per nome) è rifiutato: il campo non esiste più
    r = client.post("/api/characters/1/abilita", json={"abilita": "Richiamo"}, headers=master)
    assert r.status_code == 422
    assert client.post("/api/characters/1/abilita", json={"istanza_id": 999999}, headers=master).status_code == 404


def test_ability_without_mechanics_is_not_usable(client, master):
    iid = give(client, master, 1, "Cucina")  # una skill solo descrittiva
    assert client.get("/api/characters/1/abilita", headers=master).json()["abilita"] == []
    r = client.post("/api/characters/1/abilita", json={"istanza_id": iid}, headers=master)
    assert r.status_code == 422 and "meccanica" in r.json()["detail"]


def test_hostile_without_target_is_explained(client, master):
    iid = give(client, master, 1, "Dardo", TPL[1])
    r = client.post("/api/characters/1/abilita", json={"istanza_id": iid}, headers=master)
    assert r.status_code == 422 and "bersaglio" in r.json()["detail"].lower()
