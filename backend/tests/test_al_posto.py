"""D683: un'opera vale come la sua base, se chi la dà la sceglie (app/al_posto.py; REGOLE/oggetti.md).

Kelvin (giocatore1) chiede, Eric (giocatore2) o il fabbro (Master) dà. Il registro e le borse li confronta `conftest`
dopo ogni test."""
import pytest
from sqlalchemy import select

from app import al_posto, guadagno, oggetti, opere, qualita as QU, registro
from app.db import SessionLocal
from app.models import Character, Movimento, Npc, OggettoIstanza, Ticket
from test_scambi import ERIC, KELVIN, MASTER, O, _compra, _ok, _porta, mondo  # noqa: F401
from test_scadenze import PG, PNG, SETTIMANA, _crea, _decidi, _passa, _registra

E = "/api/economia"


def _pg(db, i):
    return db.get(Character, i)


@pytest.fixture
def m(mondo):  # noqa: F811
    """Eric ha due spade comuni e un'opera nata da quella (Eccelso, vale 300); il fabbro un'opera che vale come la base."""
    with SessionLocal() as db:
        scala = {q["nome"]: q["id"] for q in QU.definizioni(db)}
        out = dict(mondo)
        for chiave, chi, valore in (("lama", _pg(db, ERIC), 300), ("pari", db.get(Npc, mondo["fabbro"]), 50)):
            o = opere.crea(db, mondo["spada"], f"Opera {chiave}", campi={"valore": valore},
                           promesse=[{"promessa": "Taglia meglio", "qualita_id": scala["Eccelso"]}])
            out[chiave] = o.voce_id
            out[f"{chiave}_ist"] = oggetti.dai(db, chi, o.voce_id, causa=MASTER)[0].id
        _porta(db, _pg(db, ERIC), mondo["spada"], 2)
        _porta(db, _pg(db, KELVIN), mondo["spada"], 0)
        db.commit()
    return out


def _chiede(client, p1, m, n=1, **altro) -> dict:
    return _ok(client.post(O, headers=p1, json={"da": PG(KELVIN), "a": PG(ERIC), "voci": [
        {"lato": "chiedi", "oggetto_id": m["spada"], "quantita": n}], **altro}), 201)


def _copia(o: dict, istanza_id: int, n: int = 1) -> dict:
    return {"voce_id": next(v["id"] for v in o["voci"] if v["lato"] == "chiedi"), "istanza_id": istanza_id, "quantita": n}


def _accetta(client, chi, o: dict, atteso=200, **corpo) -> dict:
    return _ok(client.post(f"{O}/{o['id']}", headers=chi, json={"esito": "accetta", **corpo}), atteso)


def _ha(p, *oggetti_id) -> list[int]:
    with SessionLocal() as db:
        chi = _pg(db, p) if p in (KELVIN, ERIC) else db.get(Npc, p)
        return [oggetti.quante(db, chi, x) for x in oggetti_id]


def _porta_eric(m, n: int) -> None:
    with SessionLocal() as db:
        _porta(db, _pg(db, ERIC), m["spada"], n)
        db.commit()


def test_without_a_choice_only_ordinary_copies_go(client, p1, p2, m):
    o = _chiede(client, p1, m, 2)
    _accetta(client, p2, o)
    assert _ha(KELVIN, m["spada"], m["lama"]) == [2, 0] and _ha(ERIC, m["spada"], m["lama"]) == [0, 1]
    # finite le comuni l'opera non parte da sola, e il messaggio dice a chi la dà che può sceglierla
    o = _chiede(client, p1, m)
    r = client.post(f"{O}/{o['id']}", headers=p2, json={"esito": "accetta"})
    assert r.status_code == 422 and "opera nata da" in r.text and "sceglie" in r.text
    assert _ha(ERIC, m["lama"]) == [1]


