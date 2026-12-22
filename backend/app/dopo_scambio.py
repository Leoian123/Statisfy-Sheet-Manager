"""**Che cosa succede quando uno scambio si conclude** (D610, D611; tappa 7 del motore economico, D613).

`concludi` è la chiusura unica: la chiama chi apre uno scambio, dopo che oggetti e monete si sono mossi e dentro la
stessa transazione (uno scambio al prezzo e il suo annullamento, app/scambi.py; un'offerta accettata, app/offerte.py; un
pagamento a scadenza, app/scadenze.py). Fa due cose, in quest'ordine:
1. aggiorna il costo di ciò che le parti hanno (`guadagno.dopo_uno_scambio`);
2. fa scattare l'evento «alla conclusione di uno scambio» (`mech.EVENTS`, `scambio_concluso`) per **tutte e due le
   parti** (D633): le abilità passive che lo ascoltano agiscono come fuori da uno scontro (D202), una volta sola per
   scambio. Uno scambio si esegue una volta sola (la prima scrittura è una per tutte), e l'evento con lui.

Il guadagno che le abilità leggono conta già lo scambio appena concluso; dopo un annullamento non lo conta più. Un
errore di un'abilità annulla tutto lo scambio, come ogni altro errore.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import abilita as AB
from . import guadagno, lettura_guadagno, memo, status_istanze  # noqa: F401 (la lettura si registra in `uso`)
from . import engine as E
from . import portatore as PT
from . import status as ST
from .models import Abilita, Scambio

EVENTO = "scambio_concluso"


def concludi(db: Session, s: Scambio) -> None:
    """Lo scambio `s` si è appena concluso."""
    db.flush()
    guadagno.dopo_uno_scambio(db, s)
    scatta(db, s)


def _qualcuno_ascolta(db: Session) -> bool:
    """Nel catalogo c'è un'abilità che ascolta l'evento? Se no, non serve preparare nessuno."""
    return memo.di_catalogo(db, "dopo_scambio.ascolta", lambda: any(
        (e.get("trigger") or {}).get("evento") == EVENTO
        for m in db.scalars(select(Abilita.mech).where(Abilita.mech.is_not(None))) if isinstance(m, dict)
        for e in AB._effetti(m)))


def scatta(db: Session, s: Scambio) -> None:
    """L'evento, per ognuna delle due parti: chi non è un portatore (il mondo) non ha abilità."""
    if not _qualcuno_ascolta(db):
        return
    fatti: set[int] = set()
    for pid in (s.agisce_portatore_id, s.controparte_portatore_id):
        p = PT.entita(db, pid) if pid is not None else None
        p = PT.corpo(p) if p is not None else None  # D590: borse e abilità sono del corpo
        if p is None or p.portatore_id in fatti:
            continue
        fatti.add(p.portatore_id)
        tab = ST.per_scontro(db)
        state, cb, caricato = status_istanze._stato_di(db, p, tab)
        if not any(e.trigger.evento == EVENTO for _, m in E.listeners(cb) for e in m.effetti):
            continue
        ctx = E.Ctx(state, None, None)
        ctx.accoda(EVENTO, cb["id"], "")
        E.drain(ctx)
        status_istanze._esito(db, p, state, caricato, s.eseguito_da, "sistema")
