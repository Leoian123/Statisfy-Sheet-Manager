"""Le fonti del mondo e il ramo proposto (D515, blocco 2: P-5 e P-7 dello studio dei preset).

Revisione 0127 (precedente: 0126).
- **Espandi** `concessione`: chi concede può essere anche un possedimento (`possedimento_id`: chi ci vive o ci si
  trova) e un rango di un'organizzazione (`rango_id`: chi lo tiene); il CHECK `fonte` conta i sei. Sparito il
  possedimento o il rango, spariscono le sue concessioni. Il CHECK `vale_se` ammette anche `vive` e `si_trova` (un
  luogo si detiene vivendoci o trovandocisi: lo dice la concessione).
- **Espandi** `tickets`: il CHECK `decisione_tipo` conta anche `ramo` (il ramo d'abilità proposto per una fonte).
Nessuna conversione: prima nessun luogo né rango concedeva.

Idempotente: con le colonne già presenti non fa nulla. All'indietro le concessioni dei possedimenti e dei ranghi si
tolgono (le abilità che davano restano ai personaggi come loro), `vive` e `si_trova` si svuotano, le richieste di
ramo diventano richieste di contenuto.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0127'
down_revision = '0126'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "concessione"
FONTE_PRIMA = ("(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) "
               "+ (innesco_id IS NOT NULL) = 1")
FONTE_DOPO = ("(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) "
              "+ (innesco_id IS NOT NULL) + (possedimento_id IS NOT NULL) + (rango_id IS NOT NULL) = 1")
VALE_SE_PRIMA = ("indossato", "posseduto")
VALE_SE_DOPO = VALE_SE_PRIMA + ("vive", "si_trova")
TIPI_PRIMA = ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo',
              'class_up', 'incantesimo', 'missione', 'evento', 'routine')
TIPI_DOPO = TIPI_PRIMA + ('ramo',)
COLONNE = (("possedimento_id", "possedimento"), ("rango_id", "rango"))

md = sa.MetaData()
concessione = sa.Table(TAB, md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("possedimento_id", sa.Integer), sa.Column("rango_id", sa.Integer),
                       sa.Column("vale_se", sa.String))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("concessione_id", sa.Integer))
insight = sa.Table("insight", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("concessione_id", sa.Integer))
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("kind", sa.String),
                   sa.Column("decisione_tipo", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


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


def _tipi(conn, tipi) -> None:
    if sa.inspect(conn).has_table("tickets"):
        with _Ricostruita(conn, "tickets") as b:
            b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                      "decisione_tipo IS NULL OR " + _in("decisione_tipo", tipi))


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or "rango_id" in _colonne(conn, TAB):
        return
    with _Ricostruita(conn, TAB) as b:
        for col, dest in COLONNE:
            b.add_column(sa.Column(col, sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_concessione_{col}_{dest}"), dest, [col], ["id"], ondelete="CASCADE")
            b.create_index(b.f(f"ix_concessione_{col}"), [col], unique=False)
        b.drop_constraint(b.f("ck_concessione_fonte"), type_="check")
        b.create_check_constraint(b.f("ck_concessione_fonte"), FONTE_DOPO)
        b.drop_constraint(b.f("ck_concessione_vale_se"), type_="check")
        b.create_check_constraint(b.f("ck_concessione_vale_se"), "vale_se IS NULL OR " + _in("vale_se", VALE_SE_DOPO))
    _tipi(conn, TIPI_DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or "rango_id" not in _colonne(conn, TAB):
        return
    if sa.inspect(conn).has_table("tickets"):
        n = conn.execute(sa.update(tickets).where(tickets.c.decisione_tipo == "ramo")
                         .values(kind="contenuto", decisione_tipo=None)).rowcount
        if n:
            log.warning("D515 (0127): %s richieste di ramo diventano richieste di contenuto.", n)
        _tipi(conn, TIPI_PRIMA)
    via = sa.select(concessione.c.id).where(sa.or_(concessione.c.possedimento_id.is_not(None),
                                                   concessione.c.rango_id.is_not(None)))
    n = conn.scalar(sa.select(sa.func.count()).select_from(via.subquery())) or 0
    if n:
        tenute = conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(via))
                              .values(concessione_id=None)).rowcount
        log.warning("D515 (0127): %s concessioni di possedimenti e ranghi si perdono; %s abilità che davano restano "
                    "ai personaggi come loro.", n, tenute)
        conn.execute(sa.update(insight).where(insight.c.concessione_id.in_(via)).values(concessione_id=None))
        conn.execute(sa.delete(consegna).where(consegna.c.concessione_id.in_(via)))
        conn.execute(sa.delete(concessione).where(sa.or_(concessione.c.possedimento_id.is_not(None),
                                                         concessione.c.rango_id.is_not(None))))
    conn.execute(sa.update(concessione).where(concessione.c.vale_se.in_(("vive", "si_trova"))).values(vale_se=None))
    with _Ricostruita(conn, TAB) as b:
        b.drop_constraint(b.f("ck_concessione_vale_se"), type_="check")
        b.create_check_constraint(b.f("ck_concessione_vale_se"), "vale_se IS NULL OR " + _in("vale_se", VALE_SE_PRIMA))
        b.drop_constraint(b.f("ck_concessione_fonte"), type_="check")
        b.create_check_constraint(b.f("ck_concessione_fonte"), FONTE_PRIMA)
        for col, dest in reversed(COLONNE):
            b.drop_index(b.f(f"ix_concessione_{col}"))
            b.drop_constraint(b.f(f"fk_concessione_{col}_{dest}"), type_="foreignkey")
            b.drop_column(col)
