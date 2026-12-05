"""**Scritto, oppure dalla regola** (D427; scelte tecniche 5400–5419): il solo meccanismo con cui un campo di una voce del
catalogo che una regola sa calcolare resta facoltativo.

È lo schema di D418 reso generico: un valore che il Master scrive resta suo; uno che non scrive vale quello che la
regola calcola **adesso** (cambiata la regola, cambia anche lui). Chi lo usa dà, per ogni campo, il valore scritto
(None = non scritto) e la funzione della regola; riceve i valori da usare e l'elenco dei campi che vengono dalla regola,
da mostrare all'editor («dalla regola»). Le funzioni della regola si chiamano solo per i campi non scritti.

Nessun caso particolare qui: il modulo non sa di quale voce si tratta. Le regole vere stanno in app/rules.py e nella
tabella `regola` (D410).
"""
from __future__ import annotations

from typing import Any, Callable, Mapping


def vuoto(v: Any) -> bool:
    """Non scritto: None, oppure un testo fatto di soli spazi."""
    return v is None or (isinstance(v, str) and not v.strip())


def completa(scritti: Mapping[str, Any], regole: Mapping[str, Callable[[], Any]]) -> dict:
    """{valori: {campo: valore}, dalla_regola: [campo, …]}. Per ogni campo di `regole`: il valore di `scritti` se è
    scritto, altrimenti quello della regola. I campi di `scritti` senza una regola passano come sono."""
    valori = dict(scritti)
    dalla_regola: list[str] = []
    for campo, regola in regole.items():
        if vuoto(scritti.get(campo)):
            valori[campo] = regola()
            dalla_regola.append(campo)
    return {"valori": valori, "dalla_regola": dalla_regola}
