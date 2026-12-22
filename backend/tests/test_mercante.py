"""D610, D611, D632–D635 (tappa 7 del motore economico): le voci del guadagno, il valore di mercato e il costo medio
scritti, l'evento «alla conclusione di uno scambio», la forza che viene dal guadagno, e Commercio che non lo legge mai.

La classe mercante si scrive qui **con i soli pezzi**: una classe che concede una passiva, la passiva che ascolta l'evento e
applica uno status con un tetto. Nessun ramo del codice la conosce (D112).
"""
import os
import subprocess
import sys
from fractions import Fraction
from math import floor
from pathlib import Path

import pytest
from sqlalchemy import delete, select

from app import guadagno as G
from app import anello_commercio, catalogo, oggetti, presenti, prezzi, registro
from app import lettura_guadagno as LG
from app.db import SessionLocal
from app.models import Character, CostoMedio, Movimento, Npc, Scambio, StatusIstanza
from conftest import dai_abilita
from test_economia import E, _scambia
from test_guadagno import _a_mano, _k, _pagato, senza_spade  # noqa: F401
from test_prezzi import commercio
from test_scambi import KELVIN, MASTER, O, _compra, _ok, _porta, _vende, mondo  # noqa: F401

VOCI = "/api/catalogo/voci-guadagno"
GIORNO = 86400


def _voce(client, master, nome: str, **corpo) -> int:
    return _ok(client.post(VOCI, headers=master, json={"nome": nome, **corpo}), 201)["id"]


def _status(client, master, nome: str, **corpo) -> int:
    return _ok(client.post("/api/status", headers=master, json={"nome": nome, "polarita": "buono", **corpo}), 201)["id"]


def _applica(status_id: int, formula: dict | None = None, **effetto) -> dict:
    return {"trigger": {"evento": "scambio_concluso"}, "bersaglio": {"lato": "se"},
            "azione": {"op": "status_applica", "applicazione": {"status_id": status_id, "perenne": True}},
            **({"formula": formula} if formula else {}), **effetto}


def _aggiorna(status_id: int, voce_id: int, ogni: float, **limiti) -> dict:
    """«Alla conclusione di uno scambio»: toglie lo status di prima e lo rimette con la forza di adesso."""
    return {"v": 1, "tipo": "passiva", "effetti": [
        {"trigger": {"evento": "scambio_concluso"}, "bersaglio": {"lato": "se"},
         "azione": {"op": "status_rimuovi", "status": f"voce:{status_id}"}},
        _applica(status_id, {"base": "voce_guadagno", "voce": f"voce:{voce_id}", "ogni": ogni, **limiti})]}


def _istanze(db, status_id: int, pid: int) -> list[StatusIstanza]:
    return list(db.scalars(select(StatusIstanza).where(StatusIstanza.status_id == status_id,
                                                       StatusIstanza.portatore_id == pid)))


def _forza(db, status_id: int, pid: int) -> float | None:
    righe = _istanze(db, status_id, pid)
    assert len(righe) <= 1, "una copia sola"
    return righe[0].valore if righe else None


def _vale(db, voce_id: int, p) -> float | None:
    return LG.valori(db, p)[voce_id]


# ---------------------------------------------------------------- le voci, contenuto del catalogo

def test_le_voci_del_seme_sono_contenuto_con_la_formula_come_dato(client, master, senza_spade):  # noqa: F811
    m = senza_spade
    d = _ok(client.get(VOCI, headers=master))
    per_nome = {v["nome"]: v for v in d["voci"]}
    attese = {"Guadagno del mercante": {"incassato": 1, "costo_venduto": -1},
              "Utile di bottega": {"incassato": 1, "speso": -1, "pagato": -1}, "Reddito": {"ricevuto": 1}}
    assert {n: v["pesi"] for n, v in per_nome.items()} == attese
    assert per_nome["Guadagno del mercante"]["formula_testo"] == "Incassato vendendo − Costo di ciò che ha venduto"
    with SessionLocal() as db:
        prima = {n: _vale(db, v["id"], _k(db)) for n, v in per_nome.items()}
    _scambia(client, master, _compra(m))
    _scambia(client, master, _vende(m))
    with SessionLocal() as db:
        k = _k(db)
        for n, v in per_nome.items():
            da = presenti.ora_di(db, k) - v["periodo_s"]
            s = G.conto(db, k.portatore_id).somme(da)
            assert _vale(db, v["id"], k) == pytest.approx(float(sum(p * s[g] for g, p in attese[n].items())))
        assert _vale(db, per_nome["Guadagno del mercante"]["id"], k) < prima["Guadagno del mercante"]  # in perdita


