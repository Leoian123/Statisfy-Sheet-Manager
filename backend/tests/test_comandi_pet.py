"""D351, D378: le abilità di comando. Il bersaglio «i propri pet» (lato `pet`, app/engine.py `propri_pet`) sceglie solo
fra i pet di chi agisce: in scontro quelli in campo, fuori quelli con il padrone (non affidati, app/gesto.py); senza
pet l'abilità si rifiuta e non costa. Il comportamento passivo «comanda le evocazioni» (un talento) allarga il
bersaglio alle sue evocazioni."""
import pytest
from conftest import dai_abilita, login
from sqlalchemy import select

from app import mech as MECH
from app.db import SessionLocal
from app.mech_templates import E as EFF, M
from app.models import StatusIstanza
from test_d344_d350 import lega, specie
from test_famigli_stalle import _stalla
from test_missioni import ERIC, KELVIN

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
S = "/api/scontri"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _comando(client, master, nome="Comando: Attacca", forma="singolo") -> str:
    m = M(EFF("status_applica", lato="pet", forma=forma, status="Potenziato", valore=25, turni=2), tipo="skill", mp=10)
    return dai_abilita(client, master, KELVIN, nome, m)["chiave"]


def _scontro(client, master) -> dict:
    return _ok(client.post(S, json={"pg_ids": [KELVIN, ERIC], "creature": [{"name": "Lupo", "count": 1, "level": 30}],
                                    "tiri": {"ini:p1": 20}}, headers=master))


def _chiama(client, master, sc, pet, **kw):
    return _ok(client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                               "esemplare_id": pet, **kw}, headers=master))


def _agisci(client, h, sc, abilita, bersagli=(), atteso=200):
    return _ok(client.post(f"{S}/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": abilita,
                                                           "bersagli": list(bersagli), "forza": True}, headers=h), atteso)


def _ha(cb, nome="Potenziato") -> bool:
    return any(x.get("nome") == nome for x in cb.get("status") or [])


def test_il_comando_va_al_proprio_pet_in_campo(client, master):
    cmd = _comando(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=specie(client, master), nome="Zanna")["id"]
    sc = _chiama(client, master, _scontro(client, master), zanna)
    sc = _agisci(client, master, sc, cmd)  # un solo pet: non serve sceglierlo
    cs = sc["state"]["combattenti"]
    assert _ha(cs[f"f{zanna}"]) and not _ha(cs["p1"]) and not _ha(cs["p2"])
    # un alleato che non è suo pet non si sceglie: va comunque al pet
    sc = _agisci(client, master, sc, cmd, ["p2"])
    assert not _ha(sc["state"]["combattenti"]["p2"])


def test_senza_pet_si_rifiuta_e_non_costa(client, master):
    cmd = _comando(client, master)
    sc = _scontro(client, master)
    sp = sc["state"]["combattenti"]["p1"]["sp"]
    r = client.post(f"{S}/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": cmd,
                                                    "bersagli": [], "forza": True}, headers=master)
    assert r.status_code == 422 and "non ha pet da comandare" in r.json()["detail"]
    dopo = _ok(client.get(f"{S}/attivo", headers=master))["scontro"]
    assert dopo["version"] == sc["version"] and dopo["state"]["combattenti"]["p1"]["sp"] == sp


def test_due_pet_si_sceglie_quale_o_tutti(client, master):
    sp = specie(client, master)
    a = lega(client, master, pg=KELVIN, specie_id=sp, nome="Zanna")["id"]
    b = lega(client, master, pg=KELVIN, specie_id=sp, nome="Ombra", oltre_il_limite=True)["id"]
    sc = _chiama(client, master, _chiama(client, master, _scontro(client, master), a), b, oltre=True)
    singolo, tutti = _comando(client, master), _comando(client, master, "Comando: Branco", "tutti")
    r = client.post(f"{S}/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": singolo,
                                                    "bersagli": [], "forza": True}, headers=master)
    assert r.status_code == 422 and "quale dei tuoi pet" in r.json()["detail"]
    sc = _agisci(client, master, sc, singolo, [f"f{b}"])
    cs = sc["state"]["combattenti"]
    assert _ha(cs[f"f{b}"]) and not _ha(cs[f"f{a}"])
    sc = _agisci(client, master, sc, tutti)
    assert _ha(sc["state"]["combattenti"][f"f{a}"])


