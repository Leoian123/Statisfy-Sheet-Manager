"""Richieste di decisione (passo 2, D13): il canale unico fra il gioco e chi decide.

Oggi decide il Master; domani potrebbe essere un modello, con le sue rotte. Il contratto è questo modulo:
- ogni tipo di decisione ha uno schema Pydantic del contenuto (con soli id) e un esecutore dell'esito;
- `proponi` crea la richiesta (kind «decisione») con il contenuto validato: non blocca mai il gioco;
- `risolvi` è l'unica via per applicarne l'effetto: accettata, accettata modificata (con il contenuto finale) o
  rifiutata. L'esecutore lavora nella stessa transazione: se fallisce non cambia nulla.
I tipi si registrano quando nasce il codice che li esegue: `combinazione_status` dal passo 6a (schema in
app/status.py, esecutore in app/routers/scontri.py), le abilità al passo 7. Proporre un tipo non registrato è un errore.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from .models import _AUTORI_DECISIONE, _TIPI_DECISIONE, Ticket, User

TIPI = _TIPI_DECISIONE
AUTORI = _AUTORI_DECISIONE
ESITI = ("accettata", "accettata_modificata", "rifiutata")
KIND = "decisione"
APERTE = ("aperta", "in_esame")
# D151: il Master che sta agendo nella richiesta HTTP in corso, se c'è (lo scrive app/auth.py, `agisce`). Chi apre da
# solo una richiesta (D139) la intesta a lui invece che al primo Master
CHI_AGISCE = "statisfy_master_che_agisce"


class DecisioneNonValida(ValueError):
    pass


class DecisioneChiusa(ValueError):
    pass


@dataclass(frozen=True)
class TipoDecisione:
    schema: type[BaseModel]
    esegui: Callable[[Session, Ticket, BaseModel], dict | None]
    versione: int = 1  # dello schema del contenuto: cambia quando lo schema cambia (D2)


_REGISTRO: dict[str, TipoDecisione] = {}


def registra(tipo: str, schema: type[BaseModel], esegui: Callable[[Session, Ticket, BaseModel], dict | None],
             versione: int = 1) -> None:
    if tipo not in TIPI:
        raise DecisioneNonValida(f"Tipo di decisione sconosciuto: {tipo}.")
    _REGISTRO[tipo] = TipoDecisione(schema, esegui, versione)


def attivi() -> list[str]:
    return sorted(_REGISTRO)


def _tipo(tipo: str) -> TipoDecisione:
    if tipo not in TIPI:
        raise DecisioneNonValida(f"Tipo di decisione sconosciuto: {tipo}.")
    t = _REGISTRO.get(tipo)
    if t is None:
        raise DecisioneNonValida(f"Le decisioni di tipo «{tipo}» non sono ancora attive.")
    return t


def _valida(t: TipoDecisione, contenuto: dict) -> BaseModel:
    try:
        return t.schema.model_validate(contenuto)
    except ValidationError as e:
        dove = "; ".join(f"{'.'.join(map(str, x['loc'])) or 'contenuto'}: {x['msg']}" for x in e.errors()[:5])
        raise DecisioneNonValida(f"Contenuto non valido: {dove}.") from e


def agisce(db: Session, user: User) -> None:
    """D151: registra nella sessione chi sta agendo, se è un Master. La chiama app/auth.py per ogni richiesta HTTP
    con un utente: così le rotte che causano l'apertura di una richiesta passano l'id del Master che agisce."""
    if user.role == "master":
        db.info[CHI_AGISCE] = user.id
    else:
        db.info.pop(CHI_AGISCE, None)


def master_che_agisce(db: Session) -> int | None:
    """L'id del Master che agisce in questa sessione (D151), o None (un giocatore, o fuori da una rotta)."""
    return db.info.get(CHI_AGISCE)


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def proponi(db: Session, tipo: str, contenuto: dict, *, autore_tipo: str, autore_id: int, titolo: str,
            testo: str = "", char_id: int | None = None, destinatario_id: int | None = None) -> Ticket:
    """Nuova richiesta di decisione, in attesa. `autore_id` è l'utente che la apre (per `sistema` il Master).
    `destinatario_id` = l'utente a cui la richiesta è rivolta oltre a chi decide (il giocatore del PG, quando la apre
    il Master per lui): la trova fra le sue, da leggere. Se è lo stesso che la apre non si scrive."""
    t = _tipo(tipo)
    if autore_tipo not in AUTORI:
        raise DecisioneNonValida(f"Autore sconosciuto: {autore_tipo}.")
    c = _valida(t, contenuto)
    ora = _ora()
    tk = Ticket(kind=KIND, decisione_tipo=tipo, autore_tipo=autore_tipo, author_id=autore_id, char_id=char_id,
                title=titolo[:120], body=testo, status="aperta", contenuto=c.model_dump(mode="json"),
                contenuto_versione=t.versione, created_at=ora, updated_at=ora, messages=[], answer="")
    if destinatario_id is not None and destinatario_id != autore_id:
        tk.recipient_id = destinatario_id
        tk.seen_by_recipient = False
    db.add(tk)
    db.flush()
    return tk


