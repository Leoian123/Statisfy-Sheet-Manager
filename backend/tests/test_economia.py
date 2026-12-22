"""D605, D609, D620–D623 (tappa 4 del motore economico): annullare uno scambio, il cambio di valuta, il registro per
chi legge, la ricchezza e la merce.

I numeri attesi si calcolano dalle regole e dai valori delle monete (D26: i valori di partenza sono provvisori). La
conservazione (`registro.squilibri`) la controlla `conftest` dopo ogni test.
"""
from fractions import Fraction
from math import floor

from sqlalchemy import func, select

from app import oggetti, prezzi, regni, registro, titoli, valute
from app.db import SessionLocal
from app.models import Character, Campaign, Movimento, Npc, Scambio
from test_prezzi import R, luogo, png
from test_scambi import ERIC, KELVIN, MASTER, O, _compra, _ok, _porta, _soldi, _vende, mondo  # noqa: F401

E = "/api/economia"
TASSO = Fraction(1, 2)  # un fiorino vale mezza corona, come nell'esempio 4 di A011


def _borse(db, *chi) -> dict:
    return {k: v for p in chi for k, v in registro.borse(db, p.portatore_id).items()}


def _scambia(client, chi, corpo, **accetta) -> int:
    """Fa l'offerta al prezzo e la accetta: ritorna l'id dello scambio avvenuto."""
    off = _ok(client.post(O, headers=chi, json=corpo), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=chi, json={"esito": "accetta", **accetta}))
    with SessionLocal() as db:
        return db.scalar(select(Scambio.id).where(Scambio.offerta_id == off["id"]))


def _del_registro(client, chi, sid: int, **q) -> dict:
    r = _ok(client.get(f"{E}/registro", headers=chi, params=q))
    return next(s for s in r["scambi"] if s["id"] == sid)


# ---------------------------------------------------------------- annullare

def test_annullare_l_ultimo_scambio_rimette_le_borse_e_il_registro_resta(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        prima = _borse(db, k, f)
        righe_prima = db.scalar(select(func.count()).select_from(Movimento))
    sid = _scambia(client, master, _compra(m))
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        assert _borse(db, k, f) != prima
        mossi = db.scalar(select(func.count()).select_from(Movimento).where(Movimento.scambio_id == sid))
    voce = _del_registro(client, master, sid)
    assert voce["annulla"] == {"si_puo": True, "motivo": None, "contrario": None} and voce["annullato_da"] is None
    assert voce["causa"] == "scambio" and voce["luogo"]["id"] == m["fucina"] and voce["righe"]
    fatto = _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    nuovo = fatto["scambio"]
    assert nuovo["annulla_scambio_id"] == sid and len(nuovo["movimenti"]) == mossi and fatto["note"]
    assert not nuovo["annulla"]["si_puo"]  # un annullamento non si annulla
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        assert _borse(db, k, f) == prima  # tutto com'era
        # sole aggiunte: i movimenti di prima ci sono tutti, più quelli all'indietro
        assert db.scalar(select(func.count()).select_from(Movimento)) == righe_prima + 2 * mossi
        vecchio = db.get(Scambio, sid)
        assert vecchio.annulla_scambio_id is None and vecchio.prezzo is not None
        dietro = list(db.scalars(select(Movimento).where(Movimento.scambio_id == nuovo["id"])))
        assert all(x.causa == "scambio" for x in dietro)
        avanti = list(db.scalars(select(Movimento).where(Movimento.scambio_id == sid)))
        assert sorted((x.oggetto_id, x.quantita, x.a_portatore_id, x.da_portatore_id) for x in dietro) == sorted(
            (x.oggetto_id, x.quantita, x.da_portatore_id, x.a_portatore_id) for x in avanti)
    assert _del_registro(client, master, sid)["annullato_da"] == nuovo["id"]
    # due annullamenti ne fanno uno solo
    r = client.post(f"{E}/scambi/{sid}/annulla", headers=master)
    assert r.status_code == 422 and "già stato annullato" in r.text
    assert client.post(f"{E}/scambi/{nuovo['id']}/annulla", headers=master).status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Scambio).where(Scambio.annulla_scambio_id == sid)) == 1
        assert _borse(db, db.get(Character, KELVIN), db.get(Npc, m["fabbro"])) == prima


