"""D610, D605-T (tappa 7 del motore economico): il guadagno come lettura del registro, e il costo di ciò che si ha.

I numeri attesi si calcolano dalle regole e dai prezzi degli scambi, con una tolleranza dove le monete arrotondano.
"""
from fractions import Fraction

import pytest

from app import guadagno as G
from app import oggetti, registro
from app.db import SessionLocal
from app.models import Character, Npc, Oggetto, Scambio
from test_economia import E, _scambia
from test_scambi import KELVIN, MASTER, O, _compra, _ok, _porta, _valore, _vende, mondo  # noqa: F401


def _k(db) -> Character:
    return db.get(Character, KELVIN)


def _pagato(db, sid: int, chi: int) -> Fraction:
    """Quante monete `chi` ha dato (più di zero) o avuto (meno) in uno scambio, dal registro."""
    monete = {o.voce_id for o in oggetti.oggetti_valuta(db)}
    return sum((Fraction(str(m.valore)) * m.quantita * (1 if m.da_portatore_id == chi else -1)
                for m in registro.movimenti_di(db, sid) if m.oggetto_id in monete), Fraction(0))


def _da_ora(db) -> tuple[int, dict]:
    pid = _k(db).portatore_id
    return pid, G.conto(db, pid).somme()


def _piu(prima: dict, dopo: dict) -> dict:
    return {g: dopo[g] - prima[g] for g in dopo if dopo[g] != prima[g]}


def _a_mano(client, chi, m, dai=(), chiedi=()) -> int:
    """Uno scambio con il prezzo scritto dalle parti: Kelvin e il fabbro."""
    voci = [{"lato": lato, "oggetto_id": o, "quantita": n} for lato, vv in (("dai", dai), ("chiedi", chiedi))
            for o, n in vv]
    return _scambia(client, chi, {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": m["fabbro"]},
                                  "voci": voci})


@pytest.fixture
def senza_spade(mondo):  # noqa: F811
    with SessionLocal() as db:
        _porta(db, _k(db), mondo["spada"], 0)
        db.commit()
    return mondo


def test_comprare_e_rivendere_costa_cio_che_si_e_pagato(client, master, senza_spade):
    m = senza_spade
    with SessionLocal() as db:
        pid, prima = _da_ora(db)
    compra = _scambia(client, master, _compra(m))
    with SessionLocal() as db:
        speso = _pagato(db, compra, pid)
        assert speso > 0 and G.conto(db, pid).costi[m["spada"]].medio == speso
    vende = _scambia(client, master, _vende(m))
    with SessionLocal() as db:
        incasso = -_pagato(db, vende, pid)
        assert _piu(prima, _da_ora(db)[1]) == {G.SPESO: speso, G.INCASSATO: incasso, G.COSTO_VENDUTO: speso}
        assert incasso < speso  # nello stesso luogo si perde (D606)
        assert m["spada"] not in G.conto(db, pid).costi


def test_un_dono_costa_il_suo_valore_e_venderlo_non_lo_conta_due_volte(client, master, senza_spade):
    m = senza_spade
    with SessionLocal() as db:
        pid, prima = _da_ora(db)
        oggetti.dai(db, _k(db), m["spada"], 1, causa=MASTER)
        db.commit()
        valore = Fraction(str(oggetti.derivati(db.get(Oggetto, m["spada"]))["valori"]["valore"]))
        assert _piu(prima, _da_ora(db)[1]) == {G.RICEVUTO: valore}
        assert G.conto(db, pid).costi[m["spada"]].medio == valore
    sid = _scambia(client, master, _vende(m))
    with SessionLocal() as db:
        assert _piu(prima, _da_ora(db)[1]) == {G.RICEVUTO: valore, G.COSTO_VENDUTO: valore,
                                              G.INCASSATO: -_pagato(db, sid, pid)}


