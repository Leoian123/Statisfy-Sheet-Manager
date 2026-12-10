"""L'ora del mondo nelle novità e nei tiri (D504; tavolo simulato del 7 dicembre, risposta dell'8 dicembre: «Novità e
registri mostrano l'ora del mondo; l'ora vera compare al passaggio del mouse»).

Revisione 0120 (precedente: 0119).
- `novita.ora_gioco` (nuova, facoltativa): l'ora del mondo (il presente del PG, D468) a cui la novità è arrivata.
- `rolls.ora_gioco` (nuova, facoltativa): l'ora del mondo del tiro (il presente del PG; per il Master l'orologio).
Nessuna conversione: le righe di prima restano senza, e lo schermo mostra per loro l'ora vera, come prima.

Idempotente: ogni colonna solo se manca. All'indietro le due colonne si tolgono (le tabelle si ricostruiscono tenendo
il contatore degli id, come la 0117).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0120'
down_revision = '0119'
branch_labels = None
depends_on = None

# la tabella e se tiene il contatore degli id (AUTOINCREMENT)
TABELLE = (("novita", True), ("rolls", False))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0120", percorso)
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
    for t, _auto in TABELLE:
        if t in tab and "ora_gioco" not in _colonne(conn, t):
            op.add_column(t, sa.Column("ora_gioco", sa.Integer(), nullable=True))


def downgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    for t, auto in TABELLE:
        if t in tab and "ora_gioco" in _colonne(conn, t):
            with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, t, autoincrement=auto) as b:
                b.drop_column("ora_gioco")
