"""Il calendario (D379, D382; app/calendario.py): la lettura unica di ciò che è datato sull'orologio della campagna.

- `GET /api/calendario?da=&a=&pg_id=&genere=&entita=`: le voci della finestra [da, a] (secondi dell'orologio; di
  partenza un mese prima e tre dopo l'adesso), ognuna con la sua data nei calendari. Il Master vede tutto; con `pg_id`
  vede come quel PG. Il giocatore guarda con un suo PG (`pg_id`, altrimenti il primo): ciò che il PG sa (la visione,
  D382). `genere` (ripetibile) e `entita` (ripetibile, «tipo:id», es. `pg:3`, `regno:12`) filtrano.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import accesso
from .. import calendario as CAL
from .. import visione as V
from ..auth import current_user
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/calendario", tags=["calendario"])


def _entita(valori: list[str]) -> list[tuple[str, int]]:
    out = []
    for x in valori:
        tipo, _, i = x.partition(":")
        if not tipo or not i.isdigit():
            raise HTTPException(422, f"Un'entità si scrive «tipo:id» (es. pg:3), non «{x}».")
        out.append((tipo, int(i)))
    return out


@router.get("")
def leggi(da: int | None = None, a: int | None = None, pg_id: int | None = None,
          genere: list[str] = Query(default_factory=list), entita: list[str] = Query(default_factory=list),
          user: User = Depends(current_user), db: Session = Depends(get_db)):
    if pg_id is not None:
        pg = accesso.pg_visibile(db, user, pg_id) if user.role == "master" else accesso.mio_pg(db, user, pg_id)
        lettore = V.Lettore(db, pg)
    elif user.role == "master":
        pg, lettore = None, V.Lettore(db, master=True)
    else:
        pgs = accesso.suoi_pg(db, user)
        if not pgs:
            raise HTTPException(404, "Nessun PG con cui guardare il calendario.")
        pg, lettore = pgs[0], V.Lettore(db, pgs[0])
    try:
        out = CAL.leggi(db, lettore, da=da, a=a, generi=genere or None, entita=_entita(entita) or None)
    except CAL.CalendarioNonValido as e:
        raise HTTPException(422, str(e)) from None
    out["pg"] = {"id": pg.id, "nome": pg.name} if pg is not None else None
    return out
