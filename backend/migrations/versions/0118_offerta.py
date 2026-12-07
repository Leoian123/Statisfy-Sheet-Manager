"""L'offerta come pezzo (D500; tavolo simulato del 7 dicembre: comprare il pane da Marta, dare corone a un PNG,
accettare il lavoro di Piero passavano a voce, e il giocatore toglieva le monete dalla scheda a mano).

Revisione 0118 (precedente: 0117).
- **Nuova** `offerta`: chi offre (un PG o un PNG), a chi (un PG o un PNG), la missione da prendere facoltativa, la
  nota, lo stato (aperta, accettata, rifiutata, ritirata), l'autore, la partecipazione nata.
- **Nuova** `offerta_voce`: un oggetto per definizione e quantità, dato o chiesto in cambio; `dal_catalogo` per un PNG.
Nessuna conversione: `missione_offerta` (la condivisione fra giocatori, D267) resta com'è.

Idempotente: ogni tabella solo se manca. All'indietro le due tabelle si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0118'
down_revision = '0117'
branch_labels = None
depends_on = None

OFF = "offerta"
VOCE = "offerta_voce"
STATI = ("aperta", "accettata", "rifiutata", "ritirata")
LATI = ("dai", "chiedi")


def _in(col: str, valori: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def upgrade() -> None:
    tab = set(sa.inspect(op.get_bind()).get_table_names())
    if OFF not in tab and {"characters", "npcs", "missione", "users", "missione_partecipazione"} <= tab:
        op.create_table(
            OFF,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("da_pg_id", sa.Integer(), nullable=True),
            sa.Column("da_npc_id", sa.Integer(), nullable=True),
            sa.Column("a_pg_id", sa.Integer(), nullable=True),
            sa.Column("a_npc_id", sa.Integer(), nullable=True),
            sa.Column("missione_id", sa.Integer(), nullable=True),
            sa.Column("nota", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("stato", sa.String(length=10), nullable=False, server_default="aperta"),
            sa.Column("autore_id", sa.Integer(), nullable=True),
            sa.Column("creata_at", sa.String(length=40), nullable=False, server_default=""),
            sa.Column("decisa_at", sa.String(length=40), nullable=True),
            sa.Column("partecipazione_id", sa.Integer(), nullable=True),
            sa.CheckConstraint(_in("stato", STATI), name=op.f(f"ck_{OFF}_stato")),
            sa.CheckConstraint("(da_pg_id IS NOT NULL) + (da_npc_id IS NOT NULL) = 1", name=op.f(f"ck_{OFF}_da")),
            sa.CheckConstraint("(a_pg_id IS NOT NULL) + (a_npc_id IS NOT NULL) = 1", name=op.f(f"ck_{OFF}_a")),
            sa.CheckConstraint("da_pg_id IS NULL OR a_pg_id IS NULL OR da_pg_id <> a_pg_id",
                               name=op.f(f"ck_{OFF}_altro_pg")),
            sa.CheckConstraint("da_npc_id IS NULL OR a_npc_id IS NULL OR da_npc_id <> a_npc_id",
                               name=op.f(f"ck_{OFF}_altro_npc")),
            sa.ForeignKeyConstraint(["da_pg_id"], ["characters.id"], name=op.f(f"fk_{OFF}_da_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["da_npc_id"], ["npcs.id"], name=op.f(f"fk_{OFF}_da_npc_id_npcs"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["a_pg_id"], ["characters.id"], name=op.f(f"fk_{OFF}_a_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["a_npc_id"], ["npcs.id"], name=op.f(f"fk_{OFF}_a_npc_id_npcs"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["missione_id"], ["missione.id"], name=op.f(f"fk_{OFF}_missione_id_missione"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["autore_id"], ["users.id"], name=op.f(f"fk_{OFF}_autore_id_users"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["partecipazione_id"], ["missione_partecipazione.id"],
                                    name=op.f(f"fk_{OFF}_partecipazione_id_missione_partecipazione"),
                                    ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{OFF}")),
            sqlite_autoincrement=True)
        for col in ("da_pg_id", "da_npc_id", "a_pg_id", "a_npc_id", "missione_id"):
            op.create_index(op.f(f"ix_{OFF}_{col}"), OFF, [col], unique=False)
    tab = set(sa.inspect(op.get_bind()).get_table_names())
    if VOCE not in tab and {OFF, "oggetto"} <= tab:
        op.create_table(
            VOCE,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("offerta_id", sa.Integer(), nullable=False),
            sa.Column("lato", sa.String(length=6), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("quantita", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("dal_catalogo", sa.Boolean(), nullable=False, server_default="0"),
            sa.CheckConstraint(_in("lato", LATI), name=op.f(f"ck_{VOCE}_lato")),
            sa.CheckConstraint("quantita >= 1", name=op.f(f"ck_{VOCE}_quantita")),
            sa.ForeignKeyConstraint(["offerta_id"], [f"{OFF}.id"], name=op.f(f"fk_{VOCE}_offerta_id_{OFF}"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f(f"fk_{VOCE}_oggetto_id_oggetto")),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{VOCE}")),
            sqlite_autoincrement=True)
        op.create_index(op.f(f"ix_{VOCE}_offerta_id"), VOCE, ["offerta_id"], unique=False)
        op.create_index(op.f(f"ix_{VOCE}_oggetto_id"), VOCE, ["oggetto_id"], unique=False)


def downgrade() -> None:
    tab = set(sa.inspect(op.get_bind()).get_table_names())
    for t in (VOCE, OFF):
        if t in tab:
            op.drop_table(t)
