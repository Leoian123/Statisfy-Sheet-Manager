"""Validazione e casi limite: NaN/Infinito, interi enormi, testi lunghi, unicode, JSON malformato, risorse, morte,
equipaggiamento, payload enormi."""

from conftest import id_classe
import pytest

from app import rules
from conftest import login

def cid(client, h, name):
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == name)


def raw_post(client, url, h, body: str, method="POST"):
    return client.request(method, url, headers={**h, "Content-Type": "application/json"}, content=body)


# ---------------------------------------------------------------- NaN, Infinito, numeri enormi

@pytest.mark.parametrize("literal", ["NaN", "Infinity", "-Infinity", "1e999", "-1e999"])
def test_non_finite_numbers_rejected_on_statuses(client, master, p1, literal):
    """Nessuno deve poter salvare un valore non finito: ogni lettura della scheda finirebbe in 500. Gli «effetti»
    scritti a mano non esistono più (D52): ciò che si applica è uno status del catalogo, con intensità e durata."""
    kid = cid(client, p1, "Kelvin")
    url = f"/api/status/portatori/pg/{kid}"
    for field in ("valore", "durata_s", "stack"):
        r = raw_post(client, url, master, f'{{"status":"Veleno","{field}":{literal}}}')
        assert r.status_code == 422, (field, r.status_code, r.text)
    assert client.get(f"/api/characters/{kid}", headers=p1).status_code == 200
    assert client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).status_code == 200


@pytest.mark.parametrize("literal", ["NaN", "Infinity", "1e999"])
def test_non_finite_numbers_rejected_everywhere(client, master, literal):
    kid = cid(client, master, "Kelvin")
    url = f"/api/characters/{kid}"
    for body in (f'{{"resources":{{"hp":{literal},"mp":1,"sp":1}}}}',
                 f'{{"item_bonus":{{"hp":{literal}}}}}',
                 f'{{"equip":{{"difesa":{literal}}}}}',
                 f'{{"exp_pct":{literal}}}'):
        r = raw_post(client, url, master, body, method="PATCH")
        assert r.status_code == 422, (body, r.status_code, r.text)
    r = raw_post(client, "/api/rules/preview", master, f'{{"stats":[{{"code":"STR","iniziale":{literal}}}]}}')
    assert r.status_code == 422
    assert client.get(url, headers=master).status_code == 200


def test_num_is_finite():
    assert rules.num(float("inf")) == 0 and rules.num(float("-inf")) == 0 and rules.num("nan") == 0
    assert rules.num(10 ** 400) == 0  # OverflowError → 0, non 500
    assert rules.num("1e999") == 0


@pytest.mark.parametrize("kind", ["damage", "heal", "spend_mp", "spend_sp"])
def test_huge_combat_amounts(client, p1, kind):
    kid = cid(client, p1, "Kelvin")
    for amount in (10 ** 400, 10 ** 30, 2 ** 63):
        r = client.post(f"/api/characters/{kid}/combat/action", headers=p1, json={"type": kind, "amount": amount})
        assert r.status_code == 422, (amount, r.status_code)
    for amount in (0, -1, 1.5, "abc", None):  # "10" e true passano per coercizione (Pydantic lax): innocuo
        r = client.post(f"/api/characters/{kid}/combat/action", headers=p1, json={"type": kind, "amount": amount})
        assert r.status_code == 422, amount


def test_huge_ints_in_master_patch(client, master):
    kid = cid(client, master, "Kelvin")
    for body in ({"level": 10 ** 20}, {"corone": 10 ** 20}, {"scellini": 2 ** 63}, {"level": 0}, {"corone": -1}):
        r = client.patch(f"/api/characters/{kid}", headers=master, json=body)
        assert r.status_code == 422, (body, r.status_code, r.text)
    assert client.get(f"/api/characters/{kid}", headers=master).status_code == 200


def test_huge_alloc_in_distribute(client, p1):
    kid = cid(client, p1, "Kelvin")
    for alloc in ({"STR": 10 ** 30}, {"STR": -5, "DEX": 10}, {"XYZ": 1}, {}, {"STR": 0}):
        r = client.post(f"/api/characters/{kid}/distribute", headers=p1, json={"alloc": alloc})
        assert r.status_code == 422, alloc


# ---------------------------------------------------------------- testi lunghi, unicode, JSON malformato

