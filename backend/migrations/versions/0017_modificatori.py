"""I modificatori (passo 8, docs/migrazione/SCHEMA.md §3.8; D17, D25, D27, D33, D50, D57).

Revisione 0017 (precedente: 0016).
- **Espandi**: la tabella `modificatore`, vuota. Chi lo concede è una voce del catalogo oppure una specializzazione
  (esattamente uno); il bersaglio è uno solo e coerente con `bersaglio_tipo`, sempre per id.
- **Dati di catalogo** (nessun valore salvato dei personaggi cambia; cambiano i numeri *calcolati* di chi ha addosso
  uno di questi status, com'è deciso in D50):
  - lo status con il flag `malus_morte` («Debolezza post-mortem») riceve un `aumenta` di −10 per ogni statistica del
    catalogo: «−10% a tutte le statistiche», che con due stack diventa −20% (D57);
  - lo status con il flag `bonus_morte` («Slancio di rinascita») riceve un `somma` di +50 sulla derivata `bonusExp`;
  - ogni status con il flag `potenza_miracoli` (passo 7d) riceve al suo posto un `aumenta` sulla potenza dei miracoli
    senza valore proprio: vale l'intensità dell'istanza, com'era. Il flag sparisce: non è più nel vocabolario.
  I numeri (−10, +50) sono valori di partenza: il Master li corregge da Mondo → Catalogo → Status.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati è
idempotente (uno status che ha già dei modificatori non ne riceve altri); nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI = ('imposta', 'somma', 'aumenta')
FONTI = ('passiva', 'attiva')
BERSAGLI = ('statistica', 'derivata', 'risorsa_max', 'potenza')
BERSAGLIO_COERENTE = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL)")
# Valori di partenza (D26, D50): il Master li cambia dall'editor.
MALUS_MORTE_PCT = -10.0
BONUS_MORTE_EXP = 50.0
DERIVATA_EXP = "bonusExp"
FLAG_POTENZA = "potenza_miracoli"

md = sa.MetaData()
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True))
modificatore = sa.Table(
    "modificatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
    sa.Column("particolarita_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String), sa.Column("abilita_id", sa.Integer),
    sa.Column("statistica_id", sa.Integer), sa.Column("risorsa_id", sa.Integer), sa.Column("derivata", sa.String),
    sa.Column("parametro", sa.String), sa.Column("tipo", sa.String), sa.Column("fonte", sa.String),
    sa.Column("valore", sa.Float))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _status_con(conn, flag: str) -> list[int]:
    """Gli status che hanno quel flag fra i propri (un derivato lo eredita, e con lui i modificatori del genitore)."""
    return [r[0] for r in conn.execute(
        sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == flag, voce_flag.c.voce_id.in_(sa.select(status.c.voce_id)))
        .order_by(voce_flag.c.voce_id))]


def _ha_righe(conn, voce_id: int) -> bool:
    return conn.execute(sa.select(sa.func.count()).select_from(modificatore)
                        .where(modificatore.c.voce_id == voce_id)).scalar_one() > 0


def upgrade() -> None:
    op.create_table(
        'modificatore',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('voce_id', sa.Integer(), nullable=True),
        sa.Column('particolarita_id', sa.Integer(), nullable=True),
        sa.Column('bersaglio_tipo', sa.String(length=20), nullable=False),
        sa.Column('abilita_id', sa.Integer(), nullable=True),
        sa.Column('statistica_id', sa.Integer(), nullable=True),
        sa.Column('risorsa_id', sa.Integer(), nullable=True),
        sa.Column('derivata', sa.String(length=40), nullable=True),
        sa.Column('parametro', sa.String(length=40), nullable=True),
        sa.Column('tipo', sa.String(length=10), nullable=False),
        sa.Column('fonte', sa.String(length=10), nullable=False),
        sa.Column('valore', sa.Float(), nullable=True),
        sa.CheckConstraint('(voce_id IS NOT NULL) + (particolarita_id IS NOT NULL) = 1', name=op.f('ck_modificatore_una_fonte')),
        sa.CheckConstraint(_in('bersaglio_tipo', BERSAGLI), name=op.f('ck_modificatore_bersaglio_tipo')),
        sa.CheckConstraint(BERSAGLIO_COERENTE, name=op.f('ck_modificatore_bersaglio')),
        sa.CheckConstraint(_in('tipo', TIPI), name=op.f('ck_modificatore_tipo')),
        sa.CheckConstraint(_in('fonte', FONTI), name=op.f('ck_modificatore_fonte')),
        sa.CheckConstraint('valore IS NOT NULL OR voce_id IS NOT NULL', name=op.f('ck_modificatore_valore')),
        sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_modificatore_voce_id_voce')),
        sa.ForeignKeyConstraint(['particolarita_id'], ['particolarita.id'],
                                name=op.f('fk_modificatore_particolarita_id_particolarita'), ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_modificatore_abilita_id_abilita')),
        sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name=op.f('fk_modificatore_statistica_id_statistica')),
        sa.ForeignKeyConstraint(['risorsa_id'], ['risorsa.voce_id'], name=op.f('fk_modificatore_risorsa_id_risorsa')),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_modificatore')),
        sqlite_autoincrement=True)
    with op.batch_alter_table('modificatore', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_modificatore_voce_id'), ['voce_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_modificatore_particolarita_id'), ['particolarita_id'], unique=False)

    conn = op.get_bind()
    statistiche = [r[0] for r in conn.execute(sa.select(statistica.c.voce_id).order_by(statistica.c.voce_id))]
    righe: list[dict] = []
    for sid in _status_con(conn, "malus_morte"):
        if not _ha_righe(conn, sid):
            righe += [{"voce_id": sid, "bersaglio_tipo": "statistica", "statistica_id": st, "tipo": "aumenta",
                       "fonte": "attiva", "valore": MALUS_MORTE_PCT} for st in statistiche]
    for sid in _status_con(conn, "bonus_morte"):
        if not _ha_righe(conn, sid):
            righe.append({"voce_id": sid, "bersaglio_tipo": "derivata", "derivata": DERIVATA_EXP, "tipo": "somma",
                          "fonte": "attiva", "valore": BONUS_MORTE_EXP})
    favore = _status_con(conn, FLAG_POTENZA)
    for sid in favore:
        gia = conn.execute(sa.select(sa.func.count()).select_from(modificatore).where(
            modificatore.c.voce_id == sid, modificatore.c.bersaglio_tipo == "potenza")).scalar_one()
        if not gia:
            righe.append({"voce_id": sid, "bersaglio_tipo": "potenza", "tipo": "aumenta", "fonte": "attiva", "valore": None})
    for r in righe:
        conn.execute(modificatore.insert().values(**r))
    conn.execute(voce_flag.delete().where(voce_flag.c.flag == FLAG_POTENZA))
    log.info("Modificatori: %d righe di partenza (morte: %d statistiche; status con la potenza dei miracoli: %d).",
             len(righe), len(statistiche), len(favore))


def downgrade() -> None:
    # Il programma di prima non ha i modificatori: tornando indietro spariscono, e con loro ciò che gli status della
    # morte fanno ai numeri (prima non facevano nulla). Gli status che agivano sulla potenza dei miracoli con
    # l'intensità dell'istanza riprendono il flag del passo 7d, che faceva la stessa cosa.
    conn = op.get_bind()
    favore = [r[0] for r in conn.execute(
        sa.select(modificatore.c.voce_id).where(
            modificatore.c.voce_id.is_not(None), modificatore.c.bersaglio_tipo == "potenza",
            modificatore.c.tipo == "aumenta", modificatore.c.valore.is_(None), modificatore.c.abilita_id.is_(None),
            modificatore.c.voce_id.in_(sa.select(status.c.voce_id))).distinct())]
    gia = {r[0] for r in conn.execute(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == FLAG_POTENZA))}
    for sid in favore:
        if sid not in gia:
            conn.execute(voce_flag.insert().values(voce_id=sid, flag=FLAG_POTENZA, valore=None))
    with op.batch_alter_table('modificatore', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_modificatore_particolarita_id'))
        batch_op.drop_index(batch_op.f('ix_modificatore_voce_id'))
    op.drop_table('modificatore')
