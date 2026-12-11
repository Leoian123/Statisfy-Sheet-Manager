"""La razza di partenza: ogni PG nasce con quella (D538; 2026-12-11).

Revisione 0136 (precedente: 0135).
- **`razza.di_partenza`** (vero o falso) e l'indice parziale che la ammette su **una razza sola**.
- **Su un DB che c'è già** la razza di partenza è «Umano» (la voce con quel nome o altro nome, non archiviata); se non
  c'è, nessuna. Un DB nuovo la prende dal file del seme (D467).
- **I PG senza razza** prendono la razza di partenza; i PNG no. Qui si scrive solo la razza: se concede qualcosa, a
  questi PG non arriva da solo, e una riga nel registro lo dice.

Idempotente. Tornando indietro se ne vanno l'indice e la colonna; la razza dei PG resta.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0136'
down_revision = '0135'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

UMANO = "Umano"
INDICE = "uq_razza_di_partenza"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0136", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


norm = _revisione("0067_regni.py").norm

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome_norm", sa.String), sa.Column("stato", sa.String))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
razza = sa.Table("razza", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("di_partenza", sa.Boolean))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String),
                      sa.Column("razza_id", sa.Integer))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer))
fonte_statistica = sa.Table("fonte_statistica", md, sa.Column("id", sa.Integer, primary_key=True),
                            sa.Column("fonte_id", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns("razza")}


def _indici(conn) -> set[str]:
    return {i["name"] for i in sa.inspect(conn).get_indexes("razza")}


def _umano(conn) -> int | None:
    n = norm(UMANO)
    viva = sa.select(voce.c.id).where(voce.c.tipo == "razza", voce.c.stato != "archiviata").order_by(voce.c.id).limit(1)
    vid = conn.scalar(viva.where(voce.c.nome_norm == n))
    return vid if vid is not None else conn.scalar(
        viva.where(voce.c.id.in_(sa.select(voce_alias.c.voce_id).where(voce_alias.c.testo_norm == n))))


def semina(conn) -> int:
    """La razza di partenza, se nessuna lo è, e i PG senza razza: quanti la prendono."""
    rid = conn.scalar(sa.select(razza.c.voce_id).where(razza.c.di_partenza.is_(True)))
    if rid is None:
        rid = _umano(conn)
        if rid is None:
            return 0
        conn.execute(razza.update().where(razza.c.voce_id == rid).values(di_partenza=True))
    nomi = list(conn.scalars(sa.select(characters.c.name).where(characters.c.razza_id.is_(None))
                             .order_by(characters.c.id)))
    conn.execute(characters.update().where(characters.c.razza_id.is_(None)).values(razza_id=rid))
    if nomi:
        log.info("Revisione 0136: prendono la razza di partenza: %s.", ", ".join(nomi))
        n = sum(conn.scalar(sa.select(sa.func.count()).select_from(t).where(t.c.fonte_id == rid))
                for t in (concessione, fonte_statistica))
        if n:
            log.warning("Revisione 0136: la razza di partenza (voce %d) concede %d cose, e a questi PG le consegne non "
                        "sono arrivate: per darle, il Master toglie e ridà la razza dalla scheda.", rid, n)
    return len(nomi)


def upgrade() -> None:
    conn = op.get_bind()
    if not {"razza", "voce", "characters"} <= _tabelle(conn):
        return
    if "di_partenza" not in _colonne(conn):
        op.add_column("razza", sa.Column("di_partenza", sa.Boolean(), server_default="0", nullable=False))
    if INDICE not in _indici(conn):
        op.create_index(INDICE, "razza", ["di_partenza"], unique=True,
                        sqlite_where=sa.column("di_partenza", sa.Boolean).is_(True))
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if "razza" not in _tabelle(conn):
        return
    if INDICE in _indici(conn):
        op.drop_index(INDICE, table_name="razza")
    if "di_partenza" in _colonne(conn):
        op.drop_column("razza", "di_partenza")
