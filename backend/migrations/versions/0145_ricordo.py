"""I ricordi di PG e PNG (D587, D588, D593).

Revisione 0145 (precedente: 0144).
- **Espandi** con la tabella `ricordo`: ciò che un PG o un PNG ha visto, com'era (il valore, il grado, il nome, l'ora).
  Nasce vuota: si ricorda da qui in avanti, niente si ricostruisce dagli scontri di prima (D588-T).

Idempotente: se la tabella c'è già non la ricrea. All'indietro la tabella si toglie, con i ricordi scritti.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0145'
down_revision = '0144'
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table('ricordo'):
        return
    op.create_table('ricordo',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('portatore_id', sa.Integer(), nullable=False),
    sa.Column('di_portatore_id', sa.Integer(), nullable=True),
    sa.Column('di_legame_id', sa.Integer(), nullable=True),
    sa.Column('di_segreto_id', sa.Integer(), nullable=True),
    sa.Column('di_missione_id', sa.Integer(), nullable=True),
    sa.Column('di_obiettivo_id', sa.Integer(), nullable=True),
    sa.Column('di_finale_id', sa.Integer(), nullable=True),
    sa.Column('di_relazione_id', sa.Integer(), nullable=True),
    sa.Column('di_innesco_id', sa.Integer(), nullable=True),
    sa.Column('di_seggio_id', sa.Integer(), nullable=True),
    sa.Column('di_vassallaggio_id', sa.Integer(), nullable=True),
    sa.Column('di_evento_id', sa.Integer(), nullable=True),
    sa.Column('di_reputazione_evento_id', sa.Integer(), nullable=True),
    sa.Column('di_posizione_id', sa.Integer(), nullable=True),
    sa.Column('di_regno_id', sa.Integer(), nullable=True),
    sa.Column('di_parte_id', sa.Integer(), nullable=True),
    sa.Column('campo', sa.String(length=20), server_default='', nullable=False),
    sa.Column('grado', sa.Integer(), nullable=False),
    sa.Column('nome', sa.String(length=250), nullable=False),
    sa.Column('valore', sa.JSON(), nullable=False),
    sa.Column('ora', sa.Integer(), nullable=False),
    sa.Column('vista_fino', sa.Integer(), nullable=False),
    sa.Column('fonte', sa.String(length=10), nullable=False),
    sa.Column('da_portatore_id', sa.Integer(), nullable=True),
    sa.Column('scontro_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=True),
    sa.CheckConstraint("campo IN ('', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame')", name=op.f('ck_ricordo_campo')),
    sa.CheckConstraint("fonte IN ('scontro', 'gesto', 'master', 'altri')", name=op.f('ck_ricordo_fonte')),
    sa.CheckConstraint('(di_portatore_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) + (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) + (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) + (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) + (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) + (di_regno_id IS NOT NULL) + (di_parte_id IS NOT NULL) <= 1', name=op.f('ck_ricordo_dato')),
    sa.CheckConstraint('grado >= 1 AND grado <= 4', name=op.f('ck_ricordo_grado')),
    sa.CheckConstraint('ora >= 0 AND vista_fino >= ora', name=op.f('ck_ricordo_ora')),
    sa.ForeignKeyConstraint(['da_portatore_id'], ['portatore.id'], name=op.f('fk_ricordo_da_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_evento_id'], ['regno_evento.id'], name=op.f('fk_ricordo_di_evento_id_regno_evento'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_finale_id'], ['missione_finale.id'], name=op.f('fk_ricordo_di_finale_id_missione_finale'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_innesco_id'], ['innesco.id'], name=op.f('fk_ricordo_di_innesco_id_innesco'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_legame_id'], ['legami.id'], name=op.f('fk_ricordo_di_legame_id_legami'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_missione_id'], ['missione.id'], name=op.f('fk_ricordo_di_missione_id_missione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_obiettivo_id'], ['missione_obiettivo.id'], name=op.f('fk_ricordo_di_obiettivo_id_missione_obiettivo'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_parte_id'], ['oggetto_parte.id'], name=op.f('fk_ricordo_di_parte_id_oggetto_parte'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_portatore_id'], ['portatore.id'], name=op.f('fk_ricordo_di_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_posizione_id'], ['possedimento_posizione.id'], name=op.f('fk_ricordo_di_posizione_id_possedimento_posizione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_regno_id'], ['regno.voce_id'], name=op.f('fk_ricordo_di_regno_id_regno'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_relazione_id'], ['regno_relazione.id'], name=op.f('fk_ricordo_di_relazione_id_regno_relazione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_reputazione_evento_id'], ['reputazione_evento.id'], name=op.f('fk_ricordo_di_reputazione_evento_id_reputazione_evento'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_seggio_id'], ['seggio.id'], name=op.f('fk_ricordo_di_seggio_id_seggio'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_segreto_id'], ['segreti_legami.id'], name=op.f('fk_ricordo_di_segreto_id_segreti_legami'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['di_vassallaggio_id'], ['vassallaggio.id'], name=op.f('fk_ricordo_di_vassallaggio_id_vassallaggio'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_ricordo_portatore_id_portatore'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_ricordo_scontro_id_scontri'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ricordo')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('ricordo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_ricordo_da_portatore_id'), ['da_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_evento_id'), ['di_evento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_finale_id'), ['di_finale_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_innesco_id'), ['di_innesco_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_legame_id'), ['di_legame_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_missione_id'), ['di_missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_obiettivo_id'), ['di_obiettivo_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_parte_id'), ['di_parte_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_portatore_id'), ['di_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_posizione_id'), ['di_posizione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_regno_id'), ['di_regno_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_relazione_id'), ['di_relazione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_reputazione_evento_id'), ['di_reputazione_evento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_seggio_id'), ['di_seggio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_segreto_id'), ['di_segreto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_di_vassallaggio_id'), ['di_vassallaggio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_portatore_id'), ['portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_ricordo_scontro_id'), ['scontro_id'], unique=False)



def downgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table('ricordo'):
        return
    with op.batch_alter_table('ricordo', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_ricordo_scontro_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_portatore_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_vassallaggio_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_segreto_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_seggio_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_reputazione_evento_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_relazione_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_regno_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_posizione_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_portatore_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_parte_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_obiettivo_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_missione_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_legame_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_innesco_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_finale_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_di_evento_id'))
        batch_op.drop_index(batch_op.f('ix_ricordo_da_portatore_id'))
    op.drop_table('ricordo')
