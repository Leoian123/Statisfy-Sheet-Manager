"""La vista Mondo della sezione Economia (D607; app/mercato.py). Solo il Master: un giocatore del mercato vede la riga
nell'anteprima del suo scambio, e nient'altro.

- `GET /api/economia/mondo` → per ogni luogo con una taglia e ogni categoria di mercato: giro, scorta, pressione,
  spostamento del prezzo, fra quanto si riassorbe; più i pesi delle misure, i giri delle categorie e le tre regole.
- `POST /api/economia/mondo/pressione` → il Master scrive la pressione di un mercato, in valore (0 = la azzera), con un motivo.
- `PUT /api/economia/mondo/categorie/{id}` → il giro di una categoria di oggetti (vuoto = non è più di mercato).
- `PUT /api/economia/mondo/misure/{id}` → il peso di una misura nella taglia dei luoghi (vuoto = non conta).
- `GET /api/economia/mondo/mosse?luogo_id=&categoria_id=` → gli scambi e le correzioni che hanno mosso quel mercato.
- `POST /api/economia/mondo/ricostruisci` → riscrive la memoria della pressione dal registro.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import mercato, scambi
from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/economia/mondo", tags=["economia"])


class PressioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    luogo_id: int
    categoria_id: int
    valore: float = Field(0, ge=-mercato.VALORE_MAX, le=mercato.VALORE_MAX)
    motivo: str = Field(min_length=1, max_length=mercato.MOTIVO_MAX)


class NumeroIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    valore: float | None = Field(None, gt=0, le=mercato.VALORE_MAX)


def _errore(e: Exception) -> HTTPException:
    return HTTPException(404 if isinstance(e, mercato.MercatoNonTrovato) else 422, str(e))


@router.get("", responses=RISP.forma(RISP.Mondo))
def mondo(_: User = Depends(require_master), db: Session = Depends(get_db)):
    return mercato.mondo(db)


@router.get("/mosse", responses=RISP.forma(RISP.MosseMercato))
def mosse(luogo_id: int, categoria_id: int, user: User = Depends(require_master), db: Session = Depends(get_db)):
    try:
        fatti, altre = mercato.mosse(db, luogo_id, categoria_id)
    except mercato.MercatoNonValido as e:
        raise _errore(e) from None
    return {"altre": altre, "mosse": [
        {"scambio": scambi.scambio_out(db, user, f["scambio"]) if f["scambio"] is not None else None,
         "ritocco": {"motivo": r.motivo, "valore": r.valore, "ora_gioco": r.ora_gioco, "at": r.at}
         if (r := f["ritocco"]) is not None else None,
         "preme": float(f["preme"]) if f["preme"] is not None else None} for f in fatti]}


@router.post("/pressione", responses=RISP.forma(RISP.Mondo))
def pressione(data: PressioneIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    try:
        mercato.ritocca(db, user, data.luogo_id, data.categoria_id, data.valore, data.motivo)
    except mercato.MercatoNonValido as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return mercato.mondo(db)


@router.put("/categorie/{cid}", responses=RISP.forma(RISP.Mondo))
def giro(cid: int, data: NumeroIn, _: User = Depends(require_master), db: Session = Depends(get_db)):
    try:
        mercato.imposta_giro(db, cid, data.valore)
    except mercato.MercatoNonValido as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return mercato.mondo(db)


@router.put("/misure/{mid}", responses=RISP.forma(RISP.Mondo))
def peso(mid: int, data: NumeroIn, _: User = Depends(require_master), db: Session = Depends(get_db)):
    try:
        mercato.imposta_peso(db, mid, data.valore)
    except mercato.MercatoNonValido as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return mercato.mondo(db)


@router.post("/ricostruisci", responses=RISP.forma(RISP.RicostruzioneMercato))
def ricostruisci(_: User = Depends(require_master), db: Session = Depends(get_db)):
    righe = mercato.ricostruisci(db)
    db.commit()
    return {"righe": righe, "mondo": mercato.mondo(db)}
