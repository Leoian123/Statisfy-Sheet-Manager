"""Il regno come dato della visione (D489, risposte dell'autore del 7 dicembre dopo la revisione 0113): un regno
nascosto resta «????» per chi non ne conosce l'esistenza, anche fuori dalla creazione; conoscerlo è la visione.

Revisione 0114 (precedente: 0113).
- **Espandi** `visione`: il dato può essere anche un regno in sé (`di_regno_id`, FK verso `regno.voce_id`: sparito il
  regno, spariscono le sue visioni); il CHECK `dato` conta i diciassette.
Nessuna conversione: prima di questa revisione nessuna riga parlava di un regno in sé.

Idempotente: con la colonna già presente non fa nulla. All'indietro le visioni sui regni si tolgono (il programma di
prima non le conosce), poi la colonna e il CHECK tornano come nella 0087.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0114'
down_revision = '0113'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAB = "visione"
COL = "di_regno_id"
DATO_PRIMA = ("(di_pg_id IS NOT NULL) + (di_npc_id IS NOT NULL) + (di_creatura_id IS NOT NULL) "
              "+ (di_status_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) "
              "+ (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) "
              "+ (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) "
              "+ (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) "
              "+ (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) = 1")
DATO = DATO_PRIMA[:-4] + f" + ({COL} IS NOT NULL) = 1"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0114", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or COL in _colonne(conn, TAB):
        return
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TAB) as b:
        b.add_column(sa.Column(COL, sa.Integer(), nullable=True))
        b.create_foreign_key(b.f(f"fk_visione_{COL}_regno"), "regno", [COL], ["voce_id"], ondelete="CASCADE")
        b.drop_constraint(b.f("ck_visione_dato"), type_="check")
        b.create_check_constraint(b.f("ck_visione_dato"), DATO)
    op.create_index(op.f(f"ix_visione_{COL}"), TAB, [COL], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table(TAB) or COL not in _colonne(conn, TAB):
        return
    v = sa.Table(TAB, sa.MetaData(), autoload_with=conn)
    tolte = conn.execute(sa.delete(v).where(v.c[COL].is_not(None))).rowcount
    if tolte:
        log.warning("D489 (0114): %s visioni sui regni tolte (il programma di prima non le conosce).", tolte)
    op.drop_index(op.f(f"ix_visione_{COL}"), table_name=TAB)
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TAB) as b:
        b.drop_constraint(b.f("ck_visione_dato"), type_="check")
        b.drop_constraint(b.f(f"fk_visione_{COL}_regno"), type_="foreignkey")
        b.drop_column(COL)
        b.create_check_constraint(b.f("ck_visione_dato"), DATO_PRIMA)
