"""Il gesto unico (D224, app/gesto.py): chi usa quale abilità su quali bersagli, stimato o applicato.

- `GET /api/gesto/entita`: la lista unica delle entità, filtrata per chi la chiede (`chi`: con chi può agire;
  `bersagli`: su chi), più rarità e taglie per un bersaglio «a voce» descritto come una creatura.
- `GET /api/gesto/abilita?tipo=pg&id=1`: le abilità che quell'entità può usare, con ricarica e usi.
- `POST /api/gesto` {chi, abilita, nodi, bersagli, tiri, modo, ipotesi}: `modo` = «stima» (nessuna tabella cambia;
  senza `abilita` stima ogni abilità di chi agisce: il Simulatore) oppure «applica» (il motore esegue, il nucleo
  riscrive i portatori; con un PG che agisce la risposta porta la sua scheda). `ipotesi` (grado, bonus ai danni,
  risorse piene) vale solo per la stima, ed è del Master. `improvvisato` (D401) = un incantesimo improvvisato, la
  definizione in linea al posto di `abilita` (app/improvvisati.py): chiunque lo stima, lo applica il Master.
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .. import gesto as G
from .. import improvvisati as IMP
from .. import uso as USO
from .. import risposte as RISP
from ..auth import current_user
from ..db import get_db
from ..models import Character, User
from ..serialize import character_out
from sqlalchemy.orm import Session

router = APIRouter(prefix="/api/gesto", tags=["gesto"])


class EntitaIn(BaseModel):
    """Un'entità della lista: {tipo: pg|npc|creatura, id} oppure {tipo: voce, …} (un bersaglio inventato).
    `lato` = da che parte sta il bersaglio rispetto a chi agisce; vuoto = quello dell'abilità."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura", "voce"]
    id: int | None = None
    lato: Literal["alleato", "nemico"] | None = None
    nome: str = Field("", max_length=60)
    hp: float | None = Field(None, ge=1, le=1e12, allow_inf_nan=False)
    difesa: float = Field(0, ge=0, le=1e9, allow_inf_nan=False)
    evasione: float = Field(0, ge=0, le=95, allow_inf_nan=False)
    resistenza: float = Field(0, ge=0, le=100, allow_inf_nan=False)
    livello: int | None = Field(None, ge=0, le=9999)
    rarita: str | None = Field(None, max_length=20)
    taglia: str | None = Field(None, max_length=20)


class IpotesiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grado: int | None = Field(None, ge=1, le=100)
    bonus_danni: float = Field(0, ge=-100, le=1000, allow_inf_nan=False)
    risorse_piene: bool = False


class GestoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chi: EntitaIn
    abilita: str | None = Field(None, min_length=1, max_length=120)
    nodi: list[int] = Field(default_factory=list, max_length=USO.MAX_NODI)
    grado_lancio: int | None = Field(None, ge=1, le=10000)  # D437: con la capacità di frazionare il grado
    bersagli: list[EntitaIn] = Field(default_factory=list, max_length=G.MAX_BERSAGLI)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)
    modo: Literal["stima", "applica"] = "stima"
    ipotesi: IpotesiIn | None = None
    # D401: un incantesimo improvvisato, la definizione in linea (app/improvvisati.py) al posto di `abilita`
    improvvisato: dict[str, Any] | None = None


def fai(fn, *a, **kw):
    """Gli errori del gesto come risposte HTTP."""
    try:
        return fn(*a, **kw)
    except G.NonTrovato as ex:
        raise HTTPException(404, str(ex)) from None
    except G.Vietato as ex:
        raise HTTPException(403, str(ex)) from None
    except G.GestoNonValido as ex:
        raise HTTPException(422, str(ex)) from None


@router.get("/entita", responses=RISP.forma(RISP.ListaEntita))
def entita(come: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """`come` (D354): l'id del PG con cui guarda il giocatore (uno dei suoi; altrimenti il primo)."""
    return G.entita(db, user, {"tipo": "pg", "id": come} if come is not None else None)


@router.get("/abilita", responses=RISP.forma(RISP.GestoAbilitaEsito))
def abilita(tipo: Literal["pg", "npc", "creatura"], id: int, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    return {"abilita": fai(G.abilita_di, db, user, {"tipo": tipo, "id": id})}


@router.post("", responses=RISP.forma(RISP.Stima | RISP.GestoNuovoEsito | RISP.Applicato))
def gesto(data: GestoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if data.ipotesi is not None and (data.modo != "stima" or user.role != "master"):
        raise HTTPException(403 if user.role != "master" else 422, "Le ipotesi valgono solo per la stima del Master.")
    chi = data.chi.model_dump()
    bersagli = [b.model_dump() for b in data.bersagli]
    ipotesi = data.ipotesi.model_dump() if data.ipotesi else None
    imp = data.improvvisato
    if data.modo == "stima":
        if data.abilita is None and imp is None:
            return fai(G.stima_tutte, db, user, chi, bersagli, ipotesi)
        g = fai(G.prepara, db, user, chi, data.abilita, bersagli, data.nodi, ipotesi, imp, data.grado_lancio)
        return fai(G.stima, db, g, user.role == "master")
    if data.abilita is None and imp is None:
        raise HTTPException(422, "Scegli l'abilità da usare.")
    if imp is not None:
        try:
            IMP.puo_applicare(user)  # D401: il livello richiesto lo giudica il Master
        except IMP.NonPermesso as ex:
            raise HTTPException(403, str(ex)) from None
    g = fai(G.prepara, db, user, chi, data.abilita, bersagli, data.nodi, None, imp, data.grado_lancio)
    out = fai(G.applica, db, user, g, data.tiri)
    db.commit()
    if isinstance(g.attore, Character):
        db.refresh(g.attore)
        out["character"] = character_out(g.attore, master=user.role == "master")
    return out
