"""**Gli avvisi per le combinazioni poco adatte** (D490, revisione 0113; scelte tecniche 5740–5759). Il solo modulo che
legge e scrive la tabella `avviso_combinazione`; le rotte stanno in `routers/avvisi_combinazione.py`.

Un avviso lega una combinazione di voci per id (per ora una classe e un regno; ciascuna delle due può mancare,
«qualunque», ma non entrambe) a un testo scritto dal Master. Nella creazione guidata gli avvisi che valgono per le
scelte fatte compaiono prima della conferma: **un avviso non vieta**. Il Master li crea, li modifica e li toglie con le
loro rotte, che sono anche il contratto per il modello linguistico che verrà (D14, D490).

**Quando vale** (`per_creazione`): ogni voce che l'avviso indica coincide con quella scelta; una voce che l'avviso non
indica vale per qualunque scelta. Una voce non ancora scelta non coincide con nessuna: finché il regno non è scelto,
gli avvisi che indicano un regno non compaiono.

Non è il modulo `app/avvisi.py`, che apre gli avvisi di sistema per il Master (richieste di tipo `avviso`).
"""
from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import organizzazioni as OR
from .accesso import per_id
from .models import AvvisoCombinazione, Classe, Regno

TESTO_MAX = 1000


class AvvisoNonValido(ValueError):
    """Il rifiuto di un'operazione sugli avvisi: «… non trovato.» / «… non trovata.» è un 404 (app/rotte.errore), il
    resto un 422."""


def _testo(v) -> str:
    t = str(v or "").strip()
    if not t:
        raise AvvisoNonValido("Il testo dell'avviso non può essere vuoto.")
    if len(t) > TESTO_MAX:
        raise AvvisoNonValido(f"Il testo dell'avviso è lungo al massimo {TESTO_MAX} caratteri.")
    return t


def _classe(db: Session, cid) -> int | None:
    if cid is None:
        return None
    k = per_id(db, Classe, cid)
    if k is None:
        raise AvvisoNonValido("Classe non trovata.")
    return k.voce_id


def _regno(db: Session, rid) -> int | None:
    """Un regno: un'organizzazione il cui tipo dà la cittadinanza (D298, D329), come gli elenchi dei regni."""
    if rid is None:
        return None
    r = per_id(db, Regno, rid)
    if r is None or not OR.ha(db, r, OR.CITTADINANZA):
        raise AvvisoNonValido("Regno non trovato.")
    return r.voce_id


def _combinazione(classe_id, regno_id) -> None:
    if classe_id is None and regno_id is None:
        raise AvvisoNonValido("Un avviso indica almeno una classe o un regno.")


def avviso(db: Session, aid) -> AvvisoCombinazione:
    a = per_id(db, AvvisoCombinazione, aid)
    if a is None:
        raise AvvisoNonValido("Avviso non trovato.")
    return a


def crea(db: Session, *, testo, classe_id=None, regno_id=None) -> AvvisoCombinazione:
    k, r = _classe(db, classe_id), _regno(db, regno_id)
    _combinazione(k, r)
    a = AvvisoCombinazione(classe_id=k, regno_id=r, testo=_testo(testo))
    db.add(a)
    db.flush()
    return a


def modifica(db: Session, aid, **campi) -> AvvisoCombinazione:
    """Solo i campi indicati; `classe_id` o `regno_id` null = qualunque (non entrambi)."""
    a = avviso(db, aid)
    k = _classe(db, campi["classe_id"]) if "classe_id" in campi else a.classe_id
    r = _regno(db, campi["regno_id"]) if "regno_id" in campi else a.regno_id
    _combinazione(k, r)
    a.classe_id, a.regno_id = k, r
    if "testo" in campi:
        a.testo = _testo(campi["testo"])
    db.flush()
    return a


def togli(db: Session, aid) -> None:
    db.delete(avviso(db, aid))
    db.flush()


def _breve(db: Session, modello, vid) -> dict | None:
    if vid is None:
        return None
    x = db.get(modello, vid)
    return {"id": vid, "nome": x.voce.nome, "archiviato": x.voce.stato == "archiviata"} if x is not None else None


def api(db: Session, a: AvvisoCombinazione) -> dict:
    """{id, classe: {id, nome, archiviato} | null (qualunque), regno: idem, testo}."""
    return {"id": a.id, "classe": _breve(db, Classe, a.classe_id), "regno": _breve(db, Regno, a.regno_id),
            "testo": a.testo}


def elenco(db: Session, *, classe_id: int | None = None, regno_id: int | None = None) -> list[dict]:
    """Tutti gli avvisi (per il Master), filtrabili: con `classe_id` quelli che indicano quella classe, con
    `regno_id` quelli che indicano quel regno. Per id (l'ordine in cui sono stati scritti)."""
    q = select(AvvisoCombinazione)
    if classe_id is not None:
        q = q.where(AvvisoCombinazione.classe_id == classe_id)
    if regno_id is not None:
        q = q.where(AvvisoCombinazione.regno_id == regno_id)
    return [api(db, a) for a in db.scalars(q.order_by(AvvisoCombinazione.id))]


def opzioni(db: Session) -> dict:
    """Le classi e i regni fra cui il Master sceglie scrivendo un avviso (non archiviati), per nome."""
    from . import regni  # import locale: gli elenchi dei regni stanno là
    classi = sorted((k for k in db.scalars(select(Classe)) if k.voce.stato != "archiviata"),
                    key=lambda k: k.voce.nome_norm)
    return {"classi": [{"id": k.voce_id, "nome": k.voce.nome, "scelta_creazione": bool(k.scelta_creazione)}
                       for k in classi],
            "regni": [{"id": r.voce_id, "nome": r.voce.nome, "accesso": r.accesso}
                      for r in regni.tutti(db, archiviati=False)]}


def per_creazione(db: Session, *, classe_id: int | None, regno_id: int | None) -> list[dict]:
    """D490: gli avvisi che valgono per le scelte fatte creando un PG ({id, testo, classe, regno}). Vale un avviso
    le cui voci indicate coincidono tutte con quelle scelte; una voce non scelta non coincide con nessuna."""
    q = select(AvvisoCombinazione).where(
        or_(AvvisoCombinazione.classe_id.is_(None), AvvisoCombinazione.classe_id == classe_id)
        if classe_id is not None else AvvisoCombinazione.classe_id.is_(None),
        or_(AvvisoCombinazione.regno_id.is_(None), AvvisoCombinazione.regno_id == regno_id)
        if regno_id is not None else AvvisoCombinazione.regno_id.is_(None))
    return [api(db, a) for a in db.scalars(q.order_by(AvvisoCombinazione.id))]
