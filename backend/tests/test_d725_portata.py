"""D725: un colpo in mischia vale fra due che sono in «Mischia». Chi è fuori portata si segna e si scrive nel registro;
il colpo si può fare lo stesso, con gli stessi numeri: giudica il Master."""
import random

import pytest

from app import engine as E
from app import rules
from app.mech_templates import E as EFF, F, M
from test_engine import ab as eab, base_state
from test_missioni import KELVIN


def _colpo(portata: str, nome="Colpo") -> dict:
    return eab(nome, M(EFF("danno", F("arma", tipo="fisico"), bers={"portata": portata}), tipo="skill", mp=0, tiro_colpire=False))


def _usa(portata: str, chi: str, su: str) -> tuple[float, list[str], dict]:
    s = base_state([_colpo(portata)])
    s["combattenti"]["p1"]["posizione"], s["combattenti"]["n1"]["posizione"] = chi, su
    pubblica = next(a for a in E.public(s, master=True)["combattenti"]["p1"]["abilita"] if a["nome"] == "Colpo")
    hp = s["combattenti"]["n1"]["hp"]
    E.act(s, {"attore": "p1", "abilita": "Colpo", "bersagli": ["n1"]}, random.Random(3))
    return (hp - s["combattenti"]["n1"]["hp"],
            [r["t"] for r in s["registro"] if r["t"].startswith("Fuori portata")], pubblica)


@pytest.mark.parametrize("chi", rules.POSITIONS)
@pytest.mark.parametrize("su", rules.POSITIONS)
def test_la_mischia_vale_solo_fra_due_in_mischia_e_non_ferma_il_colpo(chi, su):
    vicino, _, _ = _usa("mischia", "Mischia", "Mischia")
    danno, righe, ab = _usa("mischia", chi, su)
    lontano = (chi, su) != ("Mischia", "Mischia")
    assert ("n1" in ab["fuori_portata"]) is lontano and "n1" in ab["bersagli"]
    assert len(righe) == int(lontano)
    assert danno == vicino > 0  # avvisa e basta


@pytest.mark.parametrize("portata", ["distanza", "a_vista"])
def test_distanza_e_a_vista_arrivano_ovunque(portata):
    for su in rules.POSITIONS:
        _, righe, ab = _usa(portata, "Lunga distanza", su)
        assert righe == [] and ab["fuori_portata"] == []


def test_piu_effetti_sullo_stesso_bersaglio_scrivono_una_riga_sola():
    e = EFF("danno", F("arma", tipo="fisico"), bers={"portata": "mischia"})
    s = base_state([eab("Doppio", M(e, e, tipo="skill", mp=0, tiro_colpire=False))])
    s["combattenti"]["n1"]["posizione"] = "Elevato"
    E.act(s, {"attore": "p1", "abilita": "Doppio", "bersagli": ["n1"]}, random.Random(3))
    assert sum(r["t"].startswith("Fuori portata") for r in s["registro"]) == 1


def test_a_mani_nude_si_colpisce_in_mischia():
    assert E.mech_of(E.basic_attack([1, 2])).effetti[0].bersaglio.portata == "mischia"


def test_nello_scontro_la_posizione_della_plancia_conta_subito(client, master):
    r = client.patch(f"/api/characters/{KELVIN}", json={"combat": {"position": "Lunga distanza"}}, headers=master)
    assert r.status_code == 200, r.text
    r = client.post("/api/scontri", json={"pg_ids": [KELVIN], "creature": [{"name": "Lupo di prateria"}]}, headers=master)
    assert r.status_code in (200, 201), r.text
    cs = r.json()["state"]["combattenti"]
    lupo = next(c for c in cs.values() if c["lato"] == "nemici")
    morso = next(a for a in lupo["abilita"] if a["base"])
    assert morso["fuori_portata"] == [f"p{KELVIN}"] and f"p{KELVIN}" in morso["bersagli"]
