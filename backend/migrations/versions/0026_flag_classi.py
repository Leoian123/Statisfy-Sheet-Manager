"""Le classi non hanno flag: «Incantatore» è una passiva concessa (docs/migrazione/archivio/D83.md; D83, D80, D82).

Revisione 0026 (precedente: 0025).
- **Espandi**: `classe.scelta_creazione` (vero / falso, predefinito falso). «Si può scegliere creando un personaggio»
  è una proprietà della definizione, come la rarità: dice come la classe si propone nel catalogo, non che cosa succede
  a chi la possiede (D83, chiarimento).
- **Trasforma**:
  - il flag `scelta_creazione` delle classi diventa la colonna;
  - il flag `incantatore` delle classi diventa una **concessione**: nasce (una volta sola) la passiva «Incantatore»,
    che porta il flag `incantatore`; ogni classe che aveva il flag la concede, **non vincolata** (D80: predefinito, e
    «le concessioni che esistono diventano tutte non vincolate»; come la revisione 0021 per i bonus). La riceve chi
    ha acquisito una di quelle classi **o una loro specializzazione**: fino a ieri il flag valeva per tutte le classi
    acquisite e si ereditava dalla madre, quindi chi era incantatore lo resta. Se nel catalogo c'è già un'abilità con
    il flag `incantatore` si usa quella; se c'è già una passiva di nome «Incantatore» (o con quell'altro nome) il
    flag va su quella, e la revisione lo scrive nel registro.
- **Contrai**: le righe di `voce_flag` di classi, razze, titoli e talenti. Da oggi una fonte non porta flag di
  comportamento: concede entità, e i flag stanno solo su ciò che agisce (abilità e status).

Tornando indietro (`downgrade`): le classi che concedono un'abilità con il flag `incantatore` riprendono il flag; il
flag si toglie dalle abilità (il programma di prima non lo legge lì); `scelta_creazione` torna un flag e la colonna
sparisce. **Si perde**: chi era incantatore per una passiva avuta da un'altra fonte (un titolo, una razza, il Master a
mano) non lo è più, perché il programma di prima guarda solo le classi; chi aveva cambiato classe tenendo la passiva
torna incantatore solo se quella classe è ancora fra le sue. La passiva, le sue concessioni e le istanze di chi la
possiede **restano** nel catalogo e sulle schede, come un'abilità qualsiasi: nulla si cancella.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione è idempotente;
nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0026'
down_revision = '0025'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

FLAG_CREAZIONE, FLAG_INCANTATORE = "scelta_creazione", "incantatore"
FONTI = ('classe', 'razza', 'titolo', 'talento')  # le voci che concedono: non portano flag di comportamento (D83)
TIPO_PASSIVA = "passiva"
# La passiva che nasce: gli stessi valori di app/abilita.py, `SEED_INCANTATORE` (contratto provato da un test).
PASSIVA = {"nome": "Incantatore", "descrizione": "Chi la possiede è un incantatore.", "flags": [FLAG_INCANTATORE]}

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer), sa.Column("vincolata", sa.Boolean),
                       sa.Column("parametri", sa.JSON))
classe = sa.Table("classe", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
                  sa.Column("scelta_creazione", sa.Boolean))
pg_classe = sa.Table("pg_classe", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                     sa.Column("classe_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("abilita_id", sa.Integer), sa.Column("parent_id", sa.Integer),
                      sa.Column("grado", sa.Integer), sa.Column("pct", sa.Float), sa.Column("cicli_chiusi", sa.Integer),
                      sa.Column("usi", sa.Integer), sa.Column("acquisita_at", sa.String),
                      sa.Column("concessione_id", sa.Integer))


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


def _con_flag(tipo: str, flag: str):
    """Gli id delle voci di quel tipo che portano quel flag."""
    return sa.select(voce_flag.c.voce_id).where(
        voce_flag.c.flag == flag, voce_flag.c.voce_id.in_(sa.select(voce.c.id).where(voce.c.tipo == tipo)))


# ---------------------------------------------------------------- scelta_creazione: dal flag alla colonna

def creazione(conn) -> int:
    """Le classi con il flag `scelta_creazione` lo portano sulla colonna; il flag si toglie. Ritorna quante."""
    ids = list(conn.scalars(_con_flag("classe", FLAG_CREAZIONE)))
    if ids:
        conn.execute(sa.update(classe).where(classe.c.voce_id.in_(ids)).values(scelta_creazione=True))
        conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag == FLAG_CREAZIONE, voce_flag.c.voce_id.in_(ids)))
    return len(ids)


# ---------------------------------------------------------------- incantatore: dal flag alla passiva concessa

def passiva_incantatore(conn) -> tuple[int, str]:
    """La passiva che porta il flag `incantatore`: (id, com'è stata trovata). Nell'ordine: un'abilità che ha già il
    flag (`c'era`); una passiva con quel nome o quell'altro nome, che prende il flag (`adottata`); una nuova (`nata`)."""
    gia = conn.scalar(_con_flag("abilita", FLAG_INCANTATORE).order_by(voce_flag.c.voce_id).limit(1))
    if gia is not None:
        return gia, "c'era"
    n = norm(PASSIVA["nome"])
    passive = sa.select(voce.c.id).where(voce.c.tipo == "abilita", voce.c.sottotipo == TIPO_PASSIVA)
    pid = conn.scalar(passive.where(voce.c.nome_norm == n))
    if pid is None:
        pid = conn.scalar(sa.select(voce_alias.c.voce_id).where(voce_alias.c.testo_norm == n,
                                                                voce_alias.c.voce_id.in_(passive)).limit(1))
    come = "adottata"
    if pid is None:
        ora, come = _ora(), "nata"
        pid = conn.execute(voce.insert().values(
            tipo="abilita", sottotipo=TIPO_PASSIVA, nome=PASSIVA["nome"], nome_norm=n, descrizione=PASSIVA["descrizione"],
            stato="definita", created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
        conn.execute(abilita.insert().values(voce_id=pid, sottotipo=TIPO_PASSIVA, mech=sa.null(), mech_versione=1))
    conn.execute(voce_flag.insert().values(voce_id=pid, flag=FLAG_INCANTATORE, valore=sa.null()))
    return pid, come


def _specializzazioni(conn, classe_id: int) -> list[int]:
    """La classe e tutte le sue specializzazioni: fino a ieri ne ereditavano il flag."""
    madri = dict(conn.execute(sa.select(classe.c.voce_id, classe.c.parent_id)).all())

    def discende(k) -> bool:
        visti = set()
        while k is not None and k not in visti:
            if k == classe_id:
                return True
            visti.add(k)
            k = madri.get(k)
        return False
    return [k for k in madri if discende(k)]


def incantatori(conn) -> tuple[list[str], int, str | None]:
    """Ogni classe con il flag `incantatore` concede la passiva (non vincolata) e perde il flag; chi aveva la classe
    o una sua specializzazione riceve la passiva. Idempotente: dopo, nessuna classe ha il flag.
    Ritorna (i nomi delle classi, quanti personaggi l'hanno ricevuta, come è stata trovata la passiva)."""
    righe = conn.execute(sa.select(voce.c.id, voce.c.nome).where(voce.c.id.in_(_con_flag("classe", FLAG_INCANTATORE)))
                         .order_by(voce.c.id)).all()
    if not righe:
        return [], 0, None
    pid, come = passiva_incantatore(conn)
    ora, ricevute = _ora(), 0
    for kid, _nome in righe:
        if conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == kid,
                                                         concessione.c.oggetto_id == pid).limit(1)) is None:
            conn.execute(concessione.insert().values(fonte_id=kid, oggetto_id=pid, vincolata=False, parametri=sa.null()))
        chi = sorted(set(conn.scalars(sa.select(pg_classe.c.pg_id)
                                      .where(pg_classe.c.classe_id.in_(_specializzazioni(conn, kid))))))
        for pg in chi:
            if conn.scalar(sa.select(pg_abilita.c.id).where(pg_abilita.c.pg_id == pg,
                                                            pg_abilita.c.abilita_id == pid).limit(1)) is None:
                conn.execute(pg_abilita.insert().values(pg_id=pg, abilita_id=pid, parent_id=None, grado=1, pct=0,
                                                        cicli_chiusi=0, usi=0, acquisita_at=ora, concessione_id=None))
                ricevute += 1
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag == FLAG_INCANTATORE,
                                            voce_flag.c.voce_id.in_([kid for kid, _ in righe])))
    return [nome for _, nome in righe], ricevute, come


