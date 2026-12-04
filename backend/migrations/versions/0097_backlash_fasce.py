"""Il backlash, seconda parte: ciò che fa ogni fascia, il tetto, la protezione per l'intensità (D395; 2026-12-04).

Revisione 0097 (precedente: 0096).
- **Espandi** `modificatore`:
  - `tipo` prende un valore nuovo, `tetto` (applicato per ultimo nella funzione unica, D17: il valore non supera quel
    numero; vale per ogni bersaglio);
  - la colonna `fattore_intensita` (Float, vuota): solo per una riga senza valore, che vale l'intensità della fonte ×
    questo fattore (vuoto = 1). Un vincolo nuovo lo dice (`fattore_intensita IS NULL OR valore IS NULL`).
  La tabella si ricostruisce tenendo il contatore degli id (AUTOINCREMENT), come la 0095.
- **Il seme del catalogo** (`semina`, solo su un DB che ha già il catalogo degli status; su un DB vuoto lo usa il seed
  dell'app dopo la 0095 e la 0096, app/backlash.py):
  - **ciò che fa ogni fascia** quando il backlash avviene, nel valore del flag della fascia sullo status (`voce_flag`,
    D395): minore {lancio 1}, moderato {lancio 0,5, danno 1}, maggiore {lancio 0, danno 2}, grave {lancio 0,
    danno 3}, catastrofico {lancio 0, a_terra}. `lancio` = quanto dell'incantesimo va (1 va, 0 fallisce), `danno` =
    il danno a chi lancia per la gravità. Un flag che ha già un valore non si tocca: è del Master;
  - **i malus delle fasce**: righe sulla precisione (minore −5%, moderato −10%, maggiore −15%, grave −20%, la
    cicatrice: lo status grave non ha durata), solo su una fascia che non ha ancora righe;
  - **«Apoteosi»**: la sua riga «imposta 0» sul rischio di backlash diventa «tetto 0» (il backlash non può avvenire,
    qualunque altro fattore ci sia; supera il punto aperto di D394);
  - **«Protezione dal backlash»**: la riga «−1» fissa diventa una riga senza valore con fattore −1 (toglie
    l'intensità con cui è concessa).
  Le righe si cambiano solo se sono ancora quelle del seme: una riga cambiata dal Master non si tocca.
Nessuna conversione degli usi.

Idempotente. Tornando indietro (`downgrade`): **si perdono** il tipo `tetto` (le righe diventano `imposta` con lo
stesso valore: per «Apoteosi» si torna a «imposta 0») e il fattore dell'intensità (una riga con un fattore prende il
fattore come valore, come con intensità 1: la protezione torna −1); il registro dice quante. Il valore dei flag delle
fasce e i malus restano: il programma di prima non li legge, o li legge come ogni riga.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata

from alembic import op
import sqlalchemy as sa


revision = '0097'
down_revision = '0096'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RISCHIO = "rischio_backlash"
TIPI_PRIMA = ("imposta", "somma", "aumenta")
TIPI = (*TIPI_PRIMA, "tetto")
FATTORE_VINCOLO = "fattore_intensita IS NULL OR valore IS NULL"
FLAG_FASCIA = "backlash_"
# D395: ciò che fa ogni fascia (il valore del suo flag) e i malus (righe sulla precisione, `aumenta`)
EFFETTI = {"minore": {"lancio": 1.0, "danno": 0.0},
           "moderato": {"lancio": 0.5, "danno": 1.0},
           "maggiore": {"lancio": 0.0, "danno": 2.0},
           "grave": {"lancio": 0.0, "danno": 3.0},
           "catastrofico": {"lancio": 0.0, "danno": 0.0, "a_terra": True}}
MALUS = {"minore": -5.0, "moderato": -10.0, "maggiore": -15.0, "grave": -20.0}
MALUS_DERIVATA = "precisione"
APOTEOSI = "Apoteosi"
PROTEZIONE = "Protezione dal backlash"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("derivata", sa.String), sa.Column("tipo", sa.String), sa.Column("valore", sa.Float))
# la colonna nuova, solo per chi la legge o la scrive dopo l'espansione
modificatore_f = sa.Table("modificatore", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("bersaglio_tipo", sa.String), sa.Column("tipo", sa.String),
                          sa.Column("valore", sa.Float), sa.Column("fattore_intensita", sa.Float))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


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


def _espansa(conn) -> bool:
    return "fattore_intensita" in _colonne(conn, "modificatore")


# ---------------------------------------------------------------- il seme

def _fascia(conn, chiave: str) -> int | None:
    """Lo status della fascia: il primo senza genitore con il flag della fascia (lo status di base del flag)."""
    return conn.scalar(sa.select(status.c.voce_id).join(voce_flag, voce_flag.c.voce_id == status.c.voce_id)
                       .where(voce_flag.c.flag == FLAG_FASCIA + chiave, status.c.parent_id.is_(None))
                       .order_by(status.c.voce_id).limit(1))


def _voce(conn, tipo: str, sottotipo: str, nome: str) -> int | None:
    return conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo,
                                                  voce.c.nome_norm == norm(nome)).order_by(voce.c.id).limit(1))


def semina(conn) -> dict:
    """Ciò che fa ogni fascia (il valore del flag), i malus delle fasce, «Apoteosi» con il tetto e la protezione per
    l'intensità (D395), dove sono ancora quelli del seme. Solo su un DB che ha già il catalogo degli status e la
    colonna `fattore_intensita`; è anche ciò che usa l'app su un DB nuovo (app/backlash.py, `assicura_seed`). Ritorna
    {fasce {chiave: id}} delle fasce trovate; vuoto se il catalogo non c'è ancora."""
    if not {"status", "voce", "voce_flag", "modificatore"} <= _tabelle(conn) or not _espansa(conn) \
            or not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return {}
    fasce = {}
    for k, effetto in EFFETTI.items():
        sid = _fascia(conn, k)
        if sid is None:
            continue
        fasce[k] = sid
        flag = FLAG_FASCIA + k
        if conn.scalar(sa.select(voce_flag.c.valore).where(voce_flag.c.voce_id == sid, voce_flag.c.flag == flag)) is None:
            conn.execute(voce_flag.update().where(voce_flag.c.voce_id == sid, voce_flag.c.flag == flag)
                         .values(valore=dict(effetto)))
        if k in MALUS and not conn.scalar(sa.select(sa.func.count()).select_from(modificatore)
                                          .where(modificatore.c.voce_id == sid)):
            conn.execute(modificatore.insert().values(voce_id=sid, bersaglio_tipo="derivata", derivata=MALUS_DERIVATA,
                                                      tipo="aumenta", valore=MALUS[k]))
    apoteosi = _voce(conn, "status", "", APOTEOSI)
    if apoteosi is not None:
        conn.execute(modificatore.update().where(modificatore.c.voce_id == apoteosi,
                                                 modificatore.c.bersaglio_tipo == RISCHIO,
                                                 modificatore.c.tipo == "imposta", modificatore.c.valore == 0)
                     .values(tipo="tetto"))
    protezione = _voce(conn, "abilita", "passiva", PROTEZIONE)
    if protezione is not None:
        ids = list(conn.scalars(sa.select(modificatore.c.id).where(
            modificatore.c.voce_id == protezione, modificatore.c.bersaglio_tipo == RISCHIO,
            modificatore.c.tipo == "somma", modificatore.c.valore == -1)))
        if ids:
            conn.execute(modificatore_f.update().where(modificatore_f.c.id.in_(ids))
                         .values(valore=None, fattore_intensita=-1.0))
    return {"fasce": fasce}


