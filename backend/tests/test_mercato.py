"""D607, D605-T (tappa 6 del motore economico): il mercato che si muove da solo, strati 1 e 2.

Il giro viene dalla taglia del luogo e dal giro della categoria; la pressione sale comprando e scende vendendo, sposta
il prezzo in rapporto alla scorta fino al tetto, e il luogo la riassorbe al ritmo del giro. I numeri attesi si
calcolano dalle regole e dalla formula (qui la media lungo la pendenza è una somma a passi, non la formula chiusa del
programma), con una tolleranza: non si copiano dagli esempi di A011.

La pressione è in valore (D637). Le prove con una merce sola la contano in **spade**: una spada preme di quanto vale
prima del mercato (`_valore`), quindi giro, scorta e pressione divisi per quel valore sono numeri di spade.
"""
from fractions import Fraction
from math import ceil

import pytest
from sqlalchemy import select

from app import catalogo, mercato, oggetti, prezzi, regni, tempo, valute, visione
from app.db import SessionLocal
from app.models import (Character, Npc, Oggetto, Possedimento, PossedimentoMisura, Pressione, PressioneRitocco,
                        Scambio)
from test_economia import E, _scambia
from test_prezzi import R, luogo, png
from test_scambi import KELVIN, MASTER, O, _compra, _ok, _porta, _scarto, _soldi, _valore, _vende, mondo  # noqa: F401

M = f"{E}/mondo"
GIRO_ARMI = 0.4  # spade al giorno per un luogo della taglia di riferimento: un dato della prova
GIORNO = mercato.GIORNO


def _abitanti(db, luogo_id: int, n: float | None) -> None:
    """Il luogo ha `n` di una misura che fa la taglia (peso 1); None = non la ha."""
    mid = catalogo.trova(db, "misura", "Abitanti").id
    mercato.imposta_peso(db, mid, 1)
    riga = db.get(PossedimentoMisura, (luogo_id, mid))
    if n is None:
        if riga is not None:
            db.delete(riga)
    elif riga is None:
        db.add(PossedimentoMisura(possedimento_id=luogo_id, misura_id=mid, valore=float(n)))
    else:
        riga.valore = float(n)
    db.flush()


def _citta(db, m) -> Possedimento:
    """La città che contiene la Fucina: è lei il luogo di mercato."""
    return db.get(Possedimento, db.get(Possedimento, m["fucina"]).contenitore_id)


def _categoria(db, m) -> int:
    """«Armi di prova», la categoria sopra quella della spada."""
    return catalogo.trova(db, "categoria_oggetto", "Armi di prova").id


def _in_valore(db, m, spade) -> float:
    """Quanto valgono, prima del mercato, tante spade della prova."""
    return float(spade * _valore(db, m))


def _apri(db, m, abitanti: float, *, spade: int = 60) -> dict:
    """Il mercato delle armi nella città della Fucina: la città ha gli abitanti, la categoria ha il giro. Il fabbro
    ha spade e monete, Kelvin monete."""
    citta, cat = _citta(db, m), _categoria(db, m)
    _abitanti(db, citta.id, abitanti)
    mercato.imposta_giro(db, cat, _in_valore(db, m, Fraction(str(GIRO_ARMI))))
    k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
    _porta(db, f, m["spada"], spade)
    for p in (k, f):
        _porta(db, p, m["corona"], 20000)
    db.commit()
    return {**m, "citta": citta.id, "cat": cat}


def _numeri(db, abitanti: float) -> tuple[Fraction, Fraction, Fraction]:
    """Giro (spade al giorno), scorta in spade e tetto (una frazione), dalla formula e dalle regole."""
    giro = Fraction(str(abitanti)) * Fraction(str(GIRO_ARMI)) / R(db, "mercato_taglia_riferimento")
    return giro, giro * R(db, "mercato_scorta_giorni"), R(db, "mercato_tetto") / 100


def _a_passi(da, a, scorta, basso, alto, passi: int = 6000) -> float:
    """La media del moltiplicatore fra due pressioni, contata a piccoli passi (il punto di mezzo di ognuno)."""
    da, a, scorta, basso, alto = (float(x) for x in (da, a, scorta, basso, alto))
    if da == a:
        return max(basso, min(alto, 1 + da / scorta))
    h = (a - da) / passi
    return sum(max(basso, min(alto, 1 + (da + (i + 0.5) * h) / scorta)) for i in range(passi)) / passi


def _pressione(db, m) -> float:
    """La pressione del mercato delle armi nella città, adesso, in spade."""
    x = mercato.del_luogo(db, db.get(Possedimento, m["citta"]), m["cat"])
    return float(x.pressione / _valore(db, m)) if x is not None else 0.0


def _riga_mercato(an: dict) -> dict | None:
    return next((r for r in an["righe"] if r["passo"] == "mercato" and r["testo"].startswith("Mercato")), None)


def _riga_mondo(client, master, m) -> dict | None:
    return next((r for r in _ok(client.get(M, headers=master))["righe"]
                 if r["luogo"]["id"] == m["citta"] and r["categoria"]["id"] == m["cat"]), None)


# ---------------------------------------------------------------- i conti puri

