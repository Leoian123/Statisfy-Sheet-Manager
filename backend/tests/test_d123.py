"""D123: «Provocazione» e «Legame» restano status; il «chi» non serve sulle passive.

- «Guardiano»: un'abilità passiva con innesco «quando viene colpito» che applica «Provocazione» (lo status «Provocato»
  del catalogo, comportamento `provocazione`) a chi ha colpito. Chi ha colpito riceve lo status rivolto verso il
  Guardiano (la sua `fonte`) ed è costretto a colpire lui.
- Una passiva con il comportamento «Provocazione» o «Legame» non si salva: l'editor indica lo status (D121).
- L'«Aura» del paladino con due compagni (i tre hanno lo status; il paladino cade e lo status sparisce dai compagni)
  è in tests/test_d124_d126.py (`test_the_aura_reaches_the_paladin_and_two_companions_and_remembers_its_origin`,
  `test_the_paladin_falls_and_the_aura_leaves_the_companions`): non si ripete qui."""
import random

from app import engine as E
from app.mech_templates import E as EFF, F, M
from test_d105_d106 import colpisci, del_catalogo, hp, passiva
from test_engine import ab, base_state

GUARDIANO = passiva(EFF("status_applica", lato="nemico", evento="quando_colpito", status="Provocato", turni=2))
MORSO = M(EFF("danno", F("fissa", tipo="fisico", min=100)), tipo="attacco", mp=0, tiro_colpire=False)


def provocazioni(c) -> list[dict]:
    return [x for x in c["status"] if (x.get("mod") or {}).get("provocazione")]


def test_guardian_provokes_who_hit_him_and_the_provoked_must_hit_the_guardian():
    s = base_state([del_catalogo("Guardiano", GUARDIANO, 7, 70)], enemy_abilities=[ab("Morso", MORSO)])
    lupo = s["combattenti"]["n1"]
    assert not provocazioni(lupo)
    colpisci(s, chi="n1", bersaglio="p1")                                         # il Guardiano viene colpito
    [st] = provocazioni(lupo)
    assert st["fonte"] == "p1" and st["nome"] == "Provocato"                     # rivolta verso il Guardiano
    assert st["abilita"] == {"istanza": 7, "voce": 70}                           # l'origine è la passiva (D55)
    assert not provocazioni(s["combattenti"]["n2"])                              # solo chi ha colpito
    prima_p1, prima_p2 = hp(s, "p1"), hp(s, "p2")
    E.act(s, {"attore": "n1", "abilita": "Morso", "bersagli": ["p2"], "forza": True}, random.Random(3), reactions=False)
    assert hp(s, "p2") == prima_p2 and hp(s, "p1") == prima_p1 - 100              # costretto a colpire il Guardiano
    assert any("è provocato" in r["t"] for r in s["registro"])


def test_guardian_is_saved_from_the_editor_and_points_to_the_status_by_id(client, master):
    r = client.post("/api/abilita", json={"tipo": "passiva", "nome": "Guardiano", "mech": GUARDIANO}, headers=master)
    assert r.status_code == 201, r.text
    a = next(x for x in r.json()["abilita"] if x["id"] == r.json()["id"])
    [eff] = a["mech"]["effetti"]
    assert eff["trigger"]["evento"] == "quando_colpito" and isinstance(eff["azione"]["applicazione"]["status_id"], int)


def test_a_passive_with_provocation_or_bond_behaviour_is_refused_and_points_to_the_status(client, master):
    for flag in ("provocazione", "legame"):
        r = client.post("/api/abilita", json={"tipo": "passiva", "nome": f"Passiva {flag}", "flags": [flag]},
                        headers=master)
        assert r.status_code == 422 and "status" in r.json()["detail"], r.text
    r = client.post("/api/abilita", json={"tipo": "passiva", "nome": "Da completare"}, headers=master)
    aid = r.json()["id"]
    for flag in ("provocazione", "legame"):
        r = client.patch(f"/api/abilita/{aid}", json={"flags": [flag]}, headers=master)
        assert r.status_code == 422 and "status" in r.json()["detail"], r.text
