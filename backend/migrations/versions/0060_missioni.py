"""Le missioni (D244–D255; scelte tecniche 3850–3949).

Revisione 0060 (precedente: 0059).

- **Espandi**: le tabelle delle missioni, tutte per id (app/missioni.py è il solo che le legge e le scrive):
  `missione` (la definizione, D244), `missione_allegato` (le entità allegate), `missione_partecipazione` (un titolare
  che l'ha presa: un PG o un gruppo), `missione_membro` (chi era nel titolare all'apertura e alla chiusura, D251),
  `missione_obiettivo` (D245), `missione_finale` (D247, D248), `missione_condizione` (gli obiettivi che chiudono un
  finale), `missione_ricompensa` (probabili di un finale, vere di una partecipazione: D252) e `missione_conoscenza`
  (chi conosce, quando non è quello di partenza: D250).
- `gruppo_membro.capogruppo` (D251): vero su un membro, vuoto sugli altri; il vincolo unico su (gruppo, capogruppo)
  ne ammette uno solo per gruppo. La tabella si ricostruisce tenendo il contatore degli id.
- `tickets`: il tipo di decisione `missione` (D254): la missione che un giocatore propone entra nel canale unico.
- **Contrai** (D59, nessuna conversione): `characters.quests` (le quest scritte sulla scheda) e
  `campaigns.open_quests` (le quest della campagna) si tolgono. Il registro dice quante se ne perdono; restano nella
  copia del database fatta prima della migrazione. Le pagine del diario che allegavano una quest per nome la tengono
  com'era (un allegato è una fotografia).

Idempotente: ogni tabella si crea solo se manca, ogni colonna si aggiunge o si toglie solo se serve, il vincolo dei
tipi di decisione si cambia solo se non ha già `missione`.

Tornando indietro (`downgrade`): le tabelle delle missioni si tolgono (il registro dice quante missioni si perdono), il
capogruppo si perde, le richieste di tipo `missione` diventano richieste di contenuto, le due colonne tornano vuote
(il programma di prima riparte senza quest).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0060'
down_revision = '0059'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RARITA = ('comune', 'non_comune', 'raro', 'epico', 'unico', 'leggendario', 'mitico', 'divino')
TIPI_PRIMA = ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo',
              'class_up', 'incantesimo')
TIPI_DOPO = TIPI_PRIMA + ('missione',)
UN_PORTATORE = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"
UN_PROPRIETARIO = "(missione_id IS NULL) <> (partecipazione_id IS NULL)"
# l'ordine in cui si creano (le foreign key puntano solo a tabelle già create); si tolgono al contrario
TABELLE = ("missione", "missione_allegato", "missione_partecipazione", "missione_membro", "missione_obiettivo",
           "missione_finale", "missione_condizione", "missione_ricompensa", "missione_conoscenza")

md = sa.MetaData()
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("quests", sa.JSON))
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("open_quests", sa.JSON))
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("kind", sa.String),
                   sa.Column("decisione_tipo", sa.String))
missione = sa.Table("missione", md, sa.Column("id", sa.Integer, primary_key=True))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _vincoli(conn, tabella: str) -> dict[str, str]:
    return {c["name"]: c.get("sqltext") for c in sa.inspect(conn).get_check_constraints(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0053."""

    def __init__(self, conn, tabella: str, auto: bool = False):
        self.conn, self.tabella, self.auto = conn, tabella, auto

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella) if self.auto else None
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         **({"sqlite_autoincrement": True} if self.auto else {}))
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


def _fk(tabella: str, col: str, verso: str, ondelete: str | None = None) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint([col], [f"{verso}.id"], name=op.f(f"fk_{tabella}_{col}_{verso}"), ondelete=ondelete)


def _ck(tabella: str, nome: str, testo: str) -> sa.CheckConstraint:
    return sa.CheckConstraint(testo, name=op.f(f"ck_{tabella}_{nome}"))


def _uq(tabella: str, *colonne: str) -> sa.UniqueConstraint:
    return sa.UniqueConstraint(*colonne, name=op.f(f"uq_{tabella}_{'_'.join(colonne)}"))


def _indici(tabella: str, *colonne: str) -> None:
    for c in colonne:
        op.create_index(op.f(f"ix_{tabella}_{c}"), tabella, [c], unique=False)


def _id() -> sa.Column:
    return sa.Column("id", sa.Integer(), nullable=False)


def _pk(tabella: str) -> sa.PrimaryKeyConstraint:
    return sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{tabella}"))


def _testo(nome: str, n: int) -> sa.Column:
    return sa.Column(nome, sa.String(length=n), server_default="", nullable=False)


