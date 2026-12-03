"""Il catalogo delle abilità (passo 7a, docs/migrazione/SCHEMA.md §3.4 e §3.5; D1, D3, D16, D20, D34, D36, D59, D60).

Revisione 0013 (precedente: 0012). Solo «espandi» e dati di catalogo: nessun valore dei personaggi cambia e le
abilità scritte oggi sulle schede non si toccano (D59: non si convertono).
- `voce.tipo` accetta `categoria_skill` e `voce` riceve il vincolo `UNIQUE(id, sottotipo)`, che serve alla foreign
  key composta di `abilita`: il tipo scritto accanto all'abilità è per forza quello della sua voce.
- `categoria_skill` (PK `voce_id`): le categorie delle skill, un elenco curato dal Master (D60).
- `abilita` (PK `voce_id`): le definizioni di base. Il dio è obbligatorio per i miracoli e vietato agli altri, la
  potenza `a + b × Fede` è solo dei miracoli, sfera, categoria e derivazione solo delle skill: lo impone il database.
- `incantesimo_sfera`: le sfere di un incantesimo, con `grado_richiesto` vuoto = non stimato (D3).
Dati di partenza (seed provvisori, il Master li cambia dall'editor):
- dieci categorie, ricavate dalle categorie libere scritte sulle schede, con i doppioni come alias;
- la skill «conoscenza della sfera» per ogni sfera che non ce l'ha (D3: una per sfera), con l'alias «Gravità» su
  quella di Spatium (D36).
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati è
idempotente (su un DB vuoto crea, su uno già trasformato non cambia nulla); nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0013'
down_revision = '0012'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI_PRIMA = ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza',
              'titolo', 'creatura', 'dominio')
TIPI_DOPO = TIPI_PRIMA + ('categoria_skill',)
TIPI_ABILITA = ('incantesimo', 'miracolo', 'skill', 'passiva', 'attiva')

# D60: l'elenco di partenza delle categorie. (nome, alias, descrizione)
CATEGORIE = (
    ("Generale", ("Utility", "Tecniche e utilità"),
     "Ciò che non ha una categoria più precisa: mestieri di tutti i giorni, tecniche, utilità."),
    ("Combattimento", ("Combat", "Marziale"), "Armi, stili e tecniche di combattimento."),
    ("Difesa", ("Defense", "Resistenza e sopravvivenza"), "Schivare, parare, resistere, sopravvivere."),
    ("Artigianato", ("Craft",), "Creare e lavorare oggetti, cibo, pozioni."),
    ("Raccolta", ("Gathering",), "Raccogliere materiali e risorse."),
    ("Conoscenza", ("Knowledge", "Percezione e conoscenza"), "Sapere, riconoscere, analizzare, percepire."),
    ("Lingua", ("Language",), "Le lingue parlate e scritte."),
    ("Sociale", ("Social",), "Parlare, convincere, trattare."),
    ("Classe", ("Passiva di classe",), "Abilità che vengono dalla classe."),
    ("Sfera della magia", (), "La conoscenza di una sfera della magia (D3)."),
)
CATEGORIA_SFERE = "Sfera della magia"
ALIAS_CONOSCENZE = {"Spatium": ("Gravità",)}  # D36


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _voce(dopo: bool) -> sa.Table:
    """La tabella com'è prima (`dopo` falso) e dopo questa revisione: la ricostruzione parte da qui e non da ciò
    che SQLite sa dire di lei, così vincoli e indici conservano il loro nome."""
    m = sa.MetaData()
    sa.Table('users', m, sa.Column('id', sa.Integer, primary_key=True))
    return sa.Table(
        'voce', m,
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('tipo', sa.String(length=20), nullable=False),
        sa.Column('sottotipo', sa.String(length=20), server_default='', nullable=False),
        sa.Column('nome', sa.String(length=120), nullable=False),
        sa.Column('nome_norm', sa.String(length=120), nullable=False),
        sa.Column('descrizione', sa.Text(), nullable=True),
        sa.Column('stato', sa.String(length=12), server_default='abbozzo', nullable=False),
        sa.Column('creata_da', sa.Integer(), nullable=True),
        sa.Column('x_ciclo', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.String(length=40), nullable=False),
        sa.Column('updated_at', sa.String(length=40), nullable=False),
        sa.Column('version', sa.Integer(), server_default='1', nullable=False),
        sa.CheckConstraint("stato IN ('abbozzo', 'definita', 'archiviata')", name='ck_voce_stato'),
        sa.CheckConstraint(_in('tipo', TIPI_DOPO if dopo else TIPI_PRIMA), name='ck_voce_tipo'),
        sa.ForeignKeyConstraint(['creata_da'], ['users.id'], name='fk_voce_creata_da_users'),
        sa.PrimaryKeyConstraint('id', name='pk_voce'),
        sa.UniqueConstraint('tipo', 'sottotipo', 'nome_norm', name='uq_voce_tipo_sottotipo_nome_norm'),
        *([sa.UniqueConstraint('id', 'sottotipo', name='uq_voce_id_sottotipo')] if dopo else []))


md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text),
    sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
    sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
sfera = sa.Table("sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
categoria_skill = sa.Table("categoria_skill", md, sa.Column("voce_id", sa.Integer, primary_key=True))
abilita = sa.Table(
    "abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
    sa.Column("mech_versione", sa.Integer), sa.Column("sfera_id", sa.Integer), sa.Column("categoria_id", sa.Integer))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("origine_voce_id", sa.Integer))


def _voce_per_nome(conn, tipo: str, sottotipo: str, nome: str) -> int | None:
    """Id della voce di quel tipo con quel nome o alias (forma di confronto)."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo, voce.c.nome_norm == n))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == tipo, voce.c.sottotipo == sottotipo, voce_alias.c.testo_norm == n))
    return vid


