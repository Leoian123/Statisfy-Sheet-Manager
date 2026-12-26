"""D649: chi è esente dai requisiti degli oggetti. La derivata «Quota dei requisiti» parte da 100% e la cambia un
modificatore come gli altri: portato dal personaggio vale per i suoi oggetti, portato da un oggetto solo per i propri."""

import pytest
from sqlalchemy import select

from app import modificatori as MOD
from app.db import SessionLocal
from app.models import Character
from test_oggetti_a import CAT
from test_oggetti_b import comportamenti, copia, indossa, passiva, togli, una
from test_passo7b import API as ABILITA
from test_passo7b import dai as dai_abilita
from test_passo7b import scheda
from test_passo8 import S, derivata, nuovo_status, pg_id, stat_id
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo

ETICHETTE = "/api/catalogo/etichette"


def quota(tipo="imposta", valore=0, **campi) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "requisiti", "tipo": tipo, "valore": valore, **campi}


@pytest.fixture()
def banco(client, master):
    """Il personaggio e chi gli fa gli oggetti: ognuno chiede STR e livello che lui non ha."""
    class B:
        pid = pg_id(client, master, "Kelvin")
        c = scheda(client, master, pid)
        forza, livello, str_id = c["totals"]["STR"], c["level"], stat_id(client, master, "STR")

        def oggetto(self, nome, slot="manoPrincipale", forza=None, livello=None, **campi):
            return una(client, master, nome, self.pid, slot=[[slot]], livello_richiesto=livello or self.livello + 50,
                       requisiti=[{"statistica_id": self.str_id, "valore": forza or self.forza + 100}], **campi)

        def passiva(self, nome, *mods):
            return passiva(client, master, nome, *mods)

        def ha(self, aid):
            return dai_abilita(client, master, aid, pid=self.pid)["id"]

        def copia(self, iid):
            return copia(client, master, self.pid, iid)

        def indossa(self, iid, atteso=200):
            return indossa(client, master, self.pid, iid, atteso=atteso)

        def togli(self, iid):
            return togli(client, master, self.pid, iid)

        def da(self, oid, *righe):
            return comportamenti(client, master, oid, concessioni=[{"vincolata": True, **r} for r in righe])
    return B()


def test_an_exempt_character_wears_anything_level_included(client, master, banco):
    _, spada = banco.oggetto("Spadone dei giganti")
    _, elmo = banco.oggetto("Elmo dei giganti", "testa")
    assert banco.copia(spada)["requisiti_quota"] is None and len(banco.copia(spada)["requisiti_mancanti"]) == 2
    banco.indossa(spada, atteso=422)
    banco.ha(banco.passiva("Braccia da gigante", quota()))
    for iid in (spada, elmo):
        x = banco.copia(iid)
        assert x["requisiti_mancanti"] == [] and x["requisiti_quota"] == {"valore": 0, "perche": ["Braccia da gigante = 0"]}
        banco.indossa(iid)
    assert derivata(scheda(client, master, banco.pid), "requisiti")["value"] == 0


def test_a_discount_lowers_every_requirement_and_says_who_gives_it(client, master, banco):
    giusto = (banco.forza + 1) * 5 / 4  # con lo sconto del 20% serve un punto in più di quanto ha
    oid, iid = banco.oggetto("Mazza pesante", forza=giusto, livello=banco.livello + 1)
    banco.ha(banco.passiva("Presa salda", quota("somma", -20)))
    x = banco.copia(iid)
    assert [(r["codice"], r["richiesto"], r["attuale"]) for r in x["requisiti_mancanti"]] \
        == [("STR", banco.forza + 1, banco.forza)]  # il livello, scontato, basta
    assert x["requisiti_quota"] == {"valore": 80, "perche": ["Presa salda −20"]}
    detto = banco.indossa(iid, atteso=422)["detail"]
    assert f"su {banco.forza + 1}" in detto
    client.patch(f"{CAT}/{oid}", json={"requisiti": [{"statistica_id": banco.str_id, "valore": banco.forza * 5 / 4}]}, headers=master)
    banco.indossa(iid)


