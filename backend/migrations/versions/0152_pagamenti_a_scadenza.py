"""I pagamenti che scattano sull'orologio e la cassa (D612, D624–D627): tappa 5 del motore economico (D613).

Revisione 0152 (precedente: 0151). Solo aggiunte:
- **`innesco`**: chi paga e chi incassa (`da_portatore_id`, `a_portatore_id`, oppure un luogo e la sua cassa:
  `da_possedimento_id`, `a_possedimento_id`), che cosa passa (`oggetto_id`; vuoto = monete) e quanto resta da pagare in
  tutto (`residuo`; vuoto = senza fine), con le chiavi esterne, gli indici e tre vincoli (al più una parte per lato,
  il residuo non negativo).
- **`scambio`**: `innesco_id`, la scadenza da cui viene il pagamento.
- **Espandi** `tickets`: il CHECK `decisione_tipo` conta anche `pagamento` (il pagamento che non è avvenuto: la
  richiesta aperta è l'arretrato, D624).

Nessuna conversione: gli inneschi e gli scambi che ci sono già restano come sono, con le colonne vuote.

Idempotente: una tabella che ha già le colonne, o il CHECK che conta già il tipo nuovo, non si tocca. All'indietro le
colonne si tolgono, gli inneschi «pagamento» si eliminano e le richieste di pagamento diventano richieste di contenuto.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0152'
down_revision = '0151'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI_PRIMA = ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo',
              'class_up', 'incantesimo', 'missione', 'evento', 'routine', 'ramo', 'recupero', 'progresso_routine',
              'improvvisato', 'passo_missione')
NUOVI = ('pagamento',)
TIPI_DOPO = TIPI_PRIMA + NUOVI
CK = "ck_tickets_decisione_tipo"
AZIONE = "pagamento"

# le colonne nuove di `innesco` che indicano una riga: (colonna, tabella indicata, colonna indicata, ondelete, indice)
RIFERIMENTI = (("da_portatore_id", "portatore", "id", "CASCADE", True),
               ("a_portatore_id", "portatore", "id", "CASCADE", True),
               ("da_possedimento_id", "possedimento", "id", "CASCADE", True),
               ("a_possedimento_id", "possedimento", "id", "CASCADE", True),
               ("oggetto_id", "oggetto", "voce_id", None, False))
VINCOLI = (("da", "(da_portatore_id IS NOT NULL) + (da_possedimento_id IS NOT NULL) <= 1"),
           ("a", "(a_portatore_id IS NOT NULL) + (a_possedimento_id IS NOT NULL) <= 1"),
           ("residuo", "residuo IS NULL OR residuo >= 0"))

md = sa.MetaData()
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("kind", sa.String),
                   sa.Column("decisione_tipo", sa.String))
innesco = sa.Table("innesco", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("azione", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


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


def _ha_i_nuovi(conn) -> bool:
    for ck in sa.inspect(conn).get_check_constraints("tickets"):
        if ck.get("name") == CK:
            return all(repr(t) in (ck.get("sqltext") or "") for t in NUOVI)
    return False


def _tipi(conn, tipi) -> None:
    with _Ricostruita(conn, "tickets") as b:
        b.drop_constraint(b.f(CK), type_="check")
        b.create_check_constraint(b.f(CK), "decisione_tipo IS NULL OR " + _in("decisione_tipo", tipi))


def upgrade() -> None:
    conn = op.get_bind()
    if "residuo" not in _colonne(conn, "innesco"):
        with _Ricostruita(conn, "innesco") as b:
            for col, tabella, indicata, ondelete, indice in RIFERIMENTI:
                b.add_column(sa.Column(col, sa.Integer(), nullable=True))
                b.create_foreign_key(b.f(f"fk_innesco_{col}_{tabella}"), tabella, [col], [indicata],
                                     **({"ondelete": ondelete} if ondelete else {}))
                if indice:
                    b.create_index(b.f(f"ix_innesco_{col}"), [col], unique=False)
            b.add_column(sa.Column("residuo", sa.Float(), nullable=True))
            for nome, testo in VINCOLI:
                b.create_check_constraint(b.f(f"ck_innesco_{nome}"), testo)
    if "innesco_id" not in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            b.add_column(sa.Column("innesco_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_scambio_innesco_id_innesco"), "innesco", ["innesco_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_index(b.f("ix_scambio_innesco_id"), ["innesco_id"], unique=False)
    if sa.inspect(conn).has_table("tickets") and not _ha_i_nuovi(conn):
        _tipi(conn, TIPI_DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    if sa.inspect(conn).has_table("tickets") and _ha_i_nuovi(conn):
        n = conn.execute(sa.update(tickets).where(tickets.c.decisione_tipo.in_(NUOVI))
                         .values(kind="contenuto", decisione_tipo=None)).rowcount
        if n:
            log.info("0152 all'indietro: %d richieste di pagamento diventano richieste di contenuto.", n)
        _tipi(conn, TIPI_PRIMA)
    if "innesco_id" in _colonne(conn, "scambio"):
        with _Ricostruita(conn, "scambio") as b:
            b.drop_index(b.f("ix_scambio_innesco_id"))
            b.drop_constraint(b.f("fk_scambio_innesco_id_innesco"), type_="foreignkey")
            b.drop_column("innesco_id")
    if "residuo" in _colonne(conn, "innesco"):
        n = conn.execute(sa.delete(innesco).where(innesco.c.azione == AZIONE)).rowcount
        if n:
            log.info("0152 all'indietro: %d scadenze di pagamento eliminate.", n)
        with _Ricostruita(conn, "innesco") as b:
            for nome, _testo in VINCOLI:
                b.drop_constraint(b.f(f"ck_innesco_{nome}"), type_="check")
            b.drop_column("residuo")
            for col, tabella, _indicata, _ondelete, indice in RIFERIMENTI:
                if indice:
                    b.drop_index(b.f(f"ix_innesco_{col}"))
                b.drop_constraint(b.f(f"fk_innesco_{col}_{tabella}"), type_="foreignkey")
                b.drop_column(col)
