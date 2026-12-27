"""I famigli (D344–D350, revisione 0074): esemplari di una specie del bestiario legati a un PG.

Il giocatore (e il Master): `GET /api/famigli/pg/{char_id}` → {controllo, legati, esemplari}: i pet del suo PG (la
stessa forma di `famigli` nella scheda).
Il Master:
- `POST /api/famigli/pg/{char_id}` {specie_id, nome?, livello?, descrizione?, oltre_il_limite?}: lega un esemplare
  nuovo (D344); oltre il controllo del PG (D350) solo con `oltre_il_limite`;
- `PATCH /api/famigli/pg/{char_id}/{esemplare_id}` {nome?, descrizione?, livello?, exp_pct?, viva?, legame?}: la
  rettifica (D347; `legame` da 0 al massimo della risorsa, D377).
  Anche il giocatore, ma **solo `nome`** e solo per i pet del suo PG (D366): un altro campo o un esemplare che non è
  legato al suo PG → 403; un PG non suo → 404 (come ogni rotta);
- `POST /api/famigli/pg/{char_id}/{esemplare_id}/exp` {pct}: l'esperienza, che fa salire di livello da sé (D347);
- `GET /api/famigli/fonti/{esemplare_id}`: le classi, i titoli, i talenti e le devozioni di un esemplare (D522);
- `PUT /api/famigli/pg/{char_id}/{esemplare_id}/mosse` {mosse: [{abilita_id, priorita}]}: che cosa preferisce usare (D711),
  anche il giocatore per i pet del suo PG;
- `DELETE /api/famigli/pg/{char_id}/{esemplare_id}`: scioglie il legame (l'esemplare resta nel mondo);
- `POST /api/famigli/pg/{char_id}/{esemplare_id}/abilita` {abilita_id, grado?, pct?}: un'abilità sua (D346);
  `PATCH …/abilita/{istanza_id}` {grado?, pct?}; `DELETE …/abilita/{istanza_id}`.
Le stalle (D375, D376), il giocatore per i pet del suo PG e il Master:
- `GET /api/famigli/stalle` → {stalle: [{id, nome, posti, occupati, liberi}]}: i possedimenti con posti per pet;
- `POST /api/famigli/pg/{char_id}/{esemplare_id}/affida` {stalla_id}: il pet va in una stalla con un posto libero
  (non se è in campo nello scontro in corso); non conta più nel controllo e non entra in campo;
- `POST /api/famigli/pg/{char_id}/{esemplare_id}/reclama` {oltre_il_limite?}: torna con il PG se il controllo ha
  posto; `oltre_il_limite` solo il Master (il giocatore → 403). Senza costo, per ora.
Ogni risposta è ciò che risponde il `GET`.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import famigli as FM
from .. import risposte as RISP
from ..creature import PRIORITA_MAX
from ..accesso import esemplare_esistente, pg_esistente, pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from ..rotte import esemplare, fai

router = APIRouter(prefix="/api/famigli", tags=["famigli"])
master = [Depends(require_master)]
ERRORI = (FM.FamiglioNonValido,)


@router.get("/fonti/{esemplare_id}", dependencies=master, responses=RISP.forma(RISP.EsitoEsemplare))
def fonti(esemplare_id: int, db: Session = Depends(get_db)):
    """Le classi, i titoli, i talenti e le devozioni di un esemplare (D522): li danno e li tolgono le rotte di ognuno."""
    return esemplare(db, esemplare_esistente(db, esemplare_id), [])


class Corpo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LegaIn(Corpo):
    specie_id: int
    nome: str | None = Field(None, max_length=80)
    livello: int | None = Field(None, ge=0, le=9999)
    descrizione: str | None = Field(None, max_length=4000)
    oltre_il_limite: bool = False


class RettificaIn(Corpo):
    nome: str | None = Field(None, max_length=80)
    descrizione: str | None = Field(None, max_length=4000)
    livello: int | None = Field(None, ge=0, le=9999)
    exp_pct: float | None = Field(None, ge=0, lt=100, allow_inf_nan=False)
    viva: bool | None = None  # solo il Master: un pet morto resta legato e si può riportare in vita (D375)
    legame: float | None = Field(None, ge=0, le=1_000_000, allow_inf_nan=False)  # solo il Master (D377)


class AffidaIn(Corpo):
    stalla_id: int


class ReclamaIn(Corpo):
    oltre_il_limite: bool = False


class ExpIn(Corpo):
    pct: float = Field(gt=0, le=100_000, allow_inf_nan=False)


class AbilitaIn(Corpo):
    abilita_id: int
    grado: int = Field(1, ge=1, le=99)
    pct: float = Field(0, ge=0, le=100, allow_inf_nan=False)


class AbilitaModifica(Corpo):
    grado: int | None = Field(None, ge=1, le=99)
    pct: float | None = Field(None, ge=0, le=100, allow_inf_nan=False)


def _risposta(db: Session, pg, master: bool = True, **extra) -> dict:
    db.commit()
    db.refresh(pg)
    return {**FM.per_scheda(db, pg, master=master), **extra}


@router.get("/pg/{char_id}", responses=RISP.forma(RISP.Famigli))
def famigli_del_pg(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """I pet del PG: il controllo (D350), quanti ne ha legati, gli esemplari con statistiche, risorse e abilità."""
    return FM.per_scheda(db, pg_visibile(db, user, char_id), master=user.role == "master")


@router.get("/stalle", responses=RISP.forma(RISP.FamigliStalleEsito))
def stalle(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Le stalle del mondo, con i posti liberi (D376: qualunque stalla con posto accetta)."""
    return {"stalle": FM.stalle(db)}


