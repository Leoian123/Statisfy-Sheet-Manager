"""Il link di rientro (D505; tavolo simulato del 7 dicembre: il Master dettava al giocatore la password provvisoria,
e il giocatore non voleva scrivere password ricevute in chat; 2026-12-08).

Revisione 0119 (precedente: 0118).
- **Nuova** `rientro` (D505): un link che il Master genera per un account esistente. Chi lo apre sceglie una password
  nuova ed entra; le altre sessioni dell'account si chiudono. Si usa una volta sola e scade (24 ore). Del segreto si
  conserva solo l'impronta (`segreto_hash`, SHA-256 in esadecimale), come per `invito`. La riga ricorda l'account,
  chi l'ha creato, quando scade, quando è stato usato oppure ritirato (`ck_rientro_stato`: non tutte e due).
Nessuna conversione. La sessione che si rinnova (stessa decisione) non tocca lo schema: vive nei token.

Idempotente: la tabella solo se manca. Tornando indietro (`downgrade`) la tabella si toglie: i link aperti smettono
di valere.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0119'
down_revision = '0118'
branch_labels = None
depends_on = None

TAB = "rientro"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def upgrade() -> None:
    conn = op.get_bind()
    if TAB in _tabelle(conn):
        return
    op.create_table(
        TAB,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("segreto_hash", sa.String(length=64), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("creato_da", sa.Integer(), nullable=True),
        sa.Column("creato_at", sa.String(length=40), server_default="", nullable=False),
        sa.Column("scade_at", sa.String(length=40), nullable=False),
        sa.Column("usato_at", sa.String(length=40), nullable=True),
        sa.Column("ritirato_at", sa.String(length=40), nullable=True),
        sa.CheckConstraint("usato_at IS NULL OR ritirato_at IS NULL", name=op.f("ck_rientro_stato")),
        sa.ForeignKeyConstraint(["account_id"], ["users.id"], name=op.f("fk_rientro_account_id_users"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["creato_da"], ["users.id"], name=op.f("fk_rientro_creato_da_users"),
                                ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rientro")),
        sqlite_autoincrement=True)
    op.create_index(op.f("ix_rientro_segreto_hash"), TAB, ["segreto_hash"], unique=True)
    op.create_index(op.f("ix_rientro_account_id"), TAB, ["account_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if TAB in _tabelle(conn):
        op.drop_table(TAB)
