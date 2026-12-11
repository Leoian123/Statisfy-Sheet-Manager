"""I calendari (D261, D379, D380; app/calendari.py): come si legge l'orologio della campagna.

Ogni utente:
- `GET /api/calendari`: le definizioni dei calendari (il principale per primo), con la data dell'apertura dell'MMO già
  letta (`apertura`). Lo schermo le scarica una volta e scrive le date con la funzione gemella
  (`frontend/src/lib/calendario.ts`).
Il Master:
- `GET /api/calendari?archiviati=true`: anche gli archiviati;
- `POST /api/calendari` {nome, descrizione?, principale?, rapporto {num, den}, inizio {anno, mese, giorno, ora,
  minuto}, mesi [{nome, giorni}], settimana? [{nome}], settimana_apertura?, ere? [{nome, dall_anno, all_anno?}]};
- `PATCH /api/calendari/{id}` con gli stessi campi, ognuno facoltativo, più `archiviato`. Una riga di mesi,
  settimana o ere con il suo `id` resta la stessa riga (l'id è il riferimento); senza id nasce, quelle che mancano si
  tolgono. Le date sull'orologio non cambiano: cambia come si leggono.
- D510: `lune` [{id?, nome, ciclo_giorni, fase_zero, fasi?}] con gli stessi campi: le lune del calendario, facoltative.

Ogni utente (D510): `GET /api/calendari/luna?ora=` = la fase di ogni luna all'ora indicata (di partenza l'orologio
della campagna) e l'ora della prossima luna nuova e della prossima piena, per scrivere la data di un evento.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import calendari as CAL
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/calendari", tags=["calendari"])
master = [Depends(require_master)]


class RapportoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    num: int = Field(ge=1, le=CAL.MAX_RAPPORTO)
    den: int = Field(ge=1, le=CAL.MAX_RAPPORTO)


class InizioIn(BaseModel):
    """La data dell'apertura dell'MMO nel calendario: il mese è l'ordine (da 0), il giorno del mese da 1."""
    model_config = ConfigDict(extra="forbid")
    anno: int = Field(ge=0, le=CAL.MAX_ANNO)
    mese: int = Field(ge=0, le=CAL.MAX_MESI - 1)
    giorno: int = Field(ge=1, le=CAL.MAX_GIORNI_MESE)
    ora: int = Field(0, ge=0, le=23)
    minuto: int = Field(0, ge=0, le=59)


class MeseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    nome: str = Field(min_length=1, max_length=40)
    giorni: int = Field(ge=1, le=CAL.MAX_GIORNI_MESE)


class GiornoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    nome: str = Field(min_length=1, max_length=40)


class EraIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    nome: str = Field(min_length=1, max_length=80)
    dall_anno: int = Field(ge=0, le=CAL.MAX_ANNO)
    all_anno: int | None = Field(None, ge=0, le=CAL.MAX_ANNO)


class LunaIn(BaseModel):
    """D510: una luna. `fase_zero` = la frazione del ciclo all'ora zero dell'orologio (0 nuova, 0,5 piena)."""
    model_config = ConfigDict(extra="forbid")
    id: int | None = None
    nome: str = Field(min_length=1, max_length=40)
    ciclo_giorni: float = Field(gt=0, le=CAL.MAX_CICLO)
    fase_zero: float = Field(0, ge=0, lt=1)
    fasi: list[str] | None = Field(None, min_length=2, max_length=CAL.MAX_FASI)


class CalendarioModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=2000)
    principale: bool | None = None
    archiviato: bool | None = None
    rapporto: RapportoIn | None = None
    inizio: InizioIn | None = None
    mesi: list[MeseIn] | None = Field(None, min_length=1, max_length=CAL.MAX_MESI)
    settimana: list[GiornoIn] | None = Field(None, max_length=CAL.MAX_SETTIMANA)
    settimana_apertura: int | None = Field(None, ge=0, le=CAL.MAX_SETTIMANA - 1)
    ere: list[EraIn] | None = Field(None, max_length=200)
    lune: list[LunaIn] | None = Field(None, max_length=CAL.MAX_LUNE)


class CalendarioIn(CalendarioModifica):
    nome: str = Field(min_length=1, max_length=120)
    rapporto: RapportoIn
    inizio: InizioIn
    mesi: list[MeseIn] = Field(min_length=1, max_length=CAL.MAX_MESI)


def _fai(db: Session, fn, *args):
    try:
        return fn(*args)
    except CAL.CalendarioNonValido as e:
        db.rollback()
        msg = str(e)
        raise HTTPException(404 if "non trovat" in msg else 422, msg) from None


@router.get("", responses=RISP.forma(list[RISP.CalendarioApi]))
def elenco(archiviati: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if archiviati and user.role != "master":
        raise HTTPException(403, "Solo il Master vede i calendari archiviati.")
    return [{**d, "apertura": CAL.data(d, 0)} for d in CAL.definizioni(db, archiviati=archiviati)]


@router.get("/luna", responses=RISP.forma(RISP.CalendariLunaEsito))
def luna(ora: int | None = None, _user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D510: le lune di ogni calendario all'ora `ora` (vuota: l'orologio della campagna adesso)."""
    from .. import tempo
    adesso = tempo.ora_di_gioco(db)
    quando = adesso if ora is None else max(0, int(ora))
    return {"ora": quando, "lune": CAL.lune(db, quando)}


@router.post("", status_code=201, dependencies=master, responses=RISP.forma(RISP.CalendarioApi, 201))
def crea(data: CalendarioIn, db: Session = Depends(get_db)):
    c = _fai(db, CAL.crea, db, data.model_dump(exclude_none=True))
    db.commit()
    return CAL.api(db, c.voce_id)


@router.patch("/{cid}", dependencies=master, responses=RISP.forma(RISP.CalendarioApi))
def modifica(cid: int, data: CalendarioModifica, db: Session = Depends(get_db)):
    c = _fai(db, CAL.modifica, db, cid, data.model_dump(exclude_unset=True))
    db.commit()
    return CAL.api(db, c.voce_id)
