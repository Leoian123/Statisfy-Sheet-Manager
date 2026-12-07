"""Le novità per il giocatore (D497; tavolo simulato del 7 dicembre, scelta del 7 dicembre: «differenza nel server»).

Revisione 0116 (precedente: 0115).
- **Nuova** `novita_vista`: per giocatore e PG (unici insieme) l'istantanea di ciò che il giocatore ha già visto della
  scheda e delle missioni (`istantanea`, JSON) e quando (`at`).
- **Nuova** `novita`: le voci comparse, sparite o cambiate da allora (`sezione`, `ref` = l'id della voce, `testo`),
  lette o no (`letta`).
Tolto il giocatore o il PG, le sue righe spariscono (CASCADE). Nessuna conversione: la prima lettura fa l'istantanea
senza novità.

Idempotente: ogni tabella solo se manca. All'indietro le due tabelle si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0116'
down_revision = '0115'
branch_labels = None
depends_on = None

VISTA = "novita_vista"
NOVITA = "novita"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def upgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    if not {"users", "characters"} <= tab:
        return
    if VISTA not in tab:
        op.create_table(
            VISTA,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=False),
            sa.Column("istantanea", sa.JSON(), nullable=False),
            sa.Column("at", sa.String(length=40), nullable=False, server_default=""),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f(f"fk_{VISTA}_user_id_users"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f(f"fk_{VISTA}_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{VISTA}")),
            sa.UniqueConstraint("user_id", "pg_id", name=op.f(f"uq_{VISTA}_user_id_pg_id")))
        op.create_index(op.f(f"ix_{VISTA}_user_id"), VISTA, ["user_id"], unique=False)
        op.create_index(op.f(f"ix_{VISTA}_pg_id"), VISTA, ["pg_id"], unique=False)
    if NOVITA not in tab:
        op.create_table(
            NOVITA,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=False),
            sa.Column("sezione", sa.String(length=20), nullable=False),
            sa.Column("ref", sa.String(length=40), nullable=False, server_default=""),
            sa.Column("testo", sa.String(length=300), nullable=False),
            sa.Column("letta", sa.Boolean(), nullable=False, server_default="0"),
            sa.Column("at", sa.String(length=40), nullable=False, server_default=""),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f(f"fk_{NOVITA}_user_id_users"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f(f"fk_{NOVITA}_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{NOVITA}")),
            sqlite_autoincrement=True)
        op.create_index(op.f(f"ix_{NOVITA}_user_id"), NOVITA, ["user_id"], unique=False)
        op.create_index(op.f(f"ix_{NOVITA}_pg_id"), NOVITA, ["pg_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    for t in (NOVITA, VISTA):
        if t in tab:
            op.drop_table(t)
