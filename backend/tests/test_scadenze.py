"""D612, D624–D627 (tappa 5 del motore economico): i pagamenti che scattano sull'orologio e la cassa.

Paga, debito, tributo e affitto sono lo stesso innesco «pagamento» con dati diversi. I numeri attesi si calcolano
dalla rata, dagli scatti e dal residuo, mai copiati. La conservazione (`registro.squilibri`) la controlla `conftest`
dopo ogni test.
"""
from fractions import Fraction

from sqlalchemy import select

from app import oggetti, presenti, regni, registro, scadenze, valute
from app.db import SessionLocal
from app.models import Character, Innesco, Npc, Scambio, Ticket
from test_d358_d359 import ora, orologio
from test_prezzi import png
from test_scambi import ERIC, KELVIN, MASTER, _ok, _porta, _soldi, mondo  # noqa: F401

E = "/api/economia"
S = f"{E}/scadenze"
SETTIMANA = 7 * 86400
PG = lambda i: {"tipo": "pg", "id": i}  # noqa: E731
PNG = lambda i: {"tipo": "npc", "id": i}  # noqa: E731
LUOGO = lambda i: {"tipo": "luogo", "id": i}  # noqa: E731


def _crea(client, master, atteso=201, **corpo) -> dict:
    return _ok(client.post(S, headers=master, json=corpo), atteso)


def _passa(client, master, secondi: int) -> None:
    orologio(client, master, ora(client, master) + secondi)


def _una(client, chi, sid: int) -> dict:
    return next(x for x in _ok(client.get(S, headers=chi))["scadenze"] if x["id"] == sid)


def _registra(client, master, sid: int, atteso=200) -> dict:
    return _ok(client.post(f"{S}/{sid}/registra", headers=master), atteso)


def _monete(kelvin_id=KELVIN, **altri) -> dict:
    """{nome: quanto ha in monete}, nella moneta di conto: Kelvin e i PNG indicati per id."""
    with SessionLocal() as db:
        return {"kelvin": _soldi(db, db.get(Character, kelvin_id)),
                **{k: _soldi(db, db.get(Npc, v)) for k, v in altri.items()}}


def _decidi(client, master, tid: int, esito: str, atteso=200, **corpo) -> dict:
    return _ok(client.post(f"/api/tickets/{tid}/decisione", headers=master, json={"esito": esito, **corpo}), atteso)


# ---------------------------------------------------------------- la paga

def test_una_paga_scatta_piu_volte_e_si_paga_una_volta_sola(client, master, mondo):
    m = mondo
    rata, scatti = 7, 3
    s = _crea(client, master, testo="Paga di bottega", da=PNG(m["fabbro"]), a=PG(KELVIN), quantita=rata,
              ogni_s=SETTIMANA)
    assert (s["stato"], s["scattato"], s["dovuto"], s["residuo"], s["arretrati"]) == ("attiva", 0, None, None, [])
    assert (s["da"]["tipo"], s["da"]["id"], s["a"]["tipo"], s["a"]["id"]) == ("npc", m["fabbro"], "pg", KELVIN)
    assert _registra(client, master, s["id"], 409)  # non è ancora scattata
    prima = _monete(fabbro=m["fabbro"])
    _passa(client, master, scatti * SETTIMANA + 60)  # un solo avanzamento lungo: tre scatti
    v = _una(client, master, s["id"])
    assert (v["scattato"], v["dovuto"]) == (scatti, rata * scatti) and "deve" in v["avviso"]
    assert _monete(fabbro=m["fabbro"]) == prima  # scattata è un avviso: nulla si muove finché il Master non registra
    out = _registra(client, master, s["id"])
    p = out["pagamento"]
    assert (out["scatti"], p["totale"], p["pagato"], p["manca"], p["richiesta_id"]) == (scatti, rata * scatti,
                                                                                         rata * scatti, 0, None)
    dopo = _monete(fabbro=m["fabbro"])
    assert dopo["kelvin"] - prima["kelvin"] == rata * scatti == prima["fabbro"] - dopo["fabbro"]
    assert out["scadenza"]["scattato"] == 0 and out["scadenza"]["pagato"] == rata * scatti
    # uno scambio solo, con la causa «scambio», la scadenza e la riga che dice che cos'era
    voce = next(x for x in _ok(client.get(f"{E}/registro", headers=master))["scambi"] if x["id"] == p["scambio_id"])
    assert (voce["innesco_id"], voce["causa"], voce["prezzo"]) == (s["id"], "scambio", rata * scatti)
    assert voce["agisce"]["id"] == m["fabbro"] and voce["controparte"]["id"] == KELVIN
    assert [r["passo"] for r in voce["righe"]] == ["pagamento"] and "Paga di bottega" in voce["righe"][0]["testo"]
    assert not voce["annulla"]["si_puo"] and "scadenza" in voce["annulla"]["motivo"]
    assert client.post(f"{E}/scambi/{p['scambio_id']}/annulla", headers=master).status_code == 422
    # due registrazioni, e due avanzamenti corti, non pagano due volte la stessa scadenza
    _registra(client, master, s["id"], 409)
    _passa(client, master, 60)
    _registra(client, master, s["id"], 409)
    assert _monete(fabbro=m["fabbro"]) == dopo
    _passa(client, master, SETTIMANA)
    assert _registra(client, master, s["id"])["pagamento"]["pagato"] == rata
    with SessionLocal() as db:
        assert len(list(db.scalars(select(Scambio).where(Scambio.innesco_id == s["id"])))) == 2


