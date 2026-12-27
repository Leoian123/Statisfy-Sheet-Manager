"""**Gli status messi su una copia** (D714): il veleno su quel libro, la maledizione su quella spada.

Uno status su una copia **non fa nulla all'oggetto**: agisce su chi ha la copia, con ciò che lo status concede. Lo stesso
status può stare su una persona o su una cosa, e ogni sua concessione dice per chi vale (`concessione.vale_se`): vuoto =
per chi lo ha addosso; `posseduto`, `indossato`, `studiato` = per chi ha, indossa o studia la copia su cui è messo.

Qui c'è solo la lettura; mettere, cambiare e togliere uno status da una copia, e il tempo che passa, stanno in
app/oggetti.py, che scrive le copie. **Chi se ne accorge** lo dice un numero, `occulta`: 0 = tutti, n = chi ha almeno quella
Lettura, vuoto = nessuno. Nessuna funzione qui scrive.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from contextvars import ContextVar

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from . import catena
from . import portatore as PT
from .models import _VALE_SE, OggettoIstanza, OggettoIstanzaStatus, Voce

INDOSSATO, POSSEDUTO = _VALE_SE
STUDIATO = "studiato"  # D703: mentre il portatore lo studia
STATI = (INDOSSATO, POSSEDUTO, STUDIATO)
IN_STUDIO: ContextVar[int | None] = ContextVar("statisfy_copia_in_studio", default=None)  # la copia che si sta studiando


def di(db: Session, copie: Iterable[int]) -> dict[int, list[OggettoIstanzaStatus]]:
    """{copia: [i suoi status, dal più vecchio]}, solo per le copie che ne hanno."""
    ids = list(copie)
    out: dict[int, list[OggettoIstanzaStatus]] = {}
    if ids:
        for r in db.scalars(select(OggettoIstanzaStatus).where(OggettoIstanzaStatus.copia_id.in_(ids))
                            .order_by(OggettoIstanzaStatus.id)):
            out.setdefault(r.copia_id, []).append(r)
    return out


def senza_status():
    """La condizione «questa copia non ha status»: una copia con uno status non si unisce a una pila."""
    return ~exists().where(OggettoIstanzaStatus.copia_id == OggettoIstanza.id)


def _sue(db: Session, p) -> list[tuple[OggettoIstanzaStatus, int | None]]:
    """Gli status sulle copie del portatore, con l'alternativa di slot in cui la copia è indossata."""
    if not PT.e_portatore(p) or p.portatore_id is None:
        return []
    return [(r, alt) for r, alt in db.execute(
        select(OggettoIstanzaStatus, OggettoIstanza.alternativa)
        .join(OggettoIstanza, OggettoIstanza.id == OggettoIstanzaStatus.copia_id)
        .where(OggettoIstanza.portatore_id == p.portatore_id).order_by(OggettoIstanzaStatus.id))]


def fonti(db: Session, p) -> list[dict]:
    """**Gli status sulle copie del portatore, come fonti di concessioni**: uno per status (con ciò da cui deriva), con gli
    stati in cui ne ha una copia adesso. `addosso` falso: ciò che lo status concede a chi lo ha addosso qui non vale."""
    righe = _sue(db, p)
    if not righe:
        return []
    genitori, in_studio = catena.genitori(db), IN_STUDIO.get()
    per: dict[int, dict] = {}
    for r, alt in righe:
        stati = {POSSEDUTO} | ({INDOSSATO} if alt is not None else set()) | ({STUDIATO} if r.copia_id == in_studio else set())
        for a in catena.catena_di(genitori, r.status_id):
            f = per.setdefault(a, {"voce_id": a, "tipo": "status", "nome": "", "acquisito_at": r.applicata_at or "",
                                   "stati": set(), "addosso": False})
            f["stati"] |= stati
    nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(list(per)))).all())
    return [{**f, "nome": nomi.get(i) or f"status {i}", "stati": tuple(sorted(f["stati"]))} for i, f in per.items()]


