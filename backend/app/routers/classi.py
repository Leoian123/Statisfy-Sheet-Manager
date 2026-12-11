"""Classi (passo 11; D6, D18, D59).

**Il catalogo** (Mondo → Catalogo → Classi, solo Master): il Master elenca, crea, modifica, archivia e riporta nel
catalogo le classi. Una classe ha nome, descrizione, altri nomi, la classe madre (albero), la rarità (una chiave della
scala chiusa, o vuota), «si sceglie alla creazione» e le concessioni. **Una classe non porta né flag di comportamento
né modificatori** (D82, D83): ciò che dà a chi la possiede sono abilità e status concessi. Una specializzazione eredita le concessioni vincolate della madre (D80). Una modifica vale subito per chi la possiede (D6).

**Le classi di un personaggio** (solo Master): dà una classe del catalogo (in fondo all'elenco: diventa la classe
attuale), corregge il livello a cui è stata ottenuta, la toglie. Per darla si indica l'id oppure, **creandola al
volo**, il nome: se una classe con quel nome (o altro nome) c'è già si usa quella, altrimenti nasce come abbozzo (D6).
**Anche a un PNG** (D282, `/png/{npc_id}`), come la devozione: la risposta è il PNG (`npc`) con le note.

**Per chi crea un personaggio e per chi propone** (ogni account): le classi che si possono scegliere alla creazione
e l'elenco dei nomi fra cui scegliere.

Le rotte traducono soltanto: tutto passa da app/classi.py.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import Session

from .. import classi
from .. import concessioni as CONC
from .. import statistiche_fonte as SF
from .. import risposte as RISP
from ..accesso import esemplare_esistente, pg_esistente, png_esistente
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from ..rotte import errore, esemplare, png, scheda

router = APIRouter(prefix="/api/classi", tags=["classi"], dependencies=[Depends(require_master)])
pubblico = APIRouter(prefix="/api/classi", tags=["classi"], dependencies=[Depends(current_user)])


class ClasseIn(BaseModel):
    """Una classe nuova. `parent_id` = la classe di cui è la specializzazione; `rarita` = la chiave di una rarità,
    vuota = non ancora definita; `scelta_creazione` = si può scegliere creando un personaggio (una proprietà della
    definizione, come la rarità: D83); `bonus` = [{nome?, vincolata, modificatori}] (D82); `concessioni` =
    [{oggetto_id, vincolata, parametri}]."""
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=120)
    descrizione: str | None = Field(None, max_length=4000)
    parent_id: int | None = None
    rarita: int | str | None = Field(None)  # D464: l'id, oppure la chiave o il nome
    scelta_creazione: bool | None = None
    # D486: come la classe si presenta a chi la sceglie (null o vuoto = non ancora scritto)
    ruolo: str | None = Field(None, max_length=200)
    atmosfera: str | None = Field(None, max_length=400)
    adatto_a: str | None = Field(None, max_length=400)
    colore: str | None = Field(None, max_length=20)
    icona: str | None = Field(None, max_length=40)
    flags: list | None = None  # rifiutato se non è vuoto: una classe non porta flag di comportamento (D83)
    alias: list[str] | None = Field(None, max_length=20)
    bonus: list[CONC.BonusIn] | None = Field(None, max_length=CONC.MAX_BONUS)
    modificatori: list | None = None  # rifiutato se non è vuoto: una fonte non porta modificatori diretti (D82)
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    statistiche: list[SF.RigaIn] | None = Field(None, max_length=SF.MAX_RIGHE)  # D113 §3: le statistiche che dà (l'elenco intero)


class ClasseModifica(ClasseIn):
    """Cambiano solo i campi presenti nella richiesta. Le concessioni si mandano tutte; i `bonus` si aggiungono."""
    nome: str | None = Field(None, min_length=1, max_length=120)


class DaiIn(BaseModel):
    """`classe_id` = una classe del catalogo; oppure `nome` = creazione al volo (D6): la classe con quel nome, e se
    non c'è nasce come abbozzo. `livello` = il livello a cui il personaggio l'ha ottenuta (senza: quello di adesso)."""
    model_config = ConfigDict(extra="forbid")
    classe_id: int | None = None
    nome: str | None = Field(None, min_length=1, max_length=120)
    livello: int | None = Field(None, ge=1, le=1_000_000)

    @model_validator(mode="after")
    def _una_sola(self):
        if (self.classe_id is None) == (self.nome is None):
            raise ValueError("indica la classe con il suo id oppure con il nome di una classe nuova, non tutti e due")
        return self


class LivelloIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    livello: int = Field(ge=1, le=1_000_000)


def _catalogo(db: Session, **extra) -> dict:
    return {**extra, "classi": classi.definizioni(db), **classi.per_editor(db)}


def _campi(data: BaseModel) -> dict:
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if "nome" in campi and campi["nome"] is None:
        raise HTTPException(422, "«nome» non può essere vuoto.")
    if campi.pop("modificatori", None):
        raise HTTPException(422, f"{CONC.SENZA_MODIFICATORI} {SF.AIUTO_BONUS}")
    if campi.pop("flags", None):
        raise HTTPException(422, classi.SENZA_FLAG)
    if "scelta_creazione" in campi and campi["scelta_creazione"] is None:
        raise HTTPException(422, "«scelta_creazione» è vero oppure falso.")
    if "bonus" in campi:
        campi["bonus"] = CONC.bonus_di(campi["bonus"]) or []
    if "concessioni" in campi:
        campi["concessioni"] = CONC.righe_di(campi["concessioni"]) or []
    if "statistiche" in campi:
        campi["statistiche"] = SF.righe_di(campi["statistiche"]) or []
    return campi


@pubblico.get("/creazione", responses=RISP.forma(list[RISP.ClasseCreazione]))
def per_creazione(db: Session = Depends(get_db)):
    """Le classi che si possono scegliere creando un personaggio, con l'equipaggiamento iniziale e ciò che concedono."""
    return classi.per_creazione(db)