def test_la_media_lungo_la_pendenza_e_la_somma_dei_pezzi_anche_al_tetto_e_al_pavimento():
    """Un ordine paga l'integrale del moltiplicatore: spezzarlo in due dà la stessa somma, esattamente, anche dove la
    pendenza è ferma al tetto o al pavimento. La formula chiusa coincide con la somma a piccoli passi."""
    S = Fraction(42, 5)
    casi = [(Fraction(1, 2), Fraction(3, 2)),  # il tetto in giù e in su
            (Fraction(2, 3), Fraction(3, 2)),  # il pavimento sta sopra il tetto in giù
            (Fraction(6, 5), Fraction(3, 2)),  # il valore è già sotto il pavimento: si parte da lì
            (Fraction(2), Fraction(2))]  # il pavimento sopra anche al tetto in su: il prezzo è fermo
    estremi = [Fraction(-30), Fraction(-5), Fraction(-1, 3), Fraction(0), Fraction(2), Fraction(21, 5), Fraction(25)]
    for basso, alto in casi:
        for i, a in enumerate(estremi):
            for c in estremi[i + 1:]:
                intera = mercato.media(a, c, S, basso, alto)
                assert basso <= intera <= alto
                assert float(intera) == pytest.approx(_a_passi(a, c, S, basso, alto), rel=1e-6)
                assert mercato.media(c, a, S, basso, alto) == intera  # comprare da a fino a c, rivendere da c fino ad a
                for b in (x for x in estremi if a < x < c):
                    pezzi = mercato.media(a, b, S, basso, alto) * (b - a) + mercato.media(b, c, S, basso, alto) * (c - b)
                    assert pezzi == intera * (c - a)
    # dieci copie una alla volta = dieci insieme, partendo sotto il tetto e finendoci sopra
    una_alla_volta = sum(mercato.media(Fraction(i), Fraction(i + 1), S, Fraction(1, 2), Fraction(3, 2))
                         for i in range(10))
    assert una_alla_volta == 10 * mercato.media(Fraction(0), Fraction(10), S, Fraction(1, 2), Fraction(3, 2))
    assert mercato.media(Fraction(3), Fraction(3), S, Fraction(1, 2), Fraction(3, 2)) == 1 + Fraction(3) / S


def test_il_riassorbimento_e_una_lista_di_tratti():
    g = Fraction(2)  # due copie al giorno
    assert mercato.riassorbi(Fraction(10), [(GIORNO, g)], GIORNO) == 8
    assert mercato.riassorbi(Fraction(-10), [(GIORNO, g)], GIORNO) == -8
    # un tratto solo o lo stesso tempo spezzato in tre: lo stesso numero
    assert mercato.riassorbi(Fraction(10), [(GIORNO // 4, g), (GIORNO // 4, g), (GIORNO // 2, g)], GIORNO) == 8
    # due tratti con un giro diverso
    assert mercato.riassorbi(Fraction(10), [(GIORNO, g), (GIORNO, 3 * g)], 2 * GIORNO) == 2
    # i tratti che sforano il tempo trascorso si tagliano
    assert mercato.riassorbi(Fraction(10), [(GIORNO, g), (5 * GIORNO, g)], 2 * GIORNO) == 6
    # ciò che i tratti non coprono usa il giro di base; senza un giro di base non si riassorbe
    assert mercato.riassorbi(Fraction(10), [(GIORNO, g)], 3 * GIORNO, giro_base=Fraction(1)) == 6
    assert mercato.riassorbi(Fraction(10), [(GIORNO, g)], 3 * GIORNO) == 8
    # arrivata a zero si ferma, da tutte e due le parti
    assert mercato.riassorbi(Fraction(3), [(GIORNO, g), (GIORNO, g)], 2 * GIORNO) == 0
    assert mercato.riassorbi(Fraction(-3), [(10 * GIORNO, g)], 10 * GIORNO) == 0
    # l'orologio è tornato indietro, o non è passato tempo: nulla
    assert mercato.riassorbi(Fraction(10), [], -500, giro_base=g) == 10
    assert mercato.riassorbi(Fraction(10), [], 0, giro_base=g) == 10


# ---------------------------------------------------------------- il giro, la scorta, la riga

def test_un_luogo_senza_misure_non_ha_mercato_e_la_riga_non_c_e(client, master, mondo):
    m = mondo
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m)))
    assert _riga_mercato(an) is None  # D6: né la città né la Fucina hanno una taglia
    with SessionLocal() as db:
        atteso = _valore(db, m) * (100 + _scarto(db)) / 100
        assert Fraction(str(an["prezzo"])) == atteso
        # la categoria ha il giro ma il luogo non ha la taglia: ancora niente
        mercato.imposta_giro(db, _categoria(db, m), _in_valore(db, m, Fraction(str(GIRO_ARMI))))
        db.commit()
    assert _riga_mercato(_ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m)))) is None
    assert all(r["luogo"]["nome"] != "Lumengarde di prova" for r in _ok(client.get(M, headers=master))["righe"])
    with SessionLocal() as db:
        # il luogo ha la taglia ma la categoria non ha il giro: niente; con tutti e due, la riga c'è
        citta = _citta(db, m)
        _abitanti(db, citta.id, 3000)
        mercato.imposta_giro(db, _categoria(db, m), None)
        db.commit()
        spada = db.get(Oggetto, m["spada"])
        assert mercato.di(db, db.get(Possedimento, m["fucina"]), spada.voce_id) is None
        mercato.imposta_giro(db, _categoria(db, m), _in_valore(db, m, Fraction(str(GIRO_ARMI))))
        db.commit()
        x = mercato.di(db, db.get(Possedimento, m["fucina"]), spada.voce_id)
        giro, scorta, tetto = _numeri(db, 3000)
        # il mercato della bottega è quello della città che la contiene
        assert (x.luogo.id, x.giro, x.scorta, x.tetto, x.pressione) == (
            citta.id, giro * _valore(db, m), scorta * _valore(db, m), tetto, 0)
        # uno scambio fatto senza un luogo che porti a un mercato non ha la riga
        altrove = luogo(db, "Radura di prova")
        assert mercato.di(db, altrove, spada.voce_id) is None and mercato.di(db, None, spada.voce_id) is None
    riga = _riga_mercato(_ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m))))
    assert riga is not None and "Lumengarde di prova" in riga["testo"] and "Armi di prova" in riga["testo"]


