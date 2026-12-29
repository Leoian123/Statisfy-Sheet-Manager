"""Tavolo da gioco (plancia): tiri d100 e richieste di tiro del Master.
Il risultato del d100 lo genera il server con un generatore crittografico (`secrets`): il client riceve
tens/units/natural/total e anima i dadi fino a quei valori, così il giocatore non può truccare il tiro.

Passo 7c (D10, D59): il bonus di un'abilità allegato a un tiro indica **un'istanza del catalogo** con il suo id
(`kind: "Abilità"`, `istanza_id`): è un nodo, salvato in `roll_nodo` con una foreign key vera (app/uso.py). Il nome
si legge dal catalogo quando il tiro si mostra. Le skill scritte sulla scheda non si allegano più.
Passo 9 (D59): allo stesso modo un **titolo** si allega con l'id di un titolo del catalogo che il PG possiede
(`kind: "Titolo"`, `titolo_id`), salvato in `roll_titolo` (app/titoli.py). I titoli scritti sulla scheda prima del
catalogo non si allegano più.
Passo 10 (D18, D59): lo stesso per un **talento** (`kind: "Talento"`, `talento_id`), salvato in `roll_talento`
(app/talenti.py). I talenti scritti sulla scheda prima del catalogo non si allegano più, e nessun talento è
riconosciuto dal nome. Il Bonus Fortuna resta una voce a parte (`kind: "Fortuna"`): è un valore derivato della
scheda, non un'entità.
D499: un **oggetto** posseduto si allega con l'id della copia (`kind: "Oggetto"`, `istanza_id`), salvato in
`roll_oggetto`; un **valore derivato** della scheda (Furtività, Lettura…) con la sua chiave (`kind: "Derivata"`,
`key`), salvato nelle voci del tiro come la Fortuna. La richiesta porta la soglia e la dichiarazione; il tiro mostra
l'esito calcolato e le rettifiche del Master (app/esito_tiro.py).
D504: ogni tiro ricorda l'ora del mondo (`ora_gioco`: il presente del PG, l'orologio per il Master); `GET
/api/table/campagna` dà a ogni utente il nome della campagna per l'intestazione."""
import secrets
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .. import esito_tiro as ESI
from .. import presenti, rules, sessioni
from .. import talenti as TAL
from .. import titoli as TIT
from .. import uso as USO
from .. import risposte as RISP
from ..accesso import ids_suoi, pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, Roll, RollRequest, User
from ..serialize import rules_input

router = APIRouter(prefix="/api/table", tags=["table"])

ModKind = Literal["Abilità", "Titolo", "Talento", "Fortuna", "Oggetto", "Derivata"]
ABILITA = "Abilità"
TITOLO = "Titolo"
TALENTO = "Talento"
FORTUNA = "Fortuna"
OGGETTO = "Oggetto"
DERIVATA = "Derivata"
Call = Literal["sopra", "sotto"]
FORTUNA_NAME = "Bonus Fortuna sui tiri"
MAX_MODS = 30


class ModIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: ModKind
    name: str = Field("", max_length=100)  # solo per «Fortuna»: la voce del Bonus Fortuna. Per il resto non serve
    istanza_id: int | None = None  # «Abilità»: l'istanza del catalogo che il PG conosce (il nodo, D10); «Oggetto»: la copia posseduta
    key: str | None = Field(None, max_length=60)  # «Derivata»: la chiave del valore derivato della scheda (D499)
    titolo_id: int | None = None  # «Titolo»: un titolo del catalogo che il PG possiede (passo 9)
    talento_id: int | None = None  # «Talento»: un talento del catalogo che il PG possiede (passo 10)
    mod: int = Field(ge=-999, le=999)
    text: str = Field("", max_length=300)


class CharRollIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field("", max_length=120)
    call: Call
    mods: list[ModIn] = Field(default_factory=list, max_length=MAX_MODS)
    request_id: int | None = None


class MasterRollIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field("", max_length=120)
    call: Call | None = None
    secret: bool = False


class RequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    char_id: int
    what: str = Field(min_length=2, max_length=80)
    note: str = Field("", max_length=200)
    soglia: int | None = Field(None, ge=-999, le=9999)  # D499: vuota = decide il Master
    call: Call | None = None  # D499: la dichiarazione attesa; se c'è, il tiro di risposta deve usarla


class RettificaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mod: int = Field(0, ge=-999, le=999)
    soglia: int | None = Field(None, ge=-999, le=9999)
    motivo: str = Field(min_length=2, max_length=200)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def d10() -> int:
    """Un d10 (0–9), crittografico e senza distorsione."""
    return secrets.randbelow(10)


def d100() -> tuple[int, int, int]:
    """(decine 0–9, unità 0–9, naturale 1–100): 00 + 0 = 100."""
    tens, units = d10(), d10()
    return tens, units, tens * 10 + units or 100


def crit_of(natural: int, call: str | None) -> str | None:
    """Critici del d100 (regola del Master): prima di tirare si dichiara «sopra» o «sotto» e conta il **naturale**.
    Le soglie sono le regole `tiro_…` (D528; nel seme «sopra»: 100 supercritico, 91–99 critico; «sotto»: 1
    supercritico, 2–9 critico). Senza dichiarazione nessun critico."""
    r = rules.regola
    if call == "sopra":
        return ("supercritico" if natural >= r("tiro_sopra_supercritico")
                else "critico" if natural >= r("tiro_sopra_critico") else None)
    if call == "sotto":
        return ("supercritico" if natural <= r("tiro_sotto_supercritico")
                else "critico" if natural <= r("tiro_sotto_critico") else None)
    return None


def _names(db: Session) -> dict[int, str]:
    return {c.id: c.name for c in db.scalars(select(Character)).unique()}


def roll_out(r: Roll, names: dict[int, str], users: dict[int, str], nodi: dict[int, list[dict]] | None = None,
             tit: dict[int, list[dict]] | None = None, tal: dict[int, list[dict]] | None = None,
             ogg: dict[int, list[dict]] | None = None, rett: dict[int, list[dict]] | None = None) -> dict:
    """`nodi` = i nodi allegati ai tiri (`uso.allegati`): diventano voci di `mods` di tipo «Abilità», con il nome e
    il grado letti adesso. `tit` = i titoli allegati (`titoli.allegati`) e `tal` = i talenti allegati
    (`talenti.allegati`): voci di tipo «Titolo» e «Talento» con il nome letto adesso. Le altre voci di `mods` sono
    quelle salvate con il tiro."""
    allegati = [{"kind": ABILITA, "istanza_id": n["istanza_id"], "abilita_id": n["abilita_id"], "name": n["nome"],
                 "grado": n["grado"], "mod": n["mod"], "text": n["testo"]} for n in (nodi or {}).get(r.id, [])]
    allegati += [{"kind": TITOLO, "titolo_id": t["titolo_id"], "name": t["nome"], "mod": t["mod"], "text": t["testo"]}
                 for t in (tit or {}).get(r.id, [])]
    allegati += [{"kind": TALENTO, "talento_id": t["talento_id"], "name": t["nome"], "mod": t["mod"], "text": t["testo"]}
                 for t in (tal or {}).get(r.id, [])]
    allegati += [{"kind": OGGETTO, "istanza_id": o["istanza_id"], "oggetto_id": o["oggetto_id"], "name": o["nome"],
                  "mod": o["mod"], "text": o["testo"]} for o in (ogg or {}).get(r.id, [])]
    rettifiche = (rett or {}).get(r.id, [])
    return {"id": r.id, "char_id": r.char_id,
            "char_name": "Master" if r.char_id is None else names.get(r.char_id, "PG eliminato"),
            "by": "master" if r.char_id is None else "giocatore", "author_id": r.author_id,
            "author_name": users.get(r.author_id, ""), "reason": r.reason, "tens": r.tens, "units": r.units,
            "natural": r.natural, "mods": allegati + list(r.mods or []), "total": r.total, "call": r.call,
            "crit": r.crit, "secret": bool(r.secret),
            "request_id": r.request_id, "created_at": r.at, "ora_gioco": r.ora_gioco,
            "soglia": r.soglia, "rettifiche": rettifiche, **ESI.finale(r, rettifiche)}


def request_out(q: RollRequest, names: dict[int, str], rolls: dict[int, Roll],
                rett: dict[int, list[dict]] | None = None) -> dict:
    roll = rolls.get(q.roll_id) if q.roll_id else None
    return {"id": q.id, "char_id": q.char_id, "char_name": names.get(q.char_id, "PG eliminato"), "what": q.what,
            "note": q.note, "status": q.status, "roll_id": q.roll_id,
            "roll_total": roll.total if roll else None, "roll_natural": roll.natural if roll else None,
            "roll_crit": roll.crit if roll else None,
            "soglia": q.soglia, "call": q.call,
            "roll_esito": ESI.finale(roll, (rett or {}).get(roll.id, []))["esito"] if roll else None,
            "created_at": q.created_at}


