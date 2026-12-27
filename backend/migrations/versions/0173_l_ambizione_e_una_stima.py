"""L'ambizione di un progetto non si sceglie più: è una stima (D708).

Revisione 0173 (precedente: 0172).
- **Crea** `lavoro_forza`: la forza oltre cui chi lavora non vuole andare in una promessa di quel lavoro.
- **Restringe** `progetto`: via `rarita_id`, l'ambizione scelta a mano.
Nessuna conversione: la rarità a cui un progetto arriverebbe la dicono le promesse e chi lavora.

Idempotente: ciò che c'è già non si tocca. All'indietro le forze si perdono, e ogni progetto riceve la prima rarità della scala.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0173'
down_revision = '0172'
branch_labels = None
depends_on = None

md = sa.MetaData()
progetto = sa.Table("progetto", md, sa.Column("rarita_id", sa.Integer))
rarita = sa.Table("rarita", md, sa.Column("voce_id", sa.Integer), sa.Column("ordine", sa.Integer))


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if "lavoro_forza" not in sa.inspect(conn).get_table_names():
        op.create_table(
            "lavoro_forza",
            sa.Column("lavoro_id", sa.Integer(), nullable=False),
            sa.Column("pezzo_id", sa.Integer(), nullable=False),
            sa.Column("forza", sa.Float(), nullable=False),
            sa.CheckConstraint("forza > 0", name=op.f("ck_lavoro_forza_forza")),
            sa.ForeignKeyConstraint(["lavoro_id"], ["lavoro.id"], name=op.f("fk_lavoro_forza_lavoro_id_lavoro"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["pezzo_id"], ["pezzo.voce_id"], name=op.f("fk_lavoro_forza_pezzo_id_pezzo")),
            sa.PrimaryKeyConstraint("lavoro_id", "pezzo_id", name=op.f("pk_lavoro_forza")))
        op.create_index(op.f("ix_lavoro_forza_pezzo_id"), "lavoro_forza", ["pezzo_id"], unique=False)
    if "rarita_id" in _colonne(conn, "progetto"):
        with op.batch_alter_table("progetto", schema=None) as b:
            b.drop_index(b.f("ix_progetto_rarita_id"))
            b.drop_constraint(b.f("fk_progetto_rarita_id_rarita"), type_="foreignkey")
            b.drop_column("rarita_id")


def downgrade() -> None:
    conn = op.get_bind()
    if "rarita_id" not in _colonne(conn, "progetto"):
        with op.batch_alter_table("progetto", schema=None) as b:
            b.add_column(sa.Column("rarita_id", sa.Integer(), nullable=True))
        prima = conn.scalar(sa.select(rarita.c.voce_id).order_by(rarita.c.ordine).limit(1))
        conn.execute(sa.update(progetto).values(rarita_id=prima))
        with op.batch_alter_table("progetto", schema=None) as b:
            b.alter_column("rarita_id", existing_type=sa.Integer(), nullable=False)
            b.create_foreign_key(b.f("fk_progetto_rarita_id_rarita"), "rarita", ["rarita_id"], ["voce_id"])
            b.create_index(b.f("ix_progetto_rarita_id"), ["rarita_id"], unique=False)
    if "lavoro_forza" in sa.inspect(conn).get_table_names():
        op.drop_table("lavoro_forza")