def test_la_categoria_di_mercato_e_la_piu_vicina_e_a_pari_distanza_la_piu_stretta(client, master):
    with SessionLocal() as db:
        macro = oggetti.crea_categoria(db, "Merci di prova").voce_id
        larga = oggetti.crea_categoria(db, "Ferri di prova", genitori=[macro]).voce_id
        stretta = oggetti.crea_categoria(db, "Lame di prova", genitori=[macro]).voce_id
        foglia = oggetti.crea_categoria(db, "Pugnali di prova", genitori=[stretta]).voce_id
        o = oggetti.crea(db, "Pugnale di prova", valore=10, categorie=[foglia, larga]).voce_id
        senza = oggetti.crea(db, "Sasso di prova", valore=1).voce_id
        assert mercato.categoria_di_mercato(db, o) is None  # nessuna ha un giro
        mercato.imposta_giro(db, macro, 9)
        assert mercato.categoria_di_mercato(db, o) == macro  # la sola che lo ha, due passi sopra
        mercato.imposta_giro(db, stretta, 1)
        assert mercato.categoria_di_mercato(db, o) == stretta  # tutte e due a un passo dalle sue: la più stretta
        mercato.imposta_giro(db, larga, 5)
        assert mercato.categoria_di_mercato(db, o) == larga  # la più vicina: è una delle sue
        mercato.imposta_giro(db, foglia, 2)
        assert mercato.categoria_di_mercato(db, o) == foglia  # due sue con il giro: la più stretta
        mercato.imposta_giro(db, foglia, 5)
        assert mercato.categoria_di_mercato(db, o) == min(foglia, larga)  # giro uguale: l'id più piccolo
        assert mercato.categoria_di_mercato(db, senza) is None  # un oggetto senza categorie non ha mercato
        # le monete non hanno un mercato: valgono il cambio
        corona = oggetti.per_nome(db, "Corona")
        assert mercato._Letture(db).categoria(corona.voce_id) is None
        db.rollback()


def test_comprare_alza_e_vendere_abbassa(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 30000)
        giro, scorta, tetto = _numeri(db, 30000)
        V, sc = _valore(db, m), _scarto(db)
        pav = 50 * R(db, "prezzo_pavimento") / 100
        basso, alto = max(1 - tetto, pav / V), 1 + tetto

    def prezzo_atteso(da, n, compra):
        a = da + n if compra else da - n
        return float(V) * _a_passi(da, a, scorta, basso, alto) * float(100 + sc if compra else 100 - sc) / 100 * n

    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 4)))
    assert an["prezzo"] == pytest.approx(prezzo_atteso(0, 4, True), rel=1e-6)
    riga = _riga_mercato(an)
    assert riga["effetto"].startswith("+") and riga["totale"] == pytest.approx(float(V) * _a_passi(0, 4, scorta, basso, alto), rel=1e-6)
    assert [r["passo"] for r in an["righe"]] == sorted((r["passo"] for r in an["righe"]), key=list(prezzi.PASSI).index)
    with SessionLocal() as db:
        assert _pressione(db, m) == 0  # l'anteprima non scrive nulla
    _scambia(client, master, _compra(m, 4))
    with SessionLocal() as db:
        assert _pressione(db, m) == 4
    # la quinta copia costa più della prima: comprare ha alzato il prezzo
    dopo = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 1)))
    prima_copia = prezzo_atteso(0, 1, True)
    assert dopo["prezzo"] == pytest.approx(prezzo_atteso(4, 1, True), rel=1e-6) and dopo["prezzo"] > prima_copia
    # vendere abbassa: sei copie vendute portano la pressione a −2
    _scambia(client, master, _vende(m, 4))
    with SessionLocal() as db:
        assert _pressione(db, m) == 0
        _porta(db, db.get(Character, KELVIN), m["spada"], 6)
        db.commit()
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m, 6)))
    assert -an["prezzo"] == pytest.approx(prezzo_atteso(0, 6, False), rel=1e-6)
    assert _riga_mercato(an)["effetto"].startswith("−")
    _scambia(client, master, _vende(m, 6))
    with SessionLocal() as db:
        assert _pressione(db, m) == -6
    r = _riga_mondo(client, master, m)
    assert (r["giro"], r["scorta"], r["pressione"]) == (
        pytest.approx(float(giro * V)), pytest.approx(float(scorta * V)), pytest.approx(float(-6 * V)))
    assert r["spostamento"] == pytest.approx(-6 / float(scorta) * 100, abs=1e-3)
    assert r["torna_in"] == ceil(6 / float(giro) * GIORNO)


