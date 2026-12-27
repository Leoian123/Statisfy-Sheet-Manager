"""Gli oggetti di un PG, pacchetto B (D163–D166; docs/migrazione/archivio/OGGETTI_B.md): indossare, togliere, usare.

Come le rotte dell'equipaggiamento di prima: le usa il proprietario del PG o il Master (`accesso.pg_visibile`).
- `POST /api/characters/{id}/oggetti/{istanza}/indossa` {alternativa?}: l'istanza si indossa in una delle alternative
  di slot della sua definizione (vuota = la prima libera) e le occupa tutte; ciò che occupava uno di quegli slot torna
  nella borsa. I requisiti non vietano nulla (D10, D30).
- `POST …/{istanza}/togli`: torna nella borsa.
- `GET …/destinatari`, `POST …/{istanza}/passa` {pg_id, quantita?} e `POST …/{istanza}/butta` {quantita?} (D180): il
  giocatore passa un oggetto del suo PG (o una parte della pila) a un altro PG, e lo butta. Dare dal catalogo e
  spostare o togliere oggetti di altri portatori restano del Master (routers/oggetti.py).
- `POST …/{istanza}/usa` {bersaglio, tiri} e `POST …/{istanza}/usa/anteprima`: l'uso dell'oggetto (D166) è il
  gesto unico (D224, app/gesto.py) con l'abilità «ogg:<istanza>»: il motore esegue l'abilità attiva che la
  definizione indica, il nucleo riscrive i portatori, poi si consuma una copia se l'uso consuma.
Le risposte portano la scheda (`character`) e le note (`note`: ciò che il portatore ha ricevuto o perso). Le tabelle
le scrive solo app/oggetti.py.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import gesto as G
from .. import al_posto, oggetti, presenti, registro
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user
from ..db import get_db
from ..models import Character, User
from .ability_use import TargetIn, anteprima_di, prepara
from .characters import save
from .gesto import fai

router = APIRouter(prefix="/api/characters/{char_id}/oggetti", tags=["oggetti"])


class IndossaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    alternativa: int | None = Field(None, ge=1, le=oggetti.ALTERNATIVE_MAX)  # vuota = la prima con gli slot liberi


class PassaIn(BaseModel):
    """D180: a quale PG passa l'oggetto, e quante copie della pila (vuota = tutta l'istanza)."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    quantita: int | None = Field(None, ge=1, le=oggetti.QUANTITA_MAX)


class ButtaIn(BaseModel):
    """D180: quante copie della pila si buttano (vuota = tutta l'istanza)."""
    model_config = ConfigDict(extra="forbid")
    quantita: int | None = Field(None, ge=1, le=oggetti.QUANTITA_MAX)


class UsaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    bersaglio: TargetIn = Field(default_factory=TargetIn)
    oggetto: int | None = None  # D714: la copia su cui si usa questo oggetto, se il suo uso agisce su un oggetto
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)


def _sua(db: Session, c: Character, istanza_id: int):
    ist = oggetti.istanza(db, istanza_id)
    if ist is None or ist.pg_id != c.id:
        raise HTTPException(404, f"{c.name} non ha questo oggetto.")
    return ist


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except oggetti.OggettoNonValido as ex:
        raise HTTPException(422, str(ex)) from None


