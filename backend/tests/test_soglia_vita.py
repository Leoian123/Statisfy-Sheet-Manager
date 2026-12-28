"""«Sotto il N% di vita» scatta solo per la soglia che quel danno ha attraversato (scelte 6146–6147)."""
import pytest

from app import engine as E
from test_d112_e import vincolata
from test_engine import ab, base_state, use
from test_pacchetto_c import _hp, _imposta_hp, _passa
from test_pacchetto_d import _a_kelvin, _applica
from test_pacchetto_e import _hp_max, _innesco
from test_passo7b import nuova
from test_status import sid
from test_usi_inneschi import UNA, danno, passiva, pronti


def sotto(soglia, valore):
    """«Sotto il `soglia`% di vita: `valore` danni a chi ti ha colpito»: il valore dice quale soglia è scattata."""
    return danno("soglia_hp", valore, trigger={"soglia": soglia})


def scontro(*passive, colpi=(100,)):
    """n1 ha 10000 PF massimi e le passive; «Colpo» di p1 gli toglie `colpi`, uno dopo l'altro nella stessa azione."""
    colpo = ab("Colpo", {"tipo": "attacco", "azione": "libera", "effetti": [
        {"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": n, "tipo": "puro"}} for n in colpi]})
    return base_state([colpo], enemy_abilities=passive, hp=10000)


def risposta(s, hp):
    """Quanto la creatura a `hp` PF restituisce a chi la colpisce con «Colpo»."""
    s["combattenti"]["n1"]["hp"] = hp
    prima = s["combattenti"]["p1"]["hp"]
    use(s, "Colpo")
    return prima - s["combattenti"]["p1"]["hp"]


def due_passive(**limite):
    return [passiva(sotto(50, 1), nome="A", **limite), passiva(sotto(20, 10), nome="B", **limite)]


def una_passiva(**limite):
    return [passiva(sotto(50, 1), sotto(20, 10), nome="A e B", **limite)]


@pytest.mark.parametrize("passive", [due_passive, una_passiva])
@pytest.mark.parametrize("hp, attesa", [
    (6000, 0), (5050, 1), (5000, 1), (5100, 0), (4900, 0), (2050, 10), (1900, 0),
], ids=["sopra", "attraversa il 50", "parte dal 50 esatto", "arriva al 50 esatto", "già sotto il 50",
        "attraversa il 20", "già sotto tutte"])
def test_scatta_solo_la_soglia_attraversata(passive, hp, attesa):
    assert risposta(scontro(*passive()), hp) == attesa


@pytest.mark.parametrize("passive", [due_passive, una_passiva])
@pytest.mark.parametrize("colpi, attesa", [
    ((4000,), 11), ((100, 100), 1), ((100, 3000), 11), ((3000, 1000), 11), ((10, 10), 0),
], ids=["un colpo le attraversa tutte e due", "due colpi, solo la prima", "una per colpo",
        "la prima dal primo, la seconda dal secondo", "nessuna"])
def test_piu_colpi_nella_stessa_azione(passive, colpi, attesa):
    assert risposta(scontro(*passive(), colpi=colpi), 5050) == attesa


def test_la_soglia_non_attraversata_non_spende_l_uso():
    """D642: B «sotto il 20%, una volta per scontro» resta intera quando si attraversa il 50%, e poi scatta."""
    s = scontro(*due_passive(**UNA))
    assert risposta(s, 5050) == 1 and pronti(s, "n1") == 1
    assert risposta(s, 2050) == 10 and pronti(s, "n1") == 2
    assert risposta(s, 2050) == 0


def test_due_soglie_di_una_passiva_con_un_uso_solo():
    """D642: due soglie nello stesso colpo sono uno scatto solo; in due colpi sono due scatti, e il secondo non ha usi."""
    assert risposta(scontro(*una_passiva(**UNA), colpi=(4000,)), 5050) == 11
    assert risposta(scontro(*una_passiva(**UNA), colpi=(100, 3000)), 5050) == 1


def test_la_stessa_soglia_scatta_una_volta_per_azione():
    """Un danno la attraversa, una cura riporta sopra, un altro danno la riattraversa: nella stessa azione vale una
    volta, come ogni innesco."""
    s = scontro(passiva(sotto(50, 1), nome="A"))
    n1, p1 = s["combattenti"]["n1"], s["combattenti"]["p1"]
    n1["hp"], prima = 5050, p1["hp"]
    ctx = E.Ctx(s, None, None)
    for _ in range(2):
        E.deal(ctx, p1, n1, 100, "puro", key="x", label="x")
        E.heal(ctx, n1, n1, 100)
        E.drain(ctx)
    assert prima - p1["hp"] == 1


@pytest.mark.usefixtures("senza_esempi")
def test_fuori_dagli_scontri_scatta_solo_la_soglia_attraversata(client, master):
    """D214: il Veleno porta il PG sotto la metà. La passiva «sotto il 50%» cura 40, quella «sotto il 20%» tace."""
    for nome, soglia, cura in (("Ostinato", 50, 40), ("Disperato", 20, 7)):
        _a_kelvin(client, master, nome, vincolata(nuova(client, master, "passiva", f"Respiro {soglia}",
                                                        mech=_innesco("soglia_hp", "cura", min=cura, soglia=soglia))))
    partenza = _hp_max(client, master) / 2 + 5
    _imposta_hp(client, master, partenza)
    _applica(client, master, sid("Veleno"), durata_s=6, valore=10)
    _passa(client, master, 6)
    assert abs(_hp(client, master) - (partenza - 10 + 40)) < 1e-6
