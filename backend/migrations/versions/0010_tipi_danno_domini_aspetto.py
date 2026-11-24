"""Tipi di danno per riferimento, domini divini, sfere senza analoga e opposta, aspetto delle risorse
(passo 6c-1, docs/migrazione/SCHEMA.md §3.2, §3.3, §3.6, §4.6; D40, D41, D43).

Revisione 0010 (precedente: 0009). «Espandi», «trasforma» e «contrai» insieme, perché ciò che si toglie è vuoto o è
una copia di ciò che resta:
- **D40** `sfera` perde `analoga_id` e `opposta_id`. Si tolgono solo se sono vuote: se una sfera ne ha una la
  migrazione si ferma e nulla cambia.
- **D41** un tipo di danno è un riferimento, mai un nome:
  - `voce.tipo` accetta `dominio`; nasce la tabella `dominio` (PK `voce_id`) con Luce, Ombra e ogni dominio scritto
    oggi su un dio; `dio` riceve `dominio_id`. La colonna di testo `dio.dominio` resta com'era, non più letta;
  - `sfera` perde `tipo_danno`: il danno di una sfera è la sfera stessa. Si toglie solo se è vuota o uguale al
    codice (com'è per tutte le sfere di partenza), altrimenti la migrazione si ferma;
  - `status.tipo_danno` (testo) diventa `tipo_danno_sistema` (fisico, magico, puro) oppure `tipo_danno_voce_id`
    (la sfera, il dominio o lo status da cui il danno nasce): «Veleno» punta a se stesso, «Bruciatura» alla sfera
    Ignis, «Sanguinamento» è fisico. Un testo che non è un tipo di danno ferma la migrazione;
  - `status_istanza` riceve `tipo_danno_voce_id`: dove `chiave` conteneva il nome di una sfera, di un dominio o di
    uno status che infligge danno (su un danno a turno, una resistenza, una vulnerabilità) il nome diventa l'id.
- **D43** `risorsa` riceve `aspetto` (barra o tacche), che per tutte parte da «barra».
Nessun valore dei personaggi cambia. Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app;
la trasformazione dei dati è idempotente; nessun SQL testuale tranne i PRAGMA del runner.
"""
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None

SISTEMA = ("fisico", "magico", "puro")
DOMINI = ("Luce", "Ombra")  # i due di oggi; gli altri vengono dai dei presenti
FLAG_CON_TIPO = ("tick_danno", "resistenza", "vulnerabilita")
TIPI_PRIMA = ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza',
              'titolo', 'creatura')
TIPI_DOPO = TIPI_PRIMA + ('dominio',)


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


# ---------------------------------------------------------------- le tabelle com'erano alla 0009
# La ricostruzione di una tabella parte da queste definizioni e non da ciò che SQLite sa dire di lei, così vincoli e
# indici conservano il loro nome.

def _voce_prima() -> sa.Table:
    md = sa.MetaData()
    sa.Table('users', md, sa.Column('id', sa.Integer, primary_key=True))
    return sa.Table(
        'voce', md,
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
        sa.CheckConstraint(_in('tipo', TIPI_PRIMA), name='ck_voce_tipo'),
        sa.ForeignKeyConstraint(['creata_da'], ['users.id'], name='fk_voce_creata_da_users'),
        sa.PrimaryKeyConstraint('id', name='pk_voce'),
        sa.UniqueConstraint('tipo', 'sottotipo', 'nome_norm', name='uq_voce_tipo_sottotipo_nome_norm'))