def test_spezzare_un_ordine_non_conviene_anche_oltre_il_tetto(client, master, mondo):
    """Dieci copie insieme costano come dieci comprate una alla volta; l'arrotondamento è a sfavore di chi agisce a
    ogni ordine, quindi chi spezza paga uguale o di più, mai di meno."""
    with SessionLocal() as db:
        m = _apri(db, mondo, 1500)  # una scorta piccola: dieci copie passano il tetto
        _giro, scorta, tetto = _numeri(db, 1500)
        assert 0 < tetto * scorta < 10
        unita = valute.unita(valute.valute(db))
        k = db.get(Character, KELVIN)
        prima = _soldi(db, k)
    intero = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 10)))
    a_pezzi = 0.0
    for _ in range(10):
        an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 1)))
        a_pezzi += an["prezzo"]
        _scambia(client, master, _compra(m, 1))
    assert a_pezzi == pytest.approx(intero["prezzo"], rel=1e-6)
    with SessionLocal() as db:
        pagato = prima - _soldi(db, db.get(Character, KELVIN))
        assert pagato >= ceil(Fraction(str(intero["prezzo"])) / unita) * unita - unita / 1000
        assert _pressione(db, m) == 10
    # e rivendendo: dieci insieme incassano come dieci una alla volta (o di più, per l'arrotondamento)
    intero = _ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m, 10)))
    a_pezzi = 0.0
    for _ in range(10):
        a_pezzi += _ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m, 1)))["prezzo"]
        _scambia(client, master, _vende(m, 1))
    assert a_pezzi == pytest.approx(intero["prezzo"], rel=1e-6)
    with SessionLocal() as db:
        assert _soldi(db, db.get(Character, KELVIN)) < prima  # e il giro intero è in perdita


def test_comprare_e_rivendere_subito_perde_sempre_anche_con_la_pressione(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 1500)
        sc = _scarto(db)
        assert sc > 0
        vale = _in_valore(db, m, 1)
    for partenza in (0, 7, -7, 400, -400):  # a riposo, in salita, in discesa, ai due tetti
        _ok(client.post(f"{M}/pressione", headers=master, json={
            "luogo_id": m["citta"], "categoria_id": m["cat"], "valore": partenza * vale, "motivo": "La prova riparte"}))
        with SessionLocal() as db:
            k = db.get(Character, KELVIN)
            _porta(db, k, m["spada"], 0)
            db.commit()
            prima = _soldi(db, k)
        compra = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 3)))["prezzo"]
        _scambia(client, master, _compra(m, 3))
        vende = -_ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m, 3)))["prezzo"]
        _scambia(client, master, _vende(m, 3))
        # il mercato pesa uguale all'andata e al ritorno: resta la perdita dei due scarti
        assert vende == pytest.approx(compra * float(100 - sc) / float(100 + sc), rel=1e-6)
        with SessionLocal() as db:
            assert _soldi(db, db.get(Character, KELVIN)) < prima
            assert _pressione(db, m) == pytest.approx(partenza)
        # e al contrario: vendere e ricomprare subito
        with SessionLocal() as db:
            k = db.get(Character, KELVIN)
            _porta(db, k, m["spada"], 3)
            db.commit()
            prima = _soldi(db, k)
        _scambia(client, master, _vende(m, 3))
        _scambia(client, master, _compra(m, 3))
        with SessionLocal() as db:
            assert _soldi(db, db.get(Character, KELVIN)) < prima


def _altre_armi(db, m, valori: dict[str, float]) -> dict[str, int]:
    """Altri oggetti nella categoria della spada, con il loro valore; il fabbro ne ha, Kelvin no."""
    cats = [catalogo.trova(db, "categoria_oggetto", "Spade di prova").id]
    f = db.get(Npc, m["fabbro"])
    out = {}
    for nome, valore in valori.items():
        out[nome] = oggetti.crea(db, nome, valore=valore, categorie=cats).voce_id
        _porta(db, f, out[nome], 60)
    return out


@pytest.mark.parametrize("con_il_poco_all_andata", [True, False])
def test_un_giro_fra_merci_diverse_della_stessa_categoria_perde_sempre(client, master, mondo, con_il_poco_all_andata):
    """D637: chi compra cose da poco non alza il prezzo di una cosa cara. In qualunque ordine, un giro che lascia la
    borsa com'era costa esattamente i due scarti; con la pressione in copie qui si guadagnava."""
    with SessionLocal() as db:
        m = _apri(db, mondo, 1500)
        cose = _altre_armi(db, m, {"Coltellino di prova": 1, "Lama regale di prova": 2000})
        sc = _scarto(db)
        prima = _soldi(db, db.get(Character, KELVIN))
        db.commit()
    lama, poco = (cose["Lama regale di prova"], 1), (cose["Coltellino di prova"], 40)
    giro = [("chiedi", *lama), ("chiedi", *poco), ("dai", *lama), ("dai", *poco)]
    if not con_il_poco_all_andata:
        giro = [("chiedi", *poco), ("chiedi", *lama), ("dai", *poco), ("dai", *lama)]
    comprato = venduto = 0.0
    for lato, oid, n in giro:
        corpo = _compra(m, 1, voci=[{"lato": lato, "oggetto_id": oid, "quantita": n}])
        prezzo = _ok(client.post(f"{O}/anteprima", headers=master, json=corpo))["prezzo"]
        comprato, venduto = comprato + max(prezzo, 0), venduto - min(prezzo, 0)
        _scambia(client, master, corpo)
    assert venduto == pytest.approx(comprato * float(100 - sc) / float(100 + sc), rel=1e-6)
    with SessionLocal() as db:
        assert _soldi(db, db.get(Character, KELVIN)) < prima
        assert _pressione(db, m) == pytest.approx(0, abs=1e-6)
        assert mercato.differenze(db) == []


def test_una_copia_preme_di_quanto_vale(client, master, mondo):
    """D637: venti cose da uno premono come una da venti, e il ritocco del Master conta nel valore."""
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        cose = _altre_armi(db, m, {"Coltellino di prova": 1, "Daga di prova": 20})
        db.commit()

    def premuto(oid, n, **altro) -> float:
        prima = _riga_mondo(client, master, m)["pressione"]
        _scambia(client, master, _compra(m, 1, voci=[{"lato": "chiedi", "oggetto_id": oid, "quantita": n}], **altro))
        return _riga_mondo(client, master, m)["pressione"] - prima
    una = premuto(cose["Daga di prova"], 1)
    assert una > 0 and premuto(cose["Coltellino di prova"], 20) == pytest.approx(una, rel=1e-5)
    mezza = premuto(cose["Daga di prova"], 1, ritocco={"tipo": "aumenta", "valore": -50, "motivo": "Rovinata"})
    assert mezza == pytest.approx(una - 20 * 0.5, rel=1e-5)  # le percentuali si sommano sulla base (D17)


