"""Il calendario (D379, D382; app/calendario.py): la lettura unica di ciò che è datato sull'orologio della campagna.

- `GET /api/calendario?da=&a=&pg_id=&genere=&entita=`: le voci della finestra [da, a] (secondi dell'orologio; di
  partenza un mese prima e tre dopo l'adesso), ognuna con la sua data nei calendari. Il Master vede tutto; con `pg_id`
  vede come quel PG. Il giocatore guarda con un suo PG (`pg_id`, altrimenti il primo): ciò che il PG sa (la visione,
  D382). `genere` (ripetibile) e `entita` (ripetibile, «tipo:id», es. `pg:3`, `regno:12`) filtrano. Al Master arriva
  anche `orologio`, l'ora del mondo (D504): `adesso` con `pg_id` è il presente di quel PG (D472).
- Gli eventi personali (D383, app/eventi.py): `GET /api/calendario/eventi` (quelli dei PG di chi chiede),
  `POST /api/calendario/eventi` {pg_id, testo, prossima_ora | tra_s, ogni_s, durata_s},
  `PATCH /api/calendario/eventi/{id}` (i campi inviati: testo, prossima_ora, ogni_s, durata_s),
  `DELETE /api/calendario/eventi/{id}`. Un evento di un PG non suo è 404. Il Master usa `/api/inneschi`.
- `POST /api/calendario/eventi/proposte` {pg_id, testo, prossima_ora | tra_s, ogni_s, durata_s, pubblico,
  motivazione}: la richiesta di un evento del mondo (decisione «evento»); accettata, l'evento nasce del mondo e il PG
  lo sa.
- Le porzioni (D387, app/porzioni.py), solo il Master: `GET /api/calendario/porzioni`, `POST` {nome, da_ora, a_ora |
  prima_s, dopo_s, generi, entita: [{tipo, id}], pg_id}, `PATCH /porzioni/{id}` (i campi inviati), `DELETE`;
  `GET /porzioni/{id}/lettura` (le voci e il riepilogo per entità); `GET /api/calendario/confronto?a=&b=` (due
  porzioni affiancate, entità per entità, con la differenza B − A). Il terzo modo della finestra è una sessione
  del tavolo (D389): `sessione` (il numero) o `sessione_ultima: true`.
- Le sessioni del tavolo (D389, app/sessioni.py): `GET /api/calendario/sessioni` (tutti: numero, ora d'inizio, fine);
  `PATCH /api/calendario/sessioni/{numero}` {ora_inizio | null}, solo il Master: scrive o corregge l'ora d'inizio,
  anche di una sessione passata. «Nuova sessione» (`POST /api/campaign/session` {presenti?}) ne apre una all'ora di
  adesso.
- Chi è al tavolo (D406): `PUT /api/calendario/sessioni/{numero}/presenti` {pg_ids}, solo il Master (lista vuota =
  presenza non dichiarata).
- Il racconto della serata (D409, app/racconto.py): `GET /api/calendario/sessioni/{numero}/racconto?pg_id=`. Il
  Master vede tutto (con `pg_id` come quel PG); il giocatore ciò che riguarda i suoi PG, filtrato dalla visione.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import accesso, decisioni
from .. import racconto as RC
from .. import porzioni as PZ
from .. import sessioni as SS
from .. import calendario as CAL
from .. import eventi as EV
from .. import inneschi as IN
from .. import visione as V
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..errors import inviati
from ..models import Porzione, User
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _names, _out, check_limits

router = APIRouter(prefix="/api/calendario", tags=["calendario"])


def _entita(valori: list[str]) -> list[tuple[str, int]]:
    out = []
    for x in valori:
        tipo, _, i = x.partition(":")
        if not tipo or not i.isdigit():
            raise HTTPException(422, f"Un'entità si scrive «tipo:id» (es. pg:3), non «{x}».")
        out.append((tipo, int(i)))
    return out


@router.get("", responses=RISP.forma(RISP.LetturaCalendario))
def leggi(da: int | None = None, a: int | None = None, pg_id: int | None = None,
          genere: list[str] = Query(default_factory=list), entita: list[str] = Query(default_factory=list),
          user: User = Depends(current_user), db: Session = Depends(get_db)):
    if pg_id is not None:
        pg = accesso.pg_visibile(db, user, pg_id) if user.role == "master" else accesso.mio_pg(db, user, pg_id)
        lettore = V.Lettore(db, pg)
    elif user.role == "master":
        pg, lettore = None, V.Lettore(db, master=True)
    else:
        pgs = accesso.suoi_pg(db, user)
        if not pgs:
            raise HTTPException(404, "Nessun PG con cui guardare il calendario.")
        pg, lettore = pgs[0], V.Lettore(db, pgs[0])
    try:
        out = CAL.leggi(db, lettore, da=da, a=a, generi=genere or None, entita=_entita(entita) or None)
    except CAL.CalendarioNonValido as e:
        raise HTTPException(422, str(e)) from None
    out["pg"] = {"id": pg.id, "nome": pg.name} if pg is not None else None
    if user.role == "master":
        # D504: il Master che guarda come un PG legge al presente del PG (D472); accanto c'è sempre l'orologio del
        # mondo, così la plancia del PG e il Tavolo non sembrano dare due ore diverse senza dire quale
        from .. import calendari, tempo
        out["orologio"] = calendari.leggi(db, tempo.ora_di_gioco(db))
    return out



# ---------------------------------------------------------------- gli eventi personali (D383)

class EventoDati(BaseModel):
    model_config = ConfigDict(extra="forbid")
    testo: str | None = Field(None, max_length=IN.TESTO_MAX)
    prossima_ora: int | None = Field(None, ge=0)
    ogni_s: int | None = Field(None, ge=1)
    durata_s: int | None = Field(None, ge=1, le=EV.DURATA_MAX)


class EventoIn(EventoDati):
    pg_id: int
    testo: str = Field(min_length=1, max_length=IN.TESTO_MAX)
    tra_s: int | None = Field(None, ge=0)


class PropostaIn(EventoIn):
    pubblico: bool = False
    motivazione: str = Field("", max_length=2000)


def _fai(db: Session, fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except EV.NonPermesso:
        db.rollback()
        raise HTTPException(404, "Evento non trovato.") from None
    except IN.InnescoConflitto as e:
        db.rollback()
        raise HTTPException(409, str(e)) from None
    except (IN.InnescoNonValido, decisioni.DecisioneNonValida) as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None


@router.get("/eventi", responses=RISP.forma(list[RISP.Innesco]))
def eventi(user: User = Depends(current_user), db: Session = Depends(get_db)):
    adesso = IN._adesso(db)
    return [IN.api(db, i, adesso) for i in EV.miei(db, user)]


@router.post("/eventi", status_code=201, responses=RISP.forma(RISP.Innesco, 201))
def crea_evento(data: EventoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg = accesso.pg_visibile(db, user, data.pg_id) if user.role == "master" else accesso.mio_pg(db, user, data.pg_id)
    i = _fai(db, EV.crea_personale, db, pg, **data.model_dump(exclude={"pg_id"}))
    db.commit()
    return IN.api(db, i)


@router.patch("/eventi/{iid}", responses=RISP.forma(RISP.Innesco))
def modifica_evento(iid: int, data: EventoDati, user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    i = _fai(db, EV.modifica_personale, db, user, iid, **inviati(data))
    db.commit()
    return IN.api(db, i)


@router.delete("/eventi/{iid}", status_code=204)
def elimina_evento(iid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _fai(db, EV.elimina_personale, db, user, iid)
    db.commit()


@router.post("/eventi/proposte", status_code=201, responses=RISP.forma(RISP.Ticket, 201))
def proponi_evento(data: PropostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Un giocatore propone un evento del mondo con un suo PG (D383): una richiesta di decisione «evento»."""
    contenuto = data.model_dump(mode="json", exclude={"motivazione"})
    with _CREATE_LOCK:
        if user.role != "master":
            check_limits(db, user)
        tk = _fai(db, EV.proponi, db, user, contenuto, _clean_text(data.motivazione).strip())
        db.commit()
        return _out(tk, _names(db), _chars(db), user)



