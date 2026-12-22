"""D605, D606, D609, D616–D619 (tappa 3 del motore economico): lo scambio, con anteprima ed esecuzione.

Un'offerta al prezzo non scrive le monete: il conguaglio lo calcola il programma, e accettarla è eseguire lo scambio.
I numeri attesi si calcolano dalle regole e dai valori delle monete, non si copiano dagli esempi di A011 (che con i
valori di partenza danno 52,25 e 42,75). La conservazione (`registro.squilibri`) la controlla `conftest` dopo ogni test.
"""
from fractions import Fraction
from math import ceil, floor

import pytest
from sqlalchemy import func, select

from app import catalogo, oggetti, presenti, prezzi, registro, scambi, valute
from app.db import SessionLocal
from app.models import (Character, Movimento, Npc, Offerta, Possedimento, PossedimentoMisura, Scambio, ScambioRiga,
                        User)
from test_prezzi import R, commercio, luogo, scena

KELVIN, ERIC = 1, 2
O = "/api/offerte"
MASTER = registro.Causa("master")
PREZZI = 15  # il livello dei prezzi della Fucina, come nell'esempio 1 di A011


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _porta(db, p, oggetto_id: int, n: int) -> None:
    """La borsa di `p` ha esattamente `n` copie dell'oggetto."""
    ha = oggetti.quante(db, p, oggetto_id)
    if ha > n:
        oggetti.togli_quantita(db, p, oggetto_id, ha - n, causa=MASTER)
    elif ha < n:
        oggetti.dai(db, p, oggetto_id, n - ha, causa=MASTER)


def _monete(db) -> tuple[int, int]:
    return oggetti.per_nome(db, "Corona").voce_id, oggetti.per_nome(db, "Scellino").voce_id


def _soldi(db, p) -> Fraction:
    """Quanto ha in monete, nella moneta di conto."""
    return valute.ricchezza(db, p).valute or Fraction(0)


def _prezzi(db, luogo_id: int, valore: float | None) -> None:
    """Il luogo ha la misura «Prezzi» (il flag `prezzi`) a quel valore; None = non la ha."""
    mid = catalogo.con_flag(db, "misura", prezzi.FLAG_PREZZI)[0]
    riga = db.get(PossedimentoMisura, (luogo_id, mid))
    if valore is None:
        if riga is not None:
            db.delete(riga)
    elif riga is None:
        db.add(PossedimentoMisura(possedimento_id=luogo_id, misura_id=mid, valore=float(valore)))
    else:
        riga.valore = float(valore)
    db.flush()


@pytest.fixture
def mondo(client, master):
    """La scena di A011: la spada vale 50, il regno la produce, la Fucina ha i prezzi a +15, il fabbro non ha il
    Commercio (margine di base) e Kelvin lo ha a 10. Il fabbro ha due spade e monete; Kelvin ha monete."""
    with SessionLocal() as db:
        spada, fucina, fabbro, _regno = scena(client, master, db)
        _prezzi(db, fucina.id, PREZZI)
        k, e = db.get(Character, KELVIN), db.get(Character, ERIC)
        commercio(db, k, 10)
        c, s = _monete(db)
        _porta(db, fabbro, spada.voce_id, 2)
        for p in (k, e, fabbro):
            _porta(db, p, c, 200), _porta(db, p, s, 40)
        for nome in ("Aurum", "Solare"):  # le sole monete in gioco sono corone e scellini
            for p in (k, e, fabbro):
                _porta(db, p, oggetti.per_nome(db, nome).voce_id, 0)
        out = {"spada": spada.voce_id, "fucina": fucina.id, "fabbro": fabbro.id, "corona": c, "scellino": s}
        db.commit()
    return out


def _valore(db, m) -> Fraction:
    """Il valore di mercato della spada alla Fucina, dalla formula: base, poi le percentuali sommate."""
    return 50 * (100 - R(db, "prezzo_produce") + PREZZI) / 100


def _scarto(db, bravura=10) -> Fraction:
    return max(R(db, "commercio_scarto_minimo"), R(db, "commercio_margine_base") - bravura)


def _compra(m, n=1, **altro) -> dict:
    return {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": m["fabbro"]}, "al_prezzo": True,
            "voci": [{"lato": "chiedi", "oggetto_id": m["spada"], "quantita": n}], **altro}


def _vende(m, n=1, **altro) -> dict:
    return {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": m["fabbro"]}, "al_prezzo": True,
            "voci": [{"lato": "dai", "oggetto_id": m["spada"], "quantita": n}], **altro}


