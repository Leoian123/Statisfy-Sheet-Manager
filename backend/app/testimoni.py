"""**Chi vede un luogo viene a sapere che cambia** (D595), **e chi segue qualcuno lo ricorda** (D717): l'aggancio fra chi cambia
il mondo e chi lo ricorda.

I regni e le organizzazioni (app/regni.py, app/organizzazioni.py) dicono qui che un luogo sta per cambiare, o che qualcuno
sta per non vedere più i luoghi della sua organizzazione; la memoria (app/ricordi.py) si registra e scrive i ricordi. Così
chi cambia il mondo non conosce la memoria, che legge il mondo. Allo stesso modo il tempo (app/tempo.py) e gli esiti delle routine
(app/routine_esiti.py) dicono che qualcuno ha vissuto: chi gli ha messo addosso uno status che mostra qualcosa di lui lo ricorda.
"""
from __future__ import annotations

from contextlib import nullcontext
from typing import Any, Callable, ContextManager

_cambia: Callable[..., ContextManager] = lambda db, luogo, sparisce: nullcontext()
_lascia: Callable[..., None] = lambda db, chi, org: None
_segue: Callable[..., None] = lambda db, p: None


def registra(cambia: Callable[..., ContextManager], lascia: Callable[..., None]) -> None:
    global _cambia, _lascia
    _cambia, _lascia = cambia, lascia


def cambia(db, luogo: Any, *, sparisce: bool = False) -> ContextManager:
    """Intorno a un cambiamento del luogo: chi lo vedeva prima ricorda com'è diventato (se sparisce, com'era)."""
    return _cambia(db, luogo, sparisce)


def lascia(db, chi: list, org: Any) -> None:
    """Prima che `chi` smetta di vedere i luoghi dell'organizzazione `org`: li ricorda com'erano."""
    _lascia(db, chi, org)


def registra_segue(f: Callable[..., None]) -> None:
    global _segue
    _segue = f


def segue(db, p: Any) -> None:
    """`p` sta vivendo del tempo: chi gli ha messo uno status che mostra qualcosa di lui (D717) lo ricorda com'è adesso."""
    _segue(db, p)
