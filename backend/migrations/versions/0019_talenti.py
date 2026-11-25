"""Talenti (passo 10, docs/migrazione/SCHEMA.md §3.7 e §4.5b; D18, D59).

Revisione 0019 (precedente: 0018).
- **Espandi**:
  - `talento` (voce + `rarita`, una chiave del vocabolario chiuso o vuota);
  - `pg_talento`: il talento posseduto da un PG o da un PNG (esattamente uno), con la rarità a cui lo possiede;
  - `roll_talento`: il talento posseduto da cui viene il bonus di un tiro.
- **Trasforma**: una voce di tipo `talento` che non ha la sua riga in `talento` la riceve, con la rarità vuota. Serve
  solo a chi torna alla 0018 e poi risale: le definizioni (voce, altri nomi, modificatori, concessioni) restano nel
  database e ritrovano la loro riga. In un database che non è mai passato da qui non c'è nulla da fare.
- **Non si converte** (D18, D59): i talenti scritti sulle schede (`characters.talents`) restano come sono, dato di
  prima solo da leggere. Il catalogo dei talenti nasce **vuoto**: li crea il Master, uno per uno.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione è idempotente;
nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RARITA = ('comune', 'non_comune', 'raro', 'epico', 'unico', 'leggendario', 'mitico', 'divino')
TIPO = 'talento'

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String))
talento = sa.Table("talento", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("rarita", sa.String))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def righe_mancanti(conn) -> int:
    """Ogni voce di tipo `talento` ha la sua riga in `talento`. Idempotente. Ritorna quante ne ha aggiunte."""
    senza = conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == TIPO, voce.c.id.not_in(sa.select(talento.c.voce_id)))
                         .order_by(voce.c.id)).all()
    for vid in senza:
        conn.execute(talento.insert().values(voce_id=vid, rarita=None))
    return len(senza)


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = set(sa.inspect(conn).get_table_names())
    if 'talento' not in tabelle:
        op.create_table(
            'talento',
            sa.Column('voce_id', sa.Integer(), nullable=False),
            sa.Column('rarita', sa.String(length=20), nullable=True),
            sa.CheckConstraint('rarita IS NULL OR ' + _in('rarita', RARITA), name=op.f('ck_talento_rarita')),
            sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_talento_voce_id_voce')),
            sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_talento')))
    if 'pg_talento' not in tabelle:
        op.create_table(
            'pg_talento',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=True),
            sa.Column('npc_id', sa.Integer(), nullable=True),
            sa.Column('talento_id', sa.Integer(), nullable=False),
            sa.Column('rarita', sa.String(length=20), nullable=True),
            sa.Column('acquisito_at', sa.String(length=40), server_default='', nullable=False),
            sa.CheckConstraint('(pg_id IS NULL) <> (npc_id IS NULL)', name=op.f('ck_pg_talento_portatore')),
            sa.CheckConstraint('rarita IS NULL OR ' + _in('rarita', RARITA), name=op.f('ck_pg_talento_rarita')),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_pg_talento_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_pg_talento_npc_id_npcs'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['talento_id'], ['talento.voce_id'], name=op.f('fk_pg_talento_talento_id_talento')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_talento')),
            sa.UniqueConstraint('pg_id', 'talento_id', name=op.f('uq_pg_talento_pg_id_talento_id')),
            sa.UniqueConstraint('npc_id', 'talento_id', name=op.f('uq_pg_talento_npc_id_talento_id')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('pg_talento', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_pg_talento_pg_id'), ['pg_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_pg_talento_npc_id'), ['npc_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_pg_talento_talento_id'), ['talento_id'], unique=False)
    if 'roll_talento' not in tabelle:
        op.create_table(
            'roll_talento',
            sa.Column('roll_id', sa.Integer(), nullable=False),
            sa.Column('talento_id', sa.Integer(), nullable=False),
            sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
            sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
            sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_talento_roll_id_rolls'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['talento_id'], ['talento.voce_id'], name=op.f('fk_roll_talento_talento_id_talento')),
            sa.PrimaryKeyConstraint('roll_id', 'talento_id', name=op.f('pk_roll_talento')))
        with op.batch_alter_table('roll_talento', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_roll_talento_talento_id'), ['talento_id'], unique=False)

    ritrovate = righe_mancanti(conn)
    if ritrovate:
        log.info("Catalogo dei talenti: %s definizioni ritrovate (rarità da definire).", ritrovate)


def downgrade() -> None:
    # Il programma di prima non ha talenti del catalogo: tornando indietro spariscono le tre tabelle, con i talenti
    # dati ai personaggi e quelli allegati ai tiri. Le definizioni restano nel database come voci (nome, altri nomi,
    # modificatori, concessioni): il programma di prima non le legge, e risalendo ritrovano la loro riga (senza la
    # rarità). Le istanze di abilità che un talento concedeva come tratto restano al personaggio come abilità sue:
    # il programma di prima, che non conosce i talenti, altrimenti le toglierebbe alla prima occasione.
    conn = op.get_bind()
    dei_talenti = sa.select(concessione.c.id).join(voce, voce.c.id == concessione.c.fonte_id).where(voce.c.tipo == TIPO)
    conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(dei_talenti)).values(concessione_id=None))
    with op.batch_alter_table('roll_talento', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_roll_talento_talento_id'))
    op.drop_table('roll_talento')
    with op.batch_alter_table('pg_talento', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pg_talento_talento_id'))
        batch_op.drop_index(batch_op.f('ix_pg_talento_npc_id'))
        batch_op.drop_index(batch_op.f('ix_pg_talento_pg_id'))
    op.drop_table('pg_talento')
    op.drop_table('talento')
