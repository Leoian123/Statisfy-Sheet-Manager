"""D605 punto 4, D605-T, D615 (tappa 2 del motore economico): pagare in monete.

`oggetti.sposta_quantita` gira sulle pile; `valute.paga` sceglie le monete, arrotonda una volta, fa dare il resto ed è
tutto o niente; `valute.anteprima` dice che cosa succederebbe senza scrivere. I numeri attesi si calcolano dai valori
delle monete, non si copiano. La conservazione (`registro.squilibri`) la controlla `conftest` dopo ogni test.
"""
from fractions import Fraction
from math import ceil, floor

import pytest
from sqlalchemy import func, select

from app import oggetti, registro, valute
from app.db import SessionLocal
from app.models import Movimento, OggettoIstanza
from test_oggetti_a import cat_id, nuovo, sezione

KELVIN, ERIC = 1, 2
MASTER = registro.Causa("master")
SCAMBIO = registro.Causa("scambio")


def _pg(db, ident: int):
    return oggetti.portatore(db, "pg", ident)


def _moneta(db, nome: str) -> int:
    return oggetti.per_nome(db, nome).voce_id


def _porta(db, p, oggetto_id: int, n: int) -> None:
    """La borsa di `p` ha esattamente `n` copie dell'oggetto."""
    ha = oggetti.quante(db, p, oggetto_id)
    if ha > n:
        oggetti.togli_quantita(db, p, oggetto_id, ha - n, causa=MASTER)
    elif ha < n:
        oggetti.dai(db, p, oggetto_id, n - ha, causa=MASTER)


def _borse(db, *chi) -> list[dict[int, int]]:
    return [{o: n for (_, o), n in registro.borse(db, p.portatore_id).items()} for p in chi]


def _valore(db, nome: str) -> Fraction:
    return next(v.valore for v in valute.valute(db) if v.nome == nome)


def _ultimo(db) -> int:
    return db.scalar(select(func.max(Movimento.id))) or 0


def _scena(db, corone_k: int, scellini_k: int, corone_e: int, scellini_e: int):
    k, e = _pg(db, KELVIN), _pg(db, ERIC)
    c, s = _moneta(db, "Corona"), _moneta(db, "Scellino")
    _porta(db, k, c, corone_k), _porta(db, k, s, scellini_k)
    _porta(db, e, c, corone_e), _porta(db, e, s, scellini_e)
    db.flush()
    return k, e, c, s


# ---------------------------------------------------------------- sposta_quantita

def test_sposta_quantita_gira_sulle_pile_e_lascia_per_ultime_le_copie_indossate(client, master):
    oid = nuovo(client, master, nome="Anello di prova", impilabile=False)["id"]
    with SessionLocal() as db:
        k, e = _pg(db, KELVIN), _pg(db, ERIC)
        prima, seconda, terza = oggetti.dai(db, k, oid, 3, causa=MASTER)
        prima.alternativa = 1  # la più vecchia è indossata: se ne va per ultima
        db.flush()
        ultimo = _ultimo(db)
        oggetti.sposta_quantita(db, k, e, oid, 2, causa=SCAMBIO)
        assert [i.id for i in oggetti.copie_di(db, k, oid)] == [prima.id]
        assert {i.id for i in oggetti.copie_di(db, e, oid)} == {seconda.id, terza.id}
        righe = list(db.scalars(select(Movimento).where(Movimento.id > ultimo).order_by(Movimento.id)))
        assert [(m.quantita, m.da_portatore_id, m.a_portatore_id, m.causa) for m in righe] == \
            [(1, k.portatore_id, e.portatore_id, "scambio")] * 2
        # se le copie non bastano non si muove nulla
        with pytest.raises(oggetti.OggettoNonValido):
            oggetti.sposta_quantita(db, k, e, oid, 2, causa=SCAMBIO)
        assert oggetti.quante(db, k, oid) == 1 and oggetti.quante(db, e, oid) == 2
        oggetti.sposta_quantita(db, k, e, oid, 1, causa=SCAMBIO)
        assert db.get(OggettoIstanza, prima.id).alternativa is None  # arriva nella borsa
        assert oggetti.quante(db, e, oid) == 3
        db.commit()