# ---------------------------------------------------------------- upgrade / downgrade

def upgrade() -> None:
    conn = op.get_bind()
    if "modificatore" in _tabelle(conn) and not _espansa(conn):
        with _Ricostruita(conn, "modificatore") as b:
            b.add_column(sa.Column("fattore_intensita", sa.Float(), nullable=True))
            b.drop_constraint(b.f("ck_modificatore_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_modificatore_tipo"), _in("tipo", TIPI))
            b.create_check_constraint(b.f("ck_modificatore_fattore_intensita"), FATTORE_VINCOLO)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if "modificatore" not in _tabelle(conn) or not _espansa(conn):
        return
    tetti = conn.execute(modificatore_f.update().where(modificatore_f.c.tipo == "tetto").values(tipo="imposta")).rowcount
    if tetti:
        log.warning("D395 (0097): %s modificatori «tetto» tornano «imposta» con lo stesso valore (il programma di "
                    "prima non conosce il tetto).", tetti)
    righe = conn.execute(sa.select(modificatore_f.c.id, modificatore_f.c.fattore_intensita)
                         .where(modificatore_f.c.fattore_intensita.is_not(None))).all()
    for rid, f in righe:
        conn.execute(modificatore_f.update().where(modificatore_f.c.id == rid).values(valore=f, fattore_intensita=None))
    if righe:
        log.warning("D395 (0097): %s modificatori con un fattore dell'intensità prendono il fattore come valore (come "
                    "con intensità 1).", len(righe))
    with _Ricostruita(conn, "modificatore") as b:
        b.drop_constraint(b.f("ck_modificatore_fattore_intensita"), type_="check")
        b.drop_constraint(b.f("ck_modificatore_tipo"), type_="check")
        b.create_check_constraint(b.f("ck_modificatore_tipo"), _in("tipo", TIPI_PRIMA))
        b.drop_column("fattore_intensita")
