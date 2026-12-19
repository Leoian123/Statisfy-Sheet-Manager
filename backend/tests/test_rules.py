import pytest

from app import rules
from app.seed import KELVIN
from conftest import CONTESTI_FINTI, con_risorse, titoli_come_modificatori


def kelvin():
    """Kelvin com'è nel seed. Dalla revisione 0049 non ha oggetti (D161, D59): ciò che un oggetto dà arriva con il
    pacchetto B. Passo 9 (D21): i titoli entrano come modificatori del titolo posseduto, non come colonna scritta."""
    # D398: il nucleo magico è il grado della skill del catalogo (`serialize.magia_di`). Il Kelvin di esempio non ha
    # più il numero scritto a mano (scelta 5164): qui la regola si prova con il nucleo al grado 4, come prima
    return titoli_come_modificatori(con_risorse({**{k: KELVIN[k] for k in ("stats", "level")},
                                                 "magia": {"nucleo": 4}}))


def by_key(c):
    return {d["key"]: d for d in rules.derived(c)}


def test_kelvin_totals_and_resources():
    t = rules.totals(kelvin()["stats"])
    assert (t["STR"], t["DEX"], t["VIT"], t["INT"]) == (170, 492, 186, 86)
    # la colonna «Titoli» scritta non conta più (D21): da sola la riga dà 5 in meno a DEX e VIT
    t0 = rules.totals(KELVIN["stats"])
    assert (t0["DEX"], t0["VIT"]) == (487, 181)
    d = by_key(kelvin())
    assert d["hp"]["value"] == 2890
    assert d["mp"]["value"] == 910
    assert d["sp"]["value"] == 3360


def test_kelvin_combat_values():
    """Senza oggetti (revisione 0049): niente bonus degli oggetti e la «Difesa equip» vale 0."""
    d = by_key(kelvin())
    t = rules.totals(kelvin()["stats"])
    assert d["evasione"]["base"] == pytest.approx(t["DEX"] / 20)
    assert d["evasione"]["bonus"] == 0
    assert d["evasione"]["value"] == pytest.approx(t["DEX"] / 20)
    assert d["critico"]["base"] == pytest.approx(5 + t["DEX"] / 40)
    assert d["critico"]["value"] == pytest.approx(5 + t["DEX"] / 40)
    assert d["critico"]["cap"] == 75
    assert d["difesa"]["value"] == pytest.approx(t["VIT"] / 10)
    assert d["difesa"]["explain"] == "186/10"  # D171: senza armatura il parametro vale 0, e la formula è VIT/10
    assert d["iniziativa"]["value"] == pytest.approx(59.2)
    assert d["moltMag"]["value"] == pytest.approx(1 + 86 / 60)
    assert round(d["moltMag"]["value"], 3) == 2.433
    assert d["moltMag"]["formula"] == "1 + INT/60"
    assert d["moltMag"]["explain"] == "1 + 86/60"
    assert d["blocco"]["value"] == 0
    assert d["sp"]["explain"] == "50 + (170+492)×5"
    assert d["critico"]["explain"] == "5 + 492/40"
    assert d["evasione"]["explain"] == "492 / 20"


def test_kelvin_free_points_and_rank():
    assert rules.free_points(77, KELVIN["stats"]) == {"total": 760, "used": 760, "left": 0}
    assert rules.power_rank(77) == "Soldato Semplice"
    assert rules.power_rank(181) == "Guerriero Scelto"
    # D18, D570: la scala dei talenti è incompleta di proposito e non si estrapola
    assert rules.next_talent_level(70) == 75
    assert rules.next_talent_level(77) == 100
    assert rules.next_talent_level(100) is None


def test_cap_applies_to_bonus():
    """D69: il tetto è l'ultimo passo, dopo ogni modificatore. Critico 55 (DEX 2000) + 50 da un modificatore → 75."""
    mod = {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "effetto": "permanente", "valore": 50.0,
           "istanza_id": None, "ordine": ["", 0], "origine": {"tipo": "voce", "id": 900, "nome": "Occhio fino", "voce_tipo": "titolo"}}
    c = {"stats": [{"code": "DEX", "iniziale": 2000}]}
    assert by_key(c)["critico"]["value"] == 55
    d = by_key(rules.con_modificatori(c, [mod]))["critico"]
    assert (d["base"], d["value"]) == (55, 75)
    assert d["tetto"]["tagliato"] is True and d["tetto"]["prima"] == 105


def test_magic_divisor_min():
    assert rules.magic_divisor({"magia": {"nucleo": 14}}) == 10
    assert rules.magic_divisor({}) == 100


def test_d398_the_divisor_numbers_are_rules_and_a_modifier_adds_grades():
    """D398: base, passo e minimo del divisore sono regole (D26); i gradi in più (un talento affine, con un
    modificatore sul parametro `gradi_nucleo` di moltMag) si sommano al grado del nucleo."""
    regole = {"base": 200, "passo": 20, "minimo": 50}
    assert rules.magic_divisor({"magia": {"nucleo": 2}, "regole_magia": regole}) == 160
    assert rules.magic_divisor({"magia": {"nucleo": 2}, "regole_magia": regole}, gradi_in_piu=3) == 100
    assert rules.magic_divisor({"magia": {"nucleo": 9}, "regole_magia": regole}) == 50
    assert rules.magic_divisor({"magia": {"nucleo": 2}}, gradi_in_piu=1) == 70


