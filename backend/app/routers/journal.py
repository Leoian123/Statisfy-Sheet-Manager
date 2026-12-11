"""Diario dell'avventuriero: appunti in stile blog dei giocatori, con allegati (tiri, oggetti, titoli, abilità,
talenti, missioni) salvati come istantanee. Titoli, abilità e talenti sono quelli del catalogo che il PG possiede e
si indicano per id (D107); il tipo dell'allegato di un'abilità resta `skill`. Una missione (allegato `quest`) si
indica per id fra quelle che il PG conosce (D255, app/missioni.py), mai per nome.

Visibilità: "privato" = solo l'autore (nemmeno il Master); "gruppo" = tutti gli utenti della campagna.
Solo l'autore modifica; il Master può eliminare le pagine "gruppo" (moderazione), mai leggere quelle private.
Gli allegati li risolve il server: il client manda solo {kind, ref} e non può inventare etichette o tiri altrui.

La data di gioco (D389): una pagina nuova prende l'ora di gioco di adesso (`ora_gioco`, o quella mandata); l'autore
la corregge (per raccontare un giorno passato). `data_gioco` è quell'ora letta nei calendari. Le pagine di prima non
l'hanno."""
import threading
import unicodedata
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import String, and_, case, cast, func, or_, select, true
from sqlalchemy.orm import Session

from .. import calendari, config, presenti, tempo
from ..vocabolari import LIMITI_DIARIO
from ..accesso import pg_visibile
from ..auth import current_user
from ..db import get_db
from .. import abilita as AB
from .. import oggetti as OGG
from .. import pg_abilita as PGA
from .. import talenti as TAL
from .. import titoli as TIT
from ..models import Campaign, Character, JournalEntry, Roll, User
from .. import missioni as MS
from .. import rules
from .. import risposte as RISP

router = APIRouter(prefix="/api/journal", tags=["journal"])

Visibility = Literal["privato", "gruppo"]
AttachKind = Literal["roll", "item", "title", "skill", "talent", "quest", "png"]
# D524: i limiti del diario stanno in app/vocabolari.py, che li manda anche al client (`GET /api/rules`)
MAX_ATTACH, MAX_TAGS, TAG_MAX = LIMITI_DIARIO["attachments"], LIMITI_DIARIO["tags"], LIMITI_DIARIO["tag"]
TITOLO_MAX, CORPO_MAX = LIMITI_DIARIO["title"], LIMITI_DIARIO["body"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


_KEEP_FORMAT = {"\u200d"}  # zero-width joiner: serve alle emoji composte


def _clean_text(s: str) -> str:
    """Normalizza gli a capo e toglie: caratteri di controllo (C0/C1, tranne a capo e tab), surrogati isolati e
    caratteri di formato invisibili (override bidi come U+202E, zero-width U+200B, BOM…)."""
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    out = []
    for ch in s:
        if ch in "\n\t":
            out.append(ch)
            continue
        cat = unicodedata.category(ch)
        if cat in ("Cc", "Cs") or (cat == "Cf" and ch not in _KEEP_FORMAT):
            continue
        out.append(ch)
    return "".join(out)


class AttachIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: AttachKind
    ref: str = Field(min_length=1, max_length=120)


class EntryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=TITOLO_MAX)
    body: str = Field("", max_length=CORPO_MAX)
    tags: list[str] = Field(default_factory=list, max_length=MAX_TAGS)
    char_id: int | None = None
    visibility: Visibility = "privato"
    pinned: bool = False
    attachments: list[AttachIn] = Field(default_factory=list, max_length=MAX_ATTACH)
    ora_gioco: int | None = Field(None, ge=0)  # D389: senza, l'ora di gioco di adesso

    @field_validator("tags")
    @classmethod
    def _tags(cls, v: list[str]) -> list[str]:
        out: list[str] = []
        for t in v:
            t = " ".join(_clean_text(str(t)).split()).lower()[:TAG_MAX].strip()
            if t and t not in out:
                out.append(t)
        return out


class EntryPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int | None = None  # versione letta: se nel frattempo è cambiata → 409
    title: str | None = Field(None, min_length=1, max_length=TITOLO_MAX)
    body: str | None = Field(None, max_length=CORPO_MAX)
    tags: list[str] | None = Field(None, max_length=MAX_TAGS)
    char_id: int | None = None
    visibility: Visibility | None = None
    pinned: bool | None = None
    attachments: list[AttachIn] | None = Field(None, max_length=MAX_ATTACH)
    ora_gioco: int | None = Field(None, ge=0)  # D389: l'autore corregge la data di gioco della pagina

    @field_validator("tags")
    @classmethod
    def _tags(cls, v: list[str] | None) -> list[str] | None:
        return None if v is None else EntryIn._tags(v)


def _session(db: Session) -> int:
    c = db.scalar(select(Campaign).order_by(Campaign.id))
    return c.session if c else 1


def _char_for(db: Session, user: User, char_id: int | None) -> Character | None:
    """PG a cui legare la pagina: deve essere dell'utente (il Master può usarne uno qualsiasi)."""
    return pg_visibile(db, user, char_id) if char_id is not None else None


def _short(s: object, n: int = 300) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def _id(ref: str) -> int | None:
    """L'id scritto in `ref` (titoli, abilità e talenti si allegano per id), o None se non è un id."""
    r = ref.strip()
    return int(r) if r.isascii() and r.isdigit() and len(r) < 19 else None


def _abilita_detail(v: dict) -> str:
    """Il dettaglio dell'istantanea di un'abilità: che cos'è, a che grado la usa, la sua descrizione."""
    return " · ".join(x for x in (AB.NOMI_TIPI.get(v["tipo"], ""), f"Grado {v['grado_abilita']}",
                                  v["descrizione"]) if x)


def _missione_detail(m) -> str:
    """Il dettaglio dell'istantanea di una missione: livello consigliato e descrizione."""
    return " · ".join(x for x in (f"Livello {m.livello_consigliato}" if m.livello_consigliato else "",
                                  m.descrizione or "") if x)


def _oggetto_detail(v: dict) -> str:
    """Il dettaglio dell'istantanea di un oggetto: quante copie e la descrizione della sua definizione."""
    return " · ".join(x for x in (f"×{v['quantita']}" if v["quantita"] > 1 else "", v["descrizione"]) if x)


