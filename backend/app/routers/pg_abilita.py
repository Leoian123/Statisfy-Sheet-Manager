"""Le abilità dei personaggi (passo 7b; D1, D2, D20, D32). Solo Master.

Il Master dà a un PG o a un PNG un'abilità del catalogo, la toglie, ne corregge grado, percentuale e cicli chiusi,
apre un ramo, e aggiunge direttamente una variante o una specializzazione. Tutto passa da app/pg_abilita.py, il solo
punto che scrive le istanze e le particolarità: le stesse funzioni che dal passo 7d useranno le richieste di decisione.

Tutto si indica per id: il portatore, l'abilità del catalogo, l'istanza, la particolarità. Solo dentro la meccanica
di una particolarità si accettano ancora i nomi dei tipi di danno e degli status, come li scrive l'editor delle
meccaniche: diventano riferimenti in un punto solo (`abilita.mech_da_nomi`).

**Aprire un ramo** è dare al personaggio un'abilità che nel catalogo deriva da una che conosce già: l'istanza nasce
sotto quella della skill madre. Non c'è una rotta a parte.

Il giocatore non ha rotte qui: le abilità del suo PG gli arrivano con la scheda (`GET /api/characters/{id}`, campo
`abilita`). Usarle è il passo 7c.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import pg_abilita as PA
from .. import richieste_abilita as RA
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/abilita", tags=["abilita dei personaggi"], dependencies=[Depends(require_master)])

Tipo = Literal["pg", "npc"]


class DaiIn(BaseModel):
    """`abilita_id` = l'abilità del catalogo. Se è un ramo di una skill che il personaggio conosce, si apre il ramo."""
    model_config = ConfigDict(extra="forbid")
    abilita_id: int
    grado: int = Field(1, ge=1, le=99)
    pct: float = Field(0, ge=0, le=100, allow_inf_nan=False)


class ImpostaIn(BaseModel):
    """Cambiano solo i campi presenti."""
    model_config = ConfigDict(extra="forbid")
    grado: int | None = Field(None, ge=1, le=99)
    pct: float | None = Field(None, ge=0, le=100, allow_inf_nan=False)
    cicli_chiusi: int | None = Field(None, ge=0, le=PA.CICLI_MAX)


class ParticolaritaIn(BaseModel):
    """`mech` = ciò che la particolarità **aggiunge** alla base: solo `effetti`, `interazioni`, `rider`, `etichette`.
    Ogni altro campo della meccanica è rifiutato. `contesto_dio` solo per i miracoli."""
    model_config = ConfigDict(extra="forbid")
    mech: dict[str, Any]
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)


class ParticolaritaModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mech: dict[str, Any] | None = None
    contesto_dio: str | None = Field(None, max_length=PA.MAX_CONTESTO)


def _portatore(db: Session, tipo: str, pid: int):
    p = db.get(PA.TIPI[tipo], pid)
    if p is None:
        raise HTTPException(404, "Personaggio non trovato.")
    return p


def _istanza(db: Session, iid: int):
    r = PA.istanza(db, iid)
    p = PA.portatore_di(db, r) if r is not None else None
    if r is None or p is None:
        raise HTTPException(404, "Il personaggio non conosce questa abilità.")
    return r, p


def _particolarita(db: Session, pid: int):
    part = PA.particolarita(db, pid)
    if part is None:
        raise HTTPException(404, "Particolarità non trovata.")
    r = PA.istanza_di(db, part)
    return part, r, PA.portatore_di(db, r)


def _conosciute(db: Session, p, **extra) -> dict:
    return {**extra, "portatore": {**PA.chiave_di(p), "nome": p.name}, "abilita": PA.di(db, p)}


@router.get("/portatori/{tipo}/{pid}")
def conosciute(tipo: Tipo, pid: int, db: Session = Depends(get_db)):
    """Le abilità che il personaggio conosce: l'albero, con l'abilità effettiva di ogni nodo (base più particolarità)."""
    return _conosciute(db, _portatore(db, tipo, pid))