def test_the_giver_sees_the_works_and_the_asker_does_not(client, p1, p2, m):
    o = _chiede(client, p1, m)
    sua = next(x for x in _ok(client.get(f"{O}?pg_id={ERIC}", headers=p2)) if x["id"] == o["id"])["voci"][0]
    assert sua["comuni"] == 2 and [(x["istanza_id"], x["nome"], x["qualita"], x["valore"]) for x in sua["opere"]] == \
        [(m["lama_ist"], "Opera lama", "Eccelso", 300)]
    assert (o["voci"][0]["opere"], o["voci"][0]["comuni"]) == ([], None)


def test_a_chosen_work_goes_with_its_own_value(client, p1, p2, m):
    o = _chiede(client, p1, m, 2)
    fatto = _accetta(client, p2, o, copie=[_copia(o, m["lama_ist"])])  # una scelta, l'altra comune
    assert _ha(KELVIN, m["spada"], m["lama"]) == [1, 1] and _ha(ERIC, m["spada"], m["lama"]) == [1, 0]
    assert [(x["nome"], x["qualita"], x["quantita"]) for x in fatto["voci"][0]["date_al_posto"]] == [("Opera lama", "Eccelso", 1)]
    vista = next(x for x in _ok(client.get(f"{O}?pg_id={KELVIN}", headers=p1)) if x["id"] == o["id"])
    assert vista["voci"][0]["date_al_posto"][0]["nome"] == "Opera lama"  # anche chi l'ha chiesta legge che cosa ha avuto
    with SessionLocal() as db:
        mm = {x.oggetto_id: x for x in db.scalars(select(Movimento).where(Movimento.offerta_id == o["id"]))}
        assert {k: (x.quantita, x.valore) for k, x in mm.items()} == {m["spada"]: (1, 50), m["lama"]: (1, 300)}
        assert registro.squilibri(db) == []


def test_a_wrong_foreign_or_insufficient_choice_is_refused(client, master, p1, p2, m):
    with SessionLocal() as db:
        altro = oggetti.crea(db, "Scudo di prova al posto").voce_id
        scudo = oggetti.dai(db, _pg(db, ERIC), altro, causa=MASTER)[0].id
        db.commit()
    prima = _ha(ERIC, m["spada"], m["lama"], altro)
    o = _chiede(client, p1, m)
    casi = [([_copia(o, scudo)], "né un'opera nata"),  # un altro oggetto
            ([_copia(o, m["pari_ist"])], "non è di"),  # di un altro
            ([_copia(o, m["lama_ist"], 2)], "la pila ha"),  # più di quante ce ne sono
            ([_copia(o, m["lama_ist"]), _copia(o, m["lama_ist"])], "due volte"),
            ([{**_copia(o, m["lama_ist"]), "voce_id": 999_999}], "si scelgono solo")]
    for copie, testo in casi:
        r = client.post(f"{O}/{o['id']}", headers=p2, json={"esito": "accetta", "copie": copie})
        assert r.status_code == 422 and testo in r.text, r.text
    with SessionLocal() as db:  # la spada comune scelta insieme all'opera: due per una chiesta
        comune = oggetti.copie_di(db, _pg(db, ERIC), m["spada"])[0].id
    r = client.post(f"{O}/{o['id']}", headers=p2, json={"esito": "accetta",
                                                          "copie": [_copia(o, m["lama_ist"]), _copia(o, comune)]})
    assert r.status_code == 422 and "ne servono 1" in r.text
    # scelta l'opera, le comuni non bastano per il resto
    _porta_eric(m, 0)
    tre = _chiede(client, p1, m, 2)
    r = client.post(f"{O}/{tre['id']}", headers=p2, json={"esito": "accetta", "copie": [_copia(tre, m["lama_ist"])]})
    assert r.status_code == 422
    _porta_eric(m, prima[0])
    assert _ha(ERIC, m["spada"], m["lama"], altro) == prima and _ha(KELVIN, m["spada"], m["lama"]) == [0, 0]


def test_a_choice_can_name_an_ordinary_copy(client, p1, p2, m):
    """Le copie scelte e quelle di riempimento possono venire dalla stessa pila o da copie diverse: nessuna conta due volte."""
    with SessionLocal() as db:
        ultima = oggetti.copie_di(db, _pg(db, ERIC), m["spada"])[-1].id
        n = db.get(OggettoIstanza, ultima).quantita
    o = _chiede(client, p1, m, 2)
    _accetta(client, p2, o, copie=[_copia(o, ultima)])
    assert n >= 1 and _ha(KELVIN, m["spada"]) == [2] and _ha(ERIC, m["spada"], m["lama"]) == [0, 1]


