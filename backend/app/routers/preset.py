"""I preset dei PNG nel catalogo (D515, P-6; Mondo › Catalogo › Preset, solo Master).

Un preset è una voce del catalogo che compone per id pezzi che esistono già: l'aspetto (un'etichetta), il preset da cui
eredita, i campi dello strato (`dati`: fasce, scale, testi, stile dei nomi `nomi`, gruppi da pescare), le FONTE e
PROPOSTA (`fonti`), i pezzi (spunti, abilità con la fascia di grado, oggetti, status; gruppo, peso, probabilità) e
l'ambito (razza, tipo di possedimento, altro preset, organizzazione, possedimento). Salvare passa dal controllo del
motore (`app/png/controlla.py`): un preset che il motore non sa leggere non si salva.

Le rotte traducono soltanto: tutto passa da app/preset.py.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import preset
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/preset", tags=["preset"], dependencies=[Depends(require_master)])


class PresetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    aspetto_id: int | None = None
    eredita_id: int | None = None
    base: bool | None = None
    dati: dict[str, Any] | None = None
    fonti: dict[str, str] | None = None
    pezzi: list[dict[str, Any]] | None = Field(None, max_length=preset.MAX_PEZZI)
    ambiti: list[dict[str, Any]] | None = Field(None, max_length=preset.MAX_AMBITI)


class PresetModifica(PresetIn):
    """Cambiano solo i campi presenti; pezzi e ambiti si mandano interi."""
    nome: str | None = Field(None, min_length=1, max_length=120)


def _sezione(db: Session, **extra) -> dict:
    return {**extra, "preset": preset.definizioni(db), **preset.per_editor(db)}


def _errore(ex: Exception) -> HTTPException:
    return HTTPException(404 if str(ex) == "Preset non trovato." else 422, str(ex))


@router.get("", responses=RISP.forma(RISP.SezPreset))
def catalogo(db: Session = Depends(get_db)):
    """I preset (archiviati compresi) e ciò fra cui l'editor sceglie."""
    return _sezione(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.SezPreset, 201))
def crea(data: PresetIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    try:
        p, note = preset.crea(db, campi.pop("nome"), descrizione=campi.pop("descrizione", None), creata_da=user.id,
                              **campi)
    except preset.PresetNonValido as ex:
        db.rollback()
        raise _errore(ex) from None
    db.commit()
    return _sezione(db, id=p.voce_id, note=note)


@router.patch("/{preset_id}", responses=RISP.forma(RISP.SezPreset))
def modifica(preset_id: int, data: PresetModifica, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if "nome" in campi and campi["nome"] is None:
        raise HTTPException(422, "«nome» non può essere vuoto.")
    try:
        _, note = preset.modifica(db, preset_id, creata_da=user.id, **campi)
    except preset.PresetNonValido as ex:
        db.rollback()
        raise _errore(ex) from None
    db.commit()
    return _sezione(db, id=preset_id, note=note)


@router.post("/{preset_id}/archivia", responses=RISP.forma(RISP.SezPreset))
def archivia(preset_id: int, db: Session = Depends(get_db)):
    """Un preset archiviato non si applica più a chi nasce; chi ne è nato lo ricorda. Nulla si cancella."""
    return _stato(db, preset_id, True)


@router.post("/{preset_id}/ripristina", responses=RISP.forma(RISP.SezPreset))
def ripristina(preset_id: int, db: Session = Depends(get_db)):
    return _stato(db, preset_id, False)


def _stato(db: Session, preset_id: int, archiviata: bool) -> dict:
    try:
        preset.archivia(db, preset_id, archiviata)
    except preset.PresetNonValido as ex:
        raise _errore(ex) from None
    db.commit()
    return _sezione(db, id=preset_id)
