"""Effetti in corso e permanenti, contributo di una statistica (docs/migrazione/PIANO_D113.md §5.2, §7.1;
docs/migrazione/D113_B.md; D113 §2 e §5).

Revisione 0037 (precedente: 0036; mentre il pacchetto B lavora da solo, 0035).
- `modificatore`: sparisce la colonna `fonte` (`passiva` / `attiva`) con il suo vincolo `ck_modificatore_fonte`.
  Se una riga è un **effetto in corso** o un **effetto permanente** (D113 §2) lo decide ciò che la porta: uno status
  è in corso, un'abilità passiva è permanente. Tenerlo scritto in una colonna permetteva dati contraddittori.
- `modificatore.bersaglio_tipo` prende un valore nuovo, `contributo`: il **contributo di una statistica** in ogni
  formula che la legge (D113 §5). `statistica_id` obbligatorio, `parametro` è `fattore` oppure `divisore`. Nessuna
  colonna nuova. I due vincoli `bersaglio_tipo` e `bersaglio` si riscrivono.
- La tabella si ricostruisce tenendo il suo contatore degli id (AUTOINCREMENT): un id già dato non si riusa.

Nessun dato cambia salendo: ogni riga resta, con il suo id.

Tornando indietro (`downgrade`) la colonna `fonte` torna, NOT NULL e con il suo vincolo, **calcolata da chi porta la
riga**: `attiva` se la voce è uno status, `passiva` per ogni altra voce. **Si perdono** le righe con il bersaglio
`contributo`, che il programma di prima non conosce: il registro dice quante.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0037'
down_revision = '0035'  # all'unione: '0036'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CONTRIBUTO = "contributo"
PARAMETRI_CONTRIBUTO = ("fattore", "divisore")
FONTI = ("passiva", "attiva")
BERSAGLI_PRIMA = ('statistica', 'derivata', 'risorsa_max', 'potenza', 'usi_ricarica', 'costo', 'intensita_status')
BERSAGLI = (*BERSAGLI_PRIMA, CONTRIBUTO)
# il vincolo com'è dalla revisione 0032
BERSAGLIO_COERENTE_PRIMA = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata IS NULL AND parametro IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND derivata IS NULL AND parametro IS NULL AND abilita_id IS NULL)")
BERSAGLIO_COERENTE = BERSAGLIO_COERENTE_PRIMA + (
    " OR "
    "(bersaglio_tipo = 'contributo' AND statistica_id IS NOT NULL AND parametro IS NOT NULL "
    "AND parametro IN ('fattore', 'divisore') "
    "AND risorsa_id IS NULL AND derivata IS NULL AND abilita_id IS NULL)")

md = sa.MetaData()
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("fonte", sa.String))
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(colonna: str, valori) -> str:
    return f"{colonna} IN ({', '.join(repr(v) for v in valori)})"


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str) -> int | None:
    """L'ultimo id dato da una tabella con AUTOINCREMENT (SQLite lo tiene in `sqlite_sequence`); None se non ne ha
    ancora dati o se il database non è SQLite."""
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


def _ripristina_ultimo_id(conn, tabella: str, ultimo: int | None) -> None:
    """Dopo la ricostruzione il contatore riparte dall'id più alto rimasto: lo si riporta a quello di prima."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


class _Ricostruita:
    """Il batch che ricostruisce `modificatore` (AUTOINCREMENT) tenendo il suo contatore degli id."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, sqlite_autoincrement=True)
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None:
            _ripristina_ultimo_id(self.conn, self.tabella, self.ultimo)
        return esito


def upgrade() -> None:
    conn = op.get_bind()
    if 'fonte' not in _colonne(conn, 'modificatore'):
        return  # già fatta
    with _Ricostruita(conn, 'modificatore') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_modificatore_fonte'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), type_='check')
        batch_op.drop_column('fonte')
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), _in('bersaglio_tipo', BERSAGLI))
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio'), BERSAGLIO_COERENTE)


def quanti_contributi(conn) -> int:
    """Le righe con il bersaglio `contributo`: tornando indietro si perdono."""
    return conn.scalar(sa.select(sa.func.count()).select_from(modificatore)
                       .where(modificatore.c.bersaglio_tipo == CONTRIBUTO)) or 0


def downgrade() -> None:
    conn = op.get_bind()
    if 'fonte' in _colonne(conn, 'modificatore'):
        return  # già fatta
    tolti = conn.execute(modificatore.delete().where(modificatore.c.bersaglio_tipo == CONTRIBUTO)).rowcount
    if tolti:
        log.warning("Modificatori (D113): %s sul contributo di una statistica tolti (il programma di prima non conosce "
                    "quel bersaglio).", tolti)
    # 1. la colonna torna, per ora vuota
    with _Ricostruita(conn, 'modificatore') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), type_='check')
        batch_op.add_column(sa.Column('fonte', sa.String(length=10), nullable=True))
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio_tipo'), _in('bersaglio_tipo', BERSAGLI_PRIMA))
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio'), BERSAGLIO_COERENTE_PRIMA)
    # 2. calcolata da chi porta la riga: uno status è un effetto in corso (`attiva`), ogni altra voce `passiva`
    status = sa.select(voce.c.id).where(voce.c.tipo == 'status')
    conn.execute(modificatore.update().where(modificatore.c.voce_id.in_(status)).values(fonte='attiva'))
    conn.execute(modificatore.update().where(modificatore.c.fonte.is_(None)).values(fonte='passiva'))
    # 3. con i vincoli di prima: NOT NULL e uno fra `passiva` e `attiva`
    with _Ricostruita(conn, 'modificatore') as batch_op:
        batch_op.alter_column('fonte', existing_type=sa.String(length=10), nullable=False)
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_fonte'), _in('fonte', FONTI))