def risolvi(db: Session, tk: Ticket, esito: str, *, decisore: User, contenuto: dict | None = None,
            motivazione: str = "") -> Ticket:
    """Chiude la richiesta con un esito ed esegue l'effetto (se accettata). Unica via per applicarlo."""
    if tk.kind != KIND or not tk.decisione_tipo:
        raise DecisioneNonValida("Non è una richiesta di decisione.")
    if tk.status not in APERTE:
        raise DecisioneChiusa("La richiesta è già chiusa.")
    if esito not in ESITI:
        raise DecisioneNonValida(f"Esito sconosciuto: {esito}.")
    t = _tipo(tk.decisione_tipo)
    if esito != "accettata_modificata" and contenuto is not None:
        raise DecisioneNonValida("Il contenuto si manda solo per accettare una versione modificata.")
    risultato = None
    finale = None
    if esito != "rifiutata":
        if esito == "accettata_modificata":
            if contenuto is None:
                raise DecisioneNonValida("Per accettarla modificata serve il contenuto finale.")
            modello = _valida(t, contenuto)
        else:
            if tk.contenuto_versione != t.versione:
                raise DecisioneNonValida("Lo schema di questa decisione è cambiato: accettala modificata con il "
                                         "contenuto aggiornato.")
            modello = _valida(t, tk.contenuto or {})
        # l'esecutore sa chi sta decidendo (`tk.deciso_da`: chi concede una particolarità, D1) e può rendere canonico
        # il contenuto che esegue (nomi → id): il contenuto finale salvato è quello eseguito
        prima = (tk.deciso_da, tk.deciso_da_tipo)
        tk.deciso_da, tk.deciso_da_tipo = decisore.id, "master"
        try:
            risultato = t.esegui(db, tk, modello)
        except Exception:
            tk.deciso_da, tk.deciso_da_tipo = prima
            raise
        if esito == "accettata_modificata":
            finale = modello.model_dump(mode="json")
    ora = _ora()
    tk.esito = {"esito": esito, "contenuto": finale, "risultato": risultato, "motivazione": motivazione}
    tk.status = "respinta" if esito == "rifiutata" else "risolta"
    tk.answer = motivazione or {"accettata": "Accettata.", "accettata_modificata": "Accettata con modifiche.",
                                "rifiutata": "Rifiutata."}[esito]
    tk.closed_at = ora
    tk.updated_at = ora
    tk.deciso_da = decisore.id
    tk.deciso_da_tipo = "master"
    tk.deciso_at = ora
    if tk.author_id != decisore.id:
        tk.seen_by_author = False
    db.flush()
    return tk


def ritira(db: Session, tk: Ticket, motivazione: str) -> Ticket:
    """D150, D153: il programma chiude una richiesta in attesa che non ha più ragione d'essere (l'istanza della
    specializzazione è tornata sotto X, per qualunque via: D154). È `ritirata` (D24 precisata da D153: vale anche per
    la richiesta che si chiude da sola, chiunque l'abbia aperta), senza esito: nessuno ha deciso. Chi l'ha aperta e chi la riceve la ritrovano da leggere, con la motivazione."""
    if tk.kind != KIND or not tk.decisione_tipo:
        raise DecisioneNonValida("Non è una richiesta di decisione.")
    if tk.status not in APERTE:
        raise DecisioneChiusa("La richiesta è già chiusa.")
    ora = _ora()
    tk.status = "ritirata"
    tk.answer = motivazione
    tk.closed_at = ora
    tk.updated_at = ora
    tk.seen_by_author = False
    if tk.recipient_id is not None:
        tk.seen_by_recipient = False
    db.flush()
    return tk
