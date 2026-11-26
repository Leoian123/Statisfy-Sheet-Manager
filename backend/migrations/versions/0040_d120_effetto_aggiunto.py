"""D120, il pezzo «effetto aggiunto» sull'istanza di uno status (docs/migrazione/D120_D122.md, PIANO_D113 §4.6).

Revisione 0040 (precedente: 0039).
- **Espandi**: due tabelle nuove.
  - `aggiunta_status`: su un'abilità passiva, «quando applico lo status `status_id` (o un suo derivato), l'istanza
    porta anche ciò che fa da sé lo status `aggiunge_status_id`», con un'intensità facoltativa (`valore`, vuoto =
    quella dell'istanza). Mai lo stesso status (CHECK), una riga per terna (UNIQUE);
  - `status_istanza_aggiunta`: ciò che un'istanza porta in più, scritto alla nascita, con l'intensità già decisa.
    Finisce con l'istanza (ON DELETE CASCADE).
- Nessun dato da trasformare: il pezzo è nuovo.

Idempotente: le tabelle si creano se mancano. Tornando indietro si tolgono (il programma di prima non le conosce): il
registro dice quante righe si perdono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0040'
down_revision = '0038'  # all'unione: '0039'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "aggiunta_status" not in tabelle:
        op.create_table(
            "aggiunta_status",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("abilita_id", sa.Integer(), nullable=False),
            sa.Column("status_id", sa.Integer(), nullable=False),
            sa.Column("aggiunge_status_id", sa.Integer(), nullable=False),
            sa.Column("valore", sa.Float(), nullable=True),
            sa.CheckConstraint("status_id <> aggiunge_status_id", name=op.f("ck_aggiunta_status_distinti")),
            sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"],
                                    name=op.f("fk_aggiunta_status_abilita_id_abilita"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["status_id"], ["status.voce_id"],
                                    name=op.f("fk_aggiunta_status_status_id_status"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["aggiunge_status_id"], ["status.voce_id"],
                                    name=op.f("fk_aggiunta_status_aggiunge_status_id_status"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_aggiunta_status")),
            sa.UniqueConstraint("abilita_id", "status_id", "aggiunge_status_id",
                                name=op.f("uq_aggiunta_status_abilita_id_status_id_aggiunge_status_id")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("aggiunta_status", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_aggiunta_status_abilita_id"), ["abilita_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_aggiunta_status_status_id"), ["status_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_aggiunta_status_aggiunge_status_id"), ["aggiunge_status_id"],
                                  unique=False)
    if "status_istanza_aggiunta" not in tabelle:
        op.create_table(
            "status_istanza_aggiunta",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("status_istanza_id", sa.Integer(), nullable=False),
            sa.Column("status_id", sa.Integer(), nullable=False),
            sa.Column("valore", sa.Float(), server_default="0", nullable=False),
            sa.ForeignKeyConstraint(["status_istanza_id"], ["status_istanza.id"],
                                    name=op.f("fk_status_istanza_aggiunta_status_istanza_id_status_istanza"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["status_id"], ["status.voce_id"],
                                    name=op.f("fk_status_istanza_aggiunta_status_id_status")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_status_istanza_aggiunta")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("status_istanza_aggiunta", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_status_istanza_aggiunta_status_istanza_id"), ["status_istanza_id"],
                                  unique=False)
            batch_op.create_index(batch_op.f("ix_status_istanza_aggiunta_status_id"), ["status_id"], unique=False)


def _quante(conn, nome: str) -> int:
    t = sa.Table(nome, sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True))
    return conn.scalar(sa.select(sa.func.count()).select_from(t)) or 0


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    for nome in ("status_istanza_aggiunta", "aggiunta_status"):
        if nome in tabelle:
            n = _quante(conn, nome)
            if n:
                log.warning("Effetti aggiunti (D120): %s righe di `%s` tolte (il programma di prima non le conosce).",
                            n, nome)
            op.drop_table(nome)
