"""Il gruppo (D125): chi viaggia insieme. Lo compone e lo modifica il Master (Mondo → Catalogo → Gruppi).

- `GET /api/gruppi`: i gruppi con i membri e, per comporli, i portatori che si possono scegliere (PG, PNG, esemplari
  di creature vivi);
- `POST /api/gruppi`, `PATCH /api/gruppi/{id}`: crea, rinomina, cambia i membri e il capogruppo (D251);
- `POST /api/gruppi/{id}/sciogli`: lo archivia (D359), come ogni organizzazione: esce dall'elenco, la storia e i
  membri di allora restano; si riporta fra gli attivi da `PATCH /api/organizzazioni/{id}` {archiviata: false}.
  Un portatore sta in un solo gruppo: chi è già in un altro gruppo vi passa. Chi esce smette di mantenere gli status
  che aveva portato e perde quelli mantenuti dagli altri (D124, D126); chi entra riceve ciò che le passive «sempre»
  dei compagni tengono sul gruppo;
- `POST /api/gruppi/{id}/allinea`: le passive «sempre» dei membri tengono di nuovo sui compagni i loro status
  «finché l'origine lo mantiene» (dopo che il Master ne ha tolto uno a mano, o dopo una caduta in scontro).
- `POST /api/gruppi/mantenuti/smetti`: chi mantiene degli status smette volontariamente di mantenerli (D124), fuori
  dagli scontri. Lo può fare il Master per chiunque e il giocatore per il proprio PG (in uno scontro: «Smetti di
  mantenere» sulla plancia). Ciò che applica un'abilità passiva non si smette (D190): indicarla è un errore (422).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import portatore as PT
from .. import creature, famigli, gruppi, rules
from .. import status_istanze as SI
from .. import risposte as RISP
from ..accesso import vede
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, CreaturaIstanza, Npc, Scontro, User

router = APIRouter(prefix="/api/gruppi", tags=["gruppi"])
Tipo = Literal["pg", "npc", "creatura"]


class MembroIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Tipo
    id: int


class GruppoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=gruppi.NOME_MAX)
    membri: list[MembroIn] = Field(default_factory=list, max_length=gruppi.MEMBRI_MAX)


class GruppoModifica(BaseModel):
    """Cambiano solo i campi indicati; `membri` è l'elenco intero. `capogruppo` (D251) = uno dei membri (dopo il
    cambio dei membri, se c'è), o null per nessuno."""
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=gruppi.NOME_MAX)
    membri: list[MembroIn] | None = Field(None, max_length=gruppi.MEMBRI_MAX)
    capogruppo: MembroIn | None = None
    exp_modo: Literal[tuple(rules.EXP_MODES)] | None = None  # type: ignore[valid-type]  # D711


class SmettiIn(BaseModel):
    """Chi smette (`tipo`, `id`) e, se si indica, solo gli status nati da quell'abilità (`abilita_id`, la definizione)."""
    model_config = ConfigDict(extra="forbid")
    tipo: Tipo
    id: int
    abilita_id: int | None = None


def _gruppo(db: Session, gid: int):
    g = gruppi.gruppo(db, gid)
    if g is None:
        raise HTTPException(404, "Gruppo non trovato.")
    return g


def _membri(db: Session, righe: list[MembroIn]) -> list:
    try:
        return gruppi.risolvi_membri(db, [r.model_dump() for r in righe])
    except gruppi.GruppoNonValido as e:
        raise HTTPException(404, str(e)) from None


def _elenco(db: Session, **extra) -> dict:
    pg = db.scalars(select(Character).order_by(Character.id))
    png = db.scalars(select(Npc).order_by(Npc.id))
    # i comprimari senza nome di uno scontro finito non si propongono: resta chi ha un nome suo, un padrone, o non è di uno scontro
    finito = select(Scontro.id).where(Scontro.closed_at.is_not(None))
    es = db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.viva.is_(True),
                                                  or_(CreaturaIstanza.nome.is_not(None), CreaturaIstanza.id.in_(famigli.tutti_i_legati(db)),
                                                      CreaturaIstanza.scontro_id.is_(None),
                                                      CreaturaIstanza.scontro_id.not_in(finito)))
                    .order_by(CreaturaIstanza.id.desc()).limit(100))
    return {**extra, "gruppi": [gruppi.per_api(db, g) for g in gruppi.tutti(db)],
            "portatori": {"pg": [{"id": c.id, "nome": c.name} for c in pg],
                          "npc": [{"id": n.id, "nome": n.name} for n in png],
                          "creatura": [{"id": e.id, "nome": creature.nome_di(e)} for e in es]}}


