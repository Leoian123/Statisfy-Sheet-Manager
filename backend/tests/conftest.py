import os
import sys
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="statisfy-test-"))
os.environ["STATISFY_DB_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["STATISFY_BCRYPT_ROUNDS"] = "4"
os.environ["STATISFY_SECRET_FILE"] = str(_tmp / "secret_key")  # niente file nella cartella backend durante i test
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.auth import login_limiter  # noqa: E402
from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import reset  # noqa: E402


@pytest.fixture
def client():
    reset()
    login_limiter.reset()
    with TestClient(app) as c:
        yield c
    engine.dispose()


def pre_alembic(url: str) -> None:
    """Riporta un DB di test com'era prima del passo 1: schema della revisione iniziale e niente Alembic.
    Serve a provare l'adozione dei DB vecchi."""
    from alembic import command
    from sqlalchemy import MetaData, Table, create_engine, pool

    from migrations.runner import _config
    eng = create_engine(url, poolclass=pool.NullPool)
    try:
        with eng.connect() as c:
            command.downgrade(_config(c), "0001")
        with eng.begin() as c:
            Table("alembic_version", MetaData(), autoload_with=c).drop(c)
    finally:
        eng.dispose()


# Per i test delle regole pure, che non hanno un database: gli id del catalogo sono finti ma coerenti.
_ID_STAT = {"STR": 1, "DEX": 2, "VIT": 3, "INT": 4}
CONTESTI_FINTI = {"combattimento": 201, "fuori": 202, "meditazione": 203}


def definizioni_seed() -> list[dict]:
    """Le risorse di partenza del catalogo (app.risorse.SEED_RISORSE) nella forma che `rules` legge, senza database."""
    from app.risorse import SEED_RISORSE
    ris = {s["codice"]: 101 + i for i, s in enumerate(SEED_RISORSE)}
    ctx = list(CONTESTI_FINTI.values())

    def formula(base, termini, fonte="Regole"):
        return {"base": base, "fonte": fonte, "termini": [
            {"stat_id": None if ref.endswith(" max") else _ID_STAT.setdefault(ref, 50 + len(_ID_STAT)),
             "risorsa_id": ris[ref[:-4]] if ref.endswith(" max") else None, "ref": ref.removesuffix(" max"),
             "molt": molt, "div": div} for ref, molt, div in termini]}
    out = []
    for s in SEED_RISORSE:
        mx = formula(*s["max"], s.get("fonte") or "Regole")
        out.append({"id": ris[s["codice"]], "code": s["codice"].lower(), "codice": s["codice"], "name": s["nome"],
                    "colore": s["colore"], "di_sistema": s["di_sistema"], "note": s.get("descrizione"),
                    "segue": [t["stat_id"] for t in mx["termini"]] if s.get("segue_statistica") else [], "max": mx,
                    "regen": [{"id": 1000 + ris[s["codice"]] * 10 + i, "contesto_id": ctx[i], "ogni": ogni or 6,
                               "chiave": chiave, "etichetta": etichetta, "unita": unita, "formula": formula(*f)}
                              for i, ogni, f, chiave, etichetta, unita in s["regen"]]})
    return out


def con_risorse(c: dict) -> dict:
    """Una scheda scritta a mano in un test (solo `stats` con i codici) come la preparano le API: ogni riga di
    statistica con il suo id e la scheda con le risorse che possiede (quelle di partenza del catalogo)."""
    from app import rules
    defs = definizioni_seed()
    stats = [{**r, "stat_id": r.get("stat_id", _ID_STAT.setdefault(r["code"], 50 + len(_ID_STAT)))} for r in c.get("stats") or []]
    return {**c, "stats": stats, "risorse": rules.owned_resources(defs, stats)}


def sfere_seed() -> list[dict]:
    """Le sfere di partenza del catalogo (app.sfere.seed_righe) nella forma che `rules` legge, senza database."""
    from app.sfere import seed_righe
    righe = seed_righe()
    ids = {r["codice"]: 301 + i for i, r in enumerate(righe)}
    return [{"id": ids[r["codice"]], "key": r["codice"], "name": r["codice"], "it": r["elemento"], "field": r["campo"],
             "flags": ["sfera_pura"] if r["pura"] else [], "compat": r["compat_predefinita"],
             "giudizi": {ids[k]: g for k, g in r["giudizi"].items()}, "nota": r["nota_compat"],
             "meta": {"name": r["metamagia"][0], "text": r["metamagia"][1]} if r["metamagia"] else None,
             "tipo_danno": r["tipo_danno"], "analoga_id": None, "opposta_id": None, "note_gradi": None,
             "archiviata": False} for r in righe]


def dei_seed() -> list[dict]:
    """Gli dei di partenza del catalogo (app.dei.SEED_DEI) nella forma che `rules` legge, senza database."""
    from app.dei import SEED_DEI
    return [{**g, "id": 401 + i, "origin": bool(g.get("origin")), "archiviata": False} for i, g in enumerate(SEED_DEI)]


def status_seed() -> dict:
    """Gli status di partenza del catalogo (app.status.seed_righe) nella forma che il motore legge, senza database."""
    from app import status
    righe = status.seed_righe()
    ids = {r["nome"]: 501 + i for i, r in enumerate(righe)}
    return status.tabella([{
        "id": ids[r["nome"]], "nome": r["nome"], "descrizione": r["descrizione"], "parent_id": None,
        "catena": [ids[r["nome"]]], "categoria": r["categoria"], "polarita": r["polarita"], "durata_suggerita_s": None,
        "stack_max": r["stack_max"], "soglia": r["soglia"], "diventa_id": ids.get(r["diventa"]), "mech": None,
        "dispellabile": r["dispellabile"], "tipo_danno": r["tipo_danno"], "flags": sorted(r["flags"]),
        "flags_propri": sorted(r["flags"]), "alias": [], "archiviata": False} for r in righe])


def senza_id_risorse(scheda: dict) -> dict:
    """L'uscita di un PG senza gli id delle risorse del catalogo: cambiano se il catalogo è ricreato in un altro
    ordine (seed di sviluppo o revisione), mentre tutto il resto deve restare identico."""
    return {**scheda, "risorse": [{k: v for k, v in r.items() if k != "id"} for r in scheda.get("risorse") or []]}


def login(client, username, password=None):
    r = client.post("/api/auth/login", json={"username": username, "password": password or username})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture
def master(client):
    return login(client, "master")


@pytest.fixture
def p1(client):
    return login(client, "giocatore1")


@pytest.fixture
def p2(client):
    return login(client, "giocatore2")
