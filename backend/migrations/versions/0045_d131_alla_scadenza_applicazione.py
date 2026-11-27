"""D131: «alla scadenza applica» contiene un'applicazione di status completa (docs/migrazione/archivio/D131_D132.md).

Revisione 0045 (precedente: 0044).
- **Espandi**: tabella `status_alla_scadenza`, una riga per status al più: lo status che scade (`status_id`, chiave
  primaria) e l'applicazione che arriva, la stessa forma di ogni veicolo (D4, app/applicazione.py): lo status
  (`applica_status_id`, anche lo stesso: D119), la durata dei tre tipi (`durata_s`, `perenne`, `finche_origine`: al più
  uno; nessuno = la durata suggerita dello status che arriva), `stack`, `valore` (l'intensità), `probabilita` (%).
- **Converti**: ogni coppia delle due colonne della 0039 (`status.alla_scadenza_status_id`,
  `status.alla_scadenza_secondi`) diventa una riga con quella durata in secondi e i campi vuoti come valevano: uno
  stack, intensità 0, probabilità 100%. Sui dati veri: «All In» → «Sfortuna» per 86400 secondi, invariato.
- **Contrai**: le due colonne e il loro vincolo (`ck_status_alla_scadenza`) si tolgono da `status`.

Idempotente: la tabella si crea se manca, si converte e si contrae solo se le colonne ci sono ancora.

Tornando indietro: le colonne tornano e ogni riga con una durata in secondi vi si riscrive (status e secondi). Si
perdono, e il registro lo dice: le righe perenni, «finché l'origine lo mantiene» o senza durata (il programma di prima
chiedeva i secondi), e stack, intensità e probabilità diversi da quelli vuoti.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0045'
down_revision = '0044'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABELLA = "status_alla_scadenza"
CK_VECCHIO = ("(alla_scadenza_status_id IS NULL AND alla_scadenza_secondi IS NULL) OR "
              "(alla_scadenza_status_id IS NOT NULL AND alla_scadenza_secondi IS NOT NULL AND alla_scadenza_secondi >= 1)")
# I campi vuoti di un'applicazione (app/applicazione.py): contratto provato da un test
STACK_VUOTO, VALORE_VUOTO, PROBABILITA_VUOTA = 1, 0.0, 100.0

md = sa.MetaData()
scadenza = sa.Table(TABELLA, md, sa.Column("status_id", sa.Integer, primary_key=True),
                    sa.Column("applica_status_id", sa.Integer), sa.Column("durata_s", sa.Integer),
                    sa.Column("perenne", sa.Boolean), sa.Column("finche_origine", sa.Boolean),
                    sa.Column("stack", sa.Integer), sa.Column("valore", sa.Float), sa.Column("probabilita", sa.Float))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _status_vecchio(conn) -> sa.Table:
    return sa.Table("status", sa.MetaData(), sa.Column("voce_id", sa.Integer, primary_key=True),
                    sa.Column("alla_scadenza_status_id", sa.Integer), sa.Column("alla_scadenza_secondi", sa.Integer))


def converti(conn) -> list[tuple[int, int, int]]:
    """Le coppie della 0039 diventano righe di `status_alla_scadenza` (se lo status non ne ha già una). Ritorna
    [(status, status che arriva, secondi)] convertite (nessuna se le colonne non ci sono più)."""
    if "alla_scadenza_status_id" not in _colonne(conn, "status"):
        return []
    st = _status_vecchio(conn)
    gia = set(conn.scalars(sa.select(scadenza.c.status_id)))
    coppie = [tuple(r) for r in conn.execute(
        sa.select(st.c.voce_id, st.c.alla_scadenza_status_id, st.c.alla_scadenza_secondi)
        .where(st.c.alla_scadenza_status_id.is_not(None)).order_by(st.c.voce_id))]
    nuove = [c for c in coppie if c[0] not in gia]
    if nuove:
        conn.execute(sa.insert(scadenza), [
            {"status_id": s, "applica_status_id": a, "durata_s": sec, "perenne": False, "finche_origine": False,
             "stack": STACK_VUOTO, "valore": VALORE_VUOTO, "probabilita": PROBABILITA_VUOTA} for s, a, sec in nuove])
    return nuove


def upgrade() -> None:
    conn = op.get_bind()
    if TABELLA not in _tabelle(conn):
        op.create_table(
            TABELLA,
            sa.Column("status_id", sa.Integer(), nullable=False),
            sa.Column("applica_status_id", sa.Integer(), nullable=False),
            sa.Column("durata_s", sa.Integer(), nullable=True),
            sa.Column("perenne", sa.Boolean(), server_default="0", nullable=False),
            sa.Column("finche_origine", sa.Boolean(), server_default="0", nullable=False),
            sa.Column("stack", sa.Integer(), server_default="1", nullable=False),
            sa.Column("valore", sa.Float(), server_default="0", nullable=False),
            sa.Column("probabilita", sa.Float(), server_default="100", nullable=False),
            sa.CheckConstraint("durata_s IS NULL OR durata_s >= 1", name=op.f("ck_status_alla_scadenza_durata")),
            sa.CheckConstraint("(durata_s IS NOT NULL) + perenne + finche_origine <= 1",
                               name=op.f("ck_status_alla_scadenza_una_durata")),
            sa.CheckConstraint("stack >= 1", name=op.f("ck_status_alla_scadenza_stack")),
            sa.CheckConstraint("probabilita > 0 AND probabilita <= 100",
                               name=op.f("ck_status_alla_scadenza_probabilita")),
            sa.ForeignKeyConstraint(["status_id"], ["status.voce_id"],
                                    name=op.f("fk_status_alla_scadenza_status_id_status"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["applica_status_id"], ["status.voce_id"],
                                    name=op.f("fk_status_alla_scadenza_applica_status_id_status")),
            sa.PrimaryKeyConstraint("status_id", name=op.f("pk_status_alla_scadenza")))
        with op.batch_alter_table(TABELLA, schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_status_alla_scadenza_applica_status_id"), ["applica_status_id"],
                                  unique=False)
    if "alla_scadenza_status_id" in _colonne(conn, "status"):
        for s, a, sec in converti(conn):
            log.info("D131: lo status %s, alla scadenza, applica lo status %s per %s secondi (uno stack, intensità 0, "
                     "probabilità 100%%).", s, a, sec)
        prima = sa.Table("status", sa.MetaData(), autoload_with=conn)
        with op.batch_alter_table("status", schema=None, copy_from=prima, recreate="always") as batch_op:
            batch_op.drop_constraint(batch_op.f("ck_status_alla_scadenza"), type_="check")
            batch_op.drop_constraint(batch_op.f("fk_status_alla_scadenza_status_id_status"), type_="foreignkey")
            batch_op.drop_column("alla_scadenza_secondi")
            batch_op.drop_column("alla_scadenza_status_id")


def downgrade() -> None:
    conn = op.get_bind()
    if "alla_scadenza_status_id" not in _colonne(conn, "status"):
        prima = sa.Table("status", sa.MetaData(), autoload_with=conn)
        with op.batch_alter_table("status", schema=None, copy_from=prima, recreate="always") as batch_op:
            batch_op.add_column(sa.Column("alla_scadenza_status_id", sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column("alla_scadenza_secondi", sa.Integer(), nullable=True))
            batch_op.create_foreign_key(batch_op.f("fk_status_alla_scadenza_status_id_status"), "status",
                                        ["alla_scadenza_status_id"], ["voce_id"])
            batch_op.create_check_constraint(batch_op.f("ck_status_alla_scadenza"), CK_VECCHIO)
    if TABELLA not in _tabelle(conn):
        return
    st = _status_vecchio(conn)
    righe = conn.execute(sa.select(scadenza)).all()
    perse = [r for r in righe if r.durata_s is None]
    ridotte = [r for r in righe if r.durata_s is not None and (
        r.stack != STACK_VUOTO or float(r.valore) != VALORE_VUOTO or float(r.probabilita) != PROBABILITA_VUOTA)]
    for r in righe:
        if r.durata_s is not None:
            conn.execute(st.update().where(st.c.voce_id == r.status_id).values(
                alla_scadenza_status_id=r.applica_status_id, alla_scadenza_secondi=r.durata_s))
    if perse:
        log.warning("D131: %s «alla scadenza applica» senza una durata in secondi si perdono (status %s): il programma "
                    "di prima chiedeva i secondi.", len(perse), [r.status_id for r in perse])
    if ridotte:
        log.warning("D131: %s «alla scadenza applica» perdono stack, intensità o probabilità (status %s): il programma "
                    "di prima dava uno stack, intensità 0, sempre.", len(ridotte), [r.status_id for r in ridotte])
    op.drop_table(TABELLA)
