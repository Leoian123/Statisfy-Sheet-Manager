"""Le organizzazioni (D329–D332): regni, associazioni, gilde, casati e party sono una sola entità con un tipo.

Il Master (tutte le rotte tranne l'ultima):
- `GET/POST /api/organizzazioni/tipi`, `PATCH /api/organizzazioni/tipi/{id}`: i tipi, pezzi del catalogo con i flag
  (`esclusiva`, `viaggiano_insieme`, `cittadinanza`, `incassa_chi_chiude`) e i requisiti d'ingresso del tipo;
- `GET/POST /api/organizzazioni`, `GET/PATCH /api/organizzazioni/{id}`: le organizzazioni (nome, descrizione, tipo,
  limiti: `max_membri`, `esclusiva`). I pezzi del regno (seggi, possedimenti, relazioni, inneschi, storia) si
  compongono con le rotte `/api/regni/{id}/…`, che valgono per ogni organizzazione;
- `POST /api/organizzazioni/{id}/membri` {tipo, id, rango_id?, forza?}: entra (requisiti, esclusiva per tipo, numeri,
  D331; `forza` salta i requisiti, non l'esclusiva né i numeri); `PATCH …/membri` {tipo, id, rango_id}: cambia rango;
  `POST …/membri/esce` {tipo, id}: esce;
- `POST /api/organizzazioni/{id}/ranghi`, `PATCH/DELETE /api/organizzazioni/ranghi/{rid}`: i ranghi (D330: `capo`,
  `max_membri`, `seggio_id`);
- `PUT /api/organizzazioni/{id}/requisiti`, `PUT /api/organizzazioni/tipi/{id}/requisiti`: i requisiti d'ingresso.

Il giocatore: `GET /api/organizzazioni/pg/{char_id}`: le organizzazioni del suo PG, con il rango, la descrizione, il
capo e gli altri membri con il rango (non per i tipi con la cittadinanza; scelta 4280).
Errori: 404 non trovato, 409 un limite (esclusiva, numeri, requisiti), 422 un valore sbagliato.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import fonti_mondo, gruppi, memo
from .. import organizzazioni as OR
from .. import status_istanze as SI
from ..accesso import pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Regno, User
from .. import in_blocco as IB
from .. import risposte as RISP
from ..rotte import errore

router = APIRouter(prefix="/api/organizzazioni", tags=["organizzazioni"])
master = [Depends(require_master)]


class TipoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=OR.NOME_MAX)
    descrizione: str | None = Field(None, max_length=4000)
    flag: list[Literal["esclusiva", "viaggiano_insieme", "cittadinanza", "incassa_chi_chiude"]] = Field(
        default_factory=list)


class TipoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=OR.NOME_MAX)
    descrizione: str | None = Field(None, max_length=4000)
    flag: list[Literal["esclusiva", "viaggiano_insieme", "cittadinanza", "incassa_chi_chiude"]] | None = None
    archiviato: bool | None = None


class OrgIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=OR.NOME_MAX)
    tipo_id: int
    descrizione: str | None = Field(None, max_length=4000)
    max_membri: int | None = Field(None, ge=1, le=OR.MEMBRI_MAX)
    esclusiva: bool = False


class OrgModifica(BaseModel):
    """Cambiano solo i campi indicati; `max_membri` null = nessun limite."""
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=OR.NOME_MAX)
    tipo_id: int | None = None
    descrizione: str | None = Field(None, max_length=4000)
    max_membri: int | None = Field(None, ge=1, le=OR.MEMBRI_MAX)
    esclusiva: bool | None = None
    archiviata: bool | None = None
    sede_id: int | None = None  # D508: un possedimento; null = nessuna sede
    nel_regno_id: int | None = None  # D508: il regno a cui appartiene (al più uno); null = nessuno


class MembroIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura"]
    id: int
    rango_id: int | None = None
    forza: bool = False


class RangoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=OR.RANGO_MAX)
    ordine: int = Field(0, ge=-1000, le=1000)
    max_membri: int | None = Field(None, ge=1, le=OR.MEMBRI_MAX)
    capo: bool = False
    seggio_id: int | None = None
    guida: bool = False  # D508: il rango guida l'organizzazione (possono essere più d'uno)


class RangoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=OR.RANGO_MAX)
    ordine: int | None = Field(None, ge=-1000, le=1000)
    max_membri: int | None = Field(None, ge=1, le=OR.MEMBRI_MAX)
    capo: bool | None = None
    seggio_id: int | None = None
    guida: bool | None = None  # D508


class RequisitoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    genere: Literal["cittadinanza", "razza", "livello", "titolo", "classe"]
    voce_id: int | None = None
    livello: int | None = Field(None, ge=1, le=1000)


def _fai(db: Session, fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except OR.Conflitto as e:
        db.rollback()
        raise HTTPException(409, str(e)) from None
    except OR.OrganizzazioneNonValida as e:
        db.rollback()
        msg = str(e)
        raise HTTPException(404 if "non trovat" in msg else 422, msg) from None


def _org(db: Session, oid: int) -> Regno:
    return _fai(db, OR.org, db, oid)


def _elenco(db: Session) -> dict:
    return {"tipi": [OR.tipo_api(db, v) for v in OR.tipi(db)],
            "organizzazioni": [OR.breve(db, r) for r in OR.tutte(db)]}


# ---------------------------------------------------------------- i tipi

@router.get("/tipi", dependencies=master, responses=RISP.forma(list[RISP.TipoOrg]))
def tipi(db: Session = Depends(get_db)):
    return [OR.tipo_api(db, v) for v in OR.tipi(db)]


@router.post("/tipi", status_code=201, dependencies=master, responses=RISP.forma(RISP.TipoOrg, 201))
def crea_tipo(data: TipoIn, db: Session = Depends(get_db)):
    v = _fai(db, OR.crea_tipo, db, data.nome, descrizione=data.descrizione, flag=data.flag)
    db.commit()
    memo.dimentica(db)
    return OR.tipo_api(db, v)


@router.patch("/tipi/{tid}", dependencies=master, responses=RISP.forma(RISP.TipoOrg))
def modifica_tipo(tid: int, data: TipoModifica, db: Session = Depends(get_db)):
    v = _fai(db, OR.modifica_tipo, db, tid, **data.model_dump(exclude_unset=True))
    db.commit()
    memo.dimentica(db)
    return OR.tipo_api(db, v)


@router.put("/tipi/{tid}/requisiti", dependencies=master, responses=RISP.forma(list[RISP.Requisito]))
def requisiti_tipo(tid: int, data: list[RequisitoIn], db: Session = Depends(get_db)):
    _fai(db, OR.imposta_requisiti, db, [r.model_dump() for r in data], tipo_id=tid)
    db.commit()
    return OR.requisiti_api(db, tipo_id=tid)


# ---------------------------------------------------------------- le organizzazioni

@router.get("", dependencies=master, responses=RISP.forma(RISP.OrganizzazioniEsito))
def elenco(db: Session = Depends(get_db)):
    return _elenco(db)


@router.post("", status_code=201, dependencies=master, responses=RISP.forma(RISP.Organizzazione, 201))
def crea(data: OrgIn, db: Session = Depends(get_db)):
    r = _fai(db, OR.crea, db, data.nome, data.tipo_id, descrizione=data.descrizione, max_membri=data.max_membri,
             esclusiva=data.esclusiva)
    db.commit()
    return OR.per_api(db, r)


@router.get("/pg/{char_id}", responses=RISP.forma(list[RISP.OrganizzazionePg]))
def del_pg(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Le organizzazioni del PG per il suo giocatore (e il Master): nome, tipo, rango, descrizione, capo e membri.
    D489: un regno nascosto che il PG non conosce (il Master gliel'ha negato) è «????»; il Master vede tutto."""
    from .. import regni as RG  # import locale: i regni importano le organizzazioni
    from .. import png_nomi  # D508: i PNG con i nomi che il PG conosce
    pg = pg_visibile(db, user, char_id)
    master = user.role == "master"
    out = RG.maschera(OR.del_pg(db, pg), RG.ignoti_a(db, [pg], master=master))
    return out if master else png_nomi.Nomi(db, pg).maschera(out)


