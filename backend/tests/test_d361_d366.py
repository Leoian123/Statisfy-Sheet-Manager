"""D361–D364, D366: togliere una maledizione sola, le maledizioni di PNG ed esemplari, il Maleficium senza regole sue,
il controllo dei pet con l'Autorità, il giocatore che rinomina il suo pet (revisione 0076;
docs/migrazione/REGOLE/maledizioni.md e famigli.md)."""
import logging
import math
import random
import re
from pathlib import Path

from alembic import command
import pytest
from sqlalchemy import select

from app import engine as E
from app import maledizioni as MAL
from app import dei, status, tipi_danno as TD
from app.db import SessionLocal, engine
from app.models import Statistica, VoceFlag
from migrations.runner import _config, verifica
from test_d340_d343 import BRACCIO, PG, maledizioni, nuova, scheda
from test_d344_d350 import FAM, famigli, lega, specie
from test_missioni import ERIC, KELVIN
from test_passo6c3 import usa
from test_scontri import give
from app.mech_templates import E as EFF, M

ROOT = Path(__file__).resolve().parents[2]


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


# ================================================================ D361

def test_d361_si_toglie_il_ramo_oppure_una_maledizione_sola(client, master, p1):
    iattura = nuova(client, master, "Iattura")
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": iattura, "perenne": True}, headers=master), 201)
    assert maledizioni(client, master) == [BRACCIO, "Iattura"]
    # lo stesso pezzo «rimuovi status», con per bersaglio una maledizione precisa: toglie solo lei
    give(client, master, KELVIN, "Esorcismo minore", M(EFF("status_rimuovi", lato="alleato", status="Iattura"),
                                                        mp=0, tiro_colpire=False))
    usa(client, p1, KELVIN, "Esorcismo minore", {"tipo": "pg", "id": KELVIN})
    assert maledizioni(client, master) == [BRACCIO]
    # con per bersaglio il ramo le toglie tutte (D342)
    _ok(client.post(f"{PG}/{KELVIN}", json={"status": iattura, "perenne": True}, headers=master), 201)
    give(client, master, KELVIN, "Purificazione", M(EFF("status_rimuovi", lato="alleato", status="Maledizione"),
                                                     mp=0, tiro_colpire=False))
    usa(client, p1, KELVIN, "Purificazione", {"tipo": "pg", "id": KELVIN})
    assert maledizioni(client, master) == []


# ================================================================ D362

def test_d362_le_maledizioni_di_png_ed_esemplari(client, master, p1):
    npc = _ok(client.get("/api/npcs", headers=master))[0]["id"]
    _ok(client.post(f"/api/status/portatori/npc/{npc}", json={"status": BRACCIO, "perenne": True,
                                                              "visibile": False}, headers=master), 201)
    _ok(client.post(f"/api/status/portatori/npc/{npc}", json={"status": "Veleno", "valore": 3, "durata_s": 60},
                    headers=master), 201)
    [m] = _ok(client.get(f"/api/status/portatori/npc/{npc}/maledizioni", headers=master))["maledizioni"]
    assert (m["nome"], m["visibile"]) == (BRACCIO, False) and "effetti" in m and "concede" in m
    # la rotta è del Master
    assert client.get(f"/api/status/portatori/npc/{npc}/maledizioni", headers=p1).status_code == 403
    # l'esemplare: nella scheda del padrone, le nascoste solo al Master
    e = lega(client, master, KELVIN, specie_id=specie(client, master), nome="Zanna")["id"]
    _ok(client.post(f"/api/status/portatori/creatura/{e}", json={"status": BRACCIO, "perenne": True},
                    headers=master), 201)
    iattura = nuova(client, master, "Iattura")
    _ok(client.post(f"/api/status/portatori/creatura/{e}", json={"status": iattura, "perenne": True,
                                                                 "visibile": False}, headers=master), 201)
    pet = lambda h: next(x for x in famigli(client, h, KELVIN)["esemplari"] if x["id"] == e)  # noqa: E731
    assert [x["nome"] for x in pet(master)["maledizioni"]] == [BRACCIO, "Iattura"]
    assert [x["nome"] for x in pet(p1)["maledizioni"]] == [BRACCIO]
    assert [x["nome"] for x in _ok(client.get(f"/api/status/portatori/creatura/{e}/maledizioni",
                                              headers=master))["maledizioni"]] == [BRACCIO, "Iattura"]
    # le maledizioni dell'esemplare non sono del padrone
    assert maledizioni(client, master) == [BRACCIO]


# ================================================================ D363

def _aura(db, tipo: str, resiste_a: str) -> float:
    """10 danni a turno del tipo `tipo` a chi resiste al 50% a `resiste_a` (riferimenti di tipo di danno)."""
    s = E.new_state([E.combatant("a", "A", "alleati", 1000)], status=status.per_scontro(db))
    a = s["combattenti"]["a"]
    a["resistenze"] = {resiste_a: 50}
    a["abilita"].append({"nome": "Aura", "mech": {"v": 1, "tipo": "passiva"}, "comportamenti": {
        "flags": ["tick_danno"], "valore": 10, "dati": {"tick_danno": [tipo]}}})
    E.start_turn(E.Ctx(s, None, random.Random(0)), a)
    return 1000 - a["hp"]


