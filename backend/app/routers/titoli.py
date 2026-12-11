"""Titoli (passo 9; D6, D9, D18, D21, D59). Solo Master.

**Il catalogo** (Mondo → Catalogo → Titoli): il Master elenca, crea, modifica, archivia e riporta nel catalogo i
titoli. Un titolo ha nome, descrizione, altri nomi, rarità (una chiave della scala chiusa, o vuota) e `unico`; ciò
che fa sono le sue righe di modificatore (gli stessi bersagli degli status, fonte `passiva`) e le sue concessioni
(un'abilità o uno status del catalogo, per id, `vincolata` oppure no (D80)). Una modifica vale subito per chi lo
possiede (D6).

**I titoli di un personaggio**: il Master gli dà un titolo del catalogo e glielo toglie. Le risposte sono la scheda
del personaggio, con le note di ciò che è successo (le abilità concesse, ciò che non si è potuto dare). **Anche a un
PNG** (D282, `/png/{npc_id}`), come la devozione: la risposta è il PNG (`npc`) con le note.

Le rotte traducono soltanto: tutto passa da app/titoli.py (che usa app/concessioni.py e app/modificatori.py).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import concessioni as CONC
from .. import statistiche_fonte as SF
from .. import titoli
from .. import risposte as RISP
from ..accesso import esemplare_esistente, pg_esistente, png_esistente
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from ..rotte import errore, esemplare, png, scheda

router = APIRouter(prefix="/api/titoli", tags=["titoli"], dependencies=[Depends(require_master)])


class TitoloIn(BaseModel):
    """Un titolo nuovo. `rarita` = la chiave di una rarità (`rarita` nella risposta); vuota = non ancora definita.
    `concessioni` = [{oggetto_id, vincolata, parametri}]; `bonus` = [{nome?, vincolata, modificatori}]: ogni bonus diventa una passiva concessa (D82)."""
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    unico: bool = False
    alias: list[str] | None = Field(None, max_length=20)
    bonus: list[CONC.BonusIn] | None = Field(None, max_length=CONC.MAX_BONUS)
    modificatori: list | None = None  # rifiutato se non è vuoto: una fonte non porta modificatori diretti (D82)
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    statistiche: list[SF.RigaIn] | None = Field(None, max_length=SF.MAX_RIGHE)  # D113 §3: le statistiche che dà (l'elenco intero)
    # studio sull'inserimento (piano A): creato al volo da un nome scritto altrove nasce abbozzo (D6), finché il Master
    # non lo salva dal catalogo (la modifica lo rende definito)
    abbozzo: bool = False


class TitoloModifica(TitoloIn):
    """Cambiano solo i campi presenti nella richiesta. Le concessioni si mandano tutte; i `bonus` si aggiungono: quelle
    indicate con il loro id restano le stesse righe, quelle non indicate spariscono."""
    nome: str | None = Field(None, min_length=1, max_length=120)
    unico: bool | None = None


class DaiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titolo_id: int


def _catalogo(db: Session, **extra) -> dict:
    return {**extra, "titoli": titoli.definizioni(db), **titoli.per_editor(db)}


def _campi(data: BaseModel) -> dict:
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    campi.pop("abbozzo", None)  # solo alla creazione: lo legge `crea`
    for k in ("nome", "unico"):
        if k in campi and campi[k] is None:
            raise HTTPException(422, f"«{k}» non può essere vuoto.")
    if campi.pop("modificatori", None):
        raise HTTPException(422, f"{CONC.SENZA_MODIFICATORI} {SF.AIUTO_BONUS}")
    if "bonus" in campi:
        campi["bonus"] = CONC.bonus_di(campi["bonus"]) or []
    if "concessioni" in campi:
        campi["concessioni"] = CONC.righe_di(campi["concessioni"]) or []
    if "statistiche" in campi:
        campi["statistiche"] = SF.righe_di(campi["statistiche"]) or []
    return campi


@router.get("", responses=RISP.forma(RISP.SezTitoli))
def catalogo(db: Session = Depends(get_db)):
    """I titoli del catalogo (archiviati compresi) con bonus, concessioni e possessori; la scala delle rarità; le
    abilità e gli status che si possono concedere."""
    return _catalogo(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.SezTitoli, 201))
def crea(data: TitoloIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = _campi(data)
    try:
        t = titoli.crea(db, campi.pop("nome"), creata_da=user.id, abbozzo=data.abbozzo,
                        **{k: v for k, v in campi.items() if v is not None})
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=t.voce_id)


@router.patch("/{titolo_id}", responses=RISP.forma(RISP.SezTitoli))
def modifica(titolo_id: int, data: TitoloModifica, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    """Vale subito per chi lo possiede: i bonus nei suoi numeri, le abilità vincolate date o tolte, le non vincolate nuove consegnate (D6, D80)."""
    try:
        _, note = titoli.modifica(db, titolo_id, creata_da=user.id, **_campi(data))
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=titolo_id, note=note)


@router.post("/{titolo_id}/archivia", responses=RISP.forma(RISP.SezTitoli))
def archivia(titolo_id: int, db: Session = Depends(get_db)):
    """Un titolo archiviato non si dà più; chi lo possiede lo conserva. Nulla si cancella."""
    return _stato(db, titolo_id, True)


@router.post("/{titolo_id}/ripristina", responses=RISP.forma(RISP.SezTitoli))
def ripristina(titolo_id: int, db: Session = Depends(get_db)):
    return _stato(db, titolo_id, False)


def _stato(db: Session, titolo_id: int, archiviata: bool) -> dict:
    try:
        titoli.archivia(db, titolo_id, archiviata)
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=titolo_id)


# ---------------------------------------------------------------- i titoli di un personaggio


@router.post("/pg/{char_id}", status_code=201, responses=RISP.forma(RISP.EsitoTitolo, 201))
def dai(char_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master dà un titolo del catalogo al personaggio: le concessioni non vincolate gli vengono consegnate, e restano;
    le vincolate valgono finché lo possiede (D80). Un titolo unico che ha già un possessore è rifiutato."""
    c = pg_esistente(db, char_id)
    try:
        _, note = titoli.dai(db, c, data.titolo_id, applicata_da=user.id)
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    return scheda(db, c, note)


