"""Catalogo degli status, regole di combinazione (passo 6a; D4, D12) e status addosso ai portatori (passo 6b; D4,
D15). Solo Master.

Gli status si leggono; le regole di combinazione si creano e si tolgono. Una regola non applica nulla: quando in uno
scontro un combattente si trova addosso i due status, il sistema apre una richiesta di decisione
(`combinazione_status`) che il Master chiude da `POST /api/tickets/{id}/decisione`.
L'editor per creare e modificare gli status arriva con gli editor del catalogo: fino ad allora valgono quelli di
partenza.

Il Master può dare, togliere e modificare uno status su qualsiasi portatore (PG, PNG, esemplare di creatura), in
qualunque momento, dentro o fuori da uno scontro: `/portatori/{tipo}/{id}` e `/istanze/{id}`. Lo status si sceglie dal
catalogo. Sono le tre operazioni di app/status_istanze.py; se il portatore è in uno scontro in corso, lo scontro le
vede alla sua prossima azione.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import rules, status
from .. import status_istanze as SI
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, User

router = APIRouter(prefix="/api/status", tags=["status"], dependencies=[Depends(require_master)])


class RegolaIn(BaseModel):
    """Gli status si indicano con l'id oppure, come nelle meccaniche, con il nome: il nome diventa un id in un punto
    solo (`status.risolvi`). L'ordine dei primi due non conta."""
    model_config = ConfigDict(extra="forbid")
    status_a: int | str
    status_b: int | str
    risultato: int | str


def _catalogo(db: Session) -> dict:
    defs = status.definizioni(db)
    nome = {d["id"]: d["nome"] for d in defs}
    return {
        "status": [{k: d[k] for k in ("id", "nome", "descrizione", "parent_id", "categoria", "polarita",
                                      "durata_suggerita_s", "stack_max", "soglia", "diventa_id", "dispellabile",
                                      "tipo_danno", "flags", "flags_propri", "alias", "archiviata")} for d in defs],
        "turno_secondi": rules.TURNO_SECONDI,
        "combinazioni": [{**r, "a_nome": nome.get(r["a"]), "b_nome": nome.get(r["b"]),
                          "risultato_nome": nome.get(r["risultato"])} for r in status.regole(db)],
    }


@router.get("")
def catalogo(db: Session = Depends(get_db)):
    """Gli status del catalogo (con i flag ereditati da quello da cui derivano) e le regole di combinazione."""
    return _catalogo(db)


