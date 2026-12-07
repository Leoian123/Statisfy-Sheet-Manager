"""Il luogo del PNG come entità (D496, proposta 1 del tavolo simulato del 7 dicembre): un PNG può stare in un
possedimento, per id; facoltativo (un viandante non ne ha).

Revisione 0115 (precedente: 0114).
- **Espandi** `npcs`: `possedimento_id`, FK verso `possedimento.id` (sparito il possedimento, il PNG resta senza
  luogo). Il testo `place` resta: è la zona da cui il generatore ha composto il PNG.
Nessuna conversione: il testo di oggi («valeria/alba-chiara», «Alba Chiara, Il Gallo Storto») non dice per id quale
possedimento; lo sceglie il Master.

Idempotente: con la colonna già presente non fa nulla. All'indietro la colonna si toglie.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0115'
down_revision = '0114'
branch_labels = None
depends_on = None

TAB = "npcs"
COL = "possedimento_id"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0115", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or COL in _colonne(conn, TAB):
        return
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TAB, autoincrement=False) as b:
        b.add_column(sa.Column(COL, sa.Integer(), nullable=True))
        b.create_foreign_key(b.f(f"fk_{TAB}_{COL}_possedimento"), "possedimento", [COL], ["id"], ondelete="SET NULL")
        b.create_index(b.f(f"ix_{TAB}_{COL}"), [COL])


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or COL not in _colonne(conn, TAB):
        return
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TAB, autoincrement=False) as b:
        b.drop_index(b.f(f"ix_{TAB}_{COL}"))
        b.drop_constraint(b.f(f"fk_{TAB}_{COL}_possedimento"), type_="foreignkey")
        b.drop_column(COL)
