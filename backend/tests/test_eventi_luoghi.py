"""D641, D641-T: un evento, mentre dura, concede anche ai luoghi (la carestia della domanda 17).

Una riga «cerca» o «produce» e un modificatore di una misura, per i luoghi che l'evento tocca, solo mentre dura. I numeri
attesi si calcolano dalle regole e dalla formula, non si copiano dagli esempi.
"""
import json
from fractions import Fraction

import pytest

from app import catalogo, eventi, eventi_luoghi, inneschi, mercato, prezzi, tempo
from app.db import SessionLocal
from app.models import Character, Innesco, InnescoMercato, InnescoMisura, Oggetto, Possedimento
from test_economia import _scambia
from test_mercato import GIORNO, _apri, _numeri, _pressione
from test_prezzi import R, luogo, scena
from test_scambi import KELVIN, O, PREZZI, _compra, _ok, mondo  # noqa: F401
from test_scambio_visto import _anteprime

I = "/api/inneschi"


def _evento(db, testo: str, chi: dict, *, tra=0, dura=30 * GIORNO, ogni=None, **altro) -> Innesco:
    return inneschi.crea(db, azione="evento", proprietario=chi, testo=testo, tra_s=tra, durata_s=dura, ogni_s=ogni,
                         **altro)


def _concedi(db, i: Innesco, mercato=None, misure=None) -> None:
    eventi_luoghi.imposta(db, i.id, eventi_luoghi.LuoghiIn(mercato=mercato, misure=misure))


def _misura(db, nome: str) -> int:
    return catalogo.trova(db, "misura", nome).id


def _valore(db, spada, dove) -> Fraction:
    return prezzi.valore_di_mercato(db, spada, dove).valore


def test_la_carestia_alza_il_prezzo_finche_dura_e_poi_torna(client, master):
    with SessionLocal() as db:
        spada, fucina, _fabbro, _regno = scena(client, master, db)
        citta = db.get(Possedimento, fucina.contenitore_id)
        cat = catalogo.trova(db, "categoria_oggetto", "Armi di prova").id
        prima = _valore(db, spada, fucina)
        assert prima == 50 * (100 - R(db, "prezzo_produce")) / 100
        # di un luogo, fra un giorno, per trenta: «cerca» la categoria, con la sua percentuale
        i = _evento(db, "Carestia di prova", {"tipo": "luogo", "id": citta.id}, tra=GIORNO)
        _concedi(db, i, mercato=[{"verso": "cerca", "categoria_id": cat, "percentuale": 40}])
        db.commit()
        assert _valore(db, spada, fucina) == prima  # non è ancora cominciata
        tempo.avanza_orologio(db, GIORNO)
        db.commit()
        s = prezzi.valore_di_mercato(db, spada, fucina)
        assert s.valore == 50 * (100 - R(db, "prezzo_produce") + 40) / 100
        riga = next(r for r in s.righe if "Carestia di prova" in r.nome)
        assert riga.nome == "Carestia di prova: Lumengarde di prova cerca «Armi di prova»" and riga.effetto == "+40%"
        # vale per la città e per ciò che contiene, non per un altro luogo
        assert _valore(db, spada, citta) == s.valore
        altrove = luogo(db, "Altrove di prova")
        assert _valore(db, spada, altrove) == 50
        # senza la sua percentuale vale la regola del verso; l'oggetto nominato vince sulla categoria
        _concedi(db, i, mercato=[{"verso": "cerca", "categoria_id": cat}])
        assert _valore(db, spada, fucina) == 50 * (100 - R(db, "prezzo_produce") + R(db, "prezzo_cerca")) / 100
        _concedi(db, i, mercato=[{"verso": "cerca", "categoria_id": cat, "percentuale": 40},
                                 {"verso": "cerca", "oggetto_id": spada.voce_id, "percentuale": 10},
                                 {"verso": "produce", "oggetto_id": spada.voce_id, "percentuale": 5}])
        assert _valore(db, spada, fucina) == 50 * (100 - R(db, "prezzo_produce") + 10 - 5) / 100
        _concedi(db, i, mercato=[{"verso": "cerca", "categoria_id": cat, "percentuale": 40}])
        db.commit()
        # finita: nessuno ha tolto nulla, e le righe restano scritte
        tempo.avanza_orologio(db, 30 * GIORNO)
        db.commit()
        assert _valore(db, spada, fucina) == prima
        assert db.query(InnescoMercato).count() == 1
        # l'orologio che torna indietro la fa tornare (D269)
        tempo.imposta_orologio(db, tempo.ora_di_gioco(db) - GIORNO)
        db.commit()
        assert _valore(db, spada, fucina) == s.valore


