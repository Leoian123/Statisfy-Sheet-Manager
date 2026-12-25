"""D679: gli «Attacchi per turno» danno colpi d'arma in più; la parte che avanza si somma al turno dopo."""
import random

import pytest

from app import engine as E
from app import rules
from test_d528 import con
from test_engine import TPL, ab


def stato(attacchi=None, abilita=()):
    pg = E.combatant("p1", "Eric", "alleati", 5000, mp=5000, sp=500, arma=[50, 50], abilita=list(abilita),
                     stat_vals={"precisione": 100, "critico": 0, "iniziativa": 50,
                                **({} if attacchi is None else {"attacchi": attacchi})})
    n = E.combatant("n1", "Lupo", "nemici", 1e6, stat_vals={"evasione": 0, "iniziativa": 1})
    s = E.new_state([pg, n])
    E.start(s, random.Random(1), tiri={"ini:p1": 10, "ini:n1": 1})
    return s


def usa(s, nome="Attacco"):
    return E.act(s, {"attore": "p1", "abilita": nome, "bersagli": ["n1"]}, random.Random(1), reactions=False)


def colpi(s, turni):
    """Quanti colpi d'arma riesce a dare in ognuno dei suoi turni."""
    out = []
    for _ in range(turni):
        n = 0
        while True:
            try:
                usa(s)
            except E.EngineError:
                break
            n += 1
        out.append(n)
        E.next_turn(s, random.Random(1))
        E.next_turn(s, random.Random(1))
    return out


@pytest.mark.parametrize("attacchi, attesi", [
    (None, [1] * 9), (1, [1] * 9), (0.5, [1] * 9), (2, [2] * 9), (1.445, [1, 1, 2, 1, 2, 1, 2, 1, 2]),
    (1.2, [1, 1, 1, 1, 2, 1, 1, 1, 1]), (2.5, [2, 3] * 4 + [2])])
def test_la_parte_che_avanza_si_somma_al_turno_dopo(attacchi, attesi):
    assert colpi(stato(attacchi), 9) == attesi


def attacchi_di(destrezza):
    d = next(d for d in rules.derived_defs() if d.get("key") == "attacchi")
    ri = {"stats": [{"code": "DEX", "iniziale": destrezza}]}
    return rules.derivata_esito(d, ri, rules.T(rules.totals(ri["stats"])))["valore"]


def test_quanto_la_destrezza_da_attacchi_e_una_regola_e_non_c_e_un_massimo():
    """D681: si tara la Destrezza, non si mette un tetto."""
    ogni = rules.regola("scontro_attacchi_destrezza")
    for destrezza in (0, 89, 1500, 9000):
        assert attacchi_di(destrezza) == pytest.approx(1 + destrezza / ogni)
    with con(scontro_attacchi_destrezza=100):
        assert attacchi_di(300) == pytest.approx(4)
    assert attacchi_di(300) == pytest.approx(1 + 300 / ogni)
    assert colpi(stato(8.5), 2) == [8, 9]


def test_il_colpo_in_piu_vale_solo_per_l_arma_e_lascia_l_azione():
    s = stato(2, [ab("Dardo", TPL[1], 1)])
    p1 = s["combattenti"]["p1"]
    assert p1["azioni"]["attacco"] == 1
    usa(s)  # spende il colpo in più, non l'azione
    assert (p1["azioni"]["attacco"], p1["azioni"]["principale"]) == (0, 1)
    usa(s, "Dardo")
    for nome in ("Dardo", "Attacco"):
        with pytest.raises(E.EngineError):
            usa(s, nome)
    s = stato(2, [ab("Dardo", TPL[1], 1)])
    usa(s, "Dardo")
    with pytest.raises(E.EngineError):
        usa(s, "Dardo")
    usa(s)


def test_si_sa_prima_quando_arriva():
    s = stato(1.6)
    p1 = s["combattenti"]["p1"]
    assert "attacco" not in p1["azioni"] and p1["azioni"]["attacco_prossimo"] == 1
    E.next_turn(s, random.Random(1))
    E.next_turn(s, random.Random(1))
    assert p1["azioni"]["attacco"] == 1
