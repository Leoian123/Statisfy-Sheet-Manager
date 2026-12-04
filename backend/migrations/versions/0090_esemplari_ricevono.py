"""Gli eventi concedono anche agli esemplari (D386, il calendario passo 5): l'esemplare di una creatura come terzo
portatore di ciò che una concessione ricorda.

Revisione 0090 (precedente: 0089).
- **Espandi** `consegna` e `insight`: il portatore può essere anche un esemplare (`creatura_id`, come `pg_abilita` e
  `status_istanza` da D346); il CHECK `portatore` conta i tre, e una consegna è una per concessione e esemplare.
  Sparito l'esemplare, spariscono le sue righe.
Nessuna conversione: prima nessun esemplare riceveva concessioni.

Idempotente: con le colonne già presenti non fa nulla. All'indietro le righe degli esemplari si tolgono (il
programma di prima non sa leggerle); gli insight già applicati restano nelle istanze dell'esemplare.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0090'
down_revision = '0089'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PRIMA = "(pg_id IS NULL) <> (npc_id IS NULL)"
DOPO = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"
TABELLE = ("consegna", "insight")
md = sa.MetaData()
righe = {t: sa.Table(t, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("creatura_id", sa.Integer))
         for t in TABELLE}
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
    for t in TABELLE:
        if not sa.inspect(conn).has_table(t) or "creatura_id" in _colonne(conn, t):
            continue
        with _Ricostruita(conn, t) as b:
            b.add_column(sa.Column("creatura_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_{t}_creatura_id_creatura_istanza"), "creatura_istanza", ["creatura_id"],
                                 ["id"], ondelete="CASCADE")
            b.create_index(b.f(f"ix_{t}_creatura_id"), ["creatura_id"], unique=False)
            if t == "consegna":
                b.create_unique_constraint(b.f("uq_consegna_concessione_id_creatura_id"), ["concessione_id", "creatura_id"])
            b.drop_constraint(b.f(f"ck_{t}_portatore"), type_="check")
            b.create_check_constraint(b.f(f"ck_{t}_portatore"), DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    for t in reversed(TABELLE):
        if not sa.inspect(conn).has_table(t) or "creatura_id" not in _colonne(conn, t):
            continue
        n = conn.execute(sa.delete(righe[t]).where(righe[t].c.creatura_id.is_not(None))).rowcount
        if n:
            log.warning("D386 (0090): %s righe di %s degli esemplari si perdono.", n, t)
        with _Ricostruita(conn, t) as b:
            b.drop_constraint(b.f(f"ck_{t}_portatore"), type_="check")
            b.create_check_constraint(b.f(f"ck_{t}_portatore"), PRIMA)
            if t == "consegna":
                b.drop_constraint(b.f("uq_consegna_concessione_id_creatura_id"), type_="unique")
            b.drop_index(b.f(f"ix_{t}_creatura_id"))
            b.drop_constraint(b.f(f"fk_{t}_creatura_id_creatura_istanza"), type_="foreignkey")
            b.drop_column("creatura_id")
