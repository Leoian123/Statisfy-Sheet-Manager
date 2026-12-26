"""La quota dei requisiti degli oggetti: esenzioni e sconti (D649; D689-T).

Revisione 0162 (precedente: 0161). Solo dati: la derivata «Quota dei requisiti» (`requisiti`), di partenza 100%. Un
modificatore la abbassa, fino a 0 = esente. In un DB nuovo viene dal file del seme; **un DB che ha già un catalogo la
riceve qui**. Se c'è già non si tocca.

All'indietro la derivata si toglie, con le righe che la indicano: senza di lei non dicono nulla.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0162'
down_revision = '0161'
branch_labels = None
depends_on = None

CHIAVE = "requisiti"

md = sa.MetaData()
derivata = sa.Table("derivata", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
                    sa.Column("nome", sa.String), sa.Column("formato", sa.String), sa.Column("fonte", sa.String),
                    sa.Column("ordine", sa.Integer), sa.Column("prima_delle_rigenerazioni", sa.Boolean),
                    sa.Column("parametri", sa.JSON), sa.Column("formula", sa.JSON), sa.Column("coda_formula", sa.String),
                    sa.Column("coda_spiegazione", sa.String), sa.Column("nota", sa.Text))
CHI_LA_INDICA = tuple(sa.Table(t, md, sa.Column("derivata_id", sa.Integer)) for t in ("modificatore", "abilita_dato"))


def upgrade() -> None:
    conn = op.get_bind()
    scritte = set(conn.scalars(sa.select(derivata.c.chiave)))
    if scritte and CHIAVE not in scritte:
        conn.execute(sa.insert(derivata).values(
            chiave=CHIAVE, nome="Quota dei requisiti", formato="pct", fonte="Regole (D649)", ordine=23,
            prima_delle_rigenerazioni=False, parametri={"base": 100}, formula={"parametro": "base"},
            coda_formula="%", coda_spiegazione="%",
            nota="Quanto contano i requisiti degli oggetti, livello compreso: 100% = per intero, 0% = esente (D649)."))


def downgrade() -> None:
    conn = op.get_bind()
    did = conn.scalar(sa.select(derivata.c.id).where(derivata.c.chiave == CHIAVE))
    if did is None:
        return
    for t in CHI_LA_INDICA:
        conn.execute(sa.delete(t).where(t.c.derivata_id == did))
    conn.execute(sa.delete(derivata).where(derivata.c.id == did))