def test_il_tempo_che_passa_dice_la_scadenza_scattata(client, master, mondo):
    s = _crea(client, master, testo="Affitto", da=PG(KELVIN), a=PNG(mondo["fabbro"]), quantita=4, ogni_s=SETTIMANA)
    contesto = _ok(client.get("/api/tempo/contesti", headers=master))["contesti"][0]["id"]
    out = _ok(client.post("/api/tempo/avanza", headers=master,
                          json={"char_ids": [KELVIN], "secondi": SETTIMANA, "contesto_id": contesto}))
    assert [(x["id"], x["azione"], x["scatti"]) for x in out["inneschi"]] == [(s["id"], "pagamento", 1)]
    # lo stesso innesco per le rotte di sempre: registrarlo da lì fa lo stesso pagamento
    r = _ok(client.post(f"/api/inneschi/{s['id']}/registra", headers=master, json={}))
    assert r["pagamento"]["pagato"] == 4 and r["innesco"]["da"]["id"] == KELVIN


# ---------------------------------------------------------------- il debito

def test_un_debito_si_chiude_all_ultima_rata(client, master, mondo):
    m = mondo
    rata, totale = 30, 100
    s = _crea(client, master, testo="Debito con il fabbro", da=PG(KELVIN), a=PNG(m["fabbro"]), quantita=rata,
              residuo=totale, ogni_s=SETTIMANA)
    prima = _monete(fabbro=m["fabbro"])
    _passa(client, master, 2 * SETTIMANA)
    assert _registra(client, master, s["id"])["pagamento"]["pagato"] == 2 * rata
    v = _una(client, master, s["id"])
    assert (v["residuo"], v["stato"]) == (totale - 2 * rata, "attiva")
    _passa(client, master, 5 * SETTIMANA)  # cinque scatti, ma resta meno di due rate
    v = _una(client, master, s["id"])
    assert v["dovuto"] == totale - 2 * rata
    out = _registra(client, master, s["id"])
    assert out["pagamento"]["pagato"] == totale - 2 * rata
    # il registro dice le rate pagate, non gli scatti: con il residuo ne restavano due, l'ultima più piccola
    voce = next(x for x in _ok(client.get(f"{E}/registro", headers=master))["scambi"]
                if x["id"] == out["pagamento"]["scambio_id"])
    assert "(2 volte)" in voce["righe"][0]["testo"]
    assert (out["scadenza"]["residuo"], out["scadenza"]["stato"], out["scadenza"]["attivo"]) == (0, "finita", False)
    dopo = _monete(fabbro=m["fabbro"])
    assert prima["kelvin"] - dopo["kelvin"] == totale == dopo["fabbro"] - prima["fabbro"]
    _passa(client, master, 3 * SETTIMANA)
    assert _una(client, master, s["id"])["scattato"] == 0  # finita: non scatta più
    _registra(client, master, s["id"], 409)


