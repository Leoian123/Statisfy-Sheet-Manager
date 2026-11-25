"""Modifica completa della scheda da parte del Master (PATCH /api/characters/{id})."""
from test_api import kelvin_id


def get(client, h, kid):
    return client.get(f"/api/characters/{kid}", headers=h).json()


def patch(client, h, kid, body):
    return client.patch(f"/api/characters/{kid}", json=body, headers=h)


def test_master_edits_level_exp_header(client, master):
    kid = kelvin_id(client, master)
    r = patch(client, master, kid, {"level": 100, "exp_pct": 42.5, "regno": "Qadesh", "pvp": "Rosso",
                                     "gilda": {"nome": "Lanterne", "ruolo": "Capo"}, "corone": 7, "scellini": 3})
    assert r.status_code == 200, r.text
    c = r.json()
    assert (c["level"], c["exp_pct"], c["regno"], c["pvp"], c["corone"]) == (100, 42.5, "Qadesh", "Rosso", 7)
    assert c["free_points"]["total"] == 990 and c["power_rank"] == "Guerriero Scelto"
    assert patch(client, master, kid, {"level": 0}).status_code == 422
    assert patch(client, master, kid, {"exp_pct": 101}).status_code == 422


def test_master_edits_stats(client, master):
    kid = kelvin_id(client, master)
    stats = get(client, master, kid)["stats"]
    vit = next(r for r in stats if r["code"] == "VIT")
    vit["altro"] = 100  # VIT 186 → 286
    stats.append({"code": "FED", "name": "Fede", "kind": "avanzata", "iniziale": 5, "creazione": 0, "investiti": 0,
                  "levelup": 0, "altro": 0, "titoli": 0, "note": "  "})
    r = patch(client, master, kid, {"stats": stats})
    assert r.status_code == 200, r.text
    c = r.json()
    assert c["totals"]["VIT"] == 286 and c["totals"]["FED"] == 5
    assert next(x for x in c["stats"] if x["code"] == "FED")["note"] is None
    assert next(d for d in c["derived"] if d["key"] == "hp")["value"] == 100 + 286 * 15
    # `total` inviato dal client viene ignorato e ricalcolato
    stats[0]["total"] = 1
    assert patch(client, master, kid, {"stats": stats}).json()["stats"][0]["total"] == 170


def test_stats_rules(client, master):
    kid = kelvin_id(client, master)
    stats = get(client, master, kid)["stats"]
    no_str = [r for r in stats if r["code"] != "STR"]
    r = patch(client, master, kid, {"stats": no_str})
    assert r.status_code == 422 and "STR" in r.json()["detail"]
    dup = stats + [dict(stats[4])]
    assert "duplicate" in patch(client, master, kid, {"stats": dup}).json()["detail"]
    bad_kind = [dict(r, kind="base") if r["code"] == "FIN" else r for r in stats]
    assert patch(client, master, kid, {"stats": bad_kind}).status_code == 422
    bad_code = stats + [{"code": "fe d", "name": "x"}]
    assert patch(client, master, kid, {"stats": bad_code}).status_code == 422
    # «Oggetti» è calcolata: non si scrive
    with_items = [dict(r, oggetti=5) if r["code"] == "DEX" else r for r in stats]
    r = patch(client, master, kid, {"stats": with_items})
    assert r.status_code == 422 and "Oggetti" in r.json()["detail"]


def test_stats_lower_max_clamps_resources(client, master):
    kid = kelvin_id(client, master)
    stats = get(client, master, kid)["stats"]
    for r in stats:
        if r["code"] == "VIT":
            r["investiti"] = 0  # VIT 186 → 111, HP max 1765
    c = patch(client, master, kid, {"stats": stats}).json()
    assert c["resources"]["hp"] == 1765
    r = patch(client, master, kid, {"resources": {"hp": 1766, "mp": 0, "sp": 0}})
    assert r.status_code == 422 and "HP oltre il massimo" in r.json()["detail"]
    assert patch(client, master, kid, {"resources": {"hp": 1765, "mp": 10, "sp": 0}}).status_code == 200


