"""D557, D570: il talento lo sceglie il Master; quando un PG sale a un livello della scala dei talenti (D18), il
programma glielo ricorda con un avviso che ne dice la rarità."""
from app import rules
from app.db import SessionLocal
from app.models import Character, TalentoLivello

KELVIN = 1
URL = "/api/talenti-livello"


def _avvisi(client, master) -> list[dict]:
    r = client.get("/api/tickets?kind=avviso&limit=200", headers=master)
    assert r.status_code == 200, r.text
    return [t for t in r.json()["items"] if t["kind"] == "avviso" and t["title"].startswith("Talento per")]


def _a_livello(n: int) -> None:
    with SessionLocal() as db:
        db.get(Character, KELVIN).level = n
        db.commit()


def _sali(client, master) -> dict:
    r = client.post(f"/api/characters/{KELVIN}/level-up", headers=master)
    assert r.status_code == 200, r.text
    return r.json()


def test_d557_salire_al_livello_del_talento_avvisa_il_master(client, master):
    _a_livello(73)
    _sali(client, master)
    assert _avvisi(client, master) == []
    _sali(client, master)  # 75: Non comune
    avvisi = _avvisi(client, master)
    assert len(avvisi) == 1 and avvisi[0]["char_id"] == KELVIN
    assert "talento Non comune (livello 75)" in avvisi[0]["body"]


def test_d570_un_livello_fuori_dalla_scala_non_da_un_talento(client, master):
    _a_livello(79)
    assert _sali(client, master)["next_talent_level"] == 100
    assert _avvisi(client, master) == []
    _a_livello(99)
    assert _sali(client, master)["next_talent_level"] is None  # oltre il 100 non si estrapola
    assert "talento Unico (livello 100)" in _avvisi(client, master)[0]["body"]


def test_d570_il_master_riscrive_la_scala(client, master, p1):
    scala = client.get(URL, headers=master).json()["livelli"]
    assert [r["livello"] for r in scala] == [*range(5, 80, 5), 100]
    assert client.get(URL, headers=p1).status_code == 403
    raro = next(r["rarita_id"] for r in scala if r["rarita"] == "Raro")
    nuova = [{"livello": r["livello"], "rarita_id": r["rarita_id"]} for r in scala] + [{"livello": 80, "rarita_id": raro}]
    r = client.put(URL, json={"livelli": nuova}, headers=master)
    assert r.status_code == 200, r.text
    assert {"livello": 80, "rarita_id": raro, "rarita": "Raro"} in r.json()["livelli"]
    _a_livello(79)
    _sali(client, master)
    assert "talento Raro (livello 80)" in _avvisi(client, master)[0]["body"]
    for male in ([], nuova + nuova[-1:], [{"livello": 5, "rarita_id": 999999}], [{"livello": 0, "rarita_id": raro}]):
        assert client.put(URL, json={"livelli": male}, headers=master).status_code == 422, male
    assert len(client.get(URL, headers=master).json()["livelli"]) == len(nuova)


def test_d570_senza_righe_vale_la_scala_di_partenza(client, master):
    """Un database che c'era già prima della scala: la revisione crea la tabella vuota."""
    prima = client.get(URL, headers=master).json()
    with SessionLocal() as db:
        for r in db.query(TalentoLivello):
            db.delete(r)
        db.commit()
    assert client.get(URL, headers=master).json() == prima
    assert [r["livello"] for r in rules.scala_talenti()] == [r["livello"] for r in prima["livelli"]]
