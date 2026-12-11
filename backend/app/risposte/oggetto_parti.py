"""Il testo di un oggetto a parti (D507)."""
from __future__ import annotations

from typing import Literal

from .. import oggetto_parti
from .base import Forma, campo

type ModoParte = Literal[*oggetto_parti.MODI]


class ParteOggetto(Forma):
    id: int
    ordine: int
    testo: str
    modo: ModoParte
    abilita_id: int | None = campo("l'abilità che fa leggere la parte (per id) e il grado minimo (vuoto = 1); senza "
                                   "abilità solo per rivelazione")
    abilita_nome: str | None
    grado_min: int | None
    condizione: str = campo("la condizione a parole")


class ParteLetta(ParteOggetto):
    """Su una copia, per il Master: se il portatore la legge adesso e perché."""
    letta: bool
    perche: str


class PartiDi(Forma):
    oggetto_id: int
    descrizione: str
    parti: list[ParteOggetto]