def test_una_voce_si_scrive_si_cambia_e_si_archivia(client, master, p1):
    vid = _voce(client, master, "Fatturato di prova")
    d = {v["id"]: v for v in _ok(client.get(VOCI, headers=master))["voci"]}[vid]
    assert d["abbozzo"] and d["formula"] is None and d["periodo_s"] is None  # vuoto = non definito (D6)
    d = _ok(client.patch(f"{VOCI}/{vid}", headers=master, json={"pesi": {"incassato": 0.5}, "periodo_s": GIORNO}))
    v = next(x for x in d["voci"] if x["id"] == vid)
    assert (v["abbozzo"], v["periodo_s"], v["formula_testo"]) == (False, GIORNO, "0,5 × Incassato vendendo")
    piu = {"giu": {"per": [0.1, {"parametro": "ricevuto"}]}}
    v = next(x for x in _ok(client.patch(f"{VOCI}/{vid}", headers=master, json={"formula": piu}))["voci"]
             if x["id"] == vid)
    assert v["pesi"] is None and v["formula"] == piu and v["formula_testo"]
    for sbagliata in ({"formula": {"stat": "DEX"}}, {"formula": {"parametro": "fortuna"}}, {"pesi": {"altro": 1}},
                      {"formula": {"somma": [{"se_flag": "commercio", "allora": 1}]}}, {"periodo_s": 0}):
        assert client.patch(f"{VOCI}/{vid}", headers=master, json=sbagliata).status_code == 422, sbagliata
    assert client.get(VOCI, headers=p1).status_code == 403
    _ok(client.patch(f"{VOCI}/{vid}", headers=master, json={"archiviata": True}))
    letto = _ok(client.get(f"{E}/guadagno?tipo=pg&id={KELVIN}", headers=master))
    assert vid not in {x["id"] for x in letto["voci"]}


def test_il_periodo_lascia_fuori_cio_che_e_vecchio(client, master, senza_spade):  # noqa: F811
    m = senza_spade
    breve = _voce(client, master, "Speso oggi", pesi={"speso": 1}, periodo_s=GIORNO)
    sempre = _voce(client, master, "Speso da sempre", pesi={"speso": 1})
    sid = _scambia(client, master, _compra(m))
    with SessionLocal() as db:
        speso = float(_pagato(db, sid, _k(db).portatore_id))
        assert _vale(db, breve, _k(db)) == speso
        r = presenti.riga(db, _k(db))
        r.ora += GIORNO
        db.commit()
        assert _vale(db, breve, _k(db)) == 0 and _vale(db, sempre, _k(db)) >= speso


# ---------------------------------------------------------------- il valore di mercato e il costo medio, scritti

def test_il_movimento_porta_il_valore_di_mercato_del_luogo(client, master, senza_spade):  # noqa: F811
    m = senza_spade
    with SessionLocal() as db:
        from app.models import Oggetto, Possedimento
        atteso = prezzi.valori_nel(db, db.get(Possedimento, m["fucina"]), [m["spada"]])[m["spada"]]
        base = oggetti.derivati(db.get(Oggetto, m["spada"]))["valori"]["valore"]
        assert atteso != base  # il regno e i prezzi del luogo lo spostano
    al_prezzo, a_mano = _scambia(client, master, _compra(m)), None
    with SessionLocal() as db:
        x = next(x for x in registro.movimenti_di(db, al_prezzo) if x.oggetto_id == m["spada"])
        assert x.valore == base and x.valore_mercato == pytest.approx(float(atteso), rel=0.1)
        fuori = oggetti.dai(db, _k(db), m["spada"], 1, causa=MASTER) and db.scalar(
            select(Movimento).order_by(Movimento.id.desc()).limit(1))
        assert fuori.valore_mercato == fuori.valore == base  # fuori da uno scambio non c'è un luogo
        db.commit()
    a_mano = _a_mano(client, master, m, dai=[(m["spada"], 1)], chiedi=[(m["corona"], 1)])
    with SessionLocal() as db:
        x = next(x for x in registro.movimenti_di(db, a_mano) if x.oggetto_id == m["spada"])
        assert x.valore == base and x.valore_mercato not in (None, base)


