"""**Le opere: gli oggetti creati da qualcuno** (D682; D647, D648, D665, D685). È il solo modulo che scrive `opera` e
`opera_pezzo`.

Un'opera è un oggetto con una riga sua: nasce copiando un oggetto del catalogo (`oggetti.copia_per_opera`) e poi porta i
**suoi** numeri. Per il resto del programma è un oggetto come gli altri: si dà, si indossa, colpisce, si scambia, il
registro la segue. Quello che ha in più sta qui:
- **da dove viene**: la base, un oggetto del catalogo e mai un'altra opera (D683), e chi l'ha fatta;
- **le promesse** (`opera_pezzo`): il testo, la qualità, la potenza, il difetto. La qualità scritta è quella **prima**
  del difetto; `lettura_opere.di` toglie un gradino in lettura (D647), così tolto il difetto torna quella di prima (D665). La qualità
  dell'opera è la più bassa fra le sue promesse (D665) e non è salvata;
- **un difetto toglie anche un gradino di rarità** (D687), che si scrive nell'oggetto; e una promessa al gradino più basso
  non ne può avere uno: si romperebbe;
- **un difetto è una passiva** del catalogo che l'opera concede mentre è indossata (o posseduta, se non si indossa):
  metterlo la aggiunge, toglierlo la toglie (`oggetti.allinea_difetti`).

`rielabora` cambia **una copia sola** (D651, D682): nasce un'opera nuova e quella copia passa a lei; le altre copie, e
l'oggetto di partenza, restano com'erano. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import catalogo, concessioni, conti_lavoro as C, consegne, oggetti, oggetto_parti, registro
from . import lettura_opere as LO, qualita as QU, statistiche_fonte as SF
from .models import Abilita, Lavoro, Oggetto, OggettoIstanza, Opera, OperaPezzo, Voce
from .portatore import Portatore

PROMESSE_MAX = 20
PROMESSA_MAX = 300
POTENZA_MAX = 1_000_000_000
_MANCA = object()


class OperaNonValida(oggetti.OggettoNonValido):
    pass


# ---------------------------------------------------------------- lettura

def elenco(db: Session) -> list[dict]:
    """Le opere, come le definizioni del catalogo (`oggetti.definizioni`), con `opera`."""
    return oggetti.definizioni(db, opere=True)


def _opera(db: Session, oggetto_id: int) -> Opera:
    r = db.get(Opera, oggetto_id)
    if r is None:
        raise OperaNonValida("Opera non trovata.")
    return r


# ---------------------------------------------------------------- scrittura

def _promesse(db: Session, righe: Any) -> list[dict]:
    if not isinstance(righe, (list, tuple)):
        raise OperaNonValida("Promesse: un elenco.")
    if len(righe) > PROMESSE_MAX:
        raise OperaNonValida(f"Promesse: al massimo {PROMESSE_MAX} per opera.")
    out, difetti = [], set()
    for i, g in enumerate(righe, 1):
        testo = str(g.get("promessa") or "").strip()
        if not testo:
            raise OperaNonValida(f"Promessa {i}: scrivi che cosa promette.")
        if len(testo) > PROMESSA_MAX:
            raise OperaNonValida(f"Promessa {i}: al massimo {PROMESSA_MAX} caratteri.")
        try:
            q = QU.esistente(db, g.get("qualita_id"))
        except QU.QualitaNonValida:
            raise OperaNonValida(f"«{testo}»: scegli la qualità.") from None
        pot = g.get("potenza")
        if pot is not None and (isinstance(pot, bool) or not isinstance(pot, (int, float)) or not math.isfinite(pot)
                                or not 0 <= pot <= POTENZA_MAX):
            raise OperaNonValida(f"«{testo}»: la potenza è un numero da 0 in su, oppure vuota.")
        did = g.get("difetto_id")
        if did is not None:
            a = db.get(Abilita, did) if isinstance(did, int) and not isinstance(did, bool) else None
            if a is None or a.sottotipo != "passiva":
                raise OperaNonValida(f"«{testo}»: il difetto è un'abilità passiva del catalogo (D647).")
            if did in difetti:
                raise OperaNonValida(f"Il difetto «{a.voce.nome}» c'è due volte: tienilo su una promessa sola.")
            if QU.si_rompe(QU.definizioni(db), q.voce_id):
                raise OperaNonValida(f"«{testo}»: {q.voce.nome} con un difetto si rompe (D687). Togli il difetto, o la promessa.")
            difetti.add(did)
        out.append({"promessa": testo, "qualita_id": q.voce_id, "potenza": None if pot is None else float(pot),
                    "difetto_id": did})
    return out


def rarita_con_difetti(rarita_id: int | None, prima: int, dopo: int, piena_id: int | None = None) -> int | None:
    """D687: ogni difetto toglie un gradino di rarità, mai sotto la più bassa; tolto il difetto, il gradino torna. Dal
    gradino più basso non si sa quanti ne erano scesi: si risale al più fino a `piena_id`, la rarità senza difetti."""
    if rarita_id is None or prima == dopo:
        return rarita_id
    ora = C.gradino(rarita_id)
    nuovo = ora + prima - dopo
    if ora == 1 and nuovo > 1:
        nuovo = min(nuovo, C.gradino(piena_id))
    return C.rarita_del_gradino(nuovo)["id"]


def _sposta_rarita(db: Session, o: Oggetto, prima: int, righe: list[dict]) -> None:
    """La rarità segue i difetti messi e tolti a mano."""
    base = db.get(Oggetto, db.get(Opera, o.voce_id).base_id or o.voce_id)
    forza = C.rarita_di(sum(r["potenza"] or 0 for r in righe))
    piena = max((base.rarita_id, forza), key=C.gradino)
    r = rarita_con_difetti(o.rarita_id, prima, sum(1 for x in righe if x["difetto_id"] is not None), piena)
    if r != o.rarita_id:
        oggetti.modifica(db, o.voce_id, rarita=r)


def _imposta_promesse(db: Session, o: Oggetto, righe: list[dict]) -> list[str]:
    prima = LO.difetti(db, o.voce_id)
    base = {r["oggetto_id"] for r in concessioni.di_fonti(db, [o.voce_id]).get(o.voce_id, [])} - prima
    for r in righe:
        if r["difetto_id"] in base:
            raise OperaNonValida(f"«{db.get(Voce, r['difetto_id']).nome}» è già fra ciò che l'oggetto dà: non può "
                                 "essere anche un difetto.")
    db.execute(delete(OperaPezzo).where(OperaPezzo.opera_id == o.voce_id))
    for i, r in enumerate(righe):
        db.add(OperaPezzo(opera_id=o.voce_id, ordine=i, **r))
    db.flush()
    return oggetti.allinea_difetti(db, o, prima)


def promesse_di(db: Session, oggetto_id: int) -> list[dict]:
    """Le promesse scritte di un'opera, come le vuole `crea`; vuoto per un oggetto del catalogo."""
    return [{"promessa": x.promessa, "qualita_id": x.qualita_id, "potenza": x.potenza, "difetto_id": x.difetto_id}
            for x in db.scalars(select(OperaPezzo).where(OperaPezzo.opera_id == oggetto_id)
                                .order_by(OperaPezzo.ordine, OperaPezzo.id))]