def _evocazione_e_comando(client, master) -> tuple[dict, str, str]:
    """Kelvin con Zanna in campo evoca uno spirito, poi comanda tutti i suoi pet: (scontro, cid del pet, cid dello
    spirito)."""
    evoca = dai_abilita(client, master, KELVIN, "Spirito guida",
                        M(EFF("evoca", lato="se", nome="Spirito", hp=50, turni=5), tipo="incantesimo", mp=0))["chiave"]
    tutti = _comando(client, master, "Comando: Branco", "tutti")
    zanna = lega(client, master, pg=KELVIN, specie_id=specie(client, master), nome="Zanna")["id"]
    sc = _agisci(client, master, _chiama(client, master, _scontro(client, master), zanna), evoca)
    spirito = next(k for k, c in sc["state"]["combattenti"].items() if (c.get("evocazione") or {}).get("fonte") == "p1")
    return _agisci(client, master, sc, tutti), f"f{zanna}", spirito


def test_le_evocazioni_non_sono_pet(client, master):
    sc, pet, spirito = _evocazione_e_comando(client, master)
    assert _ha(sc["state"]["combattenti"][pet]) and not _ha(sc["state"]["combattenti"][spirito])


def test_un_talento_estende_il_comando_alle_evocazioni(client, master):
    r = client.post("/api/abilita", json={"tipo": "passiva", "nome": "Domatore di spiriti",
                                          "flags": ["comanda_evocazioni"]}, headers=master)
    assert r.status_code == 201, r.text
    aid = next(x for x in r.json()["abilita"] if x["nome"] == "Domatore di spiriti")["id"]
    _ok(client.post(f"/api/abilita/portatori/pg/{KELVIN}", json={"abilita_id": aid, "grado": 1}, headers=master), 201)
    sc, pet, spirito = _evocazione_e_comando(client, master)
    assert _ha(sc["state"]["combattenti"][pet]) and _ha(sc["state"]["combattenti"][spirito])


def test_fuori_scontro_raggiunge_i_pet_con_il_padrone(client, master):
    cmd = _comando(client, master)
    sp = specie(client, master)
    zanna = lega(client, master, pg=KELVIN, specie_id=sp, nome="Zanna")["id"]
    p1 = login(client, "giocatore1")
    corpo = {"chi": {"tipo": "pg", "id": KELVIN}, "abilita": cmd, "bersagli": [], "modo": "applica"}
    _ok(client.post("/api/gesto", json=corpo, headers=p1))
    with SessionLocal() as db:
        assert db.scalar(select(StatusIstanza.id).where(StatusIstanza.creatura_id == zanna)) is not None
    # affidato a una stalla non è più con lui: nessun pet da comandare
    _ok(client.post(f"/api/famigli/pg/{KELVIN}/{zanna}/affida", json={"stalla_id": _stalla(client, master)},
                    headers=p1))
    r = client.post("/api/gesto", json=corpo, headers=p1)
    assert r.status_code == 422 and "non ha pet da comandare" in r.json()["detail"]


def test_la_descrizione_dice_i_propri_pet():
    m = MECH.Mech.model_validate(M(EFF("status_applica", lato="pet", status="Potenziato", valore=25, turni=2),
                                   tipo="skill", mp=10))
    assert "a un proprio pet" in MECH.describe_effect(m.effetti[0])
    m = MECH.Mech.model_validate(M(EFF("status_applica", lato="pet", forma="tutti", status="Potenziato", valore=25,
                                       turni=2), tipo="skill", mp=10))
    assert "a tutti i propri pet" in MECH.describe_effect(m.effetti[0])
