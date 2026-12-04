"""Il backlash dai dati (D391; supera la scelta 252 e in parte la 269).

Revisione 0095 (precedente: 0094).
- **Espandi** `modificatore`: `bersaglio_tipo` prende un valore nuovo, `rischio_backlash` (i punti di rischio di
  backlash di chi lancia, senza colonna di bersaglio). I due vincoli `bersaglio_tipo` e `bersaglio` si riscrivono; la
  tabella si ricostruisce tenendo il contatore degli id (AUTOINCREMENT).
- **Espandi** `uso_abilita`: la colonna `backlash` (JSON, vuota): ciò che il programma ha calcolato al lancio (punti,
  fattori, probabilità, gravità, la fascia come status per id, il tiro, se è avvenuto e ciò che aveva calcolato).
- **Regole** (D26): nascono le regole del backlash con il loro valore di partenza, se mancano (`REGOLE`, le stesse di
  app/regole.py: un test le confronta). Un valore già scelto non si tocca.
- **Il seme del catalogo** (`semina`, solo su un DB che ha già il catalogo degli status; su un DB vuoto lo usa il
  seed dell'app dopo gli status di partenza, app/backlash.py):
  - le cinque **fasce** come status, ognuno con il flag della sua fascia (`backlash_minore` … `backlash_catastrofico`)
    e i testi della tabella di Magic.txt come descrizione; nessun modificatore;
  - quattro **status situazionali** con una riga `rischio_backlash` (somma): fatica magica +1, turbamento emotivo +1,
    concentrazione spezzata +3, zona antimagia +2;
  - l'abilità passiva **«Protezione dal backlash»** con una riga −1.
  Una voce che c'è già con quel nome (dello stesso tipo) non si tocca: è del Master. Le fasce si riconoscono dal flag.
Nessuna conversione: gli usi di prima restano senza backlash.

Idempotente. Tornando indietro (`downgrade`): **si perdono** le righe con il bersaglio `rischio_backlash` (il registro
dice quante) e i flag delle fasce (il programma di prima non li conosce); gli status e la passiva restano, senza; la
colonna `backlash` si toglie; le regole restano (il programma di prima non le legge).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0095'
down_revision = '0094'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RISCHIO = "rischio_backlash"
BERSAGLI_PRIMA = ('statistica', 'derivata', 'risorsa_max', 'potenza', 'usi_ricarica', 'costo', 'intensita_status',
                  'contributo')
BERSAGLI = (*BERSAGLI_PRIMA, RISCHIO)
# il vincolo com'è dalla revisione 0037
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
    "AND risorsa_id IS NULL AND derivata IS NULL AND abilita_id IS NULL)")
BERSAGLIO_COERENTE = BERSAGLIO_COERENTE_PRIMA + (
    " OR "
    "(bersaglio_tipo = 'rischio_backlash' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL)")

# D26: i valori di partenza delle regole del backlash (gli stessi di app/regole.py)
REGOLE = {"backlash_peso_scarto": 1.0, "backlash_peso_sfera_pura": 2.0, "backlash_peso_coppia_pericolosa": 2.0,
          "backlash_peso_coppia_debole": 1.0, "backlash_pct_per_punto": 10.0, "backlash_molt_livello": 2.0,
          "backlash_base": 0.0, "backlash_fascia_minore_max": 8.0, "backlash_fascia_moderato_max": 15.0,
          "backlash_fascia_maggiore_max": 20.0, "backlash_fascia_grave_max": 25.0}
# Le fasce (rules.BACKLASH_FASCE): {chiave: (nome, descrizione, durata suggerita in secondi o None = perenne)}. I testi
# sono quelli della tabella del backlash di Magic.txt; la durata suggerita è la più lunga che il testo dice (D26)
FASCE = {
    "minore": ("Backlash minore", "Mal di testa o nausea, piccole fughe dell'elemento (scintille, brina). "
               "Dura 1–10 minuti.", 600),
    "moderato": ("Backlash moderato", "L'incantesimo rimbalza sul mago o produce un effetto casuale; drenaggio "
                 "temporaneo. Dura 1–24 ore.", 86400),
    "maggiore": ("Backlash maggiore", "Ferita seria al mago, danni magici all'ambiente, piccola alterazione "
                 "permanente. Dura 1–7 giorni.", 604800),
    "grave": ("Backlash grave", "Ferita mortale, area vasta colpita, cicatrice magica permanente.", None),
    "catastrofico": ("Backlash catastrofico", "Morte, pietrificazione o follia; squarcio nella realtà, zona di "
                     "pericolo magico.", None),
}
FLAG_FASCIA = "backlash_"
# I fattori situazionali di prima (la Forgia), ora status con una riga `rischio_backlash`: {nome: (descrizione, punti)}
SITUAZIONALI = {
    "Fatica magica": ("Molti incantesimi in poco tempo: +1 al rischio di backlash.", 1.0),
    "Turbamento emotivo": ("Stress, rabbia o paura: +1 al rischio di backlash.", 1.0),
    "Concentrazione spezzata": ("Il lancio è stato interrotto: +3 al rischio di backlash.", 3.0),
    "Zona antimagia": ("Il luogo ostacola la magia: +2 al rischio di backlash. Un campo antimagia vero sopprime "
                       "l'incantesimo.", 2.0),
}
PROTEZIONE = ("Protezione dal backlash", "Una protezione presa prima del lancio: −1 al rischio di backlash.", -1.0)

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
                  sa.Column("polarita", sa.String), sa.Column("durata_suggerita_s", sa.Integer),
                  sa.Column("dispellabile", sa.Boolean))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("tipo", sa.String), sa.Column("valore", sa.Float))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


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
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0094."""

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


