"""Le sessioni del tavolo con l'ora di gioco, le porzioni di sessione, il diario datato (D389, il calendario passo 8;
C11, D380).

Revisione 0093 (precedente: 0092).
- **Nuova** `sessione_tavolo`: una riga per sessione del tavolo (`numero`, come `campaigns.session`) con l'ora di
  gioco a cui è cominciata (`ora_inizio`; None = non si sa, il Master la scrive).
- **Converti**: le sessioni già giocate (da 1 a `campaigns.session`) hanno una riga; quella in corso comincia
  all'ora di adesso della campagna, le altre senza ora (le corregge il Master).
- `porzione`: il terzo modo della finestra, **una sessione** (`sessione_numero`) o **l'ultima** (`sessione_ultima`);
  il vincolo della finestra dice i tre modi.
- `journal_entries.ora_gioco`: l'ora di gioco di una pagina del diario (None per le pagine di prima).

Idempotente. All'indietro: le porzioni di sessione si tolgono (non hanno una finestra degli altri due modi), poi le
colonne e la tabella.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0093'
down_revision = '0092'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "sessione_tavolo"
POR = "porzione"
DIA = "journal_entries"
PRIMA = ("(da_ora IS NOT NULL AND a_ora IS NOT NULL AND prima_s IS NULL AND dopo_s IS NULL AND a_ora >= da_ora) "
         "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NOT NULL AND dopo_s IS NOT NULL "
         "AND prima_s >= 0 AND dopo_s >= 0)")
DOPO = ("(da_ora IS NOT NULL AND a_ora IS NOT NULL AND prima_s IS NULL AND dopo_s IS NULL AND a_ora >= da_ora "
        "AND sessione_numero IS NULL AND sessione_ultima = 0) "
        "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NOT NULL AND dopo_s IS NOT NULL "
        "AND prima_s >= 0 AND dopo_s >= 0 AND sessione_numero IS NULL AND sessione_ultima = 0) "
        "OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NULL AND dopo_s IS NULL "
        "AND ((sessione_numero IS NOT NULL AND sessione_numero >= 1 AND sessione_ultima = 0) "
        "OR (sessione_numero IS NULL AND sessione_ultima = 1)))")

md = sa.MetaData()
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("session", sa.Integer),
                     sa.Column("ora_gioco", sa.Integer))
sessione_tavolo = sa.Table(TAB, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("numero", sa.Integer),
                           sa.Column("ora_inizio", sa.Integer))
porzione = sa.Table(POR, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("da_ora", sa.Integer),
                    sa.Column("prima_s", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0090."""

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
    insp = sa.inspect(conn)
    if not insp.has_table(TAB):
        op.create_table(
            TAB,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("numero", sa.Integer(), nullable=False),
            sa.Column("ora_inizio", sa.Integer(), nullable=True),
            sa.CheckConstraint("numero >= 1", name=op.f("ck_sessione_tavolo_numero")),
            sa.CheckConstraint("ora_inizio IS NULL OR ora_inizio >= 0", name=op.f("ck_sessione_tavolo_ora_inizio")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_sessione_tavolo")),
            sa.UniqueConstraint("numero", name=op.f("uq_sessione_tavolo_numero")),
            sqlite_autoincrement=True)
        if insp.has_table("campaigns"):
            c = conn.execute(sa.select(campaigns.c.session, campaigns.c.ora_gioco).order_by(campaigns.c.id)
                             .limit(1)).first()
            if c is not None:
                n = max(1, int(c.session or 1))
                conn.execute(sa.insert(sessione_tavolo), [
                    {"numero": i, "ora_inizio": int(c.ora_gioco or 0) if i == n else None} for i in range(1, n + 1)])
    if sa.inspect(conn).has_table(POR) and "sessione_numero" not in _colonne(conn, POR):
        with _Ricostruita(conn, POR) as b:
            b.add_column(sa.Column("sessione_numero", sa.Integer(), nullable=True))
            b.add_column(sa.Column("sessione_ultima", sa.Boolean(), nullable=False, server_default="0"))
            b.drop_constraint(b.f("ck_porzione_finestra"), type_="check")
            b.create_check_constraint(b.f("ck_porzione_finestra"), DOPO)
    if sa.inspect(conn).has_table(DIA) and "ora_gioco" not in _colonne(conn, DIA):
        op.add_column(DIA, sa.Column("ora_gioco", sa.Integer(), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table(DIA) and "ora_gioco" in _colonne(conn, DIA):
        with op.batch_alter_table(DIA) as b:
            b.drop_column("ora_gioco")
    if sa.inspect(conn).has_table(POR) and "sessione_numero" in _colonne(conn, POR):
        q = sa.delete(porzione).where(porzione.c.da_ora.is_(None), porzione.c.prima_s.is_(None))
        n = conn.execute(q).rowcount
        if n:
            log.warning("D389 (0093): %s porzioni di sessione si tolgono.", n)
        with _Ricostruita(conn, POR) as b:
            b.drop_constraint(b.f("ck_porzione_finestra"), type_="check")
            b.create_check_constraint(b.f("ck_porzione_finestra"), PRIMA)
            b.drop_column("sessione_ultima")
            b.drop_column("sessione_numero")
    if sa.inspect(conn).has_table(TAB):
        op.drop_table(TAB)