def test_master_edits_lists(client, master):
    kid = kelvin_id(client, master)
    body = {
        # passi 9 e 10 (D59): titoli e talenti scritti sulla scheda sono un dato di prima e non si modificano più (vedi sotto)
        "skills": [{"name": "Cooking", "lvl": 10, "pct": "MAX", "type": "Craft"}, {"name": "Nuoto", "lvl": 1, "pct": 5}],
        "active_skills": [{"name": "Urlo", "effect": "Spaventa", "lvl": 2, "pct": 50, "cost": "10 SP", "cd": 2}],
        "inventory": [{"name": "Elmo", "rarity": "Raro", "type": "Armatura", "equip_type": "elmo", "stats": {"VIT": 8},
                       "qty": 1, "weight": 3, "slot": "testa", "id": "it-elmo"}],
        "pets": [{"name": "Celsius", "species": "Topo", "lvl": 57, "passive": "Gelo",
                  "skills": [{"name": "Morso", "lvl": 7, "pct": 0}]}],
        "curses": [{"name": "Braccio", "desc": "d", "bonus": "b", "malus": "m"}],
        "quests": [{"name": "Wyrm", "progress": "3/3", "reward": "Uovo", "rarity": ""}],
        "reputation": [{"scope": "PNG", "target": "Marta", "value": -4, "range": 10, "label": "Sospetto"}],
    }
    before = get(client, master, kid)
    kept = {k: {it.get("id") for it in v} for k, v in body.items()}
    body["rimossi"] = {k: [x["id"] for x in before[k] if x["id"] not in kept[k]] for k in kept
                       if any(x["id"] not in kept[k] for x in before[k])}
    r = patch(client, master, kid, body)
    assert r.status_code == 200, r.text
    c = r.json()
    for k, v in body.items():
        if k == "rimossi":
            continue
        assert all(it.get("id") for it in c[k]), k  # ogni elemento ha un id (D35)
        if k == "inventory":  # l'inventario torna normalizzato (campi di default aggiunti): confronto sui campi inviati
            assert [{f: it[f] for f in sent} for it, sent in zip(c[k], v)] == v, k
        else:
            assert [{f: x for f, x in it.items() if f != "id"} for it in c[k]] == v, k
    # campi dell'oggetto (slot, id) conservati
    assert get(client, master, kid)["inventory"][0]["slot"] == "testa"


def test_list_rules(client, master):
    kid = kelvin_id(client, master)
    cases = [
        {"titles": [{"name": "X", "rarity": "Leggendaria", "bonus": {}}]},
        {"titles": [{"name": "X", "rarity": "Raro", "bonus": {"XYZ": 1}}]},
        {"skills": [{"name": "X", "lvl": 11, "pct": 0}]},
        {"skills": [{"name": "X", "lvl": 1, "pct": 120}]},
        {"skills": [{"name": "", "lvl": 1, "pct": 0}]},
        {"active_skills": [{"name": "X", "lvl": 0}]},
        {"active_skills": [{"name": "X", "lvl": 1, "cd": -1}]},
        {"inventory": [{"name": "X", "rarity": "Raro", "qty": -1}]},
        {"inventory": [{"name": "X", "rarity": "Raro", "stats": {"ABC": 2}}]},
        {"pets": [{"name": "X", "lvl": 1, "skills": [{"name": "Y", "lvl": 12, "pct": 0}]}]},
        {"quests": [{"name": "X", "rarity": "Rarissimo"}]},
        {"reputation": [{"target": "X", "value": 11, "range": 10}]},
        {"reputation": [{"target": "X", "value": 1, "range": -1}]},
    ]
    for body in cases:
        r = patch(client, master, kid, body)
        assert r.status_code == 422, (body, r.text)
        assert isinstance(r.json()["detail"], str)
    # nessuna modifica parziale salvata
    assert get(client, master, kid)["titles"][0]["name"] == "Artigiano Talentuoso"


def test_player_read_only_on_master_fields(client, p1):
    kid = kelvin_id(client, p1)
    for body in ({"level": 99}, {"stats": []}, {"skills": []}, {"inventory": []}, {"reputation": []}):
        r = patch(client, p1, kid, body)
        assert r.status_code == 403, body
    assert patch(client, p1, kid, {"classe": "Mago"}).status_code == 403  # dato di prima (passo 11): al Master 422
    assert patch(client, p1, kid, {"resources": {"hp": 99999, "mp": 0, "sp": 0}}).status_code == 422


# ---- Passo 0b (D35): ogni elemento delle liste ha un id stabile e il PATCH lo conserva ----

from app import rules  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.models import Character  # noqa: E402
from app.seed import migrate  # noqa: E402


def test_every_list_element_has_an_id(client, master):
    for ch in client.get("/api/characters", headers=master).json():
        c = get(client, master, ch["id"])
        for f in rules.LIST_FIELDS:
            assert all(it.get("id") for it in c[f]), (c["name"], f)
            assert len({it["id"] for it in c[f]}) == len(c[f]), (c["name"], f)


def test_editing_one_element_keeps_every_id(client, master):
    # passi 9 e 10 (D59): titoli e talenti scritti sulla scheda non si modificano più; la stessa regola si prova sui famigli
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    before = {f: [it["id"] for it in c[f]] for f in ("pets", "inventory")}
    titles = c["pets"]
    titles[0] = {**titles[0], "lvl": 58}
    inv = c["inventory"]
    inv[1] = {**inv[1], "weight": 9}
    r = patch(client, master, kid, {"pets": titles, "inventory": inv})
    assert r.status_code == 200, r.text
    after = r.json()
    assert {f: [it["id"] for it in after[f]] for f in before} == before
    assert after["equipped"] == c["equipped"]  # gli oggetti indossati restano indossati


