"""L'offerta come pezzo (D500; app/offerte.py).

- `POST /api/offerte` {da, a, voci, missione_id?, nota?} → 201 l'offerta. Il giocatore offre a nome dei suoi PG; il
  Master anche a nome di un PNG, dal catalogo e con una missione.
- `GET /api/offerte?pg_id=&stato=&limit=` → le offerte (il giocatore: quelle dei suoi PG).
- `POST /api/offerte/{id}` {esito: accetta|rifiuta|rimanda|ritira, prezzo_visto?, monete?,
  resto_mancante_accettato?, copie?} → l'offerta e le note degli oggetti. Accettare un'offerta al prezzo è eseguire lo scambio
  (D619): 409 se il prezzo è cambiato oltre la tolleranza o se il resto che manca va confermato.
- `POST /api/offerte/anteprima` {come la creazione, con `al_prezzo`} → l'anteprima dello scambio, senza scrivere nulla.
  `copie` [{voce_id, istanza_id, quantita}] = quali copie dà chi accetta, anche opere nate da ciò che è chiesto (D683).
- `POST /api/offerte/{id}/anteprima` {monete?, prezzo_visto?, copie?} → l'anteprima dello scambio di un'offerta che c'è.
- `POST /api/offerte/{id}/prezzo` {resto_mancante_accettato?} → chi ha offerto rivede il prezzo: quello di adesso
  diventa quello visto.
- `GET /api/offerte/destinatari?pg_id=` → {pg, npc, valute}: a chi si offre e le valute da chiedere in cambio. Il
  giocatore: gli altri PG e i PNG nella mappa dei legami del suo PG; il Master: tutti.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import offerte as OF
from .. import al_posto, oggetti, png_nomi, scambi, scambio_visto, valute
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user
from ..db import get_db
from ..models import Character, Npc, Possedimento, User

router = APIRouter(prefix="/api/offerte", tags=["offerte"])


def _errore(e: Exception) -> HTTPException:
    if isinstance(e, OF.OffertaNonPermessa):
        return HTTPException(403, str(e))
    if isinstance(e, (OF.OffertaNonTrovata, LookupError)):
        return HTTPException(404, str(e))
    if isinstance(e, OF.OffertaInConflitto):
        return HTTPException(409, str(e))
    if isinstance(e, ValueError) and type(e).__name__ == "MissioneInConflitto":
        return HTTPException(409, str(e))
    return HTTPException(422, str(e))


def _png_visibili(db: Session, user: User, pg_id: int) -> set[int]:
    """I PNG nella mappa dei legami del PG (gli stessi di cui vede il gettone)."""
    from .legami import Ctx, vista  # la mappa è del router dei legami
    nodi = vista(Ctx(db), pg_id, user, db)["nodi"]
    return {int(n["key"][4:]) for n in nodi if str(n.get("key", "")).startswith("png:")}


@router.get("/destinatari", responses=RISP.forma(RISP.DestinatariOfferta))
def destinatari(pg_id: int | None = Query(None), user: User = Depends(current_user), db: Session = Depends(get_db)):
    pgs = list(db.scalars(select(Character).order_by(Character.id)))
    if user.role == "master" and pg_id is None:
        npcs = list(db.scalars(select(Npc).order_by(Npc.name)))
    else:
        if pg_id is None:
            raise HTTPException(422, "Di quale personaggio?")
        c = pg_visibile(db, user, pg_id)
        pgs = [x for x in pgs if x.id != c.id]
        vis = _png_visibili(db, user, c.id) if user.role != "master" else None
        npcs = [n for n in db.scalars(select(Npc).order_by(Npc.name)) if vis is None or n.id in vis]
    # chi chiede in cambio sceglie fra le valute della campagna (D327); il Master anche dal catalogo
    nome = (lambda n: n.name) if user.role == "master" and pg_id is None else png_nomi.Nomi(db, c)  # D508
    return {"pg": [{"id": x.id, "nome": x.name} for x in pgs], "npc": [{"id": n.id, "nome": nome(n)} for n in npcs],
            "valute": oggetti.valute(db)}


def _per_giocatore(db: Session, user: User, o, pg_id: int | None = None) -> dict:
    """D508: l'offerta con i nomi dei PNG che il PG del giocatore conosce (il suo PG fra le due parti, o `pg_id`)."""
    x = OF.out(db, user, o)
    if user.role == "master":
        return x
    pg = db.get(Character, pg_id) if pg_id is not None else next(
        (p for p in (OF.da_di(db, o), OF.a_di(db, o)) if isinstance(p, Character) and p.owner_id == user.id), None)
    if pg is None:
        return x
    nomi = png_nomi.Nomi(db, pg)
    if o.possedimento_id is not None:  # D640
        x = scambio_visto.offerta(nomi.lettore, db.get(Possedimento, o.possedimento_id), x)
    return nomi.maschera(x)