def _users(db: Session) -> dict[int, str]:
    return {u.id: u.display_name for u in db.scalars(select(User))}


def _ha_fortuna(c: Character) -> bool:
    """Il Bonus Fortuna si allega solo se la scheda ha quel valore derivato. È la sola voce di un tiro che non è
    un'entità: abilità, titoli e talenti si allegano per id."""
    return any(d["key"] == "bonusFortuna" for d in rules.derived(rules_input(c)))


def _check_mods(c: Character, mods: list[ModIn]) -> tuple[list[dict], list[dict], list[dict], list[dict], list[dict]]:
    """(le voci da salvare con il tiro, i nodi, i titoli, i talenti e gli oggetti da allegare): le abilità sono nodi,
    verificati da `uso.allega`; titoli e talenti sono quelli posseduti, verificati da `titoli.allega` e
    `talenti.allega`; gli oggetti sono copie possedute (`esito_tiro.allega_oggetti`); le derivate sono quelle della
    scheda (D499)."""
    out, nodi, tit, tal, ogg = [], [], [], [], []
    derivate: dict[str, str] | None = None
    for m in mods:
        if m.kind == OGGETTO:
            if m.istanza_id is None:
                raise HTTPException(422, "Un oggetto si allega con l'id della copia che il PG possiede.")
            ogg.append({"istanza_id": m.istanza_id, "mod": m.mod, "testo": m.text.strip()})
            continue
        if m.kind == DERIVATA:
            if derivate is None:
                derivate = {d["key"]: d["label"] for d in rules.derived(rules_input(c))}
            if not m.key or m.key not in derivate:
                raise HTTPException(422, f"«{m.key or ''}» non è fra i valori derivati della scheda di {c.name}.")
            if any(x["kind"] == DERIVATA and x["key"] == m.key for x in out):
                raise HTTPException(422, f"«{derivate[m.key]}» è allegato due volte.")
            out.append({"kind": DERIVATA, "key": m.key, "name": derivate[m.key], "mod": m.mod, "text": m.text.strip()})
            continue
        if m.kind == ABILITA:
            if m.istanza_id is None:
                raise HTTPException(422, "Un'abilità si allega con l'id dell'istanza che il PG conosce.")
            nodi.append({"istanza_id": m.istanza_id, "mod": m.mod, "testo": m.text.strip()})
            continue
        if m.kind == TITOLO:
            if m.titolo_id is None:
                raise HTTPException(422, "Un titolo si allega con l'id di un titolo del catalogo che il PG possiede.")
            tit.append({"titolo_id": m.titolo_id, "mod": m.mod, "testo": m.text.strip()})
            continue
        if m.kind == TALENTO:
            if m.talento_id is None:
                raise HTTPException(422, "Un talento si allega con l'id di un talento del catalogo che il PG possiede.")
            tal.append({"talento_id": m.talento_id, "mod": m.mod, "testo": m.text.strip()})
            continue
        if m.name != FORTUNA_NAME or not _ha_fortuna(c):
            raise HTTPException(422, f"«{m.name}» non è tra le voci di tipo {m.kind} nella scheda di {c.name}.")
        out.append({"kind": FORTUNA, "name": FORTUNA_NAME, "mod": m.mod, "text": m.text.strip()})
    return out, nodi, tit, tal, ogg


