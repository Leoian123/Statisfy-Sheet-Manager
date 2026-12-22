"""I numeri delle regole e gli insight (D88, D89).

- **`/api/regole`** (solo Master): i numeri delle regole che il Master può cambiare (app/regole.py). Oggi il
  rapporto fra i gradi, da cui dipende quanto vale un insight e quanto il progresso è amplificato in un prestito o
  ridotto in un blocco.
- **`/api/backlash/fasce`** (solo Master, D449): l'editor delle fasce del backlash — ciò che fa ogni fascia (il
  valore del flag sul suo status: lancio, danno, inerme) e le soglie (le regole `backlash_fascia_<k>_max`).
- **`/api/fasce-vita`** (solo Master, D506): le fasce della vita a parole (nome e soglia), nella scheda
  «Bilanciamento» delle regole; si riscrivono tutte insieme, senza sovrapporsi.
- **`/api/insight`** (solo Master): gli insight che il programma ha applicato da solo (app/insight.py). Il Master
  ne cambia i punti o li annulla.
- **`/api/characters/{id}/insight/{insight_id}/riapprendi`** (il giocatore per il suo PG, o il Master): al posto
  dell'insight il personaggio riapprende l'abilità da zero come nuova istanza (D62). Nessuna approvazione.
- **`/api/characters/{id}/insight/{insight_id}/separa`** (il giocatore per il suo PG, o il Master): al posto della
  salita al grado consegnato (D91) il personaggio tiene separate le due istanze (D103). Nessuna approvazione.

Gli insight applicati di un PG arrivano con la scheda (`GET /api/characters/{id}`, campo `insight`).
"""
from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import backlash as BL
from .. import fasce_vita as FV
from .. import talenti_livello as TL
from .. import insight as INS
from .. import regole
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from .characters import save

router = APIRouter(tags=["progresso"])


class RegolaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    valore: float = Field(allow_inf_nan=False)


class InsightIn(BaseModel):
    """`punti` = quanto vale l'insight, in punti maturati al grado ricevuto (100 = ciò che il programma dà)."""
    model_config = ConfigDict(extra="forbid")
    punti: float = Field(gt=0, le=INS.PUNTI_MAX, allow_inf_nan=False)


@router.get("/api/regole", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.RegoleEsito))
def leggi_regole(db: Session = Depends(get_db)):
    """I numeri delle regole: {regole: [{chiave, nome, descrizione, valore, seed, min, max}]}."""
    return {"regole": regole.tutte(db)}


@router.get("/api/regole/storia", dependencies=[Depends(require_master)],
            responses=RISP.forma(RISP.RegoleStoriaEsito))
def storia_regole(sessione: int | None = None, db: Session = Depends(get_db)):
    """D419: i cambi di regola, dal più recente (con `sessione`: solo quelli di quella sessione):
    {cambi: [{id, chiave, nome, prima, dopo, utente_id, utente, at, sessione, ora_gioco}]}."""
    return {"cambi": regole.storia(db, sessione)}


@router.put("/api/regole/{chiave}", responses=RISP.forma(RISP.RegoleScrittoEsito))
def imposta_regola(chiave: str, data: RegolaIn, db: Session = Depends(get_db), user: User = Depends(require_master)):
    """Cambia il valore di una regola. Vale da subito; ciò che è già stato dato non si ricalcola. Il cambio lascia la
    sua traccia (D419). Ritorna solo la regola cambiata: {regola: {chiave, nome, …}} (D419: prima tutte)."""
    if not regole.esiste(db, chiave):  # D420: anche la crescita di una rarità aggiunta al catalogo
        raise HTTPException(404, "Regola non trovata.")
    try:
        regole.imposta(db, chiave, data.valore, user.id)
    except regole.RegolaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {"regola": regole.una(db, chiave)}


