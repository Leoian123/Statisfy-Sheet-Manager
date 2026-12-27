"""Import ed export JSON del catalogo (D355, Mondo → Catalogo → Import/Export). Solo Master.

- `GET /api/catalogo/export`: tutto il catalogo in un file JSON (app/catalogo_json.py, formato e versione).
- `POST /api/catalogo/import` (multipart: `file`, `modo` = aggiorna | salta, `applica` = vero | falso): senza
  `applica` è la **prova a secco** e non scrive nulla; con `applica` scrive tutto in una transazione sola, ma solo se
  nessuna voce ha errori. La risposta è sempre il rapporto: che cosa crea, che cosa cambia, che cosa non trova (gli
  abbozzi), gli errori voce per voce. Il file è multipart per stare nel limite di 6 MB (il JSON ne ha 1).
"""
from __future__ import annotations

import json
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from .. import catalogo_json as CJ, esempi_lavoro
from ..auth import require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/catalogo", tags=["catalogo"], dependencies=[Depends(require_master)])


@router.get("/export")
def esporta(db: Session = Depends(get_db)):
    """Il catalogo intero, da scaricare: `catalogo-AAAA-MM-GG.json`."""
    return JSONResponse(CJ.esporta(db), headers={
        "Content-Disposition": f'attachment; filename="catalogo-{date.today().isoformat()}.json"'})


def _non_finito(testo: str):
    raise ValueError(f"numero non valido: {testo}")


@router.post("/import")
async def importa(file: UploadFile = File(...), modo: Literal["aggiorna", "salta"] = Form("aggiorna"),
                  applica: bool = Form(False), db: Session = Depends(get_db),
                  user: User = Depends(require_master)):
    grezzo = await file.read()
    try:
        dati = json.loads(grezzo.decode("utf-8-sig"), parse_constant=_non_finito)
    except (UnicodeDecodeError, ValueError) as ex:
        raise HTTPException(422, f"Il file non è un JSON valido: {ex}.") from None
    try:
        return CJ.importa(db, dati, modo=modo, applica=applica, master_id=user.id)
    except CJ.FileNonValido as ex:
        raise HTTPException(422, str(ex)) from None


@router.post("/esempi-lavoro")
def carica_esempi(applica: bool = Form(False), db: Session = Depends(get_db), user: User = Depends(require_master)):
    """Gli esempi del crafting che questo gioco non ha (app/esempi_lavoro.py). Come l'import: senza `applica` è la prova a
    secco, e la risposta è lo stesso rapporto."""
    return esempi_lavoro.carica(db, applica=applica, master_id=user.id)