def test_non_si_annulla_se_dopo_c_e_stato_altro_e_si_propone_il_contrario(client, master, mondo):
    m = mondo
    primo = _scambia(client, master, _compra(m))
    secondo = _scambia(client, master, _compra(m))  # stesso luogo, stessi oggetti
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        borse = _borse(db, k, f)
    r = client.post(f"{E}/scambi/{primo}/annulla", headers=master)
    assert r.status_code == 422 and "ultimo" in r.text
    voce = _del_registro(client, master, primo)
    assert not voce["annulla"]["si_puo"] and "ultimo" in voce["annulla"]["motivo"]
    # lo scambio contrario, da proporre al prezzo di oggi: Kelvin ridà la spada che aveva comprato
    c = voce["annulla"]["contrario"]
    assert (c["da"]["id"], c["a"]["id"], c["luogo_id"]) == (KELVIN, m["fabbro"], m["fucina"])
    assert [(v["lato"], v["oggetto_id"], v["quantita"]) for v in c["voci"]] == [("dai", m["spada"], 1)]
    with SessionLocal() as db:
        assert _borse(db, db.get(Character, KELVIN), db.get(Npc, m["fabbro"])) == borse  # nulla si è mosso
    # annullato il secondo, il primo torna a essere l'ultimo
    _ok(client.post(f"{E}/scambi/{secondo}/annulla", headers=master))
    assert _del_registro(client, master, primo)["annulla"]["si_puo"]
    _ok(client.post(f"{E}/scambi/{primo}/annulla", headers=master))


def test_non_si_annulla_se_un_oggetto_dello_scambio_e_stato_mosso_altrove(client, master, mondo):
    m = mondo
    sid = _scambia(client, master, _compra(m))
    with SessionLocal() as db:  # Kelvin spende altrove una corona: le monete sono oggetti come gli altri (D112)
        oggetti.togli_quantita(db, db.get(Character, KELVIN), m["corona"], 1, causa=MASTER)
        db.commit()
    r = client.post(f"{E}/scambi/{sid}/annulla", headers=master)
    assert r.status_code == 422 and "Corona" in r.text and "Kelvin" in r.text
    assert _del_registro(client, master, sid)["annulla"]["contrario"] is not None


def test_il_consenso_e_di_chi_decide_per_tutte_le_parti(client, master, p1, p2, mondo):
    m = mondo
    # Kelvin (di giocatore1) compra dal fabbro: per il fabbro decide il Master (D620)
    sid = _scambia(client, master, _compra(m))
    voce = _del_registro(client, p1, sid)
    assert not voce["annulla"]["si_puo"] and "Master" in voce["annulla"]["motivo"]
    assert voce["annulla"]["contrario"] is None  # non è vecchio: manca solo il consenso
    assert client.post(f"{E}/scambi/{sid}/annulla", headers=p1).status_code == 403
    assert client.post(f"{E}/scambi/{sid}/annulla", headers=p2).status_code == 404  # non è un suo scambio
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))


