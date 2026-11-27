"""Il dio come fonte e la devozione (D137; docs/migrazione/archivio/D137.md).

È **il solo modulo che legge e scrive `devozione`**.

- **Il dio è una fonte, come una classe** (D137, D16, D113 §3). Ciò che dà è fatto come per titoli, talenti, classi e
  razze: **le statistiche che dà** (righe di `fonte_statistica`, app/statistiche_fonte.py) e ciò che concede (righe di
  `concessione`, app/concessioni.py: miracoli, abilità, status), ognuna vincolata oppure no (D80). Un dio non ha
  modificatori né flag suoi (D82, D83): un bonus è un'abilità passiva concessa (`bonus`). Lo scrive `tratti`, chiamata
  dall'editor del catalogo degli dei (Mondo → Magia → Dei), lo stesso punto in cui si scrivono nome e dominio.
- **La devozione** (`devozione`): il Master rende un PG o un PNG devoto di un dio, come gli dà un titolo; un portatore
  può essere devoto di più dei, di ognuno una volta. `dai` e `togli` sono le due sole scritture. Finché è devoto il
  portatore riceve ciò che il dio concede, **con le regole di ogni concessione**: le vincolate valgono finché la
  devozione c'è e se ne vanno con lei (D80, D136); le non vincolate si consegnano una volta, quando la devozione
  comincia, e restano (D80); una concessione aggiunta dopo al dio vale per tutti i devoti (D135).
- Il dio si registra come fonte con `concessioni.registra_fonte`, come titoli e talenti: nessun altro punto del
  programma sa che un dio concede. Il dio non sa chi gli è devoto: lo sa questo modulo.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import concessioni
from . import statistiche_fonte as SF
from .models import Character, Devozione, Dio, Npc, Voce

Portatore = Character | Npc
COLONNA = {Character: "pg_id", Npc: "npc_id"}
TIPO = "dio"
_MANCA = object()  # in `tratti`: campo non indicato


class DevozioneNonValida(ValueError):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _dio(db: Session, dio_id) -> Dio:
    g = db.get(Dio, dio_id) if isinstance(dio_id, int) and not isinstance(dio_id, bool) else None
    if g is None:
        raise DevozioneNonValida("Dio non trovato.")
    return g


def _colonna(p: Any) -> str:
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        raise DevozioneNonValida("Solo un PG o un PNG può essere devoto di un dio.")
    return col


# ---------------------------------------------------------------- ciò che il dio dà (l'editor del catalogo)

def tratti(db: Session, dio_id: int, *, concessioni_: Any = _MANCA, bonus: Any = _MANCA, statistiche: Any = _MANCA,
           creata_da: int | None = None) -> list[str]:
    """Ciò che il dio dà, come per ogni fonte (D113 §3): `statistiche` = le statistiche che dà [{statistica_id,
    valore, vincolata}], tutte; `concessioni_` = le righe di `concessione` [{id?, oggetto_id, vincolata, parametri,
    limite_consegne}], tutte; `bonus` = [{nome?, vincolata, modificatori}]: ognuno diventa una passiva concessa (D82).
    Cambiano solo i campi indicati, e il cambiamento vale subito per tutti i devoti (D135). Ritorna le note."""
    g = _dio(db, dio_id)
    note: list[str] = []
    try:
        if statistiche is not _MANCA:
            note += SF.imposta(db, g.voce, statistiche or [])
        if concessioni_ is not _MANCA:
            note += concessioni.imposta(db, g.voce, concessioni_ or [], applicata_da=creata_da)
        if bonus is not _MANCA and bonus:
            note += concessioni.aggiungi_bonus(db, g.voce, bonus, creata_da=creata_da)
    except (concessioni.ConcessioneNonValida, SF.StatisticheNonValide) as e:
        raise DevozioneNonValida(str(e)) from None
    return note


def per_editor(db: Session) -> dict:
    """Ciò che serve all'editor degli dei per scrivere ciò che un dio dà: le abilità e gli status che si possono
    concedere, le statistiche del catalogo."""
    return {"concedibili": concessioni.per_editor(db), "statistiche_catalogo": SF.per_editor(db)}


def devoti(db: Session, dio_ids: Iterable[int] | None = None) -> dict[int, list[dict]]:
    """{id del dio: [{tipo: "pg" | "png", id, nome}]}: chi gli è devoto, dal primo."""
    q = (select(Devozione.dio_id, Devozione.pg_id, Devozione.npc_id, Character.name, Npc.name)
         .outerjoin(Character, Character.id == Devozione.pg_id).outerjoin(Npc, Npc.id == Devozione.npc_id)
         .order_by(Devozione.acquisito_at, Devozione.id))
    if dio_ids is not None:
        q = q.where(Devozione.dio_id.in_(list(dio_ids)))
    out: dict[int, list[dict]] = {}
    for did, pg, npc, nome_pg, nome_png in db.execute(q):
        out.setdefault(did, []).append({"tipo": "pg", "id": pg, "nome": nome_pg} if pg is not None
                                       else {"tipo": "png", "id": npc, "nome": nome_png})
    return out


def con_tratti(db: Session, dei: list[dict]) -> list[dict]:
    """Gli dei dell'editor (come li dà `dei.per_editor`) con ciò che ognuno dà e chi gli è devoto: `statistiche`
    (D113 §3), `concessioni` (righe con i nomi e i modificatori della passiva concessa), `devoti`."""
    ids = [d["id"] for d in dei]
    conc = concessioni.di_fonti(db, ids)
    stat = SF.di_fonti(db, ids)
    chi = devoti(db, ids)
    return [{**d, "statistiche": stat.get(d["id"], []), "concessioni": conc.get(d["id"], []),
             "devoti": chi.get(d["id"], [])} for d in dei]


# ---------------------------------------------------------------- le devozioni di un portatore

def _righe(db: Session, p: Portatore) -> list[Devozione]:
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        return []
    return list(db.scalars(select(Devozione).where(getattr(Devozione, col) == p.id)
                           .order_by(Devozione.acquisito_at, Devozione.id)))


def devoto(db: Session, p: Portatore, dio_id: int) -> Devozione | None:
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        return None
    return db.scalar(select(Devozione).where(getattr(Devozione, col) == p.id, Devozione.dio_id == dio_id))


def di(db: Session, p: Portatore) -> list[dict]:
    """Gli dei di cui il portatore è devoto, dal primo, come li mostrano la scheda e la schermata del PNG: [{id (della
    devozione), dio_id, nome, epiteto, dominio, archiviato, acquisito_at, statistiche (D113 §3), concessioni (righe
    con i nomi e i modificatori della passiva concessa)}]. Tutto si legge adesso dal catalogo."""
    righe = _righe(db, p) if db is not None else []
    if not righe:
        return []
    ids = [r.dio_id for r in righe]
    conc = concessioni.di_fonti(db, ids)
    stat = SF.di_fonti(db, ids)
    out = []
    for r in righe:
        g = db.get(Dio, r.dio_id)
        out.append({"id": r.id, "dio_id": g.voce_id, "nome": g.voce.nome, "epiteto": g.epiteto or "",
                    "dominio": g.dominio_rif.voce.nome if g.dominio_rif else "",
                    "archiviato": g.voce.stato == "archiviata", "acquisito_at": r.acquisito_at,
                    "statistiche": stat.get(g.voce_id, []), "concessioni": conc.get(g.voce_id, [])})
    return out


def dai(db: Session, p: Portatore, dio_id: int, *, applicata_da: int | None = None) -> tuple[Devozione, list[str]]:
    """**Rende il portatore devoto** di un dio del catalogo, come gli si dà un titolo (D137). Ciò che il dio concede in
    modo non vincolato gli viene consegnato adesso, e resta; il vincolato vale finché è devoto (D80). Un dio archiviato
    è rifiutato, come una seconda devozione allo stesso dio. Ritorna la devozione e le note."""
    g = _dio(db, dio_id)
    col = _colonna(p)
    if g.voce.stato == "archiviata":
        raise DevozioneNonValida(f"«{g.voce.nome}» è archiviato: riportalo nel catalogo prima di renderne devoto qualcuno.")
    if devoto(db, p, g.voce_id) is not None:
        raise DevozioneNonValida(f"{p.name} è già devoto di «{g.voce.nome}».")
    r = Devozione(dio_id=g.voce_id, acquisito_at=_ora(), **{col: p.id})
    nome = g.voce.nome
    try:
        with db.begin_nested():  # due richieste insieme: la seconda la ferma il vincolo UNIQUE
            db.add(r)
            db.flush()
    except IntegrityError:  # si annulla solo questo inserimento, non il resto della transazione di chi chiama
        raise DevozioneNonValida(f"{p.name} è già devoto di «{nome}».") from None
    return r, concessioni.acquisita(db, p, g.voce_id, applicata_da=applicata_da)


def togli(db: Session, p: Portatore, dio_id: int) -> list[str]:
    """**Toglie la devozione**: smette di valere ciò che il dio concede in modo vincolato. Ciò che gli è stato
    consegnato resta (D80)."""
    r = devoto(db, p, dio_id)
    if r is None:
        raise DevozioneNonValida(f"{p.name} non è devoto di questo dio.")
    db.delete(r)
    db.flush()
    return concessioni.persa(db, p)


# ---------------------------------------------------------------- il dio come fonte (app/concessioni.py)

def _fonti(db: Session, p: Any) -> list[dict]:
    """Gli dei di cui un portatore è devoto, come fonti: [{voce_id, tipo, nome, acquisito_at}]."""
    col = COLONNA.get(type(p))
    if col is None or p.id is None:
        return []
    return [{"voce_id": vid, "tipo": TIPO, "nome": nome, "acquisito_at": quando}
            for vid, nome, quando in db.execute(
                select(Devozione.dio_id, Voce.nome, Devozione.acquisito_at).join(Voce, Voce.id == Devozione.dio_id)
                .where(getattr(Devozione, col) == p.id).order_by(Devozione.acquisito_at, Devozione.id))]


def _devoti(db: Session, dio_id: int) -> list[Portatore]:
    pg = list(db.scalars(select(Character).join(Devozione, Devozione.pg_id == Character.id)
                         .where(Devozione.dio_id == dio_id).order_by(Character.id)).unique())
    png = list(db.scalars(select(Npc).join(Devozione, Devozione.npc_id == Npc.id)
                          .where(Devozione.dio_id == dio_id).order_by(Npc.id)).unique())
    return pg + png


# Le devozioni sono fonti di concessioni, come i titoli e i talenti posseduti (D137): è tutto ciò che un dio dà.
concessioni.registra_fonte(TIPO, _fonti, _devoti)
