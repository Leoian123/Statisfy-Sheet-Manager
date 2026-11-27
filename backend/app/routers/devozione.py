"""La devozione (D137). Solo Master.

Il Master rende un PG o un PNG devoto di un dio del catalogo, e gli toglie la devozione, come gli dà e gli toglie un
titolo. Un portatore può essere devoto di più dei. Finché è devoto riceve ciò che il dio concede, con le regole di
ogni concessione (vincolata o no, D80). Ciò che un dio dà si scrive nell'editor degli dei (routers/catalogo.py).

Le risposte sono la scheda del PG (`character`) o il PNG (`npc`), con le note di ciò che è successo. Le rotte
traducono soltanto: tutto passa da app/devozione.py.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from .. import devozione
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, Npc, User
from ..serialize import character_out, npc_out

router = APIRouter(prefix="/api/devozione", tags=["devozione"], dependencies=[Depends(require_master)])


class DaiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dio_id: int


def _errore(ex: Exception) -> HTTPException:
    return HTTPException(404 if str(ex) == "Dio non trovato." else 422, str(ex))


def _pg(db: Session, char_id: int) -> Character:
    c = db.get(Character, char_id)
    if c is None:
        raise HTTPException(404, "Personaggio non trovato.")
    return c


def _png(db: Session, npc_id: int) -> Npc:
    n = db.get(Npc, npc_id)
    if n is None:
        raise HTTPException(404, "PNG non trovato.")
    return n


def _fai(db: Session, fn, *args, **kw):
    try:
        return fn(db, *args, **kw)
    except devozione.DevozioneNonValida as ex:
        db.rollback()
        raise _errore(ex) from None


def _scheda(db: Session, c: Character, note: list[str]) -> dict:
    db.commit()
    db.refresh(c)
    return {"character": character_out(c, master=True), "note": note}


def _npc(db: Session, n: Npc, note: list[str]) -> dict:
    db.commit()
    db.refresh(n)
    return {"npc": npc_out(n), "note": note}


@router.post("/pg/{char_id}", status_code=201)
def dai_pg(char_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il personaggio diventa devoto del dio: ciò che il dio concede in modo non vincolato gli viene consegnato, e
    resta; il vincolato vale finché è devoto (D80)."""
    c = _pg(db, char_id)
    _, note = _fai(db, devozione.dai, c, data.dio_id, applicata_da=user.id)
    return _scheda(db, c, note)


@router.delete("/pg/{char_id}/{dio_id}")
def togli_pg(char_id: int, dio_id: int, db: Session = Depends(get_db)):
    """Toglie la devozione: smette di valere ciò che il dio concede in modo vincolato. Ciò che ha consegnato resta."""
    c = _pg(db, char_id)
    return _scheda(db, c, _fai(db, devozione.togli, c, dio_id))


@router.post("/png/{npc_id}", status_code=201)
def dai_png(npc_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lo stesso per un PNG."""
    n = _png(db, npc_id)
    _, note = _fai(db, devozione.dai, n, data.dio_id, applicata_da=user.id)
    return _npc(db, n, note)


@router.delete("/png/{npc_id}/{dio_id}")
def togli_png(npc_id: int, dio_id: int, db: Session = Depends(get_db)):
    n = _png(db, npc_id)
    return _npc(db, n, _fai(db, devozione.togli, n, dio_id))
