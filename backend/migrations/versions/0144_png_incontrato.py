"""I PNG che un PG ha incontrato (D586).

Revisione 0144 (precedente: 0143).
- **Espandi** con la tabella `png_incontrato`: una riga per PG e PNG, il loro primo incontro (l'ora di gioco del PG e
  come è successo). Nasce vuota: gli incontri si contano da qui, quelli di prima li aggiunge il Master con «Presenta».

Idempotente: se la tabella c'è già non la ricrea. All'indietro la tabella si toglie, con gli incontri scritti.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0144'
down_revision = '0143'
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table('png_incontrato'):
        return
    op.create_table('png_incontrato',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=False),
    sa.Column('npc_id', sa.Integer(), nullable=False),
    sa.Column('ora', sa.Integer(), nullable=False),
    sa.Column('modo', sa.String(length=10), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint("modo IN ('scontro', 'gesto', 'presentato')", name=op.f('ck_png_incontrato_modo')),
    sa.CheckConstraint('ora >= 0', name=op.f('ck_png_incontrato_ora')),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_png_incontrato_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_png_incontrato_pg_id_characters'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_png_incontrato')),
    sa.UniqueConstraint('pg_id', 'npc_id', name=op.f('uq_png_incontrato_pg_id_npc_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('png_incontrato', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_png_incontrato_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_png_incontrato_pg_id'), ['pg_id'], unique=False)



def downgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table('png_incontrato'):
        return
    with op.batch_alter_table('png_incontrato', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_png_incontrato_pg_id'))
        batch_op.drop_index(batch_op.f('ix_png_incontrato_npc_id'))
    op.drop_table('png_incontrato')
