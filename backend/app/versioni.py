"""**Le versioni di una ricetta** (D671, D718; A29): una voce sale di un passo e un'altra scende, scelte da chi lavora. Una versione
è un progetto che deriva da un altro, con quanti passi ogni voce si è spostata dalla ricetta originale: due persone che fanno gli stessi
passi trovano la stessa versione.

Tempo, pezzi e requisiti seguono i passi quando si leggono (app/lavoro.py, `pezzi.con_versione`, `pezzi.requisiti_dopo`); i materiali
della base, il livello, il grado e la qualità si scrivono quando nasce. Un passo che non cambierebbe niente non si può fare: né si
migliora ciò che non c'è, né si paga con ciò che non costa. Il progetto lo scrive app/pezzi.py.
"""
from __future__ import annotations

import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, conti_lavoro as C, pezzi as PZ, qualita as QU, rules
from .models import Oggetto, Progetto, ProgettoVersione, Voce

NOMI = {"tempo": "Tempo", "materiali": "Materiali", "grado": "Grado richiesto", "requisiti": "Requisiti dell'oggetto", "qualita": "Qualità"}
# come si dice di ciò che ne esce: (meglio, peggio)
_COME = {"tempo": ("meno tempo", "più tempo"), "materiali": ("meno materiali", "più materiali"),
         "grado": ("grado più basso", "grado più alto"), "requisiti": ("requisiti più bassi", "requisiti più alti"),
         "qualita": ("qualità più alta", "qualità più bassa")}


class VersioneNonValida(PZ.PezzoNonValido):
    pass


def testo(passi: dict[str, int]) -> str:
    """«meno tempo, più materiali ×2», nell'ordine delle voci."""
    return ", ".join(_COME[v][passi[v] < 0] + (f" ×{abs(passi[v])}" if abs(passi[v]) > 1 else "") for v in PZ.VOCI_VERSIONE if passi.get(v))


def _materiali(orig: dict, pezzi: list[dict], passi: int) -> dict[str, int]:
    out: dict[str, int] = {}
    for m in (m for x in (orig, *pezzi) for m in x["materiali"]):
        out[m["nome"]] = out.get(m["nome"], 0) + PZ.quanti_con(m["quantita"], passi)
    return out


def _requisiti(db: Session, orig: dict, pezzi: list[dict], passi: int) -> dict[str, float]:
    base = db.get(Oggetto, orig["oggetto_id"]) if orig["oggetto_id"] is not None else None
    prima = {r["statistica_id"]: r["valore"] for r in orig["requisiti"]} or (PZ.requisiti_di(db, base.voce_id) if base is not None else {})
    dopo = PZ.requisiti_dopo(prima, (e for p in pezzi for e in p["effetti"]), passi)
    nomi, livello = PZ._nomi(db, dopo), _livello(db, orig, passi)
    return {**{nomi[s]: v for s, v in dopo.items()}, **({"livello": livello} if livello is not None else {})}


def _livello(db: Session, orig: dict, passi: int) -> int | None:
    base = db.get(Oggetto, orig["oggetto_id"]) if orig["oggetto_id"] is not None else None
    v = orig["livello_richiesto"] or (base.livello_richiesto if base is not None else None)
    return None if v is None else int(PZ.requisito_con(v, passi))


def _qualita(db: Session, pr: dict, verso: int) -> dict | None:
    """Il gradino accanto a quello che la ricetta dà adesso; `verso` 0 = quello."""
    scala = [q for q in QU.definizioni(db) if not q["archiviata"]]
    ora = pr["qualita_id"] or (QU.di_base(scala) or {}).get("id")
    i = next((i for i, q in enumerate(scala) if q["id"] == ora), None)
    return scala[i + verso] if i is not None and 0 <= i + verso < len(scala) else None


def _cambia(prima: dict, dopo: dict) -> str:
    return ", ".join(f"{k} {PZ.n(v)} → {PZ.n(dopo[k])}" for k, v in prima.items() if dopo[k] != v)


def _passo(db: Session, pr: dict, orig: dict, pezzi: list[dict], voce: str, verso: int) -> tuple[str | None, str | None]:
    """(che cosa cambia, perché non si può) spostando quella voce di un passo da com'è adesso."""
    ora = pr["versione"].get(voce, 0)
    if abs(ora + verso) > rules.regola("lavoro_versione_massimo"):
        return None, "è già al massimo dall'originale"
    if voce == "tempo":
        x = (C.versione("lavoro_versione_passo", verso) - 1) * 100
        return f"{'+' if x > 0 else '−'}{PZ.n(abs(round(x)))}%", None
    if voce == "grado":
        g = pr["grado_richiesto"] or 1
        if verso > 0:
            return (f"grado {g} → {g - 1}", None) if g > 1 else (None, "non chiede già nessun grado")
        return (f"grado {g} → {g + 1}", None) if g < PZ.GRADO_MAX else (None, "è già il più alto")
    if voce == "qualita":
        if PZ.raccoglie(orig, pezzi) or not any(PZ.dalla_potenza(p) for p in pezzi):
            return None, "qui la qualità non cambia niente"
        a, b = _qualita(db, pr, 0), _qualita(db, pr, verso)
        return (f"{a['nome']} → {b['nome']}", None) if a is not None and b is not None else (None, "la scala finisce qui")
    if voce == "materiali":
        cambia = _cambia(_materiali(orig, pezzi, ora), _materiali(orig, pezzi, ora + verso))
        return (cambia, None) if cambia else (None, "le quantità sono troppo piccole per cambiare" if orig["materiali"] or any(p["materiali"] for p in pezzi)
                                              else "non usa materiali")
    cambia = _cambia(_requisiti(db, orig, pezzi, ora), _requisiti(db, orig, pezzi, ora + verso))
    return (cambia, None) if cambia else (None, "l'oggetto non chiede niente che possa cambiare")