def test_sposta_quantita_prende_una_parte_di_una_pila_e_vale_per_ogni_oggetto(client, master):
    oid = nuovo(client, master, nome="Chiodo di prova", impilabile=True)["id"]
    with SessionLocal() as db:
        k, e = _pg(db, KELVIN), _pg(db, ERIC)
        oggetti.dai(db, k, oid, 10, causa=MASTER)
        oggetti.sposta_quantita(db, k, e, oid, 4, causa=SCAMBIO)
        assert (oggetti.quante(db, k, oid), oggetti.quante(db, e, oid)) == (6, 4)
        oggetti.togli_quantita(db, e, oid, 4, causa=MASTER)
        assert oggetti.copie_di(db, e, oid) == []
        with pytest.raises(oggetti.OggettoNonValido):
            oggetti.togli_quantita(db, k, oid, 7, causa=MASTER)
        assert oggetti.quante(db, k, oid) == 6
        db.commit()


# ---------------------------------------------------------------- pagare

def test_le_valute_sono_gli_oggetti_della_categoria_delle_monete_con_un_valore(client, master):
    with SessionLocal() as db:
        vv = valute.valute(db)
        assert {"Corona", "Scellino"} <= {v.nome for v in vv}
        assert [v.valore for v in vv] == sorted((v.valore for v in vv), reverse=True)
        assert _valore(db, "Corona") == 1 and valute.unita(vv) == min(v.valore for v in vv)
        assert all(v.oggetto_id != oggetti.per_nome(db, "Spada di Ferro").voce_id for v in vv)


def test_pagamento_esatto_senza_resto(client, master):
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 60, 40, 0, 0)
        vs = _valore(db, "Scellino")
        importo = Fraction("52.25")
        corone = floor(importo)
        scellini = (importo - corone) / vs
        ultimo, borse = _ultimo(db), _borse(db, k, e)
        ante = valute.anteprima(db, k, e, importo)
        assert _borse(db, k, e) == borse and _ultimo(db) == ultimo  # l'anteprima non scrive
        p = valute.paga(db, k, e, 52.25, causa=SCAMBIO)
        assert p == ante and p.proposta and p.si_puo and not p.serve_conferma
        assert p.monete == {c: corone, s: scellini} and p.resto == {} and p.dovuto == importo
        assert (oggetti.quante(db, k, c), oggetti.quante(db, k, s)) == (60 - corone, 40 - scellini)
        assert (oggetti.quante(db, e, c), oggetti.quante(db, e, s)) == (corone, scellini)
        righe = list(db.scalars(select(Movimento).where(Movimento.id > ultimo)))
        assert {(m.oggetto_id, m.quantita, m.causa) for m in righe} == {(c, corone, "scambio"), (s, scellini, "scambio")}
        db.commit()


def test_il_resto_lo_da_chi_incassa_dalla_sua_borsa(client, master):
    """A011, esempio 1: chi ha solo corone ne dà una in più e riceve il resto in scellini."""
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 60, 0, 0, 30)
        vs = _valore(db, "Scellino")
        importo = Fraction("52.25")
        date = ceil(importo)
        resto = (date - importo) / vs
        p = valute.paga(db, k, e, importo, causa=SCAMBIO)
        assert p.monete == {c: date} and p.resto == {s: resto} and p.resto_mancante == 0
        assert p.resto_dovuto == date - importo
        assert (oggetti.quante(db, k, c), oggetti.quante(db, k, s)) == (60 - date, resto)
        assert (oggetti.quante(db, e, c), oggetti.quante(db, e, s)) == (date, 30 - resto)
        db.commit()


def test_le_monete_le_sceglie_chi_paga(client, master):
    """D615: la proposta non impone nulla. Kelvin ha gli scellini ma sceglie di dare solo corone."""
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 60, 40, 0, 30)
        vs = _valore(db, "Scellino")
        importo = Fraction("52.25")
        p = valute.paga(db, k, e, importo, causa=SCAMBIO, monete={c: 53})
        assert not p.proposta and p.monete == {c: 53} and p.resto == {s: (53 - importo) / vs}
        assert oggetti.quante(db, k, s) == 40 + (53 - importo) / vs
        # monete scelte che non bastano, che non si hanno, o che non sono valute: un motivo, e nulla si muove
        prima = _borse(db, k, e)
        spada = oggetti.per_nome(db, "Spada di Ferro").voce_id
        for scelte in ({c: 1}, {c: 10 ** 6}, {spada: 1}):
            a = valute.anteprima(db, k, e, 3, monete=scelte)
            assert not a.si_puo and a.motivo
            with pytest.raises(valute.PagamentoNonValido):
                valute.paga(db, k, e, 3, causa=SCAMBIO, monete=scelte)
        assert _borse(db, k, e) == prima
        db.commit()


