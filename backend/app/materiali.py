"""**Che cosa porta un materiale all'oggetto in cui finisce** (D677, D705): righe con il segno, scritte dal Master. È il solo modulo
che scrive `materiale_riga`.

Due letture, da non confondere (D705):
- **il programma le applica sempre**, quando il pezzo riesce, qualunque cosa sappia chi lavora (`applica`);
- **chi gioca le legge solo dopo esserci riuscito** con quel materiale: lo dice `conoscenza.materiale_id`, e il Master le vede
  sempre. Prima di allora nessun conto mostrato a chi gioca le usa, nemmeno la difficoltà: quella guarda al progetto.

**Le righe a parte** (D724) non si leggono con le altre, e a chi gioca nessuno dice che ce ne sono:
- quella con un «solo se» (nello stesso pezzo c'è un altro materiale; chi lo fa ha un certo grado) conta una volta per pezzo, e la
  legge chi l'ha vista scattare in un proprio lavoro;
- quella che passa un effetto (`effetto`: un'abilità e il suo grado) finisce in `opera_passa` e la risolve il motore quando
  l'oggetto si usa. Riuscire non la fa leggere: il Master la vede alla conferma, chi gioca la sa solo se gliela dicono.

Nessuna funzione fa `commit`.
"""
from __future__ import annotations

import math
from typing import Any, Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from . import oggetti, rules
from .models import _RIGHE_MATERIALE, Abilita, MaterialeRiga, Oggetto, OperaPassa, Statistica, Voce

COSE: tuple[str, ...] = _RIGHE_MATERIALE
# i nomi che il client mostra (app/vocabolari.py)
NOMI_COSE = {"danno": "Danno base", "durabilita": "Durabilità", "requisito": "Requisito", "statistica": "Statistica",
             "valore": "Valore", "valore_percento": "Valore, in %", "effetto": "Effetto su chi lo usa"}
CON_STATISTICA = ("requisito", "statistica")
EFFETTO = "effetto"
# un miracolo no: la sua potenza viene dalla Fede di chi lo chiede, che un ingrediente non ha
TIPI_EFFETTO = tuple(t for t in oggetti.TIPI_USO if t != "miracolo")
AL_LANCIO = "al_lancio"  # l'evento di un effetto che scatta subito (mech.EVENTS)
Gruppo = tuple[Iterable[dict], int | None]  # i materiali di un pezzo, e il grado di chi lo fa
RIGHE_MAX = 30
NUMERO_MAX = 1_000_000_000


class MaterialeNonValido(oggetti.OggettoNonValido):
    pass


def _con_segno(v: float) -> str:
    return f"{'−' if v < 0 else '+'}{rules.clean(round(abs(v), 2))}".replace(".", ",")


def _grado(n: float) -> str:
    n = int(n)
    return rules.ROMAN[n] if 1 <= n < len(rules.ROMAN) else str(n)


def testo(r: dict) -> str:
    """La riga come si legge, con il suo «solo se» davanti."""
    se = ", ".join(x for x in (f"con «{r['con_nome']}»" if r["con_materiale_id"] is not None else "",
                               f"dal grado {_grado(r['abilita_minimo'])}" if r["abilita_minimo"] is not None else "") if x)
    if r["cosa"] == EFFETTO:
        return (f"{se[0].upper()}{se[1:]}: " if se else "") + f"«{r['nome']}» {_grado(r['valore'])} a chi lo usa"
    return f"{se[0].upper()}{se[1:]}: {_quanto(r)}, una volta" if se else _quanto(r)


def _quanto(r: dict) -> str:
    v = _con_segno(r["valore"])
    return {"danno": f"Danno {v}", "durabilita": f"Durabilità {v}", "requisito": f"{r['nome']} richiesta {v}",
            "statistica": f"{r['nome']} {v}", "valore": f"Valore {v}", "valore_percento": f"Valore {v}%"}[r["cosa"]]


