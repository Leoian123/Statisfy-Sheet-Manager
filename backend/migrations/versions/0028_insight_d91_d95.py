"""Insight nei due versi e su un nuovo percorso (docs/migrazione/D91_D95.md; D91, D92, D95).

Revisione 0028 (precedente: 0026; la 0027 nasce in parallelo e si incatena dopo).
- **Espandi**: due colonne su `insight`.
  - `verso` (`ricevuto` | `percorso`, predefinito `ricevuto`): che cosa è diventato avanzamento. `ricevuto` = il
    grado ricevuto, su un'abilità che il personaggio aveva a un grado non inferiore (D88: gli insight che esistono
    sono tutti così). `percorso` = il percorso del personaggio, che è salito al grado consegnato (D91).
  - `istanza_nata` (vero / falso, predefinito falso): l'istanza su cui l'insight è scritto è nata per riceverlo,
    perché il personaggio aveva l'abilità solo a X (D92).
- **Trasforma**: nulla. Gli insight che esistono restano `ricevuto`, su un'istanza che c'era già.
- **Contrai**: nulla. «L'insight di una concessione vincolata è già stato dato» (D95) non ha bisogno di colonne: lo
  dice la riga di `consegna` di quel personaggio per quella concessione, che c'è dalla 0024.

Tornando indietro (`downgrade`): le due colonne spariscono. **Si perde** solo la distinzione: gli insight restano nel
registro, e il programma di prima li legge tutti come «ricevuti». Un insight `percorso` non si potrà più cambiare con
il conto giusto (si annulla, o si corregge l'istanza a mano); gli avanzamenti scritti sulle istanze restano ai
personaggi, e le istanze nate restano.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la revisione è idempotente; nessun
SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0028'
down_revision = '0026'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

COLONNE = ("verso", "istanza_nata")
VERSI = ("ricevuto", "percorso")
CK_VERSO = "verso IN ('ricevuto', 'percorso')"

insight = sa.Table("insight", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                   sa.Column("verso", sa.String), sa.Column("istanza_nata", sa.Boolean))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str) -> int | None:
    """L'ultimo id dato da una tabella con AUTOINCREMENT (SQLite lo tiene in `sqlite_sequence`); None se non ne ha
    ancora dati o se il database non è SQLite."""
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


def _ripristina_ultimo_id(conn, tabella: str, ultimo: int | None) -> None:
    """Dopo la ricostruzione di una tabella il contatore riparte dall'id più alto rimasto: lo si riporta a quello di
    prima, così un id già usato e poi cancellato non viene mai dato a un'altra riga (scelte tecniche 114 e 145)."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


def upgrade() -> None:
    conn = op.get_bind()
    if 'verso' in _colonne(conn, 'insight'):
        return
    ultimo = _ultimo_id(conn, 'insight')
    prima = _riflessa(conn, 'insight', sqlite_autoincrement=True)
    with op.batch_alter_table('insight', schema=None, copy_from=prima, recreate='always') as batch_op:
        batch_op.add_column(sa.Column('verso', sa.String(length=10), server_default='ricevuto', nullable=False))
        batch_op.add_column(sa.Column('istanza_nata', sa.Boolean(), server_default='0', nullable=False))
        batch_op.create_check_constraint(batch_op.f('ck_insight_verso'), CK_VERSO)
    _ripristina_ultimo_id(conn, 'insight', ultimo)


def downgrade() -> None:
    conn = op.get_bind()
    if 'verso' not in _colonne(conn, 'insight'):
        return
    n = conn.scalar(sa.select(sa.func.count()).select_from(insight).where(
        sa.or_(insight.c.verso != VERSI[0], insight.c.istanza_nata.is_(True)))) or 0
    if n:
        log.warning("Insight: %s insight erano una salita al grado consegnato (D91) o stavano su un'istanza nata per "
                    "riceverli (D92). Restano nel registro, ma il programma di prima li legge come insight qualsiasi: "
                    "per cambiarli, correggi a mano l'istanza. Gli avanzamenti scritti restano ai personaggi.", n)
    ultimo = _ultimo_id(conn, 'insight')
    prima = _riflessa(conn, 'insight', sqlite_autoincrement=True)
    with op.batch_alter_table('insight', schema=None, copy_from=prima, recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_insight_verso'), type_='check')
        for col in reversed(COLONNE):
            batch_op.drop_column(col)
    _ripristina_ultimo_id(conn, 'insight', ultimo)
