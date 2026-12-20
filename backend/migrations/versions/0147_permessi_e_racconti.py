"""I permessi con un periodo, i racconti e gli archivi (D591, D592, D593).

Revisione 0147 (precedente: 0146).
- **`visione`**: una riga è un permesso del Master, con `dal` e `al` (secondi dell'orologio). Quelle di prima valgono da
  sempre (`dal` 0) e finché il Master non le toglie. La `chiave` è unica con `dal`, e non dice più la fonte.
- **Contrai** `visione`: via `fonte` e `da_portatore_id`. Ciò che si sa da un altro è un ricordo (D591): le righe
  «saperlo da un altro» si tolgono, e si ricreano raccontando (D59).
- **`ricordo`**: può essere di un'organizzazione (`regno_id`, il suo archivio); `saputo`, `da_regno_id` e `origine_id`
  dicono quando si è saputa una cosa, in quale archivio e da quale ricordo viene; la fonte «archivio». Un ricordo
  «saputo da un altro» di prima è stato saputo quando è nato.

Idempotente: una tabella che ha già le colonne nuove non si tocca. All'indietro ogni permesso finito si toglie, e così le
voci degli archivi e i ricordi letti lì.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0147'
down_revision = '0146'
branch_labels = None
depends_on = None

FONTI = ("scontro", "gesto", "master", "altri")
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
visione = sa.table("visione", sa.column("id", sa.Integer), sa.column("chiave", sa.String), sa.column("fonte", sa.String),
                   sa.column("al", sa.Integer))
ricordo = sa.table("ricordo", sa.column("fonte", sa.String), sa.column("ora", sa.Integer), sa.column("saputo", sa.Integer),
                   sa.column("regno_id", sa.Integer))


def _in(colonna: str, valori) -> str:
    return f"{colonna} IN ({', '.join(repr(v) for v in valori)})"


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0146."""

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


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if "fonte" in _colonne(conn, "visione"):
        conn.execute(visione.delete().where(visione.c.fonte != "master"))
        with _Ricostruita(conn, "visione") as b:
            b.add_column(sa.Column("dal", sa.Integer(), server_default="0", nullable=False))
            b.add_column(sa.Column("al", sa.Integer(), nullable=True))
            b.drop_constraint(b.f("uq_visione_chiave"), type_="unique")
            b.create_unique_constraint(b.f("uq_visione_chiave_dal"), ["chiave", "dal"])
            b.drop_constraint(b.f("ck_visione_fonte"), type_="check")
            b.create_check_constraint(b.f("ck_visione_periodo"), "dal >= 0 AND (al IS NULL OR al > dal)")
            b.drop_constraint(b.f("fk_visione_da_portatore_id_portatore"), type_="foreignkey")
            b.drop_index(b.f("ix_visione_da_portatore_id"))
            b.drop_column("da_portatore_id")
            b.drop_column("fonte")
        for i, k in conn.execute(sa.select(visione.c.id, visione.c.chiave)).all():
            conn.execute(sa.update(visione).where(visione.c.id == i).values(chiave=k.removesuffix("|master")))
    if "saputo" not in _colonne(conn, "ricordo"):
        with _Ricostruita(conn, "ricordo") as b:
            b.alter_column("portatore_id", existing_type=sa.Integer(), nullable=True)
            b.add_column(sa.Column("regno_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("saputo", sa.Integer(), nullable=True))
            b.add_column(sa.Column("da_regno_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("origine_id", sa.Integer(), nullable=True))
            for c, dove, via in (("regno_id", "regno.voce_id", "CASCADE"), ("da_regno_id", "regno.voce_id", "SET NULL"),
                                 ("origine_id", "ricordo.id", "SET NULL")):
                t, col = dove.split(".")
                b.create_index(b.f(f"ix_ricordo_{c}"), [c], unique=False)
                b.create_foreign_key(b.f(f"fk_ricordo_{c}_{t}"), t, [c], [col], ondelete=via)
            b.drop_constraint(b.f("ck_ricordo_fonte"), type_="check")
            b.create_check_constraint(b.f("ck_ricordo_fonte"), _in("fonte", (*FONTI, "archivio")))
            b.create_check_constraint(b.f("ck_ricordo_chi"), "(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) = 1")
        conn.execute(sa.update(ricordo).where(ricordo.c.fonte == "altri").values(saputo=ricordo.c.ora))
        with _Ricostruita(conn, "ricordo") as b:
            b.create_check_constraint(b.f("ck_ricordo_saputo"), "fonte NOT IN ('altri', 'archivio') OR saputo IS NOT NULL")


def downgrade() -> None:
    conn = op.get_bind()
    if "saputo" in _colonne(conn, "ricordo"):
        conn.execute(ricordo.delete().where(sa.or_(ricordo.c.regno_id.is_not(None), ricordo.c.fonte == "archivio")))
        with _Ricostruita(conn, "ricordo") as b:
            b.drop_constraint(b.f("ck_ricordo_saputo"), type_="check")
            b.drop_constraint(b.f("ck_ricordo_chi"), type_="check")
            b.drop_constraint(b.f("ck_ricordo_fonte"), type_="check")
            b.create_check_constraint(b.f("ck_ricordo_fonte"), _in("fonte", FONTI))
            for c, t in (("regno_id", "regno"), ("da_regno_id", "regno"), ("origine_id", "ricordo")):
                b.drop_constraint(b.f(f"fk_ricordo_{c}_{t}"), type_="foreignkey")
                b.drop_index(b.f(f"ix_ricordo_{c}"))
                b.drop_column(c)
            b.drop_column("saputo")
            b.alter_column("portatore_id", existing_type=sa.Integer(), nullable=False)
    if "fonte" not in _colonne(conn, "visione"):
        conn.execute(visione.delete().where(visione.c.al.is_not(None)))
        with _Ricostruita(conn, "visione") as b:
            b.add_column(sa.Column("fonte", sa.String(length=10), server_default="master", nullable=False))
            b.add_column(sa.Column("da_portatore_id", sa.Integer(), nullable=True))
            b.create_index(b.f("ix_visione_da_portatore_id"), ["da_portatore_id"], unique=False)
            b.create_foreign_key(b.f("fk_visione_da_portatore_id_portatore"), "portatore", ["da_portatore_id"], ["id"],
                                 ondelete="SET NULL")
            b.drop_constraint(b.f("ck_visione_periodo"), type_="check")
            b.create_check_constraint(b.f("ck_visione_fonte"), _in("fonte", ("master", "altri")))
            b.drop_constraint(b.f("uq_visione_chiave_dal"), type_="unique")
            b.create_unique_constraint(b.f("uq_visione_chiave"), ["chiave"])
            b.drop_column("dal")
            b.drop_column("al")
        with _Ricostruita(conn, "visione") as b:
            b.alter_column("fonte", existing_type=sa.String(length=10), server_default=None, nullable=False)
        for i, k in conn.execute(sa.select(visione.c.id, visione.c.chiave)).all():
            conn.execute(sa.update(visione).where(visione.c.id == i).values(chiave=f"{k}|master"))
