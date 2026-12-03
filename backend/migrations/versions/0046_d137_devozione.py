"""D137: il dio è una fonte; la devozione (docs/migrazione/archivio/D137.md).

Revisione 0046 (precedente: 0045).
- **Espandi**: tabella `devozione`, un PG o un PNG (esattamente uno: `ck_devozione_portatore`) devoto di un dio del
  catalogo (`dio_id`), una volta per coppia (`uq_devozione_pg_id_dio_id`, `uq_devozione_npc_id_dio_id`), con il
  momento in cui la devozione è cominciata (`acquisito_at`). Eliminato il portatore, le sue righe spariscono con lui.
- Le concessioni e le statistiche che un dio dà sono righe di `concessione` e di `fonte_statistica` come per ogni altra
  fonte: nessuna colonna nuova.
- **Non si converte nulla**: nei dati non c'è nessuna devozione (D137 è nuova) e nessun dio concede ancora nulla. La
  devozione la assegna il Master.

Idempotente: la tabella si crea solo se manca.

Tornando indietro: la tabella si toglie e le devozioni si perdono (il registro dice quante). Le righe di
`concessione` e di `fonte_statistica` scritte su un dio restano nel database, ma il programma di prima non le legge
(per lui un dio non è una fonte): tornando avanti valgono di nuovo così come sono. Ciò che le devozioni avevano già
consegnato resta al personaggio; i livelli concessi vincolati li toglie il programma di prima al primo riallineamento.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0046'
down_revision = '0045'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABELLA = "devozione"

md = sa.MetaData()
devozione = sa.Table(TABELLA, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                     sa.Column("npc_id", sa.Integer), sa.Column("dio_id", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def upgrade() -> None:
    conn = op.get_bind()
    if TABELLA in _tabelle(conn):
        return
    op.create_table(
        TABELLA,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pg_id", sa.Integer(), nullable=True),
        sa.Column("npc_id", sa.Integer(), nullable=True),
        sa.Column("dio_id", sa.Integer(), nullable=False),
        sa.Column("acquisito_at", sa.String(length=40), server_default="", nullable=False),
        sa.CheckConstraint("(pg_id IS NULL) <> (npc_id IS NULL)", name=op.f("ck_devozione_portatore")),
        sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_devozione_pg_id_characters"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_devozione_npc_id_npcs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["dio_id"], ["dio.voce_id"], name=op.f("fk_devozione_dio_id_dio")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_devozione")),
        sa.UniqueConstraint("pg_id", "dio_id", name=op.f("uq_devozione_pg_id_dio_id")),
        sa.UniqueConstraint("npc_id", "dio_id", name=op.f("uq_devozione_npc_id_dio_id")),
        sqlite_autoincrement=True)
    with op.batch_alter_table(TABELLA, schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_devozione_pg_id"), ["pg_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_devozione_npc_id"), ["npc_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_devozione_dio_id"), ["dio_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if TABELLA not in _tabelle(conn):
        return
    righe = conn.execute(sa.select(devozione.c.id, devozione.c.pg_id, devozione.c.npc_id, devozione.c.dio_id)
                         .order_by(devozione.c.id)).all()
    if righe:
        log.warning("D137: %s devozioni si perdono (il programma di prima non ha la devozione): %s.", len(righe),
                    [(f"pg {r.pg_id}" if r.pg_id is not None else f"png {r.npc_id}", f"dio {r.dio_id}") for r in righe])
    op.drop_table(TABELLA)
