"""Fusione dei nodi padroneggiati e più genitori per una definizione (docs/migrazione/archivio/D99_D100.md; D99, D100).

Revisione 0027 (precedente: 0026).
- **Espandi**:
  - `pg_abilita.fuso_in_id` (D100): il nodo padroneggiato con cui un'istanza arrivata a X si è fusa. Stesso portatore
    del nodo (due foreign key composte, come `parent_id`), mai sé stessa, mai un livello concesso (CHECK), con il suo
    indice;
  - tabella `abilita_genitore` (D99): i genitori **in più** di una definizione di abilità, oltre a
    `abilita.deriva_da_id` che resta il primo. Una riga per genitore, foreign key vere verso `abilita`.
- **Trasforma** (D100): per ogni portatore e ogni abilità che matura progresso (incantesimo, miracolo, skill), fra
  le istanze **del personaggio** al grado X della definizione la più vecchia è il nodo padroneggiato, e le altre si
  fondono con lei (`fuso_in_id`). Nulla si sposta: storico d'uso, particolarità e rami restano sulla riga del loro
  percorso. Un'istanza vincolata a una fonte (il livello concesso, D81) non entra. È idempotente: rieseguita non
  cambia nulla, e un nodo che c'è già resta il nodo.
- **Niente da trasformare per D99**: oggi nessuna definizione ha due genitori; la tabella nasce vuota.

Tornando indietro (`downgrade`):
- la colonna `fuso_in_id` sparisce: i percorsi fusi tornano istanze a X accanto al loro nodo, com'erano con D62.
  **Non si perde nulla dei dati** (gradi, storico, passive, rami: non si erano mai mossi), e il grado dell'abilità è lo
  stesso numero (la somma delle istanze a X). Si perde la regola: il programma di prima le mostra come istanze
  distinte e applica i bonus alla scheda delle specializzazioni qualunque nodo si usi;
- la tabella `abilita_genitore` sparisce: **si perdono i genitori in più** delle definizioni che ne avevano (il
  programma di prima conosce un solo genitore). Le definizioni restano, con il loro primo genitore.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; la trasformazione è idempotente;
nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0027'
down_revision = '0026'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

X_PREDEFINITO = 10                                 # lo stesso di app/abilita.py (un test confronta le due copie)
CON_CICLI = ("incantesimo", "miracolo", "skill")   # i tipi che maturano progresso: app/pg_abilita.CON_SPECIALIZZAZIONI
CK_FUSO_IN = "fuso_in_id IS NULL OR (fuso_in_id <> id AND concessione_id IS NULL)"
FK_PG, FK_NPC = "fk_pg_abilita_fuso_in_id_pg_id_pg_abilita", "fk_pg_abilita_fuso_in_id_npc_id_pg_abilita"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("x_ciclo", sa.Integer))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer),
                      sa.Column("grado", sa.Integer), sa.Column("concessione_id", sa.Integer),
                      sa.Column("fuso_in_id", sa.Integer))
abilita_genitore = sa.Table("abilita_genitore", md, sa.Column("abilita_id", sa.Integer, primary_key=True),
                            sa.Column("genitore_id", sa.Integer, primary_key=True))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _ultimo_id(conn, tabella: str) -> int | None:
    """L'ultimo id dato da una tabella con AUTOINCREMENT (SQLite lo tiene in `sqlite_sequence`); None se non ne ha
    ancora dati o se il database non è SQLite."""
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


def _ripristina_ultimo_id(conn, tabella: str, ultimo: int | None) -> None:
    """Dopo la ricostruzione di una tabella il contatore riparte dall'id più alto rimasto: lo si riporta a quello di
    prima, così l'id di un'istanza già usato e poi cancellato non viene mai dato a un'altra riga."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


# ---------------------------------------------------------------- la fusione (D100)

def nodi(righe) -> dict[int, int | None]:
    """{id dell'istanza: id del nodo con cui deve essere fusa, o None} per le righe di **una** abilità di **un**
    portatore: [(id, grado, concessione_id, fuso_in_id)], con `x` già applicato da chi chiama (qui arrivano con
    `a_x`: vero se è al grado X). Funzione pura, provata da un test: fra le istanze del personaggio a X il nodo è
    quello che lo è già (un'altra lo indica), altrimenti la più vecchia; le altre a X lo indicano; tutte le altre
    non indicano nessuno."""
    righe = sorted(righe)
    mie_a_x = [r for r in righe if r[2] is None and r[1]]
    indicati = {r[3] for r in righe if r[3] is not None}
    nodo = next((r[0] for r in mie_a_x if r[0] in indicati), None)
    if nodo is None and mie_a_x:
        nodo = mie_a_x[0][0]
    return {r[0]: (nodo if r[2] is None and r[1] and r[0] != nodo else None) for r in righe}


