"""**Ciò che si calcola una volta per sessione del database** (TRIZ giro 2, D3950): un'unica memoria per le letture
pesanti che non cambiano finché nessuno scrive (il catalogo degli status, delle risorse, le fonti di un portatore).

`di_sessione(db, chiave, calcola)` restituisce il risultato di `calcola()` e lo ricorda in `db.info`, sotto `chiave`.
La memoria **non serve mai un dato vecchio** a chi usa la stessa sessione:
- si svuota a ogni `flush` (ciò che era in sospeso è scritto), alla fine di ogni transazione (commit, rollback,
  savepoint, chiusura) e a ogni istruzione che non è una lettura (`update`/`delete`/`insert` scritti a mano);
- finché la sessione ha modifiche in sospeso (oggetti nuovi, cambiati o cancellati non ancora scritti: la sessione non
  scrive da sola, `autoflush=False`) non si usa: si ricalcola, come se la memoria non ci fosse.

`copia=True` (il default): chi chiama riceve una copia profonda, che può modificare senza toccare la memoria né gli
altri. `copia=False` solo per un risultato grande che nessuno modifica (verificato su ogni chiamante e scritto nella
funzione: le definizioni delle risorse, che già prima erano le stesse per tutti, e quelle degli status): la copia
costerebbe quasi quanto il calcolo.

**Le definizioni del catalogo** (TRIZ giro 5, scelte 4450–4456) hanno una memoria a sé, `di_catalogo`, che **resiste
alle scritture dello stato**: dare uno status, far passare il tempo, salire di livello scrivono righe di PG, PNG,
istanze, risorse… (le tabelle di `STATO`), mai una definizione. Un ricordo del catalogo non vale più quando:
- qualcuno scrive una tabella che non è di `STATO` (o cancella righe che con le foreign key si portano dietro righe di
  un'altra tabella che non è di `STATO`), in qualunque sessione del processo: un contatore di processo
  (`_generazione`) avanza a ogni istruzione SQL che scrive il catalogo, e di nuovo alla conferma o all'annullamento
  della transazione che l'ha scritto (gli altri vedono la scrittura solo da lì; un annullamento la toglie);
- `dimentica`.
Finché la sessione ha in sospeso oggetti del catalogo non si usa. Il calcolo registra le tabelle che legge (dal testo
delle istruzioni SQL): se ne legge una di `STATO`, il risultato si ricorda come ogni altro (`di_sessione`), mai come
definizione. `calcola` non deve leggere oggetti dello stato già caricati nella sessione senza SQL (un PG passato come
argomento): quelle letture il registro non le vede."""
import contextvars
import copy
import re
import threading
from collections.abc import Callable, Hashable
from typing import Any, TypeVar

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, object_mapper
from sqlalchemy.pool import Pool

T = TypeVar("T")

_MEMO = "statisfy_memo"
_CATALOGO = "statisfy_memo_catalogo"


def di_sessione(db: Session, chiave: Hashable, calcola: Callable[[], T], *, copia: bool = True) -> T:
    """Il risultato di `calcola()`, letto una volta per sessione finché nessuno scrive (vedi il modulo)."""
    _dallo_stato()  # dentro il calcolo di una definizione del catalogo: quella definizione dipende anche dallo stato
    if in_sospeso(db):
        return calcola()
    memo = db.info.setdefault(_MEMO, {})
    if chiave in memo:
        v = memo[chiave]
    else:
        v = calcola()
        if in_sospeso(db):  # il calcolo ha lasciato qualcosa in sospeso: non si ricorda
            return v
        db.info.setdefault(_MEMO, {})[chiave] = v  # `calcola` può aver svuotato la memoria (un flush): si riprende
    return copy.deepcopy(v) if copia else v


def in_sospeso(db: Session) -> bool:
    """La sessione ha modifiche non ancora scritte (oggetti nuovi, cambiati o cancellati): la memoria non si usa."""
    return bool(db.new or db.dirty or db.deleted)


def dimentica(db: Session) -> None:
    """Svuota la memoria della sessione, definizioni del catalogo comprese."""
    db.info.pop(_MEMO, None)
    db.info.pop(_CATALOGO, None)


@event.listens_for(Session, "after_flush")
def _dopo_flush(session: Session, _ctx) -> None:
    session.info.pop(_MEMO, None)