@router.get("/{oid}", dependencies=master, responses=RISP.forma(RISP.Organizzazione))
def leggi(oid: int, db: Session = Depends(get_db)):
    return OR.per_api(db, _org(db, oid))


@router.patch("/{oid}", dependencies=master, responses=RISP.forma(RISP.Organizzazione))
def modifica(oid: int, data: OrgModifica, db: Session = Depends(get_db)):
    r = _fai(db, OR.modifica, db, oid, **data.model_dump(exclude_unset=True))
    db.commit()
    return OR.per_api(db, r)


@router.put("/{oid}/requisiti", dependencies=master, responses=RISP.forma(RISP.Organizzazione))
def requisiti(oid: int, data: list[RequisitoIn], db: Session = Depends(get_db)):
    _fai(db, OR.imposta_requisiti, db, [r.model_dump() for r in data], regno_id=oid)
    db.commit()
    return OR.per_api(db, _org(db, oid))


# ---------------------------------------------------------------- i membri

def _dopo(db: Session, r: Regno, chi) -> None:
    """Ciò che segue l'ingresso o l'uscita: gli status mantenuti (D124, D126: se il tipo fa viaggiare insieme), le
    passive «sempre» dei compagni, ciò che concedono le missioni aperte (D253)."""
    SI.controlla_mantenuti(db)
    if OR.ha(db, r, OR.INSIEME):
        gruppi.allinea(db, r)
    from .. import eventi, missioni  # import locale, come in app/gruppi.py
    missioni.membri_cambiati(db, [chi])
    eventi.membri_cambiati(db, [chi])  # D385: gli eventi dell'organizzazione che durano