# ---------------------------------------------------------------- le porzioni e il confronto (D387)

class PorzioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, max_length=PZ.NOME_MAX)
    da_ora: int | None = Field(None, ge=0)
    a_ora: int | None = Field(None, ge=0)
    prima_s: int | None = Field(None, ge=0)
    dopo_s: int | None = Field(None, ge=0)
    sessione: int | None = Field(None, ge=1)
    sessione_ultima: bool | None = None
    generi: list[str] | None = None
    entita: list[dict] | None = Field(None, max_length=PZ.ENTITA_MAX)
    pg_id: int | None = None


def _pz(db: Session, fn, *args):
    try:
        return fn(*args)
    except PZ.PorzioneNonValida as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None
    except PZ.PorzioneInConflitto as e:
        db.rollback()
        raise HTTPException(409, str(e)) from None
    except CAL.CalendarioNonValido as e:
        raise HTTPException(422, str(e)) from None


def _porzione(db: Session, pid: int) -> Porzione:
    p = db.get(Porzione, pid)
    if p is None:
        raise HTTPException(404, "Porzione non trovata.")
    return p


@router.get("/porzioni", dependencies=[Depends(require_master)], responses=RISP.forma(list[RISP.Porzione]))
def porzioni(db: Session = Depends(get_db)):
    return PZ.elenco(db)