def _sfera(prima: bool) -> sa.Table:
    md = sa.MetaData()
    sa.Table('voce', md, sa.Column('id', sa.Integer, primary_key=True))
    return sa.Table(
        'sfera', md,
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.Column('codice', sa.String(length=40), nullable=False),
        sa.Column('elemento', sa.String(length=40), server_default='', nullable=False),
        *([sa.Column('tipo_danno', sa.String(length=40), nullable=True),
           sa.Column('analoga_id', sa.Integer(), nullable=True),
           sa.Column('opposta_id', sa.Integer(), nullable=True)] if prima else []),
        sa.Column('note_gradi', sa.Text(), nullable=True),
        sa.Column('compat_predefinita', sa.String(length=1), server_default='N', nullable=False),
        sa.Column('nota_compat', sa.Text(), nullable=True),
        sa.Column('metamagia_nome', sa.String(length=80), nullable=True),
        sa.Column('metamagia_testo', sa.Text(), nullable=True),
        sa.CheckConstraint("compat_predefinita IN ('S', 'N', 'W', 'D')", name='ck_sfera_compat_predefinita'),
        *([sa.CheckConstraint('analoga_id IS NULL OR analoga_id <> voce_id', name='ck_sfera_analoga'),
           sa.CheckConstraint('opposta_id IS NULL OR opposta_id <> voce_id', name='ck_sfera_opposta'),
           sa.ForeignKeyConstraint(['analoga_id'], ['sfera.voce_id'], name='fk_sfera_analoga_id_sfera'),
           sa.ForeignKeyConstraint(['opposta_id'], ['sfera.voce_id'], name='fk_sfera_opposta_id_sfera')] if prima else []),
        sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name='fk_sfera_voce_id_voce'),
        sa.PrimaryKeyConstraint('voce_id', name='pk_sfera'),
        sa.UniqueConstraint('codice', name='uq_sfera_codice'))


def _dio(prima: bool) -> sa.Table:
    md = sa.MetaData()
    sa.Table('voce', md, sa.Column('id', sa.Integer, primary_key=True))
    sa.Table('dominio', md, sa.Column('voce_id', sa.Integer, primary_key=True))
    t = sa.Table(
        'dio', md,
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.Column('chiave', sa.String(length=40), nullable=False),
        sa.Column('dominio', sa.String(length=40), server_default='', nullable=False),
        sa.Column('epiteto', sa.String(length=120), server_default='', nullable=False),
        sa.Column('tono', sa.Text(), server_default='', nullable=False),
        sa.Column('voti', sa.JSON(), nullable=False),
        sa.Column('originario', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('affini', sa.JSON(), nullable=False),
        *([] if prima else [sa.Column('dominio_id', sa.Integer(), nullable=True),
                            sa.ForeignKeyConstraint(['dominio_id'], ['dominio.voce_id'], name='fk_dio_dominio_id_dominio')]),
        sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name='fk_dio_voce_id_voce'),
        sa.PrimaryKeyConstraint('voce_id', name='pk_dio'),
        sa.UniqueConstraint('chiave', name='uq_dio_chiave'))
    if not prima:
        sa.Index('ix_dio_dominio_id', t.c.dominio_id)
    return t


def _status(prima: bool) -> sa.Table:
    md = sa.MetaData()
    sa.Table('voce', md, sa.Column('id', sa.Integer, primary_key=True))
    t = sa.Table(
        'status', md,
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('categoria', sa.String(length=40), nullable=True),
        sa.Column('polarita', sa.String(length=8), server_default='cattivo', nullable=False),
        sa.Column('durata_suggerita_s', sa.Integer(), nullable=True),
        sa.Column('stack_max', sa.Integer(), nullable=True),
        sa.Column('soglia', sa.Integer(), nullable=True),
        sa.Column('diventa_id', sa.Integer(), nullable=True),
        sa.Column('mech', sa.JSON(), nullable=True),
        sa.Column('dispellabile', sa.Boolean(), server_default='1', nullable=False),
        *([sa.Column('tipo_danno', sa.String(length=40), nullable=True)] if prima else
          [sa.Column('tipo_danno_sistema', sa.String(length=8), nullable=True),
           sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True),
           sa.CheckConstraint("tipo_danno_sistema IS NULL OR " + _in('tipo_danno_sistema', SISTEMA),
                              name='ck_status_tipo_danno_sistema'),
           sa.CheckConstraint('tipo_danno_sistema IS NULL OR tipo_danno_voce_id IS NULL', name='ck_status_tipo_danno'),
           sa.ForeignKeyConstraint(['tipo_danno_voce_id'], ['voce.id'], name='fk_status_tipo_danno_voce_id_voce')]),
        sa.CheckConstraint("polarita IN ('buono', 'cattivo')", name='ck_status_polarita'),
        sa.CheckConstraint('diventa_id IS NULL OR diventa_id <> voce_id', name='ck_status_diventa'),
        sa.CheckConstraint('diventa_id IS NULL OR soglia IS NOT NULL', name='ck_status_diventa_soglia'),
        sa.CheckConstraint('durata_suggerita_s IS NULL OR durata_suggerita_s >= 1', name='ck_status_durata'),
        sa.CheckConstraint('parent_id IS NULL OR parent_id <> voce_id', name='ck_status_genitore'),
        sa.CheckConstraint('soglia IS NULL OR soglia >= 1', name='ck_status_soglia'),
        sa.CheckConstraint('stack_max IS NULL OR stack_max >= 1', name='ck_status_stack_max'),
        sa.ForeignKeyConstraint(['diventa_id'], ['status.voce_id'], name='fk_status_diventa_id_status'),
        sa.ForeignKeyConstraint(['parent_id'], ['status.voce_id'], name='fk_status_parent_id_status'),
        sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name='fk_status_voce_id_voce'),
        sa.PrimaryKeyConstraint('voce_id', name='pk_status'))
    sa.Index('ix_status_parent_id', t.c.parent_id)
    return t


