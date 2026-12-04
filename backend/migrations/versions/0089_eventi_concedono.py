"""I cicli e gli eventi che concedono (D385, il calendario passo 5): un evento come fonte di concessioni.

Revisione 0089 (precedente: 0088).
- **Espandi** `concessione`: chi concede può essere anche un innesco (`innesco_id`, un evento: concede mentre dura,
  D385); il CHECK `fonte` conta i quattro. Sparito l'evento, spariscono le sue concessioni.
Nessuna conversione: prima nessun evento concedeva.

Idempotente: con la colonna già presente non fa nulla. All'indietro le concessioni degli eventi si tolgono; le abilità
che davano restano ai personaggi come loro (il programma di prima non sa toglierle).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0089'
down_revision = '0088'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "concessione"
FONTE_PRIMA = "(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) = 1"
FONTE_DOPO = ("(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) "
              "+ (innesco_id IS NOT NULL) = 1")
md = sa.MetaData()
concessione = sa.Table(TAB, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("innesco_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("concessione_id", sa.Integer))
insight = sa.Table("insight", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("concessione_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0083."""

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


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or "innesco_id" in _colonne(conn, TAB):
        return
    with _Ricostruita(conn, TAB) as b:
        b.add_column(sa.Column("innesco_id", sa.Integer(), nullable=True))
        b.create_foreign_key(b.f("fk_concessione_innesco_id_innesco"), "innesco", ["innesco_id"], ["id"],
                             ondelete="CASCADE")
        b.create_index(b.f("ix_concessione_innesco_id"), ["innesco_id"], unique=False)
        b.drop_constraint(b.f("ck_concessione_fonte"), type_="check")
        b.create_check_constraint(b.f("ck_concessione_fonte"), FONTE_DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or "innesco_id" not in _colonne(conn, TAB):
        return
    via = sa.select(concessione.c.id).where(concessione.c.innesco_id.is_not(None))
    n = conn.scalar(sa.select(sa.func.count()).select_from(via.subquery())) or 0
    if n:
        tenute = conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(via))
                              .values(concessione_id=None)).rowcount
        log.warning("D385 (0089): %s concessioni degli eventi si perdono; %s abilità che davano restano ai "
                    "personaggi come loro (il programma di prima non sa toglierle).", n, tenute)
        conn.execute(sa.update(insight).where(insight.c.concessione_id.in_(via)).values(concessione_id=None))
        conn.execute(sa.delete(consegna).where(consegna.c.concessione_id.in_(via)))
        conn.execute(sa.delete(concessione).where(concessione.c.innesco_id.is_not(None)))
    with _Ricostruita(conn, TAB) as b:
        b.drop_constraint(b.f("ck_concessione_fonte"), type_="check")
        b.create_check_constraint(b.f("ck_concessione_fonte"), FONTE_PRIMA)
        b.drop_index(b.f("ix_concessione_innesco_id"))
        b.drop_constraint(b.f("fk_concessione_innesco_id_innesco"), type_="foreignkey")
        b.drop_column("innesco_id")
