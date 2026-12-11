"""I talenti."""
from __future__ import annotations

from typing import Literal

from .base import Forma, forse
from .comuni import RaritaDef, TipoPossessore
from .titoli import Concedibili, Concessione, StatisticaFonte, StatisticaScelta


class TalentoPosseduto(Forma):
    """Un talento che il personaggio possiede, come lo mostra la scheda (`Character.talenti`). `rarita` è quella a cui
    lo possiede, non quella della definizione."""
    id: int
    talento_id: int
    nome: str
    descrizione: str
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    archiviato: bool
    acquisito_at: str
    statistiche: list[StatisticaFonte] = forse()
    concessioni: list[Concessione]


class PossessoreTalento(Forma):
    """Chi possiede un talento: un PG o un PNG, con la rarità a cui lo possiede."""
    tipo: TipoPossessore
    id: int
    nome: str
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str


class TalentoDef(Forma):
    id: int
    nome: str
    descrizione: str
    rarita: str | None
    rarita_id: int | None = forse()
    rarita_nome: str
    alias: list[str]
    stato: str
    archiviata: bool
    statistiche: list[StatisticaFonte]
    concessioni: list[Concessione]
    possessori: list[PossessoreTalento]


class SezTalenti(Forma):
    id: int = forse()
    note: list[str] = forse("ciò che una modifica ha fatto a chi possiede il talento (ciò che è stato consegnato, "
                            "un'abilità che non si è potuta dare, chi è salito di rarità)")
    talenti: list[TalentoDef]
    rarita: list[RaritaDef]
    concedibili: Concedibili
    statistiche_catalogo: list[StatisticaScelta]
