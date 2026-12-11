"""Le novità per il giocatore (D497)."""
from __future__ import annotations

from .base import Forma, campo, forse


class Novita(Forma):
    id: int
    pg_id: int
    sezione: str = campo("la parte della scheda: oggetti, status, livello, reputazione, missioni…")
    ref: str = campo("l'id della voce nella sua sezione («=» per un valore solo, come il livello)")
    testo: str
    letta: bool
    at: str = campo("l'ora vera")
    ora_gioco: int | None = forse("D504: l'ora del mondo a cui è arrivata (il presente del PG); null per quelle di "
                                  "prima")


class NovitaRisposta(Forma):
    novita: list[Novita]
    non_lette: int
    nuove: list[int] = campo("gli id scritti da questa lettura: arrivati adesso")
