"""**Che cosa fa di un dono un influsso, e perché il giocatore non lo legge** (D723; il tiro sta in app/influssi.py).

Sta a parte perché lo leggono anche i moduli che scrivono concessioni e schede: importa solo il nucleo."""
from __future__ import annotations

from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import memo
from .models import Abilita, Voce

# I campi che fanno di un dono (`abilita.dona_id`) un influsso: ne basta uno
INFLUSSO = ("dono_possibilita", "dono_volte", "dono_statistica_id", "dono_minimo")
E_INFLUSSO = or_(*(getattr(Abilita, k).is_not(None) for k in INFLUSSO))


def segreti(db: Session) -> dict[int, str]:
    """{id: nome} delle passive che portano un influsso: il giocatore non le legge da nessuna parte."""
    return memo.di_sessione(db, "influssi.segreti", lambda: dict(db.execute(
        select(Voce.id, Voce.nome).join(Abilita, Abilita.voce_id == Voce.id).where(E_INFLUSSO)).tuples().all()), copia=False)


def maschera(db: Session, out: Any) -> Any:
    """`out` senza le righe che parlano di quelle passive: per id nelle righe, per nome nei testi delle concessioni."""
    via = segreti(db)
    if not via:
        return out
    nomi = tuple(f"{n} (passiva)" for n in via.values())  # come li scrive `concessioni.testo`

    chiavi = {f"voce:{i}" for i in via}  # `abilita.voci_editor`

    def parla(x: Any) -> bool:
        if isinstance(x, str):
            return x.startswith(nomi)
        return isinstance(x, dict) and (x.get("abilita_id") in via or (x.get("oggetto_tipo") == "abilita" and x.get("oggetto_id") in via)
                                        or (x.get("tipo") == "passiva" and x.get("id") in via))

    def pulisci(x: Any) -> Any:
        if isinstance(x, dict):
            return {k: pulisci(v) for k, v in x.items() if k not in chiavi}
        return [pulisci(v) for v in x if not parla(v)] if isinstance(x, list) else x
    return pulisci(out)
