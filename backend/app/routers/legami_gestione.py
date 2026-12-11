"""Gestione della mappa dei legami (/api/legami/impostazioni, solo Master): le piccole regole che il Master cambia
senza toccare il codice.

- Tipi di legame (D519): voci del catalogo (`tipo_legame`, app/tipi_legame.py), per id. Il Master li rinomina, ne
  cambia il tono (colore della freccia), li nasconde (la voce si archivia: non si scelgono più per i legami nuovi,
  quelli esistenti restano), li riordina, ne aggiunge e li **unisce** a un altro: i legami e i segreti passano
  all'altro tipo (`sposta_in`) e quello di prima si archivia. Nessun tipo è speciale (D112).
- Un riepilogo di quello che aspetta il Master nella mappa.

Ogni rotta risponde con lo stato intero, così la finestra si ridisegna con una sola risposta."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import tipi_legame as TL
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Legame, User
from .legami import NOTA_MAX, Ctx, TipoId, in_fila, now, togli_legami

router = APIRouter(prefix="/api/legami/impostazioni", tags=["legami"], dependencies=[Depends(require_master)])

Tono = Literal[TL.TONI]  # type: ignore[valid-type]


class TipoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(max_length=TL.NOME_MAX * 2)
    tono: Tono = "neutro"


class TipoPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, max_length=TL.NOME_MAX * 2)
    tono: Tono | None = None
    archiviata: bool | None = None
    sposta: Literal[-1, 1] | None = None   # su (-1) o giù (+1) nell'elenco


def _fai(fn, *a, **k):
    try:
        return fn(*a, **k)
    except TL.TipoNonTrovato as ex:
        raise HTTPException(404, str(ex)) from None
    except TL.TipoNonValido as ex:
        raise HTTPException(422, str(ex)) from None


def stato(ctx: Ctx) -> dict:
    usati: dict[int, int] = {}
    for l in ctx.legami:
        usati[l.tipo_id] = usati.get(l.tipo_id, 0) + 1
    segreti: dict[int, int] = {}
    for s in ctx.segreti.values():
        if s.tipo_id:
            segreti[s.tipo_id] = segreti.get(s.tipo_id, 0) + 1
    return {
        "tipi": [{**x, "usati": usati.get(x["id"], 0), "segreti": segreti.get(x["id"], 0)} for x in TL.per_api(ctx.tipi)],
        "toni": TL.toni_api(),
        "riepilogo": {
            "legami": len(ctx.legami),
            "legami_giocatori": sum(1 for l in ctx.legami if l.char_id is not None),
            "legami_giocatori_privati": sum(1 for l in ctx.legami if l.char_id is not None and not ctx.rivelati(l)),
            "persone_da_collegare": sum(1 for p in ctx.per.values() if p.char_id is not None and p.npc_id not in ctx.png),
            "segreti": len(ctx.segreti),
            "segreti_rivelati": sum(1 for s in ctx.segreti.values() if ctx.rivelati(s)),
        },
    }


@router.get("", responses=RISP.forma(RISP.Impostazioni))
def leggi(db: Session = Depends(get_db)):
    return stato(Ctx(db))


@router.post("/tipi", status_code=201, responses=RISP.forma(RISP.Impostazioni, 201))
@in_fila
def nuovo_tipo(data: TipoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _fai(TL.crea, db, data.nome, data.tono, creata_da=user.id)
    db.commit()
    return stato(Ctx(db))


@router.patch("/tipi/{tipo_id}", responses=RISP.forma(RISP.Impostazioni))
@in_fila
def modifica_tipo(tipo_id: TipoId, data: TipoPatch, db: Session = Depends(get_db)):
    _fai(TL.modifica, db, tipo_id, nome=data.nome, tono=data.tono, archiviata=data.archiviata, sposta=data.sposta)
    db.commit()
    return stato(Ctx(db))


@router.delete("/tipi/{tipo_id}", responses=RISP.forma(RISP.Impostazioni))
@in_fila
def elimina_tipo(tipo_id: TipoId, sposta_in: TipoId | None = Query(None), db: Session = Depends(get_db)):
    """Toglie un tipo dalla mappa: la voce si archivia (le voci del catalogo non si cancellano). Se è in uso serve
    `sposta_in`: i suoi legami e segreti passano a quel tipo (un legame che diventerebbe il doppione di un altro gli
    lascia la nota e il segreto, poi sparisce)."""
    ctx = Ctx(db)
    if tipo_id not in ctx.tipi:
        raise HTTPException(404, "Tipo di legame non trovato.")
    x = ctx.tipi[tipo_id]
    legami = [l for l in ctx.legami if l.tipo_id == tipo_id]
    segreti = [s for s in ctx.segreti.values() if s.tipo_id == tipo_id]
    if (legami or segreti) and sposta_in is None:
        raise HTTPException(409, f"Il tipo «{x['nome']}» è in uso: scegli in quale tipo spostare i suoi legami.")
    if sposta_in is None:
        _fai(TL.modifica, db, tipo_id, archiviata=True)
        db.commit()
        return stato(Ctx(db))
    _fai(TL.unisci, db, tipo_id, sposta_in)
    for l in legami:
        gemello = next((g for g in ctx.legami if g.id != l.id and g.char_id == l.char_id and g.tipo_id == sposta_in
                        and {g.da, g.a} == {l.da, l.a}), None)
        if gemello is None:
            l.tipo_id = sposta_in
            l.updated_at = now()
            continue
        if l.nota and l.nota not in gemello.nota:
            gemello.nota = (f"{gemello.nota}\n{l.nota}" if gemello.nota else l.nota)[:NOTA_MAX]
        gemello.reciproco = gemello.reciproco or l.reciproco
        gemello.updated_at = now()
        s = ctx.segreti.get(l.id)
        if s is not None and gemello.id not in ctx.segreti:
            s.legame_id = gemello.id
            ctx.segreti[gemello.id] = ctx.segreti.pop(l.id)
        db.flush()
        togli_legami(db, Legame.id == l.id)   # toglie anche il segreto rimasto attaccato
        ctx.legami.remove(l)
        ctx.segreti.pop(l.id, None)
    db.flush()
    for s in segreti:
        if s.legame_id not in ctx.segreti or ctx.segreti[s.legame_id] is not s:
            continue   # già tolto insieme al suo legame
        l = next((g for g in ctx.legami if g.id == s.legame_id), None)
        s.tipo_id = None if l is not None and l.tipo_id == sposta_in else sposta_in
        s.updated_at = now()
        if s.tipo_id is None and not s.nota:
            db.delete(s)   # il segreto non dice più nulla di diverso
    db.commit()
    return stato(Ctx(db))