def _resolve(db: Session, user: User, char: Character | None, a: AttachIn, visibility: str) -> dict:
    """Istantanea di un allegato, verificata sul server."""
    if a.kind == "roll":
        try:
            rid = int(a.ref)
        except ValueError:
            raise HTTPException(422, "Tiro allegato non valido.")
        r = db.get(Roll, rid) if 0 < rid < 2 ** 62 else None
        if r is None:
            raise HTTPException(422, f"Tiro {a.ref} non trovato.")
        if user.role != "master":
            owner = db.get(Character, r.char_id) if r.char_id is not None else None
            if r.secret or owner is None or owner.owner_id != user.id:
                raise HTTPException(422, f"Tiro {a.ref} non trovato.")
        if r.secret and visibility != "privato":
            raise HTTPException(422, "Un tiro segreto si allega solo a una pagina privata.")
        rc = db.get(Character, r.char_id) if r.char_id is not None else None
        who = rc.name if rc else "Master"
        mods = r.total - r.natural  # tutti i bonus allegati: abilità, titoli e talenti stanno in tabelle loro
        detail = f"{who}: d100 {r.natural}" + (f" {'+' if mods >= 0 else '−'}{abs(mods)} = {r.total}" if mods else "")
        if r.call:
            detail += f" · {r.call}"
        if r.crit:
            detail += f" · {r.crit}"
        return {"kind": "roll", "ref": str(r.id), "label": _short(r.reason or "Tiro libero", 120), "detail": _short(detail),
                "rarity": None, "at": r.created_at}
    if a.kind == "png":
        # PNG o persona della mappa dei legami, come la conosce il PG della pagina (il Master: tutti)
        from .legami import nodi_noti
        n = next((x for x in nodi_noti(db, user, char.id if char else None) if x["key"] == a.ref.strip()), None)
        if n is None:
            raise HTTPException(422, "Questa persona non è nella mappa dei legami del personaggio." if char or user.role == "master"
                                else "Per allegare una persona della mappa scegli il personaggio della pagina.")
        detail = "PNG" if n["tipo"] == "png" else "Persona scritta a mano"
        if n.get("sotto"):
            detail += f" · {n['sotto']}"
        return {"kind": "png", "ref": n["key"], "label": _short(n["nome"], 120), "detail": _short(detail), "rarity": None}
    if a.kind == "quest":
        # D255: una missione per id, fra quelle che il PG della pagina conosce (il Master: tutte; senza PG: quelle che
        # conosce uno dei PG dell'autore). L'allegato è una fotografia: titolo e rarità di adesso
        mid = _id(a.ref)
        m = next((x for x in MS.note(db, user, char) if x.id == mid), None) if mid is not None else None
        if m is None:
            raise HTTPException(422, "Missione allegata non trovata.")
        return {"kind": "quest", "ref": str(m.id), "label": _short(m.titolo, 120), "detail": _short(_missione_detail(m)),
                "rarity": rules.rarita_nome(m.rarita) or None}
    if char is None:
        raise HTTPException(422, "Per allegare oggetti, titoli, abilità o talenti scegli il personaggio della pagina.")
    # Talenti (passo 10), titoli e abilità (D107) si scelgono fra le entità del catalogo che il PG possiede, per id.
    # L'allegato resta una fotografia (nome, rarità e descrizione di adesso).
    if a.kind == "talent":
        tid = _id(a.ref)
        t = next((x for x in TAL.di(db, char) if x["talento_id"] == tid), None) if tid is not None else None
        if t is None:
            raise HTTPException(422, f"{char.name} non ha il talento allegato.")
        return {"kind": "talent", "ref": str(t["talento_id"]), "label": _short(t["nome"], 120),
                "detail": _short(t["descrizione"]), "rarity": t["rarita_nome"] or None}
    if a.kind == "title":
        tid = _id(a.ref)
        t = next((x for x in TIT.di(db, char) if x["titolo_id"] == tid), None) if tid is not None else None
        if t is None:
            raise HTTPException(422, f"{char.name} non ha il titolo allegato.")
        return {"kind": "title", "ref": str(t["titolo_id"]), "label": _short(t["nome"], 120),
                "detail": _short(t["descrizione"]), "rarity": t["rarita_nome"] or None}
    if a.kind == "skill":
        # `ref` = l'id dell'istanza (`pg_abilita`): la voce della scheda, con il grado a cui il PG la usa adesso
        iid = _id(a.ref)
        v = next((x for x in PGA.di(db, char) if x["id"] == iid), None) if iid is not None else None
        if v is None:
            raise HTTPException(422, f"{char.name} non ha l'abilità allegata.")
        return {"kind": "skill", "ref": str(v["id"]), "label": _short(v["nome"], 120),
                "detail": _short(_abilita_detail(v)), "rarity": None}
    if a.kind == "item":
        # `ref` = l'id dell'istanza dell'oggetto (D163): la copia che il PG porta, con il nome della sua definizione
        iid = _id(a.ref)
        v = next((x for x in OGG.di(db, char) if x["id"] == iid), None) if iid is not None else None
        if v is None:
            raise HTTPException(422, f"{char.name} non ha l'oggetto allegato.")
        return {"kind": "item", "ref": str(v["id"]), "label": _short(v["nome"], 120),
                "detail": _short(_oggetto_detail(v)), "rarity": None}
    raise HTTPException(422, "Allegato sconosciuto.")


