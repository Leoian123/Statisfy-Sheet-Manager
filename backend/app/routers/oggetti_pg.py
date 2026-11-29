"""Gli oggetti di un PG, pacchetto B (D163–D166; docs/migrazione/archivio/OGGETTI_B.md): indossare, togliere, usare.

Come le rotte dell'equipaggiamento di prima: le usa il proprietario del PG o il Master (`get_char`).
- `POST /api/characters/{id}/oggetti/{istanza}/indossa` {alternativa?}: l'istanza si indossa in una delle alternative
  di slot della sua definizione (vuota = la prima libera) e le occupa tutte; ciò che occupava uno di quegli slot torna
  nella borsa. I requisiti non vietano nulla (D10, D30).
- `POST …/{istanza}/togli`: torna nella borsa.
- `GET …/destinatari`, `POST …/{istanza}/passa` {pg_id, quantita?} e `POST …/{istanza}/butta` {quantita?} (D180): il
  giocatore passa un oggetto del suo PG (o una parte della pila) a un altro PG, e lo butta. Dare dal catalogo e
  spostare o togliere oggetti di altri portatori restano del Master (routers/oggetti.py).
- `POST …/{istanza}/usa` {bersaglio, tiri} e `POST …/{istanza}/usa/anteprima`: l'uso dell'oggetto (D166), con la
  stessa strada di «Usa abilità» (routers/ability_use.py): il motore esegue l'abilità attiva che la definizione
  indica, poi si consuma una copia se l'uso consuma.
Le risposte portano la scheda (`character`) e le note (`note`: ciò che il portatore ha ricevuto o perso). Le tabelle
le scrive solo app/oggetti.py.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import engine as E
from .. import oggetti
from ..auth import current_user
from ..db import get_db
from ..models import Character, User
from .ability_use import SELF, TargetIn, _chosen, anteprima_di, esegui, stato_temporaneo
from .characters import get_char, save

router = APIRouter(prefix="/api/characters/{char_id}/oggetti", tags=["oggetti"])


class IndossaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alternativa: int | None = Field(None, ge=1, le=oggetti.ALTERNATIVE_MAX)  # vuota = la prima con gli slot liberi


class PassaIn(BaseModel):
    """D180: a quale PG passa l'oggetto, e quante copie della pila (vuota = tutta l'istanza)."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    quantita: int | None = Field(None, ge=1, le=oggetti.QUANTITA_MAX)


class ButtaIn(BaseModel):
    """D180: quante copie della pila si buttano (vuota = tutta l'istanza)."""
    model_config = ConfigDict(extra="forbid")
    quantita: int | None = Field(None, ge=1, le=oggetti.QUANTITA_MAX)


class UsaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bersaglio: TargetIn = Field(default_factory=TargetIn)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)


def _sua(db: Session, c: Character, istanza_id: int):
    ist = oggetti.istanza(db, istanza_id)
    if ist is None or ist.pg_id != c.id:
        raise HTTPException(404, f"{c.name} non ha questo oggetto.")
    return ist


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except oggetti.OggettoNonValido as ex:
        raise HTTPException(422, str(ex)) from None


@router.post("/{istanza_id}/indossa")
def indossa(char_id: int, istanza_id: int, data: IndossaIn | None = None, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    _sua(db, c, istanza_id)
    note: list[str] = []
    tolte = _fai(oggetti.indossa, db, istanza_id, (data or IndossaIn()).alternativa, note=note)
    return {"character": save(db, c, user), "tolte": [i.id for i in tolte], "note": note}


@router.post("/{istanza_id}/togli")
def togli(char_id: int, istanza_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    _sua(db, c, istanza_id)
    note: list[str] = []
    _fai(oggetti.togli_di_dosso, db, istanza_id, note=note)
    return {"character": save(db, c, user), "note": note}


@router.get("/destinatari")
def destinatari(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D180: i PG a cui il personaggio può passare un oggetto (tutti gli altri), per id e nome."""
    c = get_char(char_id, user, db)
    return {"pg": [{"id": x.id, "nome": x.name}
                   for x in db.scalars(select(Character).where(Character.id != c.id).order_by(Character.id))]}


@router.post("/{istanza_id}/passa")
def passa(char_id: int, istanza_id: int, data: PassaIn, user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    """D180: il giocatore (o il Master) passa un oggetto del suo PG, tutto o una parte della pila, a un altro PG.
    Arriva nella borsa; ciò che l'oggetto dava segue chi lo ha (D164)."""
    c = get_char(char_id, user, db)
    _sua(db, c, istanza_id)
    verso = db.get(Character, data.pg_id)
    if verso is None:
        raise HTTPException(404, "Personaggio non trovato.")
    note: list[str] = []
    arrivata = _fai(oggetti.sposta, db, istanza_id, verso, data.quantita, note=note)
    nome = arrivata.oggetto.voce.nome
    return {"character": save(db, c, user), "note": [f"«{nome}» passa a {verso.name}.", *note]}


@router.post("/{istanza_id}/butta")
def butta(char_id: int, istanza_id: int, data: ButtaIn | None = None, user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    """D180: il giocatore (o il Master) butta un oggetto del suo PG, tutto o una parte della pila: esce
    dall'inventario, e con lui ciò che dava (D164)."""
    c = get_char(char_id, user, db)
    _sua(db, c, istanza_id)
    note: list[str] = []
    _fai(oggetti.togli, db, istanza_id, (data or ButtaIn()).quantita, note=note)
    return {"character": save(db, c, user), "note": note}


def _stato(db: Session, user: User, c: Character, istanza_id: int, data: UsaIn) -> tuple:
    ist = _sua(db, c, istanza_id)
    o = ist.oggetto
    if o.uso_id is None:
        raise HTTPException(422, f"«{o.voce.nome}» non si usa: la sua definizione non ha un uso.")
    if o.uso_vale_se == oggetti.INDOSSATO and ist.alternativa is None:
        raise HTTPException(422, f"«{o.voce.nome}» si usa mentre è indossato: indossalo prima.")
    _fai(oggetti.puo_usare, db, ist.id)  # D166: senza cariche non si usa finché non tornano
    st, me, ref, tgt = stato_temporaneo(db, user, c, data.bersaglio)
    chiave = f"{oggetti.PREFISSO_USO}{ist.id}"
    if E.ability(me, chiave) is None:
        raise HTTPException(422, "L'abilità dell'uso non ha una meccanica: non c'è nulla da calcolare.")
    return ist, st, me, ref, tgt, {"attore": SELF, "abilita": chiave, "bersagli": _chosen(st), "forza": True}


@router.post("/{istanza_id}/usa/anteprima")
def anteprima(char_id: int, istanza_id: int, data: UsaIn, user: User = Depends(current_user),
              db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    _, st, _, _, _, azione = _stato(db, user, c, istanza_id, data)
    return anteprima_di(st, azione, c)


@router.post("/{istanza_id}/usa")
def usa(char_id: int, istanza_id: int, data: UsaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D166: l'uso dell'oggetto, poi il consumo dichiarato (una copia; a zero l'istanza sparisce)."""
    c = get_char(char_id, user, db)
    ist, st, me, ref, tgt, azione = _stato(db, user, c, istanza_id, data)
    res, _, lines = esegui(db, user, c, st, me, ref, tgt, azione, ist.oggetto.uso_id, data.bersaglio, data.tiri)
    note: list[str] = []
    consumata = oggetti.consuma(db, ist.id, note=note)
    return {"character": save(db, c, user), "eventi": lines["chi_usa"], "passi": res.get("passi") or [],
            "tiri": res.get("tiri_usati") or {}, "consumata": consumata, "note": note}
