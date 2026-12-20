"""I ricordi (D587, D588, D593), i racconti (D591), le notizie del Master (D592) e gli archivi (D593). Li scrivono e li
leggono app/ricordi.py e app/passaparola.py.

- `GET /api/ricordi?tipo=pg&id=1`: i ricordi di un PG (il suo giocatore e il Master) o di un PNG (solo il Master), dal
  più recente; con `su_tipo` e `su_id` solo quelli di un portatore;
- `DELETE /api/ricordi/{id}`: il Master toglie un ricordo, o una voce di un archivio, scritti per sbaglio;
- `GET /api/ricordi/esistenze?tipo=&id=`: ciò di cui sa, adesso, solo che c'è (D596);
- `GET /api/ricordi/ascoltatori?tipo=&id=`: a chi può raccontare: i PG che conosce, i PNG che ha incontrato e le sue
  organizzazioni (il loro archivio); un PNG, che muove il Master, a chiunque;
- `POST /api/ricordi/{id}/racconta` {da, a, nome?, testo?, ora?}: racconta un ricordo, com'è o cambiato;
- `POST /api/ricordi/notizie` {a, dato, campo?, grado?, da?, testo?, ora?}: il Master dice una cosa («Glielo dici»);
- `GET /api/ricordi/archivi/{id}?tipo=&chi=`: l'archivio di un'organizzazione, come lo scorre chi ne fa parte; senza
  `chi`, il Master lo legge tutto;
- `POST /api/ricordi/archivi/{id}/leggi` {chi, voci}: legge quelle voci, che diventano ricordi suoi.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import accesso, incontrati, passaparola, png_nomi, ricordi
from .. import organizzazioni as OR
from .. import portatore as PT
from .. import risposte as RISP
from .. import visione as V
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, Npc, Regno, User
from .oggetti_pg import pg_conosciuti
from .visione import Cosa

router = APIRouter(prefix="/api/ricordi", tags=["ricordi"])
Id = Field(gt=0, lt=2 ** 62)


class Chi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc"]
    id: int = Id


class AChi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "organizzazione"]
    id: int = Id


class RaccontoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    da: Chi
    a: AChi
    nome: str | None = Field(None, max_length=passaparola.NOME_MAX)
    testo: str | None = Field(None, max_length=passaparola.TESTO_MAX)
    ora: int | None = Field(None, ge=0, lt=2 ** 62)


class NotiziaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    a: AChi
    dato: Cosa
    campo: str = Field("", max_length=20)
    grado: int = Field(V.ESATTO, ge=V.ESISTE, le=V.INTERO)
    da: Chi | None = None
    testo: str | None = Field(None, max_length=passaparola.TESTO_MAX)
    ora: int | None = Field(None, ge=0, lt=2 ** 62)


class LettureIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chi: Chi
    voci: list[int] = Field(min_length=1, max_length=500)


def _ricorda(db: Session, user: User, tipo: str, ident: int) -> Character | Npc:
    """Il PG di chi chiede, o un PNG per il Master; altrimenti 404."""
    if tipo == "pg":
        return accesso.pg_visibile(db, user, ident)
    n = accesso.per_id(db, Npc, ident) if user.role == "master" else None
    if n is None:
        raise HTTPException(404, accesso.PNG_NON_TROVATO)
    return n


def _org(db: Session, ident: int) -> Regno:
    org = accesso.per_id(db, Regno, ident)
    if org is None:
        raise HTTPException(404, "Organizzazione non trovata.")
    return org


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except V.NonTrovata as ex:
        raise HTTPException(404, str(ex)) from None
    except (V.VisioneNonValida, passaparola.RaccontoNonValido) as ex:
        raise HTTPException(422, str(ex)) from None


def _ascoltatori(db: Session, p: Character | Npc) -> list[dict]:
    if isinstance(p, Character):
        nomi = png_nomi.Nomi(db, p)
        # D504: gli stessi a cui può passare un oggetto
        pg, npc = pg_conosciuti(db, p), set(incontrati.di(db, p.id))
        orgs = OR.di(db, p, archiviate=False)
    else:  # lo muove il Master: a chiunque, tranne che a sé
        nomi, pg = png_nomi.Nomi(db, master=True), set(db.scalars(select(Character.id)))
        npc = set(db.scalars(select(Npc.id))) - {x.id for x in PT.tutte(p)}
        orgs = {r.voce_id: r for x in PT.tutte(p) for r in OR.di(db, x, archiviate=False)}.values()
    return ([{"tipo": "pg", "id": c.id, "nome": c.name} for c in db.scalars(
                select(Character).where(Character.id.in_(pg)).order_by(Character.name, Character.id)).unique()]
            + sorted(({"tipo": "npc", "id": n.id, "nome": nomi(n)} for n in db.scalars(select(Npc).where(Npc.id.in_(npc)))),
                     key=lambda x: (x["nome"], x["id"]))
            + [{"tipo": "organizzazione", "id": r.voce_id, "nome": OR.nome_org(db, r.voce_id)} for r in orgs])


@router.get("", responses=RISP.forma(list[RISP.Ricordo]))
def elenco(tipo: Literal["pg", "npc"] = "pg", id: int = Query(gt=0, lt=2 ** 62),
           su_tipo: Literal[*PT.TIPI] | None = None, su_id: int | None = Query(None, gt=0, lt=2 ** 62),
           user: User = Depends(current_user), db: Session = Depends(get_db)):
    oss = _ricorda(db, user, tipo, id)
    su = None
    if su_tipo is not None and su_id is not None:
        su = accesso.per_id(db, PT.MODELLI[su_tipo], su_id)
        if su is None:
            return []
    return ricordi.per_api(db, oss, su, master=user.role == "master")


@router.get("/esistenze", responses=RISP.forma(list[RISP.Esistenza]))
def esistenze(tipo: Literal["pg", "npc"] = "pg", id: int = Query(gt=0, lt=2 ** 62), user: User = Depends(current_user),
              db: Session = Depends(get_db)):
    return ricordi.esistenze(db, _ricorda(db, user, tipo, id))


@router.get("/ascoltatori", responses=RISP.forma(list[RISP.Ascoltatore]))
def ascoltatori(tipo: Literal["pg", "npc"] = "pg", id: int = Query(gt=0, lt=2 ** 62),
                user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _ascoltatori(db, _ricorda(db, user, tipo, id))


@router.post("/{ricordo_id}/racconta", status_code=204)
def racconta(ricordo_id: int, data: RaccontoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    da = _ricorda(db, user, data.da.tipo, data.da.id)
    if (data.a.tipo, data.a.id) not in {(x["tipo"], x["id"]) for x in _ascoltatori(db, da)}:
        raise HTTPException(404, "Non puoi raccontarlo a chi il tuo personaggio non conosce.")
    a = _fai(V.osservatore, db, data.a.tipo, data.a.id)
    _fai(passaparola.racconta, db, da, ricordo_id, a, nome=data.nome, testo=data.testo, ora=data.ora)
    db.commit()


@router.post("/notizie", status_code=204, dependencies=[Depends(require_master)])
def notizia(data: NotiziaIn, db: Session = Depends(get_db)):
    a = _fai(V.osservatore, db, data.a.tipo, data.a.id)
    dat = _fai(V.dato, db, data.dato.tipo, data.dato.id)
    da = _fai(V.osservatore, db, data.da.tipo, data.da.id) if data.da is not None else None
    _fai(passaparola.notizia, db, a, dat, data.campo, data.grado, da=da, testo=data.testo, ora=data.ora)
    db.commit()


@router.get("/archivi/{org_id}", responses=RISP.forma(RISP.ArchivioOrganizzazione))
def archivio(org_id: int, tipo: Literal["pg", "npc"] = "pg", chi: int | None = Query(None, gt=0, lt=2 ** 62),
             user: User = Depends(current_user), db: Session = Depends(get_db)):
    org = _org(db, org_id)
    if chi is None and user.role != "master":
        raise HTTPException(404, "Organizzazione non trovata.")
    p = _ricorda(db, user, tipo, chi) if chi is not None else None
    return _archivio_api(db, org, p)


def _archivio_api(db: Session, org: Regno, p: Character | Npc | None) -> dict:
    voci = _dentro(passaparola.archivio, db, org, p)
    return {"organizzazione": {"tipo": "organizzazione", "id": org.voce_id, "nome": OR.nome_org(db, org.voce_id)}, "voci": voci}


def _dentro(fn, *args):
    """Chi non ne fa parte non viene a sapere nemmeno che c'è (può essere nascosta, D489)."""
    try:
        return fn(*args)
    except passaparola.RaccontoNonValido:
        raise HTTPException(404, "Organizzazione non trovata.") from None


@router.post("/archivi/{org_id}/leggi", responses=RISP.forma(RISP.ArchivioOrganizzazione))
def leggi(org_id: int, data: LettureIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    org, p = _org(db, org_id), _ricorda(db, user, data.chi.tipo, data.chi.id)
    _dentro(passaparola.leggi, db, p, org, data.voci)
    out = _archivio_api(db, org, p)
    db.commit()
    return out


@router.delete("/{ricordo_id}", status_code=204, dependencies=[Depends(require_master)])
def togli(ricordo_id: int, db: Session = Depends(get_db)):
    try:
        ricordi.togli(db, ricordo_id)
    except ricordi.RicordoNonValido as ex:
        raise HTTPException(404, str(ex)) from None
    db.commit()