def test_un_solo_arrotondamento_alla_valuta_piu_piccola_a_sfavore_di_chi_agisce(client, master):
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 600, 40, 600, 40)
        u = valute.unita(valute.valute(db))
        importo = Fraction("493.71")
        su, giu = ceil(importo / u) * u, floor(importo / u) * u
        assert giu < importo < su
        compra = valute.anteprima(db, k, e, importo)  # chi paga agisce: paga in su
        vende = valute.anteprima(db, e, k, importo, agisce=valute.INCASSA)  # chi incassa agisce: incassa in giù
        assert (compra.dovuto, vende.dovuto, compra.unita) == (su, giu, u)
        for p in (compra, vende):  # ciò che passa, meno il resto, è il dovuto: nessun altro arrotondamento
            vv = valute.valute(db)
            val = {v.oggetto_id: v.valore for v in vv}
            assert sum(val[o] * n for o, n in p.monete.items()) - sum(val[o] * n for o, n in p.resto.items()) == p.dovuto
        with pytest.raises(valute.PagamentoNonValido):
            valute.anteprima(db, k, e, 0)
        with pytest.raises(valute.PagamentoNonValido):
            valute.anteprima(db, k, k, 1)


def test_tre_valute_con_cambi_diversi(client, master):
    monete = cat_id(sezione(client, master), "Monete")
    fid = nuovo(client, master, nome="Fiorino di prova", impilabile=True, valore=0.5, categorie=[monete])["id"]
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 3, 2, 0, 10)
        oggetti.dai(db, k, fid, 5, causa=MASTER)
        vf, vs = _valore(db, "Fiorino di prova"), _valore(db, "Scellino")
        assert valute.unita(valute.valute(db)) == vs  # il fiorino non è la più piccola
        ricco = valute.ricchezza(db, k).valute
        assert ricco == 3 + 5 * vf + 2 * vs
        # esatto: tutte le corone, poi i fiorini, poi gli scellini
        importo = 3 + 2 * vf + 2 * vs
        assert valute.anteprima(db, k, e, importo).monete == {c: 3, fid: 2, s: 2}
        # non esatto: gli scellini non bastano, un fiorino in più e il resto in scellini
        importo = 3 + 2 * vf + 7 * vs
        p = valute.paga(db, k, e, importo, causa=SCAMBIO)
        assert p.monete == {c: 3, fid: 3} and p.resto == {s: (vf - 7 * vs) / vs}
        assert valute.ricchezza(db, k).valute == ricco - importo
        assert valute.ricchezza(db, e).valute == 10 * vs + importo
        db.commit()


def test_borsa_insufficiente_niente_si_muove(client, master):
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 5, 3, 0, 0)
        ha = valute.ricchezza(db, k).valute
        prima, ultimo = _borse(db, k, e), _ultimo(db)
        a = valute.anteprima(db, k, e, ha + 1)
        assert not a.si_puo and valute.testo(ha) in a.motivo and a.monete == {}
        with pytest.raises(valute.PagamentoNonValido) as err:
            valute.paga(db, k, e, ha + 1, causa=SCAMBIO)
        assert not isinstance(err.value, valute.RestoMancante)
        assert _borse(db, k, e) == prima and _ultimo(db) == ultimo