def _puo_offrire(db: Session, user: User, data: OF.OffertaIn) -> None:
    if user.role != "master" and "creatura" in (data.da.tipo, data.a.tipo):  # un esemplare non si sceglie da qui
        raise HTTPException(403, "Per un esemplare offre e riceve il Master.")
    if user.role != "master" and data.a.tipo == "npc":
        if data.da.tipo != "pg":
            raise HTTPException(403, "Offri solo a nome dei tuoi personaggi.")
        pg_visibile(db, user, data.da.id)
        if data.a.id not in _png_visibili(db, user, data.da.id):
            raise HTTPException(404, "PNG non trovato.")


def _anteprima_per(db: Session, user: User, an: scambi.Anteprima) -> dict:
    """L'anteprima come la legge chi la chiede: il giocatore, con ciò che il suo PG conosce (D508, D640)."""
    x = scambi.out(db, an)
    if user.role == "master":
        return x
    pg = next((p for p in (an.proposta.da, an.proposta.a) if isinstance(p, Character) and p.owner_id == user.id), None)
    png = [p for p in (an.proposta.da, an.proposta.a) if isinstance(p, Npc)]
    if pg is None:
        raise OF.OffertaNonPermessa("L'anteprima la legge chi ha un personaggio fra le due parti.")
    nomi = png_nomi.Nomi(db, pg)
    return nomi.maschera(scambio_visto.anteprima(db, user, nomi.lettore, an, x), testi=png)


