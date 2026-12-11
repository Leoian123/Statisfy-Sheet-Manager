"""La visione (D354, D371)."""
from __future__ import annotations

from typing import Literal

from .. import visione
from .base import Forma, campo
from .comuni import TipoPortatore

type TipoOss = Literal[*visione.OSSERVATORI]


class VisioneOsservatore(Forma):
    tipo: TipoOss
    id: int
    nome: str


type TipoDatoVisione = Literal[*visione.DATI]


class VisioneDato(Forma):
    tipo: TipoDatoVisione
    id: int
    nome: str


class VisioneDa(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


class Visione(Forma):
    id: int
    osservatore: VisioneOsservatore
    dato: VisioneDato
    campo: str
    grado: int
    nome_grado: str
    fonte: Literal[*visione.FONTI]
    da: VisioneDa | None
    nota: str
    at: str


class ElencoVisioni(Forma):
    visioni: list[Visione]
    gradi: list[str]
    campi: list[str]


class ScelteOsservatori(Forma):
    tipo: TipoOss
    id: int
    nome: str


class ScelteDati(Forma):
    tipo: TipoDatoVisione
    id: int
    nome: str


class Scelte(Forma):
    osservatori: list[ScelteOsservatori]
    dati: list[ScelteDati]


class Fonte(Forma):
    fonte: str
    grado: int
    nome_grado: str
    perche: str
    riga_id: int | None


class SpiegazioneVisione(Forma):
    grado: int
    nome_grado: str
    fonti: list[Fonte]
