"""**Le tabelle di nomi del gioco come dati** (D462, revisione 0106; scelte tecniche 5550–5569).

Gli elenchi con nome che D410 aveva lasciato nel codice (scelta 5304) sono righe di `tabella_nomi` (app/models.py
`TabellaNomi`): una riga per elenco, con la chiave stabile, il nome e le righe in ordine. Sono:

- `gradi_di_potere` — [{min, name}]: il nome del grado di potere dal livello (`rules.power_rank`);
- `profili_bottino` — [{name, text, up, same, down}]: i profili di drop della Forgia (`rules.make_drop_profile`);
- `zone_magiche` — [{key, name, plus?, minus?}]: la sintonia del luogo (`rules.zone_mod`);
- `linee_di_potere` — [{v, name, surge}]: le linee di potere (`rules.spell_levels`, la Forgia);
- `metamagie` — [{key, name, en, lv, text}]: le metamagie e i livelli che aggiungono (`rules.spell_levels`);
- `scala_del_favore` — [{v, name}]: i gradi del favore divino (la Forgia dei miracoli).

I campi di ogni elenco sono quelli che il programma legge (`SCHEMI`): il vocabolario chiuso è il **telaio**, i valori
sono dati. Il Master cambia un elenco con l'import JSON (D355, sezione `tabelle`): vale subito. L'import non toglie mai
un elenco, e uno che il programma non conosce è un errore. **È il solo modulo che scrive `tabella_nomi`.** Le funzioni
pure leggono gli elenchi dal quadro della richiesta (app/quadro.py `tabella`).
"""
from __future__ import annotations

import math
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import quadro
from .models import TabellaNomi

RIGHE_MAX = 200
TESTO_MAX = 300

# {chiave: (nome, {campo: (tipo, obbligatorio)})}. Tipi: «testo», «intero», «numero». Le chiavi e i campi sono il
# telaio: il programma li legge per nome.
SCHEMI: dict[str, tuple[str, dict[str, tuple[str, bool]]]] = {
    "gradi_di_potere": ("Gradi di potere", {"min": ("intero", True), "name": ("testo", True)}),
    "profili_bottino": ("Profili del bottino", {"name": ("testo", True), "text": ("testo", True),
                                                "up": ("intero", True), "same": ("intero", True),
                                                "down": ("intero", True)}),
    "zone_magiche": ("Zone magiche", {"key": ("testo", True), "name": ("testo", True), "plus": ("testo", False),
                                      "minus": ("testo", False)}),
    "linee_di_potere": ("Linee di potere", {"v": ("intero", True), "name": ("testo", True),
                                            "surge": ("numero", True)}),
    "metamagie": ("Metamagie", {"key": ("testo", True), "name": ("testo", True), "en": ("testo", True),
                                "lv": ("intero", True), "text": ("testo", True)}),
    "scala_del_favore": ("Scala del favore", {"v": ("intero", True), "name": ("testo", True)}),
}
# Il campo che identifica una riga dentro l'elenco (unico): le bozze della Forgia lo salvano
_IDENTITA = {"gradi_di_potere": "min", "profili_bottino": "name", "zone_magiche": "key", "linee_di_potere": "v",
             "metamagie": "key", "scala_del_favore": "v"}


class TabellaNonValida(ValueError):
    pass


def _valore(chiave: str, i: int, campo: str, tipo: str, v: Any) -> Any:
    dove = f"«{chiave}», riga {i + 1}, «{campo}»"
    if tipo == "testo":
        if not isinstance(v, str) or len(v) > TESTO_MAX:
            raise TabellaNonValida(f"{dove}: un testo di al più {TESTO_MAX} caratteri.")
        return v
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise TabellaNonValida(f"{dove}: un numero.")
    if tipo == "intero":
        if isinstance(v, float) and not v.is_integer():
            raise TabellaNonValida(f"{dove}: un numero intero.")
        return int(v)
    return int(v) if isinstance(v, int) else v