def test_a_discounted_level_is_a_whole_number(client, master, banco):
    voluto = banco.livello * 2 + 1  # la metà sta fra il suo livello e il successivo
    _, iid = una(client, master, "Corona D649", banco.pid, slot=[["testa"]], livello_richiesto=voluto)
    banco.ha(banco.passiva("Erede", quota("aumenta", -50)))
    assert banco.copia(iid)["requisiti_mancanti"] == [
        {"statistica_id": None, "codice": "Livello", "richiesto": banco.livello + 1, "attuale": banco.livello}]


@pytest.mark.parametrize("quando", ["indossato", "posseduto"])
def test_a_weapon_passive_frees_only_that_weapon(client, master, banco, quando):
    """D177: ciò che un oggetto dà non conta per i suoi requisiti, tranne ciò che dice dei requisiti stessi; e non
    esenta dagli altri oggetti, né da borsa né da indossato."""
    oid, spada = banco.oggetto("Lama leggera")
    _, altra = banco.oggetto("Elmo pesante", "testa")
    banco.da(oid, {"oggetto_id": banco.passiva("Senza peso", quota()), "vale_se": quando})
    x = banco.copia(spada)
    assert x["requisiti_mancanti"] == [] and x["requisiti_quota"] == {"valore": 0, "perche": ["Senza peso = 0"]}
    banco.indossa(spada)
    assert banco.copia(altra)["requisiti_quota"] is None
    banco.indossa(altra, atteso=422)
    d = derivata(scheda(client, master, banco.pid), "requisiti")
    assert d["value"] == 100 and d["modificatori"]["scartati"][0]["motivo"] == MOD.SOLO_SUO
    banco.togli(spada)
    banco.indossa(spada)


def test_a_status_given_by_a_weapon_frees_only_that_weapon_too(client, master, banco):
    """Lo stesso se fra l'arma e la passiva c'è uno status (D81)."""
    diretto = nuovo_status(client, master, "Impugnatura D649", [quota()])["id"]
    oid, a = banco.oggetto("Ascia D649")
    banco.da(oid, {"oggetto_id": diretto, "vale_se": "posseduto"})
    ponte = nuovo_status(client, master, "Ponte D649", [])["id"]
    r = client.patch(f"{S}/{ponte}", headers=master, json={
        "concessioni": [{"oggetto_id": banco.passiva("Passiva D649", quota()), "vincolata": True}]})
    assert r.status_code == 200, r.text
    oid2, b = banco.oggetto("Scure D649", "manoSecondaria")
    banco.da(oid2, {"oggetto_id": ponte, "vale_se": "posseduto"})
    _, altra = banco.oggetto("Elmo D649", "testa")
    for iid in (a, b):
        assert banco.copia(iid)["requisiti_mancanti"] == []
        banco.indossa(iid)
    banco.indossa(altra, atteso=422)


def test_the_same_passive_from_the_character_still_counts_for_all(client, master, banco):
    """La passiva che il personaggio ha di suo vale per tutto, anche se un oggetto gliela dà già."""
    aid = banco.passiva("Doppia D649", quota())
    oid, spada = banco.oggetto("Lama doppia")
    _, altra = banco.oggetto("Elmo doppio", "testa")
    banco.da(oid, {"oggetto_id": aid, "vale_se": "posseduto"})
    banco.indossa(altra, atteso=422)
    tid = titolo(client, master, "Titolo D649", concessioni=[{"oggetto_id": aid, "vincolata": True}])["id"]
    dai_titolo(client, master, banco.pid, tid)
    banco.indossa(altra)
    banco.indossa(spada)


def test_an_exemption_for_some_items_only_goes_by_their_label(client, master, banco):
    """D477: la riga vale per gli oggetti che portano l'etichetta: con un'etichetta su un oggetto solo, per quello."""
    r = client.post(ETICHETTE, json={"nome": "Spada di famiglia"}, headers=master)
    assert r.status_code == 201, r.text
    eid = r.json()["id"]
    oid, sua = banco.oggetto("Spada del nonno")
    _, altra = banco.oggetto("Elmo del nonno", "testa")
    assert client.put(f"{ETICHETTE}/portate/{oid}", json={"etichette_ids": [eid]}, headers=master).status_code == 200
    aid = banco.passiva("Erede della spada", quota(contro_etichetta_id=eid))
    banco.ha(aid)
    banco.indossa(sua)
    banco.indossa(altra, atteso=422)
    assert banco.copia(altra)["requisiti_quota"] is None
    d = derivata(scheda(client, master, banco.pid), "requisiti")
    assert d["value"] == 100 and "Spada di famiglia" in d["modificatori"]["scartati"][0]["motivo"]
    with SessionLocal() as db:
        assert MOD.di_voci(db, [aid])[aid][0]["testo"] == "Quota dei requisiti = 0 per gli oggetti «Spada di famiglia»"


