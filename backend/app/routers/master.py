from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from ..accesso import per_id
from .. import razze
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from .. import portatore as PT
from ..models import Campaign, Issue, Npc, User
from ..schemas import InteractionIn, IssuePatch, NpcCreate, NpcPatch
from ..serialize import campaign_out, issue_out, npc_out

router = APIRouter(prefix="/api", tags=["master"], dependencies=[Depends(require_master)])


def _campaign(db: Session) -> Campaign:
    c = db.scalar(select(Campaign).order_by(Campaign.id))
    if c is None:
        raise HTTPException(404, "Nessuna campagna presente.")
    return c


def _npc(db: Session, npc_id: int) -> Npc:
    n = per_id(db, Npc, npc_id)
    if n is None:
        raise HTTPException(404, "PNG non trovato.")
    return n


@router.get("/campaign", responses=RISP.forma(RISP.Campaign))
def get_campaign(db: Session = Depends(get_db)):
    return campaign_out(_campaign(db))


class NuovaSessioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    presenti: list[int] | None = Field(default=None, max_length=200)


@router.post("/campaign/session", responses=RISP.forma(RISP.Campaign))
def next_session(data: NuovaSessioneIn | None = None, db: Session = Depends(get_db)):
    """«Nuova sessione»: comincia all'ora di gioco di adesso (D389, app/sessioni.py). `presenti` = i PG al tavolo
    (D406); senza, restano quelli della sessione di prima."""
    from .. import sessioni
    _campaign(db)
    try:
        c = sessioni.apri(db, data.presenti if data is not None else None)
    except sessioni.SessioneNonTrovata as e:
        db.rollback()
        raise HTTPException(404, str(e)) from None
    db.commit()
    return campaign_out(c)


@router.get("/npcs", responses=RISP.forma(list[RISP.Npc]))
def list_npcs(db: Session = Depends(get_db)):
    return [npc_out(n) for n in db.scalars(select(Npc).order_by(Npc.id))]


@router.post("/npcs", status_code=201, responses=RISP.forma(RISP.Npc, 201))
def create_npc(data: NpcCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """La razza è una voce del catalogo: `razza_id`, oppure `razza_nome` per crearla al volo (passo 11, D6)."""
    if data.razza_id is not None and data.razza_nome is not None:
        raise HTTPException(422, "Indica la razza con il suo id oppure con il nome di una razza nuova, non tutti e due.")
    n = Npc(**data.model_dump(exclude={"razza_id", "razza_nome"}), history=[])
    db.add(n)
    db.flush()
    try:
        razza_id = data.razza_id
        if data.razza_nome is not None:
            razza_id = razze.trova_o_crea(db, data.razza_nome, creata_da=user.id)[0].voce_id
        if razza_id is not None:
            razze.assegna(db, n, razza_id, applicata_da=user.id)
    except razze.RazzaNonValida as ex:
        db.rollback()
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return npc_out(n)


@router.patch("/npcs/{npc_id}", responses=RISP.forma(RISP.Npc))
def patch_npc(npc_id: int, data: NpcPatch, db: Session = Depends(get_db)):
    n = _npc(db, npc_id)
    for k, v in data.model_dump(exclude_unset=True, exclude={"possedimento_id"}).items():
        if v is not None:
            setattr(PT.corpo(n) if k == "level" else n, k, v)  # D590: il livello è del corpo
    if "possedimento_id" in data.model_fields_set:  # D496
        from ..png import archivio
        try:
            archivio.colloca(db, n, data.possedimento_id)
        except archivio.LuogoNonValido as ex:
            raise HTTPException(404, str(ex)) from None
    db.commit()
    return npc_out(n)


@router.post("/npcs/{npc_id}/interactions", responses=RISP.forma(RISP.Npc))
def add_interaction(npc_id: int, data: InteractionIn, db: Session = Depends(get_db)):
    n = _npc(db, npc_id)
    session = _campaign(db).session
    text = data.text.strip()
    if not text:
        raise HTTPException(422, "Il testo dell'interazione è obbligatorio.")
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    n.history = [*(n.history or []), {"session": session, "text": text, "at": at}]
    flag_modified(n, "history")
    n.last = f"Sessione {session} — {text}"
    db.commit()
    return npc_out(n)


@router.get("/issues", responses=RISP.forma(list[RISP.Issue]))
def list_issues(db: Session = Depends(get_db)):
    return [issue_out(i) for i in db.scalars(select(Issue).order_by(Issue.id))]


@router.patch("/issues/{issue_id}", responses=RISP.forma(RISP.Issue))
def patch_issue(issue_id: int, data: IssuePatch, db: Session = Depends(get_db)):
    i = db.get(Issue, issue_id)
    if i is None:
        raise HTTPException(404, "Questione non trovata.")
    fields = data.model_dump(exclude_unset=True)
    if "resolved" in fields and fields["resolved"] is not None:
        i.resolved = fields["resolved"]
    if "decision" in fields:
        i.decision = (fields["decision"] or "").strip() or None
    db.commit()
    return issue_out(i)
