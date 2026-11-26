"""Contrazione: il numero «Titoli» scritto a mano sulle statistiche si butta (D107, aggiunta; D21, D59).

Revisione 0035 (precedente: 0034). Solo **contrai**: nessuna tabella nuova, nessuna trasformazione.
- `pg_statistica`: sparisce la colonna `titoli`. Era il numero che la colonna «Titoli» della scheda aveva prima del
  passo 9, scritto a mano. Dal passo 9 la colonna «Titoli» si calcola in lettura dai titoli posseduti (D21): quel
  numero non entrava più in nessun calcolo e nessuno lo scriveva. È un dato scritto prima del catalogo, e per D107 i
  dati scritti prima del catalogo si buttano.

Nulla si converte (D59): ciò che era scritto in quella colonna **si perde**. Prima di ogni migrazione il programma fa
una copia datata del database (migrations/runner.py): è lì che il numero di prima resta leggibile.

Tornando indietro (`downgrade`) la colonna torna a **0** su ogni riga, con i vincoli di prima (NOT NULL, predefinito 0
nel database). I numeri di prima non tornano.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0035'
down_revision = '0034'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABELLA, COLONNA = "pg_statistica", "titoli"


def _riflessa(conn) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch."""
    return sa.Table(TABELLA, sa.MetaData(), autoload_with=conn)


def _c_e(conn) -> bool | None:
    """Vero se la colonna c'è, falso se manca, `None` se manca la tabella."""
    ispettore = sa.inspect(conn)
    if TABELLA not in ispettore.get_table_names():
        return None
    return COLONNA in {c["name"] for c in ispettore.get_columns(TABELLA)}


def quante_scritte(conn) -> int:
    """Quante righe di statistica avevano un numero diverso da zero nella colonna."""
    t = sa.Table(TABELLA, sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True), sa.Column(COLONNA, sa.Float))
    return sum(1 for (v,) in conn.execute(sa.select(t.c[COLONNA])).all() if v)


def upgrade() -> None:
    conn = op.get_bind()
    if not _c_e(conn):
        return
    n = quante_scritte(conn)
    if n:
        log.warning("Contrazione (D107): %s.%s aveva un numero su %s righe. Si perde: resta nella copia del database "
                    "fatta prima della migrazione. La colonna «Titoli» della scheda si calcola dai titoli posseduti.",
                    TABELLA, COLONNA, n)
    with op.batch_alter_table(TABELLA, schema=None, copy_from=_riflessa(conn), recreate='always') as batch_op:
        batch_op.drop_column(COLONNA)


def downgrade() -> None:
    # La colonna torna a 0 su ogni riga, con i vincoli di prima (NOT NULL, predefinito 0). I numeri non tornano.
    conn = op.get_bind()
    if _c_e(conn) is not False:
        return
    with op.batch_alter_table(TABELLA, schema=None, copy_from=_riflessa(conn), recreate='always') as batch_op:
        batch_op.add_column(sa.Column(COLONNA, sa.Float(), nullable=False, server_default="0"))
