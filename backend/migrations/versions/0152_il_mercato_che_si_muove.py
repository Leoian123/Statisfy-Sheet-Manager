"""Il mercato che si muove da solo (D607, D605-T): tappa 6 del motore economico (D613).

Revisione 0152 (precedente: 0151). Solo aggiunte:
- **`scambio`**: `ora_mondo`, l'ora dell'orologio del mondo quando lo scambio è avvenuto (`ora_gioco` è il presente di
  chi agisce, D617). Gli scambi che ci sono già restano con la colonna vuota: sono avvenuti prima che il mercato ci
  fosse e non contano per la pressione.
- **`pressione`**: per un luogo e una categoria di oggetti, le copie comprate o vendute e non ancora riassorbite, e
  l'ora del mondo a cui valevano. Una memoria che si ricostruisce dal registro. Nasce vuota.
- **`pressione_ritocco`**: le correzioni del Master alla pressione, con il motivo. Solo aggiunte.

Idempotente: ciò che c'è già non si tocca. All'indietro le tabelle e la colonna si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0152'
down_revision = '0151'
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
    if "ora_mondo" not in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            b.add_column(sa.Column("ora_mondo", sa.Integer(), nullable=True))
    if not sa.inspect(conn).has_table("pressione"):
        op.create_table(
            "pressione",
            sa.Column("possedimento_id", sa.Integer(), nullable=False),
            sa.Column("categoria_id", sa.Integer(), nullable=False),
            sa.Column("copie", sa.Float(), nullable=False),
            sa.Column("ora", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["categoria_id"], ["categoria_oggetto.voce_id"],
                                    name=op.f("fk_pressione_categoria_id_categoria_oggetto"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["possedimento_id"], ["possedimento.id"],
                                    name=op.f("fk_pressione_possedimento_id_possedimento"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("possedimento_id", "categoria_id", name=op.f("pk_pressione")),
        )
        with op.batch_alter_table("pressione", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_pressione_categoria_id"), ["categoria_id"], unique=False)
    if not sa.inspect(conn).has_table("pressione_ritocco"):
        op.create_table(
            "pressione_ritocco",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("possedimento_id", sa.Integer(), nullable=False),
            sa.Column("categoria_id", sa.Integer(), nullable=False),
            sa.Column("copie", sa.Float(), nullable=False),
            sa.Column("motivo", sa.String(length=200), nullable=False),
            sa.Column("autore_id", sa.Integer(), nullable=True),
            sa.Column("dopo_scambio_id", sa.Integer(), nullable=True),
            sa.Column("sessione_id", sa.Integer(), nullable=True),
            sa.Column("ora_gioco", sa.Integer(), nullable=True),
            sa.Column("at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["autore_id"], ["users.id"], name=op.f("fk_pressione_ritocco_autore_id_users"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["categoria_id"], ["categoria_oggetto.voce_id"],
                                    name=op.f("fk_pressione_ritocco_categoria_id_categoria_oggetto"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["dopo_scambio_id"], ["scambio.id"],
                                    name=op.f("fk_pressione_ritocco_dopo_scambio_id_scambio"), ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["possedimento_id"], ["possedimento.id"],
                                    name=op.f("fk_pressione_ritocco_possedimento_id_possedimento"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["sessione_id"], ["sessione_tavolo.id"],
                                    name=op.f("fk_pressione_ritocco_sessione_id_sessione_tavolo"), ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_pressione_ritocco")),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table("pressione_ritocco", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_pressione_ritocco_categoria_id"), ["categoria_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_pressione_ritocco_possedimento_id"), ["possedimento_id"],
                                  unique=False)
            batch_op.create_index(batch_op.f("ix_pressione_ritocco_sessione_id"), ["sessione_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table("pressione_ritocco"):
        with op.batch_alter_table("pressione_ritocco", schema=None) as batch_op:
            batch_op.drop_index(batch_op.f("ix_pressione_ritocco_sessione_id"))
            batch_op.drop_index(batch_op.f("ix_pressione_ritocco_possedimento_id"))
            batch_op.drop_index(batch_op.f("ix_pressione_ritocco_categoria_id"))
        op.drop_table("pressione_ritocco")
    if sa.inspect(conn).has_table("pressione"):
        with op.batch_alter_table("pressione", schema=None) as batch_op:
            batch_op.drop_index(batch_op.f("ix_pressione_categoria_id"))
        op.drop_table("pressione")
    if "ora_mondo" in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            b.drop_column("ora_mondo")
