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


def grado_max(db: Session, oggetto_id: int | None, abilita_id: int | None) -> int | None:
    """Fino a che grado l'oggetto insegna quell'abilità; None se non lo dice."""
    if oggetto_id is None or abilita_id is None:
        return None
    x = db.get(OggettoInsegna, (oggetto_id, abilita_id))
    return x.grado_max if x is not None else None


def finito(db: Session, pg: Character, oggetto_id: int | None, abilita_id: int | None) -> dict | None:
    """Il PG ha già imparato da quell'oggetto tutto ciò che insegna di quell'abilità? {oggetto_id, grado, testo} o None."""
    g = grado_max(db, oggetto_id, abilita_id)
    if g is None:
        return None
    suo = db.scalar(select(func.max(PgAbilita.grado)).where(
        PgAbilita.portatore_id == pg.portatore_id, PgAbilita.abilita_id == abilita_id,
        PgAbilita.concessione_id.is_(None)))
    if suo is None or suo < g:
        return None
    return {"oggetto_id": oggetto_id, "grado": g,
            "testo": f"«{catalogo.nome(db, oggetto_id)}» è finito, insegna «{catalogo.nome(db, abilita_id)}» "
                     f"fino al grado {rules.ROMAN[g] if g < len(rules.ROMAN) else g}"}
