"""Il controllo dei pet cresce con l'Autorità (D364; scelte tecniche 4600–4609).

Revisione 0076 (precedente: 0075).
- La formula del controllo (app/rules.py, derivata `controllo`) legge l'Autorità per **flag**, mai per codice (D6):
  la statistica emergente con il flag `autorita`. Su un DB nuovo il flag lo dà la nascita della statistica «AUT»
  (app/statistiche.py, come «LCK» → fortuna); qui lo riceve la statistica che oggi ha il codice «AUT», se c'è e se
  nessun'altra statistica ha già il flag (è un flag di una statistica sola).

Idempotente: il flag solo se manca. Tornando indietro il flag `autorita` si toglie da ogni statistica.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0076'
down_revision = '0075'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

FLAG = "autorita"
CODICE = "AUT"

md = sa.MetaData()
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                      sa.Column("codice", sa.String))


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = set(sa.inspect(conn).get_table_names())
    if not {"voce_flag", "statistica"} <= tabelle:
        return
    if conn.execute(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == FLAG)).first() is not None:
        return
    sid = conn.execute(sa.select(statistica.c.voce_id).where(statistica.c.codice == CODICE)).scalar()
    if sid is None:
        log.info("Revisione 0076: nessuna statistica «%s»: il controllo resta alla sua base (D364).", CODICE)
        return
    conn.execute(sa.insert(voce_flag).values(voce_id=sid, flag=FLAG, valore=None))
    log.info("Revisione 0076: la statistica «%s» fa crescere il controllo dei pet (D364).", CODICE)


def downgrade() -> None:
    conn = op.get_bind()
    if "voce_flag" in sa.inspect(conn).get_table_names():
        conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag == FLAG))
