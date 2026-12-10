"""Il tiro che mostra la sua matematica (D499; tavolo simulato del 7 dicembre: la soglia stava nella nota della
richiesta, l'esito lo calcolava il giocatore a mente, il Kit da Scasso e la Furtività della scheda non si allegavano).

Revisione 0117 (precedente: 0116).
- **Espandi** `roll_requests`: `soglia` (la soglia che il Master chiede) e `call` (la dichiarazione attesa, sopra o
  sotto); vuote = non dette.
- **Espandi** `rolls`: `soglia`, copiata dalla richiesta a cui il tiro risponde; vuota = tiro libero.
- **Nuova** `roll_oggetto`: un oggetto allegato a un tiro (la copia per id, la definizione con chiave verso `oggetto`),
  con il bonus e la nota.
- **Nuova** `roll_rettifica`: la rettifica del Master su un tiro (bonus o malus, soglia nuova, motivo).
Nessuna conversione: i tiri e le richieste di prima restano senza soglia («decide il Master»).

Idempotente: ogni passo solo se serve. All'indietro le due tabelle si tolgono e le colonne si ricostruiscono via.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0117'
down_revision = '0116'
branch_labels = None
depends_on = None

OGG = "roll_oggetto"
RET = "roll_rettifica"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0117", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    if "roll_requests" in tab:
        gia = _colonne(conn, "roll_requests")
        if "soglia" not in gia:
            op.add_column("roll_requests", sa.Column("soglia", sa.Integer(), nullable=True))
        if "call" not in gia:
            op.add_column("roll_requests", sa.Column("call", sa.String(length=10), nullable=True))
    if "rolls" in tab and "soglia" not in _colonne(conn, "rolls"):
        op.add_column("rolls", sa.Column("soglia", sa.Integer(), nullable=True))
    if OGG not in tab and {"rolls", "oggetto"} <= tab:
        op.create_table(
            OGG,
            sa.Column("roll_id", sa.Integer(), nullable=False),
            sa.Column("istanza_id", sa.Integer(), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("mod", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("testo", sa.String(length=200), nullable=False, server_default=""),
            sa.ForeignKeyConstraint(["roll_id"], ["rolls.id"], name=op.f(f"fk_{OGG}_roll_id_rolls"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f(f"fk_{OGG}_oggetto_id_oggetto")),
            sa.PrimaryKeyConstraint("roll_id", "istanza_id", name=op.f(f"pk_{OGG}")))
        op.create_index(op.f(f"ix_{OGG}_oggetto_id"), OGG, ["oggetto_id"], unique=False)
    if RET not in tab and {"rolls", "users"} <= tab:
        op.create_table(
            RET,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("roll_id", sa.Integer(), nullable=False),
            sa.Column("autore_id", sa.Integer(), nullable=True),
            sa.Column("mod", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("soglia", sa.Integer(), nullable=True),
            sa.Column("motivo", sa.String(length=200), nullable=False, server_default=""),
            sa.Column("at", sa.String(length=40), nullable=False, server_default=""),
            sa.ForeignKeyConstraint(["roll_id"], ["rolls.id"], name=op.f(f"fk_{RET}_roll_id_rolls"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["autore_id"], ["users.id"], name=op.f(f"fk_{RET}_autore_id_users"), ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{RET}")),
            sqlite_autoincrement=True)
        op.create_index(op.f(f"ix_{RET}_roll_id"), RET, ["roll_id"], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    for t in (RET, OGG):
        if t in tab:
            op.drop_table(t)
    for tabella, cols in (("roll_requests", ("soglia", "call")), ("rolls", ("soglia",))):
        if tabella not in tab:
            continue
        togliere = [c for c in cols if c in _colonne(conn, tabella)]
        if not togliere:
            continue
        with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, tabella, autoincrement=False) as b:
            for c in togliere:
                b.drop_column(c)
