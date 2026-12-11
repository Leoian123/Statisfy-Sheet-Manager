"""Da dove si comincia: accesso ai regni e avvisi (D490)."""
from __future__ import annotations

from typing import Literal

from .. import models
from .base import Forma


class VoceBreve(Forma):
    id: int
    nome: str
    archiviato: bool


class AvvisoCombinazione(Forma):
    id: int
    classe: VoceBreve | None
    regno: VoceBreve | None
    testo: str


type AccessoRegno = Literal[*models.ACCESSI_REGNO]
