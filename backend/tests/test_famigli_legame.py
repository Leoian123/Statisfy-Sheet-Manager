"""D375, D376, D377: i famigli, passo 2, terzo passo — il legame (app/famigli.py `legame`/`legame_out`/`nel_controllo`,
app/visione.py `CAMPI_SOLO_PERCEPITI`, revisione 0085). Il legame è una risorsa del catalogo (flag `legame_pet`, 0–100)
che ogni pet legato possiede: nasce al valore di partenza, la cambia il Master; sopra la soglia il pet non conta nel
controllo. Non lo vede nemmeno il padrone: solo il Master, percepire e saperlo da un altro."""
import pytest
from conftest import login

from app import famigli as FM
from app import visione as V
from app.db import SessionLocal
from app.models import Character, CreaturaIstanza
from test_d344_d350 import famigli, lega, specie
from test_missioni import ERIC, KELVIN
from test_visione_percepire import _passiva

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
F = "/api/famigli"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _pet(f, eid):
    return next(e for e in f["esemplari"] if e["id"] == eid)


def test_il_pet_nasce_con_il_legame_e_il_padrone_non_lo_vede(client, master):
    zanna = lega(client, master, pg=KELVIN, specie_id=specie(client, master), nome="Zanna")["id"]
    e = _pet(famigli(client, master, KELVIN), zanna)
    assert e["legame"] == {"valore": 50, "massimo": 100, "soglia": 80, "conta": True}
    assert all(r["codice"] != "LEG" for r in e["risorse"])  # il legame non è fra le risorse mostrate
    p1 = login(client, "giocatore1")
    mio = _pet(_ok(client.get(f"{F}/pg/{KELVIN}", headers=p1)), zanna)
    assert mio["legame"] is None and all(r["codice"] != "LEG" for r in mio["risorse"])
    # il giocatore non lo cambia; il Master sì, entro il massimo
    assert client.patch(f"{F}/pg/{KELVIN}/{zanna}", json={"legame": 90}, headers=p1).status_code == 403
    assert client.patch(f"{F}/pg/{KELVIN}/{zanna}", json={"legame": 120}, headers=master).status_code == 422
    assert client.patch(f"{F}/pg/{KELVIN}/{zanna}", json={"legame": None}, headers=master).status_code == 422
    e = _pet(_ok(client.patch(f"{F}/pg/{KELVIN}/{zanna}", json={"legame": 30}, headers=master)), zanna)
    assert e["legame"]["valore"] == 30


def test_sopra_la_soglia_non_conta_nel_controllo(client, master):
    sp = specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sp, nome="Zanna")["id"]
    controllo = int(famigli(client, master, KELVIN)["controllo"])
    for i in range(controllo - 1):
        lega(client, master, pg=KELVIN, specie_id=sp, nome=f"Riempi {i}")
    f = famigli(client, master, KELVIN)
    assert f["legati"] == controllo
    assert client.post(f"{F}/pg/{KELVIN}", json={"specie_id": sp}, headers=master).status_code == 422
    f = _ok(client.patch(f"{F}/pg/{KELVIN}/{zanna}", json={"legame": 81}, headers=master))
    assert f["legati"] == controllo - 1 and _pet(f, zanna)["legame"]["conta"] is False
    lega(client, master, pg=KELVIN, specie_id=sp, nome="Ombra")  # c'è posto: Zanna non conta
    # alla soglia esatta conta di nuovo: «sopra» la soglia
    f = _ok(client.patch(f"{F}/pg/{KELVIN}/{zanna}", json={"legame": 80}, headers=master))
    assert f["legati"] == controllo + 1 and _pet(f, zanna)["legame"]["conta"] is True


def test_lo_mostrano_il_master_e_percepire_non_l_essere_padrone(client, master, monkeypatch):
    zanna = lega(client, master, pg=KELVIN, specie_id=specie(client, master), nome="Zanna")["id"]
    with SessionLocal() as db:
        k, e = db.get(Character, KELVIN), db.get(CreaturaIstanza, zanna)
        assert V.grado(db, k, e, "vita") == V.INTERO  # il suo famiglio: intero…
        assert V.grado(db, k, e, "legame") == V.NULLA  # …ma non il legame
        assert V.grado(db, db.get(Character, ERIC), e, "legame") == V.NULLA
        monkeypatch.setattr(V.Lettore, "analizzati", lambda self: {(CreaturaIstanza, zanna): "Analisi"})
        assert V.grado(db, k, e, "legame") == V.NULLA  # nemmeno averlo analizzato
    monkeypatch.undo()
    p1 = login(client, "giocatore1")
    # il Master lo rivela al padrone: lo vede, senza soglia
    _ok(client.put("/api/visione", json={"osservatore": {"tipo": "pg", "id": KELVIN},
                                         "dato": {"tipo": "creatura", "id": zanna}, "campo": "legame",
                                         "grado": V.ESATTO}, headers=master))
    assert _pet(_ok(client.get(f"{F}/pg/{KELVIN}", headers=p1)), zanna)["legame"] == {"valore": 50, "massimo": 100}
    # Eric, con un'abilità che percepisce il legame, lo percepisce
    _passiva(client, master, "Empatia animale", "percepire", [{"campo": "legame", "grado": V.ESATTO}], pid=ERIC)
    with SessionLocal() as db:
        assert V.grado(db, db.get(Character, ERIC), db.get(CreaturaIstanza, zanna), "legame") >= V.MINIMO


def test_in_scontro_il_padrone_non_vede_il_legame_del_pet(client, master):
    zanna = lega(client, master, pg=KELVIN, specie_id=specie(client, master), nome="Zanna")["id"]
    sc = _ok(client.post("/api/scontri", json={"pg_ids": [KELVIN, ERIC], "creature": [{"name": "Lupo", "count": 1,
                                                                                       "level": 30}],
                                              "tiri": {"ini:p1": 20}}, headers=master))
    sc = _ok(client.post(f"/api/scontri/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                                      "esemplare_id": zanna}, headers=master))
    cid = f"f{zanna}"
    codici = lambda s: {r.get("codice") for r in (s["state"]["combattenti"][cid].get("risorse") or {}).values()}
    assert "LEG" in codici(sc)
    p1 = login(client, "giocatore1")
    mio = _ok(client.get("/api/scontri/attivo", headers=p1))["scontro"]
    assert cid in mio["mine"] and "LEG" not in codici(mio)
    assert mio["state"]["combattenti"][cid]["hp"] is not None  # il resto del suo pet lo vede


def test_sciolto_il_legame_la_riga_si_toglie(client, master):
    zanna = lega(client, master, pg=KELVIN, specie_id=specie(client, master))["id"]
    _ok(client.delete(f"{F}/pg/{KELVIN}/{zanna}", headers=master))
    with SessionLocal() as db:
        assert FM.legame(db, db.get(CreaturaIstanza, zanna)) is None
