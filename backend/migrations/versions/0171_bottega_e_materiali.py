"""Dove si lavora, quanto pesa il sovrappiù, e che cosa porta un materiale (D704, D705).

Revisione 0171 (precedente: 0170).
- **Espandi** `lavoro`: `possedimento_id`, il luogo in cui si lavora.
- **Crea** `materiale_riga`: che cosa un materiale porta all'oggetto in cui finisce.
- **Espandi** `conoscenza`: `materiale_id`, un materiale di cui chi lavora legge le righe perché c'è riuscito.
- **Semina** la derivata «Sovrappiù nel lavoro». In un DB nuovo viene dal file del seme; un DB che ha già un catalogo la riceve
  qui.
Nessuna conversione: le colonne nascono vuote e la tabella senza righe.

Idempotente: ciò che c'è già non si tocca. All'indietro si toglie tutto, e con lui ciò che si sapeva dei materiali.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0171'
down_revision = '0170'
branch_labels = None
depends_on = None

CHIAVE = "sovrappiu_lavoro"
DI_CHE = "ck_conoscenza_di_che"
COSE = ("danno", "durabilita", "requisito", "statistica", "valore", "valore_percento")

md = sa.MetaData()
derivata = sa.Table("derivata", md, sa.Column("chiave", sa.String), sa.Column("nome", sa.String),
                    sa.Column("formato", sa.String), sa.Column("fonte", sa.String), sa.Column("ordine", sa.Integer),
                    sa.Column("prima_delle_rigenerazioni", sa.Boolean), sa.Column("parametri", sa.JSON),
                    sa.Column("formula", sa.JSON), sa.Column("coda_formula", sa.String),
                    sa.Column("coda_spiegazione", sa.String), sa.Column("nota", sa.Text))
conoscenza = sa.Table("conoscenza", md, sa.Column("materiale_id", sa.Integer))


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if "possedimento_id" not in _colonne(conn, "lavoro"):
        with op.batch_alter_table("lavoro", schema=None) as b:
            b.add_column(sa.Column("possedimento_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_lavoro_possedimento_id_possedimento"), "possedimento", ["possedimento_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_index(b.f("ix_lavoro_possedimento_id"), ["possedimento_id"], unique=False)
    if "materiale_riga" not in sa.inspect(conn).get_table_names():
        op.create_table(
            "materiale_riga",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("cosa", sa.String(length=16), nullable=False),
            sa.Column("statistica_id", sa.Integer(), nullable=True),
            sa.Column("valore", sa.Float(), nullable=False),
            sa.CheckConstraint("cosa IN (" + ", ".join(f"'{c}'" for c in COSE) + ")", name=op.f("ck_materiale_riga_cosa")),
            sa.CheckConstraint("(cosa IN ('requisito', 'statistica')) = (statistica_id IS NOT NULL)",
                               name=op.f("ck_materiale_riga_statistica")),
            sa.CheckConstraint("valore <> 0", name=op.f("ck_materiale_riga_valore")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f("fk_materiale_riga_oggetto_id_oggetto"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["statistica_id"], ["statistica.voce_id"],
                                    name=op.f("fk_materiale_riga_statistica_id_statistica")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_materiale_riga")),
            sqlite_autoincrement=True)
        op.create_index(op.f("ix_materiale_riga_oggetto_id"), "materiale_riga", ["oggetto_id"], unique=False)
        op.create_index(op.f("ix_materiale_riga_statistica_id"), "materiale_riga", ["statistica_id"], unique=False)
    if "materiale_id" not in _colonne(conn, "conoscenza"):
        with op.batch_alter_table("conoscenza", schema=None) as b:
            b.add_column(sa.Column("materiale_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_conoscenza_materiale_id_oggetto"), "oggetto", ["materiale_id"], ["voce_id"],
                                 ondelete="CASCADE")
            b.create_index(b.f("ix_conoscenza_materiale_id"), ["materiale_id"], unique=False)
            b.create_unique_constraint(b.f("uq_conoscenza_portatore_id_materiale_id"), ["portatore_id", "materiale_id"])
            b.drop_constraint(b.f(DI_CHE), type_="check")
            b.create_check_constraint(b.f(DI_CHE), "(progetto_id IS NOT NULL) + (pezzo_id IS NOT NULL) + (materiale_id IS NOT NULL) = 1")
    scritte = set(conn.scalars(sa.select(derivata.c.chiave)))
    if scritte and CHIAVE not in scritte:
        conn.execute(sa.insert(derivata).values(
            chiave=CHIAVE, nome="Sovrappiù nel lavoro", formato="int", fonte="Regole (D704)", ordine=27,
            prima_delle_rigenerazioni=False, parametri={"base": 20}, formula={"parametro": "base"}, coda_formula="",
            coda_spiegazione="", nota="Quanto diventa più difficile un lavoro per ogni gradino fra la sua ambizione e chi userà "
                                      "l'oggetto. Tecniche e attrezzi lo abbassano (D659, D704)."))


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.delete(derivata).where(derivata.c.chiave == CHIAVE))
    if "materiale_id" in _colonne(conn, "conoscenza"):
        conn.execute(sa.delete(conoscenza).where(conoscenza.c.materiale_id.is_not(None)))
        with op.batch_alter_table("conoscenza", schema=None) as b:
            b.drop_constraint(b.f(DI_CHE), type_="check")
            b.create_check_constraint(b.f(DI_CHE), "(progetto_id IS NULL) <> (pezzo_id IS NULL)")
            b.drop_constraint(b.f("uq_conoscenza_portatore_id_materiale_id"), type_="unique")
            b.drop_index(b.f("ix_conoscenza_materiale_id"))
            b.drop_constraint(b.f("fk_conoscenza_materiale_id_oggetto"), type_="foreignkey")
            b.drop_column("materiale_id")
    if "materiale_riga" in sa.inspect(conn).get_table_names():
        op.drop_table("materiale_riga")
    if "possedimento_id" in _colonne(conn, "lavoro"):
        with op.batch_alter_table("lavoro", schema=None) as b:
            b.drop_index(b.f("ix_lavoro_possedimento_id"))
            b.drop_constraint(b.f("fk_lavoro_possedimento_id_possedimento"), type_="foreignkey")
            b.drop_column("possedimento_id")