def _pet_di(db: Session, user: User, char_id: int, esemplare_id: int):
    """Il PG e il suo pet: il giocatore solo per il suo PG (un PG non suo: 404, come ogni rotta)."""
    pg = pg_visibile(db, user, char_id) if user.role != "master" else pg_esistente(db, char_id)
    e = FM.legato_o_none(db, pg, esemplare_id)
    if e is None:
        raise HTTPException(404, f"Non è un pet di {pg.name}.")
    return pg, e


@router.post("/pg/{char_id}/{esemplare_id}/affida", responses=RISP.forma(RISP.RispostaFamigli))
def affida(char_id: int, esemplare_id: int, data: AffidaIn, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    from .scontri import pet_in_campo_ora  # import locale: il router degli scontri usa app/famigli.py
    pg, e = _pet_di(db, user, char_id, esemplare_id)
    if pet_in_campo_ora(db, e.id):
        raise HTTPException(409, f"{e.name} è in campo: ritiralo dallo scontro prima di affidarlo.")
    fai(ERRORI, FM.affida, db, pg, e, data.stalla_id)
    return _risposta(db, pg, master=user.role == "master", id=e.id)


@router.post("/pg/{char_id}/{esemplare_id}/reclama", responses=RISP.forma(RISP.RispostaFamigli))
def reclama(char_id: int, esemplare_id: int, data: ReclamaIn, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    pg, e = _pet_di(db, user, char_id, esemplare_id)
    if data.oltre_il_limite and user.role != "master":
        raise HTTPException(403, "Oltre il controllo lo decide il Master.")
    fai(ERRORI, FM.reclama, db, pg, e, oltre_il_limite=data.oltre_il_limite)
    return _risposta(db, pg, master=user.role == "master", id=e.id)


@router.post("/pg/{char_id}", status_code=201, dependencies=master, responses=RISP.forma(RISP.RispostaFamigli, 201))
def lega(char_id: int, data: LegaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = pg_esistente(db, char_id)
    e = fai(ERRORI, FM.lega, db, pg, data.specie_id, nome=data.nome, livello=data.livello,
            descrizione=data.descrizione, applicata_da=user.id, oltre_il_limite=data.oltre_il_limite)
    return _risposta(db, pg, id=e.id)


@router.patch("/pg/{char_id}/{esemplare_id}", responses=RISP.forma(RISP.RispostaFamigli))
def rettifica(char_id: int, esemplare_id: int, data: RettificaIn, user: User = Depends(current_user),
              db: Session = Depends(get_db)):
    """La rettifica del Master (D347); il giocatore cambia solo il nome dei pet del suo PG (D366)."""
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if user.role != "master":
        pg = pg_visibile(db, user, char_id)  # un PG non suo: 404, come ogni rotta (accesso.py)
        if set(campi) - {"nome"}:
            raise HTTPException(403, "Del tuo pet cambi solo il nome: livello, esperienza e descrizione li cambia il "
                                     "Master (D366).")
        e = FM.legato_o_none(db, pg, esemplare_id)
        if e is None:
            raise HTTPException(403, f"Non è un pet di {pg.name}: rinomini solo i tuoi (D366).")
        fai(ERRORI, FM.rettifica, db, e, **campi)
        return _risposta(db, pg, master=False, id=e.id)
    pg = pg_esistente(db, char_id)
    e = fai(ERRORI, FM.legato, db, pg, esemplare_id)
    if any(campi.get(k, 0) is None for k in ("livello", "exp_pct", "viva", "legame")):
        fai(ERRORI, _rifiuta, "Livello, esperienza, vita e legame non si svuotano.")
    fai(ERRORI, FM.rettifica, db, e, **campi)
    return _risposta(db, pg, id=e.id)


class MossaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    abilita_id: int
    priorita: int = Field(ge=0, le=PRIORITA_MAX)


class MosseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mosse: list[MossaIn] = Field(max_length=200)


@router.put("/pg/{char_id}/{esemplare_id}/mosse", responses=RISP.forma(RISP.RispostaFamigli))
def mosse(char_id: int, esemplare_id: int, data: MosseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D711: il giocatore decide che cosa preferisce usare il suo pet; il Master per ognuno."""
    pg, e = _pet_di(db, user, char_id, esemplare_id)
    fai(ERRORI, FM.imposta_mosse, db, e, [m.model_dump() for m in data.mosse])
    return _risposta(db, pg, master=user.role == "master", id=e.id)


def _rifiuta(testo: str) -> None:
    raise FM.FamiglioNonValido(testo)


@router.post("/pg/{char_id}/{esemplare_id}/exp", dependencies=master, responses=RISP.forma(RISP.RispostaFamigli))
def dai_exp(char_id: int, esemplare_id: int, data: ExpIn, db: Session = Depends(get_db)):
    pg = pg_esistente(db, char_id)
    e = fai(ERRORI, FM.legato, db, pg, esemplare_id)
    esito = fai(ERRORI, FM.dai_exp, db, e, data.pct)
    return _risposta(db, pg, id=e.id, esito=esito)


@router.delete("/pg/{char_id}/{esemplare_id}", dependencies=master, responses=RISP.forma(RISP.RispostaFamigli))
def sciogli(char_id: int, esemplare_id: int, db: Session = Depends(get_db)):
    pg = pg_esistente(db, char_id)
    e = fai(ERRORI, FM.legato, db, pg, esemplare_id)
    FM.sciogli(db, pg, e)
    return _risposta(db, pg)


@router.post("/pg/{char_id}/{esemplare_id}/abilita", status_code=201, dependencies=master,
             responses=RISP.forma(RISP.RispostaFamigli, 201))
def dai_abilita(char_id: int, esemplare_id: int, data: AbilitaIn, db: Session = Depends(get_db)):
    pg = pg_esistente(db, char_id)
    e = fai(ERRORI, FM.legato, db, pg, esemplare_id)
    r = fai(ERRORI, FM.dai_abilita, db, e, data.abilita_id, grado=data.grado, pct=data.pct)
    return _risposta(db, pg, id=r.id)


@router.patch("/pg/{char_id}/{esemplare_id}/abilita/{istanza_id}", dependencies=master,
              responses=RISP.forma(RISP.RispostaFamigli))
def imposta_abilita(char_id: int, esemplare_id: int, istanza_id: int, data: AbilitaModifica,
                    db: Session = Depends(get_db)):
    pg = pg_esistente(db, char_id)
    e = fai(ERRORI, FM.legato, db, pg, esemplare_id)
    campi = {k: getattr(data, k) for k in data.model_fields_set if getattr(data, k) is not None}
    fai(ERRORI, FM.imposta_abilita, db, e, istanza_id, **campi)
    return _risposta(db, pg, id=istanza_id)


@router.delete("/pg/{char_id}/{esemplare_id}/abilita/{istanza_id}", dependencies=master,
               responses=RISP.forma(RISP.RispostaFamigli))
def togli_abilita(char_id: int, esemplare_id: int, istanza_id: int, db: Session = Depends(get_db)):
    pg = pg_esistente(db, char_id)
    e = fai(ERRORI, FM.legato, db, pg, esemplare_id)
    fai(ERRORI, FM.togli_abilita, db, e, istanza_id)
    return _risposta(db, pg)
