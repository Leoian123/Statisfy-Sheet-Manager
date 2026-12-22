"""D608, D639 (tappa 8 del motore economico): il mercato piccolo segue quello grande, entro il costo del viaggio.

La città grande è quella della Fucina (`test_scambi.mondo`); il villaggio è un luogo nuovo, con il suo mercante. I numeri
attesi si calcolano dalla regola e dalle ore, mai copiati.
"""
from fractions import Fraction

import pytest

from app import mercato, prezzi, viaggi
from app.db import SessionLocal
from app.models import Character, Oggetto, Possedimento
from test_economia import _scambia
from test_mercato import M, _abitanti, _apri, _in_valore, _pressione
from test_prezzi import R, luogo, png
from test_scambi import KELVIN, O, _compra, _ok, _porta, _prezzi, _scarto, _soldi, mondo  # noqa: F401

ORE = 16


def _villaggio(db, m, *, abitanti=2000, ore=ORE, prezzi_qui=None) -> dict:
    """Un villaggio con un mercante; `ore` = la distanza dalla città (vuota = non scritta)."""
    v = luogo(db, "Fenn di prova")
    _abitanti(db, v.id, abitanti)
    if prezzi_qui is not None:
        _prezzi(db, v.id, prezzi_qui)
    chi = png(db, "Mercante di Fenn", v.id)
    _porta(db, chi, m["spada"], 60), _porta(db, chi, m["corona"], 20000)
    piedi = viaggi.crea_mezzo(db, "A piedi di prova").id
    if ore is not None:
        viaggi.scrivi(db, v.id, m["citta"], piedi, ore)
    db.commit()
    return {**m, "villaggio": v.id, "mercante": chi.id, "piedi": piedi}


def _valgono(db, m) -> tuple[Fraction, Fraction, prezzi.Stima]:
    """Quanto vale la spada nella città, nel villaggio, e la stima del villaggio."""
    o = db.get(Oggetto, m["spada"])
    grande = prezzi.valore_di_mercato(db, o, db.get(Possedimento, m["citta"])).valore
    qui = prezzi.valore_di_mercato(db, o, db.get(Possedimento, m["villaggio"]))
    return grande, qui.valore, qui


def _riga_segue(st: prezzi.Stima):
    return next((r for r in st.righe if r.nome.startswith("Segue")), None)


def _viaggio(db, ore=ORE) -> Fraction:
    return ore * R(db, "mercato_costo_viaggio") / 100


@pytest.mark.parametrize("prezzi_qui, verso", [(60, 1), (-60, -1), (None, None)])
def test_il_valore_resta_entro_il_costo_del_viaggio(client, master, mondo, prezzi_qui, verso):
    """Il villaggio caro scende, quello a buon mercato sale, fino al bordo della fascia; dentro la fascia tiene il suo."""
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        if verso is None:  # un prezzo suo che cade dentro la fascia: due punti sopra la città, sulla base di 50
            grande = prezzi.valore_di_mercato(db, db.get(Oggetto, m["spada"]), db.get(Possedimento, m["citta"])).valore
            prezzi_qui = float(grande / 50 * 100 - 100) + 2
        m = _villaggio(db, m, prezzi_qui=prezzi_qui)
        grande, qui, st = _valgono(db, m)
        suo = 50 * (1 + Fraction(str(prezzi_qui)) / 100)
        if verso is None:
            assert qui == pytest.approx(suo) and _riga_segue(st) is None
            assert abs(qui - grande) <= grande * _viaggio(db)
        else:
            assert float(qui) == pytest.approx(float(grande * (1 + verso * _viaggio(db))), rel=1e-6)
            r = _riga_segue(st)
            assert r.passo == prezzi.VALORE and "Lumengarde di prova" in r.nome and f"{ORE} ore" in r.nome
            assert (qui < suo) == (verso > 0)


def test_senza_distanza_o_senza_un_luogo_piu_grande_il_mercato_e_da_solo(client, master, mondo):
    with SessionLocal() as db:
        m = _villaggio(db, _apri(db, mondo, 15000), ore=None, prezzi_qui=60)
        v, citta = db.get(Possedimento, m["villaggio"]), db.get(Possedimento, m["citta"])
        assert mercato.riferimento(db, v) is None and _valgono(db, m)[1] == 80  # D608: la distanza non si pretende
        viaggi.scrivi(db, v.id, citta.id, m["piedi"], ORE)
        assert mercato.riferimento(db, v).luogo.id == citta.id
        assert mercato.riferimento(db, citta) is None  # il grande non segue il piccolo
        _abitanti(db, v.id, 15000)
        assert mercato.riferimento(db, v) is None  # grandi uguale: nessuno segue
        _abitanti(db, v.id, None)
        assert mercato.riferimento(db, v) is None  # senza una taglia non si sa chi è più grande (D6)
        db.rollback()


