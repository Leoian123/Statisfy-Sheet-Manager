"""L'orologio parte dall'apertura dell'MMO (D269; scelta tecnica 3900).

Revisione 0062 (precedente: 0061). **Solo dati**, nessuna tabella cambia.

Lo zero dell'orologio della campagna (`campaigns.ora_gioco`, D261) è l'apertura dell'MMO nella finzione, e oggi si è
al giorno 100 circa. Una campagna il cui orologio è ancora fermo a 0 (mai mosso: la revisione 0061 lo ha creato a 0)
va al giorno 100, `100 × 86400` secondi. Insieme si spostano della stessa quantità tutte le ore di gioco delle
missioni (`missione_partecipazione.aperta_ora` e `chiusa_ora`, `missione_finale.scade_a`), che erano lette su
quell'orologio: le scadenze restano le stesse distanze dall'adesso e il tempo impiegato non cambia. Lo spostamento
avviene solo se l'orologio della prima campagna (quella che il programma legge) è a 0; le altre campagne a 0 vanno
anch'esse al giorno 100.

Idempotente: rieseguita, trova l'orologio già al giorno 100 (o mosso) e non fa nulla.

Tornando indietro (`downgrade`) l'orologio torna a 0, e le ore delle missioni con lui, **solo se nessuno lo ha
toccato**: l'orologio della prima campagna è ancora esattamente al giorno 100 e nessuna ora delle missioni è prima
di quel giorno (altrimenti diventerebbe negativa). Se il tempo è passato, l'orologio resta dov'è: per la 0061 è un
numero qualunque, e nulla si perde. Il registro lo dice.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0062'
down_revision = '0061'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PARTENZA = 100 * 86400  # D269: il giorno 100 dall'apertura dell'MMO, in secondi

md = sa.MetaData()
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True),
                     sa.Column("ora_gioco", sa.Integer))
partecipazione = sa.Table("missione_partecipazione", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("aperta_ora", sa.Integer), sa.Column("chiusa_ora", sa.Integer))
finale = sa.Table("missione_finale", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("scade_a", sa.Integer))


def _pronta(conn) -> bool:
    """Lo schema della 0061 c'è (l'orologio e le ore delle missioni)."""
    ins = sa.inspect(conn)
    t = set(ins.get_table_names())
    return ({"campaigns", "missione_partecipazione", "missione_finale"} <= t
            and "ora_gioco" in {c["name"] for c in ins.get_columns("campaigns")}
            and "scade_a" in {c["name"] for c in ins.get_columns("missione_finale")})


def _prima(conn):
    return conn.scalar(sa.select(campaigns.c.ora_gioco).order_by(campaigns.c.id).limit(1))


def _sposta(conn, di: int) -> None:
    p = partecipazione
    conn.execute(sa.update(p).values(aperta_ora=p.c.aperta_ora + di))
    conn.execute(sa.update(p).where(p.c.chiusa_ora.is_not(None)).values(chiusa_ora=p.c.chiusa_ora + di))
    conn.execute(sa.update(finale).where(finale.c.scade_a.is_not(None)).values(scade_a=finale.c.scade_a + di))


def upgrade() -> None:
    conn = op.get_bind()
    if not _pronta(conn):
        return
    if _prima(conn) == 0:
        _sposta(conn, PARTENZA)
    conn.execute(sa.update(campaigns).where(campaigns.c.ora_gioco == 0).values(ora_gioco=PARTENZA))


def downgrade() -> None:
    conn = op.get_bind()
    if not _pronta(conn) or _prima(conn) != PARTENZA:
        if _pronta(conn) and _prima(conn) is not None:
            log.warning("Orologio: è stato mosso dal giorno 100, resta dov'è (D269).")
        return
    prima_di = sa.select(sa.func.count()).select_from(partecipazione).where(sa.or_(
        partecipazione.c.aperta_ora < PARTENZA, partecipazione.c.chiusa_ora < PARTENZA))
    scadute_prima = sa.select(sa.func.count()).select_from(finale).where(finale.c.scade_a < PARTENZA)
    if (conn.scalar(prima_di) or 0) or (conn.scalar(scadute_prima) or 0):
        log.warning("Orologio: delle ore delle missioni sono prima del giorno 100, resta dov'è (D269).")
        return
    _sposta(conn, -PARTENZA)
    conn.execute(sa.update(campaigns).where(campaigns.c.ora_gioco == PARTENZA).values(ora_gioco=0))
