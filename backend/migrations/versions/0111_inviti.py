"""Si entra con un link d'invito (D487; partita di prova del 7 dicembre, «mi dai tu un account o lo creo io?»;
2026-12-07).

Revisione 0111 (precedente: 0110).
- **Nuova** `invito` (D487): un link che il Master genera per un giocatore nuovo. Si usa una volta sola e scade. Del
  segreto del link si conserva solo l'impronta (`segreto_hash`, SHA-256 in esadecimale): il link intero si mostra una
  volta sola, a chi lo crea. La riga ricorda chi l'ha creato, quando scade, il nome mostrato suggerito, quando è stato
  usato e quale account ne è nato (`account_id`), oppure quando è stato ritirato. Un invito usato non si ritira
  (`ck_invito_stato`).

Idempotente: ogni passo solo se serve. Tornando indietro (`downgrade`): la tabella si toglie (gli inviti aperti
smettono di valere; gli account nati da un invito restano, senza il ricordo dell'invito).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0111'
down_revision = '0110'
branch_labels = None
depends_on = None

TAB = "invito"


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
        sa.Column("nome_suggerito", sa.String(length=100), server_default="", nullable=False),
        sa.Column("creato_da", sa.Integer(), nullable=True),
        sa.Column("creato_at", sa.String(length=40), server_default="", nullable=False),
        sa.Column("scade_at", sa.String(length=40), nullable=False),
        sa.Column("usato_at", sa.String(length=40), nullable=True),
        sa.Column("account_id", sa.Integer(), nullable=True),
        sa.Column("ritirato_at", sa.String(length=40), nullable=True),
        sa.CheckConstraint("usato_at IS NULL OR ritirato_at IS NULL", name=op.f("ck_invito_stato")),
        sa.ForeignKeyConstraint(["creato_da"], ["users.id"], name=op.f("fk_invito_creato_da_users"),
                                ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["account_id"], ["users.id"], name=op.f("fk_invito_account_id_users"),
                                ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invito")),
        sqlite_autoincrement=True)
    op.create_index(op.f("ix_invito_segreto_hash"), TAB, ["segreto_hash"], unique=True)
    op.create_index(op.f("ix_invito_account_id"), TAB, ["account_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if TAB in _tabelle(conn):
        op.drop_table(TAB)