def test_losing_the_exemption_keeps_what_is_worn_until_taken_off(client, master, banco):
    _, iid = banco.oggetto("Scudo D649", "manoSecondaria")
    mia = banco.ha(banco.passiva("Per una notte", quota()))
    banco.indossa(iid)
    r = client.delete(f"{ABILITA}/istanze/{mia}", headers=master)
    assert r.status_code == 200, r.text
    x = banco.copia(iid)
    assert x["indossata"] == ["manoSecondaria"] and len(x["requisiti_mancanti"]) == 2
    banco.togli(iid)
    banco.indossa(iid, atteso=422)


def test_a_bonus_of_the_weapon_still_does_not_count_for_itself(client, master, banco):
    """D177 resta: lo sconto dell'arma conta, la Forza che l'arma dà no."""
    oid, iid = banco.oggetto("Maglio D649", forza=(banco.forza + 5) * 2, livello=1)
    comportamenti(client, master, oid, statistiche=[{"statistica_id": banco.str_id, "valore": 5, "vincolata": True,
                                                     "vale_se": "posseduto"}])
    banco.da(oid, {"oggetto_id": banco.passiva("Metà peso", quota("aumenta", -50)), "vale_se": "posseduto"})
    assert banco.copia(iid)["requisiti_mancanti"] == [
        {"statistica_id": banco.str_id, "codice": "STR", "richiesto": banco.forza + 5, "attuale": banco.forza}]


def test_without_the_derived_value_requirements_count_in_full(client, master, banco):
    from app import oggetti, rules
    _, iid = banco.oggetto("Bastone D649")
    with SessionLocal() as db:
        pg = db.scalar(select(Character).where(Character.id == banco.pid))
        oid = banco.copia(iid)["oggetto_id"]
        assert oggetti.requisiti_per(db, pg, [oid])[oid]["quota"] == 100
    vere = rules.derived_defs
    try:
        rules.derived_defs = lambda: [d for d in vere() if d.get("key") != rules.QUOTA_REQUISITI]
        assert rules.quota_requisiti({"stats": []}) == (100.0, [])
    finally:
        rules.derived_defs = vere


def test_revision_0162_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def sposta(verso, rev):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()

    def conta(q):
        with eng.connect() as c:
            return c.execute(text(q)).scalar()
    sposta("downgrade", "0160")
    sposta("upgrade", "0162")
    assert conta("SELECT count(*) FROM derivata") == 0  # senza un catalogo la porta il seme
    sposta("downgrade", "0160")
    with eng.begin() as c:
        c.execute(text("INSERT INTO derivata (chiave, nome, formato, fonte, ordine, parametri, formula) "
                       "VALUES ('precisione', 'Precisione', 'pct', '', 1, '{}', '0')"))
        c.execute(text("INSERT INTO voce (id, tipo, nome, nome_norm) VALUES (9000, 'status', 'Dono', 'dono')"))
        c.execute(text("INSERT INTO status (voce_id, polarita) VALUES (9000, 'buono')"))
    for _ in range(2):
        sposta("upgrade", "0162")
        assert conta("SELECT parametri FROM derivata WHERE chiave = 'requisiti'") == '{"base": 100}'
        with eng.begin() as c:
            c.execute(text("INSERT INTO modificatore (voce_id, bersaglio_tipo, derivata_id, tipo, valore) SELECT 9000, 'derivata', "
                           "id, 'imposta', 0 FROM derivata WHERE chiave = 'requisiti'"))
        sposta("downgrade", "0160")
        assert conta("SELECT count(*) FROM derivata") == 1 and conta("SELECT count(*) FROM modificatore") == 0
    eng.dispose()
