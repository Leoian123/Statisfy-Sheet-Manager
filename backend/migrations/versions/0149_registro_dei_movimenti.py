"""Il registro dei movimenti (D609, D605-T): tappa 1 del motore economico (D613).

Revisione 0149 (precedente: 0148). Solo aggiunte:
- **`scambio`**: uno scambio avvenuto, che raggruppa i movimenti di un gesto (luogo facoltativo, chi l'ha eseguito,
  sessione, ora di gioco, ora vera).
- **`movimento`**: copie di un oggetto che passano da un portatore a un altro (vuoto = il mondo), con la causa (un tipo
  da un elenco chiuso più gli id di ciò che l'ha causato), il valore di una copia in quel momento e lo scambio.
- **Le borse che ci sono già** entrano nel registro con una riga di rettifica per portatore e oggetto, dal mondo: da
  qui il registro e le borse coincidono (il controllo di conservazione). Il valore è quello scritto sulla definizione.

Idempotente: se la tabella c'è già non si tocca nulla. All'indietro le due tabelle si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0149'
down_revision = '0148'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table('movimento'):
        return
    op.create_table('scambio',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('possedimento_id', sa.Integer(), nullable=True),
    sa.Column('eseguito_da', sa.Integer(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['eseguito_da'], ['users.id'], name=op.f('fk_scambio_eseguito_da_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['possedimento_id'], ['possedimento.id'], name=op.f('fk_scambio_possedimento_id_possedimento'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_scambio_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_scambio')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('scambio', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_scambio_possedimento_id'), ['possedimento_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_scambio_sessione_id'), ['sessione_id'], unique=False)

    op.create_table('movimento',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('oggetto_id', sa.Integer(), nullable=False),
    sa.Column('quantita', sa.Integer(), nullable=False),
    sa.Column('da_portatore_id', sa.Integer(), nullable=True),
    sa.Column('a_portatore_id', sa.Integer(), nullable=True),
    sa.Column('causa', sa.String(length=12), nullable=False),
    sa.Column('valore', sa.Float(), nullable=True),
    sa.Column('scambio_id', sa.Integer(), nullable=True),
    sa.Column('offerta_id', sa.Integer(), nullable=True),
    sa.Column('scontro_id', sa.Integer(), nullable=True),
    sa.Column('incontro_id', sa.Integer(), nullable=True),
    sa.Column('ticket_id', sa.Integer(), nullable=True),
    sa.Column('missione_id', sa.Integer(), nullable=True),
    sa.Column('voce_id', sa.Integer(), nullable=True),
    sa.Column('autore_id', sa.Integer(), nullable=True),
    sa.Column('ora_gioco', sa.Integer(), nullable=True),
    sa.Column('at', sa.DateTime(), nullable=True),
    sa.Column('sessione_id', sa.Integer(), nullable=True),
    sa.CheckConstraint("causa IN ('master', 'giocatore', 'offerta', 'ricompensa', 'missione', 'concessione', 'uso', 'richiesta', 'forgia', 'scambio', 'rettifica')", name=op.f('ck_movimento_causa')),
    sa.CheckConstraint('da_portatore_id IS NULL OR a_portatore_id IS NULL OR da_portatore_id <> a_portatore_id', name=op.f('ck_movimento_altro')),
    sa.CheckConstraint('quantita >= 1', name=op.f('ck_movimento_quantita')),
    sa.CheckConstraint('valore IS NULL OR valore >= 0', name=op.f('ck_movimento_valore')),
    sa.ForeignKeyConstraint(['a_portatore_id'], ['portatore.id'], name=op.f('fk_movimento_a_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['autore_id'], ['users.id'], name=op.f('fk_movimento_autore_id_users'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['da_portatore_id'], ['portatore.id'], name=op.f('fk_movimento_da_portatore_id_portatore'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['incontro_id'], ['forge_entries.id'], name=op.f('fk_movimento_incontro_id_forge_entries'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['missione_id'], ['missione.id'], name=op.f('fk_movimento_missione_id_missione'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['offerta_id'], ['offerta.id'], name=op.f('fk_movimento_offerta_id_offerta'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_movimento_oggetto_id_oggetto')),
    sa.ForeignKeyConstraint(['scambio_id'], ['scambio.id'], name=op.f('fk_movimento_scambio_id_scambio'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_movimento_scontro_id_scontri'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'], name=op.f('fk_movimento_sessione_id_sessione_tavolo'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], name=op.f('fk_movimento_ticket_id_tickets'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_movimento_voce_id_voce'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_movimento')),
    sqlite_autoincrement=True
    )
    with op.batch_alter_table('movimento', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_movimento_a_portatore_id'), ['a_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_da_portatore_id'), ['da_portatore_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_incontro_id'), ['incontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_missione_id'), ['missione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_offerta_id'), ['offerta_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_oggetto_id'), ['oggetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_scambio_id'), ['scambio_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_scontro_id'), ['scontro_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_sessione_id'), ['sessione_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_ticket_id'), ['ticket_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_movimento_voce_id'), ['voce_id'], unique=False)

    _apertura(conn)


def _apertura(conn) -> None:
    """Le copie che i portatori hanno già: una riga di rettifica per portatore e oggetto, dal mondo."""
    md = sa.MetaData()
    borse = sa.Table('oggetto_istanza', md, sa.Column('oggetto_id', sa.Integer), sa.Column('portatore_id', sa.Integer),
                     sa.Column('quantita', sa.Integer))
    oggetto = sa.Table('oggetto', md, sa.Column('voce_id', sa.Integer), sa.Column('valore', sa.Float))
    campagna = sa.Table('campaigns', md, sa.Column('id', sa.Integer), sa.Column('ora_gioco', sa.Integer))
    movimento = sa.Table('movimento', md, sa.Column('oggetto_id', sa.Integer), sa.Column('quantita', sa.Integer),
                         sa.Column('a_portatore_id', sa.Integer), sa.Column('causa', sa.String(12)),
                         sa.Column('valore', sa.Float), sa.Column('ora_gioco', sa.Integer),
                         sa.Column('at', sa.DateTime))
    ora = conn.scalar(sa.select(campagna.c.ora_gioco).order_by(campagna.c.id).limit(1))
    adesso = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    righe = conn.execute(
        sa.select(borse.c.portatore_id, borse.c.oggetto_id, sa.func.sum(borse.c.quantita), oggetto.c.valore)
        .select_from(borse.join(oggetto, oggetto.c.voce_id == borse.c.oggetto_id))
        .group_by(borse.c.portatore_id, borse.c.oggetto_id, oggetto.c.valore)
        .order_by(borse.c.portatore_id, borse.c.oggetto_id)).all()
    if righe:
        conn.execute(sa.insert(movimento), [
            {"oggetto_id": o, "quantita": int(n), "a_portatore_id": p, "causa": "rettifica", "valore": v,
             "ora_gioco": ora, "at": adesso} for p, o, n, v in righe])


def downgrade() -> None:
    if not sa.inspect(op.get_bind()).has_table('movimento'):
        return
    with op.batch_alter_table('movimento', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_movimento_voce_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_ticket_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_sessione_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_scontro_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_scambio_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_oggetto_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_offerta_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_missione_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_incontro_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_da_portatore_id'))
        batch_op.drop_index(batch_op.f('ix_movimento_a_portatore_id'))

    op.drop_table('movimento')
    with op.batch_alter_table('scambio', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_scambio_sessione_id'))
        batch_op.drop_index(batch_op.f('ix_scambio_possedimento_id'))

    op.drop_table('scambio')
