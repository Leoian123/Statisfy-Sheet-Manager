"""Il giocatore dice fatto un passo di una missione: è una richiesta al Master (D558, D558-T).

Revisione 0141 (precedente: 0140).
- **Espandi** `tickets`: il CHECK `decisione_tipo` conta anche `passo_missione` (l'obiettivo che il giocatore dice
  fatto; se il Master accetta, si spunta).
Nessuna conversione: prima nessuna richiesta era di questo tipo.

Idempotente: se il CHECK conta già il tipo nuovo non fa nulla. All'indietro le richieste di questo tipo diventano
richieste di contenuto.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""

import logging

from alembic import op
import sqlalchemy as sa


revision = '0141'
down_revision = '0140'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI_PRIMA = ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo',
              'class_up', 'incantesimo', 'missione', 'evento', 'routine', 'ramo', 'recupero', 'progresso_routine',
              'improvvisato')
NUOVI = ('passo_missione',)
TIPI_DOPO = TIPI_PRIMA + NUOVI
CK = "ck_tickets_decisione_tipo"

md = sa.MetaData()
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("kind", sa.String),
                   sa.Column("decisione_tipo", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0089."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, sqlite_autoincrement=True)
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None and self.ultimo is not None:
            ora = self.conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == self.tabella))
            if ora is None:
                self.conn.execute(sa.insert(sqlite_sequence).values(name=self.tabella, seq=self.ultimo))
            elif ora < self.ultimo:
                self.conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == self.tabella)
                                  .values(seq=self.ultimo))
        return esito


def _ha_i_nuovi(conn) -> bool:
    for ck in sa.inspect(conn).get_check_constraints("tickets"):
        if ck.get("name") == CK:
            return all(repr(t) in (ck.get("sqltext") or "") for t in NUOVI)
    return False


def _tipi(conn, tipi) -> None:
    with _Ricostruita(conn, "tickets") as b:
        b.drop_constraint(b.f(CK), type_="check")
        b.create_check_constraint(b.f(CK), "decisione_tipo IS NULL OR " + _in("decisione_tipo", tipi))


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("tickets") or _ha_i_nuovi(conn):
        return
    _tipi(conn, TIPI_DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("tickets"):
        return
    n = conn.execute(sa.update(tickets).where(tickets.c.decisione_tipo.in_(NUOVI))
                     .values(kind="contenuto", decisione_tipo=None)).rowcount
    if n:
        log.info("0141 all'indietro: %d richieste di passi fatti diventano richieste di contenuto.", n)
    _tipi(conn, TIPI_PRIMA)
