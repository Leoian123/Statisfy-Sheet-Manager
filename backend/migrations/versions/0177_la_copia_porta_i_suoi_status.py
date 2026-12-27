"""La copia di un oggetto porta i suoi status come ogni portatore (D661, D715).

Revisione 0177 (precedente: 0176).
- `portatore.tipo` ammette «copia»; `oggetto_istanza.suo_portatore_id` è la riga di una copia, dal primo status che ha avuto.
- `status_istanza.occulta`: di uno status nascosto su una copia, la Lettura che basta per accorgersene.
- Gli status di `oggetto_istanza_status` diventano istanze come le altre, e la tabella se ne va.

Idempotente: ciò che c'è già non si tocca. All'indietro gli status delle copie tornano nella loro tabella, senza accumuli né
intensità (lo stesso status due volte sulla stessa copia resta doppio).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0177'
down_revision = '0176'
branch_labels = None
depends_on = None

md = sa.MetaData()
I = lambda n, **k: sa.Column(n, sa.Integer, **k)  # noqa: E731, E741
portatore = sa.Table("portatore", md, I("id", primary_key=True), sa.Column("tipo", sa.String))
copia = sa.Table("oggetto_istanza", md, I("id", primary_key=True), I("suo_portatore_id"))
istanza = sa.Table("status_istanza", md, I("id", primary_key=True), I("status_id"), I("portatore_id"), I("durata_s"),
                   I("stack"), sa.Column("valore", sa.Float), I("origine_voce_id"), I("applicata_da"),
                   sa.Column("applicata_at", sa.DateTime), sa.Column("visibile_al_giocatore", sa.Boolean), I("scatto_s"),
                   sa.Column("veicolo", sa.String), I("usata_da_portatore_id"), sa.Column("finche_origine", sa.Boolean), I("occulta"))
vecchia = sa.Table("oggetto_istanza_status", md, I("id", primary_key=True), I("copia_id"), I("status_id"), I("durata_s"),
                   I("occulta"), I("messo_da_id"), I("origine_abilita_id"), I("applicata_da"),
                   sa.Column("applicata_at", sa.DateTime))
abilita = sa.Table("abilita", md, I("voce_id", primary_key=True))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
VECCHIA = "oggetto_istanza_status"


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


def _tipi(conn, tipi: str, *, togli: bool) -> None:
    """Riscrive l'elenco chiuso dei tipi di `portatore`."""
    if togli == any("copia" in c["sqltext"] for c in sa.inspect(conn).get_check_constraints("portatore")):
        with _Ricostruita(conn, "portatore") as b:
            b.drop_constraint(b.f("ck_portatore_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_portatore_tipo"), f"tipo IN ({tipi})")


