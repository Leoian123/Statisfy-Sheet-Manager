"""Il tempo (D15): una sola operazione lo fa avanzare, `avanza_tempo`, e tutto ciò che dipende dal tempo reagisce a
quella. Nessun timer, nessun processo in background, nessun uso dell'ora reale.

- La durata è in secondi; il turno di scontro dura `rules.TURNO_SECONDI` (scritto solo lì).
- Il contesto dice cosa fanno i portatori in quel tempo: è una voce aperta del catalogo. Nessun contesto ha un
  trattamento speciale; quello del turno di scontro si trova dal flag `turno_scontro` (`risorse.contesto_turno`).
- Le reazioni sono funzioni registrate in `REAZIONI`: `fn(portatore, dati_regole, secondi, contesto_id) -> esito`.
  Sono tre: la rigenerazione delle risorse (calcolata sul tempo trascorso, con i decimali: D38), la durata degli
  status (passo 6b: uno status a tempo scala ogni volta che per il suo portatore passa del tempo, in qualsiasi
  contesto, e a zero scade) e le ricariche a turni della plancia di un PG (D39: scalano del tempo trascorso e
  l'abilità torna pronta). Altre si aggiungono con `registra`, senza toccare l'operazione.

Chi la chiama: il Master fuori dagli scontri (routers/tempo.py) e la fine turno sulla scheda (routers/combat.py).
Nello scontro i combattenti vivono nello stato del motore, che a fine turno applica le stesse due reazioni con le
stesse regole (`engine.REAZIONI_TURNO`: la rigenerazione calcolata da `risorse.per_scontro`, le durate con
`status.passa`, la stessa funzione usata qui).
"""
from __future__ import annotations

import copy
from typing import Callable

from sqlalchemy.orm import Session, object_session

from . import risorse, rules, serialize, status_istanze
from .models import Character, Contesto, Npc


class TempoNonValido(ValueError):
    pass


def _rigenerazione(p: Character | Npc, ri: dict, secondi: int, contesto_id: int) -> dict:
    return risorse.rigenera(p, ri, secondi, contesto_id)


def _durata_status(p: Character | Npc, _ri: dict, secondi: int, _contesto_id: int) -> dict:
    """Le durate degli status non dipendono dal contesto: il tempo passa comunque (D15)."""
    return status_istanze.passa_tempo(object_session(p), p, secondi)


def _ricariche(p: Character | Npc, _ri: dict, secondi: int, _contesto_id: int) -> dict:
    """Le ricariche a turni della plancia di un PG (D39): il tempo passa in qualsiasi contesto. Solo i PG hanno una
    plancia. Ritorna {pronte: i nomi delle abilità tornate pronte}."""
    if not isinstance(p, Character) or not (p.combat or {}).get("cooldowns"):
        return {"pronte": []}
    combat = copy.deepcopy(p.combat)
    pronte = rules.passa_ricariche(combat, secondi)
    p.combat = combat
    return {"pronte": pronte}


# Registro delle reazioni al tempo: (nome, funzione). L'ordine è quello in cui si applicano, lo stesso della fine
# turno di uno scontro: prima la rigenerazione, poi le durate, poi le ricariche.
REAZIONI: list[tuple[str, Callable]] = [("rigenerazione", _rigenerazione), ("durata_status", _durata_status),
                                        ("ricariche", _ricariche)]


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
