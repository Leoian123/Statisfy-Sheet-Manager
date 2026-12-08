"""D512: il wizard Incontro della Forgia sceglie i PNG dell'archivio (D508), ognuno dalla sua parte, e la stima della
difficoltà li conta: chi sta coi nemici come un esemplare delle creature, chi sta col gruppo come un PG."""
import pytest

from app import rules
from app.db import SessionLocal
from app.models import Npc
from app.serialize import npc_input
from test_forge import preview, save

pytestmark = pytest.mark.usefixtures("senza_esempi")

KELVIN = 1


def _png(nome: str, level: int = 100) -> int:
    with SessionLocal() as db:
        n = Npc(name=nome, level=level)
        db.add(n)
        db.commit()
        return n.id


def _bozza(png: list[dict], creature: list[dict] | None = None) -> dict:
    return {"name": "Agguato al ponte", "place": "Ponte", "env": "Foresta", "party": [KELVIN], "level": 100,
            "creatures": creature or [], "png": png}


LUPI = [{"name": "Lupo grigio", "level": 100, "rarity": "comune", "size": "Normale", "count": 2}]


def test_la_meta_porta_i_png_con_gli_altri_nomi(client, master):
    nid = _png("Merren")
    r = client.post(f"/api/png/schede/{nid}/alias", json={"nome": "Merrow"}, headers=master)
    assert r.status_code == 201, r.text
    meta = client.get("/api/forge/meta", headers=master).json()
    x = next(p for p in meta["png"] if p["id"] == nid)
    assert x == {"id": nid, "nome": "Merren (Merrow)", "alias": ["Merrow"], "level": 100}


def test_il_png_nemico_conta_come_un_esemplare(client, master):
    nid = _png("Brigante")
    with SessionLocal() as db:
        n = db.get(Npc, nid)
        pot = rules.potenza_png(npc_input(n), n.level)
    solo = preview(client, master, "encounters", _bozza([{"id": nid, "lato": "nemici"}]))
    assert solo["first_bad"] == -1, solo["steps"]
    c = solo["computed"]
    assert c["png"][0]["name"] == "Brigante" and c["png"][0]["lato"] == "nemici"
    assert c["difficulty"] is not None and c["difficulty"]["c_hp"] == pot["hp"]
    # con le creature: la Vita delle creature cresce della sua
    senza = preview(client, master, "encounters", _bozza([], LUPI))["computed"]["difficulty"]
    con = preview(client, master, "encounters", _bozza([{"id": nid, "lato": "nemici"}], LUPI))["computed"]["difficulty"]
    assert con["c_hp"] == pytest.approx(senza["c_hp"] + pot["hp"])
    assert con["ratio"] > senza["ratio"]


def test_il_png_alleato_sta_col_gruppo(client, master):
    nid = _png("Fra' Teodoro")
    senza = preview(client, master, "encounters", _bozza([], LUPI))["computed"]["difficulty"]
    con = preview(client, master, "encounters", _bozza([{"id": nid, "lato": "alleati"}], LUPI))["computed"]
    assert con["difficulty"]["p_hp"] > senza["p_hp"]
    assert con["difficulty"]["c_hp"] == senza["c_hp"]
    assert con["difficulty"]["ratio"] < senza["ratio"]
    # solo alleati, senza nemici: non c'è una stima
    vuota = preview(client, master, "encounters", _bozza([{"id": nid, "lato": "alleati"}]))
    assert vuota["computed"]["difficulty"] is None


def test_un_png_che_non_c_e_ferma_il_passo_e_il_salvataggio(client, master):
    out = preview(client, master, "encounters", _bozza([{"id": 999999, "lato": "nemici"}]))
    assert out["first_bad"] == 2 and "archivio" in out["steps"][2]
    assert out["computed"]["png"] == [{"id": 999999, "lato": "nemici", "manca": True}]
    assert save(client, master, "encounters", _bozza([{"id": 999999, "lato": "nemici"}])).status_code == 422


def test_il_salvataggio_tiene_i_png_e_la_stima_li_conta(client, master):
    nid = _png("Brigante")
    r = save(client, master, "encounters", _bozza([{"id": nid, "lato": "nemici"}], LUPI))
    assert r.status_code == 201, r.text
    e = r.json()["entry"]
    assert e["data"]["png"] == [{"id": nid, "lato": "nemici"}]
    assert " · 2 creature · 1 PNG · " in e["summary"]
    senza = save(client, master, "encounters", {**_bozza([], LUPI), "name": "Solo lupi"}).json()["entry"]
    assert e["data"]["difficulty"]["ratio"] > senza["data"]["difficulty"]["ratio"]