# gli allegati che indicano un'entità per id: se non c'è più (o era scritta prima delle entità, come una quest per nome)
# l'istantanea già salvata resta com'era
PER_ID = ("title", "skill", "talent", "item", "quest")


def _attachments(db: Session, user: User, char: Character | None, items: list[AttachIn], visibility: str,
                 gia: list[dict] | None = None) -> list[dict]:
    """Le istantanee degli allegati inviati. `gia` = quelli già salvati sulla pagina che si sta modificando: un
    titolo, un'abilità o un talento che il PG non ha più (o scritto sulla scheda prima del catalogo, D107) resta
    com'era, perché un allegato è una fotografia; non si può però aggiungerne uno che non si possiede."""
    prima = {(x.get("kind"), str(x.get("ref", "")).strip().lower()): x for x in gia or [] if isinstance(x, dict)}
    out, seen = [], set()
    for a in items:
        try:
            snap = _resolve(db, user, char, a, visibility)
        except HTTPException:
            snap = prima.get((a.kind, a.ref.strip().lower())) if a.kind in PER_ID else None
            if snap is None:
                raise
        key = (snap["kind"], snap["ref"].lower())
        if key not in seen:
            seen.add(key)
            out.append(snap)
    return out


_CREATE_LOCK = threading.Lock()  # conteggio + inserimento atomici (un solo worker, vedi docs/DEPLOY.md)


def _like(q: str) -> str:
    return "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _visible(user: User):
    return or_(JournalEntry.author_id == user.id, JournalEntry.visibility == "gruppo")


def _entry_out(db: Session, e: JournalEntry, names: dict[int, str], chars: dict[int, str], user: User) -> dict:
    return {"id": e.id, "author_id": e.author_id, "author_name": names.get(e.author_id, "—"), "mine": e.author_id == user.id,
            "char_id": e.char_id, "char_name": chars.get(e.char_id) if e.char_id else None,
            "title": e.title, "body": e.body, "tags": e.tags or [], "attachments": e.attachments or [],
            "visibility": e.visibility, "pinned": bool(e.pinned), "session": e.session,
            "ora_gioco": e.ora_gioco, "data_gioco": calendari.leggi(db, e.ora_gioco) if e.ora_gioco is not None else None,
            "created_at": e.created_at, "updated_at": e.updated_at, "version": e.version}


def _maps(db: Session) -> tuple[dict[int, str], dict[int, str]]:
    names = {u.id: u.display_name for u in db.scalars(select(User))}
    chars = {c.id: c.name for c in db.scalars(select(Character))}
    return names, chars


def _get(db: Session, user: User, entry_id: int) -> JournalEntry:
    e = db.get(JournalEntry, entry_id)
    if e is None or (e.author_id != user.id and e.visibility != "gruppo"):
        raise HTTPException(404, "Pagina non trovata.")
    return e


