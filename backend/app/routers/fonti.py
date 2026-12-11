"""**Le concessioni di ogni fonte, per tipo e id** (D515, blocco 2; risposte 8 e 9). Solo il Master.

- `GET/PUT /api/fonti/{tipo}/{id}/concessioni`: ciò che una fonte concede, letta e scritta in modo generico (il tipo
  registrato e l'id, `concessioni.fonte_per`): un'organizzazione, un rango, un possedimento, un tipo di possedimento,
  un contesto (app/fonti_mondo.py). Una fonte nuova che si registra con `editor` ha la sua rotta senza codice.
- `POST /api/fonti/rami/bozza`: l'abbozzo di un ramo d'abilità per una fonte («Proponi un ramo», D20), senza scrivere.
- `POST /api/fonti/rami`: propone uno o più rami come richieste di decisione (D13); tutto o niente, con `prova` (D496).
  È il contratto con cui un assistente, o domani un LLM, propone i rami; il Master li accetta da Richieste.
- `GET /api/fonti/rami/vocabolario`: i valori che la richiesta accetta, per id.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import concessioni as CN
from .. import fonti_mondo as FM
from .. import rami as RA
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(prefix="/api/fonti", tags=["fonti"], dependencies=[Depends(require_master)])


class ConcessioniIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    concessioni: list[CN.RigaIn] | None = Field(None, max_length=CN.MAX_RIGHE)
    bonus: list[CN.BonusIn] | None = Field(None, max_length=CN.MAX_BONUS)


class BozzaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fonte: RA.FonteRif
    deriva_da_id: int


class RamiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rami: list[RA.ContenutoRamo] = Field(min_length=1, max_length=RA.MAX_RAMI)
    prova: bool = False
    autore: Literal["master", "modello"] = "master"


def _fonte(db: Session, tipo: str, fid: int):
    try:
        return CN.fonte_per(db, tipo, fid)
    except CN.ConcessioneNonValida as e:
        raise HTTPException(404, str(e)) from None


def _out(db: Session, tipo: str, f, note: list[str] | None = None) -> dict:
    return {"fonte": {"tipo": tipo, "id": f.id, "nome": f.nome, "tipo_nome": FM.NOMI.get(tipo, tipo)},
            "stati": [{"vale_se": s, "nome": CN.NOMI_STATO[s]} for s in CN.stati_di(tipo)],
            "vincolata_proposta": CN.vincolata_proposta(tipo), "concessioni": CN.di_fonte(db, f),
            "concedibili": CN.per_editor(db), "note": note or []}


@router.get("/tipi", responses=RISP.forma(RISP.FontiTipiEsito))
def tipi():
    """I tipi di fonte che si scrivono da qui, con il nome."""
    return {"tipi": [{"tipo": t, "nome": FM.NOMI.get(t, t)} for t in CN.tipi_con_editor()]}


@router.get("/rami/vocabolario", responses=RISP.forma(RISP.VocabolarioRami))
def vocabolario(db: Session = Depends(get_db)):
    return RA.vocabolario(db)


@router.post("/rami/bozza", responses=RISP.forma(RISP.BozzaRamo))
def bozza(data: BozzaIn, db: Session = Depends(get_db)):
    try:
        return RA.bozza(db, data.fonte.model_dump(), data.deriva_da_id)
    except RA.RamoNonValido as e:
        raise HTTPException(422, str(e)) from None


@router.post("/rami", responses=RISP.forma(RISP.FontiRamiNuovoEsito))
def proponi_rami(data: RamiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Tutto o niente: un ramo rifiutato non apre nessuna richiesta. Con `prova` si controlla e si mostra, poi si
    annulla. → {prova, richieste: [{ticket_id, titolo, testo, contenuto}]}"""
    try:
        tks = RA.proponi(db, user, [r.model_dump(mode="json") for r in data.rami], autore=data.autore)
    except RA.RamoNonValido as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None
    out = {"prova": data.prova, "richieste": [{"ticket_id": None if data.prova else t.id, "titolo": t.title,
                                               "testo": t.body, "contenuto": t.contenuto} for t in tks]}
    if data.prova:
        db.rollback()
    else:
        db.commit()
    return out


@router.get("/{tipo}/{fid}/concessioni", responses=RISP.forma(RISP.ConcessioniFonte))
def leggi(tipo: str, fid: int, db: Session = Depends(get_db)):
    return _out(db, tipo, _fonte(db, tipo, fid))


@router.put("/{tipo}/{fid}/concessioni", responses=RISP.forma(RISP.ConcessioniFonte))
def scrivi(tipo: str, fid: int, data: ConcessioniIn, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    """Le concessioni della fonte diventano quelle indicate (l'elenco intero, se c'è) e i bonus nascono come passive
    concesse (D82); chi detiene la fonte riceve subito ciò che vale per lui (`concessioni.imposta`)."""
    f = _fonte(db, tipo, fid)
    note: list[str] = []
    try:
        if data.concessioni is not None:
            note += CN.imposta(db, f, CN.righe_di(data.concessioni), applicata_da=user.id)
        if data.bonus:
            note += CN.aggiungi_bonus(db, f, CN.bonus_di(data.bonus), creata_da=user.id)
    except CN.ConcessioneNonValida as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None
    db.commit()
    return _out(db, tipo, _fonte(db, tipo, fid), note)
