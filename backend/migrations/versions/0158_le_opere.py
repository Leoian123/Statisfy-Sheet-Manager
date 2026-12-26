"""Le opere: gli oggetti creati da qualcuno, con la loro scala delle qualità (D682, D647, D648, D665; D682-T).

Revisione 0158 (precedente: 0157). Solo aggiunte:
- **Espandi** `voce`: il CHECK `tipo` conta anche `qualita`.
- **`qualita`**: un gradino della scala, con i punti minimi e il moltiplicatore come dati. In un DB nuovo le cinque di
  partenza vengono dal file del seme; **un DB che ha già un catalogo le riceve qui** (formula A6, valori provvisori: D26),
  perché senza una scala una promessa non si può scrivere.
- **`opera`** e **`opera_pezzo`**: da dove viene un oggetto creato, e com'è riuscita ogni sua promessa. Nascono vuote.

Idempotente: ciò che c'è già non si tocca. All'indietro le tre tabelle si tolgono, con le voci delle qualità; un'opera
già fatta resta come oggetto, con i suoi numeri, senza le promesse.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0158'
down_revision = '0157'
branch_labels = None
depends_on = None

NUOVO = 'qualita'
TIPI_PRIMA = ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza',
              'titolo', 'creatura', 'dominio', 'categoria_skill', 'categoria_oggetto', 'oggetto', 'regno',
              'forma_governo', 'tipo_possedimento', 'tipo_relazione', 'legge_successione', 'misura', 'piano',
              'tipo_organizzazione', 'scala_reputazione', 'etichetta', 'calendario', 'preset', 'spunto',
              'tipo_legame', 'dotazione', 'rarita', 'slot', 'ambiente', 'categoria_bottino', 'modo_acquisizione',
              'rapporto_razze', 'voce_guadagno')
# nome, punti minimi, moltiplicatore: la formula A6, dalla peggiore alla migliore
SCALA = (("Scadente", None, 0.8), ("Base", 3, 1), ("Buona", 6, 1.1), ("Eccellente", 9, 1.25), ("Capolavoro", 12, 1.5))
CK = "ck_voce_tipo"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("stato", sa.String), sa.Column("created_at", sa.DateTime), sa.Column("updated_at", sa.DateTime))
qualita = sa.Table("qualita", md, sa.Column("voce_id", sa.Integer), sa.Column("ordine", sa.Integer),
                   sa.Column("punti_minimi", sa.Float), sa.Column("moltiplicatore", sa.Float))
# le righe che una qualità può avere, per toglierla all'indietro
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


def _ha_il_tipo(conn) -> bool:
    return any(ck.get("name") == CK and repr(NUOVO) in (ck.get("sqltext") or "")
               for ck in sa.inspect(conn).get_check_constraints("voce"))


def _tipi(conn, tipi) -> None:
    with _Ricostruita(conn, "voce") as b:
        b.drop_constraint(b.f(CK), type_="check")
        b.create_check_constraint(b.f(CK), f"tipo IN ({', '.join(repr(t) for t in tipi)})")


def _semina(conn) -> None:
    """Le cinque qualità, solo in un DB che ha già un catalogo: uno nuovo le riceve dal seme, con i suoi id."""
    if conn.scalar(sa.select(voce.c.id).limit(1)) is None or conn.scalar(sa.select(qualita.c.voce_id).limit(1)):
        return
    ora = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
    for ordine, (nome, punti, molt) in enumerate(SCALA):
        vid = conn.execute(sa.insert(voce).values(
            tipo=NUOVO, sottotipo="", nome=nome, nome_norm=nome.lower(), stato="definita", created_at=ora,
            updated_at=ora)).inserted_primary_key[0]
        conn.execute(sa.insert(qualita).values(voce_id=vid, ordine=ordine, punti_minimi=punti, moltiplicatore=molt))


def upgrade() -> None:
    conn = op.get_bind()
    if not _ha_il_tipo(conn):
        _tipi(conn, TIPI_PRIMA + (NUOVO,))
    if not sa.inspect(conn).has_table("qualita"):
        op.create_table(
            "qualita",
            sa.Column("voce_id", sa.Integer(), nullable=False),
            sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
            sa.Column("punti_minimi", sa.Float(), nullable=True),
            sa.Column("moltiplicatore", sa.Float(), server_default="1", nullable=False),
            sa.CheckConstraint("ordine >= 0", name=op.f("ck_qualita_ordine")),
            sa.CheckConstraint("punti_minimi IS NULL OR punti_minimi >= 0", name=op.f("ck_qualita_punti_minimi")),
            sa.CheckConstraint("moltiplicatore >= 0", name=op.f("ck_qualita_moltiplicatore")),
            sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f("fk_qualita_voce_id_voce")),
            sa.PrimaryKeyConstraint("voce_id", name=op.f("pk_qualita")),
        )
        _semina(conn)
    if not sa.inspect(conn).has_table("opera"):
        op.create_table(
            "opera",
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("base_id", sa.Integer(), nullable=True),
            sa.Column("fatta_da_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint("base_id IS NULL OR base_id <> oggetto_id", name=op.f("ck_opera_base")),
            sa.ForeignKeyConstraint(["base_id"], ["oggetto.voce_id"], name=op.f("fk_opera_base_id_oggetto")),
            sa.ForeignKeyConstraint(["fatta_da_id"], ["portatore.id"], name=op.f("fk_opera_fatta_da_id_portatore"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f("fk_opera_oggetto_id_oggetto")),
            sa.PrimaryKeyConstraint("oggetto_id", name=op.f("pk_opera")),
        )
        with op.batch_alter_table("opera", schema=None) as b:
            b.create_index(b.f("ix_opera_base_id"), ["base_id"], unique=False)
            b.create_index(b.f("ix_opera_fatta_da_id"), ["fatta_da_id"], unique=False)
    if not sa.inspect(conn).has_table("opera_pezzo"):
        op.create_table(
            "opera_pezzo",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("opera_id", sa.Integer(), nullable=False),
            sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
            sa.Column("promessa", sa.Text(), nullable=False),
            sa.Column("qualita_id", sa.Integer(), nullable=False),
            sa.Column("potenza", sa.Float(), nullable=True),
            sa.Column("difetto_id", sa.Integer(), nullable=True),
            sa.CheckConstraint("ordine >= 0", name=op.f("ck_opera_pezzo_ordine")),
            sa.CheckConstraint("potenza IS NULL OR potenza >= 0", name=op.f("ck_opera_pezzo_potenza")),
            sa.ForeignKeyConstraint(["difetto_id"], ["abilita.voce_id"], name=op.f("fk_opera_pezzo_difetto_id_abilita")),
            sa.ForeignKeyConstraint(["opera_id"], ["opera.oggetto_id"], name=op.f("fk_opera_pezzo_opera_id_opera"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["qualita_id"], ["qualita.voce_id"], name=op.f("fk_opera_pezzo_qualita_id_qualita")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_opera_pezzo")),
            sa.UniqueConstraint("opera_id", "ordine", name=op.f("uq_opera_pezzo_opera_id_ordine")),
            sqlite_autoincrement=True,
        )
        with op.batch_alter_table("opera_pezzo", schema=None) as b:
            for c in ("opera_id", "qualita_id", "difetto_id"):
                b.create_index(b.f(f"ix_opera_pezzo_{c}"), [c], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    for t in ("opera_pezzo", "opera", "qualita"):
        if sa.inspect(conn).has_table(t):
            op.drop_table(t)
    if _ha_il_tipo(conn):
        ids = sa.select(voce.c.id).where(voce.c.tipo == NUOVO)
        for t in DELLA_VOCE:
            conn.execute(sa.delete(t).where(t.c.voce_id.in_(ids)))
        conn.execute(sa.delete(voce).where(voce.c.tipo == NUOVO))
        _tipi(conn, TIPI_PRIMA)