def di(db: Session, oggetto_ids: Iterable[int]) -> dict[int, list[dict]]:
    """{materiale: [{id, cosa, statistica_id, abilita_id, nome (della statistica o dell'abilità), valore, con_materiale_id, con_nome,
    abilita_minimo, a_parte, testo}]}; chi non ha righe non compare. `a_parte` = non si legge con le altre (D724)."""
    out: dict[int, list[dict]] = {}
    ids = set(oggetto_ids)
    if not ids:
        return out
    con = aliased(Voce)
    q = (select(MaterialeRiga, Voce.nome, con.nome)
         .outerjoin(Voce, Voce.id == func.coalesce(MaterialeRiga.statistica_id, MaterialeRiga.abilita_id))
         .outerjoin(con, con.id == MaterialeRiga.con_materiale_id)
         .where(MaterialeRiga.oggetto_id.in_(ids)).order_by(MaterialeRiga.id))
    for r, nome, con_nome in db.execute(q):
        x = {"id": r.id, "cosa": r.cosa, "statistica_id": r.statistica_id, "abilita_id": r.abilita_id, "nome": nome or "",
             "valore": r.valore, "con_materiale_id": r.con_materiale_id, "con_nome": con_nome, "abilita_minimo": r.abilita_minimo}
        x["solo_se"] = r.con_materiale_id is not None or r.abilita_minimo is not None
        out.setdefault(r.oggetto_id, []).append({**x, "a_parte": x["solo_se"] or r.cosa == EFFETTO, "testo": testo(x)})
    return out


def lette(righe: Iterable[dict], a_parte: Iterable[int]) -> list[dict]:
    """Le righe che legge chi conosce il materiale e, di quelle a parte, solo `a_parte`."""
    a_parte = set(a_parte)
    return [r for r in righe if not r["a_parte"] or r["id"] in a_parte]


def scattano(righe: Iterable[dict], insieme: set[int], grado: int | None) -> list[dict]:
    """Le righe che valgono in un pezzo: `insieme` = i materiali che ci sono dentro, `grado` = quello di chi lo fa nell'abilità del
    pezzo (vuoto = non ce n'è una: la base dell'oggetto)."""
    return [r for r in righe if (r["con_materiale_id"] is None or r["con_materiale_id"] in insieme)
            and (r["abilita_minimo"] is None or (grado or 0) >= r["abilita_minimo"])]


def usati(db: Session, gruppi: Iterable[Gruppo], quanti: int, sa: dict[int, set[int]] | None = None) -> list[dict]:
    """Ciò che portano i materiali usati, {oggetto_id, nome, quantita, righe}: solo quelli che portano qualcosa. `gruppi` = i
    materiali della base e quelli di ogni pezzo, ognuno con il grado di chi lo fa: un «solo se» si guarda dentro il suo gruppo.
    `quantita` = quanto ne finisce **in ogni copia**, se dal lavoro ne escono `quanti`; `volte`, di ogni riga, quante volte conta.
    `sa` = la lettura di chi gioca: {materiale: le righe a parte che conosce}, e gli altri materiali non ci sono."""
    gruppi = [(list(mm), grado) for mm, grado in gruppi]
    tutte = di(db, {m["oggetto_id"] for mm, _ in gruppi for m in mm if sa is None or m["oggetto_id"] in sa})
    out: dict[int, dict] = {}
    for mm, grado in gruppi:
        insieme = {m["oggetto_id"] for m in mm}
        for m in mm:
            i = m["oggetto_id"]
            if i not in tutte:
                continue
            x = out.setdefault(i, {"oggetto_id": i, "nome": m["nome"], "quantita": 0, "righe": {}})
            x["quantita"] += m["quantita"] / quanti
            for r in scattano(tutte[i] if sa is None else lette(tutte[i], sa[i]), insieme, grado):
                x["righe"].setdefault(r["id"], {**r, "volte": 0})["volte"] += (1 if r["solo_se"] else m["quantita"]) / quanti
    return [{**x, "righe": list(x["righe"].values())} for x in out.values() if x["righe"]]


def applica(usati_: list[dict], campi: dict[str, Any], stat: dict[int, float], base: Oggetto, valore: float | None) -> None:
    """Somma le righe ai numeri dell'oggetto, una volta per ogni unità usata (o per ogni pezzo, D724), dopo quelli dei pezzi. Un numero che l'oggetto non ha
    resta non detto (D6): una borsa con una fibbia di ferro non diventa un'arma. Danno e valore non vanno sotto zero, la durabilità
    e un requisito che c'è non scendono sotto 1 (D700); solo un aumento fa nascere un requisito nuovo. `valore` = quanto vale
    l'oggetto senza i materiali."""
    somma: dict[tuple[str, int | None], float] = {}
    for u in usati_:
        for r in u["righe"]:
            k = (r["cosa"], r["statistica_id"])
            somma[k] = somma.get(k, 0.0) + r["valore"] * r["volte"]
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


