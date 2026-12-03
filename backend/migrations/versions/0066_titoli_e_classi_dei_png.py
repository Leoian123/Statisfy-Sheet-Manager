"""Anche un PNG può avere titoli e classi (D282; scelte tecniche 3937–3949).

Revisione 0066 (precedente: 0065). Come per talenti e devozione (D137, D143), le righe di possesso di un titolo
(`pg_titolo`) e di una classe (`pg_classe`) hanno il portatore PG **oppure** PNG: `pg_id` diventa facoltativo, nasce
`npc_id` (tolto il PNG, le sue righe se ne vanno con lui), esattamente uno dei due (vincolo `portatore`), una volta per
coppia (`uq_…_npc_id_…`). **Il titolo unico resta unico fra PG e PNG insieme**: `UNIQUE(unico_blocco)` è sulla stessa
tabella e non cambia.

Idempotente: ogni tabella si ricostruisce solo se non ha ancora `npc_id`, tenendo il contatore degli id
(AUTOINCREMENT). Nessun dato da convertire: le righe che ci sono sono di un PG.

Tornando indietro (`downgrade`) si perdono, con il registro, i titoli e le classi dei PNG: la 0065 non sa tenerli
(ciò che concedevano e che era stato consegnato resta, come per ogni fonte tolta, D80).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0066'
down_revision = '0065'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PORTATORE = "(pg_id IS NULL) <> (npc_id IS NULL)"
# tabella -> la colonna della voce posseduta
TABELLE = {"pg_titolo": "titolo_id", "pg_classe": "classe_id"}
NOMI = {"pg_titolo": "titoli", "pg_classe": "classi"}

sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _colonne(conn, tabella: str) -> set[str] | None:
    ins = sa.inspect(conn)
    if tabella not in set(ins.get_table_names()):
        return None
    return {c["name"] for c in ins.get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0061 e la 0063."""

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
    for tab, voce in TABELLE.items():
        cols = _colonne(conn, tab)
        if cols is None or "npc_id" in cols:
            continue
        with _Ricostruita(conn, tab) as b:
            b.alter_column("pg_id", existing_type=sa.Integer(), nullable=True)
            b.add_column(sa.Column("npc_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_{tab}_npc_id_npcs"), "npcs", ["npc_id"], ["id"], ondelete="CASCADE")
            b.create_index(b.f(f"ix_{tab}_npc_id"), ["npc_id"], unique=False)
            b.create_unique_constraint(b.f(f"uq_{tab}_npc_id_{voce}"), ["npc_id", voce])
            b.create_check_constraint(b.f(f"ck_{tab}_portatore"), PORTATORE)


def downgrade() -> None:
    conn = op.get_bind()
    for tab, voce in TABELLE.items():
        cols = _colonne(conn, tab)
        if cols is None or "npc_id" not in cols:
            continue
        t = sa.Table(tab, sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True), sa.Column("npc_id", sa.Integer))
        n = conn.execute(sa.delete(t).where(t.c.npc_id.is_not(None))).rowcount
        if n:
            log.warning("D282: %s %s dei PNG si perdono (la 0065 non sa tenerli).", n, NOMI[tab])
        with _Ricostruita(conn, tab) as b:
            b.drop_constraint(b.f(f"ck_{tab}_portatore"), type_="check")
            b.drop_constraint(b.f(f"uq_{tab}_npc_id_{voce}"), type_="unique")
            b.drop_index(b.f(f"ix_{tab}_npc_id"))
            b.drop_constraint(b.f(f"fk_{tab}_npc_id_npcs"), type_="foreignkey")
            b.drop_column("npc_id")
            b.alter_column("pg_id", existing_type=sa.Integer(), nullable=False)
