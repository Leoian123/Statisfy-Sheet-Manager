"""Segreti della mappa dei legami (/api/legami/segreti, solo Master).

Un segreto è la verità dietro un legame: il tipo vero (o lo stesso del legame) e una nota. I giocatori vedono la
faccia del legame; il segreto lo vede solo chi lo ha scoperto (`rivelato_a` nelle rotte: dal passo 4 di D354, D373,
righe di visione del Master, app/visione.py). Uno per legame.

Rotte separate e piccole, con verbi espliciti (rivela / nascondi), così le può usare anche uno strumento o un agente
del Master senza passare dalla pagina: ogni risposta dice di che legame si tratta (`legame`: chi → chi, tipo).
Errori: 404 legame o segreto inesistente, 409 segreto già presente o versione cambiata, 422 dati non validi."""
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db
from ..models import Legame, SegretoLegame, User
from .legami import NOTA_MAX, Ctx, TipoId, ids, in_fila, nodo, now, pg_validi, testo, tipo_ok

router = APIRouter(prefix="/api/legami/segreti", tags=["segreti"], dependencies=[Depends(require_master)])


class SegretoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    legame_id: int
    tipo_id: TipoId | None = None   # None = stesso tipo della faccia visibile (D519: un tipo del catalogo)
    nota: str = Field("", max_length=NOTA_MAX)
    rivelato_a: list[int] = Field(default_factory=list, max_length=50)
    _n = field_validator("nota")(testo)
    _r = field_validator("rivelato_a")(ids)


class SegretoPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int | None = None
    tipo_id: TipoId | None = None
    stesso_tipo: bool = False  # true = torna al tipo del legame (tipo_id None)
    nota: str | None = Field(None, max_length=NOTA_MAX)
    rivelato_a: list[int] | None = Field(None, max_length=50)

    @field_validator("nota")
    @classmethod
    def _n(cls, v: str | None) -> str | None:
        return None if v is None else testo(v)

    @field_validator("rivelato_a")
    @classmethod
    def _r(cls, v: list[int] | None) -> list[int] | None:
        return None if v is None else ids(v)


class PgIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    char_ids: list[int] = Field(min_length=1, max_length=50)
    _r = field_validator("char_ids")(ids)


def _out(ctx: Ctx, s: SegretoLegame) -> dict:
    l = next((x for x in ctx.legami if x.id == s.legame_id), None)
    legame = None
    if l is not None and ctx.esiste(l.da) and ctx.esiste(l.a):
        nome = lambda k: nodo(ctx, ctx.canon(k, None), None)["nome"]
        legame = {"id": l.id, "da": ctx.canon(l.da, None), "a": ctx.canon(l.a, None), "da_nome": nome(l.da),
                  "a_nome": nome(l.a), "tipo_id": l.tipo_id, "nota": l.nota, "autore": ctx.pg[l.char_id].name if l.char_id in ctx.pg else "Master"}
    return {
        "id": s.id, "legame_id": s.legame_id, "legame": legame,
        "tipo_id": s.tipo_id, "tipo_nome": ctx.tipi[s.tipo_id]["nome"] if s.tipo_id in ctx.tipi else None, "nota": s.nota,
        "rivelato_a": [{"id": i, "nome": ctx.pg[i].name} for i in ctx.rivelati(s) if i in ctx.pg],
        "version": s.version, "created_at": s.created_at, "updated_at": s.updated_at,
    }


def _segreto(db: Session, sid: int) -> SegretoLegame:
    s = db.get(SegretoLegame, sid) if 0 < sid < 2 ** 62 else None
    if s is None:
        raise HTTPException(404, "Segreto non trovato.")
    return s


def _vuoto(tipo_id: int | None, nota: str, legame: Legame) -> bool:
    return not nota and (tipo_id is None or tipo_id == legame.tipo_id)


