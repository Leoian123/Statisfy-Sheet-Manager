"""Le istantanee del tempo asincrono: il seme (D543, D543-T; studio del tempo asincrono §9).

Revisione 0138 (precedente: 0137).
- **Espandi** con la tabella `istantanea`: la copia dello stato di un portatore (PNG o esemplare) com'era dall'ora `da`
  fino al cambio che l'ha superato, all'ora `a`. Nasce dal tempo pigro, prima che il portatore viva oltre la frontiera.
Nessuna conversione: prima non c'erano copie, e una copia manca solo a chi legge prima della revisione.

Idempotente: se la tabella c'è già non fa nulla. All'indietro la tabella si toglie, con le copie: lo stato vero non
cambia.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0138'
down_revision = '0137'
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("istantanea"):
        return
    op.create_table(
        'istantanea',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('portatore_id', sa.Integer(), nullable=False),
        sa.Column('da', sa.Integer(), nullable=False),
        sa.Column('a', sa.Integer(), nullable=False),
        sa.Column('stato', sa.JSON(), nullable=False),
        sa.CheckConstraint('da <= a', name=op.f('ck_istantanea_intervallo')),
        sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_istantanea_portatore_id_portatore'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_istantanea')),
        sqlite_autoincrement=True)
    with op.batch_alter_table('istantanea', schema=None) as batch_op:
        batch_op.create_index('ix_istantanea_portatore_a', ['portatore_id', 'a'], unique=False)


def downgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table("istantanea"):
        return
    with op.batch_alter_table('istantanea', schema=None) as batch_op:
        batch_op.drop_index('ix_istantanea_portatore_a')
    op.drop_table('istantanea')
