"""I ricordi di un PG o di un PNG (D587)."""
from __future__ import annotations

from typing import Literal

from .. import portatore, ricordi
from .base import Forma
from .base import campo as spiega


class RicordoSu(Forma):
    tipo: Literal[*portatore.TIPI, *ricordi.DATI]
    id: int


class Ricordo(Forma):
    """Ciò che si è visto, com'era: non si aggiorna da solo (D587, D588)."""
    id: int
    su: RicordoSu | None = spiega("di che cosa è; null se non c'è più: il ricordo resta")
    nome: str = spiega("il nome sotto cui la si conosceva allora («????» compreso)")
    campo: str = spiega("il campo della visione; vuoto = chi è, o il dato in sé")
    campo_nome: str
    grado: int
    testo: str = spiega("ciò che si è visto, a quel grado")
    ora: int = spiega("quando era vero, in secondi dell'orologio di gioco")
    vista_fino: int = spiega("l'ultima ora a cui l'ha rivista uguale")
    fonte: Literal[*ricordi.COME]
    come: str
    scontro: str | None
    da: str | None = spiega("chi gliel'ha detto, con il nome che conosce")
