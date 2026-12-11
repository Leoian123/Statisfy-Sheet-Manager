"""D344–D350: specie e famigli, passo 1 (revisione 0074, docs/migrazione/REGOLE/famigli.md)."""

import pytest

from app import regole
from app.db import SessionLocal
from app.models import CreaturaIstanza
from test_missioni import ERIC, KELVIN

BEST = "/api/catalogo/creature"
FAM = "/api/famigli/pg"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def stat_id(client, master, codice: str) -> int:
    return next(s["id"] for s in _ok(client.get(BEST, headers=master))["statistiche"] if s["codice"] == codice)


def specie(client, master, nome="Lupo d'argento", **kw) -> int:
    vit = stat_id(client, master, "VIT")
    corpo = {"nome": nome, "rarita": "raro", "livello_base": 1,
             "statistiche": [{"statistica_id": vit, "base": 20, "crescita": 4}], **kw}
    return _ok(client.post(BEST, json=corpo, headers=master), 201)["id"]


def famigli(client, h, pg=ERIC) -> dict:
    return _ok(client.get(f"/api/characters/{pg}", headers=h))["famigli"]


def lega(client, master, pg=ERIC, atteso=201, **kw) -> dict:
    return _ok(client.post(f"{FAM}/{pg}", json=kw, headers=master), atteso)


# ================================================================ D344

def test_d344_un_famiglio_e_un_esemplare_legato_al_pg(client, master, p1):
    sid = specie(client, master)
    r = lega(client, master, specie_id=sid, nome="Zanna", livello=3)
    [e] = [x for x in r["esemplari"] if x["id"] == r["id"]]
    assert (e["nome"], e["specie"]["nome"], e["livello"], e["legame_id"] is not None) == ("Zanna", "Lupo d'argento", 3, True)
    assert famigli(client, master)["esemplari"] == r["esemplari"] and e["specie"]["cavalcabile"] is False
    # cavalcabile è un pezzo della specie: vale per ogni suo esemplare
    _ok(client.patch(f"{BEST}/{sid}", json={"cavalcabile": True}, headers=master))
    assert famigli(client, master)["esemplari"][0]["specie"]["cavalcabile"] is True
    with SessionLocal() as db:
        assert db.get(CreaturaIstanza, r["id"]).creatura_id == sid
    # il legame è lo status perenne «Legame permanente», sull'esemplare, con il PG come chi lo ha applicato
    st = _ok(client.get("/api/status", headers=master))
    leg = next(s for s in st["status"] if s["nome"] == "Legame permanente")
    assert leg["dispellabile"] is False and "persiste_alla_morte" in leg["flags"]
    # il giocatore non lega né scioglie: lo fa il Master
    assert client.post(f"{FAM}/{KELVIN}", json={"specie_id": sid}, headers=p1).status_code == 403
    assert client.delete(f"{FAM}/{ERIC}/{r['id']}", headers=p1).status_code == 403
    # sciolto, non è più suo; l'esemplare resta nel mondo
    assert _ok(client.delete(f"{FAM}/{ERIC}/{r['id']}", headers=master))["legati"] == 0
    with SessionLocal() as db:
        assert db.get(CreaturaIstanza, r["id"]) is not None
    assert client.delete(f"{FAM}/{ERIC}/{r['id']}", headers=master).status_code == 422


def test_d344_il_giocatore_vede_i_pet_del_suo_pg(client, master, p1):
    sid = specie(client, master)
    lega(client, master, KELVIN, specie_id=sid, nome="Celsius", livello=56)
    lega(client, master, KELVIN, specie_id=sid, nome="Fahrenheit", oltre_il_limite=True)
    vede = _ok(client.get(f"{FAM}/{KELVIN}", headers=p1))
    assert [e["nome"] for e in vede["esemplari"]] == ["Celsius", "Fahrenheit"]
    assert vede["legati"] == 2 and vede == famigli(client, p1, KELVIN)
    # un PG non suo no
    assert client.get(f"{FAM}/{ERIC}", headers=p1).status_code == 404


# ================================================================ D345

def test_d345_statistiche_al_livello_con_la_crescita_della_rarita(client, master):
    sid = specie(client, master)
    e1 = lega(client, master, specie_id=sid, livello=1)
    e5 = lega(client, master, specie_id=sid, livello=5, oltre_il_limite=True)
    val = {e["id"]: e for e in famigli(client, master)["esemplari"]}
    molt = regole.CRESCITA_SEED["raro"]
    assert val[e1["id"]]["statistiche"][0]["valore"] == 20
    assert val[e5["id"]]["statistiche"][0]["valore"] == 20 + 4 * molt * 4
    # le risorse vengono dalle formule di tutti: più vitalità, più vita
    hp = {i: next(r["massimo"] for r in val[i]["risorse"] if r["codice"] == "hp") for i in (e1["id"], e5["id"])}
    assert hp[e5["id"]] > hp[e1["id"]] > 0
    # il Master cambia il moltiplicatore della rarità: vale subito per ogni esemplare
    b = _ok(client.put(f"{BEST}/crescita/raro", json={"valore": 3}, headers=master))
    assert next(c for c in b["crescita"] if c["chiave"] == "raro")["valore"] == 3
    val = {e["id"]: e for e in famigli(client, master)["esemplari"]}
    assert val[e5["id"]]["statistiche"][0]["valore"] == 20 + 4 * 3 * 4
    assert client.put(f"{BEST}/crescita/inesistente", json={"valore": 2}, headers=master).status_code == 404


