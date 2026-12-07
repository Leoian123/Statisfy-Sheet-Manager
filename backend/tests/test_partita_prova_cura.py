"""Partita di prova del 5 dicembre, risposta dell'autore del 7 dicembre: la Cura Minore cura chi la lancia, un alleato
o un nemico («qualsiasi»)."""
import json
from pathlib import Path

from test_engine import ab, base_state, use

SEME = Path(__file__).resolve().parent.parent / "app" / "seme" / "catalogo.json"


def _cura_minore() -> dict:
    def cerca(o):
        if isinstance(o, dict):
            if o.get("nome") == "Cura Minore" and o.get("sottotipo") == "miracolo":
                return o
            o = list(o.values())
        if isinstance(o, list):
            for v in o:
                if (r := cerca(v)) is not None:
                    return r
        return None
    return cerca(json.loads(SEME.read_text(encoding="utf-8")))


def test_il_seme_dice_qualsiasi():
    cura = _cura_minore()
    assert cura is not None
    assert [e["bersaglio"]["lato"] for e in cura["dati"]["mech"]["effetti"]] == ["qualsiasi"]


def _mech_del_seme() -> dict:
    m = json.loads(json.dumps(_cura_minore()["dati"]["mech"]))
    m["costi"] = []  # nel seme la risorsa è una voce del catalogo: qui conta solo il bersaglio
    return m


def test_cura_chi_lancia_un_alleato_e_un_nemico():
    for bersaglio in ("p1", "p2", "n1"):
        s = base_state([ab("Cura Minore", _mech_del_seme())])
        s["combattenti"][bersaglio]["hp"] -= 100
        prima = s["combattenti"][bersaglio]["hp"]
        use(s, "Cura Minore", bersagli=(bersaglio,))
        assert s["combattenti"][bersaglio]["hp"] > prima, bersaglio
