"""I numeri del gioco, le derivate e le rarità diventano dati (D410, D412, D413; TRIZ C1, C2, C9; 2026-12-04).

Revisione 0101 (precedente: 0100).
- **Nuova** `rarita` (D413): la scala delle rarità come catalogo (chiave stabile, nome, ordine, danno base delle armi,
  moltiplicatore delle creature, ultimo livello per cui è la rarità tipica dell'arma). Il seme è quello di
  app/seme/catalogo.json (sezione `rarita`): gli otto gradini di prima con i loro numeri.
- **Ricostruite** le otto tabelle con una colonna `rarita` (`creatura`, `titolo`, `concessione`, `talento`,
  `pg_talento`, `classe`, `missione`, `missione_ricompensa`): il CHECK sul vocabolario chiuso diventa una foreign key
  verso `rarita.chiave`. Una rarità nuova del catalogo vale subito ovunque.
- **Nuova** `derivata` (D412): le statistiche derivate come voci del catalogo, con la formula come dato (un albero
  di espressione, app/derivate.py). Il seme (sezione `derivate`) riscrive le 20 derivate di prima con gli stessi numeri
  e gli stessi testi.
- **Le regole nuove** (D410, D26): i numeri della magia, della morte, della creazione e del level up, delle creature
  e di chi non ha statistiche, delle stime della Forgia e del motore che erano ancora nel codice. Si scrivono se
  mancano, con il valore di prima (sezione `regole` del seme).

Il seme si legge dal file del seme dell'app (D414): è la stessa fonte del seed di un DB nuovo, così i due coincidono.
Una modifica successiva a queste sezioni del file vale per i DB nuovi; per un DB esistente la porta una revisione
nuova.

Idempotente. Tornando indietro (`downgrade`): le otto tabelle riprendono il CHECK delle otto chiavi di prima (una
rarità aggiunta dal Master diventa vuota, o «comune» dove la colonna è obbligatoria, con un avviso nel log); si
tolgono `derivata`, `rarita` e le regole nuove. Il programma di prima ha i suoi numeri nel codice.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import json
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0101'
down_revision = '0100'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

SEME = Path(__file__).resolve().parents[2] / "app" / "seme" / "catalogo.json"
# Le otto chiavi della scala chiusa di prima (models._RARITA fino alla 0100): servono alla discesa
RARITA_DI_PRIMA = ("comune", "non_comune", "raro", "epico", "unico", "leggendario", "mitico", "divino")
# {tabella: (la colonna è obbligatoria, la tabella ha AUTOINCREMENT)}
CON_RARITA = {"creatura": (False, False), "titolo": (False, False), "concessione": (False, True),
              "talento": (False, False), "pg_talento": (False, True), "classe": (False, False),
              "missione": (True, True), "missione_ricompensa": (False, True)}
# D410: le regole nuove (le chiavi; i valori di partenza sono nel seme)
REGOLE_NUOVE = (
    "magia_costo_coefficiente", "magia_combinazione_costo", "magia_lancio_divisore", "magia_combinazione_tempo",
    "magia_ricarica_divisore", "magia_ricarica_minima", "magia_livello_massimo", "magia_metamagia_sfera",
    "magia_zona_sintonia", "miracolo_costo_coefficiente", "miracolo_potenza_grado", "morte_livello_protetto",
    "morte_livelli_persi", "morte_livelli_persi_tracotanza", "creazione_valore_base", "creazione_punti_bonus",
    "creazione_minimo", "livello_aumento_automatico", "livello_punti_liberi", "livello_talento_ogni",
    "creatura_danno_base", "creatura_danno_per_livello", "creatura_vita_base", "creatura_vita_per_livello",
    "taglia_fragile", "taglia_normale", "taglia_robusta", "scala_precisione", "scala_evasione_base",
    "scala_evasione_divisore", "scala_evasione_massima", "scala_critico", "scala_iniziativa_base",
    "scala_iniziativa_divisore", "scala_arma_min", "scala_arma_max", "difficolta_banale_max", "difficolta_facile_max",
    "difficolta_equilibrato_max", "difficolta_difficile_max", "difficolta_mortale_max", "bottino_tiri_max",
    "critico_moltiplicatore", "colpire_minimo", "colpire_massimo", "incantesimo_danno_min", "incantesimo_danno_max",
)
_COL_RARITA = ("chiave", "nome", "ordine", "arma_base_min", "arma_base_max", "molt_creatura", "fino_al_livello")
_COL_DERIVATA = ("chiave", "nome", "formato", "fonte", "ordine", "prima_delle_rigenerazioni", "solo_flag", "parametri",
                 "tetto", "formula", "testo", "coda_formula", "coda_spiegazione", "nota")
FORMATI = ("kg", "pct", "mult", "int", "int1", "dec", "permin")

md = sa.MetaData()
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
rarita = sa.Table("rarita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
                  sa.Column("nome", sa.String), sa.Column("ordine", sa.Integer), sa.Column("arma_base_min", sa.Float),
                  sa.Column("arma_base_max", sa.Float), sa.Column("molt_creatura", sa.Float),
                  sa.Column("fino_al_livello", sa.Integer))
derivata = sa.Table("derivata", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
                    sa.Column("nome", sa.String), sa.Column("formato", sa.String), sa.Column("fonte", sa.String),
                    sa.Column("ordine", sa.Integer), sa.Column("prima_delle_rigenerazioni", sa.Boolean),
                    sa.Column("solo_flag", sa.String), sa.Column("parametri", sa.JSON), sa.Column("tetto", sa.Float),
                    sa.Column("formula", sa.JSON), sa.Column("testo", sa.Text), sa.Column("coda_formula", sa.String),
                    sa.Column("coda_spiegazione", sa.String), sa.Column("nota", sa.Text))
sqlite_sequence = sa.Table("sqlite_sequence", md, sa.Column("name", sa.String), sa.Column("seq", sa.Integer))


def seme() -> dict:
    """Il file del seme dell'app (D414). Dalla revisione 0134 le rarità vi stanno fra le voci."""
    dati = json.loads(SEME.read_text(encoding="utf-8"))
    dati.setdefault("rarita", sorted(({"nome": v["nome"], **v["dati"]} for v in dati["voci"] if v["tipo"] == "rarita"),
                                     key=lambda r: r["ordine"]))
    return dati


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _fk(conn, tabella: str) -> set[str]:
    return {f["name"] for f in sa.inspect(conn).get_foreign_keys(tabella)}


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ck(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_check_constraints(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0100."""

    def __init__(self, conn, tabella: str, autoincrement: bool = True):
        self.conn, self.tabella, self.auto = conn, tabella, autoincrement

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


# ---------------------------------------------------------------- lo schema

def _crea_tabelle(conn) -> None:
    t = _tabelle(conn)
    if "rarita" not in t:
        op.create_table('rarita',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('chiave', sa.String(length=20), nullable=False),
            sa.Column('nome', sa.String(length=60), nullable=False),
            sa.Column('ordine', sa.Integer(), nullable=False),
            sa.Column('arma_base_min', sa.Float(), server_default='0', nullable=False),
            sa.Column('arma_base_max', sa.Float(), nullable=True),
            sa.Column('molt_creatura', sa.Float(), server_default='1', nullable=False),
            sa.Column('fino_al_livello', sa.Integer(), nullable=True),
            sa.CheckConstraint('arma_base_max IS NULL OR arma_base_max >= arma_base_min',
                               name=op.f('ck_rarita_arma_base_max')),
            sa.CheckConstraint('arma_base_min >= 0', name=op.f('ck_rarita_arma_base_min')),
            sa.CheckConstraint('fino_al_livello IS NULL OR fino_al_livello >= 0', name=op.f('ck_rarita_fino_al_livello')),
            sa.CheckConstraint('molt_creatura >= 0', name=op.f('ck_rarita_molt_creatura')),
            sa.CheckConstraint('ordine >= 1', name=op.f('ck_rarita_ordine')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_rarita')),
            sa.UniqueConstraint('chiave', name=op.f('uq_rarita_chiave')),
            sqlite_autoincrement=True)
    if "derivata" not in t:
        op.create_table('derivata',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('chiave', sa.String(length=40), nullable=False),
            sa.Column('nome', sa.String(length=120), nullable=False),
            sa.Column('formato', sa.String(length=10), nullable=False),
            sa.Column('fonte', sa.String(length=200), server_default='Regole', nullable=False),
            sa.Column('ordine', sa.Integer(), server_default='0', nullable=False),
            sa.Column('prima_delle_rigenerazioni', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('solo_flag', sa.String(length=40), nullable=True),
            sa.Column('parametri', sa.JSON(), nullable=False),
            sa.Column('tetto', sa.Float(), nullable=True),
            sa.Column('formula', sa.JSON(), nullable=False),
            sa.Column('testo', sa.Text(), nullable=True),
            sa.Column('coda_formula', sa.String(length=60), server_default='', nullable=False),
            sa.Column('coda_spiegazione', sa.String(length=60), server_default='', nullable=False),
            sa.Column('nota', sa.Text(), nullable=True),
            sa.CheckConstraint("formato IN (" + ", ".join(f"'{x}'" for x in FORMATI) + ")",
                               name=op.f('ck_derivata_formato')),
            sa.CheckConstraint('tetto IS NULL OR tetto >= 0', name=op.f('ck_derivata_tetto')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_derivata')),
            sa.UniqueConstraint('chiave', name=op.f('uq_derivata_chiave')),
            sqlite_autoincrement=True)


def semina(conn, dati: dict | None = None) -> dict:
    """Le rarità, le derivate e le regole nuove del seme che mancano (per chiave). Ritorna quante ne ha scritte."""
    dati = dati or seme()
    t = _tabelle(conn)
    n = {"rarita": 0, "derivate": 0, "regole": 0}
    if "rarita" in t:
        presenti = set(conn.scalars(sa.select(rarita.c.chiave)))
        nuove = [{k: r.get(k) for k in _COL_RARITA} for r in dati["rarita"] if r["chiave"] not in presenti]
        if nuove:
            conn.execute(sa.insert(rarita), nuove)
        n["rarita"] = len(nuove)
    if "derivata" in t:
        presenti = set(conn.scalars(sa.select(derivata.c.chiave)))
        nuove = [{k: (r.get(k) if k not in ("coda_formula", "coda_spiegazione") else r.get(k) or "")
                  for k in _COL_DERIVATA} for r in dati["derivate"] if r["chiave"] not in presenti]
        for r in nuove:
            r["parametri"] = r["parametri"] or {}
            r["prima_delle_rigenerazioni"] = bool(r["prima_delle_rigenerazioni"])
        if nuove:
            conn.execute(sa.insert(derivata), nuove)
        n["derivate"] = len(nuove)
    if "regola" in t:
        presenti = set(conn.scalars(sa.select(regola.c.chiave)))
        nuove = [{"chiave": k, "valore": float(dati["regole"][k])} for k in REGOLE_NUOVE if k not in presenti]
        if nuove:
            conn.execute(sa.insert(regola), nuove)
        n["regole"] = len(nuove)
    return n


def _a_foreign_key(conn) -> None:
    t = _tabelle(conn)
    for tab, (_, auto) in CON_RARITA.items():
        if tab not in t or f"fk_{tab}_rarita_rarita" in _fk(conn, tab) or "rarita" not in _colonne(conn, tab):
            continue  # D464 (0107): una tabella con `rarita_id` indica già la rarità per id
        with _Ricostruita(conn, tab, autoincrement=auto) as b:
            if f"ck_{tab}_rarita" in _ck(conn, tab):
                b.drop_constraint(b.f(f"ck_{tab}_rarita"), type_="check")
            b.create_foreign_key(b.f(f"fk_{tab}_rarita_rarita"), "rarita", ["rarita"], ["chiave"])


def _a_check(conn) -> None:
    t = _tabelle(conn)
    elenco = ", ".join(f"'{x}'" for x in RARITA_DI_PRIMA)
    for tab, (obbligatoria, auto) in CON_RARITA.items():
        if tab not in t or f"fk_{tab}_rarita_rarita" not in _fk(conn, tab):
            continue
        tabella = sa.Table(tab, sa.MetaData(), sa.Column("rarita", sa.String))
        fuori = conn.scalar(sa.select(sa.func.count()).select_from(tabella)
                            .where(tabella.c.rarita.is_not(None), tabella.c.rarita.not_in(RARITA_DI_PRIMA)))
        if fuori:
            log.warning("D413 (0101): %s righe di %s hanno una rarità fuori dalla scala di prima: diventano %s.",
                        fuori, tab, "«comune»" if obbligatoria else "vuote")
            conn.execute(sa.update(tabella).where(tabella.c.rarita.is_not(None),
                                                  tabella.c.rarita.not_in(RARITA_DI_PRIMA))
                         .values(rarita="comune" if obbligatoria else None))
        with _Ricostruita(conn, tab, autoincrement=auto) as b:
            b.drop_constraint(b.f(f"fk_{tab}_rarita_rarita"), type_="foreignkey")
            b.create_check_constraint(b.f(f"ck_{tab}_rarita"),
                                      f"rarita IN ({elenco})" if obbligatoria else f"rarita IS NULL OR rarita IN ({elenco})")


def upgrade() -> None:
    conn = op.get_bind()
    _crea_tabelle(conn)
    semina(conn)
    _a_foreign_key(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    _a_check(conn)
    if "derivata" in t:
        op.drop_table("derivata")
    if "rarita" in t:
        op.drop_table("rarita")
    if "regola" in t:
        conn.execute(sa.delete(regola).where(regola.c.chiave.in_(list(REGOLE_NUOVE))))
