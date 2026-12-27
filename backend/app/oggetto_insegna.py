"""**Che cosa insegna un oggetto, e fino a che grado** (D699, D699-T; revisione 0167): «Manuale di Vis» insegna
«Conoscenza di Vis» fino al grado III. È del catalogo, quindi vale per chiunque lo studi.

Chi ha già quell'abilità al grado scritto ha **finito** l'oggetto (`finito`): conta il grado suo, non quello che una
fonte gli concede. Una routine con un passo che lo studia si ferma (`recupero.vivi_blocco`). Il progresso lo dà sempre il
Master (D66): il limite gli si mostra, e non taglia i punti che scrive (D10). Un oggetto senza righe non dice niente:
non finisce mai (D6).

Qui si legge soltanto, importando solo il nucleo: lo usano le routine, che stanno nel ciclo degli import. La scrive
app/oggetto_insegna_editor.py.
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo, rules
from .models import Character, OggettoInsegna, PgAbilita


def riga(db: Session, oggetto_id: int | None, abilita_id: int | None) -> OggettoInsegna | None:
    """Ciò che l'oggetto dice di quell'abilità; None se non la insegna."""
    return db.get(OggettoInsegna, (oggetto_id, abilita_id)) if oggetto_id is not None and abilita_id is not None else None


def grado_di(db: Session, pg: Character, abilita_id: int) -> int:
    """Il grado che il PG ha di suo in quell'abilità, senza ciò che una fonte gli presta; 0 se non la ha."""
    return db.scalar(select(func.max(PgAbilita.grado)).where(
        PgAbilita.portatore_id == pg.portatore_id, PgAbilita.abilita_id == abilita_id,
        PgAbilita.concessione_id.is_(None))) or 0


def finito(db: Session, pg: Character, oggetto_id: int | None, abilita_id: int | None) -> dict | None:
    """Il PG ha già imparato da quell'oggetto tutto ciò che insegna di quell'abilità? {oggetto_id, grado, testo} o None."""
    x = riga(db, oggetto_id, abilita_id)
    if x is None or grado_di(db, pg, abilita_id) < x.grado_max:
        return None
    g = x.grado_max
    return {"oggetto_id": oggetto_id, "grado": g,
            "testo": f"«{catalogo.nome(db, oggetto_id)}» è finito, insegna «{catalogo.nome(db, abilita_id)}» "
                     f"fino al grado {rules.ROMAN[g] if g < len(rules.ROMAN) else g}"}