@pubblico.get("/scelte", responses=RISP.forma(list[RISP.ClasseScelta]))
def scelte(db: Session = Depends(get_db)):
    """Le classi del catalogo fra cui si sceglie (non archiviate): [{id, nome, madre, alias}]. Senza i tratti."""
    return [{"id": d["id"], "nome": d["nome"], "madre": d["madre"], "alias": d["alias"]}
            for d in classi.definizioni(db) if not d["archiviata"]]


@router.get("", responses=RISP.forma(RISP.SezClassi))
def catalogo(db: Session = Depends(get_db)):
    """Le classi del catalogo (archiviate comprese) con le concessioni, ciò che ereditano e chi le ha; la scala
    delle rarità; le abilità e gli status che si possono concedere."""
    return _catalogo(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.SezClassi, 201))
def crea(data: ClasseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = _campi(data)
    try:
        k = classi.crea(db, campi.pop("nome"), creata_da=user.id, **{c: v for c, v in campi.items() if v is not None})
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=k.voce_id)


@router.patch("/{classe_id}", responses=RISP.forma(RISP.SezClassi))
def modifica(classe_id: int, data: ClasseModifica, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    """Vale subito per chi la possiede (e per chi possiede una sua specializzazione): i bonus nei numeri, le abilità
    di tratto date o tolte (D6)."""
    try:
        _, note = classi.modifica(db, classe_id, creata_da=user.id, **_campi(data))
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=classe_id, note=note)


@router.post("/{classe_id}/archivia", responses=RISP.forma(RISP.SezClassi))
def archivia(classe_id: int, db: Session = Depends(get_db)):
    """Una classe archiviata non si dà più; chi la possiede la conserva. Nulla si cancella."""
    return _stato(db, classe_id, True)


@router.post("/{classe_id}/ripristina", responses=RISP.forma(RISP.SezClassi))
def ripristina(classe_id: int, db: Session = Depends(get_db)):
    return _stato(db, classe_id, False)


def _stato(db: Session, classe_id: int, archiviata: bool) -> dict:
    try:
        classi.archivia(db, classe_id, archiviata)
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    db.commit()
    return _catalogo(db, id=classe_id)


# ---------------------------------------------------------------- le classi di un personaggio


