"""I famigli (`/api/famigli`)."""
from __future__ import annotations

from .base import Forma, forse
from .scheda import Famigli


class RispostaFamigliEsito(Forma):
    livello: int
    exp_pct: int
    saliti: int


class RispostaFamigli(Famigli):
    id: int = forse()
    esito: RispostaFamigliEsito = forse()


class Stalla(Forma):
    """D376: un possedimento con posti per pet."""
    id: int
    nome: str
    posti: int
    occupati: int
    liberi: int