@router.post("/characters/{char_id}/rolls", status_code=201, responses=RISP.forma(RISP.Roll, 201))
def roll_for_character(char_id: int, data: CharRollIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Tiro d100 di un PG con gli allegati e la dichiarazione `call` (sopra/sotto, obbligatoria) da cui il server
    calcola `crit`. Il giocatore tira solo per i propri PG, il Master per tutti.
    Se `request_id` è una richiesta aperta di quel PG, diventa `risolta` (altrimenti viene ignorata)."""
    c = pg_visibile(db, user, char_id)
    mods, nodi, tit, tal, ogg = _check_mods(c, data.mods)
    req = db.get(RollRequest, data.request_id) if data.request_id is not None else None
    if req is not None and (req.char_id != c.id or req.status != "aperta"):
        req = None
    if req is not None and req.call and req.call != data.call:
        raise HTTPException(422, f"Il Master ha chiesto un tiro «{req.call}».")
    tens, units, natural = d100()
    r = Roll(char_id=c.id, author_id=user.id, reason=data.reason.strip(), tens=tens, units=units, natural=natural,
             mods=mods, total=natural + sum(m["mod"] for m in mods) + sum(n["mod"] for n in nodi)
             + sum(t["mod"] for t in tit) + sum(t["mod"] for t in tal) + sum(o["mod"] for o in ogg), call=data.call,
             crit=crit_of(natural, data.call), secret=False,
             request_id=req.id if req else None, soglia=req.soglia if req else None,
             **sessioni.quando(db, presenti.presente(db, c)))  # D504: l'ora del mondo del tiro, il presente del PG
    db.add(r)
    db.flush()
    try:
        USO.allega(db, r, c, nodi)  # i nodi del tiro (D10): stesso albero solo se ciascuno è padroneggiato
        TIT.allega(db, r, c, tit)   # i titoli del tiro: solo titoli che possiede adesso (passo 9)
        TAL.allega(db, r, c, tal)   # i talenti del tiro: solo talenti che possiede adesso (passo 10)
        ESI.allega_oggetti(db, r, c, ogg)  # gli oggetti del tiro: solo copie che possiede adesso (D499)
    except (USO.UsoNonValido, TIT.TitoloNonValido, TAL.TalentoNonValido, ESI.OggettoNonValido) as ex:
        db.rollback()
        raise HTTPException(422, str(ex)) from None
    if req is not None:
        # UPDATE condizionato: con due risposte contemporanee solo la prima trova la richiesta ancora aperta
        done = db.execute(update(RollRequest).where(RollRequest.id == req.id, RollRequest.status == "aperta")
                          .values(status="risolta", roll_id=r.id).execution_options(synchronize_session=False))
        if done.rowcount != 1:
            r.request_id = None  # già risolta da un'altra sessione: il tiro resta, non collegato
            r.soglia = None
    db.commit()
    db.refresh(r)
    return _uno(db, r, {c.id: c.name}, {user.id: user.display_name})


def _uno(db: Session, r: Roll, names: dict[int, str], users: dict[int, str]) -> dict:
    ids = [r.id]
    return roll_out(r, names, users, USO.allegati(db, ids), TIT.allegati(db, ids), TAL.allegati(db, ids),
                    ESI.oggetti_allegati(db, ids), ESI.rettifiche(db, ids))


@router.post("/rolls", status_code=201, responses=RISP.forma(RISP.Roll, 201))
def master_roll(data: MasterRollIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Tiro del Master (nessun PG). `secret` = visibile solo al Master."""
    tens, units, natural = d100()
    r = Roll(char_id=None, author_id=user.id, reason=data.reason.strip(), tens=tens, units=units, natural=natural,
             mods=[], total=natural, call=data.call, crit=crit_of(natural, data.call), secret=data.secret,
             **sessioni.quando(db))  # D504: l'ora di gioco è l'orologio del mondo
    db.add(r)
    db.commit()
    db.refresh(r)
    return roll_out(r, {}, {user.id: user.display_name})


@router.get("/campagna", responses=RISP.forma(RISP.Campagna))
def campagna(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D504: il nome della campagna per l'intestazione dell'app, a ogni utente (al tavolo del 7 dicembre il nome del
    mondo non compariva da nessuna parte). `nome` vuoto senza campagna."""
    return _campagna_out(db)


def _campagna_out(db: Session) -> dict:
    """`mondo` (D516): il nome del mondo, `None` se il Master non l'ha definito."""
    from ..models import Campaign
    c = db.scalar(select(Campaign).order_by(Campaign.id))
    return {"nome": c.name if c is not None else "", "mondo": c.mondo if c is not None else None}


class CampagnaIn(BaseModel):
    """Un campo assente resta com'è."""
    nome: str | None = Field(default=None, max_length=120)
    mondo: str | None = Field(default=None, max_length=120)


@router.patch("/campagna", responses=RISP.forma(RISP.Campagna))
def modifica_campagna(data: CampagnaIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """D516, D726: il Master scrive il nome della campagna, che non può essere vuoto, e quello del mondo; vuoto lo
    toglie (non definito). Resta un segno nel registro dell'amministrazione."""
    from .. import accounts
    from ..models import Campaign
    c = db.scalar(select(Campaign).order_by(Campaign.id))
    if c is None:
        raise HTTPException(404, "Nessuna campagna.")
    if "nome" in data.model_fields_set:
        nome = (data.nome or "").strip()
        if not nome:
            raise HTTPException(422, "La campagna deve avere un nome.")
        if nome != c.name:
            accounts.log(db, user, "campagna", nome, f"{c.name} → {nome}")
            c.name = nome
    mondo = (data.mondo or "").strip() or None
    if "mondo" in data.model_fields_set and mondo != c.mondo:
        accounts.log(db, user, "mondo", c.name, f"{c.mondo or '—'} → {mondo or '—'}")
        c.mondo = mondo
    db.commit()
    return _campagna_out(db)


@router.get("/rolls", responses=RISP.forma(list[RISP.Roll]))
def list_rolls(char_id: int | None = None, limit: int = Query(50, ge=1, le=200),
               user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Tiri dal più recente. Il giocatore vede quelli dei suoi PG; il Master tutti, segreti compresi."""
    q = select(Roll).order_by(Roll.id.desc()).limit(limit)
    if user.role != "master":
        q = q.where(Roll.char_id.in_(ids_suoi(db, user)), Roll.secret.is_(False))
    if char_id is not None:
        q = q.where(Roll.char_id == char_id)
    names, users = _names(db), _users(db)
    tiri = list(db.scalars(q))
    nodi = USO.allegati(db, [r.id for r in tiri])
    tit = TIT.allegati(db, [r.id for r in tiri])
    tal = TAL.allegati(db, [r.id for r in tiri])
    ogg = ESI.oggetti_allegati(db, [r.id for r in tiri])
    rett = ESI.rettifiche(db, [r.id for r in tiri])
    return [roll_out(r, names, users, nodi, tit, tal, ogg, rett) for r in tiri]


@router.post("/rolls/{roll_id}/rettifiche", status_code=201, responses=RISP.forma(RISP.Roll, 201))
def rettifica_roll(roll_id: int, data: RettificaIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """La rettifica del Master su un tiro (D499): un bonus o un malus e/o una soglia nuova, con il motivo. Il calcolo
    di allora resta; il tiro mostra le rettifiche e l'esito che ne viene."""
    r = db.get(Roll, roll_id)
    if r is None:
        raise HTTPException(404, "Tiro non trovato.")
    if data.mod == 0 and data.soglia is None:
        raise HTTPException(422, "Una rettifica cambia il totale, la soglia o entrambi.")
    ESI.rettifica(db, r, user.id, data.mod, data.soglia, data.motivo.strip())
    db.commit()
    db.refresh(r)
    return _uno(db, r, _names(db), _users(db))


@router.post("/requests", status_code=201, responses=RISP.forma(RISP.RollRequest, 201))
def create_request(data: RequestIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Il Master chiede un tiro d100 a un PG: il giocatore la vede sulla sua plancia."""
    c = db.get(Character, data.char_id)
    if c is None:
        raise HTTPException(404, "Personaggio non trovato.")
    q = RollRequest(char_id=c.id, what=data.what.strip(), note=data.note.strip(), status="aperta", created_at=_now(),
                    soglia=data.soglia, call=data.call)
    db.add(q)
    db.commit()
    db.refresh(q)
    return request_out(q, {c.id: c.name}, {})


@router.get("/requests", responses=RISP.forma(list[RISP.RollRequest]))
def list_requests(status: Literal["aperta", "risolta"] | None = None, limit: int = Query(50, ge=1, le=200),
                  user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Richieste di tiro dalla più recente. Il giocatore vede quelle dei suoi PG, il Master tutte."""
    q = select(RollRequest).order_by(RollRequest.id.desc()).limit(limit)
    if user.role != "master":
        q = q.where(RollRequest.char_id.in_(ids_suoi(db, user)))
    if status:
        q = q.where(RollRequest.status == status)
    reqs = list(db.scalars(q))
    ids = [x.roll_id for x in reqs if x.roll_id]
    rolls = {r.id: r for r in db.scalars(select(Roll).where(Roll.id.in_(ids)))} if ids else {}
    names, rett = _names(db), ESI.rettifiche(db, ids)
    return [request_out(x, names, rolls, rett) for x in reqs]


@router.delete("/requests/{request_id}", status_code=204)
def cancel_request(request_id: int, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Annulla (elimina) una richiesta di tiro. Il tiro di risposta, se c'è, resta nel registro."""
    q = db.get(RollRequest, request_id)
    if q is None:
        raise HTTPException(404, "Richiesta di tiro non trovata.")
    db.delete(q)
    db.commit()
    return Response(status_code=204)
