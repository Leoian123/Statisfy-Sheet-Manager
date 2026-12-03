"""Pacchetto F: uno status che è un tratto scatta anche fuori dagli scontri (D48, D198, D202; scelte tecniche 3600–3649).

Revisione 0057 (precedente: 0056).

- **Espandi**: tabella `tratto_scatto`, i secondi dall'ultimo scatto di uno status che il portatore ha come tratto
  (concesso in modo vincolato da una fonte: non ha una riga di `status_istanza`) con un danno o una cura a turno. Come
  `status_istanza.scatto_s` per uno status perenne: lo scatto è ogni 6 secondi, e i secondi che avanzano si contano
  fra un passaggio di tempo e l'altro. Una riga per portatore (un PG o un PNG, esattamente uno:
  `ck_tratto_scatto_portatore`) e status (`uq_tratto_scatto_pg_id_status_id`, `uq_tratto_scatto_npc_id_status_id`);
  0 secondi = nessuna riga (`ck_tratto_scatto_scatto_s`). Eliminati il portatore o lo status, le righe spariscono.
- **Non si converte nulla**: prima del pacchetto F un tratto non scattava fuori dagli scontri.

Idempotente: la tabella si crea solo se manca.

Tornando indietro (`downgrade`): la tabella si toglie, e i secondi dall'ultimo scatto dei tratti si perdono (il
registro dice quanti): il programma di prima non fa scattare i tratti fuori dagli scontri.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0057'
down_revision = '0056'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABELLA = "tratto_scatto"

md = sa.MetaData()
tratto_scatto = sa.Table(TABELLA, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                         sa.Column("npc_id", sa.Integer), sa.Column("status_id", sa.Integer),
                         sa.Column("scatto_s", sa.Integer))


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
        sa.Column("status_id", sa.Integer(), nullable=False),
        sa.Column("scatto_s", sa.Integer(), nullable=False),
        sa.CheckConstraint("(pg_id IS NULL) <> (npc_id IS NULL)", name=op.f("ck_tratto_scatto_portatore")),
        sa.CheckConstraint("scatto_s > 0", name=op.f("ck_tratto_scatto_scatto_s")),
        sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_tratto_scatto_pg_id_characters"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_tratto_scatto_npc_id_npcs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["status_id"], ["status.voce_id"], name=op.f("fk_tratto_scatto_status_id_status"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tratto_scatto")),
        sa.UniqueConstraint("pg_id", "status_id", name=op.f("uq_tratto_scatto_pg_id_status_id")),
        sa.UniqueConstraint("npc_id", "status_id", name=op.f("uq_tratto_scatto_npc_id_status_id")),
        sqlite_autoincrement=True)
    with op.batch_alter_table(TABELLA, schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_tratto_scatto_pg_id"), ["pg_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_tratto_scatto_npc_id"), ["npc_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_tratto_scatto_status_id"), ["status_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if TABELLA not in _tabelle(conn):
        return
    righe = conn.execute(sa.select(tratto_scatto.c.pg_id, tratto_scatto.c.npc_id, tratto_scatto.c.status_id,
                                   tratto_scatto.c.scatto_s).order_by(tratto_scatto.c.id)).all()
    if righe:
        log.warning("Pacchetto F: si perdono i secondi dall'ultimo scatto di %s tratti (il programma di prima non li "
                    "fa scattare fuori dagli scontri): %s.", len(righe),
                    [(f"pg {r.pg_id}" if r.pg_id is not None else f"png {r.npc_id}", f"status {r.status_id}",
                      r.scatto_s) for r in righe])
    op.drop_table(TABELLA)
