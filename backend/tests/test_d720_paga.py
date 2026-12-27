"""Pagare chi aiuta in un lavoro (D656, D720; app/paga_lavoro.py)."""
import pytest

from app import guadagno, lavoro as LV, oggetti, portatore as PT, scambi, valute
from app.db import SessionLocal
from app.models import Character, Lavoro, Movimento, User
from test_lavoro import LAV, banco, caso, fa  # noqa: F401
from test_oggetti_a import dai as dai_oggetto
from test_passo8 import pg_id


@pytest.fixture
def aiuto(client, master, banco):  # noqa: F811
    """Kelvin apre il lavoro ed Eric ne fa un pezzo; Kelvin ha monete in borsa."""
    class A:
        eric = pg_id(client, master, "Eric")

        def __init__(self):
            with SessionLocal() as db:
                self.moneta = next(v.oggetto_id for v in valute.valute(db) if v.valore == 1)
            dai_oggetto(client, master, self.moneta, "pg", banco.pid, 500)
            self.pezzo = banco.pezzo(difficolta=40)
            self.lav = banco.apri(banco.progetto(self.pezzo))["id"]
            banco.comincia(self.lav, self.pezzo, altro={"tipo": "pg", "id": self.eric})

        def monete(self, pid) -> float:
            with SessionLocal() as db:
                return float(valute.ricchezza(db, db.get(Character, pid)).valute or 0)

        def paga(self, importo, atteso=200, a="eric", h=None, **campi):
            chi = {"tipo": "pg", "id": self.eric} if a == "eric" else a
            return banco.azione(self.lav, "paga", atteso, h=h, a=chi, importo=importo, **campi)
    return A()


def costo_di(lavoro_id) -> float:
    with SessionLocal() as db:
        return LV.costo(db, db.get(Lavoro, lavoro_id))


def test_the_coins_really_move_and_enter_the_cost(banco, aiuto):  # noqa: F811
    k, e, prima = aiuto.monete(banco.pid), aiuto.monete(aiuto.eric), costo_di(aiuto.lav)
    r = aiuto.paga(30)["lavoro"]
    assert (aiuto.monete(banco.pid), aiuto.monete(aiuto.eric)) == (k - 30, e + 30)
    assert r["pagato"] == 30 and costo_di(aiuto.lav) == prima + 30
    assert [(p["a"]["id"], p["quanto"]) for p in r["pagamenti"]] == [(aiuto.eric, 30)] and [x["id"] for x in r["aiutanti"]] == [aiuto.eric]
    aiuto.paga(10)
    assert costo_di(aiuto.lav) == prima + 40


def test_someone_outside_the_game_is_paid_too_and_the_coins_are_not_materials(banco, aiuto):  # noqa: F811
    k, prima = aiuto.monete(banco.pid), costo_di(aiuto.lav)
    r = aiuto.paga(5, a=None)["lavoro"]
    assert aiuto.monete(banco.pid) == k - 5 and costo_di(aiuto.lav) == prima + 5 and r["pagamenti"][0]["a"] is None
    with SessionLocal() as db:
        assert aiuto.moneta not in {m.oggetto_id for m in LV._usciti(db, db.get(Lavoro, aiuto.lav))}


def test_only_who_helped_is_paid_and_only_with_enough_coins(client, master, banco, aiuto):  # noqa: F811
    altro = pg_id(client, master, "Corax")
    assert "non ha lavorato" in aiuto.paga(5, 422, a={"tipo": "pg", "id": altro})["detail"]
    k = aiuto.monete(banco.pid)
    assert "non ha abbastanza" in aiuto.paga(k + 1000, 422)["detail"]
    assert aiuto.monete(banco.pid) == k
    aiuto.paga(0, 422)


def test_the_work_is_born_with_the_wage_in_its_cost_and_the_wage_stays_if_it_fails(client, master, banco, aiuto, caso):  # noqa: F811
    aiuto.paga(30)
    atteso = costo_di(aiuto.lav)
    caso(0.99)
    banco.passa(aiuto.lav, aiuto.pezzo, stop=1, modo="riposa")
    banco.azione(aiuto.lav, "finisci")
    r = banco.azione(aiuto.lav, "concludi")["lavoro"]
    assert r["stato"] == "concluso" and r["costo"] == atteso and r["aiutanti"] is None and banco.ha(r["opera_id"]) == 1
    with SessionLocal() as db:
        k = db.get(Character, banco.pid)
        assert guadagno.costi_di(db, k.portatore_id)[r["opera_id"]].medio == atteso and guadagno.differenze(db) == []
        s = db.query(Movimento).filter(Movimento.lavoro_id == aiuto.lav, Movimento.scambio_id.is_not(None)).first().scambio_id
        assert "ormai chiuso" in scambi.annullabile(db, db.query(User).filter_by(role="master").first(), db.get(scambi.Scambio, s)).motivo
    assert "chiuso" in aiuto.paga(5, 422)["detail"]


def test_an_undone_payment_does_not_count(client, master, banco, aiuto):  # noqa: F811
    prima = costo_di(aiuto.lav)
    s = aiuto.paga(30)["lavoro"]["pagamenti"][0]["scambio_id"]
    k = aiuto.monete(banco.pid)
    r = client.post(f"/api/economia/scambi/{s}/annulla", headers=master)
    assert r.status_code == 200, r.text
    assert aiuto.monete(banco.pid) == k + 30 and costo_di(aiuto.lav) == prima
    assert fa(client, master, "get", f"{LAV}/{aiuto.lav}")["pagamenti"] == []


def test_the_change_that_is_missing_is_confirmed_by_who_pays(banco, aiuto, client, master):  # noqa: F811
    with SessionLocal() as db:
        grande = max((v for v in valute.valute(db) if v.valore > 1), key=lambda v: v.valore, default=None)
        if grande is None:
            pytest.skip("nessuna moneta più grande di una corona")
        for x in (banco.pid, aiuto.eric):
            p = db.get(Character, x)
            for v in valute.valute(db):
                if (n := oggetti.quante(db, p, v.oggetto_id)):
                    oggetti.togli_quantita(db, p, v.oggetto_id, n, causa=valute.registro.Causa("master"))
        db.commit()
    dai_oggetto(client, master, grande.oggetto_id, "pg", banco.pid, 1)
    assert "resto" in aiuto.paga(1, 409)["detail"] and aiuto.monete(aiuto.eric) == 0
    prima = costo_di(aiuto.lav)
    aiuto.paga(1, resto_mancante_accettato=True)
    assert aiuto.monete(banco.pid) == 0 and costo_di(aiuto.lav) == prima + float(grande.valore)


def test_the_player_who_opened_it_pays_and_the_helper_does_not(client, p1, p2, banco, aiuto):  # noqa: F811
    with SessionLocal() as db:
        di = {c.id: c.owner_id for c in db.query(Character)}
    nomi = {client.get("/api/auth/me", headers=h).json()["id"]: h for h in (p1, p2)}
    kelvin, eric = nomi[di[banco.pid]], nomi[di[aiuto.eric]]
    aiuto.paga(3, h=kelvin)
    visto = fa(client, kelvin, "get", f"{LAV}/{aiuto.lav}")
    assert visto["pagato"] == 3 and visto["costo"] is None
    suo = fa(client, eric, "get", f"{LAV}/{aiuto.lav}")
    assert suo["pagamenti"] == [] and suo["aiutanti"] is None
    aiuto.paga(3, 403, h=eric)
