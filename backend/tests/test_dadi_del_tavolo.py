"""La regola «Dadi del tavolo» (`dadi_del_tavolo`, app/regole.py; revisione 0079): se i giocatori possono dare i propri
tiri. Il Master li può dare sempre; ogni tiro dato a mano resta segnato nel registro."""
import pytest
from conftest import dai_abilita, login

from app import regole
from app.db import SessionLocal
from app.mech_templates import TEMPLATES

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _gesto(iid: int, tiri: dict | None = None) -> dict:
    return {"chi": {"tipo": "pg", "id": 1}, "abilita": f"ist:{iid}", "modo": "applica",
            "bersagli": [{"tipo": "voce", "nome": "Golem", "difesa": 0, "lato": "nemico"}],
            **({"tiri": tiri} if tiri is not None else {})}


def _regola(client, master, valore):
    return client.put(f"/api/regole/{regole.DADI_DEL_TAVOLO}", json={"valore": valore}, headers=master)


def test_seed_is_yes_and_the_rule_is_yes_or_no(client, master):
    with SessionLocal() as db:
        assert regole.dadi_del_tavolo(db) is True
    voce = next(r for r in client.get("/api/regole", headers=master).json()["regole"]
                if r["chiave"] == regole.DADI_DEL_TAVOLO)
    assert voce["si_no"] is True and voce["valore"] == 1
    assert _regola(client, master, 0.5).status_code == 422  # sì o no, niente in mezzo
    assert _regola(client, master, 2).status_code == 422
    r = _regola(client, master, 0)
    assert r.status_code == 200, r.text  # 0 è ammesso dal vincolo della tabella (revisione 0079)
    assert r.json()["regola"]["chiave"] == regole.DADI_DEL_TAVOLO and r.json()["regola"]["valore"] == 0  # D419


def test_player_rolls_when_allowed_and_they_are_marked(client, master):
    iid = dai_abilita(client, master, 1, "Dardo", TPL[1], grado=3)["istanza_id"]
    p1 = login(client, "giocatore1")  # Kelvin (id 1)
    assert client.get("/api/gesto/entita", headers=p1).json()["tiri_a_mano"] is True
    r = client.post("/api/gesto", json=_gesto(iid, {"colpo:bersaglio": 1}), headers=p1)
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["tiri_a_mano"] == ["colpo:bersaglio"]
    assert any(e.startswith("Tiri dati a mano:") for e in out["eventi"])
    assert not any("colpo:" in e for e in out["eventi"])  # nel registro il nome del tiro, mai la chiave
    log = client.get("/api/characters/1", headers=master).json()["combat"]["log"]
    assert any("Tiri dati a mano" in line for line in log)  # anche il registro della plancia


def test_when_the_master_says_no_only_the_master_gives_rolls(client, master):
    iid = dai_abilita(client, master, 1, "Dardo", TPL[1], grado=3)["istanza_id"]
    assert _regola(client, master, 0).status_code == 200
    p1 = login(client, "giocatore1")
    assert client.get("/api/gesto/entita", headers=p1).json()["tiri_a_mano"] is False
    assert client.get("/api/gesto/entita", headers=master).json()["tiri_a_mano"] is True
    # il gesto e «Usa abilità» della plancia: rifiutati con i tiri, senza nessuna scrittura
    mp0 = client.get("/api/characters/1", headers=master).json()["resources"]["mp"]
    r = client.post("/api/gesto", json=_gesto(iid, {"colpo:bersaglio": 1}), headers=p1)
    assert r.status_code == 403 and "server" in r.json()["detail"], r.text
    r = client.post("/api/characters/1/abilita", headers=p1, json={
        "istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem", "difesa": 0}, "tiri": {"colpo:bersaglio": 1}})
    assert r.status_code == 403, r.text
    assert client.get("/api/characters/1", headers=master).json()["resources"]["mp"] == mp0
    # senza tiri il giocatore agisce: li fa il server, e niente è segnato come dato a mano
    r = client.post("/api/gesto", json=_gesto(iid), headers=p1)
    assert r.status_code == 200, r.text
    assert r.json()["tiri_a_mano"] == [] and not any("a mano" in e for e in r.json()["eventi"])
    # il Master dà i tiri anche con la regola a «no» (un'altra abilità: il Dardo è in ricarica)
    altro = dai_abilita(client, master, 1, "Dardo bis", TPL[1], grado=3)["istanza_id"]
    r = client.post("/api/gesto", json=_gesto(altro, {"colpo:bersaglio": 1}), headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["tiri_a_mano"] == ["colpo:bersaglio"]


def test_combat_action_refuses_player_rolls_when_no(client, master):
    assert _regola(client, master, 0).status_code == 200
    body = {"pg_ids": [1], "creature": [{"name": "Lupo", "count": 1, "level": 1}], "tiri": {"ini:p1": 20}}
    sc = client.post("/api/scontri", json=body, headers=master).json()
    p1 = login(client, "giocatore1")
    view = client.get("/api/scontri/attivo", headers=p1).json()["scontro"]
    assert view["tiri_a_mano"] is False
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=p1, json={
        "version": sc["version"], "attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "tiri": {"x": 1}})
    assert r.status_code == 403, r.text
    assert client.get("/api/scontri/attivo", headers=master).json()["scontro"]["tiri_a_mano"] is True
