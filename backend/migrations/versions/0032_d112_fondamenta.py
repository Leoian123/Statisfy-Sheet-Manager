"""Fondamenta di D112: la condizione d'uso di un'abilità passiva, l'abilità concessa da una specializzazione, due
bersagli nuovi dei modificatori (docs/migrazione/PIANO_D112.md §2, docs/migrazione/D112_A.md; D112).

Revisione 0032 (precedente: 0030; la 0031 di D107 nasce in parallelo, chi unisce ricuce la catena).
- **Espandi**, e nient'altro. Nessun dato cambia:
  - `abilita.vale_usando_id`: la condizione d'uso di un'abilità passiva, «usando quell'abilità o un suo
    discendente». Foreign key verso `abilita`, con il suo indice. Solo su una passiva, mai verso sé stessa (CHECK);
  - `particolarita.abilita_id`: l'abilità del catalogo che una specializzazione concede. Foreign key verso
    `abilita`, con il suo indice;
  - `pg_abilita.particolarita_id`: l'istanza che il personaggio ha perché quella specializzazione gliela concede.
    Foreign key verso `particolarita`, ON DELETE CASCADE, con il suo indice. Mai insieme a `concessione_id` (CHECK);
  - `modificatore.status_id`: lo status di cui la riga cambia l'intensità. Foreign key verso `status`. Si indica
    solo con il bersaglio `intensita_status` (CHECK);
  - due valori in più per `modificatore.bersaglio_tipo`: `costo` (il costo dell'azione in corso; `risorsa_id`
    facoltativo, vuoto = ogni costo) e `intensita_status` (l'intensità di uno status nel momento in cui un'azione
    lo applica; `status_id` obbligatorio). I due vincoli `bersaglio_tipo` e `bersaglio` si riscrivono.
- **Niente da trasformare**: le colonne nascono vuote. La conversione delle specializzazioni che esistono è della
  revisione 0034, quella degli status della 0033.

Tornando indietro (`downgrade`) le colonne spariscono. **Si perde**:
- la condizione d'uso delle abilità passive che ne avevano una: per il programma di prima valgono sempre;
- i modificatori con i due bersagli nuovi, che si tolgono (il programma di prima non li conosce);
- quale abilità ogni specializzazione concede, e da quale specializzazione viene un'istanza: le istanze restano al
  personaggio, come sue.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0032'
down_revision = '0030'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

COSTO, INTENSITA_STATUS = "costo", "intensita_status"
BERSAGLI_PRIMA = ('statistica', 'derivata', 'risorsa_max', 'potenza', 'usi_ricarica')
BERSAGLI = (*BERSAGLI_PRIMA, COSTO, INTENSITA_STATUS)
# il vincolo com'è dalla revisione 0029
BERSAGLIO_COERENTE_PRIMA = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL)")
BERSAGLIO_COERENTE = BERSAGLIO_COERENTE_PRIMA + (
    " OR "
    "(bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata IS NULL AND parametro IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND derivata IS NULL AND parametro IS NULL AND abilita_id IS NULL)")
CK_STATUS_ID = "status_id IS NULL OR bersaglio_tipo = 'intensita_status'"
CK_VALE_USANDO = "vale_usando_id IS NULL OR (sottotipo = 'passiva' AND vale_usando_id <> voce_id)"
CK_UNA_FONTE = "concessione_id IS NULL OR particolarita_id IS NULL"

FK_VALE_USANDO = "fk_abilita_vale_usando_id_abilita"
FK_PART_ABILITA = "fk_particolarita_abilita_id_abilita"
FK_PG_PART = "fk_pg_abilita_particolarita_id_particolarita"
FK_MOD_STATUS = "fk_modificatore_status_id_status"

md = sa.MetaData()
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("vale_usando_id", sa.Integer))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("abilita_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("particolarita_id", sa.Integer))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("bersaglio_tipo", sa.String), sa.Column("status_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(colonna: str, valori) -> str:
    return f"{colonna} IN ({', '.join(repr(v) for v in valori)})"


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str) -> int | None:
    """L'ultimo id dato da una tabella con AUTOINCREMENT (SQLite lo tiene in `sqlite_sequence`); None se non ne ha
    ancora dati o se il database non è SQLite."""
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


def _ripristina_ultimo_id(conn, tabella: str, ultimo: int | None) -> None:
    """Dopo la ricostruzione di una tabella il contatore riparte dall'id più alto rimasto: lo si riporta a quello di
    prima, così un id già usato e poi cancellato non viene mai dato a un'altra riga."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


class _Ricostruita:
    """Il batch che ricostruisce una tabella con AUTOINCREMENT tenendo il suo contatore degli id."""

    def __init__(self, conn, tabella: str, autoincrement: bool = True):
        self.conn, self.tabella, self.autoincrement = conn, tabella, autoincrement

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella) if self.autoincrement else None
        prima = _riflessa(self.conn, self.tabella, **({"sqlite_autoincrement": True} if self.autoincrement else {}))
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None:
            _ripristina_ultimo_id(self.conn, self.tabella, self.ultimo)
        return esito


