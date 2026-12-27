"""**Che cosa porta un materiale all'oggetto in cui finisce** (D677, D705): righe con il segno, scritte dal Master. È il solo modulo
che scrive `materiale_riga`.

Due letture, da non confondere (D705):
- **il programma le applica sempre**, quando il pezzo riesce, qualunque cosa sappia chi lavora (`applica`);
- **chi gioca le legge solo dopo esserci riuscito** con quel materiale: lo dice `conoscenza.materiale_id`, e il Master le vede
  sempre. Prima di allora nessun conto mostrato a chi gioca le usa, nemmeno la difficoltà: quella guarda al progetto.

Nessuna funzione fa `commit`.
"""
from __future__ import annotations

import math
from typing import Any, Iterable

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import oggetti, rules
from .models import _RIGHE_MATERIALE, MaterialeRiga, Oggetto, Statistica, Voce

COSE: tuple[str, ...] = _RIGHE_MATERIALE
# i nomi che il client mostra (app/vocabolari.py)
NOMI_COSE = {"danno": "Danno base", "durabilita": "Durabilità", "requisito": "Requisito", "statistica": "Statistica",
             "valore": "Valore", "valore_percento": "Valore, in %"}
CON_STATISTICA = ("requisito", "statistica")
RIGHE_MAX = 30
NUMERO_MAX = 1_000_000_000


class MaterialeNonValido(oggetti.OggettoNonValido):
    pass


def _con_segno(v: float) -> str:
    return f"{'−' if v < 0 else '+'}{rules.clean(round(abs(v), 2))}".replace(".", ",")


def testo(r: dict) -> str:
    v = _con_segno(r["valore"])
    return {"danno": f"Danno {v}", "durabilita": f"Durabilità {v}", "requisito": f"{r['nome']} richiesta {v}",
            "statistica": f"{r['nome']} {v}", "valore": f"Valore {v}", "valore_percento": f"Valore {v}%"}[r["cosa"]]


def di(db: Session, oggetto_ids: Iterable[int]) -> dict[int, list[dict]]:
    """{materiale: [{cosa, statistica_id, nome, valore, testo}]}; chi non ha righe non compare."""
    out: dict[int, list[dict]] = {}
    ids = set(oggetto_ids)
    if not ids:
        return out
    q = (select(MaterialeRiga, Voce.nome).outerjoin(Voce, Voce.id == MaterialeRiga.statistica_id)
         .where(MaterialeRiga.oggetto_id.in_(ids)).order_by(MaterialeRiga.id))
    for r, nome in db.execute(q):
        x = {"cosa": r.cosa, "statistica_id": r.statistica_id, "nome": nome or "", "valore": r.valore}
        out.setdefault(r.oggetto_id, []).append({**x, "testo": testo(x)})
    return out


def usati(db: Session, materiali: Iterable[dict], quanti: int) -> list[dict]:
    """Ciò che portano i materiali usati, {oggetto_id, nome, quantita, righe}: solo quelli che portano qualcosa. `quantita` = quanto
    ne finisce **in ogni copia**, se dal lavoro ne escono `quanti`."""
    conto: dict[int, dict] = {}
    for m in materiali:
        x = conto.setdefault(m["oggetto_id"], {"oggetto_id": m["oggetto_id"], "nome": m["nome"], "quantita": 0})
        x["quantita"] += m["quantita"]
    righe = di(db, conto)
    return [{**x, "quantita": x["quantita"] / quanti, "righe": righe[i]} for i, x in conto.items() if i in righe]


def applica(usati_: list[dict], campi: dict[str, Any], stat: dict[int, float], base: Oggetto, valore: float | None) -> None:
    """Somma le righe ai numeri dell'oggetto, una volta per ogni unità usata, dopo quelli dei pezzi. Un numero che l'oggetto non ha
    resta non detto (D6): una borsa con una fibbia di ferro non diventa un'arma. Danno e valore non vanno sotto zero, la durabilità
    e un requisito che c'è non scendono sotto 1 (D700); solo un aumento fa nascere un requisito nuovo. `valore` = quanto vale
    l'oggetto senza i materiali."""
    somma: dict[tuple[str, int | None], float] = {}
    for u in usati_:
        for r in u["righe"]:
            k = (r["cosa"], r["statistica_id"])
            somma[k] = somma.get(k, 0.0) + r["valore"] * u["quantita"]
    req = {r["statistica_id"]: r["valore"] for r in campi["requisiti"]}
    for (cosa, sid), v in somma.items():
        if cosa == "statistica":
            stat[sid] = round(stat.get(sid, 0) + v, 1)
        elif cosa == "requisito" and (sid in req or v > 0):
            req[sid] = max(1.0, float(round(req.get(sid, 0) + v)))
    campi["requisiti"] = [{"statistica_id": s, "valore": v} for s, v in sorted(req.items())]
    if ("danno", None) in somma and (d := campi.get("danno_base", base.danno_base)) is not None:
        campi["danno_base"] = max(0.0, round(d + somma["danno", None], 1))
    if ("durabilita", None) in somma and (d := campi.get("durabilita_max", base.durabilita_max)) is not None:
        campi["durabilita_max"] = max(1, round(d + somma["durabilita", None]))
    piu, volte = somma.get(("valore", None), 0.0), somma.get(("valore_percento", None), 0.0)
    if (piu or volte) and valore is not None:
        campi["valore"] = max(0.0, round((valore + piu) * (1 + volte / 100), 2))


# ---------------------------------------------------------------- l'editor del Master

def _oggetto(db: Session, oggetto_id: int) -> Oggetto:
    o = db.get(Oggetto, oggetto_id)
    if o is None:
        raise MaterialeNonValido("Oggetto non trovato.")
    return o


def per_editor(db: Session, oggetto_id: int) -> dict:
    o = _oggetto(db, oggetto_id)
    return {"oggetto_id": o.voce_id, "righe": di(db, [o.voce_id]).get(o.voce_id, [])}


def imposta(db: Session, oggetto_id: int, righe: Iterable[dict]) -> None:
    """Scrive tutte le righe. Un'opera già nata tiene i numeri con cui è nata (D263)."""
    o, righe, visti, nuove = _oggetto(db, oggetto_id), list(righe), set(), []
    if len(righe) > RIGHE_MAX:
        raise MaterialeNonValido(f"Che cosa porta: al massimo {RIGHE_MAX} righe.")
    for r in righe:
        cosa, sid, v = r.get("cosa"), r.get("statistica_id"), r.get("valore")
        if cosa not in COSE:
            raise MaterialeNonValido(f"Che cosa porta: uno fra {', '.join(COSE)}.")
        if cosa not in CON_STATISTICA:
            sid = None
        elif sid is None or db.get(Statistica, sid) is None:
            raise MaterialeNonValido(f"{NOMI_COSE[cosa]}: scegli la statistica.")
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v == 0 or abs(v) > NUMERO_MAX:
            raise MaterialeNonValido(f"{NOMI_COSE[cosa]}: un numero diverso da zero, con il segno meno se toglie.")
        if (cosa, sid) in visti:
            raise MaterialeNonValido("Che cosa porta: la stessa cosa c'è due volte.")
        visti.add((cosa, sid))
        nuove.append(MaterialeRiga(oggetto_id=o.voce_id, cosa=cosa, statistica_id=sid, valore=float(v)))
    db.execute(delete(MaterialeRiga).where(MaterialeRiga.oggetto_id == o.voce_id))
    db.add_all(nuove)
    db.flush()
