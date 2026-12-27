"""**Ciò che si calcola una volta per sessione del database** (TRIZ giro 2, scelta 3950): un'unica memoria per le letture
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
argomento): quelle letture il registro non le vede.

**Fra una richiesta e l'altra** (D367, scelte 4750–4757) le definizioni del catalogo restano anche nella memoria del
processo, una per engine (la chiave è l'engine: un altro DB ha la sua), con la stessa generazione. Non vale più anche
quando **il DB cambia da fuori dall'app** (un'altra connessione sqlite3, il ripristino di un file con l'API di backup):
la prima volta che una sessione la usa, `PRAGMA data_version` sulla sua connessione si confronta con quello che la
stessa connessione aveva visto l'ultima volta; se è cambiato (qualcun altro ha confermato una scrittura: fuori dall'app
o un'altra connessione dell'app, non si distingue e si butta) o la connessione è nuova, la generazione avanza. Una
sessione la usa solo se la sua vista del catalogo è quella di adesso (nessuna scrittura del catalogo, sua o di altri, da
quando ha caricato oggetti del catalogo) e non ha scritture del catalogo non confermate. Si ricordano lì solo valori
semplici (numeri, testi, dizionari, elenchi…), mai oggetti ORM legati a una sessione: quelli restano nella memoria della
sessione. I valori con `copia=False` sono condivisi fra le richieste (e i thread): nessuno li modifica."""
import contextvars
import copy
import re
import threading
import weakref
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from collections.abc import Callable, Hashable
from typing import Any, TypeVar

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, object_mapper
from sqlalchemy.pool import Pool

T = TypeVar("T")

_MEMO = "statisfy_memo"
_CATALOGO = "statisfy_memo_catalogo"
_ANCORA = "statisfy_memo_ancora"  # la generazione da cui la sessione vede il catalogo (sotto)
_VALIDATA = "statisfy_memo_validata"  # la sessione ha già confrontato `data_version`
_VECCHIA = "statisfy_memo_vecchia"  # la generazione a cui la sessione teneva oggetti del catalogo caricati prima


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


@event.listens_for(Session, "after_begin")
def _inizio(session: Session, _tx, _conn) -> None:
    session.info.setdefault(_ANCORA, _generazione[0])  # da qui la sessione può caricare oggetti del catalogo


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
    "users", "admin_log", "revoked_tokens", "campaigns", "rientro",
    # i portatori e ciò che hanno addosso, conoscono, usano, ricevono
    "portatore", "characters", "npcs", "creatura_istanza", "pg_statistica", "pg_risorsa", "status_istanza",
    "status_istanza_aggiunta", "oggetto_istanza", "pg_abilita", "particolarita", "uso_abilita", "ricarica",
    "passiva_spesa", "tratto_scatto", "uso_nodo", "roll_nodo", "insight", "pg_titolo", "roll_titolo", "roll_oggetto", "roll_rettifica", "offerta", "offerta_voce", "pg_talento",
    "devozione", "roll_talento", "pg_classe", "dono_statistica", "consegna", "appartenenza", "reputazione",
    "reputazione_evento", "visione",
    # il tavolo: scontri, tiri, diario, richieste, legami
    "issues", "scontri", "rolls", "roll_requests", "journal_entries", "tickets", "legami", "segreti_legami",
    "mappa_disposizioni", "mappa_posizione", "mappa_persone",
    # D468–D474 (revisione 0108): i tocchi, i contatti e i partecipanti degli eventi del tempo asincrono
    "tocco_tempo", "contatto_tempo", "evento_partecipante",
    # D561-T (revisione 0142): le copie dello stato di PNG ed esemplari, per chi legge a un presente indietro
    "istantanea",
    # D497 (revisione 0116): ciò che il giocatore ha già visto dei suoi PG e le novità
    "novita_vista", "novita",
    # D510 (revisione 0124): `mezzo_viaggio` e `distanza` restano fuori, come `possedimento`: contano come catalogo
    # (la scelta prudente); `calendario_luna` è catalogo, come i mesi
    # D508 (revisione 0125): gli altri nomi di un PNG
    "png_alias",
    # D586 (revisione 0144): i PNG che un PG ha incontrato
    "png_incontrato",
    # D587 (revisione 0145): i ricordi di PG e PNG
    "ricordo",
    # D515 (revisione 0126): da quali preset è nato un PNG e quali spunti ha pescato
    "npc_preset", "npc_spunto",
    # D609 (revisione 0149): il registro dei movimenti e gli scambi avvenuti
    "movimento", "scambio", "scambio_riga", "pressione", "pressione_ritocco",
    # D610 (revisione 0154): il costo di ciò che ognuno ha, una memoria del registro
    "costo_medio",
    # D646 (revisione 0159): i lavori in corso e i loro tiri; pezzi e progetti contano come catalogo
    "lavoro", "lavoro_pezzo", "lavoro_forza", "passaggio", "conoscenza",
    # D719 (revisione 0181): l'oggetto che qualcuno ha aperto al tavolo
    "libro_aperto", "libro_aperto_colpo",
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
    """Una definizione del catalogo: come `di_sessione`, ma resta valida finché nessuno scrive il catalogo, anche fra
    le richieste (vedi il modulo). `calcola` legge con istruzioni SQL od oggetti del catalogo, mai da oggetti dello
    stato già caricati."""
    if in_sospeso_nel_catalogo(db):
        return calcola()
    ricordo = db.info.get(_CATALOGO, {}).get(chiave)
    if ricordo is not None and ricordo[0] == _generazione[0]:
        v = ricordo[1]
    elif chiave in db.info.get(_MEMO, {}) and not in_sospeso(db):  # un calcolo che legge anche lo stato (sotto)
        _dallo_stato()
        v = db.info[_MEMO][chiave]
    else:
        processo = _del_processo(db)
        ricordo = processo.prendi(chiave) if processo is not None else None
        if ricordo is not None:
            db.info.setdefault(_CATALOGO, {})[chiave] = ricordo
            v = ricordo[1]
            return copy.deepcopy(v) if copia else v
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
            if processo is not None and _semplice(v):
                processo.metti(chiave, generazione, v)
    return copy.deepcopy(v) if copia else v