def test_si_segue_il_piu_grande_con_il_mezzo_piu_veloce_e_un_passo_solo(client, master, mondo):
    with SessionLocal() as db:
        m = _villaggio(db, _apri(db, mondo, 15000), prezzi_qui=60)
        v, citta = db.get(Possedimento, m["villaggio"]), db.get(Possedimento, m["citta"])
        vicino, capitale = luogo(db, "Borgo di prova"), luogo(db, "Capitale di prova")
        _abitanti(db, vicino.id, 5000), _abitanti(db, capitale.id, 900000)
        viaggi.scrivi(db, v.id, vicino.id, m["piedi"], 1)
        assert mercato.riferimento(db, v).luogo.id == citta.id  # il più grande, non il più vicino
        nave = viaggi.crea_mezzo(db, "Nave di prova").id
        viaggi.scrivi(db, citta.id, v.id, nave, 4)  # scende il fiume in 4 ore, lo risale in 10
        viaggi.scrivi(db, v.id, citta.id, nave, 10)
        r = mercato.riferimento(db, v)
        assert (r.ore, r.ritorno) == (4, 10)
        assert (r.sopra, r.sotto) == (_viaggio(db, 4), _viaggio(db, 10))
        # la città segue la capitale, ma il villaggio guarda la città com'è da sola: le catene sono della mappa
        _prezzi(db, capitale.id, 400)
        spada = db.get(Oggetto, m["spada"])
        sola = prezzi.valore_di_mercato(db, spada, citta).valore
        viaggi.scrivi(db, citta.id, capitale.id, nave, 1)
        assert prezzi.valore_di_mercato(db, spada, citta).valore > sola
        assert float(prezzi.valore_di_mercato(db, spada, v).valore) == pytest.approx(
            float(sola * (1 + _viaggio(db, 4))), rel=1e-6)
        db.rollback()


def test_la_pressione_del_grande_arriva_al_piccolo_e_non_il_contrario(client, master, mondo):
    with SessionLocal() as db:
        m = _villaggio(db, _apri(db, mondo, 15000), prezzi_qui=60)
        prima, _, _ = _valgono(db, m)
        spinta = _in_valore(db, m, 20)
    _ok(client.post(f"{M}/pressione", headers=master, json={
        "luogo_id": m["citta"], "categoria_id": m["cat"], "valore": spinta, "motivo": "Un'armata compra tutto"}))
    with SessionLocal() as db:
        grande, qui, _ = _valgono(db, m)
        assert grande > prima
        assert float(qui) == pytest.approx(min(80, float(grande * (1 + _viaggio(db)))), rel=1e-6)
    _ok(client.post(f"{M}/pressione", headers=master, json={
        "luogo_id": m["villaggio"], "categoria_id": m["cat"], "valore": spinta, "motivo": "Una razzia"}))
    with SessionLocal() as db:
        assert _valgono(db, m)[0] == grande  # la città non guarda il villaggio
        assert _valgono(db, m)[1] > qui  # la pressione del villaggio si muove attorno al valore che segue


def test_il_ritocco_del_master_vale_sopra_la_fascia_e_senza_categoria_non_si_segue(client, master, mondo):
    with SessionLocal() as db:
        m = _villaggio(db, _apri(db, mondo, 15000), prezzi_qui=60)
        o, v = db.get(Oggetto, m["spada"]), db.get(Possedimento, m["villaggio"])
        _, qui, _ = _valgono(db, m)
        ritoccata = prezzi.valore_di_mercato(db, o, v, ritocco=prezzi.Ritocco("aumenta", -50, "Rovinata")).valore
        assert float(ritoccata) == pytest.approx(float(qui) - 50 * 0.5, rel=1e-6)  # le percentuali si sommano (D17)
        mercato.imposta_giro(db, m["cat"], None)  # D628: senza una categoria di mercato il prezzo è solo locale
        assert _valgono(db, m)[1] == 80
        db.rollback()


def test_comprare_e_rivendere_nel_villaggio_perde_sempre_e_il_registro_torna(client, master, mondo):
    """D606, D637: anche dove il valore segue un altro luogo. La pressione resta quella del villaggio."""
    with SessionLocal() as db:
        m = _villaggio(db, _apri(db, mondo, 15000), prezzi_qui=60)
        sc, prima = _scarto(db), _soldi(db, db.get(Character, KELVIN))
    corpo = lambda lato: {**_compra(m, 1), "a": {"tipo": "npc", "id": m["mercante"]},  # noqa: E731
                          "voci": [{"lato": lato, "oggetto_id": m["spada"], "quantita": 6}]}
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=corpo("chiedi")))
    assert any(r["testo"].startswith("Segue il mercato") for r in an["righe"])
    _scambia(client, master, corpo("chiedi"))
    with SessionLocal() as db:
        assert _pressione(db, m) == 0  # la città non si è mossa
        assert mercato.differenze(db) == []
    vende = -_ok(client.post(f"{O}/anteprima", headers=master, json=corpo("dai")))["prezzo"]
    assert vende == pytest.approx(an["prezzo"] * float(100 - sc) / float(100 + sc), rel=1e-6)
    _scambia(client, master, corpo("dai"))
    with SessionLocal() as db:
        assert _soldi(db, db.get(Character, KELVIN)) < prima and mercato.differenze(db) == []


def test_la_vista_mondo_dice_chi_segue_chi(client, master, mondo):
    with SessionLocal() as db:
        m = _villaggio(db, _apri(db, mondo, 15000))
        costo = float(_viaggio(db) * 100)
    righe = {r["luogo"]["id"]: r for r in _ok(client.get(M, headers=master))["righe"] if r["categoria"]["id"] == m["cat"]}
    s = righe[m["villaggio"]]["segue"]
    assert (s["luogo"]["id"], s["ore"], s["ritorno"], s["sopra"], s["sotto"]) == (m["citta"], ORE, ORE, costo, costo)
    assert righe[m["citta"]]["segue"] is None
