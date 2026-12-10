"""D502: la stima della difficoltà pesa il danno di ogni parte sulla probabilità di colpire l'altra (precisione −
evasione, entro `colpire_minimo` e `colpire_massimo`, come il motore)."""
from app import rules
from test_forge import encounter_draft, preview

LUPI = [{"level": 20, "rarity": "Comune", "size": "Normale", "count": 2}]


def _pg(**kw):
    return {"hp": 2000, "dmg": 300, "precisione": 80, "evasione": 10, **kw}


def test_probabilita_rispetta_i_limiti():
    lo, hi = rules.regola("colpire_minimo"), rules.regola("colpire_massimo")
    assert rules.probabilita_colpire(80, 30) == 0.5
    assert rules.probabilita_colpire(10, 500) == lo / 100  # mai sotto il minimo
    assert rules.probabilita_colpire(900, 0) == hi / 100  # mai sopra il massimo
    assert rules.soglia_colpire(10, 500) == lo and rules.soglia_colpire(900, 0) == hi


def test_evasione_alta_abbassa_il_danno_atteso_delle_creature():
    base = rules.difficulty(LUPI, [_pg()])
    schivo = rules.difficulty(LUPI, [_pg(evasione=60)])
    assert schivo["colpire"]["creature"] < base["colpire"]["creature"]
    assert schivo["c_att"] < base["c_att"] and schivo["c_dmg"] == base["c_dmg"]
    assert schivo["ratio"] < base["ratio"]


def test_un_gruppo_che_colpisce_poco_alza_il_rapporto():
    base = rules.difficulty(LUPI, [_pg()])
    goffo = rules.difficulty(LUPI, [_pg(precisione=20)])
    assert goffo["colpire"]["gruppo"] < base["colpire"]["gruppo"]
    assert goffo["ratio"] > base["ratio"]


def test_creature_dalla_scala_del_loro_livello():
    sv = rules.scala_del_livello(20)["stat_vals"]
    d = rules.difficulty(LUPI, [_pg()])
    assert d["colpire"]["gruppo"] == rules.probabilita_colpire(80, sv["evasione"])
    assert d["colpire"]["creature"] == rules.probabilita_colpire(sv["precisione"], 10)
    k = rules.creature(20, "Comune", "Normale")
    attesa = (k["hp"] * 2 * k["dmg"] * 2 * d["colpire"]["creature"]) / (2000 * 300 * d["colpire"]["gruppo"])
    assert abs(d["ratio"] - attesa) < 1e-3


def test_pg_senza_precisione_ed_evasione_come_prima():
    d = rules.difficulty(LUPI, [{"hp": 2000, "dmg": 300}])
    k = rules.creature(20, "Comune", "Normale")
    assert d["colpire"] == {"gruppo": 1, "creature": 1}
    assert abs(d["ratio"] - (k["hp"] * 2 * k["dmg"] * 2) / (2000 * 300)) < 1e-3


def test_anteprima_porta_le_probabilita(client, master):
    chars = client.get("/api/forge/meta", headers=master).json()["characters"]
    by = {c["name"]: c for c in chars}
    pv = preview(client, master, "encounters", encounter_draft([by["Eric"]["id"], by["Deniel"]["id"]]))
    comp = pv["computed"]
    assert all(p["precisione"] is not None and p["evasione"] is not None for p in comp["powers"])
    col = comp["difficulty"]["colpire"]
    assert 0 < col["gruppo"] <= 1 and 0 < col["creature"] <= 1
