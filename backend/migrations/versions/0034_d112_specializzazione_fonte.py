"""D112, la specializzazione come fonte: una specializzazione concede un'abilità del catalogo e non porta più né
effetti né modificatori (docs/migrazione/archivio/PIANO_D112.md §2 e §5, docs/migrazione/archivio/D112_B.md; D112).

Revisione 0034 (precedente: 0033, degli status; nata in parallelo dopo la 0032 e ricucita all'unione. Questa
revisione non dipende da nulla di ciò che la 0033 fa).

- **Trasforma** (§5.2): ogni specializzazione che non indica ancora un'abilità (`particolarita.abilita_id` vuoto)
  diventa una fonte. Per ognuna:
  1. nasce nel catalogo un'**abilità passiva** chiamata «‹Abilità›: maestria del ciclo ‹n›» (con il nome del
     personaggio in coda se quel nome c'è già, e in ultimo l'id della specializzazione);
  2. riceve la meccanica che la specializzazione aveva (effetti, interazioni, rider, etichette) e le sue righe di
     `modificatore`: le righe **restano le stesse, con il loro id**, e passano dalla specializzazione all'abilità;
  3. la sua condizione d'uso è «usando ‹l'abilità di cui era la specializzazione› o un suo discendente»
     (`vale_usando_id`): così agisce quando agiva prima;
  4. la specializzazione la indica (`abilita_id`), la sua meccanica diventa vuota, e il personaggio riceve l'istanza
     dell'abilità (`pg_abilita.particolarita_id`);
  5. il registro dice ogni conversione e segna quelle che portano bonus a statistiche, massimi o difese, o effetti
     «sempre»: con la condizione d'uso non agiscono (come non agivano da D105), e l'autore può togliere la condizione
     dall'editor dell'abilità.
- **Contrai**:
  - `particolarita`: CHECK `abilita`: una specializzazione ha sempre `abilita_id`, una variante mai;
  - `modificatore`: sparisce `particolarita_id` (colonna, foreign key, indice) con i vincoli `una_fonte` e `valore`,
    che parlavano di lei; `voce_id` diventa obbligatorio. Ogni riga appartiene a una voce del catalogo;
  - la tabella `status_istanza_specializzazione` sparisce: uno status non ricorda più con quali specializzazioni è
    nato. Ciò che un'azione dà allo status che crea è scritto nello status quando nasce.

Tornando indietro (`downgrade`) la colonna, i vincoli e la tabella tornano, **vuoti**. Le specializzazioni convertite
restano convertite: le abilità create restano nel catalogo e ai personaggi, e il programma di prima vede quelle
specializzazioni senza effetti propri. **Si perde** quali specializzazioni ogni status portava (erano già perse
andando avanti).

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0034'
down_revision = '0033'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TABELLA_LEGAMI = "status_istanza_specializzazione"
CK_ABILITA = "(tipo = 'specializzazione') = (abilita_id IS NOT NULL)"
CK_UNA_FONTE = "(voce_id IS NOT NULL) + (particolarita_id IS NOT NULL) = 1"
CK_VALORE = "valore IS NOT NULL OR voce_id IS NOT NULL"
FK_MOD_PART = "fk_modificatore_particolarita_id_particolarita"
CAMPI_AGGIUNTA = ("effetti", "interazioni", "rider", "etichette")
MECH_VERSIONE = 1
NOME_MAX = 120
# i valori che un'azione legge per chi agisce (calcolo.DERIVATE_DI_AZIONE): una riga su un altro valore, con una
# condizione d'uso, non agisce. Serve solo a segnarle nel registro
DERIVATE_DI_AZIONE = ("precisione", "critico", "moltFis", "moltMag")
EVENTO_SEMPRE = "passivo"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("creata_da", sa.Integer),
                sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer),
                   sa.Column("vale_usando_id", sa.Integer))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("istanza_id", sa.Integer), sa.Column("tipo", sa.String), sa.Column("mech", sa.JSON),
                         sa.Column("concessa_da", sa.Integer), sa.Column("ciclo", sa.Integer),
                         sa.Column("abilita_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer), sa.Column("grado", sa.Integer),
                      sa.Column("pct", sa.Float), sa.Column("cicli_chiusi", sa.Integer), sa.Column("usi", sa.Integer),
                      sa.Column("acquisita_at", sa.String), sa.Column("provvisoria", sa.Boolean),
                      sa.Column("particolarita_id", sa.Integer))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("particolarita_id", sa.Integer),
                        sa.Column("bersaglio_tipo", sa.String), sa.Column("derivata", sa.String))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _vincoli(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_check_constraints(tabella)}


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
    prima, così un id già usato e poi cancellato non viene mai dato a un'altra riga."""
    if ultimo is None:
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


