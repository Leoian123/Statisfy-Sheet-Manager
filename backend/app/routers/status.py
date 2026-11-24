"""Catalogo degli status e regole di combinazione (passo 6a; D4, D12). Solo Master.

Gli status si leggono; le regole di combinazione si creano e si tolgono. Una regola non applica nulla: quando in uno
scontro un combattente si trova addosso i due status, il sistema apre una richiesta di decisione
(`combinazione_status`) che il Master chiude da `POST /api/tickets/{id}/decisione`.
L'editor per creare e modificare gli status arriva con gli editor del catalogo: fino ad allora valgono quelli di
partenza.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from .. import status
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/status", tags=["status"], dependencies=[Depends(require_master)])


class RegolaIn(BaseModel):
    """Gli status si indicano con l'id oppure, come nelle meccaniche, con il nome: il nome diventa un id in un punto
    solo (`status.risolvi`). L'ordine dei primi due non conta."""
    model_config = ConfigDict(extra="forbid")
    status_a: int | str
    status_b: int | str
    risultato: int | str


def _catalogo(db: Session) -> dict:
    defs = status.definizioni(db)
    nome = {d["id"]: d["nome"] for d in defs}
    return {
        "status": [{k: d[k] for k in ("id", "nome", "descrizione", "parent_id", "categoria", "polarita",
                                      "durata_suggerita_s", "stack_max", "soglia", "diventa_id", "dispellabile",
                                      "tipo_danno", "flags", "flags_propri", "alias", "archiviata")} for d in defs],
        "combinazioni": [{**r, "a_nome": nome.get(r["a"]), "b_nome": nome.get(r["b"]),
                          "risultato_nome": nome.get(r["risultato"])} for r in status.regole(db)],
    }


@router.get("")
def catalogo(db: Session = Depends(get_db)):
    """Gli status del catalogo (con i flag ereditati da quello da cui derivano) e le regole di combinazione."""
    return _catalogo(db)


@router.post("/combinazioni", status_code=201)
def crea_combinazione(data: RegolaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    tab = status.per_scontro(db)
    ids = []
    for campo, rif in (("Primo status", data.status_a), ("Secondo status", data.status_b), ("Risultato", data.risultato)):
        sid = status.risolvi(tab, rif)
        if sid is None:
            raise HTTPException(422, f"{campo}: «{rif}» non è uno status del catalogo.")
        ids.append(sid)
    try:
        status.crea_regola(db, ids[0], ids[1], ids[2], creata_da=user.id)
    except status.StatusNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _catalogo(db)


@router.delete("/combinazioni/{regola_id}")
def elimina_combinazione(regola_id: int, db: Session = Depends(get_db)):
    if not status.elimina_regola(db, regola_id):
        raise HTTPException(404, "Regola di combinazione non trovata.")
    db.commit()
    return _catalogo(db)
