"""Scelta 5961: il bersaglio che cade a metà di un'abilità non la fa rifiutare, e ciò che resta non passa a un altro."""
import copy
import random

import pytest

from app import engine as E
from test_engine import TPL, ab, base_state


def danno(n, forma="singolo", **k):
    return {"trigger": {"evento": "al_lancio"}, "bersaglio": {"lato": "nemico", "forma": forma, "n": 2},
            "azione": {"op": "danno"}, "formula": {"base": "fissa", "min": n, "tipo": "magico"}, **k}


def mech(*effetti, **k):
    return {"v": 1, "tipo": "incantesimo", "tiro_colpire": False, "effetti": list(effetti), **k}


def usa(s, bersagli):
    return E.act(s, {"attore": "p1", "abilita": "X", "bersagli": bersagli}, random.Random(3))


def con_lupi(m, altri, hp=1000):
    """Eric con l'abilità X, il Lupo A e altri `altri` lupi in piedi."""
    s = base_state([ab("X", m)], hp=hp)
    for i in range(altri - 1):
        s["combattenti"][f"n{i + 3}"] = {**copy.deepcopy(s["combattenti"]["n2"]), "id": f"n{i + 3}"}
    if not altri:
        s["combattenti"]["n2"].update(vivo=False, hp=0)
    return s


def vita(s):
    return {k: c["hp"] for k, c in s["combattenti"].items() if k.startswith("n") and k != "n1"}


@pytest.mark.parametrize("altri", [0, 1, 2])
def test_i_colpi_multipli_si_perdono_su_chi_e_caduto(altri):
    s = con_lupi(TPL[2], altri)
    s["combattenti"]["n1"]["hp"] = 1
    prima = vita(s)
    assert usa(s, ["n1"])["esito"] == "ok"
    assert not s["combattenti"]["n1"]["vivo"] and vita(s) == prima


@pytest.mark.parametrize("forma", ["area", "catena"])
def test_nemmeno_un_area_passa_a_chi_non_era_stato_scelto(forma):
    s = con_lupi(mech(danno(50, forma), danno(50, forma)), 2, hp=40)
    prima = vita(s)
    usa(s, ["n1"])
    assert not s["combattenti"]["n1"]["vivo"] and vita(s) == prima


def test_gli_effetti_su_di_se_restano():
    cura = {"trigger": {"evento": "al_lancio"}, "bersaglio": {"lato": "se"}, "azione": {"op": "cura"},
            "formula": {"base": "fissa", "min": 70, "tipo": "magico"}}
    s = con_lupi(mech(danno(50), danno(50), cura), 2, hp=40)
    s["combattenti"]["p1"]["hp"] = 100
    usa(s, ["n1"])
    assert s["combattenti"]["p1"]["hp"] == 170


@pytest.mark.parametrize("altri", [1, 2])
@pytest.mark.parametrize("m", [mech(danno(50, ritardo=1)),
                               mech(danno(50), durata={"tipo": "canalizzato", "turni": 1}),
                               mech(danno(50), danno(50, trigger={"evento": "inizio_turno"}), durata={"tipo": "mantenuto"})],
                         ids=["bomba", "canalizzata", "mantenuta"])
def test_un_effetto_che_arriva_dopo_non_ferma_i_turni(m, altri):
    s = con_lupi(m, altri)
    usa(s, ["n1"])
    s["combattenti"]["n1"].update(vivo=False, hp=0)
    prima = vita(s)
    for _ in range(6):
        E.next_turn(s, random.Random(1))
    assert s["round"] >= 2 and vita(s) == prima


def test_chi_e_gia_a_terra_non_si_sceglie():
    s = con_lupi(TPL[2], 2)
    s["combattenti"]["n1"].update(vivo=False, hp=0)
    with pytest.raises(E.EngineError, match="Lupo A è inerme"):
        usa(s, ["n1"])
