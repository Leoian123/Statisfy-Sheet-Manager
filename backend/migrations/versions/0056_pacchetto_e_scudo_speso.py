"""Pacchetto E: lo scudo di una passiva speso fuori dagli scontri resta speso (D215; scelte tecniche 3550–3599).

Revisione 0056 (precedente: 0055).

- **Espandi**: tabella `passiva_spesa`, lo scudo di un'abilità passiva assorbito in parte fuori dagli scontri e non
  ancora tornato (`scudo` > 0). Come la ricarica è dell'abilità, non dell'istanza (D86): una riga per portatore (un PG
  o un PNG, esattamente uno: `ck_passiva_spesa_portatore`) e abilità (`uq_passiva_spesa_pg_id_abilita_id`,
  `uq_passiva_spesa_npc_id_abilita_id`). Eliminati il portatore o l'abilità, le righe spariscono con loro.
- **Non si converte nulla**: prima di D215 lo scudo speso fuori dagli scontri non si scriveva (tornava intero al
  passaggio di tempo dopo, scelta 3501).

Idempotente: la tabella si crea solo se manca.

Tornando indietro (`downgrade`): la tabella si toglie e gli scudi spesi tornano interi (il registro dice quanti): il
programma di prima non li ricorda.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0056'
down_revision = '0055'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABELLA = "passiva_spesa"

md = sa.MetaData()
passiva_spesa = sa.Table(TABELLA, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                         sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer),
                         sa.Column("scudo", sa.Float))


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
        sa.Column("abilita_id", sa.Integer(), nullable=False),
        sa.Column("scudo", sa.Float(), nullable=False),
        sa.CheckConstraint("(pg_id IS NULL) <> (npc_id IS NULL)", name=op.f("ck_passiva_spesa_portatore")),
        sa.CheckConstraint("scudo > 0", name=op.f("ck_passiva_spesa_scudo")),
        sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_passiva_spesa_pg_id_characters"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_passiva_spesa_npc_id_npcs"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"], name=op.f("fk_passiva_spesa_abilita_id_abilita"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_passiva_spesa")),
        sa.UniqueConstraint("pg_id", "abilita_id", name=op.f("uq_passiva_spesa_pg_id_abilita_id")),
        sa.UniqueConstraint("npc_id", "abilita_id", name=op.f("uq_passiva_spesa_npc_id_abilita_id")),
        sqlite_autoincrement=True)
    with op.batch_alter_table(TABELLA, schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_passiva_spesa_pg_id"), ["pg_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_passiva_spesa_npc_id"), ["npc_id"], unique=False)
        batch_op.create_index(batch_op.f("ix_passiva_spesa_abilita_id"), ["abilita_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if TABELLA not in _tabelle(conn):
        return
    righe = conn.execute(sa.select(passiva_spesa.c.pg_id, passiva_spesa.c.npc_id, passiva_spesa.c.abilita_id,
                                   passiva_spesa.c.scudo).order_by(passiva_spesa.c.id)).all()
    if righe:
        log.warning("D215: %s scudi di passive spesi fuori dagli scontri tornano interi (il programma di prima non li "
                    "ricorda): %s.", len(righe),
                    [(f"pg {r.pg_id}" if r.pg_id is not None else f"png {r.npc_id}", f"abilità {r.abilita_id}",
                      r.scudo) for r in righe])
    op.drop_table(TABELLA)
