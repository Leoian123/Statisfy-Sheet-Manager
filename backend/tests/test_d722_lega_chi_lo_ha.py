"""D722, D722-T: un oggetto lega chi lo ha, che non può separarsene. Lo dicono una passiva o uno status che l'oggetto dà a chi lo
ha, o uno status messo su una copia; il Master può sempre."""
import pytest

from conftest import dai_abilita, login

from app import valute
from app.db import SessionLocal
from app.models import Character
from test_d718_smontare import smonta  # noqa: F401
from test_d721_solo_dono import _accetta, _offri, _passiva
from test_lavoro import banco, caso, fa  # noqa: F401
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_oggetti_b import comportamenti
from test_offerte import _dai, _ha, _ok, _oggetto
from test_ricette import insegna

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
KELVIN, ERIC = 1, 2
LEGA = "non riesce a separarsi"


def _anello(client, master, **riga) -> int:
    """Un oggetto che lega chi lo ha (con `riga`, la concessione dello status che lo fa)."""
    oid = nuovo(client, master, nome="Anello avido", impilabile=False, valore=100)["id"]
    if riga:
        comportamenti(client, master, oid, concessioni=[{"oggetto_id": _status(client, master), "vincolata": True, **riga}])
    return oid


def _status(client, master, nome="Avidità", **campi) -> int:
    return _ok(client.post("/api/status", headers=master, json={"nome": nome, "polarita": "cattivo", "flags": ["non_si_cede"], **campi}), 201)["id"]


def _copia(client, master, oid, pg=KELVIN) -> int:
    dai_oggetto(client, master, oid, "pg", pg)
    return max(x["id"] for x in istanze(client, master, "pg", pg) if x["oggetto_id"] == oid)


def _metti(client, master, copia, sid, occulta=0) -> int:
    fa(client, master, "post", f"/api/oggetti/istanze/{copia}/status", 201, status_id=sid, occulta=occulta)
    return next(x for x in istanze(client, master, "pg", KELVIN) if x["id"] == copia)["status"][0]["id"]


def _via(client, h, copia, come, atteso=200) -> dict:
    corpo = {"pg_id": ERIC} if come == "passa" else {}
    return _ok(client.post(f"/api/characters/{KELVIN}/oggetti/{copia}/{come}", json=corpo, headers=h), atteso)


@pytest.mark.parametrize("come", ["passa", "butta"])
@pytest.mark.parametrize("chi", ["status dell'oggetto", "passiva dell'oggetto", "status sulla copia", "status che dà la passiva"])
def test_chi_lo_ha_non_lo_passa_e_non_lo_butta_il_master_si(client, master, chi, come):
    p1 = login(client, "giocatore1")
    riga = {"vincolata": True, "vale_se": "posseduto"}
    if chi == "status dell'oggetto":
        copia = _copia(client, master, _anello(client, master, vale_se="posseduto"))
    elif chi == "passiva dell'oggetto":
        oid = _anello(client, master)
        comportamenti(client, master, oid, concessioni=[{"oggetto_id": _passiva_che_lega(client, master), **riga}])
        copia = _copia(client, master, oid)
    else:
        copia = _copia(client, master, _anello(client, master))
        sid = _status(client, master) if chi == "status sulla copia" else _status(
            client, master, flags=[], concessioni=[{"oggetto_id": _passiva_che_lega(client, master), **riga}])
        _metti(client, master, copia, sid)
    assert LEGA in _via(client, p1, copia, come, 422)["detail"]
    _via(client, master, copia, come)
    assert copia not in {x["id"] for x in istanze(client, master, "pg", KELVIN)}


def _passiva_che_lega(client, master) -> int:
    return _ok(client.post("/api/abilita", headers=master, json={"tipo": "passiva", "nome": "Presa salda", "flags": ["non_si_cede"]}), 201)["id"]