@router.post("/{istanza_id}/indossa", responses=RISP.forma(RISP.CharactersOggettiIndossaNuovoEsito))
def indossa(char_id: int, istanza_id: int, data: IndossaIn | None = None, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    _sua(db, c, istanza_id)
    note: list[str] = []
    tolte = _fai(oggetti.indossa, db, istanza_id, (data or IndossaIn()).alternativa, note=note)
    return {"character": save(db, c, user), "tolte": [i.id for i in tolte], "note": note}


@router.post("/{istanza_id}/togli", responses=RISP.forma(RISP.CharactersOggettiTogliNuovoEsito))
def togli(char_id: int, istanza_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    _sua(db, c, istanza_id)
    note: list[str] = []
    _fai(oggetti.togli_di_dosso, db, istanza_id, note=note)
    return {"character": save(db, c, user), "note": note}


def _si_separa(db: Session, user: User, istanza_id: int) -> None:
    """D722: chi ha un oggetto che lo lega non lo passa e non lo butta; il Master sì."""
    if user.role != "master":
        _fai(al_posto.si_separa, db, istanza_id)


def _mano(user: User) -> registro.Causa:
    """D609: chi passa o butta dalla scheda, il giocatore o il Master."""
    return registro.Causa("master" if user.role == "master" else "giocatore", autore_id=user.id)


def pg_conosciuti(db: Session, c: Character) -> set[int]:
    """**D504: i PG che il PG conosce**, letti dalla visione: i compagni dei suoi gruppi (`gruppi.stesso_gruppo`,
    D371), i PG che compaiono in un legame che vede (la sua mappa, D373) e quelli che il Master gli ha
    fatto conoscere (una riga della visione sul PG, esatta o più). Il grado di partenza (il nome, a tutti) non basta:
    al tavolo del 7 dicembre «A chi» elencava giocatori mai incontrati."""
    from . import legami as L  # import locale: i legami usano i router dei personaggi
    from .. import gruppi
    from .. import visione as V
    from ..models import Visione
    altri = list(db.scalars(select(Character).where(Character.id != c.id).order_by(Character.id)))
    noti = {x.id for x in altri if gruppi.stesso_gruppo(db, c, x)}
    noti |= L.png_noti(L.Ctx(db), c.id, "pg")
    noti |= {r.di_pg_id for r in V.in_corso(db, db.scalars(select(Visione).where(
        Visione.pg_id == c.id, Visione.di_pg_id.is_not(None), Visione.campo == "", Visione.grado >= V.ESATTO)))}
    noti.discard(c.id)
    return noti


@router.get("/destinatari", responses=RISP.forma(RISP.CharactersOggettiDestinatariEsito))
def destinatari(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D180: i PG a cui il personaggio può passare un oggetto, per id e nome. D504: al giocatore solo quelli che il
    suo PG conosce (`pg_conosciuti`); il Master li vede tutti."""
    c = pg_visibile(db, user, char_id)
    tutti = db.scalars(select(Character).where(Character.id != c.id).order_by(Character.id))
    noti = None if user.role == "master" else pg_conosciuti(db, c)
    return {"pg": [{"id": x.id, "nome": x.name} for x in tutti if noti is None or x.id in noti]}


@router.post("/{istanza_id}/passa", responses=RISP.forma(RISP.CharactersOggettiTogliNuovoEsito))
def passa(char_id: int, istanza_id: int, data: PassaIn, user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    """D180: il giocatore (o il Master) passa un oggetto del suo PG, tutto o una parte della pila, a un altro PG.
    Arriva nella borsa; ciò che l'oggetto dava segue chi lo ha (D164)."""
    c = pg_visibile(db, user, char_id)
    _sua(db, c, istanza_id)
    verso = db.get(Character, data.pg_id)
    if verso is None:
        raise HTTPException(404, "Personaggio non trovato.")
    _si_separa(db, user, istanza_id)
    note: list[str] = []
    arrivata = _fai(oggetti.sposta, db, istanza_id, verso, data.quantita, note=note, causa=_mano(user))
    nome = arrivata.oggetto.voce.nome
    # D481: passare un oggetto tocca chi lo riceve e l'oggetto (al presente di chi dà); chi riceve tocca l'oggetto
    # (al suo). Un altro PG che li ha già toccati più avanti: un contatto, solo un avviso per il Master
    contatti = presenti.tocca(db, c, [verso, arrivata])
    contatti += presenti.tocca(db, verso, [arrivata])
    if contatti:
        note.append("Il tempo: chi è coinvolto ha già vissuto più avanti; il Master lo vede fra i contatti (D481).")
    return {"character": save(db, c, user), "note": [f"«{nome}» passa a {verso.name}.", *note]}


@router.post("/{istanza_id}/butta", responses=RISP.forma(RISP.CharactersOggettiTogliNuovoEsito))
def butta(char_id: int, istanza_id: int, data: ButtaIn | None = None, user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    """D180: il giocatore (o il Master) butta un oggetto del suo PG, tutto o una parte della pila: esce
    dall'inventario, e con lui ciò che dava (D164)."""
    c = pg_visibile(db, user, char_id)
    _sua(db, c, istanza_id)
    _si_separa(db, user, istanza_id)
    note: list[str] = []
    _fai(oggetti.togli, db, istanza_id, (data or ButtaIn()).quantita, note=note, causa=_mano(user))
    return {"character": save(db, c, user), "note": note}


def _gesto(db: Session, user: User, c: Character, istanza_id: int, data: UsaIn) -> G.Gesto:
    ist = _sua(db, c, istanza_id)
    o = ist.oggetto
    if o.uso_id is None:
        raise HTTPException(422, f"«{o.voce.nome}» non si usa: la sua definizione non ha un uso.")
    if o.uso_vale_se == oggetti.INDOSSATO and ist.alternativa is None:
        raise HTTPException(422, f"«{o.voce.nome}» si usa mentre è indossato: indossalo prima.")
    _fai(oggetti.puo_usare, db, ist.id)  # D166: senza cariche non si usa finché non tornano
    try:
        return prepara(db, user, c, f"{oggetti.PREFISSO_USO}{ist.id}", data.bersaglio, oggetto=data.oggetto)
    except HTTPException as ex:
        if ex.status_code == 422 and "meccanica" in str(ex.detail):
            raise HTTPException(422, "L'abilità dell'uso non ha una meccanica: non c'è nulla da calcolare.") from None
        raise


@router.post("/{istanza_id}/usa/anteprima", responses=RISP.forma(RISP.AnteprimaUso))
def anteprima(char_id: int, istanza_id: int, data: UsaIn, user: User = Depends(current_user),
              db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    return anteprima_di(db, _gesto(db, user, c, istanza_id, data), user)


@router.post("/{istanza_id}/usa", responses=RISP.forma(RISP.EsitoUso))
def usa(char_id: int, istanza_id: int, data: UsaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D166: l'uso dell'oggetto, poi il consumo dichiarato (una copia; a zero l'istanza sparisce)."""
    c = pg_visibile(db, user, char_id)
    out = fai(G.applica, db, user, _gesto(db, user, c, istanza_id, data), data.tiri)
    return {"character": save(db, c, user), "eventi": out["eventi"], "passi": out["passi"], "tiri": out["tiri"],
            "tiri_a_mano": out["tiri_a_mano"],
            "consumata": out["consumata"], "note": out["note"]}
