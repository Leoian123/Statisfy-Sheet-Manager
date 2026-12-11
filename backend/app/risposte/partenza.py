"""Da dove si comincia: accesso ai regni e avvisi (D490)."""
from __future__ import annotations

from typing import Literal

from .. import models
from .base import Forma, campo


class VoceBreve(Forma):
    id: int
    nome: str
    archiviato: bool


class VoceDiAvviso(VoceBreve):
    tipo: str


class AvvisoCombinazione(Forma):
    id: int
    voci: list[VoceDiAvviso] = campo("D526: le voci che l'avviso lega, una o due.")
    classe: VoceDiAvviso | None
    regno: VoceDiAvviso | None
    testo: str


type AccessoRegno = Literal[*models.ACCESSI_REGNO]
