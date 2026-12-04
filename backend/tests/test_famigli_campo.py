"""D375, D376: i famigli, passo 2, primo passo — il pet in campo e la morte (app/engine.py `chiama_pet`/`ritira_pet`,
routers/scontri.py `/pet/chiama` e `/pet/ritira`, la derivata `pet_in_campo`). Il giocatore chiama o ritira un pet
del suo PG nel turno di lui, con l'azione bonus; in campo al più quanti ne dice la derivata (di base 1); a 0 HP il pet
muore e resta legato; il Master lo riporta in vita."""
import pytest
from conftest import login

from app.db import SessionLocal
from app.models import CreaturaIstanza
from test_d344_d350 import famigli, lega, specie
from test_missioni import ERIC, KELVIN

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
S = "/api/scontri"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _scontro(client, master, primo="p1") -> dict:
    tiri = {"ini:p1": 1, "ini:p2": 1, "ini:n1": 1, f"ini:{primo}": 20}
    sc = _ok(client.post(S, json={"pg_ids": [KELVIN, ERIC], "creature": [{"name": "Lupo", "count": 1, "level": 30}],
                                  "tiri": tiri}, headers=master))
    assert sc["state"]["ordine"][sc["state"]["turno"]] == primo
    return sc


def _chiama(client, h, sc, pet, atteso=200, padrone="p1", **kw):
    return _ok(client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": padrone,
                                                               "esemplare_id": pet, **kw}, headers=h), atteso)


def _ritira(client, h, sc, cid, atteso=200, padrone="p1"):
    return _ok(client.post(f"{S}/{sc['id']}/pet/ritira", json={"version": sc["version"], "padrone": padrone,
                                                               "cid": cid}, headers=h), atteso)


def test_chiamare_un_pet_costa_l_azione_bonus(client, master):
    sid = specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sid, nome="Zanna")["id"]
    _scontro(client, master)
    p1 = login(client, "giocatore1")
    sc = _ok(client.get(f"{S}/attivo", headers=p1))["scontro"]
    assert sc["pet"]["p1"] == {"limite": 1, "in_campo": 0, "pet": [
        {"id": zanna, "nome": "Zanna", "livello": 1, "viva": True, "cid": None, "in_campo": False}]}
    sc = _chiama(client, p1, sc, zanna)
    cid, st = f"f{zanna}", sc["state"]
    pet = st["combattenti"][cid]
    assert (pet["padrone"], pet["lato"], pet["creatura_id"]) == ("p1", "alleati", zanna)
    assert st["ordine"].index(cid) == st["ordine"].index("p1") + 1 and st["ordine"][st["turno"]] == "p1"
    assert st["combattenti"]["p1"]["azioni"]["bonus"] == 0 and cid in sc["mine"]
    assert sc["pet"]["p1"]["in_campo"] == 1 and any("chiama in campo Zanna" in r["t"] for r in st["registro"])
    # uno alla volta: un altro pet non entra (il Master può legarne oltre il controllo, e farlo entrare oltre)
    ombra = lega(client, master, pg=KELVIN, specie_id=sid, nome="Ombra", oltre_il_limite=True)["id"]
    r = client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                        "esemplare_id": ombra}, headers=p1)
    assert r.status_code == 409 and "1 pet in campo su 1" in r.json()["detail"]
    # l'azione bonus è spesa: il giocatore non lo ritira in questo turno
    r = client.post(f"{S}/{sc['id']}/pet/ritira", json={"version": sc["version"], "padrone": "p1", "cid": cid},
                    headers=p1)
    assert r.status_code == 422 and "azione bonus" in r.json()["detail"]
    # il Master può sempre: lo ritira e lo richiama, e ne fa entrare un secondo oltre il limite
    sc = _ritira(client, master, sc, cid)
    assert sc["state"]["combattenti"][cid]["uscito"] is True and cid not in sc["state"]["ordine"]
    sc = _chiama(client, master, sc, zanna)
    assert "uscito" not in sc["state"]["combattenti"][cid] and cid in sc["state"]["ordine"]
    sc = _chiama(client, master, sc, ombra, oltre=True)
    assert sc["pet"]["p1"]["in_campo"] == 2


