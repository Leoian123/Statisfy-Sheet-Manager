"""La visione (D354, D371, D373): chi vede che cosa, con che grado, perché. Il dato è un portatore, uno status o, dal
passo 4, un dato del narrativo (legame, segreto, missione, obiettivo, finale, relazione fra regni) e, da D382, un fatto
nel tempo (innesco, seggio, vassallaggio, evento della storia dei regni o della reputazione, posizione) e, da D489
(revisione 0114), un regno in sé (`regno`: conoscere l'esistenza di un regno nascosto) e, da D507 (revisione 0122),
una parte del testo di un oggetto (`parte`). Solo il Master
(passo 1 di D354; l'interfaccia arriva con il passo 5). Il lettore è app/visione.py.

- `GET /api/visione?tipo=pg&id=1`: le visioni scritte (di un osservatore, se si indica: solo le sue righe, non quelle
  che eredita dalle organizzazioni);
- `PUT /api/visione`: scrive o cambia una visione (una per osservatore, dato, campo e fonte);
- `DELETE /api/visione/{id}`: la toglie (vale di nuovo ciò che dicono le altre fonti);
- `GET /api/visione/scelte`: chi può guardare e che cosa si può rivelare, con i nomi (D354 passo 5);
- `POST /api/visione/spiega`: il grado con cui un osservatore vede un dato, e tutte le fonti (la vincente per prima).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import presenti, ricordi
from .. import visione as V
from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db

router = APIRouter(prefix="/api/visione", tags=["visione"], dependencies=[Depends(require_master)])
TipoOss = Literal["pg", "npc", "creatura", "organizzazione"]
# D373: anche il narrativo (sì/no, campo vuoto, grado 0 o 3); D382: i fatti nel tempo che il calendario mostra
# D489 (revisione 0114): il regno in sé, sì/no (conoscere un regno nascosto)
TipoDato = Literal["pg", "npc", "creatura", "status", "legame", "segreto", "missione", "obiettivo", "finale", "relazione",
                   "innesco", "seggio", "vassallaggio", "evento_regno", "evento_reputazione", "posizione", "regno",
                   "parte",  # D507 (revisione 0122): una parte del testo di un oggetto, sì/no
                   "identita",  # D590 (revisione 0146): di chi è in realtà una personalità, sì/no
                   "alias"]  # D508 (revisione 0125): un altro nome di un PNG, sì/no


class Chi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: TipoOss
    id: int


class Cosa(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: TipoDato
    id: int


class Da(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura"]
    id: int


class VisioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    osservatore: Chi
    dato: Cosa
    campo: str = Field("", max_length=20)
    grado: int = Field(ge=V.NULLA, le=V.INTERO)
    fonte: Literal["master", "altri"] = "master"
    da: Da | None = None
    nota: str = Field("", max_length=V.NOTA_MAX)


class SpiegaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    osservatore: Chi
    dato: Cosa
    campo: str = Field("", max_length=20)


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except V.NonTrovata as e:
        raise HTTPException(404, str(e)) from None
    except V.VisioneNonValida as e:
        raise HTTPException(422, str(e)) from None


@router.get("", responses=RISP.forma(RISP.ElencoVisioni))
def elenco(tipo: TipoOss | None = None, id: int | None = None, dato_tipo: TipoDato | None = None,
           dato_id: int | None = None, db: Session = Depends(get_db)):
    """{visioni: [...], gradi: [...], campi: [...]}. `tipo`+`id`: di un osservatore; `dato_tipo`+`dato_id`: su un
    dato (la finestra «Rivela a…», D354 passo 5)."""
    oss = _fai(V.osservatore, db, tipo, id) if tipo is not None else None
    dat = _fai(V.dato, db, dato_tipo, dato_id) if dato_tipo is not None else None
    return {"visioni": [V.per_api(db, v) for v in V.elenco(db, oss, dat)], "gradi": list(V.GRADI),
            "campi": [c for c in V.CAMPI if c]}


@router.get("/scelte", responses=RISP.forma(RISP.Scelte))
def scelte(db: Session = Depends(get_db)):
    """Chi può guardare e che cosa si può rivelare, con i nomi (per la pagina «Visione» del Master)."""
    return V.scelte(db)


@router.put("", responses=RISP.forma(RISP.Visione))
def scrivi(data: VisioneIn, db: Session = Depends(get_db)):
    oss = _fai(V.osservatore, db, data.osservatore.tipo, data.osservatore.id)
    dat = _fai(V.dato, db, data.dato.tipo, data.dato.id)
    da = _fai(V.dato, db, data.da.tipo, data.da.id) if data.da is not None else None
    v = _fai(V.rivela, db, oss, dat, data.campo, data.grado, fonte=data.fonte, da=da, nota=data.nota)
    # D542: ciò che il Master mostra a un PG è un'osservazione, al presente del PG (avvisi di contatto, D473, D481)
    presenti.osserva_dato(db, oss, dat, data.grado)
    if data.grado:  # D587: e un ricordo, com'è adesso
        ricordi.mostrato(db, oss, dat, data.campo, fonte=data.fonte, da=da)
    db.commit()
    return V.per_api(db, v)


@router.delete("/{vid}", status_code=204)
def togli(vid: int, db: Session = Depends(get_db)):
    _fai(V.togli, db, vid)
    db.commit()


@router.post("/spiega", responses=RISP.forma(RISP.VisioneSpiegaNuovoEsito))
def spiega(data: SpiegaIn, db: Session = Depends(get_db)):
    oss = _fai(V.osservatore, db, data.osservatore.tipo, data.osservatore.id)
    dat = _fai(V.dato, db, data.dato.tipo, data.dato.id)
    return {"osservatore": V.chiave_api(db, oss), "dato": V.chiave_api(db, dat, dato_=True), "campo": data.campo,
            **_fai(V.spiega, db, oss, dat, data.campo)}
