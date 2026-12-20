"""**Le personalità di un PNG** (D589, D590, D589-T, revisione 0146): Robin Rassolf è anche Diapason, e chi ne incontra
una non sa dell'altra.

- **Una personalità è un PNG senza corpo suo**: `corpo_id` indica il PNG che il corpo ce l'ha. Nome, aspetto, legami,
  incontri, organizzazioni e reputazione sono i suoi, e ogni lettura che va per id del PNG la trova già distinta; la
  vita, gli status, le statistiche, il livello, le abilità, gli oggetti e la memoria sono del corpo (`PT.corpo`).
- **In scena ce n'è una alla volta** (`in_scena_id`, sul corpo): è quella che si incontra (`PT.volto`). La sceglie il
  Master, qui o indicandola in uno scontro o in un gesto.
- **Di chi è in realtà** (`visione.Identita`) è un dato sì/no della visione: il Master lo rivela PG per PG (`sa`). Chi
  lo sa di due o più personalità dello stesso PNG le vede come una sola nella mappa (`riconosciute`).

Solo questo modulo scrive `corpo_id` e `in_scena_id`. Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import fonti_mondo, memo, png_nomi, ricordi, visione
from . import portatore as PT
from . import status_istanze as SI
from .models import Character, Npc, Visione


class PersonalitaNonValida(ValueError):
    pass


def _fuori_dallo_scontro(db: Session, *npcs: Npc) -> None:
    stato = SI.scontro_attivo(db)
    for n in npcs:
        c = SI.in_scontro(stato, PT.corpo(n))
        if c is not None:
            raise PersonalitaNonValida(f"{n.name} è nello scontro in corso: prima chiudilo.")


def crea(db: Session, n: Npc, nome: Any, *, ruolo: str = "") -> Npc:
    """Una personalità nuova del PNG. Il livello è quello del corpo: serve se un giorno si separa."""
    corpo = PT.corpo(n)
    try:
        nome = png_nomi._pulito(nome)
    except png_nomi.NomeNonValido as ex:
        raise PersonalitaNonValida(str(ex)) from None
    if any(x.name.casefold() == nome.casefold() for x in PT.tutte(corpo)):
        raise PersonalitaNonValida(f"{corpo.name} ha già una personalità che si chiama «{nome}».")
    p = Npc(name=nome, role=ruolo.strip(), level=corpo.level, corpo_id=corpo.id, history=[])
    db.add(p)
    db.flush()
    return p


def unisci(db: Session, n: Npc, altro: Npc) -> Npc:
    """Due PNG già scritti sono la stessa persona: resta il corpo di `n`. Il corpo di `altro` (statistiche, oggetti,
    status) resta da parte, e torna suo se si separano."""
    corpo = PT.corpo(n)
    if altro.id == corpo.id:
        raise PersonalitaNonValida("È già lo stesso PNG.")
    if altro.corpo_id is not None or len(PT.tutte(altro)) > 1:
        raise PersonalitaNonValida(f"{altro.name} ha già altre personalità: prima separale.")
    _fuori_dallo_scontro(db, corpo, altro)
    with fonti_mondo.cambio(db, corpo, altro):  # ciò che le sue organizzazioni concedono passa al corpo
        altro.corpo_id = corpo.id
        db.flush()
        memo.dimentica(db)
    return altro


def separa(db: Session, p: Npc) -> Npc:
    """La personalità torna un PNG a sé, con il suo corpo (quello di prima, o uno da riempire)."""
    if p.corpo_id is None:
        raise PersonalitaNonValida(f"{p.name} è il PNG che ha il corpo: separa le altre personalità.")
    corpo = PT.corpo(p)
    _fuori_dallo_scontro(db, corpo)
    with fonti_mondo.cambio(db, corpo, p, com_e=True):
        if corpo.in_scena_id == p.id:
            corpo.in_scena_id = None
        p.corpo_id = None
        db.flush()
        memo.dimentica(db)
    for x in (p, *PT.tutte(corpo)[:1 if len(PT.tutte(corpo)) == 1 else 0]):  # chi resta da solo non ha un'identità
        for r in list(db.scalars(select(Visione).where(Visione.di_identita_id == x.id))):
            db.delete(r)
    db.flush()
    return p


def metti_in_scena(db: Session, p: Npc) -> None:
    """Da adesso chi incontra questo PNG incontra `p`."""
    corpo = PT.corpo(p)
    nuovo = None if p is corpo else p.id
    if corpo.in_scena_id != nuovo:
        corpo.in_scena_id = nuovo
        db.flush()


# ---------------------------------------------------------------- chi sa che sono la stessa persona

def sa(db: Session, pg: Character, n: Npc, quali: Iterable[int]) -> None:
    """Il PG sa che queste personalità (due o più) sono la stessa persona; nessuna = non lo sa più."""
    tutte = PT.tutte(n)
    quali = set(quali)
    if len(quali) == 1 or quali - {x.id for x in tutte}:
        raise PersonalitaNonValida("Scegli almeno due personalità dello stesso PNG, o nessuna.")
    lettore = visione.Lettore(db, pg)
    prima = {x.id for x in riconosciute(lettore, n)}
    for x in tutte:
        k = visione.chiave_di(pg, visione.Identita(x))
        riga = db.scalar(select(Visione).where(Visione.chiave == k))
        if x.id in quali:
            visione.rivela(db, pg, visione.Identita(x), "", visione.ESATTO)
        elif riga is not None:
            db.delete(riga)
    db.flush()
    if quali - prima:  # D587: lo viene a sapere adesso
        for x in tutte:
            if x.id in quali:
                ricordi.mostrato(db, pg, visione.Identita(x))


def riconosciute(lettore: visione.Lettore, n: Npc) -> list[Npc]:
    """Le personalità che chi guarda sa essere la stessa persona di `n`, lui compreso; vuoto se non ne sa nulla."""
    tutte = PT.tutte(n)
    if len(tutte) < 2:
        return []
    note = [x for x in tutte if lettore.conosce(visione.Identita(x))]
    return note if len(note) > 1 and n in note else []


def per_api(db: Session, n: Npc) -> dict | None:
    """Per il Master: le personalità del PNG, quale è in scena e quali PG sanno che sono la stessa persona."""
    tutte = PT.tutte(n)
    if len(tutte) < 2:
        return None
    corpo, scena = tutte[0], PT.volto(n)
    sanno: dict[int, list[int]] = {}
    for pid, i in db.execute(select(Visione.pg_id, Visione.di_identita_id).where(
            Visione.di_identita_id.in_([x.id for x in tutte]), Visione.fonte == visione.MASTER,
            Visione.grado >= visione.ESATTO, Visione.pg_id.is_not(None)).order_by(Visione.id)):
        sanno.setdefault(pid, []).append(i)
    return {"corpo": {"id": corpo.id, "nome": corpo.name}, "in_scena_id": scena.id,
            "tutte": [{"id": x.id, "nome": x.name} for x in tutte],
            "sanno": [{"pg_id": pid, "npc_ids": sorted(ids)} for pid, ids in sorted(sanno.items())]}
