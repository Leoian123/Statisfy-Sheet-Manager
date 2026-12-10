"""Regole di docs/migrazione/REGOLE/miracoli.md che non avevano un test: i modificatori del bersaglio valgono sugli
effetti di un miracolo come su ogni altro (D27), e costo, ricarica e usi sono proprietà del miracolo come di ogni
abilità (D16, D73, D86)."""
import random

import pytest

from app import engine as E
from app.mech_templates import E as EFF, F, M
from test_engine import ab, base_state, use
from test_passo7d import miracolo

RESISTENZA = 50  # la resistenza del bersaglio, in %
A = 100          # la potenza del miracolo: (1 + c × (grado − 1)) × (a + b × Fede) con grado 1, b = 0 → a


def _danno_su_resistente(abilita: dict) -> float:
    s = base_state([abilita])
    n1 = s["combattenti"]["n1"]
    n1["resistenze"] = {"Aqua": RESISTENZA}
    prima = n1["hp"]
    use(s, abilita["nome"])
    return prima - n1["hp"]


def test_target_resistances_apply_to_a_miracle_as_to_any_other_effect():
    """D27: la resistenza del bersaglio riduce il danno di un miracolo come quello di una skill dello stesso tipo."""
    mech = M(EFF("danno", {"base": "potenza", "pct": 100, "tipo": "Aqua"}), tipo="miracolo", tiro_colpire=False)
    del_miracolo = _danno_su_resistente(miracolo(a=A, b=0, fede=0, mech=mech))
    della_skill = _danno_su_resistente(ab("Getto", M(EFF("danno", F("fissa", tipo="Aqua", min=A)), tipo="skill", mp=0,
                                                     tiro_colpire=False)))
    atteso = A * (1 - RESISTENZA / 100)
    assert del_miracolo == pytest.approx(atteso, abs=1)
    assert della_skill == pytest.approx(del_miracolo, abs=1e-6)


def test_cost_cooldown_and_uses_are_properties_of_a_miracle_too():
    """D16, D73, D86: un miracolo paga il suo costo, va in ricarica e conta i suoi usi come ogni abilità."""
    costo = 30
    mech = M(EFF("cura", {"base": "potenza", "pct": 100}, lato="alleato"), tipo="miracolo", tiro_colpire=False,
             costi=[{"risorsa": "MP", "valore": costo, "per": "lancio"}], cooldown={"valore": 2, "unita": "turni"},
             usi={"n": 1, "per": "scontro"})
    s = base_state([miracolo(a=A, b=0, fede=0, mech=mech)])
    p1 = s["combattenti"]["p1"]
    mp = p1["mp"]
    use(s, "Cura", bersagli=("p2",))
    assert p1["mp"] == pytest.approx(mp - costo)
    assert p1["cooldown"] == {"Cura": 2} and p1["usi"] == {"Cura": 1}
    with pytest.raises(E.EngineError, match="è in ricarica"):
        E.act(s, {"attore": "p1", "abilita": "Cura", "bersagli": ["p2"], "forza": True}, random.Random(1))
    for _ in range(8):  # finita la ricarica resta il limite degli usi per scontro
        E.next_turn(s)
    assert not p1["cooldown"].get("Cura")
    with pytest.raises(E.EngineError):
        E.act(s, {"attore": "p1", "abilita": "Cura", "bersagli": ["p2"], "forza": True}, random.Random(1))
