"""Studiare al tavolo (D719)."""
from __future__ import annotations

from .base import Forma, campo
from .comuni import Breve
from .scheda import CopiaDi
from .tempo import PortatoreTempo


class StudioAperto(Forma):
    """Ciò che qualcuno ha aperto e sta studiando."""
    portatore: PortatoreTempo
    oggetto_id: int
    oggetto: str
    copia_id: int | None = campo("la copia sua; vuota = un oggetto non suo")
    abilita_id: int | None = campo("che cosa ci studia; vuota = legge e basta")
    abilita: str | None
    letto_s: int = campo("i secondi di gioco passati da quando è aperto")
    trattenuto: bool = campo("solo per il Master: qualcosa non lo lascia chiudere")
    capito: int | None = campo("D702: quanta parte ne capisce, in %; vuoto se l'oggetto non lo dice")
    finito: str | None = campo("D699: perché l'oggetto non gli insegna più niente")


class StudioScelte(Forma):
    pg_id: int
    aperto: StudioAperto | None
    copie: list[CopiaDi]
    abilita: list[Breve] = campo("le sue abilità che salgono di grado")


class StudioEsito(StudioScelte):
    note: list[str]


class TempoFermato(Forma):
    """D719: il tempo si è fermato al primo danno di ciò che qualcuno sta studiando."""
    secondi_chiesti: int
    chi: list[str]
    testo: str