@router.get("", responses=RISP.forma(RISP.JournalList))
def list_entries(scope: Literal["tutto", "miei", "gruppo"] = "tutto", char_id: int | None = None,
                 tag: str | None = Query(None, max_length=TAG_MAX), q: str | None = Query(None, max_length=100),
                 limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0, le=100000),
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Pagine visibili dall'utente, fissate in cima e poi dalla più recente. Filtri: autore, PG, tag, testo."""
    cond = [_visible(user)]
    if scope == "miei":
        cond.append(JournalEntry.author_id == user.id)
    elif scope == "gruppo":
        cond.append(JournalEntry.visibility == "gruppo")
    if char_id is not None:
        cond.append(JournalEntry.char_id == char_id)
    if tag and tag.strip():
        je = func.json_each(JournalEntry.tags).table_valued("value")
        cond.append(select(1).select_from(je).where(je.c.value == tag.strip().lower()).exists())
    if q and q.strip():
        pat = _like(q.strip().lower())
        cond.append(or_(*(func.lower(col).like(pat, escape="\\") for col in
                          (JournalEntry.title, JournalEntry.body, cast(JournalEntry.tags, String),
                           cast(JournalEntry.attachments, String)))))
    # Filtri, conteggio e pagina in SQL: niente righe caricate in memoria oltre la pagina richiesta
    total = db.scalar(select(func.count()).select_from(JournalEntry).where(*cond)) or 0
    # Solo le proprie pagine fissate salgono in cima: quelle degli altri non scavalcano le tue
    own_pin = case((and_(JournalEntry.pinned.is_(True), JournalEntry.author_id == user.id), 1), else_=0)
    rows = db.scalars(select(JournalEntry).where(*cond)
                      .order_by(own_pin.desc(), JournalEntry.created_at.desc(), JournalEntry.id.desc())
                      .limit(limit).offset(offset))
    je = func.json_each(JournalEntry.tags).table_valued("value")
    all_tags = sorted({str(t) for t in db.scalars(select(je.c.value).select_from(JournalEntry).join(je, true())
                                                  .where(_visible(user)).distinct().limit(500)) if t is not None})
    names, chars = _maps(db)
    return {"total": total, "tags": all_tags, "items": [_entry_out(db, e, names, chars, user) for e in rows]}