def test_un_offerta_con_un_dono_o_una_missione_non_si_annulla(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        titolo = titoli.crea(db, "Amico dei fabbri di prova").voce_id
        db.commit()
    corpo = {"da": {"tipo": "npc", "id": m["fabbro"]}, "a": {"tipo": "pg", "id": KELVIN},
             "voci": [{"lato": "dai", "oggetto_id": m["spada"], "quantita": 1}], "doni": [{"voce_id": titolo}]}
    off = _ok(client.post(O, headers=master, json=corpo), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    with SessionLocal() as db:
        sid = db.scalar(select(Scambio.id).where(Scambio.offerta_id == off["id"]))
    r = client.post(f"{E}/scambi/{sid}/annulla", headers=master)
    assert r.status_code == 422 and "D621" in r.text
    # la stessa offerta senza il dono si annulla: anche non al prezzo è uno scambio avvenuto (D609)
    off = _ok(client.post(O, headers=master, json={**corpo, "doni": []}), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    with SessionLocal() as db:
        sid = db.scalar(select(Scambio.id).where(Scambio.offerta_id == off["id"]))
        assert oggetti.quante(db, db.get(Npc, m["fabbro"]), m["spada"]) == 0
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    with SessionLocal() as db:
        assert oggetti.quante(db, db.get(Npc, m["fabbro"]), m["spada"]) == 1


def test_ci_torna_cio_che_era_nato_dal_catalogo(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        prima = oggetti.quante(db, db.get(Character, KELVIN), m["spada"])
    corpo = {"da": {"tipo": "npc", "id": m["fabbro"]}, "a": {"tipo": "pg", "id": KELVIN},
             "voci": [{"lato": "dai", "oggetto_id": m["spada"], "quantita": 3, "dal_catalogo": True}]}
    off = _ok(client.post(O, headers=master, json=corpo), 201)
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    with SessionLocal() as db:
        sid = db.scalar(select(Scambio.id).where(Scambio.offerta_id == off["id"]))
        assert oggetti.quante(db, db.get(Character, KELVIN), m["spada"]) == prima + 3
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    with SessionLocal() as db:
        assert oggetti.quante(db, db.get(Character, KELVIN), m["spada"]) == prima
        assert oggetti.quante(db, db.get(Npc, m["fabbro"]), m["spada"]) == 2  # il fabbro non ne guadagna


# ---------------------------------------------------------------- il cambio di valuta

def _cambio(db, m, *, tasso=TASSO) -> dict:
    """Il fiorino: una moneta senza un valore scritto, che il regno della Fucina cambia a `tasso` corone. Un
    cambiavalute nella Fucina, senza Commercio (margine di base), con corone e scellini."""
    conto = db.scalar(select(Campaign.moneta_conto_id))
    cat = db.scalar(select(Campaign.categoria_monete_id))
    fiorino = oggetti.crea(db, "Fiorino di prova", categorie=[cat], impilabile=True).voce_id
    rid = prezzi.regno_del_luogo(db, db.get(type(luogo(db, "Luogo di servizio di prova")), m["fucina"]))
    regni.imposta_mercato(db, rid, cambi=[{"moneta_id": fiorino, "in_moneta_id": conto, "tasso": float(tasso)}])
    banco = png(db, "Cambiavalute di prova", m["fucina"])
    _porta(db, banco, m["corona"], 500), _porta(db, banco, m["scellino"], 100)
    db.flush()
    return {"fiorino": fiorino, "banco": banco.id, "regno": rid}


def _cambia(m, c, voci, chi=KELVIN, **altro) -> dict:
    return {"da": {"tipo": "pg", "id": chi}, "a": {"tipo": "npc", "id": c["banco"]}, "al_prezzo": True,
            "voci": voci, **altro}


def test_cambiare_valuta_e_uno_scambio_con_il_suo_scarto(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        c = _cambio(db, m)
        k = db.get(Character, KELVIN)
        commercio_di_kelvin = prezzi.commercio(db, k)
        _porta(db, k, c["fiorino"], 100)
        scarto = max(R(db, "commercio_scarto_minimo"), R(db, "commercio_margine_base") - commercio_di_kelvin)
        corona = valute.frazione(oggetti.derivati(oggetti.per_nome(db, "Corona"))["valori"]["valore"])
        valore = 100 * TASSO * corona  # i 100 fiorini, al cambio del regno del luogo
        atteso = valore * (100 - scarto) / 100  # li vende: incassa il valore meno lo scarto
        unita = valute.unita(valute.valute(db, prezzi.cambio_del_luogo(db, db.get(Npc, c["banco"]) and
                                                                        prezzi.luogo_di(db, db.get(Npc, c["banco"])))))
        soldi = _soldi(db, k)  # il fiorino non ha un valore scritto: non conta nella ricchezza
        # l'esempio 4 di A011, con i valori di partenza: margine 20, bravura 10, 100 fiorini a 0,5 → 45 corone
        if (R(db, "commercio_margine_base"), commercio_di_kelvin, corona) == (20, 10, 1):
            assert atteso == 45
        db.commit()
    corpo = _cambia(m, c, [{"lato": "dai", "oggetto_id": c["fiorino"], "quantita": 100}])
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=corpo))
    assert an["si_puo"], an["impedisce"]
    assert Fraction(str(an["prezzo"])) == -atteso and an["paga"]["id"] == c["banco"] and an["incassa"]["id"] == KELVIN
    voce = an["voci"][0]
    assert voce["moneta"] and not voce["pagamento"] and Fraction(str(voce["valore_di_mercato"])) == TASSO * corona
    assert any("Cambio di" in r["testo"] for r in an["righe"]) and any(r["passo"] == "scarto" for r in an["righe"])
    _scambia(client, master, corpo)
    incassato = floor(atteso / unita) * unita  # chi agisce incassa: in giù
    with SessionLocal() as db:
        k, b = db.get(Character, KELVIN), db.get(Npc, c["banco"])
        assert oggetti.quante(db, k, c["fiorino"]) == 0 and oggetti.quante(db, b, c["fiorino"]) == 100
        assert _soldi(db, k) == soldi + incassato
    # il giro contrario nello stesso luogo perde: ricompra i 100 fiorini e paga il valore più lo scarto
    torna = _cambia(m, c, [{"lato": "chiedi", "oggetto_id": c["fiorino"], "quantita": 100}])
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=torna))
    assert Fraction(str(an["prezzo"])) == valore * (100 + scarto) / 100 > incassato


def test_chi_non_ha_il_commercio_cambia_al_margine_di_base(client, master, mondo):
    """100 fiorini a mezza corona, margine di base, nessuna bravura: il valore meno il margine."""
    m = mondo
    with SessionLocal() as db:
        c = _cambio(db, m)
        e = db.get(Character, ERIC)  # Eric non ha il Commercio
        assert prezzi.commercio(db, e) is None
        _porta(db, e, c["fiorino"], 100)
        atteso = 100 * TASSO * (100 - R(db, "commercio_margine_base")) / 100
        db.commit()
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=_cambia(
        m, c, [{"lato": "dai", "oggetto_id": c["fiorino"], "quantita": 100}], chi=ERIC)))
    assert Fraction(str(an["prezzo"])) == -atteso and an["scarto"]["margine_di_base"]