def test_a_quali_luoghi_lo_dice_chi_possiede_l_evento(client, master):
    with SessionLocal() as db:
        spada, fucina, _fabbro, regno = scena(client, master, db, verso=None)
        cat = catalogo.trova(db, "categoria_oggetto", "Armi di prova").id
        fuori = luogo(db, "Fuori dal regno di prova")
        riga = [{"verso": "produce", "categoria_id": cat, "percentuale": 20}]
        del_regno = _evento(db, "Raccolto di prova", {"tipo": "organizzazione", "id": regno.voce_id})
        _concedi(db, del_regno, mercato=riga)
        assert (_valore(db, spada, fucina), _valore(db, spada, fuori)) == (40, 50)
        s = prezzi.valore_di_mercato(db, spada, fucina)
        assert any(r.nome == "Raccolto di prova: Regno di prova dei prezzi produce «Armi di prova»" for r in s.righe)
        inneschi.elimina(db, del_regno.id)
        assert db.query(InnescoMercato).count() == 0 and _valore(db, spada, fucina) == 50
        del_mondo = _evento(db, "Abbondanza di prova", {"tipo": "mondo"})
        _concedi(db, del_mondo, mercato=riga)
        assert (_valore(db, spada, fucina), _valore(db, spada, fuori)) == (40, 40)
        assert any(r.nome == "Abbondanza di prova: ovunque si produce «Armi di prova»"
                   for r in prezzi.valore_di_mercato(db, spada, fuori).righe)
        assert prezzi.valore_di_mercato(db, spada, None).valore == 50  # senza un luogo non c'è la riga (D6)
        # due eventi insieme: le percentuali si sommano (D17)
        qui = _evento(db, "Fiera di prova", {"tipo": "luogo", "id": fucina.id})
        _concedi(db, qui, mercato=[{"verso": "produce", "oggetto_id": spada.voce_id, "percentuale": 10}])
        assert (_valore(db, spada, fucina), _valore(db, spada, fuori)) == (35, 40)
        # un evento senza durata è un istante: non concede
        istante = _evento(db, "Istante di prova", {"tipo": "mondo"}, dura=None)
        _concedi(db, istante, mercato=[{"verso": "cerca", "categoria_id": cat, "percentuale": 500}])
        assert _valore(db, spada, fuori) == 40
        # l'evento di un PG non concede ai luoghi, e quello di un luogo non concede ai personaggi
        di_pg = _evento(db, "Compleanno di prova", {"tipo": "pg", "id": KELVIN})
        with pytest.raises(inneschi.InnescoNonValido, match="PG"):
            _concedi(db, di_pg, mercato=riga)
        assert eventi.toccati(db, qui) == [] and not eventi._tocca(db, qui, db.get(Character, KELVIN))
        with pytest.raises(inneschi.InnescoNonValido, match="luogo"):
            eventi.imposta_concessioni(db, qui.id, eventi.ConcessioniIn(concessioni=[]))
        # tolto il luogo, l'evento se ne va con lui
        qid = qui.id
        db.delete(fucina)
        db.flush()
        db.expunge_all()
        assert db.get(Innesco, qid) is None and db.query(InnescoMercato).filter_by(innesco_id=qid).count() == 0
        db.rollback()


