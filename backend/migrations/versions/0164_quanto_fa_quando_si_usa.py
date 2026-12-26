"""Un pezzo può dire quanto fa l'oggetto quando lo si usa (D694).

Revisione 0164 (precedente: 0163).
- **Espandi** `pezzo_effetto`: il CHECK `cosa` conta anche `uso`.
Nessuna conversione: prima nessun pezzo lo diceva.

Idempotente: se il CHECK conta già il valore nuovo non fa nulla. All'indietro gli effetti di questo tipo si tolgono, e il
pezzo resta senza.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""

import logging

from alembic import op
import sqlalchemy as sa


revision = '0164'
down_revision = '0163'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

COSE_PRIMA = ('danno', 'durabilita', 'statistica', 'abilita', 'requisito')
COSE_DOPO = COSE_PRIMA + ('uso',)
CK = "ck_pezzo_effetto_cosa"

md = sa.MetaData()
pezzo_effetto = sa.Table("pezzo_effetto", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("cosa", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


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


def _ha_il_nuovo(conn) -> bool:
    return any(ck.get("name") == CK and "'uso'" in (ck.get("sqltext") or "")
               for ck in sa.inspect(conn).get_check_constraints("pezzo_effetto"))


def _cose(conn, cose) -> None:
    with _Ricostruita(conn, "pezzo_effetto") as b:
        b.drop_constraint(b.f(CK), type_="check")
        b.create_check_constraint(b.f(CK), f"cosa IN ({', '.join(repr(v) for v in cose)})")


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("pezzo_effetto") or _ha_il_nuovo(conn):
        return
    _cose(conn, COSE_DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("pezzo_effetto"):
        return
    n = conn.execute(sa.delete(pezzo_effetto).where(pezzo_effetto.c.cosa == "uso")).rowcount
    if n:
        log.info("0164 all'indietro: tolti %d effetti d'uso dai pezzi.", n)
    _cose(conn, COSE_PRIMA)
