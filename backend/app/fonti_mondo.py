"""**Le fonti del mondo** (D515, blocco 2: P-5 dello studio dei preset; risposte 1, 2 e 8).

Le abilità, gli status e gli oggetti che un portatore riceve **per il contesto in cui sta** non sono casi nel codice
(D112, D119): sono concessioni (app/concessioni.py) di fonti nuove, che si registrano qui con `registra_fonte` come
titoli, classi e razze. La concessione indica la sua fonte in modo generico (tipo + id: `concessioni.fonte_per`) e
`concessioni.dopo_il_cambio` / `allinea` trattano ogni fonte nello stesso modo; qui c'è solo **chi detiene** ciascuna.

| Tipo | Dove sta la fonte | «Detenerla» vuol dire | Di partenza |
|---|---|---|---|
| `regno` (un'organizzazione: regno, gilda, casato…) | `fonte_id` (la voce) | esserne membro (`appartenenza`) | resta (dotazione) |
| `rango` | `rango_id` | tenere quel rango | vale finché lo tiene (vincolata) |
| `possedimento` | `possedimento_id` | viverci (`npcs.possedimento_id`, o in un luogo che vi sta dentro: D525, `catena`) o trovarcisi (`npcs.si_trova_id`, D508): lo dice la concessione (`vale_se`: `vive` o `si_trova`) | resta |
| `tipo_possedimento` | `fonte_id` (la voce) | vivere o trovarsi in un possedimento di quel tipo (come sopra) | resta |
| `contesto` (un'attività, D510) | `fonte_id` (la voce) | essere in quell'attività **adesso**: mentre il tempo passa in quel contesto (`tempo.avanza_tempo`, `in_attivita`), calcolato in lettura | vale mentre lo fa (vincolata) |
| `dotazione` (D527) | `fonte_id` (la voce) | essere un PG: ogni dotazione non archiviata, dalla nascita (`alla_nascita`) | resta |

«Di partenza» è solo la proposta dell'editor (`vincolata_proposta`, risposta 1): **lo dice ogni concessione** (D80).
Ogni non vincolata di queste fonti si consegna una volta per personaggio (`una_consegna`, D173), salvo un limite
dichiarato sulla concessione: rientrare nella gilda o tornare a casa non la consegna di nuovo.

**PG e PNG per una strada sola** (risposta 2): chiunque detenga la fonte la riceve. Oggi un PG ha membri e ranghi, non
un luogo (`characters` non ha «vive a» né «si trova a»): quando l'avrà, basta dirlo qui in `_luoghi`.

**Quando si riallinea** (`cambio`): entrare o uscire da un'organizzazione e cambiare rango (app/organizzazioni.py),
cambiare dove vive o dove si trova un PNG (app/png/archivio.py, app/persone.py), cambiare il tipo di un possedimento
(app/regni.py, `abitanti`), il tempo che passa in un contesto (app/tempo.py). Se nessuna fonte del mondo concede nulla, nessuno di
questi passi legge altro (`qualcuna`).
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Iterable, Iterator

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from . import concessioni as CN
from . import memo
from . import portatore as PT
from .models import Appartenenza, Character, CreaturaIstanza, Npc, Possedimento, Rango, Voce

ORGANIZZAZIONE = "regno"
RANGO = "rango"
POSSEDIMENTO = "possedimento"
TIPO_POSSEDIMENTO = "tipo_possedimento"
CONTESTO = "contesto"
DOTAZIONE = "dotazione"
TIPI = (ORGANIZZAZIONE, RANGO, POSSEDIMENTO, TIPO_POSSEDIMENTO, CONTESTO, DOTAZIONE)
NOMI = {ORGANIZZAZIONE: "Organizzazione", RANGO: "Rango", POSSEDIMENTO: "Possedimento",
        TIPO_POSSEDIMENTO: "Tipo di possedimento", CONTESTO: "Attività", DOTAZIONE: "Dotazione"}
VIVE, SI_TROVA = "vive", "si_trova"
STATI_LUOGO = (VIVE, SI_TROVA)
_COLONNA_LUOGO = {VIVE: "possedimento_id", SI_TROVA: "si_trova_id"}
_APP = {Character: Appartenenza.pg_id, Npc: Appartenenza.npc_id, CreaturaIstanza: Appartenenza.creatura_id}


# ---------------------------------------------------------------- chi concede

def _voci_che_concedono(db: Session, tipo: str) -> frozenset[int]:
    return CN.voci_che_concedono(db, tipo)


def qualcuna(db: Session) -> bool:
    """Almeno una fonte del mondo concede qualcosa? Se no, i cambi di membri e di luogo non riallineano nessuno."""
    return any(_voci_che_concedono(db, t) for t in (ORGANIZZAZIONE, TIPO_POSSEDIMENTO, CONTESTO)) \
        or any(CN.esterne_che_concedono(db, t) for t in (RANGO, POSSEDIMENTO))


def _portatori(db: Session, righe: Iterable[Appartenenza]) -> list:
    out = []
    for a in righe:
        p = (db.get(Character, a.pg_id) if a.pg_id is not None else db.get(Npc, a.npc_id) if a.npc_id is not None
             else db.get(CreaturaIstanza, a.creatura_id))
        p = PT.corpo(p)  # D590: ciò che si concede a una personalità va al suo corpo
        if p is not None and p not in out:
            out.append(p)
    return out


def _chi_riceve(db: Session, p: Any) -> list[int]:
    """Gli id da cui il portatore riceve: i suoi e, di un PNG, quelli delle sue personalità (D590); di una personalità
    nessuno, perché riceve il corpo."""
    if not isinstance(p, Npc):
        return [p.id]
    return [x.id for x in PT.tutte(p)] if p.corpo_id is None else []


def _corpi(npcs: Iterable[Npc]) -> list[Npc]:
    return list(dict.fromkeys(PT.corpo(n) for n in npcs))


# ---------------------------------------------------------------- organizzazione e rango

def _org_detenute(db: Session, p: Any) -> list[dict]:
    col = _APP.get(type(p))
    ids = _voci_che_concedono(db, ORGANIZZAZIONE) if col is not None and p.id is not None else None
    if not ids:
        return []
    q = (select(Appartenenza.regno_id, Appartenenza.entrato_at, Voce.nome).join(Voce, Voce.id == Appartenenza.regno_id)
         .where(or_(*(col == i for i in _chi_riceve(db, p)), False), Appartenenza.regno_id.in_(ids))
         .order_by(Appartenenza.id))
    return list({rid: {"voce_id": rid, "tipo": ORGANIZZAZIONE, "nome": nome, "acquisito_at": at or ""}
                 for rid, at, nome in db.execute(q)}.values())


def _org_detentori(db: Session, rid: int) -> list:
    return _portatori(db, db.scalars(select(Appartenenza).where(Appartenenza.regno_id == rid)
                                     .order_by(Appartenenza.id)))


def _nome_rango(db: Session, rid: int) -> str:
    x = db.get(Rango, rid)
    if x is None:
        return "un rango"
    org = db.scalar(select(Voce.nome).where(Voce.id == x.regno_id))
    return f"{x.nome} ({org})" if org else x.nome


def _rango_detenute(db: Session, p: Any) -> list[dict]:
    col = _APP.get(type(p))
    ids = CN.esterne_che_concedono(db, RANGO) if col is not None and p.id is not None else None
    if not ids:
        return []
    q = (select(Appartenenza.rango_id, Appartenenza.entrato_at)
         .where(or_(*(col == i for i in _chi_riceve(db, p)), False), Appartenenza.rango_id.in_(ids))
         .order_by(Appartenenza.id))
    return [{"voce_id": None, "esterna": ("rango_id", rid), "tipo": RANGO, "nome": _nome_rango(db, rid),
             "acquisito_at": at or ""} for rid, at in db.execute(q)]


def _rango_detentori(db: Session, rid: int) -> list:
    return _portatori(db, db.scalars(select(Appartenenza).where(Appartenenza.rango_id == rid)
                                     .order_by(Appartenenza.id)))


# ---------------------------------------------------------------- possedimento e tipo di possedimento

def catena(db: Session, pid: int | None) -> list[int]:
    """**Il luogo e ogni luogo che lo contiene** (D525): [pid, il suo contenitore, il contenitore di quello, …], senza
    ripetere un luogo se i dati avessero un ciclo (il programma non ne scrive: `regni._contenitore`)."""
    out: list[int] = []
    while pid is not None and pid not in out:
        out.append(pid)
        pid = db.scalar(select(Possedimento.contenitore_id).where(Possedimento.id == pid))
    return out


def contenuti(db: Session, pids: Iterable[int]) -> set[int]:
    """I luoghi indicati e ogni luogo che vi sta dentro, a ogni profondità (D525), senza cicli."""
    visti: set[int] = set()
    fronte = {i for i in pids if i is not None}
    while fronte:
        visti |= fronte
        fronte = set(db.scalars(select(Possedimento.id).where(Possedimento.contenitore_id.in_(fronte)))) - visti
    return visti


def _luoghi(db: Session, p: Any) -> dict[str, list[int]]:
    """{stato: [id dei possedimenti]} di un portatore. **Chi vive in un luogo vive anche in ogni luogo che lo contiene**
    (D525: il quartiere e la città, `catena`); dove si trova è il luogo scritto. Oggi solo un PNG li ha."""
    if not isinstance(p, Npc) or p.corpo_id is not None:
        return {}
    out: dict[str, list[int]] = {}
    vive = [i for x in PT.tutte(p) if x.possedimento_id is not None for i in catena(db, x.possedimento_id)]  # D590
    if vive:
        out[VIVE] = list(dict.fromkeys(vive))
    if p.si_trova_id is not None:
        out[SI_TROVA] = [p.si_trova_id]
    return out


def di_chi_si_trova(db: Session, pid: int) -> list[dict]:
    """Ciò che quel luogo, e il suo tipo, concedono **a chi ci si trova**: le concessioni con i nomi. Lo legge chi ci lavora (D704),
    senza riceverle."""
    p = db.get(Possedimento, pid)
    if p is None:
        return []
    righe = []
    if pid in CN.esterne_che_concedono(db, POSSEDIMENTO):
        righe += CN.di_esterna(db, CN.fonte_esterna(db, POSSEDIMENTO, pid))
    if p.tipo_id in _voci_che_concedono(db, TIPO_POSSEDIMENTO):
        righe += CN.di_fonti(db, [p.tipo_id]).get(p.tipo_id, [])
    return [r for r in righe if r["vale_se"] == SI_TROVA]


def _pos_detenute(db: Session, p: Any) -> list[dict]:
    luoghi = _luoghi(db, p)
    ids = CN.esterne_che_concedono(db, POSSEDIMENTO) if luoghi else None
    if not ids:
        return []
    per: dict[int, list[str]] = {}
    for s, pids in luoghi.items():
        for pid in pids:
            if pid in ids:
                per.setdefault(pid, []).append(s)
    nomi = dict(db.execute(select(Possedimento.id, Possedimento.nome).where(Possedimento.id.in_(per))).tuples().all()) if per else {}
    return [{"voce_id": None, "esterna": ("possedimento_id", pid), "tipo": POSSEDIMENTO, "nome": nomi.get(pid, ""),
             "acquisito_at": "", "stati": stati} for pid, stati in per.items()]


def _pos_detentori_in(db: Session, pid: int, stato: str) -> list:
    """Chi vive nel possedimento (anche in un luogo che vi sta dentro, D525) o vi si trova."""
    if stato == VIVE:
        return _corpi(db.scalars(select(Npc).where(Npc.possedimento_id.in_(contenuti(db, [pid]))).order_by(Npc.id)))
    return list(db.scalars(select(Npc).where(Npc.si_trova_id == pid, Npc.corpo_id.is_(None)).order_by(Npc.id)))


def _pos_detentori(db: Session, pid: int) -> list:
    return _corpi(db.scalars(select(Npc).where(or_(
        Npc.possedimento_id.in_(contenuti(db, [pid])), and_(Npc.si_trova_id == pid, Npc.corpo_id.is_(None)))).order_by(Npc.id)))


def _nome_possedimento(db: Session, pid: int) -> str:
    p = db.get(Possedimento, pid)
    return p.nome if p is not None else "un possedimento"


def _tipo_detenute(db: Session, p: Any) -> list[dict]:
    luoghi = _luoghi(db, p)
    ids = _voci_che_concedono(db, TIPO_POSSEDIMENTO) if luoghi else None
    if not ids:
        return []
    tutti = {pid for pids in luoghi.values() for pid in pids}
    tipi = dict(db.execute(select(Possedimento.id, Possedimento.tipo_id)
                          .where(Possedimento.id.in_(tutti))).tuples().all())
    per: dict[int, list[str]] = {}
    for s, pids in luoghi.items():
        for pid in pids:
            if tipi.get(pid) in ids and s not in per.get(tipi[pid], []):
                per.setdefault(tipi[pid], []).append(s)
    nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(per))).tuples().all()) if per else {}
    return [{"voce_id": tid, "tipo": TIPO_POSSEDIMENTO, "nome": nomi.get(tid, ""), "acquisito_at": "",
             "stati": stati} for tid, stati in per.items()]


def _tipo_detentori_in(db: Session, tid: int, stato: str) -> list:
    luoghi = list(db.scalars(select(Possedimento.id).where(Possedimento.tipo_id == tid)))
    if stato == VIVE:  # D525: anche chi vive in un luogo dentro un possedimento di quel tipo
        return _corpi(db.scalars(select(Npc).where(Npc.possedimento_id.in_(contenuti(db, luoghi))).order_by(Npc.id)))
    return list(db.scalars(select(Npc).where(Npc.si_trova_id.in_(luoghi), Npc.corpo_id.is_(None)).order_by(Npc.id)))


def _tipo_detentori(db: Session, tid: int) -> list:
    visti, out = set(), []
    for s in STATI_LUOGO:
        for n in _tipo_detentori_in(db, tid, s):
            if n.id not in visti:
                visti.add(n.id)
                out.append(n)
    return out


# ---------------------------------------------------------------- il contesto: l'attività di adesso

# {"ctx": id del contesto, "nome": il suo nome, "chi": {(tipo, id): portatore}} mentre il tempo passa in quel contesto
_ATTIVITA: ContextVar[dict | None] = ContextVar("statisfy_attivita_in_corso", default=None)


def _chiave(p: Any) -> tuple[str, int]:
    return type(p).__name__, p.id


def _ctx_detenute(_db: Session, p: Any) -> list[dict]:
    a = _ATTIVITA.get()
    if not a or getattr(p, "id", None) is None or _chiave(p) not in a["chi"]:
        return []
    return [{"voce_id": a["ctx"], "tipo": CONTESTO, "nome": a["nome"], "acquisito_at": ""}]


def _ctx_detentori(_db: Session, cid: int) -> list:
    a = _ATTIVITA.get()
    return list(a["chi"].values()) if a and a["ctx"] == cid else []


def attivita_di(p: Any) -> int | None:
    """Il contesto in cui il portatore è adesso (mentre il tempo passa per lui), se c'è."""
    a = _ATTIVITA.get()
    return a["ctx"] if a and getattr(p, "id", None) is not None and _chiave(p) in a["chi"] else None


