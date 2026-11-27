"""Genera `docs/migrazione/SCHEMA_TABELLE.md` dai modelli (app/models.py): tabelle, colonne, chiavi, vincoli, indici.

Il file generato è la descrizione esatta dello schema in vigore; `SCHEMA.md` resta per le spiegazioni. Non si scrive
a mano: dopo una revisione che cambia lo schema, dalla cartella backend:

    .venv\\Scripts\\python -m scripts.schema_md

Un test (tests/test_schema_generato.py) fallisce se il file non è aggiornato.
"""
from __future__ import annotations

import pathlib
import sys

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, UniqueConstraint

from app import models  # noqa: F401  (registra le tabelle)
from app.db import Base

FILE = pathlib.Path(__file__).resolve().parents[2] / "docs" / "migrazione" / "SCHEMA_TABELLE.md"


def _testo(x) -> str:
    return " ".join(str(x).split())


def _default(col) -> str:
    if col.server_default is not None:
        return _testo(getattr(col.server_default, "arg", col.server_default))
    if col.default is not None and getattr(col.default, "is_scalar", False):
        return repr(col.default.arg)
    return ""


def genera() -> str:
    righe = [
        "# Tabelle dello schema (generato)",
        "",
        "Generato da `backend/scripts/schema_md.py` a partire da `app/models.py`. **Non modificarlo a mano**: dopo una",
        "revisione che cambia lo schema si rigenera (`.venv\\Scripts\\python -m scripts.schema_md` da `backend/`).",
        "Le spiegazioni sono in [SCHEMA.md](SCHEMA.md).",
        "",
        "Tabelle: " + ", ".join(f"`{t}`" for t in sorted(Base.metadata.tables)) + ".",
        "",
    ]
    for nome in sorted(Base.metadata.tables):
        t = Base.metadata.tables[nome]
        righe += [f"## `{nome}`", "", "| Colonna | Tipo | Vuota | Predefinito | Chiave |", "|---|---|---|---|---|"]
        fk_di: dict[str, set[str]] = {}  # una colonna può stare in più chiavi esterne (anche composte)
        for c in t.constraints:
            if isinstance(c, ForeignKeyConstraint):
                for col, el in zip(c.columns, c.elements):
                    regola = f" ON DELETE {c.ondelete}" if c.ondelete else ""
                    fk_di.setdefault(col.name, set()).add(f"→ `{el.target_fullname}`{regola}")
        for col in t.columns:
            chiave = " ".join(x for x in ("PK" if col.primary_key else "", "; ".join(sorted(fk_di.get(col.name, ())))) if x)
            righe.append(f"| `{col.name}` | {_testo(col.type)} | {'sì' if col.nullable and not col.primary_key else 'no'} "
                         f"| {_default(col).replace('|', '¦')} | {chiave} |")
        vincoli = []
        for c in sorted(t.constraints, key=lambda c: str(c.name or "")):
            if isinstance(c, CheckConstraint):
                vincoli.append(f"- CHECK `{c.name}`: `{_testo(c.sqltext)}`")
            elif isinstance(c, UniqueConstraint):
                vincoli.append(f"- UNIQUE `{c.name}`: " + ", ".join(f"`{x.name}`" for x in c.columns))
        for i in sorted(t.indexes, key=lambda i: str(i.name)):
            vincoli.append(f"- {'UNIQUE INDEX' if i.unique else 'INDEX'} `{i.name}`: " + ", ".join(f"`{x.name}`" for x in i.columns))
        if vincoli:
            righe += ["", *vincoli]
        righe.append("")
    return "\n".join(righe)


def main() -> int:
    FILE.write_text(genera(), encoding="utf-8")
    print(f"Scritto {FILE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
