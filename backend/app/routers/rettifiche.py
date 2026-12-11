"""La rettifica del Master (D225): `POST /api/rettifiche` {portatore: {tipo, id}, risorsa_id, valore}.

Dare o togliere in modo piatto punti di qualsiasi risorsa è una rettifica: solo il Master, senza regole in mezzo (né
scudi né difese: il numero è quello deciso al tavolo). Il valore diventa quello indicato, tra 0 e il massimo, con la
funzione unica delle risorse (`risorse.dal_combattente`); il registro della plancia (chi ce l'ha) e quello del server
scrivono «Rettifica del Master». In uno scontro aperto vale dall'azione dopo: lo scontro rilegge le tabelle (D226).
Un colpo si dà con un'abilità (il gesto unico, D224). Quando il sistema sarà blindato la rettifica si toglierà.
"""
from __future__ import annotations

import logging
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import gesto as G
from .. import portatore_motore as PM
from .. import risorse, rules, serialize
from .. import risposte as RISP
from ..auth import require_master
from ..db import get_db
from ..models import Character, User
from .gesto import fai

router = APIRouter(prefix="/api/rettifiche", tags=["rettifiche"])
log = logging.getLogger("statisfy.rettifiche")


class PortatoreIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura"]
    id: int


class RettificaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    portatore: PortatoreIn
    risorsa_id: int
    valore: float = Field(ge=0, le=1e12, allow_inf_nan=False)


@router.post("", responses=RISP.forma(RISP.Rettificato))
def rettifica(data: RettificaIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    p = fai(G.portatore, db, data.portatore.tipo, data.portatore.id)
    ri = serialize.bearer_input(p)
    sua = next((r for r in ri.get("risorse") or [] if r["id"] == data.risorsa_id), None)
    if sua is None:
        raise HTTPException(422, f"{PM.nome_di(p)} non possiede questa risorsa.")
    mx = rules.num(rules.resource_maxes(ri).get(sua["code"]))
    prima = rules.num(rules.resource_values(ri).get(sua["code"]))
    dopo = rules.clean(min(mx, data.valore)) if mx > 0 else rules.clean(data.valore)
    risorse.dal_combattente(db, p, {sua["id"]: dopo}, {}, ri)
    riga = f"Rettifica del Master: {sua['codice']} {rules.fmt_res(prima)} → {rules.fmt_res(dopo)}."
    PM.annota(p, riga)
    log.info("%s (%s %s): %s", PM.nome_di(p), data.portatore.tipo, p.id, riga)
    db.commit()
    out = {"risorsa": {"id": sua["id"], "codice": sua["codice"], "nome": sua["name"]}, "prima": rules.clean(prima),
           "dopo": dopo}
    if isinstance(p, Character):
        db.refresh(p)
        out["character"] = serialize.character_out(p, master=True)
    return out