def test_what_the_offer_gives_cannot_be_chosen_back(client, p1, p2, m):
    """Chi offre dà un'opera e chiede la base: chi accetta non la restituisce come se fosse sua."""
    with SessionLocal() as db:
        k = oggetti.sposta(db, m["pari_ist"], _pg(db, KELVIN), causa=MASTER).id
        db.commit()
    o = _ok(client.post(O, headers=p1, json={"da": PG(KELVIN), "a": PG(ERIC), "voci": [
        {"lato": "dai", "oggetto_id": m["pari"], "quantita": 1},
        {"lato": "chiedi", "oggetto_id": m["spada"], "quantita": 1}]}), 201)
    assert o["voci"][0]["qualita"] == "Eccelso"  # chi riceve legge che cosa gli si offre
    r = client.post(f"{O}/{o['id']}", headers=p2, json={"esito": "accetta", "copie": [_copia(o, k)]})
    assert r.status_code == 422 and "non è di" in r.text


def _al_prezzo(client, master, m) -> dict:
    return _ok(client.post(O, headers=master, json=_compra(m)), 201)  # Kelvin non conosce il fabbro: offre il Master per lui


def test_at_the_price_the_work_is_paid_for_what_it_is(client, master, p1, m):
    o = _al_prezzo(client, master, m)
    copie = [_copia(o, m["pari_ist"])]
    an = _ok(client.post(f"{O}/{o['id']}/anteprima", headers=master, json={"copie": copie}))
    assert [(v["nome"], v["qualita"]) for v in an["voci"]] == [("Opera pari", "Eccelso")] and an["si_puo"]
    # chi ha chiesto non sceglie al posto di chi dà
    assert client.post(f"{O}/{o['id']}/anteprima", headers=p1, json={"copie": copie}).status_code == 403
    _accetta(client, master, o, copie=copie, prezzo_visto=an["prezzo"])
    assert _ha(KELVIN, m["spada"], m["pari"]) == [0, 1] and _ha(m["fabbro"], m["spada"], m["pari"]) == [2, 0]
    with SessionLocal() as db:
        c = guadagno.costi_di(db, _pg(db, KELVIN).portatore_id, [m["pari"], m["spada"]])
        assert float(c[m["pari"]].totale) == pytest.approx(an["pagamento"]["dovuto"]) and m["spada"] not in c


def test_a_dearer_work_does_not_go_without_the_buyer_seeing_its_price(client, master, p1, m):
    with SessionLocal() as db:
        oggetti.modifica(db, m["pari"], valore=500)
        db.commit()
    o = _al_prezzo(client, master, m)
    copie = [_copia(o, m["pari_ist"])]
    an = _ok(client.post(f"{O}/{o['id']}/anteprima", headers=master, json={"copie": copie}))
    assert an["cambiato"] and not an["si_puo"] and an["prezzo"] > an["prezzo_visto"]
    r = client.post(f"{O}/{o['id']}", headers=master, json={"esito": "accetta", "copie": copie, "prezzo_visto": an["prezzo"]})
    assert r.status_code == 409 and "proposta con l'opera" in r.text
    assert _ha(KELVIN, m["spada"], m["pari"]) == [0, 0]
    _accetta(client, master, o)  # la spada comune, al prezzo visto, sì


def test_the_hint_reaches_only_who_decides_for_the_giver(client, master, p1, m):
    with SessionLocal() as db:
        _porta(db, db.get(Npc, m["fabbro"]), m["spada"], 0)
        db.commit()
    o = _al_prezzo(client, master, m)
    chi_da = _ok(client.post(f"{O}/{o['id']}/anteprima", headers=master, json={}))["impedisce"]
    chi_chiede = _ok(client.post(f"{O}/{o['id']}/anteprima", headers=p1, json={}))["impedisce"]
    assert "opera nata da" in chi_da[0] and len(chi_chiede) == 1 and "oper" not in chi_chiede[0]