@router.post("/pg/{char_id}", status_code=201, responses=RISP.forma(RISP.ClassiPgNuovoEsito, 201))
def dai(char_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il Master dà una classe al personaggio: diventa la sua classe attuale. Con `nome` la classe si crea al volo se
    non c'è (`creata` lo dice). Le concessioni non vincolate arrivano adesso; le vincolate valgono finché è la classe attuale (D80)."""
    c = pg_esistente(db, char_id)
    try:
        creata = False
        if data.nome is not None:
            k, creata = classi.trova_o_crea(db, data.nome, creata_da=user.id)
            classe_id = k.voce_id
        else:
            classe_id = data.classe_id
        _, note = classi.dai(db, c, classe_id, livello=data.livello, applicata_da=user.id)
    except classi.ClasseNonValida as ex:
        db.rollback()
        raise errore(ex) from None
    return scheda(db, c, note, classe_id=classe_id, creata=creata)


@router.patch("/pg/{char_id}/{classe_id}", responses=RISP.forma(RISP.EsitoScheda))
def correggi(char_id: int, classe_id: int, data: LivelloIn, db: Session = Depends(get_db)):
    """Corregge il livello a cui il personaggio ha ottenuto la classe."""
    c = pg_esistente(db, char_id)
    try:
        classi.imposta_livello(db, c, classe_id, data.livello)
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    return scheda(db, c, [])


@router.delete("/pg/{char_id}/{classe_id}", responses=RISP.forma(RISP.EsitoScheda))
def togli(char_id: int, classe_id: int, db: Session = Depends(get_db)):
    """Toglie la classe dall'elenco: le concessioni vincolate si ricalcolano. Ciò che aveva consegnato resta (D80)."""
    c = pg_esistente(db, char_id)
    try:
        note = classi.togli(db, c, classe_id)
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    return scheda(db, c, note)


# ---------------------------------------------------------------- le classi di un PNG (D282)


@router.post("/png/{npc_id}", status_code=201, responses=RISP.forma(RISP.ClassiPngNuovoEsito, 201))
def dai_png(npc_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D282: lo stesso per un PNG (senza `livello`: quello del PNG). La risposta è il PNG (`npc`) con le note."""
    n = png_esistente(db, npc_id)
    try:
        creata = False
        if data.nome is not None:
            k, creata = classi.trova_o_crea(db, data.nome, creata_da=user.id)
            classe_id = k.voce_id
        else:
            classe_id = data.classe_id
        _, note = classi.dai(db, n, classe_id, livello=data.livello, applicata_da=user.id)
    except classi.ClasseNonValida as ex:
        db.rollback()
        raise errore(ex) from None
    return png(db, n, note, classe_id=classe_id, creata=creata)


@router.patch("/png/{npc_id}/{classe_id}", responses=RISP.forma(RISP.EsitoPng))
def correggi_png(npc_id: int, classe_id: int, data: LivelloIn, db: Session = Depends(get_db)):
    n = png_esistente(db, npc_id)
    try:
        classi.imposta_livello(db, n, classe_id, data.livello)
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    return png(db, n, [])


@router.delete("/png/{npc_id}/{classe_id}", responses=RISP.forma(RISP.EsitoPng))
def togli_png(npc_id: int, classe_id: int, db: Session = Depends(get_db)):
    n = png_esistente(db, npc_id)
    try:
        note = classi.togli(db, n, classe_id)
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    return png(db, n, note)


@router.post("/creatura/{esemplare_id}", status_code=201, responses=RISP.forma(RISP.EsitoEsemplare, 201))
def dai_creatura(esemplare_id: int, data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D522: lo stesso per un esemplare di creatura."""
    e = esemplare_esistente(db, esemplare_id)
    try:
        creata = False
        if data.nome is not None:
            k, creata = classi.trova_o_crea(db, data.nome, creata_da=user.id)
            classe_id = k.voce_id
        else:
            classe_id = data.classe_id
        _, note = classi.dai(db, e, classe_id, livello=data.livello, applicata_da=user.id)
    except classi.ClasseNonValida as ex:
        db.rollback()
        raise errore(ex) from None
    return esemplare(db, e, note, classe_id=classe_id, creata=creata)


@router.patch("/creatura/{esemplare_id}/{classe_id}", responses=RISP.forma(RISP.EsitoEsemplare))
def correggi_creatura(esemplare_id: int, classe_id: int, data: LivelloIn, db: Session = Depends(get_db)):
    e = esemplare_esistente(db, esemplare_id)
    try:
        classi.imposta_livello(db, e, classe_id, data.livello)
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    return esemplare(db, e, [])


@router.delete("/creatura/{esemplare_id}/{classe_id}", responses=RISP.forma(RISP.EsitoEsemplare))
def togli_creatura(esemplare_id: int, classe_id: int, db: Session = Depends(get_db)):
    e = esemplare_esistente(db, esemplare_id)
    try:
        note = classi.togli(db, e, classe_id)
    except classi.ClasseNonValida as ex:
        raise errore(ex) from None
    return esemplare(db, e, note)
