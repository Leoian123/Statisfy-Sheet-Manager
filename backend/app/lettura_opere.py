"""**Leggere le opere** (D682, D647, D665): che cosa ha in più un oggetto creato da qualcuno. Sta sotto app/oggetti.py, che
lo mostra con le definizioni e con le copie; le scrive app/opere.py, che sta sopra. Nessuna funzione qui scrive."""
from __future__ import annotations

from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import portatore as PT, qualita as QU
from .models import Opera, OperaPezzo, Voce


def di(db: Session, oggetto_ids: Iterable[int], *, master: bool = True) -> dict[int, dict]:
    """{id dell'oggetto: ciò che ha in più perché è un'opera}, solo per quelli che lo sono: {base_id, base (nome),
    qualita {id, nome} (la più bassa fra le promesse; vuota senza promesse), promesse: [{id, promessa, qualita (con il
    difetto tolto), qualita_senza_difetto, potenza, difetto {id, nome}}]}; con `master` anche `fatta_da` {tipo, id,
    nome}: al giocatore non arriva (D354)."""
    ids = list(set(oggetto_ids))
    righe = list(db.scalars(select(Opera).where(Opera.oggetto_id.in_(ids)))) if ids else []
    if not righe:
        return {}
    pezzi: dict[int, list[OperaPezzo]] = {}
    for x in db.scalars(select(OperaPezzo).where(OperaPezzo.opera_id.in_([r.oggetto_id for r in righe]))
                        .order_by(OperaPezzo.ordine, OperaPezzo.id)):
        pezzi.setdefault(x.opera_id, []).append(x)
    voci = {r.base_id for r in righe} | {x.difetto_id for ps in pezzi.values() for x in ps}
    nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(voci - {None}))).all())
    scala = QU.definizioni(db)
    grado = {q["id"]: i for i, q in enumerate(scala)}

    def nome_q(qid: int) -> dict:
        return {"id": qid, "nome": scala[grado[qid]]["nome"]}

    out = {}
    for r in righe:
        promesse = []
        for x in pezzi.get(r.oggetto_id, []):
            vale = x.qualita_id if x.difetto_id is None else QU.sotto(scala, x.qualita_id)
            promesse.append({"id": x.id, "promessa": x.promessa, "qualita": nome_q(vale),
                             "qualita_senza_difetto": nome_q(x.qualita_id), "potenza": x.potenza,
                             "difetto": None if x.difetto_id is None
                             else {"id": x.difetto_id, "nome": nomi[x.difetto_id]}})
        out[r.oggetto_id] = {
            "base_id": r.base_id, "base": nomi.get(r.base_id),
            "qualita": min((p["qualita"] for p in promesse), key=lambda q: grado[q["id"]], default=None),
            "promesse": promesse}
        if master:
            chi = PT.entita(db, r.fatta_da_id)
            out[r.oggetto_id]["fatta_da"] = None if chi is None else {
                "tipo": PT.tipo_di(chi), "id": chi.id, "nome": chi.name}
    return out


def difetti(db: Session, oggetto_id: int) -> set[int]:
    """Gli id delle passive che indeboliscono un'opera; vuoto se l'oggetto non lo è."""
    return set(db.scalars(select(OperaPezzo.difetto_id).where(OperaPezzo.opera_id == oggetto_id,
                                                              OperaPezzo.difetto_id.is_not(None))))