@contextmanager
def in_attivita(db: Session, portatori: Iterable[Any], contesto_id: int) -> Iterator[list[str]]:
    """**Il tempo passa in un contesto** (D510, D515): mentre dura, chi lo vive detiene il contesto come fonte. Le
    vincolate valgono (calcolate in lettura; le abilità hanno la loro istanza finché dura, `allinea`), le non
    vincolate si consegnano all'inizio. Alla fine (senza errori) tutto torna a ciò che vale fuori. Se il contesto
    non concede nulla non fa niente."""
    note: list[str] = []
    if contesto_id not in _voci_che_concedono(db, CONTESTO):
        yield note
        return
    chi = {_chiave(p): p for p in portatori if isinstance(p, (Character, Npc, CreaturaIstanza)) and p.id is not None}
    prima = {k: CN.istantanea(db, p) for k, p in chi.items()}
    tok = _ATTIVITA.set({"ctx": contesto_id, "nome": db.scalar(select(Voce.nome).where(Voce.id == contesto_id)) or "",
                         "chi": chi})
    riuscito = False
    try:
        for k, p in chi.items():
            note += CN.dopo_il_cambio(db, p, prima[k])
        yield note
        riuscito = True
    finally:
        _ATTIVITA.reset(tok)
        memo.dimentica(db)
    if riuscito:
        for p in chi.values():
            note += CN.allinea(db, p)


