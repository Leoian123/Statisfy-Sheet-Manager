"""Le organizzazioni, per il Master (D329-D332)."""
from __future__ import annotations

from typing import Literal

from .. import organizzazioni, status_istanze
from .base import Forma, campo, forse
from .comuni import Breve
from .reputazione import TipoBersaglio

type FlagTipo = Literal[*organizzazioni.FLAG_TIPO]

type GenereRequisito = Literal[*organizzazioni.GENERI]


class RequisitoVoce(Forma):
    id: int
    nome: str | None


class Requisito(Forma):
    id: int
    genere: GenereRequisito
    livello: int | None
    voce: RequisitoVoce | None
    testo: str


class TipoOrg(Forma):
    id: int
    nome: str
    descrizione: str | None
    archiviato: bool
    flag: list[FlagTipo]
    requisiti: list[Requisito]
    organizzazioni: int = campo("quante organizzazioni hanno questo tipo")


class TipoBreve(Forma):
    id: int
    nome: str | None
    flag: list[FlagTipo]


class OrgBreve(Forma):
    id: int
    nome: str
    tipo: TipoBreve
    archiviata: bool


type TipoMembro = Literal[*status_istanze.TIPI]


class MembroOrg(Forma):
    tipo: TipoMembro
    id: int
    nome: str
    rango: Breve | None
    entrato_at: str | None


class Rango(Forma):
    id: int
    nome: str
    ordine: int
    max_membri: int | None
    capo: bool
    seggio: Breve | None
    membri: int
    guida: bool = forse("D508: il rango guida l'organizzazione (possono essere più d'uno, separato dal capo)")


class OrganizzazioneCapo(Forma):
    tipo: TipoMembro
    id: int
    nome: str


class OrganizzazioneGuida(Forma):
    id: int
    nome: str
    membri: list[OrganizzazioneCapo]


class Organizzazione(Forma):
    id: int
    nome: str
    descrizione: str | None
    archiviata: bool
    tipo: TipoBreve
    esclusiva: bool
    max_membri: int | None
    membri: list[MembroOrg]
    ranghi: list[Rango]
    requisiti: list[Requisito]
    capo: OrganizzazioneCapo | None
    sede: Breve | None = forse("D508: la sede (un possedimento), il regno a cui appartiene (al più uno), i ranghi "
                               "che guidano con chi li tiene")
    regno: Breve | None = forse()
    guida: list[OrganizzazioneGuida] = forse()


class Consegne(Forma):
    """D515: le consegne delle fonti del mondo che il cambio ha portato («Marta riceve «Trattare»»)."""
    note: list[str]


class RepMissioneBersaglio(Forma):
    id: int | None
    nome: str = forse()
    tipo: str


class RepMissione(Forma):
    """---------------- la reputazione come ricompensa di una missione (D335) ----------------"""
    verso: Literal["committente", "regno", "gruppo", ""] | TipoBersaglio
    bersaglio: RepMissioneBersaglio | None = forse()
    valore: int
    id: int
