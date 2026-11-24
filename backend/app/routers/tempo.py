"""Il tempo fuori dagli scontri (D15): il Master sceglie chi, per quanto e facendo cosa.

Passa da `tempo.avanza_tempo`, l'unica operazione che fa passare il tempo: le risorse si rigenerano secondo le regole
del contesto scelto (sul tempo trascorso, con i decimali: D38), le durate degli status e le ricariche della plancia
scalano in qualsiasi contesto (D39). Negli scontri il tempo passa a fine turno.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import risorse, rules, tempo
from .. import status_istanze as SI
from ..auth import require_master
from ..db import get_db
from ..models import Character
from ..serialize import maxes_of, resources_of, rules_input

router = APIRouter(prefix="/api/tempo", tags=["tempo"], dependencies=[Depends(require_master)])

MAX_SECONDI = 366 * 24 * 3600  # un anno di gioco in una volta sola è già molto


class AvanzaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    char_ids: list[int] = Field(min_length=1, max_length=200)
    secondi: int = Field(gt=0, le=MAX_SECONDI)
    contesto_id: int


def durata(secondi: int) -> str:
    """«90 secondi» → «1 min 30 s»: solo per il registro."""
    g, r = divmod(secondi, 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    parti = [f"{g} g" if g else "", f"{h} h" if h else "", f"{m} min" if m else "", f"{s} s" if s else ""]
    return " ".join(p for p in parti if p)


@router.get("/contesti")
def contesti(db: Session = Depends(get_db)):
    """I contesti fra cui scegliere e la durata di un turno di scontro. Per ogni contesto, le regole di rigenerazione
    che vi valgono: [{risorsa, formula, ogni_secondi}] (solo da leggere)."""
    out = []
    for c in risorse.contesti(db):
        regole = [{"risorsa": d["codice"], "ogni_secondi": g["ogni"],
                   "formula": rules.formula_text_of(g["formula"]) or "0"}
                  for d in risorse.definizioni(db) for g in d["regen"] if g["contesto_id"] == c["id"]]
        out.append({**c, "rigenerazioni": regole})
    return {"contesti": out, "turno_secondi": rules.TURNO_SECONDI}


@router.post("/avanza")
def avanza(data: AvanzaIn, db: Session = Depends(get_db)):
    """Fa passare `secondi` per i PG scelti, nel contesto scelto. Ogni PG riceve una riga nel registro del
    combattimento se una risorsa è cambiata, se uno status ha agito o è terminato, o se un'abilità è tornata pronta.
    Ritorna, per ogni PG, quanto ha recuperato (valori esatti, D38), le risorse di adesso, i nomi degli status scaduti
    (`scaduti`), ciò che hanno fatto i danni e le cure a turno (`scatti`: [{nome, scatti, hp, nascosto}] per ogni
    status che ha cambiato gli HP, D48), se gli
    HP sono arrivati a zero (`a_terra`) e le abilità tornate pronte (`pronte`, D39).
    La risposta è per il Master e nomina tutto; la riga nel registro del PG, che legge anche il giocatore, non nomina
    gli status nascosti (D53)."""
    if not any(c["id"] == data.contesto_id for c in risorse.contesti(db)):
        raise HTTPException(404, "Contesto non trovato.")
    ids = list(dict.fromkeys(data.char_ids))
    chars = {c.id: c for c in db.scalars(select(Character).where(Character.id.in_(ids))).unique()}
    mancanti = [i for i in ids if i not in chars]
    if mancanti:
        raise HTTPException(404, f"Personaggio {mancanti[0]} non trovato.")
    nome = next(c["nome"] for c in risorse.contesti(db) if c["id"] == data.contesto_id)
    try:
        esiti = tempo.avanza_tempo(db, [chars[i] for i in ids], data.secondi, data.contesto_id)
    except tempo.TempoNonValido as e:
        raise HTTPException(422, str(e)) from None
    out = []
    for e in esiti:
        c = e["portatore"]
        regen = {k: g for k, g in e["rigenerazione"].items() if g["gain"]}
        scaduti = [x["nome"] for x in e["durata_status"]["scaduti"]]
        pronte = list(e["ricariche"]["pronte"])
        status = SI.racconto(e["durata_status"])
        if regen or status or pronte:
            combat = {"position": "Mischia", "turn": 1, "cooldowns": [], "log": [], **(c.combat or {})}
            parti = [f"{g['label']} {rules.fmt_delta(g['gain'])}" for g in regen.values()] + status
            if pronte:
                parti.append("di nuovo pronte: " + ", ".join(pronte))
            rules.add_log(combat, f"Passano {durata(data.secondi)} ({nome}): " + ", ".join(parti) + ".")
            c.combat = combat
        ri = rules_input(c)
        out.append({"id": c.id, "name": c.name, "recuperato": {k: g["gain"] for k, g in regen.items()},
                    "resources": resources_of(ri), "maxes": maxes_of(ri), "scaduti": scaduti, "pronte": pronte,
                    "scatti": [{k: t[k] for k in ("nome", "scatti", "hp", "nascosto")}
                               for t in e["durata_status"]["scatti"] if t["hp"]],
                    "a_terra": bool(e["durata_status"]["a_terra"])})
    db.commit()
    return {"secondi": data.secondi, "contesto": {"id": data.contesto_id, "nome": nome}, "personaggi": out}
