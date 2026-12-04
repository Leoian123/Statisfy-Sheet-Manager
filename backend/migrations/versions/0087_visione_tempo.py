"""La visione dei fatti nel tempo (D382, il calendario passo 2): inneschi, seggi, vassallaggi, storie e posizioni.

Revisione 0087 (precedente: 0086).
- **Espandi** `visione`: il dato può essere anche un innesco (`di_innesco_id`), un seggio (`di_seggio_id`: il suo
  mandato), un vassallaggio (`di_vassallaggio_id`), un evento della storia dei regni (`di_evento_id`), un evento della
  reputazione (`di_reputazione_evento_id`) o una posizione di un possedimento (`di_posizione_id`); il CHECK `dato`
  conta i sedici. Ognuno con la sua FK (sparito il dato, spariscono le sue visioni).
Nessuna conversione: prima nessuno li vedeva tranne il Master.

Idempotente: con le colonne nuove già presenti non fa nulla. All'indietro le visioni su questi dati si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0087'
down_revision = '0086'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "visione"
DATO_PRIMA = ("(di_pg_id IS NOT NULL) + (di_npc_id IS NOT NULL) + (di_creatura_id IS NOT NULL) "
              "+ (di_status_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) "
              "+ (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) "
              "+ (di_relazione_id IS NOT NULL) = 1")
# colonna -> tabella del dato
NUOVI = {"di_innesco_id": "innesco", "di_seggio_id": "seggio", "di_vassallaggio_id": "vassallaggio",
         "di_evento_id": "regno_evento", "di_reputazione_evento_id": "reputazione_evento",
         "di_posizione_id": "possedimento_posizione"}
DATO = DATO_PRIMA[:-4] + "".join(f" + ({c} IS NOT NULL)" for c in NUOVI) + " = 1"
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
    if not sa.inspect(conn).has_table(TAB) or "di_innesco_id" in _colonne(conn, TAB):
        return
    with _Ricostruita(conn, TAB) as b:
        for col, tab in NUOVI.items():
            b.add_column(sa.Column(col, sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_visione_{col}_{tab}"), tab, [col], ["id"], ondelete="CASCADE")
        b.drop_constraint(b.f("ck_visione_dato"), type_="check")
        b.create_check_constraint(b.f("ck_visione_dato"), DATO)
    for col in NUOVI:
        op.create_index(op.f(f"ix_visione_{col}"), TAB, [col], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or "di_innesco_id" not in _colonne(conn, TAB):
        return
    v = sa.Table(TAB, sa.MetaData(), autoload_with=conn)
    tolte = conn.execute(sa.delete(v).where(sa.or_(*(v.c[c].is_not(None) for c in NUOVI)))).rowcount
    if tolte:
        log.warning("D382 (0087): %s visioni sui fatti nel tempo tolte (il programma di prima non le conosce).", tolte)
    for col in NUOVI:
        op.drop_index(op.f(f"ix_visione_{col}"), table_name=TAB)
    with _Ricostruita(conn, TAB) as b:
        b.drop_constraint(b.f("ck_visione_dato"), type_="check")
        for col, tab in NUOVI.items():
            b.drop_constraint(b.f(f"fk_visione_{col}_{tab}"), type_="foreignkey")
            b.drop_column(col)
        b.create_check_constraint(b.f("ck_visione_dato"), DATO_PRIMA)
