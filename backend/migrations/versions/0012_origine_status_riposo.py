"""Chi tocca gli status, il riposo del gruppo, morire di nuovo (passo 6c-3, docs/migrazione/SCHEMA.md §3.2, §4.6;
D55, D56, D57).

Revisione 0012 (precedente: 0011). Solo «espandi» e dati di catalogo: nessun valore dei personaggi cambia.
- **D55** `status_istanza` riceve l'origine di ogni status: `veicolo` (come è arrivato: `mano` = dato dal Master a
  mano, `abilita` = da un'abilità usata, `sistema` = dal programma: morte, combinazione, soglia…; vuoto = non
  registrato, per le righe nate prima), `origine_abilita` (il nome dell'abilità usata: un testo solo finché le abilità
  non sono voci del catalogo, passo 7) e `usata_da_pg_id` (il PG che l'ha usata).
- **D56** nasce il contesto «Riposo», riconosciuto dal flag `riposo` (il valore del flag è la durata proposta, in
  secondi: 8 ore), con una regola di rigenerazione per ogni risorsa che esiste: un ottavo del massimo ogni ora.
  Sono seed provvisori: 8 ore di riposo riportano tutto al massimo, come faceva il «Riposo del gruppo» di prima.
  Il flag `rimosso_dal_riposo` degli status è nuovo e nessuno status di partenza lo riceve.
- **D57** lo status della morte con il flag `malus_morte` («Debolezza post-mortem») non ha più il limite di uno
  stack: una seconda morte lo somma. Il bonus (`bonus_morte`) resta com'è.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati è
idempotente (su un DB vuoto crea, su uno già trasformato non cambia nulla); nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0012'
down_revision = '0011'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

VEICOLI = ("mano", "abilita", "sistema")
CK_VEICOLO = "veicolo IS NULL OR veicolo IN ('mano', 'abilita', 'sistema')"
# D56: il contesto del riposo. Nome, durata proposta (secondi) e ritmo della rigenerazione sono valori di partenza.
RIPOSO = "Riposo"
RIPOSO_SECONDI = 8 * 3600
RIGENERA = (1, 8, 3600)  # moltiplicatore e divisore del massimo della risorsa, ogni quanti secondi
FONTE = "Valore di partenza (D56)"

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text),
    sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
    sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("stack_max", sa.Integer))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("status_id", sa.Integer), sa.Column("stack", sa.Integer))
contesto = sa.Table("contesto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
formula = sa.Table("formula", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("base", sa.Float),
                   sa.Column("fonte", sa.String))
formula_termine = sa.Table(
    "formula_termine", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("formula_id", sa.Integer),
    sa.Column("statistica_id", sa.Integer), sa.Column("risorsa_max_id", sa.Integer),
    sa.Column("moltiplicatore", sa.Float), sa.Column("divisore", sa.Float))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
risorsa_rigenerazione = sa.Table(
    "risorsa_rigenerazione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("risorsa_id", sa.Integer),
    sa.Column("contesto_id", sa.Integer), sa.Column("formula_id", sa.Integer), sa.Column("ogni_secondi", sa.Integer),
    sa.Column("chiave", sa.String), sa.Column("etichetta", sa.String), sa.Column("unita", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _status_istanza(dopo: bool) -> sa.Table:
    """La tabella com'è prima (`dopo` falso) e dopo questa revisione: la ricostruzione parte da qui e non da ciò
    che SQLite sa dire di lei, così vincoli e indici conservano il loro nome."""
    m = sa.MetaData()
    for nome, pk in (('voce', 'id'), ('users', 'id'), ('characters', 'id'), ('npcs', 'id'), ('creatura_istanza', 'id'),
                     ('statistica', 'voce_id'), ('status', 'voce_id')):
        sa.Table(nome, m, sa.Column(pk, sa.Integer, primary_key=True))
    t = sa.Table(
        'status_istanza', m,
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
        sa.Column('tipo_danno_voce_id', sa.Integer(), nullable=True),
        sa.Column('visibile_al_giocatore', sa.Boolean(), server_default='1', nullable=False),
        sa.Column('scatto_s', sa.Integer(), server_default='0', nullable=False),
        *([sa.Column('veicolo', sa.String(length=8), nullable=True),
           sa.Column('origine_abilita', sa.String(length=120), nullable=True),
           sa.Column('usata_da_pg_id', sa.Integer(), nullable=True),
           sa.CheckConstraint(CK_VEICOLO, name='ck_status_istanza_veicolo'),
           sa.ForeignKeyConstraint(['usata_da_pg_id'], ['characters.id'],
                                   name='fk_status_istanza_usata_da_pg_id_characters', ondelete='SET NULL')] if dopo else []),
        sa.ForeignKeyConstraint(['tipo_danno_voce_id'], ['voce.id'], name='fk_status_istanza_tipo_danno_voce_id_voce'),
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


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def contesto_riposo(conn) -> int | None:
    """Id del contesto con il flag `riposo`; None se non c'è ancora."""
    return conn.scalar(sa.select(contesto.c.voce_id).join(voce_flag, voce_flag.c.voce_id == contesto.c.voce_id)
                       .where(voce_flag.c.flag == "riposo").order_by(contesto.c.voce_id).limit(1))


def _malus(conn) -> list[int]:
    """Gli status che hanno fra i propri flag `malus_morte` (D50)."""
    return list(conn.scalars(sa.select(status.c.voce_id).join(voce_flag, voce_flag.c.voce_id == status.c.voce_id)
                             .where(voce_flag.c.flag == "malus_morte").order_by(status.c.voce_id)).all())


