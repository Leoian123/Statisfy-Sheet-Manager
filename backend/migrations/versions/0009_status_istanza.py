"""Istanze di status e creature: tabelle `creatura`, `creatura_istanza`, `status_istanza`; `pg_risorsa` con il terzo
portatore (passo 6b, docs/migrazione/SCHEMA.md §4.6 e §4.6b; D4, D15, D19).

Revisione 0009 (precedente: 0008). Solo «espandi»: nessun dato da trasformare.
- Gli status vivevano solo nello stato degli scontri: gli scontri chiusi sono istantanee e non si toccano (D4), e
  quelli aperti vanno chiusi prima di applicare la revisione. Nessuna istanza da creare.
- Nessun incontro salvato ha creature da convertire: `creatura` e `creatura_istanza` nascono vuote. Le voci del
  bestiario nascono quando una creatura entra in uno scontro (app/creature.py).
- `pg_risorsa` riceve `creatura_id` (i PV di un esemplare) e il vincolo «esattamente un portatore» passa da due a tre
  colonne. La tabella viene ricostruita: le righe esistenti restano com'erano.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale tranne i PRAGMA del
runner.
"""
from alembic import op
import sqlalchemy as sa


revision = '0009'
down_revision = '0008'
branch_labels = None
depends_on = None


UN_PORTATORE = '(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1'
DUE_PORTATORI = '(pg_id IS NULL) <> (npc_id IS NULL)'


def _pg_risorsa(con_creatura: bool) -> sa.Table:
    """`pg_risorsa` com'è prima (revisione 0006) o dopo questa revisione: la ricostruzione parte da questa definizione
    e non da ciò che SQLite sa dire della tabella, così i vincoli CHECK hanno il loro nome."""
    md = sa.MetaData()
    sa.Table('characters', md, sa.Column('id', sa.Integer, primary_key=True))
    sa.Table('npcs', md, sa.Column('id', sa.Integer, primary_key=True))
    sa.Table('risorsa', md, sa.Column('voce_id', sa.Integer, primary_key=True))
    sa.Table('creatura_istanza', md, sa.Column('id', sa.Integer, primary_key=True))
    t = sa.Table(
        'pg_risorsa', md,
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('pg_id', sa.Integer(), nullable=True),
        sa.Column('npc_id', sa.Integer(), nullable=True),
        *([sa.Column('creatura_id', sa.Integer(), nullable=True)] if con_creatura else []),
        sa.Column('risorsa_id', sa.Integer(), nullable=False),
        sa.Column('attuale', sa.Float(), nullable=True),
        sa.CheckConstraint(UN_PORTATORE if con_creatura else DUE_PORTATORI, name='ck_pg_risorsa_portatore'),
        sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name='fk_pg_risorsa_npc_id_npcs', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name='fk_pg_risorsa_pg_id_characters', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['risorsa_id'], ['risorsa.voce_id'], name='fk_pg_risorsa_risorsa_id_risorsa'),
        sa.PrimaryKeyConstraint('id', name='pk_pg_risorsa'),
        sa.UniqueConstraint('npc_id', 'risorsa_id', name='uq_pg_risorsa_npc_id_risorsa_id'),
        sa.UniqueConstraint('pg_id', 'risorsa_id', name='uq_pg_risorsa_pg_id_risorsa_id'),
        *([sa.ForeignKeyConstraint(['creatura_id'], ['creatura_istanza.id'],
                                   name='fk_pg_risorsa_creatura_id_creatura_istanza', ondelete='CASCADE'),
           sa.UniqueConstraint('creatura_id', 'risorsa_id', name='uq_pg_risorsa_creatura_id_risorsa_id')]
          if con_creatura else []))
    sa.Index('ix_pg_risorsa_npc_id', t.c.npc_id)
    sa.Index('ix_pg_risorsa_pg_id', t.c.pg_id)
    sa.Index('ix_pg_risorsa_risorsa_id', t.c.risorsa_id)
    if con_creatura:
        sa.Index('ix_pg_risorsa_creatura_id', t.c.creatura_id)
    return t


