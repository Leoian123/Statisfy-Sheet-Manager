"""Il tiro che mostra la sua matematica (D499).

- **Esito**: con una soglia (chiesta dal Master sulla richiesta, copiata sul tiro) e una dichiarazione, il tiro è
  riuscito se il totale è ≥ soglia («sopra») o ≤ soglia («sotto»); il margine è la distanza. Senza soglia l'esito non
  c'è: decide il Master.
- **Rettifiche**: il Master aggiunge un bonus o un malus e/o una soglia nuova, con il motivo. Il tiro non si riscrive:
  il totale finale è il totale più i bonus delle rettifiche, la soglia finale l'ultima scritta.
- **Oggetti allegati**: una copia che il PG possiede (`oggetto_istanza.pg_id`), per id, con il bonus proposto."""
from collections.abc import Iterable
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Character, OggettoIstanza, Roll, RollOggetto, RollRettifica, Voce


class OggettoNonValido(ValueError):
    pass


def esito(totale: int, soglia: int | None, call: str | None) -> dict | None:
    """{riuscito, margine} o None se manca la soglia o la dichiarazione."""
    if soglia is None or call not in ("sopra", "sotto"):
        return None
    riuscito = totale >= soglia if call == "sopra" else totale <= soglia
    return {"riuscito": riuscito, "margine": abs(totale - soglia)}


def allega_oggetti(db: Session, r: Roll, c: Character, voci: list[dict]) -> None:
    """Allega al tiro le copie indicate (`istanza_id`, `mod`, `testo`): ognuna del PG, una volta sola."""
    visti: set[int] = set()
    for v in voci:
        iid = v["istanza_id"]
        if iid in visti:
            raise OggettoNonValido("Lo stesso oggetto è allegato due volte.")
        visti.add(iid)
        ist = db.get(OggettoIstanza, iid)
        if ist is None or ist.pg_id != c.id:
            raise OggettoNonValido(f"L'oggetto {iid} non è fra quelli che {c.name} possiede.")
        db.add(RollOggetto(roll_id=r.id, istanza_id=iid, oggetto_id=ist.oggetto_id, mod=v["mod"], testo=v["testo"]))
    db.flush()


def oggetti_allegati(db: Session, roll_ids: Iterable[int]) -> dict[int, list[dict]]:
    """{roll_id: [{istanza_id, oggetto_id, nome, mod, testo}]}: il nome si legge adesso dal catalogo."""
    ids = list(roll_ids)
    if not ids:
        return {}
    out: dict[int, list[dict]] = {}
    for rid, iid, oid, mod, testo, nome in db.execute(
            select(RollOggetto.roll_id, RollOggetto.istanza_id, RollOggetto.oggetto_id, RollOggetto.mod,
                   RollOggetto.testo, Voce.nome)
            .join(Voce, Voce.id == RollOggetto.oggetto_id).where(RollOggetto.roll_id.in_(ids))
            .order_by(RollOggetto.roll_id, RollOggetto.istanza_id)):
        out.setdefault(rid, []).append({"istanza_id": iid, "oggetto_id": oid, "nome": nome, "mod": mod, "testo": testo})
    return out


def rettifiche(db: Session, roll_ids: Iterable[int]) -> dict[int, list[dict]]:
    """{roll_id: [{id, mod, soglia, motivo, at}]} in ordine di scrittura."""
    ids = list(roll_ids)
    if not ids:
        return {}
    out: dict[int, list[dict]] = {}
    for x in db.scalars(select(RollRettifica).where(RollRettifica.roll_id.in_(ids)).order_by(RollRettifica.id)):
        out.setdefault(x.roll_id, []).append({"id": x.id, "mod": x.mod, "soglia": x.soglia, "motivo": x.motivo,
                                              "at": x.at})
    return out


def rettifica(db: Session, r: Roll, autore_id: int, mod: int, soglia: int | None, motivo: str) -> RollRettifica:
    x = RollRettifica(roll_id=r.id, autore_id=autore_id, mod=mod, soglia=soglia, motivo=motivo,
                      at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    db.add(x)
    db.flush()
    return x


def finale(r: Roll, rett: list[dict]) -> dict:
    """Il totale e la soglia dopo le rettifiche, e l'esito che ne viene."""
    totale = r.total + sum(x["mod"] for x in rett)
    soglia = r.soglia
    for x in rett:
        if x["soglia"] is not None:
            soglia = x["soglia"]
    return {"totale_finale": totale, "soglia_finale": soglia, "esito": esito(totale, soglia, r.call)}
