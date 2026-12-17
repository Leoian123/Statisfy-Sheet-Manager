"""D557: il talento lo sceglie il Master; quando un PG sale a un livello a cui ne spetta uno (ogni
`livello_talento_ogni`, un valore del seme), il programma glielo ricorda con un avviso."""
from app import rules
from app.db import SessionLocal

KELVIN = 1


def _avvisi(client, master) -> list[dict]:
    r = client.get("/api/tickets?kind=avviso&limit=200", headers=master)
    assert r.status_code == 200, r.text
    return [t for t in r.json()["items"] if t["kind"] == "avviso" and t["title"].startswith("Talento per")]


def _livello(client, master) -> int:
    return client.get(f"/api/characters/{KELVIN}", headers=master).json()["level"]


def test_d557_salire_al_livello_del_talento_avvisa_il_master(client, master):
    with SessionLocal():
        ogni = rules.level_up()["talent_every"]
    while (_livello(client, master) + 1) % ogni != 0:
        assert client.post(f"/api/characters/{KELVIN}/level-up", headers=master).status_code == 200
        assert _avvisi(client, master) == []
    assert client.post(f"/api/characters/{KELVIN}/level-up", headers=master).status_code == 200
    avvisi = _avvisi(client, master)
    assert len(avvisi) == 1 and avvisi[0]["char_id"] == KELVIN
    assert f"livello {rules.fmt_n(_livello(client, master))}" in avvisi[0]["body"]
