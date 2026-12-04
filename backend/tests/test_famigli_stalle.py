"""D375, D376: i famigli, passo 2, secondo passo — le stalle (app/famigli.py `stalle`/`affida`/`reclama`, rotte
`/api/famigli/stalle`, `…/affida`, `…/reclama`; revisione 0084). Un possedimento con la misura «Posti per pet» > 0 è una
stalla; il pet affidato resta legato ma non conta nel controllo e non entra in campo; il giocatore affida e reclama i
pet del suo PG, senza costo; oltre il controllo reclama solo il Master."""
import pytest
from conftest import login

from app import catalogo
from app.db import SessionLocal
from test_d344_d350 import famigli, lega, specie
from test_missioni import ERIC, KELVIN
from test_regni import citta, pezzo

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
F = "/api/famigli"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _stalla(client, master, nome="Scuderie", posti=1) -> int:
    m = pezzo(client, master, "misura", "Posti per pet")
    return citta(client, master, nome, misure={str(m): posti})["id"]


def _affida(client, h, pet, stalla, atteso=200, pg=KELVIN):
    return _ok(client.post(f"{F}/pg/{pg}/{pet}/affida", json={"stalla_id": stalla}, headers=h), atteso)


def _reclama(client, h, pet, atteso=200, pg=KELVIN, **kw):
    return _ok(client.post(f"{F}/pg/{pg}/{pet}/reclama", json=kw, headers=h), atteso)


def test_la_misura_dei_posti_nasce_con_il_suo_flag(client, master):
    m = pezzo(client, master, "misura", "Posti per pet")
    with SessionLocal() as db:
        assert catalogo.ha_flag(db, m, "posti_pet")
    assert _ok(client.get(f"{F}/stalle", headers=master))["stalle"] == []
    sid = _stalla(client, master, posti=2)
    citta(client, master, "Borgo senza stalla")
    p1 = login(client, "giocatore1")
    assert _ok(client.get(f"{F}/stalle", headers=p1))["stalle"] == [
        {"id": sid, "nome": "Scuderie", "posti": 2, "occupati": 0, "liberi": 2}]


def test_il_giocatore_affida_e_reclama_il_suo_pet(client, master):
    sid, sp = _stalla(client, master), specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sp, nome="Zanna")["id"]
    p1 = login(client, "giocatore1")
    f = _affida(client, p1, zanna, sid)
    assert f["esemplari"][0]["stalla"] == {"id": sid, "nome": "Scuderie"} and (f["legati"], f["affidati"]) == (0, 1)
    assert _ok(client.get(f"{F}/stalle", headers=p1))["stalle"][0]["liberi"] == 0
    # la stalla è piena; un possedimento senza posti non è una stalla
    ombra = lega(client, master, pg=KELVIN, specie_id=sp, nome="Ombra")["id"]  # il controllo ha posto
    assert "posti liberi" in client.post(f"{F}/pg/{KELVIN}/{ombra}/affida", json={"stalla_id": sid},
                                         headers=p1).json()["detail"]
    borgo = citta(client, master, "Borgo")["id"]
    r = client.post(f"{F}/pg/{KELVIN}/{ombra}/affida", json={"stalla_id": borgo}, headers=p1)
    assert r.status_code == 422 and "Non è una stalla" in r.json()["detail"]
    # reclamarlo con il controllo pieno: no; oltre il limite solo il Master
    for i in range(int(famigli(client, master, KELVIN)["controllo"]) - 1):
        lega(client, master, pg=KELVIN, specie_id=sp, nome=f"Riempi {i}")
    r = client.post(f"{F}/pg/{KELVIN}/{zanna}/reclama", json={}, headers=p1)
    assert r.status_code == 422 and "controllo" in r.json()["detail"]
    assert client.post(f"{F}/pg/{KELVIN}/{zanna}/reclama", json={"oltre_il_limite": True},
                       headers=p1).status_code == 403
    f = _reclama(client, master, zanna, oltre_il_limite=True)
    assert f["legati"] == f["controllo"] + 1 and f["affidati"] == 0 and all(e["stalla"] is None for e in f["esemplari"])


def test_solo_i_pet_del_suo_pg(client, master):
    sid, zanna = _stalla(client, master), lega(client, master, pg=KELVIN, specie_id=specie(client, master))["id"]
    p2 = login(client, "giocatore2")
    assert client.post(f"{F}/pg/{KELVIN}/{zanna}/affida", json={"stalla_id": sid}, headers=p2).status_code == 404
    assert client.post(f"{F}/pg/{ERIC}/{zanna}/affida", json={"stalla_id": sid}, headers=p2).status_code == 404
    _affida(client, master, zanna, sid)
    assert famigli(client, master, KELVIN)["affidati"] == 1


def test_l_affidato_non_entra_in_campo_e_chi_e_in_campo_non_si_affida(client, master):
    sid, sp = _stalla(client, master), specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sp, nome="Zanna")["id"]
    _affida(client, master, zanna, sid)
    ombra = lega(client, master, pg=KELVIN, specie_id=sp, nome="Ombra")["id"]  # Zanna non conta nel controllo
    sc = _ok(client.post("/api/scontri", json={"pg_ids": [KELVIN, ERIC], "creature": [{"name": "Lupo", "count": 1,
                                                                                       "level": 30}],
                                              "tiri": {"ini:p1": 20}}, headers=master))
    assert [p["id"] for p in sc["pet"]["p1"]["pet"]] == [ombra]
    r = client.post(f"/api/scontri/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                                 "esemplare_id": zanna}, headers=master)
    assert r.status_code == 409 and "stalla" in r.json()["detail"]
    sc = _ok(client.post(f"/api/scontri/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                                      "esemplare_id": ombra}, headers=master))
    stalla2 = _stalla(client, master, "Seconda stalla")
    r = client.post(f"{F}/pg/{KELVIN}/{ombra}/affida", json={"stalla_id": stalla2}, headers=master)
    assert r.status_code == 409 and "in campo" in r.json()["detail"]
    _ok(client.post(f"/api/scontri/{sc['id']}/pet/ritira", json={"version": sc["version"], "padrone": "p1",
                                                                 "cid": f"f{ombra}"}, headers=master))
    _affida(client, master, ombra, stalla2)  # ritirato, si affida