def passa(db: Session, o: Oggetto, usati_: list[dict]) -> None:
    """D724: gli effetti dei materiali restano nell'opera, per chi il suo uso raggiungerà. Lo stesso effetto più volte non si somma:
    resta al grado più alto."""
    for r in (r for u in usati_ for r in u["righe"] if r["cosa"] == EFFETTO):
        c_e = db.get(OperaPassa, (o.voce_id, r["abilita_id"]))
        if c_e is None:
            db.add(OperaPassa(oggetto_id=o.voce_id, abilita_id=r["abilita_id"], grado=int(r["valore"])))
            db.flush()
        else:
            c_e.grado = max(c_e.grado, int(r["valore"]))
    db.flush()


def togli_effetto(db: Session, oggetto_id: int, abilita_id: int) -> None:
    """Il Master toglie da un'opera un effetto venuto dai materiali."""
    r = db.get(OperaPassa, (oggetto_id, abilita_id))
    if r is None:
        raise MaterialeNonValido("Effetto non trovato.")
    db.delete(r)
    db.flush()


# ---------------------------------------------------------------- l'editor del Master

def _oggetto(db: Session, oggetto_id: int) -> Oggetto:
    o = db.get(Oggetto, oggetto_id)
    if o is None:
        raise MaterialeNonValido("Oggetto non trovato.")
    return o


_INTERNI = ("id", "solo_se", "a_parte")


def per_editor(db: Session, oggetto_id: int) -> dict:
    o = _oggetto(db, oggetto_id)
    passano = db.execute(select(OperaPassa.abilita_id, Voce.nome, OperaPassa.grado).join(Voce, Voce.id == OperaPassa.abilita_id)
                         .where(OperaPassa.oggetto_id == o.voce_id).order_by(Voce.nome)).all()
    return {"oggetto_id": o.voce_id, "righe": [{k: v for k, v in r.items() if k not in _INTERNI} for r in di(db, [o.voce_id]).get(o.voce_id, [])],
            "passa": [{"abilita_id": a, "nome": n, "grado": g} for a, n, g in passano]}


def _effetto(db: Session, abilita_id: int | None, grado) -> int:
    a = db.get(Abilita, abilita_id) if abilita_id is not None else None
    if a is None:
        raise MaterialeNonValido("Effetto su chi lo usa: scegli l'abilità.")
    effetti = (a.mech or {}).get("effetti") or []
    if a.sottotipo not in TIPI_EFFETTO or (a.mech or {}).get("tipo") == "passiva" \
            or not any(((e.get("trigger") or {}).get("evento") or AL_LANCIO) == AL_LANCIO for e in effetti):
        raise MaterialeNonValido(f"«{a.voce.nome}» non fa niente a chi la riceve: serve un'attiva, una skill o un incantesimo con un "
                                 "effetto che scatta subito.")
    if grado != int(grado) or not 1 <= grado <= oggetti.GRADO_USO_MAX:
        raise MaterialeNonValido(f"«{a.voce.nome}»: il grado è un intero da 1 a {oggetti.GRADO_USO_MAX}.")
    return a.voce_id


def imposta(db: Session, oggetto_id: int, righe: Iterable[dict]) -> None:
    """Scrive tutte le righe. Un'opera già nata tiene i numeri con cui è nata (D263). Una riga che resta tiene il suo id anche se
    cambia il numero: chi l'aveva scoperta la sa ancora."""
    o, righe, nuove = _oggetto(db, oggetto_id), list(righe), {}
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
        aid = _effetto(db, r.get("abilita_id"), v) if cosa == EFFETTO else None
        con, minimo = r.get("con_materiale_id"), r.get("abilita_minimo")
        if con is not None and (con == o.voce_id or db.get(Oggetto, con) is None):
            raise MaterialeNonValido("Solo se c'è un altro materiale: scegli quale.")
        if minimo is not None and not 1 <= minimo <= oggetti.GRADO_USO_MAX:
            raise MaterialeNonValido(f"Solo da un certo grado: un intero da 1 a {oggetti.GRADO_USO_MAX}.")
        k = (cosa, sid, aid, con, minimo)
        if k in nuove:
            raise MaterialeNonValido("Che cosa porta: la stessa cosa c'è due volte.")
        nuove[k] = float(v)
    for r in db.scalars(select(MaterialeRiga).where(MaterialeRiga.oggetto_id == o.voce_id)).all():
        k = (r.cosa, r.statistica_id, r.abilita_id, r.con_materiale_id, r.abilita_minimo)
        if k in nuove:
            r.valore = nuove.pop(k)
        else:
            db.delete(r)
    db.flush()
    for (cosa, sid, aid, con, minimo), v in nuove.items():
        db.add(MaterialeRiga(oggetto_id=o.voce_id, cosa=cosa, statistica_id=sid, abilita_id=aid, con_materiale_id=con,
                             abilita_minimo=minimo, valore=v))
    db.flush()
