"""**Le voci del guadagno** (D610, D632; tappa 7 del motore economico, D613): voci del catalogo di tipo `voce_guadagno`,
ognuna con una formula come dato (D412) e un periodo. Nessuna voce è speciale (D112): le tre del seme (il guadagno del
mercante, l'utile di bottega, il reddito) sono contenuti come le altre.

- **La formula** è un albero di app/derivate.py sulle grandezze del registro (`GRANDEZZE`), indicate come
  parametri: `{"somma": [{"parametro": "incassato"}, {"per": [-1, {"parametro": "costo_venduto"}]}]}`. Statistiche, flag e
  divisori della scheda non ci sono: una voce legge solo il registro. Vuota = non definita (D6).
- **Il periodo** è in secondi di tempo di gioco (D15), contati all'indietro dal presente di chi si legge (D561); vuoto =
  da sempre.

Quanto vale una voce per un portatore lo dice app/lettura_guadagno.py, che sta sopra e legge il registro. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math
from fractions import Fraction
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo, derivate, memo
from .models import Voce, VoceGuadagno

TIPO = "voce_guadagno"
DESCRIZIONE_MAX = 4000
PERIODO_MAX = 10 ** 12
_VIETATI = ("stat", "se_flag", "divisore_magico")
_MANCA = object()
# Le grandezze che si leggono dal registro (app/guadagno.py le somma): grammatica del motore, un elenco solo
INCASSATO, COSTO_VENDUTO, SPESO, RICEVUTO, PAGATO = (
    "incassato", "costo_venduto", "speso", "ricevuto", "pagato")
GRANDEZZE: dict[str, str] = {
    INCASSATO: "Incassato vendendo",
    COSTO_VENDUTO: "Costo di ciò che ha venduto",
    SPESO: "Speso comprando",
    RICEVUTO: "Ricevuto senza dare oggetti",
    PAGATO: "Pagato senza ricevere oggetti",
}


class VoceGuadagnoNonValida(ValueError):
    pass


# ---------------------------------------------------------------- la formula

def _figli(n: Any):
    if isinstance(n, dict):
        yield n
        for v in n.values():
            for x in v if isinstance(v, list) else [v]:
                yield from _figli(x)


def valida(formula: Any) -> None:
    """Controlla una formula prima di salvarla; vuota va bene (non definita)."""
    if formula is None:
        return
    try:
        derivate.valida(formula, GRANDEZZE)
    except derivate.FormulaNonValida as ex:
        raise VoceGuadagnoNonValida(str(ex).replace("fra quelli della derivata", "fra le grandezze del registro")) from None
    if any(k in n for n in _figli(formula) for k in _VIETATI):
        raise VoceGuadagnoNonValida("Una voce del guadagno legge solo il registro: niente statistiche né flag.")


def usa(formula: Any) -> list[str]:
    """Le grandezze che la formula legge, nel loro ordine."""
    lette = {n["parametro"] for n in _figli(formula) if "parametro" in n}
    return [g for g in GRANDEZZE if g in lette]


def _numero(v: Any) -> float:
    return float(v) if isinstance(v, (int, float, Fraction)) and math.isfinite(v) else 0.0


def calcola(formula: Any, somme: dict[str, Fraction]) -> float | None:
    """Quanto vale la formula con quelle grandezze; vuoto se non è definita."""
    if formula is None:
        return None
    lettore = derivate.Lettore(None, {}, {g: float(v) for g, v in somme.items()}, ha_flag=lambda c, f: False,
                               codice=lambda c, r: "", divisore_magico=lambda c, x: 1.0, f=str, num=_numero)
    return round(_numero(derivate.valuta(formula, lettore)), 6)


def _n(x: float) -> str:
    return f"{x:g}".replace(".", ",").replace("-", "−")


def pesi(formula: Any) -> dict[str, float] | None:
    """La formula come un peso per ogni grandezza («incassato − costo del venduto» = 1 e −1), se è fatta solo così; vuoto
    altrimenti. È la forma che l'editor scrive; le altre si leggono e si importano."""
    out: dict[str, float] = {}
    for t in formula["somma"] if isinstance(formula, dict) and "somma" in formula else [formula]:
        peso = 1.0
        if isinstance(t, dict) and "per" in t:
            a, t = t["per"]
            if not isinstance(a, (int, float)):
                return None
            peso = float(a)
        if not isinstance(t, dict) or "parametro" not in t or t["parametro"] in out:
            return None
        out[t["parametro"]] = peso
    return out


def da_pesi(p: dict[str, float]) -> dict | None:
    """La formula da un peso per grandezza; vuota se nessuna pesa."""
    termini = [{"parametro": g} if p[g] == 1 else {"per": [p[g], {"parametro": g}]} for g in GRANDEZZE if p.get(g)]
    return {"somma": termini} if termini else None


def testo(formula: Any) -> str:
    """La formula da leggere, con i nomi delle grandezze."""
    if formula is None:
        return ""
    p = pesi(formula)
    if p is None:
        return _testo(formula)
    out = ""
    for g, peso in p.items():
        pezzo = ("" if abs(peso) == 1 else f"{_n(abs(peso))} × ") + GRANDEZZE[g]
        out += (" − " if peso < 0 else " + ") + pezzo if out else ("− " if peso < 0 else "") + pezzo
    return out


