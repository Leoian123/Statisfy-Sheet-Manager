"""Gli eventi del calendario (D383, il calendario passo 3): un innesco «evento», del mondo, con una durata.

Revisione 0088 (precedente: 0087).
- **Espandi** `innesco`: chi lo possiede è al più uno (il CHECK `proprietario` passa da «= 1» a «<= 1»: nessuno = un
  evento del mondo); `durata_s` (facoltativa, > 0: quanto dura un evento); `pubblico` (lo sanno tutti, come una
  relazione pubblica, D308); `avvisa` (scattato è un avviso per il Master; vero per gli inneschi di prima).
- **Espandi** `tickets`: il CHECK `decisione_tipo` conta anche `evento` (il giocatore propone un evento del mondo).
Nessuna conversione.

Idempotente: con le colonne nuove già presenti non fa nulla. All'indietro gli inneschi senza proprietario e le
richieste di evento si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0088'
down_revision = '0087'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "innesco"
UNO = "(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) + (pg_id IS NOT NULL)"
TIPI_PRIMA = ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo',
              'class_up', 'incantesimo', 'missione')
TIPI_DOPO = TIPI_PRIMA + ('evento',)
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0083."""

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


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or "durata_s" in _colonne(conn, TAB):
        return
    with _Ricostruita(conn, TAB) as b:
        b.add_column(sa.Column("durata_s", sa.Integer(), nullable=True))
        b.add_column(sa.Column("pubblico", sa.Boolean(), server_default="0", nullable=False))
        b.add_column(sa.Column("avvisa", sa.Boolean(), server_default="1", nullable=False))
        b.drop_constraint(b.f("ck_innesco_proprietario"), type_="check")
        b.create_check_constraint(b.f("ck_innesco_proprietario"), UNO + " <= 1")
        b.create_check_constraint(b.f("ck_innesco_durata_s"), "durata_s IS NULL OR durata_s > 0")
    if sa.inspect(conn).has_table("tickets"):
        with _Ricostruita(conn, "tickets") as b:
            b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                      "decisione_tipo IS NULL OR " + _in("decisione_tipo", TIPI_DOPO))


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or "durata_s" not in _colonne(conn, TAB):
        return
    if sa.inspect(conn).has_table("tickets"):
        tk = sa.Table("tickets", sa.MetaData(), autoload_with=conn)
        n = conn.execute(sa.update(tk).where(tk.c.decisione_tipo == "evento")
                         .values(kind="contenuto", decisione_tipo=None)).rowcount
        if n:
            log.warning("D383 (0088): %s richieste di evento diventano richieste di contenuto.", n)
        with _Ricostruita(conn, "tickets") as b:
            b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                      "decisione_tipo IS NULL OR " + _in("decisione_tipo", TIPI_PRIMA))
    i = sa.Table(TAB, sa.MetaData(), autoload_with=conn)
    tolti = conn.execute(sa.delete(i).where(i.c.regno_id.is_(None), i.c.vassallaggio_id.is_(None),
                                            i.c.pg_id.is_(None))).rowcount
    if tolti:
        log.warning("D383 (0088): %s eventi del mondo tolti (il programma di prima non li conosce).", tolti)
    with _Ricostruita(conn, TAB) as b:
        b.drop_constraint(b.f("ck_innesco_durata_s"), type_="check")
        b.drop_constraint(b.f("ck_innesco_proprietario"), type_="check")
        b.create_check_constraint(b.f("ck_innesco_proprietario"), UNO + " = 1")
        b.drop_column("avvisa")
        b.drop_column("pubblico")
        b.drop_column("durata_s")
