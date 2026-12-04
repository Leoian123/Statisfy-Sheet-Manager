"""D386 (il calendario, passo 5; revisione 0090): gli eventi concedono anche agli esemplari. Del mondo a tutti gli
esemplari vivi; di un PG o di un'organizzazione ai pet con il padrone, se il padrone ha una passiva con il
comportamento «estende ai pet». Le passive concesse contano sulle statistiche dell'esemplare; la prima volta e
l'insight valgono come per un PG."""
import pytest
from sqlalchemy import select

from app import concessioni as CN
from app import famigli as FM
from app.db import SessionLocal
from app.models import CreaturaIstanza, Insight, Statistica, Voce
from conftest import dai_abilita
from test_d344_d350 import lega, specie
from test_famigli_stalle import _affida, _stalla

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
I = "/api/inneschi"
F = "/api/famigli"
GIORNO = 86400
T0 = 100 * GIORNO  # la campagna di esempio è al giorno 100 (D269)
KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _evento(client, master, **kw):
    corpo = {"azione": "evento", "proprietario": {"tipo": "mondo"}, "testo": "Luna piena", "prossima_ora": T0 - 3600,
             "durata_s": 10 * 3600, **kw}
    return _ok(client.post(I, json=corpo, headers=master), 201)


def _concede(client, master, ev, **corpo):
    return _ok(client.put(f"{I}/{ev['id']}/concessioni", json=corpo, headers=master))


def _uno_status() -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == "status").order_by(Voce.id))


def _status(eid) -> set[int]:
    with SessionLocal() as db:
        return {s["status_id"] for s in CN.status_vincolati(db, db.get(CreaturaIstanza, eid))}


def _esemplare(eid) -> dict:
    with SessionLocal() as db:
        return FM.esemplare_out(db, db.get(CreaturaIstanza, eid), master=True)


def _vit(eid) -> float:
    return next(s["valore"] for s in _esemplare(eid)["statistiche"] if s["codice"] == "VIT")


def _pet(client, master, nome="Zanna", sp=None) -> int:
    return lega(client, master, pg=KELVIN, specie_id=sp or specie(client, master), nome=nome)["id"]


def _estende(client, master):
    r = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Branco unito", "flags": ["estende_ai_pet"]},
                        headers=master), 201)
    aid = next(x for x in r["abilita"] if x["nome"] == "Branco unito")["id"]
    _ok(client.post(f"/api/abilita/portatori/pg/{KELVIN}", json={"abilita_id": aid, "grado": 1}, headers=master), 201)


def test_un_evento_del_mondo_concede_agli_esemplari_vivi(client, master):
    st = _uno_status()
    sp = specie(client, master)
    zanna, ombra = _pet(client, master, sp=sp), _pet(client, master, "Ombra", sp=sp)
    _ok(client.patch(f"{F}/pg/{KELVIN}/{ombra}", json={"viva": False}, headers=master))
    _affida(client, master, zanna, _stalla(client, master))  # del mondo: anche in una stalla
    luna = _evento(client, master)
    _concede(client, master, luna, concessioni=[{"oggetto_id": st}])
    assert st in _status(zanna) and st not in _status(ombra)
    _ok(client.patch(f"{F}/pg/{KELVIN}/{ombra}", json={"viva": True}, headers=master))  # torna in vita: lo riceve
    assert st in _status(ombra)
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 11 * 3600}, headers=master))  # è finita
    assert st not in _status(zanna) and st not in _status(ombra)


def test_una_passiva_concessa_conta_sulle_statistiche_dell_esemplare(client, master):
    with SessionLocal() as db:
        vit = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "VIT"))
    zanna = _pet(client, master)
    prima = _vit(zanna)
    ev = _evento(client, master, testo="Marea arcana")
    _concede(client, master, ev, bonus=[{"nome": "Marea", "modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": vit, "tipo": "somma", "valore": 4}]}])
    e = _esemplare(zanna)
    [ab] = [a for a in e["abilita"] if a["da"] == "concessa"]
    assert ab["fonte"] == "Marea arcana" and _vit(zanna) == prima + 4
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 11 * 3600}, headers=master))
    assert _vit(zanna) == prima and not [a for a in _esemplare(zanna)["abilita"] if a["da"] == "concessa"]


def test_ciò_che_concede_un_evento_del_pg_arriva_al_pet_con_la_passiva(client, master):
    st = _uno_status()
    zanna = _pet(client, master)
    passiva = dai_abilita(client, master, KELVIN, "Pelo argentato", tipo="passiva")["abilita_id"]
    ev = _evento(client, master, proprietario={"tipo": "pg", "id": KELVIN}, testo="La sua festa")
    _concede(client, master, ev, concessioni=[{"oggetto_id": st}, {"oggetto_id": passiva}])
    assert st not in _status(zanna)  # senza la passiva che lo estende, solo a lui
    _estende(client, master)
    assert st in _status(zanna)
    assert [a["fonte"] for a in _esemplare(zanna)["abilita"] if a["da"] == "concessa"] == ["La sua festa"]
    stalla = _stalla(client, master)
    _affida(client, master, zanna, stalla)  # affidato non è con lui: niente
    assert st not in _status(zanna) and not [a for a in _esemplare(zanna)["abilita"] if a["da"] == "concessa"]
    _ok(client.post(f"{F}/pg/{KELVIN}/{zanna}/reclama", json={}, headers=master))
    assert st in _status(zanna) and [a for a in _esemplare(zanna)["abilita"] if a["da"] == "concessa"]


def test_l_esemplare_riceve_l_insight_come_un_pg(client, master):
    zanna = _pet(client, master)
    morso = dai_abilita(client, master, KELVIN, "Morso d'argento", tipo="skill")["abilita_id"]
    _ok(client.post(f"{F}/pg/{KELVIN}/{zanna}/abilita", json={"abilita_id": morso, "grado": 3}, headers=master), 201)
    ev = _evento(client, master, testo="Notte del branco")
    _concede(client, master, ev, concessioni=[{"oggetto_id": morso, "parametri": {"grado": 2}}])
    with SessionLocal() as db:
        ins = db.scalars(select(Insight).where(Insight.creatura_id == zanna)).all()
    assert len(ins) == 1 and ins[0].abilita_id == morso and ins[0].pg_id is None
    # la seconda volta che vale non dà più nulla (D95)
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 11 * 3600}, headers=master))
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0}, headers=master))
    with SessionLocal() as db:
        assert len(db.scalars(select(Insight).where(Insight.creatura_id == zanna)).all()) == 1
