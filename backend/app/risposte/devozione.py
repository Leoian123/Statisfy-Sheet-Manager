"""La devozione a un dio (D137)."""
from __future__ import annotations

from .base import Forma
from .titoli import Concessione, StatisticaFonte


class Devozione(Forma):
    """Un dio di cui il portatore è devoto, come lo mostrano la scheda e la schermata del PNG (letto adesso dal
    catalogo)."""
    id: int
    dio_id: int
    nome: str
    epiteto: str
    dominio: str
    archiviato: bool
    acquisito_at: str
    statistiche: list[StatisticaFonte]
    concessioni: list[Concessione]