def test_d345_la_crescita_seminata_e_quella_delle_regole(client):
    with SessionLocal() as db:
        assert regole.tutte_crescite(db) == regole.CRESCITA_SEED


# ================================================================ D346

def test_d346_abilita_della_specie_e_abilita_sue(client, master):
    cat = _ok(client.get("/api/abilita", headers=master))
    morso, altra = [a["id"] for a in cat["abilita"] if a["tipo"] == "skill"][:2]
    sid = specie(client, master, concessioni=[{"oggetto_id": morso}])
    r = lega(client, master, specie_id=sid)
    r = _ok(client.post(f"{FAM}/{ERIC}/{r['id']}/abilita", json={"abilita_id": altra, "grado": 2, "pct": 30},
                        headers=master), 201)
    [e] = r["esemplari"]
    da = {a["abilita_id"]: a["da"] for a in e["abilita"]}
    assert da == {morso: "specie", altra: "sua"}
    sua = next(a for a in e["abilita"] if a["da"] == "sua")
    assert (sua["grado"], sua["pct"]) == (2, 30)
    r = _ok(client.patch(f"{FAM}/{ERIC}/{e['id']}/abilita/{sua['id']}", json={"grado": 3}, headers=master))
    assert next(a for a in r["esemplari"][0]["abilita"] if a["da"] == "sua")["grado"] == 3
    r = _ok(client.delete(f"{FAM}/{ERIC}/{e['id']}/abilita/{sua['id']}", headers=master))
    assert [a["da"] for a in r["esemplari"][0]["abilita"]] == ["specie"]
    # l'abilità della specie non si toglie dall'esemplare: si toglie dalla specie
    _ok(client.patch(f"{BEST}/{sid}", json={"concessioni": []}, headers=master))
    assert famigli(client, master)["esemplari"][0]["abilita"] == []


# ================================================================ D347

def test_d347_esperienza_e_rettifica_del_master(client, master, p1):
    sid = specie(client, master)
    r = lega(client, master, specie_id=sid, livello=2)
    eid = r["id"]
    r = _ok(client.post(f"{FAM}/{ERIC}/{eid}/exp", json={"pct": 250}, headers=master))
    assert r["esito"] == {"livello": 4, "exp_pct": 50, "saliti": 2}
    r = _ok(client.patch(f"{FAM}/{ERIC}/{eid}", json={"livello": 7, "exp_pct": 10, "nome": "Brina"}, headers=master))
    e = r["esemplari"][0]
    assert (e["livello"], e["exp_pct"], e["nome"]) == (7, 10, "Brina")
    assert client.patch(f"{FAM}/{ERIC}/{eid}", json={"livello": None}, headers=master).status_code == 422
    assert client.patch(f"{FAM}/{KELVIN}/{eid}", json={"livello": 1}, headers=master).status_code == 422
    assert client.post(f"{FAM}/{ERIC}/{eid}/exp", json={"pct": 10}, headers=p1).status_code == 403


# ================================================================ D350

def test_d350_il_controllo_e_una_derivata_che_limita_i_legami(client, master):
    sid = specie(client, master)
    sch = _ok(client.get(f"/api/characters/{ERIC}", headers=master))
    assert sch["famigli"]["controllo"] == 1
    assert next(d for d in sch["derived"] if d["key"] == "controllo")
    lega(client, master, specie_id=sid)
    assert "oltre il limite" in lega(client, master, specie_id=sid, atteso=422)["detail"]
    lega(client, master, specie_id=sid, oltre_il_limite=True)
    assert famigli(client, master)["legati"] == 2
    # il controllo sale con un modificatore, come ogni derivata
    mod = {"bersaglio_tipo": "derivata", "derivata": "controllo", "tipo": "somma", "valore": 2}
    pid = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Domatore", "modificatori": [mod]},
                          headers=master), 201)["id"]
    _ok(client.post(f"/api/abilita/portatori/pg/{ERIC}", json={"abilita_id": pid}, headers=master), 201)
    assert famigli(client, master)["controllo"] == 3
    lega(client, master, specie_id=sid)


def test_d350_chi_ne_ha_gia_di_piu_li_tiene(client, master):
    sid = specie(client, master)
    lega(client, master, ERIC, specie_id=sid)  # Eric non ha Autorità: controllo 1 (D364)
    lega(client, master, ERIC, specie_id=sid, oltre_il_limite=True)
    f = famigli(client, master, ERIC)
    assert (f["controllo"], f["legati"]) == (1, 2)


# ================================================================ la revisione 0074

@pytest.mark.parametrize("rarita", sorted(regole.CRESCITA_SEED))
def test_d345_ogni_rarita_ha_la_sua_crescita(client, rarita):
    with SessionLocal() as db:
        assert regole.crescita(db, rarita) == regole.CRESCITA_SEED[rarita]