def _status_istanza(prima: bool) -> sa.Table:
    md = sa.MetaData()
    for nome, pk in (('voce', 'id'), ('users', 'id'), ('characters', 'id'), ('npcs', 'id'), ('creatura_istanza', 'id'),
                     ('statistica', 'voce_id'), ('status', 'voce_id')):
        sa.Table(nome, md, sa.Column(pk, sa.Integer, primary_key=True))
    t = sa.Table(
        'status_istanza', md,
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('status_id', sa.Integer(), nullable=False),
        sa.Column('pg_id', sa.Integer(), nullable=True),
        sa.Column('npc_id', sa.Integer(), nullable=True),
        sa.Column('creatura_id', sa.Integer(), nullable=True),
        sa.Column('durata_s', sa.Integer(), nullable=True),
        sa.Column('stack', sa.Integer(), server_default='1', nullable=False),
        sa.Column('valore', sa.Float(), server_default='0', nullable=False),
        sa.Column('statistica_id', sa.Integer(), nullable=True),
        sa.Column('origine_voce_id', sa.Integer(), nullable=True),
        sa.Column('applicata_da', sa.Integer(), nullable=True),
        sa.Column('applicata_at', sa.String(length=40), server_default='', nullable=False),
        sa.Column('etichetta', sa.String(length=120), nullable=True),
        sa.Column('chiave', sa.String(length=40), nullable=True),
        sa.Column('polarita', sa.String(length=8), nullable=True),
        *([] if prima else [
            sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True),
            sa.ForeignKeyConstraint(['tipo_danno_voce_id'], ['voce.id'], name='fk_status_istanza_tipo_danno_voce_id_voce')]),
        sa.CheckConstraint("polarita IS NULL OR polarita IN ('buono', 'cattivo')", name='ck_status_istanza_polarita'),
        sa.CheckConstraint('(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1',
                           name='ck_status_istanza_portatore'),
        sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name='ck_status_istanza_durata'),
        sa.CheckConstraint('stack >= 1', name='ck_status_istanza_stack'),
        sa.ForeignKeyConstraint(['applicata_da'], ['users.id'], name='fk_status_istanza_applicata_da_users', ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['creatura_id'], ['creatura_istanza.id'], name='fk_status_istanza_creatura_id_creatura_istanza', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name='fk_status_istanza_npc_id_npcs', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['origine_voce_id'], ['voce.id'], name='fk_status_istanza_origine_voce_id_voce'),
        sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name='fk_status_istanza_pg_id_characters', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['statistica_id'], ['statistica.voce_id'], name='fk_status_istanza_statistica_id_statistica'),
        sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name='fk_status_istanza_status_id_status'),
        sa.PrimaryKeyConstraint('id', name='pk_status_istanza'),
        sqlite_autoincrement=True)
    for col in ('creatura_id', 'npc_id', 'pg_id', 'status_id'):
        sa.Index(f'ix_status_istanza_{col}', t.c[col])
    return t


