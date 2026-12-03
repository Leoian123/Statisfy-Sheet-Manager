"""Un solo elenco di status: «Bagnato», durate suggerite, status della morte, status nascosti
(passo 6c-2, docs/migrazione/SCHEMA.md §3.6, §4.6; D42, D47, D48, D50, D51, D52, D53).

Revisione 0011 (precedente: 0010). Solo «espandi» e dati di catalogo: nessun valore dei personaggi cambia.
- **D53** `status_istanza` riceve `visibile_al_giocatore` (parte da vero: tutto ciò che c'è resta visibile).
- **D48** `status_istanza` riceve `scatto_s`: i secondi passati dall'ultimo scatto di un danno o di una cura a turno
  perenne (parte da 0).
- **D42** nasce lo status «Bagnato» (negativo, senza meccanica).
- **D50** nascono i due status della morte, «Debolezza post-mortem» (flag `malus_morte`) e «Slancio di rinascita»
  (flag `bonus_morte`), entrambi con `persiste_alla_morte`.
- **D51** «Legame» e «Provocato» ricevono il flag `termina_con_scontro`.
- **D47** gli status di partenza ricevono una durata suggerita, solo dove oggi è vuota (ciò che il Master ha già
  scritto non si tocca).
- **D52** gli «effetti» scritti a mano sulla plancia (`characters.combat.effects`) non si convertono: restano dove
  sono e `effetti_rimasti` li elenca nel registro della migrazione.
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione dei dati è
idempotente (su un DB vuoto crea, su uno già trasformato non cambia nulla); nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

T = 6  # secondi di un turno di scontro
# Status nuovi: nome → (polarità, descrizione, stack massimi, si può dissolvere, flag)
NUOVI = {
    "Bagnato": ("cattivo", "Fradicio. Nessun effetto proprio: conta per le combinazioni.", None, True, ()),
    "Debolezza post-mortem": ("cattivo", "−10% a tutte le statistiche.", 1, False,
                              ("malus_morte", "persiste_alla_morte")),
    "Slancio di rinascita": ("buono", "+50% EXP.", 1, False, ("bonus_morte", "persiste_alla_morte")),
}
DI_BASE = ("malus_morte", "bonus_morte")  # flag con cui il programma trova lo status che la morte applica
# Flag nuovi sugli status di partenza (D51)
FLAG = {"Legame": ("termina_con_scontro",), "Provocato": ("termina_con_scontro",)}
# Durate suggerite di partenza, in secondi (D47): valori provvisori, il Master li corregge dall'editor
DURATE = {
    "Veleno": 3 * T, "Bruciatura": 3 * T, "Sanguinamento": 3 * T, "Rigenerazione": 3 * T,
    "Gelo": 3 * T, "Congelato": 1 * T,
    "Stordito": 1 * T, "Sonno": 3 * T, "Immobilizzato": 2 * T, "Silenzio": 2 * T, "Disarmato": 2 * T,
    "Provocato": 2 * T, "Charme": 2 * T, "Confuso": 2 * T,
    "Invisibile": 3 * T, "Inafferrabile": 1 * T, "Rivelato": 3 * T, "Invulnerabile": 1 * T,
    "Marchio": 3 * T, "Vulnerabile": 3 * T, "Resistente": 3 * T, "Ferita grave": 3 * T, "Potenziato": 3 * T,
    "Indebolito": 3 * T, "Furto di vita": 3 * T, "Spine": 3 * T, "Scudo": 3 * T, "Legame": 3 * T,
    "Azione extra": 1 * T, "Reazione extra": 1 * T, "Lancio doppio": 1 * T,
    "Modifica": 3 * T, "Bagnato": 5 * T,
    "Debolezza post-mortem": 3600, "Slancio di rinascita": 1800,
}

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String), sa.Column("sottotipo", sa.String),
    sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("descrizione", sa.Text),
    sa.Column("stato", sa.String), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
    sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table(
    "status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
    sa.Column("categoria", sa.String), sa.Column("polarita", sa.String), sa.Column("durata_suggerita_s", sa.Integer),
    sa.Column("stack_max", sa.Integer), sa.Column("dispellabile", sa.Boolean))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _status_istanza() -> sa.Table:
    """La tabella com'è dopo questa revisione: la ricostruzione (tornando indietro) parte da qui e non da ciò che
    SQLite sa dire di lei, così vincoli e indici conservano il loro nome."""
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
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String),
                      sa.Column("combat", sa.JSON))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _id_status(conn, nome: str) -> int | None:
    """Id dello status del catalogo con quel nome (una voce di tipo status che ha la sua riga); None se non c'è."""
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                                 voce.c.nome_norm == norm(nome)))
    if vid is None or conn.scalar(sa.select(status.c.voce_id).where(status.c.voce_id == vid)) is None:
        return None
    return vid


def _flag(conn, vid: int, flag: str) -> int:
    if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == flag)) is None:
        conn.execute(sa.insert(voce_flag).values(voce_id=vid, flag=flag, valore=None))
        return 1
    return 0


