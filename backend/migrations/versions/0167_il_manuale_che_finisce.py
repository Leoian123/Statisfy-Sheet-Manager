"""Che cosa insegna un oggetto e fino a che grado (D699, D699-T; passo R-5 dello studio delle routine).

Revisione 0167 (precedente: 0166). Solo aggiunte:
- **`oggetto_insegna`**: le abilità che un oggetto insegna, ognuna con il grado a cui l'oggetto è finito. Nasce vuota.
- **Espandi** `routine_esito`: `stop_oggetto_id` e `stop_grado`, l'oggetto finito che ha fermato il blocco.

Idempotente: ciò che c'è già non si tocca. All'indietro la tabella e le colonne si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0167'
down_revision = '0166'
branch_labels = None
depends_on = None


def _colonne(conn) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns("routine_esito")}


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("oggetto_insegna"):
        op.create_table(
            "oggetto_insegna",
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("abilita_id", sa.Integer(), nullable=False),
            sa.Column("grado_max", sa.Integer(), nullable=False),
            sa.CheckConstraint("grado_max >= 1", name=op.f("ck_oggetto_insegna_grado_max")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"],
                                    name=op.f("fk_oggetto_insegna_oggetto_id_oggetto"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"],
                                    name=op.f("fk_oggetto_insegna_abilita_id_abilita")),
            sa.PrimaryKeyConstraint("oggetto_id", "abilita_id", name=op.f("pk_oggetto_insegna")),
        )
        op.create_index(op.f("ix_oggetto_insegna_abilita_id"), "oggetto_insegna", ["abilita_id"])
    if "stop_oggetto_id" not in _colonne(conn):
        with op.batch_alter_table("routine_esito", schema=None) as b:
            b.add_column(sa.Column("stop_oggetto_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("stop_grado", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_routine_esito_stop_oggetto_id_oggetto"), "oggetto", ["stop_oggetto_id"],
                                 ["voce_id"])
            b.create_index(b.f("ix_routine_esito_stop_oggetto_id"), ["stop_oggetto_id"], unique=False)
            b.create_check_constraint(b.f("ck_routine_esito_stop_oggetto"),
                                      "(stop_oggetto_id IS NULL) = (stop_grado IS NULL)")


def downgrade() -> None:
    conn = op.get_bind()
    if "stop_oggetto_id" in _colonne(conn):
        with op.batch_alter_table("routine_esito", schema=None) as b:
            b.drop_constraint(b.f("ck_routine_esito_stop_oggetto"), type_="check")
            b.drop_constraint(b.f("fk_routine_esito_stop_oggetto_id_oggetto"), type_="foreignkey")
            b.drop_index(b.f("ix_routine_esito_stop_oggetto_id"))
            b.drop_column("stop_grado")
            b.drop_column("stop_oggetto_id")
    if sa.inspect(conn).has_table("oggetto_insegna"):
        op.drop_table("oggetto_insegna")
