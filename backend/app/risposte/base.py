"""Le basi dei modelli di risposta (D530).

- `Forma`: la classe di ogni modello. È severa, perché il suo mestiere è il controllo nei test: un campo che il modello
  non dichiara, uno che manca o un tipo diverso fanno fallire il test che ha ricevuto quella risposta.
- `campo("…")`: un campo che c'è sempre, con la sua spiegazione (arriva fino all'editor del frontend, via OpenAPI).
- `forse("…")`: un campo che in certe risposte **non c'è** (diverso da `None`, che è un valore). Nei tipi
  TypeScript diventa `campo?:`.
- `forma(Modello)`: che cosa manda una rotta, da mettere nel decoratore: `@router.get("", responses=RISP.forma(X))`.
  Non si usa `response_model`: quello riscriverebbe ogni risposta (toglierebbe i campi non dichiarati, cambierebbe i
  numeri) e un modello sbagliato diventerebbe un errore al tavolo. Così un modello sbagliato lo trova la suite.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Forma(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, defer_build=True, protected_namespaces=())


def campo(spiegazione: str = "", **altro: Any) -> Any:
    return Field(description=spiegazione or None, **altro)


def forse(spiegazione: str = "", **altro: Any) -> Any:
    # `default_factory`: il campo non è obbligatorio e lo schema non gli inventa un valore di partenza
    return Field(description=spiegazione or None, default_factory=lambda: None, **altro)


def forma(modello: Any, stato: int = 200) -> dict[int | str, dict[str, Any]]:
    """`responses` di una rotta che risponde `modello` (una `Forma`, `list[Forma]`, …) con lo stato `stato`."""
    return {stato: {"model": modello, "description": "Successful Response"}}
