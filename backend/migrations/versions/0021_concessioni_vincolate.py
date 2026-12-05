"""Concessioni vincolate e bonus come passive (docs/migrazione/archivio/D80_D82.md; D76, D80, D82, scelta tecnica 1000).

Revisione 0021 (precedente: 0020, classi e razze).
- **Espandi**: `concessione.vincolata` (vero / falso, predefinito falso).
- **Trasforma**:
  - *D80, scelta 1000.* Ogni concessione che esiste diventa **non vincolata**, tranne le **abilità** concesse dal
    titolo «Re dei Giochi», che sono vincolate al titolo. Le istanze di abilità (`pg_abilita.concessione_id`) di una
    concessione che non è più vincolata diventano del personaggio: gli sono state consegnate.
  - *D82.* I modificatori scritti direttamente su un titolo, un talento, una classe o una razza diventano
    un'**abilità passiva** che li porta, concessa dalla fonte (non vincolata). La passiva prende il nome della fonte;
    se quel nome è già di un'altra passiva, «Nome (bonus)», «Nome (bonus 2)»… I nomi sono **proposti**: li rivede
    l'autore (docs/migrazione/DA_RIVEDERE.md, «Passive generate da D82»). Chi aveva la fonte riceve la passiva, così
    i suoi numeri restano quelli di prima: per una classe anche chi ha una sua specializzazione, che fino a ieri ne
    ereditava i modificatori.
  - *D76.* Chi possiede un talento senza rarità, o a una rarità più bassa di quella della definizione, sale alla
    rarità della definizione, che è la minima.
- **Contrai**: `concessione.modo` (`tratto` / `dotazione`) e il suo vincolo CHECK.
- **Non fa**: il tetto di critico e blocco (D69) è un parametro scritto nel programma, non nel database.

Tornando indietro (`downgrade`) torna `modo`: `tratto` per le concessioni vincolate, `dotazione` per le altre. **Si
perde**: quali concessioni di prima erano `tratto` e sono diventate non vincolate (tornano `dotazione`); le passive
nate dai modificatori restano abilità del catalogo concesse come `dotazione`, e i modificatori **non** tornano sulle
fonti (chi ha la passiva tiene gli stessi numeri: il programma di prima conta le passive conosciute); le rarità
alzate per D76 restano alzate.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione è idempotente;
nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0021'
down_revision = '0020'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RARITA = ('comune', 'non_comune', 'raro', 'epico', 'unico', 'leggendario', 'mitico', 'divino')
MODI = ('tratto', 'dotazione')
FONTI = ('titolo', 'talento', 'classe', 'razza')  # le voci che concedono: non portano più modificatori diretti (D82)
# D80: «le concessioni che esistono diventano tutte non vincolate, tranne le abilità di "Re dei Giochi"». È il solo
# nome che questa revisione conosce, come la 0018 che lo ha creato; il programma non lo conosce.
TITOLO_VINCOLATO = "Re dei Giochi"
PASSIVA = "passiva"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("creata_da", sa.Integer),
                sa.Column("x_ciclo", sa.Integer), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
                sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                        sa.Column("fonte", sa.String))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer), sa.Column("modo", sa.String), sa.Column("vincolata", sa.Boolean),
                       sa.Column("parametri", sa.JSON))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer), sa.Column("parent_id", sa.Integer),
                      sa.Column("grado", sa.Integer), sa.Column("pct", sa.Float), sa.Column("cicli_chiusi", sa.Integer),
                      sa.Column("usi", sa.Integer), sa.Column("acquisita_at", sa.String),
                      sa.Column("concessione_id", sa.Integer))
pg_titolo = sa.Table("pg_titolo", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                     sa.Column("titolo_id", sa.Integer))
talento = sa.Table("talento", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("rarita", sa.String))
pg_talento = sa.Table("pg_talento", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("talento_id", sa.Integer), sa.Column("rarita", sa.String))
classe = sa.Table("classe", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer))
pg_classe = sa.Table("pg_classe", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                     sa.Column("classe_id", sa.Integer))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("razza_id", sa.Integer))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("razza_id", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli CHECK, foreign key, indici): la ricrea il batch."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


# ---------------------------------------------------------------- D80: vincolata

def vincola(conn) -> int:
    """Le concessioni che esistono (ancora con `modo`) diventano non vincolate, tranne le abilità di «Re dei Giochi».
    Le istanze di una concessione non più vincolata diventano del personaggio. Ritorna quante sono vincolate."""
    conn.execute(sa.update(concessione).values(vincolata=False))
    n = norm(TITOLO_VINCOLATO)
    titoli = sa.select(voce.c.id).where(voce.c.tipo == "titolo", voce.c.nome_norm == n)
    abilita_ = sa.select(voce.c.id).where(voce.c.tipo == "abilita")
    conn.execute(sa.update(concessione).where(concessione.c.fonte_id.in_(titoli), concessione.c.oggetto_id.in_(abilita_))
                 .values(vincolata=True))
    libere = sa.select(concessione.c.id).where(concessione.c.vincolata.is_(False))
    conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(libere)).values(concessione_id=None))
    status_ = sa.select(voce.c.id).where(voce.c.tipo == "status")
    persi = conn.scalar(sa.select(sa.func.count()).select_from(concessione).where(
        concessione.c.modo == "tratto", concessione.c.vincolata.is_(False), concessione.c.oggetto_id.in_(status_)))
    if persi:
        log.warning("Concessioni: %s status erano concessi «finché si possiede la fonte» e ora non sono vincolati: chi "
                    "ha già la fonte non li ha più addosso finché il Master non li applica o non segna la concessione "
                    "come vincolata.", persi)
    return conn.scalar(sa.select(sa.func.count()).select_from(concessione).where(concessione.c.vincolata.is_(True))) or 0


# ---------------------------------------------------------------- D82: i modificatori delle fonti diventano passive

def _nome_libero(conn, nome: str) -> str:
    """Il nome proposto per la passiva: quello della fonte; se è già di un'altra passiva (o un suo altro nome),
    «Nome (bonus)», «Nome (bonus 2)»…"""
    def preso(n: str) -> bool:
        k = norm(n)
        if conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA,
                                                  voce.c.nome_norm == k)) is not None:
            return True
        return conn.scalar(sa.select(voce_alias.c.id).join(voce, voce.c.id == voce_alias.c.voce_id)
                           .where(voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA,
                                  voce_alias.c.testo_norm == k)) is not None
    base = str(nome)[:108]
    candidato, i = base, 1
    while preso(candidato):
        candidato = f"{base} (bonus)" if i == 1 else f"{base} (bonus {i})"
        i += 1
    return candidato


def _detentori(conn, fonte_id: int, tipo: str) -> list[tuple[str, int]]:
    """Chi fino a ieri contava i modificatori di quella fonte: [("pg_id" | "npc_id", id)]."""
    if tipo == "titolo":
        return [("pg_id", i) for i in conn.scalars(sa.select(pg_titolo.c.pg_id).where(pg_titolo.c.titolo_id == fonte_id))]
    if tipo == "talento":
        righe = conn.execute(sa.select(pg_talento.c.pg_id, pg_talento.c.npc_id).where(pg_talento.c.talento_id == fonte_id)).all()
        return [("pg_id", p) if p is not None else ("npc_id", n) for p, n in righe]
    if tipo == "razza":
        return ([("pg_id", i) for i in conn.scalars(sa.select(characters.c.id).where(characters.c.razza_id == fonte_id))]
                + [("npc_id", i) for i in conn.scalars(sa.select(npcs.c.id).where(npcs.c.razza_id == fonte_id))])
    # una classe: anche chi ha una sua specializzazione ne ereditava i modificatori
    madri = dict(conn.execute(sa.select(classe.c.voce_id, classe.c.parent_id)).all())

    def discende(k: int) -> bool:
        visti = set()
        while k is not None and k not in visti:
            if k == fonte_id:
                return True
            visti.add(k)
            k = madri.get(k)
        return False
    ids = [k for k in madri if discende(k)]
    return [("pg_id", i) for i in sorted(set(conn.scalars(sa.select(pg_classe.c.pg_id).where(pg_classe.c.classe_id.in_(ids)))))]


def passive_dai_modificatori(conn) -> list[tuple[str, str, str]]:
    """Ogni fonte che porta modificatori diretti li cede a una passiva nuova, che concede (non vincolata).
    Idempotente: dopo, nessuna fonte ha più modificatori. Ritorna [(tipo della fonte, fonte, nome della passiva)]."""
    fonti = conn.execute(
        sa.select(voce.c.id, voce.c.tipo, voce.c.nome).where(
            voce.c.tipo.in_(FONTI), voce.c.id.in_(sa.select(modificatore.c.voce_id).where(modificatore.c.voce_id.is_not(None))))
        .order_by(voce.c.id)).all()
    nate = []
    for fid, tipo, nome in fonti:
        proposto, ora = _nome_libero(conn, nome), _ora()
        pid = conn.execute(voce.insert().values(
            tipo="abilita", sottotipo=PASSIVA, nome=proposto, nome_norm=norm(proposto),
            descrizione=f"Bonus di «{nome}».", stato="definita", created_at=ora, updated_at=ora,
            version=1)).inserted_primary_key[0]
        conn.execute(abilita.insert().values(voce_id=pid, sottotipo=PASSIVA, mech=sa.null(), mech_versione=1))
        conn.execute(sa.update(modificatore).where(modificatore.c.voce_id == fid).values(voce_id=pid, fonte="passiva"))
        conn.execute(concessione.insert().values(fonte_id=fid, oggetto_id=pid, vincolata=False, parametri=sa.null()))
        for col, chi in _detentori(conn, fid, tipo):
            if chi is None:
                continue
            gia = conn.scalar(sa.select(pg_abilita.c.id).where(pg_abilita.c[col] == chi, pg_abilita.c.abilita_id == pid))
            if gia is None:
                conn.execute(pg_abilita.insert().values(**{col: chi}, abilita_id=pid, parent_id=None, grado=1, pct=0,
                                                        cicli_chiusi=0, usi=0, acquisita_at=ora, concessione_id=None))
        nate.append((tipo, nome, proposto))
    return nate


# ---------------------------------------------------------------- D76: la rarità minima di un talento

def rarita_minima(conn) -> int:
    """Chi possiede un talento senza rarità, o sotto quella della definizione, sale a quella della definizione."""
    if "rarita" not in {c["name"] for c in sa.inspect(conn).get_columns("pg_talento")}:
        return 0  # dalla 0107 la rarità è `rarita_id` (D464): la regola la tiene app/talenti.py
    grado = {k: i for i, k in enumerate(RARITA)}
    alzati = 0
    righe = conn.execute(sa.select(pg_talento.c.id, pg_talento.c.rarita, talento.c.rarita)
                         .join(talento, talento.c.voce_id == pg_talento.c.talento_id)
                         .where(talento.c.rarita.is_not(None))).all()
    for rid, sua, minima in righe:
        if sua is None or grado.get(sua, -1) < grado.get(minima, -1):
            conn.execute(sa.update(pg_talento).where(pg_talento.c.id == rid).values(rarita=minima))
            alzati += 1
    return alzati


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    colonne = _colonne(conn, 'concessione')
    if 'vincolata' not in colonne:
        with op.batch_alter_table('concessione', schema=None, copy_from=_riflessa(conn, 'concessione', sqlite_autoincrement=True),
                                  recreate='always') as batch_op:
            batch_op.add_column(sa.Column('vincolata', sa.Boolean(), server_default='0', nullable=False))
    if 'modo' in colonne:
        vincolate = vincola(conn)
        with op.batch_alter_table('concessione', schema=None, copy_from=_riflessa(conn, 'concessione', sqlite_autoincrement=True),
                                  recreate='always') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_concessione_modo'), type_='check')
            batch_op.drop_column('modo')
        totale = conn.scalar(sa.select(sa.func.count()).select_from(concessione)) or 0
        if totale:
            log.info("Concessioni: %s in tutto, %s vincolate (le abilità di «%s»), le altre non vincolate.",
                     totale, vincolate, TITOLO_VINCOLATO)
    nate = passive_dai_modificatori(conn)
    for tipo, fonte, passiva in nate:
        log.info("D82: i modificatori di «%s» (%s) sono ora la passiva «%s», che concede. Nome proposto: rivedilo.",
                 fonte, tipo, passiva)
    alzati = rarita_minima(conn)
    if alzati:
        log.info("D76: %s talenti posseduti sono saliti alla rarità della loro definizione.", alzati)


def downgrade() -> None:
    # Torna `modo`: `tratto` per le concessioni vincolate, `dotazione` per le altre. Che una concessione oggi non
    # vincolata fosse prima un `tratto` non si sa più. Le passive nate dai modificatori delle fonti restano nel
    # catalogo, concesse come `dotazione`: i modificatori non tornano sulle fonti (chi ha la passiva tiene gli stessi
    # numeri, perché il programma di prima conta le passive conosciute). Le rarità alzate per D76 restano.
    conn = op.get_bind()
    colonne = _colonne(conn, 'concessione')
    if 'modo' not in colonne:
        with op.batch_alter_table('concessione', schema=None, copy_from=_riflessa(conn, 'concessione', sqlite_autoincrement=True),
                                  recreate='always') as batch_op:
            batch_op.add_column(sa.Column('modo', sa.String(length=10), nullable=True))
    if 'vincolata' in colonne:
        conn.execute(sa.update(concessione).where(concessione.c.vincolata.is_(True)).values(modo=MODI[0]))
        conn.execute(sa.update(concessione).where(concessione.c.vincolata.is_not(True)).values(modo=MODI[1]))
        with op.batch_alter_table('concessione', schema=None, copy_from=_riflessa(conn, 'concessione', sqlite_autoincrement=True),
                                  recreate='always') as batch_op:
            batch_op.alter_column('modo', existing_type=sa.String(length=10), nullable=False)
            batch_op.create_check_constraint(batch_op.f('ck_concessione_modo'), _in('modo', MODI))
            batch_op.drop_column('vincolata')
