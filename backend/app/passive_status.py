"""Ciò che un'abilità passiva dice degli status che chi la possiede applica: tabelle `aggiunta_status` (D120) ed
`eccezione_status` (D122). È il solo modulo che le legge e le scrive.

- **Effetto aggiunto (D120)**: «quando applico lo status X, l'istanza porta anche ciò che fa lo status Y, con questa
  intensità». X vale anche per i suoi derivati; Y porta ciò che fa da sé (flag e righe), **mai ciò che concede** (D132:
  chi vuole anche le concessioni applica Y come secondo status). L'intensità vuota è quella
  dell'istanza. Si scrive sull'istanza **una volta, alla nascita** (D114), con la condizione d'uso della passiva:
  vale per chi porta l'istanza e finisce con lei. È il motore a scriverla (engine.add_status).
- **Eccezione «si unisce comunque» (D122)**: «gli status X che applico si uniscono comunque, con questa priorità». Il
  valore sta sull'istanza (`status_istanza.eccezione_priorita`), scritto alla nascita come l'effetto aggiunto.

Tutto per id. Il motore riceve questi dati con l'abilità (app/uso.py, `per_motore`): non tocca il database.
"""
from __future__ import annotations

from typing import Iterable, Mapping

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import anello_commercio
from .models import AggiuntaStatus, EccezioneStatus, Status

TIPO_CON_STATUS = "passiva"
MAX_RIGHE = 20
PRIORITA_MIN, PRIORITA_MAX = -1000, 1000
# D132: un effetto aggiunto porta solo ciò che lo status fa da sé, mai ciò che concede (D81)
AVVISO_CONCESSIONI = "le abilità concesse da questo status non verranno trasmesse"


class PassivaStatusNonValida(ValueError):
    pass


def _status(db: Session, sid, cosa: str) -> int:
    if isinstance(sid, bool) or not isinstance(sid, int) or db.get(Status, sid) is None:
        raise PassivaStatusNonValida(f"{cosa}: non è uno status del catalogo.")
    return sid


def _lista(righe, cosa: str) -> list:
    if righe is None:
        return []
    if not isinstance(righe, (list, tuple)) or len(righe) > MAX_RIGHE or not all(isinstance(r, Mapping) for r in righe):
        raise PassivaStatusNonValida(f"{cosa}: un elenco di al più {MAX_RIGHE} righe.")
    return list(righe)


def valida_aggiunte(db: Session, tipo: str, righe) -> list[dict]:
    """Le righe «quando applica uno status, aggiunge» controllate: [{status_id, aggiunge_status_id, valore}]."""
    righe = _lista(righe, "Effetti aggiunti")
    if righe and tipo != TIPO_CON_STATUS:
        raise PassivaStatusNonValida("Solo un'abilità passiva aggiunge un effetto agli status che applica chi la "
                                     "possiede.")
    out, viste = [], set()
    for r in righe:
        a = _status(db, r.get("status_id"), "Lo status a cui si aggiunge")
        b = _status(db, r.get("aggiunge_status_id"), "Lo status aggiunto")
        if a == b:
            raise PassivaStatusNonValida("Uno status non si aggiunge a se stesso: indica un altro status.")
        v = r.get("valore")
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or abs(v) > 1e9 or v != v):
            raise PassivaStatusNonValida("L'intensità dell'effetto aggiunto è un numero, oppure vuota (quella "
                                         "dell'istanza).")
        if (a, b) in viste:
            raise PassivaStatusNonValida("Lo stesso effetto aggiunto è indicato due volte.")
        viste.add((a, b))
        out.append({"status_id": a, "aggiunge_status_id": b, "valore": None if v is None else float(v)})
    return out