class _Ricostruita:
    """Il batch che ricostruisce una tabella con AUTOINCREMENT tenendo il suo contatore degli id."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = _riflessa(self.conn, self.tabella, sqlite_autoincrement=True)
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None:
            _ripristina_ultimo_id(self.conn, self.tabella, self.ultimo)
        return esito


def _norm(testo: str) -> str:
    """La forma di confronto dei nomi del catalogo: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sempre(effs) -> int:
    """Quanti effetti (anche annidati) hanno l'innesco «sempre»."""
    return sum((1 if isinstance(e, dict) and (e.get("trigger") or {}).get("evento") == EVENTO_SEMPRE else 0)
               + (_sempre(e.get("figli")) if isinstance(e, dict) else 0) for e in effs or [])


def _nome_libero(presi: set[str], abilita_nome: str, ciclo: int, personaggio: str, part_id: int) -> str:
    """«‹Abilità›: maestria del ciclo ‹n›»; se c'è già, con il nome del personaggio; se c'è già anche quello, con
    l'id della specializzazione (che è unico)."""
    base = f"{abilita_nome}: maestria del ciclo {ciclo}"
    for nome in (base, f"{base} ({personaggio})", f"{base} ({personaggio}, n. {part_id})", f"Maestria n. {part_id}"):
        nome = nome[:NOME_MAX].strip()
        if _norm(nome) not in presi:
            return nome
    raise RuntimeError(f"Nessun nome libero per la specializzazione {part_id}.")


