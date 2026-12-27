"""**Il progresso proposto al Master** (D66, D381): una richiesta con le abilità usate e i punti di ciascuna, che il Master cambia e
accetta in blocco. La aprono il recupero a forfait (app/recupero.py, D541), i lavori da artigiano (app/lavoro.py, D712) e
lo studio al tavolo (app/studio_al_tavolo.py, D719).

Quella dei lavori è **una sola aperta per personaggio**: ogni lavoro finito ci si aggiunge, finché il Master non decide; il primo
dopo ne apre un'altra. Nessuna funzione fa `commit`.
"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo, decisioni, pg_abilita as PA
from .models import Character, Lavoro, PgAbilita, Ticket, User

TIPO = "progresso_routine"
PUNTI_MAX = 1000.0


class FonteProgresso(BaseModel):
    """L'oggetto con cui la routine ha usato l'abilità, fino a che grado la insegna (D699) e quanta parte ne capisce il PG,
    in percentuale (D702); vuoto = l'oggetto non lo dice."""
    model_config = ConfigDict(extra="forbid")
    oggetto_id: int
    nome: str = Field("", max_length=200)  # solo per mostrarlo (D1)
    grado_max: int | None = None
    capito: int | None = None


class RigaProgresso(BaseModel):
    model_config = ConfigDict(extra="forbid")
    istanza_id: int
    abilita_id: int
    nome: str = Field("", max_length=200)  # solo per mostrarla (D1): vale l'id
    usi: int = Field(ge=1)  # per un lavoro, i passaggi
    fonti: list[FonteProgresso] = Field(default_factory=list, max_length=100)
    punti: float | None = Field(None, ge=0, le=PUNTI_MAX)


class ContenutoProgresso(BaseModel):
    """Per ogni abilità le volte che il PG l'ha usata, da un'ora all'altra. I punti di ciò che ha studiato (D702) e lavorato (D712)
    li propone il programma; il Master li cambia, scrive gli altri e accetta in blocco. `lavori` = i lavori da artigiano da cui
    viene; `studio_s` = i secondi di studio al tavolo (D719); vuoti tutti e due = le routine di un salto."""
    model_config = ConfigDict(extra="forbid")
    pg_id: int
    da: int
    a: int
    righe: list[RigaProgresso] = Field(min_length=1, max_length=200)
    lavori: list[int] = Field(default_factory=list, max_length=2000)
    studio_s: int | None = Field(None, ge=1)


def _esegui_progresso(db: Session, tk: Ticket, c: ContenutoProgresso) -> dict:
    date = [x for x in c.righe if x.punti]
    if not date:
        raise decisioni.DecisioneNonValida("Scrivi i punti di almeno un'abilità, o rifiuta la richiesta.")
    out = []
    for x in date:
        r = db.get(PgAbilita, x.istanza_id)
        if r is None or r.pg_id != c.pg_id or r.abilita_id != x.abilita_id:
            raise decisioni.DecisioneNonValida("Un'abilità della richiesta non è più del personaggio.")
        try:
            out.append(PA.avanza(db, r, x.punti))
        except PA.IstanzaNonValida as e:
            raise decisioni.DecisioneNonValida(str(e)) from None
    return {"avanzamenti": out}


def autore(db: Session) -> int | None:
    """A chi si intesta: il Master che agisce (D151), o il primo."""
    return decisioni.master_che_agisce(db) or db.scalar(select(User.id).where(User.role == "master").order_by(User.id))


def _dei_lavori(db: Session, pg: Character) -> Ticket | None:
    """La richiesta aperta che raccoglie i lavori di quel personaggio."""
    q = select(Ticket).where(Ticket.decisione_tipo == TIPO, Ticket.char_id == pg.id, Ticket.status == "aperta").order_by(Ticket.id.desc())
    return next((t for t in db.scalars(q) if (t.contenuto or {}).get("lavori")), None)


def in_attesa(db: Session, pg: Character) -> dict[int, float]:
    """{istanza: punti} che i lavori hanno già proposto e il Master non ha ancora deciso."""
    tk = _dei_lavori(db, pg)
    return {r["istanza_id"]: r["punti"] or 0.0 for r in tk.contenuto["righe"]} if tk is not None else {}


def dal_lavoro(db: Session, pg: Character, lavoro: Lavoro, righe: dict[int, tuple[int, float]]) -> Ticket | None:
    """Propone ciò che un lavoro ha insegnato (D712): `righe` = {istanza: (passaggi, punti)}. Si aggiunge alla richiesta aperta;
    se lì i punti di un'abilità non ci stanno più ne apre un'altra, e non se ne perde nessuno (D88)."""
    chi = autore(db)
    righe = {i: (n, p) for i, (n, p) in righe.items() if p > 0 and n > 0}
    if not righe or chi is None:
        return None
    tk, gia = _dei_lavori(db, pg), in_attesa(db, pg)
    if any(gia.get(i, 0) + p > PUNTI_MAX for i, (_, p) in righe.items()):
        tk = None
    c = tk.contenuto if tk is not None else {}
    per = {r["istanza_id"]: dict(r) for r in c.get("righe", [])}
    for iid, (volte, punti) in righe.items():
        r = db.get(PgAbilita, iid)
        x = per.setdefault(iid, {"istanza_id": iid, "abilita_id": r.abilita_id, "nome": catalogo.nome(db, r.abilita_id) or "",
                                 "usi": 0, "punti": 0.0, "fonti": []})
        x["usi"] += volte
        x["punti"] = min(PUNTI_MAX, round((x["punti"] or 0) + punti, 2))
    da, a = lavoro.inizio_ora or 0, lavoro.fine_ora or lavoro.inizio_ora or 0
    lavori = list(dict.fromkeys([*c.get("lavori", []), lavoro.id]))
    c = ContenutoProgresso(pg_id=pg.id, da=min(da, c.get("da", da)), a=max(a, c.get("a", a)), righe=list(per.values()),
                           lavori=lavori).model_dump(mode="json")
    testo = (f"Che cosa hanno insegnato a {pg.name} i lavori finiti ({len(lavori)}). I punti sono una proposta, dalla fatica che ci ha "
             "messo: il Master li accetta così, o li cambia. Finché non decide, i prossimi lavori si aggiungono qui.")
    if tk is None:
        return decisioni.proponi(db, TIPO, c, autore_tipo="sistema", autore_id=chi, titolo=f"Progresso dai lavori: {pg.name}",
                                 testo=testo, char_id=pg.id, destinatario_id=pg.owner_id)
    tk.contenuto, tk.body = c, testo
    db.flush()
    return tk


decisioni.registra(TIPO, ContenutoProgresso, _esegui_progresso)