def test_un_movimento_di_prima_non_conta_come_vendita(client, master, senza_spade):  # noqa: F811
    m = senza_spade
    _scambia(client, master, _compra(m))
    sid = _scambia(client, master, _vende(m))
    with SessionLocal() as db:
        pid = _k(db).portatore_id
        assert G.conto(db, pid).somme()[G.INCASSATO] > 0
        for x in registro.movimenti_di(db, sid):
            x.valore_mercato = None  # com'erano prima della revisione 0154
        f = next(f for f in G.conto(db, pid).fatti if f.scambio_id == sid)
        assert not f.grandezze and f.fuori == 1
        db.rollback()


def test_il_costo_medio_e_una_memoria_che_si_ricostruisce(client, master, senza_spade):  # noqa: F811
    m = senza_spade
    _scambia(client, master, _compra(m))
    _a_mano(client, master, m, dai=[(m["corona"], 7)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        oggetti.dai(db, _k(db), m["spada"], 3, causa=MASTER)
        oggetti.togli_quantita(db, _k(db), m["spada"], 1, causa=MASTER)
        db.commit()
    sid = _scambia(client, master, _vende(m, 2))
    with SessionLocal() as db:
        pid = _k(db).portatore_id
        assert not G.differenze(db)
        prima = {k: (c.copie, float(c.totale), c.ignote) for k, c in G.costi_di(db, pid).items()}
        assert prima[m["spada"]][0] == 2
        db.execute(delete(CostoMedio))
        assert G.differenze(db, pid)
        assert G.riempi_se_vuota(db) and not G.riempi_se_vuota(db)
        dopo = {k: (c.copie, float(c.totale), c.ignote) for k, c in G.costi_di(db, pid).items()}
        assert dopo == {k: (n, pytest.approx(t), i) for k, (n, t, i) in prima.items()} and not G.differenze(db)
        db.commit()
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    with SessionLocal() as db:
        assert not G.differenze(db) and G.costi_di(db, _k(db).portatore_id)[m["spada"]].copie == 4


# ---------------------------------------------------------------- la classe mercante, con i soli pezzi

@pytest.fixture
def mercante(client, master, senza_spade):  # noqa: F811
    """Una classe che concede una passiva: a ogni scambio lo status «Fiuto» prende 1 di forza ogni 10 di «Speso», al
    massimo 5, e dà altrettanto Carisma."""
    m = dict(senza_spade)
    voce = _voce(client, master, "Speso da sempre", pesi={"speso": 1})
    st = _ok(client.post("/api/catalogo/statistiche", headers=master, json={"codice": "CAP", "nome": "Carisma di prova"}), 201)["id"]
    fiuto = _status(client, master, "Fiuto di prova", modificatori=[
        {"tipo": "somma", "bersaglio_tipo": "statistica", "statistica_id": st}])
    ab = _ok(client.post("/api/abilita", headers=master, json={
        "tipo": "passiva", "nome": "Fiuto per gli affari", "mech": _aggiorna(fiuto, voce, 10, max=5)}), 201)["id"]
    cl = _ok(client.post("/api/classi", headers=master, json={
        "nome": "Mercante di prova", "concessioni": [{"oggetto_id": ab, "vincolata": True}]}), 201)["id"]
    _ok(client.post(f"/api/classi/pg/{KELVIN}", headers=master, json={"classe_id": cl}), 201)
    return {**m, "voce": voce, "fiuto": fiuto, "abilita": ab, "stat": st}


def test_la_classe_mercante_si_scrive_con_i_soli_pezzi(client, master, mercante):
    m = mercante
    testo = next(a for a in _ok(client.get("/api/abilita", headers=master))["abilita"] if a["id"] == m["abilita"])["mech_testo"]
    assert "Alla conclusione di uno scambio" in testo and "1 ogni 10 di Speso da sempre, massimo 5" in testo

    def atteso(db) -> int:
        return min(5, floor(Fraction(str(_vale(db, m["voce"], _k(db)))) / 10))
    with SessionLocal() as db:
        pid = _k(db).portatore_id
        assert _forza(db, m["fiuto"], pid) is None
    _a_mano(client, master, m, dai=[(m["corona"], 23)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        una = _forza(db, m["fiuto"], pid)
        assert una == atteso(db) and 0 < una < 5
        from app import modificatori
        righe = [x for x in modificatori.del_portatore(db, _k(db)) if x.get("statistica_id") == m["stat"]]
        assert [x["valore"] for x in righe] == [una] and not righe[0].get("tace")
    sid = _a_mano(client, master, m, dai=[(m["corona"], 90)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        assert _forza(db, m["fiuto"], pid) == atteso(db) == 5  # il tetto; e una copia sola
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    with SessionLocal() as db:
        assert _forza(db, m["fiuto"], pid) == atteso(db) == una  # l'annullamento lo ricalcola, anche verso il basso


def test_con_forza_zero_lo_status_non_c_e(client, master, mercante):
    m = mercante
    sid = _a_mano(client, master, m, dai=[(m["corona"], 30)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        assert _istanze(db, m["fiuto"], _k(db).portatore_id)
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    with SessionLocal() as db:
        assert _vale(db, m["voce"], _k(db)) < 10 and not _istanze(db, m["fiuto"], _k(db).portatore_id)


def test_l_evento_scatta_una_volta_per_scambio_e_per_tutte_e_due_le_parti(client, master, senza_spade):  # noqa: F811
    m = senza_spade
    conta = _status(client, master, "Scambi fatti di prova", stack_max=20)
    mech = {"v": 1, "tipo": "passiva", "effetti": [_applica(conta)]}
    dai_abilita(client, master, KELVIN, "Contascambi", mech, tipo="passiva")
    dai_abilita(client, master, m["fabbro"], "Contascambi", mech, tipo="passiva", portatore="npc")

    def quanti() -> list[int]:
        with SessionLocal() as db:
            return [sum(r.stack for r in _istanze(db, conta, p.portatore_id))
                    for p in (_k(db), db.get(Npc, m["fabbro"]))]
    assert quanti() == [0, 0]
    off = _ok(client.post(O, headers=master, json=_compra(m)), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    assert quanti() == [1, 1]
    r = client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"})  # la seconda esecuzione
    assert r.status_code in (409, 422) and quanti() == [1, 1]
    _a_mano(client, master, m, dai=[(m["corona"], 1)])  # un dono accettato è uno scambio
    assert quanti() == [2, 2]
    s = _ok(client.post(f"{E}/scadenze", headers=master, json={
        "testo": "Paga", "da": {"tipo": "npc", "id": m["fabbro"]}, "a": {"tipo": "pg", "id": KELVIN},
        "quantita": 3, "tra_s": 0}), 201)
    _ok(client.post(f"{E}/scadenze/{s['id']}/registra", headers=master))
    assert quanti() == [3, 3]
    with SessionLocal() as db:
        oggetti.dai(db, _k(db), m["spada"], 1, causa=MASTER)  # non è uno scambio
        db.commit()
    assert quanti() == [3, 3]


def test_l_evento_si_scrive_solo_su_una_passiva_e_la_formula_vuole_tutto(client, master):
    voce = _voce(client, master, "Voce per la formula", pesi={"ricevuto": 1})
    st = _status(client, master, "Status per la formula")

    def crea(tipo, mech) -> int:
        return client.post("/api/abilita", headers=master, json={"tipo": tipo, "nome": "Prova formula", "mech": mech}).status_code
    attiva = {**_aggiorna(st, voce, 10), "tipo": "abilita"}
    assert crea("attiva", attiva) == 422
    for f in ({"base": "voce_guadagno", "ogni": 10}, {"base": "voce_guadagno", "voce": f"voce:{voce}"},
              {"base": "voce_guadagno", "voce": f"voce:{st}", "ogni": 10},
              {"base": "voce_guadagno", "voce": f"voce:{voce}", "ogni": 10, "min": 5, "max": 2}):
        assert crea("passiva", {"v": 1, "tipo": "passiva", "effetti": [_applica(st, f)]}) == 422, f
    assert crea("passiva", {"v": 1, "tipo": "passiva", "effetti": [
        _applica(st, {"base": "voce_guadagno", "voce": "Voce per la formula", "ogni": 10})]}) == 201  # anche per nome


# ---------------------------------------------------------------- Commercio non legge mai il guadagno

def _su_commercio(client, master) -> tuple[int, dict]:
    with SessionLocal() as db:
        sid = commercio(db, _k(db), None)
        db.commit()
    return sid, {"tipo": "somma", "valore": 7, "bersaglio_tipo": "statistica", "statistica_id": sid}


def _dopo_uno_scambio(client, master, m) -> tuple[Fraction, Fraction, list[dict]]:
    """Il Commercio di Kelvin prima e dopo uno scambio, e le righe che su Commercio tacciono."""
    from app import modificatori
    with SessionLocal() as db:
        prima = prezzi.commercio(db, _k(db))
    _a_mano(client, master, m, dai=[(m["corona"], 30)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        zitte = [x for x in modificatori.del_portatore(db, _k(db)) if x.get("tace") == anello_commercio.MOTIVO]
        return prima, prezzi.commercio(db, _k(db)), zitte


def _spiana(client, master, m, status_id: int) -> None:
    voce = _voce(client, master, "Speso per il giro", pesi={"speso": 1})
    dai_abilita(client, master, KELVIN, "Legge il guadagno", _aggiorna(status_id, voce, 10), tipo="passiva")


def test_uno_status_dal_guadagno_non_cambia_il_commercio(client, master, senza_spade):  # noqa: F811
    sid, riga = _su_commercio(client, master)
    st = _status(client, master, "Fiuto sbagliato", modificatori=[riga])
    _spiana(client, master, senza_spade, st)
    prima, dopo, zitte = _dopo_uno_scambio(client, master, senza_spade)
    assert dopo == prima and [z["origine"]["id"] for z in zitte] == [st]
    voc = _ok(client.get("/api/catalogo/modificatori", headers=master))["dal_guadagno"]
    assert st in voc["voci"] and voc["statistiche"] == [sid] and "D611" in voc["motivo"]


def test_il_giro_piu_lungo_e_impedito_lo_stesso(client, master, senza_spade):  # noqa: F811
    """Guadagno → status → passiva concessa dallo status → secondo status, che cambia il Commercio."""
    m = senza_spade
    _, riga = _su_commercio(client, master)
    secondo = _status(client, master, "Secondo giro", modificatori=[riga])
    ab = _ok(client.post("/api/abilita", headers=master, json={"tipo": "passiva", "nome": "Passiva nel giro", "mech": {
        "v": 1, "tipo": "passiva", "effetti": [_applica(secondo)]}, "modificatori": [riga]}), 201)["id"]
    primo = _status(client, master, "Primo giro", concessioni=[{"oggetto_id": ab, "vincolata": True}])
    _spiana(client, master, m, primo)
    with SessionLocal() as db:
        d = anello_commercio.dipende(db)
        assert {primo, ab, secondo} <= d.voci
    _a_mano(client, master, m, dai=[(m["corona"], 30)], chiedi=[(m["spada"], 1)])  # arriva il primo, con la sua passiva
    prima, dopo, zitte = _dopo_uno_scambio(client, master, m)
    assert dopo == prima == 10 and {z["origine"]["id"] for z in zitte} == {ab, secondo}


def test_le_altre_vie_indirette(client, master, senza_spade):  # noqa: F811
    """Un derivato, la scadenza, la soglia, una condizione e una statistica letta da una formula."""
    _, riga = _su_commercio(client, master)
    st = _ok(client.post("/api/catalogo/statistiche", headers=master, json={"codice": "GIR", "nome": "Statistica del giro"}), 201)["id"]
    finale = _status(client, master, "Arriva alla fine")
    soglia = _status(client, master, "Arriva alla soglia")
    madre = _status(client, master, "Madre", soglia=3, diventa_id=soglia, modificatori=[
        riga, {"tipo": "somma", "valore": 1, "bersaglio_tipo": "statistica", "statistica_id": st}])
    figlio = _status(client, master, "Figlio", parent_id=madre,
                     alla_scadenza={"status_id": finale, "durata_s": 60})
    per_condizione, per_statistica = _status(client, master, "Per condizione"), _status(client, master, "Per statistica")
    libero = _status(client, master, "Libero", modificatori=[riga])
    _spiana(client, master, senza_spade, figlio)
    for nome, e in (("Guarda lo status", _applica(per_condizione, condizioni=[
                        {"soggetto": "se", "test": "ha_status", "status": f"voce:{figlio}"}])),
                    ("Legge la statistica", _applica(per_statistica, {
                        "base": "fissa", "min": 1, "max": 1, "molt": "statistica", "stat": f"voce:{st}"})),
                    ("Non c'entra", _applica(libero))):
        _ok(client.post("/api/abilita", headers=master, json={
            "tipo": "passiva", "nome": nome, "mech": {"v": 1, "tipo": "passiva", "effetti": [e]}}), 201)
    with SessionLocal() as db:
        voci = anello_commercio.dipende(db).voci
        assert {figlio, finale, soglia, per_condizione, per_statistica} <= voci
        assert libero not in voci and madre not in voci


def test_senza_il_guadagno_il_commercio_cambia_come_sempre(client, master, senza_spade):  # noqa: F811
    _, riga = _su_commercio(client, master)
    st = _status(client, master, "Contento di prova", modificatori=[riga])
    dai_abilita(client, master, KELVIN, "Contento a ogni scambio",
                {"v": 1, "tipo": "passiva", "effetti": [_applica(st)]}, tipo="passiva")
    prima, dopo, zitte = _dopo_uno_scambio(client, master, senza_spade)
    assert dopo == prima + 7 and not zitte


# ---------------------------------------------------------------- la lettura, per chi la chiede

def test_la_lettura_dice_da_quali_scambi_e_non_trapela(client, master, p1, p2, senza_spade):  # noqa: F811
    m = senza_spade
    sid = _scambia(client, master, _compra(m))
    q = f"{E}/guadagno?tipo=pg&id={KELVIN}"
    x = _ok(client.get(q, headers=master))
    fatto = next(f for f in x["fatti"] if f["scambio_id"] == sid)
    assert fatto["controparte"]["id"] == m["fabbro"] and {c["ricevuto"] for c in fatto["cose"]} == {True, False}
    voce = next(v for v in x["voci"] if v["nome"] == "Utile di bottega")
    assert voce["id"] in fatto["voci"]
    speso = next(g["valore"] for g in fatto["grandezze"] if g["chiave"] == "speso")
    costo = next(c for c in x["costi"] if c["oggetto_id"] == m["spada"])
    assert costo["copie"] == 1 and costo["medio"] == pytest.approx(speso)
    suo, altro = (p1, p2) if client.get(q, headers=p1).status_code == 200 else (p2, p1)
    assert client.get(q, headers=suo).status_code == 200 and client.get(q, headers=altro).status_code == 404
    del_fabbro = f"{E}/guadagno?tipo=npc&id={m['fabbro']}"
    assert client.get(del_fabbro, headers=suo).status_code == 404
    assert _ok(client.get(del_fabbro, headers=master))["fatti"]


def test_il_seme_da_solo_tiene_il_costo(tmp_path):
    """`python -m app.seed` non carica il server: il costo di ciò che i personaggi ricevono c'è lo stesso."""
    amb = {**os.environ, "STATISFY_DB_URL": f"sqlite:///{(tmp_path / 'seme.db').as_posix()}"}
    prova = ("from app import guadagno, models; from app.db import SessionLocal; s = SessionLocal(); "
             "assert s.query(models.CostoMedio).count() and guadagno.differenze(s) == []")
    for comando in (["-m", "app.seed", "--reset"], ["-c", prova]):
        r = subprocess.run([sys.executable, *comando], env=amb, capture_output=True, text=True,
                           cwd=Path(__file__).resolve().parents[1])
        assert r.returncode == 0, r.stderr[-2000:]


def test_il_prossimo_punto_si_legge(client, master, mercante):
    """A011: «Fiuto per gli affari: +3 (Guadagno 340, prossimo punto a 400)». La forza è quella della formula sulla
    voce di adesso; al tetto non c'è un punto dopo. Lo legge chi legge il guadagno."""
    m = mercante
    chi = {"tipo": "pg", "id": KELVIN}

    def letto() -> dict:
        (p,) = _ok(client.get(f"{E}/guadagno/punti", headers=master, params=chi))
        return p
    with SessionLocal() as db:
        g = _vale(db, m["voce"], _k(db))
    p = letto()
    assert (p["abilita"], p["status"], p["voce"]["id"], p["ogni"]) == ("Fiuto per gli affari", "Fiuto di prova", m["voce"], 10)
    assert (p["valore"], p["forza"], p["prossimo"]) == (pytest.approx(g), floor(g / 10), (floor(g / 10) + 1) * 10)
    _a_mano(client, master, m, dai=[(m["corona"], 23)], chiedi=[(m["spada"], 1)])
    with SessionLocal() as db:
        g = _vale(db, m["voce"], _k(db))
        assert _forza(db, m["fiuto"], _k(db).portatore_id) == letto()["forza"] == floor(g / 10)
    assert letto()["prossimo"] == (floor(g / 10) + 1) * 10 > g
    _a_mano(client, master, m, dai=[(m["corona"], 90)], chiedi=[(m["spada"], 1)])
    assert (letto()["forza"], letto()["prossimo"]) == (5, None)  # al tetto
    from conftest import login
    assert _ok(client.get(f"{E}/guadagno/punti", headers=login(client, "giocatore1"), params=chi))[0]["forza"] == 5
    assert client.get(f"{E}/guadagno/punti", headers=login(client, "giocatore2"), params=chi).status_code == 404
