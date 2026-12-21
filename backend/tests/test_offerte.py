"""D500: l'offerta fra due parti — oggetti dati e chiesti, monete, una missione; per un PNG decide il Master."""
import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.models import OggettoIstanza, Voce
from conftest import tipo_legame

KELVIN, ERIC = 1, 2
O = "/api/offerte"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _oggetto(nome: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == nome))


def _ha(pg=None, npc=None, nome="Corona") -> int:
    oid = _oggetto(nome)
    with SessionLocal() as db:
        col = OggettoIstanza.pg_id if pg is not None else OggettoIstanza.npc_id
        return sum(i.quantita for i in db.scalars(select(OggettoIstanza).where(col == (pg or npc),
                                                                               OggettoIstanza.oggetto_id == oid)))


def _dai(client, master, nome, q, pg=None, npc=None):
    _ok(client.post("/api/oggetti/dai", json={"oggetto_id": _oggetto(nome), "quantita": q,
                                              "portatore": {"tipo": "pg" if pg else "npc", "id": pg or npc}},
                    headers=master))


def _npc(client, master) -> int:
    return client.get("/api/npcs", headers=master).json()[0]["id"]


def test_il_png_vende_il_pane_e_offre_un_lavoro(client, master, p1, p2):
    npc = _npc(client, master)
    _dai(client, master, "Corona", 5, pg=KELVIN)
    corone = _ha(pg=KELVIN)
    mid = _ok(client.post("/api/missioni", json={"titolo": "I topi del mulino", "rarita": "comune"}, headers=master), 201)["id"]
    razione = _oggetto("Razione")
    # il Master, a nome del PNG: una razione dal catalogo per 2 corone, e il lavoro
    off = _ok(client.post(O, headers=master, json={
        "da": {"tipo": "npc", "id": npc}, "a": {"tipo": "pg", "id": KELVIN}, "missione_id": mid, "nota": "Pane caldo",
        "voci": [{"lato": "dai", "oggetto_id": razione, "quantita": 1, "dal_catalogo": True},
                 {"lato": "chiedi", "oggetto_id": _oggetto("Corona"), "quantita": 2}]}), 201)
    assert off["missione"]["titolo"] == "I topi del mulino" and off["voci"][1]["nome"] == "Corona"
    # il giocatore la vede; un altro giocatore no
    mie = _ok(client.get(f"{O}?pg_id={KELVIN}", headers=p1))
    assert [x["id"] for x in mie] == [off["id"]] and mie[0]["puoi"] == {"decidere": True, "ritirare": False}
    assert _ok(client.get(O, headers=p2)) == []
    assert client.post(f"{O}/{off['id']}", headers=p2, json={"esito": "accetta"}).status_code == 404
    assert client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "ritira"}).status_code == 403
    razioni = _ha(pg=KELVIN, nome="Razione")
    fatto = _ok(client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "accetta"}))
    assert fatto["stato"] == "accettata" and fatto["partecipazione_id"]
    assert _ha(pg=KELVIN) == corone - 2 and _ha(npc=npc) >= 2
    assert _ha(pg=KELVIN, nome="Razione") == razioni + 1
    assert client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "accetta"}).status_code == 422


@pytest.mark.borse_a_mano  # toglie le corone di Kelvin scrivendo la tabella: il registro non lo sa (D609)
def test_tutto_o_niente_e_permessi(client, master, p1, p2):
    npc = _npc(client, master)
    corona = _oggetto("Corona")
    # il giocatore offre solo a nome dei suoi PG, e non dal catalogo né missioni
    assert client.post(O, headers=p1, json={"da": {"tipo": "pg", "id": ERIC}, "a": {"tipo": "pg", "id": KELVIN},
                                            "voci": [{"lato": "chiedi", "oggetto_id": corona}]}).status_code == 403
    r = client.post(O, headers=p1, json={"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": ERIC},
                                         "voci": [{"lato": "dai", "oggetto_id": corona, "dal_catalogo": True}]})
    assert r.status_code == 422
    # non si offre ciò che non si ha
    r = client.post(O, headers=p1, json={"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": ERIC},
                                         "voci": [{"lato": "dai", "oggetto_id": corona, "quantita": 99999}]})
    assert r.status_code == 422
    # un PNG che Kelvin non conosce non è fra i destinatari
    assert npc not in [n["id"] for n in _ok(client.get(f"{O}/destinatari?pg_id={KELVIN}", headers=p1))["npc"]]
    assert client.post(O, headers=p1, json={"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": npc},
                                            "voci": [{"lato": "chiedi", "oggetto_id": corona}]}).status_code == 404
    # Kelvin offre 3 corone a Eric in cambio di 1 corona; Eric accetta, ma Kelvin intanto le ha date via: niente passa
    _dai(client, master, "Corona", 3, pg=KELVIN)
    _dai(client, master, "Corona", 1, pg=ERIC)
    off = _ok(client.post(O, headers=p1, json={"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "pg", "id": ERIC},
                                               "voci": [{"lato": "dai", "oggetto_id": corona, "quantita": 3},
                                                        {"lato": "chiedi", "oggetto_id": corona, "quantita": 1}]}), 201)
    k, e = _ha(pg=KELVIN), _ha(pg=ERIC)
    with SessionLocal() as db:
        for i in db.scalars(select(OggettoIstanza).where(OggettoIstanza.pg_id == KELVIN, OggettoIstanza.oggetto_id == corona)):
            db.delete(i)
        db.commit()
    assert client.post(f"{O}/{off['id']}", headers=p2, json={"esito": "accetta"}).status_code == 422
    assert _ha(pg=ERIC) == e and _ok(client.get(f"{O}?pg_id={KELVIN}", headers=p1))[0]["stato"] == "aperta"
    assert k >= 3
    # chi offre la ritira
    assert _ok(client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "ritira"}))["stato"] == "ritirata"


def test_offrire_a_un_png_lo_decide_il_master(client, master, p1):
    npc = _npc(client, master)
    _ok(client.post("/api/legami", json={"tipo_id": tipo_legame("amicizia"), "da": f"png:{npc}", "a": f"pg:{KELVIN}",
                                         "visibilita": "alcuni", "visibile_a": [KELVIN]}, headers=master), 201)
    assert npc in [n["id"] for n in _ok(client.get(f"{O}/destinatari?pg_id={KELVIN}", headers=p1))["npc"]]
    _dai(client, master, "Corona", 1, pg=KELVIN)
    prima = _ha(npc=npc)
    off = _ok(client.post(O, headers=p1, json={"da": {"tipo": "pg", "id": KELVIN}, "a": {"tipo": "npc", "id": npc},
                                               "voci": [{"lato": "dai", "oggetto_id": _oggetto("Corona")}],
                                               "nota": "Per il disturbo"}), 201)
    assert off["puoi"] == {"decidere": False, "ritirare": True}
    assert client.post(f"{O}/{off['id']}", headers=p1, json={"esito": "accetta"}).status_code == 403
    _ok(client.post(f"{O}/{off['id']}", headers=master, json={"esito": "accetta"}))
    assert _ha(npc=npc) == prima + 1
