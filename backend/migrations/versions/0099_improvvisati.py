"""Gli incantesimi improvvisati, i visti, gli slot del grimorio, le varianti collegate (D401–D405; 2026-12-04).

Revisione 0099 (precedente: 0098).
- **Espandi** `uso_abilita` (D401): l'uso **improvvisato**, senza istanza. `istanza_id` diventa facoltativa; nascono
  `pg_id`, `npc_id`, `creatura_id` (chi ha lanciato, ON DELETE CASCADE) e `definizione` (JSON: la definizione portata
  in linea). Due CHECK: un uso è di un'istanza oppure ha la definizione; senza istanza ha esattamente un portatore.
  La tabella si ricostruisce tenendo il contatore degli id (AUTOINCREMENT), come la 0098.
- **Espandi** `abilita` (D405): `variante_di_id` (l'incantesimo di cui è una variante collegata), con foreign key,
  indice e CHECK (solo un incantesimo, mai sé stesso).
- **Espandi** `oggetto` (D404): `slot_incantesimi` (quanti incantesimi si scrivono in ogni copia; vuoto = nessuno),
  CHECK ≥ 1.
- **Nuove tabelle**: `slot_grimorio` (D404: l'incantesimo scritto in una copia, per id; UNIQUE copia + incantesimo) e
  `incantesimo_visto` (D403: ciò che un PG ha visto lanciare: effetti, sfere riconosciute, chi, dove).
- **Il seme** (`semina`, anche per i DB nuovi dopo le classi: app/classi.py `assicura_grimorio`): «Grimorio Basilare»
  ha 2 slot (D397: il Dardo arcano e 2 slot liberi), se non ne ha già.

Idempotente. Tornando indietro (`downgrade`): **si perdono** gli usi improvvisati (il registro dice quanti), i visti,
gli slot scritti, il collegamento delle varianti e il numero degli slot. Gli incantesimi consolidati restano nel
catalogo e sulle schede: il programma di prima li legge come ogni voce.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata

from alembic import op
import sqlalchemy as sa


revision = '0099'
down_revision = '0098'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

GRIMORIO = "Grimorio Basilare"
SLOT_GRIMORIO = 2  # D397: il Dardo arcano e 2 slot liberi
_UN_PORTATORE = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome_norm", sa.String))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("slot_incantesimi", sa.Integer))
uso_abilita = sa.Table("uso_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("istanza_id", sa.Integer))
uso_nodo = sa.Table("uso_nodo", md, sa.Column("uso_id", sa.Integer), sa.Column("istanza_id", sa.Integer))
sqlite_sequence = sa.Table("sqlite_sequence", md, sa.Column("name", sa.String), sa.Column("seq", sa.Integer))


def norm(testo) -> str:
    """Come `app.catalogo.norm`: minuscole, senza accenti, spazi semplici."""
    t = unicodedata.normalize("NFKD", str(testo or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", t).strip().lower()


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0098."""

    def __init__(self, conn, tabella: str, autoincrement: bool = True):
        self.conn, self.tabella, self.auto = conn, tabella, autoincrement

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella) if self.auto else None
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         **({"sqlite_autoincrement": True} if self.auto else {}))
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None and self.ultimo is not None:
            ora = self.conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == self.tabella))
            if ora is None:
                self.conn.execute(sa.insert(sqlite_sequence).values(name=self.tabella, seq=self.ultimo))
            elif ora < self.ultimo:
                self.conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == self.tabella)
                                  .values(seq=self.ultimo))
        return esito


# ---------------------------------------------------------------- il seme

