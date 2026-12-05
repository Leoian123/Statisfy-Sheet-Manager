"""Le risposte dell'autore del 5 dicembre, blocco 2 (i pezzi nuovi): le fonti della fusione, la rarità degli oggetti e
del grimorio (D446–D450; 2026-12-05).

Revisione 0104 (precedente: 0103).
- **Espandi** `oggetto`: `rarita` (la chiave di una rarità del catalogo, foreign key verso `rarita.chiave`, come
  titoli e talenti; vuota = non detta). D447: il grimorio si dà a inizio gioco e poi si trova difficilmente.
- **Il seme** (`semina`, anche per i DB nuovi dopo le classi: app/classi.py `assicura_grimorio`): «Grimorio Basilare»
  ha la rarità Epica (`epico`), se non ne ha già una e se la rarità c'è nel catalogo.
- **Regola** (D26) che manca, con il valore di partenza: `fusione_fonti_base` 2 (D446: quante fonti fonde chi non
  ha la capacità «fusione_ampia»).

Idempotente. Tornando indietro (`downgrade`): **si perde** la rarità scritta sugli oggetti; la regola resta (il
programma di prima non la legge).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata

from alembic import op
import sqlalchemy as sa


revision = '0104'
down_revision = '0103'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

GRIMORIO = "Grimorio Basilare"
RARITA_GRIMORIO = "epico"  # D447: una rarità alta che esiste già (scelta tecnica 5474)
# le regole nuove con il valore di partenza (app/regole.py; app/seme/catalogo.json, sezione `regole`)
REGOLE = {"fusione_fonti_base": 2.0}

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome_norm", sa.String))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("rarita", sa.String))
rarita = sa.Table("rarita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))


def norm(testo) -> str:
    """Come `app.catalogo.norm`: minuscole, senza accenti, spazi semplici."""
    t = unicodedata.normalize("NFKD", str(testo or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", t).strip().lower()


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _trova_oggetto(conn, nome: str):
    """La definizione di oggetto con quel nome o altro nome, la più vecchia (come la 0099)."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "oggetto", voce.c.nome_norm == n)
                      .order_by(voce.c.id).limit(1))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == "oggetto", voce_alias.c.testo_norm == n).order_by(voce.c.id).limit(1))
    return vid


# ---------------------------------------------------------------- il seme

def semina(conn) -> dict:
    """D447: «Grimorio Basilare» ha la rarità Epica, se non ne ha già una. È anche il seme dei DB nuovi
    (app/classi.py, `assicura_grimorio`). Ritorna {grimorio, rarita}."""
    if not {"voce", "oggetto", "rarita"} <= _tabelle(conn):
        return {"grimorio": None, "rarita": None}
    per_id = "rarita_id" in _colonne(conn, "oggetto")  # dalla 0107 (D464) la colonna indica la rarità per id
    if not per_id and "rarita" not in _colonne(conn, "oggetto"):
        return {"grimorio": None, "rarita": None}
    gid = _trova_oggetto(conn, GRIMORIO)
    rid = conn.scalar(sa.select(rarita.c.id).where(rarita.c.chiave == RARITA_GRIMORIO))
    if gid is None or rid is None:
        return {"grimorio": gid, "rarita": None}
    if per_id:
        o = sa.Table("oggetto", sa.MetaData(), sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("rarita_id", sa.Integer))
        conn.execute(o.update().where(o.c.voce_id == gid, o.c.rarita_id.is_(None)).values(rarita_id=rid))
        ora = conn.scalar(sa.select(o.c.rarita_id).where(o.c.voce_id == gid))
        return {"grimorio": gid, "rarita": RARITA_GRIMORIO if ora == rid else None}
    conn.execute(oggetto.update().where(oggetto.c.voce_id == gid, oggetto.c.rarita.is_(None))
                 .values(rarita=RARITA_GRIMORIO))
    return {"grimorio": gid, "rarita": conn.scalar(sa.select(oggetto.c.rarita).where(oggetto.c.voce_id == gid))}


def regole(conn) -> int:
    """Le regole nuove che mancano, con il valore di partenza. Ritorna quante ne ha scritte."""
    if "regola" not in _tabelle(conn):
        return 0
    presenti = set(conn.scalars(sa.select(regola.c.chiave)))
    nuove = [{"chiave": k, "valore": v} for k, v in REGOLE.items() if k not in presenti]
    if nuove:
        conn.execute(sa.insert(regola), nuove)
    return len(nuove)


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "oggetto" in tabelle and not {"rarita", "rarita_id"} & _colonne(conn, "oggetto"):  # rarita_id: D464 (0107)
        with op.batch_alter_table("oggetto") as b:
            b.add_column(sa.Column("rarita", sa.String(length=20), nullable=True))
            b.create_foreign_key(b.f("fk_oggetto_rarita_rarita"), "rarita", ["rarita"], ["chiave"])
    semina(conn)
    regole(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if "oggetto" in _tabelle(conn) and "rarita" in _colonne(conn, "oggetto"):
        n = conn.scalar(sa.select(sa.func.count()).select_from(oggetto).where(oggetto.c.rarita.is_not(None))) or 0
        if n:
            log.warning("0104 indietro: si perde la rarità di %d oggetti.", n)
        with op.batch_alter_table("oggetto") as b:
            b.drop_constraint(b.f("fk_oggetto_rarita_rarita"), type_="foreignkey")
            b.drop_column("rarita")