def _risorsa(prima: bool) -> sa.Table:
    md = sa.MetaData()
    sa.Table('voce', md, sa.Column('id', sa.Integer, primary_key=True))
    sa.Table('formula', md, sa.Column('id', sa.Integer, primary_key=True))
    return sa.Table(
        'risorsa', md,
        sa.Column('voce_id', sa.Integer(), nullable=False),
        sa.Column('codice', sa.String(length=10), nullable=False),
        sa.Column('di_sistema', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('colore', sa.String(length=20), server_default='', nullable=False),
        sa.Column('formula_max_id', sa.Integer(), nullable=False),
        *([] if prima else [sa.Column('aspetto', sa.String(length=8), server_default='barra', nullable=False),
                            sa.CheckConstraint("aspetto IN ('barra', 'tacche')", name='ck_risorsa_aspetto')]),
        sa.ForeignKeyConstraint(['formula_max_id'], ['formula.id'], name='fk_risorsa_formula_max_id_formula'),
        sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name='fk_risorsa_voce_id_voce'),
        sa.PrimaryKeyConstraint('voce_id', name='pk_risorsa'),
        sa.UniqueConstraint('codice', name='uq_risorsa_codice'))


# ---------------------------------------------------------------- tabelle leggere per leggere e scrivere i dati

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text),
    sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
    sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
dominio = sa.Table("dominio", md, sa.Column("voce_id", sa.Integer, primary_key=True))
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("dominio", sa.String),
               sa.Column("dominio_id", sa.Integer))
sfera = sa.Table("sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String),
                 sa.Column("tipo_danno", sa.String), sa.Column("analoga_id", sa.Integer), sa.Column("opposta_id", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
                  sa.Column("tipo_danno", sa.String), sa.Column("tipo_danno_sistema", sa.String),
                  sa.Column("tipo_danno_voce_id", sa.Integer))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("status_id", sa.Integer), sa.Column("chiave", sa.String),
                          sa.Column("tipo_danno_voce_id", sa.Integer))


sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _ultimo_id(conn, tabella: str) -> int | None:
    """L'ultimo id dato da una tabella con AUTOINCREMENT (SQLite lo tiene in `sqlite_sequence`); None se non ne ha
    ancora dati o se il database non è SQLite."""
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


