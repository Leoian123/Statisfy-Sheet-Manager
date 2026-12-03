"""Le missioni, passo 1c (D268–D274; scelte tecniche 3898–3949).

Revisione 0063 (precedente: 0062).

- **Una concessione per una sola partecipazione (D273)**: `concessione.partecipazione_id` accanto a `fonte_id` e
  `missione_id` (esattamente una delle tre, vincolo `fonte`); tolta la partecipazione, le sue concessioni se ne vanno
  con lei (CASCADE).
- **La durata di una ricompensa-status (D272)**: `missione_ricompensa.durata_s`, vuota = la durata suggerita dallo
  status del catalogo.
- **Condividere con un gruppo, con il progresso (D274)**: `missione_offerta.a_gruppo_id` accanto a `a_pg_id`
  (esattamente uno dei due, vincolo `destinatario`; `a_pg_id` diventa facoltativo) e `con_progresso`.

Idempotente: ogni colonna si aggiunge o si toglie solo se serve. Nessun dato da convertire: le righe che ci sono
restano quello che erano (una concessione di una voce o di una missione, una ricompensa con la durata suggerita, un'
offerta a un PG da capo).

Tornando indietro (`downgrade`) si perde ciò che la 0062 non sa tenere, con il registro: le concessioni delle
partecipazioni (le abilità che davano restano ai PG come loro: il programma di prima non sa toglierle, come nella
0061), le durate delle ricompense, le offerte a un gruppo, la scelta del progresso delle offerte.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0063'
down_revision = '0062'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

FONTE_PRIMA = "(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) = 1"
FONTE_DOPO = "(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) = 1"
ALTRO_PRIMA = "da_pg_id <> a_pg_id"
ALTRO_DOPO = "a_pg_id IS NULL OR da_pg_id <> a_pg_id"
DESTINATARIO = "(a_pg_id IS NOT NULL) + (a_gruppo_id IS NOT NULL) = 1"

md = sa.MetaData()
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("partecipazione_id", sa.Integer))
ricompensa = sa.Table("missione_ricompensa", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("durata_s", sa.Integer))
offerta = sa.Table("missione_offerta", md, sa.Column("id", sa.Integer, primary_key=True),
                   sa.Column("a_gruppo_id", sa.Integer), sa.Column("con_progresso", sa.Boolean))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("concessione_id", sa.Integer))
insight = sa.Table("insight", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("concessione_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0061."""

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


def _ck(b, tabella: str, nome: str, testo: str | None, *, togli: bool = True) -> None:
    if togli:
        b.drop_constraint(b.f(f"ck_{tabella}_{nome}"), type_="check")
    if testo is not None:
        b.create_check_constraint(b.f(f"ck_{tabella}_{nome}"), testo)


# ---------------------------------------------------------------- avanti

