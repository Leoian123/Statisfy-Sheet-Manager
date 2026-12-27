"""**Che cosa si ricava da un oggetto smontato** (D665, D666, D718; A23, A25): di che cosa è fatto, e la base che insegna.

**La base** è quella di un oggetto una rarità sotto, senza i pregi: i suoi numeri scendono di un gradino e abilità e statistiche non ci
sono. Se è uguale a un oggetto che il catalogo ha già, è quello; altrimenti nasce, come le opere fuori dal catalogo del Master, e chi l'ha
imparata ci fa partire i suoi progetti quando ha il grado che chiede (A16). Nessuna funzione fa `commit`.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import conoscenza as CO, conti_lavoro as C, opere, pezzi as PZ, pg_abilita as PA, rules
from .models import Conoscenza, Lavoro, Movimento, Oggetto, Opera, Pezzo, Progetto, ProgettoPezzo, Voce
from .portatore import Portatore


def _radice(db: Session, o: Oggetto) -> Oggetto:
    """L'oggetto del catalogo da cui viene; se non ce n'è uno, lui stesso."""
    r = db.get(Opera, o.voce_id)
    return o if r is None or r.base_id is None else db.get(Oggetto, r.base_id)


# ---------------------------------------------------------------- di che cosa è fatto

def _del_progetto(db: Session, progetto_id: int, *, solo_base: bool = False) -> dict[int, float]:
    pr = PZ.progetti(db, [progetto_id])[0]
    pezzi = PZ.con_versione(pr, PZ.pezzi(db, [x["id"] for x in pr["pezzi"]]))
    out: dict[int, float] = {}
    for m in (*pr["materiali"], *(m for p in pezzi if not (solo_base and p["effetti"]) for m in p["materiali"])):
        out[m["oggetto_id"]] = out.get(m["oggetto_id"], 0) + m["quantita"] / pr["quanti"]
    return out


def materiali(db: Session, oggetto_id: int) -> dict[int, float]:
    """{oggetto: quanti} in una copia, dal progetto da cui è uscita; se è stata rielaborata, anche ciò che c'era prima. Di un oggetto
    del catalogo lo dice il primo progetto che parte da lui, senza le promesse. Vuoto = non lo si sa."""
    out: dict[int, float] = {}
    visti: set[int] = set()
    while oggetto_id is not None and oggetto_id not in visti:
        visti.add(oggetto_id)
        r, prossimo = db.get(Opera, oggetto_id), None
        if r is not None and r.progetto_id is not None:
            dal = _del_progetto(db, r.progetto_id)
            lav = db.get(Lavoro, r.lavoro_id) if r.lavoro_id is not None else None
            if lav is not None and lav.rielabora:  # l'ultima cosa uscita da quel lavoro è la copia com'era prima
                prossimo = db.scalar(select(Movimento.oggetto_id).where(Movimento.lavoro_id == lav.id, Movimento.causa == "lavoro", Movimento.a_portatore_id.is_(None))
                                     .order_by(Movimento.id.desc()).limit(1))
        elif r is not None:
            dal, prossimo = {}, r.base_id
        else:
            pid = db.scalar(select(Progetto.voce_id).join(Voce, Voce.id == Progetto.voce_id).where(
                Progetto.oggetto_id == oggetto_id, Voce.stato != "archiviata").order_by(Progetto.voce_id).limit(1))
            dal = _del_progetto(db, pid, solo_base=True) if pid is not None else {}
        for k, v in dal.items():
            out[k] = out.get(k, 0) + v
        oggetto_id = prossimo
    return out


# ---------------------------------------------------------------- la base

def _numeri(o: Oggetto, rad: Oggetto, scende: int) -> tuple[dict, float | None]:
    """(campi, quanto fa a usarlo): quelli dell'oggetto smontato, giù di quei gradini (A8), mai sotto quelli da cui era partito."""
    volte = rules.regola("lavoro_numero_passo") ** scende

    def giu(campo: str) -> float | None:
        v = getattr(o, campo)
        return None if v is None else max(float(round(v / volte)), (getattr(rad, campo) or 0) if rad is not o else 0)
    campi = {"danno_base": giu("danno_base"), "durabilita_max": giu("durabilita_max")}
    if campi["durabilita_max"] is not None:
        campi["durabilita_max"] = max(1, int(campi["durabilita_max"]))
    return campi, giu("uso_valore")