def test_le_monete_con_cui_si_paga_valgono_il_cambio_del_luogo_e_non_hanno_scarto(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        c = _cambio(db, m)
        k = db.get(Character, KELVIN)
        _porta(db, k, c["fiorino"], 400)
        db.commit()
    # compra la spada e sceglie di pagare in fiorini: valgono mezza corona l'uno, senza scarto
    an0 = _ok(client.post(f"{O}/anteprima", headers=master, json=_compra(m)))
    dovuto = Fraction(str(an0["pagamento"]["dovuto"]))
    n = int(dovuto / TASSO) + 1
    corpo = _compra(m)
    corpo["voci"].append({"lato": "dai", "oggetto_id": c["fiorino"], "quantita": n})
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=corpo))
    assert an["si_puo"], an["impedisce"]
    assert an["prezzo"] == an0["prezzo"]  # le monete del pagamento non cambiano il prezzo
    pagata = next(v for v in an["voci"] if v["oggetto_id"] == c["fiorino"])
    assert pagata["pagamento"] and pagata["prezzo"] is None
    assert Fraction(str(an["pagamento"]["resto_dovuto"])) == n * TASSO - dovuto
    sid = _scambia(client, master, corpo)
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        assert oggetti.quante(db, k, c["fiorino"]) == 400 - n and oggetti.quante(db, k, m["spada"]) == 1
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))  # e si annulla come ogni scambio
    with SessionLocal() as db:
        assert oggetti.quante(db, db.get(Character, KELVIN), c["fiorino"]) == 400