def test_long_strings(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    url = f"/api/status/portatori/pg/{kid}"
    assert client.post(url, headers=master, json={"status": "x" * 61}).status_code == 422  # non è nel catalogo
    r = client.post(url, headers=master, json={"status": "Veleno", "chiave": "y" * 100_000})
    assert r.status_code == 422
    r = client.post(f"/api/table/characters/{kid}/rolls", headers=p1, json={"call": "sopra", "reason": "z" * 10_000})
    assert r.status_code == 422


def test_body_size_limit(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    big = '{"reason":"' + "a" * 3_000_000 + '"}'
    r = raw_post(client, f"/api/table/characters/{kid}/rolls", p1, big)
    assert r.status_code == 413
    big = '{"name":"X","knows":"' + "a" * 3_000_000 + '"}'
    assert raw_post(client, "/api/npcs", master, big).status_code == 413
    # i payload normali passano
    assert client.post("/api/npcs", headers=master, json={"name": "Ok", "knows": "a" * 10_000}).status_code == 201


def test_unicode_and_emoji(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    reason = "Tiro 🎲 per l'Ælfwine — 测试 \u200b ‮gnirts"
    r = client.post(f"/api/table/characters/{kid}/rolls", headers=p1, json={"call": "sopra", "reason": reason})
    assert r.status_code == 201 and r.json()["reason"] == reason
    n = client.post("/api/npcs", headers=master, json={"name": "Ñandú 🐉", "razza_nome": "Drago"}).json()
    assert n["name"] == "Ñandú 🐉" and n["race"] == "Drago" and n["razza"]["id"]  # la razza nasce al volo (D6)
    assert client.post("/api/npcs", headers=master, json={"name": "Altro", "race": "Drago"}).status_code == 422
    # nomi PG: solo lettere e numeri, niente emoji né spazi
    body = {"name": "Drago🐉", "classe_id": id_classe("Guerriero"), "regno_id": "valeria",
            "stats": {"STR": 15, "DEX": 15, "VIT": 15, "INT": 15}}
    assert client.post("/api/characters", headers=p1, json=body).status_code == 422
    body["name"] = "Ærwen"
    assert client.post("/api/characters", headers=p1, json=body).status_code == 201
    body["name"] = "ærwen"  # duplicato a meno delle maiuscole
    assert client.post("/api/characters", headers=p1, json=body).status_code == 422


@pytest.mark.parametrize("body", ['{"type":"damage","amount":5', '{"type":', "[]", "null", '"x"', "", "{'a':1}",
                                  '{"type":"damage","amount":5}}', "\xff\xfe"])
def test_malformed_json(client, p1, body):
    kid = cid(client, p1, "Kelvin")
    r = raw_post(client, f"/api/characters/{kid}/combat/action", p1, body.encode("utf-8", "surrogatepass")
                 if isinstance(body, str) else body)
    assert r.status_code in (400, 422), r.status_code
    assert isinstance(r.json()["detail"], str)


def test_wrong_types_and_nonexistent_ids(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    assert client.patch(f"/api/characters/{kid}", headers=p1, json=[1, 2]).status_code == 422
    assert client.patch(f"/api/characters/{kid}", headers=p1, json={"resources": "full"}).status_code == 422
    assert client.patch(f"/api/characters/{kid}", headers=p1, json={"combat": {"position": "Cielo"}}).status_code == 422
    assert client.patch(f"/api/characters/{kid}", headers=p1, json={"combat": {"position": "Mischia", "turn": 9}}).status_code == 422
    assert client.get("/api/characters/abc", headers=p1).status_code == 422
    assert client.get("/api/characters/-1", headers=p1).status_code == 404
    assert client.get(f"/api/characters/{2 ** 70}", headers=p1).status_code == 422  # prima: 500 (OverflowError SQLite)
    assert client.patch(f"/api/npcs/{2 ** 70}", headers=master, json={"name": "x"}).status_code == 422
    assert client.delete(f"/api/characters/{kid}/combat/effects/99", headers=p1).status_code == 404
    assert client.delete(f"/api/characters/{kid}/combat/effects/-1", headers=p1).status_code == 404
    assert client.patch("/api/npcs/999999", headers=master, json={"name": "x"}).status_code == 404
    assert client.patch("/api/issues/999999", headers=master, json={"resolved": True}).status_code == 404
    assert client.delete("/api/table/requests/999999", headers=master).status_code == 404
    assert client.post("/api/table/requests", headers=master, json={"char_id": 999999, "what": "xx"}).status_code == 404
    r = client.post(f"/api/table/characters/{kid}/rolls", headers=p1, json={"call": "sopra", "request_id": 999999})
    assert r.status_code == 201 and r.json()["request_id"] is None
    assert client.get("/api/table/rolls?limit=100000", headers=p1).status_code == 422
    assert client.get("/api/table/rolls?limit=0", headers=p1).status_code == 422


def test_master_patch_lists_edge_cases(client, master):
    kid = cid(client, master, "Kelvin")
    url = f"/api/characters/{kid}"
    c = client.get(url, headers=master).json()
    stats = [{k: v for k, v in r.items() if k not in ("total",)} for r in c["stats"]]
    assert client.patch(url, headers=master, json={"stats": []}).status_code == 422          # basi rimosse
    assert client.patch(url, headers=master, json={"stats": stats + [stats[0]]}).status_code == 422  # duplicato
    neg = [{**r, "altro": -10_000} if r["code"] == "STR" else r for r in stats]
    assert client.patch(url, headers=master, json={"stats": neg}).status_code == 422          # totale negativo
    assert client.patch(url, headers=master, json={"titles": [{"name": "", "rarity": "Raro"}]}).status_code == 422
    assert client.patch(url, headers=master, json={"titles": [{"name": "T", "rarity": "Inventata"}]}).status_code == 422
    # liste vuote ammesse, togliendo esplicitamente gli elementi (D35)
    ids = lambda f: [x["id"] for x in c[f]]  # noqa: E731
    # passi 9 e 10 (D59): titoli e talenti scritti sulla scheda non si modificano più; la regola si prova sulle missioni
    assert c["quests"] and client.patch(url, headers=master, json={"quests": []}).status_code == 422
    r = client.patch(url, headers=master, json={"quests": [], "pets": [], "curses": [],
                                                 "rimossi": {f: ids(f) for f in ("quests", "pets", "curses") if c[f]}})
    assert r.status_code == 200 and r.json()["quests"] == []


# ---------------------------------------------------------------- risorse, morte, livello

def test_resources_bounds(client, p1):
    kid = cid(client, p1, "Kelvin")
    url = f"/api/characters/{kid}"
    mx = {d["key"]: d["value"] for d in client.get(url, headers=p1).json()["derived"]}
    assert client.patch(url, headers=p1, json={"resources": {"hp": -1, "mp": 0, "sp": 0}}).status_code == 422
    assert client.patch(url, headers=p1, json={"resources": {"hp": mx["hp"] + 1, "mp": 0, "sp": 0}}).status_code == 422
    assert client.patch(url, headers=p1, json={"resources": {"hp": 1, "mp": 0, "sp": 0, "ki": 5}}).status_code == 422
    r = client.patch(url, headers=p1, json={"resources": {"hp": 0, "mp": 0, "sp": 0}})
    assert r.status_code == 200 and r.json()["resources"]["hp"] == 0
    # danno oltre gli HP: resta 0
    r = client.post(f"{url}/combat/action", headers=p1, json={"type": "damage", "amount": 10 ** 9})
    assert r.status_code == 200 and r.json()["resources"]["hp"] == 0
    # spendere più di quanto si ha
    r = client.post(f"{url}/combat/action", headers=p1, json={"type": "spend_mp", "amount": 1})
    assert r.status_code == 422
    r = client.post(f"{url}/combat/action", headers=p1, json={"type": "spend_ki", "amount": 1})
    assert r.status_code == 422  # Kelvin non ha KI
    r = client.post(f"{url}/combat/action", headers=p1, json={"type": "heal", "amount": 10 ** 9})
    assert r.status_code == 200 and r.json()["resources"]["hp"] == mx["hp"]


def test_death_at_low_level_and_repeated(client, p1):
    body = {"name": "Novizio", "classe_id": id_classe("Mago"), "regno_id": "qadesh",
            "stats": {"STR": 10, "DEX": 10, "VIT": 15, "INT": 25}}
    c = client.post("/api/characters", headers=p1, json=body).json()
    url = f"/api/characters/{c['id']}"
    for _ in range(3):
        r = client.post(f"{url}/death", headers=p1, json={"hubris": True, "respawn": "here"})
        assert r.status_code == 200 and r.json()["level"] == 1 and r.json()["death"]["protected"]
        assert r.json()["resources"]["hp"] == 1
    for _ in range(3):
        client.post(f"{url}/level-up", headers=p1)
    r = client.post(f"{url}/death", headers=p1, json={"hubris": True})
    assert r.json()["level"] == 1 and r.json()["exp_pct"] == 0  # 4 − 3 = 1, mai sotto 1
    assert client.post(f"{url}/death", headers=p1, json={"respawn": "altrove"}).status_code == 422
    # i punti investiti restano ma il residuo non va sotto zero
    assert r.json()["free_points"]["left"] >= 0


def test_status_bounds(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    url = f"/api/status/portatori/pg/{kid}"
    for durata in (0, -1, 1.5, 366 * 24 * 3600 + 1):
        assert client.post(url, headers=master, json={"status": "Veleno", "durata_s": durata}).status_code == 422
    for stack in (0, 100, 1.5):
        assert client.post(url, headers=master, json={"status": "Veleno", "stack": stack}).status_code == 422
    assert client.post(url, headers=master, json={"status": "   "}).status_code == 422
    assert client.post(url, headers=master, json={"status": "Veleno", "visibile": "forse"}).status_code == 422
    for valore in (10 ** 10, -10 ** 10):
        assert client.post(url, headers=master, json={"status": "Veleno", "valore": valore}).status_code == 422
    # la vecchia rotta degli effetti scritti a mano non c'è più
    assert client.post(f"/api/characters/{kid}/combat/effects", headers=p1,
                       json={"name": "X", "kind": "good", "turns": 1}).status_code == 405


# ---------------------------------------------------------------- equipaggiamento

def test_equipment_edge_cases(client, master):
    kid = cid(client, master, "Kelvin")
    base = f"/api/characters/{kid}/equipment"
    c = client.get(f"/api/characters/{kid}", headers=master).json()
    bag = [i for i in c["inventory"] if not i["slot"]]
    assert client.post(f"{base}/equip", headers=master, json={"item_id": "inesistente"}).status_code == 422
    assert client.post(f"{base}/equip", headers=master, json={"item_id": ""}).status_code == 422
    assert client.post(f"{base}/equip", headers=master, json={"item_id": "x", "slot": "coda"}).status_code == 422
    assert client.post(f"{base}/unequip", headers=master, json={"slot": "coda"}).status_code == 422
    assert client.post(f"{base}/move", headers=master, json={"from_slot": "testa", "to_slot": "testa"}).status_code == 422
    coins = next(i for i in c["inventory"] if i["type"] == "Monete")
    r = client.post(f"{base}/equip", headers=master, json={"item_id": coins["id"]})
    assert r.status_code == 422 and "non equipaggiabile" in r.json()["detail"]
    # quantità 0 e quantità > 1 su un oggetto equipaggiabile
    inv = [{k: v for k, v in i.items() if k != "unmet"} for i in c["inventory"]]
    eq = next((i for i in inv if i["equip_type"] and i["slot"]), None)
    if eq is not None:
        for qty in (0, 2):
            bad = [{**i, "qty": qty} if i["id"] == eq["id"] else i for i in inv]
            r = client.patch(f"/api/characters/{kid}", headers=master, json={"inventory": bad})
            assert r.status_code == 422 and "quantità 1" in r.json()["detail"], qty
    neg = [{**inv[0], "qty": -1}, *inv[1:]]
    assert client.patch(f"/api/characters/{kid}", headers=master, json={"inventory": neg}).status_code == 422
    assert bag is not None


# ---------------------------------------------------------------- rules/preview

def test_preview_requires_login(client, p1):
    stats = [{"code": "STR", "iniziale": 10}]
    assert client.post("/api/rules/preview", json={"stats": stats}).status_code == 401
    assert client.post("/api/rules/preview", headers=p1, json={"stats": stats}).status_code == 200
    assert client.post("/api/rules/preview", headers=p1, json={"stats": stats * 500}).status_code == 422


def test_login_endpoint_still_works_for_all_seed_users(client):
    for u in ["master"] + [f"giocatore{i}" for i in range(1, 7)]:
        login(client, u)