def upgrade() -> None:
    conn = op.get_bind()
    if 'vale_usando_id' not in _colonne(conn, 'abilita'):
        with _Ricostruita(conn, 'abilita', autoincrement=False) as batch_op:
            batch_op.add_column(sa.Column('vale_usando_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(FK_VALE_USANDO, 'abilita', ['vale_usando_id'], ['voce_id'])
            batch_op.create_index(batch_op.f('ix_abilita_vale_usando_id'), ['vale_usando_id'], unique=False)
            batch_op.create_check_constraint(batch_op.f('ck_abilita_vale_usando'), CK_VALE_USANDO)
    if 'abilita_id' not in _colonne(conn, 'particolarita'):
        with _Ricostruita(conn, 'particolarita') as batch_op:
            batch_op.add_column(sa.Column('abilita_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(FK_PART_ABILITA, 'abilita', ['abilita_id'], ['voce_id'])
            batch_op.create_index(batch_op.f('ix_particolarita_abilita_id'), ['abilita_id'], unique=False)
    if 'particolarita_id' not in _colonne(conn, 'pg_abilita'):
        with _Ricostruita(conn, 'pg_abilita') as batch_op:  # l'id di un'istanza non si riusa mai
            batch_op.add_column(sa.Column('particolarita_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(FK_PG_PART, 'particolarita', ['particolarita_id'], ['id'], ondelete='CASCADE')
            batch_op.create_index(batch_op.f('ix_pg_abilita_particolarita_id'), ['particolarita_id'], unique=False)
            batch_op.create_check_constraint(batch_op.f('ck_pg_abilita_una_fonte'), CK_UNA_FONTE)
    if 'status_id' not in _colonne(conn, 'modificatore'):
        with _Ricostruita(conn, 'modificatore') as batch_op:
            batch_op.add_column(sa.Column('status_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(FK_MOD_STATUS, 'status', ['status_id'], ['voce_id'])
            batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), type_='check')
            batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio'), type_='check')
            batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), _in('bersaglio_tipo', BERSAGLI))
            batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio'), BERSAGLIO_COERENTE)
            batch_op.create_check_constraint(batch_op.f('ck_modificatore_status_id'), CK_STATUS_ID)


def downgrade() -> None:
    conn = op.get_bind()
    if 'status_id' in _colonne(conn, 'modificatore'):
        tolti = conn.execute(modificatore.delete().where(
            modificatore.c.bersaglio_tipo.in_((COSTO, INTENSITA_STATUS)))).rowcount
        if tolti:
            log.warning("Modificatori (D112): %s sul costo dell'azione o sull'intensità di uno status tolti (il "
                        "programma di prima non conosce quei bersagli).", tolti)
        with _Ricostruita(conn, 'modificatore') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_modificatore_status_id'), type_='check')
            batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio'), type_='check')
            batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), type_='check')
            batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'),
                                             _in('bersaglio_tipo', BERSAGLI_PRIMA))
            batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio'), BERSAGLIO_COERENTE_PRIMA)
            batch_op.drop_constraint(FK_MOD_STATUS, type_='foreignkey')
            batch_op.drop_column('status_id')
    if 'particolarita_id' in _colonne(conn, 'pg_abilita'):
        n = conn.scalar(sa.select(sa.func.count()).select_from(pg_abilita)
                        .where(pg_abilita.c.particolarita_id.is_not(None))) or 0
        if n:
            log.warning("Abilità concesse da una specializzazione (D112): %s istanze restano al personaggio come "
                        "sue, senza più il legame con la specializzazione.", n)
        with _Ricostruita(conn, 'pg_abilita') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_pg_abilita_una_fonte'), type_='check')
            batch_op.drop_index(batch_op.f('ix_pg_abilita_particolarita_id'))
            batch_op.drop_constraint(FK_PG_PART, type_='foreignkey')
            batch_op.drop_column('particolarita_id')
    if 'abilita_id' in _colonne(conn, 'particolarita'):
        n = conn.scalar(sa.select(sa.func.count()).select_from(particolarita)
                        .where(particolarita.c.abilita_id.is_not(None))) or 0
        if n:
            log.warning("Specializzazioni (D112): %s perdono l'abilità che concedono.", n)
        with _Ricostruita(conn, 'particolarita') as batch_op:
            batch_op.drop_index(batch_op.f('ix_particolarita_abilita_id'))
            batch_op.drop_constraint(FK_PART_ABILITA, type_='foreignkey')
            batch_op.drop_column('abilita_id')
    if 'vale_usando_id' in _colonne(conn, 'abilita'):
        n = conn.scalar(sa.select(sa.func.count()).select_from(abilita)
                        .where(abilita.c.vale_usando_id.is_not(None))) or 0
        if n:
            log.warning("Condizione d'uso (D112): %s abilità passive la perdono. Per il programma di prima valgono "
                        "sempre.", n)
        with _Ricostruita(conn, 'abilita', autoincrement=False) as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_abilita_vale_usando'), type_='check')
            batch_op.drop_index(batch_op.f('ix_abilita_vale_usando_id'))
            batch_op.drop_constraint(FK_VALE_USANDO, type_='foreignkey')
            batch_op.drop_column('vale_usando_id')