@router.post("/combinazioni", status_code=201)
def crea_combinazione(data: RegolaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    tab = status.per_scontro(db)
    ids = []
    for campo, rif in (("Primo status", data.status_a), ("Secondo status", data.status_b), ("Risultato", data.risultato)):
        sid = status.risolvi(tab, rif)
        if sid is None:
            raise HTTPException(422, f"{campo}: «{rif}» non è uno status del catalogo.")
        ids.append(sid)
    try:
        status.crea_regola(db, ids[0], ids[1], ids[2], creata_da=user.id)
    except status.StatusNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _catalogo(db)


@router.delete("/combinazioni/{regola_id}")
def elimina_combinazione(regola_id: int, db: Session = Depends(get_db)):
    if not status.elimina_regola(db, regola_id):
        raise HTTPException(404, "Regola di combinazione non trovata.")
    db.commit()
    return _catalogo(db)


# ---------------------------------------------------------------- status addosso ai portatori (passo 6b)

Tipo = Literal["pg", "npc", "creatura"]


class ApplicaIn(BaseModel):
    """`status` = id oppure nome dello status del catalogo. Durata: `durata_s` in secondi, oppure `perenne`; senza
    nessuno dei due vale la durata suggerita dello status e, se non ne ha, resta finché non viene rimosso.
    `visibile` falso = il giocatore non lo vede (D53): lo status agisce comunque."""
    model_config = ConfigDict(extra="forbid")
    status: int | str
    durata_s: int | None = Field(None, ge=1, le=SI.MAX_SECONDI)
    perenne: bool = False
    stack: int = Field(1, ge=1, le=SI.STACK_MAX)
    valore: float = Field(0, ge=-1e9, le=1e9, allow_inf_nan=False)
    chiave: str = Field("", max_length=40)
    visibile: bool = True


class ModificaIn(BaseModel):
    """Solo i campi indicati cambiano. `perenne` toglie la scadenza; `durata_s` la imposta (allunga o accorcia);
    `visibile` mostra o nasconde lo status al giocatore (D53)."""
    model_config = ConfigDict(extra="forbid")
    durata_s: int | None = Field(None, ge=1, le=SI.MAX_SECONDI)
    perenne: bool = False
    stack: int | None = Field(None, ge=1, le=SI.STACK_MAX)
    valore: float | None = Field(None, ge=-1e9, le=1e9, allow_inf_nan=False)
    visibile: bool | None = None


def _portatore(db: Session, tipo: str, pid: int):
    p = db.get(SI.TIPI[tipo], pid)
    if p is None:
        raise HTTPException(404, "Portatore non trovato.")
    return p


def _addosso(db: Session, p) -> dict:
    # queste rotte sono solo del Master: riceve anche gli status nascosti al giocatore (D53)
    return {"portatore": {**SI.chiave_di(p), "nome": SI.nome_di(p)}, "status": SI.di(db, p, nascosti=True),
            "turno_secondi": rules.TURNO_SECONDI}


def _annota(p, righe: list[str]) -> None:
    """Su un PG ciò che il Master fa agli status va nel registro del combattimento, come ogni altra cosa che gli
    succede. Il registro lo legge anche il giocatore: ciò che riguarda uno status nascosto non ci va (D53)."""
    if isinstance(p, Character) and righe:
        combat = {"position": "Mischia", "turn": 1, "cooldowns": [], "log": [], **(p.combat or {})}
        for r in righe:
            rules.add_log(combat, r[:200])
        p.combat = combat


@router.get("/portatori/{tipo}/{pid}")
def addosso(tipo: Tipo, pid: int, db: Session = Depends(get_db)):
    """Gli status che il portatore ha addosso adesso."""
    return _addosso(db, _portatore(db, tipo, pid))


@router.post("/portatori/{tipo}/{pid}", status_code=201)
def applica(tipo: Tipo, pid: int, data: ApplicaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Dà uno status del catalogo al portatore (D4). Se una regola di combinazione corrisponde, lo status si applica
    comunque e nasce una richiesta `combinazione_status` (D12): `richieste` ne elenca gli id."""
    p = _portatore(db, tipo, pid)
    if data.perenne and data.durata_s is not None:
        raise HTTPException(422, "Indica la durata oppure «perenne», non entrambi.")
    durata = data.durata_s
    if durata is None and not data.perenne:
        sid = status.id_di(db, data.status)
        durata = next((d["durata_suggerita_s"] for d in status.definizioni(db) if d["id"] == sid), None)
    try:
        esito = SI.applica_con_regole(db, p, data.status, durata_s=durata, stack=data.stack, valore=data.valore,
                                      chiave=data.chiave, applicata_da=user.id, visibile=data.visibile)
    except SI.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    _annota(p, [f"Master: {r}" for r in esito["registro_pubblico"]])
    db.commit()
    return {**_addosso(db, p), "registro": esito["registro"], "richieste": esito["richieste"]}


def _istanza(db: Session, iid: int):
    r = SI.istanza(db, iid)
    p = SI.portatore_di(db, r) if r is not None else None
    if r is None or p is None:
        raise HTTPException(404, "Status non trovato.")
    return r, p


@router.patch("/istanze/{iid}")
def modifica(iid: int, data: ModificaIn, db: Session = Depends(get_db)):
    """Allunga, accorcia o rende perenne uno status addosso a qualcuno, o ne cambia stack e intensità (D4)."""
    r, p = _istanza(db, iid)
    if data.perenne and data.durata_s is not None:
        raise HTTPException(422, "Indica la durata oppure «perenne», non entrambi.")
    campi: dict = {}
    if data.perenne:
        campi["durata_s"] = None
    elif data.durata_s is not None:
        campi["durata_s"] = data.durata_s
    if data.stack is not None:
        campi["stack"] = data.stack
    if data.valore is not None:
        campi["valore"] = data.valore
    if data.visibile is not None:
        campi["visibile"] = data.visibile
    if not campi:
        raise HTTPException(422, "Niente da modificare.")
    nome = next(x["nome"] for x in SI.di(db, p, nascosti=True) if x["id"] == r.id)
    try:
        SI.modifica(db, r, **campi)
    except SI.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    if r.visibile_al_giocatore:
        _annota(p, [f"Master: {nome} modificato."])
    db.commit()
    return _addosso(db, p)


@router.delete("/istanze/{iid}")
def rimuovi(iid: int, db: Session = Depends(get_db)):
    """Toglie uno status da chi lo porta (D4)."""
    r, p = _istanza(db, iid)
    nome = next(x["nome"] for x in SI.di(db, p, nascosti=True) if x["id"] == r.id)
    visibile = r.visibile_al_giocatore
    SI.rimuovi(db, r)
    if visibile:
        _annota(p, [f"Master: {nome} rimosso."])
    db.commit()
    return _addosso(db, p)