def unite(addosso: list[dict], sulle_copie: list[dict]) -> list[dict]:
    """Le fonti di tipo status di un portatore: quelle addosso e quelle sulle sue copie, una voce sola per status."""
    per = {f["voce_id"]: dict(f) for f in addosso}
    for f in sulle_copie:
        x = per.get(f["voce_id"])
        if x is None:
            per[f["voce_id"]] = f
        else:
            x.update(stati=f["stati"], addosso=True)
    return list(per.values())


def detentori_in(db: Session, status_id: int, stato: str | None = None) -> list:
    """Chi ha una copia con quello status, o con uno che ne deriva (`indossato`: chi la indossa; `studiato`: nessuno, si
    studia solo dentro una routine e ciò che allora vale lo decide `oggetti.mentre_studia`)."""
    if stato == STUDIATO:
        return []
    genitori = catena.genitori(db)
    ids = [i for i in genitori if status_id in catena.catena_di(genitori, i)]
    if not ids:
        return []
    dove = [OggettoIstanza.id.in_(select(OggettoIstanzaStatus.copia_id).where(OggettoIstanzaStatus.status_id.in_(ids)))]
    if stato == INDOSSATO:
        dove.append(OggettoIstanza.alternativa.is_not(None))
    return PT.detentori(db, OggettoIstanza, *dove)


def nascoste(db: Session, p) -> set[int]:
    """Gli status sulle copie del portatore che non tutti vedono: come fonti di una concessione il giocatore non ne legge il
    nome (D53)."""
    ids = {r.status_id for r, _ in _sue(db, p) if r.occulta != 0}
    if not ids:
        return set()
    genitori = catena.genitori(db)
    return {a for i in ids for a in catena.catena_di(genitori, i)}


def se_ne_accorge(p, r: OggettoIstanzaStatus, lettura: float) -> bool:
    """**Chi ha la copia vede lo status che c'è sopra?** Sempre chi ce l'ha messo; gli altri se la loro Lettura arriva a
    quanto è nascosto."""
    if r.messo_da_id is not None and r.messo_da_id == p.portatore_id:
        return True
    return r.occulta is not None and lettura >= r.occulta


def leggi(db: Session, p, istanze: list[dict], *, master: bool, lettura: Callable[[], float]) -> list[dict]:
    """Le copie di un portatore (`oggetti.di`) con `status`: quelli messi sopra. Il Master li legge tutti, con chi li ha messi
    e quanto sono nascosti; chi gioca solo quelli di cui si accorge. `lettura` si calcola solo se serve."""
    per = di(db, [x["id"] for x in istanze])
    if not per:
        return istanze
    voci = {v.id: v for v in db.scalars(select(Voce).where(Voce.id.in_({r.status_id for rs in per.values() for r in rs})))}
    quanto = lettura() if any(r.occulta != 0 for rs in per.values() for r in rs) else 0.0
    for x in istanze:
        out = []
        for r in per.get(x["id"], []):
            vista = se_ne_accorge(p, r, quanto)
            if not (master or vista):
                continue
            v = voci[r.status_id]
            y = {"id": r.id, "status_id": r.status_id, "nome": v.nome, "descrizione": v.descrizione or "", "durata_s": r.durata_s}
            if master:
                chi = PT.entita(db, r.messo_da_id) if r.messo_da_id is not None else None
                y.update(occulta=r.occulta, vista=vista, messo_da=PT.volto(chi).name if chi is not None and hasattr(chi, "name") else None)
            out.append(y)
        if out:
            x["status"] = out
    return istanze


CAMPI = ("status_id", "durata_s", "occulta", "messo_da_id", "origine_abilita_id", "applicata_da", "applicata_at")


def foto(r: OggettoIstanzaStatus) -> Mapping:
    """Uno status su una copia, per rimetterlo se la copia torna (`oggetti.ripristina`)."""
    return {k: getattr(r, k) for k in CAMPI}
