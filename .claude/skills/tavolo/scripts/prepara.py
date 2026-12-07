"""Prepara il database del tavolo simulato, sempre FUORI dalla cartella backend: il DB vero non si tocca mai.

Uso (dalla radice del progetto, con il Python del venv del backend):
  backend/.venv/Scripts/python.exe .claude/skills/tavolo/scripts/prepara.py --modo seme
  backend/.venv/Scripts/python.exe .claude/skills/tavolo/scripts/prepara.py --modo copia

--modo seme   DB nuovo con i dati di seed (il mondo di esempio, gli utenti di sviluppo).
--modo copia  copia di backend/statisfy.db (aperto in sola lettura), portata all'ultima revisione.

In entrambi i casi crea l'account Master del tavolo «tavolo_master» con una password casuale, scritta in
credenziali.json accanto al DB (mai in chat). Il DB precedente va in archivio/ con data e ora.
Il server «tavolo-backend» (porta 8097) deve essere fermo: su Windows il file aperto non si sostituisce.
"""
import argparse
import datetime as dt
import json
import os
import secrets
import shutil
import socket
import sqlite3
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parents[4]
BACKEND = RADICE / "backend"
BASE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "statisfy-tavolo"
DB = BASE / "tavolo.db"
SEGRETO = BASE / "secret_key"
CREDENZIALI = BASE / "credenziali.json"
PORTA_BACKEND = 8097
MASTER = "tavolo_master"


def porta_occupata(porta: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def archivia() -> Path | None:
    if not DB.exists():
        return None
    arch = BASE / "archivio"
    arch.mkdir(parents=True, exist_ok=True)
    dest = arch / f"tavolo-{dt.datetime.now():%Y-%m-%d-%H%M%S}.db"
    shutil.move(DB, dest)
    return dest


def copia_db_vero() -> None:
    sorgente = BACKEND / "statisfy.db"
    if not sorgente.exists():
        sys.exit(f"Non trovo {sorgente}.")
    src = sqlite3.connect(f"file:{sorgente.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(DB)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--modo", choices=["seme", "copia"], default="seme")
    a = p.parse_args()

    if porta_occupata(PORTA_BACKEND):
        print(f"Il backend del tavolo è acceso (porta {PORTA_BACKEND}): fermalo prima (preview_stop).", file=sys.stderr)
        return 2
    BASE.mkdir(parents=True, exist_ok=True)
    vecchio = archivia()

    url = f"sqlite:///{DB.as_posix()}"
    os.environ["STATISFY_DB_URL"] = url          # prima di importare l'app: config legge l'ambiente all'import
    os.environ["STATISFY_SECRET_FILE"] = SEGRETO.as_posix()
    sys.path.insert(0, str(BACKEND))

    if a.modo == "copia":
        copia_db_vero()
        from migrations.runner import prepara
        prepara(url, copia=False)
    else:
        from app import seed
        seed.reset()

    from app import accounts, config
    from app.db import SessionLocal
    assert Path(config.DATABASE_URL.removeprefix("sqlite:///")).resolve() == DB.resolve(), "DB inatteso"

    pw = secrets.token_urlsafe(12)
    with SessionLocal() as db:
        if accounts.username_taken(db, MASTER):
            from sqlalchemy import select
            from app.auth import hash_password
            from app.models import User
            u = db.scalar(select(User).where(User.username == MASTER))
            u.password_hash = hash_password(pw)
        else:
            accounts.create(db, MASTER, pw, "master", "Master del tavolo")
        db.commit()

    CREDENZIALI.write_text(json.dumps({"master": {"username": MASTER, "password": pw},
                                       "modo": a.modo, "db": DB.as_posix(),
                                       "creato": dt.datetime.now().isoformat(timespec="seconds")},
                                      indent=2), encoding="utf-8")
    print(f"DB del tavolo pronto ({a.modo}): {DB}")
    if vecchio:
        print(f"Il DB precedente è in {vecchio}")
    print(f"Credenziali del Master del tavolo: {CREDENZIALI}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