def test_undoing_gives_the_same_work_back(client, master, m):
    o = _al_prezzo(client, master, m)
    _accetta(client, master, o, copie=[_copia(o, m["pari_ist"])])
    s = _ok(client.get(f"{E}/registro", headers=master))["scambi"][0]
    assert s["offerta_id"] == o["id"] and s["annulla"]["si_puo"]
    _ok(client.post(f"{E}/scambi/{s['id']}/annulla", headers=master))
    assert _ha(KELVIN, m["spada"], m["pari"]) == [0, 0] and _ha(m["fabbro"], m["spada"], m["pari"]) == [2, 1]


def test_the_opposite_exchange_proposes_the_work_that_went(client, master, m):
    o = _al_prezzo(client, master, m)
    _accetta(client, master, o, copie=[_copia(o, m["pari_ist"])])
    _accetta(client, master, _al_prezzo(client, master, m))  # un altro scambio nello stesso luogo: il primo non è più l'ultimo
    s = next(x for x in _ok(client.get(f"{E}/registro", headers=master))["scambi"] if x["offerta_id"] == o["id"])
    assert [(v["lato"], v["oggetto_id"], v["quantita"]) for v in s["annulla"]["contrario"]["voci"]] == [("dai", m["pari"], 1)]


def test_goods_show_the_quality_of_a_work(client, p2, m):
    voci = _ok(client.get(f"{E}/merce?tipo=pg&id={ERIC}", headers=p2))["voci"]
    assert {v["oggetto_id"]: v["qualita"] for v in voci if v["oggetto_id"] in (m["spada"], m["lama"])} == \
        {m["spada"]: None, m["lama"]: "Eccelso"}


def test_a_due_payment_takes_a_work_only_when_the_master_names_it(client, master, p1, m):
    s = _crea(client, master, testo="Fornitura", da=PNG(m["fabbro"]), a=PG(KELVIN), oggetto_id=m["spada"], quantita=3,
              ogni_s=SETTIMANA)
    _passa(client, master, SETTIMANA + 60)
    p = _registra(client, master, s["id"])["pagamento"]
    assert (p["pagato"], p["manca"]) == (0, 3) and "oper" not in p["motivo"]  # la legge anche chi incassa
    tid = p["richiesta_id"]
    with SessionLocal() as db:
        contenuto = db.get(Ticket, tid).contenuto
    r = client.post(f"/api/tickets/{tid}/decisione", headers=master, json={"esito": "accettata"})
    assert r.status_code == 422 and "opera nata da" in r.text
    assert client.get(f"{E}/arretrati/{tid}/opere", headers=p1).status_code == 403
    assert [x["istanza_id"] for x in _ok(client.get(f"{E}/arretrati/{tid}/opere", headers=master))] == [m["pari_ist"]]
    _decidi(client, master, tid, "accettata_modificata", 422,
            contenuto={**contenuto, "copie": [{"istanza_id": m["lama_ist"]}]})  # non è del fabbro
    _decidi(client, master, tid, "accettata_modificata", contenuto={**contenuto, "copie": [{"istanza_id": m["pari_ist"]}]})
    assert _ha(KELVIN, m["spada"], m["pari"]) == [2, 1] and _ha(m["fabbro"], m["spada"], m["pari"]) == [0, 0]


def test_the_shared_function_takes_the_chosen_copies_away(client, m):
    """`al_posto.togli`: la via per chi consuma un materiale (una ricetta)."""
    with SessionLocal() as db:
        e = _pg(db, ERIC)
        al_posto.togli(db, e, m["spada"], 2, [al_posto.CopiaIn(istanza_id=m["lama_ist"])], causa=MASTER)
        assert [oggetti.quante(db, e, x) for x in (m["spada"], m["lama"])] == [1, 0]
        with pytest.raises(oggetti.OggettoNonValido):
            al_posto.togli(db, e, m["spada"], 2, causa=MASTER)
        assert registro.squilibri(db) == []
        db.commit()
