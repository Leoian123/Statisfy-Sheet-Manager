"""Gestione della mappa dei legami (/api/legami/impostazioni, solo Master): le piccole regole che il Master cambia
senza toccare il codice.

- Tipi di legame: rinominarli, cambiarne il tono (colore della freccia), nasconderli (non si scelgono più per i legami
  nuovi, quelli esistenti restano), riordinarli, aggiungerne di propri ed eliminare quelli propri. Un tipo in uso si
  elimina solo spostando i suoi legami e segreti su un altro tipo (`sposta_in`); i tipi di base si nascondono soltanto.
- Chi vede i legami nuovi: quelli del Master (`vis_master`) e quelli scritti dai giocatori (`vis_giocatori`).
- Un riepilogo di quello che aspetta il Master nella mappa.

Ogni rotta risponde con lo stato intero, così la finestra si ridisegna con una sola risposta."""
import re
import unicodedata
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from ..auth import require_master
from ..db import get_db
from ..models import Legame
from .legami import NOTA_MAX, Ctx, Tipo, in_fila, now, riga, togli_legami

router = APIRouter(prefix="/api/legami/impostazioni", tags=["legami"], dependencies=[Depends(require_master)])

MAX_TIPI = 40
LABEL_MAX = 30
Tono = Literal["positivo", "neutro", "teso", "negativo"]
VisNuovi = Literal["tutti", "nessuno"]


class RegoleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vis_master: VisNuovi | None = None
    vis_giocatori: VisNuovi | None = None


class TipoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(max_length=LABEL_MAX * 2)
    tono: Tono = "neutro"
    _l = field_validator("label")(riga)


class TipoPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str | None = Field(None, max_length=LABEL_MAX * 2)
    tono: Tono | None = None
    nascosto: bool | None = None
    sposta: Literal[-1, 1] | None = None   # su (-1) o giù (+1) nell'elenco

    @field_validator("label")
    @classmethod
    def _l(cls, v: str | None) -> str | None:
        return None if v is None else riga(v)


def stato(ctx: Ctx) -> dict:
    usati: dict[str, int] = {}
    for l in ctx.legami:
        usati[l.tipo] = usati.get(l.tipo, 0) + 1
    segreti: dict[str, int] = {}
    for s in ctx.segreti.values():
        if s.tipo:
            segreti[s.tipo] = segreti.get(s.tipo, 0) + 1
    return {
        "tipi": [{"key": k, **v, "usati": usati.get(k, 0), "segreti": segreti.get(k, 0)} for k, v in ctx.tipi.items()],
        "vis_master": ctx.imp.vis_master if ctx.imp.vis_master in ("tutti", "nessuno") else "tutti",
        "vis_giocatori": ctx.imp.vis_giocatori if ctx.imp.vis_giocatori in ("tutti", "nessuno") else "nessuno",
        "riepilogo": {
            "legami": len(ctx.legami),
            "legami_giocatori": sum(1 for l in ctx.legami if l.char_id is not None),
            "legami_giocatori_privati": sum(1 for l in ctx.legami if l.char_id is not None and l.visibilita == "nessuno"),
            "persone_da_collegare": sum(1 for p in ctx.per.values() if p.char_id is not None and p.npc_id not in ctx.png),
            "segreti": len(ctx.segreti),
            "segreti_rivelati": sum(1 for s in ctx.segreti.values() if s.rivelato_a),
        },
    }


def salva(db: Session, ctx: Ctx, t: dict[str, dict]) -> None:
    ctx.imp.tipi = [{"key": k, "label": v["label"], "tono": v["tono"], "nascosto": v["nascosto"]} for k, v in t.items()]
    if ctx.imp not in db:
        db.add(ctx.imp)
    db.commit()


def _label_libera(t: dict[str, dict], label: str, escludi: str | None = None) -> str:
    if not label:
        raise HTTPException(422, "Dai un nome al tipo di legame.")
    if len(label) > LABEL_MAX:
        raise HTTPException(422, f"Nome troppo lungo: al più {LABEL_MAX} caratteri.")
    if any(k != escludi and v["label"].casefold() == label.casefold() for k, v in t.items()):
        raise HTTPException(409, f"C'è già un tipo «{label}».")
    return label