def _conta(db) -> tuple:
    return tuple(db.scalar(select(func.count()).select_from(t)) for t in (Movimento, Scambio, ScambioRiga, Offerta))


def test_comprare_l_anteprima_non_scrive_e_l_esecuzione_muove_tutto(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        atteso = _valore(db, m) * (100 + _scarto(db)) / 100
        unita = valute.unita(valute.valute(db))
        prima = _conta(db)
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        soldi_k, soldi_f = _soldi(db, k), _soldi(db, f)
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m)))
    assert Fraction(str(an["prezzo"])) == atteso and an["si_puo"] and not an["impedisce"]
    assert (an["paga"]["id"], an["incassa"]["id"], an["luogo"]["id"], an["luogo_scritto"]) == (
        KELVIN, m["fabbro"], m["fucina"], False)
    assert an["scarto"]["margine_di_base"] and Fraction(str(an["scarto"]["valore"])) == _scarto_di(an)
    passi = [r["passo"] for r in an["righe"]]
    assert passi == sorted(passi, key=list(prezzi.PASSI).index) and {"valore", "scarto", "pagamento"} <= set(passi)
    assert any("Prezzi" in r["testo"] and r["effetto"] == f"+{PREZZI}%" for r in an["righe"])
    dovuto = ceil(atteso / unita) * unita  # chi agisce paga: in su
    assert Fraction(str(an["pagamento"]["dovuto"])) == dovuto
    with SessionLocal() as db:
        assert _conta(db) == prima  # l'anteprima non ha scritto nulla
    off = _ok(client.post(O, headers=master, json=_compra(m, prezzo_visto=an["prezzo"])), 201)
    assert off["al_prezzo"] and Fraction(str(off["prezzo_visto"])) == atteso
    fatto = _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta", "prezzo_visto": an["prezzo"]}))
    assert fatto["stato"] == "accettata" and fatto["note"]
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        assert oggetti.quante(db, k, m["spada"]) == 1 and oggetti.quante(db, f, m["spada"]) == 1
        assert _soldi(db, k) == soldi_k - dovuto and _soldi(db, f) == soldi_f + dovuto
        s = db.scalar(select(Scambio).where(Scambio.offerta_id == off["id"]))
        assert (s.possedimento_id, s.agisce_portatore_id, s.controparte_portatore_id) == (
            m["fucina"], k.portatore_id, f.portatore_id)
        assert Fraction(str(s.prezzo)) == atteso and Fraction(str(s.scarto)) == _scarto(db)
        righe = registro.righe_di(db, s.id)
        assert [(r.passo, r.testo) for r in righe] == [(r["passo"], r["testo"]) for r in an["righe"]]
        mov = list(db.scalars(select(Movimento).where(Movimento.scambio_id == s.id)))
        assert mov and all(x.causa == "scambio" and x.offerta_id == off["id"] for x in mov)
    # due esecuzioni ne fanno una sola
    assert client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}).status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Scambio).where(Scambio.offerta_id == off["id"])) == 1
        assert oggetti.quante(db, db.get(Character, KELVIN), m["spada"]) == 1


def _scarto_di(an) -> Fraction:
    s = an["scarto"]
    return max(Fraction(str(s["minimo"])), Fraction(str(s["margine"])) - Fraction(str(s["bravura"] or 0)))


def test_comprare_e_rivendere_nello_stesso_luogo_perde_sempre(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        prima = _soldi(db, k)
        unita = valute.unita(valute.valute(db))
        compra = _valore(db, m) * (100 + _scarto(db)) / 100
        vende = _valore(db, m) * (100 - _scarto(db)) / 100
    off = _ok(client.post(O, headers=master, json=_compra(m)), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m)))
    assert Fraction(str(an["prezzo"])) == -vende and an["paga"]["id"] == m["fabbro"] and an["incassa"]["id"] == KELVIN
    off = _ok(client.post(O, headers=master, json=_vende(m)), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        assert oggetti.quante(db, k, m["spada"]) == 0
        # paga in su e incassa in giù: l'arrotondamento è a sfavore di chi agisce, tutte e due le volte
        perso = ceil(compra / unita) * unita - floor(vende / unita) * unita
        assert _soldi(db, k) == prima - perso and perso > 0
    # anche il mercante più bravo del mondo perde: lo scarto non scende sotto il minimo
    with SessionLocal() as db:
        commercio(db, db.get(Character, KELVIN), 1000)
        db.commit()
        minimo = R(db, "commercio_scarto_minimo")
        assert minimo > 0
    an_c = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m)))
    an_v = _ok(client.post(f"{O}/anteprima", headers=master, json=_vende(m)))  # non la ha: ciò che impedisce è la borsa
    assert an_c["scarto"]["al_minimo"] and Fraction(str(an_c["scarto"]["valore"])) == minimo
    assert an_c["prezzo"] > -an_v["prezzo"] > 0 and not an_v["si_puo"] and not an_v["senza_prezzo"]


