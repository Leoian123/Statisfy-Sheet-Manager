"""Il wizard Incantesimo e Miracolo per i giocatori: il giocatore compone un incantesimo o un miracolo con lo stesso
wizard della Forgia e lo manda al Master **come richiesta di decisione** (D6, D13, D16; app/richieste_abilita.py): un
incantesimo di tipo `incantesimo`, un miracolo di tipo `miracolo`. La bozza del wizard si traduce nel contenuto con soli
id (le sfere, il dio, il PG) e l'abilità esiste solo quando il Master la accetta, anche modificata, da
`POST /api/tickets/{id}/decisione`: la stessa via di ogni richiesta, con i tre esiti. Nessun requisito di classe, di Fede
o di favore.

- Il giocatore usa meta e anteprima ristrette: vede solo i suoi PG, non può assegnare né forzare.
- Le richieste di kind `incanto` scritte prima (con una rotta di approvazione propria) restano da leggere: la
  revisione 0053 ha chiuso come ritirate quelle ancora attive."""
import copy
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import classi, decisioni, forge, libreria_forgia, rules, statistiche
from .. import richieste_abilita as RA
from ..auth import current_user
from ..db import get_db
from ..models import Character, User
from . import forge as forge_router
from .journal import _clean_text
from .tickets import _CREATE_LOCK, _chars, _names, _out, check_limits

# Montato dentro il router delle richieste (fondo di tickets.py): /api/tickets/incanti/...
router = APIRouter(prefix="/incanti", tags=["incanti"])

MagicKind = Literal["spells", "miracles"]
KIND_NAME = {"spells": "Incantesimo", "miracles": "Miracolo"}
# Campi che decide solo il Master: il giocatore non assegna e non forza
_MASTER_ONLY = ("assign", "force")


class IncantoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: MagicKind
    draft: dict[str, Any] = Field(default_factory=dict)
    note: str = Field("", max_length=2000)


class PreviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: MagicKind
    draft: dict[str, Any] = Field(default_factory=dict)


# ---------- Contesto ristretto al giocatore ----------
def _own_chars(db: Session, user: User) -> list[Character]:
    q = select(Character).order_by(Character.id)
    if user.role != "master":
        q = q.where(Character.owner_id == user.id)
    return list(db.scalars(q).unique())


def _ctx(db: Session, chars: list[Character]) -> dict:
    """Come il contesto della Forgia, ma con i soli PG indicati (il giocatore non vede le schede degli altri) e senza
    i nomi del catalogo delle abilità: chiedere un incantesimo che esiste già non è un errore (D1: la definizione è
    una sola, e l'approvazione usa quella)."""
    return {"chars": [forge_router._char_ctx(c) for c in chars],
            "library": libreria_forgia.per_contesto(db, ("spells", "miracles")), "stat_catalog": statistiche.mappa(db),
            **forge_router.magia_ctx(db)}


def _player_draft(draft: dict, char_id: Any) -> dict:
    d = copy.deepcopy(draft)
    for k in _MASTER_ONLY:
        d.pop(k, None)
    d["assign"], d["force"] = False, False
    d["charId"] = str(char_id) if char_id not in (None, "") else ""
    return d


def _char_of(db: Session, user: User, draft: dict) -> Character:
    raw = draft.get("charId")
    try:
        cid = int(raw)
    except (TypeError, ValueError):
        raise HTTPException(422, "Scegli il personaggio che imparerà l'incantesimo.") from None
    c = db.get(Character, cid)
    if c is None or (user.role != "master" and c.owner_id != user.id):
        raise HTTPException(404, "Personaggio non trovato.")
    return c


def _card(kind: str, draft: dict, ctx: dict) -> tuple[dict, list[str]]:
    """Riepilogo per la richiesta (nome, sintesi, effetto, meccanica, requisiti non soddisfatti) o gli errori dei passi."""
    entry, err = forge.build(kind, draft, ctx)
    if entry is None:
        return {}, [err or "Bozza non valida."]
    comp = forge.WIZARDS[kind]["compute"](draft, ctx)
    if kind == "spells":
        # SCHEMA §7, punto 4: «mancante» non esiste più. Il grado in ogni sfera e il confronto con il livello di
        # lancio sono informazioni (`info`); l'overcast si calcola al lancio, sul nodo scelto (D30).
        info = [f"{r['s']}: grado {r['has']}, livello di lancio {r['rec']}" if r.get("studiata")
                else f"{r['s']}: non ancora studiata, livello di lancio {r['rec']}" for r in comp.get("reqs") or []]
        issues = [] if comp.get("can_skill") else ["Improvvisato: non diventa una skill"]
    else:
        info = []
        issues = [forge.cap(i) for i in comp.get("issues") or []]
    mech = comp.get("mech") or {}
    return {"name": entry["name"], "type": KIND_NAME[kind], "summary": entry.get("summary", ""), "effect": entry.get("effect", ""),
            "mech_text": mech.get("text", ""), "issues": issues, "info": info}, []


