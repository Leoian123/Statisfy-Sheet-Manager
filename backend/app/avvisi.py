"""Avvisi di sistema per il Master (passo 9; D9: «alla scadenza di All In il Master riceve un avviso»).

Un avviso è una richiesta (`tickets`) di tipo `avviso`, aperta dal programma e rivolta a chi decide: compare fra le
richieste del Master, conta fra quelle nuove, e si chiude come una richiesta qualsiasi («Risolvi»). Non è una
decisione: non ha un contenuto da eseguire, dice solo che è successo qualcosa di cui il Master deve occuparsi a voce.

Oggi lo apre un solo fatto: la scadenza di uno status la cui definizione ha il flag `avvisa_scadenza`
(app/status_istanze.py). Nessun nome di status è scritto nel programma: lo decide il flag, dal catalogo.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Ticket, User

KIND = "avviso"
AUTORE = "sistema"


def avvisa_master(db: Session, titolo: str, testo: str, *, char_id: int | None = None) -> Ticket | None:
    """Apre un avviso per il Master. Come per le richieste del sistema (D13), l'autore scritto è il primo Master:
    `autore_tipo` dice che l'ha aperto il programma. Senza un Master non c'è nessuno da avvisare: None."""
    master = db.scalar(select(User).where(User.role == "master").order_by(User.id))
    if master is None:
        return None
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    tk = Ticket(kind=KIND, autore_tipo=AUTORE, author_id=master.id, char_id=char_id, title=titolo[:120], body=testo,
                status="aperta", created_at=ora, updated_at=ora, messages=[], answer="")
    db.add(tk)
    db.flush()
    return tk