@event.listens_for(Session, "after_transaction_end")
def _fine_transazione(session: Session, _tx) -> None:
    session.info.pop(_MEMO, None)


@event.listens_for(Session, "do_orm_execute")
def _istruzione(stato) -> Any:
    if not stato.is_select:
        stato.session.info.pop(_MEMO, None)


# ---------------------------------------------------------------- le definizioni del catalogo (scelte 4450–4456)

STATO: frozenset[str] = frozenset({
    # chi gioca, chi entra, l'orologio della campagna
    "users", "admin_log", "revoked_tokens", "campaigns",
    # i portatori e ciò che hanno addosso, conoscono, usano, ricevono
    "characters", "npcs", "creatura_istanza", "pg_statistica", "pg_risorsa", "status_istanza",
    "status_istanza_aggiunta", "oggetto_istanza", "pg_abilita", "particolarita", "uso_abilita", "ricarica",
    "passiva_spesa", "tratto_scatto", "uso_nodo", "roll_nodo", "insight", "pg_titolo", "roll_titolo", "pg_talento",
    "devozione", "roll_talento", "pg_classe", "dono_statistica", "consegna", "appartenenza", "reputazione",
    "reputazione_evento",
    # il tavolo: scontri, tiri, diario, richieste, legami
    "issues", "scontri", "rolls", "roll_requests", "journal_entries", "tickets", "legami", "segreti_legami",
    "mappa_disposizioni", "mappa_persone",
})
"""Le tabelle dello **stato**: righe dei portatori e del tavolo, mai definizioni del catalogo. Scriverle non tocca la
memoria del catalogo. Una tabella che non è qui conta come catalogo (la scelta prudente)."""

_generazione = [0]
_lock = threading.Lock()
_letture: contextvars.ContextVar[tuple[set[str], ...]] = contextvars.ContextVar("statisfy_memo_letture", default=())
_SCRITTO = "statisfy_scrive_catalogo"  # nella `info` della connessione: la transazione ha scritto il catalogo
_SCRIVE = re.compile(r'^\s*(?:INSERT(?:\s+OR\s+\w+)?\s+INTO|REPLACE\s+INTO|(UPDATE)(?:\s+OR\s+\w+)?|(DELETE)\s+FROM)'
                     r'\s+"?(\w+)"?', re.IGNORECASE)
_LEGGE = re.compile(r'\b(?:FROM|JOIN)\s+"?([A-Za-z_]\w*)"?', re.IGNORECASE)
_ANCHE_SCRIVE = re.compile(r"\b(?:INSERT|UPDATE|DELETE|REPLACE)\b", re.IGNORECASE)
_STATO_SEGNO = "(stato)"  # fra le tabelle lette: il calcolo ha usato un ricordo che dipende dallo stato
_SENZA_DATI = ("PRAGMA", "SAVEPOINT", "RELEASE", "BEGIN", "COMMIT")


def _dallo_stato() -> None:
    for lette in _letture.get():
        lette.add(_STATO_SEGNO)


def _avanza() -> None:
    with _lock:
        _generazione[0] += 1


def _cascata(azione: str) -> dict[str, frozenset[str]]:
    """{tabella: le tabelle che una cancellazione (`azione` = "ondelete") o un cambio di chiave ("onupdate") lì può
    toccare}, lei compresa: le foreign key con ON DELETE / ON UPDATE, a catena (dai modelli, che lo schema rispetta:
    `migrations.runner.verifica`)."""
    from . import models  # noqa: F401  (le tabelle si registrano nei metadati importando i modelli)
    from .db import Base
    figli: dict[str, set[str]] = {}
    for t in Base.metadata.tables.values():
        for fk in t.foreign_keys:
            if getattr(fk, azione):
                figli.setdefault(fk.column.table.name, set()).add(t.name)
    out: dict[str, frozenset[str]] = {}
    for t in Base.metadata.tables:
        visti, da_fare = {t}, [t]
        while da_fare:
            for f in figli.get(da_fare.pop(), ()):
                if f not in visti:
                    visti.add(f)
                    da_fare.append(f)
        out[t] = frozenset(visti)
    return out


_cascate: dict[str, dict[str, frozenset[str]]] = {}


