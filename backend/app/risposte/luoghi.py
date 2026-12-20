"""I luoghi che un PG o un PNG conosce (D595)."""
from __future__ import annotations

from typing import Literal

from .. import luoghi
from .base import Forma
from .base import campo as spiega


class LuogoVoce(Forma):
    """Una cosa che sa di una parte del luogo."""
    campo: Literal[*luoghi.CAMPI]
    campo_nome: str
    testo: str = spiega("ciò che ne sa, a quel grado; vuoto se ne sa solo il nome")
    ora: int = spiega("il giorno a cui vale: il suo presente se lo vede adesso, altrimenti quando l'ha visto o il giorno "
                      "che dichiara chi gliel'ha detto")
    adesso: bool = spiega("lo vede adesso, aggiornato")
    saputo: int | None = spiega("quando gliel'hanno detto; null se l'ha visto")
    come: str
    da: str | None


class LuogoNoto(Forma):
    id: int | None = spiega("null = ne ha solo sentito dire, e non sa di quale luogo si parlasse")
    nome: str = spiega("«????» se ne conosce qualcosa ma non il nome")
    voci: list[LuogoVoce]
