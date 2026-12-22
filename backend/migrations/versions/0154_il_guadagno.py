"""Il guadagno come lettura del registro (D610, D611, D632–D634): tappa 7 del motore economico (D613).

Revisione 0154 (precedente: 0153). Solo aggiunte:
- **Espandi** `voce`: il CHECK `tipo` conta anche `voce_guadagno`.
- **`voce_guadagno`**: una voce del guadagno, con la formula come dato (D412) e il periodo. Nasce vuota: le voci di
  partenza di un DB nuovo sono nel file del seme, quelle di un DB che c'è già le scrive il Master (o l'import).
- **`movimento`**: `valore_mercato`, quanto valeva una copia sul mercato in quel momento. **I movimenti già scritti
  restano senza** (D6, D632): il registro è di sole aggiunte (D263).
- **`costo_medio`**: per portatore e oggetto, quanto è costato ciò che ha. Una memoria che si ricostruisce dal registro.
  Nasce vuota: la riempie l'app al primo avvio (`guadagno.riempi_se_vuota`), con la stessa lettura che la tiene.

Idempotente: ciò che c'è già non si tocca. All'indietro le tabelle e la colonna si tolgono, e con loro le voci del
guadagno.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0154'
down_revision = '0153'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

NUOVO = 'voce_guadagno'
TIPI_PRIMA = ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza',
              'titolo', 'creatura', 'dominio', 'categoria_skill', 'categoria_oggetto', 'oggetto', 'regno',
              'forma_governo', 'tipo_possedimento', 'tipo_relazione', 'legge_successione', 'misura', 'piano',
              'tipo_organizzazione', 'scala_reputazione', 'etichetta', 'calendario', 'preset', 'spunto',
              'tipo_legame', 'dotazione', 'rarita', 'slot', 'ambiente', 'categoria_bottino', 'modo_acquisizione',
              'rapporto_razze')
CK = "ck_voce_tipo"
CK_MERCATO = "ck_movimento_valore_mercato"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String))
# le righe che una voce del guadagno può avere, per toglierla all'indietro
DELLA_VOCE = tuple(sa.Table(t, md, sa.Column("voce_id", sa.Integer))
                   for t in ("voce_alias", "voce_flag", "voce_etichetta"))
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


def _ha_il_tipo(conn) -> bool:
    return any(ck.get("name") == CK and repr(NUOVO) in (ck.get("sqltext") or "")
               for ck in sa.inspect(conn).get_check_constraints("voce"))


def _tipi(conn, tipi) -> None:
    with _Ricostruita(conn, "voce") as b:
        b.drop_constraint(b.f(CK), type_="check")
        b.create_check_constraint(b.f(CK), f"tipo IN ({', '.join(repr(t) for t in tipi)})")


def upgrade() -> None:
    conn = op.get_bind()
    if not _ha_il_tipo(conn):
        _tipi(conn, TIPI_PRIMA + (NUOVO,))
    if not sa.inspect(conn).has_table("voce_guadagno"):
        op.create_table(
            "voce_guadagno",
            sa.Column("voce_id", sa.Integer(), nullable=False),
            sa.Column("formula", sa.JSON(none_as_null=True), nullable=True),
            sa.Column("periodo_s", sa.Integer(), nullable=True),
            sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
            sa.CheckConstraint("periodo_s IS NULL OR periodo_s >= 1", name=op.f("ck_voce_guadagno_periodo_s")),
            sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f("fk_voce_guadagno_voce_id_voce")),
            sa.PrimaryKeyConstraint("voce_id", name=op.f("pk_voce_guadagno")),
        )
    if "valore_mercato" not in _colonne(conn, "movimento"):
        with _Ricostruita(conn, "movimento") as b:
            b.add_column(sa.Column("valore_mercato", sa.Float(), nullable=True))
            b.create_check_constraint(b.f(CK_MERCATO), "valore_mercato IS NULL OR valore_mercato >= 0")
    if not sa.inspect(conn).has_table("costo_medio"):
        op.create_table(
            "costo_medio",
            sa.Column("portatore_id", sa.Integer(), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("copie", sa.Integer(), server_default="0", nullable=False),
            sa.Column("costo", sa.Float(), server_default="0", nullable=False),
            sa.Column("ignote", sa.Integer(), server_default="0", nullable=False),
            sa.CheckConstraint("copie >= 0 AND ignote >= 0 AND copie + ignote >= 1", name=op.f("ck_costo_medio_copie")),
            sa.CheckConstraint("costo >= 0", name=op.f("ck_costo_medio_costo")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"],
                                    name=op.f("fk_costo_medio_oggetto_id_oggetto"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["portatore_id"], ["portatore.id"],
                                    name=op.f("fk_costo_medio_portatore_id_portatore"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("portatore_id", "oggetto_id", name=op.f("pk_costo_medio")),
        )
        with op.batch_alter_table("costo_medio", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_costo_medio_oggetto_id"), ["oggetto_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table("costo_medio"):
        with op.batch_alter_table("costo_medio", schema=None) as batch_op:
            batch_op.drop_index(batch_op.f("ix_costo_medio_oggetto_id"))
        op.drop_table("costo_medio")
    if "valore_mercato" in _colonne(conn, "movimento"):
        with _Ricostruita(conn, "movimento") as b:
            b.drop_constraint(b.f(CK_MERCATO), type_="check")
            b.drop_column("valore_mercato")
    if sa.inspect(conn).has_table("voce_guadagno"):
        op.drop_table("voce_guadagno")
    if _ha_il_tipo(conn):
        ids = sa.select(voce.c.id).where(voce.c.tipo == NUOVO)
        for t in DELLA_VOCE:
            conn.execute(sa.delete(t).where(t.c.voce_id.in_(ids)))
        n = conn.execute(sa.delete(voce).where(voce.c.tipo == NUOVO)).rowcount
        if n:
            log.info("0154 all'indietro: %d voci del guadagno eliminate.", n)
        _tipi(conn, TIPI_PRIMA)
