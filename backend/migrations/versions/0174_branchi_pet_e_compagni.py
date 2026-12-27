"""I branchi, i pet e i compagni nella caccia di una routine (D710, D711).

Revisione 0174 (precedente: 0173).
- `terreno_branco`: con quali altre specie si presenta una specie di un terreno di caccia, e quante.
- `esemplare_mossa`: quanto un pet preferisce una sua mossa, scritto dal padrone.
- `routine_passo_pet`: i pet che il PG porta a caccia in un passo, in ordine. `routine.pet_giu`, `routine.pet_sotto_pct`: quando la
  routine si ferma per loro.
- `routine_compagno`: chi caccia con il PG, e se ha detto di sì.
- `regno.exp_modo`: come un party divide l'EXP di una caccia. I gruppi che ci sono partono da «divisa».

Idempotente: ciò che c'è già non si tocca. All'indietro branchi, priorità dei pet, pet e compagni delle routine si perdono, anche
dalle richieste di approvazione.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0174'
down_revision = '0173'
branch_labels = None
depends_on = None

md = sa.MetaData()
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("decisione_tipo", sa.String),
                   sa.Column("contenuto", sa.JSON))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
NUOVE = ("routine_passo_pet", "routine_compagno", "esemplare_mossa", "terreno_branco")


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0089."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, sqlite_autoincrement=True)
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


def _ha(conn, tabella: str, colonna: str) -> bool:
    return colonna in {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = sa.inspect(conn).get_table_names()
    if "terreno_branco" not in tabelle:
        op.create_table("terreno_branco",
            sa.Column('terreno_id', sa.Integer(), nullable=False),
            sa.Column('creatura_id', sa.Integer(), nullable=False),
            sa.Column('con_id', sa.Integer(), nullable=False),
            sa.Column('da', sa.Integer(), nullable=False),
            sa.Column('a', sa.Integer(), nullable=False),
            sa.CheckConstraint('da >= 0 AND a >= 1 AND a >= da', name=op.f('ck_terreno_branco_quanti')),
            sa.ForeignKeyConstraint(['terreno_id', 'con_id'], ['terreno_specie.terreno_id', 'terreno_specie.creatura_id'], name='fk_terreno_branco_con_id_terreno_specie', ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['terreno_id', 'creatura_id'], ['terreno_specie.terreno_id', 'terreno_specie.creatura_id'], name='fk_terreno_branco_terreno_id_terreno_specie', ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('terreno_id', 'creatura_id', 'con_id', name=op.f('pk_terreno_branco')))
    if "esemplare_mossa" not in tabelle:
        op.create_table("esemplare_mossa",
            sa.Column('esemplare_id', sa.Integer(), nullable=False),
            sa.Column('abilita_id', sa.Integer(), nullable=False),
            sa.Column('priorita', sa.Integer(), nullable=False),
            sa.CheckConstraint('priorita >= 0', name=op.f('ck_esemplare_mossa_priorita')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_esemplare_mossa_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['esemplare_id'], ['creatura_istanza.id'], name=op.f('fk_esemplare_mossa_esemplare_id_creatura_istanza'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('esemplare_id', 'abilita_id', name=op.f('pk_esemplare_mossa')))
        op.create_index(op.f("ix_esemplare_mossa_abilita_id"), "esemplare_mossa", ["abilita_id"], unique=False)
    if "routine_compagno" not in tabelle:
        op.create_table("routine_compagno",
            sa.Column('routine_id', sa.Integer(), nullable=False),
            sa.Column('portatore_id', sa.Integer(), nullable=False),
            sa.Column('risposta', sa.String(length=12), server_default='invitato', nullable=False),
            sa.Column('abilita_id', sa.Integer(), nullable=True),
            sa.CheckConstraint("risposta IN ('invitato', 'accettato', 'rifiutato')", name=op.f('ck_routine_compagno_risposta')),
            sa.ForeignKeyConstraint(['abilita_id'], ['abilita.voce_id'], name=op.f('fk_routine_compagno_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['portatore_id'], ['portatore.id'], name=op.f('fk_routine_compagno_portatore_id_portatore'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['routine_id'], ['routine.id'], name=op.f('fk_routine_compagno_routine_id_routine'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('routine_id', 'portatore_id', name=op.f('pk_routine_compagno')))
        op.create_index(op.f("ix_routine_compagno_abilita_id"), "routine_compagno", ["abilita_id"], unique=False)
        op.create_index(op.f("ix_routine_compagno_portatore_id"), "routine_compagno", ["portatore_id"], unique=False)
    if "routine_passo_pet" not in tabelle:
        op.create_table("routine_passo_pet",
            sa.Column('passo_id', sa.Integer(), nullable=False),
            sa.Column('esemplare_id', sa.Integer(), nullable=False),
            sa.Column('ordine', sa.Integer(), nullable=False),
            sa.CheckConstraint('ordine >= 0', name=op.f('ck_routine_passo_pet_ordine')),
            sa.ForeignKeyConstraint(['esemplare_id'], ['creatura_istanza.id'], name=op.f('fk_routine_passo_pet_esemplare_id_creatura_istanza'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['passo_id'], ['routine_passo.id'], name=op.f('fk_routine_passo_pet_passo_id_routine_passo'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('passo_id', 'esemplare_id', name=op.f('pk_routine_passo_pet')),
            sa.UniqueConstraint('passo_id', 'ordine', name=op.f('uq_routine_passo_pet_passo_id_ordine')))
        op.create_index(op.f("ix_routine_passo_pet_esemplare_id"), "routine_passo_pet", ["esemplare_id"], unique=False)
    if not _ha(conn, "regno", "exp_modo"):
        with op.batch_alter_table("regno", schema=None) as b:
            b.add_column(sa.Column("exp_modo", sa.String(length=8), server_default="divisa", nullable=False))
            b.create_check_constraint(b.f("ck_regno_exp_modo"), "exp_modo IN ('intera', 'divisa')")
    if not _ha(conn, "routine", "pet_giu"):
        with _Ricostruita(conn, "routine") as b:
            b.add_column(sa.Column("pet_giu", sa.Integer(), nullable=True))
            b.add_column(sa.Column("pet_sotto_pct", sa.Integer(), nullable=True))
            b.create_check_constraint(b.f("ck_routine_pet_giu"), "pet_giu IS NULL OR pet_giu >= 1")
            b.create_check_constraint(b.f("ck_routine_pet_sotto_pct"),
                                      "pet_sotto_pct IS NULL OR (pet_sotto_pct >= 1 AND pet_sotto_pct <= 99)")


def _richieste_di_prima(conn) -> None:
    """Le richieste sulle routine tornano senza le chiavi che la revisione di prima non conosce."""
    for tid, c in conn.execute(sa.select(tickets.c.id, tickets.c.contenuto).where(tickets.c.decisione_tipo == "routine")).all():
        nuovo = {k: v for k, v in (c or {}).items() if k not in ("compagni", "pet_giu", "pet_sotto_pct")}
        if "passi" in nuovo:
            nuovo["passi"] = [{k: v for k, v in p.items() if k != "pet"} for p in nuovo["passi"]]
        if nuovo != c:
            conn.execute(sa.update(tickets).where(tickets.c.id == tid).values(contenuto=nuovo))


def downgrade() -> None:
    conn = op.get_bind()
    _richieste_di_prima(conn)
    if _ha(conn, "routine", "pet_giu"):
        with _Ricostruita(conn, "routine") as b:
            b.drop_constraint(b.f("ck_routine_pet_sotto_pct"), type_="check")
            b.drop_constraint(b.f("ck_routine_pet_giu"), type_="check")
            b.drop_column("pet_sotto_pct")
            b.drop_column("pet_giu")
    if _ha(conn, "regno", "exp_modo"):
        with op.batch_alter_table("regno", schema=None) as b:
            b.drop_constraint(b.f("ck_regno_exp_modo"), type_="check")
            b.drop_column("exp_modo")
    tabelle = sa.inspect(conn).get_table_names()
    for t in NUOVE:
        if t in tabelle:
            op.drop_table(t)