def _letto(db: Session, pr: dict) -> tuple[dict, list[dict]]:
    orig = PZ.progetti(db, [pr["origine_id"]])[0] if pr["origine_id"] is not None else pr
    return orig, PZ.pezzi(db, [x["id"] for x in pr["pezzi"]])


def scelte(db: Session, pr: dict) -> list[dict]:
    """Per ogni voce che cosa succede migliorandola o peggiorandola di un passo, e perché non si può."""
    orig, pezzi = _letto(db, pr)
    out = []
    for v in PZ.VOCI_VERSIONE:
        (su, no_su), (giu, no_giu) = (_passo(db, pr, orig, pezzi, v, x) for x in (1, -1))
        out.append({"voce": v, "nome": NOMI[v], "passi": pr["versione"].get(v, 0), "migliora": su, "non_migliora": no_su, "peggiora": giu,
                    "non_peggiora": no_giu})
    return out


def _uguale(db: Session, origine_id: int, passi: dict[str, int]) -> int | None:
    """La versione con quegli stessi passi, se qualcuno l'ha già trovata."""
    per: dict[int, dict[str, int]] = {}
    for r in db.scalars(select(ProgettoVersione)):
        per.setdefault(r.progetto_id, {})[r.voce] = r.passi
    return next((i for i in sorted(per) if per[i] == passi and db.get(Voce, i).stato != "archiviata"
                 and PZ.origine(db, db.get(Progetto, i)) == origine_id), None)


def trova_o_crea(db: Session, progetto_id: int, migliora: str, peggiora: str, *, utente: int | None = None) -> int:
    """Il progetto di quella versione: uno solo per gli stessi passi."""
    pr = next(iter(PZ.progetti(db, [progetto_id])), None)
    if pr is None:
        raise VersioneNonValida("Progetto non trovato.")
    if migliora not in PZ.VOCI_VERSIONE or peggiora not in PZ.VOCI_VERSIONE:
        raise VersioneNonValida(f"Che cosa migliora e che cosa peggiora: uno fra {', '.join(PZ.VOCI_VERSIONE)}.")
    if migliora == peggiora:
        raise VersioneNonValida("Una versione migliora una cosa e ne peggiora un'altra (D671).")
    orig, pezzi = _letto(db, pr)
    for voce, verso in ((migliora, 1), (peggiora, -1)):
        perche = _passo(db, pr, orig, pezzi, voce, verso)[1]
        if perche is not None:
            raise VersioneNonValida(f"{NOMI[voce]}: {perche}.")
    passi = {**pr["versione"]}
    passi[migliora], passi[peggiora] = passi.get(migliora, 0) + 1, passi.get(peggiora, 0) - 1
    passi = {k: v for k, v in passi.items() if v}
    if not passi:
        raise VersioneNonValida(f"Così torna la ricetta di partenza, «{orig['nome']}».")
    if (gia := _uguale(db, orig["id"], passi)) is not None:
        return gia
    grado, qual = pr["grado_richiesto"], pr["qualita_id"]
    for voce, verso in ((migliora, 1), (peggiora, -1)):
        if voce == "grado":
            grado = (grado or 1) - verso
        elif voce == "qualita":
            qual = _qualita(db, pr, verso)["id"]
    r = PZ.crea_versione(
        db, db.get(Progetto, progetto_id), _nome(db, f"{orig['nome']} ({testo(passi)})"), passi, creata_da=utente,
        oggetto_id=orig["oggetto_id"], categoria_id=orig["categoria_id"], quanti=orig["quanti"], pezzi=[x["id"] for x in orig["pezzi"]],
        livello_richiesto=_livello(db, orig, passi["requisiti"]) if "requisiti" in passi else orig["livello_richiesto"],
        requisiti=[{k: x[k] for k in ("statistica_id", "valore")} for x in orig["requisiti"]],
        materiali=[{"oggetto_id": m["oggetto_id"], "quantita": PZ.quanti_con(m["quantita"], passi.get("materiali", 0))} for m in orig["materiali"]],
        grado_richiesto=grado, classe_id=pr["classe_id"], qualita_id=qual)
    return r.voce_id


def _nome(db: Session, nome: str) -> str:
    n, i = nome, 2
    while catalogo.trova(db, "progetto", n) is not None:
        n, i = f"{nome} {i}", i + 1
    return n


def abbastanza(db: Session, qualita_id: int | None, voluta_id: int) -> bool:
    """La qualità uscita a mano arriva a quella che la versione darà col bottone (D671)."""
    posto = {q["id"]: q["ordine"] for q in QU.definizioni(db)}
    return qualita_id is not None and posto.get(qualita_id, -math.inf) >= posto.get(voluta_id, math.inf)
