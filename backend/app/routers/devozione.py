"""La devozione (D137). Solo Master.

Il Master rende un PG o un PNG devoto di un dio del catalogo, e gli toglie la devozione, come gli dà e gli toglie un
titolo. Un portatore può essere devoto di più dei. Finché è devoto riceve ciò che il dio concede, con le regole di
ogni concessione (vincolata o no, D80). Ciò che un dio dà si scrive nell'editor degli dei (routers/catalogo.py).

Le risposte sono la scheda del PG (`character`) o il PNG (`npc`), con le note di ciò che è successo. Le rotte
traducono soltanto: tutto passa da app/devozione.py.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from .. import devozione
from .. import risposte as RISP
from ..accesso import esemplare_esistente, pg_esistente, png_esistente
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from ..rotte import esemplare, fai, png, scheda

router = APIRouter(prefix="/api/devozione", tags=["devozione"], dependencies=[Depends(require_master)])


class DaiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dio_id: int


@router.post("/pg/{char_id}", status_code=201, responses=RISP.forma(RISP.EsitoDevozionePg, 201))
def dai_pg(char_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il personaggio diventa devoto del dio: ciò che il dio concede in modo non vincolato gli viene consegnato, e
    resta; il vincolato vale finché è devoto (D80)."""
    c = pg_esistente(db, char_id)
    _, note = fai(devozione.DevozioneNonValida, devozione.dai, db, c, data.dio_id, applicata_da=user.id)
    return scheda(db, c, note)


@router.delete("/pg/{char_id}/{dio_id}", responses=RISP.forma(RISP.EsitoDevozionePg))
def togli_pg(char_id: int, dio_id: int, db: Session = Depends(get_db)):
    """Toglie la devozione: smette di valere ciò che il dio concede in modo vincolato. Ciò che ha consegnato resta."""
    c = pg_esistente(db, char_id)
    return scheda(db, c, fai(devozione.DevozioneNonValida, devozione.togli, db, c, dio_id))


@router.post("/png/{npc_id}", status_code=201, responses=RISP.forma(RISP.EsitoDevozionePng, 201))
def dai_png(npc_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lo stesso per un PNG."""
    n = png_esistente(db, npc_id)
    _, note = fai(devozione.DevozioneNonValida, devozione.dai, db, n, data.dio_id, applicata_da=user.id)
    return png(db, n, note)


@router.delete("/png/{npc_id}/{dio_id}", responses=RISP.forma(RISP.EsitoDevozionePng))
def togli_png(npc_id: int, dio_id: int, db: Session = Depends(get_db)):
    n = png_esistente(db, npc_id)
    return png(db, n, fai(devozione.DevozioneNonValida, devozione.togli, db, n, dio_id))


@router.post("/creatura/{esemplare_id}", status_code=201, responses=RISP.forma(RISP.EsitoEsemplare, 201))
def dai_creatura(esemplare_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lo stesso per un esemplare di creatura (D522)."""
    e = esemplare_esistente(db, esemplare_id)
    _, note = fai(devozione.DevozioneNonValida, devozione.dai, db, e, data.dio_id, applicata_da=user.id)
    return esemplare(db, e, note)


@router.delete("/creatura/{esemplare_id}/{dio_id}", responses=RISP.forma(RISP.EsitoEsemplare))
def togli_creatura(esemplare_id: int, dio_id: int, db: Session = Depends(get_db)):
    e = esemplare_esistente(db, esemplare_id)
    return esemplare(db, e, fai(devozione.DevozioneNonValida, devozione.togli, db, e, dio_id))
