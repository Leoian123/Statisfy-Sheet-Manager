"""Il nome del mondo della campagna (D516; tavolo simulato del 7 dicembre, D504 «Lasciato»: «Aethermoor» non era un
dato, esisteva solo dentro il nome del calendario principale).

Revisione 0128 (precedente: 0127).
- `campaigns.mondo` (nuova, facoltativa): il nome del mondo in cui la campagna si gioca. Vuoto = non definito.
- Le campagne esistenti ricevono «Aethermoor», come la campagna di esempio del seed (D407: il seme e la migrazione dei
  DB sono lo stesso). Il Master lo cambia da Amministrazione › Campagna.

Idempotente: la colonna solo se manca, il valore solo dove è vuoto. All'indietro la colonna si toglie (la tabella si
ricostruisce, come la 0120).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0128'
down_revision = '0127'
branch_labels = None
depends_on = None

MONDO = "Aethermoor"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0128", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if "campaigns" not in sa.inspect(conn).get_table_names():
        return
    if "mondo" not in _colonne(conn, "campaigns"):
        op.add_column("campaigns", sa.Column("mondo", sa.String(length=120), nullable=True))
    campaigns = sa.table("campaigns", sa.column("mondo", sa.String))
    conn.execute(campaigns.update().where(campaigns.c.mondo.is_(None)).values(mondo=MONDO))


def downgrade() -> None:
    conn = op.get_bind()
    if "campaigns" in sa.inspect(conn).get_table_names() and "mondo" in _colonne(conn, "campaigns"):
        with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, "campaigns", autoincrement=False) as b:
            b.drop_column("mondo")