@router.get("", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.Gruppi))
def elenco(db: Session = Depends(get_db)):
    """I gruppi e i portatori fra cui sceglierne i membri."""
    return _elenco(db)


@router.post("", status_code=201, dependencies=[Depends(require_master)], responses=RISP.forma(RISP.Gruppi, 201))
def crea(data: GruppoIn, db: Session = Depends(get_db)):
    """Un gruppo nuovo. `spostati` = chi era in un altro gruppo e vi è passato."""
    try:
        g, spostati = gruppi.crea(db, data.nome, _membri(db, data.membri))
    except gruppi.GruppoNonValido as e:
        raise HTTPException(422, str(e)) from None
    db.commit()
    return _elenco(db, id=g.voce_id, spostati=spostati, tempo=[])


@router.patch("/{gid}", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.Gruppi))
def modifica(gid: int, data: GruppoModifica, db: Session = Depends(get_db)):
    """Nome, membri, capogruppo. `spostati` = chi è passato da un altro gruppo; `tempo` = gli avvisi di D480 (chi
    entra avanti rispetto al presente del gruppo resta dov'è e decide il Master; chi è indietro lo ha raggiunto):
    [{pg {id, nome}, presente, presente_gruppo, testo}]."""
    g = _gruppo(db, gid)
    spostati: list[dict] = []
    avvisi: list[dict] = []
    try:
        if data.nome is not None:
            gruppi.rinomina(db, g, data.nome)
        if data.membri is not None:
            spostati = gruppi.imposta_membri(db, g, _membri(db, data.membri), avvisi_tempo=avvisi)
        if data.exp_modo is not None:
            gruppi.imposta_exp_modo(db, g, data.exp_modo)
        if "capogruppo" in data.model_fields_set:
            capo = _membri(db, [data.capogruppo])[0] if data.capogruppo is not None else None
            gruppi.imposta_capogruppo(db, g, capo)
    except gruppi.GruppoNonValido as e:
        raise HTTPException(422, str(e)) from None
    db.commit()
    return _elenco(db, id=g.voce_id, spostati=spostati, tempo=avvisi)


@router.post("/{gid}/sciogli", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.Gruppi))
def sciogli(gid: int, db: Session = Depends(get_db)):
    """D359: sciogliere un gruppo lo archivia (la storia e i membri di allora restano)."""
    try:
        gruppi.sciogli(db, _gruppo(db, gid))
    except gruppi.GruppoNonValido as e:
        raise HTTPException(409, str(e)) from None
    db.commit()
    return _elenco(db)


@router.post("/{gid}/allinea", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.Gruppi))
def allinea(gid: int, db: Session = Depends(get_db)):
    """Le passive «sempre» dei membri tengono di nuovo sui compagni i loro status mantenuti. `arrivati` =
    [{portatore, nome}] di ciò che è arrivato."""
    arrivati = gruppi.allinea(db, _gruppo(db, gid))
    db.commit()
    return _elenco(db, arrivati=arrivati)


@router.post("/mantenuti/smetti", responses=RISP.forma(RISP.GruppiMantenutiSmettiNuovoEsito))
def smetti(data: SmettiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Chi mantiene degli status smette di mantenerli (D124): si tolgono da tutti, con `rimuovi`. Il giocatore lo fa
    solo per il proprio PG. Ritorna {tolti: [{id, nome, portatore}]}."""
    p = PT.corpo(PT.prendi(db, data.tipo, data.id))
    if p is None or not vede(user, p):
        raise HTTPException(404, "Portatore non trovato.")
    try:
        tolti = SI.smetti_di_mantenere(db, p, data.abilita_id)
    except SI.IstanzaNonValida as e:  # D190: ciò che applica una passiva non si smette
        raise HTTPException(422, str(e)) from None
    db.commit()
    if user.role != "master":  # D53: il giocatore non legge i nomi degli status che non vede
        tolti = [{k: x[k] for k in ("id", "portatore")} for x in tolti]
    return {"tolti": tolti}
