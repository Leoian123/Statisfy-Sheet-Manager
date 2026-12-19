"""La scala dei talenti per livello (D18, D570).

Revisione 0143 (precedente: 0142).
- **Espandi** con la tabella `talento_livello`: a quali livelli a un PG spetta un talento, e di quale rarità. Nasce
  vuota: senza righe vale la scala di partenza (app/seme/mondo.json), finché il Master non la riscrive.
- **Togli** il valore della regola `livello_talento_ogni`, che la scala sostituisce. La sua storia (`regola_cambio`)
  resta.

Idempotente: se la tabella c'è già non la ricrea. All'indietro la tabella si toglie, con la scala scritta dal Master; la
regola torna al suo valore di partenza (una regola senza riga vale il suo seme).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0143'
down_revision = '0142'
branch_labels = None
depends_on = None


def upgrade() -> None:
    regola = sa.table('regola', sa.column('chiave', sa.String()))
    op.execute(regola.delete().where(regola.c.chiave == 'livello_talento_ogni'))
    if sa.inspect(op.get_bind()).has_table('talento_livello'):
        return
    op.create_table('talento_livello',
    sa.Column('livello', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('rarita_id', sa.Integer(), nullable=False),
    sa.CheckConstraint('livello >= 1', name=op.f('ck_talento_livello_livello')),
    sa.ForeignKeyConstraint(['rarita_id'], ['rarita.voce_id'], name=op.f('fk_talento_livello_rarita_id_rarita')),
    sa.PrimaryKeyConstraint('livello', name=op.f('pk_talento_livello'))
    )
    with op.batch_alter_table('talento_livello', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_talento_livello_rarita_id'), ['rarita_id'], unique=False)


def downgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table('talento_livello'):
        return
    with op.batch_alter_table('talento_livello', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_talento_livello_rarita_id'))
    op.drop_table('talento_livello')