def _nuova(db: Session, da: Oggetto, nome: str | None, *, descrizione, campi: dict | None, promesse, fatta_da_id,
           creata_da: int | None, note: list[str] | None, lavoro: Lavoro | None = None) -> Oggetto:
    """L'oggetto nuovo copiato da `da`, con la sua riga di opera, le promesse e i numeri cambiati."""
    genitore = db.get(Opera, da.voce_id)
    # prima di copiare: un valore sbagliato non deve lasciare una riga a metà
    righe = _promesse(db, promesse) if promesse is not _MANCA else promesse_di(db, da.voce_id)
    vecchi = LO.difetti(db, da.voce_id)
    o = oggetti.copia_per_opera(db, da, nome or da.voce.nome, descrizione=descrizione, creata_da=creata_da)
    SF.imposta(db, o.voce, [{k: r[k] for k in ("statistica_id", "valore", "vincolata", "vale_se")}
                            for r in SF.di_fonte(db, da.voce_id)])
    oggetto_parti.copia(db, da.voce_id, o.voce_id)
    db.add(Opera(oggetto_id=o.voce_id, base_id=da.voce_id if genitore is None else genitore.base_id,
                 fatta_da_id=fatta_da_id, lavoro_id=None if lavoro is None else lavoro.id,
                 progetto_id=None if lavoro is None else lavoro.progetto_id, created_at=catalogo._ora()))
    db.flush()
    if campi:
        oggetti.modifica(db, o.voce_id, **campi)
    if vecchi:  # la copia ha portato con sé i difetti dell'opera di prima: da qui in poi li dicono le promesse
        for i, r in enumerate(promesse_di(db, da.voce_id)):
            db.add(OperaPezzo(opera_id=o.voce_id, ordine=i, **r))
        db.flush()
    if "rarita" not in (campi or {}):
        _sposta_rarita(db, o, len(vecchi), righe)
    oggetti._annota(note, _imposta_promesse(db, o, righe))
    return o


