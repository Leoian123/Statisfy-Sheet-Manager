"""Materiali che reagiscono, passano un effetto, luoghi che producono, ciò che si sa di un materiale in un'offerta (D724).

Revisione 0183 (precedente: 0182).
- **Espandi** `materiale_riga`: il «solo se» (`con_materiale_id`, `abilita_minimo`) e il valore `effetto` di `cosa`, con `abilita_id`.
- **Crea** `conoscenza_riga` (le righe che non si leggono con le altre), `opera_passa` (che cosa un'opera passa a chi l'uso
  raggiunge), `possedimento_mercato` (ciò che un singolo luogo produce o cerca).
- **Espandi** `offerta_dono`: `sapere`, cioè si offre ciò che si sa del materiale e non il materiale.
Nessuna conversione: le righe che ci sono non hanno un «solo se».

Idempotente: ciò che c'è già non si tocca. All'indietro le righe con un «solo se» o con un effetto e i doni di sapere si tolgono:
senza le colonne nuove direbbero un'altra cosa.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0183'
down_revision = '0182'
branch_labels = None
depends_on = None

md = sa.MetaData()
materiale_riga = sa.Table("materiale_riga", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("cosa", sa.String),
                          sa.Column("con_materiale_id", sa.Integer), sa.Column("abilita_minimo", sa.Integer))
offerta_dono = sa.Table("offerta_dono", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("sapere", sa.Boolean))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))

RIGA, DONO, SA, PASSA, LUOGO = "materiale_riga", "offerta_dono", "conoscenza_riga", "opera_passa", "possedimento_mercato"
COSE = ('danno', 'durabilita', 'requisito', 'statistica', 'valore', 'valore_percento')
CK = (("abilita", "(cosa = 'effetto') = (abilita_id IS NOT NULL)"), ("grado", "cosa <> 'effetto' OR valore >= 1"),
      ("abilita_minimo", "abilita_minimo IS NULL OR abilita_minimo >= 1"),
      ("con_materiale", "con_materiale_id IS NULL OR con_materiale_id <> oggetto_id"))
CHIAVI = (("abilita_id", "abilita", None), ("con_materiale_id", "oggetto", "CASCADE"))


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


def _in(valori) -> str:
    return ", ".join(repr(v) for v in valori)


def _controllo(tabella: str, nome: str) -> str:
    return next((c["sqltext"] for c in sa.inspect(op.get_bind()).get_check_constraints(tabella) if c["name"] == nome), "")


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _cose(b, valori) -> None:
    b.drop_constraint(b.f(f"ck_{RIGA}_cosa"), type_="check")
    b.create_check_constraint(b.f(f"ck_{RIGA}_cosa"), f"cosa IN ({_in(valori)})")


def _fk(tabella: str, colonna: str, verso: str, chiave: str = "voce_id", **kw):
    return sa.ForeignKeyConstraint([colonna], [f"{verso}.{chiave}"], name=op.f(f"fk_{tabella}_{colonna}_{verso}"), **kw)


def upgrade() -> None:
    conn = op.get_bind()
    if "con_materiale_id" not in _colonne(conn, RIGA):
        with _Ricostruita(conn, RIGA) as b:
            _cose(b, (*COSE, "effetto"))
            for c in ("abilita_id", "con_materiale_id", "abilita_minimo"):
                b.add_column(sa.Column(c, sa.Integer(), nullable=True))
            for c, verso, via in CHIAVI:
                b.create_foreign_key(b.f(f"fk_{RIGA}_{c}_{verso}"), verso, [c], ["voce_id"], ondelete=via)
                b.create_index(b.f(f"ix_{RIGA}_{c}"), [c], unique=False)
            for nome, regola in CK:
                b.create_check_constraint(b.f(f"ck_{RIGA}_{nome}"), regola)
    if "sapere" not in _colonne(conn, DONO):
        op.add_column(DONO, sa.Column("sapere", sa.Boolean(), server_default="0", nullable=False))
    ci_sono = set(sa.inspect(conn).get_table_names())
    if SA not in ci_sono:
        op.create_table(
            SA, sa.Column("conoscenza_id", sa.Integer(), nullable=False), sa.Column("riga_id", sa.Integer(), nullable=False),
            _fk(SA, "conoscenza_id", "conoscenza", "id", ondelete="CASCADE"),
            _fk(SA, "riga_id", RIGA, "id", ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("conoscenza_id", "riga_id", name=op.f(f"pk_{SA}")))
        op.create_index(op.f(f"ix_{SA}_riga_id"), SA, ["riga_id"], unique=False)
    if PASSA not in ci_sono:
        op.create_table(
            PASSA, sa.Column("oggetto_id", sa.Integer(), nullable=False), sa.Column("abilita_id", sa.Integer(), nullable=False),
            sa.Column("grado", sa.Integer(), nullable=False),
            sa.CheckConstraint("grado >= 1", name=op.f(f"ck_{PASSA}_grado")),
            _fk(PASSA, "oggetto_id", "oggetto", ondelete="CASCADE"), _fk(PASSA, "abilita_id", "abilita"),
            sa.PrimaryKeyConstraint("oggetto_id", "abilita_id", name=op.f(f"pk_{PASSA}")))
        op.create_index(op.f(f"ix_{PASSA}_abilita_id"), PASSA, ["abilita_id"], unique=False)
    if LUOGO not in ci_sono:
        op.create_table(
            LUOGO, sa.Column("id", sa.Integer(), nullable=False), sa.Column("possedimento_id", sa.Integer(), nullable=False),
            sa.Column("verso", sa.String(length=10), nullable=False), sa.Column("oggetto_id", sa.Integer(), nullable=True),
            sa.Column("categoria_id", sa.Integer(), nullable=True),
            sa.Column("nota", sa.String(length=300), server_default="", nullable=False),
            sa.CheckConstraint("verso IN ('produce', 'cerca')", name=op.f(f"ck_{LUOGO}_verso")),
            sa.CheckConstraint("(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1", name=op.f(f"ck_{LUOGO}_voce")),
            _fk(LUOGO, "possedimento_id", "possedimento", "id", ondelete="CASCADE"), _fk(LUOGO, "oggetto_id", "oggetto"),
            _fk(LUOGO, "categoria_id", "categoria_oggetto"),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{LUOGO}")),
            *(sa.UniqueConstraint("possedimento_id", "verso", c, name=op.f(f"uq_{LUOGO}_possedimento_id_verso_{c}"))
              for c in ("oggetto_id", "categoria_id")),
            sqlite_autoincrement=True)
        op.create_index(op.f(f"ix_{LUOGO}_possedimento_id"), LUOGO, ["possedimento_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    ci_sono = set(sa.inspect(conn).get_table_names())
    for t in (LUOGO, PASSA, SA):
        if t in ci_sono:
            op.drop_table(t)
    if "sapere" in _colonne(conn, DONO):
        conn.execute(sa.delete(offerta_dono).where(offerta_dono.c.sapere.is_(True)))
        with _Ricostruita(conn, DONO) as b:
            b.drop_column("sapere")
    if "con_materiale_id" in _colonne(conn, RIGA):
        conn.execute(sa.delete(materiale_riga).where(sa.or_(
            materiale_riga.c.cosa == "effetto", materiale_riga.c.con_materiale_id.is_not(None),
            materiale_riga.c.abilita_minimo.is_not(None))))
        with _Ricostruita(conn, RIGA) as b:
            for nome, _ in CK:
                b.drop_constraint(b.f(f"ck_{RIGA}_{nome}"), type_="check")
            for c, verso, _ in CHIAVI:
                b.drop_index(b.f(f"ix_{RIGA}_{c}"))
                b.drop_constraint(b.f(f"fk_{RIGA}_{c}_{verso}"), type_="foreignkey")
            for c in ("abilita_id", "con_materiale_id", "abilita_minimo"):
                b.drop_column(c)
            _cose(b, COSE)
