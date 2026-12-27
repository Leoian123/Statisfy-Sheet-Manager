"""Smontare un oggetto e le versioni di una ricetta (D665, D671, D718).

Revisione 0180 (precedente: 0179).
- `pezzo_effetto`: il valore `smonta` di `cosa`.
- `conoscenza.base_id`: la base imparata smontando un oggetto.
- `progetto_versione`: di quanti passi una versione si sposta dalla ricetta originale, voce per voce.

Idempotente: ciò che c'è già non si tocca. All'indietro i pezzi che smontano restano senza effetto, le basi imparate si dimenticano,
e una versione resta un progetto che deriva da un altro: ciò che non è scritto in lui torna quello della ricetta di prima.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0180'
down_revision = '0179'
branch_labels = None
depends_on = None

md = sa.MetaData()
pezzo_effetto = sa.Table("pezzo_effetto", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("cosa", sa.String))
conoscenza = sa.Table("conoscenza", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("base_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))

EFFETTO, SA, VERSIONE = "pezzo_effetto", "conoscenza", "progetto_versione"
COSE = ('danno', 'durabilita', 'statistica', 'abilita', 'requisito', 'uso', 'alleggerisce', 'toglie')
VOCI = ('tempo', 'materiali', 'grado', 'requisiti', 'qualita')
DI_CHE = "(progetto_id IS NOT NULL) + (pezzo_id IS NOT NULL) + (materiale_id IS NOT NULL)"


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


def _in(valori) -> str:
    return ", ".join(repr(v) for v in valori)


def _controllo(tabella: str, nome: str) -> str:
    return next((c["sqltext"] for c in sa.inspect(op.get_bind()).get_check_constraints(tabella) if c["name"] == nome), "")


def _cose(valori) -> None:
    with _Ricostruita(op.get_bind(), EFFETTO) as b:
        b.drop_constraint(b.f("ck_pezzo_effetto_cosa"), type_="check")
        b.create_check_constraint(b.f("ck_pezzo_effetto_cosa"), f"cosa IN ({_in(valori)})")


def _ha_base(conn) -> bool:
    return "base_id" in {c["name"] for c in sa.inspect(conn).get_columns(SA)}


def upgrade() -> None:
    conn = op.get_bind()
    if "'smonta'" not in _controllo(EFFETTO, "ck_pezzo_effetto_cosa"):
        _cose((*COSE, "smonta"))
    if not _ha_base(conn):
        with _Ricostruita(conn, SA) as b:
            b.drop_constraint(b.f("ck_conoscenza_di_che"), type_="check")
            b.add_column(sa.Column("base_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_conoscenza_base_id_oggetto"), "oggetto", ["base_id"], ["voce_id"])
            b.create_index(b.f("ix_conoscenza_base_id"), ["base_id"], unique=False)
            b.create_unique_constraint(b.f("uq_conoscenza_portatore_id_base_id"), ["portatore_id", "base_id"])
            b.create_check_constraint(b.f("ck_conoscenza_di_che"), f"{DI_CHE} + (base_id IS NOT NULL) = 1")
    if not sa.inspect(conn).has_table(VERSIONE):
        op.create_table(
            VERSIONE,
            sa.Column("progetto_id", sa.Integer(), nullable=False),
            sa.Column("voce", sa.String(length=10), nullable=False),
            sa.Column("passi", sa.Integer(), nullable=False),
            sa.CheckConstraint(f"voce IN ({_in(VOCI)})", name=op.f("ck_progetto_versione_voce")),
            sa.CheckConstraint("passi <> 0", name=op.f("ck_progetto_versione_passi")),
            sa.ForeignKeyConstraint(["progetto_id"], ["progetto.voce_id"], name=op.f("fk_progetto_versione_progetto_id_progetto"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("progetto_id", "voce", name=op.f("pk_progetto_versione")))


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table(VERSIONE):
        op.drop_table(VERSIONE)
    if _ha_base(conn):
        conn.execute(sa.delete(conoscenza).where(conoscenza.c.base_id.is_not(None)))
        with _Ricostruita(conn, SA) as b:
            b.drop_constraint(b.f("ck_conoscenza_di_che"), type_="check")
            b.drop_constraint(b.f("uq_conoscenza_portatore_id_base_id"), type_="unique")
            b.drop_index(b.f("ix_conoscenza_base_id"))
            b.drop_constraint(b.f("fk_conoscenza_base_id_oggetto"), type_="foreignkey")
            b.drop_column("base_id")
            b.create_check_constraint(b.f("ck_conoscenza_di_che"), f"{DI_CHE} = 1")
    if "'smonta'" in _controllo(EFFETTO, "ck_pezzo_effetto_cosa"):
        conn.execute(sa.delete(pezzo_effetto).where(pezzo_effetto.c.cosa == "smonta"))
        _cose(COSE)
