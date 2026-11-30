"""D225: le rettifiche dirette sono solo del Master, senza regole in mezzo, e scritte nel registro come rettifica del
Master (`POST /api/rettifiche`). Sulla plancia non ci sono «Danno», «Cura» e «Spendi»."""
from conftest import rettifica

from app import risorse
from app.db import SessionLocal
from app.models import Npc


def test_a_correction_is_the_masters_and_ignores_shields(client, master):
    r = client.post("/api/status/portatori/pg/1", json={"status": "Scudo", "valore": 50, "durata_s": 60}, headers=master)
    assert r.status_code == 201, r.text
    out = rettifica(client, master, 1, "HP", 100)
    c = out["character"]
    assert (out["prima"], out["dopo"]) == (2410, 100) and c["resources"]["hp"] == 100
    assert next(s for s in c["status"] if s["nome"] == "Scudo")["valore"] == 50  # nessuno scudo in mezzo
    assert c["combat"]["log"][-1].endswith("Rettifica del Master: HP 2.410 → 100.")
    # vale per ogni portatore: un PNG con la risorsa
    with SessionLocal() as db:
        n = Npc(name="Oste", level=3)
        db.add(n)
        db.flush()
        risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=40)
        db.commit()
        npc = n.id
    out = rettifica(client, master, npc, "HP", 10, tipo="npc")
    assert (out["prima"], out["dopo"]) == (40, 10) and "character" not in out


def test_the_player_cannot_change_his_resources_by_hand(client, master, p1):
    rettifica(client, p1, 1, "HP", 1, atteso=403)
    assert client.patch("/api/characters/1", json={"resources": {"hp": 1}}, headers=p1).status_code == 403
    for corpo in ({"type": "damage", "amount": 5}, {"type": "heal", "amount": 5}, {"type": "spend_mp", "amount": 5}):
        assert client.post("/api/characters/1/combat/action", json=corpo, headers=p1).status_code in (404, 405)
    assert client.get("/api/characters/1", headers=p1).json()["resources"]["hp"] == 2410
