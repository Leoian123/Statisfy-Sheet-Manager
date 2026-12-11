"""Il contratto delle risposte (D530): ogni risposta JSON che la suite riceve si confronta con il modello che la sua
rotta dichiara (`responses=RISP.forma(…)`, app/risposte). È severo: un campo in più, uno in meno, un tipo o un valore
diverso fanno fallire il test. A run time i modelli non fanno nulla: il controllo è solo qui.

Lo monta `tests/conftest.py`. Il confronto è sul JSON mandato davvero, così non dipende da come la rotta l'ha scritto."""
from __future__ import annotations

from typing import Any

from pydantic import TypeAdapter, ValidationError
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_adattatori: dict[int, TypeAdapter] = {}


def _adattatore(modello: Any) -> TypeAdapter:
    if id(modello) not in _adattatori:
        _adattatori[id(modello)] = TypeAdapter(modello)
    return _adattatori[id(modello)]


def differenze(modello: Any, corpo: bytes) -> list[str]:
    """Dove il JSON non è fatto come dice il modello: vuoto = è come dice."""
    try:
        _adattatore(modello).validate_json(corpo)
    except ValidationError as e:
        return [f"{'.'.join(map(str, x['loc']))}: {x['msg']} (arriva {str(x.get('input'))[:80]!r})"
                for x in e.errors(include_url=False)]
    return []


class Contratto:
    """Middleware ASGI, solo nei test: legge la risposta mentre passa e, finita, la confronta con il modello."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        stato, tipo, pezzi = 0, b"", []

        async def manda(m: Message) -> None:
            nonlocal stato, tipo
            if m["type"] == "http.response.start":
                stato = m["status"]
                tipo = dict(m.get("headers") or []).get(b"content-type", b"")
            elif m["type"] == "http.response.body":
                pezzi.append(m.get("body", b""))
            await send(m)
        await self.app(scope, receive, manda)
        if not (200 <= stato < 300 and tipo.startswith(b"application/json")):
            return
        rotta = scope.get("route")
        dichiarata = (getattr(rotta, "responses", None) or {}).get(stato)
        if dichiarata is None or "model" not in dichiarata:
            return
        diff = differenze(dichiarata["model"], b"".join(pezzi))
        if diff:
            raise AssertionError(
                f"{scope['method']} {rotta.path} non risponde come dice il suo modello (app/risposte):\n  "
                + "\n  ".join(diff[:20]))
