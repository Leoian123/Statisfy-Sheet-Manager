"""Passo 0c (D35): le quest della campagna puntano ai PG per id; la visibilità non dipende più dai nomi nel testo."""
from sqlalchemy import select, update

from app.db import SessionLocal
from app.models import Campaign
from app.seed import migrate
from conftest import login

J = "/api/journal"


def camp(client, h):
    return client.get("/api/campaign", headers=h).json()


def quest(c, name):
    return next(q for q in c["open_quests"] if q["name"] == name)


def visible(client, h):
    return {q["ref"] for q in client.get(f"{J}/attachables", headers=h).json()["quest"]}


def test_quests_have_ids_and_pg_ids(client, master):
    c = camp(client, master)
    for q in c["open_quests"]:
        assert q["id"] and isinstance(q["pg_ids"], list) and "who" not in q
    q = quest(c, "Ambasceria a Qadesh")
    assert [p["name"] for p in q["pg"]] == ["Eric", "Connor"] and q["pg_ids"] == [p["id"] for p in q["pg"]]


def test_visibility_follows_assignment_by_id(client, master, p1):
    c = camp(client, master)
    wyrm, taglia = quest(c, "Il Wyrm che non brucia"), quest(c, "Taglia su Dante")
    kelvin = wyrm["pg_ids"][0]
    assert visible(client, p1) == {"Il Wyrm che non brucia"}
    r = client.patch(f"/api/campaign/quests/{taglia['id']}", json={"pg_ids": taglia["pg_ids"] + [kelvin]}, headers=master)
    assert r.status_code == 200, r.text
    assert quest(r.json(), "Taglia su Dante")["pg_ids"] == taglia["pg_ids"] + [kelvin]
    assert visible(client, p1) == {"Il Wyrm che non brucia", "Taglia su Dante"}
    # tolta a Kelvin, il suo giocatore non la vede più
    client.patch(f"/api/campaign/quests/{wyrm['id']}", json={"pg_ids": []}, headers=master)
    assert visible(client, p1) == {"Taglia su Dante"}
    # il Master le vede tutte, anche non assegnate
    assert visible(client, master) >= {"Il Wyrm che non brucia", "Taglia su Dante", "Ambasceria a Qadesh"}


def test_name_inside_text_no_longer_counts(client, master):
    """Prima bastava che il nome del PG comparisse nel testo «who»: ora conta solo l'id."""
    with SessionLocal() as db:
        c = db.scalar(select(Campaign))
        db.execute(update(Campaign).where(Campaign.id == c.id).values(
            open_quests=[*c.open_quests, {"id": "el-testo", "name": "Per Kelvin a parole", "who": "Kelvin", "pg_ids": []}]))
        db.commit()
    assert "Per Kelvin a parole" not in visible(client, login(client, "giocatore1"))


def test_assign_checks(client, master):
    q = quest(camp(client, master), "Il Wyrm che non brucia")
    url = f"/api/campaign/quests/{q['id']}"
    assert client.patch(url, json={"pg_ids": [999]}, headers=master).status_code == 422
    assert client.patch(url, json={"pg_ids": [1, 1]}, headers=master).status_code == 422
    assert client.patch(url, json={"pg_ids": ["Kelvin"]}, headers=master).status_code == 422
    assert client.patch(url, json={"who": "Kelvin"}, headers=master).status_code == 422
    assert client.patch("/api/campaign/quests/el-nessuna", json={"pg_ids": []}, headers=master).status_code == 404
    assert quest(camp(client, master), "Il Wyrm che non brucia")["pg_ids"] == q["pg_ids"]


def test_journal_detail_shows_assigned_names(client, master):
    a = client.get(f"{J}/attachables", headers=master).json()
    detail = next(x["detail"] for x in a["quest"] if x["ref"] == "Ambasceria a Qadesh")
    assert detail == "Campagna · Eric, Connor"


def test_old_quests_lose_text_assignees_on_migration(client, master):
    """Deciso il 24/11/2026: le quest vecchie non si convertono dal testo; il Master le riassegna."""
    old = [{"name": "Vecchia", "who": "Kelvin, Dante", "rarity": "Raro", "due": "—"}]
    with SessionLocal() as db:
        db.execute(update(Campaign).values(open_quests=old))
        db.commit()
        assert migrate(db) >= 1
        q = db.scalar(select(Campaign)).open_quests[0]
        assert q["id"].startswith("el-") and q["pg_ids"] == [] and "who" not in q
        assert migrate(db) == 0
    assert visible(client, login(client, "giocatore1")) == set()
    assert quest(camp(client, master), "Vecchia")["pg"] == []