def flag_delle_fonti(conn) -> int:
    """Toglie ogni flag rimasto su una classe, una razza, un titolo o un talento (D83). Ritorna quanti."""
    fonti = sa.select(voce.c.id).where(voce.c.tipo.in_(FONTI))
    return conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id.in_(fonti))).rowcount


def trasforma(conn) -> dict:
    """Tutta la trasformazione dei dati, idempotente: {creazione, classi, ricevute, passiva, tolti}."""
    quante = creazione(conn)
    classi, ricevute, come = incantatori(conn)
    return {"creazione": quante, "classi": classi, "ricevute": ricevute, "passiva": come,
            "tolti": flag_delle_fonti(conn)}


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    if 'scelta_creazione' not in _colonne(conn, 'classe'):
        with op.batch_alter_table('classe', schema=None, copy_from=_riflessa(conn, 'classe'), recreate='always') as batch_op:
            batch_op.add_column(sa.Column('scelta_creazione', sa.Boolean(), server_default='0', nullable=False))
    esito = trasforma(conn)
    if esito["creazione"]:
        log.info("D83: %s classi si scelgono alla creazione: da flag a proprietà della classe.", esito["creazione"])
    if esito["classi"]:
        log.info("D83: «%s» (passiva %s) è ora concessa, non vincolata, da: %s. L'hanno ricevuta %s personaggi. Se "
                 "deve valere solo finché si ha la classe, segna la concessione come vincolata.",
                 PASSIVA["nome"], esito["passiva"], ", ".join(esito["classi"]), esito["ricevute"])
    if esito["tolti"]:
        log.warning("D83: tolti %s flag da classi, razze, titoli o talenti: una fonte non porta flag di comportamento.",
                    esito["tolti"])