def test_due_regni_con_cambi_diversi_non_danno_guadagno_senza_cambiare_luogo(client, master, mondo):
    m = mondo
    with SessionLocal() as db:
        c = _cambio(db, m)
        # un altro regno cambia il fiorino al doppio
        altro = regni.crea(db, "Regno di prova del cambio alto")
        conto = db.scalar(select(Campaign.moneta_conto_id))
        regni.imposta_mercato(db, altro.voce_id, cambi=[{"moneta_id": c["fiorino"], "in_moneta_id": conto,
                                                         "tasso": float(2 * TASSO)}])
        piazza = luogo(db, "Piazza di prova del cambio alto", regno_id=altro.voce_id)
        k = db.get(Character, KELVIN)
        _porta(db, k, c["fiorino"], 0)
        scarto = max(R(db, "commercio_scarto_minimo"), R(db, "commercio_margine_base") - prezzi.commercio(db, k))
        assert prezzi.cambio_del_luogo(db, piazza)[c["fiorino"]] == 2 * prezzi.cambio_del_luogo(
            db, db.get(type(piazza), m["fucina"]))[c["fiorino"]]
        _porta(db, db.get(Npc, c["banco"]), c["fiorino"], 1000)
        piazza_id = piazza.id
        prima = _soldi(db, k)
        db.commit()
    compra = _cambia(m, c, [{"lato": "chiedi", "oggetto_id": c["fiorino"], "quantita": 100}])
    vende = _cambia(m, c, [{"lato": "dai", "oggetto_id": c["fiorino"], "quantita": 100}])
    # chi propone non sceglie il luogo (D605; tests/test_scambi.py): qui lo scrive il Master
    # nello stesso luogo: compra e rivende i fiorini, tutte le volte che vuole, e ci perde ogni volta
    for _ in range(2):
        _scambia(client, master, compra)
        _scambia(client, master, vende)
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        assert oggetti.quante(db, k, c["fiorino"]) == 0 and _soldi(db, k) < prima
    # il guadagno c'è solo dove il cambio è un altro, cioè andandoci: lì il Master scrive il luogo
    qui = _ok(client.post(f"{O}/anteprima", headers=master, json=compra))
    la = _ok(client.post(f"{O}/anteprima", headers=master, json={**vende, "luogo_id": piazza_id}))
    assert Fraction(str(qui["prezzo"])) == 100 * TASSO * (100 + scarto) / 100
    assert -Fraction(str(la["prezzo"])) == 100 * 2 * TASSO * (100 - scarto) / 100 > Fraction(str(qui["prezzo"]))


# ---------------------------------------------------------------- chi vede che cosa

def test_il_master_vede_tutto_il_registro_e_ciascuno_i_suoi_scambi(client, master, p1, p2, mondo):
    m = mondo
    with SessionLocal() as db:
        _porta(db, db.get(Character, ERIC), m["spada"], 1)
        db.commit()
    di_kelvin = _scambia(client, master, _compra(m))
    di_eric = _scambia(client, master, {"da": {"tipo": "pg", "id": ERIC}, "a": {"tipo": "npc", "id": m["fabbro"]},
                                        "al_prezzo": True,
                                        "voci": [{"lato": "dai", "oggetto_id": m["spada"], "quantita": 1}]})
    tutti = {s["id"] for s in _ok(client.get(f"{E}/registro", headers=master))["scambi"]}
    assert {di_kelvin, di_eric} <= tutti
    suoi1 = _ok(client.get(f"{E}/registro", headers=p1))
    suoi2 = _ok(client.get(f"{E}/registro", headers=p2))
    assert di_kelvin in {s["id"] for s in suoi1["scambi"]} and di_eric not in {s["id"] for s in suoi1["scambi"]}
    assert di_eric in {s["id"] for s in suoi2["scambi"]} and di_kelvin not in {s["id"] for s in suoi2["scambi"]}
    # i movimenti fuori da uno scambio: solo quelli che toccano i suoi PG
    with SessionLocal() as db:
        suoi = {db.get(Character, KELVIN).portatore_id}
    for x in suoi1["movimenti"]:
        assert x["scambio_id"] is None and x["causa_nome"]
    assert client.get(f"{E}/registro", headers=p1, params={"pg_id": ERIC}).status_code == 404
    solo = _ok(client.get(f"{E}/registro", headers=master, params={"pg_id": ERIC}))
    assert {s["id"] for s in solo["scambi"]} & {di_kelvin, di_eric} == {di_eric}
    assert suoi  # (i portatori servono solo a chi legge il test)


