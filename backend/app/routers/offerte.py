"""L'offerta come pezzo (D500; app/offerte.py).

- `POST /api/offerte` {da, a, voci, missione_id?, nota?} → 201 l'offerta. Il giocatore offre a nome dei suoi PG; il
  Master anche a nome di un PNG, dal catalogo e con una missione.
- `GET /api/offerte?pg_id=&stato=&limit=` → le offerte (il giocatore: quelle dei suoi PG).
- `POST /api/offerte/{id}` {esito: accetta|rifiuta|ritira} → l'offerta e le note degli oggetti.
- `GET /api/offerte/destinatari?pg_id=` → {pg, npc, valute}: a chi si offre e le valute da chiedere in cambio. Il
  giocatore: gli altri PG e i PNG nella mappa dei legami del suo PG; il Master: tutti.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import offerte as OF
from .. import oggetti, png_nomi
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user
from ..db import get_db
from ..models import Character, Npc, User

router = APIRouter(prefix="/api/offerte", tags=["offerte"])


def _errore(e: Exception) -> HTTPException:
    if isinstance(e, OF.OffertaNonPermessa):
        return HTTPException(403, str(e))
    if isinstance(e, (OF.OffertaNonTrovata, LookupError)):
        return HTTPException(404, str(e))
    if isinstance(e, ValueError) and type(e).__name__ == "MissioneInConflitto":
        return HTTPException(409, str(e))
    return HTTPException(422, str(e))


def _png_visibili(db: Session, user: User, pg_id: int) -> set[int]:
    """I PNG nella mappa dei legami del PG (gli stessi di cui vede il gettone)."""
    from .legami import Ctx, vista  # la mappa è del router dei legami
    nodi = vista(Ctx(db), pg_id, user, db)["nodi"]
    return {int(n["key"][4:]) for n in nodi if str(n.get("key", "")).startswith("png:")}


@router.get("/destinatari", responses=RISP.forma(RISP.DestinatariOfferta))
def destinatari(pg_id: int | None = Query(None), user: User = Depends(current_user), db: Session = Depends(get_db)):
    pgs = list(db.scalars(select(Character).order_by(Character.id)))
    if user.role == "master" and pg_id is None:
        npcs = list(db.scalars(select(Npc).order_by(Npc.name)))
    else:
        if pg_id is None:
            raise HTTPException(422, "Di quale personaggio?")
        c = pg_visibile(db, user, pg_id)
        pgs = [x for x in pgs if x.id != c.id]
        vis = _png_visibili(db, user, c.id) if user.role != "master" else None
        npcs = [n for n in db.scalars(select(Npc).order_by(Npc.name)) if vis is None or n.id in vis]
    # chi chiede in cambio sceglie fra le valute della campagna (D327); il Master anche dal catalogo
    nome = (lambda n: n.name) if user.role == "master" and pg_id is None else png_nomi.Nomi(db, c)  # D508
    return {"pg": [{"id": x.id, "nome": x.name} for x in pgs], "npc": [{"id": n.id, "nome": nome(n)} for n in npcs],
            "valute": oggetti.valute(db)}


def _per_giocatore(db: Session, user: User, o, pg_id: int | None = None) -> dict:
    """D508: l'offerta con i nomi dei PNG che il PG del giocatore conosce (il suo PG fra le due parti, o `pg_id`)."""
    x = OF.out(db, user, o)
    if user.role == "master":
        return x
    pg = db.get(Character, pg_id) if pg_id is not None else next(
        (p for p in (OF.da_di(db, o), OF.a_di(db, o)) if isinstance(p, Character) and p.owner_id == user.id), None)
    return png_nomi.Nomi(db, pg).maschera(x) if pg is not None else x


@router.post("", status_code=201, responses=RISP.forma(RISP.Offerta, 201))
def crea(data: OF.OffertaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "master" and "creatura" in (data.da.tipo, data.a.tipo):  # un esemplare non si sceglie da qui
        raise HTTPException(403, "Per un esemplare offre e riceve il Master.")
    if user.role != "master" and data.a.tipo == "npc":
        if data.da.tipo != "pg":
            raise HTTPException(403, "Offri solo a nome dei tuoi personaggi.")
        pg_visibile(db, user, data.da.id)
        if data.a.id not in _png_visibili(db, user, data.da.id):
            raise HTTPException(404, "PNG non trovato.")
    try:
        o = OF.crea(db, user, data)
    except OF.ERRORI as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return _per_giocatore(db, user, o)


@router.get("", responses=RISP.forma(list[RISP.Offerta]))
def elenco(pg_id: int | None = Query(None), stato: Literal["aperta", "accettata", "rifiutata", "ritirata"] | None = None,
           limit: int = Query(50, ge=1, le=200), user: User = Depends(current_user), db: Session = Depends(get_db)):
    if pg_id is not None:
        pg_visibile(db, user, pg_id)
    return [_per_giocatore(db, user, o, pg_id) for o in OF.elenco(db, user, pg_id, stato, limit)]


class DecisioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    esito: Literal[*OF.ESITI]  # D554: anche «rimanda»


@router.post("/{oid}", responses=RISP.forma(RISP.OfferteNuovoEsito))
def decidi(oid: int, data: DecisioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        o = OF.offerta(db, oid)
        if user.role != "master":
            # il giocatore vede solo le offerte dei suoi PG: le altre non esistono per lui
            da, a = OF.da_di(db, o), OF.a_di(db, o)
            if not any(isinstance(x, Character) and x.owner_id == user.id for x in (da, a)):
                raise OF.OffertaNonTrovata("Offerta non trovata.")
        note = OF.decidi(db, user, o, data.esito)
    except OF.ERRORI as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return {**_per_giocatore(db, user, o), "note": note}