# ---------------------------------------------------------------- i cambi

@contextmanager
def cambio(db: Session, *portatori: Any, applicata_da: int | None = None, com_e: bool = False) -> Iterator[list[str]]:
    """**Ciò che il portatore detiene sta per cambiare** (entra o esce da un'organizzazione, cambia rango, vive o si
    trova altrove): dopo il blocco riceve ciò che le fonti nuove consegnano e le vincolate si allineano
    (`concessioni.dopo_il_cambio`). Se nessuna fonte del mondo concede nulla non legge niente. Rende le note.
    Di una personalità cambia ciò che ha il corpo (D590); `com_e` = i portatori come sono indicati, per chi separa una
    personalità dal suo corpo."""
    note: list[str] = []
    portatori = portatori if com_e else tuple(dict.fromkeys(PT.corpo(p) for p in portatori))
    chi = [p for p in portatori if isinstance(p, (Character, Npc, CreaturaIstanza)) and p.id is not None]
    if not chi or not qualcuna(db):
        yield note
        return
    prima = [CN.istantanea(db, p) for p in chi]
    yield note
    for p, pr in zip(chi, prima):
        note += CN.dopo_il_cambio(db, p, pr, applicata_da=applicata_da)
    db.info.setdefault(_NOTE, []).extend(note)