def test_il_tetto(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 1500)
        _giro, scorta, tetto = _numeri(db, 1500)
        V, sc = _valore(db, m), _scarto(db)
        _porta(db, db.get(Character, KELVIN), m["spada"], 2)
        db.commit()
    corpo = {"luogo_id": m["citta"], "categoria_id": m["cat"], "motivo": "Un'armata ha svuotato le botteghe"}
    _ok(client.post(f"{M}/pressione", headers=master, json={**corpo, "valore": 100 * float(scorta * V)}))
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 2)))
    assert Fraction(str(an["prezzo"])) == V * (1 + tetto) * (100 + sc) / 100 * 2
    assert _riga_mondo(client, master, m)["spostamento"] == float(tetto * 100)
    _ok(client.post(f"{M}/pressione", headers=master, json={**corpo, "valore": -100 * float(scorta * V)}))
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m, 2)))
    assert Fraction(str(-an["prezzo"])) == V * (1 - tetto) * (100 - sc) / 100 * 2
    assert _riga_mondo(client, master, m)["spostamento"] == -float(tetto * 100)


def test_il_pavimento_vince(client, master, mondo):
    """Con uno sconto che porta il valore vicino al pavimento, il mercato al tetto in giù non lo passa: il prezzo si
    ferma al pavimento, e una riga lo dice."""
    with SessionLocal() as db:
        m = _apri(db, mondo, 1500)
        _giro, scorta, tetto = _numeri(db, 1500)
        V, sc = _valore(db, m), _scarto(db)
        pav = 50 * R(db, "prezzo_pavimento") / 100
        sconto = 80
        Vr = V - 50 * Fraction(sconto, 100)  # le percentuali si sommano sulla base
        assert pav < Vr and Vr * (1 - tetto) < pav
        _porta(db, db.get(Character, KELVIN), m["spada"], 2)
        db.commit()
    _ok(client.post(f"{M}/pressione", headers=master, json={
        "luogo_id": m["citta"], "categoria_id": m["cat"], "valore": -100 * float(scorta * V), "motivo": "Un bottino"}))
    corpo = _vende(m, 2, ritocco={"tipo": "aumenta", "valore": -sconto, "motivo": "Ruggine"})
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=corpo))
    assert Fraction(str(-an["prezzo"])) == pav * (100 - sc) / 100 * 2
    assert any(r["passo"] == "mercato" and r["testo"].startswith("Pavimento") for r in an["righe"])
    # a metà strada: una parte dell'ordine sta sulla pendenza e una al pavimento
    _ok(client.post(f"{M}/pressione", headers=master, json={
        "luogo_id": m["citta"], "categoria_id": m["cat"], "valore": 0, "motivo": "Azzerata"}))
    with SessionLocal() as db:
        _porta(db, db.get(Character, KELVIN), m["spada"], 8)
        db.commit()
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m, 8, ritocco=corpo["ritocco"])))
    # con lo sconto ogni spada vale Vr, e preme di Vr: la scorta contiene più spade
    atteso = float(Vr) * _a_passi(0, -8, scorta * V / Vr, pav / Vr, 1 + tetto) * float(100 - sc) / 100 * 8
    assert -an["prezzo"] == pytest.approx(atteso, rel=1e-6) and -an["prezzo"] > float(pav * (100 - sc) / 100 * 8)


# ---------------------------------------------------------------- il tempo

def test_il_riassorbimento_dopo_un_avanzamento_del_tempo(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        giro, scorta, _tetto = _numeri(db, 15000)  # sei copie al giorno
    _scambia(client, master, _compra(m, 9))
    subito = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 1)))["prezzo"]
    with SessionLocal() as db:
        scritta = db.get(Pressione, (m["citta"], m["cat"]))
        assert (scritta.valore, _pressione(db, m)) == (_in_valore(db, m, 9), 9)
        tempo.avanza_orologio(db, GIORNO // 2)
        db.commit()
        atteso = 9 - float(giro) / 2
        assert _pressione(db, m) == pytest.approx(atteso)
        # si calcola alla lettura: la riga scritta non è cambiata
        assert db.get(Pressione, (m["citta"], m["cat"])).valore == _in_valore(db, m, 9)
        vale = _in_valore(db, m, 1)
    r = _riga_mondo(client, master, m)
    assert r["pressione"] == pytest.approx(atteso * vale) and r["torna_in"] == ceil(atteso / float(giro) * GIORNO)
    dopo = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 1)))["prezzo"]
    assert dopo < subito
    # uno scambio dopo: la pressione di prima si riassorbe fino a lì, poi prende le copie nuove
    _scambia(client, master, _compra(m, 2))
    with SessionLocal() as db:
        assert _pressione(db, m) == pytest.approx(atteso + 2)
        tempo.avanza_orologio(db, 30 * GIORNO)
        db.commit()
        assert _pressione(db, m) == 0  # si ferma a zero, non passa dall'altra parte
    r = _riga_mondo(client, master, m)
    assert (r["pressione"], r["spostamento"], r["torna_in"]) == (0, 0, None)
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 1)))
    with SessionLocal() as db:
        V, sc = _valore(db, m), _scarto(db)
        assert an["prezzo"] == pytest.approx(float(V * (1 + 1 / (2 * scorta)) * (100 + sc) / 100), rel=1e-9)


