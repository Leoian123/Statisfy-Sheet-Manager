"""**L'applicazione di uno status (D4)**: un unico oggetto valore, la stessa forma in ogni veicolo che dà uno status.

D4, «Tre forme»: la definizione sta nel catalogo, l'istanza sul portatore, e in mezzo c'è l'**applicazione**: quale
status, per quanto, con quanti stack, con che intensità, con che probabilità. Qui la sua forma validata, una sola:
- `CampiApplicazione`: ciò che ogni applicazione dice dello status che dà (durata, stack, intensità). La usa il Master
  che applica uno status a mano (`routers/status.ApplicaIn`, che vi aggiunge come lo sceglie e chi lo mantiene);
- `Applicazione`: la forma completa, con lo status per id, la durata «finché l'origine lo mantiene» (D124) e la
  probabilità. È ciò che contiene «Alla scadenza applica» (D131, tabella `status_alla_scadenza`).

**La durata** ha tre tipi (D15, D124): secondi (`durata_s`), perenne (`perenne`), finché l'origine lo mantiene
(`finche_origine`). Se ne indica al più uno; nessuno = la durata suggerita dello status che arriva e, se non ne ha,
perenne: la stessa regola del Master che applica a mano (`durata`).
**I campi vuoti** valgono come in ogni applicazione: uno stack, intensità 0, probabilità 100%.

Nessun nome: lo status è un id. Nessuna regola di gioco: chi applica decide che cosa succede (`engine.add_status`).
"""
from __future__ import annotations

from typing import Mapping

from pydantic import BaseModel, ConfigDict, Field, model_validator

# I limiti di un'istanza di status (app/status_istanze.py li usa da qui)
MAX_SECONDI = 366 * 24 * 3600
STACK_MAX = 99
STACK_ISTANZA_MAX = 1_000_000  # D716: l'usura di un oggetto arriva alla sua durabilità, che supera 99
VALORE_MAX = 1e9


class CampiApplicazione(BaseModel):
    """Ciò che ogni applicazione dice dello status che dà: la durata in secondi oppure perenne (vuote tutte e due =
    la durata suggerita), gli stack, l'intensità."""
    model_config = ConfigDict(extra="forbid")
    durata_s: int | None = Field(None, ge=1, le=MAX_SECONDI)
    perenne: bool = False
    stack: int = Field(1, ge=1, le=STACK_MAX)
    valore: float = Field(0, ge=-VALORE_MAX, le=VALORE_MAX, allow_inf_nan=False)


class Applicazione(CampiApplicazione):
    """**L'applicazione completa di uno status** (D4, D131): lo status del catalogo per id, la durata dei tre tipi,
    gli stack, l'intensità, la probabilità (in %, da più di 0 a 100)."""
    status_id: int
    finche_origine: bool = False
    probabilita: float = Field(100, gt=0, le=100, allow_inf_nan=False)

    @model_validator(mode="after")
    def _una_durata(self):
        if (self.durata_s is not None) + self.perenne + self.finche_origine > 1:
            raise ValueError("Indica una durata sola: i secondi, «perenne» o «finché l'origine lo mantiene».")
        return self


def durata(a: Mapping, suggerita_s: int | None) -> tuple[int | None, bool]:
    """La durata che un'applicazione dà, come (secondi, mantenuto): (n, False) = n secondi; (None, False) = perenne;
    (None, True) = finché l'origine lo mantiene. Senza durata indicata vale `suggerita_s` (la durata suggerita dello
    status che arriva) e, se non c'è, perenne."""
    if a.get("finche_origine"):
        return None, True
    if a.get("perenne"):
        return None, False
    if a.get("durata_s") is not None:
        return int(a["durata_s"]), False
    return (int(suggerita_s) if suggerita_s else None), False


def vuota(a: Mapping) -> dict:
    """Un'applicazione con i campi vuoti riempiti come valgono (uno stack, intensità 0, probabilità 100%)."""
    return Applicazione.model_validate(dict(a)).model_dump()