def test_d363_il_maleficium_e_un_dominio_come_gli_altri():
    with SessionLocal() as db:
        ids = MAL.assicura_seed(db)
        mal = TD.rif_voce(ids["maleficium"])
        luce = TD.rif_voce(_dominio(db, "Luce"))
        # una resistenza al Maleficium lo riduce come ogni resistenza; una a un altro dominio no, e viceversa
        assert _aura(db, mal, mal) == 5
        assert _aura(db, mal, luce) == 10
        assert _aura(db, luce, mal) == 10
        db.rollback()
    # nessuna regola sua: il codice non nomina il Maleficium (lo semina la revisione 0073, un dato)
    letterale = re.compile(r"""["'`]Maleficium["'`]""")
    sorgenti = [*(ROOT / "backend" / "app").rglob("*.py"), *(ROOT / "frontend" / "src").rglob("*.ts*")]
    assert sorgenti and not [str(p) for p in sorgenti if letterale.search(p.read_text(encoding="utf-8"))]


def _dominio(db, nome: str) -> int:
    return next(d["id"] for d in dei.domini(db) if d["nome"] == nome)


# ================================================================ D364

def _autorita(client, h, pg=KELVIN) -> float:
    return next(s for s in scheda(client, h, pg)["stats"] if s["code"] == "AUT")["total"]


def test_d364_il_controllo_cresce_con_l_autorita(client, master):
    sch = scheda(client, master)
    aut = _autorita(client, master)
    d = next(x for x in sch["derived"] if x["key"] == "controllo")
    assert aut >= 50 and sch["famigli"]["controllo"] == 1 + math.floor(aut / 50)
    assert "AUT" in d["formula"] and "50" in d["formula"]
    # senza Autorità resta alla base 1 (Eric non la ha)
    assert not any(s["code"] == "AUT" for s in scheda(client, master, ERIC)["stats"])
    assert famigli(client, master, ERIC)["controllo"] == 1
    # i modificatori sul parametro della formula (il divisore) valgono come per ogni derivata
    mod = {"bersaglio_tipo": "derivata", "derivata": "controllo", "parametro": "divisore", "tipo": "imposta",
           "valore": 10}
    pid = _ok(client.post("/api/abilita", json={"tipo": "passiva", "nome": "Branco", "modificatori": [mod]},
                          headers=master), 201)["id"]
    _ok(client.post(f"/api/abilita/portatori/pg/{KELVIN}", json={"abilita_id": pid}, headers=master), 201)
    assert famigli(client, master, KELVIN)["controllo"] == 1 + math.floor(aut / 10)
    # e l'Autorità la riconosce il flag, non il codice
    with SessionLocal() as db:
        aut_id = db.scalar(select(Statistica.voce_id).where(Statistica.codice == "AUT"))
        assert db.get(VoceFlag, (aut_id, "autorita")) is not None


@pytest.mark.revisione
def test_revisione_0076_da_il_flag_all_autorita_e_torna_indietro(client, caplog):
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0075")
    with SessionLocal() as db:
        assert db.scalars(select(VoceFlag).where(VoceFlag.flag == "autorita")).first() is None
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"), engine.connect() as conn:
        command.upgrade(_config(conn), "head")
    assert "Revisione 0076" in caplog.text
    with SessionLocal() as db:
        [f] = db.scalars(select(VoceFlag).where(VoceFlag.flag == "autorita")).all()
        assert db.get(Statistica, f.voce_id).codice == "AUT"
    assert verifica(engine) == []


# ================================================================ D366

def test_d366_il_giocatore_rinomina_solo_il_suo_pet(client, master, p1):
    sid = specie(client, master)
    mio = lega(client, master, KELVIN, specie_id=sid, nome="Celsius", livello=5)["id"]
    altrui = lega(client, master, ERIC, specie_id=sid, nome="Brina")["id"]
    r = _ok(client.patch(f"{FAM}/{KELVIN}/{mio}", json={"nome": "Kelvinio"}, headers=p1))
    assert next(e for e in r["esemplari"] if e["id"] == mio)["nome"] == "Kelvinio"
    # solo il nome: livello, esperienza e descrizione restano al Master
    for corpo in ({"livello": 9}, {"exp_pct": 10}, {"descrizione": "x"}, {"nome": "X", "livello": 9}):
        assert client.patch(f"{FAM}/{KELVIN}/{mio}", json=corpo, headers=p1).status_code == 403
    # un pet che non è del suo PG
    assert client.patch(f"{FAM}/{KELVIN}/{altrui}", json={"nome": "Mio"}, headers=p1).status_code == 403
    # un PG non suo: per lui non esiste (accesso.py)
    assert client.patch(f"{FAM}/{ERIC}/{altrui}", json={"nome": "Mio"}, headers=p1).status_code == 404
    e = next(x for x in famigli(client, master, KELVIN)["esemplari"] if x["id"] == mio)
    assert (e["nome"], e["livello"]) == ("Kelvinio", 5)
    # svuotato, torna il nome della specie; il Master cambia tutto come prima
    r = _ok(client.patch(f"{FAM}/{KELVIN}/{mio}", json={"nome": None}, headers=p1))
    assert next(e for e in r["esemplari"] if e["id"] == mio)["nome"] == "Lupo d'argento"
    r = _ok(client.patch(f"{FAM}/{KELVIN}/{mio}", json={"nome": "Celsius", "livello": 6}, headers=master))
    assert next((e["nome"], e["livello"]) for e in r["esemplari"] if e["id"] == mio) == ("Celsius", 6)