def test_new_element_gets_an_id_and_others_stay(client, master):
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    old = [t["id"] for t in c["pets"]]
    r = patch(client, master, kid, {"pets": c["pets"] + [{"name": "Nuovo", "species": "Lupo", "lvl": 1}]})
    assert r.status_code == 200, r.text
    ids = [t["id"] for t in r.json()["pets"]]
    assert ids[:-1] == old and ids[-1] and ids[-1] not in old
    # lo stesso elemento rimandato con il suo id resta quello
    again = patch(client, master, kid, {"pets": r.json()["pets"]}).json()
    assert [t["id"] for t in again["pets"]] == ids


def test_removal_is_explicit(client, master):
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    # sui famigli, perché titoli e talenti scritti sulla scheda non si modificano più (passi 9 e 10, D59)
    first, rest = c["pets"][0], c["pets"][1:]
    r = patch(client, master, kid, {"pets": rest})
    assert r.status_code == 422 and first["name"] in r.json()["detail"] and "rimossi" in r.json()["detail"]
    r = patch(client, master, kid, {"pets": rest, "rimossi": {"pets": [first["id"]]}})
    assert r.status_code == 200, r.text
    assert [t["id"] for t in r.json()["pets"]] == [t["id"] for t in rest]


def test_list_ids_are_checked(client, master):
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    t = c["pets"]
    cases = [
        {"pets": t + [{"id": "el-inventato", "name": "X", "lvl": 1}]},  # id sconosciuto
        {"pets": t + [dict(t[0])]},                                              # stesso id due volte
        {"pets": t, "rimossi": {"pets": ["el-nessuno"]}},                     # rimosso che non c'è
        {"pets": t, "rimossi": {"pets": [t[0]["id"]]}},                       # inviato e rimosso
        {"rimossi": {"pets": [t[0]["id"]]}},                                    # lista non inviata
        {"pets": t, "rimossi": {"stats": ["x"]}},                               # campo non lista
    ]
    for body in cases:
        assert patch(client, master, kid, body).status_code == 422, body
    assert [x["id"] for x in get(client, master, kid)["pets"]] == [x["id"] for x in t]


def test_player_cannot_remove(client, p1):
    kid = kelvin_id(client, p1)
    c = get(client, p1, kid)
    assert patch(client, p1, kid, {"rimossi": {"pets": [c["pets"][0]["id"]]}}).status_code == 403


def test_ids_assigned_on_every_save_and_by_migration(client):
    with SessionLocal() as db:
        c = db.query(Character).filter_by(name="Kelvin").one()
        c.titles = [*c.titles, {"name": "Scritto da un altro percorso", "rarity": "Raro", "bonus": {}}]
        db.commit()
        db.refresh(c)
        assert c.titles[-1]["id"].startswith("el-")
        # un DB vecchio, senza id: la migrazione li assegna e la seconda volta non cambia nulla
        from sqlalchemy import update
        db.execute(update(Character).where(Character.id == c.id).values(skills=[{"name": "Vecchia", "lvl": 1}]))
        db.commit()
        db.expire_all()
        assert "id" not in db.get(Character, c.id).skills[0]
        assert migrate(db) >= 1
        assert db.get(Character, c.id).skills[0]["id"].startswith("el-")
        assert migrate(db) == 0


def test_old_sheet_titles_are_read_only(client, master, p1):
    """Passo 9 (D59): i titoli scritti sulla scheda prima del catalogo restano leggibili e non si modificano più."""
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    assert c["titles"] and c["titoli"]
    r = patch(client, master, kid, {"titles": c["titles"]})
    assert r.status_code == 422 and "titolo del catalogo" in r.json()["detail"]
    assert patch(client, master, kid, {"pets": c["pets"], "rimossi": {"titles": [c["titles"][0]["id"]]}}).status_code == 422
    assert patch(client, p1, kid, {"titles": c["titles"]}).status_code == 403  # un giocatore non arriva nemmeno lì
    assert get(client, master, kid)["titles"] == c["titles"]


def test_old_sheet_talents_are_read_only(client, master, p1):
    """Passo 10 (D18, D59): lo stesso per i talenti scritti sulla scheda prima del catalogo. Non si convertono: il PG
    di esempio li ha ancora tutti scritti e non possiede nessun talento del catalogo."""
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    assert len(c["talents"]) == 8 and c["talenti"] == []
    for corpo in ({"talents": c["talents"]}, {"talents": []},
                  {"talents": c["talents"] + [{"name": "Nuovo", "rarity": "Raro", "origin": "Lvl 80"}]},
                  {"pets": c["pets"], "rimossi": {"talents": [c["talents"][0]["id"]]}}):
        r = patch(client, master, kid, corpo)
        assert r.status_code == 422 and "talento del catalogo" in r.json()["detail"], corpo
    assert patch(client, p1, kid, {"talents": c["talents"]}).status_code == 403  # un giocatore non arriva nemmeno lì
    assert patch(client, p1, kid, {"rimossi": {"talents": [c["talents"][0]["id"]]}}).status_code == 403
    assert get(client, master, kid)["talents"] == c["talents"]
