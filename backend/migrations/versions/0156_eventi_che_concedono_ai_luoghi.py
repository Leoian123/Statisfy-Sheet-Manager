"""Un evento concede anche ai luoghi (D641, D641-T).

Revisione 0156 (precedente: 0155):
- `innesco.possedimento_id`: l'evento **di un luogo** (un proprietario in più; il vincolo «al più un proprietario» lo
  comprende). Tolto il luogo, l'evento se ne va con lui.
- `innesco_mercato`: ciò che un evento fa cercare o produrre mentre dura (un oggetto o una categoria, e di quanto).
- `innesco_misura`: ciò che un evento fa a una misura dei luoghi mentre dura (somma o aumenta).

Solo aggiunte: nessun dato esistente cambia. All'indietro le due tabelle e la colonna si tolgono, con gli eventi dei
luoghi (che senza proprietario diventerebbero del mondo).

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0156'
down_revision = '0155'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('innesco_mercato',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('innesco_id', sa.Integer(), nullable=False),
    sa.Column('verso', sa.String(length=10), nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=True),
    sa.Column('categoria_id', sa.Integer(), nullable=True),
    sa.Column('percentuale', sa.Float(), nullable=True),
    sa.CheckConstraint("verso IN ('produce', 'cerca')", name=op.f('ck_innesco_mercato_verso')),
    sa.CheckConstraint('(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1', name=op.f('ck_innesco_mercato_voce')),
    sa.CheckConstraint('percentuale IS NULL OR percentuale > 0', name=op.f('ck_innesco_mercato_percentuale')),
    sa.ForeignKeyConstraint(['categoria_id'], ['categoria_oggetto.voce_id'], name=op.f('fk_innesco_mercato_categoria_id_categoria_oggetto')),
    sa.ForeignKeyConstraint(['innesco_id'], ['innesco.id'], name=op.f('fk_innesco_mercato_innesco_id_innesco'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_innesco_mercato_oggetto_id_oggetto')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_innesco_mercato')),
    sa.UniqueConstraint('innesco_id', 'verso', 'categoria_id', name=op.f('uq_innesco_mercato_innesco_id_verso_categoria_id')),
    sa.UniqueConstraint('innesco_id', 'verso', 'oggetto_id', name=op.f('uq_innesco_mercato_innesco_id_verso_oggetto_id')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('innesco_mercato', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_innesco_mercato_innesco_id'), ['innesco_id'], unique=False)

    op.create_table('innesco_misura',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('innesco_id', sa.Integer(), nullable=False),
    sa.Column('misura_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=10), nullable=False),
    sa.Column('valore', sa.Float(), nullable=False),
    sa.CheckConstraint("tipo IN ('somma', 'aumenta')", name=op.f('ck_innesco_misura_tipo')),
    sa.ForeignKeyConstraint(['innesco_id'], ['innesco.id'], name=op.f('fk_innesco_misura_innesco_id_innesco'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['misura_id'], ['voce.id'], name=op.f('fk_innesco_misura_misura_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_innesco_misura')),
    sa.UniqueConstraint('innesco_id', 'misura_id', 'tipo', name=op.f('uq_innesco_misura_innesco_id_misura_id_tipo')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('innesco_misura', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_innesco_misura_innesco_id'), ['innesco_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_innesco_misura_misura_id'), ['misura_id'], unique=False)

    with op.batch_alter_table('innesco', schema=None) as batch_op:
        batch_op.add_column(sa.Column('possedimento_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_innesco_possedimento_id'), ['possedimento_id'], unique=False)
        batch_op.create_foreign_key(batch_op.f('fk_innesco_possedimento_id_possedimento'), 'possedimento', ['possedimento_id'], ['id'], ondelete='CASCADE')
        batch_op.drop_constraint(batch_op.f('ck_innesco_proprietario'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_innesco_proprietario'), "(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) + (pg_id IS NOT NULL) + (possedimento_id IS NOT NULL) <= 1")



def downgrade() -> None:
    innesco = sa.table("innesco", sa.column("possedimento_id", sa.Integer))
    op.get_bind().execute(sa.delete(innesco).where(innesco.c.possedimento_id.is_not(None)))
    with op.batch_alter_table('innesco', schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_innesco_proprietario'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_innesco_proprietario'), "(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) + (pg_id IS NOT NULL) <= 1")
        batch_op.drop_constraint(batch_op.f('fk_innesco_possedimento_id_possedimento'), type_='foreignkey')
        batch_op.drop_index(batch_op.f('ix_innesco_possedimento_id'))
        batch_op.drop_column('possedimento_id')

    with op.batch_alter_table('innesco_misura', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_innesco_misura_misura_id'))
        batch_op.drop_index(batch_op.f('ix_innesco_misura_innesco_id'))

    op.drop_table('innesco_misura')
    with op.batch_alter_table('innesco_mercato', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_innesco_mercato_innesco_id'))

    op.drop_table('innesco_mercato')
