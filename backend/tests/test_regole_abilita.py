"""Regole di docs/migrazione/REGOLE/abilita.md che non avevano un test: chi cresce per gradi e cicli (D2, D87) e i
cicli senza numero massimo (D2, D62)."""
import pytest

from test_d61_d73 import riapprendi
from test_passo7b import BONUS, SEMPRE, concessa_nuova, conosciute, dai, imposta, nuova
from test_passo7c import FENDENTE

API = "/api/abilita"
pytestmark = pytest.mark.usefixtures("senza_esempi")


def test_only_skills_spells_and_miracles_grow_passive_and_active_do_not(client, master):
    """D2, D87: crescono per gradi e cicli solo skill, incantesimi e miracoli. A un'abilità passiva o attiva il
    Master non dà progresso, non la riapprende e non ne chiude un ciclo."""
    for tipo in ("passiva", "attiva"):
        aid = nuova(client, master, tipo, f"Prova {tipo}", **({"mech": SEMPRE} if tipo == "passiva" else {}))
        iid = dai(client, master, aid)["id"]
        r = client.post(f"{API}/istanze/{iid}/avanza", json={"punti": 10}, headers=master)
        assert r.status_code == 422 and "maturano progresso" in r.json()["detail"], tipo
        r = client.post(f"{API}/istanze/{iid}/riapprendi", headers=master)
        assert r.status_code == 422 and "hanno cicli" in r.json()["detail"], tipo
        r = client.post(f"{API}/istanze/{iid}/specializzazioni", json=concessa_nuova(iid, BONUS), headers=master)
        assert r.status_code == 422, tipo
    # una skill, a confronto, cresce: il progresso dato si scrive sull'istanza
    spada = dai(client, master, nuova(client, master, "skill", "Spada", mech=FENDENTE))["id"]
    r = client.post(f"{API}/istanze/{spada}/avanza", json={"punti": 10}, headers=master)
    assert r.status_code == 200 and r.json()["avanzamento"]["pct"] > 0


@pytest.mark.xfail(strict=True, reason="D2, D87: abilità passive e attive non hanno grado né percentuale, ma il "
                                       "programma accetta di darle a un grado e di correggerne grado e percentuale "
                                       "(app/pg_abilita.py `dai` e `imposta` non guardano il tipo)")
def test_a_passive_or_active_ability_has_no_grade_nor_percentage(client, master):
    for tipo in ("passiva", "attiva"):
        aid = nuova(client, master, tipo, f"Senza grado {tipo}", **({"mech": SEMPRE} if tipo == "passiva" else {}))
        r = client.post(f"{API}/portatori/pg/1", json={"abilita_id": aid, "grado": 3}, headers=master)
        assert r.status_code == 422, (tipo, r.text)
        iid = dai(client, master, aid)["id"]
        assert client.patch(f"{API}/istanze/{iid}", json={"grado": 5}, headers=master).status_code == 422, tipo
        assert client.patch(f"{API}/istanze/{iid}", json={"pct": 50}, headers=master).status_code == 422, tipo


def test_cycles_repeat_without_a_maximum(client, master):
    """D2, D62: un'istanza che arriva a X chiude un ciclo; tornando ai fondamentali ne nasce un'altra, che a X ne
    chiude un altro. Nessun numero massimo: qui sei cicli di fila, e dopo l'ultimo si riapprende ancora."""
    spada = nuova(client, master, "skill", "Spada", mech=FENDENTE)
    iid = dai(client, master, spada, grado=10)["id"]
    cicli = 6
    for _ in range(cicli):
        r = client.post(f"{API}/istanze/{iid}/specializzazioni", json=concessa_nuova(iid, BONUS), headers=master)
        assert r.status_code == 201, r.text
        iid = riapprendi(client, master, iid)["id"]
        imposta(client, master, iid, grado=10)
    [nodo] = [a for a in conosciute(client, master) if a["abilita_id"] == spada]  # D100: i percorsi a X sono un nodo
    assert len(nodo["specializzazioni"]) == cicli
    assert len(nodo["percorsi"]) == cicli + 1
    # l'ultima istanza, arrivata a X, chiude il suo ciclo come le altre
    r = client.post(f"{API}/istanze/{iid}/specializzazioni", json=concessa_nuova(iid, BONUS), headers=master)
    assert r.status_code == 201, r.text