def test_death_penalty():
    p = rules.death_penalty(77, 0, False)
    assert (p["level"], p["exp_pct"], p["lost"]) == (75, 50, 1.5)
    assert rules.death_penalty(2, 40, False)["protected"] is True
    assert rules.death_penalty(1, 0, True)["protected"] is True
    p = rules.death_penalty(77, 0, True)
    assert (p["level"], p["exp_pct"], p["lost"]) == (74, 0, 3)
    p = rules.death_penalty(3, 20, True)
    assert (p["level"], p["exp_pct"]) == (1, 0)


def test_end_turn_pure():
    # D225: il danno dato a mano non c'è più (un colpo è un'abilità, un numero una rettifica del Master)
    res = {"hp": 80, "mp": 0, "sp": 0}
    combat = {"turn": 1, "log": []}
    # la rigenerazione del turno viene dai dati delle risorse: MP +15% e SP +25% del massimo (Kelvin: 910 e 3360)
    k = kelvin()
    mx = rules.resource_maxes(k)
    assert (mx["mp"], mx["sp"]) == (910, 3360)
    regen = rules.regenerate(k, rules.turno_secondi(), CONTESTI_FINTI["combattimento"], res)
    rules.end_turn(res, combat, mx, regen)
    assert res["mp"] == 136.5 and res["sp"] == 840 and combat["turn"] == 2  # esatto (D38); nel registro, intero
    assert combat["log"][-1].endswith("Fine turno: MP +137, SP +840.") and res["hp"] == 80
    # ciò che gli status hanno fatto nel turno arriva già calcolato: qui si scrive soltanto
    rules.end_turn(res, combat, mx, {}, ["Ricarica"], ["Veleno: −5 HP.", "Status terminati: Veleno."])
    assert [x.split(" · ", 1)[1] for x in combat["log"][-4:]] == ["Fine turno.", "Veleno: −5 HP.", "Status terminati: Veleno.",
                                                                  "Di nuovo pronte: Ricarica."]
    # il valore di una risorsa si scrive per difetto (D54), una quantità arrotondata
    assert (rules.fmt_res(99.6), rules.fmt_n(99.6), rules.fmt_res(100), rules.fmt_res(0.1 + 0.2 + 99.7)) == ("99", "100", "100", "100")
    assert rules.durata_testo(3600) == "1 ora" and rules.durata_testo(1800) == "30 minuti" and rules.durata_testo(18) == "18 secondi"
    assert rules.durata_testo(7200) == "2 ore" and rules.durata_testo(86400) == "1 giorno" and rules.durata_testo(90) == "90 secondi"


# ---- Sostituiscono le verifiche di regole che stavano in test_import.py (import Excel rimosso, D7) ----

def _row(code, kind="base", **v):
    return {"code": code, "name": code, "kind": kind, **{k: 0 for k in rules.STORED_SOURCE_KEYS}, **v}


def test_stat_total_sums_every_source():
    # passo 9 (D21): la colonna «Titoli» si calcola dai titoli posseduti; un valore scritto nella riga non conta
    row = _row("STR", iniziale=10, creazione=5, investiti=200, levelup=180, altro=-7, titoli=135)
    assert rules.stat_total(row) == 388
    titolo = {"bersaglio_tipo": "statistica", "statistica_id": 1, "tipo": "somma", "effetto": "permanente", "valore": 135.0,
              "ordine": ["", 1], "origine": {"tipo": "abilita", "id": 9, "nome": "T", "fonte_tipo": "titolo"}}  # una passiva concessa da un titolo (D82)
    c = rules.con_modificatori({"stats": [{**row, "stat_id": 1}, _row("KI", "avanzata", iniziale=10, levelup=180)]}, [titolo])
    assert rules.totals(c["stats"]) == {"STR": 523, "KI": 190} and c["stats"][0]["titoli"] == 135


def test_free_points_from_level_and_invested():
    stats = [_row(c, investiti=v) for c, v in (("STR", 400), ("DEX", 500), ("VIT", 300), ("INT", 480))]
    assert rules.free_points(181, stats) == {"total": 1800, "used": 1680, "left": 120}
    # dopo una morte il livello scende ma gli investiti restano: il residuo non va sotto zero
    assert rules.free_points(100, stats) == {"total": 990, "used": 1680, "left": 0}


def test_hp_and_physical_multiplier_from_totals():
    stats = [_row("STR", iniziale=523), _row("DEX", iniziale=10), _row("VIT", iniziale=505), _row("INT", iniziale=10)]
    d = by_key(con_risorse({"stats": stats}))
    assert d["hp"]["value"] == 100 + 505 * 15
    assert d["moltFis"]["value"] == 6.23
