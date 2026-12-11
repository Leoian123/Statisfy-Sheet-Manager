"""I preset dei PNG (D515)."""
from __future__ import annotations

from typing import Any, Literal

from .base import Forma, campo, forse

type Modo = Literal["aggiungi", "solo", "togli"]


class PezzoPreset(Forma):
    voce_id: int
    tipo: str | None
    nome: str | None
    elenco: str | None
    modo: Modo
    gruppo: str | None
    peso: float | None
    probabilita: float | None
    grado_min: int | None
    grado_max: int | None
    quantita_min: float | None
    quantita_max: float | None


class AmbitoPreset(Forma):
    voce_id: int = forse()
    regno_id: int = forse()
    possedimento_id: int = forse()
    tipo: str | None
    nome: str | None


class PresetDef(Forma):
    id: int
    nome: str
    alias: list[str]
    descrizione: str | None
    archiviata: bool
    stato: str
    aspetto_id: int | None
    aspetto: str | None
    eredita_id: int | None
    eredita: str | None
    base: bool
    dati: dict[str, Any]
    fonti: dict[str, str]
    pezzi: list[PezzoPreset]
    ambiti: list[AmbitoPreset]
    nati: int = campo("quanti PNG ne sono nati")


class VoceScelta(Forma):
    id: int
    nome: str
    tipo: str


class SezPresetSpunti(VoceScelta):
    etichette: list[int]


class AmbitoScelta(Forma):
    id: int = forse()
    regno_id: int = forse()
    possedimento_id: int = forse()
    nome: str
    tipo: str


class Telaio(Forma):
    """Il telaio del motore: gli elenchi (rose e altri), le scale, i campi ammessi in `dati`, i gradi."""
    rose: list[str]
    elenchi: list[str]
    testi: list[str]
    scale: dict[str, list[str]]
    statistiche: list[str]
    atteggiamenti: list[str]
    gradi: list[str]
    campi: list[str]
    conta: list[str]
    mestiere: str


class SezPreset(Forma):
    id: int = forse()
    note: list[str] = forse()
    preset: list[PresetDef]
    etichette: list[VoceScelta]
    spunti: list[SezPresetSpunti]
    pezzi: list[VoceScelta]
    ambiti: list[AmbitoScelta]
    telaio: Telaio