@router.get("", responses=RISP.forma(list[RISP.SegretoMaster]))
def elenco(legame_id: int | None = Query(None), char_id: int | None = Query(None),
           user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Tutti i segreti; `legame_id` = quello di un legame; `char_id` = quelli che quel PG ha scoperto."""
    ctx = Ctx(db)
    out = []
    for s in sorted(ctx.segreti.values(), key=lambda x: x.id):
        if legame_id is not None and s.legame_id != legame_id:
            continue
        if char_id is not None and char_id not in ctx.rivelati(s):
            continue
        out.append(_out(ctx, s))
    return out


@router.get("/{sid}", responses=RISP.forma(RISP.SegretoMaster))
def leggi(sid: int, user: User = Depends(require_master), db: Session = Depends(get_db)):
    return _out(Ctx(db), _segreto(db, sid))


@router.post("", status_code=201, responses=RISP.forma(RISP.SegretoMaster, 201))
@in_fila
def crea(data: SegretoIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    l = db.get(Legame, data.legame_id) if 0 < data.legame_id < 2 ** 62 else None
    if l is None:
        raise HTTPException(404, "Legame non trovato.")
    if db.scalar(select(SegretoLegame).where(SegretoLegame.legame_id == l.id)) is not None:
        raise HTTPException(409, "Questo legame ha già un segreto: modificalo.")
    if _vuoto(data.tipo_id, data.nota, l):
        raise HTTPException(422, "Un segreto dice qualcosa di diverso: scegli un altro tipo o scrivi una nota.")
    ctx = Ctx(db)
    if data.tipo_id is not None:
        tipo_ok(ctx.tipi, data.tipo_id)
    s = SegretoLegame(legame_id=l.id, tipo_id=data.tipo_id, nota=data.nota, created_at=now(), updated_at=now())
    db.add(s)
    db.flush()
    ctx.rivela_a(s, pg_validi(ctx, data.rivelato_a))
    db.commit()
    return _out(Ctx(db), s)


@router.patch("/{sid}", responses=RISP.forma(RISP.SegretoMaster))
@in_fila
def modifica(sid: int, data: SegretoPatch, user: User = Depends(require_master), db: Session = Depends(get_db)):
    s = _segreto(db, sid)
    if data.version is not None and data.version != s.version:
        raise HTTPException(409, "Questo segreto è stato cambiato altrove: ricarica.")
    l = db.get(Legame, s.legame_id)
    if data.stesso_tipo:
        s.tipo_id = None
    elif data.tipo_id is not None:
        s.tipo_id = tipo_ok(Ctx(db).tipi, data.tipo_id, gia=s.tipo_id)
    if data.nota is not None:
        s.nota = data.nota
    if l is not None and _vuoto(s.tipo_id, s.nota, l):
        raise HTTPException(422, "Un segreto dice qualcosa di diverso: per toglierlo usa DELETE.")
    if data.rivelato_a is not None:
        ctx = Ctx(db)
        ctx.rivela_a(s, pg_validi(ctx, data.rivelato_a))
    s.updated_at = now()
    db.commit()
    return _out(Ctx(db), s)


@router.post("/{sid}/rivela", responses=RISP.forma(RISP.SegretoMaster))
@in_fila
def rivela(sid: int, data: PgIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Aggiunge i PG a chi conosce il segreto (gli altri restano)."""
    s = _segreto(db, sid)
    ctx = Ctx(db)
    nuovi = pg_validi(ctx, data.char_ids)
    if not nuovi:
        raise HTTPException(404, "Personaggio non trovato.")
    ctx.rivela_a(s, sorted(set(ctx.rivelati(s)) | set(nuovi)))
    s.updated_at = now()
    db.commit()
    return _out(Ctx(db), s)


@router.post("/{sid}/nascondi", responses=RISP.forma(RISP.SegretoMaster))
@in_fila
def nascondi(sid: int, data: PgIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Toglie i PG da chi conosce il segreto (es. rivelato per errore)."""
    s = _segreto(db, sid)
    ctx = Ctx(db)
    ctx.rivela_a(s, [i for i in ctx.rivelati(s) if i not in set(data.char_ids)])
    s.updated_at = now()
    db.commit()
    return _out(Ctx(db), s)


@router.delete("/{sid}", status_code=204)
@in_fila
def elimina(sid: int, user: User = Depends(require_master), db: Session = Depends(get_db)):
    db.delete(_segreto(db, sid))
    db.commit()
    return Response(status_code=204)
