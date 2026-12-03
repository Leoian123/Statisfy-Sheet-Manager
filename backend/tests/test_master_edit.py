"""Modifica completa della scheda da parte del Master (PATCH /api/characters/{id})."""
from conftest import id_regno
from test_api import kelvin_id


def get(client, h, kid):
    return client.get(f"/api/characters/{kid}", headers=h).json()


def patch(client, h, kid, body):
    return client.patch(f"/api/characters/{kid}", json=body, headers=h)


def test_master_edits_level_exp_header(client, master):
    kid = kelvin_id(client, master)
    r = patch(client, master, kid, {"level": 100, "exp_pct": 42.5, "cittadinanza_id": id_regno("qadesh"), "pvp": "Rosso"})
    assert r.status_code == 200, r.text
    c = r.json()
    # D298 (revisione 0067): la cittadinanza è un regno per id; la partenza non cambia
    assert (c["level"], c["exp_pct"], c["cittadinanza"]["nome"], c["pvp"]) == (100, 42.5, "Qadesh", "Rosso")
    assert c["regno_di_partenza"]["nome"] == "Valeria"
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
    # «Oggetti» è calcolata in lettura dagli oggetti, come «Titoli» (D164, D21): ciò che arriva si scarta
    with_items = [dict(r, oggetti=5) if r["code"] == "DEX" else r for r in stats]
    r = patch(client, master, kid, {"stats": with_items})
    assert r.status_code == 200 and next(x for x in r.json()["stats"] if x["code"] == "DEX")["oggetti"] == 0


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


def test_list_rules(client, master):
    """D344–D349 (revisione 0074): la scheda non ha più liste di elementi. I famigli sono esemplari legati
    (test_d344_d350.py): `pets` e `rimossi` sono un 422 che dice dove si fa adesso, per il Master come per tutti."""
    kid = kelvin_id(client, master)
    prima = get(client, master, kid)
    cases = [
        {"pets": [{"name": "X", "lvl": 1}]},
        {"rimossi": {"pets": ["el-1"]}},
        # D333 (revisione 0071): la reputazione e la gilda non si scrivono più sulla scheda
        {"reputation": [{"target": "X", "value": 1, "range": 10}]},
        {"gilda": {"nome": "Lanterne", "ruolo": "Capo"}},
    ]
    for body in cases:
        r = patch(client, master, kid, body)
        assert r.status_code == 422, (body, r.text)
        assert isinstance(r.json()["detail"], str) and "non esiste più" in r.json()["detail"]
    assert "/api/famigli" in patch(client, master, kid, {"pets": []}).json()["detail"]
    # nessuna modifica salvata
    assert get(client, master, kid) == prima


def test_player_read_only_on_master_fields(client, p1):
    kid = kelvin_id(client, p1)
    for body in ({"level": 99}, {"stats": []}):
        r = patch(client, p1, kid, body)
        assert r.status_code == 403, body
    # D107, D161: campi che non esistono più, per nessuno
    for body in ({"classe": "Mago"}, {"skills": []}, {"inventory": []}, {"corone": 1}, {"reputation": []},
                 {"gilda": {"nome": "X"}}, {"pets": []}):
        assert patch(client, p1, kid, body).status_code == 422, body
    # D225: le risorse a mano sono del Master
    assert patch(client, p1, kid, {"resources": {"hp": 99999, "mp": 0, "sp": 0}}).status_code == 403


def test_old_sheet_titles_and_talents_are_gone(client, master, p1):
    """D107: titoli e talenti scritti sulla scheda prima del catalogo non esistono più. Chi li invia, Master o
    giocatore, riceve un 422 che dice dove si fa adesso."""
    kid = kelvin_id(client, master)
    c = get(client, master, kid)
    assert "titles" not in c and "talents" not in c and c["titoli"] and c["talenti"] == []
    for campo, dove in (("titles", "Titoli"), ("talents", "Talenti")):
        for corpo in ({campo: []}, {campo: [{"name": "Nuovo", "rarity": "Raro"}]}):
            for h in (master, p1):
                r = patch(client, h, kid, corpo)
                assert r.status_code == 422 and f"«{campo}» non esiste più" in r.json()["detail"] and dove in r.json()["detail"], corpo
    assert get(client, master, kid) == c
