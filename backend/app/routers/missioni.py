"""Le missioni (D244–D255): tutte le rotte passano da app/missioni.py, l'unico che legge e scrive le tabelle.

Leggono tutti, ognuno ciò che conosce (D250): il Master tutto, il giocatore solo ciò che i suoi PG conoscono (il resto
non si manda affatto). Scrive solo il Master (D246). Il giocatore propone una missione con una richiesta (D254).

- `GET /api/missioni`, `GET /api/missioni/{id}`: le missioni (il Master: con partecipazioni, resoconti e chi conosce);
- `GET /api/missioni/avvisi` (Master): finali scaduti, nessun finale aperto, committenti morti (D248, D249);
- `POST /api/missioni`, `PATCH /api/missioni/{id}`, `DELETE /api/missioni/{id}`: la definizione, con gli allegati;
- `POST /api/missioni/{id}/partecipazioni`: un titolare (PG o gruppo) prende la missione;
  `PATCH /api/missioni/partecipazioni/{pid}` (chi incassa), `DELETE …` (annulla), `POST …/chiudi` (con un finale);
- `POST /api/missioni/obiettivi`, `PATCH|DELETE /api/missioni/obiettivi/{oid}`: obiettivi del modello o di una
  partecipazione (spuntare, rivelare, contare);
- `POST /api/missioni/finali`, `PATCH|DELETE /api/missioni/finali/{fid}`: finali, con condizioni, committente,
  ricompense probabili, scadenza, missione successiva;
- `PUT /api/missioni/conoscenza`: un PG conosce o non conosce un elemento (D250);
- `POST /api/missioni/proposte`: un giocatore propone una missione per un suo PG (D254); l'esito passa
  dall'unica rotta che applica una decisione, `POST /api/tickets/{id}/decisione`.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import decisioni
from .. import missioni as MS
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _names, _out, check_limits

router = APIRouter(prefix="/api/missioni", tags=["missioni"])
master = [Depends(require_master)]


def _errore(e: Exception) -> HTTPException:
    if isinstance(e, MS.MissioneNonTrovata):
        return HTTPException(404, str(e))
    if isinstance(e, MS.MissioneInConflitto):
        return HTTPException(409, str(e))
    return HTTPException(422, str(e))


ERRORI = (MS.MissioneNonTrovata, MS.MissioneInConflitto, MS.MissioneNonValida)


@router.get("")
def elenco(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Le missioni che chi chiede conosce. Il Master riceve anche gli avvisi."""
    out = {"missioni": MS.elenco(db, user)}
    if user.role == "master":
        out["avvisi"] = MS.avvisi(db)
    return out


@router.get("/avvisi", dependencies=master)
def avvisi(db: Session = Depends(get_db)):
    return {"avvisi": MS.avvisi(db)}


@router.get("/{mid}")
def dettaglio(mid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        return MS.dettaglio(db, user, mid)
    except ERRORI as e:
        raise _errore(e) from None


def _missione_out(db: Session, mid: int, **extra) -> dict:
    return {**MS.per_master(db, MS.missione(db, mid)), **extra}


@router.post("", status_code=201, dependencies=master)
def crea(data: MS.MissioneIn, db: Session = Depends(get_db)):
    try:
        m = MS.crea(db, data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, m.id)


@router.patch("/{mid}", dependencies=master)
def modifica(mid: int, data: MS.MissioneModifica, db: Session = Depends(get_db)):
    try:
        MS.modifica(db, MS.missione(db, mid), data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.delete("/{mid}", status_code=204, dependencies=master)
def elimina(mid: int, db: Session = Depends(get_db)):
    try:
        MS.elimina(db, MS.missione(db, mid))
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()


@router.post("/{mid}/partecipazioni", status_code=201, dependencies=master)
def apri(mid: int, data: MS.AperturaIn, db: Session = Depends(get_db)):
    """Un titolare prende la missione: obiettivi e finali modello si copiano nella sua partecipazione."""
    try:
        p = MS.apri(db, MS.missione(db, mid), data.titolare, data.incassano)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, partecipazione_id=p.id)


class PartecipazioneModifica(BaseModel):
    """Chi incassa (D251, solo per un gruppo): i membri all'apertura o alla chiusura; null = da scegliere."""
    model_config = ConfigDict(extra="forbid")
    incassano: Literal["apertura", "chiusura"] | None


@router.patch("/partecipazioni/{pid}", dependencies=master)
def modifica_partecipazione(pid: int, data: PartecipazioneModifica, db: Session = Depends(get_db)):
    try:
        p = MS.partecipazione(db, pid)
        MS.modifica_partecipazione(db, p, data.incassano)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, p.missione_id)


