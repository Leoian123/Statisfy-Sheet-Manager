"""«Usa abilità» dalla plancia, senza scontro: costi, ricarica, bersagli (a voce, PG, esemplare di creatura), permessi.
Dal passo 7c si usano solo le abilità del catalogo che il PG conosce (D59), indicate con l'id dell'istanza."""
import pytest
from conftest import dai_abilita, login

from app.db import SessionLocal
from app.mech_templates import TEMPLATES
from app.models import UsoAbilita
from test_d511_nomi_e_novita import NOTO, _merren_noto_come_merrow

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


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
    dardo = give(client, master, 2, "Dardo", TPL[1])
    client.patch("/api/characters/1", json={"resources": {"hp": 100}}, headers=master)
    p2 = login(client, "giocatore2")  # Eric
    r = client.post("/api/characters/2/abilita", json={"istanza_id": cura, "bersaglio": {"tipo": "pg", "id": 1}}, headers=p2)
    assert r.status_code == 200, r.text
    curato = client.get("/api/characters/1", headers=master).json()["resources"]["hp"]
    assert curato > 100
    # ma non lo ferisce: dalla plancia un PG è un alleato; dal gesto, scelto come nemico, il colpo a segno è rifiutato
    r = client.post("/api/gesto", headers=p2, json={"chi": {"tipo": "pg", "id": 2}, "abilita": f"ist:{dardo}",
                                                     "bersagli": [{"tipo": "pg", "id": 1, "lato": "nemico"}],
                                                     "modo": "applica", "tiri": {"colpo:bersaglio": 1}})
    assert r.status_code == 403 and "ferire" in r.json()["detail"], r.text
    assert client.get("/api/characters/1", headers=master).json()["resources"]["hp"] == curato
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
    assert [(s["nome"], "scudo" in s["flags"], s["valore"] > 0, s["durata_s"] is not None) for s in c["status"]] == [("Scudo", True, True, True)]
    # l'origine dello status è l'istanza usata, per id (passo 7c): il nome si legge dal catalogo
    s = c["status"][0]
    assert (s["veicolo"], s["origine_pg_abilita_id"], s["origine_abilita"], s["usata_da_pg_id"]) == ("abilita", iid, "Scudo", 1)


def test_damage_creature_specimen_at_the_table(client, master):
    """D224: una creatura è un esemplare salvato, una voce della lista delle entità (prima era la riga dell'incontro
    della Forgia, un numero nel JSON). Il danno resta sulle sue righe, come in uno scontro."""
    r = client.post("/api/scontri", json={"pg_ids": [2], "creature": [{"name": "Bandito", "level": 80, "rarity": "Raro"}]}, headers=master)
    assert r.status_code == 200, r.text
    eid = next(c["creatura_id"] for c in r.json()["state"]["combattenti"].values() if c.get("creatura_id"))
    iid = give(client, master, 1, "Dardo", TPL[1])
    cr = client.get("/api/characters/1/abilita", headers=master).json()["bersagli"]["creature"]
    prima = next(x for x in cr if x["id"] == eid)
    assert prima["nome"] == "Bandito" and prima["hp"] == prima["max"]
    body = {"istanza_id": iid, "bersaglio": {"tipo": "creatura", "id": eid}, "tiri": {"colpo:bersaglio": 1}}
    r = client.post("/api/characters/1/abilita", json=body, headers=master)
    assert r.status_code == 200, r.text
    dopo = next(x for x in client.get("/api/gesto/entita", headers=master).json()["bersagli"]
                if x["tipo"] == "creatura" and x["id"] == eid)
    assert dopo["hp"] < prima["max"]


def test_an_ability_is_indicated_only_by_instance_id(client, master):
    """D59, D107: si usa solo un'abilità del catalogo che il personaggio conosce, indicata con l'id della sua istanza.
    Un nome non indica nulla: il campo non esiste."""
    assert client.get("/api/characters/1/abilita", headers=master).json()["abilita"] == []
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


def test_the_player_reads_the_uses_of_his_own_abilities_only(client, master):
    """Il giocatore legge lo storico d'uso delle abilità del suo PG: ciò che lui sa, mai i bersagli con il nome vero,
    i fattori del backlash o ciò che il programma aveva calcolato; i PNG con il nome che il suo PG conosce (D511)."""
    iid = give(client, master, 1, "Dardo", TPL[1])
    body = {"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem"}, "tiri": {"colpo:bersaglio": 1}}
    assert client.post("/api/characters/1/abilita", json=body, headers=master).status_code == 200
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    r = client.get(f"/api/characters/1/abilita/{iid}/usi", headers=p1)
    assert r.status_code == 200, r.text
    [uso] = r.json()["usi"]
    assert set(uso) == {"id", "istanza_id", "scontro_id", "turno", "at", "grado", "livello_lancio", "overcast", "esito", "nodi"}
    assert uso["istanza_id"] == iid and uso["grado"] == 3 and "Golem" in uso["esito"]
    # non l'abilità di un altro PG, e un id che il PG non conosce non c'è
    assert client.get(f"/api/characters/1/abilita/{iid}/usi", headers=p2).status_code == 404
    assert client.get(f"/api/characters/2/abilita/{iid}/usi", headers=p2).status_code == 404
    # un PNG si legge con il nome che il PG conosce
    nid = _merren_noto_come_merrow(client, master)
    with SessionLocal() as db:
        u = db.get(UsoAbilita, uso["id"])
        u.bersagli, u.esito = [{"npc_id": nid}], "Merren subisce 10 danni."
        db.commit()
    [uso] = client.get(f"/api/characters/1/abilita/{iid}/usi", headers=p1).json()["usi"]
    assert uso["esito"] == f"{NOTO} subisce 10 danni."
    [uso] = client.get(f"/api/characters/1/abilita/{iid}/usi", headers=master).json()["usi"]
    assert uso["esito"] == "Merren subisce 10 danni."
