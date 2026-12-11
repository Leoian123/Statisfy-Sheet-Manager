"""Genera `frontend/openapi.json`: che cosa risponde ogni rotta, secondo i modelli di `app/risposte` (D530).

Da quel file `npm run tipi` (nella cartella `frontend`) genera i tipi TypeScript. I due file non si scrivono a mano:
dopo aver toccato un modello di risposta o un vocabolario che un modello usa, dalla cartella backend:

    .venv\\Scripts\\python -m scripts.openapi_json

e poi `npm run tipi` da `frontend/`. Due test falliscono se restano indietro (tests/test_contratto.py e
frontend/tests/tipi_generati.test.ts).

Dell'OpenAPI completo (`/openapi.json` del server) tiene solo le risposte: i corpi delle richieste, i parametri e le
descrizioni delle rotte cambiano spesso e al frontend non servono.
"""
from __future__ import annotations

import json
import os
import pathlib
import tempfile
from typing import Any

FILE = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "openapi.json"
_RIF = "#/components/schemas/"
METODI = ("get", "post", "put", "patch", "delete")


def _pulito(x: Any, nomi: bool = False) -> Any:
    """Lo schema senza i titoli che Pydantic ricava dai nomi. `nomi` = le chiavi sono nomi di campi, non di OpenAPI."""
    if isinstance(x, list):
        return [_pulito(y) for y in x]
    if not isinstance(x, dict):
        return x
    return {k: _pulito(v, nomi=not nomi and k == "properties") for k, v in x.items()
            if nomi or (k != "title" and not (k == "additionalProperties" and v is False))}


def _riferiti(x: Any) -> set[str]:
    if isinstance(x, list):
        return set().union(*map(_riferiti, x))
    if not isinstance(x, dict):
        return set()
    qui = {x["$ref"].removeprefix(_RIF)} if isinstance(x.get("$ref"), str) else set()
    return qui.union(*map(_riferiti, x.values()))


def contratto() -> dict[str, Any]:
    from app.main import app

    tutto = app.openapi()
    rotte: dict[str, Any] = {}
    for percorso, metodi in tutto["paths"].items():
        for metodo in METODI:
            risposte = (metodi.get(metodo) or {}).get("responses") or {}
            ok = {s: {"description": "", "content": {"application/json": {"schema": _pulito(c)}}}
                  for s, r in risposte.items() if s.startswith("2")
                  and (c := ((r.get("content") or {}).get("application/json") or {}).get("schema"))}
            if ok:
                rotte.setdefault(percorso, {})[metodo] = {"responses": ok}
    schemi, da_leggere, usati = tutto["components"]["schemas"], _riferiti(rotte), set()
    while da_leggere:
        nome = da_leggere.pop()
        if nome not in usati:
            usati.add(nome)
            da_leggere |= _riferiti(schemi[nome])
    return {"openapi": tutto["openapi"], "info": {"title": "STATISFY, le risposte", "version": "1"},
            "paths": dict(sorted(rotte.items())),
            "components": {"schemas": {n: _pulito(schemi[n]) for n in sorted(usati)}}}


def genera() -> str:
    return json.dumps(contratto(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    # l'app si importa ma nessun DB si apre; per sicurezza l'indirizzo è comunque quello di un file di prova
    os.environ.setdefault("STATISFY_DB_URL", f"sqlite:///{pathlib.Path(tempfile.gettempdir()).as_posix()}/contratto.db")
    FILE.write_text(genera(), encoding="utf-8", newline="\n")
    print(f"Scritto {FILE}")
