"""La fatica di ogni passaggio (D713).

Revisione 0175 (precedente: 0174).
- `passaggio.fatica`: quanta ne è costata, dopo gli sconti di allora. I passaggi che ci sono restano senza: non la si sa (D59).

Idempotente: ciò che c'è già non si tocca. All'indietro la fatica scritta si perde.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0175'
down_revision = '0174'
branch_labels = None
depends_on = None


def _c_e(conn) -> bool | None:
    """Se la colonna c'è; None senza la tabella."""
    i = sa.inspect(conn)
    return "fatica" in {c["name"] for c in i.get_columns("passaggio")} if i.has_table("passaggio") else None


def upgrade() -> None:
    if _c_e(op.get_bind()) is False:
        op.add_column("passaggio", sa.Column("fatica", sa.Float(), nullable=True))


def downgrade() -> None:
    if _c_e(op.get_bind()):
        op.drop_column("passaggio", "fatica")
