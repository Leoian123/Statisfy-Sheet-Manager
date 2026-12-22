"""Gli inneschi, uno solo per tutti i sistemi (D302, D335, D358): tutte le rotte passano da app/inneschi.py. Solo il
Master.

- `GET /api/inneschi?azione=&organizzazione_id=&vassallaggio_id=&pg_id=`: {ora_gioco, azioni, inneschi, avvisi}, gli
  inneschi filtrati (la vista della reputazione chiede `azione=reputazione`; quelle dei regni li ricevono anche nel
  dettaglio di un regno e nel contratto di un vassallaggio) e, fra loro, quelli scattati (`avvisi`, con il testo);
- `POST /api/inneschi` {azione, proprietario: {tipo: organizzazione | vassallaggio | pg | mondo, id}, testo,
  prossima_ora | tra_s, ogni_s, missione_id, pubblico, avvisa, e i dati dell'azione: bersaglio {tipo, id}, delta,
  misura_id, percentuale, quantita, durata_s, da {tipo, id}, a {tipo, id}, oggetto_id, residuo}. Un evento (azione «evento», D383) può essere del mondo (senza id);
  `avvisa` vuoto = come vuole l'azione (un evento non avvisa);
- `PATCH /api/inneschi/{id}` (i campi inviati, anche vuoti), `DELETE /api/inneschi/{id}`;
- `PUT /api/inneschi/{id}/concessioni` {concessioni, bonus} (D385): ciò che un evento concede mentre dura, a chi
  dice il suo proprietario (app/eventi.py); `{innesco, note}`. Nella risposta di un evento: `concessioni`, `dura`.
- `PUT /api/inneschi/{id}/luoghi` {mercato: [{verso, oggetto_id | categoria_id, percentuale}], misure: [{misura_id,
  tipo, valore}]} (D641): ciò che un evento concede **ai luoghi** mentre dura (app/eventi_luoghi.py); i due elenchi
  interi, uno assente non si tocca. Nella risposta di un evento: `ai_luoghi`.
- `POST /api/inneschi/{id}/registra` {nota}: l'azione fa il suo effetto, una volta per scatto. {innesco, scatti, e
  l'esito dell'azione: `dovuto` per un contratto, `riga` per la reputazione}.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import eventi as EV
from .. import eventi_luoghi as EL
from .. import inneschi as IN
from .. import mercato
from .. import regni as RG
from .. import reputazione as RP
from .. import rotte
from .. import scadenze as SC
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..errors import inviati
from ..models import User

router = APIRouter(prefix="/api/inneschi", tags=["inneschi"], dependencies=[Depends(require_master)])
ERRORI = (IN.InnescoNonValido, RG.RegnoNonValido, RP.ReputazioneNonValida, SC.NonPagato)
CONFLITTI = (IN.InnescoConflitto, RG.Conflitto)


def _fai(db: Session, fn, *args, **kw):
    """Il rifiuto come risposta (app/rotte.errore): 409 un conflitto, 404 «… non trovato.», 422 il resto."""
    try:
        return rotte.fai(ERRORI, fn, *args, conflitti=CONFLITTI, **kw)
    except Exception:
        db.rollback()
        raise


class Chi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["organizzazione", "regno", "gruppo", "vassallaggio", "pg", "luogo", "mondo"]
    id: int | None = None  # il mondo non ha id (D383)


class Bersaglio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["npc", "dio", "organizzazione", "regno", "gruppo"]
    id: int


class Parte(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal[*IN.PARTI]
    id: int


class Dati(BaseModel):
    model_config = ConfigDict(extra="forbid")
    testo: str | None = Field(None, max_length=IN.TESTO_MAX)
    prossima_ora: int | None = Field(None, ge=0)
    ogni_s: int | None = Field(None, ge=1)
    missione_id: int | None = None
    bersaglio: Bersaglio | None = None
    delta: int | None = Field(None, ge=-IN.VALORE_MAX, le=IN.VALORE_MAX)
    misura_id: int | None = None
    percentuale: float | None = Field(None, ge=0)
    quantita: float | None = Field(None, ge=0)
    durata_s: int | None = Field(None, ge=1)
    da: Parte | None = None  # D612, un pagamento: chi paga e chi incassa (vuoto = il mondo)
    a: Parte | None = None
    oggetto_id: int | None = None
    residuo: float | None = Field(None, ge=0)
    pubblico: bool | None = None
    avvisa: bool | None = None


class InnescoIn(Dati):
    azione: str = Field(min_length=1, max_length=30)
    proprietario: Chi
    tra_s: int | None = Field(None, ge=0)


class InnescoModifica(Dati):
    attivo: bool | None = None


class NotaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nota: str = Field("", max_length=IN.TESTO_MAX)


@router.get("", responses=RISP.forma(RISP.InneschiEsito))
def elenco(azione: str | None = None, organizzazione_id: int | None = None, vassallaggio_id: int | None = None,
           pg_id: int | None = None, db: Session = Depends(get_db)):
    adesso = IN._adesso(db)
    tutti = IN.elenco(db, azione=azione, regno_id=organizzazione_id, vassallaggio_id=vassallaggio_id, pg_id=pg_id)
    return {"ora_gioco": adesso, "azioni": sorted(IN.azioni()), "inneschi": [IN.api(db, i, adesso) for i in tutti],
            "avvisi": IN.avvisi(db, tutti, adesso)}


@router.post("", status_code=201, responses=RISP.forma(RISP.Innesco, 201))
def crea(data: InnescoIn, db: Session = Depends(get_db)):
    campi = data.model_dump()
    campi["testo"] = campi["testo"] or ""
    i = _fai(db, IN.crea, db, **campi)
    db.commit()
    return IN.api(db, i)


@router.patch("/{iid}", responses=RISP.forma(RISP.Innesco))
def modifica(iid: int, data: InnescoModifica, db: Session = Depends(get_db)):
    i = _fai(db, IN.modifica, db, iid, **inviati(data))
    db.commit()
    return IN.api(db, i)


@router.delete("/{iid}", status_code=204)
def elimina(iid: int, db: Session = Depends(get_db)):
    _fai(db, IN.elimina, db, iid)
    db.commit()


@router.put("/{iid}/concessioni", responses=RISP.forma(RISP.InneschiConcessioniScrittoEsito))
def concessioni(iid: int, data: EV.ConcessioniIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note = _fai(db, EV.imposta_concessioni, db, iid, data, applicata_da=user.id)
    db.commit()
    return {"innesco": IN.api(db, IN.innesco(db, iid)), "note": note}


@router.put("/{iid}/luoghi", responses=RISP.forma(RISP.Innesco))
def luoghi(iid: int, data: EL.LuoghiIn, db: Session = Depends(get_db)):
    i = _fai(db, mercato.evento_ai_luoghi, db, iid, data)
    db.commit()
    return IN.api(db, i)


@router.post("/{iid}/registra", responses=RISP.forma(RISP.EsitoRegistra))
def registra(iid: int, data: NotaIn | None = None, db: Session = Depends(get_db)):
    out = _fai(db, IN.registra, db, iid, nota=data.nota if data else "")
    db.commit()
    return out
