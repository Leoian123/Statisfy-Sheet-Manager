"""I terreni di caccia (`/api/terreni`, D707)."""
from __future__ import annotations

from .base import Forma, campo
from .comuni import Breve


class TerrenoPunto(Forma):
    piano: Breve
    x: float
    y: float


class TerrenoBranco(Forma):
    """con chi si presenta una specie (D710)"""
    specie_id: int
    nome: str
    da: int
    a: int


class TerrenoSpecie(Forma):
    """una specie che nasce lì"""
    specie_id: int
    nome: str
    livello_da: int
    livello_a: int
    ogni_s: int = campo("ogni quanti secondi di gioco se ne trova un esemplare")
    branco: list[TerrenoBranco] = campo("vuoto: si presenta da sola")


class TerrenoCaccia(Forma):
    id: int
    nome: str
    descrizione: str
    posizione: TerrenoPunto | None = campo("vuota: non sta ancora sulla mappa")
    nella_casella: list[Breve] = campo("i luoghi che stanno nella stessa casella (di cui chi guarda sa il punto)")
    specie: list[TerrenoSpecie]