def test_un_evento_cambia_il_livello_dei_prezzi_del_luogo_che_lo_ha(client, master, mondo):
    with SessionLocal() as db:
        spada, fucina = db.get(Oggetto, mondo["spada"]), db.get(Possedimento, mondo["fucina"])
        citta = db.get(Possedimento, fucina.contenitore_id)
        produce, mid = R(db, "prezzo_produce"), _misura(db, "Prezzi")
        assert _valore(db, spada, fucina) == 50 * (100 - produce + PREZZI) / 100
        fiera = _evento(db, "Fiera di prova", {"tipo": "luogo", "id": citta.id})
        _concedi(db, fiera, misure=[{"misura_id": mid, "tipo": "somma", "valore": -10}])
        s = prezzi.valore_di_mercato(db, spada, fucina)
        assert s.valore == 50 * (100 - produce + PREZZI - 10) / 100
        riga = next(r for r in s.righe if r.nome.startswith("Fiera di prova"))
        assert riga.nome == "Fiera di prova: Prezzi di Fucina di prova" and riga.effetto == "−10%"
        # una percentuale è sul valore che la misura ha: +100% di 15 punti sono altri 15
        _concedi(db, fiera, misure=[{"misura_id": mid, "tipo": "aumenta", "valore": 100}])
        assert _valore(db, spada, fucina) == 50 * (100 - produce + 2 * PREZZI) / 100
        # la città non ha la misura: l'evento non la fa nascere (D6)
        assert _valore(db, spada, citta) == 50 * (100 - produce) / 100
        db.rollback()


