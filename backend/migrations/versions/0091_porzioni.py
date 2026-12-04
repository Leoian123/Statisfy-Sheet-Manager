"""Le porzioni del calendario e l'ora di gioco degli obiettivi (D387, il calendario passo 6).

Revisione 0091 (precedente: 0090).
- **Nuova** `porzione`: una finestra di tempo (fissa: `da_ora`/`a_ora`; o relativa all'adesso: `prima_s`/`dopo_s`)
  più un filtro (generi, entità per id), con un nome, del Master; `pg_id` = guardare come quel PG (la visione).
- **Espandi** `missione_obiettivo`: `spuntato_ora`, l'ora di gioco a cui l'obiettivo è stato spuntato (da adesso in
  poi; gli obiettivi già spuntati restano senza: non si sa quando).
Nessuna conversione.

Idempotente: ciò che c'è già non si rifà. All'indietro le porzioni si perdono e l'ora di gioco degli obiettivi pure.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0091'
down_revision = '0090'
branch_labels = None
depends_on = None

TAB = "porzione"
OBI = "missione_obiettivo"
FINESTRA = ("(da_ora IS NOT NULL AND a_ora IS NOT NULL AND prima_s IS NULL AND dopo_s IS NULL AND a_ora >= da_ora) "
            "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NOT NULL AND dopo_s IS NOT NULL "
            "AND prima_s >= 0 AND dopo_s >= 0)")


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB):
        op.create_table(
            TAB,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=80), nullable=False),
            sa.Column("da_ora", sa.Integer(), nullable=True),
            sa.Column("a_ora", sa.Integer(), nullable=True),
            sa.Column("prima_s", sa.Integer(), nullable=True),
            sa.Column("dopo_s", sa.Integer(), nullable=True),
            sa.Column("generi", sa.JSON(), nullable=False),
            sa.Column("entita", sa.JSON(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=True),
            sa.Column("creato_at", sa.String(length=40), nullable=False, server_default=""),
            sa.CheckConstraint(FINESTRA, name=op.f("ck_porzione_finestra")),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_porzione_pg_id_characters"),
                                    ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_porzione")),
            sa.UniqueConstraint("nome", name=op.f("uq_porzione_nome")),
            sqlite_autoincrement=True)
        op.create_index(op.f("ix_porzione_pg_id"), TAB, ["pg_id"], unique=False)
    if sa.inspect(conn).has_table(OBI) and "spuntato_ora" not in _colonne(conn, OBI):
        op.add_column(OBI, sa.Column("spuntato_ora", sa.Integer(), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table(OBI) and "spuntato_ora" in _colonne(conn, OBI):
        with op.batch_alter_table(OBI) as b:
            b.drop_column("spuntato_ora")
    if sa.inspect(conn).has_table(TAB):
        op.drop_index(op.f("ix_porzione_pg_id"), table_name=TAB)
        op.drop_table(TAB)
