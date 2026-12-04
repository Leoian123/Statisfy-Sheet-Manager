"""La visione del narrativo (D354 passo 4, D373): legami, segreti, missioni e relazioni fra regni.

Revisione 0083 (precedente: 0082).
- **Espandi** `visione`: il dato può essere anche un legame (`di_legame_id`), un segreto di un legame
  (`di_segreto_id`), una missione (`di_missione_id`), un obiettivo (`di_obiettivo_id`), un finale (`di_finale_id`) o
  una relazione fra regni (`di_relazione_id`); il CHECK `dato` conta i dieci. Ognuno con la sua FK (sparito il dato,
  spariscono le sue visioni).
- **Converti**: `legami.visibile_a` (con «alcuni»), `segreti_legami.rivelato_a` e le righe di `missione_conoscenza`
  diventano righe di visione del Master (grado esatto; «non conosce» = nulla), con lo stesso osservatore (un PG o
  un'organizzazione).
- **Contrai**: tolte `legami.visibilita`, `legami.visibile_a`, `segreti_legami.rivelato_a` e la tabella
  `missione_conoscenza`.
`missione.pubblica` e `regno_relazione.pubblica` restano: sono il grado di partenza di quel dato (D373).

Idempotente: con le colonne nuove già presenti non fa nulla. All'indietro: le visioni sul narrativo tornano nelle
colonne e nella tabella di prima (quelle di un'organizzazione su un legame o un segreto, che prima non esistevano, si
perdono con il registro), poi le colonne nuove si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import json
import logging
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0083'
down_revision = '0082'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "visione"
DATO_PRIMA = ("(di_pg_id IS NOT NULL) + (di_npc_id IS NOT NULL) + (di_creatura_id IS NOT NULL) "
              "+ (di_status_id IS NOT NULL) = 1")
# colonna -> tabella del dato
NUOVI = {"di_legame_id": "legami", "di_segreto_id": "segreti_legami", "di_missione_id": "missione",
         "di_obiettivo_id": "missione_obiettivo", "di_finale_id": "missione_finale",
         "di_relazione_id": "regno_relazione"}
DATO = DATO_PRIMA[:-4] + "".join(f" + ({c} IS NOT NULL)" for c in NUOVI) + " = 1"
ELEMENTI = {"missione_id": "di_missione_id", "obiettivo_id": "di_obiettivo_id", "finale_id": "di_finale_id"}
ESATTO, NULLA = 3, 0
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


def _visione(conn) -> sa.Table:
    return sa.Table(TAB, sa.MetaData(), autoload_with=conn)


def _ids(valore) -> list[int]:
    """Una lista JSON di id (come la scriveva l'app), qualunque forma abbia preso nel database."""
    if isinstance(valore, str):
        try:
            valore = json.loads(valore or "[]")
        except ValueError:
            return []
    return [int(i) for i in (valore or []) if isinstance(i, int) or (isinstance(i, str) and i.isdigit())]


def _pg_esistenti(conn) -> set[int]:
    pg = sa.Table("characters", sa.MetaData(), sa.Column("id", sa.Integer))
    return set(conn.scalars(sa.select(pg.c.id)))


def _scrivi(conn, v: sa.Table, oss_col: str, oss_id: int, dato_col: str, dato_id: int, grado: int, at: str) -> None:
    chiave = f"{oss_col}:{oss_id}|{dato_col}:{dato_id}||master"
    if conn.scalar(sa.select(v.c.id).where(v.c.chiave == chiave)) is None:
        conn.execute(sa.insert(v).values(chiave=chiave, campo="", grado=grado, fonte="master", nota="", at=at,
                                         **{oss_col: oss_id, dato_col: dato_id}))


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if not insp.has_table(TAB) or "di_legame_id" in _colonne(conn, TAB):
        return
    with _Ricostruita(conn, TAB) as b:
        for col, tab in NUOVI.items():
            b.add_column(sa.Column(col, sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_visione_{col}_{tab}"), tab, [col], ["id"], ondelete="CASCADE")
        b.drop_constraint(b.f("ck_visione_dato"), type_="check")
        b.create_check_constraint(b.f("ck_visione_dato"), DATO)
    for col in NUOVI:
        op.create_index(op.f(f"ix_visione_{col}"), TAB, [col], unique=False)

    v, at, pgs = _visione(conn), _ora(), _pg_esistenti(conn)
    n = 0
    if insp.has_table("legami") and "visibile_a" in _colonne(conn, "legami"):
        leg = sa.Table("legami", sa.MetaData(), sa.Column("id", sa.Integer), sa.Column("visibilita", sa.String),
                       sa.Column("visibile_a", sa.Text))
        for lid, vis, quali in conn.execute(sa.select(leg.c.id, leg.c.visibilita, leg.c.visibile_a)).all():
            if vis == "alcuni":
                for pid in _ids(quali):
                    if pid in pgs:
                        _scrivi(conn, v, "pg_id", pid, "di_legame_id", lid, ESATTO, at)
                        n += 1
        with _Ricostruita(conn, "legami", autoincrement=False) as b:
            b.drop_column("visibile_a")
            b.drop_column("visibilita")
    if insp.has_table("segreti_legami") and "rivelato_a" in _colonne(conn, "segreti_legami"):
        seg = sa.Table("segreti_legami", sa.MetaData(), sa.Column("id", sa.Integer), sa.Column("rivelato_a", sa.Text))
        for sid, quali in conn.execute(sa.select(seg.c.id, seg.c.rivelato_a)).all():
            for pid in _ids(quali):
                if pid in pgs:
                    _scrivi(conn, v, "pg_id", pid, "di_segreto_id", sid, ESATTO, at)
                    n += 1
        with _Ricostruita(conn, "segreti_legami", autoincrement=False) as b:
            b.drop_column("rivelato_a")
    if insp.has_table("missione_conoscenza"):
        mc = sa.Table("missione_conoscenza", sa.MetaData(), autoload_with=conn)
        for r in conn.execute(sa.select(mc)).mappings().all():
            oss = ("pg_id", r["pg_id"]) if r["pg_id"] is not None else ("regno_id", r["regno_id"])
            for k, col in ELEMENTI.items():
                if r[k] is not None:
                    _scrivi(conn, v, oss[0], oss[1], col, r[k], ESATTO if r["conosce"] else NULLA, at)
                    n += 1
        op.drop_table("missione_conoscenza")
    if n:
        log.info("D373 (0083): %s visioni scritte dai legami, dai segreti e dalla conoscenza delle missioni.", n)


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if not insp.has_table(TAB) or "di_legame_id" not in _colonne(conn, TAB):
        return
    v = _visione(conn)
    righe = conn.execute(sa.select(v).where(sa.or_(*(v.c[c].is_not(None) for c in NUOVI)))).mappings().all()
    perse = 0

    op.create_table(
        "missione_conoscenza",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pg_id", sa.Integer(), nullable=True),
        sa.Column("regno_id", sa.Integer(), nullable=True),
        sa.Column("missione_id", sa.Integer(), nullable=True),
        sa.Column("obiettivo_id", sa.Integer(), nullable=True),
        sa.Column("finale_id", sa.Integer(), nullable=True),
        sa.Column("conosce", sa.Boolean(), nullable=False),
        sa.CheckConstraint("(missione_id IS NOT NULL) + (obiettivo_id IS NOT NULL) + (finale_id IS NOT NULL) = 1",
                           name=op.f("ck_missione_conoscenza_elemento")),
        sa.CheckConstraint("(pg_id IS NOT NULL) + (regno_id IS NOT NULL) = 1", name=op.f("ck_missione_conoscenza_soggetto")),
        sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_missione_conoscenza_pg_id_characters"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["regno_id"], ["regno.voce_id"], name=op.f("fk_missione_conoscenza_regno_id_regno"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["missione_id"], ["missione.id"], name=op.f("fk_missione_conoscenza_missione_id_missione"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["obiettivo_id"], ["missione_obiettivo.id"],
                                name=op.f("fk_missione_conoscenza_obiettivo_id_missione_obiettivo"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["finale_id"], ["missione_finale.id"],
                                name=op.f("fk_missione_conoscenza_finale_id_missione_finale"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_missione_conoscenza")),
        sa.UniqueConstraint("pg_id", "missione_id", name=op.f("uq_missione_conoscenza_pg_id_missione_id")),
        sa.UniqueConstraint("pg_id", "obiettivo_id", name=op.f("uq_missione_conoscenza_pg_id_obiettivo_id")),
        sa.UniqueConstraint("pg_id", "finale_id", name=op.f("uq_missione_conoscenza_pg_id_finale_id")),
        sa.UniqueConstraint("regno_id", "missione_id", name=op.f("uq_missione_conoscenza_regno_id_missione_id")),
        sa.UniqueConstraint("regno_id", "obiettivo_id", name=op.f("uq_missione_conoscenza_regno_id_obiettivo_id")),
        sa.UniqueConstraint("regno_id", "finale_id", name=op.f("uq_missione_conoscenza_regno_id_finale_id")),
        sqlite_autoincrement=True)
    for col in ("pg_id", "regno_id", "missione_id", "obiettivo_id", "finale_id"):
        op.create_index(op.f(f"ix_missione_conoscenza_{col}"), "missione_conoscenza", [col], unique=False)
    mc = sa.Table("missione_conoscenza", sa.MetaData(), autoload_with=conn)

    with _Ricostruita(conn, "legami", autoincrement=False) as b:
        b.add_column(sa.Column("visibilita", sa.String(length=10), nullable=False, server_default="nessuno"))
        b.add_column(sa.Column("visibile_a", sa.JSON(), nullable=False, server_default="[]"))
    with _Ricostruita(conn, "segreti_legami", autoincrement=False) as b:
        b.add_column(sa.Column("rivelato_a", sa.JSON(), nullable=False, server_default="[]"))
    leg = sa.Table("legami", sa.MetaData(), autoload_with=conn)
    seg = sa.Table("segreti_legami", sa.MetaData(), autoload_with=conn)
    visti: dict[int, list[int]] = {}
    rivelati: dict[int, list[int]] = {}
    elementi = {c: k for k, c in ELEMENTI.items()}
    for r in righe:
        if r["fonte"] != "master" or r["campo"] != "":
            perse += 1
            continue
        if r["di_legame_id"] is not None or r["di_segreto_id"] is not None:
            if r["pg_id"] is None or r["grado"] < ESATTO:
                perse += 1
                continue
            dove = visti if r["di_legame_id"] is not None else rivelati
            dove.setdefault(r["di_legame_id"] or r["di_segreto_id"], []).append(r["pg_id"])
            continue
        col = next((c for c in elementi if r[c] is not None), None)
        if col is None or (r["pg_id"] is None and r["regno_id"] is None):  # una relazione fra regni: prima non c'era
            perse += 1
            continue
        conn.execute(sa.insert(mc).values(pg_id=r["pg_id"], regno_id=r["regno_id"], conosce=r["grado"] >= ESATTO,
                                          **{elementi[col]: r[col]}))
    conn.execute(sa.update(leg).values(visibilita="nessuno", visibile_a=[]))
    for lid, quali in visti.items():
        conn.execute(sa.update(leg).where(leg.c.id == lid).values(visibilita="alcuni", visibile_a=sorted(set(quali))))
    conn.execute(sa.update(seg).values(rivelato_a=[]))
    for sid, quali in rivelati.items():
        conn.execute(sa.update(seg).where(seg.c.id == sid).values(rivelato_a=sorted(set(quali))))
    if perse:
        log.warning("D373 (0083): %s visioni sul narrativo tolte (il programma di prima non le conosce).", perse)
    conn.execute(sa.delete(v).where(sa.or_(*(v.c[c].is_not(None) for c in NUOVI))))

    for col in NUOVI:
        op.drop_index(op.f(f"ix_visione_{col}"), table_name=TAB)
    with _Ricostruita(conn, TAB) as b:
        b.drop_constraint(b.f("ck_visione_dato"), type_="check")
        for col, tab in NUOVI.items():
            b.drop_constraint(b.f(f"fk_visione_{col}_{tab}"), type_="foreignkey")
            b.drop_column(col)
        b.create_check_constraint(b.f("ck_visione_dato"), DATO_PRIMA)
