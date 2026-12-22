"""I presenti dei PG, la frontiera, il fermo, i contatti e i partecipanti degli eventi (D468–D474; solo il Master).

Tutto passa da app/presenti.py. Il giocatore non vede gli avvisi di contatto: l'azione che li ha fatti nascere è già
avvenuta e non si vieta mai (D473).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import presenti as PR
from .. import recupero as REC
from .. import risposte as RISP
from ..accesso import per_id
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, User

router = APIRouter(prefix="/api/presenti", tags=["presenti"])


def _pg(db: Session, pg_id: int) -> Character:
    c = per_id(db, Character, pg_id)
    if c is None:
        raise HTTPException(404, "Personaggio non trovato.")
    return c


@router.get("", responses=RISP.forma(RISP.QuadroPresenti))
def quadro(_: User = Depends(require_master), db: Session = Depends(get_db)):
    """**La plancia dei presenti** (D470): {orologio {ora, calendario}, frontiera {ora, calendario} | null,
    scarto_massimo_s, presenti: [{id, nome, ora, calendario, scarto (dalla frontiera), in_conta, conta, fermo,
    escluso_da {id, testo} | null, gruppo {id, nome} | null}], gruppi: [{id, nome, ora (comune; null se divergono),
    membri}], eventi: [{id, testo, inizio, durata_s, partecipanti}], avvisi_eventi: [{evento, inizio, avanti,
    indietro, testo}], contatti: [i contatti da decidere]}."""
    out = PR.quadro(db)
    db.commit()  # le righe dei presenti nate in lettura (un PG di prima): restano
    return out


class ContaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    in_conta: bool


@router.put("/{pg_id}/conta", responses=RISP.forma(RISP.QuadroPresenti))
def conta(pg_id: int, data: ContaIn, _: User = Depends(require_master), db: Session = Depends(get_db)):
    """D470: il Master toglie (`in_conta` falso) o rimette un PG nella conta della frontiera. D569: chi rientra ed è
    indietro riparte dalla frontiera, riposando; 409 se è fermo nel tempo (prima si sblocca)."""
    pg = _pg(db, pg_id)
    try:
        if data.in_conta:
            REC.rientra(db, pg)
        else:
            PR.imposta_conta(db, pg, False)
    except REC.RecuperoNonValido as e:
        db.rollback()
        raise HTTPException(409, str(e)) from None
    out = PR.quadro(db)
    db.commit()
    return out


class FermoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fermo: bool


@router.put("/{pg_id}/fermo", responses=RISP.forma(RISP.QuadroPresenti))
def fermo(pg_id: int, data: FermoIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """D471: il Master ferma un PG nel tempo (concede «Fermo nel tempo») o lo sblocca (toglie ogni status che lo
    ferma)."""
    c = _pg(db, pg_id)
    try:
        if data.fermo:
            PR.ferma(db, c, user.id)
        else:
            PR.sblocca(db, c)
    except PR.PresenteNonValido as e:
        raise HTTPException(409, str(e)) from None
    out = PR.quadro(db)
    db.commit()
    return out


@router.get("/contatti", responses=RISP.forma(list[RISP.Contatto]))
def contatti(tutti: bool = False, _: User = Depends(require_master), db: Session = Depends(get_db)):
    """D473: gli avvisi di contatto, da decidere (`tutti` = anche quelli decisi), i più recenti prima."""
    return [PR.contatto_api(db, c) for c in PR.contatti(db, tutti=tutti)]


class DecisioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scelta: Literal["canone", "paradosso", "backlash"]
    fascia: str | None = Field(None, max_length=20)
    nota: str = Field("", max_length=PR.NOTA_MAX)


@router.post("/contatti/{cid}/decisione", responses=RISP.forma(RISP.Contatto))
def decisione(cid: int, data: DecisioneIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """D473: il Master decide un contatto: `canone` (la contraddizione si accetta), `paradosso`, `backlash` (un
    backlash di Tempus della `fascia` scelta: lo status della fascia addosso a chi ha agito, D391)."""
    try:
        c = PR.decidi(db, cid, data.scelta, fascia=data.fascia, nota=data.nota, utente=user.id)
    except LookupError as e:
        raise HTTPException(404, str(e)) from None
    except PR.PresenteNonValido as e:
        raise HTTPException(422, str(e)) from None
    out = PR.contatto_api(db, c)
    db.commit()
    return out


class PartecipantiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_ids: list[int] = Field(default_factory=list, max_length=200)


@router.get("/eventi/{innesco_id}/partecipanti", responses=RISP.forma(RISP.PresentiEventiPartecipantiEsito))
def partecipanti(innesco_id: int, _: User = Depends(require_master), db: Session = Depends(get_db)):
    """D474: i PG che partecipano all'evento: {innesco_id, pg_ids}."""
    return {"innesco_id": innesco_id, "pg_ids": PR.partecipanti(db, innesco_id)}


@router.put("/eventi/{innesco_id}/partecipanti", responses=RISP.forma(RISP.PresentiEventiPartecipantiEsito))
def imposta_partecipanti(innesco_id: int, data: PartecipantiIn, _: User = Depends(require_master),
                         db: Session = Depends(get_db)):
    """D474: i PG che partecipano all'evento (un innesco «evento»), al posto di quelli di prima. Vuoto = nessuno
    dichiarato."""
    try:
        ids = PR.imposta_partecipanti(db, innesco_id, data.pg_ids)
    except LookupError as e:
        raise HTTPException(404, str(e)) from None
    except PR.PresenteNonValido as e:
        raise HTTPException(422, str(e)) from None
    db.commit()
    return {"innesco_id": innesco_id, "pg_ids": ids}


# ---------------------------------------------------------------- D541: il recupero di chi è indietro

def _suo(db: Session, user: User, pg_id: int) -> Character:
    pg = _pg(db, pg_id)
    if user.role != "master" and pg.owner_id != user.id:
        raise HTTPException(404, "Personaggio non trovato.")
    return pg


@router.get("/{pg_id}/recupero", responses=RISP.forma(RISP.RecuperoMete))
def mete_recupero(pg_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D541: il presente del PG e le mete per il salto (l'ora del mondo, il suo gruppo); per il suo giocatore e il
    Master."""
    out = REC.mete(db, _suo(db, user, pg_id))
    db.commit()  # la riga del presente nata in lettura (un PG di prima) resta
    return out


class RecuperoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fino_a: int = Field(ge=0)
    motivazione: str = Field("", max_length=2000)


@router.post("/{pg_id}/recupero", responses=RISP.forma(RISP.RecuperoRisposta))
def recupero(pg_id: int, data: RecuperoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Il salto a forfait** (D541): il giocatore lo chiede (una richiesta «recupero» per il Master); il Master lo
    fa subito. Il PG vive fino a `fino_a` riposando e con le sue routine approvate."""
    try:
        out = REC.chiedi(db, user, _suo(db, user, pg_id), data.fino_a, data.motivazione)
    except REC.RecuperoNonValido as e:
        raise HTTPException(422, str(e)) from None
    db.commit()
    return out