def semina(conn) -> dict:
    """Scrive il contesto del riposo con le sue regole di rigenerazione (D56) e toglie il limite di uno stack al malus
    della morte (D57). Idempotente: se un contesto ha già il flag `riposo` non si tocca nulla del riposo (nemmeno le
    regole: il Master può averle cambiate o tolte); un contesto «Riposo» creato a mano viene riusato, e riceve una
    regola solo per le risorse che lì non ne hanno. Il malus si cambia solo se ha ancora il limite scritto dalla 0011.
    Ritorna {contesti, regole, status}: quante righe ha creato o cambiato."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"contesti": 0, "regole": 0, "status": 0}
    if contesto_riposo(conn) is None:
        n = norm(RIPOSO)
        vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "contesto", voce.c.sottotipo == "", voce.c.nome_norm == n))
        if vid is None:
            vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                              .where(voce.c.tipo == "contesto", voce.c.sottotipo == "", voce_alias.c.testo_norm == n))
        if vid is None:
            vid = conn.execute(sa.insert(voce).values(
                tipo="contesto", sottotipo="", nome=RIPOSO, nome_norm=n, stato="definita",
                descrizione="Un riposo lungo: è il contesto usato dal «Riposo del gruppo».",
                created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
        if conn.scalar(sa.select(contesto.c.voce_id).where(contesto.c.voce_id == vid)) is None:
            conn.execute(sa.insert(contesto).values(voce_id=vid))
            fatte["contesti"] += 1
        conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag="riposo", valore={"secondi": RIPOSO_SECONDI}))
        molt, div, ogni = RIGENERA
        for rid in conn.scalars(sa.select(risorsa.c.voce_id).order_by(risorsa.c.voce_id)).all():
            if conn.scalar(sa.select(risorsa_rigenerazione.c.id).where(risorsa_rigenerazione.c.risorsa_id == rid,
                                                                       risorsa_rigenerazione.c.contesto_id == vid)) is not None:
                continue
            fid = conn.execute(sa.insert(formula).values(base=0, fonte=FONTE)).inserted_primary_key[0]
            conn.execute(sa.insert(formula_termine).values(formula_id=fid, statistica_id=None, risorsa_max_id=rid,
                                                           moltiplicatore=molt, divisore=div))
            conn.execute(sa.insert(risorsa_rigenerazione).values(risorsa_id=rid, contesto_id=vid, formula_id=fid,
                                                                 ogni_secondi=ogni, chiave=None, etichetta=None, unita=""))
            fatte["regole"] += 1
    for sid in _malus(conn):
        fatto = conn.execute(sa.update(status).where(status.c.voce_id == sid, status.c.stack_max == 1).values(stack_max=None))
        fatte["status"] += fatto.rowcount or 0
    return fatte


def upgrade() -> None:
    conn = op.get_bind()
    ultimo = _ultimo_id(conn, 'status_istanza')
    with op.batch_alter_table('status_istanza', schema=None, copy_from=_status_istanza(False), recreate='always') as batch_op:
        batch_op.add_column(sa.Column('veicolo', sa.String(length=8), nullable=True))
        batch_op.add_column(sa.Column('origine_abilita', sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column('usata_da_pg_id', sa.Integer(), nullable=True))
        batch_op.create_check_constraint(batch_op.f('ck_status_istanza_veicolo'), CK_VEICOLO)
        batch_op.create_foreign_key(batch_op.f('fk_status_istanza_usata_da_pg_id_characters'), 'characters',
                                    ['usata_da_pg_id'], ['id'], ondelete='SET NULL')
    _ripristina_ultimo_id(conn, 'status_istanza', ultimo)
    fatte = semina(conn)
    if fatte["regole"]:
        log.info("Contesto «%s» (D56): %s regole di rigenerazione di partenza, un ottavo del massimo ogni ora.",
                 RIPOSO, fatte["regole"])


def downgrade() -> None:
    conn = op.get_bind()
    # D57: il malus della morte torna a non sommarsi, dove non ha un limite; chi lo ha addosso più volte lo tiene una
    for sid in _malus(conn):
        fatto = conn.execute(sa.update(status).where(status.c.voce_id == sid, status.c.stack_max.is_(None)).values(stack_max=1))
        if fatto.rowcount:
            conn.execute(sa.update(status_istanza).where(status_istanza.c.status_id == sid, status_istanza.c.stack > 1)
                         .values(stack=1))
    # I flag nuovi si tolgono: il programma di prima non li conosce. Il contesto «Riposo» resta nel catalogo con le
    # sue regole (le voci non si cancellano mai, scelta tecnica 2): per il programma di prima è un contesto come gli
    # altri, che il Master può scegliere in «Il tempo passa». Rieseguendo la revisione viene riusato.
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag.in_(("riposo", "rimosso_dal_riposo"))))
    ultimo = _ultimo_id(conn, 'status_istanza')
    with op.batch_alter_table('status_istanza', schema=None, copy_from=_status_istanza(True), recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('fk_status_istanza_usata_da_pg_id_characters'), type_='foreignkey')
        batch_op.drop_constraint(batch_op.f('ck_status_istanza_veicolo'), type_='check')
        batch_op.drop_column('usata_da_pg_id')
        batch_op.drop_column('origine_abilita')
        batch_op.drop_column('veicolo')
    _ripristina_ultimo_id(conn, 'status_istanza', ultimo)
