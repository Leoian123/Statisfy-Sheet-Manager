"""Il report al committente (D279; scelte tecniche 3937–3949).

Revisione 0065 (precedente: 0064). **Una tabella nuova**, `missione_report`, nessun dato da convertire.

Il PG committente di un finale non vede più le spunte della partecipazione che giudica: vede i report che il titolare
gli manda (la fotografia degli obiettivi che chi manda conosce, e una nota). Una riga per report: la partecipazione
(tolta lei, il report se ne va), chi lo manda (tolto lui, resta il suo nome), il committente a cui va (tolto lui, il
report se ne va), la fotografia, la nota, l'ora vera e l'ora dell'orologio della campagna.

Idempotente: la tabella si crea solo se non c'è.

Tornando indietro (`downgrade`) i report si perdono, con il registro: la 0064 non sa tenerli (il committente
tornerebbe a vedere le spunte dal vivo, come prima).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0065'
down_revision = '0064'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "missione_report"
md = sa.MetaData()
report = sa.Table(TAB, md, sa.Column("id", sa.Integer, primary_key=True))


def _c(nome: str, tipo, nullable: bool, default: str | None = None) -> sa.Column:
    return sa.Column(nome, tipo, nullable=nullable, server_default=default)


def upgrade() -> None:
    conn = op.get_bind()
    if TAB in set(sa.inspect(conn).get_table_names()):
        return
    op.create_table(
        TAB, sa.Column("id", sa.Integer(), nullable=False),
        _c("partecipazione_id", sa.Integer(), False),
        _c("da_pg_id", sa.Integer(), True),
        _c("da_nome", sa.String(length=120), False, ""),
        _c("a_pg_id", sa.Integer(), False),
        _c("obiettivi", sa.JSON(), False),
        _c("nota", sa.String(length=2000), False, ""),
        _c("creato_at", sa.String(length=40), False, ""),
        _c("ora", sa.Integer(), False, "0"),
        sa.ForeignKeyConstraint(["partecipazione_id"], ["missione_partecipazione.id"],
                                name=op.f("fk_missione_report_partecipazione_id_missione_partecipazione"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["da_pg_id"], ["characters.id"], name=op.f("fk_missione_report_da_pg_id_characters"),
                                ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["a_pg_id"], ["characters.id"], name=op.f("fk_missione_report_a_pg_id_characters"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_missione_report")), sqlite_autoincrement=True)
    for col in ("a_pg_id", "da_pg_id", "partecipazione_id"):
        op.create_index(op.f(f"ix_missione_report_{col}"), TAB, [col], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if TAB not in set(sa.inspect(conn).get_table_names()):
        return
    n = conn.scalar(sa.select(sa.func.count()).select_from(report)) or 0
    if n:
        log.warning("Missioni: %s report ai committenti si perdono (D279).", n)
    for col in ("a_pg_id", "da_pg_id", "partecipazione_id"):
        op.drop_index(op.f(f"ix_missione_report_{col}"), table_name=TAB)
    op.drop_table(TAB)
