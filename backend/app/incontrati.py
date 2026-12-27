"""**Chi ha incontrato chi** (D586, D586-T, revisione 0144): i PNG che un PG ha incontrato, uno per riga
(`png_incontrato`). Non è un incontro di combattimento (quello sta in app/incontri.py).

- **È un incontro**: essere stati nello stesso scontro (`nello_scontro`, a ogni salvataggio dello scontro), aver usato
  qualcosa l'uno sull'altro, nei due versi (`nel_gesto`), essere stati presentati dal Master (`presenta`).
- **Un PNG nascosto non è incontrato** finché il PG non lo scopre: serve vederlo almeno al grado «esiste» (la
  visione, app/visione.py). Se lo scopre durante lo scontro, la riga nasce al salvataggio dopo. La presentazione del
  Master non guarda la visione: la decide lui.
- **Incontrare non è sapere**: la riga non cambia nessun grado di visione. Il nome lo dà app/png_nomi.py.
- Resta il **primo** incontro, con l'ora di gioco del PG (il suo presente) e il modo. «Annulla» di uno scontro non lo
  toglie: lo toglie il Master (`togli`).

Solo questo modulo scrive la tabella. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import portatore as PT
from . import presenti, visione
from .accesso import per_id
from .models import _MODI_INCONTRO, Character, Npc, PngIncontrato

SCONTRO, GESTO, PRESENTATO = _MODI_INCONTRO
NOMI = {SCONTRO: "nello stesso scontro", GESTO: "uno ha usato qualcosa sull'altro", PRESENTATO: "presentato dal Master"}


class IncontroNonValido(ValueError):
    pass


def _segna(db: Session, pgs: Iterable[Character], npcs: Iterable[Npc], modo: str, *, anche_nascosti: bool = False) -> None:
    """Scrive le coppie che mancano. Una coppia già scritta resta com'è (conta il primo incontro)."""
    pgs = {p.id: p for p in pgs}
    npcs = {n.id: n for n in npcs}
    if not pgs or not npcs:
        return
    gia = set(db.execute(select(PngIncontrato.pg_id, PngIncontrato.npc_id).where(
        PngIncontrato.pg_id.in_(list(pgs)), PngIncontrato.npc_id.in_(list(npcs)))).tuples())
    for pid, pg in pgs.items():
        nuovi = [n for i, n in npcs.items() if (pid, i) not in gia]
        if nuovi and not anche_nascosti:
            lettore = visione.Lettore(db, pg)
            nuovi = [n for n in nuovi if lettore.grado(n) > visione.NULLA]
        if not nuovi:
            continue
        ora = presenti.presente(db, pg)
        db.add_all(PngIncontrato(pg_id=pid, npc_id=n.id, ora=ora, modo=modo,
                                 created_at=datetime.now(timezone.utc).isoformat(timespec="seconds")) for n in nuovi)
    db.flush()


def nello_scontro(db: Session, portatori: Iterable[Any]) -> None:
    """I PG e i PNG dello stesso scontro si sono incontrati (di un PNG, la personalità in scena: D590)."""
    portatori = [PT.volto(p) for p in portatori]
    _segna(db, [p for p in portatori if isinstance(p, Character)], [p for p in portatori if isinstance(p, Npc)], SCONTRO)


def nel_gesto(db: Session, attore: Any, bersagli: Iterable[Any], *, ignari: Iterable[Any] = ()) -> None:
    """Chi usa qualcosa e chi ne è bersaglio si sono incontrati, nei due versi; due bersagli fra loro no. Un PG fra gli
    `ignari`, a cui è arrivato solo qualcosa di nascosto, non ha incontrato nessuno (D717)."""
    ignari = {p.id for p in ignari if isinstance(p, Character)}
    attore, bersagli = PT.volto(attore), [PT.volto(b) for b in bersagli]
    if isinstance(attore, Character):
        _segna(db, [attore], [b for b in bersagli if isinstance(b, Npc)], GESTO)
    elif isinstance(attore, Npc):
        _segna(db, [b for b in bersagli if isinstance(b, Character) and b.id not in ignari], [attore], GESTO)


def di(db: Session, pg_id: int) -> list[int]:
    """I PNG che il PG ha incontrato, dal primo."""
    return list(db.scalars(select(PngIncontrato.npc_id).where(PngIncontrato.pg_id == pg_id).order_by(PngIncontrato.id)))


def per_api(db: Session, npc_id: int) -> list[dict]:
    """Per il Master: quali PG hanno incontrato il PNG, da quando e come."""
    if per_id(db, Npc, npc_id) is None:
        raise IncontroNonValido("PNG non trovato.")
    righe = db.execute(select(PngIncontrato, Character.name).join(Character, Character.id == PngIncontrato.pg_id)
                       .where(PngIncontrato.npc_id == npc_id).order_by(PngIncontrato.id))
    return [{"id": r.id, "pg_id": r.pg_id, "pg": nome, "npc_id": r.npc_id, "ora": r.ora, "modo": r.modo,
             "come": NOMI[r.modo]} for r, nome in righe]


def presenta(db: Session, npc_id: int, pg_ids: Iterable[int]) -> None:
    """Il Master presenta il PNG a quei PG."""
    n = per_id(db, Npc, npc_id)
    pgs = [per_id(db, Character, i) for i in pg_ids]
    if n is None or None in pgs:
        raise IncontroNonValido("PNG o personaggio non trovato.")
    _segna(db, pgs, [n], PRESENTATO, anche_nascosti=True)


def togli(db: Session, incontro_id: int) -> int:
    """Toglie un incontro segnato per sbaglio → il PNG. I legami che il giocatore ha già scritto restano."""
    r = per_id(db, PngIncontrato, incontro_id)
    if r is None:
        raise IncontroNonValido("Incontro non trovato.")
    npc_id = r.npc_id
    db.delete(r)
    db.flush()
    return npc_id
