"""Talenti (passo 10; D6, D18, D59). Solo Master.

**Il catalogo** (Mondo → Catalogo → Talenti): il Master elenca, crea, modifica, archivia e riporta nel catalogo i
talenti. Un talento ha nome, descrizione (i suoi effetti, D18), altri nomi e rarità (una chiave della scala chiusa, o
vuota); se il Master le compila, le sue righe di modificatore (fonte `passiva`) e le sue concessioni (un'abilità o
uno status del catalogo, per id, `vincolata` oppure no (D80)), le stesse dei titoli. Il catalogo nasce vuoto.

**I talenti di un personaggio**, PG o PNG (D143; una creatura no): il Master gli dà un talento del catalogo, cambia la rarità a cui lo possiede e glielo
toglie. Le risposte sono la scheda del personaggio, con le note di ciò che è successo.

Le rotte traducono soltanto: tutto passa da app/talenti.py (che usa app/concessioni.py e app/modificatori.py).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from ..portatore import Portatore
from .. import concessioni as CONC
from .. import statistiche_fonte as SF
from .. import talenti
from .. import risposte as RISP
from ..accesso import esemplare_esistente, pg_esistente, png_esistente
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, User
from ..rotte import errore
from ..serialize import character_out

Tipo = Literal["pg", "png", "creatura"]
router = APIRouter(prefix="/api/talenti", tags=["talenti"], dependencies=[Depends(require_master)])


class TalentoIn(BaseModel):
    """Un talento nuovo. `rarita` = la chiave di una rarità (`rarita[].chiave` nella risposta); vuota = non ancora
    definita. `concessioni` = [{oggetto_id, vincolata, parametri}]; `bonus` = [{nome?, vincolata, modificatori}]: ogni bonus diventa una passiva concessa (D82)."""
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    alias: list[str] | None = Field(None, max_length=20)
    bonus: list[CONC.BonusIn] | None = Field(None, max_length=CONC.MAX_BONUS)
    modificatori: list | None = None  # rifiutato se non è vuoto: una fonte non porta modificatori diretti (D82)
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    statistiche: list[SF.RigaIn] | None = Field(None, max_length=SF.MAX_RIGHE)  # D113 §3: le statistiche che dà (l'elenco intero)
    # studio sull'inserimento (piano A): creato al volo da un nome scritto altrove nasce abbozzo (D6), finché il Master
    # non lo salva dal catalogo (la modifica lo rende definito)
    abbozzo: bool = False


class TalentoModifica(TalentoIn):
    """Cambiano solo i campi presenti nella richiesta. Le concessioni si mandano tutte; i `bonus` si aggiungono: quelle
    indicate con il loro id restano le stesse righe, quelle non indicate spariscono."""
    nome: str | None = Field(None, min_length=1, max_length=120)


class DaiIn(BaseModel):
    """`rarita` = quella a cui il personaggio lo possiede. Se il campo manca vale quella della definizione."""
    model_config = ConfigDict(extra="forbid")
    talento_id: int
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome


class RaritaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome


def _catalogo(db: Session, **extra) -> dict:
    return {**extra, "talenti": talenti.definizioni(db), **talenti.per_editor(db)}


def _campi(data: BaseModel) -> dict:
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    campi.pop("abbozzo", None)  # solo alla creazione: lo legge `crea`
    if "nome" in campi and campi["nome"] is None:
        raise HTTPException(422, "«nome» non può essere vuoto.")
    if campi.pop("modificatori", None):
        raise HTTPException(422, f"{CONC.SENZA_MODIFICATORI} {SF.AIUTO_BONUS}")
    if "bonus" in campi:
        campi["bonus"] = CONC.bonus_di(campi["bonus"]) or []
    if "concessioni" in campi:
        campi["concessioni"] = CONC.righe_di(campi["concessioni"]) or []
    if "statistiche" in campi:
        campi["statistiche"] = SF.righe_di(campi["statistiche"]) or []
    return campi


@router.get("", responses=RISP.forma(RISP.SezTalenti))
def catalogo(db: Session = Depends(get_db)):
    """I talenti del catalogo (archiviati compresi) con bonus, concessioni e possessori; la scala delle rarità; le
    abilità e gli status che si possono concedere."""
    return _catalogo(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.SezTalenti, 201))
def crea(data: TalentoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = _campi(data)
    try:
        t = talenti.crea(db, campi.pop("nome"), creata_da=user.id, abbozzo=data.abbozzo, **{k: v for k, v in campi.items() if v is not None})
    except talenti.TalentoNonValido as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=t.voce_id)


@router.patch("/{talento_id}", responses=RISP.forma(RISP.SezTalenti))
def modifica(talento_id: int, data: TalentoModifica, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    """Vale subito per chi lo possiede: i bonus nei suoi numeri, le abilità vincolate date o tolte, le non vincolate nuove consegnate (D6, D80)."""
    try:
        _, note = talenti.modifica(db, talento_id, creata_da=user.id, **_campi(data))
    except talenti.TalentoNonValido as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=talento_id, note=note)


@router.post("/{talento_id}/archivia", responses=RISP.forma(RISP.SezTalenti))
def archivia(talento_id: int, db: Session = Depends(get_db)):
    """Un talento archiviato non si dà più; chi lo possiede lo conserva. Nulla si cancella."""
    return _stato(db, talento_id, True)


@router.post("/{talento_id}/ripristina", responses=RISP.forma(RISP.SezTalenti))
def ripristina(talento_id: int, db: Session = Depends(get_db)):
    return _stato(db, talento_id, False)


def _stato(db: Session, talento_id: int, archiviata: bool) -> dict:
    try:
        talenti.archivia(db, talento_id, archiviata)
    except talenti.TalentoNonValido as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=talento_id)


# ---------------------------------------------------------------- i talenti di un portatore (D143, D522)
# Le stesse rotte per ogni portatore: `pg` risponde anche con la scheda del PG (`character`); entrambe danno
# `talenti` (ciò che possiede, come app/talenti.di) e `note`. Un esemplare di creatura come un PNG (D522).

def _portatore(db: Session, tipo: str, pid: int) -> Portatore:
    if tipo == "creatura":
        return esemplare_esistente(db, pid)
    return pg_esistente(db, pid) if tipo == "pg" else png_esistente(db, pid)


def _scheda(db: Session, p: Portatore, note: list[str]) -> dict:
    db.commit()
    db.refresh(p)
    out = {"talenti": talenti.di(db, p), "note": note}
    return {"character": character_out(p, master=True), **out} if isinstance(p, Character) else out


@router.get("/{tipo}/{pid}", responses=RISP.forma(RISP.EsitoTalento))
def di(tipo: Tipo, pid: int, db: Session = Depends(get_db)):
    """I talenti che il personaggio possiede, con la rarità a cui li possiede."""
    return {"talenti": talenti.di(db, _portatore(db, tipo, pid)), "note": []}


@router.post("/{tipo}/{pid}", status_code=201, responses=RISP.forma(RISP.TalentiNuovoEsito, 201))
def dai(tipo: Tipo, pid: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master dà un talento del catalogo al personaggio: le concessioni non vincolate gli vengono consegnate, e restano;
    le vincolate valgono finché lo possiede (D80)."""
    p = _portatore(db, tipo, pid)
    extra = {"rarita": data.rarita} if "rarita" in data.model_fields_set else {}
    try:
        _, note = talenti.dai(db, p, data.talento_id, applicata_da=user.id, **extra)
    except talenti.TalentoNonValido as ex:
        raise errore(ex) from None
    return _scheda(db, p, note)


@router.patch("/{tipo}/{pid}/{talento_id}", responses=RISP.forma(RISP.EsitoTalento))
def cambia_rarita(tipo: Tipo, pid: int, talento_id: int, data: RaritaIn, db: Session = Depends(get_db)):
    """Cambia la rarità a cui il personaggio possiede il talento (D18). La definizione non cambia."""
    p = _portatore(db, tipo, pid)
    try:
        talenti.cambia_rarita(db, p, talento_id, data.rarita)
    except talenti.TalentoNonValido as ex:
        raise errore(ex) from None
    return _scheda(db, p, [])


@router.delete("/{tipo}/{pid}/{talento_id}", responses=RISP.forma(RISP.EsitoTalento))
def togli(tipo: Tipo, pid: int, talento_id: int, db: Session = Depends(get_db)):
    """Toglie il talento: smette di valere ciò che concedeva in modo vincolato. Ciò che aveva consegnato resta (D80)."""
    p = _portatore(db, tipo, pid)
    try:
        note = talenti.togli(db, p, talento_id)
    except talenti.TalentoNonValido as ex:
        raise errore(ex) from None
    return _scheda(db, p, note)
