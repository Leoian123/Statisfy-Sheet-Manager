"""Titoli, concessioni e rarità con chiave stabile (passo 9, docs/migrazione/SCHEMA.md §3.7, §3.7b, §4.5, §10;
D6, D9, D18, D21, D59).

Revisione 0018 (precedente: 0017).
- **Espandi**:
  - `titolo` (voce + `rarita` + `unico`), `concessione` (una fonte concede un'abilità o uno status, in modo `tratto`
    o `dotazione`), `pg_titolo` (con `unico_blocco`: il database rifiuta un secondo possessore di un titolo unico),
    `roll_titolo` (il titolo posseduto da cui viene il bonus di un tiro);
  - `pg_abilita.concessione_id`: l'istanza esiste perché una fonte la concede come tratto (ON DELETE CASCADE);
  - `forge_entries.titolo_id`: il titolo del catalogo che una voce della libreria indica;
  - `creatura.rarita` ha un vincolo: è una chiave del vocabolario chiuso delle rarità (o vuota).
- **Trasforma**:
  - la rarità di una creatura scritta con il nome («Non Comune») diventa la chiave (`non_comune`); un valore che non
    è una rarità si svuota, con un avviso (vuoto = non ancora definita, D6);
  - nei DB che hanno già un catalogo nasce «Re dei Giochi» (D9): lo status «All In» (flag `avvisa_scadenza`,
    `imposta divisore = 1` sul Bonus Fortuna), la passiva «Re dei Giochi» (`imposta divisore = 50`), l'attiva
    «All In» (applica a sé lo status per 10 turni), il titolo unico che le concede come tratti. Una voce che esiste
    già con quel nome si usa com'è. Il titolo non viene dato a nessuno (D59).
- **Non si converte** (D21, D59): i titoli scritti sulle schede (`characters.titles`) e la colonna `titoli` delle
  statistiche restano come sono, dato di prima solo da leggere. Il programma non la somma più.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione è idempotente;
nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0018'
down_revision = '0017'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RARITA = ('comune', 'non_comune', 'raro', 'epico', 'unico', 'leggendario', 'mitico', 'divino')
# Il nome con cui il programma di prima scriveva ogni rarità (RARITY_SCALE): serve a tornare indietro.
NOMI_DI_PRIMA = {'comune': 'Comune', 'non_comune': 'Non Comune', 'raro': 'Raro', 'epico': 'Epico', 'unico': 'Unico',
                 'leggendario': 'Leggendario', 'mitico': 'Mitico', 'divino': 'Divino'}
MODI = ('tratto', 'dotazione')

# «Re dei Giochi» (D9): gli stessi valori di app/titoli.py `SEED` (un test confronta le due copie).
TURNO_SECONDI = 6
TURNI_ALL_IN = 10
SEED_STATUS = {"nome": "All In", "polarita": "buono", "stack_max": 1, "durata_suggerita_s": TURNI_ALL_IN * TURNO_SECONDI,
               "flags": ["avvisa_scadenza"],
               "descrizione": "Il Bonus Fortuna si calcola come Fortuna / 1. Quando finisce, il Master decide la conseguenza.",
               "divisore": 1.0}
SEED_PASSIVA = {"nome": "Re dei Giochi",
                "descrizione": "Il Bonus Fortuna si calcola come Fortuna / 50 invece di Fortuna / 100.", "divisore": 50.0}
SEED_ATTIVA = {"nome": "All In",
               "descrizione": "Per 10 turni il Bonus Fortuna si calcola come Fortuna / 1. Sostituisce il divisore della passiva."}
SEED_TITOLO = {"nome": "Re dei Giochi", "unico": True,
               "descrizione": "Spetta a chi per primo ha sbloccato la Fortuna come statistica."}
DERIVATA, PARAMETRO = "bonusFortuna", "divisore"
FLAG_AVVISO = "avvisa_scadenza"


def mech_attiva(status_id: int) -> dict:
    """La meccanica dell'attiva com'è salvata dal catalogo delle abilità (la forma completa di app/mech.py `dump`, con
    il tipo di meccanica delle attive, «skill»): applica a sé lo status, per riferimento, per 10 turni. Un test la
    confronta con quella che scrive il seed del programma."""
    return {"v": 1, "tipo": "skill", "costi": [], "cooldown": {"valore": 0, "unita": "turni"}, "usi": None,
            "timing": "mio_turno", "azione": "principale",
            "durata": {"tipo": "istantaneo", "turni": 0, "interrompibile": True}, "tiro_colpire": False, "rischio": 0.0,
            "etichette": [],
            "effetti": [{"trigger": {"evento": "al_lancio", "chi": "se", "abilita": "", "soglia": 0.0},
                         "bersaglio": {"lato": "se", "forma": "singolo", "n": 1, "raggio": 0.0, "calo": 0.0,
                                       "portata": "distanza"},
                         "azione": {"op": "status_applica", "status": f"voce:{status_id}", "stack": 1, "turni": TURNI_ALL_IN,
                                    "stat": "", "valore": 0.0, "pct": 0.0, "risorsa": "", "modo": "", "nome": "", "hp": 0.0,
                                    "eccesso_scudo": False, "polarita": "", "testo": ""},
                         "formula": None, "condizioni": [], "scaling": [], "probabilita": 100.0, "critico": 0.0,
                         "ritardo": 0, "figli": []}],
            "interazioni": [], "rider": [], "fusione": []}


md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("creata_da", sa.Integer),
                sa.Column("x_ciclo", sa.Integer), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
                sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("stack_max", sa.Integer))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
modificatore = sa.Table(
    "modificatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
    sa.Column("bersaglio_tipo", sa.String), sa.Column("derivata", sa.String), sa.Column("parametro", sa.String),
    sa.Column("tipo", sa.String), sa.Column("fonte", sa.String), sa.Column("valore", sa.Float))
creatura = sa.Table("creatura", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("rarita", sa.String))
titolo = sa.Table("titolo", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("rarita", sa.String),
                  sa.Column("unico", sa.Boolean))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer), sa.Column("modo", sa.String), sa.Column("parametri", sa.JSON),
                       sa.Column("rarita", sa.String))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _rarita_norm(testo: str) -> str:
    return "".join(ch for ch in str(testo).lower() if not ch.isspace() and ch != "_")


PER_TESTO = {_rarita_norm(t): k for k in RARITA for t in (k, NOMI_DI_PRIMA[k])}


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli CHECK, foreign key): la ricrea il batch, con ciò che si aggiunge."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


# ---------------------------------------------------------------- Re dei Giochi

def _voce(conn, tipo: str, sottotipo: str, nome: str, descrizione: str) -> tuple[int, bool]:
    """La voce con quel nome (o quell'altro nome) per quel tipo; se non c'è nasce, definita. (id, nata)"""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo, voce.c.nome_norm == n))
    if vid is None:
        vid = conn.scalar(sa.select(voce_alias.c.voce_id).join(voce, voce.c.id == voce_alias.c.voce_id)
                          .where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo, voce_alias.c.testo_norm == n))
    if vid is not None:
        return vid, False
    ora = _ora()
    vid = conn.execute(voce.insert().values(tipo=tipo, sottotipo=sottotipo, nome=nome, nome_norm=n, descrizione=descrizione,
                                            stato="definita", created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
    return vid, True


def _divisore(conn, voce_id: int, fonte: str, valore: float) -> None:
    gia = conn.scalar(sa.select(sa.func.count()).select_from(modificatore).where(modificatore.c.voce_id == voce_id))
    if not gia:
        conn.execute(modificatore.insert().values(voce_id=voce_id, bersaglio_tipo="derivata", derivata=DERIVATA,
                                                  parametro=PARAMETRO, tipo="imposta", fonte=fonte, valore=valore))


def re_dei_giochi(conn) -> int | None:
    """Il titolo «Re dei Giochi» con ciò che concede (D9). Solo in un DB che ha già il catalogo degli status: in uno
    vuoto lo crea il seed del programma (app/titoli.py). Idempotente. Ritorna l'id del titolo."""
    if not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return None
    s = SEED_STATUS
    sid, _ = _voce(conn, "status", "", s["nome"], s["descrizione"])
    if conn.scalar(sa.select(status.c.voce_id).where(status.c.voce_id == sid)) is None:
        conn.execute(status.insert().values(voce_id=sid, polarita=s["polarita"], durata_suggerita_s=s["durata_suggerita_s"],
                                            stack_max=s["stack_max"]))
        for f in s["flags"]:
            conn.execute(voce_flag.insert().values(voce_id=sid, flag=f, valore=None))
        _divisore(conn, sid, "attiva", s["divisore"])
    pid, _ = _voce(conn, "abilita", "passiva", SEED_PASSIVA["nome"], SEED_PASSIVA["descrizione"])
    if conn.scalar(sa.select(abilita.c.voce_id).where(abilita.c.voce_id == pid)) is None:
        conn.execute(abilita.insert().values(voce_id=pid, sottotipo="passiva", mech=None, mech_versione=1))
        _divisore(conn, pid, "passiva", SEED_PASSIVA["divisore"])
    aid, _ = _voce(conn, "abilita", "attiva", SEED_ATTIVA["nome"], SEED_ATTIVA["descrizione"])
    if conn.scalar(sa.select(abilita.c.voce_id).where(abilita.c.voce_id == aid)) is None:
        conn.execute(abilita.insert().values(voce_id=aid, sottotipo="attiva", mech=mech_attiva(sid), mech_versione=1))
    tid, _ = _voce(conn, "titolo", "", SEED_TITOLO["nome"], SEED_TITOLO["descrizione"])
    if conn.scalar(sa.select(titolo.c.voce_id).where(titolo.c.voce_id == tid)) is None:
        conn.execute(titolo.insert().values(voce_id=tid, unico=SEED_TITOLO["unico"]))
        for oid in (pid, aid):
            gia = conn.scalar(sa.select(sa.func.count()).select_from(concessione).where(
                concessione.c.fonte_id == tid, concessione.c.oggetto_id == oid))
            if not gia:
                conn.execute(concessione.insert().values(fonte_id=tid, oggetto_id=oid, modo="tratto", parametri=sa.null()))
    return tid


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    tabelle = set(sa.inspect(conn).get_table_names())
    if 'titolo' not in tabelle:
        op.create_table(
            'titolo',
            sa.Column('voce_id', sa.Integer(), nullable=False),
            sa.Column('rarita', sa.String(length=20), nullable=True),
            sa.Column('unico', sa.Boolean(), server_default='0', nullable=False),
            sa.CheckConstraint('rarita IS NULL OR ' + _in('rarita', RARITA), name=op.f('ck_titolo_rarita')),
            sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_titolo_voce_id_voce')),
            sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_titolo')))
    if 'concessione' not in tabelle:
        op.create_table(
            'concessione',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('fonte_id', sa.Integer(), nullable=False),
            sa.Column('oggetto_id', sa.Integer(), nullable=False),
            sa.Column('modo', sa.String(length=10), nullable=False),
            sa.Column('parametri', sa.JSON(), nullable=True),
            sa.Column('rarita', sa.String(length=20), nullable=True),
            sa.CheckConstraint(_in('modo', MODI), name=op.f('ck_concessione_modo')),
            sa.CheckConstraint('fonte_id <> oggetto_id', name=op.f('ck_concessione_non_se_stessa')),
            sa.CheckConstraint('rarita IS NULL OR ' + _in('rarita', RARITA), name=op.f('ck_concessione_rarita')),
            sa.ForeignKeyConstraint(['fonte_id'], ['voce.id'], name=op.f('fk_concessione_fonte_id_voce')),
            sa.ForeignKeyConstraint(['oggetto_id'], ['voce.id'], name=op.f('fk_concessione_oggetto_id_voce')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_concessione')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('concessione', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_concessione_fonte_id'), ['fonte_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_concessione_oggetto_id'), ['oggetto_id'], unique=False)
    if 'pg_titolo' not in tabelle:
        op.create_table(
            'pg_titolo',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=False),
            sa.Column('titolo_id', sa.Integer(), nullable=False),
            sa.Column('acquisito_at', sa.String(length=40), server_default='', nullable=False),
            sa.Column('unico_blocco', sa.Integer(), nullable=True),
            sa.CheckConstraint('unico_blocco IS NULL OR unico_blocco = titolo_id', name=op.f('ck_pg_titolo_unico_blocco')),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_pg_titolo_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['titolo_id'], ['titolo.voce_id'], name=op.f('fk_pg_titolo_titolo_id_titolo')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_titolo')),
            sa.UniqueConstraint('pg_id', 'titolo_id', name=op.f('uq_pg_titolo_pg_id_titolo_id')),
            sa.UniqueConstraint('unico_blocco', name=op.f('uq_pg_titolo_unico_blocco')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('pg_titolo', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_pg_titolo_pg_id'), ['pg_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_pg_titolo_titolo_id'), ['titolo_id'], unique=False)
    if 'roll_titolo' not in tabelle:
        op.create_table(
            'roll_titolo',
            sa.Column('roll_id', sa.Integer(), nullable=False),
            sa.Column('titolo_id', sa.Integer(), nullable=False),
            sa.Column('mod', sa.Integer(), server_default='0', nullable=False),
            sa.Column('testo', sa.String(length=200), server_default='', nullable=False),
            sa.ForeignKeyConstraint(['roll_id'], ['rolls.id'], name=op.f('fk_roll_titolo_roll_id_rolls'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['titolo_id'], ['titolo.voce_id'], name=op.f('fk_roll_titolo_titolo_id_titolo')),
            sa.PrimaryKeyConstraint('roll_id', 'titolo_id', name=op.f('pk_roll_titolo')))
        with op.batch_alter_table('roll_titolo', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_roll_titolo_titolo_id'), ['titolo_id'], unique=False)

    if 'concessione_id' not in {c["name"] for c in sa.inspect(conn).get_columns('pg_abilita')}:
        prima = _riflessa(conn, 'pg_abilita', sqlite_autoincrement=True)  # l'id di un'istanza non si riusa mai
        with op.batch_alter_table('pg_abilita', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.add_column(sa.Column('concessione_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(batch_op.f('fk_pg_abilita_concessione_id_concessione'), 'concessione',
                                        ['concessione_id'], ['id'], ondelete='CASCADE')
            batch_op.create_index(batch_op.f('ix_pg_abilita_concessione_id'), ['concessione_id'], unique=False)
    if 'titolo_id' not in {c["name"] for c in sa.inspect(conn).get_columns('forge_entries')}:
        with op.batch_alter_table('forge_entries', schema=None, copy_from=_riflessa(conn, 'forge_entries'),
                                  recreate='always') as batch_op:
            batch_op.add_column(sa.Column('titolo_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(batch_op.f('fk_forge_entries_titolo_id_titolo'), 'titolo', ['titolo_id'],
                                        ['voce_id'])
            batch_op.create_index(batch_op.f('ix_forge_entries_titolo_id'), ['titolo_id'], unique=False)

    # la rarità delle creature: dal nome alla chiave (dalla 0107 la colonna è `rarita_id`, D464: nulla da fare)
    per_chiave = "rarita" in {c["name"] for c in sa.inspect(conn).get_columns("creatura")}
    cambiate = 0
    for vid, r in [] if not per_chiave else conn.execute(sa.select(creatura.c.voce_id, creatura.c.rarita).where(creatura.c.rarita.is_not(None))).all():
        k = PER_TESTO.get(_rarita_norm(r)) if str(r).strip() else None
        if k != r:
            if k is None:
                log.warning("Creatura %s: «%s» non è una rarità. Resta da definire.", vid, r)
            conn.execute(sa.update(creatura).where(creatura.c.voce_id == vid).values(rarita=k))
            cambiate += 1
    if cambiate:
        log.info("Bestiario: %s rarità passate alla chiave stabile.", cambiate)
    nomi_ck = {c["name"] for c in sa.inspect(conn).get_check_constraints('creatura')}
    if 'ck_creatura_rarita' not in nomi_ck and per_chiave:
        with op.batch_alter_table('creatura', schema=None, copy_from=_riflessa(conn, 'creatura'),
                                  recreate='always') as batch_op:
            batch_op.create_check_constraint(batch_op.f('ck_creatura_rarita'), 'rarita IS NULL OR ' + _in('rarita', RARITA))

    tid = re_dei_giochi(conn)
    if tid is not None:
        log.info("Catalogo dei titoli: «Re dei Giochi» (id %s) con la passiva e l'attiva «All In». Non lo ha nessuno.", tid)


def downgrade() -> None:
    # Il programma di prima non ha titoli del catalogo né concessioni: tornando indietro spariscono, con i titoli dati
    # ai personaggi e i titoli allegati ai tiri. Le istanze di abilità che un titolo concedeva restano al personaggio
    # come abilità sue (il programma di prima non sa che venivano da un titolo). Le voci di «Re dei Giochi» restano nel
    # catalogo (abilità, status, modificatori: tutte cose che il programma di prima conosce); il flag
    # `avvisa_scadenza`, che non conosce, si toglie. La rarità delle creature torna il nome di prima.
    conn = op.get_bind()
    conn.execute(voce_flag.delete().where(voce_flag.c.flag == FLAG_AVVISO))
    with op.batch_alter_table('creatura', schema=None, copy_from=_riflessa(conn, 'creatura'), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_creatura_rarita'), type_='check')
    for k, nome in NOMI_DI_PRIMA.items():
        conn.execute(sa.update(creatura).where(creatura.c.rarita == k).values(rarita=nome))
    with op.batch_alter_table('forge_entries', schema=None, copy_from=_riflessa(conn, 'forge_entries'),
                              recreate='always') as batch_op:
        batch_op.drop_index(batch_op.f('ix_forge_entries_titolo_id'))
        batch_op.drop_constraint(batch_op.f('fk_forge_entries_titolo_id_titolo'), type_='foreignkey')
        batch_op.drop_column('titolo_id')
    with op.batch_alter_table('pg_abilita', schema=None, copy_from=_riflessa(conn, 'pg_abilita', sqlite_autoincrement=True),
                              recreate='always') as batch_op:
        batch_op.drop_index(batch_op.f('ix_pg_abilita_concessione_id'))
        batch_op.drop_constraint(batch_op.f('fk_pg_abilita_concessione_id_concessione'), type_='foreignkey')
        batch_op.drop_column('concessione_id')
    with op.batch_alter_table('roll_titolo', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_roll_titolo_titolo_id'))
    op.drop_table('roll_titolo')
    with op.batch_alter_table('pg_titolo', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pg_titolo_titolo_id'))
        batch_op.drop_index(batch_op.f('ix_pg_titolo_pg_id'))
    op.drop_table('pg_titolo')
    with op.batch_alter_table('concessione', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_concessione_oggetto_id'))
        batch_op.drop_index(batch_op.f('ix_concessione_fonte_id'))
    op.drop_table('concessione')
    op.drop_table('titolo')
