"""Le offerte danno voci del catalogo, si rimandano; il cambio di razza lascia storia (D554, D554-T).

Revisione 0140 (precedente: 0139).
- **Nuova** `offerta_dono`: ciò che un'offerta dà dal catalogo oltre agli oggetti (una razza, un titolo…), per id.
- **Espandi** `offerta`: `rimandata_at`, quando il destinatario l'ha rimandata (vuota = mai).
- **Nuova** `razza_evento`: la storia della razza di un portatore (prima e dopo, per id e con i nomi di allora).
Nessuna conversione: i cambi di razza di prima non hanno lasciato traccia (D59).

Idempotente: ciò che c'è già non si rifà. All'indietro le due tabelle e la colonna si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""

from alembic import op
import sqlalchemy as sa


revision = '0140'
down_revision = '0139'
branch_labels = None
depends_on = None


def _colonne(tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(tabella)}


def upgrade() -> None:
    ins = sa.inspect(op.get_bind())
    if not ins.has_table('offerta_dono'):
        op.create_table('offerta_dono',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('offerta_id', sa.Integer(), nullable=False),
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.Column('durata_s', sa.Integer(), nullable=True),
        sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name=op.f('ck_offerta_dono_durata_s')),
        sa.ForeignKeyConstraint(['offerta_id'], ['offerta.id'], name=op.f('fk_offerta_dono_offerta_id_offerta'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_offerta_dono_voce_id_voce')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_offerta_dono')),
        sqlite_autoincrement=True
        )
        with op.batch_alter_table('offerta_dono', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_offerta_dono_offerta_id'), ['offerta_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_offerta_dono_voce_id'), ['voce_id'], unique=False)
    if 'rimandata_at' not in _colonne('offerta'):
        with op.batch_alter_table('offerta', schema=None) as batch_op:
            batch_op.add_column(sa.Column('rimandata_at', sa.DateTime(), nullable=True))
    if not ins.has_table('razza_evento'):
        op.create_table('razza_evento',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('portatore_id', sa.Integer(), nullable=False),
        sa.Column('prima_id', sa.Integer(), nullable=True),
        sa.Column('dopo_id', sa.Integer(), nullable=True),
        sa.Column('prima_nome', sa.String(length=120), server_default='', nullable=False),
        sa.Column('dopo_nome', sa.String(length=120), server_default='', nullable=False),
        sa.Column('utente_id', sa.Integer(), nullable=True),
        sa.Column('ora_gioco', sa.Integer(), nullable=True),
        sa.Column('at', sa.DateTime(), nullable=True),
        sa.Column('sessione_id', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['dopo_id'], ['razza.voce_id'], name=op.f('fk_razza_evento_dopo_id_razza')),
        sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_razza_evento_portatore_id_portatore'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['prima_id'], ['razza.voce_id'], name=op.f('fk_razza_evento_prima_id_razza')),
        sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_razza_evento_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['utente_id'], ['users.id'], name=op.f('fk_razza_evento_utente_id_users'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_razza_evento')),
        sqlite_autoincrement=True
        )
        with op.batch_alter_table('razza_evento', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_razza_evento_dopo_id'), ['dopo_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_razza_evento_portatore_id'), ['portatore_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_razza_evento_prima_id'), ['prima_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_razza_evento_sessione_id'), ['sessione_id'], unique=False)


def downgrade() -> None:
    ins = sa.inspect(op.get_bind())
    if ins.has_table('razza_evento'):
        op.drop_table('razza_evento')
    if 'rimandata_at' in _colonne('offerta'):
        with op.batch_alter_table('offerta', schema=None) as batch_op:
            batch_op.drop_column('rimandata_at')
    if ins.has_table('offerta_dono'):
        op.drop_table('offerta_dono')
