"""Il limite d'uso di un'abilità passiva vale anche per i suoi inneschi (D86, D96, D532; §13.1 di D113)."""
import pytest

from app import engine as E
from test_engine import ab, base_state, use

COLPO = {"tipo": "attacco", "azione": "libera", "effetti": [
    {"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 100, "tipo": "puro"}}]}
UNA = {"usi": {"n": 1, "per": "scontro"}}


def danno(evento, valore=10, lato="nemico", trigger=None, **altro):
    return {"trigger": {"evento": evento, **(trigger or {})}, "azione": {"op": "danno"}, "bersaglio": {"lato": lato},
            "formula": {"base": "fissa", "min": valore, "tipo": "puro"}, **altro}


def passiva(*effetti, nome="Lancia", **mech):
    return ab(nome, {"tipo": "passiva", "effetti": list(effetti), **mech})


def colpi(s, n=3, bersaglio="n1", nome="Colpo"):
    """Quanti punti vita toglie ognuno di `n` colpi di seguito."""
    out = []
    for i in range(n):
        prima = s["combattenti"][bersaglio]["hp"]
        use(s, nome, [bersaglio], seed=i)
        out.append(prima - s["combattenti"][bersaglio]["hp"])
    return out


def scontro(*passive, **kw):
    return base_state([ab("Colpo", COLPO), *passive], hp=10000, **kw)


@pytest.mark.parametrize("evento", ["quando_colpisce", "al_lancio"])
@pytest.mark.parametrize("limite, attesi", [
    ({}, [110, 110, 110]),
    (UNA, [110, 100, 100]),
    ({"usi": {"n": 2, "per": "scontro"}}, [110, 110, 100]),
    ({"usi": {"n": 1, "per": "giorno"}}, [110, 100, 100]),
    ({"cooldown": {"valore": 2, "unita": "turni"}}, [110, 100, 100]),
], ids=["senza limite", "1 per scontro", "2 per scontro", "1 al giorno", "ricarica 2 turni"])
def test_un_innesco_rispetta_il_limite_della_sua_passiva(evento, limite, attesi):
    assert colpi(scontro(passiva(danno(evento), **limite))) == attesi


def pronti(s, cid="p1"):
    """Gli usi per scontro che il combattente ha già speso."""
    return sum((s["combattenti"][cid].get("usi") or {}).values())


# ================================================================ che cosa è un uso (D642)

def test_una_condizione_falsa_non_spende_l_uso():
    """Il primo colpo sotto il 50% di vita: finché il bersaglio è sopra non succede nulla e l'uso resta."""
    s = scontro(passiva(danno("quando_colpisce", condizioni=[{"test": "hp_sotto", "valore": 50}]), **UNA))
    assert colpi(s, 2) == [100, 100] and pronti(s) == 0
    s["combattenti"]["n1"]["hp"] = 4000
    assert colpi(s, 3) == [110, 100, 100] and pronti(s) == 1


def test_il_dado_della_probabilita_fallito_non_spende_l_uso():
    s = scontro(passiva(danno("quando_colpisce", probabilita=30), **UNA))
    chiave = None
    for tiro, atteso in ((90, 100), (90, 100), (10, 110), (10, 100)):
        prima = s["combattenti"]["n1"]["hp"]
        if chiave is None:
            p = E.preview(s, {"attore": "p1", "abilita": "Colpo", "bersagli": ["n1"]})
            chiave = next(r["key"] for r in p["richieste"] if r["key"].startswith("proc:"))
        use(s, "Colpo", tiri={chiave: tiro})
        assert prima - s["combattenti"]["n1"]["hp"] == atteso


def test_senza_un_bersaglio_valido_l_uso_resta():
    """«Quando colpisci: danno a un pet», senza pet: l'innesco non agisce e non spende nulla."""
    s = scontro(passiva(danno("quando_colpisce", lato="pet"), **UNA))
    assert colpi(s, 2) == [100, 100]
    assert pronti(s) == 0


def test_la_stima_non_spende_l_uso():
    s = scontro(passiva(danno("quando_colpisce"), **UNA))
    p = E.preview(s, {"attore": "p1", "abilita": "Colpo", "bersagli": ["n1"]})
    assert p["stima"]["n1"]["danno"] == [110, 110]
    assert colpi(s, 2) == [110, 100]


def test_piu_effetti_dello_stesso_innesco_sono_un_uso_solo():
    s = scontro(passiva(danno("quando_colpisce", 10), danno("quando_colpisce", 5), **UNA))
    assert colpi(s, 2) == [115, 100]


# ================================================================ gli altri inneschi

def giro(s, n=4):
    for _ in range(n):
        E.next_turn(s)


@pytest.mark.parametrize("evento", ["inizio_turno", "fine_turno"])
def test_gli_inneschi_del_turno_rispettano_il_limite(evento):
    s = scontro(passiva(danno(evento, bersaglio={"lato": "nemico", "forma": "tutti"}), **UNA))
    s["combattenti"]["p1"]["usi"] = {}  # il primo turno è già cominciato: si riparte da un uso intero
    s["combattenti"]["n1"]["hp"] = 10000
    giro(s, 12)
    assert s["combattenti"]["n1"]["hp"] == 10000 - 10


def test_quando_vieni_colpito_rispetta_il_limite():
    s = scontro(enemy_abilities=[passiva(danno("quando_colpito", 7), nome="Spine", **UNA)])
    prima = s["combattenti"]["p1"]["hp"]
    colpi(s, 3)
    assert prima - s["combattenti"]["p1"]["hp"] == 7


def test_dopo_un_abilita_rispetta_il_limite():
    assert colpi(scontro(passiva(danno("dopo_abilita", trigger={"abilita": "Colpo"}), **UNA))) == [110, 100, 100]


def test_l_effetto_agganciato_a_un_etichetta_rispetta_il_limite():
    fuoco = ab("Vampa", {**COLPO, "etichette": ["Fuoco"]})
    s = scontro(fuoco, passiva(rider=[{"etichetta": "Fuoco", "effetto": danno("al_lancio")}], **UNA))
    assert colpi(s, 2) == [100, 100]  # un'azione senza l'etichetta non spende l'uso
    assert colpi(s, 3, nome="Vampa") == [110, 100, 100]


def test_finita_la_ricarica_l_innesco_torna():
    s = scontro(passiva(danno("quando_colpisce"), cooldown={"valore": 2, "unita": "turni"}))
    assert colpi(s, 2) == [110, 100]
    giro(s)
    assert colpi(s, 1) == [100]
    giro(s)
    assert colpi(s, 2) == [110, 100]


def test_un_abilita_mantenuta_continua_ad_ascoltare_mentre_e_in_ricarica():
    """Il suo uso lo ha speso il lancio: gli inneschi, finché dura, non dipendono dalla ricarica."""
    aura = ab("Aura", {"tipo": "incantesimo", "azione": "libera", "durata": {"tipo": "mantenuto"},
                       "cooldown": {"valore": 5, "unita": "turni"}, "effetti": [danno("quando_colpisce")]})
    s = scontro(aura)
    use(s, "Aura")
    assert colpi(s) == [110, 110, 110]
