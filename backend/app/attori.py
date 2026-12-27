"""**Il portatore nei modelli** (D522, D523, revisione 0132): come una riga indica un PG, un PNG o un esemplare.

Nel database c'è una colonna sola, `portatore_id` (o `<prefisso>_portatore_id`), con la sua chiave esterna verso
`portatore`. Chi gioca resta indicato anche con il suo id (`pg_id`, `npc_id`, `creatura_id`: gli URL, i JSON, i log),
e qui sta la traduzione, una volta sola:

- `attore("pg_id", "pg")` in un modello è quell'id **ricavato**: si legge, si scrive (`Modello(pg_id=3)`,
  `riga.npc_id = 7`) e si confronta nelle interrogazioni (`Modello.pg_id == 3` diventa un confronto su
  `portatore_id`, che ha l'indice). Nessuna colonna.
- Un PG, un PNG o un esemplare nuovo **riceve la sua riga `portatore`** al salvataggio (`before_flush`), e chi lo
  elimina la toglie: le righe di stato la seguono (ON DELETE). È il solo punto che scrive `portatore`.
- Da `portatore_id` all'id: una tabella per sessione, letta in una volta (nessuna interrogazione per riga). Gli id di
  `portatore` non si riusano (AUTOINCREMENT), quindi vale per tutta la sessione; un annullamento la svuota.

Le mappe fra tipi, classi ed etichette per il resto del programma stanno in app/portatore.py."""
from sqlalchemy import Table, case, event, insert, literal, or_, select, and_, union_all
from sqlalchemy.ext.hybrid import Comparator, hybrid_property
from sqlalchemy.orm import Session, object_session
from sqlalchemy.sql import operators

MODELLI: dict[str, type] = {}  # tipo → classe («pg» → Character); lo riempie `registra`, dai modelli
TIPO: dict[type, str] = {}
_PORTATORE: list[Table] = []  # la tabella `portatore`
_COPIE: list[type] = []  # la classe delle copie degli oggetti, che portano i loro status (D661, D715)
COPIA = "copia"

_INFO = "statisfy_portatori"  # nella `info` della sessione: {portatore_id: (tipo, id)}


# ---------------------------------------------------------------- da portatore_id all'id e ritorno

def _carica(session: Session) -> dict[int, tuple[str, int]]:
    righe = union_all(*(select(m.__table__.c.portatore_id, literal(t), m.__table__.c.id) for t, m in MODELLI.items()),
                      *(select(m.__table__.c.suo_portatore_id, literal(COPIA), m.__table__.c.id)
                        .where(m.__table__.c.suo_portatore_id.is_not(None)) for m in _COPIE))
    mappa = {pid: (tipo, i) for pid, tipo, i in session.connection().execute(righe)}
    session.info[_INFO] = mappa
    return mappa


def chi_e(session: Session, portatore_id: int | None) -> tuple[str, int] | None:
    """(tipo, id) di un portatore; None se non c'è. Il tipo di una copia è `COPIA`: porta status e nient'altro."""
    if portatore_id is None:
        return None
    mappa = session.info.get(_INFO)
    if mappa is None or portatore_id not in mappa:
        mappa = _carica(session)
    return mappa.get(portatore_id)


def portatore_di(session: Session, tipo: str, ident: int | None) -> int | None:
    """Il `portatore_id` del PG, PNG o esemplare con quell'id; None se non c'è."""
    if ident is None:
        return None
    for o in session.new:  # appena creato e non ancora scritto, con un id scelto
        if TIPO.get(type(o)) == tipo and o.id == ident:
            return o.portatore_id
    o = session.identity_map.get(session.identity_key(MODELLI[tipo], ident))
    if o is not None and o.portatore_id is not None:
        return o.portatore_id
    t = MODELLI[tipo].__table__
    return session.connection().scalar(select(t.c.portatore_id).where(t.c.id == ident))


# ---------------------------------------------------------------- l'id ricavato

class _Confronto(Comparator):
    """`Modello.pg_id` in un'interrogazione: ogni confronto diventa un confronto su `portatore_id`."""

    def __init__(self, cls, colonna: str, tipo: str):
        self.col, self.tipo = getattr(cls, colonna), tipo

    def _entita(self):
        return MODELLI[self.tipo].__table__.alias()

    def _dei_miei(self):
        return self.col.in_(select(self._entita().c.portatore_id))

    def _di(self, altro):
        e = self._entita()
        return self.col == select(e.c.portatore_id).where(e.c.id == altro).correlate_except(e).scalar_subquery()

    def __clause_element__(self):
        e = self._entita()
        # il `case` tiene la tabella di chi legge fra quelle dell'interrogazione
        return case((self.col.is_not(None),
                     select(e.c.id).where(e.c.portatore_id == self.col).correlate_except(e).scalar_subquery()))

    def operate(self, op, *altri, **kw):
        altro = altri[0] if altri else None
        if op in (operators.eq, operators.ne, operators.is_, operators.is_not):
            uguale = op in (operators.eq, operators.is_)
            if altro is None:
                return or_(self.col.is_(None), ~self._dei_miei()) if uguale else self._dei_miei()
            suo = getattr(altro, "comparator", altro)
            if isinstance(suo, _Confronto):
                c = and_(self.col == suo.col, self._dei_miei(), suo._dei_miei())
            else:
                c = self._di(altro)
            return c if uguale else and_(self._dei_miei(), ~c)
        if op in (operators.in_op, operators.not_in_op):
            e = self._entita()
            c = self.col.in_(select(e.c.portatore_id).where(e.c.id.in_(altro)))
            return c if op is operators.in_op else and_(self._dei_miei(), ~c)
        return op(self.__clause_element__(), *altri, **kw)

    def reverse_operate(self, op, altro, **kw):
        return op(altro, self.__clause_element__(), **kw)