_NOTE = "fonti_mondo.note"


def note_raccolte(db: Session) -> list[str]:
    """Le note delle consegne dei cambi di questa richiesta («Marta riceve «Trattare»»), una volta sola: la rotta le
    restituisce come `note` e lo schermo le mostra come le altre consegne. Si svuotano leggendole."""
    return db.info.pop(_NOTE, [])


def abitanti(db: Session, possedimento_id: int) -> list:
    """Chi vive o si trova nel possedimento (oggi i PNG); chi vive in un luogo che vi sta dentro ci vive anche lui
    (D525)."""
    return _pos_detentori(db, possedimento_id)


def del_portatore(db: Session, p: Any) -> list[dict]:
    """**Ciò che il portatore ha dalle fonti del mondo** (le concessioni delle fonti che detiene adesso), per chi lo
    mostra: [{fonte, fonte_tipo, concessione_id, oggetto_id, oggetto, testo, vincolata}]. È anche ciò che il
    generatore propone a un PNG che nasce in quel contesto (D515, risposta 2): la prova di `in-blocco` lo mostra."""
    fonti = [f for f in CN.detenute(db, p) if f["tipo"] in TIPI]
    out: list[dict] = []
    for f in fonti:
        fonte = f["voce_id"] if f.get("voce_id") is not None else CN.fonte_esterna(db, f["tipo"], f["esterna"][1])
        righe = CN.di_fonte(db, db.get(Voce, fonte) if isinstance(fonte, int) else fonte)
        for r in righe:
            if CN.vale_nello_stato(f, r.get("vale_se")) and CN.vale_per_grado(db, p, r):
                out.append({"fonte": f["nome"], "fonte_tipo": f["tipo"], "concessione_id": r["id"],
                            "oggetto_id": r["oggetto_id"], "oggetto": r["oggetto"], "testo": r["testo"],
                            "vincolata": r["vincolata"]})
    return out


