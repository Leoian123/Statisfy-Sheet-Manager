"""Il testo dell'oggetto a parti (D507, risposte dell'autore dell'8 dicembre al tavolo simulato del 7 dicembre).

Revisione 0122 (precedente: 0121).
- **Nuova** `oggetto_parte`: le parti del testo di un oggetto del catalogo (`oggetto_id`, CASCADE: tolto l'oggetto,
  se ne vanno le sue parti), in ordine (`ordine` ≥ 1), con il testo, il modo (`aggiunge` o `sostituisce` il testo
  letto fin lì) e la condizione dell'abilità (`abilita_id` per id, `grado_min` ≥ 1, che c'è solo con l'abilità).
- **Espandi** `visione`: il dato può essere anche una parte (`di_parte_id`, FK verso `oggetto_parte.id`, CASCADE:
  tolta la parte, spariscono le sue rivelazioni); il CHECK `dato` conta i diciotto.
Nessuna conversione: prima di questa revisione un oggetto aveva solo la descrizione, che resta il testo che tutti
leggono. I testi dei DB esistenti non si toccano (la parola «Difesa» sparisce solo dal seme, D507).

Idempotente: la tabella solo se manca, la colonna solo se manca. All'indietro le visioni sulle parti si tolgono (il
programma di prima non le conosce), poi la colonna, il CHECK della 0114 e la tabella.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0122'
down_revision = '0121'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PARTE = "oggetto_parte"
TAB = "visione"
COL = "di_parte_id"
DATO_PRIMA = ("(di_pg_id IS NOT NULL) + (di_npc_id IS NOT NULL) + (di_creatura_id IS NOT NULL) "
              "+ (di_status_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) "
              "+ (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) "
              "+ (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) "
              "+ (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) "
              "+ (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) "
              "+ (di_regno_id IS NOT NULL) = 1")
DATO = DATO_PRIMA[:-4] + f" + ({COL} IS NOT NULL) = 1"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0122", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    tab = set(sa.inspect(conn).get_table_names())
    if not {"oggetto", "abilita"} <= tab:
        return
    if PARTE not in tab:
        op.create_table(
            PARTE,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("ordine", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("testo", sa.Text(), nullable=False, server_default=""),
            sa.Column("modo", sa.String(length=12), nullable=False, server_default="aggiunge"),
            sa.Column("abilita_id", sa.Integer(), nullable=True),
            sa.Column("grado_min", sa.Integer(), nullable=True),
            sa.CheckConstraint("ordine >= 1", name=op.f(f"ck_{PARTE}_ordine")),
            sa.CheckConstraint("modo IN ('aggiunge', 'sostituisce')", name=op.f(f"ck_{PARTE}_modo")),
            sa.CheckConstraint("grado_min IS NULL OR (abilita_id IS NOT NULL AND grado_min >= 1)",
                               name=op.f(f"ck_{PARTE}_grado_min")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f(f"fk_{PARTE}_oggetto_id_oggetto"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["abilita_id"], ["abilita.voce_id"], name=op.f(f"fk_{PARTE}_abilita_id_abilita")),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{PARTE}")),
            sqlite_autoincrement=True)
        op.create_index(op.f(f"ix_{PARTE}_oggetto_id"), PARTE, ["oggetto_id"], unique=False)
        op.create_index(op.f(f"ix_{PARTE}_abilita_id"), PARTE, ["abilita_id"], unique=False)
    if TAB in tab and COL not in _colonne(conn, TAB):
        with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TAB) as b:
            b.add_column(sa.Column(COL, sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_visione_{COL}_{PARTE}"), PARTE, [COL], ["id"], ondelete="CASCADE")
            b.drop_constraint(b.f("ck_visione_dato"), type_="check")
            b.create_check_constraint(b.f("ck_visione_dato"), DATO)
        op.create_index(op.f(f"ix_visione_{COL}"), TAB, [COL], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    tab = set(sa.inspect(conn).get_table_names())
    if TAB in tab and COL in _colonne(conn, TAB):
        v = sa.Table(TAB, sa.MetaData(), autoload_with=conn)
        tolte = conn.execute(sa.delete(v).where(v.c[COL].is_not(None))).rowcount
        if tolte:
            log.warning("D507 (0122): %s visioni sulle parti degli oggetti tolte (il programma di prima non le "
                        "conosce).", tolte)
        op.drop_index(op.f(f"ix_visione_{COL}"), table_name=TAB)
        with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TAB) as b:
            b.drop_constraint(b.f("ck_visione_dato"), type_="check")
            b.drop_constraint(b.f(f"fk_visione_{COL}_{PARTE}"), type_="foreignkey")
            b.drop_column(COL)
            b.create_check_constraint(b.f("ck_visione_dato"), DATO_PRIMA)
    if PARTE in tab:
        p = sa.Table(PARTE, sa.MetaData(), autoload_with=conn)
        tolte = conn.execute(sa.select(sa.func.count()).select_from(p)).scalar() or 0
        if tolte:
            log.warning("D507 (0122): %s parti del testo degli oggetti tolte.", tolte)
        op.drop_index(op.f(f"ix_{PARTE}_abilita_id"), table_name=PARTE)
        op.drop_index(op.f(f"ix_{PARTE}_oggetto_id"), table_name=PARTE)
        op.drop_table(PARTE)
