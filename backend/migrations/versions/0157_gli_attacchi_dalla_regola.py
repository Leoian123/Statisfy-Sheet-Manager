"""Quanto la Destrezza dà attacchi per turno è una regola (D681, D681-T).

Revisione 0157 (precedente: 0156): la formula della derivata «attacchi» passa da `1 + DEX × 0,005` a
`1 + DEX / divisore`. Il divisore lo dice la regola `scontro_attacchi_destrezza` (500 nel seme). Cambia solo la formula di
partenza: se qualcuno ne ha scritta un'altra, resta la sua. All'indietro torna quella di prima.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0157'
down_revision = '0156'
branch_labels = None
depends_on = None

derivata = sa.table('derivata', sa.column('chiave', sa.String), sa.column('formula', sa.JSON),
                    sa.column('parametri', sa.JSON))
PRIMA = ({'somma': [1, {'stat': 'DEX', 'molt': 0.005}]}, {})
DOPO = ({'somma': [1, {'stat': 'DEX', 'div': {'parametro': 'divisore'}, 'sep': '/'}]}, {'divisore': 500})


def _cambia(da: tuple, a: tuple) -> None:
    con = op.get_bind()
    formula = con.execute(sa.select(derivata.c.formula).where(derivata.c.chiave == 'attacchi')).scalar()
    if formula == da[0]:
        con.execute(derivata.update().where(derivata.c.chiave == 'attacchi').values(formula=a[0], parametri=a[1]))


def upgrade() -> None:
    _cambia(PRIMA, DOPO)


def downgrade() -> None:
    _cambia(DOPO, PRIMA)