class FasciaIn(BaseModel):
    """D449: una fascia da cambiare. `soglia` = la gravità più alta della fascia (non per l'ultima); `effetto` =
    {lancio 0–1, danno ≥ 0, a_terra sì/no}, anche solo in parte (il resto resta com'è)."""
    model_config = ConfigDict(extra="forbid")
    chiave: str = Field(max_length=40)
    soglia: float | None = Field(None, allow_inf_nan=False)
    effetto: dict[str, Any] | None = None


class FasceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fasce: list[FasciaIn] = Field(min_length=1, max_length=20)


@router.get("/api/backlash/fasce", dependencies=[Depends(require_master)],
            responses=RISP.forma(RISP.BacklashFasceEsito))
def leggi_fasce(db: Session = Depends(get_db)):
    """D449: {fasce: [{chiave, status_id, status, soglia, soglia_regola, effetto {lancio, danno, a_terra}, scritto}]}."""
    return {"fasce": BL.fasce(db)}


@router.put("/api/backlash/fasce", responses=RISP.forma(RISP.BacklashFasceEsito))
def imposta_fasce(data: FasceIn, db: Session = Depends(get_db), user: User = Depends(require_master)):
    """D449: cambia le fasce indicate, tutte o nessuna (422 con il motivo). Le soglie passano da `regole.imposta` e
    lasciano la traccia del cambio (D419). Ritorna {fasce} come la lettura."""
    try:
        out = BL.imposta_fasce(db, [f.model_dump(exclude_unset=True) for f in data.fasce], user.id)
    except BL.FasciaNonValida as ex:
        db.rollback()
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {"fasce": out}


class FasciaVitaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=FV.NOME_MAX)
    soglia: float = Field(ge=0, le=100, allow_inf_nan=False)


class FasceVitaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fasce: list[FasciaVitaIn] = Field(min_length=2, max_length=FV.FASCE_MAX)


@router.get("/api/fasce-vita", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.FasceVitaEsito))
def leggi_fasce_vita(db: Session = Depends(get_db)):
    """D506: {fasce: [{id, nome, soglia}]} dalla più alta. Una fascia vale sopra la sua soglia (in % della vita
    massima); quella a 100 a vita piena; a 0 HP si è inerme."""
    return {"fasce": FV.tutte(db)}


@router.put("/api/fasce-vita", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.FasceVitaEsito))
def imposta_fasce_vita(data: FasceVitaIn, db: Session = Depends(get_db)):
    """D506: il Master riscrive le fasce, tutte insieme. Le soglie non si ripetono e ci sono 0 e 100 (422 con il
    motivo). Ritorna {fasce} come la lettura."""
    try:
        out = FV.imposta(db, [f.model_dump() for f in data.fasce])
    except FV.FasceNonValide as ex:
        db.rollback()
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {"fasce": out}


class TalentoLivelloIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    livello: int = Field(ge=1, le=100000)
    rarita_id: int = Field(ge=1)


class TalentiLivelloIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    livelli: list[TalentoLivelloIn] = Field(min_length=1, max_length=TL.RIGHE_MAX)


@router.get("/api/talenti-livello", dependencies=[Depends(require_master)],
            responses=RISP.forma(RISP.TalentiLivelloEsito))
def leggi_talenti_livello(db: Session = Depends(get_db)):
    """D570: la scala dei talenti: {livelli: [{livello, rarita_id, rarita}] per livello, rarita: [{id, nome}] fra
    cui si sceglie}."""
    return {"livelli": TL.tutte(db), "rarita": TL.rarita(db)}


@router.put("/api/talenti-livello", dependencies=[Depends(require_master)],
            responses=RISP.forma(RISP.TalentiLivelloEsito))
def imposta_talenti_livello(data: TalentiLivelloIn, db: Session = Depends(get_db)):
    """D570: il Master riscrive la scala, tutta insieme (422 se un livello si ripete o una rarità non c'è). Ritorna
    come la lettura."""
    try:
        out = TL.imposta(db, [r.model_dump() for r in data.livelli])
    except TL.ScalaNonValida as ex:
        db.rollback()
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {"livelli": out, "rarita": TL.rarita(db)}


