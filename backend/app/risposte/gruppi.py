"""I gruppi (D125)."""
from __future__ import annotations

from typing import Literal

from .base import Forma, campo, forse
from .comuni import Breve
from .tempo import TipoPortatore


class MembroGruppo(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


class GruppoCapogruppo(Forma):
    tipo: TipoPortatore
    id: int
    nome: str


class Gruppo(Forma):
    """`capogruppo` (D251): il membro che riceve le ricompense «una sola» di una missione e poi le divide"""
    id: int
    nome: str
    creato_at: str
    exp_modo: Literal["intera", "divisa"] = campo("D711: come si divide l'EXP di una caccia fra chi partecipa")
    membri: list[MembroGruppo]
    capogruppo: GruppoCapogruppo | None = forse()


class GruppiSpostati(Forma):
    nome: str
    da: str


class GruppiTempo(Forma):
    pg: Breve
    presente: int
    presente_gruppo: int | None
    testo: str


class GruppiArrivati(Forma):
    portatore: str
    nome: str


class Gruppi(Forma):
    gruppi: list[Gruppo]
    portatori: dict[str, list[Breve]] = campo("fra chi si scelgono i membri: PG, PNG, esemplari di creature vivi")
    spostati: list[GruppiSpostati] = forse("chi era in un altro gruppo ed è passato a questo (un portatore sta in "
                                           "un gruppo solo)")
    tempo: list[GruppiTempo] = forse("D480: chi è entrato a un presente diverso da quello del gruppo (avanti: resta "
                                     "dov'è e decide il Master)")
    arrivati: list[GruppiArrivati] = forse("ciò che le passive «sempre» hanno portato sui compagni")
    id: int = forse()