def _attese(riga) -> dict[str, tuple[str, int]]:
    """Gli id scritti su una riga che non è ancora in una sessione: {colonna: (tipo, id)}."""
    return riga.__dict__.setdefault("_attori_attesi", {})


def attore(nome: str, tipo: str, colonna: str = "portatore_id") -> hybrid_property:
    """L'id del PG («pg»), del PNG («npc») o dell'esemplare («creatura») che la colonna `colonna` indica."""
    def leggi(self) -> int | None:
        atteso = self.__dict__.get("_attori_attesi", {}).get(colonna)
        if atteso is not None:
            return atteso[1] if atteso[0] == tipo else None
        pid = getattr(self, colonna)
        s = object_session(self)
        if pid is None or s is None:
            return None
        chi = chi_e(s, pid)
        return chi[1] if chi is not None and chi[0] == tipo else None

    def scrivi(self, ident: int | None) -> None:
        if ident is None:
            if leggi(self) is not None:  # era suo: ora di nessuno
                _attese(self).pop(colonna, None)
                setattr(self, colonna, None)
            return
        s = object_session(self)
        pid = portatore_di(s, tipo, ident) if s is not None else None
        if pid is None:
            _attese(self)[colonna] = (tipo, ident)  # lo risolve `_prima_del_flush`
        else:
            _attese(self).pop(colonna, None)
            setattr(self, colonna, pid)

    leggi.__name__ = nome
    return hybrid_property(leggi, scrivi, custom_comparator=lambda cls: _Confronto(cls, colonna, tipo))


# ---------------------------------------------------------------- chi scrive `portatore`

def registra(portatore: Table, **modelli: type) -> None:
    """Dichiara le classi dei portatori (dai modelli, una volta): il tipo è il nome dell'argomento."""
    _PORTATORE[:] = [portatore]
    for tipo, cls in modelli.items():
        MODELLI[tipo] = cls
        TIPO[cls] = tipo
        event.listen(cls, "after_insert", _nato)
        event.listen(cls, "after_delete", _eliminato)


def registra_copie(cls: type) -> None:
    """La classe delle copie degli oggetti (dai modelli, una volta): tolta una copia se ne va la sua riga, con gli status."""
    _COPIE[:] = [cls]
    event.listen(cls, "after_delete", _copia_eliminata)


def di_una_copia(session: Session, copia) -> int:
    """La riga `portatore` di una copia, che nasce con il suo primo status (D661, D715)."""
    if copia.suo_portatore_id is None:
        copia.suo_portatore_id = session.connection().execute(
            insert(_PORTATORE[0]).values(tipo=COPIA)).inserted_primary_key[0]
        session.flush()
        if _INFO in session.info:
            session.info[_INFO][copia.suo_portatore_id] = (COPIA, copia.id)
    return copia.suo_portatore_id


def _copia_eliminata(_mapper, conn, o) -> None:
    if o.suo_portatore_id is not None:
        t = _PORTATORE[0]
        conn.execute(t.delete().where(t.c.id == o.suo_portatore_id))


@event.listens_for(Session, "before_flush")
def _prima_del_flush(session: Session, _ctx, _istanze) -> None:
    nuovi = list(session.new)
    for o in nuovi:
        if type(o) in TIPO and o.portatore_id is None:
            o.portatore_id = session.connection().execute(
                insert(_PORTATORE[0]).values(tipo=TIPO[type(o)])).inserted_primary_key[0]
    for o in (*nuovi, *session.dirty):
        attesi = o.__dict__.get("_attori_attesi")
        for colonna, (tipo, ident) in list((attesi or {}).items()):
            pid = portatore_di(session, tipo, ident)
            if pid is None:
                raise LookupError(f"{type(o).__name__}: nessun portatore «{tipo}» con id {ident}.")
            setattr(o, colonna, pid)
            del attesi[colonna]


def _nato(_mapper, _conn, o) -> None:
    s = object_session(o)
    if s is not None and _INFO in s.info:
        s.info[_INFO][o.portatore_id] = (TIPO[type(o)], o.id)


# chi deve dire qualcosa prima che un portatore sparisca con le sue righe: fn(conn, portatore_id) (app/registro.py)
PRIMA_DI_ELIMINARE: list = []


def _eliminato(_mapper, conn, o) -> None:
    t = _PORTATORE[0]
    for fn in PRIMA_DI_ELIMINARE:
        fn(conn, o.portatore_id)
    for c in (m.__table__.c for m in _COPIE):  # le sue copie se ne vanno con lui: anche ciò che portano
        conn.execute(t.delete().where(t.c.id.in_(select(c.suo_portatore_id).where(c.portatore_id == o.portatore_id))))
    conn.execute(t.delete().where(t.c.id == o.portatore_id))


@event.listens_for(Session, "after_soft_rollback")
def _annullata(session: Session, _precedente) -> None:
    session.info.pop(_INFO, None)
