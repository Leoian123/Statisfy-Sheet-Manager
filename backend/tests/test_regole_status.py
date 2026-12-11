"""Regole di docs/migrazione/REGOLE/status.md che non avevano un test: uno status non è un'etichetta (D4), una variante
di uno status si ha solo con un derivato (D4), il danno di uno status non si restituisce togliendolo (D70), il legame
permanente del famiglio è uno status applicato quando la relazione nasce (D123, D344)."""
import pytest
from sqlalchemy import select

from app import rules
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, CreaturaIstanza, StatusIstanza, Voce
from test_d344_d350 import lega, specie
from test_missioni import ERIC
from test_status import sid
from test_status_istanze import dai, passa, scheda

A = "/api/abilita"
S = "/api/status"


def _morso(**kw) -> dict:
    return M(EFF("danno", F("fissa", tipo="fisico", min=1)), tipo="skill", mp=0, tiro_colpire=False, **kw)


def test_a_status_is_not_a_label(client, master):
    """Un'etichetta descrive un'abilità ed è una voce di tipo etichetta (o una sfera, o un dio); uno status non lo
    è: indicato per id come etichetta è rifiutato, e il suo nome scritto come etichetta è un'altra voce."""
    veleno = sid("Veleno")
    r = client.post(A, json={"tipo": "skill", "nome": "Morso", "mech": _morso(etichette=[f"voce:{veleno}"])}, headers=master)
    assert r.status_code == 422 and "etichetta" in r.json()["detail"]
    r = client.post(A, json={"tipo": "skill", "nome": "Morso", "mech": _morso(etichette=["Veleno"])}, headers=master)
    assert r.status_code == 201, r.text
    with SessionLocal() as db:
        [etichetta] = db.scalar(select(Abilita.mech).where(Abilita.voce_id == r.json()["id"]))["etichette"]
        vid = int(str(etichetta).removeprefix("voce:"))
        assert vid != veleno and db.get(Voce, vid).tipo == "etichetta"


def test_a_variant_of_a_status_is_only_a_derivative(client, master):
    """Dentro l'applicazione di un'abilità non si cambia lo status (righe, comportamenti): si indica, con durata,
    stack e intensità. Per un Veleno diverso si crea un derivato, e lo si applica per id."""
    m = M(EFF("status_applica", status="Veleno", turni=2, valore=5), tipo="skill", mp=0, tiro_colpire=False)
    for campo, valore in (("modificatori", [{"tipo": "somma", "valore": 3}]), ("flags", ["stordito"])):
        alterata = {**m, "effetti": [dict(m["effetti"][0])]}
        az = alterata["effetti"][0]["azione"] = dict(m["effetti"][0]["azione"])
        az["applicazione"] = {**az["applicazione"], campo: valore}
        r = client.post(A, json={"tipo": "skill", "nome": f"Morso {campo}", "mech": alterata}, headers=master)
        assert r.status_code == 422 and "non ammesso" in r.json()["detail"], campo
    r = client.post(S, json={"nome": "Veleno forte", "parent_id": sid("Veleno")}, headers=master)
    assert r.status_code == 201, r.text
    forte = r.json()["id"]
    m2 = M(EFF("status_applica", status=f"voce:{forte}", turni=2, valore=5), tipo="skill", mp=0, tiro_colpire=False)
    assert client.post(A, json={"tipo": "skill", "nome": "Morso forte", "mech": m2}, headers=master).status_code == 201


def test_the_damage_of_a_status_is_not_given_back_when_it_is_removed(client, master):
    valore, secondi = 10, 12
    prima = scheda(client, master)["resources"]["hp"]
    dai(client, master, "Veleno", valore=valore, durata_s=60)
    passa(client, master, secondi, contesto="turno")  # nel contesto del turno nessuna rigenerazione: solo gli scatti
    perso = valore * (secondi // rules.turno_secondi())
    assert scheda(client, master)["resources"]["hp"] == pytest.approx(prima - perso, abs=1)
    ist = next(s["id"] for s in scheda(client, master)["status"] if s["nome"] == "Veleno")
    assert client.delete(f"{S}/istanze/{ist}", headers=master).status_code == 200
    c = scheda(client, master)
    assert not [s for s in c["status"] if s["nome"] == "Veleno"]
    assert c["resources"]["hp"] == pytest.approx(prima - perso, abs=1)


def test_the_permanent_bond_of_a_familiar_is_a_status_applied_when_the_relation_is_born(client, master):
    r = lega(client, master, specie_id=specie(client, master), nome="Zanna")
    with SessionLocal() as db:
        [ist] = db.scalars(select(StatusIstanza).where(StatusIstanza.creatura_id == r["id"])).all()
        assert db.get(Voce, ist.status_id).nome == "Legame permanente"
        assert ist.durata_s is None and ist.usata_da_pg_id == ERIC
        [e] = [x for x in r["esemplari"] if x["id"] == r["id"]]
        assert e["legame_id"] == ist.id
        assert db.get(CreaturaIstanza, r["id"]) is not None
