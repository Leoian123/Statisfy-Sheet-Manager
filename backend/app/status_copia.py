"""**Gli status messi su una copia** (D714, D715): il veleno su quel libro, la maledizione su quella spada.

La copia è un portatore di status (`portatore.Copia`): le istanze stanno con tutte le altre e le scrive
app/status_istanze.py, con le stesse regole. Qui c'è solo ciò che una copia ha di suo: a chi va ciò che lo status concede.
Ogni concessione di uno status dice per chi vale (`concessione.vale_se`): vuoto = per chi lo ha addosso; `posseduto`,
`indossato`, `studiato` = per chi ha, indossa o studia la copia su cui è messo. Nessuna funzione qui scrive.

**L'usura è l'eccezione** (D660, D661, D716): tre flag di uno status agiscono sull'oggetto. `in_uso` = lo prende chi viene usato;
`soglia_durabilita` = quanto se n'è accumulato è quanto l'oggetto ha perso; `rotto` = la copia non dà più niente e non si usa.
Quali status li abbiano, e che cosa succede dall'uno all'altro, lo scrive il Master.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from contextvars import ContextVar

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from . import catena
from . import libro_aperto as LA
from . import portatore as PT
from .models import _VALE_SE, OggettoIstanza, StatusIstanza, Voce, VoceFlag

INDOSSATO, POSSEDUTO = _VALE_SE
STUDIATO = "studiato"  # D703: mentre il portatore lo studia
STATI = (INDOSSATO, POSSEDUTO, STUDIATO)
IN_STUDIO: ContextVar[int | None] = ContextVar("statisfy_copia_in_studio", default=None)  # la copia che si sta studiando


_SUOI = StatusIstanza.portatore_id == OggettoIstanza.suo_portatore_id  # le istanze che una copia porta


def di(db: Session, copie: Iterable[int]) -> dict[int, list[StatusIstanza]]:
    """{copia: [i suoi status, dal più vecchio]}, solo per le copie che ne hanno."""
    ids = list(copie)
    out: dict[int, list[StatusIstanza]] = {}
    if ids:
        for r, i in db.execute(select(StatusIstanza, OggettoIstanza.id).join(OggettoIstanza, _SUOI)
                               .where(OggettoIstanza.id.in_(ids)).order_by(StatusIstanza.id)):
            out.setdefault(i, []).append(r)
    return out


def con_flag(db: Session, flag: str) -> set[int]:
    """Gli status con quel flag, anche ereditato."""
    radici = set(db.scalars(select(VoceFlag.voce_id).where(VoceFlag.flag == flag)))
    if not radici:
        return set()
    genitori = catena.genitori(db)
    return radici | {i for i in genitori if radici & set(catena.catena_di(genitori, i))}


def rotte(db: Session, portatore_id: int | None = None) -> set[int]:
    """Le copie rotte (D716), tutte o quelle di un portatore: non danno niente e non si usano."""
    ids = con_flag(db, "rotto")
    if not ids:
        return set()
    q = select(OggettoIstanza.id).join(StatusIstanza, _SUOI).where(StatusIstanza.status_id.in_(ids))
    if portatore_id is not None:
        q = q.where(OggettoIstanza.portatore_id == portatore_id)
    return set(db.scalars(q))


def senza_status():
    """La condizione «questa copia non ha status»: una copia con uno status non si unisce a una pila."""
    return ~exists().where(_SUOI)


def _sue(db: Session, p) -> list[tuple[StatusIstanza, int, int | None]]:
    """Gli status sulle copie del portatore, con la copia e l'alternativa di slot in cui è indossata."""
    if not PT.e_portatore(p) or p.portatore_id is None:
        return []
    return [tuple(x) for x in db.execute(
        select(StatusIstanza, OggettoIstanza.id, OggettoIstanza.alternativa).join(OggettoIstanza, _SUOI)
        .where(OggettoIstanza.portatore_id == p.portatore_id).order_by(StatusIstanza.id))]


