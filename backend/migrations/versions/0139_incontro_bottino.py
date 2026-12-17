"""Il bottino di un incontro della Forgia è un elenco di oggetti del catalogo (D553, D553-T).

Revisione 0139 (precedente: 0138).
- **Nuova** `incontro_bottino`: per ogni incontro (`forge_entries`), gli oggetti del catalogo che dà alla vittoria, con
  la quantità e l'ordine. Il testo libero del bottino (`data.lootNote`) resta dov'è.
Nessuna conversione: il testo libero scritto prima non si trasforma in oggetti (D59).

Idempotente: se la tabella c'è già non fa nulla. All'indietro la tabella si toglie.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""

from alembic import op
import sqlalchemy as sa


revision = '0139'
down_revision = '0138'
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table('incontro_bottino'):
        return
    op.create_table('incontro_bottino',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('incontro_id', sa.Integer(), nullable=False),
    sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('quantita', sa.Integer(), server_default='1', nullable=False),
    sa.CheckConstraint('quantita >= 1', name=op.f('ck_incontro_bottino_quantita')),
    sa.ForeignKeyConstraint(['incontro_id'], ['forge_entries.id'], name=op.f('fk_incontro_bottino_incontro_id_forge_entries'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_incontro_bottino_oggetto_id_oggetto')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_incontro_bottino')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('incontro_bottino', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_incontro_bottino_incontro_id'), ['incontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_incontro_bottino_oggetto_id'), ['oggetto_id'], unique=False)


def downgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table('incontro_bottino'):
        return
    with op.batch_alter_table('incontro_bottino', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_incontro_bottino_oggetto_id'))
        batch_op.drop_index(batch_op.f('ix_incontro_bottino_incontro_id'))
    op.drop_table('incontro_bottino')
