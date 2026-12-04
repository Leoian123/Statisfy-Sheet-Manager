"""Il legame di un pet (D375, D377; famigli passo 2, terzo passo): una risorsa 0–100 che nemmeno il padrone vede.

Revisione 0085 (precedente: 0084).
- **La risorsa «Legame»** (D377): una risorsa del catalogo (codice LEG, o LEGAME se LEG è preso), massimo fisso 100,
  nessuna rigenerazione, con il flag `legame_pet`. Nasce solo se nessuna risorsa ha già il flag; `semina_legame` la
  usa anche l'app su un DB nuovo.
- **Ogni pet legato la possiede**: una riga di `pg_risorsa` (con `creatura_id`) al valore della regola
  `legame_partenza` (50 se la regola non c'è ancora) e con il massimo 100, per gli esemplari che portano uno status
  del ramo del legame (flag `legame_permanente`, proprio o di un antenato) e non hanno già la riga.
- **Le regole** `legame_partenza` (50), `legame_soglia` (80) e `visione_partenza_legame` (0, nulla) con il loro
  valore di partenza, se mancano.
- **Il campo «legame» della visione**: i CHECK `ck_visione_campo` e `ck_abilita_dato_campo_visione` lo ammettono.

Idempotente: la risorsa nasce una volta, le righe e le regole solo se mancano, i CHECK solo se non lo ammettono
già. All'indietro: le visioni e i dati di percepire/celare sul campo «legame» si tolgono (con il registro), i CHECK
tornano come prima, il flag `legame_pet` si toglie; la risorsa, le sue righe e le regole restano (dati del Master).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0085'
down_revision = '0084'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

FLAG = "legame_pet"
FLAG_LEGAME = "legame_permanente"
CODICI = ("LEG", "LEGAME")
NOME, DESCR = "Legame", ("Il legame di un pet con il padrone (D375): da 0 a 100. Nemmeno il padrone lo vede (D376). "
                         "Sopra la soglia della regola il pet non conta nel controllo.")
MASSIMO = 100.0
CAMPI_PRIMA = ("", "vita", "risorse", "statistiche", "livello", "difese", "status", "abilita")
CAMPI = (*CAMPI_PRIMA, "legame")
REGOLE = {"legame_partenza": 50.0, "legame_soglia": 80.0, "visione_partenza_legame": 0.0}

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer), sa.Column("flag", sa.String),
                     sa.Column("valore", sa.String))
formula = sa.Table("formula", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("base", sa.Float),
                   sa.Column("fonte", sa.String))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String),
                   sa.Column("di_sistema", sa.Boolean), sa.Column("colore", sa.String),
                   sa.Column("formula_max_id", sa.Integer), sa.Column("aspetto", sa.String))
pg_risorsa = sa.Table("pg_risorsa", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
                      sa.Column("risorsa_id", sa.Integer), sa.Column("attuale", sa.Float),
                      sa.Column("massimo", sa.Float))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("status_id", sa.Integer), sa.Column("creatura_id", sa.Integer))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0054."""

    def __init__(self, conn, tabella: str, autoincrement: bool = True):
        self.conn, self.tabella, self.autoincrement = conn, tabella, autoincrement

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         **({"sqlite_autoincrement": True} if self.autoincrement else {}))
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


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def semina_legame(conn) -> int | None:
    """**La risorsa del legame** (D377): se nessuna risorsa ha il flag `legame_pet`, nasce «Legame» (massimo 100,
    senza rigenerazione) con il flag. Ritorna l'id della risorsa con il flag (la più vecchia)."""
    if not {"voce", "voce_flag", "risorsa", "formula"} <= _tabelle(conn):
        return None
    gia = conn.scalar(sa.select(voce_flag.c.voce_id).join(risorsa, risorsa.c.voce_id == voce_flag.c.voce_id)
                      .where(voce_flag.c.flag == FLAG).order_by(voce_flag.c.voce_id))
    if gia is not None:
        return gia
    # tornando avanti dopo un ritorno indietro: la risorsa c'è ancora, senza il flag
    tornata = conn.scalar(sa.select(risorsa.c.voce_id).join(voce, voce.c.id == risorsa.c.voce_id)
                          .where(risorsa.c.codice.in_(CODICI), voce.c.nome_norm == _norm(NOME))
                          .order_by(risorsa.c.voce_id))
    if tornata is not None:
        conn.execute(voce_flag.insert().values(voce_id=tornata, flag=FLAG, valore=None))
        return tornata
    presi = set(conn.scalars(sa.select(risorsa.c.codice)))
    codice = next((c for c in CODICI if c not in presi), None)
    if codice is None:
        raise RuntimeError("Revisione 0085: i codici LEG e LEGAME sono presi da altre risorse.")
    nome, n = NOME, 1
    while conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "risorsa", voce.c.sottotipo == "",
                                                 voce.c.nome_norm == _norm(nome))) is not None:
        n += 1
        nome = f"{NOME} ({n})"
    ora = _ora()
    vid = conn.execute(voce.insert().values(tipo="risorsa", sottotipo="", nome=nome, nome_norm=_norm(nome),
                                            descrizione=DESCR, stato="definita", created_at=ora, updated_at=ora,
                                            version=1)).inserted_primary_key[0]
    fid = conn.execute(formula.insert().values(base=MASSIMO, fonte="Regole (D377)")).inserted_primary_key[0]
    conn.execute(risorsa.insert().values(voce_id=vid, codice=codice, di_sistema=False, colore="#c9a24a",
                                         formula_max_id=fid, aspetto="barra"))
    conn.execute(voce_flag.insert().values(voce_id=vid, flag=FLAG, valore=None))
    return vid


