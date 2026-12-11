"""Gli avvisi per le combinazioni poco adatte (`/api/avvisi-combinazione`, D490)."""
from __future__ import annotations

from .base import Forma
from .partenza import AccessoRegno, AvvisoCombinazione


class AvvisoMasterClasse(Forma):
    id: int
    nome: str
    archiviato: bool


class AvvisoMaster(AvvisoCombinazione):
    classe: AvvisoMasterClasse | None
    regno: AvvisoMasterClasse | None


class AvvisiMasterClassi(Forma):
    id: int
    nome: str
    scelta_creazione: bool


class AvvisiMasterRegni(Forma):
    id: int
    nome: str
    accesso: AccessoRegno


class AvvisiMaster(Forma):
    avvisi: list[AvvisoMaster]
    classi: list[AvvisiMasterClassi]
    regni: list[AvvisiMasterRegni]
