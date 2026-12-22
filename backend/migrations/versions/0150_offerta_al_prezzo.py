"""L'offerta al prezzo e le righe del prezzo di uno scambio (D619, D619-T): tappa 3 del motore economico (D613).

Revisione 0150 (precedente: 0149). Solo aggiunte:
- **`offerta`**: `al_prezzo`, `possedimento_id` (il luogo scritto dal Master), `ritocco_tipo`, `ritocco_valore`,
  `ritocco_motivo` (il ritocco del Master, tutti e tre o nessuno), `prezzo_visto`, `resto_mancante_accettato`.
- **`scambio`**: `offerta_id`, `agisce_portatore_id`, `controparte_portatore_id`, `prezzo`, `scarto`.
- **`scambio_riga`**: le righe del prezzo di uno scambio eseguito, con il `passo` da un elenco chiuso.

Le offerte e gli scambi che ci sono già restano come sono: non al prezzo, senza luogo e senza righe.

Idempotente: una tabella che ha già la colonna non si tocca. All'indietro le colonne e la tabella si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0150'
down_revision = '0149'
branch_labels = None
depends_on = None

TIPI = ("imposta", "somma", "aumenta", "tetto")
PASSI = ("valore", "mercato", "scarto", "pagamento")
CK_TIPO = "ritocco_tipo IS NULL OR ritocco_tipo IN (" + ", ".join(repr(t) for t in TIPI) + ")"
CK_RITOCCO = ("(ritocco_tipo IS NULL) = (ritocco_valore IS NULL) "
              "AND (ritocco_tipo IS NULL) = (ritocco_motivo IS NULL)")
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0148."""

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
    if "al_prezzo" not in _colonne(conn, "offerta"):
        with _Ricostruita(conn, "offerta") as b:
            b.add_column(sa.Column("al_prezzo", sa.Boolean(), nullable=False, server_default="0"))
            b.add_column(sa.Column("possedimento_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("ritocco_tipo", sa.String(length=8), nullable=True))
            b.add_column(sa.Column("ritocco_valore", sa.Float(), nullable=True))
            b.add_column(sa.Column("ritocco_motivo", sa.String(length=200), nullable=True))
            b.add_column(sa.Column("prezzo_visto", sa.Float(), nullable=True))
            b.add_column(sa.Column("resto_mancante_accettato", sa.Boolean(), nullable=False, server_default="0"))
            b.create_index(b.f("ix_offerta_possedimento_id"), ["possedimento_id"], unique=False)
            b.create_foreign_key(b.f("fk_offerta_possedimento_id_possedimento"), "possedimento",
                                 ["possedimento_id"], ["id"], ondelete="SET NULL")
            b.create_check_constraint(b.f("ck_offerta_ritocco_tipo"), CK_TIPO)
            b.create_check_constraint(b.f("ck_offerta_ritocco"), CK_RITOCCO)
    if "offerta_id" not in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            b.add_column(sa.Column("offerta_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("agisce_portatore_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("controparte_portatore_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("prezzo", sa.Float(), nullable=True))
            b.add_column(sa.Column("scarto", sa.Float(), nullable=True))
            b.create_index(b.f("ix_scambio_offerta_id"), ["offerta_id"], unique=False)
            b.create_index(b.f("ix_scambio_agisce_portatore_id"), ["agisce_portatore_id"], unique=False)
            b.create_index(b.f("ix_scambio_controparte_portatore_id"), ["controparte_portatore_id"], unique=False)
            b.create_foreign_key(b.f("fk_scambio_offerta_id_offerta"), "offerta", ["offerta_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_foreign_key(b.f("fk_scambio_agisce_portatore_id_portatore"), "portatore",
                                 ["agisce_portatore_id"], ["id"], ondelete="SET NULL")
            b.create_foreign_key(b.f("fk_scambio_controparte_portatore_id_portatore"), "portatore",
                                 ["controparte_portatore_id"], ["id"], ondelete="SET NULL")
    if not sa.inspect(conn).has_table("scambio_riga"):
        op.create_table(
            "scambio_riga",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("scambio_id", sa.Integer(), nullable=False),
            sa.Column("ordine", sa.Integer(), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=True),
            sa.Column("passo", sa.String(length=10), nullable=False),
            sa.Column("testo", sa.String(length=300), nullable=False),
            sa.Column("effetto", sa.String(length=60), server_default="", nullable=False),
            sa.Column("totale", sa.Float(), nullable=True),
            sa.CheckConstraint("passo IN (" + ", ".join(repr(p) for p in PASSI) + ")",
                               name=op.f("ck_scambio_riga_passo")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"],
                                    name=op.f("fk_scambio_riga_oggetto_id_oggetto"), ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["scambio_id"], ["scambio.id"], name=op.f("fk_scambio_riga_scambio_id_scambio"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_scambio_riga")),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table("scambio_riga", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_scambio_riga_oggetto_id"), ["oggetto_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_scambio_riga_scambio_id"), ["scambio_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table("scambio_riga"):
        with op.batch_alter_table("scambio_riga", schema=None) as batch_op:
            batch_op.drop_index(batch_op.f("ix_scambio_riga_scambio_id"))
            batch_op.drop_index(batch_op.f("ix_scambio_riga_oggetto_id"))
        op.drop_table("scambio_riga")
    if "offerta_id" in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            for c in ("offerta_id", "agisce_portatore_id", "controparte_portatore_id"):
                tabella = "offerta" if c == "offerta_id" else "portatore"
                b.drop_constraint(b.f(f"fk_scambio_{c}_{tabella}"), type_="foreignkey")
                b.drop_index(b.f(f"ix_scambio_{c}"))
            for c in ("offerta_id", "agisce_portatore_id", "controparte_portatore_id", "prezzo", "scarto"):
                b.drop_column(c)
    if "al_prezzo" in _colonne(conn, "offerta"):
        with _Ricostruita(conn, "offerta") as b:
            b.drop_constraint(b.f("ck_offerta_ritocco"), type_="check")
            b.drop_constraint(b.f("ck_offerta_ritocco_tipo"), type_="check")
            b.drop_constraint(b.f("fk_offerta_possedimento_id_possedimento"), type_="foreignkey")
            b.drop_index(b.f("ix_offerta_possedimento_id"))
            for c in ("al_prezzo", "possedimento_id", "ritocco_tipo", "ritocco_valore", "ritocco_motivo",
                      "prezzo_visto", "resto_mancante_accettato"):
                b.drop_column(c)