def fonti(db: Session, p) -> list[dict]:
    """**Gli status sulle copie del portatore, come fonti di concessioni**: uno per status (con ciò da cui deriva), con gli
    stati in cui ne ha una copia adesso. `addosso` falso: ciò che lo status concede a chi lo ha addosso qui non vale."""
    righe = _sue(db, p)
    if not righe:
        return []
    aperto = LA.di(db, p.portatore_id)
    genitori, in_studio = catena.genitori(db), {IN_STUDIO.get(), aperto.copia_id if aperto is not None else None}
    per: dict[int, dict] = {}
    for r, copia, alt in righe:
        stati = {POSSEDUTO} | ({INDOSSATO} if alt is not None else set()) | ({STUDIATO} if copia in in_studio else set())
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
    """Chi ha una copia con quello status, o con uno che ne deriva (`indossato`: chi la indossa; `studiato`: chi l'ha
    aperta al tavolo, D719; ciò che vale nel passo di una routine lo decide `oggetti.mentre_studia`)."""
    genitori = catena.genitori(db)
    ids = [i for i in genitori if status_id in catena.catena_di(genitori, i)]
    if not ids:
        return []
    dove = [OggettoIstanza.suo_portatore_id.in_(select(StatusIstanza.portatore_id).where(StatusIstanza.status_id.in_(ids)))]
    if stato == INDOSSATO:
        dove.append(OggettoIstanza.alternativa.is_not(None))
    if stato == STUDIATO:
        copie = set(db.scalars(select(OggettoIstanza.id).where(*dove)))
        return [PT.entita(db, i) for i in LA.chi(db, copie=copie)]
    return PT.detentori(db, OggettoIstanza, *dove)


def nascoste(db: Session, p) -> set[int]:
    """Gli status sulle copie del portatore che non tutti vedono: come fonti di una concessione il giocatore non ne legge il
    nome (D53)."""
    ids = {r.status_id for r, _, _ in _sue(db, p) if not r.visibile_al_giocatore}
    if not ids:
        return set()
    genitori = catena.genitori(db)
    return {a for i in ids for a in catena.catena_di(genitori, i)}


def leggi(db: Session, istanze: list[dict], *, master: bool, vede: Callable[[StatusIstanza], bool]) -> list[dict]:
    """Le copie di un portatore (`oggetti.di`) con `status`: quelli che portano. Il Master li legge tutti, con chi li ha messi,
    quanto sono nascosti (`occulta`: 0 = lo vedono tutti, vuoto = nessuno) e se chi ha la copia li vede; chi gioca solo quelli
    che vede (`vede`: app/visione.py)."""
    per = di(db, [x["id"] for x in istanze])
    if not per:
        return istanze
    voci = {v.id: v for v in db.scalars(select(Voce).where(Voce.id.in_({r.status_id for rs in per.values() for r in rs})))}
    segni = {f: con_flag(db, f) for f in ("in_uso", "soglia_durabilita", "rotto")}
    for x in istanze:
        out = []
        for r in per.get(x["id"], []):
            vista = vede(r)
            if not (master or vista):
                continue
            v = voci[r.status_id]
            y = {"id": r.id, "status_id": r.status_id, "nome": r.etichetta or v.nome, "descrizione": v.descrizione or "",
                 "durata_s": r.durata_s, "stack": r.stack, "valore": r.valore, "finche_origine": bool(r.finche_origine),
                 "usura": any(r.status_id in ids for ids in segni.values())}
            if master:
                chi = PT.entita(db, r.usata_da_portatore_id)
                y.update(occulta=0 if r.visibile_al_giocatore else r.occulta, vista=vista,
                         messo_da=PT.volto(chi).name if chi is not None and hasattr(chi, "name") else None)
            out.append(y)
        if out:
            x["status"] = out
    return istanze