def test_un_evento_che_cambia_la_taglia_cambia_il_giro_solo_nei_suoi_giorni(client, master, mondo):
    with SessionLocal() as db:
        m = _apri(db, mondo, 15000)
        giro, _scorta, _tetto = _numeri(db, 15000)
        citta, abitanti = db.get(Possedimento, m["citta"]), _misura(db, "Abitanti")
        # la peste dimezza gli abitanti dal secondo giorno al quarto
        peste = _evento(db, "Peste di prova", {"tipo": "luogo", "id": citta.id}, tra=GIORNO, dura=2 * GIORNO)
        _concedi(db, peste, misure=[{"misura_id": abitanti, "tipo": "aumenta", "valore": -50}])
        db.commit()
        pid = peste.id
        assert mercato.taglia(db, citta) == 15000
    _scambia(client, master, _compra(m, 30))
    with SessionLocal() as db:
        citta = db.get(Possedimento, m["citta"])
        attesa = Fraction(30)
        for giorni, ritmo in ((1, giro), (2, giro / 2), (1, giro)):
            # a metà del tratto e alla fine: ogni tratto riassorbe al giro dei suoi giorni
            for _ in range(2):
                tempo.avanza_orologio(db, giorni * GIORNO // 2)
                db.commit()
                attesa -= ritmo * giorni / 2
                assert _pressione(db, m) == pytest.approx(float(attesa))
        assert mercato.taglia(db, citta) == 15000 and attesa > 0
        assert mercato.taglia(db, citta, tempo.ora_di_gioco(db) - 2 * GIORNO) == 7500
        assert mercato.differenze(db) == []
    # uno scambio dopo, poi il Master cambia l'evento: la memoria si rifà dal registro e coincide
    _scambia(client, master, _compra(m, 1))
    with SessionLocal() as db:
        assert _pressione(db, m) == pytest.approx(float(attesa) + 1)
        assert mercato.differenze(db) == []
    _ok(client.put(f"{I}/{pid}/luoghi", headers=master, json={"misure": []}))
    with SessionLocal() as db:
        assert db.query(InnescoMisura).count() == 0 and mercato.differenze(db) == []
        # senza la peste i quattro giorni hanno riassorbito tutti al giro pieno
        assert _pressione(db, m) == pytest.approx(30 - float(giro) * 4 + 1)


def test_le_rotte_del_master(client, master, p1, mondo):
    with SessionLocal() as db:
        fucina = db.get(Possedimento, mondo["fucina"])
        citta, cat = fucina.contenitore_id, catalogo.trova(db, "categoria_oggetto", "Armi di prova").id
        prezzi_id, cerca = _misura(db, "Prezzi"), float(R(db, "prezzo_cerca"))
    e = _ok(client.post(I, headers=master, json={"azione": "evento", "proprietario": {"tipo": "luogo", "id": citta},
                                                  "testo": "Carestia di prova", "tra_s": 0, "durata_s": GIORNO}), 201)
    assert e["proprietario"] == {"tipo": "luogo", "id": citta, "nome": "Lumengarde di prova"}
    assert e["ai_luoghi"] == {"mercato": [], "misure": []} and e["dura"] is True
    r = _ok(client.put(f"{I}/{e['id']}/luoghi", headers=master, json={
        "mercato": [{"verso": "cerca", "categoria_id": cat}, {"verso": "produce", "oggetto_id": mondo["spada"],
                                                              "percentuale": 12.5}],
        "misure": [{"misura_id": prezzi_id, "tipo": "somma", "valore": 5}]}))
    assert [(x["verso"], x["percentuale"], x["vale"]) for x in r["ai_luoghi"]["mercato"]] == [
        ("cerca", None, cerca), ("produce", 12.5, -12.5)]
    assert r["ai_luoghi"]["mercato"][0]["categoria"]["nome"] == "Armi di prova"
    assert [(x["misura"]["nome"], x["tipo"], x["valore"]) for x in r["ai_luoghi"]["misure"]] == [("Prezzi", "somma", 5)]
    # un elenco assente non si tocca; uno vuoto si svuota
    r = _ok(client.put(f"{I}/{e['id']}/luoghi", headers=master, json={"misure": []}))
    assert len(r["ai_luoghi"]["mercato"]) == 2 and r["ai_luoghi"]["misure"] == []
    # i rifiuti
    for corpo in ({"mercato": [{"verso": "cerca"}]},
                  {"mercato": [{"verso": "cerca", "categoria_id": cat, "oggetto_id": mondo["spada"]}]},
                  {"mercato": [{"verso": "cerca", "categoria_id": cat}, {"verso": "cerca", "categoria_id": cat}]},
                  {"mercato": [{"verso": "ruba", "categoria_id": cat}]},
                  {"mercato": [{"verso": "cerca", "categoria_id": cat, "percentuale": 0}]},
                  {"misure": [{"misura_id": cat, "tipo": "somma", "valore": 1}]},
                  {"misure": [{"misura_id": prezzi_id, "tipo": "imposta", "valore": 1}]}):
        assert client.put(f"{I}/{e['id']}/luoghi", headers=master, json=corpo).status_code == 422, corpo
    assert client.put(f"{I}/{e['id']}/concessioni", headers=master, json={"concessioni": []}).status_code == 422
    assert client.put(f"{I}/{e['id']}/luoghi", headers=p1, json={"misure": []}).status_code == 403
    assert client.post(I, headers=master, json={"azione": "evento", "proprietario": {"tipo": "luogo", "id": 999999},
                                                "testo": "x", "tra_s": 0}).status_code == 404
    assert client.post(I, headers=master, json={"azione": "avviso", "proprietario": {"tipo": "luogo", "id": citta},
                                                "testo": "x", "tra_s": 0}).status_code == 422
    # nel calendario del Master l'evento è del luogo
    assert client.delete(f"{I}/{e['id']}", headers=master).status_code == 204
    with SessionLocal() as db:
        assert db.query(InnescoMercato).count() == 0


def test_il_giocatore_non_legge_il_nome_di_un_evento_che_il_suo_pg_non_conosce(client, master, p1, mondo):
    with SessionLocal() as db:
        fucina = db.get(Possedimento, mondo["fucina"])
        cat = catalogo.trova(db, "categoria_oggetto", "Armi di prova").id
        i = _evento(db, "Carestia segreta di prova", {"tipo": "luogo", "id": fucina.contenitore_id})
        _concedi(db, i, mercato=[{"verso": "cerca", "categoria_id": cat, "percentuale": 40}])
        db.commit()
        iid = i.id
    del_master, mia = _anteprime(client, master, p1, mondo)
    assert del_master["prezzo"] == mia["prezzo"]
    assert "Carestia segreta di prova" in json.dumps(del_master, ensure_ascii=False)
    assert "Carestia segreta di prova" not in json.dumps(mia, ensure_ascii=False)
    riga = next(r for r in mia["righe"] if "cerca «Armi di prova»" in r["testo"])
    assert riga["testo"].startswith("????") and riga["effetto"] == "+40%"
    # pubblico: lo sanno tutti (D383)
    _ok(client.patch(f"{I}/{iid}", headers=master, json={"pubblico": True}))
    _del_master, mia = _anteprime(client, master, p1, mondo)
    assert any(r["testo"].startswith("Carestia segreta di prova") for r in mia["righe"])