def _nuova_voce(conn, tipo: str, sottotipo: str, nome: str, descrizione: str | None, stato: str, ora: str) -> int:
    return conn.execute(sa.insert(voce).values(
        tipo=tipo, sottotipo=sottotipo, nome=nome, nome_norm=norm(nome), descrizione=descrizione, stato=stato,
        created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]


def _alias(conn, vid: int, tipo: str, sottotipo: str, testi) -> None:
    """Aggiunge gli alias che non indicano già una voce dello stesso tipo."""
    for testo in testi:
        if _voce_per_nome(conn, tipo, sottotipo, testo) is None:
            conn.execute(sa.insert(voce_alias).values(voce_id=vid, testo=testo, testo_norm=norm(testo)))


def semina(conn) -> dict:
    """Scrive le categorie di partenza (D60) e la conoscenza di ogni sfera (D3, D36). Idempotente: le categorie
    nascono solo se l'elenco è vuoto (il Master può averle cambiate, accorpate o archiviate); una sfera che ha già la
    sua conoscenza non si tocca. Ritorna {categorie, conoscenze}: quante righe ha creato."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"categorie": 0, "conoscenze": 0}
    if conn.scalar(sa.select(sa.func.count()).select_from(categoria_skill)) == 0:
        for nome, alias, descrizione in CATEGORIE:
            vid = _voce_per_nome(conn, "categoria_skill", "", nome)
            if vid is None:
                vid = _nuova_voce(conn, "categoria_skill", "", nome, descrizione, "definita", ora)
            if conn.scalar(sa.select(categoria_skill.c.voce_id).where(categoria_skill.c.voce_id == vid)) is None:
                conn.execute(sa.insert(categoria_skill).values(voce_id=vid))
                fatte["categorie"] += 1
            _alias(conn, vid, "categoria_skill", "", alias)
    cat = _voce_per_nome(conn, "categoria_skill", "", CATEGORIA_SFERE)
    if cat is not None and conn.scalar(sa.select(categoria_skill.c.voce_id).where(categoria_skill.c.voce_id == cat)) is None:
        cat = None
    righe = conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice, voce.c.nome, voce.c.descrizione)
                         .join(voce, voce.c.id == sfera.c.voce_id).where(voce.c.stato != "archiviata")
                         .order_by(sfera.c.voce_id)).all()
    for sid, codice, nome, campo in righe:
        if conn.scalar(sa.select(abilita.c.voce_id).where(abilita.c.sfera_id == sid)) is not None:
            continue
        if _voce_per_nome(conn, "abilita", "skill", nome) is not None:
            nome_skill = f"Conoscenza di {nome}"
            if _voce_per_nome(conn, "abilita", "skill", nome_skill) is not None:
                log.warning("Sfera %s: esistono già le skill «%s» e «%s», la conoscenza della sfera non è stata creata.",
                            codice, nome, nome_skill)
                continue
        else:
            nome_skill = nome
        descrizione = f"Conoscenza della sfera {nome}: {campo or ''}".rstrip(": ")
        vid = _nuova_voce(conn, "abilita", "skill", nome_skill, descrizione, "definita", ora)
        conn.execute(sa.insert(abilita).values(voce_id=vid, sottotipo="skill", mech_versione=1, sfera_id=sid,
                                               categoria_id=cat))
        _alias(conn, vid, "abilita", "skill", ALIAS_CONOSCENZE.get(codice, ()))
        fatte["conoscenze"] += 1
    return fatte


def upgrade() -> None:
    conn = op.get_bind()
    # voce.tipo accetta «categoria_skill» e nasce UNIQUE(id, sottotipo): la tabella si ricostruisce, le righe restano
    with op.batch_alter_table('voce', schema=None, copy_from=_voce(False), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_voce_tipo'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_voce_tipo'), _in('tipo', TIPI_DOPO))
        batch_op.create_unique_constraint(batch_op.f('uq_voce_id_sottotipo'), ['id', 'sottotipo'])

    op.create_table(
        'categoria_skill',
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_categoria_skill_voce_id_voce')),
        sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_categoria_skill')))
    op.create_table(
        'abilita',
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.Column('sottotipo', sa.String(length=20), nullable=False),
        sa.Column('dio_id', sa.Integer(), nullable=True),
        sa.Column('potenza_a', sa.Float(), nullable=True),
        sa.Column('potenza_b', sa.Float(), nullable=True),
        sa.Column('mech', sa.JSON(), nullable=True),
        sa.Column('mech_versione', sa.Integer(), server_default='1', nullable=False),
        sa.Column('sfera_id', sa.Integer(), nullable=True),
        sa.Column('deriva_da_id', sa.Integer(), nullable=True),
        sa.Column('categoria_id', sa.Integer(), nullable=True),
        sa.CheckConstraint(_in('sottotipo', TIPI_ABILITA), name=op.f('ck_abilita_sottotipo')),
        sa.CheckConstraint("(sottotipo = 'miracolo') = (dio_id IS NOT NULL)", name=op.f('ck_abilita_dio')),
        sa.CheckConstraint("sottotipo = 'miracolo' OR (potenza_a IS NULL AND potenza_b IS NULL)",
                           name=op.f('ck_abilita_potenza')),
        sa.CheckConstraint("sottotipo = 'skill' OR (sfera_id IS NULL AND categoria_id IS NULL AND deriva_da_id IS NULL)",
                           name=op.f('ck_abilita_solo_skill')),
        sa.CheckConstraint('deriva_da_id IS NULL OR deriva_da_id <> voce_id', name=op.f('ck_abilita_deriva')),
        sa.CheckConstraint('mech_versione >= 1', name=op.f('ck_abilita_mech_versione')),
        sa.ForeignKeyConstraint(['voce_id', 'sottotipo'], ['voce.id', 'voce.sottotipo'], name=op.f('fk_abilita_voce_id_voce')),
        sa.ForeignKeyConstraint(['dio_id'], ['dio.voce_id'], name=op.f('fk_abilita_dio_id_dio')),
        sa.ForeignKeyConstraint(['sfera_id'], ['sfera.voce_id'], name=op.f('fk_abilita_sfera_id_sfera')),
        sa.ForeignKeyConstraint(['deriva_da_id'], ['abilita.voce_id'], name=op.f('fk_abilita_deriva_da_id_abilita')),
        sa.ForeignKeyConstraint(['categoria_id'], ['categoria_skill.voce_id'], name=op.f('fk_abilita_categoria_id_categoria_skill')),
        sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_abilita')),
        sa.UniqueConstraint('sfera_id', name=op.f('uq_abilita_sfera_id')))
    with op.batch_alter_table('abilita', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_abilita_categoria_id'), ['categoria_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_abilita_deriva_da_id'), ['deriva_da_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_abilita_dio_id'), ['dio_id'], unique=False)
    op.create_table(
        'incantesimo_sfera',
        sa.Column('abilita_id', sa.Integer(), nullable=False),
        sa.Column('sfera_id', sa.Integer(), nullable=False),
        sa.Column('grado_richiesto', sa.Integer(), nullable=True),
        sa.CheckConstraint('grado_richiesto IS NULL OR grado_richiesto >= 1', name=op.f('ck_incantesimo_sfera_grado')),
        sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_incantesimo_sfera_abilita_id_abilita')),
        sa.ForeignKeyConstraint(['sfera_id'], ['sfera.voce_id'], name=op.f('fk_incantesimo_sfera_sfera_id_sfera')),
        sa.PrimaryKeyConstraint('abilita_id', 'sfera_id', name=op.f('pk_incantesimo_sfera')))
    with op.batch_alter_table('incantesimo_sfera', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_incantesimo_sfera_sfera_id'), ['sfera_id'], unique=False)

    fatte = semina(conn)
    if fatte["categorie"] or fatte["conoscenze"]:
        log.info("Catalogo delle abilità: %s categorie di partenza (D60), %s conoscenze di sfera (D3).",
                 fatte["categorie"], fatte["conoscenze"])


def downgrade() -> None:
    conn = op.get_bind()
    # Il programma di prima non ha le abilità nel catalogo: tornando indietro le definizioni si perdono. Con le loro
    # tabelle si tolgono anche le voci di tipo «abilita» e «categoria_skill» (con alias e flag): senza la tabella del
    # loro tipo non servirebbero a nulla, e rieseguendo la revisione occuperebbero un nome senza essere abilità.
    # Chi le indicava come origine di uno status (nessuno, oggi) resta senza origine.
    op.drop_table('incantesimo_sfera')
    op.drop_table('abilita')
    op.drop_table('categoria_skill')
    ids = sa.select(voce.c.id).where(voce.c.tipo.in_(("abilita", "categoria_skill")))
    conn.execute(sa.update(status_istanza).where(status_istanza.c.origine_voce_id.in_(ids)).values(origine_voce_id=None))
    conn.execute(sa.delete(voce_alias).where(voce_alias.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce).where(voce.c.tipo.in_(("abilita", "categoria_skill"))))
    with op.batch_alter_table('voce', schema=None, copy_from=_voce(True), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('uq_voce_id_sottotipo'), type_='unique')
        batch_op.drop_constraint(batch_op.f('ck_voce_tipo'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_voce_tipo'), _in('tipo', TIPI_PRIMA))