def ritorna(conn) -> tuple[int, int]:
    """Tornando indietro: il flag `incantatore` torna sulle classi che concedono un'abilità che lo porta e si toglie
    dalle abilità; `scelta_creazione` torna un flag. Idempotente. Ritorna (classi di incantatori, classi di creazione)."""
    con_flag = _con_flag("abilita", FLAG_INCANTATORE)
    classi_ = sa.select(voce.c.id).where(voce.c.tipo == "classe")
    incantatrici = sorted(set(conn.scalars(sa.select(concessione.c.fonte_id).where(
        concessione.c.oggetto_id.in_(con_flag), concessione.c.fonte_id.in_(classi_)))))
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag == FLAG_INCANTATORE,
                                            voce_flag.c.voce_id.in_(sa.select(voce.c.id).where(voce.c.tipo == "abilita"))))
    creazione_ = list(conn.scalars(sa.select(classe.c.voce_id).where(classe.c.scelta_creazione.is_(True))
                                   .order_by(classe.c.voce_id))) if 'scelta_creazione' in _colonne(conn, 'classe') else []
    for ids, flag in ((incantatrici, FLAG_INCANTATORE), (creazione_, FLAG_CREAZIONE)):
        for kid in ids:
            if conn.scalar(sa.select(sa.func.count()).select_from(voce_flag)
                           .where(voce_flag.c.voce_id == kid, voce_flag.c.flag == flag)) == 0:
                conn.execute(voce_flag.insert().values(voce_id=kid, flag=flag, valore=sa.null()))
    return len(incantatrici), len(creazione_)


def downgrade() -> None:
    # La passiva, le sue concessioni e le istanze di chi la possiede restano: nulla si cancella. Chi era incantatore
    # per una passiva avuta da una fonte che non è una classe non lo è più (il programma di prima guarda le classi).
    conn = op.get_bind()
    ritorna(conn)
    if 'scelta_creazione' in _colonne(conn, 'classe'):
        with op.batch_alter_table('classe', schema=None, copy_from=_riflessa(conn, 'classe'), recreate='always') as batch_op:
            batch_op.drop_column('scelta_creazione')
