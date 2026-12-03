"""Legami: toglie le colonne `segreto` e `rivelato_a` rimaste dalla versione in cui i segreti stavano nel legame.

Revisione 0002 (precedente: 0001).
I segreti stanno in `segreti_legami` dal commit b6e4637, ma i DB creati prima hanno ancora le due colonne; `rivelato_a`
è NOT NULL senza valore predefinito, quindi su quei DB creare un legame falliva. Si tolgono solo se sono vuote
(`segreto` nullo, `rivelato_a` lista vuota): se contengono dati la migrazione si ferma e nulla cambia.
I DB creati dopo non le hanno: la revisione non fa nulla.
"""
from alembic import op
import sqlalchemy as sa


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None

VECCHIE = ("segreto", "rivelato_a")


def upgrade() -> None:
    bind = op.get_bind()
    presenti = {c["name"] for c in sa.inspect(bind).get_columns("legami")}
    da_togliere = [c for c in VECCHIE if c in presenti]
    if not da_togliere:
        return
    legami = sa.table("legami", sa.column("id", sa.Integer), *(sa.column(c, sa.JSON) for c in da_togliere))
    for row in bind.execute(sa.select(legami)).mappings():
        pieni = [c for c in da_togliere if row[c] not in (None, [])]
        if pieni:
            raise RuntimeError(f"Il legame {row['id']} ha dati in {', '.join(pieni)}: decidere prima cosa farne.")
    with op.batch_alter_table("legami") as b:
        for c in da_togliere:
            b.drop_column(c)


def downgrade() -> None:
    pass  # le colonne non servono più a nessuna versione
