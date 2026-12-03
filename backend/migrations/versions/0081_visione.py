"""La visione (D354, D371): chi guarda che cosa, con che grado, perché.

Revisione 0081 (precedente: 0080).
- **`visione`** (nuova): le visioni scritte. Chi guarda è uno fra PG, PNG, esemplare e organizzazione (i membri
  ereditano); il dato è uno fra PG, PNG, esemplare e istanza di status, con un campo facoltativo (vita, risorse,
  statistiche, livello, difese, status, abilità); il grado va da 0 (nulla) a 4 (intero); la fonte è `master` (il
  Master rivela, vince su tutto) o `altri` (saperlo da un altro, con chi l'ha detto). `chiave` è unica: la scrive
  app/visione.py dalla terna osservatore-dato-campo e dalla fonte.
  Le altre fonti (esserne parte, percepire) si calcolano in lettura: niente righe.

Nessuna conversione: la tabella nasce vuota. I casi di oggi (status nascosti, missioni, legami, regni pubblici) si
convertono nei passi successivi di D354, ognuno con la sua revisione.

Idempotente: con la tabella già presente non fa nulla. All'indietro: la tabella si toglie (le visioni scritte si
perdono).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0081'
down_revision = '0080'
branch_labels = None
depends_on = None

TAB = "visione"
CAMPI = ("", "vita", "risorse", "statistiche", "livello", "difese", "status", "abilita")
FONTI = ("master", "altri")
INDICI = ("pg_id", "npc_id", "creatura_id", "regno_id", "di_pg_id", "di_npc_id", "di_creatura_id", "di_status_id", "da_pg_id", "da_npc_id")


def _in(col: str, valori: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table(TAB):
        return
    op.create_table(
        TAB,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chiave", sa.String(length=120), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=True),
            sa.Column("npc_id", sa.Integer(), nullable=True),
            sa.Column("creatura_id", sa.Integer(), nullable=True),
            sa.Column("regno_id", sa.Integer(), nullable=True),
            sa.Column("di_pg_id", sa.Integer(), nullable=True),
            sa.Column("di_npc_id", sa.Integer(), nullable=True),
            sa.Column("di_creatura_id", sa.Integer(), nullable=True),
            sa.Column("di_status_id", sa.Integer(), nullable=True),
            sa.Column("da_pg_id", sa.Integer(), nullable=True),
            sa.Column("da_npc_id", sa.Integer(), nullable=True),
        sa.Column("campo", sa.String(length=20), server_default="", nullable=False),
        sa.Column("grado", sa.Integer(), nullable=False),
        sa.Column("fonte", sa.String(length=10), nullable=False),
        sa.Column("nota", sa.String(length=500), server_default="", nullable=False),
        sa.Column("at", sa.String(length=40), server_default="", nullable=False),
        sa.CheckConstraint("(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) "
                           "+ (regno_id IS NOT NULL) = 1", name=op.f("ck_visione_osservatore")),
        sa.CheckConstraint("(di_pg_id IS NOT NULL) + (di_npc_id IS NOT NULL) + (di_creatura_id IS NOT NULL) "
                           "+ (di_status_id IS NOT NULL) = 1", name=op.f("ck_visione_dato")),
        sa.CheckConstraint(_in("campo", CAMPI), name=op.f("ck_visione_campo")),
        sa.CheckConstraint(_in("fonte", FONTI), name=op.f("ck_visione_fonte")),
        sa.CheckConstraint("grado >= 0 AND grado <= 4", name=op.f("ck_visione_grado")),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_visione_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_visione_npc_id_npcs"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["creatura_id"], ["creatura_istanza.id"], name=op.f("fk_visione_creatura_id_creatura_istanza"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["regno_id"], ["regno.voce_id"], name=op.f("fk_visione_regno_id_regno"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["di_pg_id"], ["characters.id"], name=op.f("fk_visione_di_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["di_npc_id"], ["npcs.id"], name=op.f("fk_visione_di_npc_id_npcs"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["di_creatura_id"], ["creatura_istanza.id"], name=op.f("fk_visione_di_creatura_id_creatura_istanza"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["di_status_id"], ["status_istanza.id"], name=op.f("fk_visione_di_status_id_status_istanza"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["da_pg_id"], ["characters.id"], name=op.f("fk_visione_da_pg_id_characters"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["da_npc_id"], ["npcs.id"], name=op.f("fk_visione_da_npc_id_npcs"),
                                    ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_visione")),
        sa.UniqueConstraint("chiave", name=op.f("uq_visione_chiave")),
        sqlite_autoincrement=True)
    for col in INDICI:
        op.create_index(op.f(f"ix_visione_{col}"), TAB, [col], unique=False)


def downgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table(TAB):
        return
    for col in INDICI:
        op.drop_index(op.f(f"ix_visione_{col}"), table_name=TAB)
    op.drop_table(TAB)
