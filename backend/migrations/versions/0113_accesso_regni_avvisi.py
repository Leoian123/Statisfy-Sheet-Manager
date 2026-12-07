"""L'accesso ai regni alla creazione con la carta del regno, e gli avvisi per le combinazioni poco adatte (D489, D490;
partita di prova del 5 dicembre, la mappa dei regni e l'avvertenza su Valheim; modelli approvati il 7 dicembre).

Revisione 0113 (precedente: 0112).
- **`regno` ha sette colonne nuove** (D489): `accesso` (`aperto`, il predefinito; `consigliato`; `chiuso`;
  `nascosto`: vincolo `ck_regno_accesso`), `motivo` (il perché di un regno chiuso, scritto dal Master) e la carta,
  gemella dell'aspetto delle classi (D486, revisione 0110): `stile` (due o tre parole), `atmosfera`, `adatto_a`,
  `colore` (#rrggbb) e `icona`. Vuote = non ancora scritte: nessun valore si inventa per i regni che ci sono, che
  restano tutti aperti.
- **Nuova** `avviso_combinazione` (D490): una classe e un regno per id (ciascuno dei due può mancare, «qualunque», ma
  non entrambi: `ck_avviso_combinazione_combinazione`) e il testo del Master. Eliminata la classe o il regno, i suoi
  avvisi spariscono (CASCADE).

Idempotente: ogni passo solo se serve. Tornando indietro (`downgrade`): la tabella degli avvisi si toglie, e con la
ricostruzione di `regno` le sette colonne e il vincolo (ciò che vi è scritto si perde).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0113'
down_revision = '0112'
branch_labels = None
depends_on = None

TAB = "avviso_combinazione"
ACCESSI = ("aperto", "consigliato", "chiuso", "nascosto")
# (colonna, lunghezza, valore di partenza)
COLONNE = (("accesso", 12, "aperto"), ("motivo", 200, ""), ("stile", 40, ""), ("atmosfera", 200, ""),
           ("adatto_a", 200, ""), ("colore", 7, ""), ("icona", 20, ""))
VINCOLO = "accesso IN (" + ", ".join(f"'{a}'" for a in ACCESSI) + ")"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0113", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ha_vincolo(conn) -> bool:
    return any(c["name"] == "ck_regno_accesso" for c in sa.inspect(conn).get_check_constraints("regno"))


def _regno_su(conn) -> None:
    gia = _colonne(conn, "regno")
    mancanti = [(c, n, d) for c, n, d in COLONNE if c not in gia]
    if not mancanti and _ha_vincolo(conn):
        return
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, "regno", autoincrement=False) as b:
        for c, n, d in mancanti:
            b.add_column(sa.Column(c, sa.String(length=n), nullable=False, server_default=d))
        if not _ha_vincolo(conn):
            b.create_check_constraint(b.f("ck_regno_accesso"), VINCOLO)


def _avvisi_su(conn) -> None:
    if TAB in _tabelle(conn) or not {"classe", "regno"} <= _tabelle(conn):
        return
    op.create_table(
        TAB,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("classe_id", sa.Integer(), nullable=True),
        sa.Column("regno_id", sa.Integer(), nullable=True),
        sa.Column("testo", sa.Text(), nullable=False),
        sa.CheckConstraint("classe_id IS NOT NULL OR regno_id IS NOT NULL", name=op.f(f"ck_{TAB}_combinazione")),
        sa.ForeignKeyConstraint(["classe_id"], ["classe.voce_id"], name=op.f(f"fk_{TAB}_classe_id_classe"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["regno_id"], ["regno.voce_id"], name=op.f(f"fk_{TAB}_regno_id_regno"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{TAB}")),
        sqlite_autoincrement=True)
    op.create_index(op.f(f"ix_{TAB}_classe_id"), TAB, ["classe_id"], unique=False)
    op.create_index(op.f(f"ix_{TAB}_regno_id"), TAB, ["regno_id"], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    if "regno" in _tabelle(conn):
        _regno_su(conn)
    _avvisi_su(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if TAB in _tabelle(conn):
        op.drop_table(TAB)
    if "regno" not in _tabelle(conn):
        return
    gia = _colonne(conn, "regno")
    togliere = [c for c, _, _ in COLONNE if c in gia]
    vincolo = _ha_vincolo(conn)
    if not togliere and not vincolo:
        return
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, "regno", autoincrement=False) as b:
        if vincolo:
            b.drop_constraint(b.f("ck_regno_accesso"), type_="check")
        for c in togliere:
            b.drop_column(c)