def righe_valide(chiave: Any, righe: Any) -> list[dict]:
    """Le righe di un elenco controllate sullo schema della sua chiave. Solleva TabellaNonValida."""
    if chiave not in SCHEMI:
        raise TabellaNonValida(f"Tabella di nomi sconosciuta: «{chiave}». Valgono: {', '.join(SCHEMI)}.")
    campi = SCHEMI[chiave][1]
    if not isinstance(righe, list) or not righe or len(righe) > RIGHE_MAX:
        raise TabellaNonValida(f"«{chiave}»: le righe sono un elenco da 1 a {RIGHE_MAX}.")
    out = []
    for i, r in enumerate(righe):
        if not isinstance(r, dict):
            raise TabellaNonValida(f"«{chiave}», riga {i + 1}: un oggetto.")
        altri = set(r) - set(campi)
        if altri:
            raise TabellaNonValida(f"«{chiave}», riga {i + 1}: campi sconosciuti ({', '.join(sorted(altri))}). "
                                   f"Valgono: {', '.join(campi)}.")
        riga = {}
        for campo, (tipo, obbligatorio) in campi.items():
            if campo not in r or r[campo] is None:
                if obbligatorio:
                    raise TabellaNonValida(f"«{chiave}», riga {i + 1}: manca «{campo}».")
                continue
            riga[campo] = _valore(chiave, i, campo, tipo, r[campo])
        out.append(riga)
    ident = [r[_IDENTITA[chiave]] for r in out]
    if len(set(ident)) != len(ident):
        raise TabellaNonValida(f"«{chiave}»: due righe con lo stesso «{_IDENTITA[chiave]}».")
    if chiave == "gradi_di_potere" and ident != sorted(ident):
        raise TabellaNonValida("«gradi_di_potere»: le righe salgono per «min».")
    if chiave == "profili_bottino" and any(r["up"] < 0 or r["same"] < 0 or r["down"] < 0
                                           or r["up"] + r["same"] + r["down"] > 100 for r in out):
        raise TabellaNonValida("«profili_bottino»: up, same e down sono da 0 in su e insieme al più 100 (un d100).")
    return out


def semina(db: Session) -> int:
    """Gli elenchi del seme che mancano (per chiave). Ritorna quanti ne ha scritti."""
    presenti = set(db.scalars(select(TabellaNomi.chiave)))
    nuove = [TabellaNomi(chiave=t["chiave"], nome=t["nome"], righe=righe_valide(t["chiave"], t["righe"]))
             for t in quadro.sezione("tabelle") or [] if t["chiave"] not in presenti]
    db.add_all(nuove)
    db.flush()
    return len(nuove)


def imposta(db: Session, chiave: str, dati: dict) -> str:
    """Crea o aggiorna l'elenco `chiave` (nome e righe; il nome manca = quello di partenza). Ritorna «crea»,
    «aggiorna» o «uguale»."""
    righe = righe_valide(chiave, dati.get("righe"))
    nome = dati.get("nome")
    if nome is not None and (not isinstance(nome, str) or not nome.strip() or len(nome) > 120):
        raise TabellaNonValida(f"«{chiave}»: il nome è un testo da 1 a 120 caratteri.")
    t = db.scalar(select(TabellaNomi).where(TabellaNomi.chiave == chiave))
    if t is None:
        db.add(TabellaNomi(chiave=chiave, nome=(nome or SCHEMI[chiave][0]).strip(), righe=righe))
        db.flush()
        return "crea"
    nome = (nome or t.nome).strip()
    if t.nome == nome and t.righe == righe:
        return "uguale"
    t.nome, t.righe = nome, righe
    db.flush()
    return "aggiorna"


def esporta(db: Session) -> list[dict]:
    return [{"chiave": t.chiave, "nome": t.nome, "righe": t.righe}
            for t in db.scalars(select(TabellaNomi).order_by(TabellaNomi.chiave))]
