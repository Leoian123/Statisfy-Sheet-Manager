"""Gli influssi: ciò che chi lavora fa, porta o ha intorno può entrare nell'opera (D723).

Revisione 0182 (precedente: 0181).
- **Espandi** `abilita`: quando il dono di una passiva (`dona_id`) non arriva sempre: `dono_possibilita` (0-100), `dono_volte` (quante
  volte va usata l'abilità di «vale usando» mentre si lavora), `dono_statistica_id` e `dono_minimo` (quanto deve avere chi lavora).
- **Crea** `lavoro_influsso`: i tiri alla fine di un lavoro, con ciò che vale dopo l'ultima parola del Master.
Nessuna conversione: le colonne nascono vuote, e ogni dono resta quello di prima.

Idempotente: ciò che c'è già non si tocca.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""

from alembic import op
import sqlalchemy as sa


revision = '0182'
down_revision = '0181'
branch_labels = None
depends_on = None

COLONNE = (("dono_possibilita", sa.Float), ("dono_volte", sa.Integer), ("dono_statistica_id", sa.Integer), ("dono_minimo", sa.Float))
CK = (("ck_abilita_influsso",
       "dona_id IS NOT NULL OR (dono_possibilita IS NULL AND dono_volte IS NULL AND dono_statistica_id IS NULL)"),
      ("ck_abilita_dono_possibilita", "dono_possibilita IS NULL OR (dono_possibilita > 0 AND dono_possibilita <= 100)"),
      ("ck_abilita_dono_volte", "dono_volte IS NULL OR (dono_volte >= 1 AND vale_usando_id IS NOT NULL)"),
      ("ck_abilita_dono_statistica", "(dono_statistica_id IS NULL) = (dono_minimo IS NULL)"))
FK, IX = "fk_abilita_dono_statistica_id_statistica", "ix_abilita_dono_statistica_id"
T = "lavoro_influsso"


def _ha_colonne(conn) -> bool:
    return "dono_possibilita" in {c["name"] for c in sa.inspect(conn).get_columns("abilita")}


def upgrade() -> None:
    conn = op.get_bind()
    if not _ha_colonne(conn):
        with op.batch_alter_table("abilita", schema=None) as b:
            for nome, tipo in COLONNE:
                b.add_column(sa.Column(nome, tipo(), nullable=True))
            b.create_foreign_key(b.f(FK), "statistica", ["dono_statistica_id"], ["voce_id"])
            b.create_index(b.f(IX), ["dono_statistica_id"], unique=False)
            for nome, regola in CK:
                b.create_check_constraint(b.f(nome), regola)
    if T not in sa.inspect(conn).get_table_names():
        op.create_table(
            T,
            sa.Column("lavoro_id", sa.Integer(), nullable=False),
            sa.Column("passiva_id", sa.Integer(), nullable=False),
            sa.Column("dona_id", sa.Integer(), nullable=False),
            sa.Column("portatore_id", sa.Integer(), nullable=True),
            sa.Column("possibilita", sa.Float(), nullable=False),
            sa.Column("tiro", sa.Float(), nullable=False),
            sa.Column("vale", sa.Boolean(), nullable=False),
            sa.ForeignKeyConstraint(["lavoro_id"], ["lavoro.id"], name=op.f(f"fk_{T}_lavoro_id_lavoro"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["passiva_id"], ["abilita.voce_id"], name=op.f(f"fk_{T}_passiva_id_abilita")),
            sa.ForeignKeyConstraint(["dona_id"], ["abilita.voce_id"], name=op.f(f"fk_{T}_dona_id_abilita")),
            sa.ForeignKeyConstraint(["portatore_id"], ["portatore.id"], name=op.f(f"fk_{T}_portatore_id_portatore"),
                                    ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("lavoro_id", "passiva_id", name=op.f(f"pk_{T}")))
        for c in ("passiva_id", "dona_id", "portatore_id"):
            op.create_index(op.f(f"ix_{T}_{c}"), T, [c], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if T in sa.inspect(conn).get_table_names():
        op.drop_table(T)
    if _ha_colonne(conn):
        with op.batch_alter_table("abilita", schema=None) as b:
            for nome, _ in CK:
                b.drop_constraint(b.f(nome), type_="check")
            b.drop_constraint(b.f(FK), type_="foreignkey")
            b.drop_index(b.f(IX))
            for nome, _ in COLONNE:
                b.drop_column(nome)
