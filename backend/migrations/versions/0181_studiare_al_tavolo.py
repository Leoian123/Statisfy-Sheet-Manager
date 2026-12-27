"""Studiare al tavolo (D719).

Revisione 0181 (precedente: 0180).
- `libro_aperto`: l'oggetto che un portatore ha aperto e sta studiando, al più uno. Nasce vuota.
- `libro_aperto_colpo`: gli status di quell'oggetto che l'hanno già colpito, per cui il tempo non si ferma più.

Idempotente: una tabella che c'è già non si tocca. All'indietro si perde ciò che era aperto adesso, con il tempo letto.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0181'
down_revision = '0180'
branch_labels = None
depends_on = None

APERTO, COLPO = "libro_aperto", "libro_aperto_colpo"


def upgrade() -> None:
    ci_sono = sa.inspect(op.get_bind()).get_table_names()
    if APERTO not in ci_sono:
        op.create_table(
            APERTO,
            sa.Column("portatore_id", sa.Integer(), autoincrement=False, nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("copia_id", sa.Integer(), nullable=True),
            sa.Column("sua_copia", sa.Boolean(), server_default="0", nullable=False),
            sa.Column("abilita_id", sa.Integer(), nullable=True),
            sa.Column("letto_s", sa.Integer(), server_default="0", nullable=False),
            sa.Column("da_ora", sa.Integer(), server_default="0", nullable=False),
            sa.CheckConstraint("sua_copia OR copia_id IS NULL", name=op.f("ck_libro_aperto_sua_copia")),
            sa.CheckConstraint("letto_s >= 0", name=op.f("ck_libro_aperto_letto_s")),
            sa.CheckConstraint("da_ora >= 0", name=op.f("ck_libro_aperto_da_ora")),
            sa.ForeignKeyConstraint(["portatore_id"], ["portatore.id"], name=op.f("fk_libro_aperto_portatore_id_portatore"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f("fk_libro_aperto_oggetto_id_oggetto")),
            sa.ForeignKeyConstraint(["copia_id"], ["oggetto_istanza.id"], name=op.f("fk_libro_aperto_copia_id_oggetto_istanza"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"], name=op.f("fk_libro_aperto_abilita_id_abilita")),
            sa.PrimaryKeyConstraint("portatore_id", name=op.f("pk_libro_aperto")))
        for c in ("oggetto_id", "copia_id", "abilita_id"):
            op.create_index(op.f(f"ix_{APERTO}_{c}"), APERTO, [c])
    if COLPO not in ci_sono:
        op.create_table(
            COLPO,
            sa.Column("portatore_id", sa.Integer(), nullable=False),
            sa.Column("status_id", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["portatore_id"], ["libro_aperto.portatore_id"],
                                    name=op.f("fk_libro_aperto_colpo_portatore_id_libro_aperto"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["status_id"], ["status.voce_id"], name=op.f("fk_libro_aperto_colpo_status_id_status")),
            sa.PrimaryKeyConstraint("portatore_id", "status_id", name=op.f("pk_libro_aperto_colpo")))
        op.create_index(op.f("ix_libro_aperto_colpo_status_id"), COLPO, ["status_id"])


def downgrade() -> None:
    ci_sono = sa.inspect(op.get_bind()).get_table_names()
    for t in (COLPO, APERTO):
        if t in ci_sono:
            op.drop_table(t)