# ---------------------------------------------------------------- la dotazione: ciò che ogni PG ha dalla nascita (D527)

def _dotazioni_attive(db: Session) -> list[tuple[int, str]]:
    """[(id, nome)] delle dotazioni non archiviate, dalla più vecchia."""
    return memo.di_catalogo(db, "fonti_mondo.dotazioni", lambda: [tuple(r) for r in db.execute(
        select(Voce.id, Voce.nome).where(Voce.tipo == DOTAZIONE, Voce.stato != "archiviata").order_by(Voce.id))])


def _dot_detenute(db: Session, p: Any) -> list[dict]:
    if not isinstance(p, Character) or p.id is None:
        return []
    return [{"voce_id": vid, "tipo": DOTAZIONE, "nome": nome, "acquisito_at": ""}
            for vid, nome in _dotazioni_attive(db)]


def _dot_detentori(db: Session, voce_id: int) -> list:
    if voce_id not in dotazioni_attive(db):
        return []
    return list(db.scalars(select(Character).order_by(Character.id)))


def dotazioni_attive(db: Session) -> list[int]:
    return [vid for vid, _ in _dotazioni_attive(db)]


def concesse_alla_nascita(db: Session) -> list[dict]:
    """Ciò che le dotazioni danno a un PG che nasce (le righe di `concessioni.di_fonti`), per chi lo mostra prima."""
    ids = dotazioni_attive(db)
    per = CN.di_fonti(db, ids) if ids else {}
    return [r for vid in ids for r in per.get(vid, [])]


