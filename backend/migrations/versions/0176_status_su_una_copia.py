"""Gli status messi su una copia, e la copia che un passo di routine studia (D714).

Revisione 0176 (precedente: 0175).
- `oggetto_istanza_status`: uno status su una copia, con quanto dura, quanto è nascosto, chi ce l'ha messo e con quale abilità.
- `routine_passo.sua_copia` e `routine_passo.copia_id`: il PG studia una copia sua, e quale. I passi che ci sono restano com'erano.

Idempotente: ciò che c'è già non si tocca. All'indietro gli status sulle copie si perdono, con le concessioni che uno status
dà a chi ha, indossa o studia una copia; dalle richieste sulle routine se ne va la copia. Le abilità scritte con il
bersaglio «un oggetto» restano, ma il programma di prima non le legge.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0176'
down_revision = '0175'
branch_labels = None
depends_on = None

md = sa.MetaData()
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("decisione_tipo", sa.String),
                   sa.Column("contenuto", sa.JSON))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("vale_se", sa.String))
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
NUOVA, PASSO = "oggetto_istanza_status", "routine_passo"


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0089."""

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


def _ha(conn, tabella: str, colonna: str) -> bool:
    return colonna in {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if NUOVA not in sa.inspect(conn).get_table_names():
        op.create_table(NUOVA,
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('copia_id', sa.Integer(), nullable=False),
            sa.Column('status_id', sa.Integer(), nullable=False),
            sa.Column('durata_s', sa.Integer(), nullable=True),
            sa.Column('occulta', sa.Integer(), nullable=True),
            sa.Column('messo_da_id', sa.Integer(), nullable=True),
            sa.Column('origine_abilita_id', sa.Integer(), nullable=True),
            sa.Column('applicata_da', sa.Integer(), nullable=True),
            sa.Column('applicata_at', sa.DateTime(), nullable=True),
            sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name=op.f('ck_oggetto_istanza_status_durata')),
            sa.CheckConstraint('occulta IS NULL OR occulta >= 0', name=op.f('ck_oggetto_istanza_status_occulta')),
            sa.ForeignKeyConstraint(['applicata_da'], ['users.id'], name=op.f('fk_oggetto_istanza_status_applicata_da_users'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['copia_id'], ['oggetto_istanza.id'], name=op.f('fk_oggetto_istanza_status_copia_id_oggetto_istanza'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['messo_da_id'], ['portatore.id'], name=op.f('fk_oggetto_istanza_status_messo_da_id_portatore'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['origine_abilita_id'], ['abilita.voce_id'], name=op.f('fk_oggetto_istanza_status_origine_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_oggetto_istanza_status_status_id_status')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_oggetto_istanza_status')),
            sqlite_autoincrement=True)
        for c in ("copia_id", "status_id", "messo_da_id"):
            op.create_index(op.f(f"ix_{NUOVA}_{c}"), NUOVA, [c], unique=False)
    if not _ha(conn, PASSO, "sua_copia"):
        with _Ricostruita(conn, PASSO) as b:
            b.add_column(sa.Column("copia_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("sua_copia", sa.Boolean(), server_default="0", nullable=False))
            b.create_foreign_key(b.f("fk_routine_passo_copia_id_oggetto_istanza"), "oggetto_istanza", ["copia_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_index(b.f("ix_routine_passo_copia_id"), ["copia_id"], unique=False)
            b.create_check_constraint(b.f("ck_routine_passo_sua_copia"), "sua_copia OR copia_id IS NULL")


def _richieste_di_prima(conn) -> None:
    """Le richieste sulle routine tornano senza la chiave che la revisione di prima non conosce."""
    for tid, c in conn.execute(sa.select(tickets.c.id, tickets.c.contenuto).where(tickets.c.decisione_tipo == "routine")).all():
        if any("copia_id" in p for p in (c or {}).get("passi", [])):
            nuovo = {**c, "passi": [{k: v for k, v in p.items() if k != "copia_id"} for p in c["passi"]]}
            conn.execute(sa.update(tickets).where(tickets.c.id == tid).values(contenuto=nuovo))


def downgrade() -> None:
    conn = op.get_bind()
    _richieste_di_prima(conn)
    conn.execute(sa.delete(concessione).where(concessione.c.vale_se.is_not(None), concessione.c.fonte_id.in_(
        sa.select(voce.c.id).where(voce.c.tipo == "status"))))
    if _ha(conn, PASSO, "sua_copia"):
        with _Ricostruita(conn, PASSO) as b:
            b.drop_constraint(b.f("ck_routine_passo_sua_copia"), type_="check")
            b.drop_index(b.f("ix_routine_passo_copia_id"))
            b.drop_constraint(b.f("fk_routine_passo_copia_id_oggetto_istanza"), type_="foreignkey")
            b.drop_column("sua_copia")
            b.drop_column("copia_id")
    if NUOVA in sa.inspect(conn).get_table_names():
        op.drop_table(NUOVA)