@router.get("/attachables", responses=RISP.forma(RISP.Attachables))
def attachables(char_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Cosa si può allegare: tiri recenti del PG, oggetti, le missioni che il PG conosce, e i titoli, le abilità e
    i talenti del catalogo che il PG possiede (per id)."""
    char = _char_for(db, user, char_id)
    out: dict[str, list[dict]] = {k: [] for k in ("roll", "item", "title", "skill", "talent", "quest", "png")}
    from .legami import nodi_noti
    out["png"] = [{"ref": n["key"], "label": n["nome"], "rarity": None,
                   "detail": "PNG" if n["tipo"] == "png" else "Persona scritta a mano"}
                  for n in nodi_noti(db, user, char.id if char else None)][:300]
    if char is not None:
        for r in db.scalars(select(Roll).where(Roll.char_id == char.id, Roll.secret.is_(False))
                            .order_by(Roll.id.desc()).limit(30)):
            out["roll"].append({"ref": str(r.id), "label": r.reason or "Tiro libero",
                                "detail": f"d100 {r.natural} → {r.total}" + (f" · {r.crit}" if r.crit else ""), "at": r.created_at})
        # gli oggetti: le istanze che il PG porta, per id (D163)
        out["item"] = [{"ref": str(x["id"]), "label": x["nome"], "rarity": None, "detail": _short(_oggetto_detail(x), 80)}
                       for x in OGG.di(db, char)]
        # titoli, abilità e talenti: le entità del catalogo che il PG possiede, per id (D107)
        out["title"] = [{"ref": str(t["titolo_id"]), "label": t["nome"], "rarity": t["rarita_nome"] or None,
                         "detail": _short(t["descrizione"], 80)} for t in TIT.di(db, char)]
        out["skill"] = [{"ref": str(v["id"]), "label": v["nome"], "rarity": None, "detail": _short(_abilita_detail(v), 80)}
                        for v in PGA.di(db, char)]
        out["talent"] = [{"ref": str(t["talento_id"]), "label": t["nome"], "rarity": t["rarita_nome"] or None,
                          "detail": _short(t["descrizione"], 80)} for t in TAL.di(db, char)]
    # D255: le missioni che il PG conosce (il Master: tutte), per id
    out["quest"] = [{"ref": str(m.id), "label": m.titolo, "rarity": rules.rarita_nome(m.rarita) or None,
                     "detail": _short(_missione_detail(m), 80)} for m in MS.note(db, user, char)]
    return out


@router.post("", status_code=201, responses=RISP.forma(RISP.JournalEntry, 201))
def create_entry(data: EntryIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    with _CREATE_LOCK:
        return _create_entry(data, user, db)


def _create_entry(data: EntryIn, user: User, db: Session):
    n = db.scalar(select(func.count()).select_from(JournalEntry).where(JournalEntry.author_id == user.id)) or 0
    if n >= config.JOURNAL_MAX_ENTRIES:
        raise HTTPException(422, f"Hai raggiunto il massimo di {config.JOURNAL_MAX_ENTRIES} pagine: eliminane qualcuna.")
    title = " ".join(_clean_text(data.title).split())
    if not title:
        raise HTTPException(422, "Il titolo è obbligatorio.")
    char = _char_for(db, user, data.char_id)
    now = _now()
    e = JournalEntry(author_id=user.id, char_id=char.id if char else None, title=title, body=_clean_text(data.body).strip(),
                     tags=data.tags, visibility=data.visibility, pinned=data.pinned, session=_session(db),
                     # D472: la pagina di un PG prende il suo presente
                     ora_gioco=data.ora_gioco if data.ora_gioco is not None
                     else (presenti.presente(db, char) if char else tempo.ora_di_gioco(db)),
                     attachments=_attachments(db, user, char, data.attachments, data.visibility),
                     created_at=now, updated_at=now)
    db.add(e)
    db.commit()
    names, chars = _maps(db)
    return _entry_out(db, e, names, chars, user)


@router.get("/{entry_id}", responses=RISP.forma(RISP.JournalEntry))
def get_entry(entry_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    names, chars = _maps(db)
    return _entry_out(db, _get(db, user, entry_id), names, chars, user)


@router.patch("/{entry_id}", responses=RISP.forma(RISP.JournalEntry))
def patch_entry(entry_id: int, data: EntryPatch, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = _get(db, user, entry_id)
    if e.author_id != user.id:
        raise HTTPException(403, "Solo l'autore modifica la sua pagina.")
    if data.version is not None and data.version != e.version:
        raise HTTPException(409, "La pagina è stata modificata in un'altra sessione: ricarica e riprova.")
    f = data.model_dump(exclude_unset=True)
    if "title" in f and data.title is not None:
        title = " ".join(_clean_text(data.title).split())
        if not title:
            raise HTTPException(422, "Il titolo è obbligatorio.")
        e.title = title
    if "body" in f and data.body is not None:
        e.body = _clean_text(data.body).strip()
    if "tags" in f and data.tags is not None:
        e.tags = data.tags
    if "pinned" in f and data.pinned is not None:
        e.pinned = data.pinned
    if "ora_gioco" in f and data.ora_gioco is not None:
        e.ora_gioco = data.ora_gioco
    if "visibility" in f and data.visibility is not None:
        e.visibility = data.visibility
    if "char_id" in f:
        e.char_id = _char_for(db, user, data.char_id).id if data.char_id is not None else None
    char = db.get(Character, e.char_id) if e.char_id else None
    if "attachments" in f and data.attachments is not None:
        e.attachments = _attachments(db, user, char, data.attachments, e.visibility, e.attachments)
    elif e.visibility != "privato" and any(a.get("kind") == "roll" and _is_secret(db, a) for a in e.attachments or []):
        raise HTTPException(422, "Un tiro segreto si allega solo a una pagina privata.")
    e.updated_at = _now()
    db.commit()
    names, chars = _maps(db)
    return _entry_out(db, e, names, chars, user)


def _is_secret(db: Session, a: dict) -> bool:
    try:
        r = db.get(Roll, int(a.get("ref")))
    except (TypeError, ValueError):
        return False
    return bool(r and r.secret)


@router.delete("/{entry_id}", status_code=204)
def delete_entry(entry_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = _get(db, user, entry_id)
    if e.author_id != user.id and user.role != "master":
        raise HTTPException(403, "Solo l'autore (o il Master per le pagine del gruppo) elimina una pagina.")
    db.delete(e)
    db.commit()
    return Response(status_code=204)
