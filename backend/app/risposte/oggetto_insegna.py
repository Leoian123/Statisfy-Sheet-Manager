"""Che cosa insegna un oggetto (D699)."""
from __future__ import annotations

from .base import Forma, campo


class InsegnaRiga(Forma):
    abilita_id: int
    abilita: str
    grado_max: int = campo("chi ha già l'abilità a questo grado ha finito l'oggetto")
    difficolta: float | None = campo("contro la Comprensione di chi legge (D702); vuota = non detta")


class InsegnaDi(Forma):
    oggetto_id: int
    insegna: list[InsegnaRiga]