def _vero(nome: str, predefinito: str = "0") -> sa.Column:
    return sa.Column(nome, sa.Boolean(), server_default=predefinito, nullable=False)


def _intero(nome: str, nullable: bool = True, predefinito: str | None = None) -> sa.Column:
    return sa.Column(nome, sa.Integer(), server_default=predefinito, nullable=nullable)


def _momento(nome: str) -> sa.Column:
    return sa.Column(nome, sa.String(length=40), nullable=True)


def _crea(t: str) -> None:
    rar = "rarita IS NULL OR " + _in("rarita", RARITA)
    if t == "missione":
        op.create_table(
            t, _id(), sa.Column("titolo", sa.String(length=120), nullable=False),
            sa.Column("rarita", sa.String(length=20), nullable=True), _intero("livello_consigliato"),
            sa.Column("descrizione", sa.Text(), nullable=True), _intero("origine_pg_id"), _intero("origine_npc_id"),
            _testo("origine_nome", 120), _intero("max_chiusure"), _intero("max_per_titolare"), _vero("pubblica"),
            _testo("creata_at", 40),
            _ck(t, "rarita", rar),
            _ck(t, "livello_consigliato", "livello_consigliato IS NULL OR livello_consigliato >= 1"),
            _ck(t, "max_chiusure", "max_chiusure IS NULL OR max_chiusure >= 1"),
            _ck(t, "max_per_titolare", "max_per_titolare IS NULL OR max_per_titolare >= 1"),
            _ck(t, "origine", "origine_pg_id IS NULL OR origine_npc_id IS NULL"),
            _fk(t, "origine_npc_id", "npcs", "SET NULL"), _fk(t, "origine_pg_id", "characters", "SET NULL"),
            _pk(t), sqlite_autoincrement=True)
        _indici(t, "origine_npc_id", "origine_pg_id")
    elif t == "missione_allegato":
        op.create_table(
            t, _id(), _intero("missione_id", False), _intero("pg_id"), _intero("npc_id"), _intero("creatura_id"),
            _intero("voce_id"), _intero("ordine", False, "0"), _testo("nota", 200),
            _ck(t, "entita", "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) + "
                             "(voce_id IS NOT NULL) = 1"),
            _fk(t, "creatura_id", "creatura_istanza", "CASCADE"), _fk(t, "missione_id", "missione", "CASCADE"),
            _fk(t, "npc_id", "npcs", "CASCADE"), _fk(t, "pg_id", "characters", "CASCADE"), _fk(t, "voce_id", "voce"),
            _pk(t), _uq(t, "missione_id", "creatura_id"), _uq(t, "missione_id", "npc_id"),
            _uq(t, "missione_id", "pg_id"), _uq(t, "missione_id", "voce_id"), sqlite_autoincrement=True)
        _indici(t, "missione_id")
    elif t == "missione_partecipazione":
        op.create_table(
            t, _id(), _intero("missione_id", False), _intero("pg_id"), _intero("gruppo_id"),
            sa.Column("stato", sa.String(length=10), server_default="aperta", nullable=False),
            sa.Column("incassano", sa.String(length=10), nullable=True), _testo("aperta_at", 40), _momento("chiusa_at"),
            _intero("secondi_trascorsi", False, "0"), sa.Column("resoconto", sa.JSON(), nullable=True),
            _ck(t, "incassano", "incassano IS NULL OR " + _in("incassano", ("apertura", "chiusura"))),
            _ck(t, "stato", _in("stato", ("aperta", "chiusa"))),
            _ck(t, "titolare", "(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1"),
            _ck(t, "secondi_trascorsi", "secondi_trascorsi >= 0"),
            _fk(t, "gruppo_id", "gruppo", "CASCADE"), _fk(t, "missione_id", "missione", "CASCADE"),
            _fk(t, "pg_id", "characters", "CASCADE"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "gruppo_id", "missione_id", "pg_id", "stato")
    elif t == "missione_membro":
        op.create_table(
            t, _id(), _intero("partecipazione_id", False), sa.Column("momento", sa.String(length=10), nullable=False),
            _intero("pg_id"), _intero("npc_id"), _intero("creatura_id"), _testo("nome", 120),
            _ck(t, "momento", _in("momento", ("apertura", "chiusura"))), _ck(t, "portatore", UN_PORTATORE),
            _fk(t, "creatura_id", "creatura_istanza", "CASCADE"), _fk(t, "npc_id", "npcs", "CASCADE"),
            _fk(t, "partecipazione_id", "missione_partecipazione", "CASCADE"),
            _fk(t, "pg_id", "characters", "CASCADE"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "partecipazione_id")
    elif t == "missione_obiettivo":
        op.create_table(
            t, _id(), _intero("missione_id"), _intero("partecipazione_id"), _intero("ordine", False, "0"),
            sa.Column("testo", sa.String(length=300), nullable=False), _intero("conteggio_totale"),
            _intero("conteggio", False, "0"), _vero("segreto"), _momento("rivelato_at"), _momento("spuntato_at"),
            _testo("creato_at", 40),
            _ck(t, "proprietario", UN_PROPRIETARIO), _ck(t, "conteggio", "conteggio >= 0"),
            _ck(t, "conteggio_totale", "conteggio_totale IS NULL OR conteggio_totale >= 1"),
            _fk(t, "missione_id", "missione", "CASCADE"),
            _fk(t, "partecipazione_id", "missione_partecipazione", "CASCADE"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "missione_id", "partecipazione_id")
    elif t == "missione_finale":
        op.create_table(
            t, _id(), _intero("missione_id"), _intero("partecipazione_id"), _intero("ordine", False, "0"),
            sa.Column("titolo", sa.String(length=120), nullable=False),
            sa.Column("descrizione", sa.Text(), nullable=True), _vero("fallimento"), _intero("committente_pg_id"),
            _intero("committente_npc_id"), _vero("committente_mondo"), _testo("committente_nome", 120),
            _vero("segreto"), _momento("rivelato_at"), _intero("scadenza_s"), _intero("secondi_rimasti"),
            _momento("scaduto_at"), _vero("scadenza_vista"), _momento("raggiunto_at"), _intero("apre_missione_id"),
            _ck(t, "committente", "(committente_pg_id IS NOT NULL) + (committente_npc_id IS NOT NULL) + "
                                  "committente_mondo <= 1"),
            _ck(t, "proprietario", UN_PROPRIETARIO),
            _ck(t, "scadenza_s", "scadenza_s IS NULL OR scadenza_s >= 1"),
            _ck(t, "secondi_rimasti", "secondi_rimasti IS NULL OR secondi_rimasti >= 0"),
            _fk(t, "apre_missione_id", "missione", "SET NULL"), _fk(t, "committente_npc_id", "npcs", "SET NULL"),
            _fk(t, "committente_pg_id", "characters", "SET NULL"), _fk(t, "missione_id", "missione", "CASCADE"),
            _fk(t, "partecipazione_id", "missione_partecipazione", "CASCADE"), _pk(t), sqlite_autoincrement=True)
        _indici(t, "apre_missione_id", "committente_npc_id", "committente_pg_id", "missione_id", "partecipazione_id")
    elif t == "missione_condizione":
        op.create_table(
            t, _id(), _intero("finale_id", False), _intero("obiettivo_id", False),
            _fk(t, "finale_id", "missione_finale", "CASCADE"), _fk(t, "obiettivo_id", "missione_obiettivo", "CASCADE"),
            _pk(t), _uq(t, "finale_id", "obiettivo_id"), sqlite_autoincrement=True)
        _indici(t, "finale_id", "obiettivo_id")
    elif t == "missione_ricompensa":
        op.create_table(
            t, _id(), _intero("finale_id"), _intero("partecipazione_id"), _intero("ordine", False, "0"),
            _testo("testo", 200), _intero("voce_id"), sa.Column("rarita", sa.String(length=20), nullable=True),
            _intero("quantita"), _vero("per_ciascuno", "1"),
            _ck(t, "rarita", rar), _ck(t, "che_cosa", "testo <> '' OR voce_id IS NOT NULL"),
            _ck(t, "proprietario", "(finale_id IS NULL) <> (partecipazione_id IS NULL)"),
            _ck(t, "quantita", "quantita IS NULL OR quantita >= 1"),
            _fk(t, "finale_id", "missione_finale", "CASCADE"),
            _fk(t, "partecipazione_id", "missione_partecipazione", "CASCADE"), _fk(t, "voce_id", "voce"),
            _pk(t), sqlite_autoincrement=True)
        _indici(t, "finale_id", "partecipazione_id", "voce_id")
    elif t == "missione_conoscenza":
        op.create_table(
            t, _id(), _intero("pg_id", False), _intero("missione_id"), _intero("obiettivo_id"), _intero("finale_id"),
            sa.Column("conosce", sa.Boolean(), nullable=False),
            _ck(t, "elemento", "(missione_id IS NOT NULL) + (obiettivo_id IS NOT NULL) + (finale_id IS NOT NULL) = 1"),
            _fk(t, "finale_id", "missione_finale", "CASCADE"), _fk(t, "missione_id", "missione", "CASCADE"),
            _fk(t, "obiettivo_id", "missione_obiettivo", "CASCADE"), _fk(t, "pg_id", "characters", "CASCADE"),
            _pk(t), _uq(t, "pg_id", "finale_id"), _uq(t, "pg_id", "missione_id"), _uq(t, "pg_id", "obiettivo_id"),
            sqlite_autoincrement=True)
        _indici(t, "finale_id", "missione_id", "obiettivo_id", "pg_id")


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    # rieseguita dopo la 0083 (D373: chi conosce sta nella visione, `missione_conoscenza` non c'è più): non la rifà
    dopo_0083 = "visione" in t and "di_missione_id" in _colonne(conn, "visione")
    for nome in TABELLE:
        if nome not in t and not (nome == "missione_conoscenza" and dopo_0083):
            _crea(nome)
    if "gruppo_membro" in t and "capogruppo" not in _colonne(conn, "gruppo_membro"):
        with _Ricostruita(conn, "gruppo_membro", auto=True) as b:
            b.add_column(sa.Column("capogruppo", sa.Boolean(), nullable=True))
            b.create_check_constraint(b.f("ck_gruppo_membro_capogruppo"), "capogruppo IS NULL OR capogruppo = 1")
            b.create_unique_constraint(b.f("uq_gruppo_membro_gruppo_id_capogruppo"), ["gruppo_id", "capogruppo"])
    if "tickets" in t and "'missione'" not in str(_vincoli(conn, "tickets").get("ck_tickets_decisione_tipo") or ""):
        with _Ricostruita(conn, "tickets") as b:
            b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                      "decisione_tipo IS NULL OR " + _in("decisione_tipo", TIPI_DOPO))
    schede = "characters" in t and "quests" in _colonne(conn, "characters")
    campagna = "campaigns" in t and "open_quests" in _colonne(conn, "campaigns")
    if schede or campagna:
        n_schede = sum(len(q) for q in conn.scalars(sa.select(characters.c.quests)) if isinstance(q, list)) \
            if schede else 0
        n_campagna = sum(len(q) for q in conn.scalars(sa.select(campaigns.c.open_quests)) if isinstance(q, list)) \
            if campagna else 0
        if n_schede or n_campagna:
            log.warning("Missioni (D244, D59): si perdono %s quest scritte sulle schede e %s quest della campagna, "
                        "senza conversione. Restano nella copia del database fatta prima della migrazione; le "
                        "missioni si aprono di nuovo come entità.", n_schede, n_campagna)
    if schede:
        with _Ricostruita(conn, "characters") as b:
            b.drop_column("quests")
    if campagna:
        with _Ricostruita(conn, "campaigns") as b:
            b.drop_column("open_quests")


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    # Le colonne tornano vuote, con i vincoli di prima (NOT NULL, nessun predefinito nel database): il predefinito
    # serve solo a riempire le righe che ci sono, poi si toglie (come la 0049)
    for tabella, col in (("campaigns", "open_quests"), ("characters", "quests")):
        if tabella in t and col not in _colonne(conn, tabella):
            with _Ricostruita(conn, tabella) as b:
                b.add_column(sa.Column(col, sa.JSON(), nullable=False, server_default="[]"))
            with _Ricostruita(conn, tabella) as b:
                b.alter_column(col, existing_type=sa.JSON(), existing_nullable=False, server_default=None)
    if "tickets" in t and "'missione'" in str(_vincoli(conn, "tickets").get("ck_tickets_decisione_tipo") or ""):
        n = conn.execute(sa.update(tickets).where(tickets.c.decisione_tipo == "missione")
                         .values(kind="contenuto", decisione_tipo=None)).rowcount
        if n:
            log.warning("Missioni: %s richieste di missione diventano richieste di contenuto (il programma di prima "
                        "non sa deciderle).", n)
        with _Ricostruita(conn, "tickets") as b:
            b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                      "decisione_tipo IS NULL OR " + _in("decisione_tipo", TIPI_PRIMA))
    if "gruppo_membro" in t and "capogruppo" in _colonne(conn, "gruppo_membro"):
        with _Ricostruita(conn, "gruppo_membro", auto=True) as b:
            b.drop_constraint(b.f("uq_gruppo_membro_gruppo_id_capogruppo"), type_="unique")
            b.drop_constraint(b.f("ck_gruppo_membro_capogruppo"), type_="check")
            b.drop_column("capogruppo")
    if "missione" in t:
        n = conn.scalar(sa.select(sa.func.count()).select_from(missione)) or 0
        if n:
            log.warning("Missioni: %s missioni si perdono con le loro partecipazioni (il programma di prima non ha le "
                        "missioni).", n)
    for nome in reversed(TABELLE):
        if nome in t:
            op.drop_table(nome)
