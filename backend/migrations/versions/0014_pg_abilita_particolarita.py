"""Le abilità dei personaggi: `pg_abilita` (l'istanza) e `particolarita` (variante, specializzazione)
(passo 7b, docs/migrazione/SCHEMA.md §4.3 e §4.4; D1, D2, D20, D32, D59).

Revisione 0014 (precedente: 0013). Solo «espandi»: due tabelle nuove, vuote. Nessun dato da trasformare e nessun
valore dei personaggi cambia: le abilità scritte oggi sulle schede (`characters.skills`, `active_skills`) non si
convertono e restano dove sono (D59).
- `pg_abilita`: «questo personaggio conosce quella definizione». Portatore = un PG o un PNG, esattamente uno;
  `abilita_id` obbligatorio, una sola istanza per portatore e definizione; grado, percentuale, cicli chiusi, usi.
  Né nome né meccanica. `parent_id` è l'albero dei rami: le due foreign key composte `(parent_id, pg_id)` e
  `(parent_id, npc_id)` fanno garantire al database che un ramo e la sua skill madre siano dello stesso portatore
  (servono a questo i due vincoli `UNIQUE(id, pg_id)` e `UNIQUE(id, npc_id)`).
- `particolarita`: ciò che l'istanza ha di suo. `mech` contiene solo ciò che aggiunge alla base.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0014'
down_revision = '0013'
branch_labels = None
depends_on = None

TIPI_PARTICOLARITA = ('variante', 'specializzazione')


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def upgrade() -> None:
    op.create_table(
        'pg_abilita',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('pg_id', sa.Integer(), nullable=True),
        sa.Column('npc_id', sa.Integer(), nullable=True),
        sa.Column('abilita_id', sa.Integer(), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('grado', sa.Integer(), server_default='1', nullable=False),
        sa.Column('pct', sa.Float(), server_default='0', nullable=False),
        sa.Column('cicli_chiusi', sa.Integer(), server_default='0', nullable=False),
        sa.Column('usi', sa.Integer(), server_default='0', nullable=False),
        sa.Column('acquisita_at', sa.String(length=40), server_default='', nullable=False),
        sa.CheckConstraint('(pg_id IS NULL) <> (npc_id IS NULL)', name=op.f('ck_pg_abilita_portatore')),
        sa.CheckConstraint('parent_id IS NULL OR parent_id <> id', name=op.f('ck_pg_abilita_parent')),
        sa.CheckConstraint('grado >= 1', name=op.f('ck_pg_abilita_grado')),
        sa.CheckConstraint('pct >= 0 AND pct <= 100', name=op.f('ck_pg_abilita_pct')),
        sa.CheckConstraint('cicli_chiusi >= 0', name=op.f('ck_pg_abilita_cicli_chiusi')),
        sa.CheckConstraint('usi >= 0', name=op.f('ck_pg_abilita_usi')),
        sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_pg_abilita_pg_id_characters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_pg_abilita_npc_id_npcs'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_pg_abilita_abilita_id_abilita')),
        sa.ForeignKeyConstraint(['parent_id', 'pg_id'], ['pg_abilita.id', 'pg_abilita.pg_id'],
                                name='fk_pg_abilita_parent_id_pg_id_pg_abilita', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['parent_id', 'npc_id'], ['pg_abilita.id', 'pg_abilita.npc_id'],
                                name='fk_pg_abilita_parent_id_npc_id_pg_abilita', ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_abilita')),
        sa.UniqueConstraint('pg_id', 'abilita_id', name=op.f('uq_pg_abilita_pg_id_abilita_id')),
        sa.UniqueConstraint('npc_id', 'abilita_id', name=op.f('uq_pg_abilita_npc_id_abilita_id')),
        sa.UniqueConstraint('id', 'pg_id', name=op.f('uq_pg_abilita_id_pg_id')),
        sa.UniqueConstraint('id', 'npc_id', name=op.f('uq_pg_abilita_id_npc_id')),
        sqlite_autoincrement=True)
    with op.batch_alter_table('pg_abilita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pg_abilita_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_npc_id'), ['npc_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_pg_abilita_parent_id'), ['parent_id'], unique=False)

    op.create_table(
        'particolarita',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('istanza_id', sa.Integer(), nullable=False),
        sa.Column('tipo', sa.String(length=20), nullable=False),
        sa.Column('mech', sa.JSON(), nullable=False),
        sa.Column('mech_versione', sa.Integer(), server_default='1', nullable=False),
        sa.Column('concessa_da', sa.Integer(), nullable=False),
        sa.Column('grado_nascita', sa.Integer(), nullable=False),
        sa.Column('ciclo', sa.Integer(), nullable=False),
        sa.Column('contesto_dio', sa.Text(), nullable=True),
        sa.Column('ticket_id', sa.Integer(), nullable=True),
        sa.CheckConstraint(_in('tipo', TIPI_PARTICOLARITA), name=op.f('ck_particolarita_tipo')),
        sa.CheckConstraint('mech_versione >= 1', name=op.f('ck_particolarita_mech_versione')),
        sa.CheckConstraint('grado_nascita >= 1', name=op.f('ck_particolarita_grado_nascita')),
        sa.CheckConstraint('ciclo >= 1', name=op.f('ck_particolarita_ciclo')),
        sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_particolarita_istanza_id_pg_abilita'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['concessa_da'], ['users.id'], name=op.f('fk_particolarita_concessa_da_users')),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], name=op.f('fk_particolarita_ticket_id_tickets'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_particolarita')),
        sqlite_autoincrement=True)
    with op.batch_alter_table('particolarita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_particolarita_istanza_id'), ['istanza_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_particolarita_concessa_da'), ['concessa_da'], unique=False)


def downgrade() -> None:
    # Il programma di prima non ha le abilità dei personaggi nel catalogo: tornando indietro le istanze e le loro
    # particolarità si perdono. Le definizioni del catalogo (revisione 0013) restano, e così le abilità scritte sulle
    # schede, che questa revisione non ha mai toccato.
    op.drop_table('particolarita')
    op.drop_table('pg_abilita')