def semina(conn) -> dict:
    """Scrive gli status nuovi, i flag nuovi e le durate suggerite. Idempotente: uno status che c'è già (una voce di
    tipo status con quel nome e la sua riga) non si ricrea e non si cambia; un flag che c'è già non si riscrive; una
    durata suggerita si scrive solo dove è vuota. Ritorna {status, flag, durate}: quante righe ha creato o cambiato."""
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    fatte = {"status": 0, "flag": 0, "durate": 0}
    for nome, (polarita, descrizione, stack_max, dispellabile, flags) in NUOVI.items():
        vid = _id_status(conn, nome)
        if vid is None:
            n = norm(nome)
            vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "", voce.c.nome_norm == n))
            if vid is None:
                vid = conn.execute(sa.insert(voce).values(
                    tipo="status", sottotipo="", nome=nome, nome_norm=n, descrizione=descrizione, stato="definita",
                    created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
            conn.execute(sa.insert(status).values(voce_id=vid, parent_id=None, categoria=None, polarita=polarita,
                                                  durata_suggerita_s=None, stack_max=stack_max, dispellabile=dispellabile))
            fatte["status"] += 1
        elif not any(f in DI_BASE and conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == f).limit(1)) is None
                     for f in flags):
            continue  # c'è già, e il programma ha già il suo status per quel compito: non si tocca
        for flag in flags:
            fatte["flag"] += _flag(conn, vid, flag)
    for nome, flags in FLAG.items():
        vid = _id_status(conn, nome)
        if vid is not None:
            for flag in flags:
                fatte["flag"] += _flag(conn, vid, flag)
    for nome, secondi in DURATE.items():
        vid = _id_status(conn, nome)
        if vid is None:
            continue
        fatto = conn.execute(sa.update(status).where(status.c.voce_id == vid, status.c.durata_suggerita_s.is_(None))
                             .values(durata_suggerita_s=secondi))
        fatte["durate"] += fatto.rowcount or 0
    return fatte


def effetti_rimasti(conn) -> list[dict]:
    """D52: gli «effetti» scritti a mano sulle plance dei PG. Non si convertono in automatico: questo è l'elenco
    ([{pg_id, pg, nome, turni, hp_a_turno, assorbe, testo}]) da cui il Master li ricrea come status, se servono
    ancora. Restano in `characters.combat` e la plancia li mostra finché il Master non li toglie; non agiscono più."""
    out = []
    for cid, nome, combat in conn.execute(sa.select(characters.c.id, characters.c.name, characters.c.combat)
                                          .order_by(characters.c.id)):
        for e in (combat or {}).get("effects") or [] if isinstance(combat, dict) else []:
            if isinstance(e, dict):
                out.append({"pg_id": cid, "pg": nome, "nome": e.get("name"), "turni": e.get("turns"),
                            "hp_a_turno": e.get("hpPerTurn"), "assorbe": e.get("absorb"), "testo": e.get("text")})
    return out


def upgrade() -> None:
    conn = op.get_bind()
    with op.batch_alter_table('status_istanza', schema=None) as batch_op:
        batch_op.add_column(sa.Column('visibile_al_giocatore', sa.Boolean(), server_default='1', nullable=False))
        batch_op.add_column(sa.Column('scatto_s', sa.Integer(), server_default='0', nullable=False))
    semina(conn)
    rimasti = effetti_rimasti(conn)
    if rimasti:
        log.warning("Effetti scritti a mano sulle plance (D52): non si convertono in status, restano dove sono e non "
                    "agiscono più. Ricreali come status dal catalogo se servono ancora:")
        for e in rimasti:
            log.warning("  - %s (PG %s): «%s», %s turni%s%s%s", e["pg"], e["pg_id"], e["nome"], e["turni"],
                        f", {e['hp_a_turno']} HP a turno" if e["hp_a_turno"] else "",
                        f", assorbe {e['assorbe']}" if e["assorbe"] else "", f" — {e['testo']}" if e["testo"] else "")


def downgrade() -> None:
    conn = op.get_bind()
    # Le durate suggerite tornano vuote dove sono ancora quelle scritte da questa revisione: il programma di prima
    # non ne aveva (una combinazione accettata durava un turno).
    for nome, secondi in DURATE.items():
        vid = _id_status(conn, nome)
        if vid is not None:
            conn.execute(sa.update(status).where(status.c.voce_id == vid, status.c.durata_suggerita_s == secondi)
                         .values(durata_suggerita_s=None))
    # I flag nuovi si tolgono: il programma di prima non li conosce
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag.in_(
        ("termina_con_scontro", "persiste_alla_morte", "malus_morte", "bonus_morte"))))
    ultimo = _ultimo_id(conn, 'status_istanza')
    with op.batch_alter_table('status_istanza', schema=None, copy_from=_status_istanza(), recreate='always') as batch_op:
        batch_op.drop_column('scatto_s')
        batch_op.drop_column('visibile_al_giocatore')
    _ripristina_ultimo_id(conn, 'status_istanza', ultimo)
    # «Bagnato» e i due status della morte restano nel catalogo: le voci non si cancellano mai (scelta tecnica 2) e
    # qualcuno può averli addosso. Per il programma di prima sono status senza meccanica. Rieseguendo la revisione
    # vengono riusati.
