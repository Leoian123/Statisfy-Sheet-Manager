"""Oggetti: il grado dell'uso (D174).

Revisione 0051 (precedente: 0050).
- **Espandi**: `oggetto.uso_grado`, il grado a cui l'oggetto esegue la sua abilità d'uso (una pergamena lancia
  l'incantesimo a quel grado, qualunque sia il grado di chi la usa). Vuoto = 1, come prima. CHECK: c'è solo con l'uso,
  ed è almeno 1.

Idempotente: la colonna si aggiunge solo se manca, e si toglie solo se c'è.

Tornando indietro la colonna si toglie: gli usi tornano al grado 1. Il registro dice quanti oggetti avevano un grado
diverso, e quanti hanno come uso un'abilità che non è un'attiva (il programma di prima ammette solo le attive: gli
oggetti restano come sono, ma salvandone l'uso il programma di prima chiede un'attiva).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0051'
down_revision = '0050'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CHECK = "uso_grado IS NULL OR (uso_id IS NOT NULL AND uso_grado >= 1)"

voce = sa.table("voce", sa.column("id", sa.Integer), sa.column("sottotipo", sa.String))


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ricrea(conn, tabella: str, fai) -> None:
    prima = sa.Table(tabella, sa.MetaData(), autoload_with=conn)
    with op.batch_alter_table(tabella, schema=None, copy_from=prima, recreate="always") as batch_op:
        fai(batch_op)


def upgrade() -> None:
    conn = op.get_bind()
    if "oggetto" not in sa.inspect(conn).get_table_names() or "uso_grado" in _colonne(conn, "oggetto"):
        return

    def fai(b):
        b.add_column(sa.Column("uso_grado", sa.Integer(), nullable=True))
        b.create_check_constraint(b.f("ck_oggetto_uso_grado"), CHECK)
    _ricrea(conn, "oggetto", fai)


def downgrade() -> None:
    conn = op.get_bind()
    if "oggetto" not in sa.inspect(conn).get_table_names() or "uso_grado" not in _colonne(conn, "oggetto"):
        return
    oggetto = sa.Table("oggetto", sa.MetaData(), autoload_with=conn)
    gradi = conn.scalar(sa.select(sa.func.count()).select_from(oggetto)
                        .where(oggetto.c.uso_grado.is_not(None), oggetto.c.uso_grado != 1)) or 0
    non_attive = conn.scalar(sa.select(sa.func.count()).select_from(oggetto)
                             .join(voce, voce.c.id == oggetto.c.uso_id).where(voce.c.sottotipo != "attiva")) or 0
    if gradi:
        log.warning("D174 (0051): %s oggetti eseguono il loro uso a un grado diverso da 1: tornano al grado 1.", gradi)
    if non_attive:
        log.warning("D174 (0051): %s oggetti hanno come uso un'abilità che non è un'attiva (un incantesimo, una "
                    "skill): restano, ma il programma di prima ammette solo le attive.", non_attive)

    def fai(b):
        b.drop_constraint(b.f("ck_oggetto_uso_grado"), type_="check")
        b.drop_column("uso_grado")
    _ricrea(conn, "oggetto", fai)
