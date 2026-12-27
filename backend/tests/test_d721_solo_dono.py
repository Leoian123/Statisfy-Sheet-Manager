"""D721, D721-T: ciò che si dona e non si vende. Lo dice una passiva che l'oggetto dà, o uno status messo su una copia."""
import pytest

from app import al_posto
from app.db import SessionLocal
from test_lavoro import fa
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_oggetti_b import comportamenti
from test_offerte import _dai, _ha, _npc, _ok, _oggetto

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
KELVIN, ERIC = 1, 2
O = "/api/offerte"


def _passiva(client, master, nome="Memoria intatta") -> int:
    return _ok(client.post("/api/abilita", headers=master, json={"tipo": "passiva", "nome": nome, "flags": ["non_si_vende"]}), 201)["id"]


def _status(client, master, **campi) -> int:
    return _ok(client.post("/api/status", headers=master,
                           json={"nome": "Parola data", "polarita": "neutro", **campi}), 201)["id"]


def _lancia(client, master, con_passiva=True) -> int:
    oid = nuovo(client, master, nome="Lancia dei due giuramenti", impilabile=False, valore=100)["id"]
    if con_passiva:
        comportamenti(client, master, oid, concessioni=[{"oggetto_id": _passiva(client, master), "vincolata": True, "vale_se": "posseduto"}])
    return oid


def _offri(client, master, voci, atteso=201, da=("pg", KELVIN), a=("pg", ERIC), **altro) -> dict:
    return _ok(client.post(O, headers=master, json={"da": {"tipo": da[0], "id": da[1]}, "a": {"tipo": a[0], "id": a[1]},
                                                    "voci": [{"lato": l, "oggetto_id": o, "quantita": n} for l, o, n in voci], **altro}), atteso)


def _accetta(client, master, oid, atteso=200, **altro) -> dict:
    return _ok(client.post(f"{O}/{oid}", headers=master, json={"esito": "accetta", **altro}), atteso)


def test_si_dona_ma_non_si_vende_e_non_si_baratta(client, master):
    lancia, corona, pane = _lancia(client, master), _oggetto("Corona"), _oggetto("Razione")
    dai_oggetto(client, master, lancia, "pg", KELVIN)
    for x in (corona, pane):  # venduta o barattata, è lo stesso
        assert "si può solo donare" in _offri(client, master, [("dai", lancia, 1), ("chiedi", x, 1)], 422)["detail"]
    assert "si può solo donare" in _offri(client, master, [("dai", lancia, 1)], 422, al_prezzo=True)["detail"]
    # chi la chiede in cambio di qualcosa, no; chi la chiede in dono, sì
    assert "si può solo donare" in _offri(client, master, [("chiedi", lancia, 1), ("dai", corona, 1)], 422, da=("pg", ERIC), a=("pg", KELVIN))["detail"]
    _offri(client, master, [("chiedi", lancia, 1)], da=("pg", ERIC), a=("pg", KELVIN))
    _accetta(client, master, _offri(client, master, [("dai", lancia, 1)])["id"])
    assert [x for x in istanze(client, master, "pg", ERIC) if x["oggetto_id"] == lancia]


def test_neanche_un_png_la_vende_dal_catalogo(client, master):
    lancia, npc = _lancia(client, master), _npc(client, master)
    corpo = {"da": {"tipo": "npc", "id": npc}, "a": {"tipo": "pg", "id": KELVIN}}
    dal = {"lato": "dai", "oggetto_id": lancia, "quantita": 1, "dal_catalogo": True}
    chiede = {"lato": "chiedi", "oggetto_id": _oggetto("Corona"), "quantita": 1}
    assert client.post(O, headers=master, json={**corpo, "voci": [dal, chiede]}).status_code == 422
    _ok(client.post(O, headers=master, json={**corpo, "voci": [dal]}), 201)


@pytest.mark.parametrize("come", ["flag", "derivato", "concede"])
def test_uno_status_ferma_solo_la_copia_che_lo_ha(client, master, come):
    """Messo a mano, ereditato, o perché lo status dà la passiva: vale finché c'è, e solo per quella copia."""
    lancia, corona = _lancia(client, master, con_passiva=False), _oggetto("Corona")
    if come == "concede":
        sid = _status(client, master, concessioni=[{"oggetto_id": _passiva(client, master), "vincolata": True, "vale_se": "posseduto"}])
    else:
        sid = _status(client, master, flags=["non_si_vende"])
        if come == "derivato":
            sid = _ok(client.post("/api/status", headers=master, json={"nome": "Parola pesante", "parent_id": sid}), 201)["id"]
    ferma, libera = (dai_oggetto(client, master, lancia, "pg", KELVIN)["ids"][0] for _ in range(2))
    fa(client, master, "post", f"/api/oggetti/istanze/{ferma}/status", 201, status_id=sid, occulta=0)
    _dai(client, master, "Corona", 5, pg=ERIC)
    with SessionLocal() as db:
        from app import oggetti
        sue = [i for i in oggetti.copie_di(db, db.get(oggetti.Character, KELVIN), lancia)]
        ferme = al_posto.trattenute(db, sue)
        assert len(sue) == 2 and len(ferme) == 1
        ferma = next(iter(ferme))
    due = _offri(client, master, [("dai", lancia, 2), ("chiedi", corona, 1)], 422)["detail"]
    assert "si può solo donare" in due and "Kelvin ne ha 1 che si può vendere" in due
    _accetta(client, master, _offri(client, master, [("dai", lancia, 1), ("chiedi", corona, 1)])["id"])  # parte l'altra
    assert [x["id"] for x in istanze(client, master, "pg", KELVIN) if x["oggetto_id"] == lancia] == [ferma]
    _offri(client, master, [("dai", lancia, 1), ("chiedi", corona, 1)], 422)
    riga = next(x for x in istanze(client, master, "pg", KELVIN) if x["id"] == ferma)["status"][0]["id"]
    _ok(client.delete(f"/api/oggetti/status/{riga}", headers=master))
    _offri(client, master, [("dai", lancia, 1), ("chiedi", corona, 1)])


def test_chi_accetta_non_puo_dare_una_copia_ferma(client, master):
    """L'offerta che la chiede si può fare (chi offre non sa delle copie altrui): si ferma quando si accetta, e non si muove nulla."""
    lancia, corona = _lancia(client, master, con_passiva=False), _oggetto("Corona")
    iid = dai_oggetto(client, master, lancia, "pg", KELVIN)["ids"][0]
    fa(client, master, "post", f"/api/oggetti/istanze/{iid}/status", 201, status_id=_status(client, master, flags=["non_si_vende"]), occulta=0)
    _dai(client, master, "Corona", 500, pg=ERIC)
    prima = _ha(pg=ERIC)
    iid = next(x["id"] for x in istanze(client, master, "pg", KELVIN) if x["oggetto_id"] == lancia)
    baratto = _offri(client, master, [("chiedi", lancia, 1), ("dai", corona, 3)], da=("pg", ERIC), a=("pg", KELVIN))
    prezzo = _offri(client, master, [("chiedi", lancia, 1)], da=("pg", ERIC), a=("pg", KELVIN), al_prezzo=True)
    scelta = {"copie": [{"voce_id": baratto["voci"][0]["id"], "istanza_id": iid, "quantita": 1}]}
    for x, altro in ((baratto, {}), (baratto, scelta), (prezzo, {})):
        assert "si può solo donare" in _accetta(client, master, x["id"], 422, **altro)["detail"]
    assert _ha(pg=ERIC) == prima
