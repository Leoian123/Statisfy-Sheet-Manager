"""Uno status porta le specializzazioni dell'azione che lo ha creato (docs/migrazione/D105_D106.md; D106).

Revisione 0032 (precedente: 0029; le 0030 e 0031 nascono in parallelo: la catena va ricucita).
- **Espandi** (D106): tabella `status_istanza_specializzazione`. Una riga dice «questa istanza di status è nata da
  un'azione compiuta con quella specializzazione»: `status_istanza_id` e `particolarita_id`, foreign key vere, tutte e
  due parte della chiave. Finché lo status dura, gli effetti della specializzazione valgono anche fuori dalle azioni
  di chi la possiede. Se lo status finisce o la specializzazione viene tolta la riga sparisce con loro (CASCADE).
- **Niente da trasformare**: gli status che esistono non ricordano con quali specializzazioni sono nati (ricordano
  solo l'istanza dell'abilità, `origine_pg_abilita_id`), e nessuna regola permette di ricostruirlo. La tabella nasce
  vuota: per quegli status non cambia nulla. Le specializzazioni che D105 non ammette più (bonus a statistiche,
  massimi, difese) **non si toccano**: restano nel database e tacciono; le elenca `python -m scripts.d105_d106`.

Tornando indietro (`downgrade`) la tabella sparisce: **si perde** quali specializzazioni ogni status porta. Gli status
restano addosso, con tutto il resto. Il programma di prima non conosce la regola.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0032'
down_revision = '0029'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABELLA = "status_istanza_specializzazione"

md = sa.MetaData()
legami = sa.Table(TABELLA, md, sa.Column("status_istanza_id", sa.Integer, primary_key=True),
                  sa.Column("particolarita_id", sa.Integer, primary_key=True))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def upgrade() -> None:
    conn = op.get_bind()
    if TABELLA in _tabelle(conn):
        return
    op.create_table(
        TABELLA,
        sa.Column('status_istanza_id', sa.Integer(), nullable=False),
        sa.Column('particolarita_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['status_istanza_id'], ['status_istanza.id'],
                                name=op.f('fk_status_istanza_specializzazione_status_istanza_id_status_istanza'),
                                ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['particolarita_id'], ['particolarita.id'],
                                name=op.f('fk_status_istanza_specializzazione_particolarita_id_particolarita'),
                                ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('status_istanza_id', 'particolarita_id', name=op.f('pk_status_istanza_specializzazione')))
    with op.batch_alter_table(TABELLA, schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_status_istanza_specializzazione_particolarita_id'), ['particolarita_id'],
                              unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if TABELLA not in _tabelle(conn):
        return
    n = conn.scalar(sa.select(sa.func.count()).select_from(legami)) or 0
    if n:
        log.warning("Status e specializzazioni (D106): %s legami si perdono. Gli status restano addosso, ma non "
                    "ricordano più con quali specializzazioni sono nati.", n)
    with op.batch_alter_table(TABELLA, schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_status_istanza_specializzazione_particolarita_id'))
    op.drop_table(TABELLA)
