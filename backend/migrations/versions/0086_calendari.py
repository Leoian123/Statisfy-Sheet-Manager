"""I calendari (D261, D379, D380; studio del calendario, passo 1): come si legge l'orologio della campagna.

Revisione 0086 (precedente: 0085).
- **`voce.tipo` ammette `calendario`** (la tabella `voce` si ricostruisce con il vincolo nuovo, come nella 0078; le
  righe e il contatore degli id restano).
- **`calendario`**: una voce del catalogo che dice come si legge l'orologio (secondi di gioco dall'apertura
  dell'MMO, D269): il `rapporto` (`rapporto_num` / `rapporto_den` secondi del calendario per secondo di gioco: 1/1
  per Aethermoor, 1/3 per il mondo reale della finzione, dove un'ora reale vale tre ore di gioco), la **data
  all'apertura dell'MMO** (`inizio_anno`, `inizio_giorno` dell'anno da 0, `inizio_secondi` del giorno),
  `settimana_scarto` (il giorno della settimana del giorno 0 del calendario) e `principale` (quello con cui lo schermo
  scrive le date; uno solo, lo tiene l'app).
- **`calendario_mese`**, **`calendario_giorno`** (i giorni della settimana, anche nessuno), **`calendario_era`** (dal
  suo anno al suo anno, l'ultimo anche aperto), ciascuno con il suo ordine o il suo anno.
- **I due calendari di partenza** (D380, `semina_calendari`, che usa anche l'app su un DB nuovo):
  - «Calendario di Aethermoor», principale: dodici mesi da 30 giorni (D315), nessuna settimana, le ere
    dell'ambientazione (Genesi 0–500, Guerre Divine 500–800, Grande Alleanza 1200–1250, Era dei Regni 1250–1847);
    l'apertura dell'MMO è il primo giorno del 1844, l'anno corrente dell'ambientazione;
  - «Calendario del mondo reale»: un'ora reale vale tre ore di gioco, i dodici mesi del calendario civile (anno di
    365 giorni, senza bisestili), la settimana da lunedì; l'apertura è il 1° gennaio 2045, l'anno in cui Statisfy
    esce, una domenica.
  I nomi dei mesi di Aethermoor sono provvisori: l'ambientazione non li dice, il Master li cambia (D26).

Idempotente: il vincolo solo se non ammette già il tipo, le tabelle solo se mancano, un calendario di partenza solo se
non ce n'è uno con quel nome (e principale solo se nessuno lo è già).

All'indietro: le tabelle si tolgono, con le voci `calendario` (e i loro altri nomi e flag), e il vincolo torna quello
della 0085.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0086'
down_revision = '0085'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPO = "calendario"
GIORNO_S = 86400

MESI_AETHERMOOR = tuple((n, 30) for n in (
    "Primo mese", "Secondo mese", "Terzo mese", "Quarto mese", "Quinto mese", "Sesto mese", "Settimo mese",
    "Ottavo mese", "Nono mese", "Decimo mese", "Undicesimo mese", "Dodicesimo mese"))
ERE_AETHERMOOR = (("Era della Genesi", 0, 500), ("Guerre Divine", 500, 800), ("Grande Alleanza", 1200, 1250),
                  ("Era dei Regni", 1250, 1847))
MESI_REALI = (("gennaio", 31), ("febbraio", 28), ("marzo", 31), ("aprile", 30), ("maggio", 31), ("giugno", 30),
              ("luglio", 31), ("agosto", 31), ("settembre", 30), ("ottobre", 31), ("novembre", 30), ("dicembre", 31))
SETTIMANA_REALE = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
ANNO_REALE = 2045


def _scarto_reale() -> int:
    """Il giorno 0 del calendario reale (anni da 365 giorni dall'anno 0) cade di modo che il 1° gennaio 2045 sia una
    domenica (l'indice 6 della settimana da lunedì)."""
    return (6 - (ANNO_REALE * 365) % 7) % 7


# Il seme (D380): nome, descrizione, principale, (num, den), inizio (anno, giorno, secondi), mesi, settimana, scarto,
# ere
CALENDARI = (
    ("Calendario di Aethermoor",
     "Il tempo del mondo del gioco: ere e anni dell'ambientazione. L'apertura dell'MMO cade nel 1844.",
     True, (1, 1), (1844, 0, 0), MESI_AETHERMOOR, (), 0, ERE_AETHERMOOR),
    ("Calendario del mondo reale",
     "Il tempo dei giocatori nella finzione: un'ora reale vale tre ore di gioco. Statisfy esce nel 2045.",
     False, (1, 3), (ANNO_REALE, 0, 0), MESI_REALI, SETTIMANA_REALE, _scarto_reale(), ()),
)


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0086", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R70 = _revisione("0070_organizzazioni.py")

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("voce_id", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
calendario = sa.Table(
    "calendario", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("principale", sa.Boolean),
    sa.Column("rapporto_num", sa.Integer), sa.Column("rapporto_den", sa.Integer), sa.Column("inizio_anno", sa.Integer),
    sa.Column("inizio_giorno", sa.Integer), sa.Column("inizio_secondi", sa.Integer),
    sa.Column("settimana_scarto", sa.Integer))
mese = sa.Table("calendario_mese", md, sa.Column("id", sa.Integer, primary_key=True),
                sa.Column("calendario_id", sa.Integer), sa.Column("ordine", sa.Integer), sa.Column("nome", sa.String),
                sa.Column("giorni", sa.Integer))
giorno = sa.Table("calendario_giorno", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("calendario_id", sa.Integer), sa.Column("ordine", sa.Integer),
                  sa.Column("nome", sa.String))
era = sa.Table("calendario_era", md, sa.Column("id", sa.Integer, primary_key=True),
               sa.Column("calendario_id", sa.Integer), sa.Column("nome", sa.String),
               sa.Column("dall_anno", sa.Integer), sa.Column("all_anno", sa.Integer))


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


# ---------------------------------------------------------------- il seme

def semina_calendari(conn) -> int:
    """**I calendari di partenza** (D380): quelli che mancano (per nome) nascono con mesi, settimana ed ere; quelli che
    ci sono restano come li ha lasciati il Master. Il primo diventa principale solo se nessuno lo è. Ritorna quanti ne
    nascono."""
    fatti, ora = 0, _ora()
    for nome, descr, principale, (num, den), (anno, gg, ss), mesi, settimana, scarto, ere in CALENDARI:
        if conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == TIPO, voce.c.nome_norm == R67.norm(nome))):
            continue
        c_principale = principale and conn.scalar(
            sa.select(calendario.c.voce_id).where(calendario.c.principale.is_(True))) is None
        vid = R67._voce(conn, TIPO, nome, descr, ora)
        conn.execute(calendario.insert().values(
            voce_id=vid, principale=bool(c_principale), rapporto_num=num, rapporto_den=den, inizio_anno=anno,
            inizio_giorno=gg, inizio_secondi=ss, settimana_scarto=scarto))
        for i, (n, g) in enumerate(mesi):
            conn.execute(mese.insert().values(calendario_id=vid, ordine=i, nome=n, giorni=g))
        for i, n in enumerate(settimana):
            conn.execute(giorno.insert().values(calendario_id=vid, ordine=i, nome=n))
        for n, da, a in ere:
            conn.execute(era.insert().values(calendario_id=vid, nome=n, dall_anno=da, all_anno=a))
        fatti += 1
    return fatti


# ---------------------------------------------------------------- le tabelle

def _crea_tabelle(conn) -> None:
    t = _tabelle(conn)
    fk, pk, uq, ck = R67._fk, R67._pk, R67._uq, R67._ck
    if "calendario" not in t:
        n = "calendario"
        op.create_table(n, sa.Column("voce_id", sa.Integer(), nullable=False),
                        sa.Column("principale", sa.Boolean(), nullable=False, server_default="0"),
                        sa.Column("rapporto_num", sa.Integer(), nullable=False, server_default="1"),
                        sa.Column("rapporto_den", sa.Integer(), nullable=False, server_default="1"),
                        sa.Column("inizio_anno", sa.Integer(), nullable=False, server_default="0"),
                        sa.Column("inizio_giorno", sa.Integer(), nullable=False, server_default="0"),
                        sa.Column("inizio_secondi", sa.Integer(), nullable=False, server_default="0"),
                        sa.Column("settimana_scarto", sa.Integer(), nullable=False, server_default="0"),
                        ck(n, "rapporto", "rapporto_num >= 1 AND rapporto_den >= 1"),
                        ck(n, "inizio", "inizio_anno >= 0 AND inizio_giorno >= 0 AND inizio_secondi >= 0 "
                                        "AND inizio_secondi < 86400"),
                        ck(n, "settimana_scarto", "settimana_scarto >= 0"),
                        fk(n, "voce_id", "voce"), pk(n, "voce_id"))
    for n, nome_l, extra in (("calendario_mese", 40, True), ("calendario_giorno", 40, False)):
        if n in t:
            continue
        colonne = [R67._id(), sa.Column("calendario_id", sa.Integer(), nullable=False),
                   sa.Column("ordine", sa.Integer(), nullable=False),
                   sa.Column("nome", sa.String(length=nome_l), nullable=False)]
        vincoli = [ck(n, "ordine", "ordine >= 0")]
        if extra:
            colonne.append(sa.Column("giorni", sa.Integer(), nullable=False))
            vincoli.append(ck(n, "giorni", "giorni >= 1 AND giorni <= 1000"))
        op.create_table(n, *colonne, *vincoli, fk(n, "calendario_id", "calendario", "voce_id", "CASCADE"), pk(n),
                        uq(n, "calendario_id", "ordine"), uq(n, "calendario_id", "nome"), sqlite_autoincrement=True)
        R67._indici(n, "calendario_id")
    if "calendario_era" not in t:
        n = "calendario_era"
        op.create_table(n, R67._id(), sa.Column("calendario_id", sa.Integer(), nullable=False),
                        sa.Column("nome", sa.String(length=80), nullable=False),
                        sa.Column("dall_anno", sa.Integer(), nullable=False),
                        sa.Column("all_anno", sa.Integer(), nullable=True),
                        ck(n, "anni", "dall_anno >= 0 AND (all_anno IS NULL OR all_anno > dall_anno)"),
                        fk(n, "calendario_id", "calendario", "voce_id", "CASCADE"), pk(n),
                        uq(n, "calendario_id", "nome"), uq(n, "calendario_id", "dall_anno"),
                        sqlite_autoincrement=True)
        R67._indici(n, "calendario_id")


def upgrade() -> None:
    conn = op.get_bind()
    if "voce" not in _tabelle(conn):
        return
    tipi = R70._tipi_voce_ora(conn)
    if tipi and TIPO not in tipi:
        R67._tipi_voce(conn, tipi + [TIPO])
    _crea_tabelle(conn)
    nati = semina_calendari(conn)
    if nati:
        log.info("Revisione 0086: %d calendari di partenza.", nati)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    for n in ("calendario_era", "calendario_giorno", "calendario_mese", "calendario"):
        if n in t:
            op.drop_table(n)
    ids = list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == TIPO)))
    if ids:
        conn.execute(sa.delete(voce_alias).where(voce_alias.c.voce_id.in_(ids)))
        if "voce_flag" in t:
            conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id.in_(ids)))
        conn.execute(sa.delete(voce).where(voce.c.id.in_(ids)))
        log.info("Revisione 0086 all'indietro: tolti %d calendari.", len(ids))
    tipi = R70._tipi_voce_ora(conn)
    if TIPO in tipi:
        R67._tipi_voce(conn, [x for x in tipi if x != TIPO])