# ---------------------------------------------------------------- fra le richieste (D367, scelte 4750–4757)

_DATA_VERSION = "statisfy_data_version"  # nella `info` della connessione: l'ultimo `PRAGMA data_version` visto
_MASSIMO = 4096  # ricordi per engine: oltre, la memoria si svuota (le chiavi con gruppi di id possono essere tante)


class _Processo:
    """La memoria delle definizioni del catalogo di un engine, condivisa fra le sessioni e i thread: solo i ricordi
    della generazione di adesso."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.generazione = -1
        self.ricordi: dict[Hashable, Any] = {}

    def prendi(self, chiave: Hashable) -> tuple[int, Any] | None:
        with self.lock:
            if self.generazione != _generazione[0] or chiave not in self.ricordi:
                return None
            return self.generazione, self.ricordi[chiave]

    def metti(self, chiave: Hashable, generazione: int, v: Any) -> None:
        with self.lock:
            if generazione != _generazione[0]:
                return
            if self.generazione != generazione or len(self.ricordi) >= _MASSIMO:
                self.generazione, self.ricordi = generazione, {}
            self.ricordi[chiave] = v


_processi: "weakref.WeakKeyDictionary[Engine, _Processo]" = weakref.WeakKeyDictionary()


def _del_processo(db: Session) -> _Processo | None:
    """La memoria del processo per l'engine della sessione, se la sessione può usarla adesso; altrimenti None."""
    conn = db.connection()
    if conn.dialect.name != "sqlite" or conn.info.get(_SCRITTO):
        return None  # solo SQLite ha `data_version`; con scritture del catalogo non confermate si legge da sé
    if not db.info.get(_VALIDATA):
        _valida(conn)
        db.info[_VALIDATA] = True
    if not _vista_attuale(db):
        return None
    with _lock:
        p = _processi.get(conn.engine)
        if p is None:
            p = _processi[conn.engine] = _Processo()
    return p


def _valida(conn) -> None:
    """Qualcun altro ha confermato una scrittura da quando questa connessione ha guardato l'ultima volta (o la
    connessione è nuova)? Allora la memoria del catalogo non vale più: la generazione avanza. Le scritture di questa
    connessione non cambiano il suo `data_version`: le conta già la generazione."""
    from .db import data_version  # import locale: db non dipende da memo
    dv = data_version(conn)
    if conn.info.get(_DATA_VERSION) != dv:
        conn.info[_DATA_VERSION] = dv
        _avanza()


def _vista_attuale(db: Session) -> bool:
    """La sessione vede il catalogo com'è adesso: nessuno l'ha scritto da quando ha cominciato, oppure non tiene
    oggetti del catalogo (con `expire_on_commit=False` un oggetto caricato prima di una scrittura resta vecchio, e un
    calcolo che lo legge non va ricordato per gli altri)."""
    g = _generazione[0]
    if db.info.get(_ANCORA) == g:
        return True
    if db.info.get(_VECCHIA) == g:  # già guardato a questa generazione: non si riguarda a ogni definizione
        return False
    for obj in list(db.identity_map.values()):
        if not {t.name for t in object_mapper(obj).tables} <= STATO:
            db.info[_VECCHIA] = g
            return False
    db.info[_ANCORA] = g
    return True


_SEMPLICI = (str, int, float, bool, bytes, Decimal, date, datetime, time, timedelta, type(None))


def _semplice(v: Any) -> bool:
    """Un valore che si può dare a ogni sessione: niente oggetti ORM (legati alla sessione che li ha caricati)."""
    if isinstance(v, _SEMPLICI):
        return True
    if isinstance(v, dict):
        return all(_semplice(k) and _semplice(x) for k, x in v.items())
    if isinstance(v, (list, tuple, set, frozenset)):
        return all(_semplice(x) for x in v)
    return False