@router.post("/portatori/{tipo}/{pid}", status_code=201)
def dai(tipo: Tipo, pid: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Dà al personaggio un'abilità del catalogo. Se è un ramo, lo apre sotto la skill madre: `avvisi` dice se di
    norma non sarebbe ancora il momento (un'informazione: il ramo si apre lo stesso)."""
    p = _portatore(db, tipo, pid)
    try:
        r = PA.dai(db, p, data.abilita_id, grado=data.grado, pct=data.pct)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    avvisi = PA.avvisi(db, r)
    richiesta = RA.alla_chiusura(db, r, user)  # data già al grado X: il ciclo si può chiudere
    db.commit()
    return _conosciute(db, p, id=r.id, avvisi=avvisi, **({"richiesta_id": richiesta.id} if richiesta else {}))


@router.patch("/istanze/{iid}")
def imposta(iid: int, data: ImpostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Corregge a mano grado, percentuale e cicli chiusi."""
    r, p = _istanza(db, iid)
    campi = {k: getattr(data, k) for k in data.model_fields_set if getattr(data, k) is not None}
    if not campi:
        raise HTTPException(422, "Niente da modificare.")
    try:
        PA.imposta(db, r, **campi)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    richiesta = RA.alla_chiusura(db, r, user)  # arrivata al grado X: nasce la richiesta di specializzazione (D2)
    db.commit()
    return _conosciute(db, p, id=r.id, **({"richiesta_id": richiesta.id} if richiesta else {}))


@router.delete("/istanze/{iid}")
def rimuovi(iid: int, rami: bool = False, db: Session = Depends(get_db)):
    """Toglie l'abilità al personaggio, con le sue particolarità. Se ha dei rami serve `?rami=true`, che toglie
    anche quelli. La definizione del catalogo resta."""
    r, p = _istanza(db, iid)
    try:
        tolte = PA.rimuovi(db, r, con_rami=rami)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(409, str(ex)) from None
    db.commit()
    return _conosciute(db, p, tolte=tolte)


@router.post("/istanze/{iid}/varianti", status_code=201)
def aggiungi_variante(iid: int, data: ParticolaritaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master concede direttamente una variante (incantesimi e miracoli; una skill non ne ha)."""
    r, p = _istanza(db, iid)
    try:
        part = PA.aggiungi_variante(db, r, data.mech, concessa_da=user, contesto_dio=data.contesto_dio)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _conosciute(db, p, id=part.id)


@router.post("/istanze/{iid}/specializzazioni", status_code=201)
def specializza(iid: int, data: ParticolaritaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master assegna la specializzazione di fine ciclo: serve il grado X, e il ciclo si chiude (i cicli chiusi
    crescono di uno, l'abilità riparte dal grado I)."""
    r, p = _istanza(db, iid)
    try:
        part = PA.specializza(db, r, data.mech, concessa_da=user, contesto_dio=data.contesto_dio)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _conosciute(db, p, id=part.id)


@router.patch("/particolarita/{pid}")
def modifica_particolarita(pid: int, data: ParticolaritaModifica, db: Session = Depends(get_db)):
    """Corregge ciò che la particolarità aggiunge o la nota sul dio (`contesto_dio: null` la svuota)."""
    part, _r, p = _particolarita(db, pid)
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if campi.get("mech", ...) is None:
        raise HTTPException(422, "Una particolarità ha sempre la sua meccanica: per toglierla, elimina la particolarità.")
    if not campi:
        raise HTTPException(422, "Niente da modificare.")
    try:
        PA.modifica_particolarita(db, part, **campi)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _conosciute(db, p, id=part.id)


@router.delete("/particolarita/{pid}")
def rimuovi_particolarita(pid: int, db: Session = Depends(get_db)):
    """Toglie una variante o una specializzazione. Grado e cicli chiusi restano come sono."""
    part, _r, p = _particolarita(db, pid)
    PA.rimuovi_particolarita(db, part)
    db.commit()
    return _conosciute(db, p)
