"""I terreni di caccia e le prede delle routine (D706, D707, D706-T).

Revisione 0172 (precedente: 0171).
- `terreno_caccia`, `terreno_specie`: da dove nascono i mostri che infestano una zona, quali, di che livelli e ogni quanto se
  ne trova uno. `terreno_vinte`: quante un PG ne ha vinte lì. `visione` e `ricordo`: `di_terreno_id`, chi ne conosce uno.
- `specie_mossa`, `creatura.fugge_sotto_pct`: che cosa preferisce usare una specie, e quando scappa.
- `creatura_istanza.rarita_id`: la rarità di un singolo esemplare, se non è quella della specie.
- `routine_passo`: `terreno_id` al posto di `livello`. I passi che avevano una preda non si convertono (D59, D107): saltavano
  sempre, e il terreno da cui prenderla non c'era. Si tolgono, anche dalle richieste di approvazione.
- `routine_esito_preda`, `routine_esito_bottino`, `routine_esito.scontro_id`: com'è andata la caccia.

Idempotente: ciò che c'è già non si tocca. All'indietro i passi con una preda si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0172'
down_revision = '0171'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

md = sa.MetaData()
passo = sa.Table("routine_passo", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("specie_id", sa.Integer))
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("decisione_tipo", sa.String),
                   sa.Column("contenuto", sa.JSON))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
CK_FUGGE = "ck_creatura_fugge_sotto_pct"
CK_PREDA, CK_LIVELLO = "ck_routine_passo_preda", "ck_routine_passo_livello"
DATI = ("di_portatore_id", "di_legame_id", "di_segreto_id", "di_missione_id", "di_obiettivo_id", "di_finale_id",
        "di_relazione_id", "di_innesco_id", "di_seggio_id", "di_vassallaggio_id", "di_evento_id", "di_reputazione_evento_id",
        "di_posizione_id", "di_regno_id", "di_parte_id", "di_possedimento_id")
# {tabella: (le colonne «di che cosa è», quante ne vuole il CHECK, che cosa succede se il terreno si elimina)}
CHI_SA = {"visione": ((*DATI, "di_status_id", "di_alias_id", "di_identita_id"), "= 1", "CASCADE"), "ricordo": (DATI, "<= 1", "SET NULL")}
NUOVE = ("routine_esito_preda", "routine_esito_bottino", "terreno_vinte", "specie_mossa", "terreno_specie", "terreno_caccia")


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


def _dato(b, tabella: str, colonne, quante: str) -> None:
    ck = b.f(f"ck_{tabella}_dato")
    b.drop_constraint(ck, type_="check")
    b.create_check_constraint(ck, " + ".join(f"({c} IS NOT NULL)" for c in colonne) + f" {quante}")


def _senza_prede(conn, chiave: str) -> None:
    """Toglie i passi con una preda, e dalle richieste sulle routine anche la chiave che la revisione non conosce più."""
    n = conn.execute(sa.delete(passo).where(passo.c.specie_id.is_not(None))).rowcount
    if n:
        log.info("0172: tolti %d passi di routine con una preda.", n)
    for tid, c in conn.execute(sa.select(tickets.c.id, tickets.c.contenuto).where(tickets.c.decisione_tipo == "routine")).all():
        passi = (c or {}).get("passi")
        if passi:
            nuovi = [{k: v for k, v in p.items() if k != chiave} for p in passi if p.get("specie_id") is None]
            if nuovi != passi:
                conn.execute(sa.update(tickets).where(tickets.c.id == tid).values(contenuto={**c, "passi": nuovi}))


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = sa.inspect(conn).get_table_names()
    if "terreno_caccia" not in tabelle:
        # da qui uno scontro non attivo e senza chiusura è «in attesa»: quelli di prima senza la data sono chiusi
        s = sa.table("scontri", sa.column("active", sa.Boolean()), sa.column("closed_at"), sa.column("created_at"))
        conn.execute(sa.update(s).where(s.c.active.is_(False), s.c.closed_at.is_(None)).values(closed_at=s.c.created_at))

        op.create_table(
            "terreno_caccia",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=120), nullable=False),
            sa.Column("descrizione", sa.Text(), server_default='', nullable=False),
            sa.Column("piano_id", sa.Integer(), nullable=True),
            sa.Column("x", sa.Float(), nullable=True),
            sa.Column("y", sa.Float(), nullable=True),
            sa.Column("creato_at", sa.DateTime(), nullable=True),
            sa.CheckConstraint('(piano_id IS NULL) = (x IS NULL) AND (x IS NULL) = (y IS NULL)', name=op.f("ck_terreno_caccia_posizione")),
            sa.ForeignKeyConstraint(["piano_id"], ['voce.id'], name=op.f("fk_terreno_caccia_piano_id_voce")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_terreno_caccia")),
            sqlite_autoincrement=True)
        op.create_index(op.f("ix_terreno_caccia_piano_id"), "terreno_caccia", ["piano_id"], unique=False)
    if "terreno_specie" not in tabelle:
        op.create_table(
            "terreno_specie",
            sa.Column("terreno_id", sa.Integer(), nullable=False),
            sa.Column("creatura_id", sa.Integer(), nullable=False),
            sa.Column("livello_da", sa.Integer(), nullable=False),
            sa.Column("livello_a", sa.Integer(), nullable=False),
            sa.Column("ogni_s", sa.Integer(), nullable=False),
            sa.CheckConstraint('livello_da >= 1 AND livello_a >= livello_da', name=op.f("ck_terreno_specie_livelli")),
            sa.CheckConstraint('ogni_s >= 1', name=op.f("ck_terreno_specie_ogni_s")),
            sa.ForeignKeyConstraint(["creatura_id"], ['creatura.voce_id'], name=op.f("fk_terreno_specie_creatura_id_creatura")),
            sa.ForeignKeyConstraint(["terreno_id"], ['terreno_caccia.id'], name=op.f("fk_terreno_specie_terreno_id_terreno_caccia"), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint("terreno_id", "creatura_id", name=op.f("pk_terreno_specie")))
        op.create_index(op.f("ix_terreno_specie_creatura_id"), "terreno_specie", ["creatura_id"], unique=False)
    if "specie_mossa" not in tabelle:
        op.create_table(
            "specie_mossa",
            sa.Column("creatura_id", sa.Integer(), nullable=False),
            sa.Column("abilita_id", sa.Integer(), nullable=False),
            sa.Column("priorita", sa.Integer(), nullable=False),
            sa.CheckConstraint('priorita > 0', name=op.f("ck_specie_mossa_priorita")),
            sa.ForeignKeyConstraint(["abilita_id"], ['abilita.voce_id'], name=op.f("fk_specie_mossa_abilita_id_abilita")),
            sa.ForeignKeyConstraint(["creatura_id"], ['creatura.voce_id'], name=op.f("fk_specie_mossa_creatura_id_creatura"), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint("creatura_id", "abilita_id", name=op.f("pk_specie_mossa")))
        op.create_index(op.f("ix_specie_mossa_abilita_id"), "specie_mossa", ["abilita_id"], unique=False)
    if "terreno_vinte" not in tabelle:
        op.create_table(
            "terreno_vinte",
            sa.Column("pg_id", sa.Integer(), nullable=False),
            sa.Column("terreno_id", sa.Integer(), nullable=False),
            sa.Column("creatura_id", sa.Integer(), nullable=False),
            sa.Column("quante", sa.Integer(), server_default='0', nullable=False),
            sa.CheckConstraint('quante >= 0', name=op.f("ck_terreno_vinte_quante")),
            sa.ForeignKeyConstraint(["creatura_id"], ['creatura.voce_id'], name=op.f("fk_terreno_vinte_creatura_id_creatura")),
            sa.ForeignKeyConstraint(["pg_id"], ['characters.id'], name=op.f("fk_terreno_vinte_pg_id_characters"), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(["terreno_id"], ['terreno_caccia.id'], name=op.f("fk_terreno_vinte_terreno_id_terreno_caccia"), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint("pg_id", "terreno_id", "creatura_id", name=op.f("pk_terreno_vinte")))
        op.create_index(op.f("ix_terreno_vinte_creatura_id"), "terreno_vinte", ["creatura_id"], unique=False)
        op.create_index(op.f("ix_terreno_vinte_terreno_id"), "terreno_vinte", ["terreno_id"], unique=False)
    if "routine_esito_bottino" not in tabelle:
        op.create_table(
            "routine_esito_bottino",
            sa.Column("esito_id", sa.Integer(), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("quantita", sa.Integer(), nullable=False),
            sa.CheckConstraint('quantita >= 1', name=op.f("ck_routine_esito_bottino_quantita")),
            sa.ForeignKeyConstraint(["esito_id"], ['routine_esito.id'], name=op.f("fk_routine_esito_bottino_esito_id_routine_esito"), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(["oggetto_id"], ['oggetto.voce_id'], name=op.f("fk_routine_esito_bottino_oggetto_id_oggetto")),
            sa.PrimaryKeyConstraint("esito_id", "oggetto_id", name=op.f("pk_routine_esito_bottino")))
        op.create_index(op.f("ix_routine_esito_bottino_oggetto_id"), "routine_esito_bottino", ["oggetto_id"], unique=False)
    if "routine_esito_preda" not in tabelle:
        op.create_table(
            "routine_esito_preda",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("esito_id", sa.Integer(), nullable=False),
            sa.Column("specie_id", sa.Integer(), nullable=False),
            sa.Column("livello", sa.Integer(), nullable=False),
            sa.Column("rarita_id", sa.Integer(), nullable=True),
            sa.Column("finale", sa.String(length=12), nullable=False),
            sa.Column("quante", sa.Integer(), nullable=False),
            sa.Column("exp_pct", sa.Float(), server_default='0', nullable=False),
            sa.CheckConstraint("finale IN ('vinta', 'fuggita', 'persa', 'al_tavolo')", name=op.f("ck_routine_esito_preda_finale")),
            sa.CheckConstraint('quante >= 1 AND exp_pct >= 0', name=op.f("ck_routine_esito_preda_quante")),
            sa.ForeignKeyConstraint(["esito_id"], ['routine_esito.id'], name=op.f("fk_routine_esito_preda_esito_id_routine_esito"), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(["rarita_id"], ['rarita.voce_id'], name=op.f("fk_routine_esito_preda_rarita_id_rarita")),
            sa.ForeignKeyConstraint(["specie_id"], ['creatura.voce_id'], name=op.f("fk_routine_esito_preda_specie_id_creatura")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_routine_esito_preda")),
            sqlite_autoincrement=True)
        op.create_index(op.f("ix_routine_esito_preda_esito_id"), "routine_esito_preda", ["esito_id"], unique=False)
        op.create_index(op.f("ix_routine_esito_preda_specie_id"), "routine_esito_preda", ["specie_id"], unique=False)
    if not _ha(conn, "creatura", "fugge_sotto_pct"):
        with op.batch_alter_table("creatura", schema=None) as b:
            b.add_column(sa.Column("fugge_sotto_pct", sa.Integer(), nullable=True))
            b.create_check_constraint(b.f(CK_FUGGE), "fugge_sotto_pct IS NULL OR (fugge_sotto_pct >= 1 AND fugge_sotto_pct <= 99)")
    if not _ha(conn, "creatura_istanza", "rarita_id"):
        with _Ricostruita(conn, "creatura_istanza") as b:
            b.add_column(sa.Column("rarita_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_creatura_istanza_rarita_id_rarita"), "rarita", ["rarita_id"], ["voce_id"])
    if not _ha(conn, "routine_esito", "scontro_id"):
        with _Ricostruita(conn, "routine_esito") as b:
            b.add_column(sa.Column("scontro_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_routine_esito_scontro_id_scontri"), "scontri", ["scontro_id"], ["id"], ondelete="SET NULL")
            b.create_index(b.f("ix_routine_esito_scontro_id"), ["scontro_id"], unique=False)
    if not _ha(conn, "routine_passo", "terreno_id"):
        _senza_prede(conn, "livello")
        with _Ricostruita(conn, "routine_passo") as b:
            b.drop_constraint(b.f(CK_PREDA), type_="check")
            b.drop_constraint(b.f(CK_LIVELLO), type_="check")
            b.drop_column("livello")
            b.add_column(sa.Column("terreno_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_routine_passo_terreno_id_terreno_caccia"), "terreno_caccia", ["terreno_id"], ["id"])
            b.create_index(b.f("ix_routine_passo_terreno_id"), ["terreno_id"], unique=False)
            b.create_check_constraint(b.f(CK_PREDA), "(specie_id IS NULL) = (terreno_id IS NULL)")
    for t, (colonne, quante, se_sparisce) in CHI_SA.items():
        if not _ha(conn, t, "di_terreno_id"):
            with _Ricostruita(conn, t) as b:
                b.add_column(sa.Column("di_terreno_id", sa.Integer(), nullable=True))
                b.create_foreign_key(b.f(f"fk_{t}_di_terreno_id_terreno_caccia"), "terreno_caccia", ["di_terreno_id"], ["id"],
                                     ondelete=se_sparisce)
                b.create_index(b.f(f"ix_{t}_di_terreno_id"), ["di_terreno_id"], unique=False)
                _dato(b, t, (*colonne, "di_terreno_id"), quante)


def downgrade() -> None:
    conn = op.get_bind()
    for t, (colonne, quante, _) in CHI_SA.items():
        if _ha(conn, t, "di_terreno_id"):
            tab = sa.table(t, sa.column("di_terreno_id"))
            conn.execute(sa.delete(tab).where(tab.c.di_terreno_id.is_not(None)))
            with _Ricostruita(conn, t) as b:
                _dato(b, t, colonne, quante)
                b.drop_index(b.f(f"ix_{t}_di_terreno_id"))
                b.drop_constraint(b.f(f"fk_{t}_di_terreno_id_terreno_caccia"), type_="foreignkey")
                b.drop_column("di_terreno_id")
    if _ha(conn, "routine_passo", "terreno_id"):
        _senza_prede(conn, "terreno_id")
        with _Ricostruita(conn, "routine_passo") as b:
            b.drop_constraint(b.f(CK_PREDA), type_="check")
            b.drop_index(b.f("ix_routine_passo_terreno_id"))
            b.drop_constraint(b.f("fk_routine_passo_terreno_id_terreno_caccia"), type_="foreignkey")
            b.drop_column("terreno_id")
            b.add_column(sa.Column("livello", sa.Integer(), nullable=True))
            b.create_check_constraint(b.f(CK_PREDA), "(specie_id IS NULL) = (livello IS NULL)")
            b.create_check_constraint(b.f(CK_LIVELLO), "livello IS NULL OR livello >= 1")
    if _ha(conn, "routine_esito", "scontro_id"):
        with _Ricostruita(conn, "routine_esito") as b:
            b.drop_index(b.f("ix_routine_esito_scontro_id"))
            b.drop_constraint(b.f("fk_routine_esito_scontro_id_scontri"), type_="foreignkey")
            b.drop_column("scontro_id")
    if _ha(conn, "creatura_istanza", "rarita_id"):
        with _Ricostruita(conn, "creatura_istanza") as b:
            b.drop_constraint(b.f("fk_creatura_istanza_rarita_id_rarita"), type_="foreignkey")
            b.drop_column("rarita_id")
    if _ha(conn, "creatura", "fugge_sotto_pct"):
        with op.batch_alter_table("creatura", schema=None) as b:
            b.drop_constraint(b.f(CK_FUGGE), type_="check")
            b.drop_column("fugge_sotto_pct")
    for t in NUOVE:
        if t in sa.inspect(conn).get_table_names():
            op.drop_table(t)
