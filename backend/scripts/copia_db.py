"""La copia di sicurezza del database, anche mentre il server lo usa (D726-T). Dalla cartella backend:

    .venv\\Scripts\\python -m scripts.copia_db DB CARTELLA [SECONDA_CARTELLA] [--tieni 14]

Scrive `statisfy-AAAA-MM-GG-hhmmss.db`, la rilegge per controllarla e poi toglie le più vecchie oltre `--tieni`: una
copia rotta non ne fa mai sparire una buona. Tocca solo i file con quel nome. Il database si apre in sola lettura.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

NOME = re.compile(r"statisfy-\d{4}-\d{2}-\d{2}-\d{6}\.db")


class CopiaFallita(RuntimeError):
    pass


def controlla(f: Path) -> None:
    try:
        with closing(sqlite3.connect(f"{f.resolve().as_uri()}?mode=ro", uri=True)) as c:
            esito = c.execute("PRAGMA integrity_check").fetchone()[0]
    except sqlite3.DatabaseError as e:
        esito = str(e)
    if esito != "ok":
        raise CopiaFallita(f"La copia {f} non è integra: {esito}")


def _riponi(provvisoria: Path, finale: Path, tieni: int) -> None:
    controlla(provvisoria)
    provvisoria.replace(finale)
    copie = sorted(p for p in finale.parent.iterdir() if NOME.fullmatch(p.name))
    for vecchia in copie[:-tieni]:
        vecchia.unlink()


def copia(db: Path, cartelle: list[Path], tieni: int = 14, adesso: datetime | None = None) -> list[Path]:
    """Una copia di `db` in ogni cartella; ritorna i file scritti."""
    if tieni < 1:
        raise CopiaFallita("Si tiene almeno una copia.")
    if not db.is_file():
        raise CopiaFallita(f"Il database {db} non c'è.")
    nome = f"statisfy-{adesso or datetime.now():%Y-%m-%d-%H%M%S}.db"
    fatte: list[Path] = []
    for cartella in cartelle:
        cartella.mkdir(parents=True, exist_ok=True)
        provvisoria = cartella / (nome + ".parziale")
        try:
            if fatte:
                shutil.copyfile(fatte[0], provvisoria)
            else:
                with closing(sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)) as da, \
                        closing(sqlite3.connect(provvisoria)) as a:
                    da.backup(a)
            _riponi(provvisoria, cartella / nome, tieni)
        finally:
            provvisoria.unlink(missing_ok=True)
        fatte.append(cartella / nome)
    return fatte


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Copia di sicurezza del database.")
    p.add_argument("db", type=Path)
    p.add_argument("cartelle", type=Path, nargs="+")
    p.add_argument("--tieni", type=int, default=14)
    a = p.parse_args(argv)
    try:
        for f in copia(a.db, a.cartelle, a.tieni):
            print(f"Copia: {f}")
    except (CopiaFallita, OSError, sqlite3.Error) as e:
        print(f"Copia non riuscita: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
