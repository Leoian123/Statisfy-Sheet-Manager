"""Insight, prestito e blocco, consegne degli status (docs/migrazione/archivio/D88_D90.md; D88, D89, D90).

Revisione 0024 (precedente: 0023).
- **Espandi**:
  - `regola` (D26, D88, D89): i numeri delle regole che il Master può cambiare, una riga per regola;
  - `concessione.limite_consegne` (D90): quante volte al massimo una concessione viene ricevuta da uno stesso
    personaggio; vuoto = senza limite;
  - `consegna` (D90): il conto delle ricezioni, per concessione e per personaggio, con foreign key vere;
  - `insight` (D88): gli avanzamenti che il programma dà da solo a chi riceve di nuovo un'abilità che ha già, con
    l'istanza prima e dopo, per poterli cambiare o annullare;
  - `status_istanza.blocco_abilita_id`, `blocco_grado`, `blocco_rami` (D89): lo status che limita un'abilità del
    portatore a un grado usabile, con il moltiplicatore del progresso dei rami.
- **Trasforma** (idempotente): nasce la regola `rapporto_gradi` con il valore di partenza 1,6, se non c'è.
- **Niente altro da trasformare.** Le concessioni che esistono restano senza limite (il predefinito di D90); nessuno
  status è un blocco; nessun insight è stato dato. Il conto delle consegne parte da zero: ciò che è stato consegnato
  prima non si ricostruisce (D59).
- **Da rivedere, non spostato** (D89): le specializzazioni e le varianti agganciate oggi a un livello concesso (una
  riga di `pg_abilita` con `concessione_id`). Da questa revisione non possono più nascere lì; quelle che ci sono
  restano dove sono, e la revisione le elenca nel registro (`particolarita_su_concesse`).
Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.

**Tornando indietro si perde** (il programma di prima non lo sa esprimere):
- il rapporto fra i gradi scelto dal Master (`regola`);
- i limiti di consegne e il conto delle consegne;
- il registro degli insight. **Gli avanzamenti già scritti sulle istanze restano**: sono progresso del personaggio;
- i blocchi: gli status che limitavano un'abilità restano addosso come status qualsiasi, e l'abilità torna a usarsi
  al suo grado.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0024'
down_revision = '0023'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

REGOLA_RAPPORTO = "rapporto_gradi"
RAPPORTO_GRADI = 1.6  # lo stesso valore di partenza di app/regole.py `REGOLE` (un test confronta le due copie)
COLONNE_BLOCCO = ("blocco_abilita_id", "blocco_grado", "blocco_rami")
CK_BLOCCO = "(blocco_abilita_id IS NULL) = (blocco_grado IS NULL)"
CK_BLOCCO_GRADO = "blocco_grado IS NULL OR blocco_grado >= 1"
CK_BLOCCO_RAMI = "blocco_rami IS NULL OR (blocco_abilita_id IS NOT NULL AND blocco_rami >= 0 AND blocco_rami <= 1)"
STATI_INSIGHT = "stato IN ('applicato', 'annullato', 'riappreso')"

md = sa.MetaData()
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer),
                      sa.Column("concessione_id", sa.Integer))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("istanza_id", sa.Integer), sa.Column("tipo", sa.String))
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String))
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
    prima, così un id già usato e poi cancellato non viene mai dato a un'altra riga (scelte tecniche 114 e 145)."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


def regola_di_partenza(conn) -> bool:
    """Scrive `rapporto_gradi` = 1,6 se la regola non c'è. Vero se l'ha scritta. Un valore già scelto non si tocca."""
    if conn.scalar(sa.select(regola.c.chiave).where(regola.c.chiave == REGOLA_RAPPORTO)) is not None:
        return False
    conn.execute(sa.insert(regola).values(chiave=REGOLA_RAPPORTO, valore=RAPPORTO_GRADI))
    return True


def particolarita_su_concesse(conn) -> list[dict]:
    """Le specializzazioni e le varianti agganciate a un livello concesso (D89: da oggi nascono solo sull'istanza
    personale). Solo un elenco, per chi deve rivederle: [{id, tipo, istanza_id, abilita_id, abilita, pg_id, npc_id,
    concessione_id}]. Non sposta e non cancella nulla."""
    q = (sa.select(particolarita.c.id, particolarita.c.tipo, particolarita.c.istanza_id, pg_abilita.c.abilita_id,
                   voce.c.nome, pg_abilita.c.pg_id, pg_abilita.c.npc_id, pg_abilita.c.concessione_id)
         .join(pg_abilita, pg_abilita.c.id == particolarita.c.istanza_id)
         .join(voce, voce.c.id == pg_abilita.c.abilita_id)
         .where(pg_abilita.c.concessione_id.is_not(None)).order_by(particolarita.c.id))
    return [{"id": r[0], "tipo": r[1], "istanza_id": r[2], "abilita_id": r[3], "abilita": r[4], "pg_id": r[5],
             "npc_id": r[6], "concessione_id": r[7]} for r in conn.execute(q)]


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if 'regola' not in tabelle:
        op.create_table(
            'regola',
            sa.Column('chiave', sa.String(length=40), nullable=False),
            sa.Column('valore', sa.Float(), nullable=False),
            sa.CheckConstraint('valore > 0', name=op.f('ck_regola_valore')),
            sa.PrimaryKeyConstraint('chiave', name=op.f('pk_regola')))
    if 'limite_consegne' not in _colonne(conn, 'concessione'):
        ultimo = _ultimo_id(conn, 'concessione')
        prima = _riflessa(conn, 'concessione', sqlite_autoincrement=True)
        with op.batch_alter_table('concessione', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.add_column(sa.Column('limite_consegne', sa.Integer(), nullable=True))
            batch_op.create_check_constraint(batch_op.f('ck_concessione_limite_consegne'),
                                             'limite_consegne IS NULL OR limite_consegne >= 1')
        _ripristina_ultimo_id(conn, 'concessione', ultimo)
    if 'consegna' not in tabelle:
        op.create_table(
            'consegna',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('concessione_id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=True),
            sa.Column('npc_id', sa.Integer(), nullable=True),
            sa.Column('quante', sa.Integer(), server_default='1', nullable=False),
            sa.Column('ultima_at', sa.String(length=40), server_default='', nullable=False),
            sa.CheckConstraint('(pg_id IS NULL) <> (npc_id IS NULL)', name=op.f('ck_consegna_portatore')),
            sa.CheckConstraint('quante >= 1', name=op.f('ck_consegna_quante')),
            sa.ForeignKeyConstraint(['concessione_id'], ['concessione.id'],
                                    name=op.f('fk_consegna_concessione_id_concessione'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_consegna_npc_id_npcs'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_consegna_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_consegna')),
            sa.UniqueConstraint('concessione_id', 'npc_id', name=op.f('uq_consegna_concessione_id_npc_id')),
            sa.UniqueConstraint('concessione_id', 'pg_id', name=op.f('uq_consegna_concessione_id_pg_id')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('consegna', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_consegna_concessione_id'), ['concessione_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_consegna_npc_id'), ['npc_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_consegna_pg_id'), ['pg_id'], unique=False)
    if 'insight' not in tabelle:
        op.create_table(
            'insight',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=True),
            sa.Column('npc_id', sa.Integer(), nullable=True),
            sa.Column('istanza_id', sa.Integer(), nullable=False),
            sa.Column('abilita_id', sa.Integer(), nullable=False),
            sa.Column('concessione_id', sa.Integer(), nullable=True),
            sa.Column('grado_concesso', sa.Integer(), nullable=False),
            sa.Column('punti', sa.Float(), server_default='100', nullable=False),
            sa.Column('grado_prima', sa.Integer(), nullable=False),
            sa.Column('pct_prima', sa.Float(), nullable=False),
            sa.Column('grado_dopo', sa.Integer(), nullable=False),
            sa.Column('pct_dopo', sa.Float(), nullable=False),
            sa.Column('stato', sa.String(length=10), server_default='applicato', nullable=False),
            sa.Column('nuova_istanza_id', sa.Integer(), nullable=True),
            sa.Column('ticket_id', sa.Integer(), nullable=True),
            sa.Column('creato_at', sa.String(length=40), server_default='', nullable=False),
            sa.CheckConstraint('(pg_id IS NULL) <> (npc_id IS NULL)', name=op.f('ck_insight_portatore')),
            sa.CheckConstraint(STATI_INSIGHT, name=op.f('ck_insight_stato')),
            sa.CheckConstraint('grado_concesso >= 1', name=op.f('ck_insight_grado_concesso')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_insight_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['concessione_id'], ['concessione.id'],
                                    name=op.f('fk_insight_concessione_id_concessione'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['istanza_id'], ['pg_abilita.id'], name=op.f('fk_insight_istanza_id_pg_abilita'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['npc_id'], ['npcs.id'], name=op.f('fk_insight_npc_id_npcs'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['nuova_istanza_id'], ['pg_abilita.id'],
                                    name=op.f('fk_insight_nuova_istanza_id_pg_abilita'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_insight_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['ticket_id'], ['tickets.id'], name=op.f('fk_insight_ticket_id_tickets'),
                                    ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_insight')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('insight', schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_insight_abilita_id'), ['abilita_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_insight_concessione_id'), ['concessione_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_insight_istanza_id'), ['istanza_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_insight_npc_id'), ['npc_id'], unique=False)
            batch_op.create_index(batch_op.f('ix_insight_pg_id'), ['pg_id'], unique=False)
    if 'blocco_abilita_id' not in _colonne(conn, 'status_istanza'):
        ultimo = _ultimo_id(conn, 'status_istanza')  # l'id di un'istanza non si riusa mai
        prima = _riflessa(conn, 'status_istanza', sqlite_autoincrement=True)
        with op.batch_alter_table('status_istanza', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.add_column(sa.Column('blocco_abilita_id', sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column('blocco_grado', sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column('blocco_rami', sa.Float(), nullable=True))
            batch_op.create_foreign_key(batch_op.f('fk_status_istanza_blocco_abilita_id_abilita'), 'abilita',
                                        ['blocco_abilita_id'], ['voce_id'], ondelete='CASCADE')
            batch_op.create_index(batch_op.f('ix_status_istanza_blocco_abilita_id'), ['blocco_abilita_id'], unique=False)
            batch_op.create_check_constraint(batch_op.f('ck_status_istanza_blocco'), CK_BLOCCO)
            batch_op.create_check_constraint(batch_op.f('ck_status_istanza_blocco_grado'), CK_BLOCCO_GRADO)
            batch_op.create_check_constraint(batch_op.f('ck_status_istanza_blocco_rami'), CK_BLOCCO_RAMI)
        _ripristina_ultimo_id(conn, 'status_istanza', ultimo)

    if regola_di_partenza(conn):
        log.info("Regole: rapporto fra i gradi = %s (D88, D89). Il Master lo cambia quando vuole.", RAPPORTO_GRADI)
    per = particolarita_su_concesse(conn)
    if per:
        log.warning("Da rivedere (D89): %s specializzazioni o varianti sono agganciate a un livello concesso. Restano "
                    "dove sono; da oggi nascono solo sull'istanza personale. %s", len(per),
                    "; ".join(f"particolarità {x['id']} ({x['tipo']}) su «{x['abilita']}», istanza {x['istanza_id']}, "
                              + (f"PG {x['pg_id']}" if x['pg_id'] is not None else f"PNG {x['npc_id']}") for x in per))


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if 'blocco_abilita_id' in _colonne(conn, 'status_istanza'):
        st = sa.Table("status_istanza", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("blocco_abilita_id", sa.Integer))
        n = conn.scalar(sa.select(sa.func.count()).select_from(st).where(st.c.blocco_abilita_id.is_not(None))) or 0
        if n:
            log.warning("Blocchi: %s status limitavano un'abilità (D89). Restano addosso come status qualsiasi: il "
                        "programma di prima non conosce il blocco.", n)
        ultimo = _ultimo_id(conn, 'status_istanza')
        prima = _riflessa(conn, 'status_istanza', sqlite_autoincrement=True)
        with op.batch_alter_table('status_istanza', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_status_istanza_blocco_rami'), type_='check')
            batch_op.drop_constraint(batch_op.f('ck_status_istanza_blocco_grado'), type_='check')
            batch_op.drop_constraint(batch_op.f('ck_status_istanza_blocco'), type_='check')
            batch_op.drop_index(batch_op.f('ix_status_istanza_blocco_abilita_id'))
            batch_op.drop_constraint(batch_op.f('fk_status_istanza_blocco_abilita_id_abilita'), type_='foreignkey')
            for col in reversed(COLONNE_BLOCCO):
                batch_op.drop_column(col)
        _ripristina_ultimo_id(conn, 'status_istanza', ultimo)
    if 'insight' in tabelle:
        ins = sa.Table("insight", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True))
        n = conn.scalar(sa.select(sa.func.count()).select_from(ins)) or 0
        if n:
            log.warning("Insight: il registro di %s insight si perde. Gli avanzamenti già scritti sulle istanze "
                        "restano ai personaggi.", n)
        op.drop_table('insight')
    if 'consegna' in tabelle:
        op.drop_table('consegna')
    if 'limite_consegne' in _colonne(conn, 'concessione'):
        ultimo = _ultimo_id(conn, 'concessione')
        prima = _riflessa(conn, 'concessione', sqlite_autoincrement=True)
        with op.batch_alter_table('concessione', schema=None, copy_from=prima, recreate='always') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_concessione_limite_consegne'), type_='check')
            batch_op.drop_column('limite_consegne')
        _ripristina_ultimo_id(conn, 'concessione', ultimo)
    if 'regola' in tabelle:
        op.drop_table('regola')
