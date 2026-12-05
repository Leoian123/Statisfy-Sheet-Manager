"""Il catalogo del blocco 3: la rarità per id, lo status neutro, il dio senza dominio (D464, D466; 2026-12-05).

Revisione 0107 (precedente: 0106).
- **Le nove colonne `rarita`** (`creatura`, `titolo`, `concessione`, `talento`, `pg_talento`, `classe`, `missione`,
  `missione_ricompensa`, `oggetto`) diventano `rarita_id`: foreign key verso `rarita.id` invece che verso
  `rarita.chiave`. La chiave resta il nome stabile della rarità (le regole `crescita_<chiave>`, il file del seme,
  l'import JSON). I valori si convertono: ogni chiave diventa l'id della sua rarità.
- **La polarità «neutro»** (D466): uno status senza polarità né genitore è neutro, né buono né cattivo. I vincoli
  `ck_status_polarita` e `ck_status_istanza_polarita` accettano il terzo valore; il predefinito della colonna di
  `status` diventa «neutro».
- **Il dio senza dominio** (D466, rivede D158): `dio.dominio_id` può essere vuoto, finché il Master non lo scrive.
- **Il seme**: nessun dato nuovo. Le revisioni di prima che il seed dei DB nuovi riusa (0100, 0104) scrivono la
  colonna che trovano.

Idempotente: una tabella che ha già `rarita_id` non si tocca. Tornando indietro (`downgrade`): ogni id ridiventa la
chiave della sua rarità, nella colonna `rarita` di prima (foreign key verso `rarita.chiave`). Gli status neutri
tornano «cattivo» (il predefinito di prima), con un avviso nel log; un dio senza dominio ne riceve uno con il suo
nome (o «Dominio di <nome>» se quel nome è già preso), radice, con un avviso nel log.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0107'
down_revision = '0106'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# {tabella: (la colonna è obbligatoria, la tabella ha AUTOINCREMENT)}, come la 0101 più l'oggetto della 0104
CON_RARITA = {"creatura": (False, False), "titolo": (False, False), "concessione": (False, True),
              "talento": (False, False), "pg_talento": (False, True), "classe": (False, False),
              "missione": (True, True), "missione_ricompensa": (False, True), "oggetto": (False, False)}

md = sa.MetaData()
rarita = sa.Table("rarita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))
sqlite_sequence = sa.Table("sqlite_sequence", md, sa.Column("name", sa.String), sa.Column("seq", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _fk(conn, tabella: str) -> set[str]:
    return {f["name"] for f in sa.inspect(conn).get_foreign_keys(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0101."""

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


def _per_chiave(conn) -> dict[str, int]:
    return {k: i for i, k in conn.execute(sa.select(rarita.c.id, rarita.c.chiave))}


# ---------------------------------------------------------------- la polarità neutra (D466)

POLARITA_PRIMA, POLARITA_ORA = ("buono", "cattivo"), ("buono", "cattivo", "neutro")
CON_POLARITA = {"status": (False, False), "status_istanza": (True, True)}  # {tabella: (può essere vuota, AUTOINCREMENT)}


def _vincolo(valori, vuota: bool) -> str:
    dentro = "polarita IN (" + ", ".join(f"'{v}'" for v in valori) + ")"
    return f"polarita IS NULL OR {dentro}" if vuota else dentro


def _ha_neutro(conn, tab: str) -> bool:
    return any(c["name"] == f"ck_{tab}_polarita" and "neutro" in (c.get("sqltext") or "")
               for c in sa.inspect(conn).get_check_constraints(tab))


def _polarita(conn, verso_neutro: bool) -> None:
    t = _tabelle(conn)
    for tab, (vuota, auto) in CON_POLARITA.items():
        if tab not in t or _ha_neutro(conn, tab) == verso_neutro:
            continue
        if not verso_neutro:
            tabella = sa.Table(tab, sa.MetaData(), sa.Column("polarita", sa.String))
            n = conn.execute(sa.update(tabella).where(tabella.c.polarita == "neutro").values(polarita="cattivo")).rowcount
            if n:
                log.warning("0107 indietro: %s righe neutre di %s tornano «cattivo».", n, tab)
        with _Ricostruita(conn, tab, autoincrement=auto) as b:
            b.drop_constraint(b.f(f"ck_{tab}_polarita"), type_="check")
            b.create_check_constraint(b.f(f"ck_{tab}_polarita"),
                                      _vincolo(POLARITA_ORA if verso_neutro else POLARITA_PRIMA, vuota))
            if tab == "status":
                b.alter_column("polarita", existing_type=sa.String(length=8), existing_nullable=False,
                               server_default="neutro" if verso_neutro else "cattivo")


# ---------------------------------------------------------------- il dio senza dominio (D466)

voce = sa.Table("voce", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
                sa.Column("version", sa.Integer))
