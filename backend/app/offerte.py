"""L'offerta come pezzo (D500): chi offre (un PG o un PNG) propone a qualcuno (un PG o un PNG) ciò che dà e ciò che
chiede in cambio, e facoltativamente una missione da prendere. Il destinatario accetta (tutto passa insieme, tutto o
niente) o rifiuta; chi la fa la ritira.

- **Chi decide.** Per un PG il suo giocatore; per un PNG il Master (il PNG non ha un giocatore). Il Master può tutto.
- **Gli oggetti** si indicano per definizione e quantità. All'accettazione si prendono le copie di quella definizione
  dalla borsa di chi le dà (prima quelle non indossate); un PNG può dare dal catalogo (`dal_catalogo`, solo il
  Master), come «Dai». Le monete sono oggetti (D161): pagare è chiedere Corona ×4.
- **La missione** (solo il Master, a un PG): accettando, il PG la prende (nasce la sua partecipazione, D244).
La condivisione di una partecipazione fra giocatori resta `missione_offerta` (D267)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import missioni as MS
from . import oggetti
from .accesso import e_suo, ids_suoi
from .models import Character, Missione, Npc, Offerta, OffertaVoce, Oggetto, OggettoIstanza, User, Voce

NOTA_MAX = 300
VOCI_MAX = 20
APERTA = "aperta"


class OffertaNonValida(ValueError):
    pass


class OffertaNonTrovata(LookupError):
    pass


class OffertaNonPermessa(PermissionError):
    pass


class ParteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc"]
    id: int


class VoceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lato: Literal["dai", "chiedi"]
    oggetto_id: int
    quantita: int = Field(1, ge=1, le=oggetti.QUANTITA_MAX)
    dal_catalogo: bool = False


class OffertaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    da: ParteIn
    a: ParteIn
    voci: list[VoceIn] = Field(default_factory=list, max_length=VOCI_MAX)
    missione_id: int | None = None
    nota: str = Field("", max_length=NOTA_MAX)


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _parte(db: Session, p: ParteIn) -> Character | Npc:
    x = db.get(Character if p.tipo == "pg" else Npc, p.id)
    if x is None:
        raise OffertaNonTrovata("Personaggio non trovato." if p.tipo == "pg" else "PNG non trovato.")
    return x


def _decide(user: User, x: Character | Npc) -> bool:
    """Chi decide per una parte: il giocatore del PG; per un PNG il Master. Il Master decide per tutti."""
    return user.role == "master" or (isinstance(x, Character) and e_suo(user, x))


def _copie(db: Session, x: Character | Npc, oggetto_id: int) -> list[OggettoIstanza]:
    col = OggettoIstanza.pg_id if isinstance(x, Character) else OggettoIstanza.npc_id
    return list(db.scalars(select(OggettoIstanza).where(col == x.id, OggettoIstanza.oggetto_id == oggetto_id)
                           .order_by(OggettoIstanza.alternativa.is_not(None), OggettoIstanza.id)))


def _ha(db: Session, x: Character | Npc, oggetto_id: int) -> int:
    return sum(i.quantita for i in _copie(db, x, oggetto_id))


def _nome_oggetto(db: Session, oggetto_id: int) -> str:
    return db.scalar(select(Voce.nome).where(Voce.id == oggetto_id)) or "?"


def _nome(x: Character | Npc) -> str:
    return x.name


def crea(db: Session, user: User, dati: OffertaIn) -> Offerta:
    da, a = _parte(db, dati.da), _parte(db, dati.a)
    if not _decide(user, da):
        raise OffertaNonPermessa("Offri solo a nome dei tuoi personaggi; per un PNG offre il Master.")
    if dati.da == dati.a:
        raise OffertaNonValida("Un'offerta va a qualcun altro.")
    if not dati.voci and dati.missione_id is None:
        raise OffertaNonValida("Un'offerta dà o chiede qualcosa, o propone una missione.")
    m = None
    if dati.missione_id is not None:
        if user.role != "master":
            raise OffertaNonPermessa("Una missione la offre il Master (a nome di un PNG o di un PG).")
        if not isinstance(a, Character):
            raise OffertaNonValida("Una missione si offre a un PG.")
        m = db.get(Missione, dati.missione_id)
        if m is None:
            raise OffertaNonTrovata("Missione non trovata.")
    visti: set[tuple[str, int, bool]] = set()
    for v in dati.voci:
        if db.get(Oggetto, v.oggetto_id) is None:
            raise OffertaNonTrovata(f"L'oggetto {v.oggetto_id} non è nel catalogo.")
        chiave = (v.lato, v.oggetto_id, v.dal_catalogo)
        if chiave in visti:
            raise OffertaNonValida(f"«{_nome_oggetto(db, v.oggetto_id)}» compare due volte dallo stesso lato.")
        visti.add(chiave)
        if v.dal_catalogo:
            if v.lato != "dai" or isinstance(da, Character) or user.role != "master":
                raise OffertaNonValida("Dal catalogo dà solo un PNG, a nome del Master.")
        elif v.lato == "dai" and _ha(db, da, v.oggetto_id) < v.quantita:
            raise OffertaNonValida(f"{_nome(da)} non ha {v.quantita} × «{_nome_oggetto(db, v.oggetto_id)}».")
    o = Offerta(**{f"da_{'pg' if dati.da.tipo == 'pg' else 'npc'}_id": da.id,
                   f"a_{'pg' if dati.a.tipo == 'pg' else 'npc'}_id": a.id},
                missione_id=m.id if m else None, nota=dati.nota.strip(), stato=APERTA, autore_id=user.id,
                creata_at=_ora())
    db.add(o)
    db.flush()
    for v in dati.voci:
        db.add(OffertaVoce(offerta_id=o.id, lato=v.lato, oggetto_id=v.oggetto_id, quantita=v.quantita,
                           dal_catalogo=v.dal_catalogo))
    db.flush()
    return o


def offerta(db: Session, oid: int) -> Offerta:
    o = db.get(Offerta, oid)
    if o is None:
        raise OffertaNonTrovata("Offerta non trovata.")
    return o


def da_di(db: Session, o: Offerta) -> Character | Npc:
    return db.get(Character, o.da_pg_id) if o.da_pg_id is not None else db.get(Npc, o.da_npc_id)


def a_di(db: Session, o: Offerta) -> Character | Npc:
    return db.get(Character, o.a_pg_id) if o.a_pg_id is not None else db.get(Npc, o.a_npc_id)


def voci(db: Session, o: Offerta) -> list[OffertaVoce]:
    return list(db.scalars(select(OffertaVoce).where(OffertaVoce.offerta_id == o.id).order_by(OffertaVoce.id)))


def _passa(db: Session, chi: Character | Npc, verso: Character | Npc, v: OffertaVoce, note: list[str]) -> None:
    if v.dal_catalogo:
        oggetti.dai(db, verso, v.oggetto_id, v.quantita, note=note)
        return
    resta = v.quantita
    copie = _copie(db, chi, v.oggetto_id)
    if sum(i.quantita for i in copie) < resta:
        raise OffertaNonValida(f"{_nome(chi)} non ha {v.quantita} × «{_nome_oggetto(db, v.oggetto_id)}».")
    for ist in copie:
        if resta <= 0:
            break
        q = min(resta, ist.quantita)
        oggetti.sposta(db, ist.id, verso, q if q < ist.quantita else None, note=note)
        resta -= q


def decidi(db: Session, user: User, o: Offerta, esito: Literal["accetta", "rifiuta", "ritira"]) -> list[str]:
    """Accetta o rifiuta (chi decide per il destinatario), ritira (chi decide per chi offre). Accettando, ciò che
    chi offre dà passa al destinatario e ciò che chiede passa a chi offre, e la missione si apre per il PG: tutto o
    niente (chi chiama annulla la transazione all'errore). Ritorna le note degli oggetti."""
    if o.stato != APERTA:
        raise OffertaNonValida(f"L'offerta è già {o.stato}.")
    da, a = da_di(db, o), a_di(db, o)
    chi = a if esito in ("accetta", "rifiuta") else da
    if not _decide(user, chi):
        raise OffertaNonPermessa("Non decidi tu per questa offerta." if isinstance(chi, Character)
                                 else "Per un PNG decide il Master.")
    note: list[str] = []
    if esito == "accetta":
        for v in voci(db, o):
            if v.lato == "dai":
                _passa(db, da, a, v, note)
            else:
                _passa(db, a, da, v, note)
        if o.missione_id is not None:
            m = db.get(Missione, o.missione_id)
            p = MS.apri(db, m, MS.TitolareIn(tipo="pg", id=a.id))
            o.partecipazione_id = p.id
    o.stato = {"accetta": "accettata", "rifiuta": "rifiutata", "ritira": "ritirata"}[esito]
    o.decisa_at = _ora()
    db.flush()
    return note


def _parte_out(x: Character | Npc) -> dict:
    return {"tipo": "pg" if isinstance(x, Character) else "npc", "id": x.id, "nome": x.name}


def out(db: Session, user: User, o: Offerta) -> dict:
    da, a = da_di(db, o), a_di(db, o)
    righe = []
    for v in voci(db, o):
        ogg = db.get(Oggetto, v.oggetto_id)
        valore = oggetti.derivati(ogg)["valori"]["valore"] if ogg is not None else None
        righe.append({"id": v.id, "lato": v.lato, "oggetto_id": v.oggetto_id, "nome": _nome_oggetto(db, v.oggetto_id),
                      "quantita": v.quantita, "dal_catalogo": v.dal_catalogo, "valore": valore})
    m = db.get(Missione, o.missione_id) if o.missione_id is not None else None
    aperta = o.stato == APERTA
    return {"id": o.id, "da": _parte_out(da), "a": _parte_out(a), "voci": righe,
            "missione": {"id": m.id, "titolo": m.titolo} if m else None, "nota": o.nota, "stato": o.stato,
            "creata_at": o.creata_at, "decisa_at": o.decisa_at, "partecipazione_id": o.partecipazione_id,
            "puoi": {"decidere": aperta and _decide(user, a), "ritirare": aperta and _decide(user, da)}}


def elenco(db: Session, user: User, pg_id: int | None = None, stato: str | None = None, limite: int = 50) -> list[Offerta]:
    """Il Master le vede tutte; il giocatore quelle fatte o ricevute dai suoi PG."""
    q = select(Offerta).order_by(Offerta.id.desc()).limit(limite)
    if user.role != "master":
        suoi = ids_suoi(db, user)
        q = q.where(or_(Offerta.da_pg_id.in_(suoi), Offerta.a_pg_id.in_(suoi)))
    if pg_id is not None:
        q = q.where(or_(Offerta.da_pg_id == pg_id, Offerta.a_pg_id == pg_id))
    if stato:
        q = q.where(Offerta.stato == stato)
    return list(db.scalars(q))


ERRORI = (OffertaNonValida, OffertaNonTrovata, OffertaNonPermessa, oggetti.OggettoNonValido, MS.MissioneNonValida,
          MS.MissioneNonTrovata, MS.MissioneInConflitto)
