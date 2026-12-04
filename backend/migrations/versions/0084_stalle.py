"""Le stalle (D375, D376; famigli passo 2, secondo passo): un pet si affida a un possedimento con posti per pet.

Revisione 0084 (precedente: 0083).
- **La misura «Posti per pet»** (D376): una voce `misura` del catalogo con il flag `posti_pet`. Un possedimento che ha
  una misura con quel flag, con valore > 0, è una stalla con quel numero di posti. Nasce solo se nessuna misura ha
  già il flag (il Master può rinominarla o darne il flag a un'altra); `semina_posti` la usa anche l'app su un DB nuovo.
- **`creatura_istanza.stalla_id`**: il possedimento a cui l'esemplare è affidato; vuoto = con il padrone. Tolto il
  possedimento, il pet torna al padrone (SET NULL).

Idempotente: con la colonna già presente non la riaggiunge; la misura nasce una volta. All'indietro: la colonna si
toglie (gli affidati tornano ai padroni, con il registro) e il flag `posti_pet` si toglie; la misura resta, come
ogni voce del catalogo che il Master può aver usato.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0084'
down_revision = '0083'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "creatura_istanza"
COL = "stalla_id"
FLAG = "posti_pet"
MISURA = ("Posti per pet", "Quanti pet il possedimento può tenere affidati: con un valore > 0 è una stalla (D376).")
voce = sa.Table(
    "voce", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", sa.MetaData(), sa.Column("voce_id", sa.Integer), sa.Column("flag", sa.String),
                     sa.Column("valore", sa.String))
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


def semina_posti(conn) -> int | None:
    """**La misura dei posti per pet** (D376): se nessuna misura ha il flag `posti_pet`, lo riceve la misura «Posti
    per pet» (che nasce se non c'è). Ritorna l'id della misura con il flag (la più vecchia)."""
    insp = sa.inspect(conn)
    if not insp.has_table("voce") or not insp.has_table("voce_flag"):
        return None
    gia = conn.scalar(sa.select(voce_flag.c.voce_id).join(voce, voce.c.id == voce_flag.c.voce_id)
                      .where(voce.c.tipo == "misura", voce_flag.c.flag == FLAG).order_by(voce_flag.c.voce_id))
    if gia is not None:
        return gia
    nome, descr = MISURA
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "misura", voce.c.sottotipo == "",
                                                 voce.c.nome_norm == _norm(nome)))
    if vid is None:
        ora = _ora()
        vid = conn.execute(voce.insert().values(tipo="misura", sottotipo="", nome=nome, nome_norm=_norm(nome),
                                                descrizione=descr, stato="definita", created_at=ora, updated_at=ora,
                                                version=1)).inserted_primary_key[0]
    conn.execute(voce_flag.insert().values(voce_id=vid, flag=FLAG, valore=None))
    return vid


def upgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if insp.has_table(TAB) and COL not in _colonne(conn, TAB):
        with _Ricostruita(conn, TAB) as b:
            b.add_column(sa.Column(COL, sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_{TAB}_{COL}_possedimento"), "possedimento", [COL], ["id"],
                                 ondelete="SET NULL")
        op.create_index(op.f(f"ix_{TAB}_{COL}"), TAB, [COL], unique=False)
    semina_posti(conn)


def downgrade() -> None:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    if insp.has_table(TAB) and COL in _colonne(conn, TAB):
        t = sa.Table(TAB, sa.MetaData(), sa.Column("id", sa.Integer), sa.Column(COL, sa.Integer))
        n = conn.scalar(sa.select(sa.func.count()).select_from(t).where(t.c[COL].is_not(None)))
        if n:
            log.info("D376 (0084, indietro): %s pet affidati a una stalla tornano ai padroni.", n)
        op.drop_index(op.f(f"ix_{TAB}_{COL}"), table_name=TAB)
        with _Ricostruita(conn, TAB) as b:
            b.drop_constraint(b.f(f"fk_{TAB}_{COL}_possedimento"), type_="foreignkey")
            b.drop_column(COL)
    if insp.has_table("voce_flag"):
        conn.execute(voce_flag.delete().where(voce_flag.c.flag == FLAG))