def _ha_rischio(conn) -> bool:
    """Il vincolo di `modificatore` conosce già `rischio_backlash`?"""
    return any(RISCHIO in str(c.get("sqltext") or "") for c in sa.inspect(conn).get_check_constraints("modificatore"))


def _vincoli(conn, bersagli, coerente) -> None:
    with _Ricostruita(conn, "modificatore") as b:
        b.drop_constraint(b.f("ck_modificatore_bersaglio"), type_="check")
        b.drop_constraint(b.f("ck_modificatore_bersaglio_tipo"), type_="check")
        b.create_check_constraint(b.f("ck_modificatore_bersaglio_tipo"), _in("bersaglio_tipo", bersagli))
        b.create_check_constraint(b.f("ck_modificatore_bersaglio"), coerente)


# ---------------------------------------------------------------- il seme

def regole(conn) -> int:
    """Le regole del backlash che mancano, con il valore di partenza. Ritorna quante ne ha scritte."""
    if "regola" not in _tabelle(conn):
        return 0
    presenti = set(conn.scalars(sa.select(regola.c.chiave)))
    nuove = [{"chiave": k, "valore": v} for k, v in REGOLE.items() if k not in presenti]
    if nuove:
        conn.execute(sa.insert(regola), nuove)
    return len(nuove)


def _voce(conn, tipo: str, sottotipo: str, nome: str, descrizione: str, ora: str) -> tuple[int, bool]:
    """(id, nuova): la voce con quel nome (stesso tipo e sottotipo) se c'è già, altrimenti nuova e definita."""
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo,
                                                 voce.c.nome_norm == norm(nome)))
    if vid is not None:
        return vid, False
    return conn.execute(voce.insert().values(tipo=tipo, sottotipo=sottotipo, nome=nome, nome_norm=norm(nome),
                                             descrizione=descrizione, stato="definita", created_at=ora,
                                             updated_at=ora, version=1)).inserted_primary_key[0], True


def _flag(conn, vid: int, f: str) -> None:
    if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == f)) is None:
        conn.execute(voce_flag.insert().values(voce_id=vid, flag=f, valore=None))


def fascia(conn, chiave: str) -> int | None:
    """Lo status della fascia: il primo senza genitore con il flag della fascia (lo status di base del flag)."""
    return conn.scalar(sa.select(status.c.voce_id).join(voce_flag, voce_flag.c.voce_id == status.c.voce_id)
                       .where(voce_flag.c.flag == FLAG_FASCIA + chiave, status.c.parent_id.is_(None))
                       .order_by(status.c.voce_id).limit(1))


