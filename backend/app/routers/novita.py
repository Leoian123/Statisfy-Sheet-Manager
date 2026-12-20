"""Le novità per il giocatore (D497): tutte le rotte passano da app/novita.py.

- `GET /api/novita?pg_id=&assorbi=`: confronta ciò che il giocatore vede adesso del suo PG con ciò che aveva già visto,
  scrive le novità e risponde `{novita: [{id, pg_id, sezione, ref, testo, letta, at, ora_gioco}], non_lette, nuove}` (le ultime 50,
  dalla più recente; `nuove` = gli id scritti da questo confronto, per l'avviso a comparsa). La prima volta fa solo
  l'istantanea. Con `assorbi=true` rinnova l'istantanea senza scrivere novità: dopo un gesto del giocatore, che lo
  conosce già. È una lettura che può scrivere: il confronto avviene quando il giocatore guarda.
- `POST /api/novita/lette` {pg_id, fino_a?}: segna lette le novità del PG (fino a quell'id). `{non_lette}`.

Un PG di chi chiede (il Master: ognuno; ha la sua istantanea), altrimenti 404. L'istantanea è la scheda e le missioni come le vede il
giocatore (le stesse funzioni delle rotte), anche quando chiede il Master.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from .. import novita as NV
from .. import passaparola, png_nomi, ricordi
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user
from ..db import get_db
from ..models import User
from ..serialize import character_out

router = APIRouter(prefix="/api/novita", tags=["novita"])


def _adesso(db: Session, user: User, pg_id: int) -> dict:
    from .missioni import elenco as missioni_del_pg  # import locale: le rotte delle missioni sono un altro modulo
    from .. import organizzazioni as OR
    from .. import regni as RG
    c = pg_visibile(db, user, pg_id)
    scheda = character_out(c, master=False)
    # D504: anche le organizzazioni del PG, come le legge il giocatore (GET /api/organizzazioni/pg/{id})
    # D511: con i PNG che il PG conosce, come la rotta (app/png_nomi.py); la scheda li ha già (`character_out`)
    scheda["organizzazioni"] = png_nomi.Nomi(db, c).maschera(RG.maschera(OR.del_pg(db, c), RG.ignoti_a(db, [c])))
    scheda["racconti"] = passaparola.novita(db, c)  # D591: ciò che gli è stato raccontato
    scheda["esistenze"] = ricordi.esistenze(db, c)  # D596: ciò di cui sa solo che c'è
    return NV.istantanea(scheda, missioni_del_pg(pg_id=c.id, user=user, db=db))


@router.get("", responses=RISP.forma(RISP.NovitaRisposta))
def leggi(pg_id: int, assorbi: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    from .. import presenti  # D504: l'ora del mondo della novità è il presente del PG (D468)
    adesso = _adesso(db, user, pg_id)
    nuove = NV.confronta(db, user.id, pg_id, adesso, assorbi=assorbi, ora_gioco=presenti.presente_di_id(db, pg_id))
    db.commit()
    return {"novita": [NV.out(n) for n in NV.elenco(db, user.id, pg_id)], "non_lette": NV.non_lette(db, user.id, pg_id),
            "nuove": [n.id for n in nuove]}


class LetteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    fino_a: int | None = None


@router.post("/lette", responses=RISP.forma(RISP.NovitaLetteNuovoEsito))
def lette(data: LetteIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    pg_visibile(db, user, data.pg_id)
    NV.segna_lette(db, user.id, data.pg_id, data.fino_a)
    db.commit()
    return {"non_lette": NV.non_lette(db, user.id, data.pg_id)}
