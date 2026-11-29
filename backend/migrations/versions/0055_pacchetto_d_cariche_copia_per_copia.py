"""Pacchetto D: le cariche si contano copia per copia (D204; scelte tecniche 3500–3549).

Revisione 0055 (precedente: 0054).

- **Trasforma** (D204): un oggetto con le cariche sull'istanza (`oggetto.uso_cariche`) non si impila. Ogni definizione
  che era impilabile e ha le cariche diventa non impilabile, e ogni sua pila (un'istanza con `quantita` > 1) si divide
  in copie da 1 dello stesso portatore: la prima resta dov'era (anche indossata), le altre nascono nella borsa. Ogni
  copia parte con le cariche della pila (spese e ricarica che scorre), come faceva una parte della pila che si
  spostava (scelta 3361). Né il seed né i dati veri ne hanno (D59).
- **Contrai**: `oggetto`, CHECK `impilabile_cariche`: un oggetto con le cariche non è impilabile.

Tornando indietro (`downgrade`): il CHECK si toglie. Le copie restano separate e l'oggetto resta non impilabile, con il
registro: il programma di prima le sa leggere così (una copia per istanza), e unirle di nuovo vorrebbe dire scegliere
quali cariche tenere.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0055'
down_revision = '0054'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CK = "ck_oggetto_impilabile_cariche"
CK_TESTO = "impilabile = 0 OR uso_cariche IS NULL"

md = sa.MetaData()
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("impilabile", sa.Boolean), sa.Column("uso_cariche", sa.Integer))
oggetto_istanza = sa.Table(
    "oggetto_istanza", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("oggetto_id", sa.Integer),
    sa.Column("pg_id", sa.Integer), sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
    sa.Column("quantita", sa.Integer), sa.Column("durabilita", sa.Integer), sa.Column("alternativa", sa.Integer),
    sa.Column("cariche_spese", sa.Integer), sa.Column("ricarica_s", sa.Float), sa.Column("created_at", sa.String))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _vincoli(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_check_constraints(tabella)}


def _ricostruita(conn, tabella: str):
    prima = sa.Table(tabella, sa.MetaData(), autoload_with=conn)
    return op.batch_alter_table(tabella, schema=None, copy_from=prima, recreate='always')


def _dividi(conn) -> tuple[int, int]:
    """Le definizioni impilabili con cariche diventano non impilabili e le loro pile si dividono. Ritorna (definizioni,
    copie nate)."""
    ids = list(conn.scalars(sa.select(oggetto.c.voce_id).where(oggetto.c.impilabile.is_(True),
                                                               oggetto.c.uso_cariche.is_not(None))
                            .order_by(oggetto.c.voce_id)))
    if not ids:
        return 0, 0
    conn.execute(sa.update(oggetto).where(oggetto.c.voce_id.in_(ids)).values(impilabile=False))
    nate = 0
    for r in conn.execute(sa.select(oggetto_istanza).where(oggetto_istanza.c.oggetto_id.in_(ids),
                                                           oggetto_istanza.c.quantita > 1)
                          .order_by(oggetto_istanza.c.id)).mappings().all():
        copia = {k: r[k] for k in ("oggetto_id", "pg_id", "npc_id", "creatura_id", "durabilita", "cariche_spese",
                                   "ricarica_s", "created_at")}
        for _ in range(int(r["quantita"]) - 1):
            conn.execute(sa.insert(oggetto_istanza).values(**copia, quantita=1, alternativa=None))
            nate += 1
        conn.execute(sa.update(oggetto_istanza).where(oggetto_istanza.c.id == r["id"]).values(quantita=1))
    return len(ids), nate


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "oggetto" not in t or "uso_cariche" not in _colonne(conn, "oggetto"):
        return
    definizioni, nate = _dividi(conn) if "oggetto_istanza" in t else (0, 0)
    if definizioni:
        log.warning("Oggetti con cariche (D204): %s definizioni non si impilano più; le loro pile sono diventate %s "
                    "copie in più, ognuna con le cariche della pila.", definizioni, nate)
    if CK not in _vincoli(conn, "oggetto"):
        with _ricostruita(conn, "oggetto") as b:
            b.create_check_constraint(b.f(CK), CK_TESTO)


def downgrade() -> None:
    conn = op.get_bind()
    if "oggetto" not in _tabelle(conn) or CK not in _vincoli(conn, "oggetto"):
        return
    with _ricostruita(conn, "oggetto") as b:
        b.drop_constraint(b.f(CK), type_="check")
    n = conn.scalar(sa.select(sa.func.count()).select_from(oggetto).where(oggetto.c.uso_cariche.is_not(None)))
    if n:
        log.warning("Oggetti con cariche (D204): %s definizioni restano non impilabili e le loro copie restano "
                    "separate, ognuna con le sue cariche.", n)
