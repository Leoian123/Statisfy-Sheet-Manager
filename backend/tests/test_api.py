from conftest import id_classe
from conftest import login


def kelvin_id(client, h):
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == "Kelvin")


def test_login_ok_ko(client):
    r = client.post("/api/auth/login", json={"username": "master", "password": "master"})
    assert r.status_code == 200
    assert r.json()["user"] == {"id": 1, "username": "master", "display_name": "Il Narratore", "role": "master",
                                 "must_change_password": False}
    tok = r.json()["token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok}"}).json()["role"] == "master"
    r = client.post("/api/auth/login", json={"username": "master", "password": "x"})
    assert r.status_code == 401 and isinstance(r.json()["detail"], str)
    assert client.get("/api/auth/me").status_code == 401


def test_rules_endpoint(client):
    r = client.get("/api/rules").json()
    assert r["creation"] == {"base": 10, "bonus_points": 20, "min": 1, "name_min": 3, "name_max": 15}
    assert "regen" not in r  # le rigenerazioni sono dati delle risorse (passo 4), non costanti del regolamento
    assert len(r["rarities"]) == 8 and r["rarities"][1]["key"] == "noncomune"
    assert "classes" not in r  # le classi sono voci del catalogo (passo 11): GET /api/classi/creazione
    assert len(r["grades"]) == 10


def test_preview(client, p1):
    stats = [{"code": "STR", "iniziale": 10, "creazione": 5}, {"code": "VIT", "iniziale": 10, "creazione": 10}]
    r = client.post("/api/rules/preview", headers=p1, json={"stats": stats}).json()
    assert r["totals"] == {"STR": 15, "VIT": 20}
    assert next(d for d in r["derived"] if d["key"] == "hp")["value"] == 400


def test_kelvin_character(client, p1):
    kid = kelvin_id(client, p1)
    c = client.get(f"/api/characters/{kid}", headers=p1).json()
    assert c["owner_name"] == "Giocatore 1"
    assert c["totals"]["DEX"] == 492
    assert c["free_points"] == {"total": 760, "used": 760, "left": 0}
    assert c["stats"][0]["total"] == 170
    assert c["next_talent_level"] == 80
    assert c["combat"]["position"] == "Media distanza"


def test_player_isolation(client, master, p1, p2):
    assert len(client.get("/api/characters", headers=master).json()) == 6
    mine = client.get("/api/characters", headers=p2).json()
    assert [c["name"] for c in mine] == ["Eric"]
    kid = kelvin_id(client, master)
    assert client.get(f"/api/characters/{kid}", headers=p2).status_code == 404
    assert client.post(f"/api/characters/{kid}/level-up", headers=p2).status_code == 404
    for path in ("/api/npcs", "/api/campaign", "/api/issues"):
        assert client.get(path, headers=p1).status_code == 403
    assert client.delete(f"/api/characters/{kid}", headers=p1).status_code == 403


def test_create_character(client, p2):
    body = {"name": "Aria", "classe_id": id_classe("Guerriero"), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
            "regno_id": "valeria"}
    r = client.post("/api/characters", json=body, headers=p2)
    assert r.status_code == 201, r.text
    c = r.json()
    assert c["level"] == 1 and c["exp_pct"] == 0 and c["pvp"] == "Bianco" and c["corone"] == 20
    assert c["classe"] == "Guerriero" and c["regno"] == "Valeria"
    # passo 11: la classe è la prima del suo elenco, per id, ottenuta al livello 1; nessun testo scritto
    assert [(k["classe_id"], k["livello_ottenuta"], k["attuale"]) for k in c["classi"]] == [(id_classe("Guerriero"), 1, True)]
    assert c["classe_vecchia"] == "" and c["razza"] is None
    assert c["resources"] == {"hp": 325, "mp": 150, "sp": 225}
    assert c["active_skills"] == []  # l'abilità iniziale non si scrive più sulla scheda: la dà la classe, se la concede
    coins = c["inventory"][-1]
    assert (coins["name"], coins["stats_text"], coins["type"], coins["qty"], coins["weight"]) ==         ("Corone d'Oro", "Moneta di Valeria", "Monete", 20, 0)
    assert coins["category"] == "altro" and coins["slot"] is None and coins["id"]
    # Equipaggiamento iniziale indossato in automatico (requisito STR 15 soddisfatto con STR 20)
    assert c["equipped"] == {"manoPrincipale": c["inventory"][0]["id"], "torso": c["inventory"][1]["id"],
                             "manoSecondaria": c["inventory"][2]["id"]}
    d = {x["key"]: x for x in c["derived"]}
    assert d["blocco"]["value"] == 20.5  # Blocco scudo 20 + STR/40 (20/40)
    assert d["difesa"]["explain"] == "15/10 + 5 × (1 + 15/100)"
    assert all(i["rarity"] == "Comune" for i in c["inventory"])
    assert c["combat"]["position"] == "Mischia"
    assert c["free_points"] == {"total": 0, "used": 0, "left": 0}
    assert c["owner_id"] == 3


