"""Le ricette e ciò che un portatore sa fare (D644, D666, D670, D688; docs/migrazione/SPEC_CRAFTING_DATI.md).

Revisione 0161 (precedente: 0160). Solo aggiunte:
- **`conoscenza`**: i progetti (preset o ricetta) e i pezzi che un portatore conosce. Nasce vuota: ciò che si è fatto prima
  non insegna all'indietro.
- **`progetto`**: la qualità e l'opera che escono dalla ricetta, il grado e la classe che chiede.
- **`lavoro`**: `bottone`, se è stato fatto con la ricetta; quelli di prima sono tutti a mano.

Idempotente. All'indietro la tabella e le colonne si tolgono; i lavori fatti con la ricetta restano come lavori conclusi.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0161'
down_revision = '0160'
branch_labels = None
depends_on = None

VERSO = (("qualita_id", "qualita"), ("opera_id", "oggetto"), ("classe_id", "classe"))
INDICI = ("portatore_id", "progetto_id", "pezzo_id", "rarita_id", "lavoro_id", "da_id")


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if "grado_richiesto" not in _colonne(conn, "progetto"):
        with op.batch_alter_table("progetto", schema=None) as b:
            b.add_column(sa.Column("grado_richiesto", sa.Integer(), nullable=True))
            b.create_check_constraint(b.f("ck_progetto_grado_richiesto"), "grado_richiesto IS NULL OR grado_richiesto >= 1")
            for c, verso in VERSO:
                b.add_column(sa.Column(c, sa.Integer(), nullable=True))
                b.create_foreign_key(b.f(f"fk_progetto_{c}_{verso}"), verso, [c], ["voce_id"])
                b.create_index(b.f(f"ix_progetto_{c}"), [c], unique=False)
    if "bottone" not in _colonne(conn, "lavoro"):
        op.add_column("lavoro", sa.Column("bottone", sa.Boolean(), server_default="0", nullable=False))
    if not sa.inspect(conn).has_table("conoscenza"):
        op.create_table('conoscenza',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('portatore_id', sa.Integer(), nullable=False),
            sa.Column('progetto_id', sa.Integer(), nullable=True),
            sa.Column('pezzo_id', sa.Integer(), nullable=True),
            sa.Column('come', sa.String(length=10), nullable=True),
            sa.Column('rarita_id', sa.Integer(), nullable=True),
            sa.Column('lavoro_id', sa.Integer(), nullable=True),
            sa.Column('da_id', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=True),
            sa.CheckConstraint('(progetto_id IS NULL) <> (pezzo_id IS NULL)', name=op.f('ck_conoscenza_di_che')),
            sa.CheckConstraint('(progetto_id IS NULL) = (come IS NULL)', name=op.f('ck_conoscenza_come_del_progetto')),
            sa.CheckConstraint("come IN ('preset', 'ricetta')", name=op.f('ck_conoscenza_come')),
            sa.CheckConstraint('rarita_id IS NULL OR pezzo_id IS NOT NULL', name=op.f('ck_conoscenza_rarita')),
            sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'],
                    name=op.f('fk_conoscenza_portatore_id_portatore'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['progetto_id'], ['progetto.voce_id'], name=op.f('fk_conoscenza_progetto_id_progetto')),
            sa.ForeignKeyConstraint(['pezzo_id'], ['pezzo.voce_id'], name=op.f('fk_conoscenza_pezzo_id_pezzo')),
            sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_conoscenza_rarita_id_rarita')),
            sa.ForeignKeyConstraint(['lavoro_id'], ['lavoro.id'],
                    name=op.f('fk_conoscenza_lavoro_id_lavoro'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['da_id'], ['portatore.id'],
                    name=op.f('fk_conoscenza_da_id_portatore'), ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_conoscenza')),
            sa.UniqueConstraint('portatore_id', 'progetto_id', name=op.f('uq_conoscenza_portatore_id_progetto_id')),
            sa.UniqueConstraint('portatore_id', 'pezzo_id', name=op.f('uq_conoscenza_portatore_id_pezzo_id')),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table('conoscenza', schema=None) as b:
            for c in INDICI:
                b.create_index(b.f(f'ix_conoscenza_{c}'), [c], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table("conoscenza"):
        op.drop_table("conoscenza")
    if "bottone" in _colonne(conn, "lavoro"):
        op.drop_column("lavoro", "bottone")
    if "grado_richiesto" in _colonne(conn, "progetto"):
        with op.batch_alter_table("progetto", schema=None) as b:
            b.drop_constraint(b.f("ck_progetto_grado_richiesto"), type_="check")
            b.drop_column("grado_richiesto")
            for c, verso in VERSO:
                b.drop_constraint(b.f(f"fk_progetto_{c}_{verso}"), type_="foreignkey")
                b.drop_index(b.f(f"ix_progetto_{c}"))
                b.drop_column(c)