dominio = sa.Table("dominio", sa.MetaData(), sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("genitore_id", sa.Integer))
dio = sa.Table("dio", sa.MetaData(), sa.Column("voce_id", sa.Integer, primary_key=True),
               sa.Column("dominio_id", sa.Integer))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _dominio_facoltativo(conn) -> bool:
    return next(c for c in sa.inspect(conn).get_columns("dio") if c["name"] == "dominio_id")["nullable"]


def _dio(conn, facoltativo: bool) -> None:
    if "dio" not in _tabelle(conn) or _dominio_facoltativo(conn) == facoltativo:
        return
    if not facoltativo:  # indietro: ogni dio senza dominio ne riceve uno, con il suo nome
        ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for vid, nome in conn.execute(sa.select(voce.c.id, voce.c.nome).join(dio, dio.c.voce_id == voce.c.id)
                                      .where(dio.c.dominio_id.is_(None))).all():
            preso = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "dominio", voce.c.nome_norm == norm(nome)))
            nuovo = nome if preso is None else f"Dominio di {nome}"
            did = conn.execute(sa.insert(voce).values(tipo="dominio", sottotipo="", nome=nuovo, nome_norm=norm(nuovo),
                                                      stato="definita", created_at=ora, updated_at=ora, version=1)
                               ).inserted_primary_key[0]
            conn.execute(sa.insert(dominio).values(voce_id=did, genitore_id=None))
            conn.execute(sa.update(dio).where(dio.c.voce_id == vid).values(dominio_id=did))
            log.warning("0107 indietro: il dio «%s» non aveva un dominio, ora ha «%s».", nome, nuovo)
    with _Ricostruita(conn, "dio", autoincrement=False) as b:
        b.alter_column("dominio_id", existing_type=sa.Integer(), nullable=facoltativo)


# ---------------------------------------------------------------- avanti e indietro

def upgrade() -> None:
    conn = op.get_bind()
    _polarita(conn, verso_neutro=True)
    _dio(conn, facoltativo=True)
    t = _tabelle(conn)
    if "rarita" not in t:
        return
    ids = _per_chiave(conn)
    for tab, (obbligatoria, auto) in CON_RARITA.items():
        if tab not in t or "rarita_id" in _colonne(conn, tab) or "rarita" not in _colonne(conn, tab):
            continue
        op.add_column(tab, sa.Column("rarita_id", sa.Integer(), nullable=True))
        tabella = sa.Table(tab, sa.MetaData(), sa.Column("rarita", sa.String), sa.Column("rarita_id", sa.Integer))
        for chiave, rid in ids.items():
            conn.execute(sa.update(tabella).where(tabella.c.rarita == chiave).values(rarita_id=rid))
        orfane = conn.scalar(sa.select(sa.func.count()).select_from(tabella)
                             .where(tabella.c.rarita.is_not(None), tabella.c.rarita_id.is_(None))) or 0
        if orfane:  # la foreign key verso la chiave lo impediva: non succede, ma non si perde nulla in silenzio
            raise RuntimeError(f"0107: {orfane} righe di {tab} hanno una rarità che non è nel catalogo.")
        with _Ricostruita(conn, tab, autoincrement=auto) as b:
            if f"fk_{tab}_rarita_rarita" in _fk(conn, tab):
                b.drop_constraint(b.f(f"fk_{tab}_rarita_rarita"), type_="foreignkey")
            b.drop_column("rarita")
            if obbligatoria:
                b.alter_column("rarita_id", existing_type=sa.Integer(), nullable=False)
            b.create_foreign_key(b.f(f"fk_{tab}_rarita_id_rarita"), "rarita", ["rarita_id"], ["id"])


def downgrade() -> None:
    conn = op.get_bind()
    _polarita(conn, verso_neutro=False)
    _dio(conn, facoltativo=False)
    t = _tabelle(conn)
    if "rarita" not in t:
        return
    chiavi = {i: k for k, i in _per_chiave(conn).items()}
    for tab, (obbligatoria, auto) in CON_RARITA.items():
        if tab not in t or "rarita" in _colonne(conn, tab) or "rarita_id" not in _colonne(conn, tab):
            continue
        op.add_column(tab, sa.Column("rarita", sa.String(length=20), nullable=True))
        tabella = sa.Table(tab, sa.MetaData(), sa.Column("rarita", sa.String), sa.Column("rarita_id", sa.Integer))
        for rid, chiave in chiavi.items():
            conn.execute(sa.update(tabella).where(tabella.c.rarita_id == rid).values(rarita=chiave))
        with _Ricostruita(conn, tab, autoincrement=auto) as b:
            if f"fk_{tab}_rarita_id_rarita" in _fk(conn, tab):
                b.drop_constraint(b.f(f"fk_{tab}_rarita_id_rarita"), type_="foreignkey")
            b.drop_column("rarita_id")
            if obbligatoria:
                b.alter_column("rarita", existing_type=sa.String(length=20), nullable=False)
            b.create_foreign_key(b.f(f"fk_{tab}_rarita_rarita"), "rarita", ["rarita"], ["chiave"])
