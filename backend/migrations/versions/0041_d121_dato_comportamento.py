"""D121, il dato di un comportamento sta sull'abilità, è una lista ed è obbligatorio (docs/migrazione/archivio/D120_D122.md).

Revisione 0041 (precedente: 0040).
- **Espandi**: la tabella `abilita_dato`, una riga per elemento della lista del dato di un comportamento di
  un'abilità passiva: un tipo di danno (di sistema o una voce), «ogni tipo di danno» (solo per la resistenza), una
  statistica del catalogo o una derivata. Esattamente uno dei cinque (CHECK).
- **Elenca** (D121, «Migrazione»): le abilità che hanno un comportamento che chiede un dato e non ce l'hanno (oggi
  nessuna ha un dato: la tabella è nuova). Non si completano: il registro le nomina, una per riga, e da questa
  revisione in poi il programma non le fa agire (un comportamento senza il suo dato non è attivo, app/
  dati_comportamento.py). Si correggono dall'editor, scegliendo il dato. `elenca` è anche ciò che il test prova.
  Sui dati veri (alla 0035) non ce n'è nessuna.

Idempotente: la tabella si crea se manca; l'elenco si rilegge ogni volta. Tornando indietro la tabella si toglie: il
programma di prima non la conosce, e i comportamenti tornano a valere per ogni tipo o a non fare nulla (scelta 2413).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0041'
down_revision = '0040'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# I comportamenti che chiedono un dato (app.dati_comportamento.RICHIESTI): contratto provato da un test
RICHIEDONO_DATO = ("resistenza", "vulnerabilita", "stat_mod", "provocazione", "legame")
TIPI_DANNO_SISTEMA = ("fisico", "magico", "puro")

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String),
                sa.Column("sottotipo", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String))


def _in(colonna: str, valori) -> str:
    return f"{colonna} IN ({', '.join(repr(v) for v in valori)})"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def elenca(conn) -> list[tuple[int, str, str]]:
    """Le abilità con un comportamento che chiede un dato senza averlo: [(id, nome, comportamento)]."""
    righe = conn.execute(sa.select(voce.c.id, voce.c.nome, voce_flag.c.flag)
                         .join(voce_flag, voce_flag.c.voce_id == voce.c.id)
                         .join(abilita, abilita.c.voce_id == voce.c.id)
                         .where(voce_flag.c.flag.in_(RICHIEDONO_DATO))
                         .order_by(voce.c.id, voce_flag.c.flag)).all()
    if not righe:
        return []
    dato = sa.Table("abilita_dato", sa.MetaData(), sa.Column("abilita_id", sa.Integer),
                    sa.Column("comportamento", sa.String))
    con = set(conn.execute(sa.select(dato.c.abilita_id, dato.c.comportamento)).all()) \
        if "abilita_dato" in _tabelle(conn) else set()
    return [(i, n, f) for i, n, f in righe if (i, f) not in con]


def upgrade() -> None:
    conn = op.get_bind()
    if "abilita_dato" not in _tabelle(conn):
        op.create_table(
            "abilita_dato",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("abilita_id", sa.Integer(), nullable=False),
            sa.Column("comportamento", sa.String(length=40), nullable=False),
            sa.Column("ogni_tipo", sa.Boolean(), server_default="0", nullable=False),
            sa.Column("tipo_danno_sistema", sa.String(length=8), nullable=True),
            sa.Column("tipo_danno_voce_id", sa.Integer(), nullable=True),
            sa.Column("statistica_id", sa.Integer(), nullable=True),
            sa.Column("derivata", sa.String(length=40), nullable=True),
            sa.CheckConstraint("(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) "
                               "+ (statistica_id IS NOT NULL) + (derivata IS NOT NULL) = 1",
                               name=op.f("ck_abilita_dato_un_dato")),
            sa.CheckConstraint("tipo_danno_sistema IS NULL OR " + _in("tipo_danno_sistema", TIPI_DANNO_SISTEMA),
                               name=op.f("ck_abilita_dato_tipo_danno_sistema")),
            sa.CheckConstraint("ogni_tipo = 0 OR comportamento = 'resistenza'", name=op.f("ck_abilita_dato_ogni_tipo")),
            sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"], name=op.f("fk_abilita_dato_abilita_id_abilita"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["tipo_danno_voce_id"], ["voce.id"],
                                    name=op.f("fk_abilita_dato_tipo_danno_voce_id_voce")),
            sa.ForeignKeyConstraint(["statistica_id"], ["statistica.voce_id"],
                                    name=op.f("fk_abilita_dato_statistica_id_statistica")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_abilita_dato")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("abilita_dato", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_abilita_dato_abilita_id"), ["abilita_id"], unique=False)
    senza = elenca(conn)
    if senza:
        log.warning("Abilità con un comportamento senza il suo dato (D121): %s. Non agiscono finché non scegli il "
                    "dato dall'editor:", len(senza))
        for i, n, f in senza:
            log.warning(" - «%s» (id %s): %s", n, i, f)


def downgrade() -> None:
    conn = op.get_bind()
    if "abilita_dato" in _tabelle(conn):
        t = sa.Table("abilita_dato", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True))
        n = conn.scalar(sa.select(sa.func.count()).select_from(t)) or 0
        if n:
            log.warning("Dati dei comportamenti (D121): %s righe tolte (il programma di prima non le conosce).", n)
        op.drop_table("abilita_dato")
