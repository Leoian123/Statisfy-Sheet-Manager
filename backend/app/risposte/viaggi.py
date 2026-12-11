"""Mezzi di viaggio e distanze (D510)."""
from __future__ import annotations

from .base import Forma, campo, forse
from .comuni import Breve


class Mezzo(Forma):
    id: int
    nome: str
    distanze: int = forse()


class Distanza(Forma):
    id: int
    da: Breve
    a: Breve
    mezzo: Breve
    ore: float
    nota: str
    ritorno: float = campo("le ore del ritorno: quelle della riga del ritorno se è scritta, altrimenti le stesse")
    ritorno_scritto: bool


class PropostaViaggio(Forma):
    da: Breve
    a: Breve
    mezzo: Breve
    ore: float | None = campo("vuote se la distanza non è scritta; `diretta` falso = vale la riga del verso opposto")
    secondi: int | None
    diretta: bool | None
