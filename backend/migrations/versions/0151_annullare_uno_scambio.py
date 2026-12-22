"""L'annullamento di uno scambio è uno scambio (D620, D623): tappa 4 del motore economico (D613).

Revisione 0151 (precedente: 0150). Solo aggiunte:
- **`scambio`**: `annulla_scambio_id`, lo scambio che questa riga annulla (vuoto = non è un annullamento), con la sua
  chiave esterna e il vincolo di unicità: uno scambio si annulla una volta sola.

Gli scambi che ci sono già restano come sono: nessuno è un annullamento.

Idempotente: una tabella che ha già la colonna non si tocca. All'indietro la colonna si toglie.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0151'
down_revision = '0150'
branch_labels = None
depends_on = None

sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0148."""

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


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if "annulla_scambio_id" not in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            b.add_column(sa.Column("annulla_scambio_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_scambio_annulla_scambio_id_scambio"), "scambio", ["annulla_scambio_id"],
                                 ["id"], ondelete="SET NULL")
            b.create_unique_constraint(b.f("uq_scambio_annulla_scambio_id"), ["annulla_scambio_id"])


def downgrade() -> None:
    conn = op.get_bind()
    if "annulla_scambio_id" in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            b.drop_constraint(b.f("uq_scambio_annulla_scambio_id"), type_="unique")
            b.drop_constraint(b.f("fk_scambio_annulla_scambio_id_scambio"), type_="foreignkey")
            b.drop_column("annulla_scambio_id")
