"""L'esito dei blocchi di routine (D695, D695-T; passo R-3 dello studio delle routine).

Revisione 0165 (precedente: 0164). Solo aggiunte, tre tabelle che nascono vuote:
- **`routine_esito`**: un blocco che un PG ha vissuto, con i giri, lo stop che l'ha fermato e gli avvisi.
- **`routine_esito_uso`**: quante volte ha usato ogni abilità.
- **`routine_esito_risorsa`**: quanto ha speso di ogni risorsa, e quanta ne aveva prima e dopo.
I salti fatti prima non hanno un esito: ciò che si sapeva di loro sta nelle richieste, e non si converte (D59).

Idempotente: ciò che c'è già non si tocca. All'indietro le tre tabelle si tolgono, con gli esiti.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0165'
down_revision = '0164'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("routine_esito"):
        op.create_table(
            "routine_esito",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=False),
            sa.Column("routine_id", sa.Integer(), nullable=True),
            sa.Column("innesco_id", sa.Integer(), nullable=True),
            sa.Column("richiesta_id", sa.Integer(), nullable=True),
            sa.Column("nome", sa.String(length=120), nullable=False),
            sa.Column("contesto_id", sa.Integer(), nullable=False),
            sa.Column("inizio", sa.Integer(), nullable=False),
            sa.Column("fine", sa.Integer(), nullable=False),
            sa.Column("giri", sa.Integer(), server_default="0", nullable=False),
            sa.Column("vissuto_s", sa.Integer(), server_default="0", nullable=False),
            sa.Column("stop_risorsa_id", sa.Integer(), nullable=True),
            sa.Column("stop_pct", sa.Integer(), nullable=True),
            sa.Column("avvisi", sa.JSON(), nullable=False),
            sa.CheckConstraint("inizio >= 0 AND fine > inizio", name=op.f("ck_routine_esito_periodo")),
            sa.CheckConstraint("giri >= 0 AND vissuto_s >= 0", name=op.f("ck_routine_esito_quanto")),
            sa.CheckConstraint("(stop_risorsa_id IS NULL) = (stop_pct IS NULL)", name=op.f("ck_routine_esito_stop")),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_routine_esito_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["routine_id"], ["routine.id"], name=op.f("fk_routine_esito_routine_id_routine"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["innesco_id"], ["innesco.id"], name=op.f("fk_routine_esito_innesco_id_innesco"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["richiesta_id"], ["tickets.id"], name=op.f("fk_routine_esito_richiesta_id_tickets"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["contesto_id"], ["contesto.voce_id"],
                                    name=op.f("fk_routine_esito_contesto_id_contesto")),
            sa.ForeignKeyConstraint(["stop_risorsa_id"], ["risorsa.voce_id"],
                                    name=op.f("fk_routine_esito_stop_risorsa_id_risorsa")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_routine_esito")),
            sqlite_autoincrement=True,
        )
        op.create_index("ix_routine_esito_pg_id_inizio", "routine_esito", ["pg_id", "inizio"])
        for col in ("routine_id", "innesco_id", "richiesta_id", "contesto_id", "stop_risorsa_id"):
            op.create_index(op.f(f"ix_routine_esito_{col}"), "routine_esito", [col])
    if not sa.inspect(conn).has_table("routine_esito_uso"):
        op.create_table(
            "routine_esito_uso",
            sa.Column("esito_id", sa.Integer(), nullable=False),
            sa.Column("abilita_id", sa.Integer(), nullable=False),
            sa.Column("volte", sa.Integer(), nullable=False),
            sa.CheckConstraint("volte >= 1", name=op.f("ck_routine_esito_uso_volte")),
            sa.ForeignKeyConstraint(["esito_id"], ["routine_esito.id"],
                                    name=op.f("fk_routine_esito_uso_esito_id_routine_esito"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"],
                                    name=op.f("fk_routine_esito_uso_abilita_id_abilita")),
            sa.PrimaryKeyConstraint("esito_id", "abilita_id", name=op.f("pk_routine_esito_uso")),
        )
        op.create_index(op.f("ix_routine_esito_uso_abilita_id"), "routine_esito_uso", ["abilita_id"])
    if not sa.inspect(conn).has_table("routine_esito_risorsa"):
        op.create_table(
            "routine_esito_risorsa",
            sa.Column("esito_id", sa.Integer(), nullable=False),
            sa.Column("risorsa_id", sa.Integer(), nullable=False),
            sa.Column("spesa", sa.Float(), server_default="0", nullable=False),
            sa.Column("prima", sa.Float(), nullable=False),
            sa.Column("dopo", sa.Float(), nullable=False),
            sa.CheckConstraint("spesa >= 0", name=op.f("ck_routine_esito_risorsa_spesa")),
            sa.ForeignKeyConstraint(["esito_id"], ["routine_esito.id"],
                                    name=op.f("fk_routine_esito_risorsa_esito_id_routine_esito"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["risorsa_id"], ["risorsa.voce_id"],
                                    name=op.f("fk_routine_esito_risorsa_risorsa_id_risorsa")),
            sa.PrimaryKeyConstraint("esito_id", "risorsa_id", name=op.f("pk_routine_esito_risorsa")),
        )
        op.create_index(op.f("ix_routine_esito_risorsa_risorsa_id"), "routine_esito_risorsa", ["risorsa_id"])


def downgrade() -> None:
    conn = op.get_bind()
    for t in ("routine_esito_risorsa", "routine_esito_uso", "routine_esito"):
        if sa.inspect(conn).has_table(t):
            op.drop_table(t)