@router.post("/{oid}/membri", dependencies=master, responses=RISP.forma(RISP.OrganizzazioniMembriNuovoEsito))
def entra(oid: int, data: MembroIn, db: Session = Depends(get_db)):
    r = _org(db, oid)
    p = _fai(db, OR.risolvi_portatore, db, data.model_dump())
    _fai(db, OR.entra, db, r, p, rango_id=data.rango_id, forza=data.forza)
    _dopo(db, r, p)
    db.commit()
    return {**OR.per_api(db, r), "note": fonti_mondo.note_raccolte(db)}  # D515: ciò che è stato consegnato


@router.patch("/{oid}/membri", dependencies=master, responses=RISP.forma(RISP.OrganizzazioniMembriModificaEsito))
def rango_del_membro(oid: int, data: MembroIn, db: Session = Depends(get_db)):
    r = _org(db, oid)
    p = _fai(db, OR.risolvi_portatore, db, data.model_dump())
    _fai(db, OR.imposta_rango, db, r, p, data.rango_id)
    db.commit()
    return {**OR.per_api(db, r), "note": fonti_mondo.note_raccolte(db)}


class Portatore(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura"]
    id: int


class MembriInBlocco(BaseModel):
    """D495: i membri scelti e il rango che ricevono tutti (null = nessuno)."""
    model_config = ConfigDict(extra="forbid")
    membri: list[Portatore] = Field(..., min_length=1, max_length=IB.MAX)
    rango_id: int | None = None


@router.patch("/{oid}/membri/in-blocco", dependencies=master,
              responses=RISP.forma(RISP.OrganizzazioniMembriInBloccoModificaEsito))
def membri_in_blocco(oid: int, data: MembriInBlocco, db: Session = Depends(get_db)):
    """D495: lo stesso rango a più membri; tutto o niente, un evento solo nella storia dell'organizzazione.
    → l'organizzazione, con `in_blocco = {cambiati, nomi, testo, evento_id}`."""
    from .. import regni as RG
    r = _org(db, oid)
    try:
        esito = IB.membri(db, oid, [m.model_dump() for m in data.membri], data.rango_id,
                          ora=RG._adesso(db), creato_at=RG._ora())
    except IB.InBloccoNonValido as ex:
        db.rollback()
        raise errore(ex) from None
    db.commit()
    return {**OR.per_api(db, r), "in_blocco": esito}


@router.post("/{oid}/membri/esce", dependencies=master, responses=RISP.forma(RISP.OrganizzazioniMembriEsceNuovoEsito))
def esce(oid: int, data: MembroIn, db: Session = Depends(get_db)):
    r = _org(db, oid)
    p = _fai(db, OR.risolvi_portatore, db, data.model_dump())
    if not OR.esce(db, r, p):
        raise HTTPException(404, f"{SI.nome_di(p)} non è in «{r.voce.nome}».")
    _dopo(db, r, p)
    db.commit()
    return {**OR.per_api(db, r), "note": fonti_mondo.note_raccolte(db)}


# ---------------------------------------------------------------- i ranghi

@router.post("/{oid}/ranghi", status_code=201, dependencies=master, responses=RISP.forma(RISP.Organizzazione, 201))
def crea_rango(oid: int, data: RangoIn, db: Session = Depends(get_db)):
    _fai(db, OR.crea_rango, db, oid, data.nome, ordine=data.ordine, max_membri=data.max_membri, capo=data.capo,
         seggio_id=data.seggio_id, guida=data.guida)
    db.commit()
    return OR.per_api(db, _org(db, oid))


@router.patch("/ranghi/{rid}", dependencies=master, responses=RISP.forma(RISP.Organizzazione))
def modifica_rango(rid: int, data: RangoModifica, db: Session = Depends(get_db)):
    x = _fai(db, OR.modifica_rango, db, rid, **data.model_dump(exclude_unset=True))
    oid = x.regno_id
    db.commit()
    return OR.per_api(db, _org(db, oid))


@router.delete("/ranghi/{rid}", dependencies=master, responses=RISP.forma(RISP.Organizzazione))
def elimina_rango(rid: int, db: Session = Depends(get_db)):
    from ..models import Rango
    x = db.get(Rango, rid)
    if x is None:
        raise HTTPException(404, "Rango non trovato.")
    oid = x.regno_id
    _fai(db, OR.elimina_rango, db, rid)
    db.commit()
    return OR.per_api(db, _org(db, oid))