def test_la_pressione_sta_sull_orologio_del_mondo_non_sul_presente_di_chi_agisce(client, master, mondo):
    """D566, D617: lo scambio porta il presente del PG, la pressione l'ora del mondo."""
    from app import presenti
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        k = db.get(Character, KELVIN)
        ora = presenti.ora_di(db, None)
        presenti.riga(db, k).ora = ora + 10 * GIORNO
        db.commit()
    sid = _scambia(client, master, _compra(m, 5))
    with SessionLocal() as db:
        s = db.get(Scambio, sid)
        assert (s.ora_gioco, s.ora_mondo) == (ora + 10 * GIORNO, ora)
        assert (db.get(Pressione, (m["citta"], m["cat"])).ora, _pressione(db, m)) == (ora, 5)


def test_villaggio_contro_citta(client, master):
    """Lo stesso ordine scuote un villaggio e non si nota in una capitale (i due luoghi hanno gli abitanti di Alba
    Chiara e di Lumengarde nel seme)."""
    with SessionLocal() as db:
        cat = oggetti.crea_categoria(db, "Armi di prova").voce_id
        spada = db.get(Oggetto, oggetti.crea(db, "Spada goblin di prova", valore=40, categorie=[cat]).voce_id)
        mercato.imposta_giro(db, cat, GIRO_ARMI * 40)
        villaggio, capitale = luogo(db, "Villaggio di prova"), luogo(db, "Capitale di prova")
        _abitanti(db, villaggio.id, 2000)
        _abitanti(db, capitale.id, 500000)
        esiti = {}
        for posto, abitanti in ((villaggio, 2000), (capitale, 500000)):
            giro, scorta, tetto = _numeri(db, abitanti)
            st = prezzi.valore_di_mercato(db, spada, posto, quantita=12, compra=False)
            atteso = _a_passi(0, -12, scorta, 1 - tetto, 1 + tetto)
            assert float(st.valore) == pytest.approx(40 * atteso, rel=1e-6)
            assert float(st.spostamento) == pytest.approx((atteso - 1) * 100, rel=1e-4)
            x = mercato.di(db, posto, spada.voce_id)
            assert (x.giro, x.scorta) == (giro * 40, scorta * 40)
            esiti[posto.id] = (float(st.spostamento), 12 / float(giro))
        (sv, giorni_v), (sc_, giorni_c) = esiti[villaggio.id], esiti[capitale.id]
        assert sv < -30 and -1 < sc_ < 0  # il villaggio crolla, la capitale non se ne accorge
        assert giorni_v > 10 and giorni_c < 0.1  # e la riassorbe in settimane, contro un paio d'ore
        db.rollback()


# ---------------------------------------------------------------- che cosa conta, annullare, ricostruire

def test_doni_offerte_a_mano_e_bottini_non_muovono_il_mercato(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        k = db.get(Character, KELVIN)
        oggetti.dai(db, k, m["spada"], 5, causa=MASTER)  # ciò che il Master dà
        db.commit()
    # un'offerta con le monete scritte a mano, non al prezzo: è uno scambio avvenuto, ma senza un prezzo calcolato
    off = _ok(client.post(O, headers=master, json={
        "da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": m["fabbro"]},
        "voci": [{"lato": "dai", "oggetto_id": m["spada"], "quantita": 3},
                 {"lato": "chiedi", "oggetto_id": m["corona"], "quantita": 10}]}), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    with SessionLocal() as db:
        assert _pressione(db, m) == 0 and db.scalar(select(Pressione)) is None
        assert mercato.calcolata(db) == {}
    # il pagamento di uno scambio è in monete: le monete non premono su nessun mercato
    _scambia(client, master, _vende(m, 2))
    with SessionLocal() as db:
        assert {(p.possedimento_id, p.categoria_id): p.valore for p in db.scalars(select(Pressione))} == {
            (m["citta"], m["cat"]): _in_valore(db, m, -2)}


def test_annullare_rimette_la_pressione(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
    _scambia(client, master, _compra(m, 3))
    with SessionLocal() as db:
        tempo.avanza_orologio(db, GIORNO // 6)  # una copia riassorbita
        db.commit()
        assert _pressione(db, m) == pytest.approx(2)
    prima = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 1)))["prezzo"]
    sid = _scambia(client, master, _compra(m, 4))
    with SessionLocal() as db:
        assert _pressione(db, m) == pytest.approx(6)
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    with SessionLocal() as db:
        # com'era prima dello scambio annullato: non «meno quattro» sul numero di adesso
        assert _pressione(db, m) == pytest.approx(2) and mercato.differenze(db) == []
    assert _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m, 1)))["prezzo"] == pytest.approx(prima)