def _trova_oggetto(conn, nome: str) -> int | None:
    """La definizione di oggetto con quel nome o altro nome, la più vecchia."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "oggetto", voce.c.nome_norm == n)
                      .order_by(voce.c.id).limit(1))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == "oggetto", voce_alias.c.testo_norm == n).order_by(voce.c.id).limit(1))
    return vid


def semina(conn) -> dict:
    """D397, D404: «Grimorio Basilare» ha 2 slot per gli incantesimi, se non ne ha già. È anche il seme dei DB nuovi
    (app/classi.py, `assicura_grimorio`, dopo le classi). Ritorna {grimorio} (id o None)."""
    if not {"voce", "oggetto"} <= _tabelle(conn) or "slot_incantesimi" not in _colonne(conn, "oggetto"):
        return {"grimorio": None}
    gid = _trova_oggetto(conn, GRIMORIO)
    if gid is not None:
        conn.execute(oggetto.update().where(oggetto.c.voce_id == gid, oggetto.c.slot_incantesimi.is_(None))
                     .values(slot_incantesimi=SLOT_GRIMORIO))
    return {"grimorio": gid}


# ---------------------------------------------------------------- lo schema

def _uso_abilita(conn) -> None:
    if "definizione" in _colonne(conn, "uso_abilita"):
        return
    with _Ricostruita(conn, "uso_abilita") as b:
        b.alter_column("istanza_id", existing_type=sa.Integer(), nullable=True)
        b.add_column(sa.Column("pg_id", sa.Integer(), nullable=True))
        b.add_column(sa.Column("npc_id", sa.Integer(), nullable=True))
        b.add_column(sa.Column("creatura_id", sa.Integer(), nullable=True))
        b.add_column(sa.Column("definizione", sa.JSON(), nullable=True))
        b.create_foreign_key(b.f("fk_uso_abilita_pg_id_characters"), "characters", ["pg_id"], ["id"],
                             ondelete="CASCADE")
        b.create_foreign_key(b.f("fk_uso_abilita_npc_id_npcs"), "npcs", ["npc_id"], ["id"], ondelete="CASCADE")
        b.create_foreign_key(b.f("fk_uso_abilita_creatura_id_creatura_istanza"), "creatura_istanza",
                             ["creatura_id"], ["id"], ondelete="CASCADE")
        b.create_index(b.f("ix_uso_abilita_pg_id"), ["pg_id"], unique=False)
        b.create_index(b.f("ix_uso_abilita_npc_id"), ["npc_id"], unique=False)
        b.create_index(b.f("ix_uso_abilita_creatura_id"), ["creatura_id"], unique=False)
        b.create_check_constraint(b.f("ck_uso_abilita_improvvisato"), "(istanza_id IS NULL) = (definizione IS NOT NULL)")
        b.create_check_constraint(b.f("ck_uso_abilita_portatore"), "istanza_id IS NOT NULL OR " + _UN_PORTATORE)


def _abilita(conn) -> None:
    if "variante_di_id" in _colonne(conn, "abilita"):
        return
    with _Ricostruita(conn, "abilita", autoincrement=False) as b:
        b.add_column(sa.Column("variante_di_id", sa.Integer(), nullable=True))
        b.create_foreign_key(b.f("fk_abilita_variante_di_id_abilita"), "abilita", ["variante_di_id"], ["voce_id"])
        b.create_index(b.f("ix_abilita_variante_di_id"), ["variante_di_id"], unique=False)
        b.create_check_constraint(b.f("ck_abilita_variante_di"),
                                  "variante_di_id IS NULL OR (sottotipo = 'incantesimo' AND variante_di_id <> voce_id)")


def _oggetto(conn) -> None:
    if "slot_incantesimi" in _colonne(conn, "oggetto"):
        return
    with _Ricostruita(conn, "oggetto", autoincrement=False) as b:
        b.add_column(sa.Column("slot_incantesimi", sa.Integer(), nullable=True))
        b.create_check_constraint(b.f("ck_oggetto_slot_incantesimi"),
                                  "slot_incantesimi IS NULL OR slot_incantesimi >= 1")


def _nuove(conn) -> None:
    t = _tabelle(conn)
    if "slot_grimorio" not in t:
        op.create_table('slot_grimorio',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('oggetto_istanza_id', sa.Integer(), nullable=False),
            sa.Column('abilita_id', sa.Integer(), nullable=False),
            sa.Column('uso_id', sa.Integer(), nullable=True),
            sa.Column('scritto_at', sa.String(length=40), server_default='', nullable=False),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_slot_grimorio_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['oggetto_istanza_id'], ['oggetto_istanza.id'],
                                    name=op.f('fk_slot_grimorio_oggetto_istanza_id_oggetto_istanza'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['uso_id'], ['uso_abilita.id'], name=op.f('fk_slot_grimorio_uso_id_uso_abilita'),
                                    ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_slot_grimorio')),
            sa.UniqueConstraint('oggetto_istanza_id', 'abilita_id',
                                name=op.f('uq_slot_grimorio_oggetto_istanza_id_abilita_id')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('slot_grimorio', schema=None) as b:
            b.create_index(b.f('ix_slot_grimorio_oggetto_istanza_id'), ['oggetto_istanza_id'], unique=False)
            b.create_index(b.f('ix_slot_grimorio_abilita_id'), ['abilita_id'], unique=False)
    if "incantesimo_visto" not in t:
        op.create_table('incantesimo_visto',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=False),
            sa.Column('at', sa.String(length=40), server_default='', nullable=False),
            sa.Column('scontro_id', sa.Integer(), nullable=True),
            sa.Column('uso_id', sa.Integer(), nullable=True),
            sa.Column('abilita_id', sa.Integer(), nullable=True),
            sa.Column('chi', sa.JSON(), nullable=False),
            sa.Column('nome', sa.String(length=120), server_default='', nullable=False),
            sa.Column('descrizione', sa.Text(), nullable=True),
            sa.Column('mech', sa.JSON(), nullable=True),
            sa.Column('sfere', sa.JSON(), nullable=False),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'],
                                    name=op.f('fk_incantesimo_visto_abilita_id_abilita'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_incantesimo_visto_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_incantesimo_visto_scontro_id_scontri'),
                                    ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['uso_id'], ['uso_abilita.id'], name=op.f('fk_incantesimo_visto_uso_id_uso_abilita'),
                                    ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_incantesimo_visto')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('incantesimo_visto', schema=None) as b:
            b.create_index(b.f('ix_incantesimo_visto_pg_id'), ['pg_id'], unique=False)
            b.create_index(b.f('ix_incantesimo_visto_abilita_id'), ['abilita_id'], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    _uso_abilita(conn)
    _abilita(conn)
    _oggetto(conn)
    _nuove(conn)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    for nome in ("incantesimo_visto", "slot_grimorio"):
        if nome in t:
            op.drop_table(nome)
    if "slot_incantesimi" in _colonne(conn, "oggetto"):
        with _Ricostruita(conn, "oggetto", autoincrement=False) as b:
            b.drop_constraint(b.f("ck_oggetto_slot_incantesimi"), type_="check")
            b.drop_column("slot_incantesimi")
    if "variante_di_id" in _colonne(conn, "abilita"):
        with _Ricostruita(conn, "abilita", autoincrement=False) as b:
            b.drop_constraint(b.f("ck_abilita_variante_di"), type_="check")
            b.drop_index(b.f("ix_abilita_variante_di_id"))
            b.drop_constraint(b.f("fk_abilita_variante_di_id_abilita"), type_="foreignkey")
            b.drop_column("variante_di_id")
    if "definizione" in _colonne(conn, "uso_abilita"):
        improvvisati = sa.select(uso_abilita.c.id).where(uso_abilita.c.istanza_id.is_(None))
        if "uso_nodo" in t:
            conn.execute(sa.delete(uso_nodo).where(uso_nodo.c.uso_id.in_(improvvisati)))
        via = conn.execute(sa.delete(uso_abilita).where(uso_abilita.c.istanza_id.is_(None))).rowcount
        if via:
            log.warning("D401 (0099): %s usi improvvisati si perdono (il programma di prima non li conosce).", via)
        with _Ricostruita(conn, "uso_abilita") as b:
            b.drop_constraint(b.f("ck_uso_abilita_portatore"), type_="check")
            b.drop_constraint(b.f("ck_uso_abilita_improvvisato"), type_="check")
            for col, rif in (("pg_id", "characters"), ("npc_id", "npcs"), ("creatura_id", "creatura_istanza")):
                b.drop_index(b.f(f"ix_uso_abilita_{col}"))
                b.drop_constraint(b.f(f"fk_uso_abilita_{col}_{rif}"), type_="foreignkey")
                b.drop_column(col)
            b.drop_column("definizione")
            b.alter_column("istanza_id", existing_type=sa.Integer(), nullable=False)
