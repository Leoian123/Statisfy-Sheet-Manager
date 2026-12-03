"""Catalogo: tabelle `voce`, `voce_alias`, `voce_flag` (passo 1, docs/migrazione/SCHEMA.md §2).

Revisione 0003 (precedente: 0002). Solo «espandi»: tabelle nuove e vuote, nessun dato da trasformare.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati
è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
from alembic import op
import sqlalchemy as sa


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('voce',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.String(length=20), nullable=False),
    sa.Column('sottotipo', sa.String(length=20), server_default='', nullable=False),
    sa.Column('nome', sa.String(length=120), nullable=False),
    sa.Column('nome_norm', sa.String(length=120), nullable=False),
    sa.Column('descrizione', sa.Text(), nullable=True),
    sa.Column('stato', sa.String(length=12), server_default='abbozzo', nullable=False),
    sa.Column('creata_da', sa.Integer(), nullable=True),
    sa.Column('x_ciclo', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.String(length=40), nullable=False),
    sa.Column('updated_at', sa.String(length=40), nullable=False),
    sa.Column('version', sa.Integer(), server_default='1', nullable=False),
    sa.CheckConstraint("stato IN ('abbozzo', 'definita', 'archiviata')", name=op.f('ck_voce_stato')),
    sa.CheckConstraint("tipo IN ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza', 'titolo', 'creatura')", name=op.f('ck_voce_tipo')),
    sa.ForeignKeyConstraint(['creata_da'], ['users.id'], name=op.f('fk_voce_creata_da_users')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_voce')),
    sa.UniqueConstraint('tipo', 'sottotipo', 'nome_norm', name=op.f('uq_voce_tipo_sottotipo_nome_norm'))
    )
    op.create_table('voce_alias',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('testo', sa.String(length=120), nullable=False),
    sa.Column('testo_norm', sa.String(length=120), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_voce_alias_voce_id_voce')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_voce_alias')),
    sa.UniqueConstraint('testo_norm', 'voce_id', name=op.f('uq_voce_alias_testo_norm_voce_id'))
    )
    with op.batch_alter_table('voce_alias', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_voce_alias_testo_norm'), ['testo_norm'], unique=False)
        batch_op.create_index(batch_op.f('ix_voce_alias_voce_id'), ['voce_id'], unique=False)

    op.create_table('voce_flag',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('flag', sa.String(length=40), nullable=False),
    sa.Column('valore', sa.JSON(), nullable=True),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_voce_flag_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', 'flag', name=op.f('pk_voce_flag'))
    )


def downgrade() -> None:
    op.drop_table('voce_flag')
    with op.batch_alter_table('voce_alias', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_voce_alias_voce_id'))
        batch_op.drop_index(batch_op.f('ix_voce_alias_testo_norm'))

    op.drop_table('voce_alias')
    op.drop_table('voce')