@router.delete("/partecipazioni/{pid}", dependencies=master)
def annulla(pid: int, db: Session = Depends(get_db)):
    try:
        p = MS.partecipazione(db, pid)
        mid = p.missione_id
        MS.annulla(db, p)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.post("/partecipazioni/{pid}/chiudi", dependencies=master)
def chiudi(pid: int, data: MS.ChiusuraIn, db: Session = Depends(get_db)):
    """La partecipazione si chiude con un finale le cui condizioni sono spuntate (D247), con le ricompense vere (D252).
    `note` dice della missione successiva."""
    try:
        p = MS.partecipazione(db, pid)
        esito = MS.chiudi(db, p, data)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, p.missione_id, **esito)


def _mid_di(db: Session, el) -> int:
    return el.missione_id if el.missione_id is not None else MS.partecipazione(db, el.partecipazione_id).missione_id


@router.post("/obiettivi", status_code=201, dependencies=master)
def aggiungi_obiettivo(data: MS.ObiettivoIn, db: Session = Depends(get_db)):
    try:
        o = MS.aggiungi_obiettivo(db, data)
        mid = _mid_di(db, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, obiettivo_id=o.id)


@router.patch("/obiettivi/{oid}", dependencies=master)
def modifica_obiettivo(oid: int, data: MS.ObiettivoModifica, db: Session = Depends(get_db)):
    try:
        o = MS.modifica_obiettivo(db, MS.obiettivo(db, oid), data)
        mid = _mid_di(db, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.delete("/obiettivi/{oid}", dependencies=master)
def elimina_obiettivo(oid: int, db: Session = Depends(get_db)):
    try:
        o = MS.obiettivo(db, oid)
        mid = _mid_di(db, o)
        MS.elimina_obiettivo(db, o)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.post("/finali", status_code=201, dependencies=master)
def aggiungi_finale(data: MS.FinaleIn, db: Session = Depends(get_db)):
    try:
        f = MS.aggiungi_finale(db, data)
        mid = _mid_di(db, f)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid, finale_id=f.id)


@router.patch("/finali/{fid}", dependencies=master)
def modifica_finale(fid: int, data: MS.FinaleModifica, db: Session = Depends(get_db)):
    try:
        f = MS.modifica_finale(db, MS.finale(db, fid), data)
        mid = _mid_di(db, f)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.delete("/finali/{fid}", dependencies=master)
def elimina_finale(fid: int, db: Session = Depends(get_db)):
    try:
        f = MS.finale(db, fid)
        mid = _mid_di(db, f)
        MS.elimina_finale(db, f)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


@router.put("/conoscenza", dependencies=master)
def conoscenza(data: MS.ConoscenzaIn, db: Session = Depends(get_db)):
    """Il PG conosce (vero) o non conosce (falso) l'elemento; null = la regola di partenza (D250)."""
    try:
        MS.imposta_conoscenza(db, data)
        if data.missione_id is not None:
            mid = data.missione_id
        else:
            el = MS.obiettivo(db, data.obiettivo_id) if data.obiettivo_id is not None else MS.finale(db, data.finale_id)
            mid = _mid_di(db, el)
    except ERRORI as e:
        raise _errore(e) from None
    db.commit()
    return _missione_out(db, mid)


class PropostaIn(MS.ContenutoMissione):
    motivazione: str = Field("", max_length=2000)


@router.post("/proposte", status_code=201)
def proponi(data: PropostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Un giocatore propone una missione per un suo PG (D254): una richiesta di decisione `missione`."""
    contenuto = data.model_dump(mode="json", exclude={"motivazione"})
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        try:
            tk = MS.proponi(db, user, contenuto, _clean_text(data.motivazione).strip())
        except MS.NonPermesso:
            raise HTTPException(404, "Personaggio non trovato.") from None
        except (decisioni.DecisioneNonValida, MS.MissioneNonValida) as ex:
            raise HTTPException(422, str(ex)) from None
        db.commit()
        return _out(tk, _names(db), _chars(db), user)
