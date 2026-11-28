"""D155: il flag «originario» dei dei si toglie (docs/migrazione/archivio/D153_D158.md).

Revisione 0048 (precedente: 0047).
- **Contrai**: la colonna `dio.originario` si toglie. È originario il dio il cui dominio non ha genitore: lo dice
  l'albero dei domini (D152, `dominio.genitore_id`), non un campo del dio. Nessun dato si converte: sui dati veri il
  flag valeva per Luxor e Umbranis, i due dei i cui domini (Luce, Ombra) non derivano da nessuno, e l'albero dice lo
  stesso. Un flag che non coincide con l'albero lo dice il registro: vale l'albero.
- D156, D157, D158 non cambiano lo schema: archiviazione separata, genitore di partenza e nome del dominio obbligatorio
  sono regole del programma (app/dei.py).

Idempotente: la colonna si toglie solo se c'è.

Tornando indietro: la colonna torna, vera per il dio il cui dominio non ha genitore e falsa per gli altri (D155: è ciò
che il flag voleva dire). Nessun dato si perde.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0048'
down_revision = '0047'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

md = sa.MetaData()
dominio = sa.Table("dominio", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("genitore_id", sa.Integer))


def _dio(con_flag: bool) -> sa.Table:
    colonne = [sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
               sa.Column("dominio_id", sa.Integer)]
    return sa.Table("dio", sa.MetaData(), *colonne, *([sa.Column("originario", sa.Boolean)] if con_flag else []))


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def radici(conn) -> set[int]:
    """Gli id degli dei il cui dominio non ha genitore: gli originari secondo l'albero (D155)."""
    dio = _dio(False)
    return set(conn.scalars(sa.select(dio.c.voce_id).join(dominio, dominio.c.voce_id == dio.c.dominio_id)
                            .where(dominio.c.genitore_id.is_(None))))


def upgrade() -> None:
    conn = op.get_bind()
    if "originario" not in _colonne(conn, "dio"):
        return
    dio = _dio(True)
    col_flag = {r.chiave for r in conn.execute(sa.select(dio.c.chiave).where(dio.c.originario.is_(True)))}
    dall_albero = {r.chiave for r in conn.execute(sa.select(dio.c.chiave).where(dio.c.voce_id.in_(radici(conn))))}
    if col_flag != dall_albero:
        log.warning("D155 (0048): il flag «originario» (%s) non coincide con l'albero dei domini (%s): vale l'albero.",
                    sorted(col_flag), sorted(dall_albero))
    else:
        log.info("D155 (0048): il flag «originario» si toglie; l'albero dice lo stesso (%s).", sorted(dall_albero))
    prima = sa.Table("dio", sa.MetaData(), autoload_with=conn)
    with op.batch_alter_table("dio", schema=None, copy_from=prima, recreate="always") as batch_op:
        batch_op.drop_column("originario")


def downgrade() -> None:
    conn = op.get_bind()
    if "originario" not in _colonne(conn, "dio"):
        prima = sa.Table("dio", sa.MetaData(), autoload_with=conn)
        with op.batch_alter_table("dio", schema=None, copy_from=prima, recreate="always") as batch_op:
            batch_op.add_column(sa.Column("originario", sa.Boolean(), server_default="0", nullable=False))
    dio = _dio(True)
    veri = radici(conn)
    conn.execute(dio.update().values(originario=False))
    if veri:
        conn.execute(dio.update().where(dio.c.voce_id.in_(veri)).values(originario=True))
    log.info("D155 (0048): il flag «originario» torna, vero per gli dei il cui dominio non ha genitore (%s).",
             len(veri))
