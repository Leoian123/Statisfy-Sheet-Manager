"""Il conto delle consegne (tabella `consegna`; D90, D95).

È **il solo modulo che legge e scrive `consegna`**: quante volte ciascun personaggio ha ricevuto ciascuna
concessione. Serve a due cose:
- **il limite** che chi crea una fonte può dichiarare sulla singola concessione (`concessione.limite_consegne`,
  vuoto = senza limite): raggiunto il limite, le consegne dopo non danno nulla, nemmeno un insight (D90);
- **ricordare che una concessione vincolata è già valsa** per quel personaggio (D95): la riga nasce la prima volta
  che la concessione vale per lui, e da lì non dà più il suo insight, nemmeno se smette di valere e poi riprende.
Chi decide quando una concessione viene ricevuta è app/concessioni.py; qui si conta e basta.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .portatore import Portatore
from .models import Consegna


def _riga(db: Session, p: Portatore, concessione_id: int) -> Consegna | None:
    return db.scalar(select(Consegna).where(Consegna.concessione_id == concessione_id,
                                            Consegna.portatore_id == p.portatore_id))


def quante(db: Session, p: Portatore, concessione_id: int) -> int:
    """Quante volte il portatore ha già ricevuto quella concessione."""
    r = _riga(db, p, concessione_id)
    return int(r.quante) if r is not None else 0


def esaurita(db: Session, p: Portatore, concessione_id: int, limite: int | None) -> bool:
    """Il portatore ha già ricevuto quella concessione quante volte il limite permette? Senza limite, mai."""
    return limite is not None and quante(db, p, concessione_id) >= int(limite)


def segna(db: Session, p: Portatore, concessione_id: int) -> int:
    """Una ricezione in più. Ritorna il conto dopo."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    r = _riga(db, p, concessione_id)
    if r is None:
        r = Consegna(concessione_id=concessione_id, portatore_id=p.portatore_id, quante=1, ultima_at=ora)
        db.add(r)
    else:
        r.quante, r.ultima_at = int(r.quante) + 1, ora
    db.flush()
    return int(r.quante)


def dimentica(db: Session, concessione_id: int) -> None:
    """Il conto di quella concessione riparte da zero, per tutti: la riga ora concede un'altra cosa, e ciò che era
    stato ricevuto prima non la riguarda (app/concessioni.py, `imposta`)."""
    for r in db.scalars(select(Consegna).where(Consegna.concessione_id == concessione_id)):
        db.delete(r)
    db.flush()


def di_concessioni(db: Session, p: Portatore, concessione_ids) -> dict[int, int]:
    """{id della concessione: quante volte ricevuta} per quel portatore, solo quelle ricevute almeno una volta."""
    ids = list(concessione_ids)
    if not ids:
        return {}
    return dict(db.execute(select(Consegna.concessione_id, Consegna.quante)
                           .where(Consegna.portatore_id == p.portatore_id, Consegna.concessione_id.in_(ids))).all())


def eredita(db: Session, p: Portatore, da_a: dict[int, int]) -> None:
    """Il conto di ogni concessione vecchia passa a quella nuova che la sostituisce ({vecchia: nuova}), per quel
    portatore: un oggetto rielaborato non consegna di nuovo ciò che ha già consegnato (D173, D651)."""
    for vecchia, nuova in da_a.items():
        r = _riga(db, p, vecchia)
        if r is not None and _riga(db, p, nuova) is None:
            db.add(Consegna(concessione_id=nuova, portatore_id=p.portatore_id, quante=r.quante, ultima_at=r.ultima_at))
    db.flush()