def _ramo_legame(conn) -> set[int]:
    """Gli status del ramo del legame: con il flag `legame_permanente` e i loro discendenti."""
    ramo = set(conn.scalars(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == FLAG_LEGAME)))
    figli: dict[int, list[int]] = {}
    for vid, padre in conn.execute(sa.select(status.c.voce_id, status.c.parent_id)).all():
        if padre is not None:
            figli.setdefault(padre, []).append(vid)
    coda = list(ramo)
    while coda:
        for f in figli.get(coda.pop(), []):
            if f not in ramo:
                ramo.add(f)
                coda.append(f)
    return ramo


def _semina_regole(conn) -> dict[str, float]:
    if "regola" not in _tabelle(conn):
        return dict(REGOLE)
    presenti = dict(conn.execute(sa.select(regola.c.chiave, regola.c.valore)).all())
    for k, v in REGOLE.items():
        if k not in presenti:
            conn.execute(regola.insert().values(chiave=k, valore=v))
            presenti[k] = v
    return presenti


def _righe_dei_pet(conn, rid: int, partenza: float) -> int:
    if not {"status_istanza", "pg_risorsa", "status"} <= _tabelle(conn):
        return 0
    ramo = _ramo_legame(conn)
    if not ramo:
        return 0
    pet = set(conn.scalars(sa.select(status_istanza.c.creatura_id).where(status_istanza.c.status_id.in_(ramo),
                                                                         status_istanza.c.creatura_id.is_not(None))))
    hanno = set(conn.scalars(sa.select(pg_risorsa.c.creatura_id).where(pg_risorsa.c.risorsa_id == rid,
                                                                      pg_risorsa.c.creatura_id.is_not(None))))
    nuovi = sorted(pet - hanno)
    for cid in nuovi:
        conn.execute(pg_risorsa.insert().values(creatura_id=cid, risorsa_id=rid, attuale=min(MASSIMO, partenza),
                                                massimo=MASSIMO))
    return len(nuovi)


def _check(conn, tabella: str, nome: str) -> str:
    return next((c.get("sqltext") or "" for c in sa.inspect(conn).get_check_constraints(tabella)
                 if c.get("name") == nome), "")


def _campi(conn, tabella: str, nome: str, colonna: str, campi, nullable: bool) -> None:
    testo = _in(colonna, campi)
    with _Ricostruita(conn, tabella) as b:
        b.drop_constraint(b.f(nome), type_="check")
        b.create_check_constraint(b.f(nome), f"{colonna} IS NULL OR {testo}" if nullable else testo)


def upgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    if "visione" in tab and "'legame'" not in _check(conn, "visione", "ck_visione_campo"):
        _campi(conn, "visione", "ck_visione_campo", "campo", CAMPI, False)
    if "abilita_dato" in tab and "'legame'" not in _check(conn, "abilita_dato", "ck_abilita_dato_campo_visione"):
        _campi(conn, "abilita_dato", "ck_abilita_dato_campo_visione", "campo_visione", CAMPI, True)
    regole = _semina_regole(conn)
    rid = semina_legame(conn)
    if rid is not None:
        n = _righe_dei_pet(conn, rid, float(regole.get("legame_partenza", REGOLE["legame_partenza"])))
        if n:
            log.info("D377 (0085): %s pet legati ricevono il legame di partenza.", n)


def downgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    if "visione" in tab and "'legame'" in _check(conn, "visione", "ck_visione_campo"):
        v = sa.Table("visione", sa.MetaData(), sa.Column("id", sa.Integer), sa.Column("campo", sa.String))
        n = conn.execute(v.delete().where(v.c.campo == "legame")).rowcount
        if n:
            log.info("D377 (0085, indietro): %s visioni sul legame si tolgono.", n)
        _campi(conn, "visione", "ck_visione_campo", "campo", CAMPI_PRIMA, False)
    if "abilita_dato" in tab and "'legame'" in _check(conn, "abilita_dato", "ck_abilita_dato_campo_visione"):
        d = sa.Table("abilita_dato", sa.MetaData(), sa.Column("id", sa.Integer), sa.Column("campo_visione", sa.String))
        n = conn.execute(d.delete().where(d.c.campo_visione == "legame")).rowcount
        if n:
            log.info("D377 (0085, indietro): %s dati di percepire o celare sul legame si tolgono.", n)
        _campi(conn, "abilita_dato", "ck_abilita_dato_campo_visione", "campo_visione", CAMPI_PRIMA, True)
    if "voce_flag" in tab:
        conn.execute(voce_flag.delete().where(voce_flag.c.flag == FLAG))