def _status(conn, nome: str, descrizione: str, ora: str, durata_s: int | None = None) -> tuple[int, bool]:
    """(id, nuovo): lo status con quel nome; nuovo (cattivo, senza genitore) se manca."""
    sid, nuova = _voce(conn, "status", "", nome, descrizione, ora)
    if conn.scalar(sa.select(status.c.voce_id).where(status.c.voce_id == sid)) is None:
        conn.execute(status.insert().values(voce_id=sid, parent_id=None, polarita="cattivo",
                                            durata_suggerita_s=durata_s, dispellabile=True))
        return sid, True
    return sid, nuova


def semina(conn) -> dict:
    """Le fasce, gli status situazionali e la protezione (D391), se mancano. Solo su un DB che ha già il catalogo degli
    status; è anche ciò che usa l'app su un DB nuovo (app/backlash.py, `assicura_seed`). Ritorna {fasce {chiave: id},
    situazionali {nome: id}, protezione (id)}; vuoto se il catalogo degli status non c'è ancora."""
    if not {"status", "voce", "voce_flag", "modificatore", "abilita"} <= _tabelle(conn) \
            or not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return {}
    ora = _ora()
    fasce = {}
    for k, (nome, descrizione, durata) in FASCE.items():
        sid = fascia(conn, k)
        if sid is None:
            sid, _ = _status(conn, nome, descrizione, ora, durata)
            _flag(conn, sid, FLAG_FASCIA + k)
        fasce[k] = sid
    situazionali = {}
    for nome, (descrizione, punti) in SITUAZIONALI.items():
        sid, nuovo = _status(conn, nome, descrizione, ora)
        if nuovo:
            conn.execute(modificatore.insert().values(voce_id=sid, bersaglio_tipo=RISCHIO, tipo="somma", valore=punti))
        situazionali[nome] = sid
    nome, descrizione, punti = PROTEZIONE
    pid, nuova = _voce(conn, "abilita", "passiva", nome, descrizione, ora)
    if conn.scalar(sa.select(abilita.c.voce_id).where(abilita.c.voce_id == pid)) is None:
        conn.execute(abilita.insert().values(voce_id=pid, sottotipo="passiva", mech=sa.null(), mech_versione=1))
        nuova = True
    if nuova:
        conn.execute(modificatore.insert().values(voce_id=pid, bersaglio_tipo=RISCHIO, tipo="somma", valore=punti))
    return {"fasce": fasce, "situazionali": situazionali, "protezione": pid}


# ---------------------------------------------------------------- upgrade / downgrade

def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "modificatore" in tabelle and not _ha_rischio(conn):
        _vincoli(conn, BERSAGLI, BERSAGLIO_COERENTE)
    if "uso_abilita" in tabelle and "backlash" not in _colonne(conn, "uso_abilita"):
        with op.batch_alter_table("uso_abilita", schema=None) as b:
            b.add_column(sa.Column("backlash", sa.JSON(), nullable=True))
    regole(conn)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "modificatore" in tabelle and _ha_rischio(conn):
        tolti = conn.execute(modificatore.delete().where(modificatore.c.bersaglio_tipo == RISCHIO)).rowcount
        if tolti:
            log.warning("D391 (0095): %s modificatori sul rischio di backlash tolti (il programma di prima non conosce "
                        "quel bersaglio).", tolti)
        _vincoli(conn, BERSAGLI_PRIMA, BERSAGLIO_COERENTE_PRIMA)
    if "voce_flag" in tabelle:
        via = conn.execute(voce_flag.delete().where(voce_flag.c.flag.in_([FLAG_FASCIA + k for k in FASCE]))).rowcount
        if via:
            log.warning("D391 (0095): %s flag delle fasce del backlash tolti; gli status restano.", via)
    if "uso_abilita" in tabelle and "backlash" in _colonne(conn, "uso_abilita"):
        with _Ricostruita(conn, "uso_abilita") as b:
            b.drop_column("backlash")
