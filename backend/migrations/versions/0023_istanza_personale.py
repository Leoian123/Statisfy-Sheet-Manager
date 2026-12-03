"""Istanza personale delle abilità concesse e status come fonte di concessioni (docs/migrazione/archivio/D81.md; D81).

Revisione 0023 (precedente: 0022).
- **Espandi**: `pg_abilita.provvisoria` (vero / falso, predefinito falso). Dice che un'istanza del personaggio è nata
  al primo uso di un'abilità che una fonte gli concede in modo vincolato: finché non ha maturato progresso se ne va
  con la concessione, altrimenti resta sua.
- **Niente da trasformare.** Le istanze che esistono restano come sono: quelle vincolate (`concessione_id`) sono da
  oggi il livello concesso, le altre sono del personaggio e nessuna è provvisoria. Lo status come fonte non chiede
  schema: una concessione indica la fonte per id (`concessione.fonte_id` → `voce`), e una voce di tipo `status` è
  una fonte come le altre. La revisione dice soltanto quante istanze vincolate portano usi registrati prima di D81:
  restano dove sono (D59: i dati di oggi non si convertono).
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.

**Tornando indietro si perde** (il programma di prima non lo sa esprimere):
- `provvisoria`: le istanze nate al primo uso restano al personaggio come istanze qualsiasi, anche allo 0%. Il
  programma di prima conta insieme l'istanza vincolata e quella personale (scelta 1143);
- ciò che gli status concedono: il programma di prima non conosce lo status come fonte. Le concessioni degli status
  si tolgono; le abilità che qualcuno aveva per una di quelle concessioni restano a chi le aveva, come sue (nulla si
  cancella); gli status che qualcuno aveva addosso per una di quelle concessioni, senza una riga, non ci sono più.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

FONTE_NUOVA = "status"  # il tipo di voce che da questa revisione può concedere (D81)

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("concessione_id", sa.Integer), sa.Column("usi", sa.Integer))


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def vincolate_con_usi(conn) -> int:
    """Quante istanze vincolate a una fonte portano usi contati prima di D81 (da oggi l'uso si registra sull'istanza
    personale). Solo un conto, per il registro: non cambia nulla."""
    return conn.scalar(sa.select(sa.func.count()).select_from(pg_abilita).where(
        pg_abilita.c.concessione_id.is_not(None), pg_abilita.c.usi > 0)) or 0


def concessioni_degli_status(conn) -> tuple[int, int]:
    """Tornando indietro: le abilità che qualcuno ha per la concessione di uno status diventano sue, poi le concessioni
    degli status si tolgono. Idempotente. Ritorna (concessioni tolte, istanze rimaste a chi le aveva)."""
    degli_status = sa.select(concessione.c.id).where(
        concessione.c.fonte_id.in_(sa.select(voce.c.id).where(voce.c.tipo == FONTE_NUOVA)))
    ids = list(conn.scalars(degli_status))
    if not ids:
        return 0, 0
    istanze = conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(ids))
                           .values(concessione_id=None)).rowcount
    conn.execute(sa.delete(concessione).where(concessione.c.id.in_(ids)))
    return len(ids), istanze


def upgrade() -> None:
    conn = op.get_bind()
    if 'provvisoria' not in _colonne(conn, 'pg_abilita'):
        prima = _riflessa(conn, 'pg_abilita', sqlite_autoincrement=True)  # l'id di un'istanza non si riusa mai
        with op.batch_alter_table('pg_abilita', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.add_column(sa.Column('provvisoria', sa.Boolean(), server_default='0', nullable=False))
    n = vincolate_con_usi(conn)
    if n:
        log.info("Abilità concesse: %s istanze vincolate portano usi contati prima di D81. Restano dove sono: da oggi "
                 "l'uso di un'abilità concessa si registra sull'istanza personale.", n)


def downgrade() -> None:
    conn = op.get_bind()
    tolte, rimaste = concessioni_degli_status(conn)
    if tolte:
        log.warning("Concessioni: %s concessioni di status tolte (il programma di prima non conosce lo status come "
                    "fonte); %s abilità che ne venivano restano a chi le aveva, come sue.", tolte, rimaste)
    if 'provvisoria' in _colonne(conn, 'pg_abilita'):
        prima = _riflessa(conn, 'pg_abilita', sqlite_autoincrement=True)
        with op.batch_alter_table('pg_abilita', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.drop_column('provvisoria')
