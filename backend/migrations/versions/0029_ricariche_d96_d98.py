"""Ricarica dal primo uso, specializzazioni e usi per ricarica (docs/migrazione/archivio/D96_D98.md; D96, D97, D98).

Revisione 0029 (precedente: 0028).
- **Espandi** (D98): il vincolo `bersaglio` di `modificatore` non chiede più che un modificatore sugli usi per
  ricarica (`usi_ricarica`) sia di una voce del catalogo. Una specializzazione è una passiva come le altre: lo può
  portare, se il Master la definisce così. L'abilità (`abilita_id`) resta obbligatoria.
- **Trasforma** (D96, idempotente): `ricarica.usi` cambia significato. Prima contava gli usi fatti **prima** che la
  ricarica partisse (partiva a usi finiti); ora la ricarica parte dal primo uso e la riga conta quelli fatti **da
  quando è partita**. Le righe con usi contati e nessuna ricarica in corso (`secondi` = 0) si tolgono: con la regola
  nuova quell'uso avrebbe fatto partire una ricarica che non si può ricostruire (non si sa quando è stato fatto), e
  una riga esiste solo finché la ricarica scorre. Le ricariche in corso non si toccano: senza usi contati valgono
  come usi finiti, com'erano.
- **Niente da trasformare per D97**: la riga restava già al personaggio che perde l'abilità (revisione 0025).
- Gli scontri salvati non si toccano: una ricarica in corso senza conto vale come usi finiti; un conto senza ricarica
  in corso non vale nulla, e il primo uso lo riscrive.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.

**Tornando indietro si perde** (il programma di prima non lo sa esprimere):
- i modificatori sugli usi per ricarica portati da una specializzazione, che si tolgono;
- gli usi ancora disponibili di una ricarica in corso: per il programma di prima una ricarica in corso blocca
  l'abilità fino alla fine. Il conto degli usi delle ricariche in corso torna a zero.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0029'
down_revision = '0028'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

USI_RICARICA = "usi_ricarica"
BERSAGLI = ('statistica', 'derivata', 'risorsa_max', 'potenza', USI_RICARICA)
_BERSAGLIO_ALTRI = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL) OR ")
# prima (revisione 0025, scelta 1510): solo una voce del catalogo
BERSAGLIO_COERENTE_PRIMA = _BERSAGLIO_ALTRI + (
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND voce_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL)")
# D98: anche una specializzazione
BERSAGLIO_COERENTE = _BERSAGLIO_ALTRI + (
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL)")
# ciò che distingue il vincolo di prima: si cerca nel testo del vincolo com'è scritto nel database
SOLO_VOCE = "abilita_id IS NOT NULL AND voce_id IS NOT NULL"

md = sa.MetaData()
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("bersaglio_tipo", sa.String), sa.Column("voce_id", sa.Integer),
                        sa.Column("particolarita_id", sa.Integer))
ricarica = sa.Table("ricarica", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("secondi", sa.Float),
                    sa.Column("usi", sa.Integer))


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _senza_spazi(testo) -> str:
    return " ".join(str(testo or "").split())


def solo_voce(conn) -> bool:
    """Il vincolo `bersaglio` di `modificatore` chiede ancora che gli usi per ricarica siano di una voce del catalogo?"""
    return any(SOLO_VOCE in _senza_spazi(c.get("sqltext")) for c in sa.inspect(conn).get_check_constraints("modificatore"))


def _vincolo_bersaglio(conn, coerente: str) -> None:
    prima = _riflessa(conn, 'modificatore', sqlite_autoincrement=True)
    with op.batch_alter_table('modificatore', schema=None, copy_from=prima, recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_modificatore_bersaglio'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_modificatore_bersaglio'), coerente)


def upgrade() -> None:
    conn = op.get_bind()
    if solo_voce(conn):
        _vincolo_bersaglio(conn, BERSAGLIO_COERENTE)
    tolte = conn.execute(ricarica.delete().where(ricarica.c.secondi <= 0)).rowcount
    if tolte:
        log.info("Ricariche: %s conti di usi senza una ricarica in corso tolti (D96: la ricarica parte dal primo uso, "
                 "e il conto vive con lei).", tolte)


def downgrade() -> None:
    conn = op.get_bind()
    azzerati = conn.execute(ricarica.update().where(ricarica.c.usi > 0, ricarica.c.secondi > 0).values(usi=0)).rowcount
    if azzerati:
        log.warning("Ricariche: %s in corso perdono gli usi ancora disponibili (per il programma di prima una "
                    "ricarica in corso blocca l'abilità).", azzerati)
    if not solo_voce(conn):
        tolti = conn.execute(modificatore.delete().where(modificatore.c.bersaglio_tipo == USI_RICARICA,
                                                         modificatore.c.voce_id.is_(None))).rowcount
        if tolti:
            log.warning("Modificatori: %s sugli usi per ricarica portati da una specializzazione tolti (il programma "
                        "di prima non li ammette).", tolti)
        _vincolo_bersaglio(conn, BERSAGLIO_COERENTE_PRIMA)