def valida_eccezioni(db: Session, tipo: str, righe) -> list[dict]:
    """Le righe «gli status che applica si uniscono comunque» controllate: [{status_id, priorita}]."""
    righe = _lista(righe, "Eccezioni")
    if righe and tipo != TIPO_CON_STATUS:
        raise PassivaStatusNonValida("Solo un'abilità passiva dà l'eccezione «si unisce comunque» agli status che "
                                     "applica chi la possiede.")
    out, visti = [], set()
    for r in righe:
        a = _status(db, r.get("status_id"), "Lo status che si unisce comunque")
        p = r.get("priorita")
        if isinstance(p, bool) or not isinstance(p, int) or not PRIORITA_MIN <= p <= PRIORITA_MAX:
            raise PassivaStatusNonValida("La priorità dell'eccezione è un numero intero (più basso = precedenza più "
                                         "alta; la regola di ramo ha 1).")
        if a in visti:
            raise PassivaStatusNonValida("Lo stesso status ha due eccezioni: tienine una.")
        visti.add(a)
        out.append({"status_id": a, "priorita": p})
    return out


def imposta(db: Session, abilita_id: int, *, aggiunte: list[dict] | None = None,
            eccezioni: list[dict] | None = None) -> None:
    """Le righe dell'abilità diventano esattamente quelle indicate (None = non si toccano). Già controllate."""
    if aggiunte is not None:
        for r in list(db.scalars(select(AggiuntaStatus).where(AggiuntaStatus.abilita_id == abilita_id))):
            db.delete(r)
        db.flush()
        for r in aggiunte:
            db.add(AggiuntaStatus(abilita_id=abilita_id, **r))
    if eccezioni is not None:
        for r in list(db.scalars(select(EccezioneStatus).where(EccezioneStatus.abilita_id == abilita_id))):
            db.delete(r)
        db.flush()
        for r in eccezioni:
            db.add(EccezioneStatus(abilita_id=abilita_id, **r))
    db.flush()


def per_editor(db: Session) -> list[dict]:
    """Gli status fra cui l'editor sceglie effetti aggiunti ed eccezioni: [{id, nome, archiviata, concede}].
    `concede` (D132) = lo status concede qualcosa (D81), di suo o da uno status da cui deriva: come effetto aggiunto
    porta solo ciò che fa da sé, e l'editor lo segnala con `AVVISO_CONCESSIONI`. Non blocca nulla."""
    from . import concessioni, status  # import locale: le concessioni arrivano fino alle abilità
    defs = status.definizioni(db)
    conc = concessioni.di_fonti(db, [d["id"] for d in defs])
    return [{"id": d["id"], "nome": d["nome"], "archiviata": d["archiviata"],
             "concede": any(conc.get(a) for a in d["catena"])} for d in defs]


def di(db: Session, abilita_ids: Iterable[int] | None = None) -> dict[int, dict[str, list[dict]]]:
    """{id dell'abilità: {aggiunte: [{status_id, aggiunge_status_id, valore}], eccezioni: [{status_id, priorita}]}}.
    Chi non ne ha non compare."""
    ids = None if abilita_ids is None else sorted({i for i in abilita_ids if i is not None})
    if ids == []:
        return {}
    out: dict[int, dict[str, list[dict]]] = {}
    q = select(AggiuntaStatus).order_by(AggiuntaStatus.abilita_id, AggiuntaStatus.id)
    for r in db.scalars(q if ids is None else q.where(AggiuntaStatus.abilita_id.in_(ids))):
        out.setdefault(r.abilita_id, {"aggiunte": [], "eccezioni": []})["aggiunte"].append(
            {"status_id": r.status_id, "aggiunge_status_id": r.aggiunge_status_id, "valore": r.valore})
    q = select(EccezioneStatus).order_by(EccezioneStatus.abilita_id, EccezioneStatus.id)
    for r in db.scalars(q if ids is None else q.where(EccezioneStatus.abilita_id.in_(ids))):
        out.setdefault(r.abilita_id, {"aggiunte": [], "eccezioni": []})["eccezioni"].append(
            {"status_id": r.status_id, "priorita": r.priorita})
    return out


# D611: i legami che app/anello_commercio.py segue
anello_commercio.registra("aggiunte", lambda db: [tuple(r) for r in db.execute(select(
    AggiuntaStatus.abilita_id, AggiuntaStatus.status_id, AggiuntaStatus.aggiunge_status_id))])