# ---------- Giocatore ----------
@router.get("/meta")
def meta(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Opzioni dei wizard Incantesimo e Miracolo: costanti delle regole e i soli PG di chi chiede."""
    m = forge_router.meta(db)
    chars = _own_chars(db, user)
    nomi_classe = classi.nomi_attuali(db)
    return {**m,
            "kinds": [k for k in m["kinds"] if k["key"] in ("spells", "miracles")],
            "steps": {k: v for k, v in m["steps"].items() if k in ("spells", "miracles")},
            "characters": [{"id": c.id, "name": c.name, "level": c.level, "classe": nomi_classe.get(c.id, ""),
                            "exp_pct": rules.clean(rules.num(c.exp_pct))} for c in chars],
            "library_skills": [], "known_titles": [], "races": [], "classes": [], "assignable": []}


@router.post("/preview")
def preview(data: PreviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Validazione per passo e numeri della bozza, come nella Forgia, sui soli PG di chi chiede."""
    chars = _own_chars(db, user)
    d = _player_draft(data.draft, data.draft.get("charId"))
    if d["charId"] and not any(str(c.id) == d["charId"] for c in chars):
        d["charId"] = ""
    return forge.preview(data.kind, d, _ctx(db, chars))


def contenuto_miracolo(db: Session, c: Character, d: dict) -> dict:
    """Il contenuto della richiesta `miracolo` (app/richieste_abilita.ContenutoMiracolo) dalla bozza del wizard: il dio
    e il PG per id, la definizione da creare e ciò che del wizard resta nella libreria della Forgia (`forgia`)."""
    ctx = _ctx(db, [c])
    entry, err = forge.build("miracles", d, ctx)
    if entry is None:
        raise HTTPException(422, err or "Bozza non valida.")
    return {"nome": entry["name"], "descrizione": entry.get("effect") or "", "dio_id": entry["dio_id"],
            "potenza_a": entry.get("potenza_a"), "potenza_b": entry.get("potenza_b"),
            "potenza_c": entry.get("potenza_c"), "mech": entry.get("mech"),
            "pg_id": c.id,
            "forgia": {"natura": str(entry.get("nature") or ""), "livello": entry["level"], "costo": entry["cost"],
                       "ricarica": entry["cd"], "voti": [str(v)[:200] for v in entry.get("vows") or []][:20],
                       "contro": str(entry.get("against") or ""), "contro_nota": entry.get("againstNote") or ""}}


def contenuto_incantesimo(db: Session, c: Character, d: dict) -> dict:
    """Il contenuto della richiesta `incantesimo` (app/richieste_abilita.ContenutoIncantesimo) dalla bozza del wizard:
    le sfere e il PG per id, la definizione da creare e ciò che del wizard resta nella libreria della Forgia."""
    entry, err = forge.build("spells", d, _ctx(db, [c]))
    if entry is None:
        raise HTTPException(422, err or "Bozza non valida.")
    if any(s.get("sfera_id") is None for s in entry.get("spheres") or []):
        raise HTTPException(422, "Una sfera dell'incantesimo non è nel catalogo.")
    intero = lambda v, a, b: int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v).is_integer() and a <= v <= b else None
    return {"nome": entry["name"], "descrizione": entry.get("effect") or "",
            "sfere": [{"sfera_id": s["sfera_id"], "ruolo": str(s.get("role") or "")[:120], "traverso": bool(s.get("traverso"))}
                      for s in entry.get("spheres") or []],
            "livello_lancio": intero(entry.get("castLevel"), 1, 10), "efficacia": intero(entry.get("efficacy"), 1, 999),
            "mech": entry.get("mech"), "pg_id": c.id,
            "forgia": {"origine": str(entry.get("origin") or "")[:40], "combo": bool(entry.get("combo")),
                       "livello": intero(entry.get("level"), 1, 10) or 1,
                       "metamagia": [str(m)[:200] for m in entry.get("metamagic") or []][:20],
                       "ambiente": dict(entry.get("env") or {}), "costo": int(entry.get("cost") or 0),
                       "turni": int(entry.get("castTurns") or 0), "ricarica": int(entry.get("cd") or 0),
                       "backlash": dict(entry.get("backlash") or {})}}


def _richiedi_incantesimo(db: Session, user: User, data: IncantoIn):
    c = _char_of(db, user, data.draft)
    d = _player_draft(data.draft, c.id)
    try:
        t = RA.proponi_incantesimo(db, user, contenuto_incantesimo(db, c, d), _clean_text(data.note).strip())
    except RA.NonPermesso:
        raise HTTPException(404, "Personaggio non trovato.") from None
    except decisioni.DecisioneNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _out(t, _names(db), _chars(db), user)


def _richiedi_miracolo(db: Session, user: User, data: IncantoIn):
    c = _char_of(db, user, data.draft)
    d = _player_draft(data.draft, c.id)
    try:
        t = RA.proponi_miracolo(db, user, contenuto_miracolo(db, c, d), _clean_text(data.note).strip())
    except RA.NonPermesso:
        raise HTTPException(404, "Personaggio non trovato.") from None
    except decisioni.DecisioneNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return _out(t, _names(db), _chars(db), user)


@router.post("", status_code=201)
def create(data: IncantoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Invia la bozza al Master come **richiesta di decisione** (D6, D13): un incantesimo di tipo `incantesimo`, un
    miracolo di tipo `miracolo` (D16). L'esito passa da `POST /api/tickets/{id}/decisione`, come per ogni richiesta."""
    with _CREATE_LOCK:
        check_limits(db, user)
        if data.kind == "miracles":
            return _richiedi_miracolo(db, user, data)
        c = _char_of(db, user, data.draft)
        d = _player_draft(data.draft, c.id)
        _, errs = _card("spells", d, _ctx(db, [c]))
        if errs:
            raise HTTPException(422, errs[0])
        return _richiedi_incantesimo(db, user, data)
