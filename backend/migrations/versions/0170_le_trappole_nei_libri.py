"""Le trappole nei libri, e chi cade durante una routine (D703, D703-T).

Revisione 0170 (precedente: 0169).
- `concessione`: il CHECK `vale_se` conta anche `studiato`; `se_abilita_id`, `se_grado_da` e `se_grado_sotto`, la condizione
  sul grado di chi riceve.
- `routine_esito`: `caduto`, e quale status e quale oggetto c'erano (`caduto_status_id`, `caduto_oggetto_id`).
Nessuna conversione: prima nessuna concessione aveva una condizione e nessun esito una caduta.

Idempotente: ciò che c'è già non si tocca. All'indietro le colonne si tolgono, con le concessioni che valevano solo per chi
studia l'oggetto o a un certo grado: senza la loro condizione varrebbero per tutti.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0170'
down_revision = '0169'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

VALE_PRIMA = ("indossato", "posseduto", "vive", "si_trova")
VALE_DOPO = VALE_PRIMA + ("studiato",)
CK_VALE, CK_SE, CK_VALORI = "ck_concessione_vale_se", "ck_concessione_se_grado", "ck_concessione_se_grado_valori"
FK_SE, IX_SE = "fk_concessione_se_abilita_id_abilita", "ix_concessione_se_abilita_id"
CK_CADUTO = "ck_routine_esito_caduto"
CADUTO = (("caduto_status_id", "status", "fk_routine_esito_caduto_status_id_status"),
          ("caduto_oggetto_id", "oggetto", "fk_routine_esito_caduto_oggetto_id_oggetto"))

md = sa.MetaData()
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("vale_se", sa.String),
                       sa.Column("se_abilita_id", sa.Integer))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))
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


def _ha(conn, tabella: str, colonna: str) -> bool:
    return colonna in {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _vale(b, valori) -> None:
    b.drop_constraint(b.f(CK_VALE), type_="check")
    b.create_check_constraint(b.f(CK_VALE), f"vale_se IS NULL OR vale_se IN ({', '.join(repr(v) for v in valori)})")


def upgrade() -> None:
    conn = op.get_bind()
    if not _ha(conn, "concessione", "se_abilita_id"):
        with _Ricostruita(conn, "concessione") as b:
            _vale(b, VALE_DOPO)
            b.add_column(sa.Column("se_abilita_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("se_grado_da", sa.Integer(), nullable=True))
            b.add_column(sa.Column("se_grado_sotto", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(FK_SE), "abilita", ["se_abilita_id"], ["voce_id"])
            b.create_index(b.f(IX_SE), ["se_abilita_id"], unique=False)
            b.create_check_constraint(b.f(CK_SE), "(se_abilita_id IS NULL) = (se_grado_da IS NULL AND se_grado_sotto IS NULL)")
            b.create_check_constraint(b.f(CK_VALORI), "(se_grado_da IS NULL OR se_grado_da >= 1) AND (se_grado_sotto IS NULL OR "
                                      "se_grado_sotto >= 1) AND (se_grado_da IS NULL OR se_grado_sotto IS NULL OR "
                                      "se_grado_da < se_grado_sotto)")
    if not _ha(conn, "routine_esito", "caduto"):
        with _Ricostruita(conn, "routine_esito") as b:
            b.add_column(sa.Column("caduto", sa.Boolean(), nullable=False, server_default="0"))
            for colonna, tabella, fk in CADUTO:
                b.add_column(sa.Column(colonna, sa.Integer(), nullable=True))
                b.create_foreign_key(b.f(fk), tabella, [colonna], ["voce_id"])
                b.create_index(b.f(f"ix_routine_esito_{colonna}"), [colonna], unique=False)
            b.create_check_constraint(b.f(CK_CADUTO), "caduto OR (caduto_status_id IS NULL AND caduto_oggetto_id IS NULL)")


def downgrade() -> None:
    conn = op.get_bind()
    if _ha(conn, "routine_esito", "caduto"):
        with _Ricostruita(conn, "routine_esito") as b:
            b.drop_constraint(b.f(CK_CADUTO), type_="check")
            for colonna, _, fk in CADUTO:
                b.drop_index(b.f(f"ix_routine_esito_{colonna}"))
                b.drop_constraint(b.f(fk), type_="foreignkey")
                b.drop_column(colonna)
            b.drop_column("caduto")
    if _ha(conn, "concessione", "se_abilita_id"):
        via = sa.select(concessione.c.id).where(sa.or_(concessione.c.vale_se == "studiato",
                                                       concessione.c.se_abilita_id.is_not(None)))
        conn.execute(sa.delete(consegna).where(consegna.c.concessione_id.in_(via)))
        n = conn.execute(sa.delete(concessione).where(sa.or_(concessione.c.vale_se == "studiato",
                                                             concessione.c.se_abilita_id.is_not(None)))).rowcount
        if n:
            log.info("0170 all'indietro: tolte %d concessioni con le condizioni di D703.", n)
        with _Ricostruita(conn, "concessione") as b:
            _vale(b, VALE_PRIMA)
            b.drop_constraint(b.f(CK_SE), type_="check")
            b.drop_constraint(b.f(CK_VALORI), type_="check")
            b.drop_index(b.f(IX_SE))
            b.drop_constraint(b.f(FK_SE), type_="foreignkey")
            for colonna in ("se_abilita_id", "se_grado_da", "se_grado_sotto"):
                b.drop_column(colonna)
