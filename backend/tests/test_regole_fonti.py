"""Regole di docs/migrazione/REGOLE/fonti_e_concessioni.md che non avevano un test: il Master toglie a mano ciò che
non è vincolato (D80, D136) e le abilità di «Re dei Giochi» sono vincolate al titolo (D87, D113)."""
import pytest

from test_passo7b import nuova, scheda
from test_passo8 import nuovo_status
from test_passo9 import dai as dai_titolo, re_dei_giochi, titolo, togli_titolo

A = "/api/abilita"
S = "/api/status"
pytestmark = pytest.mark.usefixtures("senza_esempi")


def test_the_master_removes_by_hand_whatever_is_not_bound(client, master):
    """D80, D136: ciò che una fonte ha consegnato (non vincolato) è del personaggio, e il Master lo toglie a mano come
    ciò che ha dato lui; ciò che è vincolato si perde solo togliendo la fonte."""
    spada = nuova(client, master, "skill", "Spada")
    occhio = nuova(client, master, "passiva", "Occhio esperto")
    sigillo = nuovo_status(client, master, "Sigillo del maestro", [])["id"]
    tid = titolo(client, master, "Maestro d'armi", concessioni=[
        {"oggetto_id": spada, "vincolata": False, "parametri": {"grado": 3}},
        {"oggetto_id": sigillo, "vincolata": False, "parametri": {"durata_s": 600}},
        {"oggetto_id": occhio, "vincolata": True}])["id"]
    c = dai_titolo(client, master, 1, tid)["character"]
    [sp] = [a for a in c["abilita"] if a["abilita_id"] == spada]
    [oc] = [a for a in c["abilita"] if a["abilita_id"] == occhio]
    [st] = [s for s in c["status"] if s["status_id"] == sigillo]
    assert sp["concessione_id"] is None and oc["concessione_id"] is not None and st["id"] is not None
    # vincolata: non si toglie da qui
    r = client.delete(f"{A}/istanze/{oc['id']}", headers=master)
    assert r.status_code == 409 and "Maestro d'armi" in r.json()["detail"]
    # consegnate: il Master le toglie a mano, anche se il titolo resta
    assert client.delete(f"{A}/istanze/{sp['id']}", headers=master).status_code == 200
    assert client.delete(f"{S}/istanze/{st['id']}", headers=master).status_code == 200
    c = scheda(client, master, 1)
    assert not [a for a in c["abilita"] if a["abilita_id"] == spada]
    assert not [s for s in c["status"] if s["status_id"] == sigillo]
    assert [a["id"] for a in c["abilita"] if a["abilita_id"] == occhio] == [oc["id"]]
    # e toglie la fonte stessa: con lei se ne va ciò che era vincolato
    c = togli_titolo(client, master, 1, tid)["character"]
    assert not [a for a in c["abilita"] if a["abilita_id"] == occhio]
    # un'abilità data a mano si toglie a mano
    lancia = nuova(client, master, "skill", "Lancia")
    r = client.post(f"{A}/portatori/pg/1", json={"abilita_id": lancia}, headers=master)
    assert r.status_code == 201
    assert client.delete(f"{A}/istanze/{r.json()['id']}", headers=master).status_code == 200


def test_the_abilities_of_re_dei_giochi_are_bound_to_the_title(client, master):
    """D87, D113: la passiva «Re dei Giochi» e l'attiva «All In» il personaggio le ha finché ha il titolo; non si
    tolgono a mano, e si perdono con lui."""
    t = re_dei_giochi(client, master)
    assert len(t["concessioni"]) == 2 and all(c["vincolata"] for c in t["concessioni"])
    concesse = {c["oggetto_id"] for c in t["concessioni"]}
    c = dai_titolo(client, master, 1, t["id"])["character"]
    sue = [a for a in c["abilita"] if a["abilita_id"] in concesse]
    assert sorted((a["nome"], a["tipo"]) for a in sue) == [("All In", "attiva"), ("Re dei Giochi", "passiva")]
    assert all(a["concessione_id"] is not None and a["concessa_da"]["vincolata"] for a in sue)
    for a in sue:
        r = client.delete(f"{A}/istanze/{a['id']}", headers=master)
        assert r.status_code == 409 and "Re dei Giochi" in r.json()["detail"]
    c = togli_titolo(client, master, 1, t["id"])["character"]
    assert not [a for a in c["abilita"] if a["abilita_id"] in concesse]