@router.post("/porzioni", status_code=201, dependencies=[Depends(require_master)],
             responses=RISP.forma(RISP.Porzione, 201))
def crea_porzione(data: PorzioneIn, db: Session = Depends(get_db)):
    p = _pz(db, PZ.crea, db, inviati(data))
    db.commit()
    return PZ.api(db, p)


@router.patch("/porzioni/{pid}", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.Porzione))
def modifica_porzione(pid: int, data: PorzioneIn, db: Session = Depends(get_db)):
    p = _pz(db, PZ.imposta, db, _porzione(db, pid), inviati(data))
    db.commit()
    return PZ.api(db, p)


@router.delete("/porzioni/{pid}", status_code=204, dependencies=[Depends(require_master)])
def elimina_porzione(pid: int, db: Session = Depends(get_db)):
    db.delete(_porzione(db, pid))
    db.commit()


@router.get("/porzioni/{pid}/lettura", dependencies=[Depends(require_master)],
            responses=RISP.forma(RISP.LetturaPorzione))
def leggi_porzione(pid: int, db: Session = Depends(get_db)):
    return _pz(db, PZ.leggi, db, _porzione(db, pid))


@router.get("/confronto", dependencies=[Depends(require_master)], responses=RISP.forma(RISP.ConfrontoPorzioni))
def confronto(a: int, b: int, db: Session = Depends(get_db)):
    return _pz(db, PZ.confronta, db, _porzione(db, a), _porzione(db, b))


# ---------------------------------------------------------------- le sessioni del tavolo (D389)

class SessioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ora_inizio: int | None = Field(..., ge=0)


@router.get("/sessioni", dependencies=[Depends(current_user)], responses=RISP.forma(list[RISP.SessioneTavolo]))
def sessioni(db: Session = Depends(get_db)):
    return SS.elenco(db)


@router.patch("/sessioni/{numero}", dependencies=[Depends(require_master)],
              responses=RISP.forma(list[RISP.SessioneTavolo]))
def correggi_sessione(numero: int, data: SessioneIn, db: Session = Depends(get_db)):
    try:
        SS.correggi(db, numero, data.ora_inizio)
    except SS.SessioneNonTrovata as e:
        db.rollback()
        raise HTTPException(404, str(e)) from None
    except SS.SessioneNonValida as e:
        db.rollback()
        raise HTTPException(422, str(e)) from None
    db.commit()
    return SS.elenco(db)


class PresentiIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # D444: [] = nessuno al tavolo; null (o senza il campo) = la sessione non lo dice («tutti»)
    pg_ids: list[int] | None = Field(None, max_length=200)


@router.put("/sessioni/{numero}/presenti", dependencies=[Depends(require_master)],
            responses=RISP.forma(list[RISP.SessioneTavolo]))
def imposta_presenti(numero: int, data: PresentiIn, db: Session = Depends(get_db)):
    """Chi è al tavolo nella sessione `numero` (D406). Le azioni di gruppo toccano solo i presenti."""
    try:
        SS.imposta_presenti(db, numero, data.pg_ids)
    except SS.SessioneNonTrovata as e:
        db.rollback()
        raise HTTPException(404, str(e)) from None
    db.commit()
    return SS.elenco(db)


@router.get("/sessioni/{numero}/racconto", responses=RISP.forma(RISP.RaccontoSessione))
def racconto(numero: int, pg_id: int | None = None, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    """Il racconto della serata (D409): gesti, scontri con l'esito, tempo passato, diario, EXP e bottino."""
    try:
        return RC.leggi(db, numero, user, come=pg_id)
    except RC.SessioneNonTrovata as e:
        raise HTTPException(404, str(e)) from None
