"""D502: «Dai EXP» del Master con l'anteprima e la conferma (app/routers/exp_master.py).

L'EXP si dà in aggiunta, con la stessa via della chiusura di uno scontro (`ricompense.dai_exp` → `rules.gain_exp`):
l'anteprima non cambia nulla, la conferma applica (level up compreso) e lascia la riga di ricompensa."""
from sqlalchemy import select

from app import regole, rules
from app.db import SessionLocal
from app.models import Character, Ricompensa

U = "/api/characters/1/exp"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _imposta(livello: int, exp_pct: float) -> None:
    with SessionLocal() as db:
        c = db.get(Character, 1)
        c.level, c.exp_pct = livello, exp_pct
        db.commit()


def _stato() -> tuple[int, float]:
    with SessionLocal() as db:
        c = db.get(Character, 1)
        return c.level, rules.num(c.exp_pct)


def test_l_anteprima_non_cambia_nulla(client, master):
    _imposta(3, 40)
    a = _ok(client.get(U, params={"quanta": 75}, headers=master))
    assert a == {"quanta": 75, "livello_prima": 3, "exp_pct_prima": 40, "livello_dopo": 4, "exp_pct_dopo": 15,
                 "livelli_guadagnati": 1}
    assert _stato() == (3, 40)
    with SessionLocal() as db:
        assert db.scalars(select(Ricompensa).where(Ricompensa.pg_id == 1)).first() is None


def test_la_conferma_aggiunge_l_exp(client, master):
    _imposta(3, 40)
    out = _ok(client.post(U, json={"quanta": 25, "motivo": "Ha salvato il villaggio"}, headers=master))
    assert out["livello_dopo"] == 3 and out["exp_pct_dopo"] == 65 and out["livelli_guadagnati"] == 0
    assert out["scheda"]["level"] == 3 and out["scheda"]["exp_pct"] == 65
    assert _stato() == (3, 65)
    with SessionLocal() as db:
        r = db.scalars(select(Ricompensa).where(Ricompensa.pg_id == 1)).one()
        assert r.exp_pct == 25 and r.scontro_id is None and r.incontro_id is None and r.assegnata_da is not None
        log = " ".join(str(x) for x in (db.get(Character, 1).combat or {}).get("log") or [])
    assert "EXP dal Master (Ha salvato il villaggio)" in log


def test_l_avanzo_fa_salire_come_alla_chiusura_dello_scontro(client, master):
    _imposta(9, 50)
    with SessionLocal() as db:
        atteso = rules.gain_exp(9, 50, 260, regole.exp(db))
    a = _ok(client.get(U, params={"quanta": 260}, headers=master))
    assert (a["livello_dopo"], a["exp_pct_dopo"], a["livelli_guadagnati"]) == (atteso["level"], atteso["exp_pct"],
                                                                               atteso["ups"])
    out = _ok(client.post(U, json={"quanta": 260}, headers=master))
    assert {k: out[k] for k in a} == a
    assert out["scheda"]["level"] == atteso["level"] and out["scheda"]["exp_pct"] == atteso["exp_pct"]
    assert _stato() == (atteso["level"], atteso["exp_pct"])
    assert "LEVEL UP" in out["riga"]


def test_il_giocatore_non_puo(client, master, p1):
    _imposta(3, 40)
    assert client.get(U, params={"quanta": 10}, headers=p1).status_code == 403
    assert client.post(U, json={"quanta": 10}, headers=p1).status_code == 403
    assert _stato() == (3, 40)


def test_la_validazione(client, master):
    for q in (0, -10, 100_001):
        assert client.get(U, params={"quanta": q}, headers=master).status_code == 422
        assert client.post(U, json={"quanta": q}, headers=master).status_code == 422
    r = client.post(U, json={"quanta": -5}, headers=master)
    assert "correzione" in r.json()["detail"]
    assert client.post(U, json={"quanta": 10, "motivo": "x" * 201}, headers=master).status_code == 422
    assert client.post(U, json={"quanta": 10, "altro": 1}, headers=master).status_code == 422
    assert client.get(U, headers=master).status_code == 422
    assert client.get("/api/characters/9999/exp", params={"quanta": 10}, headers=master).status_code == 404