def _toccate(tabella: str, azione: str | None) -> frozenset[str]:
    """Le tabelle che scrivere `tabella` può toccare: lei e, per una cancellazione ("ondelete") o un aggiornamento
    ("onupdate": conta solo se cambia una chiave, ma non si sa e si conta sempre), quelle in cascata."""
    if azione is None:
        return frozenset((tabella,))
    if azione not in _cascate:
        _cascate[azione] = _cascata(azione)
    return _cascate[azione].get(tabella, frozenset((tabella,)))


def _scrive_il_catalogo(istruzione: str) -> bool:
    """L'istruzione SQL scrive (o può scrivere) una tabella del catalogo? Ogni scrittura che non si riconosce sì."""
    m = _SCRIVE.match(istruzione)
    if m is None:
        return True
    azione = "onupdate" if m.group(1) else "ondelete" if m.group(2) else None
    return not _toccate(m.group(3).lower(), azione) <= STATO


@event.listens_for(Engine, "before_cursor_execute")
def _istruzione_sql(conn, _cursor, istruzione: str, _params, _ctx, _many) -> None:
    testa = istruzione.lstrip()[:10].upper()
    if testa.startswith(("SELECT", "WITH")) and not _ANCHE_SCRIVE.search(istruzione):
        aperte = _letture.get()
        if aperte:
            tabelle = {t.lower() for t in _LEGGE.findall(istruzione)}
            for lette in aperte:
                lette.update(tabelle)
        return
    if testa.startswith(_SENZA_DATI):
        return
    if testa.startswith("ROLLBACK"):  # ROLLBACK TO SAVEPOINT: toglie anche ciò che si era scritto
        if conn.info.get(_SCRITTO):
            _avanza()
        return
    if _scrive_il_catalogo(istruzione):
        conn.info[_SCRITTO] = True
        _avanza()


def _fine(conn) -> None:
    if conn.info.pop(_SCRITTO, None):
        _avanza()  # confermata (ora gli altri la vedono) o annullata (nessuno tiene ciò che aveva letto nel mezzo)


event.listen(Engine, "commit", _fine)
event.listen(Engine, "rollback", _fine)


@event.listens_for(Pool, "reset")
def _restituita(_dbapi_conn, record, _reset_state) -> None:
    if record.info.pop(_SCRITTO, None):
        _avanza()


def in_sospeso_nel_catalogo(db: Session) -> bool:
    """Come `in_sospeso`, per le definizioni del catalogo: contano solo gli oggetti nuovi, cambiati o cancellati di una
    tabella del catalogo (o le cancellazioni che con le foreign key arrivano a una)."""
    for insieme, azione in ((db.new, None), (db.dirty, "onupdate"), (db.deleted, "ondelete")):
        for obj in insieme:
            for t in object_mapper(obj).tables:
                if not _toccate(t.name, azione) <= STATO:
                    return True
    return False


def di_catalogo(db: Session, chiave: Hashable, calcola: Callable[[], T], *, copia: bool = True) -> T:
    """Una definizione del catalogo: come `di_sessione`, ma resta valida finché nessuno scrive il catalogo (vedi il
    modulo). `calcola` legge con istruzioni SQL od oggetti del catalogo, mai da oggetti dello stato già caricati."""
    if in_sospeso_nel_catalogo(db):
        return calcola()
    ricordo = db.info.get(_CATALOGO, {}).get(chiave)
    if ricordo is not None and ricordo[0] == _generazione[0]:
        v = ricordo[1]
    elif chiave in db.info.get(_MEMO, {}) and not in_sospeso(db):  # un calcolo che legge anche lo stato (sotto)
        _dallo_stato()
        v = db.info[_MEMO][chiave]
    else:
        generazione, lette = _generazione[0], set()
        segno = _letture.set((*_letture.get(), lette))
        try:
            v = calcola()
        finally:
            _letture.reset(segno)
        if in_sospeso_nel_catalogo(db) or generazione != _generazione[0]:
            return v
        if _STATO_SEGNO in lette or lette & STATO:
            _dallo_stato()  # legge anche lo stato: vale finché nessuno scrive, come ogni altro ricordo
            if not in_sospeso(db):
                db.info.setdefault(_MEMO, {})[chiave] = v
        else:
            db.info.setdefault(_CATALOGO, {})[chiave] = (generazione, v)
    return copy.deepcopy(v) if copia else v