def test_la_pressione_si_ricostruisce_dal_registro(client, master, mondo):
    """La memoria e il registro dicono lo stesso numero dopo scambi, tempo che passa, un annullamento e una
    correzione del Master; cancellata la memoria, la ricostruzione la rifà uguale."""
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        altra = luogo(db, "Porto di prova")
        _abitanti(db, altra.id, 4000)
        mercante = png(db, "Mercante del porto di prova", altra.id)
        _porta(db, mercante, m["spada"], 30), _porta(db, mercante, m["corona"], 20000)
        m["porto"], m["mercante"] = altra.id, mercante.id
        db.commit()

    def al_porto(lato: str, n: int) -> dict:
        return {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": m["mercante"]}, "al_prezzo": True,
                "voci": [{"lato": lato, "oggetto_id": m["spada"], "quantita": n}]}

    def passa(secondi: int) -> None:
        with SessionLocal() as db:
            tempo.avanza_orologio(db, secondi)
            db.commit()

    _scambia(client, master, _compra(m, 7))
    passa(GIORNO // 30)
    _scambia(client, master, al_porto("chiedi", 5))
    passa(GIORNO // 40)
    _scambia(client, master, _vende(m, 4))
    da_annullare = _scambia(client, master, _vende(m, 2))
    _ok(client.post(f"{E}/scambi/{da_annullare}/annulla", headers=master))
    passa(GIORNO // 50)
    _ok(client.post(f"{M}/pressione", headers=master, json={
        "luogo_id": m["porto"], "categoria_id": m["cat"], "valore": -100, "motivo": "È arrivata una nave di armi"}))
    passa(GIORNO // 60)
    _scambia(client, master, al_porto("dai", 2))
    passa(GIORNO // 80)
    with SessionLocal() as db:
        assert mercato.differenze(db) == []
        scritte = {(p.possedimento_id, p.categoria_id): (p.valore, p.ora) for p in db.scalars(select(Pressione))}
        assert set(scritte) == {(m["citta"], m["cat"]), (m["porto"], m["cat"])}
        adesso = {k: _pressione(db, {"citta": k[0], "cat": k[1]}) for k in scritte}
        assert all(v != 0 for v in adesso.values())
        rifatta = {k: (round(float(c), 6), o) for k, (c, o) in mercato.calcolata(db).items()}
        assert rifatta == {k: (pytest.approx(c, abs=1e-5), o) for k, (c, o) in scritte.items()}
        # la memoria si perde: la ricostruzione la rifà
        for p in db.scalars(select(Pressione)):
            db.delete(p)
        db.commit()
        assert _pressione(db, m) == 0 and len(mercato.differenze(db)) == 2
    assert _ok(client.post(f"{M}/ricostruisci", headers=master))["righe"] == 2
    with SessionLocal() as db:
        assert mercato.differenze(db) == []
        assert {k: _pressione(db, {"citta": k[0], "cat": k[1]}) for k in scritte} == {
            k: pytest.approx(v, abs=1e-5) for k, v in adesso.items()}
        # la correzione del Master è scritta, con chi e perché, e dice dopo quale scambio sta
        r = db.scalar(select(PressioneRitocco))
        assert (r.possedimento_id, r.valore, r.motivo) == (m["porto"], -100, "È arrivata una nave di armi")
        assert r.autore_id is not None and r.dopo_scambio_id == da_annullare + 1  # l'annullamento è l'ultimo scambio


# ---------------------------------------------------------------- la vista Mondo e chi la vede

def test_la_vista_mondo_e_del_master_e_il_giocatore_vede_solo_la_riga(client, master, p1, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
    for metodo, url, corpo in (("get", M, None), ("post", f"{M}/ricostruisci", None),
                               ("post", f"{M}/pressione", {"luogo_id": m["citta"], "categoria_id": m["cat"],
                                                           "valore": 0, "motivo": "x"}),
                               ("put", f"{M}/categorie/{m['cat']}", {"valore": 1}),
                               ("put", f"{M}/misure/{m['cat']}", {"valore": 1})):
        r = getattr(client, metodo)(url, headers=p1, **({"json": corpo} if corpo is not None else {}))
        assert r.status_code == 403, (url, r.text)
    _scambia(client, master, _compra(m, 3))
    # il fabbro offre due spade a Kelvin, nel luogo scritto dal Master: il giocatore guarda l'anteprima dell'offerta
    off = _ok(client.post(O, headers=master, json={
        "da": {"tipo": "npc", "id": m["fabbro"]}, "a": {"tipo": "pg", "id": KELVIN}, "al_prezzo": True,
        "luogo_id": m["fucina"], "voci": [{"lato": "dai", "oggetto_id": m["spada"], "quantita": 2}]}), 201)
    an = _ok(client.post(f"{O}/{off['id']}/anteprima", headers=p1, json={}))
    assert "????" in _riga_mercato(an)["testo"]  # D640: Kelvin non conosce ancora la città
    with SessionLocal() as db:
        visione.rivela(db, db.get(Character, KELVIN), db.get(Possedimento, m["citta"]), "", visione.ESISTE)
        db.commit()
    an = _ok(client.post(f"{O}/{off['id']}/anteprima", headers=p1, json={}))
    riga = _riga_mercato(an)
    # la riga dice il luogo, la categoria e di quanto: né il giro, né la scorta, né le copie degli altri
    assert riga["effetto"].startswith("+") and "Lumengarde di prova" in riga["testo"]
    assert not any(parola in riga["testo"].lower() for parola in ("scorta", "giro", "pressione"))
    assert "3" not in riga["testo"]
    vista = _ok(client.get(M, headers=master))
    assert vista["regole"] == {k: float(R(SessionLocal(), k)) for k in (
        "mercato_scorta_giorni", "mercato_tetto", "mercato_taglia_riferimento", "mercato_costo_viaggio")}
    assert next(x for x in vista["categorie"] if x["id"] == m["cat"])["giro"] == _in_valore(SessionLocal(), m, Fraction(str(GIRO_ARMI)))
    assert next(x for x in vista["misure"] if x["nome"] == "Abitanti")["peso"] == 1


def test_il_master_scrive_la_pressione_con_un_motivo_e_cambia_pesi_e_giri(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        giro, _scorta, _tetto = _numeri(db, 15000)
        mid = catalogo.trova(db, "misura", "Abitanti").id
        vale = _in_valore(db, m, 1)
    corpo = {"luogo_id": m["citta"], "categoria_id": m["cat"], "valore": 12}
    assert client.post(f"{M}/pressione", headers=master, json=corpo).status_code == 422  # senza motivo
    assert client.post(f"{M}/pressione", headers=master, json={**corpo, "motivo": "  "}).status_code == 422
    assert client.post(f"{M}/pressione", headers=master,
                       json={**corpo, "luogo_id": 999999, "motivo": "x"}).status_code == 404
    # un luogo senza mercato di quella categoria non ha una pressione da scrivere
    assert client.post(f"{M}/pressione", headers=master,
                       json={**corpo, "luogo_id": m["fucina"], "motivo": "x"}).status_code == 422
    vista = _ok(client.post(f"{M}/pressione", headers=master, json={**corpo, "motivo": "Si arma la milizia"}))
    r = next(x for x in vista["righe"] if x["luogo"]["id"] == m["citta"] and x["categoria"]["id"] == m["cat"])
    assert (r["pressione"], r["ritocco"]["motivo"], r["ritocco"]["valore"]) == (12, "Si arma la milizia", 12)
    # il peso della misura raddoppia la taglia: il giro raddoppia, e non è scritto da nessuna parte
    vista = _ok(client.put(f"{M}/misure/{mid}", headers=master, json={"valore": 2}))
    r = next(x for x in vista["righe"] if x["luogo"]["id"] == m["citta"] and x["categoria"]["id"] == m["cat"])
    assert r["giro"] == pytest.approx(2 * float(giro) * vale) and r["taglia"] == 30000
    # tolto il giro alla categoria, quel mercato non c'è più; rimesso, la pressione scritta torna a valere
    vista = _ok(client.put(f"{M}/categorie/{m['cat']}", headers=master, json={"valore": None}))
    assert not [x for x in vista["righe"] if x["categoria"]["id"] == m["cat"]]
    vista = _ok(client.put(f"{M}/categorie/{m['cat']}", headers=master, json={"valore": GIRO_ARMI * vale}))
    assert next(x for x in vista["righe"]
                if x["luogo"]["id"] == m["citta"] and x["categoria"]["id"] == m["cat"])["pressione"] == 12
    assert client.put(f"{M}/categorie/{mid}", headers=master, json={"valore": 1}).status_code == 404
    assert client.put(f"{M}/misure/{mid}", headers=master, json={"valore": -1}).status_code == 422


def test_il_seme_ha_un_villaggio_e_una_capitale_con_il_loro_mercato(client, master):
    """Il seme: «Abitanti» fa la taglia e «Armi» ha un giro. Lumengarde e Alba Chiara hanno il mercato delle armi, con
    il giro in proporzione agli abitanti."""
    with SessionLocal() as db:
        armi = catalogo.trova(db, "categoria_oggetto", "Armi").id
        abitanti = catalogo.trova(db, "misura", "Abitanti").id
        g, rif = mercato.giri(db)[armi], R(db, "mercato_taglia_riferimento")
        assert mercato.pesi(db)[abitanti] == 1
        for nome in ("Lumengarde", "Alba Chiara"):
            posto = db.scalar(select(Possedimento).where(Possedimento.nome == nome))
            ab = Fraction(str(db.get(PossedimentoMisura, (posto.id, abitanti)).valore))
            x = mercato.del_luogo(db, posto, armi)
            assert x.giro == ab * g / rif and x.scorta == x.giro * R(db, "mercato_scorta_giorni")
    righe = _ok(client.get(M, headers=master))["righe"]
    assert {r["luogo"]["nome"] for r in righe} >= {"Lumengarde", "Alba Chiara"}
    assert all(r["pressione"] == 0 and r["torna_in"] is None for r in righe)


def test_ogni_riga_apre_cio_che_l_ha_mossa(client, master, mondo):
    """A011: dalla riga di un mercato il Master legge gli scambi che l'hanno mossa, con quanto hanno premuto, e le sue
    correzioni, dal più recente. Uno scambio annullato non c'è più; un giocatore non legge nulla."""
    with SessionLocal() as db:
        m = _apri(db, mondo, 1500)
        V = float(_in_valore(db, m, 1))
    chi = {"luogo_id": m["citta"], "categoria_id": m["cat"]}
    assert _ok(client.get(f"{M}/mosse", headers=master, params=chi)) == {"mosse": [], "altre": 0}
    primo = _scambia(client, master, _compra(m, 4))
    _ok(client.post(f"{M}/pressione", headers=master, json={**chi, "valore": 2 * V, "motivo": "Una carovana"}))
    secondo = _scambia(client, master, _vende(m, 3))
    x = _ok(client.get(f"{M}/mosse", headers=master, params=chi))
    assert x["altre"] == 0
    assert [(f["scambio"]["id"] if f["scambio"] else None, f["ritocco"]["motivo"] if f["ritocco"] else None)
            for f in x["mosse"]] == [(secondo, None), (None, "Una carovana"), (primo, None)]
    assert [f["preme"] for f in x["mosse"]] == [pytest.approx(-3 * V), None, pytest.approx(4 * V)]
    _ok(client.post(f"{E}/scambi/{secondo}/annulla", headers=master))
    x = _ok(client.get(f"{M}/mosse", headers=master, params=chi))
    assert [f["scambio"]["id"] for f in x["mosse"] if f["scambio"]] == [primo]
    assert client.get(f"{M}/mosse", headers=master, params={**chi, "luogo_id": 999999}).status_code == 404
    from conftest import login
    assert client.get(f"{M}/mosse", headers=login(client, "giocatore1"), params=chi).status_code == 403