def alla_nascita(db: Session, c: Character, *, applicata_da: int | None = None) -> list[str]:
    """**Il PG nasce con ogni dotazione** (D527): riceve ciò che concedono, e indossa ciò che trova uno slot libero,
    come la dotazione della classe (D485). Si chiama dopo la classe: i suoi oggetti si indossano per primi."""
    from . import classi  # import locale: le classi sono una fonte come queste
    note: list[str] = []
    for vid in dotazioni_attive(db):
        note += CN.acquisita(db, c, vid, applicata_da=applicata_da)
        note += classi.indossa_la_dotazione(db, c, vid)
    return note


# ---------------------------------------------------------------- la registrazione

CN.registra_fonte(ORGANIZZAZIONE, _org_detenute, _org_detentori, una_consegna=True, editor=True)
CN.registra_fonte(RANGO, _rango_detenute, _rango_detentori, colonna="rango_id", nome=_nome_rango,
                  vincolata_proposta=True, una_consegna=True, editor=True)
CN.registra_fonte(DOTAZIONE, _dot_detenute, _dot_detentori, una_consegna=True, editor=True)
CN.registra_fonte(POSSEDIMENTO, _pos_detenute, _pos_detentori, stati=STATI_LUOGO, detentori_in=_pos_detentori_in,
                  colonna="possedimento_id", nome=_nome_possedimento, una_consegna=True, editor=True)
CN.registra_fonte(TIPO_POSSEDIMENTO, _tipo_detenute, _tipo_detentori, stati=STATI_LUOGO,
                  detentori_in=_tipo_detentori_in, una_consegna=True, editor=True)
CN.registra_fonte(CONTESTO, _ctx_detenute, _ctx_detentori, vincolata_proposta=True, una_consegna=True, editor=True)
