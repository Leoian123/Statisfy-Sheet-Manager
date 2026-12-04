"""Un legame è di chi lo prova: niente più «visibile a tutti» (D370).

Revisione 0080 (precedente: 0079).
- **Converti**: ogni legame con `visibilita = 'tutti'` torna `'nessuno'` (lo vedono solo chi l'ha scritto e il
  Master; il Master lo rivela poi a PG scelti con «alcuni»). Il registro dice quanti.
- **`legami_impostazioni`** perde `vis_master` e `vis_giocatori`: chi vede i legami nuovi non è più un'impostazione
  (nascono visibili solo all'autore e al Master). La tabella si ricostruisce, la riga resta.

Idempotente: senza legami «tutti» e senza le due colonne non fa nulla.

All'indietro: le due colonne tornano con i valori di partenza di allora («tutti» per il Master, «nessuno» per i
giocatori); i legami convertiti restano «nessuno» (chi li vedeva prima non si ricostruisce).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0080'
down_revision = '0079'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

legami = sa.Table("legami", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("visibilita", sa.String), sa.Column("visibile_a", sa.JSON))
COLONNE = ("vis_master", "vis_giocatori")


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    ins = sa.inspect(conn)
    # rieseguita dopo la 0083 (D373: chi vede un legame sta nella visione) la colonna non c'è più: nulla da fare
    if ins.has_table("legami") and "visibilita" in {c["name"] for c in ins.get_columns("legami")}:
        n = conn.execute(sa.update(legami).where(legami.c.visibilita == "tutti")
                         .values(visibilita="nessuno", visibile_a=[])).rowcount
        log.info("0080: %s legami «visibili a tutti» tornano visibili solo all'autore e al Master.", n)
    if ins.has_table("legami_impostazioni") and set(COLONNE) & _colonne(conn, "legami_impostazioni"):
        prima = sa.Table("legami_impostazioni", sa.MetaData(), autoload_with=conn)
        with op.batch_alter_table("legami_impostazioni", schema=None, copy_from=prima, recreate="always") as b:
            for c in COLONNE:
                if c in prima.c:
                    b.drop_column(c)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("legami_impostazioni"):
        return
    gia = _colonne(conn, "legami_impostazioni")
    with op.batch_alter_table("legami_impostazioni", schema=None) as b:
        if "vis_master" not in gia:
            b.add_column(sa.Column("vis_master", sa.String(length=10), nullable=False, server_default="tutti"))
        if "vis_giocatori" not in gia:
            b.add_column(sa.Column("vis_giocatori", sa.String(length=10), nullable=False, server_default="nessuno"))