def test_senza_valore_non_c_e_un_prezzo_stimato(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        sasso = oggetti.crea(db, "Sasso di prova senza valore").voce_id
        oggetti.dai(db, db.get(Npc, m["fabbro"]), sasso, 1, causa=MASTER)
        db.commit()
    corpo = _compra(m)
    corpo["voci"] = [{"lato": "chiedi", "oggetto_id": sasso}]
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=corpo))
    assert an["prezzo"] is None and an["senza_prezzo"] and not an["si_puo"] and "non ha un valore" in an["impedisce"][0]
    assert client.post(O, headers=master, json=corpo).status_code == 422
    # al prezzo scritto dalle parti: l'offerta di sempre, con le monete
    corpo = {**corpo, "al_prezzo": False,
             "voci": corpo["voci"] + [{"lato": "dai", "oggetto_id": m["corona"], "quantita": 3}]}
    off = _ok(client.post(O, headers=master, json=corpo), 201)
    assert not off["al_prezzo"] and off["prezzo_visto"] is None
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    # luogo, ritocco e prezzo visto non valgono senza «al prezzo»
    assert client.post(O, headers=master, json={**corpo, "luogo_id": m["fucina"]}).status_code == 422
    # una moneta chiesta in un'offerta al prezzo è la merce di un cambio di valuta (D605, tappa 4): si compra, con lo
    # scarto (tests/test_economia.py)
    chiede_monete = _compra(m)
    chiede_monete["voci"].append({"lato": "chiedi", "oggetto_id": m["corona"], "quantita": 1})
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=chiede_monete))
    assert an["si_puo"] and [v["moneta"] and not v["pagamento"] for v in an["voci"]] == [False, True]


def test_il_luogo_non_lo_sceglie_chi_propone(client, master, p1, mondo):
    m = mondo
    with SessionLocal() as db:
        altrove = luogo(db, "Mercato di prova senza regno").id
        _porta(db, db.get(Character, ERIC), m["spada"], 1)
        db.commit()
        valore = _valore(db, m)
    fra_pg = {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": ERIC}, "al_prezzo": True,
              "voci": [{"lato": "chiedi", "oggetto_id": m["spada"]}]}
    # il giocatore non scrive il luogo né il ritocco, né nell'anteprima né nell'offerta
    for via in (f"{O}/anteprima", O):
        assert client.post(via, headers=p1, json={**fra_pg, "luogo_id": m["fucina"]}).status_code == 403
        assert client.post(via, headers=p1, json={**fra_pg, "ritocco": {"valore": -50, "motivo": "sconto mio"}}
                           ).status_code == 403
    # fra due PG nessuno ha un luogo scritto: le righe del regno e dei prezzi non ci sono (D6)
    an = _ok(client.post(f"{O}/anteprima", headers=p1, json=fra_pg))
    assert an["luogo"] is None and [r for r in an["righe"] if r["passo"] == "valore"][-1]["totale"] == 50
    # con un PNG il luogo è il suo: dove si trova adesso, non dove vive
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m)))
    assert an["luogo"]["id"] == m["fucina"]
    with SessionLocal() as db:
        db.get(Npc, m["fabbro"]).si_trova_id = altrove
        db.commit()
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m)))
    assert an["luogo"]["id"] == altrove and an["voci"][0]["valore_di_mercato"] == 50
    # il Master lo scrive, con un ritocco e il suo motivo
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(
        m, luogo_id=m["fucina"], ritocco={"valore": 10, "motivo": "giorno di fiera"})))
    assert an["luogo_scritto"] and an["luogo"]["id"] == m["fucina"]
    assert Fraction(str(an["voci"][0]["valore_di_mercato"])) == valore + 5  # +10% di 50, sommato alle altre
    assert any("giorno di fiera" in r["testo"] for r in an["righe"])