def test_la_ricchezza_e_la_merce(client, master, p1, p2, mondo):
    m = mondo
    with SessionLocal() as db:
        k, f = db.get(Character, KELVIN), db.get(Npc, m["fabbro"])
        sasso = oggetti.crea(db, "Sasso di prova senza valore").voce_id
        oggetti.dai(db, k, sasso, 2, causa=MASTER)
        r = valute.ricchezza(db, k)
        db.commit()
    x = _ok(client.get(f"{E}/ricchezza", headers=p1, params={"tipo": "pg", "id": KELVIN}))
    assert Fraction(str(x["totale"])) == r.totale and Fraction(str(x["valute"])) == r.valute
    assert x["senza_valore"] == r.senza_valore >= 2 and x["moneta"]["nome"] == "Corona"
    assert client.get(f"{E}/ricchezza", headers=p2, params={"tipo": "pg", "id": KELVIN}).status_code == 404
    assert client.get(f"{E}/ricchezza", headers=p1, params={"tipo": "npc", "id": m["fabbro"]}).status_code == 404
    # la merce: il Master vede tutto di tutti; il giocatore tutto del suo PG
    sua = _ok(client.get(f"{E}/merce", headers=p1, params={"tipo": "pg", "id": KELVIN}))
    assert sua["ricchezza"] is not None and any(v["oggetto_id"] == sasso and v["quantita"] == 2 for v in sua["voci"])
    del_fabbro = _ok(client.get(f"{E}/merce", headers=master, params={"tipo": "npc", "id": m["fabbro"]}))
    assert any(v["oggetto_id"] == m["spada"] and v["quantita"] == 2 and not v["moneta"] for v in del_fabbro["voci"])
    assert any(v["moneta"] for v in del_fabbro["voci"])
    # D622: di un PNG che il suo PG non conosce il giocatore non vede nulla, e nemmeno di un PG non suo
    assert client.get(f"{E}/merce", headers=p1, params={"tipo": "npc", "id": m["fabbro"], "pg_id": KELVIN}
                      ).status_code == 404
    assert client.get(f"{E}/merce", headers=p1, params={"tipo": "pg", "id": ERIC}).status_code == 404
    assert client.get(f"{E}/luoghi", headers=p1).status_code == 403
    assert any(x["id"] == m["fucina"] and x["regno"] for x in _ok(client.get(f"{E}/luoghi", headers=master)))


def test_un_png_a_cui_si_chiede_puo_dare_dal_catalogo_se_lo_scrive_il_master(client, master, p1, mondo):
    """Il fabbro vende una spada che non ha in borsa: la scrive il Master, come ogni «dal catalogo» (D500)."""
    m = mondo
    with SessionLocal() as db:
        _porta(db, db.get(Npc, m["fabbro"]), m["spada"], 0)
        db.commit()
    corpo = _compra(m)
    assert not _ok(client.post(f"{O}/anteprima", headers=master, json=corpo))["si_puo"]  # il fabbro non la ha
    corpo["voci"][0]["dal_catalogo"] = True
    an = _ok(client.post(f"{O}/anteprima", headers=master, json=corpo))
    assert an["si_puo"] and an["voci"][0]["dal_catalogo"] and an["righe"][0]["passo_nome"]
    sid = _scambia(client, master, corpo)
    with SessionLocal() as db:
        assert oggetti.quante(db, db.get(Character, KELVIN), m["spada"]) == 1
        assert oggetti.quante(db, db.get(Npc, m["fabbro"]), m["spada"]) == 0
    _ok(client.post(f"{E}/scambi/{sid}/annulla", headers=master))
    # un PG non dà dal catalogo, nemmeno se glielo si chiede
    a_un_pg = {"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": ERIC},
               "voci": [{"lato": "chiedi", "oggetto_id": m["spada"], "quantita": 1, "dal_catalogo": True}]}
    assert client.post(O, headers=master, json=a_un_pg).status_code == 422