def test_resto_che_manca_avviso_e_conferma_poi_rende_cio_che_puo(client, master):
    """D615: il fabbro deve 15 scellini di resto e ne ha 10. Senza conferma non si muove nulla; confermato, rende i
    10 che ha e la differenza resta a lui."""
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 60, 0, 0, 10)
        vs = _valore(db, "Scellino")
        importo = Fraction("52.25")
        date = ceil(importo)
        manca = (date - importo) - 10 * vs
        assert manca > 0
        prima, ultimo = _borse(db, k, e), _ultimo(db)
        a = valute.anteprima(db, k, e, importo)
        assert a.si_puo and a.serve_conferma and a.resto == {s: 10} and a.resto_mancante == manca
        with pytest.raises(valute.RestoMancante) as err:
            valute.paga(db, k, e, importo, causa=SCAMBIO)
        assert err.value.piano == a and valute.testo(manca) in str(err.value)
        assert _borse(db, k, e) == prima and _ultimo(db) == ultimo
        p = valute.paga(db, k, e, importo, causa=SCAMBIO, resto_mancante_accettato=True)
        assert p == a
        assert (oggetti.quante(db, k, c), oggetti.quante(db, k, s)) == (60 - date, 10)
        assert (oggetti.quante(db, e, c), oggetti.quante(db, e, s)) == (date, 0)
        db.commit()


def test_la_proposta_preferisce_la_moneta_in_piu_di_cui_si_puo_rendere_il_resto(client, master):
    monete = cat_id(sezione(client, master), "Monete")
    fid = nuovo(client, master, nome="Fiorino di prova", impilabile=True, valore=0.5, categorie=[monete])["id"]
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 5, 0, 0, 0)
        oggetti.dai(db, k, fid, 5, causa=MASTER)
        oggetti.dai(db, e, fid, 1, causa=MASTER)  # Eric può rendere mezzo, non un quarto
        vf = _valore(db, "Fiorino di prova")
        p = valute.anteprima(db, k, e, Fraction("0.5"))
        assert p.monete == {fid: 1} and p.resto == {}
        q = valute.anteprima(db, k, e, Fraction("2.5") + valute.unita(valute.valute(db)))
        # un fiorino in più lascerebbe un resto in scellini che Eric non ha; nessuna scelta lo evita: serve la conferma
        assert q.serve_conferma and sum(q.monete.values()) >= 3
        assert q.resto_mancante < vf


def test_nessuno_e_il_mondo_pagare_distrugge_e_incassare_fa_nascere(client, master):
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 10, 10, 0, 0)
        vs = _valore(db, "Scellino")
        ultimo = _ultimo(db)
        importo = Fraction("3.75")
        p = valute.paga(db, k, None, importo, causa=MASTER, monete={c: 4})  # un tributo: il resto nasce dal mondo
        assert p.resto == {s: (4 - importo) / vs} and p.resto_mancante == 0
        assert (oggetti.quante(db, k, c), oggetti.quante(db, k, s)) == (6, 10 + (4 - importo) / vs)
        q = valute.paga(db, None, e, importo, causa=MASTER)  # una paga dal mondo: sempre esatta
        val = {v.oggetto_id: v.valore for v in valute.valute(db)}
        assert sum(val[o] * n for o, n in q.monete.items()) == importo and q.resto == {}
        assert valute.ricchezza(db, e).valute == importo
        righe = list(db.scalars(select(Movimento).where(Movimento.id > ultimo).order_by(Movimento.id)))
        assert [(m.da_portatore_id, m.a_portatore_id) for m in righe] == [
            (k.portatore_id, None), (None, k.portatore_id)] + [(None, e.portatore_id)] * len(q.monete)
        with pytest.raises(valute.PagamentoNonValido):
            valute.paga(db, None, None, 1, causa=MASTER)
        with pytest.raises(TypeError):
            valute.paga(db, k, e, 1, causa=None)
        db.commit()


def test_la_ricchezza_di_una_borsa_e_gli_oggetti_senza_valore(client, master):
    sasso = nuovo(client, master, nome="Sasso senza valore", impilabile=True)["id"]
    gemma = nuovo(client, master, nome="Gemma di prova", impilabile=True, valore=7)["id"]
    with SessionLocal() as db:
        k, e, c, s = _scena(db, 4, 6, 0, 0)
        vs = _valore(db, "Scellino")
        prima = valute.ricchezza(db, k)
        oggetti.dai(db, k, sasso, 3, causa=MASTER)
        oggetti.dai(db, k, gemma, 2, causa=MASTER)
        r = valute.ricchezza(db, k)
        assert r.valute == prima.valute == 4 + 6 * vs
        assert r.totale == prima.totale + 2 * 7  # il sasso non conta, mai zero (D6)
        assert r.senza_valore == prima.senza_valore + 3 and r.valute_senza_valore == 0
        db.commit()
