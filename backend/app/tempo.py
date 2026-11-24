"""Il tempo (D15): una sola operazione lo fa avanzare, `avanza_tempo`, e tutto ciò che dipende dal tempo reagisce a
quella. Nessun timer, nessun processo in background, nessun uso dell'ora reale.

- La durata è in secondi; il turno di scontro dura `rules.TURNO_SECONDI` (scritto solo lì).
- Il contesto dice cosa fanno i portatori in quel tempo: è una voce aperta del catalogo. Nessun contesto ha un
  trattamento speciale; quello del turno di scontro si trova dal flag `turno_scontro` (`risorse.contesto_turno`).
- Le reazioni sono funzioni registrate in `REAZIONI`: `fn(portatore, dati_regole, secondi, contesto_id) -> esito`.
  Oggi c'è la rigenerazione delle risorse; la durata degli status arriva al passo 6 e si aggiunge qui, senza toccare
  l'operazione.

Chi la chiama: il Master fuori dagli scontri (routers/tempo.py) e la fine turno sulla scheda (routers/combat.py).
Nello scontro i combattenti vivono nello stato del motore, che a fine turno applica la stessa rigenerazione con le
stesse regole (`engine.REAZIONI_TURNO`, calcolate da `risorse.per_scontro`).
"""
from __future__ import annotations

from typing import Callable

from sqlalchemy.orm import Session

from . import risorse, serialize
from .models import Character, Contesto, Npc


class TempoNonValido(ValueError):
    pass


def _rigenerazione(p: Character | Npc, ri: dict, secondi: int, contesto_id: int) -> dict:
    return risorse.rigenera(p, ri, secondi, contesto_id)


# Registro delle reazioni al tempo: (nome, funzione). L'ordine è quello in cui si applicano.
REAZIONI: list[tuple[str, Callable]] = [("rigenerazione", _rigenerazione)]


def registra(nome: str, fn: Callable) -> None:
    """Aggiunge una reazione al tempo (es. la durata degli status, passo 6)."""
    if any(n == nome for n, _ in REAZIONI):
        raise ValueError(f"Reazione già registrata: {nome}.")
    REAZIONI.append((nome, fn))


def avanza_tempo(db: Session, portatori: list[Character | Npc], secondi: int, contesto_id: int) -> list[dict]:
    """Fa passare `secondi` per i portatori dati, che in quel tempo fanno ciò che dice il contesto. È l'unico punto in
    cui il tempo passa. Non salva: chi chiama conferma la transazione.
    Ritorna, per ogni portatore, {portatore, <nome reazione>: esito}."""
    if isinstance(secondi, bool) or not isinstance(secondi, int) or secondi <= 0:
        raise TempoNonValido("La durata è un numero intero di secondi maggiore di zero.")
    ctx = db.get(Contesto, contesto_id) if contesto_id is not None else None
    if ctx is None:
        raise TempoNonValido("Contesto sconosciuto.")
    out = []
    for p in portatori:
        esito: dict = {"portatore": p}
        for nome, fn in REAZIONI:
            esito[nome] = fn(p, serialize.bearer_input(p), secondi, contesto_id)
        out.append(esito)
    return out
