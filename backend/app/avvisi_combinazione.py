"""**Gli avvisi per le combinazioni poco adatte** (D490, revisione 0113; scelte tecniche 5740–5759). Il solo modulo che
legge e scrive la tabella `avviso_combinazione`; le rotte stanno in `routers/avvisi_combinazione.py`.

Un avviso lega una o due voci qualsiasi del catalogo, per id (D526: per esempio una classe e un regno), a un testo
scritto dal Master. Nella creazione guidata gli avvisi che valgono per le
scelte fatte compaiono prima della conferma: **un avviso non vieta**. Il Master li crea, li modifica e li toglie con le
loro rotte, che sono anche il contratto per il modello linguistico che verrà (D14, D490).

**Quando vale** (`per_creazione`): ogni voce che l'avviso indica è fra quelle scelte. Una voce non ancora scelta non
c'è: finché il regno non è scelto, gli avvisi che indicano un regno non compaiono.

Non è il modulo `app/avvisi.py`, che apre gli avvisi di sistema per il Master (richieste di tipo `avviso`).
"""
from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import catalogo
from . import organizzazioni as OR
from .accesso import per_id
from .models import AvvisoCombinazione, Classe, Regno, Voce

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


def _combinazione(db: Session, voci) -> list[int]:
    """Una o due voci del catalogo, diverse (D526)."""
    ids = list(dict.fromkeys(i for i in voci if i is not None))
    if not 1 <= len(ids) <= 2:
        raise AvvisoNonValido("Un avviso indica una o due voci del catalogo.")
    if any(per_id(db, Voce, i) is None for i in ids):
        raise AvvisoNonValido("Voce non trovata.")
    return ids


def _di_tipo(db: Session, a: AvvisoCombinazione, tipo: str) -> Voce | None:
    return next((v for v in _voci(db, a) if v.tipo == tipo), None)


def _voci(db: Session, a: AvvisoCombinazione) -> list[Voce]:
    return [db.get(Voce, i) for i in (a.voce_id, a.altra_id) if i is not None]


def avviso(db: Session, aid) -> AvvisoCombinazione:
    a = per_id(db, AvvisoCombinazione, aid)
    if a is None:
        raise AvvisoNonValido("Avviso non trovato.")
    return a


def crea(db: Session, *, testo, voci=None, classe_id=None, regno_id=None) -> AvvisoCombinazione:
    """`voci` = gli id delle voci, oppure una classe e un regno nei loro campi."""
    ids = _combinazione(db, voci if voci is not None else [_classe(db, classe_id), _regno(db, regno_id)])
    a = AvvisoCombinazione(voce_id=ids[0], altra_id=ids[1] if len(ids) > 1 else None, testo=_testo(testo))
    db.add(a)
    db.flush()
    return a


def modifica(db: Session, aid, **campi) -> AvvisoCombinazione:
    """Solo i campi indicati: `voci` riscrive la combinazione; `classe_id` o `regno_id` cambia (null: toglie) la
    classe o il regno dell'avviso."""
    a = avviso(db, aid)
    ids = [a.voce_id, a.altra_id]
    if campi.get("voci") is not None:
        ids = campi["voci"]
    for campo, tipo, leggi in (("classe_id", "classe", _classe), ("regno_id", "regno", _regno)):
        if campo in campi:
            di_prima = _di_tipo(db, a, tipo)
            ids = [i for i in ids if di_prima is None or i != di_prima.id] + [leggi(db, campi[campo])]
    ids = _combinazione(db, ids)
    a.voce_id, a.altra_id = ids[0], ids[1] if len(ids) > 1 else None
    if "testo" in campi:
        a.testo = _testo(campi["testo"])
    db.flush()
    return a


def togli(db: Session, aid) -> None:
    db.delete(avviso(db, aid))
    db.flush()


def _breve(v: Voce | None) -> dict | None:
    return {"id": v.id, "nome": v.nome, "tipo": v.tipo, "archiviato": v.stato == "archiviata"} if v is not None else None


def api(db: Session, a: AvvisoCombinazione) -> dict:
    """{id, voci: [{id, nome, tipo, archiviato}], classe e regno (la voce di quel tipo, o null), testo}."""
    return {"id": a.id, "voci": [_breve(v) for v in _voci(db, a)], "classe": _breve(_di_tipo(db, a, "classe")),
            "regno": _breve(_di_tipo(db, a, "regno")), "testo": a.testo}


def elenco(db: Session, *, classe_id: int | None = None, regno_id: int | None = None) -> list[dict]:
    """Tutti gli avvisi (per il Master), filtrabili per la voce che indicano. Per id (l'ordine in cui sono nati)."""
    q = select(AvvisoCombinazione)
    for i in (classe_id, regno_id):
        if i is not None:
            q = q.where(or_(AvvisoCombinazione.voce_id == i, AvvisoCombinazione.altra_id == i))
    return [api(db, a) for a in db.scalars(q.order_by(AvvisoCombinazione.id))]


def opzioni(db: Session) -> dict:
    """Le voci fra cui il Master sceglie scrivendo un avviso (non archiviate), per nome; a parte le classi e i regni."""
    from . import regni  # import locale: gli elenchi dei regni stanno là
    classi = sorted((k for k in db.scalars(select(Classe)) if k.voce.stato != "archiviata"),
                    key=lambda k: k.voce.nome_norm)
    voci = db.scalars(select(Voce).where(Voce.stato != "archiviata", Voce.tipo != "regno").order_by(Voce.nome_norm, Voce.id))
    elenco_regni = [r.voce for r in regni.tutti(db, archiviati=False)]
    return {"voci": [{"id": v.id, "nome": v.nome, "tipo": v.tipo, "tipo_nome": catalogo.NOMI_TIPI_VOCE.get(v.tipo, v.tipo)}
                     for v in sorted([*voci, *elenco_regni], key=lambda v: (v.nome_norm, v.id))],
            "classi": [{"id": k.voce_id, "nome": k.voce.nome, "scelta_creazione": bool(k.scelta_creazione)}
                       for k in classi],
            "regni": [{"id": r.voce_id, "nome": r.voce.nome, "accesso": r.accesso}
                      for r in regni.tutti(db, archiviati=False)]}


def per_creazione(db: Session, scelte) -> list[dict]:
    """D490: gli avvisi che valgono per le voci `scelte` creando un PG: quelli che non indicano altro."""
    ids = {i for i in scelte if i is not None}
    q = select(AvvisoCombinazione).where(
        AvvisoCombinazione.voce_id.in_(ids),
        or_(AvvisoCombinazione.altra_id.is_(None), AvvisoCombinazione.altra_id.in_(ids)))
    return [api(db, a) for a in db.scalars(q.order_by(AvvisoCombinazione.id))]
