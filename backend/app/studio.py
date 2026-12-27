"""**Quanto si capisce di un libro** (D702, D702-T; revisione 0169; A35 di ALGORITMI.md).

Un oggetto che insegna può dire quanto è **difficile** (`oggetto_insegna.difficolta`); uno ermetico è un oggetto con la
difficoltà alta. Chi legge ha una **Comprensione**: la derivata «Comprensione» (Intelligenza, con ciò che abilità, talenti
e status le aggiungono) più il suo grado nell'abilità.
- **Quanto capisce** (`capito`) = Comprensione ÷ difficoltà, al più tutto.
- **Quanto c'è di nuovo** (`nuovo`) = i gradi che il libro gli può ancora dare ÷ quelli che dà a chi parte dal I. Cala
  avvicinandosi al limite del libro: è il rendimento che cala sulla fonte (D381), senza contare le ripetizioni.
- **I punti** (`punti`) = ore × punti all'ora × quanto capisce × quanto c'è di nuovo. Sono una proposta per il Master (D66).
Se l'oggetto non dice la difficoltà non si propone niente (D6). Solo lettura: nessuna funzione qui scrive.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from . import oggetto_insegna as OI
from . import catalogo, rules, visione
from .models import Character
from .quadro import regola


def comprensione(db: Session, pg: Character, abilita_id: int) -> float:
    """La Comprensione del PG per ciò che parla di quell'abilità."""
    return visione.derivata(db, pg, rules.COMPRENSIONE) + regola("studio_grado") * OI.grado_di(db, pg, abilita_id)


def capito(db: Session, pg: Character, oggetto_id: int | None, abilita_id: int | None) -> float | None:
    """Quanta parte capisce, da 0 a 1; None se l'oggetto non insegna quell'abilità o non dice quanto è difficile."""
    x = OI.riga(db, oggetto_id, abilita_id)
    if x is None or x.difficolta is None:
        return None
    return max(0.0, min(1.0, comprensione(db, pg, abilita_id) / x.difficolta))


def nuovo(grado: int, grado_max: int) -> float:
    """Quanta parte di ciò che l'oggetto insegna è ancora nuova per chi è a quel grado, da 0 a 1."""
    if grado >= grado_max:
        return 0.0
    return min(1.0, (grado_max - grado) / max(1, grado_max - 1))


def punti(db: Session, pg: Character, oggetto_id: int, abilita_id: int, secondi: int) -> float | None:
    """I punti di progresso da proporre per quel tempo di studio; None se l'oggetto non dice quanto è difficile."""
    c = capito(db, pg, oggetto_id, abilita_id)
    if c is None:
        return None
    n = nuovo(OI.grado_di(db, pg, abilita_id), OI.riga(db, oggetto_id, abilita_id).grado_max)
    return secondi / 3600 * regola("studio_punti_ora") * c * n


def da_proporre(db: Session, pg: Character, abilita_id: int, fonti: dict[int, int]) -> tuple[list[dict], float | None]:
    """Ciò che il Master legge e decide dopo uno studio: ([{oggetto_id, nome, grado_max, capito}], i punti), da `fonti` = {oggetto:
    secondi}. Punti None se nessun oggetto dice quanto è difficile."""
    out, tot = [], []
    for o, secondi in sorted(fonti.items()):
        x, c = OI.riga(db, o, abilita_id), capito(db, pg, o, abilita_id)
        out.append({"oggetto_id": o, "nome": catalogo.nome(db, o) or "", "grado_max": x.grado_max if x is not None else None,
                    "capito": round(c * 100) if c is not None else None})
        if (p := punti(db, pg, o, abilita_id, secondi)) is not None:
            tot.append(p)
    return out, sum(tot) if tot else None
