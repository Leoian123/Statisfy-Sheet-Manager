"""**Il mondo di partenza di un DB nuovo** (D289, D529): ciò che il file del catalogo non porta perché non è catalogo
(`catalogo_json.FUORI`), dal file `app/seme/mondo.json`: i regni con popoli, culti, mercato, cambi, relazioni e seggi, i
possedimenti con le loro misure, gli ambiti dei preset che li indicano, le fasce della vita, i mezzi di viaggio.

Lo chiama solo il seed (app/seed.py), dopo il catalogo: il file indica le voci per tipo e nome, e devono esserci già.
Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from . import catalogo, catalogo_json, memo
from .db import Base

FILE = Path(__file__).resolve().parent / "seme" / "mondo.json"


@lru_cache(maxsize=1)
def file_del_mondo() -> dict:
    """Il file del mondo, letto una volta per processo. Nessuno lo modifica."""
    return json.loads(FILE.read_text(encoding="utf-8"))


def semina(db: Session) -> None:
    """Scrive il mondo di partenza, una tabella per volta nell'ordine del file. Una tabella che ha già delle righe resta
    com'è: le fasce della vita e i mezzi di viaggio li scrivono anche le revisioni. Un DB che ha già un regno ha già il
    suo mondo."""
    dati = file_del_mondo()
    voce = Base.metadata.tables["voce"]
    nuovo = db.scalar(select(func.count()).select_from(voce).where(voce.c.tipo == "regno")) == 0
    if nuovo:
        for r in dati["voci"]:
            v = catalogo.crea(db, "regno", r["nome"], stato=r["stato"], descrizione=r["descrizione"])
            for a in r["alias"]:
                catalogo.aggiungi_alias(db, v, a)
    db.flush()
    memo.dimentica(db)
    # gli stessi riferimenti per nome del file del catalogo (D355)
    rif = catalogo_json.lettore(db)
    nati: dict[str, dict] = {"possedimento": {}, "seggio": {}}  # ciò che altre righe del file indicano per nome
    for nome, righe in dati["tabelle"].items():
        t = Base.metadata.tables[nome]
        # `preset_ambito` ha già gli ambiti che il catalogo porta: qui ci sono solo quelli verso il mondo
        vuota = nuovo if nome == "preset_ambito" else db.scalar(select(func.count()).select_from(t)) == 0
        if not vuota:
            continue
        for r in righe:
            valori = {}
            for k, x in r.items():
                dest = next((fk.column.table.name for fk in t.c[k].foreign_keys), None)
                valori[k] = nati[dest][tuple(x) if isinstance(x, list) else x] if dest in nati else rif.valore(t.c[k], x)
            if "creato_at" in t.c:
                valori["creato_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            pk = db.execute(insert(t).values(**valori)).inserted_primary_key[0]
            if nome == "possedimento":
                nati[nome][r["nome"]] = pk
            elif nome == "seggio":
                nati[nome][(r["regno_id"]["nome"], r["nome"])] = pk
    if rif.abbozzi:
        raise RuntimeError(f"Il file del mondo indica voci che il catalogo non ha: {rif.abbozzi}")
    memo.dimentica(db)
    db.expire_all()