@router.post("/anteprima", responses=RISP.forma(RISP.AnteprimaScambio))
def anteprima(data: OF.OffertaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D619: che cosa succederebbe facendo questa offerta al prezzo e accettandola. Non scrive nulla."""
    _puo_offrire(db, user, data)
    try:
        an = scambi.anteprima(db, scambi.proposta_da(db, user, data), prezzo_visto=data.prezzo_visto, legge=user)
        out = _anteprima_per(db, user, an)
    except (*OF.ERRORI, valute.PagamentoNonValido) as e:
        db.rollback()
        raise _errore(e) from None
    db.rollback()  # un'anteprima non scrive nulla
    return out


@router.post("", status_code=201, responses=RISP.forma(RISP.Offerta, 201))
def crea(data: OF.OffertaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _puo_offrire(db, user, data)
    try:
        o = OF.crea(db, user, data)
    except OF.ERRORI as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return _per_giocatore(db, user, o)


@router.get("", responses=RISP.forma(list[RISP.Offerta]))
def elenco(pg_id: int | None = Query(None), stato: Literal["aperta", "accettata", "rifiutata", "ritirata"] | None = None,
           limit: int = Query(50, ge=1, le=200), user: User = Depends(current_user), db: Session = Depends(get_db)):
    if pg_id is not None:
        pg_visibile(db, user, pg_id)
    return [_per_giocatore(db, user, o, pg_id) for o in OF.elenco(db, user, pg_id, stato, limit)]


class MonetaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    oggetto_id: int
    quantita: int = Field(ge=0, le=oggetti.QUANTITA_MAX)


def _monete(righe: list[MonetaIn] | None) -> dict[int, int] | None:
    if not righe:
        return None
    out: dict[int, int] = {}
    for r in righe:
        out[r.oggetto_id] = out.get(r.oggetto_id, 0) + r.quantita
    return out


class DecisioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    esito: Literal[*OF.ESITI]  # D554: anche «rimanda»
    # D619, per accettare un'offerta al prezzo: il conguaglio dell'anteprima vista da chi accetta; le monete che
    # sceglie e la conferma del resto che manca, se è lui che paga (D615, D616)
    prezzo_visto: float | None = None
    monete: list[MonetaIn] | None = Field(None, max_length=OF.VOCI_MAX)
    resto_mancante_accettato: bool = False
    copie: list[OF.CopiaSceltaIn] = Field(default_factory=list, max_length=al_posto.SCELTE_MAX)  # D683


class AnteprimaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    monete: list[MonetaIn] | None = Field(None, max_length=OF.VOCI_MAX)
    prezzo_visto: float | None = None
    copie: list[OF.CopiaSceltaIn] = Field(default_factory=list, max_length=al_posto.SCELTE_MAX)  # D683


class PrezzoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resto_mancante_accettato: bool | None = None


def _sua(db: Session, user: User, oid: int):
    """L'offerta, se chi chiede la vede: il giocatore solo quelle dei suoi PG (le altre non esistono per lui)."""
    o = OF.offerta(db, oid)
    if user.role != "master":
        da, a = OF.da_di(db, o), OF.a_di(db, o)
        if not any(isinstance(x, Character) and x.owner_id == user.id for x in (da, a)):
            raise OF.OffertaNonTrovata("Offerta non trovata.")
    return o


@router.post("/{oid}/anteprima", responses=RISP.forma(RISP.AnteprimaScambio))
def anteprima_di(oid: int, data: AnteprimaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D619: che cosa succederebbe accettando adesso questa offerta al prezzo. Non scrive nulla."""
    try:
        o = _sua(db, user, oid)
        if not o.al_prezzo:
            raise scambi.ScambioNonValido("L'offerta non è al prezzo.")
        visto = data.prezzo_visto if data.prezzo_visto is not None else o.prezzo_visto
        if data.copie and not OF._decide(user, OF.a_di(db, o)):
            raise OF.OffertaNonPermessa("Quali copie dare lo sceglie chi le dà (D683).")
        an = scambi.anteprima(db, scambi.proposta_di(db, o, data.copie), monete=_monete(data.monete),
                              prezzo_visto=visto, legge=user)
        out = _anteprima_per(db, user, an)
    except (*OF.ERRORI, valute.PagamentoNonValido) as e:
        db.rollback()
        raise _errore(e) from None
    db.rollback()  # un'anteprima non scrive nulla
    return out


@router.post("/{oid}/prezzo", responses=RISP.forma(RISP.AnteprimaScambio))
def rivedi(oid: int, data: PrezzoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D619: chi ha offerto rivede il prezzo; quello di adesso diventa quello visto."""
    try:
        o = _sua(db, user, oid)
        an = scambi.rivedi(db, user, o, resto_mancante_accettato=data.resto_mancante_accettato)
        out = _anteprima_per(db, user, an)
    except (*OF.ERRORI, valute.PagamentoNonValido) as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return out


@router.post("/{oid}", responses=RISP.forma(RISP.OfferteNuovoEsito))
def decidi(oid: int, data: DecisioneIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        o = _sua(db, user, oid)
        note = OF.decidi(db, user, o, data.esito, prezzo_visto=data.prezzo_visto, monete=_monete(data.monete),
                         resto_mancante_accettato=data.resto_mancante_accettato, copie=data.copie)
    except (*OF.ERRORI, valute.PagamentoNonValido) as e:
        db.rollback()
        raise _errore(e) from None
    db.commit()
    return {**_per_giocatore(db, user, o), "note": note}