@router.delete("/pg/{char_id}/{titolo_id}", responses=RISP.forma(RISP.EsitoTitolo))
def togli(char_id: int, titolo_id: int, db: Session = Depends(get_db)):
    """Toglie il titolo: smette di valere ciò che concedeva in modo vincolato. Ciò che aveva consegnato resta (D80)."""
    c = pg_esistente(db, char_id)
    try:
        note = titoli.togli(db, c, titolo_id)
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    return scheda(db, c, note)


@router.post("/png/{npc_id}", status_code=201, responses=RISP.forma(RISP.EsitoTitoloPng, 201))
def dai_png(npc_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D282: lo stesso per un PNG. Un titolo unico resta unico fra PG e PNG insieme."""
    n = png_esistente(db, npc_id)
    try:
        _, note = titoli.dai(db, n, data.titolo_id, applicata_da=user.id)
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    return png(db, n, note)


@router.delete("/png/{npc_id}/{titolo_id}", responses=RISP.forma(RISP.EsitoTitoloPng))
def togli_png(npc_id: int, titolo_id: int, db: Session = Depends(get_db)):
    n = png_esistente(db, npc_id)
    try:
        note = titoli.togli(db, n, titolo_id)
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    return png(db, n, note)


@router.post("/creatura/{esemplare_id}", status_code=201, responses=RISP.forma(RISP.EsitoEsemplare, 201))
def dai_creatura(esemplare_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D522: lo stesso per un esemplare di creatura."""
    e = esemplare_esistente(db, esemplare_id)
    try:
        _, note = titoli.dai(db, e, data.titolo_id, applicata_da=user.id)
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    return esemplare(db, e, note)


@router.delete("/creatura/{esemplare_id}/{titolo_id}", responses=RISP.forma(RISP.EsitoEsemplare))
def togli_creatura(esemplare_id: int, titolo_id: int, db: Session = Depends(get_db)):
    e = esemplare_esistente(db, esemplare_id)
    try:
        note = titoli.togli(db, e, titolo_id)
    except titoli.TitoloNonValido as ex:
        raise errore(ex) from None
    return esemplare(db, e, note)