def _testo(n: Any) -> str:
    if isinstance(n, (int, float)):
        return _n(n)
    if "parametro" in n:
        return GRANDEZZE.get(n["parametro"], n["parametro"])
    if "somma" in n:
        return "(" + " + ".join(_testo(x) for x in n["somma"]) + ")"
    if "per" in n:
        return " × ".join(_testo(x) for x in n["per"])
    if "giu" in n:
        return f"⌊{_testo(n['giu'])}⌋"
    altrimenti = _testo(n["altrimenti"]) if n.get("altrimenti") is not None else "0"
    return f"se {_testo(n['se'])} {'> 0' if n.get('positivo') else '≠ 0'}: {_testo(n['allora'])}, altrimenti {altrimenti}"


# ---------------------------------------------------------------- il catalogo

def definizioni(db: Session) -> list[dict]:
    """Le voci del guadagno, archiviate comprese, nel loro ordine."""
    return memo.di_catalogo(db, "voci_guadagno.definizioni", lambda: [
        {"id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "", "formula": r.formula,
         "formula_testo": testo(r.formula), "pesi": pesi(r.formula) if r.formula is not None else {},
         "periodo_s": r.periodo_s, "abbozzo": r.voce.stato == "abbozzo", "archiviata": r.voce.stato == "archiviata"}
        for r in db.scalars(select(VoceGuadagno).order_by(VoceGuadagno.ordine, VoceGuadagno.voce_id))])


def per_editor(db: Session) -> dict[int, dict]:
    """{id: {nome, desc}} delle voci che una formula può indicare."""
    return {d["id"]: {"nome": d["nome"], **({"desc": d["formula_testo"]} if d["formula_testo"] else {})}
            for d in definizioni(db) if not d["archiviata"]}


def _periodo(v: Any) -> int | None:
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= PERIODO_MAX:
        raise VoceGuadagnoNonValida("Il periodo è un numero di secondi di tempo di gioco, almeno 1; vuoto = da sempre.")
    return v


def _descrizione(t: str | None) -> str | None:
    t = str(t or "").strip()
    if len(t) > DESCRIZIONE_MAX:
        raise VoceGuadagnoNonValida(f"Descrizione: massimo {DESCRIZIONE_MAX} caratteri.")
    return t or None


def _formula(formula: Any, p: Any) -> Any:
    """La formula da scrivere: quella data, oppure quella dei pesi."""
    if p is not _MANCA and p is not None:
        fuori = [g for g in p if g not in GRANDEZZE]
        if fuori:
            raise VoceGuadagnoNonValida(f"«{fuori[0]}» non è una grandezza del registro ({', '.join(GRANDEZZE)}).")
        formula = da_pesi(p)
    valida(formula)
    return formula


def crea(db: Session, nome: str, *, descrizione: str | None = None, formula: Any = None, pesi: Any = _MANCA,
         periodo_s: int | None = None, creata_da: int | None = None) -> Voce:
    """Una voce nuova, in coda all'elenco. Senza formula nasce abbozzo: non è definita (D6)."""
    f, periodo = _formula(formula, pesi), _periodo(periodo_s)
    try:
        v = catalogo.crea(db, TIPO, nome, descrizione=_descrizione(descrizione), creata_da=creata_da,
                          stato="definita" if f is not None else "abbozzo")
    except catalogo.VoceNonValida as ex:
        raise VoceGuadagnoNonValida(str(ex)) from None
    ultimo = db.scalar(select(func.max(VoceGuadagno.ordine)))
    db.add(VoceGuadagno(voce_id=v.id, formula=f, periodo_s=periodo, ordine=0 if ultimo is None else ultimo + 1))
    db.flush()
    return v


def modifica(db: Session, voce_id: int, *, nome=_MANCA, descrizione=_MANCA, formula=_MANCA, pesi=_MANCA,
             periodo_s=_MANCA, archiviata: bool | None = None, sposta: int | None = None) -> Voce:
    """Cambia ciò che è indicato. Chi la indica per id la segue: il valore cambia per tutti, da subito."""
    r = db.get(VoceGuadagno, voce_id)
    if r is None:
        raise VoceGuadagnoNonValida("Voce non trovata.")
    v = r.voce
    if nome is not _MANCA and nome is not None:
        try:
            catalogo.rinomina(db, v, nome)
        except catalogo.VoceNonValida as ex:
            raise VoceGuadagnoNonValida(str(ex)) from None
    if descrizione is not _MANCA:
        catalogo.descrivi(db, v, _descrizione(descrizione))
    if formula is not _MANCA or pesi is not _MANCA:
        r.formula = _formula(None if formula is _MANCA else formula, pesi)
    if periodo_s is not _MANCA:
        r.periodo_s = _periodo(periodo_s)
    if archiviata is not None and archiviata != (v.stato == "archiviata"):
        catalogo.imposta_stato(db, v, archiviata)
    elif archiviata is None and r.formula is not None and v.stato == "abbozzo":
        catalogo.definisci(db, v)
    if sposta:
        righe = list(db.scalars(select(VoceGuadagno).order_by(VoceGuadagno.ordine, VoceGuadagno.voce_id)))
        i = next(k for k, x in enumerate(righe) if x.voce_id == v.id)
        j = i + sposta
        if 0 <= j < len(righe):
            righe[i], righe[j] = righe[j], righe[i]
        for k, x in enumerate(righe):
            x.ordine = k
    db.flush()
    return v