def _converti(conn) -> None:
    """§5.2: ogni specializzazione che non indica ancora un'abilità diventa una fonte che ne concede una."""
    righe = conn.execute(
        sa.select(particolarita.c.id, particolarita.c.istanza_id, particolarita.c.mech, particolarita.c.concessa_da,
                  particolarita.c.ciclo, pg_abilita.c.abilita_id, pg_abilita.c.pg_id, pg_abilita.c.npc_id, voce.c.nome)
        .join(pg_abilita, pg_abilita.c.id == particolarita.c.istanza_id).join(voce, voce.c.id == pg_abilita.c.abilita_id)
        .where(particolarita.c.tipo == "specializzazione", particolarita.c.abilita_id.is_(None))
        .order_by(particolarita.c.id)).all()
    if not righe:
        return
    con_righe = "particolarita_id" in _colonne(conn, "modificatore")
    presi = {n for n, in conn.execute(sa.select(voce.c.nome_norm).where(voce.c.tipo == "abilita",
                                                                         voce.c.sottotipo == "passiva"))}
    ora = _ora()
    da_rivedere = 0
    for pid, _istanza, mech, concessa_da, ciclo, nodo_abilita, pg_id, npc_id, nodo_nome in righe:
        chi = conn.scalar(sa.select(characters.c.name).where(characters.c.id == pg_id)) if pg_id is not None else \
            conn.scalar(sa.select(npcs.c.name).where(npcs.c.id == npc_id))
        chi = str(chi or "personaggio")
        nome = _nome_libero(presi, nodo_nome, ciclo, chi, pid)
        presi.add(_norm(nome))
        mech = mech if isinstance(mech, dict) else {}
        vid = conn.execute(sa.insert(voce).values(
            tipo="abilita", sottotipo="passiva", nome=nome, nome_norm=_norm(nome),
            descrizione=f"Ciò che {chi} ha ottenuto chiudendo il ciclo {ciclo} di «{nodo_nome}». Nata dalla "
                        "specializzazione di prima (D112): vale usando quell'abilità o un suo discendente.",
            stato="definita", creata_da=concessa_da, created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
        passiva = {"v": 1, "tipo": "passiva", **{c: list(mech.get(c) or []) for c in CAMPI_AGGIUNTA}}
        conn.execute(sa.insert(abilita).values(
            voce_id=vid, sottotipo="passiva", mech=passiva if any(passiva[c] for c in CAMPI_AGGIUNTA) else None,
            mech_versione=MECH_VERSIONE, vale_usando_id=nodo_abilita))
        sue = []
        if con_righe:
            sue = conn.execute(sa.select(modificatore.c.bersaglio_tipo, modificatore.c.derivata)
                               .where(modificatore.c.particolarita_id == pid)).all()
            # le righe restano le stesse, con il loro id: cambia solo a chi appartengono
            conn.execute(sa.update(modificatore).where(modificatore.c.particolarita_id == pid)
                         .values(voce_id=vid, particolarita_id=None))
        conn.execute(sa.update(particolarita).where(particolarita.c.id == pid)
                     .values(abilita_id=vid, mech={"v": 1, **{c: [] for c in CAMPI_AGGIUNTA}}))
        conn.execute(sa.insert(pg_abilita).values(
            pg_id=pg_id, npc_id=npc_id, abilita_id=vid, grado=1, pct=0.0, cicli_chiusi=0, usi=0, acquisita_at=ora,
            provvisoria=False, particolarita_id=pid))
        scheda = [b for b, d in sue if b in ("statistica", "risorsa_max") or (b == "derivata" and d not in DERIVATE_DI_AZIONE)]
        sempre = _sempre(passiva["effetti"])
        avviso = ""
        if scheda or sempre:
            da_rivedere += 1
            avviso = (" DA RIVEDERE: porta " + " e ".join(
                x for x in ((f"{len(scheda)} bonus a statistiche, massimi o difese" if scheda else ""),
                            (f"{sempre} effetti «sempre»" if sempre else "")) if x)
                + ": con la condizione d'uso non agiscono. Se devono valere sempre, togli «Vale usando» dall'abilità.")
        log.warning("Specializzazione %s (D112): «%s», ciclo %s di %s → abilità passiva «%s» (id %s), che vale usando "
                    "«%s» o un suo discendente; %s righe di modificatore.%s", pid, nodo_nome, ciclo, chi, nome, vid,
                    nodo_nome, len(sue), avviso)
    log.warning("Specializzazioni (D112): %s convertite in abilità passive concesse; %s da rivedere.", len(righe),
                da_rivedere)


def upgrade() -> None:
    conn = op.get_bind()
    _converti(conn)
    if 'ck_particolarita_abilita' not in _vincoli(conn, 'particolarita'):
        # una variante non concede abilità: se una riga scritta a mano ne indica una, non vale
        conn.execute(sa.update(particolarita).where(particolarita.c.tipo != "specializzazione",
                                                    particolarita.c.abilita_id.is_not(None)).values(abilita_id=None))
        with _Ricostruita(conn, 'particolarita') as batch_op:
            batch_op.create_check_constraint(batch_op.f('ck_particolarita_abilita'), CK_ABILITA)
    if 'particolarita_id' in _colonne(conn, 'modificatore'):
        orfane = conn.execute(sa.delete(modificatore).where(modificatore.c.voce_id.is_(None))).rowcount
        if orfane:
            log.warning("Modificatori (D112): %s righe senza una voce del catalogo tolte (erano di una particolarità "
                        "che non è una specializzazione).", orfane)
        with _Ricostruita(conn, 'modificatore') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_modificatore_una_fonte'), type_='check')
            batch_op.drop_constraint(batch_op.f('ck_modificatore_valore'), type_='check')
            batch_op.drop_index(batch_op.f('ix_modificatore_particolarita_id'))
            batch_op.drop_constraint(FK_MOD_PART, type_='foreignkey')
            batch_op.drop_column('particolarita_id')
            batch_op.alter_column('voce_id', existing_type=sa.Integer(), nullable=False)
    if TABELLA_LEGAMI in _tabelle(conn):
        legami = sa.Table(TABELLA_LEGAMI, sa.MetaData(), sa.Column("status_istanza_id", sa.Integer),
                          sa.Column("particolarita_id", sa.Integer))
        n = conn.scalar(sa.select(sa.func.count()).select_from(legami)) or 0
        if n:
            log.warning("Status e specializzazioni (D112): %s legami tolti. Uno status non ricorda più con quali "
                        "specializzazioni è nato.", n)
        op.drop_table(TABELLA_LEGAMI)


def downgrade() -> None:
    conn = op.get_bind()
    if TABELLA_LEGAMI not in _tabelle(conn):
        op.create_table(
            TABELLA_LEGAMI,
            sa.Column('status_istanza_id', sa.Integer(), nullable=False),
            sa.Column('particolarita_id', sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(['status_istanza_id'], ['status_istanza.id'],
                                    name=op.f('fk_status_istanza_specializzazione_status_istanza_id_status_istanza'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['particolarita_id'], ['particolarita.id'],
                                    name=op.f('fk_status_istanza_specializzazione_particolarita_id_particolarita'),
                                    ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('status_istanza_id', 'particolarita_id',
                                    name=op.f('pk_status_istanza_specializzazione')))
        with op.batch_alter_table(TABELLA_LEGAMI, schema=None) as batch_op:
            batch_op.create_index(batch_op.f('ix_status_istanza_specializzazione_particolarita_id'),
                                  ['particolarita_id'], unique=False)
    if 'particolarita_id' not in _colonne(conn, 'modificatore'):
        with _Ricostruita(conn, 'modificatore') as batch_op:
            batch_op.alter_column('voce_id', existing_type=sa.Integer(), nullable=True)
            batch_op.add_column(sa.Column('particolarita_id', sa.Integer(), nullable=True))
            batch_op.create_foreign_key(FK_MOD_PART, 'particolarita', ['particolarita_id'], ['id'], ondelete='CASCADE')
            batch_op.create_index(batch_op.f('ix_modificatore_particolarita_id'), ['particolarita_id'], unique=False)
            batch_op.create_check_constraint(batch_op.f('ck_modificatore_una_fonte'), CK_UNA_FONTE)
            batch_op.create_check_constraint(batch_op.f('ck_modificatore_valore'), CK_VALORE)
    if 'ck_particolarita_abilita' in _vincoli(conn, 'particolarita'):
        n = conn.scalar(sa.select(sa.func.count()).select_from(particolarita)
                        .where(particolarita.c.abilita_id.is_not(None))) or 0
        if n:
            log.warning("Specializzazioni (D112): %s restano convertite. Le abilità che concedono restano nel catalogo "
                        "e ai personaggi; per il programma di prima quelle specializzazioni non hanno effetti propri.", n)
        with _Ricostruita(conn, 'particolarita') as batch_op:
            batch_op.drop_constraint(batch_op.f('ck_particolarita_abilita'), type_='check')