def _chiave(t: dict[str, dict], label: str) -> str:
    """Chiave ASCII per un tipo nuovo, dal nome («Patto di sangue» → "x_patto_di_sangue")."""
    base = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")[:18] or "tipo"
    k, n = f"x_{base}", 2
    while k in t:
        suf = str(n)
        k, n = f"x_{base[:18 - len(suf)]}{suf}", n + 1
    return k


def _tipo(t: dict[str, dict], key: str) -> dict:
    if key not in t:
        raise HTTPException(404, "Tipo di legame non trovato.")
    return t[key]


@router.get("")
def leggi(db: Session = Depends(get_db)):
    return stato(Ctx(db))


@router.put("")
@in_fila
def regole(data: RegoleIn, db: Session = Depends(get_db)):
    ctx = Ctx(db)
    if data.vis_master is not None:
        ctx.imp.vis_master = data.vis_master
    if data.vis_giocatori is not None:
        ctx.imp.vis_giocatori = data.vis_giocatori
    salva(db, ctx, ctx.tipi)
    return stato(Ctx(db))


@router.post("/tipi", status_code=201)
@in_fila
def nuovo_tipo(data: TipoIn, db: Session = Depends(get_db)):
    ctx = Ctx(db)
    t = dict(ctx.tipi)
    if len(t) >= MAX_TIPI:
        raise HTTPException(422, f"Al più {MAX_TIPI} tipi: elimina o unisci quelli che non usi.")
    label = _label_libera(t, data.label)
    t[_chiave(t, label)] = {"label": label, "tono": data.tono, "nascosto": False, "base": False}
    salva(db, ctx, t)
    return stato(Ctx(db))


@router.patch("/tipi/{key}")
@in_fila
def modifica_tipo(key: Tipo, data: TipoPatch, db: Session = Depends(get_db)):
    ctx = Ctx(db)
    t = {k: dict(v) for k, v in ctx.tipi.items()}
    x = _tipo(t, key)
    if data.label is not None:
        x["label"] = _label_libera(t, data.label, escludi=key)
    if data.tono is not None:
        x["tono"] = data.tono
    if data.nascosto is not None:
        if data.nascosto and not any(not v["nascosto"] for k, v in t.items() if k != key):
            raise HTTPException(422, "Almeno un tipo di legame deve restare disponibile.")
        x["nascosto"] = data.nascosto
    if data.sposta is not None:
        keys = list(t)
        i = keys.index(key)
        j = i + data.sposta
        if 0 <= j < len(keys):
            keys[i], keys[j] = keys[j], keys[i]
            t = {k: t[k] for k in keys}
    salva(db, ctx, t)
    return stato(Ctx(db))


@router.delete("/tipi/{key}")
@in_fila
def elimina_tipo(key: Tipo, sposta_in: Tipo | None = Query(None), db: Session = Depends(get_db)):
    """Elimina un tipo aggiunto dal Master. Se è in uso serve `sposta_in`: i suoi legami e segreti passano a quel tipo
    (un legame che diventerebbe il doppione di un altro gli lascia la nota e il segreto, poi sparisce)."""
    ctx = Ctx(db)
    t = dict(ctx.tipi)
    x = _tipo(t, key)
    if x["base"]:
        raise HTTPException(422, "I tipi di base non si eliminano: nascondilo, così non si sceglie più.")
    legami = [l for l in ctx.legami if l.tipo == key]
    segreti = [s for s in ctx.segreti.values() if s.tipo == key]
    if (legami or segreti) and sposta_in is None:
        raise HTTPException(409, f"Il tipo «{x['label']}» è in uso: scegli in quale tipo spostare i suoi legami.")
    if sposta_in is not None and (sposta_in == key or sposta_in not in t):
        raise HTTPException(422, "Scegli un altro tipo esistente in cui spostare i legami.")
    for l in legami:
        gemello = next((g for g in ctx.legami if g.id != l.id and g.char_id == l.char_id and g.tipo == sposta_in
                        and {g.da, g.a} == {l.da, l.a}), None)
        if gemello is None:
            l.tipo = sposta_in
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
        s.tipo = None if l is not None and l.tipo == sposta_in else sposta_in
        s.updated_at = now()
        if s.tipo is None and not s.nota:
            db.delete(s)   # il segreto non dice più nulla di diverso
    del t[key]
    salva(db, ctx, t)
    return stato(Ctx(db))

