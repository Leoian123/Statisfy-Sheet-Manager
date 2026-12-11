"""Gli status addosso a un portatore."""
from __future__ import annotations

from .base import Forma, campo, forse
from .scheda import StatusAddosso


class AddossoPortatore(Forma):
    nome: str
    pg_id: int = forse()
    npc_id: int = forse()
    creatura_id: int = forse()


class Addosso(Forma):
    portatore: AddossoPortatore
    status: list[StatusAddosso]
    turno_secondi: int = campo("secondi di un turno di scontro")
    registro: list[str] = forse("cosa è successo applicando (anche «è rivelato: niente invisibilità»)")
    richieste: list[int] = forse("richieste di combinazione aperte da questa applicazione")
