"""Le richieste al Master (`/api/tickets`)."""
from __future__ import annotations

from typing import Any, Literal

from .. import accounts, decisioni
from .base import Forma, campo, forse

# Tipi che un giocatore apre. "evoluzione" e "comunicazione" sono le richieste del vecchio flusso delle skill
# (prima del passo 7d): non ne nascono più, quelle rimaste si leggono e si chiudono come le altre.
type PlayerTicketKind = Literal["funzione", "contenuto", "regola"]

# "decisione": richiesta di decisione (passo 2, D13): si chiude solo con l'esito, accettata, modificata o
# rifiutata.
type TicketKind = Literal["incanto", "evoluzione", "comunicazione", "decisione", "avviso"] | PlayerTicketKind

type TicketStatus = Literal["aperta", "in_esame", "risolta", "respinta", "ritirata"]


class TicketMessage(Forma):
    by: int
    by_name: str
    role: Literal[*accounts.ROLES]
    text: str
    at: str


type DecisioneTipo = Literal[*decisioni.TIPI]

type EsitoDecisione = Literal[*decisioni.ESITI]


class TicketEsito(Forma):
    esito: EsitoDecisione
    contenuto: dict[str, Any] | None
    risultato: Any
    motivazione: str


class Ticket(Forma):
    id: int
    author_id: int
    author_name: str
    mine: bool
    char_id: int | None
    char_name: str | None
    kind: TicketKind
    title: str
    body: str = campo("Testo semplice: va mostrato come testo (mai come HTML).")
    status: TicketStatus
    answer: str = campo("Risposta o decisione del Master.")
    messages: list[TicketMessage]
    issue_id: int | None = campo("Questione delle regole creata da questa domanda (Area Master), se promossa.")
    unread: bool = campo("Vero per l'autore quando il Master ha risposto/cambiato stato e lui non l'ha ancora "
                         "aperta.")
    recipient_id: int | None = forse("Comunicazione del Master: a chi è indirizzata (to_me = a chi la sta leggendo).")
    recipient_name: str | None = forse()
    to_me: bool = forse()
    meta: dict[str, Any] | None = forse("Dati di sistema. Per gli incantesimi leggerli con incantoMeta(t).")
    created_at: str
    updated_at: str
    closed_at: str | None
    archived_at: str | None
    archive_at: str | None = campo("Quando andrà in archivio (solo per le chiuse non ancora archiviate).")
    version: int
    decisione_tipo: DecisioneTipo | None = forse("Richieste di decisione: tipo, chi propone, contenuto (con soli "
                                                 "id), esito e chi ha deciso.")
    autore_tipo: Literal[*decisioni.AUTORI] | None = forse()
    contenuto: dict[str, Any] | None = forse()
    contenuto_versione: int | None = forse()
    esito: TicketEsito | None = forse()
    deciso_da: int | None = forse()
    deciso_da_name: str | None = forse()
    deciso_at: str | None = forse()


class TicketList(Forma):
    total: int
    counts: dict[str, int]
    archive_days: int
    items: list[Ticket]