@router.get("/api/insight", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.InsightEsito))
def elenco(stato: Literal["applicato", "annullato", "riappreso", "tutti"] = "applicato", db: Session = Depends(get_db)):
    """Gli insight, dal più recente. Senza indicare lo stato: quelli applicati."""
    return {"insight": INS.tutti(db, stato=None if stato == "tutti" else stato)}


def _insight(db: Session, insight_id: int):
    ins = INS.per_id(db, insight_id)
    if ins is None:
        raise HTTPException(404, "Insight non trovato.")
    return ins


@router.patch("/api/insight/{insight_id}", dependencies=[Depends(require_master)],
              responses=RISP.forma(RISP.InsightModificaEsito))
def modifica(insight_id: int, data: InsightIn, db: Session = Depends(get_db)):
    """Il Master cambia quanto vale un insight: l'istanza torna a com'era e avanza con i punti indicati."""
    ins = _insight(db, insight_id)
    try:
        INS.modifica(db, ins, data.punti)
    except INS.InsightNonValido as ex:
        raise HTTPException(409, str(ex)) from None
    db.commit()
    return {"insight": INS.uno(db, ins)}


@router.post("/api/insight/{insight_id}/annulla", dependencies=[Depends(require_master)],
             responses=RISP.forma(RISP.InsightModificaEsito))
def annulla(insight_id: int, db: Session = Depends(get_db)):
    """Il Master toglie un insight: l'istanza torna al grado e alla percentuale di prima."""
    ins = _insight(db, insight_id)
    try:
        INS.annulla(db, ins)
    except INS.InsightNonValido as ex:
        raise HTTPException(409, str(ex)) from None
    db.commit()
    return {"insight": INS.uno(db, ins)}


@router.post("/api/characters/{char_id}/insight/{insight_id}/riapprendi", status_code=201,
             responses=RISP.forma(RISP.CharactersInsightRiapprendiNuovoEsito, 201))
def riapprendi(char_id: int, insight_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Al posto dell'insight, riapprendere** (D88, D62): l'insight si toglie e nasce una nuova istanza della stessa
    abilità, al grado I. Lo sceglie il giocatore per il suo PG, o il Master. Ritorna la scheda e l'istanza nata."""
    c = pg_visibile(db, user, char_id)
    ins = INS.per_id(db, insight_id)
    if ins is None or ins.pg_id != c.id:
        raise HTTPException(404, "Insight non trovato.")
    try:
        INS.riapprendi(db, ins)
    except INS.InsightNonValido as ex:
        raise HTTPException(409, str(ex)) from None
    nuova = ins.nuova_istanza_id
    return {"character": save(db, c, user), "istanza_id": nuova}


@router.post("/api/characters/{char_id}/insight/{insight_id}/separa", status_code=201,
             responses=RISP.forma(RISP.CharactersInsightRiapprendiNuovoEsito, 201))
def separa(char_id: int, insight_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Al posto della salita, tenere separate le istanze** (D103): l'istanza che aveva torna com'era prima della
    consegna, e quella consegnata nasce come istanza distinta, al grado consegnato e allo 0%. Nessun insight. Lo
    sceglie il giocatore per il suo PG, o il Master. Ritorna la scheda e l'istanza nata."""
    c = pg_visibile(db, user, char_id)
    ins = INS.per_id(db, insight_id)
    if ins is None or ins.pg_id != c.id:
        raise HTTPException(404, "Insight non trovato.")
    try:
        INS.separa(db, ins)
    except INS.InsightNonValido as ex:
        raise HTTPException(409, str(ex)) from None
    nuova = ins.nuova_istanza_id
    return {"character": save(db, c, user), "istanza_id": nuova}
