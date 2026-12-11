"""Messaggi di validazione leggibili in italiano."""
import re

from fastapi import HTTPException
from pydantic import BaseModel, ValidationError

_MSG = {
    "missing": "campo obbligatorio mancante",
    "extra_forbidden": "campo non ammesso",
    "int_parsing": "deve essere un numero intero",
    "int_type": "deve essere un numero intero",
    "int_from_float": "deve essere un numero intero",
    "float_parsing": "deve essere un numero",
    "float_type": "deve essere un numero",
    "bool_parsing": "deve essere vero o falso",
    "bool_type": "deve essere vero o falso",
    "string_type": "deve essere un testo",
    "string_too_short": "testo troppo corto",
    "string_too_long": "testo troppo lungo",
    "literal_error": "valore non ammesso",
    "greater_than": "deve essere maggiore di {gt}",
    "greater_than_equal": "deve essere almeno {ge}",
    "less_than_equal": "deve essere al massimo {le}",
    "dict_type": "deve essere un oggetto",
    "list_type": "deve essere una lista",
    "model_type": "deve essere un oggetto",
    "json_invalid": "JSON non valido",
    "too_short": "servono almeno {min_length} elementi",
    "too_long": "al massimo {max_length} elementi",
    "less_than": "deve essere minore di {lt}",
    "enum": "valore non ammesso",
}


def testo(e: dict) -> str:
    """Il messaggio leggibile in italiano di un errore di validazione Pydantic (senza il campo). Un `ValueError`
    scritto dal programma (i validatori, già in italiano) resta il suo testo."""
    tipo = e.get("type", "")
    tmpl = _MSG.get(tipo)
    if tmpl:
        try:
            text = tmpl.format(**(e.get("ctx") or {}))
        except (KeyError, IndexError):
            text = tmpl
        if tipo in ("literal_error", "enum") and (e.get("ctx") or {}).get("expected"):
            text += f" (ammessi: {_ammessi(e['ctx']['expected'])})"
        return text
    if tipo in ("value_error", "assertion_error"):
        return str(e.get("msg", "")).removeprefix("Value error, ").removeprefix("Assertion failed, ") or "valore non valido"
    return "valore non valido"


def _ammessi(expected: str) -> str:
    """«'singolo', 'area' or 'tutti'» → «singolo, area, tutti»."""
    return ", ".join(x.strip().strip("'\"") for x in re.split(r",| or ", str(expected)) if x.strip())


def message(errors: list[dict]) -> str:
    if not errors:
        return "Dati non validi."
    parts = []
    for e in errors[:3]:
        loc = [str(x) for x in e.get("loc", ()) if x not in ("body", "query", "path")]
        field = ".".join(loc) or "richiesta"
        text = testo(e)
        parts.append(f"{field}: {text}")
    return "Dati non validi — " + "; ".join(parts) + "."


def validate(model, data):
    """Valida un dict con un modello Pydantic, alzando 422 con messaggio italiano."""
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(422, message(exc.errors()))


def inviati(data: BaseModel) -> dict:
    """I soli campi scritti nel corpo di una modifica, anche quelli scritti null: un campo assente resta com'è."""
    return {k: v for k, v in data.model_dump().items() if k in data.model_fields_set}