def test_il_costo_medio_e_la_media_e_un_consumo_esce_a_quel_costo(client, master, senza_spade):
    m = senza_spade
    with SessionLocal() as db:
        pid = _k(db).portatore_id
    a = _a_mano(client, master, m, dai=[(m["corona"], 20)], chiedi=[(m["spada"], 1)])
    b = _a_mano(client, master, m, dai=[(m["corona"], 40)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        tot = _pagato(db, a, pid) + _pagato(db, b, pid)
        _, prima = _da_ora(db)
        assert G.conto(db, pid).costi[m["spada"]].medio == tot / 2
        oggetti.togli_quantita(db, _k(db), m["spada"], 1, causa=MASTER)
        db.commit()
        c = G.conto(db, pid).costi[m["spada"]]
        assert (c.copie, c.totale) == (1, tot / 2) and not _piu(prima, _da_ora(db)[1])  # non è una vendita


def test_un_incasso_conta_al_massimo_il_valore_di_mercato(client, master, senza_spade):
    """Vendere a un complice per molto più del valore: conta il valore."""
    m = senza_spade
    with SessionLocal() as db:
        oggetti.dai(db, _k(db), m["spada"], 1, causa=MASTER)
        db.commit()
        pid, prima = _da_ora(db)
    sid = _a_mano(client, master, m, dai=[(m["spada"], 1)], chiedi=[(m["corona"], 150)])
    with SessionLocal() as db:
        spada = next(x for x in registro.movimenti_di(db, sid) if x.oggetto_id == m["spada"])
        massimo = G._di_mercato(spada)
        assert -_pagato(db, sid, pid) > massimo
        assert _piu(prima, _da_ora(db)[1])[G.INCASSATO] == massimo


def test_senza_un_valore_non_conta_e_lo_dice(client, master, senza_spade):
    m = senza_spade
    with SessionLocal() as db:
        sasso = oggetti.crea(db, "Sasso di prova").voce_id
        oggetti.dai(db, _k(db), sasso, 2, causa=MASTER)
        db.commit()
        pid, prima = _da_ora(db)
        c = G.conto(db, pid).costi[sasso]
        assert (c.copie, c.ignote, c.medio) == (0, 2, None)
    sid = _a_mano(client, master, m, dai=[(sasso, 1)], chiedi=[(m["corona"], 100)])
    with SessionLocal() as db:
        assert not _piu(prima, _da_ora(db)[1])
        assert next(f for f in G.conto(db, pid).fatti if f.scambio_id == sid).fuori == 1


def test_un_baratto_e_una_vendita_e_un_acquisto(client, master, senza_spade):
    m = senza_spade
    with SessionLocal() as db:
        scudo = oggetti.crea(db, "Scudo di prova del baratto", valore=30).voce_id
        oggetti.dai(db, _k(db), scudo, 1, causa=MASTER)
        db.commit()
        pid, prima = _da_ora(db)
    sid = _a_mano(client, master, m, dai=[(scudo, 1), (m["corona"], 10)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        vale = G._di_mercato(next(x for x in registro.movimenti_di(db, sid) if x.oggetto_id == scudo))
        assert vale > 0
        dato = vale + _pagato(db, sid, pid)
        assert _piu(prima, _da_ora(db)[1]) == {G.INCASSATO: vale, G.COSTO_VENDUTO: 30, G.SPESO: dato}
        assert G.conto(db, pid).costi[m["spada"]].medio == dato


def test_annullare_riporta_il_conto_com_era(client, master, senza_spade):
    m = senza_spade
    with SessionLocal() as db:
        pid, prima = _da_ora(db)
        costi = G.conto(db, pid).costi
    sid = _scambia(client, master, _compra(m))
    with SessionLocal() as db:
        assert _da_ora(db)[1] != prima
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    with SessionLocal() as db:
        assert _da_ora(db)[1] == prima and G.conto(db, pid).costi == costi


def test_una_paga_e_reddito_per_chi_la_riceve_e_pagato_per_chi_la_da(client, master, senza_spade):
    m = senza_spade
    with SessionLocal() as db:
        f = db.get(Npc, m["fabbro"]).portatore_id
        pid, prima = _da_ora(db)
        prima_f = G.conto(db, f).somme()
    s = _ok(client.post(f"{E}/scadenze", headers=master, json={
        "testo": "Paga", "da": {"tipo": "npc", "id": m["fabbro"]}, "a": {"tipo": "pg", "id": KELVIN},
        "quantita": 12, "tra_s": 0}), 201)
    _ok(client.post(f"{E}/scadenze/{s['id']}/registra", headers=master))
    with SessionLocal() as db:
        assert _piu(prima, _da_ora(db)[1]) == {G.RICEVUTO: 12}
        assert _piu(prima_f, G.conto(db, f).somme()) == {G.PAGATO: 12}


def test_il_periodo_e_i_movimenti_senza_ora(client, master, senza_spade):
    m = senza_spade
    sid = _scambia(client, master, _compra(m))
    with SessionLocal() as db:
        c = G.conto(db, _k(db).portatore_id)
        ora = db.get(Scambio, sid).ora_gioco
        speso = c.somme()[G.SPESO]
        assert speso > 0 and c.somme(ora - 1)[G.SPESO] == speso and c.somme(ora)[G.SPESO] == 0
        c.fatti[-1].ora = None
        assert c.somme()[G.SPESO] == speso and c.somme(ora - 1)[G.SPESO] == 0


def test_una_rettifica_non_e_ne_entrata_ne_uscita(client, master, senza_spade):
    with SessionLocal() as db:
        pid, prima = _da_ora(db)
        registro.scrivi(db, senza_spade["spada"], 1, None, pid, registro.RETTIFICA)
        c = G.conto(db, pid)
        assert c.somme() == prima and c.costi[senza_spade["spada"]].copie == 1
        db.rollback()