def _ripristina_ultimo_id(conn, tabella: str, ultimo: int | None) -> None:
    """Dopo la ricostruzione di una tabella il contatore riparte dall'id più alto rimasto: lo si riporta a quello di
    prima, così un id già usato e poi cancellato non viene mai dato a un'altra riga (scelta tecnica 114)."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


def controlla_sfere(conn) -> None:
    """D40 e D41: analoga, opposta e tipo di danno delle sfere si tolgono solo se non contengono nulla di proprio."""
    for r in conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice, sfera.c.tipo_danno, sfera.c.analoga_id,
                                    sfera.c.opposta_id)).mappings():
        if r["analoga_id"] is not None or r["opposta_id"] is not None:
            raise RuntimeError(f"La sfera {r['codice']} ha una sfera analoga o opposta: decidere prima cosa farne (D40).")
        if r["tipo_danno"] is not None and r["tipo_danno"] != r["codice"]:
            raise RuntimeError(f"La sfera {r['codice']} ha un tipo di danno suo («{r['tipo_danno']}»): con D41 il tipo "
                               "di danno di una sfera è la sfera stessa. Decidere prima cosa farne.")


def semina_domini(conn) -> dict:
    """Crea i domini divini (Luce, Ombra e ogni dominio scritto su un dio) e collega ogni dio al suo. Idempotente:
    un dominio che c'è già (una voce di tipo dominio con quel nome) si riusa, un dio già collegato non si tocca.
    Ritorna {domini, dei}: quanti ne ha creati e quanti dei ha collegato."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"domini": 0, "dei": 0}
    nomi = list(DOMINI)
    for testo in conn.scalars(sa.select(dio.c.dominio).order_by(dio.c.voce_id)):
        if norm(testo) and norm(testo) not in {norm(n) for n in nomi}:
            nomi.append(str(testo).strip())
    ids: dict[str, int] = {}
    for nome in nomi:
        n = norm(nome)
        vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "dominio", voce.c.sottotipo == "", voce.c.nome_norm == n))
        if vid is None:
            vid = conn.execute(sa.insert(voce).values(
                tipo="dominio", sottotipo="", nome=nome, nome_norm=n, descrizione=None, stato="definita",
                created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
        if conn.scalar(sa.select(dominio.c.voce_id).where(dominio.c.voce_id == vid)) is None:
            conn.execute(sa.insert(dominio).values(voce_id=vid))
            fatte["domini"] += 1
        ids[n] = vid
    for r in conn.execute(sa.select(dio.c.voce_id, dio.c.dominio, dio.c.dominio_id)).mappings():
        if r["dominio_id"] is None and norm(r["dominio"]) in ids:
            conn.execute(sa.update(dio).where(dio.c.voce_id == r["voce_id"]).values(dominio_id=ids[norm(r["dominio"])]))
            fatte["dei"] += 1
    return fatte


def _tipi_per_nome(conn) -> dict[str, int]:
    """{nome in forma di confronto: id della voce} dei tipi di danno che nascono da una voce: le sfere (per codice e
    per nome), i domini divini, gli status. A pari nome vince la prima origine, nell'ordine sfere, domini, status."""
    out: dict[str, int] = {}
    for vid, codice in conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice).order_by(sfera.c.voce_id)):
        out.setdefault(norm(codice), vid)
    for tipo in ("sfera", "dominio", "status"):
        for vid, n in conn.execute(sa.select(voce.c.id, voce.c.nome_norm).where(voce.c.tipo == tipo).order_by(voce.c.id)):
            out.setdefault(n, vid)
    return out


def leggi_tipi_status(conn) -> dict[int, tuple]:
    """Prima di togliere `status.tipo_danno`: {id dello status: (tipo di sistema, id della voce)} per ogni status che
    ne ha uno. Un testo che non è un tipo di danno ferma la migrazione."""
    per_nome = _tipi_per_nome(conn)
    out = {}
    for sid, testo in conn.execute(sa.select(status.c.voce_id, status.c.tipo_danno).where(status.c.tipo_danno.is_not(None))):
        if not norm(testo):
            continue
        if testo in SISTEMA:
            out[sid] = (testo, None)
        elif norm(testo) in per_nome:
            out[sid] = (None, per_nome[norm(testo)])
        else:
            raise RuntimeError(f"Lo status {sid} ha un tipo di danno che non esiste («{testo}»): non è un tipo di "
                               "sistema, una sfera, un dominio divino né uno status. Decidere prima cosa farne (D41).")
    return out


def trasforma_istanze(conn) -> int:
    """Sulle istanze di danno a turno, resistenza e vulnerabilità, il nome di un tipo di danno scritto in `chiave`
    diventa l'id della sua voce. Idempotente. I tre tipi di sistema restano in `chiave`. Ritorna quante ne ha cambiate."""
    per_nome = _tipi_per_nome(conn)
    genitori = dict(conn.execute(sa.select(status.c.voce_id, status.c.parent_id)).all())
    con_tipo = set(conn.scalars(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag.in_(FLAG_CON_TIPO))))

    def riguarda_un_tipo(sid) -> bool:
        visti = set()
        while sid is not None and sid not in visti:
            if sid in con_tipo:
                return True
            visti.add(sid)
            sid = genitori.get(sid)
        return False
    fatte = 0
    for r in conn.execute(sa.select(status_istanza.c.id, status_istanza.c.status_id, status_istanza.c.chiave)
                          .where(status_istanza.c.chiave.is_not(None), status_istanza.c.tipo_danno_voce_id.is_(None))).mappings():
        if r["chiave"] in SISTEMA or norm(r["chiave"]) not in per_nome or not riguarda_un_tipo(r["status_id"]):
            continue
        conn.execute(sa.update(status_istanza).where(status_istanza.c.id == r["id"])
                     .values(chiave=None, tipo_danno_voce_id=per_nome[norm(r["chiave"])]))
        fatte += 1
    return fatte


