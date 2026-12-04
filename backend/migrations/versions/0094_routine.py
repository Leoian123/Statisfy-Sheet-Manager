"""Le routine, passo R-1: il modello, l'approvazione, quando si fa (D381, D390; studio delle routine).

Revisione 0094 (precedente: 0093).
- **Nuova** `routine`: il modello di una routine di un PG (nome, contesto, stato dell'approvazione, priorità fra i
  blocchi che si sovrappongono, condizioni di stop), con l'innesco «routine» che dice quando si fa e la richiesta di
  decisione che la approva.
- **Nuova** `routine_passo`: i passi del ciclo (abilità, preda con il suo livello, fonte, durata).
- **Espandi** `tickets`: il CHECK `decisione_tipo` conta anche `routine`.
Nessuna conversione.

Idempotente: con le tabelle già presenti non fa nulla. All'indietro le richieste di routine diventano richieste di
contenuto, gli inneschi «routine» si tolgono, poi le tabelle.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0094'
down_revision = '0093'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI_PRIMA = ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo',
              'class_up', 'incantesimo', 'missione', 'evento')
TIPI_DOPO = TIPI_PRIMA + ('routine',)
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0088."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, sqlite_autoincrement=True)
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None and self.ultimo is not None:
            ora = self.conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == self.tabella))
            if ora is None:
                self.conn.execute(sa.insert(sqlite_sequence).values(name=self.tabella, seq=self.ultimo))
            elif ora < self.ultimo:
                self.conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == self.tabella)
                                  .values(seq=self.ultimo))
        return esito


def _tipi(conn, tipi) -> None:
    if sa.inspect(conn).has_table("tickets"):
        with _Ricostruita(conn, "tickets") as b:
            b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                      "decisione_tipo IS NULL OR " + _in("decisione_tipo", tipi))


def upgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table("routine"):
        return
    op.create_table('routine',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('pg_id', sa.Integer(), nullable=False),
        sa.Column('nome', sa.String(length=120), nullable=False),
        sa.Column('contesto_id', sa.Integer(), nullable=False),
        sa.Column('stato', sa.String(length=12), server_default='proposta', nullable=False),
        sa.Column('priorita', sa.Integer(), server_default='0', nullable=False),
        sa.Column('stop', sa.JSON(), nullable=True),
        sa.Column('innesco_id', sa.Integer(), nullable=True),
        sa.Column('ticket_id', sa.Integer(), nullable=True),
        sa.Column('creato_at', sa.String(length=40), server_default='', nullable=False),
        sa.CheckConstraint("stato IN ('proposta', 'approvata', 'rifiutata')", name=op.f('ck_routine_stato')),
        sa.ForeignKeyConstraint(['contesto_id'], ['contesto.voce_id'], name=op.f('fk_routine_contesto_id_contesto')),
        sa.ForeignKeyConstraint(['innesco_id'], ['innesco.id'], name=op.f('fk_routine_innesco_id_innesco'), ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_routine_pg_id_characters'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], name=op.f('fk_routine_ticket_id_tickets'), ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_routine')),
        sa.UniqueConstraint('innesco_id', name=op.f('uq_routine_innesco_id')),
        sqlite_autoincrement=True
        )
    with op.batch_alter_table('routine', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_routine_contesto_id'), ['contesto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_pg_id'), ['pg_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_ticket_id'), ['ticket_id'], unique=False)

    op.create_table('routine_passo',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('routine_id', sa.Integer(), nullable=False),
        sa.Column('ordine', sa.Integer(), nullable=False),
        sa.Column('abilita_id', sa.Integer(), nullable=True),
        sa.Column('specie_id', sa.Integer(), nullable=True),
        sa.Column('livello', sa.Integer(), nullable=True),
        sa.Column('oggetto_id', sa.Integer(), nullable=True),
        sa.Column('durata_s', sa.Integer(), nullable=True),
        sa.CheckConstraint('(specie_id IS NULL) = (livello IS NULL)', name=op.f('ck_routine_passo_preda')),
        sa.CheckConstraint('durata_s IS NOT NULL OR specie_id IS NOT NULL', name=op.f('ck_routine_passo_quanto_dura')),
        sa.CheckConstraint('durata_s IS NULL OR durata_s > 0', name=op.f('ck_routine_passo_durata_s')),
        sa.CheckConstraint('livello IS NULL OR livello >= 1', name=op.f('ck_routine_passo_livello')),
        sa.CheckConstraint('ordine >= 0', name=op.f('ck_routine_passo_ordine')),
        sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_routine_passo_abilita_id_abilita')),
        sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_routine_passo_oggetto_id_oggetto')),
        sa.ForeignKeyConstraint(['routine_id'], ['routine.id'], name=op.f('fk_routine_passo_routine_id_routine'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['specie_id'], ['creatura.voce_id'], name=op.f('fk_routine_passo_specie_id_creatura')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_routine_passo')),
        sa.UniqueConstraint('routine_id', 'ordine', name=op.f('uq_routine_passo_routine_id_ordine')),
        sqlite_autoincrement=True
        )
    with op.batch_alter_table('routine_passo', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_routine_passo_abilita_id'), ['abilita_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_passo_oggetto_id'), ['oggetto_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_passo_routine_id'), ['routine_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_routine_passo_specie_id'), ['specie_id'], unique=False)

    _tipi(conn, TIPI_DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("routine"):
        return
    if sa.inspect(conn).has_table("tickets"):
        tk = sa.Table("tickets", sa.MetaData(), autoload_with=conn)
        n = conn.execute(sa.update(tk).where(tk.c.decisione_tipo == "routine")
                         .values(kind="contenuto", decisione_tipo=None)).rowcount
        if n:
            log.warning("D390 (0094): %s richieste di routine diventano richieste di contenuto.", n)
        _tipi(conn, TIPI_PRIMA)
    if sa.inspect(conn).has_table("innesco"):
        i = sa.Table("innesco", sa.MetaData(), autoload_with=conn)
        tolti = conn.execute(sa.delete(i).where(i.c.azione == "routine")).rowcount
        if tolti:
            log.warning("D390 (0094): %s inneschi «routine» tolti.", tolti)
    op.drop_table("routine_passo")
    op.drop_table("routine")
