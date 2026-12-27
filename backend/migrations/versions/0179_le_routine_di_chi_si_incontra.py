"""Le routine di chi si incontra, e lo status che mostra qualcosa a chi l'ha messo (D717).

Revisione 0179 (precedente: 0178).
- «routine» è un campo della visione di un portatore: si percepisce, si cela, si rivela, si ricorda. Cambiano gli elenchi chiusi
  che lo ammettono (`abilita_dato.campo_visione`, `visione.campo`, `ricordo.campo`).
- `ricordo.fonte`: anche `status`, ciò che si ricorda di qualcuno perché lo mostrava uno status che gli si era messo.
- `status_mostra`: che cosa uno status fa vedere, di chi lo porta, a chi glielo ha messo.

Idempotente: ciò che c'è già non si tocca. All'indietro si perdono le righe su quel campo (percepite, rivelate, ricordate) e ciò
che gli status mostrano.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0179'
down_revision = '0178'
branch_labels = None
depends_on = None

NUOVA = "status_mostra"
CAMPI = "'', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame', 'routine'"
# (tabella, colonna, l'ultimo valore di prima, quello nuovo)
DOVE = (("abilita_dato", "campo_visione", "legame", "routine"), ("visione", "campo", "legame", "routine"),
        ("ricordo", "campo", "legame", "routine"), ("ricordo", "fonte", "archivio", "status"))
regola = sa.table("regola", sa.column("chiave", sa.String))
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


def _campi(conn, *, con: bool) -> None:
    """Riscrive gli elenchi chiusi con il valore nuovo, o senza."""
    for tabella, colonna, ultimo, nuovo in DOVE:
        senza, coi = f"'{ultimo}'", f"'{ultimo}', '{nuovo}'"
        nome = f"ck_{tabella}_{colonna}"
        testo = next(c["sqltext"] for c in sa.inspect(conn).get_check_constraints(tabella) if c["name"] == nome)
        if (coi in testo) == con:
            continue
        with _Ricostruita(conn, tabella) as b:
            b.drop_constraint(b.f(nome), type_="check")
            b.create_check_constraint(b.f(nome), testo.replace(senza, coi) if con else testo.replace(coi, senza))


def upgrade() -> None:
    conn = op.get_bind()
    _campi(conn, con=True)
    if not sa.inspect(conn).has_table(NUOVA):
        op.create_table(NUOVA,
            sa.Column('status_id', sa.Integer(), nullable=False),
            sa.Column('campo', sa.String(length=16), nullable=False),
            sa.Column('grado', sa.Integer(), nullable=False),
            sa.CheckConstraint(f"campo IN ({CAMPI})", name=op.f('ck_status_mostra_campo')),
            sa.CheckConstraint('grado >= 1 AND grado <= 4', name=op.f('ck_status_mostra_grado')),
            sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_status_mostra_status_id_status'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('status_id', 'campo', name=op.f('pk_status_mostra')))


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table(NUOVA):
        op.drop_table(NUOVA)
    for tabella, colonna, _, nuovo in DOVE:
        t = sa.table(tabella, sa.column(colonna, sa.String))
        conn.execute(sa.delete(t).where(t.c[colonna] == nuovo))
    conn.execute(sa.delete(regola).where(regola.c.chiave == "visione_partenza_routine"))
    _campi(conn, con=False)
