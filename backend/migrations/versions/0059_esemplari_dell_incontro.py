"""Gli esemplari dell'incontro (D234–D237; scelte tecniche 3750–3849).

Revisione 0059 (precedente: 0058).

- **Espandi**: `creatura_istanza.incontro_id` (vuoto, indice, foreign key su `forge_entries.id` con ON DELETE SET NULL):
  l'incontro della Forgia da cui l'esemplare è nato all'«Avvia» (D234). Gli esemplari di prima restano senza
  incontro: sono al tavolo solo se sono nello scontro in corso (D235, scelta 3753).
- **Contrai**: da `forge_entries.data.live` si toglie la chiave `hp` (la Vita per riga dell'incontro, numero × Vita,
  con i suoi ±): la vita è quella di ogni esemplare (D234). Per D59 non si converte in esemplari: un incontro in
  corso che aveva creature ferite, al prossimo «Avvia», fa nascere esemplari con la vita piena. Il registro dice
  quanti incontri tocca. Restano `active` e `turn`.

Idempotente: la colonna si aggiunge solo se manca; un incontro senza `live.hp` non si tocca.

Tornando indietro (`downgrade`): la colonna si toglie (gli esemplari perdono il legame con l'incontro, restano salvati
come storia); la Vita per riga non torna (il programma di prima riparte dal massimo di ogni riga).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0059'
down_revision = '0058'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

md = sa.MetaData()
forge_entries = sa.Table("forge_entries", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("kind", sa.String), sa.Column("name", sa.String), sa.Column("data", sa.JSON))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0053."""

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


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "creatura_istanza" in t and "incontro_id" not in _colonne(conn, "creatura_istanza"):
        with _Ricostruita(conn, "creatura_istanza") as b:
            b.add_column(sa.Column("incontro_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_creatura_istanza_incontro_id_forge_entries"), "forge_entries",
                                 ["incontro_id"], ["id"], ondelete="SET NULL")
            b.create_index(b.f("ix_creatura_istanza_incontro_id"), ["incontro_id"], unique=False)
    if "forge_entries" in t:
        toccati = []
        for eid, nome, data in conn.execute(sa.select(forge_entries.c.id, forge_entries.c.name, forge_entries.c.data)
                                            .where(forge_entries.c.kind == "encounters")
                                            .order_by(forge_entries.c.id)).all():
            live = (data or {}).get("live") if isinstance(data, dict) else None
            if not isinstance(live, dict) or "hp" not in live:
                continue
            nuovo = {**data, "live": {k: v for k, v in live.items() if k != "hp"}}
            conn.execute(sa.update(forge_entries).where(forge_entries.c.id == eid).values(data=nuovo))
            toccati.append(nome)
        if toccati:
            log.warning("Esemplari dell'incontro (D234): tolta la Vita per riga da %s incontri (%s); al prossimo "
                        "«Avvia» nascono gli esemplari, con la vita piena (D59: non si converte).", len(toccati),
                        ", ".join(f"«{n}»" for n in toccati))


def downgrade() -> None:
    conn = op.get_bind()
    if "creatura_istanza" in _tabelle(conn) and "incontro_id" in _colonne(conn, "creatura_istanza"):
        with _Ricostruita(conn, "creatura_istanza") as b:
            b.drop_index(b.f("ix_creatura_istanza_incontro_id"))
            b.drop_constraint(b.f("fk_creatura_istanza_incontro_id_forge_entries"), type_="foreignkey")
            b.drop_column("incontro_id")
    log.info("Esemplari dell'incontro: tornando indietro la Vita per riga degli incontri non torna.")