def test_il_prezzo_cambiato_chiede_un_anteprima_nuova(client, master, mondo):
    m = mondo
    off = _ok(client.post(O, headers=master, json=_compra(m)), 201)
    visto = Fraction(str(off["prezzo_visto"]))
    with SessionLocal() as db:
        toll = R(db, "scambio_tolleranza")
        k = db.get(Character, KELVIN)
        soldi, mov = _soldi(db, k), _conta(db)
        # un ritocco dentro la tolleranza passa; uno fuori no
        dentro = PREZZI + float(toll) / 4
        _prezzi(db, m["fucina"], dentro)
        db.commit()
    an = _ok(client.post(f"{O}/{off['id']}/anteprima", headers=master, json={}))
    assert not an["cambiato"] and an["prezzo"] != float(visto) and an["si_puo"]
    with SessionLocal() as db:
        _prezzi(db, m["fucina"], PREZZI + 40)
        db.commit()
    an = _ok(client.post(f"{O}/{off['id']}/anteprima", headers=master, json={}))
    assert an["cambiato"] and not an["si_puo"] and Fraction(str(an["prezzo_visto"])) == visto
    assert abs(Fraction(str(an["prezzo"])) - visto) > visto * toll / 100
    r = client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"})
    assert r.status_code == 409 and "anteprima nuova" in r.json()["detail"]
    with SessionLocal() as db:
        assert _conta(db) == mov and _soldi(db, db.get(Character, KELVIN)) == soldi
        assert db.get(Offerta, off["id"]).stato == "aperta"
    # chi ha offerto rivede il prezzo; chi accetta ha visto quello vecchio: ancora no
    nuova = _ok(client.post(f"{O}/{off['id']}/prezzo", headers=master, json={}))
    assert nuova["prezzo_visto"] == nuova["prezzo"] and not nuova["cambiato"]
    r = client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta", "prezzo_visto": float(visto)})
    assert r.status_code == 409
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta", "prezzo_visto": nuova["prezzo"]}))


def test_un_errore_a_meta_non_lascia_nulla_di_mosso(client, master, mondo, monkeypatch):
    m = mondo
    off = _ok(client.post(O, headers=master, json=_compra(m)), 201)

    def rotto(*a, **k):
        raise valute.PagamentoNonValido("le monete non passano")
    with SessionLocal() as db:
        prima = _conta(db)
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        borse = registro.borse(db, k.portatore_id), registro.borse(db, f.portatore_id)
        o = db.get(Offerta, off["id"])
        monkeypatch.setattr(valute, "paga", rotto)  # la spada è già passata quando il pagamento fallisce
        with pytest.raises(scambi.ScambioNonValido):
            scambi.esegui(db, db.scalar(select(User).where(User.role == "master")), o)
        db.commit()  # chi chiama non annulla: il punto di salvataggio ha già tolto tutto
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        assert (registro.borse(db, k.portatore_id), registro.borse(db, f.portatore_id)) == borse
        assert _conta(db) == prima and db.get(Offerta, off["id"]).stato == "aperta"
    monkeypatch.undo()
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))


def test_il_resto_che_manca_lo_conferma_chi_decide_per_chi_paga(client, master, p1, p2, mondo):
    """D616. Kelvin compra da Eric e paga con una moneta in più; Eric non ha il resto."""
    m = mondo
    with SessionLocal() as db:
        k, e = db.get(Character, KELVIN), db.get(Character, ERIC)
        _porta(db, e, m["spada"], 1)
        _porta(db, e, m["corona"], 0), _porta(db, e, m["scellino"], 0)
        db.commit()
        prezzo = 50 * (100 + _scarto(db)) / 100  # fra due PG: nessun luogo, margine di base meno la bravura di Kelvin
        n = int(prezzo) + 5  # corone: più del dovuto
    corpo = {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": ERIC}, "al_prezzo": True,
             "voci": [{"lato": "chiedi", "oggetto_id": m["spada"]}, {"lato": "dai", "oggetto_id": m["corona"], "quantita": n}]}
    an = _ok(client.post(f"{O}/anteprima", headers=p1, json=corpo))
    assert an["pagamento"]["serve_conferma"] and Fraction(str(an["pagamento"]["resto_mancante"])) == n - prezzo
    assert not an["pagamento"]["proposta"] and an["pagamento"]["monete"] == [
        {"oggetto_id": m["corona"], "nome": "Corona", "quantita": n}]
    off = _ok(client.post(O, headers=p1, json=corpo), 201)
    # Eric accetta, ma non decide per Kelvin che paga: la sua conferma non vale
    r = client.post(f"{O}/{off['id']}", headers=p2, json={"esito": "accetta", "resto_mancante_accettato": True})
    assert r.status_code == 409 and "D616" in r.json()["detail"]
    # Kelvin non accetta la sua offerta, ma conferma il resto rivedendo il prezzo
    assert client.post(f"{O}/{off['id']}/prezzo", headers=p2, json={"resto_mancante_accettato": True}).status_code == 403
    _ok(client.post(f"{O}/{off['id']}/prezzo", headers=p1, json={"resto_mancante_accettato": True}))
    _ok(client.post(f"{O}/{off['id']}", headers=p2, json={"esito": "accetta"}))
    with SessionLocal() as db:
        e = db.get(Character, ERIC)
        assert oggetti.quante(db, e, m["corona"]) == n and oggetti.quante(db, e, m["spada"]) == 0
    # se paga chi accetta, la conferma è sua: Eric rivende a Kelvin... e il Master può sempre
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        _porta(db, k, m["corona"], 0), _porta(db, k, m["scellino"], 0)
        db.commit()
    vende = {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": ERIC}, "al_prezzo": True,
             "voci": [{"lato": "dai", "oggetto_id": m["spada"]}]}
    off = _ok(client.post(O, headers=p1, json=vende), 201)
    scelte = {"esito": "accetta", "monete": [{"oggetto_id": m["corona"], "quantita": n}]}
    assert client.post(f"{O}/{off['id']}", headers=p2, json=scelte).status_code == 409
    _ok(client.post(f"{O}/{off['id']}", headers=p2, json={**scelte, "resto_mancante_accettato": True}))
    with SessionLocal() as db:
        assert oggetti.quante(db, db.get(Character, KELVIN), m["corona"]) == n


