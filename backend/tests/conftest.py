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