def crea(db: Session, base_id: int, nome: str | None = None, *, descrizione: str | None = None,
         campi: dict | None = None, promesse: Any = (), fatta_da: Portatore | None = None,
         creata_da: int | None = None, note: list[str] | None = None, lavoro: Lavoro | None = None) -> Oggetto:
    """**Un'opera nuova** da un oggetto del catalogo (o da un'altra opera: la base resta quella del catalogo). `campi` =
    ciò che cambia nei suoi numeri, come `oggetti.modifica`. `lavoro` = quello da cui esce. Nessuna copia nasce qui: la dà `oggetti.dai`."""
    return _nuova(db, oggetti._oggetto(db, base_id), nome, descrizione=descrizione, campi=campi, promesse=promesse,
                  fatta_da_id=None if fatta_da is None else fatta_da.portatore_id, creata_da=creata_da, note=note,
                  lavoro=lavoro)


def base(db: Session, da: Oggetto, nome: str, *, campi: dict, uso: float | None, spoglia: bool, creata_da: int | None = None) -> Oggetto:
    """**La base imparata smontando un oggetto** (D665, D718): `da` con quei numeri e senza promesse, da cui far partire un progetto.
    `spoglia` = senza le abilità e le statistiche di `da`, che sono i suoi pregi. Nessuno ne ha una copia."""
    o = _nuova(db, da, nome, descrizione=None, campi=campi, promesse=(), fatta_da_id=None, creata_da=creata_da, note=None)
    extra = {"concessioni_": [], "statistiche": []} if spoglia else {}
    if uso is not None and o.uso_id is not None:
        extra["uso"] = {**oggetti.uso_di(o), "valore": uso}
    if extra:
        oggetti.comportamenti(db, o.voce_id, creata_da=creata_da, **extra)
    return o


def modifica(db: Session, oggetto_id: int, *, promesse=_MANCA, fatta_da=_MANCA) -> list[str]:
    """Le promesse di un'opera (l'elenco intero) e chi l'ha fatta. I suoi numeri si cambiano come quelli di ogni oggetto
    (`oggetti.modifica`, `oggetti.comportamenti`): valgono per ogni copia di questa opera. Ritorna le note."""
    r = _opera(db, oggetto_id)
    if fatta_da is not _MANCA:
        r.fatta_da_id = None if fatta_da is None else fatta_da.portatore_id
    note = []
    if promesse is not _MANCA:
        o, righe = oggetti._oggetto(db, oggetto_id), _promesse(db, promesse)
        _sposta_rarita(db, o, len(LO.difetti(db, oggetto_id)), righe)
        note = _imposta_promesse(db, o, righe)
    db.flush()
    return note


def rielabora(db: Session, istanza_id: int, *, nome: str | None = None, descrizione: str | None = None,
              campi: dict | None = None, promesse: Any = _MANCA, fatta_da=_MANCA, creata_da: int | None = None,
              note: list[str] | None = None, lavoro: Lavoro | None = None, causa: registro.Causa | None = None,
              entra: registro.Causa | None = None, prima=None) -> OggettoIstanza:
    """**Rielaborare una copia** (D651): nasce un'opera nuova, copiata da ciò che la copia è adesso, con i cambiamenti
    indicati, e quella copia sola passa a lei. Senza `promesse` restano quelle di prima; lo stesso chi l'ha fatta.
    `causa` = perché la copia di prima esce, `entra` = perché entra la nuova (vuota = la stessa); senza, è una rettifica
    del Master: non è un guadagno né una spesa. `prima(oggetto)`: che cosa cambiare ancora nell'opera nuova prima che la
    copia passi a lei."""
    ist = oggetti.istanza_esistente(db, istanza_id)
    era = db.get(Opera, ist.oggetto_id)
    chi = (era.fatta_da_id if era is not None else None) if fatta_da is _MANCA \
        else None if fatta_da is None else fatta_da.portatore_id
    o = _nuova(db, ist.oggetto, nome, descrizione=descrizione, campi=campi, promesse=promesse, fatta_da_id=chi,
               creata_da=creata_da, note=note, lavoro=lavoro)
    if prima is not None:
        prima(o)
    # ciò che la copia ha già consegnato non si consegna di nuovo: il conto passa prima che l'opera arrivi (D173)
    p, vecchio = oggetti.portatore_di(db, ist), ist.oggetto_id
    righe = concessioni.di_fonti(db, [vecchio, o.voce_id])
    per = {(r["oggetto_id"], r["vale_se"]): r["id"] for r in righe.get(o.voce_id, [])}
    consegne.eredita(db, p, {r["id"]: per[k] for r in righe.get(vecchio, [])
                             if (k := (r["oggetto_id"], r["vale_se"])) in per})
    SF.eredita_doni(db, p, vecchio, o.voce_id)
    return oggetti.trasforma(db, istanza_id, o, note=note, entra=entra,
                             causa=causa or registro.Causa(registro.RETTIFICA_TIPO, autore_id=creata_da))