def fondi(conn) -> int:
    """Le istanze del personaggio al grado X della stessa abilità diventano un nodo solo (D100): la più vecchia è il
    nodo, le altre lo indicano. Idempotente. Ritorna quante righe ha cambiato."""
    x_di = {vid: (x or X_PREDEFINITO) for vid, x in conn.execute(
        sa.select(abilita.c.voce_id, voce.c.x_ciclo).select_from(abilita.join(voce, voce.c.id == abilita.c.voce_id))
        .where(abilita.c.sottotipo.in_(CON_CICLI)))}
    gruppi: dict[tuple, list[tuple]] = {}
    attuale: dict[int, int | None] = {}
    for rid, pg, npc, aid, grado, conc, fuso in conn.execute(sa.select(
            pg_abilita.c.id, pg_abilita.c.pg_id, pg_abilita.c.npc_id, pg_abilita.c.abilita_id, pg_abilita.c.grado,
            pg_abilita.c.concessione_id, pg_abilita.c.fuso_in_id).order_by(pg_abilita.c.id)):
        attuale[rid] = fuso
        if aid in x_di:
            gruppi.setdefault((pg, npc, aid), []).append((rid, int(grado or 0) >= x_di[aid], conc, fuso))
    cambiate = 0
    for righe in gruppi.values():
        voluti = nodi(righe)
        # prima si liberano quelle che non devono più indicare nessuno (anche il nodo), poi si fondono le altre
        for rid, nodo in sorted(voluti.items(), key=lambda kv: kv[1] is not None):
            if attuale[rid] != nodo:
                conn.execute(sa.update(pg_abilita).where(pg_abilita.c.id == rid).values(fuso_in_id=nodo))
                cambiate += 1
    return cambiate


def upgrade() -> None:
    conn = op.get_bind()
    if 'abilita_genitore' not in _tabelle(conn):
        op.create_table(
            'abilita_genitore',
            sa.Column('abilita_id', sa.Integer(), nullable=False),
            sa.Column('genitore_id', sa.Integer(), nullable=False),
            sa.CheckConstraint('abilita_id <> genitore_id', name=op.f('ck_abilita_genitore_distinti')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'],
                                    name=op.f('fk_abilita_genitore_abilita_id_abilita'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['genitore_id'], ['abilita.voce_id'],
                                    name=op.f('fk_abilita_genitore_genitore_id_abilita'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('abilita_id', 'genitore_id', name=op.f('pk_abilita_genitore')))
        with op.batch_alter_table('abilita_genitore', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_abilita_genitore_genitore_id'), ['genitore_id'], unique=False)
    if 'fuso_in_id' not in _colonne(conn, 'pg_abilita'):
        ultimo = _ultimo_id(conn, 'pg_abilita')  # l'id di un'istanza non si riusa mai
        prima = _riflessa(conn, 'pg_abilita', sqlite_autoincrement=True)
        with op.batch_alter_table('pg_abilita', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.add_column(sa.Column('fuso_in_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(FK_PG, 'pg_abilita', ['fuso_in_id', 'pg_id'], ['id', 'pg_id'], ondelete='CASCADE')
            batch_op.create_foreign_key(FK_NPC, 'pg_abilita', ['fuso_in_id', 'npc_id'], ['id', 'npc_id'], ondelete='CASCADE')
            batch_op.create_index(batch_op.f('ix_pg_abilita_fuso_in_id'), ['fuso_in_id'], unique=False)
            batch_op.create_check_constraint(batch_op.f('ck_pg_abilita_fuso_in'), CK_FUSO_IN)
        _ripristina_ultimo_id(conn, 'pg_abilita', ultimo)
    n = fondi(conn)
    if n:
        log.info("Nodi padroneggiati (D100): %s istanze al grado X si sono fuse con il nodo della loro abilità. Storico, "
                 "passive e rami restano sul loro percorso.", n)


def downgrade() -> None:
    conn = op.get_bind()
    if 'fuso_in_id' in _colonne(conn, 'pg_abilita'):
        n = conn.scalar(sa.select(sa.func.count()).select_from(pg_abilita).where(pg_abilita.c.fuso_in_id.is_not(None))) or 0
        if n:
            log.warning("Nodi padroneggiati: %s percorsi fusi tornano istanze a X accanto al loro nodo (D62). Gradi, "
                        "storico, passive e rami restano dove sono.", n)
        ultimo = _ultimo_id(conn, 'pg_abilita')
        prima = _riflessa(conn, 'pg_abilita', sqlite_autoincrement=True)
        with op.batch_alter_table('pg_abilita', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_pg_abilita_fuso_in'), type_='check')
            batch_op.drop_index(batch_op.f('ix_pg_abilita_fuso_in_id'))
            batch_op.drop_constraint(FK_NPC, type_='foreignkey')
            batch_op.drop_constraint(FK_PG, type_='foreignkey')
            batch_op.drop_column('fuso_in_id')
        _ripristina_ultimo_id(conn, 'pg_abilita', ultimo)
    if 'abilita_genitore' in _tabelle(conn):
        n = conn.scalar(sa.select(sa.func.count()).select_from(abilita_genitore)) or 0
        if n:
            log.warning("Più genitori (D99): %s genitori in più si perdono. Il programma di prima conosce un solo "
                        "genitore per definizione: resta il primo.", n)
        op.drop_table('abilita_genitore')
