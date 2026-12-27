"""La visione (D354, D371)."""
from __future__ import annotations

from typing import Literal

from .. import visione
from .base import Forma, campo, forse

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


class Visione(Forma):
    id: int
    osservatore: VisioneOsservatore
    dato: VisioneDato
    campo: str
    grado: int
    nome_grado: str
    dal: int = campo("da quando vale, in secondi dell'orologio di gioco (D592)")
    al: int | None = campo("fino a quando è valsa; null se il Master non l'ha tolta")
    vale: bool = campo("vale adesso, al presente di chi guarda")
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
    esiti: bool = forse("D695: una routine, di cui si può sapere anche com'è andata (grado intero)")


class Scelte(Forma):
    osservatori: list[ScelteOsservatori]
    dati: list[ScelteDati]
    ora: int = campo("l'ora di gioco, da cui si parte per scegliere un altro giorno (D592)")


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
