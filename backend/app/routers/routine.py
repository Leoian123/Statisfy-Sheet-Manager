"""Le routine, passo R-1 (D381, D390; app/routine.py): il modello, l'approvazione, quando si fa.

- `GET /api/routine?pg_id=`: le routine del PG (il giocatore: un suo PG; il Master: qualunque).
- `POST /api/routine` {pg_id, nome, contesto_id, passi: [{abilita_id, terreno_id, specie_id, oggetto_id, durata_s}],
  stop: [{risorsa_id, sotto_pct}], motivazione}: un modello nuovo. Del giocatore nasce in approvazione (una
  richiesta di decisione «routine»), del Master già approvato.
- `PATCH /api/routine/{id}` (i campi inviati: nome, contesto_id, passi, stop, motivazione): cambiare ciò che rende
  (contesto, passi, stop) rimette il modello in approvazione (D390).
- `DELETE /api/routine/{id}`: toglie il modello e il suo blocco.
- `PUT /api/routine/{id}/quando` {prossima_ora | tra_s, ogni_s, durata_s, prevale}: quando si fa (un innesco
  «routine»). Se il blocco si sovrappone ad altre routine del PG la risposta è 409 con `conflitti` finché `prevale`
  («questa» o «altre») non dice quale vale; `DELETE /api/routine/{id}/quando`: non si fa più.
- `GET /api/routine/agenda?pg_id=&da=&a=`: i blocchi del PG nella finestra (senza `da`: dal suo
  presente, D472), con quelli superati.
- `GET /api/routine/abilita?pg_id=`: le abilità che un passo può usare (D541, D693).
- `GET /api/routine/contesti`: i contesti fra cui il giocatore sceglie quello della routine (prova «Crescita», B3: la
  lettura dei contesti del tempo è del Master), con ciò che vi si rigenera.
Una routine di un PG non suo è 404.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import accesso, decisioni, presenti
from .. import inneschi as IN
from .. import recupero as RC
from .. import risposte as RISP
from .. import routine as RT
from .. import studio, terreni
from ..auth import current_user
from ..db import get_db
from ..errors import inviati
from ..models import Character, User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, check_limits

router = APIRouter(prefix="/api/routine", tags=["routine"])


class RoutineDati(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, max_length=RT.NOME_MAX)
    contesto_id: int | None = None
    passi: list[dict] | None = None
    stop: list[dict] | None = None
    motivazione: str = Field("", max_length=2000)


class RoutineIn(RoutineDati):
    pg_id: int
    nome: str = Field(min_length=1, max_length=RT.NOME_MAX)
    contesto_id: int
    passi: list[dict]


class QuandoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prossima_ora: int | None = Field(None, ge=0)
    tra_s: int | None = Field(None, ge=0)
    ogni_s: int | None = Field(None, ge=1)
    durata_s: int = Field(ge=1, le=RT.BLOCCO_MAX)
    prevale: str | None = None


def _pg(db: Session, user: User, pg_id: int):
    return accesso.pg_visibile(db, user, pg_id) if user.role == "master" else accesso.mio_pg(db, user, pg_id)


def _fai(db: Session, fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except RT.NonPermesso:
        db.rollback()
        raise HTTPException(404, "Routine non trovata.") from None
    except RT.RoutineInConflitto:
        db.rollback()
        raise
    except (RT.RoutineNonValida, IN.InnescoNonValido, decisioni.DecisioneNonValida) as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None


def _terreni(db: Session, user: User, pg) -> set[int]:
    """I terreni di caccia che il giocatore può scrivere nei passi (D707); il Master li può tutti."""
    return set() if user.role == "master" else {t.id for t in terreni.conosciuti(db, pg)}


def _api(db: Session, r) -> dict:
    """La routine, con quanto il PG capisce di ciò che studia in ogni passo (D702)."""
    out, pg = RT.api(db, r), db.get(Character, r.pg_id)
    for p in out["passi"]:
        c = studio.capito(db, pg, p["oggetto_id"], p["abilita_id"])
        p["capito"] = round(c * 100) if c is not None else None
    return out


@router.get("", responses=RISP.forma(list[RISP.Routine]))
def elenco(pg_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_api(db, r) for r in RT.di_pg(db, _pg(db, user, pg_id))]


@router.get("/contesti", responses=RISP.forma(RISP.RoutineContestiEsito))
def contesti(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """I contesti del catalogo non archiviati, per il `contesto_id` di una routine (D390): {contesti: [{id, nome,
    rigenerazioni: [{risorsa, ogni_secondi, formula}]}]}. Solo dati del catalogo: nessun portatore, nessun gruppo."""
    from .tempo import contesti_con_regole
    return {"contesti": contesti_con_regole(db)}


@router.get("/abilita", responses=RISP.forma(RISP.RoutineAbilitaEsito))
def abilita(pg_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"abilita": RC.abilita_usabili(db, user, _pg(db, user, pg_id))}


@router.get("/agenda", responses=RISP.forma(RISP.AgendaRoutine))
def agenda(pg_id: int, da: int | None = None, a: int | None = None, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    pg = _pg(db, user, pg_id)
    adesso = presenti.presente(db, pg)  # D472: un blocco di un PG si conta dal suo presente
    da = adesso if da is None else da
    a = da + 7 * RT.GIORNO if a is None else a
    if a < da or a - da > RT.ORIZZONTE:
        raise HTTPException(422, "La finestra va da `da` ad `a`, al più un anno di gioco.")
    return {"adesso": adesso, "da": da, "a": a, "blocchi": RT.agenda(db, pg, da, a)}


@router.post("", status_code=201, responses=RISP.forma(RISP.Routine, 201))
def crea(data: RoutineIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = _pg(db, user, data.pg_id)
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        r = _fai(db, RT.crea, db, user, pg, nome=data.nome, contesto_id=data.contesto_id, passi=data.passi,
                 stop=data.stop, terreni=_terreni(db, user, pg), motivazione=_clean_text(data.motivazione).strip())
        db.commit()
    return _api(db, r)


@router.patch("/{rid}", responses=RISP.forma(RISP.Routine))
def modifica(rid: int, data: RoutineDati, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = {k: v for k, v in inviati(data).items() if k != "motivazione"}
    with _CREATE_LOCK:
        if user.role != "master" and any(k in campi for k in ("contesto_id", "passi", "stop")):
            check_limits(db, user)
        pg = db.get(Character, _fai(db, RT.routine, db, user, rid).pg_id)
        r = _fai(db, RT.modifica, db, user, rid, motivazione=_clean_text(data.motivazione).strip(),
                 terreni=_terreni(db, user, pg), **campi)
        db.commit()
    return _api(db, r)


@router.delete("/{rid}", status_code=204)
def elimina(rid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _fai(db, RT.elimina, db, user, rid)
    db.commit()


@router.put("/{rid}/quando", responses=RISP.forma(RISP.Routine))
def quando(rid: int, data: QuandoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        r = _fai(db, RT.pianifica, db, user, rid, **data.model_dump())
    except RT.RoutineInConflitto as e:
        return JSONResponse(status_code=409, content={"detail": str(e), "conflitti": e.conflitti})
    db.commit()
    return _api(db, r)


@router.delete("/{rid}/quando", responses=RISP.forma(RISP.Routine))
def non_si_fa(rid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(db, RT.togli_pianificazione, db, user, rid)
    db.commit()
    return _api(db, r)
