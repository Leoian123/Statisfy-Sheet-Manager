"""Le risposte dell'autore del 5 dicembre, blocco 1 (le regole): il tempo di lancio come modificatore, la presenza
dichiarata, due regole nuove (D428–D445; 2026-12-05).

Revisione 0103 (precedente: 0102).
- **Espandi** `modificatore`: `bersaglio_tipo` prende un valore nuovo, `tempo_lancio` (D433: i turni del tempo di
  lancio degli incantesimi di chi lancia, senza colonna di bersaglio; una passiva «lancio istantaneo» è una riga
  `imposta 1`). I due vincoli `bersaglio_tipo` e `bersaglio` si riscrivono.
- **Nuova colonna** `sessione_tavolo.presenza_dichiarata` (D444): vera = la sessione ha detto chi è al tavolo, anche
  «nessuno» (nessuna riga di presenza); falsa = non l'ha detto («tutti»). Il seme: vera per le sessioni che hanno
  righe di presenza (prima di D444 una presenza vuota non si distingueva da una non dichiarata).
- **Regole** (D26) che mancano, con il valore di partenza: `exp_fuggiti_fattore` 0,5 (D430: un nemico fuggito dà
  questa parte dell'EXP) e `intensita_partenza` 1 (D443: l'intensità di una concessione che non la dice).

Idempotente. Tornando indietro (`downgrade`): **si perdono** le righe di `modificatore` con il bersaglio
`tempo_lancio` (il registro dice quante) e la colonna `presenza_dichiarata` (una sessione con «nessuno al tavolo»
torna a non dirlo); le due regole restano (il programma di prima non le legge).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0103'
down_revision = '0102'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TEMPO = "tempo_lancio"
BERSAGLI_PRIMA = ('statistica', 'derivata', 'risorsa_max', 'potenza', 'usi_ricarica', 'costo', 'intensita_status',
                  'contributo', 'rischio_backlash')
BERSAGLI = (*BERSAGLI_PRIMA, TEMPO)
BERSAGLIO_COERENTE_PRIMA = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata IS NULL AND parametro IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND derivata IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'contributo' AND statistica_id IS NOT NULL AND parametro IS NOT NULL "
    "AND parametro IN ('fattore', 'divisore') "
    "AND risorsa_id IS NULL AND derivata IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'rischio_backlash' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL)")
BERSAGLIO_COERENTE = BERSAGLIO_COERENTE_PRIMA + (
    " OR "
    "(bersaglio_tipo = 'tempo_lancio' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL)")
# le regole nuove con il valore di partenza (app/regole.py; app/seme/catalogo.json, sezione `regole`)
REGOLE = {"exp_fuggiti_fattore": 0.5, "intensita_partenza": 1.0}

md = sa.MetaData()
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("bersaglio_tipo", sa.String))
sessione_tavolo = sa.Table("sessione_tavolo", md, sa.Column("id", sa.Integer, primary_key=True),
                           sa.Column("presenza_dichiarata", sa.Boolean))
sessione_presenza = sa.Table("sessione_presenza", md, sa.Column("id", sa.Integer, primary_key=True),
                             sa.Column("sessione_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(colonna: str, valori) -> str:
    return f"{colonna} IN ({', '.join(repr(v) for v in valori)})"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0095."""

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


def _ha_tempo(conn) -> bool:
    """Il vincolo di `modificatore` conosce già `tempo_lancio`?"""
    return any(TEMPO in str(c.get("sqltext") or "") for c in sa.inspect(conn).get_check_constraints("modificatore"))


def _vincoli(conn, bersagli, coerente) -> None:
    with _Ricostruita(conn, "modificatore") as b:
        b.drop_constraint(b.f("ck_modificatore_bersaglio"), type_="check")
        b.drop_constraint(b.f("ck_modificatore_bersaglio_tipo"), type_="check")
        b.create_check_constraint(b.f("ck_modificatore_bersaglio_tipo"), _in("bersaglio_tipo", bersagli))
        b.create_check_constraint(b.f("ck_modificatore_bersaglio"), coerente)


# ---------------------------------------------------------------- il seme

def regole(conn) -> int:
    """Le regole nuove che mancano, con il valore di partenza. Ritorna quante ne ha scritte."""
    if "regola" not in _tabelle(conn):
        return 0
    presenti = set(conn.scalars(sa.select(regola.c.chiave)))
    nuove = [{"chiave": k, "valore": v} for k, v in REGOLE.items() if k not in presenti]
    if nuove:
        conn.execute(sa.insert(regola), nuove)
    return len(nuove)


def presenze(conn) -> int:
    """D444: le sessioni con righe di presenza hanno dichiarato chi era al tavolo. Ritorna quante."""
    if "presenza_dichiarata" not in _colonne(conn, "sessione_tavolo") or "sessione_presenza" not in _tabelle(conn):
        return 0
    ids = set(conn.scalars(sa.select(sessione_presenza.c.sessione_id).distinct()))
    if not ids:
        return 0
    return conn.execute(sessione_tavolo.update().where(sessione_tavolo.c.id.in_(ids),
                                                       sessione_tavolo.c.presenza_dichiarata.is_(False))
                        .values(presenza_dichiarata=True)).rowcount


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "modificatore" in tabelle and not _ha_tempo(conn):
        _vincoli(conn, BERSAGLI, BERSAGLIO_COERENTE)
    if "sessione_tavolo" in tabelle and "presenza_dichiarata" not in _colonne(conn, "sessione_tavolo"):
        with op.batch_alter_table("sessione_tavolo") as b:
            b.add_column(sa.Column("presenza_dichiarata", sa.Boolean(), nullable=False, server_default="0"))
    n = presenze(conn)
    if n:
        log.info("0103: %d sessioni con la presenza dichiarata.", n)
    regole(conn)


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "sessione_tavolo" in tabelle and "presenza_dichiarata" in _colonne(conn, "sessione_tavolo"):
        with _Ricostruita(conn, "sessione_tavolo") as b:
            b.drop_column("presenza_dichiarata")
    if "modificatore" in tabelle and _ha_tempo(conn):
        tolti = conn.execute(modificatore.delete().where(modificatore.c.bersaglio_tipo == TEMPO)).rowcount
        if tolti:
            log.warning("0103 indietro: tolte %d righe di modificatore sul tempo di lancio.", tolti)
        _vincoli(conn, BERSAGLI_PRIMA, BERSAGLIO_COERENTE_PRIMA)