def test_l_ora_dello_scambio_e_il_presente_di_chi_agisce(client, master, mondo):
    """D617: il PG che agisce; se chi agisce non è un PG, il PG controparte; senza PG, l'ora del mondo."""
    m = mondo
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        mondo_ora = presenti.ora_di(db, None)
        presenti.riga(db, k).ora = mondo_ora + 5000
        altro = Npc(name="Mercante di prova", level=2, possedimento_id=m["fucina"])
        db.add(altro)
        db.flush()
        _porta(db, altro, m["corona"], 500)
        aid = altro.id
        db.commit()

    def ora_di(off_id: int) -> set:
        with SessionLocal() as db:
            s = db.scalar(select(Scambio).where(Scambio.offerta_id == off_id))
            return {s.ora_gioco, *db.scalars(select(Movimento.ora_gioco).where(Movimento.scambio_id == s.id))}

    # agisce il PG
    off = _ok(client.post(O, headers=master, json=_compra(m)), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    assert ora_di(off["id"]) == {mondo_ora + 5000}
    # agisce il PNG, il PG è la controparte: anche con un'offerta non al prezzo (D609: è uno scambio avvenuto)
    off = _ok(client.post(O, headers=master, json={
        "da": {"tipo": "npc", "id": m["fabbro"]}, "a": {"tipo": "pg", "id": KELVIN},
        "voci": [{"lato": "dai", "oggetto_id": m["spada"]}, {"lato": "chiedi", "oggetto_id": m["corona"], "quantita": 2}]}), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    assert ora_di(off["id"]) == {mondo_ora + 5000}
    # fra due PNG: l'ora del mondo
    off = _ok(client.post(O, headers=master, json={
        "da": {"tipo": "npc", "id": aid}, "a": {"tipo": "pg", "id": KELVIN}, "al_prezzo": True,
        "voci": [{"lato": "chiedi", "oggetto_id": m["spada"]}]}), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    off = _ok(client.post(O, headers=master, json={
        "da": {"tipo": "npc", "id": aid}, "a": {"tipo": "npc", "id": m["fabbro"]}, "al_prezzo": True,
        "voci": [{"lato": "dai", "oggetto_id": m["spada"]}]}), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    assert ora_di(off["id"]) == {mondo_ora}


def test_il_livello_dei_prezzi_e_una_riga_solo_se_il_luogo_lo_ha(client, master, mondo):
    """D618: la misura con il flag `prezzi`; solo quella del luogo, non di ciò che lo contiene."""
    m = mondo
    with SessionLocal() as db:
        from app.models import Oggetto
        spada, fucina = db.get(Oggetto, m["spada"]), db.get(Possedimento, m["fucina"])
        con = prezzi.valore_di_mercato(db, spada, fucina)
        assert con.valore == _valore(db, m) and any("Prezzi di" in r.nome for r in con.righe)
        _prezzi(db, fucina.id, None)
        _prezzi(db, fucina.contenitore_id, 30)  # la città: non è il luogo dello scambio
        senza = prezzi.valore_di_mercato(db, spada, fucina)
        assert senza.valore == 50 * (100 - R(db, "prezzo_produce")) / 100
        assert not any("Prezzi di" in r.nome for r in senza.righe)
        db.rollback()
