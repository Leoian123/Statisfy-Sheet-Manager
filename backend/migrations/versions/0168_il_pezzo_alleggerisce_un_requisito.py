"""Un pezzo può togliere una parte di un requisito (D700).

Revisione 0168 (precedente: 0167).
- **Espandi** `pezzo_effetto`: il CHECK `cosa` conta anche `alleggerisce`, che ha una statistica e un valore sotto 100.
Nessuna conversione: prima nessun pezzo lo diceva.

Idempotente: se il CHECK conta già il valore nuovo non fa nulla. All'indietro gli effetti di questo tipo si tolgono, e il
pezzo resta senza.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""

import logging

from alembic import op
import sqlalchemy as sa


revision = '0168'
down_revision = '0167'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

COSE = ('danno', 'durabilita', 'statistica', 'abilita', 'requisito', 'uso')
NUOVA = 'alleggerisce'
CON_STATISTICA = ('statistica', 'requisito')
CK = "ck_pezzo_effetto_"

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
    return any(ck.get("name") == f"{CK}cosa" and f"'{NUOVA}'" in (ck.get("sqltext") or "")
               for ck in sa.inspect(conn).get_check_constraints("pezzo_effetto"))


def _elenco(valori) -> str:
    return ", ".join(repr(v) for v in valori)


def _regole(b, cose, con_statistica) -> None:
    b.drop_constraint(b.f(f"{CK}cosa"), type_="check")
    b.create_check_constraint(b.f(f"{CK}cosa"), f"cosa IN ({_elenco(cose)})")
    b.drop_constraint(b.f(f"{CK}statistica"), type_="check")
    b.create_check_constraint(b.f(f"{CK}statistica"), f"(cosa IN ({_elenco(con_statistica)})) = (statistica_id IS NOT NULL)")


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("pezzo_effetto") or _ha_il_nuovo(conn):
        return
    with _Ricostruita(conn, "pezzo_effetto") as b:
        _regole(b, (*COSE, NUOVA), (*CON_STATISTICA, NUOVA))
        b.create_check_constraint(b.f(f"{CK}{NUOVA}"), f"cosa <> '{NUOVA}' OR (valore IS NOT NULL AND valore < 100)")


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("pezzo_effetto") or not _ha_il_nuovo(conn):
        return
    n = conn.execute(sa.delete(pezzo_effetto).where(pezzo_effetto.c.cosa == NUOVA)).rowcount
    if n:
        log.info("0168 all'indietro: tolte %d parti di requisito dai pezzi.", n)
    with _Ricostruita(conn, "pezzo_effetto") as b:
        b.drop_constraint(b.f(f"{CK}{NUOVA}"), type_="check")
        _regole(b, COSE, CON_STATISTICA)