def test_create_character_invalid(client, p2):
    ok = {"name": "Aria", "classe_id": id_classe("Guerriero"), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
          "regno_id": "valeria"}
    cases = [
        {**ok, "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 11}},  # 21 punti
        {**ok, "stats": {"STR": 19, "DEX": 15, "VIT": 15, "INT": 10}},  # 19 punti
        {**ok, "name": "kelvin"},  # duplicato case-insensitive
        {**ok, "name": "Ari a"},  # spazio
        {**ok, "name": "Ab"},  # troppo corto
        {**ok, "stats": {"STR": 0, "DEX": 25, "VIT": 15, "INT": 20}},  # stat < 1
        {**ok, "classe_id": 999999},
        {**ok, "regno_id": "atlantide"},
        {k: v for k, v in ok.items() if k != "name"},  # campo mancante
    ]
    for body in cases:
        r = client.post("/api/characters", json=body, headers=p2)
        assert r.status_code == 422, (body, r.text)
        assert isinstance(r.json()["detail"], str)


def test_patch_permissions(client, master, p1):
    kid = kelvin_id(client, p1)
    r = client.patch(f"/api/characters/{kid}", json={"resources": {"hp": 100, "mp": 100, "sp": 100},
                                                      "combat": {"position": "Coperto"}}, headers=p1)
    assert r.status_code == 200
    assert r.json()["resources"] == {"hp": 100, "mp": 100, "sp": 100}
    assert r.json()["combat"]["position"] == "Coperto"
    assert client.patch(f"/api/characters/{kid}", json={"corone": 99}, headers=p1).status_code == 403
    assert client.patch(f"/api/characters/{kid}", json={"name": "Pippo"}, headers=master).status_code == 422
    r = client.patch(f"/api/characters/{kid}", json={"combat": {"position": "Altrove"}}, headers=p1)
    assert r.status_code == 422
    r = client.patch(f"/api/characters/{kid}", json={"corone": 99, "item_bonus": {"critico": 100}}, headers=master)
    assert r.status_code == 200
    d = {x["key"]: x for x in r.json()["derived"]}
    assert r.json()["corone"] == 99 and d["critico"]["value"] == 75


def test_level_up_and_distribute(client, p1):
    kid = kelvin_id(client, p1)
    for _ in range(3):
        r = client.post(f"/api/characters/{kid}/level-up", headers=p1)
    c = r.json()
    assert c["level"] == 80
    assert c["free_points"] == {"total": 790, "used": 760, "left": 30}
    assert c["stats"][0]["levelup"] == 79 and c["stats"][5]["levelup"] == 10
    assert any("Nuovo talento disponibile" in line for line in c["combat"]["log"])
    r = client.post(f"/api/characters/{kid}/distribute", json={"alloc": {"STR": 31}}, headers=p1)
    assert r.status_code == 422
    r = client.post(f"/api/characters/{kid}/distribute", json={"alloc": {"XYZ": 1}}, headers=p1)
    assert r.status_code == 422
    r = client.post(f"/api/characters/{kid}/distribute", json={"alloc": {"STR": 20, "FIN": 10}}, headers=p1)
    assert r.status_code == 200
    c = r.json()
    assert c["free_points"]["left"] == 0
    assert c["totals"]["STR"] == 170 + 3 + 20


def dai_status(client, master, pid, nome, **kw):
    """Il Master dà uno status del catalogo a un PG (D52: la plancia non ha più «effetti» scritti a mano)."""
    r = client.post(f"/api/status/portatori/pg/{pid}", json={"status": nome, **kw}, headers=master)
    assert r.status_code == 201, r.text
    return r.json()


def test_combat_damage_with_shield(client, master, p1):
    kid = kelvin_id(client, p1)
    dai_status(client, master, kid, "Scudo", valore=50, durata_s=18)  # lo scudo è uno status addosso (D52)
    url = f"/api/characters/{kid}/combat/action"
    r = client.post(url, json={"type": "damage", "amount": 30}, headers=p1).json()
    shield = next(e for e in r["status"] if e["nome"] == "Scudo")
    assert shield["valore"] == 20 and "scudo" in shield["flags"] and r["resources"]["hp"] == 2410
    assert r["combat"]["log"][-1].endswith("Scudo assorbe 30 danni.")
    r = client.post(url, json={"type": "damage", "amount": 100}, headers=p1).json()
    assert all(e["nome"] != "Scudo" for e in r["status"])
    assert r["combat"]["log"][-2].endswith("Scudo assorbe 20 danni e si dissolve.")
    assert r["resources"]["hp"] == 2410 - 80
    assert r["combat"]["log"][-1].startswith("T1 · Subiti 80 danni")
    r = client.post(url, json={"type": "damage", "amount": 99999}, headers=p1).json()
    assert r["resources"]["hp"] == 0
    r = client.post(url, json={"type": "heal", "amount": 99999}, headers=p1).json()
    assert r["resources"]["hp"] == 2890
    assert client.post(url, json={"type": "spend_mp", "amount": 641}, headers=p1).status_code == 422
    r = client.post(url, json={"type": "spend_mp", "amount": 40}, headers=p1)
    assert r.json()["resources"]["mp"] == 600
    r = client.post(url, json={"type": "damage", "amount": 0}, headers=p1)
    assert r.status_code == 422 and isinstance(r.json()["detail"], str)


def test_end_turn(client, master, p1):
    kid = kelvin_id(client, p1)
    dai_status(client, master, kid, "Sanguinamento", valore=3, durata_s=12)  # un'emorragia: −3 HP a turno, due turni
    dai_status(client, master, kid, "Scudo", valore=50, durata_s=18)
    dai_status(client, master, kid, "Potenziato", valore=50, durata_s=6)
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    # MP 640 + 15% di 910 (136,5: esatto, D38; a schermo 777) = 776,5; SP 2900 + min(460, 840) = 3360;
    # Sanguinamento −3 HP: il danno fisico a turno passa dallo Scudo, che ne assorbe 3 (come in uno scontro)
    assert r["resources"] == {"hp": 2410, "mp": 776.5, "sp": 3360}
    assert r["combat"]["turn"] == 2
    assert {e["nome"]: (e["turni"], e["valore"]) for e in r["status"]} == {"Sanguinamento": (1, 3), "Scudo": (2, 47)}
    assert r["combat"]["log"][-1].endswith("Status terminati: Potenziato.")
    assert {c["name"]: c["turns"] for c in r["combat"]["cooldowns"]} == {"Comando: Battaglia": 1,
                                                                         "Comando: Sottomissione": 3}
    # senza lo scudo l'emorragia arriva agli HP
    scudo = next(e["id"] for e in r["status"] if e["nome"] == "Scudo")
    assert client.delete(f"/api/status/istanze/{scudo}", headers=master).status_code == 200
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["hp"] == 2407 and r["resources"]["mp"] == 910
    assert r["status"] == []  # l'ultimo scatto arriva insieme alla scadenza
    assert r["combat"]["log"][-3:] == ["T2 · Sanguinamento: −3 HP.", "T2 · Status terminati: Sanguinamento.",
                                       "T2 · Di nuovo pronte: Comando: Battaglia."]
    assert [c["name"] for c in r["combat"]["cooldowns"]] == ["Comando: Sottomissione"]


def test_old_effects_can_only_be_removed_and_reset_keeps_statuses(client, master, p1):
    """D52: la plancia non ha più un elenco di «effetti». Non se ne creano (la rotta non c'è più); quelli rimasti nei
    dati si vedono e si possono solo togliere. «Nuovo scontro» non tocca né quelli né gli status (D50)."""
    from sqlalchemy.orm.attributes import flag_modified

    from app.db import SessionLocal
    from app.models import Character
    kid = kelvin_id(client, p1)
    r = client.post(f"/api/characters/{kid}/combat/effects",
                    json={"name": "Veleno", "kind": "bad", "turns": 2, "hpPerTurn": -10}, headers=p1)
    assert r.status_code == 405
    assert "effects" not in client.get(f"/api/characters/{kid}", headers=p1).json()["combat"]
    with SessionLocal() as db:  # com'erano scritti prima del passo 6c-2
        c = db.get(Character, kid)
        c.combat = {**c.combat, "effects": [
            {"name": "Emorragia", "kind": "bad", "text": "−3 HP/turno", "turns": 2, "hpPerTurn": -3},
            {"name": "Scudo Magico", "kind": "good", "text": "Assorbe 50 danni", "turns": 3, "absorb": 50},
            {"name": "Concentrazione", "kind": "good", "text": "+50% al prossimo attacco", "turns": 1}]}
        flag_modified(c, "combat")
        db.commit()
    dai_status(client, master, kid, "Stordito", durata_s=60)
    # non agiscono più: il danno non passa dal vecchio scudo e la fine turno non li fa scalare né togliere HP
    r = client.post(f"/api/characters/{kid}/combat/action", json={"type": "damage", "amount": 10}, headers=p1).json()
    assert r["resources"]["hp"] == 2400
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["hp"] == 2400 and [(e["name"], e["turns"]) for e in r["combat"]["effects"]] == [
        ("Emorragia", 2), ("Scudo Magico", 3), ("Concentrazione", 1)]
    r = client.delete(f"/api/characters/{kid}/combat/effects/0", headers=p1).json()
    assert r["combat"]["effects"][0]["name"] == "Scudo Magico"
    assert client.delete(f"/api/characters/{kid}/combat/effects/9", headers=p1).status_code == 404
    # il client dice quale effetto vede: se la lista è cambiata in un'altra sessione, 409 e nessuna rimozione
    eff = client.get(f"/api/characters/{kid}", headers=p1).json()["combat"]["effects"]
    r = client.delete(f"/api/characters/{kid}/combat/effects/0?name=Non%20questo", headers=p1)
    assert r.status_code == 409
    assert client.get(f"/api/characters/{kid}", headers=p1).json()["combat"]["effects"] == eff
    r = client.delete(f"/api/characters/{kid}/combat/effects/0?name={eff[0]['name']}", headers=p1)
    assert r.status_code == 200 and len(r.json()["combat"]["effects"]) == len(eff) - 1
    r = client.post(f"/api/characters/{kid}/combat/reset", headers=p1).json()
    assert r["combat"]["turn"] == 1 and r["combat"]["log"] == [] and r["combat"]["cooldowns"] == []
    assert [e["name"] for e in r["combat"]["effects"]] == ["Concentrazione"]  # restano finché qualcuno non li toglie
    assert [(e["nome"], e["durata_s"]) for e in r["status"]] == [("Stordito", 54)]  # gli status vivono sul personaggio
    r = client.delete(f"/api/characters/{kid}/combat/effects/0", headers=p1).json()
    assert "effects" not in r["combat"]


def test_death(client, p1):
    kid = kelvin_id(client, p1)
    r = client.post(f"/api/characters/{kid}/death", json={"hubris": False, "respawn": "checkpoint"}, headers=p1).json()
    assert r["level"] == 75 and r["exp_pct"] == 50
    d = r["death"]
    # il malus e il bonus sono due status del catalogo (D50): il testo di sempre si ricava da quelli
    assert {k: d[k] for k in ("lost", "malus", "bonus", "protected")} == {
        "lost": 1.5, "malus": "−10% a tutte le statistiche per 1 ora", "bonus": "+50% EXP per 30 minuti", "protected": False}
    assert [(s["nome"], s["durata_s"], s["polarita"]) for s in d["status"]] == [
        ("Debolezza post-mortem", 3600, "cattivo"), ("Slancio di rinascita", 1800, "buono")]
    assert [(s["nome"], s["durata_s"]) for s in r["status"]] == [("Debolezza post-mortem", 3600), ("Slancio di rinascita", 1800)]
    # Passo 8 (D50): la «Debolezza post-mortem» toglie il 10% a ogni statistica, quindi i massimi scendono e si
    # rinasce con la metà dei massimi di adesso (prima: 1445, 455, 1680, cioè la metà di 2890, 910 e 3360)
    assert r["resources"] == {"hp": 1306, "mp": 412, "sp": 1515}
    assert r["combat"]["cooldowns"] == []
    r = client.post(f"/api/characters/{kid}/death", json={"hubris": True, "respawn": "here"}, headers=p1).json()
    assert r["level"] == 72 and r["exp_pct"] == 50 and r["death"]["lost"] == 3
    assert r["resources"] == {"hp": 1, "mp": 412, "sp": 1515}
    # livello protetto
    body = {"name": "Nuovo1", "classe_id": id_classe("Mago"), "stats": {"STR": 10, "DEX": 10, "VIT": 10, "INT": 30},
            "regno_id": "qadesh"}
    nid = client.post("/api/characters", json=body, headers=p1).json()["id"]
    r = client.post(f"/api/characters/{nid}/death", json={"hubris": True, "respawn": "checkpoint"}, headers=p1).json()
    assert r["level"] == 1 and r["death"]["protected"] is True
    # l'esito si azzera all'azione di combattimento successiva
    r = client.post(f"/api/characters/{nid}/combat/end-turn", headers=p1).json()
    assert r["death"] is None


def test_master_routes(client, master):
    c = client.get("/api/campaign", headers=master).json()
    assert c["name"] == "Campagna di Alba Chiara" and c["session"] == 15 and c["master_name"] == "Il Narratore"
    assert len(c["open_quests"]) == 3
    assert client.post("/api/campaign/session", headers=master).json()["session"] == 16
    npcs = client.get("/api/npcs", headers=master).json()
    assert len(npcs) == 3
    nid = npcs[0]["id"]
    r = client.post(f"/api/npcs/{nid}/interactions", json={"text": "Ha offerto da bere"}, headers=master).json()
    assert r["last"] == "Sessione 16 — Ha offerto da bere" and r["history"][0]["session"] == 16
    r = client.patch(f"/api/npcs/{nid}", json={"trust": "Eccellente"}, headers=master).json()
    assert r["trust"] == "Eccellente"
    assert client.patch(f"/api/npcs/{nid}", json={"trust": "Pessimo"}, headers=master).status_code == 422
    r = client.post("/api/npcs", json={"name": "Gino"}, headers=master)
    assert r.status_code == 201 and r.json()["history"] == []
    issues = client.get("/api/issues", headers=master).json()
    assert len(issues) == 5 and issues[0]["resolved"] is True and issues[3]["resolved"] is True
    r = client.patch(f"/api/issues/{issues[3]['id']}", json={"resolved": False, "decision": None},
                     headers=master).json()
    assert r["resolved"] is False and r["decision"] is None
    r = client.patch(f"/api/issues/{issues[3]['id']}", json={"resolved": True, "decision": "Corretti a 180."},
                     headers=master).json()
    assert r["resolved"] is True and r["decision"] == "Corretti a 180."


def test_master_creates_for_player(client, master):
    body = {"name": "Ombra", "classe_id": id_classe("Ladro"), "stats": {"STR": 10, "DEX": 30, "VIT": 10, "INT": 10},
            "regno_id": "frostland", "owner_id": 4}
    r = client.post("/api/characters", json=body, headers=master)
    assert r.status_code == 201 and r.json()["owner_name"] == "Giocatore 3"
    p3 = login(client, "giocatore3")
    assert {c["name"] for c in client.get("/api/characters", headers=p3).json()} == {"Corax", "Ombra"}


def test_two_sessions_no_lost_resource_update(client, master, p1):
    """Il Master toglie HP mentre la plancia del giocatore è aperta con valori vecchi: il recupero MP/SP del
    giocatore (relativo, o PATCH con la sola risorsa cambiata) non deve riscrivere gli HP che non ha toccato."""
    kid = kelvin_id(client, p1)
    url = f"/api/characters/{kid}/combat/action"
    r = client.post(url, json={"type": "damage", "amount": 500}, headers=master).json()
    hp = r["resources"]["hp"]
    assert hp == 2410 - 500
    # il giocatore recupera MP con il +: relativo al valore salvato, fino al massimo, senza riga nel registro
    log_before = r["combat"]["log"]
    r = client.post(url, json={"type": "restore_mp", "amount": 100}, headers=p1).json()
    assert r["resources"] == {"hp": hp, "mp": 740, "sp": 2900}
    assert r["combat"]["log"] == log_before
    r = client.post(url, json={"type": "restore_sp", "amount": 99999}, headers=p1).json()
    assert r["resources"]["sp"] == 3360 and r["resources"]["hp"] == hp
    assert client.post(url, json={"type": "restore_ki", "amount": 10}, headers=p1).status_code == 422
    # PATCH parziale: le risorse non inviate restano quelle salvate
    r = client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 100}}, headers=p1)
    assert r.status_code == 200, r.text
    assert r.json()["resources"] == {"hp": hp, "mp": 100, "sp": 3360}
    r = client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 99999}}, headers=p1)
    assert r.status_code == 422
