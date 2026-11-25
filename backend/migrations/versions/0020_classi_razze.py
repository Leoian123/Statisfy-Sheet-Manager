"""Classi e razze (passo 11, docs/migrazione/SCHEMA.md §3.7, §4.5b, §4.8; D6, D18, D59).

Revisione 0020 (precedente: 0018 finché il passo 10, revisione 0019, non entra nello stesso ramo: unendo i due rami
cambia solo `down_revision`; questa revisione non dipende da nulla che la 0019 porta).
- **Espandi**:
  - `classe` (voce + `parent_id`, l'albero; `rarita`, una chiave del vocabolario chiuso o vuota; `equip_iniziale`,
    gli oggetti con cui parte chi la sceglie alla creazione: JSON finché gli oggetti non sono entità);
  - `razza` (solo la voce);
  - `pg_classe`: le classi acquisite da un personaggio, con il livello a cui le ha ottenute; l'attuale è l'ultima;
  - `characters.razza_id`, `npcs.razza_id`: la razza, con la sua foreign key;
  - `forge_entries.classe_id`, `forge_entries.razza_id`: la voce del catalogo che una classe o una razza della
    libreria della Forgia indica.
- **Trasforma**: nei DB che hanno già un catalogo nascono i dati iniziali (D6): le quattro classi che il programma
  offriva alla creazione (con il flag `scelta_creazione`, l'equipaggiamento iniziale e, per «Mago», il flag
  `incantatore`) e le razze che il programma già nominava, con i loro altri nomi. Una voce che esiste già con quel
  nome si usa com'è.
- **Non si converte** (D59): il testo `characters.classe`, `characters.profile.razza` e `npcs.race` resta com'è, dato
  di prima solo da leggere. Nessun personaggio riceve una classe o una razza.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione è idempotente;
nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0020'
down_revision = '0018'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RARITA = ('comune', 'non_comune', 'raro', 'epico', 'unico', 'leggendario', 'mitico', 'divino')
FLAG_CREAZIONE, FLAG_INCANTATORE = "scelta_creazione", "incantatore"
FLAG_CLASSE = (FLAG_CREAZIONE, FLAG_INCANTATORE)

# Gli stessi valori di app/classi.py `SEED` e app/razze.py `SEED` (un test confronta le due copie).
SEED_CLASSI = [
    {"nome": "Guerriero", "descrizione": "Abilità iniziale: Attacco Possente (15 SP, ricarica 3 turni): +50% danno fisico.",
     "flags": [FLAG_CREAZIONE],
     "equip_iniziale": [
         {"name": "Spada di Ferro", "type": "Arma", "equip_type": "unaMano", "weapon_base": 20, "req": {"STR": 15},
          "weight": 3, "stats_text": "Una mano · Base 20"},
         {"name": "Armatura di Cuoio Rinforzato", "type": "Armatura", "equip_type": "corazza",
          "bonus": {"difesa": 5}, "weight": 5, "stats_text": "Difesa 5"},
         {"name": "Scudo di Legno", "type": "Scudo", "equip_type": "scudo", "bonus": {"blocco": 20},
          "weight": 4, "stats_text": "Blocco 20%"}]},
    {"nome": "Mago", "descrizione": "Abilità iniziale: Dardo Magico (20 MP, ricarica 1 turno): Colpisce sempre.",
     "flags": [FLAG_CREAZIONE, FLAG_INCANTATORE],
     "equip_iniziale": [
         {"name": "Bastone di Frassino", "type": "Arma", "equip_type": "dueMani", "weapon_base": 18,
          "req": {"INT": 15}, "weight": 3, "stats_text": "Due mani · Base 18 · +10% Mana"},
         {"name": "Vesti di Stoffa", "type": "Armatura", "equip_type": "corazza", "bonus": {"difesaMagica": 2},
          "weight": 2, "stats_text": "+3 Regen Mana"},
         {"name": "Grimorio Basilare", "type": "Libro", "equip_type": None, "weight": 1,
          "stats_text": "Dardo Magico + 2 slot liberi"}]},
    {"nome": "Ladro", "descrizione": "Abilità iniziale: Colpo Furtivo (10 SP, ricarica 2 turni): +100% critico se non visto.",
     "flags": [FLAG_CREAZIONE],
     "equip_iniziale": [
         {"name": "Daga Affilata", "type": "Arma", "equip_type": "unaMano", "weapon_base": 15,
          "bonus": {"critico": 5}, "req": {"DEX": 15}, "weight": 1, "stats_text": "Una mano · Base 15 · +5% Critico"},
         {"name": "Armatura di Cuoio Morbido", "type": "Armatura", "equip_type": "corazza",
          "bonus": {"evasione": 10}, "weight": 4, "stats_text": "+10% Evasione"},
         {"name": "Kit da Scasso", "type": "Strumento", "equip_type": None, "weight": 1,
          "stats_text": "Grimaldelli e lime"}]},
    {"nome": "Chierico", "descrizione": "Abilità iniziale: Cura Minore (25 MP, ricarica 1 turno): Ripristina 40–60 HP.",
     "flags": [FLAG_CREAZIONE],
     "equip_iniziale": [
         {"name": "Mazza Benedetta", "type": "Arma", "equip_type": "unaMano", "weapon_base": 20,
          "req": {"STR": 12}, "weight": 3, "stats_text": "Una mano · Base 20 · +10% vs non-morti"},
         {"name": "Vesti Sacre", "type": "Armatura", "equip_type": "corazza", "bonus": {"difesaMagica": 5},
          "weight": 2, "stats_text": "Difesa magica 5"},
         {"name": "Simbolo Sacro", "type": "Accessorio", "equip_type": "tenuto", "weight": 0.5,
          "stats_text": "Tenuto in mano secondaria · Focus divino"}]},
]
SEED_RAZZE = [
    {"nome": "Umano", "alias": ["Umana", "Umani"]},
    {"nome": "Elfo", "alias": []},
    {"nome": "Nano", "alias": []},
    {"nome": "Dragonide", "alias": ["Dragonborn"]},
    {"nome": "Drow", "alias": []},
    {"nome": "Svirfneblin", "alias": []},
    {"nome": "Duergar", "alias": []},
    {"nome": "Halfling", "alias": []},
    {"nome": "Elementale minore", "alias": []},
    {"nome": "Goblin", "alias": []},
]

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
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True))
classe = sa.Table("classe", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
                  sa.Column("rarita", sa.String), sa.Column("equip_iniziale", sa.JSON))
razza = sa.Table("razza", md, sa.Column("voce_id", sa.Integer, primary_key=True))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))

TABELLE_CON_COLONNE = (('characters', ('razza_id',)), ('npcs', ('razza_id',)), ('forge_entries', ('classe_id', 'razza_id')))
VERSO = {'razza_id': 'razza', 'classe_id': 'classe'}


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
    """La tabella com'è adesso (colonne, vincoli CHECK, foreign key, indici): la ricrea il batch, con ciò che si aggiunge."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