def upgrade() -> None:
    op.create_table('creatura',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.Column('livello_base', sa.Integer(), nullable=True),
    sa.Column('rarita', sa.String(length=20), nullable=True),
    sa.CheckConstraint('livello_base IS NULL OR livello_base >= 0', name=op.f('ck_creatura_livello_base')),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_creatura_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_creatura'))
    )
    op.create_table('creatura_istanza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('creatura_id', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=80), nullable=True),
    sa.Column('livello', sa.Integer(), server_default='0', nullable=False),
    sa.Column('scontro_id', sa.Integer(), nullable=True),
    sa.Column('viva', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('created_at', sa.String(length=40), server_default='', nullable=False),
    sa.CheckConstraint('livello >= 0', name=op.f('ck_creatura_istanza_livello')),
    sa.ForeignKeyConstraint(['creatura_id'], ['creatura.voce_id'], name=op.f('fk_creatura_istanza_creatura_id_creatura')),
    sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_creatura_istanza_scontro_id_scontri')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_creatura_istanza')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('creatura_istanza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_creatura_istanza_creatura_id'), ['creatura_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_creatura_istanza_scontro_id'), ['scontro_id'], unique=False)

    op.create_table('status_istanza',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('pg_id', sa.Integer(), nullable=True),
    sa.Column('npc_id', sa.Integer(), nullable=True),
    sa.Column('creatura_id', sa.Integer(), nullable=True),
    sa.Column('durata_s', sa.Integer(), nullable=True),
    sa.Column('stack', sa.Integer(), server_default='1', nullable=False),
    sa.Column('valore', sa.Float(), server_default='0', nullable=False),
    sa.Column('statistica_id', sa.Integer(), nullable=True),
    sa.Column('origine_voce_id', sa.Integer(), nullable=True),
    sa.Column('applicata_da', sa.Integer(), nullable=True),
    sa.Column('applicata_at', sa.String(length=40), server_default='', nullable=False),
    sa.Column('etichetta', sa.String(length=120), nullable=True),
    sa.Column('chiave', sa.String(length=40), nullable=True),
    sa.Column('polarita', sa.String(length=8), nullable=True),
    sa.CheckConstraint("polarita IS NULL OR polarita IN ('buono', 'cattivo')", name=op.f('ck_status_istanza_polarita')),
    sa.CheckConstraint('(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1', name=op.f('ck_status_istanza_portatore')),
    sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name=op.f('ck_status_istanza_durata')),
    sa.CheckConstraint('stack >= 1', name=op.f('ck_status_istanza_stack')),
    sa.ForeignKeyConstraint(['applicata_da'], ['users.id'], name=op.f('fk_status_istanza_applicata_da_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['creatura_id'], ['creatura_istanza.id'], name=op.f('fk_status_istanza_creatura_id_creatura_istanza'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_status_istanza_npc_id_npcs'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['origine_voce_id'], ['voce.id'], name=op.f('fk_status_istanza_origine_voce_id_voce')),
    sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_status_istanza_pg_id_characters'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_status_istanza_statistica_id_statistica')),
    sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_status_istanza_status_id_status')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_status_istanza')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('status_istanza', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_istanza_creatura_id'), ['creatura_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_istanza_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_istanza_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_status_istanza_status_id'), ['status_id'], unique=False)

    # Il vincolo «un solo portatore» cambia: la tabella si ricostruisce (le righe restano com'erano).
    with op.batch_alter_table('pg_risorsa', schema=None, copy_from=_pg_risorsa(False), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('creatura_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_pg_risorsa_creatura_id'), ['creatura_id'], unique=False)
        batch_op.create_unique_constraint(batch_op.f('uq_pg_risorsa_creatura_id_risorsa_id'), ['creatura_id', 'risorsa_id'])
        batch_op.create_foreign_key(batch_op.f('fk_pg_risorsa_creatura_id_creatura_istanza'), 'creatura_istanza', ['creatura_id'], ['id'], ondelete='CASCADE')
        batch_op.drop_constraint(batch_op.f('ck_pg_risorsa_portatore'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_pg_risorsa_portatore'), UN_PORTATORE)


def downgrade() -> None:
    # I PV degli esemplari di creatura non hanno un posto nello schema di prima: quelle righe si tolgono.
    dopo = _pg_risorsa(True)
    op.get_bind().execute(sa.delete(dopo).where(dopo.c.creatura_id.is_not(None)))
    with op.batch_alter_table('pg_risorsa', schema=None, copy_from=dopo, recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_pg_risorsa_portatore'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_pg_risorsa_portatore'), DUE_PORTATORI)
        batch_op.drop_constraint(batch_op.f('fk_pg_risorsa_creatura_id_creatura_istanza'), type_='foreignkey')
        batch_op.drop_constraint(batch_op.f('uq_pg_risorsa_creatura_id_risorsa_id'), type_='unique')
        batch_op.drop_index(batch_op.f('ix_pg_risorsa_creatura_id'))
        batch_op.drop_column('creatura_id')

    with op.batch_alter_table('status_istanza', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_status_istanza_status_id'))
        batch_op.drop_index(batch_op.f('ix_status_istanza_pg_id'))
        batch_op.drop_index(batch_op.f('ix_status_istanza_npc_id'))
        batch_op.drop_index(batch_op.f('ix_status_istanza_creatura_id'))

    op.drop_table('status_istanza')
    with op.batch_alter_table('creatura_istanza', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_creatura_istanza_scontro_id'))
        batch_op.drop_index(batch_op.f('ix_creatura_istanza_creatura_id'))

    op.drop_table('creatura_istanza')
    op.drop_table('creatura')
    # Le voci del bestiario create nel frattempo restano nel catalogo: non si cancellano mai (scelta tecnica 2).