def upgrade() -> None:
    conn = op.get_bind()
    _tipi(conn, "'pg', 'npc', 'creatura', 'copia'", togli=False)
    if not _ha(conn, "oggetto_istanza", "suo_portatore_id"):
        with _Ricostruita(conn, "oggetto_istanza") as b:
            b.add_column(sa.Column("suo_portatore_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_oggetto_istanza_suo_portatore_id_portatore"), "portatore", ["suo_portatore_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_unique_constraint(b.f("uq_oggetto_istanza_suo_portatore_id"), ["suo_portatore_id"])
    if not _ha(conn, "status_istanza", "occulta"):
        with _Ricostruita(conn, "status_istanza") as b:
            b.add_column(sa.Column("occulta", sa.Integer(), nullable=True))
            b.create_check_constraint(b.f("ck_status_istanza_occulta"), "occulta IS NULL OR occulta >= 1")
    if VECCHIA not in sa.inspect(conn).get_table_names():
        return
    for r in conn.execute(sa.select(vecchia).order_by(vecchia.c.id)).all():
        pid = conn.scalar(sa.select(copia.c.suo_portatore_id).where(copia.c.id == r.copia_id))
        if pid is None:
            pid = conn.execute(sa.insert(portatore).values(tipo="copia")).inserted_primary_key[0]
            conn.execute(sa.update(copia).where(copia.c.id == r.copia_id).values(suo_portatore_id=pid))
        conn.execute(sa.insert(istanza).values(
            status_id=r.status_id, portatore_id=pid, durata_s=r.durata_s, stack=1, valore=0, scatto_s=0, finche_origine=False,
            origine_voce_id=r.origine_abilita_id, applicata_da=r.applicata_da, applicata_at=r.applicata_at,
            veicolo="abilita" if r.origine_abilita_id is not None else "mano", usata_da_portatore_id=r.messo_da_id,
            visibile_al_giocatore=r.occulta == 0, occulta=r.occulta or None))
    op.drop_table(VECCHIA)


def downgrade() -> None:
    conn = op.get_bind()
    if VECCHIA not in sa.inspect(conn).get_table_names():
        op.create_table(VECCHIA,
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('copia_id', sa.Integer(), nullable=False),
            sa.Column('status_id', sa.Integer(), nullable=False),
            sa.Column('durata_s', sa.Integer(), nullable=True),
            sa.Column('occulta', sa.Integer(), nullable=True),
            sa.Column('messo_da_id', sa.Integer(), nullable=True),
            sa.Column('origine_abilita_id', sa.Integer(), nullable=True),
            sa.Column('applicata_da', sa.Integer(), nullable=True),
            sa.Column('applicata_at', sa.DateTime(), nullable=True),
            sa.CheckConstraint('durata_s IS NULL OR durata_s >= 1', name=op.f('ck_oggetto_istanza_status_durata')),
            sa.CheckConstraint('occulta IS NULL OR occulta >= 0', name=op.f('ck_oggetto_istanza_status_occulta')),
            sa.ForeignKeyConstraint(['applicata_da'], ['users.id'], name=op.f('fk_oggetto_istanza_status_applicata_da_users'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['copia_id'], ['oggetto_istanza.id'], name=op.f('fk_oggetto_istanza_status_copia_id_oggetto_istanza'), ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['messo_da_id'], ['portatore.id'], name=op.f('fk_oggetto_istanza_status_messo_da_id_portatore'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['origine_abilita_id'], ['abilita.voce_id'], name=op.f('fk_oggetto_istanza_status_origine_abilita_id_abilita')),
            sa.ForeignKeyConstraint(['status_id'], ['status.voce_id'], name=op.f('fk_oggetto_istanza_status_status_id_status')),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_oggetto_istanza_status')),
            sqlite_autoincrement=True)
        for c in ("copia_id", "status_id", "messo_da_id"):
            op.create_index(op.f(f"ix_{VECCHIA}_{c}"), VECCHIA, [c], unique=False)
    if _ha(conn, "oggetto_istanza", "suo_portatore_id"):
        delle_abilita = set(conn.scalars(sa.select(abilita.c.voce_id)))
        for r in conn.execute(sa.select(istanza, copia.c.id.label("copia_id")).join(
                copia, copia.c.suo_portatore_id == istanza.c.portatore_id).order_by(istanza.c.id)).all():
            conn.execute(sa.insert(vecchia).values(
                copia_id=r.copia_id, status_id=r.status_id, durata_s=r.durata_s, applicata_da=r.applicata_da,
                occulta=0 if r.visibile_al_giocatore else r.occulta, messo_da_id=r.usata_da_portatore_id,
                origine_abilita_id=r.origine_voce_id if r.origine_voce_id in delle_abilita else None, applicata_at=r.applicata_at))
        delle_copie = sa.select(portatore.c.id).where(portatore.c.tipo == "copia")
        conn.execute(sa.delete(istanza).where(istanza.c.portatore_id.in_(delle_copie)))
        with _Ricostruita(conn, "oggetto_istanza") as b:
            b.drop_constraint(b.f("uq_oggetto_istanza_suo_portatore_id"), type_="unique")
            b.drop_constraint(b.f("fk_oggetto_istanza_suo_portatore_id_portatore"), type_="foreignkey")
            b.drop_column("suo_portatore_id")
        conn.execute(sa.delete(portatore).where(portatore.c.tipo == "copia"))
    if _ha(conn, "status_istanza", "occulta"):
        with _Ricostruita(conn, "status_istanza") as b:
            b.drop_constraint(b.f("ck_status_istanza_occulta"), type_="check")
            b.drop_column("occulta")
    _tipi(conn, "'pg', 'npc', 'creatura'", togli=True)