# ---------------------------------------------------------------- i dati iniziali

def _trova(conn, tipo: str, nome: str) -> int | None:
    """La voce di quel tipo con quel nome o quell'altro nome."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == "", voce.c.nome_norm == n))
    if vid is None:
        vid = conn.scalar(sa.select(voce_alias.c.voce_id).join(voce, voce.c.id == voce_alias.c.voce_id)
                          .where(voce.c.tipo == tipo, voce.c.sottotipo == "", voce_alias.c.testo_norm == n))
    return vid


def _voce(conn, tipo: str, nome: str, descrizione: str | None) -> int:
    """La voce con quel nome (o quell'altro nome) per quel tipo; se non c'è nasce, definita."""
    vid = _trova(conn, tipo, nome)
    if vid is None:
        ora = _ora()
        vid = conn.execute(voce.insert().values(tipo=tipo, sottotipo="", nome=nome, nome_norm=norm(nome),
                                                descrizione=descrizione, stato="definita", created_at=ora,
                                                updated_at=ora, version=1)).inserted_primary_key[0]
    return vid


def dati_iniziali(conn) -> tuple[int, int]:
    """Le classi e le razze di partenza (D6). Solo in un DB che ha già il catalogo degli status: in uno senza catalogo
    le crea il seed del programma (app/classi.py, app/razze.py). Idempotente: una classe o una razza che c'è già non si
    tocca. Ritorna quante ne sono nate (classi, razze)."""
    if not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return 0, 0
    nate_c = nate_r = 0
    for s in SEED_CLASSI:
        vid = _voce(conn, "classe", s["nome"], s["descrizione"])
        if conn.scalar(sa.select(classe.c.voce_id).where(classe.c.voce_id == vid)) is None:
            conn.execute(classe.insert().values(voce_id=vid, parent_id=None, rarita=None, equip_iniziale=s["equip_iniziale"]))
            for f in s["flags"]:
                if conn.scalar(sa.select(sa.func.count()).select_from(voce_flag)
                               .where(voce_flag.c.voce_id == vid, voce_flag.c.flag == f)) == 0:
                    conn.execute(voce_flag.insert().values(voce_id=vid, flag=f, valore=None))
            nate_c += 1
    for s in SEED_RAZZE:
        vid = _voce(conn, "razza", s["nome"], None)
        if conn.scalar(sa.select(razza.c.voce_id).where(razza.c.voce_id == vid)) is None:
            conn.execute(razza.insert().values(voce_id=vid))
            for a in s["alias"]:
                if _trova(conn, "razza", a) is None:
                    conn.execute(voce_alias.insert().values(voce_id=vid, testo=a, testo_norm=norm(a)))
            nate_r += 1
    return nate_c, nate_r


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    tabelle = set(sa.inspect(conn).get_table_names())
    if 'classe' not in tabelle:
        op.create_table(
            'classe',
            sa.Column('voce_id', sa.Integer(), nullable=False),
            sa.Column('parent_id', sa.Integer(), nullable=True),
            sa.Column('rarita', sa.String(length=20), nullable=True),
            sa.Column('equip_iniziale', sa.JSON(), nullable=True),
            sa.CheckConstraint('rarita IS NULL OR ' + _in('rarita', RARITA), name=op.f('ck_classe_rarita')),
            sa.CheckConstraint('parent_id IS NULL OR parent_id <> voce_id', name=op.f('ck_classe_non_se_stessa')),
            sa.ForeignKeyConstraint(['parent_id'], ['classe.voce_id'], name=op.f('fk_classe_parent_id_classe')),
            sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_classe_voce_id_voce')),
            sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_classe')))
        with op.batch_alter_table('classe', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_classe_parent_id'), ['parent_id'], unique=False)
    if 'razza' not in tabelle:
        op.create_table(
            'razza',
            sa.Column('voce_id', sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_razza_voce_id_voce')),
            sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_razza')))
    if 'pg_classe' not in tabelle:
        op.create_table(
            'pg_classe',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=False),
            sa.Column('classe_id', sa.Integer(), nullable=False),
            sa.Column('livello_ottenuta', sa.Integer(), server_default='1', nullable=False),
            sa.Column('acquisita_at', sa.String(length=40), server_default='', nullable=False),
            sa.CheckConstraint('livello_ottenuta >= 1', name=op.f('ck_pg_classe_livello_ottenuta')),
            sa.ForeignKeyConstraint(['classe_id'], ['classe.voce_id'], name=op.f('fk_pg_classe_classe_id_classe')),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_pg_classe_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_pg_classe')),
            sa.UniqueConstraint('pg_id', 'classe_id', name=op.f('uq_pg_classe_pg_id_classe_id')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('pg_classe', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_pg_classe_classe_id'), ['classe_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_pg_classe_pg_id'), ['pg_id'], unique=False)

    for tabella, colonne in TABELLE_CON_COLONNE:
        presenti = {c["name"] for c in sa.inspect(conn).get_columns(tabella)}
        mancanti = [c for c in colonne if c not in presenti]
        if not mancanti:
            continue
        with op.batch_alter_table(tabella, schema=None, copy_from=_riflessa(conn, tabella), recreate='always') as batch_op:
            for col in mancanti:
                batch_op.add_column(sa.Column(col, sa.Integer(), nullable=True))
                batch_op.create_foreign_key(batch_op.f(f'fk_{tabella}_{col}_{VERSO[col]}'), VERSO[col], [col], ['voce_id'])
                batch_op.create_index(batch_op.f(f'ix_{tabella}_{col}'), [col], unique=False)

    classi, razze = dati_iniziali(conn)
    if classi or razze:
        log.info("Catalogo: %s classi e %s razze di partenza. Nessun personaggio le riceve: classe e razza scritte "
                 "sulle schede restano com'erano, da leggere.", classi, razze)


def downgrade() -> None:
    # Il programma di prima non ha classi né razze del catalogo: tornando indietro spariscono le tabelle, le classi
    # acquisite dai personaggi e la razza per id. Classe e razza scritte prima sulle schede sono sempre rimaste dove
    # erano. Le voci restano nel catalogo, con i loro altri nomi (il programma di prima conosce i tipi `classe` e
    # `razza` di `voce`); i loro modificatori e ciò che concedevano si tolgono, perché il programma di prima non li
    # applicherebbe; le abilità che una classe o una razza concedeva come tratto restano al personaggio come abilità
    # sue. I due flag delle classi, che il programma di prima non conosce, si tolgono.
    conn = op.get_bind()
    fonti = sa.select(voce.c.id).where(voce.c.tipo.in_(('classe', 'razza')))
    righe = sa.select(concessione.c.id).where(concessione.c.fonte_id.in_(fonti))
    conn.execute(sa.update(pg_abilita).where(pg_abilita.c.concessione_id.in_(righe)).values(concessione_id=None))
    conn.execute(concessione.delete().where(concessione.c.fonte_id.in_(fonti)))
    conn.execute(modificatore.delete().where(modificatore.c.voce_id.in_(fonti)))
    conn.execute(voce_flag.delete().where(voce_flag.c.flag.in_(FLAG_CLASSE)))
    for tabella, colonne in reversed(TABELLE_CON_COLONNE):
        with op.batch_alter_table(tabella, schema=None, copy_from=_riflessa(conn, tabella), recreate='always') as batch_op:
            for col in reversed(colonne):
                batch_op.drop_index(batch_op.f(f'ix_{tabella}_{col}'))
                batch_op.drop_constraint(batch_op.f(f'fk_{tabella}_{col}_{VERSO[col]}'), type_='foreignkey')
                batch_op.drop_column(col)
    with op.batch_alter_table('pg_classe', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pg_classe_pg_id'))
        batch_op.drop_index(batch_op.f('ix_pg_classe_classe_id'))
    op.drop_table('pg_classe')
    op.drop_table('razza')
    with op.batch_alter_table('classe', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_classe_parent_id'))
    op.drop_table('classe')
