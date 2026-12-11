"""Gli avvisi per le combinazioni poco adatte (`/api/avvisi-combinazione`, D490)."""
from __future__ import annotations

from .base import Forma
from .partenza import AccessoRegno, AvvisoCombinazione


class AvvisoMaster(AvvisoCombinazione):
    pass


class AvvisiMasterClassi(Forma):
    id: int
    nome: str
    scelta_creazione: bool


class AvvisiMasterRegni(Forma):
    id: int
    nome: str
    accesso: AccessoRegno


class AvvisiMasterVoci(Forma):
    id: int
    nome: str
    tipo: str
    tipo_nome: str


class AvvisiMaster(Forma):
    avvisi: list[AvvisoMaster]
    voci: list[AvvisiMasterVoci]
    classi: list[AvvisiMasterClassi]
    regni: list[AvvisiMasterRegni]
