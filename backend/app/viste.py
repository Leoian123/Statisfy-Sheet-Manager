"""**Che cosa si vedeva allora** (D588, D588-T): la vista di ogni PG, fissata nello scontro quando una riga nasce.

Il registro di uno scontro è uno solo, ma ogni PG l'ha letto a modo suo, e ciò che vede cambia (un'analisi, una
rivelazione, un nascosto scoperto). Una capacità nuova vale da allora in poi: la riga di prima resta com'era.

- Lo stato porta `viste` = {"ora": numero, "tratti": {numero: {id del PG: foto}}}. La **foto** (`foto`) è la vista del
  motore (gradi, partenza, istanze, fasce della vita) più i nomi dei PNG che quel PG conosce e chi non sa che c'è.
- Ogni riga nata nel salvataggio prende il numero del tratto (`vt`, `segna`). Se nessuna vista è cambiata il tratto è
  quello di prima; un tratto che nessuna riga usa più si toglie.
- Sta nello stato, quindi «Annulla» la riporta indietro con l'azione (D270).
- A scontro aperto i combattenti si vedono con la visione di adesso, e solo il registro con quella di allora; a
  scontro chiuso tutto si legge con l'ultima foto (`ultima`).

Foto di chi combatte e di chi è al tavolo (D423). Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Any, Callable

from sqlalchemy.orm import Session

from . import engine as E
from . import png_nomi, sessioni, status, visione
from . import portatore as PT
from . import status_istanze as SI
from .models import Character, Npc

CHIAVE, TRATTO = "viste", "vt"


def pg_in_campo(state: dict) -> dict[str, int]:
    """{id del combattente: id del PG}."""
    out = {}
    for cid, c in (state.get("combattenti") or {}).items():
        rif = str(c.get("rif") or "")
        if rif.startswith("pg:") and rif[3:].isdigit():
            out[cid] = int(rif[3:])
    return out


def propri(state: dict, cid: str) -> list[str]:
    """Il combattente, i suoi pet (D348) e le sue evocazioni (D354: li vede interi chi guarda con lui)."""
    cs = state.get("combattenti") or {}
    return [cid] + [k for k, c in cs.items()
                    if c.get("padrone") == cid or (c.get("evocazione") or {}).get("fonte") == cid]


def foto(db: Session, state: dict, oss: Any, suoi=()) -> dict:
    """Ciò che `oss` vede adesso dei combattenti, da tenere."""
    nomi = png_nomi.Nomi(db, oss)
    v = visione.vista_scontro(db, state, oss, set(suoi), nomi.lettore)
    noti, ignoti = {}, []
    for cid, cb in (state.get("combattenti") or {}).items():
        p = SI.portatore(db, status.portatore_di(cb))
        if p is None or cid in suoi:
            continue
        if isinstance(p, Npc):  # D590: la personalità che si ha davanti, e quelle viste prima nello stesso scontro
            p = PT.visto(db, cb, p)
            noti[str(p.id)] = nomi(p)
            for x in (db.get(Npc, i) for i in cb.get("volti") or ()):
                if x is not None:
                    noti[str(x.id)] = nomi(x)
        if nomi.lettore.grado(p) < visione.ESISTE:
            ignoti.append(cid)
    return {"gradi": v.gradi, "partenza": v.partenza, "istanze": {str(k): g for k, g in v.istanze.items()},
            "fasce": v.soglia_grave if isinstance(v.soglia_grave, (int, float)) else [list(x) for x in v.soglia_grave],
            "nomi": noti, "ignoti": ignoti}


def vista(f: dict) -> E.Vista:
    """La foto come la usa il motore."""
    return E.Vista(f["gradi"], f["partenza"], {int(k): g for k, g in f["istanze"].items()}, f["fasce"])


def nomi(f: dict) -> dict[int, str]:
    """{id del PNG: il nome che il PG conosceva} (per `png_nomi.Nomi(fissi=…)`)."""
    return {int(k): n for k, n in f["nomi"].items()}


def segna(db: Session, state: dict) -> None:
    """Le righe nuove del registro prendono la vista di adesso. Da chiamare prima di salvare lo stato."""
    v = state.setdefault(CHIAVE, {"ora": 0, "tratti": {}})
    in_campo = {pid: cid for cid, pid in pg_in_campo(state).items()}
    # tenuti finché si contano le foto: la sessione li rilegge dal DB se nessuno li usa
    portatori = [SI.portatore(db, status.portatore_di(c)) for c in (state.get("combattenti") or {}).values()]
    adesso = {}
    for pid in sorted(set(in_campo) | set(sessioni.presenza(db) or [])):
        pg = db.get(Character, pid)
        if pg is not None:
            adesso[str(pid)] = foto(db, state, pg, propri(state, in_campo[pid]) if pid in in_campo else ())
    del portatori
    if v["tratti"].get(str(v["ora"])) != adesso:
        v["ora"] += 1
        v["tratti"][str(v["ora"])] = adesso
    righe = state.get("registro") or []
    for r in righe:
        r.setdefault(TRATTO, v["ora"])
    usati = {r[TRATTO] for r in righe} | {v["ora"]}
    v["tratti"] = {k: t for k, t in v["tratti"].items() if int(k) in usati}


def ultima(state: dict, pg_id: int | None) -> dict | None:
    """L'ultima foto di un PG; None se lo scontro non ne ha (uno di prima di D588, uno spettatore)."""
    v = state.get(CHIAVE) or {}
    return (v.get("tratti") or {}).get(str(v.get("ora")), {}).get(str(pg_id))


def registro(state: dict, pg_id: int | None, adesso: E.Vista | None,
             con_nomi: Callable[[list[dict], dict[int, str] | None], list[dict]]) -> list[dict]:
    """**Il registro come il PG l'ha letto**: ogni riga con la foto del suo tratto. Una riga nata prima che il PG
    arrivasse si legge con la sua prima foto; senza foto, con la vista di adesso. `con_nomi(righe, nomi)` mette i nomi
    dei PNG (None = quelli di adesso)."""
    tratti = (state.get(CHIAVE) or {}).get("tratti") or {}
    sue = sorted((int(k), t[str(pg_id)]) for k, t in tratti.items() if str(pg_id) in t)
    out: list[dict] = []
    gruppo: list[dict] = []
    corrente: dict | None = None

    def chiudi() -> None:
        if gruppo:
            righe = E.righe(gruppo, False, vista(corrente) if corrente else adesso)
            out.extend(con_nomi(righe, nomi(corrente) if corrente else None))
            gruppo.clear()
    for r in state.get("registro") or []:
        n = r.get(TRATTO)
        f = next((x for k, x in sue if k >= n), None) if n is not None else None
        if f is not corrente:
            chiudi()
            corrente = f
        gruppo.append(r)
    chiudi()
    return out
