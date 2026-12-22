"""**Che cosa legge un giocatore di uno scambio** (D640; D354, D595): la stessa uscita del Master, senza ciò che il suo PG
non conosce. **Il solo punto che lo decide**, per l'anteprima, l'offerta e il registro. Il prezzo e il pagamento restano
sempre: cambiano solo le righe che dicono il perché.

- **Il Commercio di un altro** si legge con le sue statistiche (`statistiche`, grado esatto). Senza, i numeri dello
  scarto non ci sono, e la riga di una voce dice solo il suo prezzo.
- **Un luogo** si legge se il PG ne sa il nome (grado «esiste»); altrimenti il suo nome è «????», nelle righe e nei
  motivi, e l'uscita non lo indica. Il regno del luogo segue il luogo; un regno nascosto segue D489.
- **Un PNG lontano da dove vive** (D508): l'anteprima non dice dov'è, salvo a chi lo vede intero. A scambio avvenuto il PG
  era lì, e vale solo la conoscenza del luogo.

Nessuna funzione qui scrive.
"""
from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, eventi_luoghi, prezzi
from . import offerte as OF
from . import portatore as PT
from . import visione as V
from .models import Character, Npc, Possedimento, Regno, Scambio, User
from .png_nomi import SEGNAPOSTO


def _conosce_commercio(lettore: V.Lettore, user: User, p: PT.Portatore | None) -> bool:
    if p is None:
        return False
    if isinstance(p, Character) and p.owner_id == user.id:
        return True
    return lettore.grado(p, "statistiche") >= V.ESATTO


def _altrove(lettore: V.Lettore, p: PT.Portatore | None) -> bool:
    """Il PNG è lontano da dove vive, e chi guarda non lo vede intero."""
    c = PT.corpo(p) if p is not None else None
    return (isinstance(c, Npc) and c.si_trova_id is not None and c.si_trova_id != c.possedimento_id
            and lettore.grado(p) < V.INTERO)


def _noto(lettore: V.Lettore, luogo: Possedimento | None) -> bool:
    return luogo is not None and lettore.grado(luogo) >= V.ESISTE


def _nascondi(db: Session, lettore: V.Lettore, testi: list[str], nascosto: Possedimento | None):
    """La funzione che toglie da un testo i nomi dei luoghi e dei regni che chi guarda non conosce. Un nome noto che ne
    contiene uno ignoto («Porto Alto» e «Porto») resta intero."""
    citati = [p for p in db.scalars(select(Possedimento)) if p.nome and any(p.nome in t for t in testi)]
    nomi = {p.nome for p in citati if p is nascosto or not _noto(lettore, p)}
    nomi |= {n for n in lettore.regni_ignoti().values() if n}
    nomi |= eventi_luoghi.nomi_nascosti(db, testi, lettore.conosce)  # D641: un evento che il PG non conosce
    rid = prezzi.regno_del_luogo(db, nascosto)
    if rid is not None:
        nomi.add(catalogo.nome(db, rid))
    if not nomi:
        return lambda t: t
    regni = {catalogo.nome(db, r) for r in db.scalars(select(Regno.voce_id))}
    noti = ({p.nome for p in citati} | {n for n in regni if n and any(n in t for t in testi)}) - nomi
    trova = re.compile("|".join(rf"(?<!\w){re.escape(n)}(?!\w)" for n in sorted(nomi | noti, key=len, reverse=True)))
    return lambda t: trova.sub(lambda m: m[0] if m[0] in noti else SEGNAPOSTO, t)


def _righe(db: Session, righe: list[dict], commercio: bool, pulito) -> list[dict]:
    out = []
    for r in righe:
        if r["passo"] == prezzi.SCARTO and not commercio:
            if r["oggetto_id"] is None:  # il margine, la bravura e lo scarto
                continue
            r = {**r, "testo": f"Prezzo di «{OF._nome_oggetto(db, r['oggetto_id'])}» fra le due parti", "effetto": ""}
        out.append({**r, "testo": pulito(r["testo"])})
    return out


def anteprima(db: Session, user: User, lettore: V.Lettore, an, x: dict) -> dict:
    """L'anteprima `an`, già scritta in `x` (`scambi.out`), per il giocatore."""
    da, a = an.proposta.da, an.proposta.a
    commercio = all(_conosce_commercio(lettore, user, p) for p in (da, a))
    noto = _noto(lettore, an.luogo) and (an.luogo_scritto or not _altrove(lettore, a))
    pulito = _nascondi(db, lettore, [r["testo"] for r in x["righe"]] + x["impedisce"], None if noto else an.luogo)
    return {**x, "luogo": x["luogo"] if noto else None, "scarto": x["scarto"] if commercio else None,
            "righe": _righe(db, x["righe"], commercio, pulito), "impedisce": [pulito(t) for t in x["impedisce"]]}


def scambio(db: Session, user: User, lettore: V.Lettore, x: dict) -> dict:
    """Uno scambio del registro (`scambi.scambio_out`) per il giocatore."""
    s = db.get(Scambio, x["id"])
    luogo = db.get(Possedimento, s.possedimento_id) if s.possedimento_id is not None else None
    parti = (PT.entita(db, s.agisce_portatore_id), PT.entita(db, s.controparte_portatore_id))
    commercio = all(_conosce_commercio(lettore, user, p) for p in parti)
    noto, annulla = _noto(lettore, luogo), x["annulla"]
    motivo, contrario = annulla["motivo"], annulla["contrario"]
    pulito = _nascondi(db, lettore, [r["testo"] for r in x["righe"]] + [motivo or ""], None if noto else luogo)
    if contrario is not None and not noto:
        contrario = {**contrario, "luogo_id": None}
    return {**x, "luogo": x["luogo"] if noto else None, "scarto": x["scarto"] if commercio else None,
            "righe": _righe(db, x["righe"], commercio, pulito),
            "annulla": {**annulla, "motivo": pulito(motivo) if motivo else motivo, "contrario": contrario}}


def offerta(lettore: V.Lettore, luogo: Possedimento | None, x: dict[str, Any]) -> dict:
    """Un'offerta (`offerte.out`) per il giocatore: il luogo che il Master vi ha scritto, se il PG lo conosce."""
    return x if _noto(lettore, luogo) else {**x, "luogo": None}
