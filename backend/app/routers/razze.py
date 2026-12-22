"""Razze (passo 11; D6, D59).

**Il catalogo** (Mondo → Catalogo → Razze, solo Master): il Master elenca, crea, modifica, archivia e riporta nel
catalogo le razze. Una razza ha nome, descrizione, altri nomi, le righe di modificatore e le concessioni. Una
modifica vale subito per chi è di quella razza (D6).

**La razza di un personaggio o di un PNG** (solo Master): una sola, per id. Per darla si indica l'id oppure,
**creandola al volo**, il nome: se una razza con quel nome (o altro nome) c'è già si usa quella, altrimenti nasce
come abbozzo (D6). Senza nulla, la razza si toglie.

**Per ogni account**: l'elenco dei nomi fra cui scegliere.

Le rotte traducono soltanto: tutto passa da app/razze.py.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from ..accesso import per_id
from .. import concessioni as CONC
from .. import statistiche_fonte as SF
from .. import razze
from .. import portatore as PT
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, Npc, User
from ..serialize import character_out, npc_out

router = APIRouter(prefix="/api/razze", tags=["razze"], dependencies=[Depends(require_master)])
pubblico = APIRouter(prefix="/api/razze", tags=["razze"], dependencies=[Depends(current_user)])


class RazzaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    alias: list[str] | None = Field(None, max_length=20)
    bonus: list[CONC.BonusIn] | None = Field(None, max_length=CONC.MAX_BONUS)
    modificatori: list | None = None  # rifiutato se non è vuoto: una fonte non porta modificatori diretti (D82)
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    statistiche: list[SF.RigaIn] | None = Field(None, max_length=SF.MAX_RIGHE)  # D113 §3: le statistiche che dà (l'elenco intero)
    di_partenza: bool | None = None  # D538: la razza con cui nasce ogni PG; vero la toglie alle altre


class RazzaModifica(RazzaIn):
    """Cambiano solo i campi presenti nella richiesta. Le concessioni si mandano tutte; i `bonus` si aggiungono."""
    nome: str | None = Field(None, min_length=1, max_length=120)


class AssegnaIn(BaseModel):
    """`razza_id` = una razza del catalogo; oppure `nome` = creazione al volo (D6); senza nessuno dei due la razza
    si toglie."""
    model_config = ConfigDict(extra="forbid")
    razza_id: int | None = None
    nome: str | None = Field(None, min_length=1, max_length=120)

    @model_validator(mode="after")
    def _una_sola(self):
        if self.razza_id is not None and self.nome is not None:
            raise ValueError("indica la razza con il suo id oppure con il nome di una razza nuova, non tutti e due")
        return self


def _catalogo(db: Session, **extra) -> dict:
    return {**extra, "razze": razze.definizioni(db), **razze.per_editor(db)}


def _campi(data: BaseModel) -> dict:
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if "nome" in campi and campi["nome"] is None:
        raise HTTPException(422, "«nome» non può essere vuoto.")
    if campi.pop("modificatori", None):
        raise HTTPException(422, f"{CONC.SENZA_MODIFICATORI} {SF.AIUTO_BONUS}")
    if campi.get("di_partenza", False) is None:
        del campi["di_partenza"]
    if "bonus" in campi:
        campi["bonus"] = CONC.bonus_di(campi["bonus"]) or []
    if "concessioni" in campi:
        campi["concessioni"] = CONC.righe_di(campi["concessioni"]) or []
    if "statistiche" in campi:
        campi["statistiche"] = SF.righe_di(campi["statistiche"]) or []
    return campi


def _errore(ex: Exception) -> HTTPException:
    return HTTPException(404 if str(ex) == "Razza non trovata." else 422, str(ex))


@pubblico.get("/scelte", responses=RISP.forma(list[RISP.RazzaScelta]))
def scelte(db: Session = Depends(get_db)):
    """Le razze del catalogo fra cui si sceglie (non archiviate): [{id, nome, alias}]. Senza i tratti."""
    return razze.scelte(db)


@router.get("", responses=RISP.forma(RISP.SezRazze))
def catalogo(db: Session = Depends(get_db)):
    """Le razze del catalogo (archiviate comprese) con bonus, concessioni e chi le ha; ciò che si può concedere."""
    return _catalogo(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.SezRazze, 201))
def crea(data: RazzaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = _campi(data)
    try:
        r = razze.crea(db, campi.pop("nome"), creata_da=user.id, **{c: v for c, v in campi.items() if v is not None})
    except razze.RazzaNonValida as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=r.voce_id)


@router.patch("/{razza_id}", responses=RISP.forma(RISP.SezRazze))
def modifica(razza_id: int, data: RazzaModifica, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    """Vale subito per chi è di quella razza: i bonus nei numeri, le abilità vincolate date o tolte, le non vincolate nuove consegnate (D6, D80)."""
    try:
        _, note = razze.modifica(db, razza_id, creata_da=user.id, **_campi(data))
    except razze.RazzaNonValida as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=razza_id, note=note)


@router.post("/{razza_id}/archivia", responses=RISP.forma(RISP.SezRazze))
def archivia(razza_id: int, db: Session = Depends(get_db)):
    """Una razza archiviata non si dà più; chi la ha la conserva. Nulla si cancella."""
    return _stato(db, razza_id, True)


@router.post("/{razza_id}/ripristina", responses=RISP.forma(RISP.SezRazze))
def ripristina(razza_id: int, db: Session = Depends(get_db)):
    return _stato(db, razza_id, False)


def _stato(db: Session, razza_id: int, archiviata: bool) -> dict:
    try:
        razze.archivia(db, razza_id, archiviata)
    except razze.RazzaNonValida as ex:
        raise _errore(ex) from None
    db.commit()
    return _catalogo(db, id=razza_id)


# ---------------------------------------------------------------- la razza di un personaggio o di un PNG

def _assegna(db: Session, p, data: AssegnaIn, user: User) -> tuple[list[str], bool]:
    try:
        creata, razza_id = False, data.razza_id
        if data.nome is not None:
            r, creata = razze.trova_o_crea(db, data.nome, creata_da=user.id)
            razza_id = r.voce_id
        return razze.assegna(db, p, razza_id, applicata_da=user.id), creata
    except razze.RazzaNonValida as ex:
        db.rollback()
        raise _errore(ex) from None


@router.put("/pg/{char_id}", responses=RISP.forma(RISP.EsitoScheda))
def del_pg(char_id: int, data: AssegnaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master dà al personaggio una razza del catalogo (prende il posto di quella che aveva) o la toglie. Con
    `nome` la razza si crea al volo se non c'è (`creata` lo dice)."""
    c = per_id(db, Character, char_id)
    if c is None:
        raise HTTPException(404, "Personaggio non trovato.")
    note, creata = _assegna(db, c, data, user)
    db.commit()
    db.refresh(c)
    return {"character": character_out(c, master=True), "note": note, "creata": creata}


@router.put("/png/{npc_id}", responses=RISP.forma(RISP.EsitoPng))
def del_png(npc_id: int, data: AssegnaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lo stesso per un PNG."""
    n = per_id(db, Npc, npc_id)
    if n is None:
        raise HTTPException(404, "PNG non trovato.")
    note, creata = _assegna(db, PT.corpo(n), data, user)  # D590: la razza è del corpo
    db.commit()
    db.refresh(n)
    return {"npc": npc_out(n), "note": note, "creata": creata}
