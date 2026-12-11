"""**Gli slot dove si indossa un oggetto** (D163, D534, revisione 0134): voci del catalogo, con una chiave stabile, il
lato del manichino e l'ordine. Le funzioni pure li leggono dal quadro (`rules.slots`). Nessuna funzione fa `commit`."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo
from .models import _LATI_SLOT, Slot
from .rarita import CHIAVE_RE, chiave_da_nome

LATI = _LATI_SLOT


class SlotNonValido(ValueError):
    pass


def crea(db: Session, nome: str, dati: dict, chiave: str | None = None) -> dict:
    """Uno slot nuovo dal nome (D426): la chiave, se non scritta, dal nome; l'ordine dopo l'ultimo; il lato in basso."""
    fuori = sorted(set(dati) - {"lato", "ordine"})
    if fuori:
        raise SlotNonValido(f"Campo sconosciuto: {', '.join(fuori)}.")
    k = chiave or chiave_da_nome(nome)
    if not isinstance(k, str) or not CHIAVE_RE.match(k):
        raise SlotNonValido(f"Chiave di uno slot non valida: «{k}» (minuscole, cifre e _).")
    if db.scalar(select(Slot).where(Slot.chiave == k)) is not None:
        raise SlotNonValido(f"Esiste già uno slot con chiave «{k}».")
    lato = dati.get("lato") or "bottom"
    if lato not in LATI:
        raise SlotNonValido(f"Lato del manichino sconosciuto: {lato}. Valgono: {', '.join(LATI)}.")
    ordine = dati.get("ordine")
    if ordine is None:
        ordine = (db.scalar(select(func.max(Slot.ordine))) or 0) + 1
    if not isinstance(ordine, int) or isinstance(ordine, bool) or ordine < 0:
        raise SlotNonValido("L'ordine di uno slot è un intero da 0 in su.")
    try:
        voce = catalogo.crea(db, "slot", nome, stato="definita")
    except catalogo.VoceNonValida as ex:
        raise SlotNonValido(str(ex)) from None
    db.add(Slot(voce_id=voce.id, chiave=k, lato=lato, ordine=ordine, voce=voce))
    db.flush()
    return {"id": voce.id, "chiave": k, "nome": voce.nome, "lato": lato, "ordine": ordine}
