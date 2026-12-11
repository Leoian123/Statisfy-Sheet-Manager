"""Reputazione e scale (D333-D336)."""
from __future__ import annotations

from typing import Literal

from .. import reputazione
from .base import Forma, campo, forse

type BersaglioScala = Literal[*reputazione.BERSAGLI]


class ScalaTipoOrganizzazione(Forma):
    id: int
    nome: str | None
    flag: list[str]


class Fascia(Forma):
    nome: str
    da: int


class Scala(Forma):
    id: int
    nome: str | None
    bersaglio: BersaglioScala
    tipo_organizzazione: ScalaTipoOrganizzazione | None
    portata: int
    fasce: list[Fascia]


type TipoBersaglio = Literal[*reputazione.TIPI]


class BersaglioNome(Forma):
    tipo: Literal[""] | TipoBersaglio
    id: int | None
    nome: str
    nascosto: bool = forse()


class RigaReputazione(Forma):
    id: str = campo("l'id della riga (stringa, come la scheda di sempre)")
    bersaglio: BersaglioNome
    valore: int
    portata: int
    fascia: str
    prossima_fascia: Fascia | None
    scope: str
    target: str
    value: int
    range: int
    label: str


class EventoReputazione(Forma):
    id: int
    bersaglio: BersaglioNome
    delta: int
    valore: int
    motivo: str
    origine: str
    partecipazione_id: int | None
    creato_at: str
    ora: int | None
