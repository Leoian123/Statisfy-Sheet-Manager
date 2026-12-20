"""I luoghi a gradi (D595) e sapere che qualcosa c'è (D596).

Revisione 0148 (precedente: 0147).
- **`visione`** e **`ricordo`**: `di_possedimento_id`, un luogo. Il `campo` ammette anche le sue parti («dove»,
  «governo», «numeri»).
- D596 non cambia le tabelle: il grado 1 c'era già.

Idempotente: una tabella che ha già la colonna non si tocca. All'indietro i permessi e i ricordi sui luoghi si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0148'
down_revision = '0147'
branch_labels = None
depends_on = None

CAMPI = ("", "vita", "risorse", "statistiche", "livello", "difese", "status", "abilita", "legame")
LUOGO = ("dove", "governo", "numeri")
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))
_COMUNI = ("di_legame_id", "di_segreto_id", "di_missione_id", "di_obiettivo_id", "di_finale_id", "di_relazione_id",
           "di_innesco_id", "di_seggio_id", "di_vassallaggio_id", "di_evento_id", "di_reputazione_evento_id",
           "di_posizione_id", "di_regno_id", "di_parte_id")
# {tabella: (le colonne «di che cosa è», quante ne vuole il CHECK, che cosa succede se il luogo si elimina)}
TABELLE = {
    "visione": (("di_portatore_id", "di_status_id", *_COMUNI, "di_alias_id", "di_identita_id"), "= 1", "CASCADE"),
    "ricordo": (("di_portatore_id", *_COMUNI), "<= 1", "SET NULL"),
}


def _in(colonna: str, valori) -> str:
    return f"{colonna} IN ({', '.join(repr(v) for v in valori)})"


def _dato(colonne, quante: str) -> str:
    return " + ".join(f"({c} IS NOT NULL)" for c in colonne) + f" {quante}"


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0147."""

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


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    for tabella, (colonne, quante, via) in TABELLE.items():
        if "di_possedimento_id" in _colonne(conn, tabella):
            continue
        with _Ricostruita(conn, tabella) as b:
            b.add_column(sa.Column("di_possedimento_id", sa.Integer(), nullable=True))
            b.create_index(b.f(f"ix_{tabella}_di_possedimento_id"), ["di_possedimento_id"], unique=False)
            b.create_foreign_key(b.f(f"fk_{tabella}_di_possedimento_id_possedimento"), "possedimento",
                                 ["di_possedimento_id"], ["id"], ondelete=via)
            for nome, regola in (("dato", _dato((*colonne, "di_possedimento_id"), quante)),
                                 ("campo", _in("campo", (*CAMPI, *LUOGO)))):
                b.drop_constraint(b.f(f"ck_{tabella}_{nome}"), type_="check")
                b.create_check_constraint(b.f(f"ck_{tabella}_{nome}"), regola)


def downgrade() -> None:
    conn = op.get_bind()
    for tabella, (colonne, quante, _via) in TABELLE.items():
        if "di_possedimento_id" not in _colonne(conn, tabella):
            continue
        t = sa.table(tabella, sa.column("di_possedimento_id", sa.Integer), sa.column("campo", sa.String))
        conn.execute(t.delete().where(sa.or_(t.c.di_possedimento_id.is_not(None), t.c.campo.in_(LUOGO))))
        with _Ricostruita(conn, tabella) as b:
            for nome, regola in (("dato", _dato(colonne, quante)), ("campo", _in("campo", CAMPI))):
                b.drop_constraint(b.f(f"ck_{tabella}_{nome}"), type_="check")
                b.create_check_constraint(b.f(f"ck_{tabella}_{nome}"), regola)
            b.drop_constraint(b.f(f"fk_{tabella}_di_possedimento_id_possedimento"), type_="foreignkey")
            b.drop_index(b.f(f"ix_{tabella}_di_possedimento_id"))
            b.drop_column("di_possedimento_id")
