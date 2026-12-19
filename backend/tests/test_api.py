import pytest
from conftest import id_classe, id_regno
from conftest import login


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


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
    assert c["next_talent_level"] == 100  # D18, D570: la scala non definisce 80–95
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
            "regno_id": id_regno("valeria")}
    r = client.post("/api/characters", json=body, headers=p2)
    assert r.status_code == 201, r.text
    c = r.json()
    assert c["level"] == 1 and c["exp_pct"] == 0 and c["pvp"] == "Bianco"
    # D291, D298 (revisione 0067): il regno di partenza è per id ed è anche la prima cittadinanza
    assert c["classe"] == "Guerriero" and c["regno_di_partenza"]["nome"] == "Valeria" and "regno" not in c
    assert c["cittadinanza"]["id"] == c["regno_di_partenza"]["id"] == id_regno("valeria")
    # passo 11: la classe è la prima del suo elenco, per id, ottenuta al livello 1; nessun testo scritto
    assert [(k["classe_id"], k["livello_ottenuta"], k["attuale"]) for k in c["classi"]] == [(id_classe("Guerriero"), 1, True)]
    assert "classe_vecchia" not in c and c["razza"]["nome"] == "Umano"  # D538
    assert c["resources"] == {"hp": 325, "mp": 150, "sp": 225}
    assert "active_skills" not in c  # l'abilità iniziale non si scrive sulla scheda: la dà la classe, se la concede
    # D170 (revisione 0050): l'equipaggiamento iniziale è una concessione di oggetti della classe, consegnato alla
    # nascita nella borsa; il denaro è un oggetto che il Master dà (D161). Nella borsa nessuno scudo dà blocco
    # … e, dalla revisione 0105 (D459), il kit comune
    from conftest import KIT_COMUNE
    assert sorted(x["nome"] for x in c["oggetti"]) == sorted(["Armatura di Cuoio Rinforzato", "Scudo di Legno", "Spada di Ferro",
                                                               *KIT_COMUNE])
    # D485 (revisione 0109): la dotazione della classe nasce indossata, ognuna nella prima alternativa libera; il kit
    # comune resta in borsa. Lo scudo indossato dà blocco e l'armatura difesa
    indossati = {x["nome"]: x["indossata"] for x in c["oggetti"] if x["indossata"]}
    assert indossati == {"Spada di Ferro": ["manoPrincipale"], "Armatura di Cuoio Rinforzato": ["torso"],
                         "Scudo di Legno": ["manoSecondaria"]}
    assert "corone" not in c and "inventory" not in c
    d = {x["key"]: x for x in c["derived"]}
    assert d["blocco"]["value"] == 20.5
    assert d["difesa"]["explain"].startswith("15/10 + ")
    assert c["combat"]["position"] == "Mischia"
    assert c["free_points"] == {"total": 0, "used": 0, "left": 0}
    assert c["owner_id"] == 3