def test_solo_i_suoi_pet_e_solo_nel_suo_turno(client, master):
    sid = specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sid, nome="Zanna")["id"]
    sc = _scontro(client, master, primo="p2")
    p1, p2 = login(client, "giocatore1"), login(client, "giocatore2")
    r = client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                        "esemplare_id": zanna}, headers=p1)
    assert r.status_code == 409 and "solo nel suo turno" in r.json()["detail"]
    assert client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                           "esemplare_id": zanna}, headers=p2).status_code == 403
    # un pet di un altro PG non si chiama
    assert client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p2",
                                                           "esemplare_id": zanna}, headers=p2).status_code == 404
    assert "p1" not in _ok(client.get(f"{S}/attivo", headers=p2))["scontro"]["pet"]  # non sono suoi
    # il Master fuori dal turno del padrone: senza costo
    sc = _chiama(client, master, sc, zanna)
    assert sc["state"]["combattenti"]["p1"]["azioni"]["bonus"] == 1


def test_annullare_la_chiamata_non_toglie_il_pet(client, master):
    sid = specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sid, nome="Zanna")["id"]
    sc = _chiama(client, master, _scontro(client, master), zanna)
    sc = _ok(client.post(f"{S}/{sc['id']}/annulla", json={"version": sc["version"]}, headers=master))
    assert f"f{zanna}" not in sc["state"]["combattenti"]
    with SessionLocal() as db:
        assert db.get(CreaturaIstanza, zanna) is not None  # un esemplare legato non è un estraneo dello scontro
    assert [e["id"] for e in famigli(client, master, KELVIN)["esemplari"]] == [zanna]


def test_un_pet_morto_resta_legato_e_non_entra(client, master):
    sid = specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sid, nome="Zanna")["id"]
    _ok(client.patch(f"/api/famigli/pg/{KELVIN}/{zanna}", json={"viva": False}, headers=master))
    [e] = famigli(client, master, KELVIN)["esemplari"]
    assert e["viva"] is False and e["legame_id"] is not None
    sc = _scontro(client, master)
    r = client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                        "esemplare_id": zanna}, headers=master)
    assert r.status_code == 409 and "morto" in r.json()["detail"]
    # il giocatore non lo riporta in vita; il Master sì, con 1 HP se ne aveva 0
    p1 = login(client, "giocatore1")
    assert client.patch(f"/api/famigli/pg/{KELVIN}/{zanna}", json={"viva": True}, headers=p1).status_code == 403
    _ok(client.patch(f"/api/famigli/pg/{KELVIN}/{zanna}", json={"viva": True}, headers=master))
    assert famigli(client, master, KELVIN)["esemplari"][0]["viva"] is True
    sc = _chiama(client, master, _ok(client.get(f"{S}/attivo", headers=master))["scontro"], zanna)
    assert sc["state"]["combattenti"][f"f{zanna}"]["vivo"] is True


def test_in_campo_e_una_derivata_che_le_abilita_alzano(client, master):
    sch = _ok(client.get(f"/api/characters/{KELVIN}", headers=master))
    assert sch["famigli"]["in_campo"] == 1 and next(d for d in sch["derived"] if d["key"] == "pet_in_campo")
    mod = {"bersaglio_tipo": "derivata", "derivata": "pet_in_campo", "tipo": "somma", "valore": 1}
    pid = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Comando Incrociato", "modificatori": [mod]},
                          headers=master), 201)["id"]
    _ok(client.post(f"/api/abilita/portatori/pg/{KELVIN}", json={"abilita_id": pid}, headers=master), 201)
    assert famigli(client, master, KELVIN)["in_campo"] == 2
    sid = specie(client, master)
    a = lega(client, master, pg=KELVIN, specie_id=sid, nome="Zanna")["id"]
    b = lega(client, master, pg=KELVIN, specie_id=sid, nome="Ombra", oltre_il_limite=True)["id"]
    sc = _chiama(client, master, _scontro(client, master), a)
    sc = _chiama(client, master, sc, b)  # il Master, senza «oltre»: il limite è 2
    assert sc["pet"]["p1"] == {**sc["pet"]["p1"], "limite": 2, "in_campo": 2}


def test_un_pet_senza_statistiche_entra_con_la_vita_della_scala(client, master):
    """Un pet di una specie senza statistiche, mai stato in uno scontro, non ha la riga della vita: entra con la vita
    della scala del suo livello, come un PNG senza statistiche (D233), non a 0 HP da morto."""
    from app import rules
    sid = _ok(client.post("/api/catalogo/creature", json={"nome": "Gatto d'ombra", "livello_base": 5},
                          headers=master), 201)["id"]
    gatto = lega(client, master, pg=KELVIN, specie_id=sid, nome="Gatto")["id"]
    sc = _chiama(client, master, _scontro(client, master), gatto)
    cb = sc["state"]["combattenti"][f"f{gatto}"]
    assert cb["vivo"] is True and cb["hp"] == cb["hp_max"] == rules.scala_del_livello(5)["hp"] > 0