def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)

    # D273: una sola partecipazione come fonte
    if "concessione" in t and "partecipazione_id" not in _colonne(conn, "concessione"):
        with _Ricostruita(conn, "concessione") as b:
            b.add_column(sa.Column("partecipazione_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_concessione_partecipazione_id_missione_partecipazione"),
                                 "missione_partecipazione", ["partecipazione_id"], ["id"], ondelete="CASCADE")
            b.create_index(b.f("ix_concessione_partecipazione_id"), ["partecipazione_id"], unique=False)
            _ck(b, "concessione", "fonte", FONTE_DOPO)

    # D272: la durata di una ricompensa-status
    tab = "missione_ricompensa"
    if tab in t and "durata_s" not in _colonne(conn, tab):
        with _Ricostruita(conn, tab) as b:
            b.add_column(sa.Column("durata_s", sa.Integer(), nullable=True))
            _ck(b, tab, "durata_s", "durata_s IS NULL OR durata_s >= 1", togli=False)

    # D274: a un gruppo, con il progresso
    tab = "missione_offerta"
    # rieseguita dopo la 0070 (D329: il gruppo è diventato un'organizzazione, tabella `appartenenza`): nulla da fare
    if tab in t and "a_gruppo_id" not in _colonne(conn, tab) and "appartenenza" not in t:
        with _Ricostruita(conn, tab) as b:
            b.alter_column("a_pg_id", existing_type=sa.Integer(), nullable=True)
            b.add_column(sa.Column("a_gruppo_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("con_progresso", sa.Boolean(), server_default="0", nullable=False))
            b.create_foreign_key(b.f("fk_missione_offerta_a_gruppo_id_gruppo"), "gruppo", ["a_gruppo_id"], ["id"],
                                 ondelete="CASCADE")
            b.create_index(b.f("ix_missione_offerta_a_gruppo_id"), ["a_gruppo_id"], unique=False)
            _ck(b, tab, "altro_pg", ALTRO_DOPO)
            _ck(b, tab, "destinatario", DESTINATARIO, togli=False)


# ---------------------------------------------------------------- indietro

def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)

    tab = "missione_offerta"
    if tab in t and "a_gruppo_id" in _colonne(conn, tab):
        n = conn.execute(sa.delete(offerta).where(offerta.c.a_gruppo_id.is_not(None))).rowcount
        if n:
            log.warning("Missioni: %s offerte a un gruppo si perdono (D274).", n)
        n = conn.scalar(sa.select(sa.func.count()).select_from(offerta).where(offerta.c.con_progresso.is_(True))) or 0
        if n:
            log.warning("Missioni: %s offerte perdono la scelta di condividere il progresso (D274).", n)
        with _Ricostruita(conn, tab) as b:
            _ck(b, tab, "destinatario", None)
            _ck(b, tab, "altro_pg", ALTRO_PRIMA)
            b.drop_index(b.f("ix_missione_offerta_a_gruppo_id"))
            b.drop_constraint(b.f("fk_missione_offerta_a_gruppo_id_gruppo"), type_="foreignkey")
            b.drop_column("a_gruppo_id")
            b.drop_column("con_progresso")
            b.alter_column("a_pg_id", existing_type=sa.Integer(), nullable=False)

    tab = "missione_ricompensa"
    if tab in t and "durata_s" in _colonne(conn, tab):
        n = conn.scalar(sa.select(sa.func.count()).select_from(ricompensa)
                        .where(ricompensa.c.durata_s.is_not(None))) or 0
        if n:
            log.warning("Missioni: %s ricompense perdono la loro durata (D272).", n)
        with _Ricostruita(conn, tab) as b:
            _ck(b, tab, "durata_s", None)
            b.drop_column("durata_s")

    if "concessione" in t and "partecipazione_id" in _colonne(conn, "concessione"):
        via = sa.select(concessione.c.id).where(concessione.c.partecipazione_id.is_not(None))
        n = conn.scalar(sa.select(sa.func.count()).select_from(via.subquery())) or 0
        if n:
            tenute = conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(via))
                                  .values(concessione_id=None)).rowcount
            log.warning("Missioni: %s concessioni delle partecipazioni si perdono (D273); %s abilità che davano "
                        "restano ai PG come loro (il programma di prima non sa toglierle).", n, tenute)
            conn.execute(sa.update(insight).where(insight.c.concessione_id.in_(via)).values(concessione_id=None))
            conn.execute(sa.delete(consegna).where(consegna.c.concessione_id.in_(via)))
            conn.execute(sa.delete(concessione).where(concessione.c.partecipazione_id.is_not(None)))
        with _Ricostruita(conn, "concessione") as b:
            _ck(b, "concessione", "fonte", FONTE_PRIMA)
            b.drop_index(b.f("ix_concessione_partecipazione_id"))
            b.drop_constraint(b.f("fk_concessione_partecipazione_id_missione_partecipazione"), type_="foreignkey")
            b.drop_column("partecipazione_id")
