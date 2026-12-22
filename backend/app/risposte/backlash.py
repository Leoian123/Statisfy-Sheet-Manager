"""La scala del backlash."""
from __future__ import annotations

from .base import Forma, campo


class EffettoFascia(Forma):
    """Ciò che fa una fascia quando il backlash avviene (D395): `lancio` 1 va a segno, fra 0 e 1 ridotto, 0 fallisce;
    `danno` = quante volte la gravità toglie vita a chi lancia; `a_terra` = chi lancia resta inerme."""
    lancio: float
    danno: int
    a_terra: bool


class FasciaBacklash(Forma):
    chiave: str
    status_id: int | None
    status: str | None
    soglia: float | None = campo("la gravità più alta della fascia; null per l'ultima (catastrofico)")
    soglia_regola: str | None
    effetto: EffettoFascia
    scritto: bool = campo("il flag ha un valore scritto (altrimenti vale il neutro: va a segno, nessun danno)")