def upgrade() -> None:
    conn = op.get_bind()
    controlla_sfere(conn)

    # voce.tipo accetta «dominio»: il vincolo cambia, la tabella si ricostruisce (le righe restano com'erano)
    with op.batch_alter_table('voce', schema=None, copy_from=_voce_prima(), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_voce_tipo'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_voce_tipo'), _in('tipo', TIPI_DOPO))

    op.create_table('dominio',
    sa.Column('voce_id', sa.Integer(), nullable=False),
    sa.ForeignKeyConstraint(['voce_id'], ['voce.id'], name=op.f('fk_dominio_voce_id_voce')),
    sa.PrimaryKeyConstraint('voce_id', name=op.f('pk_dominio'))
    )
    with op.batch_alter_table('dio', schema=None, copy_from=_dio(True), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('dominio_id', sa.Integer(), nullable=True))
        batch_op.create_index(batch_op.f('ix_dio_dominio_id'), ['dominio_id'], unique=False)
        batch_op.create_foreign_key(batch_op.f('fk_dio_dominio_id_dominio'), 'dominio', ['dominio_id'], ['voce_id'])
    semina_domini(conn)

    tipi_status = leggi_tipi_status(conn)  # dopo i domini: uno status può infliggere il danno di un dominio

    with op.batch_alter_table('sfera', schema=None, copy_from=_sfera(True), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_sfera_analoga'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_sfera_opposta'), type_='check')
        batch_op.drop_constraint(batch_op.f('fk_sfera_analoga_id_sfera'), type_='foreignkey')
        batch_op.drop_constraint(batch_op.f('fk_sfera_opposta_id_sfera'), type_='foreignkey')
        batch_op.drop_column('analoga_id')
        batch_op.drop_column('opposta_id')
        batch_op.drop_column('tipo_danno')

    with op.batch_alter_table('status', schema=None, copy_from=_status(True), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('tipo_danno_sistema', sa.String(length=8), nullable=True))
        batch_op.add_column(sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(batch_op.f('fk_status_tipo_danno_voce_id_voce'), 'voce', ['tipo_danno_voce_id'], ['id'])
        batch_op.create_check_constraint(batch_op.f('ck_status_tipo_danno_sistema'),
                                         "tipo_danno_sistema IS NULL OR " + _in('tipo_danno_sistema', SISTEMA))
        batch_op.create_check_constraint(batch_op.f('ck_status_tipo_danno'), 'tipo_danno_sistema IS NULL OR tipo_danno_voce_id IS NULL')
        batch_op.drop_column('tipo_danno')
    for sid, (sistema, vid) in tipi_status.items():
        conn.execute(sa.update(status).where(status.c.voce_id == sid)
                     .values(tipo_danno_sistema=sistema, tipo_danno_voce_id=vid))

    ultimo = _ultimo_id(conn, 'status_istanza')
    with op.batch_alter_table('status_istanza', schema=None, copy_from=_status_istanza(True), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(batch_op.f('fk_status_istanza_tipo_danno_voce_id_voce'), 'voce', ['tipo_danno_voce_id'], ['id'])
    _ripristina_ultimo_id(conn, 'status_istanza', ultimo)
    trasforma_istanze(conn)

    with op.batch_alter_table('risorsa', schema=None, copy_from=_risorsa(True), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('aspetto', sa.String(length=8), server_default='barra', nullable=False))
        batch_op.create_check_constraint(batch_op.f('ck_risorsa_aspetto'), "aspetto IN ('barra', 'tacche')")


def downgrade() -> None:
    conn = op.get_bind()
    nomi = dict(conn.execute(sa.select(voce.c.id, voce.c.nome)).all())
    codici = dict(conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice)).all())

    def testo(vid) -> str | None:
        """Il nome con cui il programma di prima indicava quel tipo di danno: il codice della sfera, o il nome."""
        return codici.get(vid) or nomi.get(vid)

    with op.batch_alter_table('risorsa', schema=None, copy_from=_risorsa(False), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_risorsa_aspetto'), type_='check')
        batch_op.drop_column('aspetto')

    # Il tipo di danno delle istanze torna un nome in `chiave`
    for iid, vid in conn.execute(sa.select(status_istanza.c.id, status_istanza.c.tipo_danno_voce_id)
                                 .where(status_istanza.c.tipo_danno_voce_id.is_not(None))).all():
        conn.execute(sa.update(status_istanza).where(status_istanza.c.id == iid).values(chiave=(testo(vid) or "")[:40] or None))
    ultimo = _ultimo_id(conn, 'status_istanza')
    with op.batch_alter_table('status_istanza', schema=None, copy_from=_status_istanza(False), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('fk_status_istanza_tipo_danno_voce_id_voce'), type_='foreignkey')
        batch_op.drop_column('tipo_danno_voce_id')
    _ripristina_ultimo_id(conn, 'status_istanza', ultimo)

    tipi = conn.execute(sa.select(status.c.voce_id, status.c.tipo_danno_sistema, status.c.tipo_danno_voce_id)).all()
    with op.batch_alter_table('status', schema=None, copy_from=_status(False), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('tipo_danno', sa.String(length=40), nullable=True))
        batch_op.drop_constraint(batch_op.f('ck_status_tipo_danno'), type_='check')
        batch_op.drop_constraint(batch_op.f('ck_status_tipo_danno_sistema'), type_='check')
        batch_op.drop_constraint(batch_op.f('fk_status_tipo_danno_voce_id_voce'), type_='foreignkey')
        batch_op.drop_column('tipo_danno_sistema')
        batch_op.drop_column('tipo_danno_voce_id')
    for sid, sistema, vid in tipi:
        if sistema is not None or vid is not None:
            conn.execute(sa.update(status).where(status.c.voce_id == sid).values(tipo_danno=sistema or testo(vid)))

    with op.batch_alter_table('sfera', schema=None, copy_from=_sfera(False), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('tipo_danno', sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column('analoga_id', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('opposta_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(batch_op.f('fk_sfera_analoga_id_sfera'), 'sfera', ['analoga_id'], ['voce_id'])
        batch_op.create_foreign_key(batch_op.f('fk_sfera_opposta_id_sfera'), 'sfera', ['opposta_id'], ['voce_id'])
        batch_op.create_check_constraint(batch_op.f('ck_sfera_analoga'), 'analoga_id IS NULL OR analoga_id <> voce_id')
        batch_op.create_check_constraint(batch_op.f('ck_sfera_opposta'), 'opposta_id IS NULL OR opposta_id <> voce_id')
    conn.execute(sa.update(sfera).values(tipo_danno=sfera.c.codice))  # com'era: il tipo di danno è il codice

    # Un dio nato dopo la revisione ha il dominio solo come collegamento: il programma di prima legge il testo
    for vid, did, vecchio in conn.execute(sa.select(dio.c.voce_id, dio.c.dominio_id, dio.c.dominio)).all():
        if did is not None and not norm(vecchio):
            conn.execute(sa.update(dio).where(dio.c.voce_id == vid).values(dominio=(nomi.get(did) or "")[:40]))
    with op.batch_alter_table('dio', schema=None, copy_from=_dio(False), recreate='always') as batch_op:
        batch_op.drop_index(batch_op.f('ix_dio_dominio_id'))
        batch_op.drop_constraint(batch_op.f('fk_dio_dominio_id_dominio'), type_='foreignkey')
        batch_op.drop_column('dominio_id')
    op.drop_table('dominio')
    # Le voci dei domini restano nel catalogo: non si cancellano mai (scelta tecnica 2). Per questo `voce.tipo`
    # continua ad accettare «dominio» anche tornando indietro: il programma di prima non crea voci di quel tipo e
    # non le legge. Rieseguendo la revisione vengono riusate.