def _la_base(db: Session, o: Oggetto, *, utente: int | None) -> tuple[Oggetto | None, int, dict]:
    """(l'oggetto che c'è già, il gradino, i numeri se deve nascere)."""
    rad, g = _radice(db, o), C.gradino(o.rarita_id)
    quale = max(1, g - 1)
    if db.get(Opera, rad.voce_id) is None and (g == 1 or (rad is not o and C.gradino(rad.rarita_id) >= quale)):
        return rad, max(quale, C.gradino(rad.rarita_id)), {}
    campi, uso = _numeri(o, rad, g - quale)
    r = C.rarita_del_gradino(quale)
    campi["rarita"] = r["id"] if o.rarita_id is not None else None
    if o.valore is not None:
        campi["valore"] = min(v for v in (o.valore, rules.valore_della_rarita(r["nome"])) if v is not None)
    for altra in db.scalars(select(Oggetto).join(Opera, Opera.oggetto_id == Oggetto.voce_id)
                            .where(Opera.base_id == rad.voce_id, Oggetto.voce_id.in_(PZ.basi(db))).order_by(Oggetto.voce_id)):
        if all(getattr(altra, "rarita_id" if k == "rarita" else k) == v for k, v in campi.items()) and altra.uso_valore == uso:
            return altra, quale, {}
    return None, quale, {"da": rad, "nome": f"{rad.voce.nome}, base {r['nome']}", "campi": campi, "uso": uso, "creata_da": utente,
                         "spoglia": rad is o or C.gradino(rad.rarita_id) > 1}


def _sa(db: Session, chi: Portatore, rad: Oggetto) -> int:
    """Il gradino della base più pregevole che sa già di quell'oggetto, smontando o da un progetto; 0 se nessuna."""
    righe = CO.di(db, chi)
    cose = [k.base_id for k in righe if k.base_id is not None]
    cose += db.scalars(select(Progetto.oggetto_id).where(Progetto.voce_id.in_([k.progetto_id for k in righe if k.progetto_id is not None]),
                                                         Progetto.oggetto_id.is_not(None)))
    return max((C.gradino(x.rarita_id) for i in cose if _radice(db, x := db.get(Oggetto, i)) is rad), default=0)


def impara(db: Session, chi: Portatore, o: Oggetto, lavoro: Lavoro, *, utente: int | None = None) -> Oggetto | None:
    """La base di un oggetto che ha smontato, se è nuova o più pregevole di quella che sa; vuoto se non impara niente."""
    c_e, quale, nasce = _la_base(db, o, utente=utente)
    if _sa(db, chi, _radice(db, o)) >= quale:
        return None
    base = c_e or opere.base(db, **nasce)
    CO.impara_base(db, chi, base.voce_id, lavoro=lavoro)
    return base


def di(db: Session, chi: Portatore) -> list[dict]:
    """Le basi che ha imparato smontando, di ogni oggetto la più pregevole, e che cosa gli manca per usarle (D666)."""
    per: dict[int, tuple[int, Conoscenza, Oggetto]] = {}
    for k in CO.di(db, chi):
        if k.base_id is None:
            continue
        o = db.get(Oggetto, k.base_id)
        rad, g = _radice(db, o).voce_id, C.gradino(o.rarita_id)
        if rad not in per or per[rad][0] < g:
            per[rad] = (g, k, o)
    rarita = {r["id"]: r["nome"] for r in C.scala()}
    out = []
    for _, k, o in per.values():
        mestiere = db.scalar(select(Pezzo.abilita_id).join(ProgettoPezzo, ProgettoPezzo.pezzo_id == Pezzo.voce_id)
                             .join(Lavoro, Lavoro.progetto_id == ProgettoPezzo.progetto_id).where(Lavoro.id == k.lavoro_id)
                             .order_by(ProgettoPezzo.ordine).limit(1))
        grado = PZ.grado_suggerito(db, [o.rarita_id], o.valore)
        manca = None if mestiere is None or grado is None or PA.grado_proprio(db, chi, mestiere) >= grado \
            else f"serve «{db.get(Voce, mestiere).nome}» al grado {grado}"
        numeri = [f"danno {PZ.n(o.danno_base)}" if o.danno_base else "", f"regge {o.durabilita_max}" if o.durabilita_max else "",
                  f"a usarlo fa {PZ.n(o.uso_valore)}" if o.uso_valore else ""]
        out.append({"conoscenza_id": k.id, "id": o.voce_id, "nome": o.voce.nome, "rarita": rarita.get(o.rarita_id),
                    "numeri": [x for x in numeri if x], "manca": manca})
    return sorted(out, key=lambda x: x["nome"].lower())
