"""Regole di docs/migrazione/REGOLE/tempo_e_durate.md che non avevano un test: il tempo non passa da solo (D15) e la
definizione di uno status può suggerire la durata «finché l'origine lo mantiene» (D124)."""
import time

from test_passo8 import derivata
from test_status import sid
from test_status_istanze import dai, scheda

S = "/api/status"


def _ora(client, h) -> int:
    r = client.get("/api/tempo/orologio", headers=h)
    assert r.status_code == 200, r.text
    return r.json()["ora_gioco"]


def test_time_does_not_pass_by_itself(client, master):
    """Niente timer né ora reale: passano secondi veri, ma l'orologio, le durate degli status e le risorse (una
    rigenerazione a metà) restano dove sono finché nessuno fa passare il tempo."""
    dai(client, master, "Veleno", valore=10, durata_s=60)
    ora, c = _ora(client, master), scheda(client, master)
    durate = [(s["id"], s["durata_s"]) for s in c["status"]]
    assert c["resources"]["hp"] < derivata(c, "hp")["value"]  # qualcosa da rigenerare c'è
    time.sleep(1.5)
    for _ in range(3):  # richieste qualsiasi, che non fanno passare il tempo
        scheda(client, master)
        client.get("/api/characters", headers=master)
    dopo = scheda(client, master)
    assert _ora(client, master) == ora
    assert [(s["id"], s["durata_s"]) for s in dopo["status"]] == durate
    assert dopo["resources"] == c["resources"]


def test_a_definition_can_suggest_while_the_origin_maintains_it(client, master):
    r = client.post(S, json={"nome": "Aura del santuario", "polarita": "buono", "durata_suggerita_origine": True},
                    headers=master)
    assert r.status_code == 201, r.text
    aura = r.json()["id"]
    r = client.post(S, json={"nome": "Aura minore", "parent_id": aura}, headers=master)
    assert r.status_code == 201, r.text
    minore = r.json()["id"]
    defs = {s["id"]: s for s in client.get(S, headers=master).json()["status"]}
    assert defs[aura]["durata_suggerita_origine"] is True
    assert defs[minore]["durata_suggerita_origine"] is True       # un derivato lo eredita
    assert defs[sid("Veleno")]["durata_suggerita_origine"] is False
    # e si toglie: il suggerimento torna ai secondi (o al perenne)
    r = client.patch(f"{S}/{aura}", json={"durata_suggerita_origine": False, "durata_suggerita_s": 60}, headers=master)
    assert r.status_code == 200, r.text
    defs = {s["id"]: s for s in client.get(S, headers=master).json()["status"]}
    assert (defs[aura]["durata_suggerita_origine"], defs[aura]["durata_suggerita_s"]) == (False, 60)
