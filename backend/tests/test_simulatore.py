"""Il Simulatore è la stima del gesto unico (D224): `POST /api/gesto` con `modo` «stima» e senza `abilita` stima ogni
abilità di chi agisce sugli stessi bersagli (minimo, medio, massimo, colpire, critico, lanci, resa per costo), con le
ipotesi del Master (grado, bonus ai danni, risorse piene). Le schede non cambiano."""
import json

from conftest import dai_abilita, login

from app import rules
from app.mech_templates import TEMPLATES

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}
PIENE = {"risorse_piene": True}


def give(client, master, char_id, name, mech=None, **extra):
    """Un'abilità del catalogo al grado 3 (passo 7c: il simulatore prova quelle): ritorna la sua chiave."""
    return dai_abilita(client, master, char_id, name, mech, grado=3, **extra)["chiave"]


def sim(client, master, chi, bersaglio, abilita=None, ipotesi=PIENE) -> dict:
    corpo = {"chi": chi, "bersagli": [bersaglio], "modo": "stima", **({"ipotesi": ipotesi} if ipotesi else {}),
             **({"abilita": abilita} if abilita else {})}
    r = client.post("/api/gesto", json=corpo, headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def test_compare_abilities_against_spoken_target(client, master):
    give(client, master, 2, "Dardo", TPL[1])
    give(client, master, 2, "Cura", TPL[5])
    give(client, master, 2, "Richiamo")  # senza meccanica: non c'è nulla da simulare
    before = client.get("/api/characters/2", headers=master).json()["resources"]
    out = sim(client, master, {"tipo": "pg", "id": 2}, {"tipo": "voce", "nome": "Wyrm", "hp": 40000})
    rows = {r["abilita"]: r for r in out["risultati"]}
    d = rows["Dardo"]
    assert d["tipo_valore"] == "danno" and 0 < d["min"] <= d["medio"] <= d["max"] and d["lanci"] >= 1
    assert d["costo_valore"] == 30 and d["per_costo"] > 0
    assert rows["Cura"]["tipo_valore"] == "cura" and rows["Cura"]["medio"] > 0
    assert "Richiamo" not in rows and d["id"].startswith("ist:")
    assert d["bersagli"][0]["nome"] == "Wyrm"
    assert client.get("/api/characters/2", headers=master).json()["resources"] == before  # niente cambia


def test_resistance_grade_and_bonus_change_numbers(client, master):
    dardo = give(client, master, 2, "Dardo", TPL[1])
    chi = {"tipo": "pg", "id": 2}
    base = sim(client, master, chi, {"tipo": "voce"}, dardo)
    res = sim(client, master, chi, {"tipo": "voce", "resistenza": 50}, dardo)
    up = sim(client, master, chi, {"tipo": "voce"}, dardo, {**PIENE, "grado": 6, "bonus_danni": 50})
    assert res["max"] < base["max"] < up["max"]
    assert up["max"] == base["max"] * 2 * 1.5 or abs(up["max"] - base["max"] * 3) <= 2  # grado 3 → 6, +50%


def test_a_spoken_creature_acts_against_a_pg_and_hypotheses_are_master_only(client, master):
    """D224: anche un'entità «a voce» agisce (solo il Master): una creatura della scala, con il suo attacco."""
    out = sim(client, master, {"tipo": "voce", "nome": "Lupo", "livello": 30, "rarita": "Raro"}, {"tipo": "pg", "id": 1})
    att = out["risultati"][0]
    assert att["abilita"] == "Attacco" and att["colpire"] is not None and att["lanci"] >= 1
    p1 = login(client, "giocatore1")
    r = client.post("/api/gesto", json={"chi": {"tipo": "voce", "livello": 3}, "bersagli": [{"tipo": "voce"}]},
                    headers=p1)
    assert r.status_code == 403
    # le ipotesi sono del Master: il giocatore non le usa nemmeno per il proprio PG
    r = client.post("/api/gesto", headers=p1, json={"chi": {"tipo": "pg", "id": 1}, "bersagli": [{"tipo": "voce"}],
                                                     "ipotesi": {"grado": 5}})
    assert r.status_code == 403 and "ipotesi" in r.json()["detail"], r.text
    opt = client.get("/api/gesto/entita", headers=master).json()
    assert opt["chi"] and "Raro" in opt["rarita"]


def _voce(client, master, chiave, **bersaglio) -> dict:
    out = sim(client, master, {"tipo": "pg", "id": 2}, {"tipo": "voce", "hp": 100000, **bersaglio}, chiave)
    return {**out, "mezzo": (out["min"] + out["max"]) / 2}


def test_the_expected_value_doubles_the_hit_before_the_defence(client, master):
    """Il critico raddoppia il colpo, poi si toglie la difesa (engine.deal): contro chi è corazzato il valore atteso
    conta il colpo raddoppiato meno la difesa, non il doppio di ciò che passa."""
    fisico = json.loads(json.dumps(TPL[1]).replace('"tipo": "Vis"', '"tipo": "fisico"'))
    assert fisico != TPL[1]
    dardo = give(client, master, 2, "Colpo", fisico)
    nudo = _voce(client, master, dardo, evasione=0)
    molt = rules.regola("critico_moltiplicatore")
    p, c = nudo["colpire"] / 100, nudo["critico"] / 100
    assert c > 0
    assert abs(nudo["medio"] - p * nudo["mezzo"] * (1 + c * (molt - 1))) <= 1
    difesa = round(nudo["min"] * 0.9)
    armato = _voce(client, master, dardo, evasione=0, difesa=difesa)
    atteso = p * ((1 - c) * (nudo["mezzo"] - difesa) + c * (nudo["mezzo"] * molt - difesa))
    assert armato["min"] > 1 and abs(armato["medio"] - atteso) <= 1.5
