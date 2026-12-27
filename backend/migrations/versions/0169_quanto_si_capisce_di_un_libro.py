"""Quanto è difficile un libro e quanto ne capisce chi legge (D702, D702-T).

Revisione 0169 (precedente: 0168).
- **Espandi** `oggetto_insegna`: `difficolta`, quanto è difficile capire ciò che l'oggetto dice di quell'abilità.
- **Semina** la derivata «Comprensione». In un DB nuovo viene dal file del seme; un DB che ha già un catalogo la riceve qui.
Nessuna conversione: la colonna nasce vuota, cioè non detta.

Idempotente: ciò che c'è già non si tocca. All'indietro la colonna e la derivata si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0169'
down_revision = '0168'
branch_labels = None
depends_on = None

CK = "ck_oggetto_insegna_difficolta"
CHIAVE = "comprensione"

md = sa.MetaData()
derivata = sa.Table("derivata", md, sa.Column("chiave", sa.String), sa.Column("nome", sa.String),
                    sa.Column("formato", sa.String), sa.Column("fonte", sa.String), sa.Column("ordine", sa.Integer),
                    sa.Column("prima_delle_rigenerazioni", sa.Boolean), sa.Column("parametri", sa.JSON),
                    sa.Column("formula", sa.JSON), sa.Column("coda_formula", sa.String),
                    sa.Column("coda_spiegazione", sa.String), sa.Column("nota", sa.Text))


def _c_e(conn) -> bool:
    return "difficolta" in {c["name"] for c in sa.inspect(conn).get_columns("oggetto_insegna")}


def upgrade() -> None:
    conn = op.get_bind()
    if not _c_e(conn):
        with op.batch_alter_table("oggetto_insegna", schema=None) as b:
            b.add_column(sa.Column("difficolta", sa.Float(), nullable=True))
            b.create_check_constraint(b.f(CK), "difficolta IS NULL OR difficolta > 0")
    scritte = set(conn.scalars(sa.select(derivata.c.chiave)))
    if scritte and CHIAVE not in scritte:
        conn.execute(sa.insert(derivata).values(
            chiave=CHIAVE, nome="Comprensione", formato="int1", fonte="Regole (D702)", ordine=26,
            prima_delle_rigenerazioni=False, parametri={"divisore": 10},
            formula={"stat": "INT", "div": {"parametro": "divisore"}, "sep": "/"}, coda_formula="",
            coda_spiegazione="", nota="Quanto si capisce di ciò che si studia. Si aggiunge il grado nell'abilità di cui "
                                      "parla il libro, e si confronta con la sua difficoltà (D702)."))


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.delete(derivata).where(derivata.c.chiave == CHIAVE))
    if _c_e(conn):
        with op.batch_alter_table("oggetto_insegna", schema=None) as b:
            b.drop_constraint(b.f(CK), type_="check")
            b.drop_column("difficolta")