def test_tolto_lo_status_torna_libero_e_l_altra_copia_lo_e_sempre(client, master):
    p1, oid, corona = login(client, "giocatore1"), _anello(client, master), _oggetto("Corona")
    libera, ferma = _copia(client, master, oid), _copia(client, master, oid)
    riga = _metti(client, master, ferma, _status(client, master), occulta=50)
    d = _via(client, p1, ferma, "passa", 422)["detail"]
    assert "Avidità" not in d  # nascosto: scopre solo di non riuscirci
    _dai(client, master, "Corona", 500, pg=ERIC)
    for altro in ({}, {"al_prezzo": True}):  # né in dono, né venduto
        assert LEGA in _offri(client, master, [("dai", oid, 2)], 422, **altro)["detail"]
    _accetta(client, master, _offri(client, master, [("dai", oid, 1)])["id"])  # parte quella libera
    assert [x["id"] for x in istanze(client, master, "pg", KELVIN) if x["oggetto_id"] == oid] == [ferma] != [libera]
    # chi la chiede lo scopre quando si accetta, e non si muove nulla
    prima = _ha(pg=ERIC)
    chiesto = _offri(client, master, [("chiedi", oid, 1), ("dai", corona, 3)], da=("pg", ERIC), a=("pg", KELVIN))
    scelta = {"copie": [{"voce_id": chiesto["voci"][0]["id"], "istanza_id": ferma, "quantita": 1}]}
    for altro in ({}, scelta):
        assert LEGA in _accetta(client, master, chiesto["id"], 422, **altro)["detail"]
    assert _ha(pg=ERIC) == prima
    _ok(client.delete(f"/api/oggetti/status/{riga}", headers=master))
    _accetta(client, master, chiesto["id"])


def test_vale_come_ogni_concessione_solo_indossato_e_secondo_il_grado(client, master):
    p1 = login(client, "giocatore1")
    ab = dai_abilita(client, master, KELVIN, "Conoscenza dell'Anima di prova")["abilita_id"]
    oid = _anello(client, master, vale_se="posseduto", se_abilita_id=ab, se_grado_sotto=5)
    copia = _copia(client, master, oid)
    _via(client, p1, copia, "passa", 422)
    debole = nuovo(client, master, nome="Anello mite", impilabile=False)["id"]
    comportamenti(client, master, debole, concessioni=[{"oggetto_id": _status(client, master, "Presa lieve"), "vincolata": True,
                                                        "vale_se": "posseduto", "se_abilita_id": ab, "se_grado_da": 5}])
    _via(client, p1, _copia(client, master, debole), "passa")  # il suo grado è più basso


def test_indossato_lega_solo_mentre_lo_indossa(client, master):
    p1 = login(client, "giocatore1")
    slot = _ok(client.get("/api/catalogo/oggetti", headers=master))["slot"][0]["id"]
    oid = nuovo(client, master, nome="Elmo avido", impilabile=False, slot=[[slot]])["id"]
    comportamenti(client, master, oid, concessioni=[{"oggetto_id": _status(client, master), "vincolata": True, "vale_se": "indossato"}])
    copia = _copia(client, master, oid)
    url = f"/api/characters/{KELVIN}/oggetti/{copia}"
    _ok(client.post(f"{url}/indossa", json={}, headers=p1))
    _via(client, p1, copia, "butta", 422)
    _ok(client.post(f"{url}/togli", headers=p1))  # toglierselo può
    _via(client, p1, copia, "butta")


def test_non_si_paga_con_monete_che_legano(client, master):
    corona = _oggetto("Corona")
    dai_oggetto(client, master, corona, "pg", KELVIN)

    def paga() -> valute.Piano:
        with SessionLocal() as db:
            return valute.anteprima(db, db.get(Character, KELVIN), None, 1, monete={corona: 1})

    assert paga().si_puo
    comportamenti(client, master, corona, concessioni=[{"oggetto_id": _status(client, master), "vincolata": True, "vale_se": "posseduto"}])
    assert "ne ha 0" in paga().motivo


def test_non_si_smonta_e_non_si_usa_come_materiale(client, master, banco, smonta):
    copia, _ = smonta.fatta()
    insegna(client, master, banco, progetto_id=smonta.progetto, come="ricetta")
    sid = _status(client, master)
    fa(client, master, "post", f"/api/oggetti/istanze/{copia}/status", 201, status_id=sid, occulta=0)
    assert LEGA in str(banco.apri(smonta.progetto, 422, bottone=True, istanza_id=copia))
    comportamenti(client, master, banco.ferro, concessioni=[{"oggetto_id": sid, "vincolata": True, "vale_se": "posseduto"}])
    assert LEGA in str(banco.apri(smonta.spada, 422, bottone=True))