def test_create_character_invalid(client, p2):
    ok = {"name": "Aria", "classe_id": id_classe("Guerriero"), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
          "regno_id": id_regno("valeria")}
    cases = [
        {**ok, "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 11}},  # 21 punti
        {**ok, "stats": {"STR": 19, "DEX": 15, "VIT": 15, "INT": 10}},  # 19 punti
        {**ok, "name": "kelvin"},  # duplicato case-insensitive
        {**ok, "name": "Ari a"},  # spazio
        {**ok, "name": "Ab"},  # troppo corto
        {**ok, "stats": {"STR": 0, "DEX": 25, "VIT": 15, "INT": 20}},  # stat < 1
        {**ok, "classe_id": 999999},
        {**ok, "regno_id": 999999},  # D291: un regno che non c'è (per id)
        {k: v for k, v in ok.items() if k != "name"},  # campo mancante
    ]
    for body in cases:
        r = client.post("/api/characters", json=body, headers=p2)
        assert r.status_code == 422, (body, r.text)
        assert isinstance(r.json()["detail"], str)


def test_patch_permissions(client, master, p1):
    kid = kelvin_id(client, p1)
    # D225: il giocatore non cambia a mano le sue risorse; la posizione sì
    r = client.patch(f"/api/characters/{kid}", json={"resources": {"hp": 100, "mp": 100, "sp": 100}}, headers=p1)
    assert r.status_code == 403
    r = client.patch(f"/api/characters/{kid}", json={"combat": {"position": "Coperto"}}, headers=p1)
    assert r.status_code == 200 and r.json()["combat"]["position"] == "Coperto"
    r = client.patch(f"/api/characters/{kid}", json={"resources": {"hp": 100, "mp": 100, "sp": 100}}, headers=master)
    assert r.status_code == 200 and r.json()["resources"] == {"hp": 100, "mp": 100, "sp": 100}
    assert client.patch(f"/api/characters/{kid}", json={"level": 99}, headers=p1).status_code == 403
    assert client.patch(f"/api/characters/{kid}", json={"name": "Pippo"}, headers=master).status_code == 422
    r = client.patch(f"/api/characters/{kid}", json={"combat": {"position": "Altrove"}}, headers=p1)
    assert r.status_code == 422
    r = client.patch(f"/api/characters/{kid}", json={"pvp": "Grigio"}, headers=master)
    assert r.status_code == 200 and r.json()["pvp"] == "Grigio"


def test_level_up_and_distribute(client, master, p1):
    kid = kelvin_id(client, p1)
    # prova «Serata» del 05/12, B1: il giocatore sale solo con l'EXP; il Master sempre
    r = client.post(f"/api/characters/{kid}/level-up", headers=p1)
    assert r.status_code == 403 and "EXP" in r.json()["detail"]
    for _ in range(3):
        r = client.post(f"/api/characters/{kid}/level-up", headers=master)
    c = r.json()
    assert c["level"] == 80
    assert c["free_points"] == {"total": 790, "used": 760, "left": 30}
    assert c["stats"][0]["levelup"] == 79 and c["stats"][5]["levelup"] == 10
    # D18, D570: al livello 80 la scala dei talenti non dà nulla (il talento alla salita: test_d557.py)
    assert not any("Nuovo talento disponibile" in line for line in c["combat"]["log"])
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


def test_a_correction_ignores_the_shield_and_the_old_board_buttons_are_gone(client, master, p1):
    """D225 (prima: il danno dato a mano consumava lo Scudo): la rettifica del Master porta la risorsa al numero
    deciso al tavolo, senza regole in mezzo; «Danno», «Cura» e «Spendi» della plancia non ci sono più."""
    from conftest import rettifica
    kid = kelvin_id(client, p1)
    dai_status(client, master, kid, "Scudo", valore=50, durata_s=18)  # lo scudo è uno status addosso (D52)
    r = rettifica(client, master, kid, "HP", 2380)["character"]
    shield = next(e for e in r["status"] if e["nome"] == "Scudo")
    assert shield["valore"] == 50 and r["resources"]["hp"] == 2380  # lo scudo non assorbe una rettifica
    assert r["combat"]["log"][-1].endswith("Rettifica del Master: HP 2.410 → 2.380.")
    assert rettifica(client, master, kid, "HP", 99999)["character"]["resources"]["hp"] == 2890  # mai oltre il massimo
    assert rettifica(client, master, kid, "MP", 600)["dopo"] == 600
    rettifica(client, p1, kid, "HP", 1, atteso=403)
    for corpo in ({"type": "damage", "amount": 30}, {"type": "heal", "amount": 1}, {"type": "spend_mp", "amount": 1}):
        assert client.post(f"/api/characters/{kid}/combat/action", json=corpo, headers=p1).status_code in (404, 405)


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
    # senza lo scudo l'emorragia arriva agli HP
    scudo = next(e["id"] for e in r["status"] if e["nome"] == "Scudo")
    assert client.delete(f"/api/status/istanze/{scudo}", headers=master).status_code == 200
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["hp"] == 2407 and r["resources"]["mp"] == 910
    assert r["status"] == []  # l'ultimo scatto arriva insieme alla scadenza
    assert r["combat"]["log"][-2:] == ["T2 · Sanguinamento: −3 HP.", "T2 · Status terminati: Sanguinamento."]


def test_old_effects_are_gone_and_reset_keeps_statuses(client, master, p1):
    """D52 e revisione 0058 (prima: gli «effetti» rimasti nei dati si vedevano e si toglievano uno a uno): la plancia
    non ha un elenco di «effetti»; quelli scritti prima non agiscono e non si mostrano, e le rotte non ci sono più.
    «Nuovo scontro» non tocca gli status (D50)."""
    from conftest import rettifica
    from sqlalchemy.orm.attributes import flag_modified

    from app.db import SessionLocal
    from app.models import Character
    kid = kelvin_id(client, p1)
    r = client.post(f"/api/characters/{kid}/combat/effects",
                    json={"name": "Veleno", "kind": "bad", "turns": 2, "hpPerTurn": -10}, headers=p1)
    assert r.status_code in (404, 405)  # la rotta non c'è più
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
    # non agiscono: una rettifica non passa dal vecchio scudo e la fine turno non toglie HP; non si mostrano
    r = rettifica(client, master, kid, "HP", 2400)["character"]
    assert r["resources"]["hp"] == 2400 and "effects" not in r["combat"]
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["hp"] == 2400 and "effects" not in r["combat"]
    assert client.delete(f"/api/characters/{kid}/combat/effects/0", headers=p1).status_code in (404, 405)
    r = client.post(f"/api/characters/{kid}/combat/reset", headers=p1).json()
    assert r["combat"]["turn"] == 1 and r["combat"]["log"] == [] and r["combat"]["cooldowns"] == []
    assert [(e["nome"], e["durata_s"]) for e in r["status"]] == [("Stordito", 54)]  # gli status vivono sul personaggio


def test_death(client, p1, master):
    kid = kelvin_id(client, p1)
    r = client.post(f"/api/characters/{kid}/death", json={"hubris": False, "respawn": "checkpoint"}, headers=master).json()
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
    r = client.post(f"/api/characters/{kid}/death", json={"hubris": True, "respawn": "here"}, headers=master).json()
    assert r["level"] == 72 and r["exp_pct"] == 50 and r["death"]["lost"] == 3
    assert r["resources"] == {"hp": 1, "mp": 412, "sp": 1515}
    # livello protetto
    body = {"name": "Nuovo1", "classe_id": id_classe("Mago"), "stats": {"STR": 10, "DEX": 10, "VIT": 10, "INT": 30},
            "regno_id": id_regno("qadesh")}
    nid = client.post("/api/characters", json=body, headers=p1).json()["id"]
    r = client.post(f"/api/characters/{nid}/death", json={"hubris": True, "respawn": "checkpoint"}, headers=master).json()
    assert r["level"] == 1 and r["death"]["protected"] is True
    # l'esito si azzera all'azione di combattimento successiva
    r = client.post(f"/api/characters/{nid}/combat/end-turn", headers=p1).json()
    assert r["death"] is None


def test_master_routes(client, master):
    c = client.get("/api/campaign", headers=master).json()
    assert c["name"] == "Campagna di Alba Chiara" and c["session"] == 15 and c["master_name"] == "Il Narratore"
    assert "open_quests" not in c  # D244: le missioni sono entità (/api/missioni), non più una lista della campagna
    assert client.post("/api/campaign/session", headers=master).json()["session"] == 16
    npcs = client.get("/api/npcs", headers=master).json()
    assert len(npcs) == 3
    nid = npcs[0]["id"]
    r = client.post(f"/api/npcs/{nid}/interactions", json={"text": "Ha offerto da bere"}, headers=master).json()
    assert r["last"] == "Sessione 16 — Ha offerto da bere" and r["history"][0]["session"] == 16
    r = client.patch(f"/api/npcs/{nid}", json={"note": "Si fida."}, headers=master).json()
    assert r["note"] == "Si fida."
    assert client.patch(f"/api/npcs/{nid}", json={"trust": "Buono"}, headers=master).status_code == 422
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
            "regno_id": id_regno("frostland"), "owner_id": 4}
    r = client.post("/api/characters", json=body, headers=master)
    assert r.status_code == 201 and r.json()["owner_name"] == "Giocatore 3"
    p3 = login(client, "giocatore3")
    assert {c["name"] for c in client.get("/api/characters", headers=p3).json()} == {"Corax", "Ombra"}


def test_two_sessions_no_lost_resource_update(client, master, p1):
    """Due rettifiche del Master una dopo l'altra (D225): ognuna scrive solo la sua risorsa, e non riscrive quelle
    che non ha toccato. Il giocatore non cambia a mano le sue risorse."""
    from conftest import rettifica
    kid = kelvin_id(client, p1)
    hp = rettifica(client, master, kid, "HP", 2410 - 500)["character"]["resources"]["hp"]
    assert hp == 2410 - 500
    r = rettifica(client, master, kid, "MP", 740)["character"]
    assert r["resources"] == {"hp": hp, "mp": 740, "sp": 2900}
    r = rettifica(client, master, kid, "SP", 99999)["character"]
    assert r["resources"]["sp"] == 3360 and r["resources"]["hp"] == hp
    rettifica(client, master, kid, "KI", 10, atteso=422)  # Kelvin non ha il KI
    # PATCH parziale del Master: le risorse non inviate restano quelle salvate
    r = client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 100}}, headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["resources"] == {"hp": hp, "mp": 100, "sp": 3360}
    assert client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 99999}}, headers=master).status_code == 422
    assert client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 1}}, headers=p1).status_code == 403
