"""Le dotazioni del catalogo (D527, revisione 0131): una fonte che **ogni PG ha dalla nascita**, qualunque sia la sua
classe (il kit comune). È una voce di tipo `dotazione`, senza tabella propria: nome, descrizione e le sue concessioni.

Qui c'è solo la cura delle voci (elenco, crea, rinomina, archivia). Chi la detiene, che cosa riceve chi nasce e la
registrazione come fonte stanno in app/fonti_mondo.py; le concessioni si scrivono dalla rotta di ogni fonte
(`/api/fonti/dotazione/{id}/concessioni`, D515).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, concessioni
from .fonti_mondo import DOTAZIONE as TIPO
from .models import Character, Voce


def definizioni(db: Session) -> list[dict]:
    """Le dotazioni, archiviate comprese, per nome: [{id, nome, descrizione, stato, abbozzo, archiviata}]."""
    voci = db.scalars(select(Voce).where(Voce.tipo == TIPO).order_by(Voce.nome_norm, Voce.id))
    return [{"id": v.id, "nome": v.nome, "descrizione": v.descrizione or "", "stato": v.stato,
             "abbozzo": v.stato == "abbozzo", "archiviata": v.stato == "archiviata"} for v in voci]


def _esiste(db: Session, vid: int) -> Voce:
    v = db.get(Voce, vid)
    if v is None or v.tipo != TIPO:
        raise catalogo.VoceNonValida("Dotazione non trovata.")
    return v


def crea(db: Session, nome: str, *, descrizione: str | None = None, creata_da: int | None = None) -> Voce:
    return catalogo.crea(db, TIPO, nome, descrizione=descrizione, creata_da=creata_da, stato="definita")


_MANCA = object()


def modifica(db: Session, vid: int, *, nome=_MANCA, descrizione=_MANCA) -> Voce:
    """Cambia solo ciò che è indicato (una descrizione vuota la toglie)."""
    v = _esiste(db, vid)
    if nome is not _MANCA:
        catalogo.rinomina(db, v, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, v, descrizione)
    catalogo.definisci(db, v)
    return v


def archivia(db: Session, vid: int, archiviata: bool = True) -> list[str]:
    """Archiviata, nessun PG la ha più: le vincolate smettono di valere, ciò che è consegnato resta, e chi nasce non la
    riceve. Riportata, ogni PG la ha di nuovo; ciò che ha già ricevuto non gli torna (D173). Ritorna le note."""
    v = _esiste(db, vid)
    if archiviata == (v.stato == "archiviata"):
        return []
    pgs = list(db.scalars(select(Character).order_by(Character.id)))
    prima = {c.id: concessioni.istantanea(db, c) for c in pgs}
    catalogo.imposta_stato(db, v, archiviata)
    db.flush()
    return [n for c in pgs for n in concessioni.dopo_il_cambio(db, c, prima[c.id])]


def assicura_seed(db: Session) -> dict:
    """«Dotazione comune» e «Incantatore» vincolata su un DB nuovo: lo stesso seme della revisione 0131, per ultimo."""
    db.flush()
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0131_dotazione_e_partenza.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0131_da_app", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    out = modulo.semina(db.connection())
    db.expire_all()
    return out