def test_un_pagamento_che_non_ricorre_deve_il_suo_importo_una_volta(client, master, mondo):
    s = _crea(client, master, testo="Riscatto", da=PG(KELVIN), a=PNG(mondo["fabbro"]), quantita=12, tra_s=3600)
    assert (s["residuo"], s["ogni_s"]) == (12, None)
    _passa(client, master, 10 * SETTIMANA)
    out = _registra(client, master, s["id"])
    assert (out["scatti"], out["pagamento"]["pagato"], out["scadenza"]["stato"]) == (1, 12, "finita")


# ---------------------------------------------------------------- la cassa

def test_un_tributo_va_alla_cassa_cioe_alla_borsa_del_tesoriere(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        fucina = regni.possedimento(db, m["fucina"])
        regno_id = regni.possedimento(db, fucina.contenitore_id).regno_id
        siniscalco = png(db, "Siniscalco di prova")
        seggio = regni.crea_seggio(db, regno_id, "Tesoriere di prova")
        regni.insedia(db, seggio.id, {"tipo": "npc", "id": siniscalco.id})
        regni.modifica_possedimento(db, fucina.id, amministratore={"tipo": "seggio", "id": seggio.id})
        assert scadenze.tesoriere(db, fucina).id == siniscalco.id  # D626: chi siede nel seggio
        sid, nid = seggio.id, siniscalco.id
        db.commit()
    s = _crea(client, master, testo="Tributo della Fucina", da=PG(KELVIN), a=LUOGO(m["fucina"]), quantita=5,
              ogni_s=SETTIMANA)
    assert (s["a"]["tipo"], s["a"]["id"], s["a"]["tesoriere"]["id"]) == ("luogo", m["fucina"], nid)
    prima = _monete(tesoriere=nid)
    _passa(client, master, SETTIMANA)
    out = _registra(client, master, s["id"])
    dopo = _monete(tesoriere=nid)
    assert out["pagamento"]["pagato"] == 5 == dopo["tesoriere"] - prima["tesoriere"] == prima["kelvin"] - dopo["kelvin"]
    with SessionLocal() as db:
        assert db.get(Scambio, out["pagamento"]["scambio_id"]).possedimento_id == m["fucina"]
        # il seggio resta vuoto: il luogo non ha più una cassa
        regni.insedia(db, sid, None)
        db.commit()
    assert _una(client, master, s["id"])["a"]["tesoriere"] is None
    _passa(client, master, SETTIMANA)
    out = _registra(client, master, s["id"])
    p = out["pagamento"]
    assert (p["pagato"], p["manca"]) == (0, 5) and "tesoriere" in p["motivo"] and p["richiesta_id"]
    assert _monete(tesoriere=nid) == dopo  # nulla si è mosso
    # il tesoriere si legge quando si paga: scritto un amministratore, la richiesta accettata paga a lui
    with SessionLocal() as db:
        regni.modifica_possedimento(db, m["fucina"], amministratore={"tipo": "npc", "id": m["fabbro"]})
        db.commit()
    fabbro = _monete(fabbro=m["fabbro"])["fabbro"]
    _decidi(client, master, p["richiesta_id"], "accettata")
    assert _monete(fabbro=m["fabbro"])["fabbro"] - fabbro == 5
    assert _una(client, master, s["id"])["arretrati"] == []


def test_un_luogo_senza_amministratore_non_ha_cassa(client, master, mondo):
    m = mondo
    s = _crea(client, master, testo="Dazio", da=PG(KELVIN), a=LUOGO(m["fucina"]), quantita=3, ogni_s=SETTIMANA)
    assert s["a"]["tesoriere"] is None
    prima = _monete()
    _passa(client, master, 2 * SETTIMANA)
    p = _registra(client, master, s["id"])["pagamento"]
    assert (p["pagato"], p["manca"], p["scambio_id"]) == (0, 6, None) and "non ha una cassa" in p["motivo"]
    assert _monete() == prima
    v = _una(client, master, s["id"])
    assert [(a["richiesta_id"], a["importo"]) for a in v["arretrati"]] == [(p["richiesta_id"], 6)]
    assert v["arretrato"] == 6 and v["scattato"] == 0  # registrata: la prossima è oltre adesso, il gioco prosegue
    # finché il luogo non ha una cassa accettare non riesce, e la richiesta resta aperta (D195)
    r = client.post(f"/api/tickets/{p['richiesta_id']}/decisione", headers=master, json={"esito": "accettata"})
    assert r.status_code == 422 and "cassa" in r.text
    assert _una(client, master, s["id"])["arretrato"] == 6


# ---------------------------------------------------------------- chi non può pagare (D624)

def test_chi_non_ha_abbastanza_paga_le_rate_che_puo_e_il_resto_e_una_richiesta(client, master, p1, mondo):
    m = mondo
    with SessionLocal() as db:
        ha = _soldi(db, db.get(Character, KELVIN))
    scatti = 3
    rata = int(ha // 2) - 5  # due rate le paga, la terza no
    assert 2 * rata <= ha < scatti * rata
    s = _crea(client, master, testo="Affitto della bottega", da=PG(KELVIN), a=PNG(m["fabbro"]), quantita=rata,
              ogni_s=SETTIMANA)
    prima = _monete(fabbro=m["fabbro"])
    _passa(client, master, scatti * SETTIMANA)
    p = _registra(client, master, s["id"])["pagamento"]
    assert (p["totale"], p["pagato"], p["manca"]) == (scatti * rata, 2 * rata, rata) and "non ha abbastanza" in p["motivo"]
    dopo = _monete(fabbro=m["fabbro"])
    assert prima["kelvin"] - dopo["kelvin"] == 2 * rata == dopo["fabbro"] - prima["fabbro"]
    with SessionLocal() as db:
        tk = db.get(Ticket, p["richiesta_id"])
        assert (tk.kind, tk.decisione_tipo, tk.autore_tipo, tk.status) == ("decisione", "pagamento", "sistema", "aperta")
        assert tk.contenuto["importo"] == rata and tk.contenuto["innesco_id"] == s["id"]
        assert tk.char_id == KELVIN  # il giocatore di Kelvin la ritrova fra le sue
    # la richiesta aperta è l'arretrato, e anche il giocatore lo vede sulla sua scadenza
    assert _una(client, p1, s["id"])["arretrato"] == rata
    # accettarla quando non ha ancora le monete non riesce: resta aperta e nulla si muove
    r = client.post(f"/api/tickets/{p['richiesta_id']}/decisione", headers=master, json={"esito": "accettata"})
    assert r.status_code == 422 and "non ha abbastanza" in r.text
    assert _monete(fabbro=m["fabbro"]) == dopo
    # accettata modificata: il Master decide un altro importo (una parte)
    parte = int(dopo["kelvin"])
    assert 0 < parte < rata
    with SessionLocal() as db:
        contenuto = {**db.get(Ticket, p["richiesta_id"]).contenuto, "importo": parte}
    _decidi(client, master, p["richiesta_id"], "accettata_modificata", contenuto=contenuto)
    fine = _monete(fabbro=m["fabbro"])
    assert dopo["kelvin"] - fine["kelvin"] == parte == fine["fabbro"] - dopo["fabbro"]
    assert _una(client, master, s["id"])["arretrati"] == []


def test_un_arretrato_rifiutato_e_condonato(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        ha = _soldi(db, db.get(Character, KELVIN))
    s = _crea(client, master, testo="Multa", da=PG(KELVIN), a=PNG(m["fabbro"]), quantita=int(ha) + 50,
              ogni_s=SETTIMANA)
    _passa(client, master, SETTIMANA)
    p = _registra(client, master, s["id"])["pagamento"]
    assert p["pagato"] == 0 and p["manca"] == int(ha) + 50
    prima = _monete(fabbro=m["fabbro"])
    _decidi(client, master, p["richiesta_id"], "rifiutata")
    assert _monete(fabbro=m["fabbro"]) == prima and _una(client, master, s["id"])["arretrato"] == 0


def test_gli_arretrati_di_un_debito_non_superano_mai_il_residuo(client, master, mondo):
    """D638: un debito mai pagato non chiede due volte lo stesso residuo, e gli arretrati scendono con lui."""
    m = mondo
    with SessionLocal() as db:
        ha = int(_soldi(db, db.get(Character, KELVIN)))
    rata = ha + 100
    totale = 2 * rata + 30
    s = _crea(client, master, testo="Debito grosso", da=PG(KELVIN), a=PNG(m["fabbro"]), quantita=rata, residuo=totale,
              ogni_s=SETTIMANA)
    chiesti, nuovi = [], []
    for _ in range(5):
        _passa(client, master, SETTIMANA)
        chiesti.append(_registra(client, master, s["id"])["pagamento"])
        v = _una(client, master, s["id"])
        assert v["arretrato"] <= v["residuo"] == totale
        nuovi.append(v["arretrato"])
    assert nuovi == [rata, 2 * rata, totale, totale, totale]
    assert all(p["manca"] == rata for p in chiesti)  # ogni rata è mancata, ma le ultime erano già chieste
    assert [p["richiesta_id"] is None for p in chiesti] == [False, False, False, True, True]
    assert v["arretrato"] == totale and len(v["arretrati"]) == 3
    # un pagamento che copre una parte chiude gli arretrati di troppo, dal più vecchio: mai più di ciò che resta
    with SessionLocal() as db:
        _porta(db, db.get(Character, KELVIN), m["corona"], rata + 50)
        db.commit()
    _passa(client, master, 2 * SETTIMANA)
    assert _registra(client, master, s["id"])["pagamento"]["pagato"] == rata
    v = _una(client, master, s["id"])
    assert v["residuo"] == totale - rata == v["arretrato"]
    assert chiesti[0]["richiesta_id"] not in {a["richiesta_id"] for a in v["arretrati"]}


def test_le_rate_intere_non_passano_mai_il_dovuto(client, master, mondo):
    """Se tutto insieme non si può pagare, le rate che passano stanno dentro ciò che si deve."""
    m = mondo
    with SessionLocal() as db:
        ha = int(_soldi(db, db.get(Character, KELVIN)))
    rata = ha // 3
    totale = 3 * rata + rata // 2 + 5  # più di quanto ha: tre rate intere e un resto
    assert 3 * rata <= ha < totale
    s = _crea(client, master, testo="Debito", da=PG(KELVIN), a=PNG(m["fabbro"]), quantita=rata, residuo=totale,
              ogni_s=SETTIMANA)
    _passa(client, master, 9 * SETTIMANA)
    p = _registra(client, master, s["id"])["pagamento"]
    assert (p["totale"], p["pagato"], p["manca"]) == (totale, 3 * rata, totale - 3 * rata)
    v = _una(client, master, s["id"])
    assert v["residuo"] == v["arretrato"] == totale - 3 * rata


def test_il_debito_saldato_chiude_da_solo_i_suoi_arretrati(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        tiene = {o: n for (_, o), n in registro.borse(db, k.portatore_id).items() if o in (m["corona"], m["scellino"])}
        _porta(db, k, m["corona"], 0), _porta(db, k, m["scellino"], 0)
        db.commit()
    s = _crea(client, master, testo="Debito", da=PG(KELVIN), a=PNG(m["fabbro"]), quantita=10, residuo=20,
              ogni_s=SETTIMANA)
    _passa(client, master, SETTIMANA)
    p = _registra(client, master, s["id"])["pagamento"]
    assert (p["pagato"], p["manca"]) == (0, 10)
    assert _una(client, master, s["id"])["residuo"] == 20  # una rata non pagata non abbassa il residuo
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        for o, n in tiene.items():
            _porta(db, k, o, n)
        db.commit()
    _passa(client, master, 2 * SETTIMANA)
    out = _registra(client, master, s["id"])
    assert out["pagamento"]["pagato"] == 20 and out["scadenza"]["stato"] == "finita"
    with SessionLocal() as db:
        tk = db.get(Ticket, p["richiesta_id"])
        assert tk.status == "ritirata" and "saldata" in tk.answer  # D153: il suo motivo non c'è più


def test_il_resto_che_manca_non_lo_conferma_nessuno_da_solo(client, master, mondo):
    """D615, D616: Kelvin ha solo corone e deve mezza corona; chi incassa non ha gli scellini del resto."""
    m = mondo
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        _porta(db, k, m["scellino"], 0), _porta(db, k, m["corona"], 10)
        _porta(db, f, m["scellino"], 0), _porta(db, f, m["corona"], 0)
        unita = valute.unita(valute.valute(db))
        db.commit()
    rata = Fraction(1, 2)
    assert rata % unita == 0
    s = _crea(client, master, testo="Pedaggio", da=PG(KELVIN), a=PNG(m["fabbro"]), quantita=float(rata),
              ogni_s=SETTIMANA)
    prima = _monete(fabbro=m["fabbro"])
    _passa(client, master, SETTIMANA)
    p = _registra(client, master, s["id"])["pagamento"]
    assert (p["pagato"], p["manca"]) == (0, rata) and "resto" in p["motivo"] and "D616" in p["motivo"]
    assert _monete(fabbro=m["fabbro"]) == prima
    r = client.post(f"/api/tickets/{p['richiesta_id']}/decisione", headers=master, json={"esito": "accettata"})
    assert r.status_code == 422 and "resto" in r.text
    # il Master decide per chi paga (D616): conferma che il resto mancante va bene
    with SessionLocal() as db:
        contenuto = {**db.get(Ticket, p["richiesta_id"]).contenuto, "resto_mancante_accettato": True}
    _decidi(client, master, p["richiesta_id"], "accettata_modificata", contenuto=contenuto)
    dopo = _monete(fabbro=m["fabbro"])
    assert prima["kelvin"] - dopo["kelvin"] == 1 == dopo["fabbro"] - prima["fabbro"]  # una corona, senza resto


# ---------------------------------------------------------------- il mondo, gli oggetti, l'ora

def test_il_mondo_paga_e_incassa_e_si_paga_anche_in_oggetti(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        spade = oggetti.quante(db, k, m["spada"])
        soldi = _soldi(db, k)
    # una rendita dal mondo: le monete nascono (D605)
    r = _crea(client, master, testo="Rendita", a=PG(KELVIN), quantita=9, ogni_s=SETTIMANA)
    assert r["da"] == {"tipo": "mondo", "id": None, "nome": "Il mondo", "tesoriere": None}
    # una fornitura in oggetti: il fabbro dà una spada a settimana, e ne ha due
    f = _crea(client, master, testo="Fornitura", da=PNG(m["fabbro"]), a=PG(KELVIN), oggetto_id=m["spada"], quantita=1,
              ogni_s=SETTIMANA)
    assert f["oggetto"]["id"] == m["spada"] and f["pagato"] is None
    _crea(client, master, 422, da=PG(KELVIN), a=PG(KELVIN), quantita=1, ogni_s=SETTIMANA)  # a qualcun altro
    _crea(client, master, 422, quantita=1, ogni_s=SETTIMANA)  # almeno una parte
    _crea(client, master, 422, da=PG(KELVIN), oggetto_id=m["spada"], quantita=1.5, ogni_s=SETTIMANA)  # copie intere
    _passa(client, master, 3 * SETTIMANA)
    assert _registra(client, master, r["id"])["pagamento"]["pagato"] == 27
    p = _registra(client, master, f["id"])["pagamento"]
    assert (p["totale"], p["pagato"], p["manca"]) == (3, 2, 1)  # due spade passano, la terza è una richiesta
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        assert oggetti.quante(db, k, m["spada"]) == spade + 2 and _soldi(db, k) == soldi + 27
        assert db.get(Ticket, p["richiesta_id"]).contenuto["oggetto_id"] == m["spada"]


def test_l_ora_del_pagamento_e_il_presente_del_pg_che_paga(client, master, mondo):
    """D617: Kelvin è avanti di tre settimane rispetto al mondo; la sua scadenza scatta al suo presente."""
    s = _crea(client, master, testo="Quota", da=PG(KELVIN), a=PNG(mondo["fabbro"]), quantita=2, ogni_s=SETTIMANA)
    contesto = _ok(client.get("/api/tempo/contesti", headers=master))["contesti"][0]["id"]
    _ok(client.post("/api/tempo/avanza", headers=master, json={
        "char_ids": [KELVIN], "secondi": 3 * SETTIMANA, "contesto_id": contesto, "muove_orologio": False}))
    with SessionLocal() as db:
        suo = presenti.presente(db, db.get(Character, KELVIN))
    assert suo == ora(client, master) + 3 * SETTIMANA
    v = _una(client, master, s["id"])
    assert (v["scattato"], v["ora_gioco"]) == (3, suo)
    p = _registra(client, master, s["id"])["pagamento"]
    with SessionLocal() as db:
        assert db.get(Scambio, p["scambio_id"]).ora_gioco == suo


# ---------------------------------------------------------------- chi vede e chi fa

def test_il_giocatore_vede_le_sue_scadenze_e_solo_il_master_le_scrive(client, master, p1, p2, mondo):
    m = mondo
    sua = _crea(client, master, testo="Paga di Kelvin", da=PNG(m["fabbro"]), a=PG(KELVIN), quantita=3,
                ogni_s=SETTIMANA)
    altra = _crea(client, master, testo="Paga di Eric", da=PNG(m["fabbro"]), a=PG(ERIC), quantita=3,
                  ogni_s=SETTIMANA)
    tutte = {x["id"] for x in _ok(client.get(S, headers=master))["scadenze"]}
    assert {sua["id"], altra["id"]} <= tutte
    with SessionLocal() as db:
        di_p1 = {c.id for c in db.scalars(select(Character)) if c.owner.username == "giocatore1"}
    viste = {x["id"] for x in _ok(client.get(S, headers=p1))["scadenze"]}
    assert (sua["id"] in viste) == (KELVIN in di_p1) and (altra["id"] in viste) == (ERIC in di_p1)
    assert viste != tutte or di_p1 >= {KELVIN, ERIC}
    assert {x["id"] for x in _ok(client.get(S, headers=master, params={"pg_id": ERIC}))["scadenze"]} == {altra["id"]}
    for chi in (p1, p2):
        assert client.post(S, headers=chi, json={"a": PG(KELVIN), "quantita": 1, "ogni_s": 60}).status_code == 403
        assert client.patch(f"{S}/{sua['id']}", headers=chi, json={"attivo": False}).status_code == 403
        assert client.post(f"{S}/{sua['id']}/registra", headers=chi).status_code == 403
        assert client.delete(f"{S}/{sua['id']}", headers=chi).status_code == 403
    # il Master la ferma, la cambia, la riprende e la chiude
    v = _ok(client.patch(f"{S}/{sua['id']}", headers=master, json={"attivo": False, "quantita": 4}))
    assert (v["stato"], v["quantita"], v["secondi_rimasti"]) == ("ferma", 4, None)
    _passa(client, master, 2 * SETTIMANA)
    assert _una(client, master, sua["id"])["scattato"] == 0  # ferma: non scatta
    assert _ok(client.patch(f"{S}/{sua['id']}", headers=master, json={"attivo": True}))["scattato"] == 2
    assert client.delete(f"{S}/{sua['id']}", headers=master).status_code == 204
    assert sua["id"] not in {x["id"] for x in _ok(client.get(S, headers=master))["scadenze"]}
    assert client.post(f"{S}/{sua['id']}/registra", headers=master).status_code == 404
    # una scadenza non è un innesco qualunque: le rotte delle scadenze non toccano gli altri
    with SessionLocal() as db:
        avviso = db.scalar(select(Innesco.id).where(Innesco.azione != scadenze.AZIONE))
    if avviso is not None:
        assert client.delete(f"{S}/{avviso}", headers=master).status_code == 404


def test_tolta_una_parte_la_scadenza_se_ne_va_e_il_registro_resta(client, master, mondo):
    with SessionLocal() as db:
        debitore = png(db, "Debitore di prova")
        oggetti.dai(db, debitore, mondo["corona"], 5, causa=MASTER)
        nid = debitore.id
        db.commit()
    s = _crea(client, master, testo="Decima", da=PNG(nid), a=PG(KELVIN), quantita=2, ogni_s=SETTIMANA)
    _passa(client, master, SETTIMANA)
    sid = _registra(client, master, s["id"])["pagamento"]["scambio_id"]
    with SessionLocal() as db:
        db.delete(db.get(Npc, nid))
        db.commit()
    with SessionLocal() as db:
        assert db.get(Innesco, s["id"]) is None
        fatto = db.get(Scambio, sid)
        assert fatto is not None and fatto.innesco_id is None and registro.righe_di(db, sid)[0].passo == "pagamento"
