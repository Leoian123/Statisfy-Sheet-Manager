"""Il calendario (D379, D382; app/calendario.py): la lettura unica di ciò che è datato sull'orologio della campagna.

- `GET /api/calendario?da=&a=&pg_id=&genere=&entita=`: le voci della finestra [da, a] (secondi dell'orologio; di
  partenza un mese prima e tre dopo l'adesso), ognuna con la sua data nei calendari. Il Master vede tutto; con `pg_id`
  vede come quel PG. Il giocatore guarda con un suo PG (`pg_id`, altrimenti il primo): ciò che il PG sa (la visione,
  D382). `genere` (ripetibile) e `entita` (ripetibile, «tipo:id», es. `pg:3`, `regno:12`) filtrano.
- Gli eventi personali (D383, app/eventi.py): `GET /api/calendario/eventi` (quelli dei PG di chi chiede),
  `POST /api/calendario/eventi` {pg_id, testo, prossima_ora | tra_s, ogni_s, durata_s},
  `PATCH /api/calendario/eventi/{id}` (i campi inviati: testo, prossima_ora, ogni_s, durata_s),
  `DELETE /api/calendario/eventi/{id}`. Un evento di un PG non suo è 404. Il Master usa `/api/inneschi`.
- `POST /api/calendario/eventi/proposte` {pg_id, testo, prossima_ora | tra_s, ogni_s, durata_s, pubblico,
  motivazione}: la richiesta di un evento del mondo (decisione «evento»); accettata, l'evento nasce del mondo e il PG
  lo sa.
"""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import accesso, decisioni
from .. import calendario as CAL
from .. import eventi as EV
from .. import inneschi as IN
from .. import visione as V
from ..auth import current_user
from ..db import get_db
from ..errors import validate
from ..models import User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _names, _out, check_limits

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



# ---------------------------------------------------------------- gli eventi personali (D383)

class EventoDati(BaseModel):
    model_config = ConfigDict(extra="forbid")
    testo: str | None = Field(None, max_length=IN.TESTO_MAX)
    prossima_ora: int | None = Field(None, ge=0)
    ogni_s: int | None = Field(None, ge=1)
    durata_s: int | None = Field(None, ge=1, le=EV.DURATA_MAX)


class EventoIn(EventoDati):
    pg_id: int
    testo: str = Field(min_length=1, max_length=IN.TESTO_MAX)
    tra_s: int | None = Field(None, ge=0)


class PropostaIn(EventoIn):
    pubblico: bool = False
    motivazione: str = Field("", max_length=2000)


def _fai(db: Session, fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except EV.NonPermesso:
        db.rollback()
        raise HTTPException(404, "Evento non trovato.") from None
    except IN.InnescoConflitto as e:
        db.rollback()
        raise HTTPException(409, str(e)) from None
    except (IN.InnescoNonValido, decisioni.DecisioneNonValida) as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None


@router.get("/eventi")
def eventi(user: User = Depends(current_user), db: Session = Depends(get_db)):
    adesso = IN._adesso(db)
    return [IN.api(db, i, adesso) for i in EV.miei(db, user)]


@router.post("/eventi", status_code=201)
def crea_evento(data: EventoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = accesso.pg_visibile(db, user, data.pg_id) if user.role == "master" else accesso.mio_pg(db, user, data.pg_id)
    i = _fai(db, EV.crea_personale, db, pg, **data.model_dump(exclude={"pg_id"}))
    db.commit()
    return IN.api(db, i)


@router.patch("/eventi/{iid}")
def modifica_evento(iid: int, body: dict = Body(...), user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    data = validate(EventoDati, body)
    campi = {k: v for k, v in data.model_dump().items() if k in body}
    i = _fai(db, EV.modifica_personale, db, user, iid, **campi)
    db.commit()
    return IN.api(db, i)


@router.delete("/eventi/{iid}", status_code=204)
def elimina_evento(iid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _fai(db, EV.elimina_personale, db, user, iid)
    db.commit()


@router.post("/eventi/proposte", status_code=201)
def proponi_evento(data: PropostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Un giocatore propone un evento del mondo con un suo PG (D383): una richiesta di decisione «evento»."""
    contenuto = data.model_dump(mode="json", exclude={"motivazione"})
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        tk = _fai(db, EV.proponi, db, user, contenuto, _clean_text(data.motivazione).strip())
        db.commit()
        return _out(tk, _names(db), _chars(db), user)
