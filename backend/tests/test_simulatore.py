"""Simulatore di danno: confronto abilità, bersagli diversi, modificatori; le schede non cambiano."""
from conftest import dai_abilita, login

from app.mech_templates import TEMPLATES

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}


def give(client, master, char_id, name, mech=None, **extra):
    """Un'abilità del catalogo al grado 3 (passo 7c: il simulatore prova quelle): ritorna la sua chiave."""
    return dai_abilita(client, master, char_id, name, mech, grado=3, **extra)["chiave"]


def sim(client, master, **body):
    r = client.post("/api/simulatore", json=body, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def test_compare_abilities_against_spoken_target(client, master):
    give(client, master, 2, "Dardo", TPL[1])
    give(client, master, 2, "Cura", TPL[5])
    give(client, master, 2, "Richiamo")  # senza meccanica: non c'è nulla da simulare
    before = client.get("/api/characters/2", headers=master).json()["resources"]
    out = sim(client, master, attaccante={"tipo": "pg", "id": 2}, bersaglio={"tipo": "voce", "nome": "Wyrm", "hp": 40000})
    rows = {r["abilita"]: r for r in out["risultati"]}
    d = rows["Dardo"]
    assert d["tipo_valore"] == "danno" and 0 < d["min"] <= d["medio"] <= d["max"] * 2 and d["lanci"] >= 1
    assert d["costo_valore"] == 30 and d["per_costo"] > 0
    assert rows["Cura"]["tipo_valore"] == "cura" and rows["Cura"]["medio"] > 0
    assert "Richiamo" not in rows and d["id"].startswith("ist:")
    assert out["bersaglio"]["hp"] == 40000
    assert client.get("/api/characters/2", headers=master).json()["resources"] == before  # niente cambia


def test_resistance_grade_and_bonus_change_numbers(client, master):
    dardo = give(client, master, 2, "Dardo", TPL[1])
    base = sim(client, master, attaccante={"tipo": "pg", "id": 2}, bersaglio={"tipo": "voce"}, abilita=[dardo])["risultati"][0]
    res = sim(client, master, attaccante={"tipo": "pg", "id": 2}, bersaglio={"tipo": "voce", "resistenza": 50},
              abilita=[dardo])["risultati"][0]
    up = sim(client, master, attaccante={"tipo": "pg", "id": 2}, bersaglio={"tipo": "voce"}, abilita=[dardo],
             grado=6, bonus_danni=50)["risultati"][0]
    assert res["max"] < base["max"] < up["max"]
    assert up["max"] == base["max"] * 2 * 1.5 or abs(up["max"] - base["max"] * 3) <= 2  # grado 3 → 6, +50%


def test_creature_vs_pg_and_master_only(client, master):
    out = sim(client, master, attaccante={"tipo": "creatura", "nome": "Lupo", "level": 30, "rarity": "Raro"},
              bersaglio={"tipo": "pg", "id": 1})
    att = out["risultati"][0]
    assert att["abilita"] == "Attacco" and att["colpire"] is not None and att["lanci"] >= 1
    p1 = login(client, "giocatore1")
    assert client.post("/api/simulatore", json={"attaccante": {"tipo": "voce"}, "bersaglio": {"tipo": "voce"}},
                       headers=p1).status_code == 403
    opt = client.get("/api/simulatore/opzioni", headers=master).json()
    assert opt["pg"] and "Raro" in opt["rarita"]
