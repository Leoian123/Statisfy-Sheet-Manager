"""Le missioni dopo il tavolo (D509; tavolo simulato del 7 dicembre: l'EXP della missione scritta a mano tre volte,
la missione affidata da un PNG passata a voce, gli obiettivi rimasti aperti alla chiusura senza un destino).

Revisione 0123 (precedente: 0122).
- **Espandi** `missione_finale`: `exp_pct` (facoltativa), l'EXP che il finale dà a ogni PG che incassa, in % di un
  livello (15 = 15 punti della barra). Vuota = nessuna EXP.
- **Espandi** `ricompensa`: `partecipazione_id` (facoltativa), la partecipazione chiusa da cui viene l'EXP (le novità
  dicono «dalla missione …»). Tolta la partecipazione, la riga resta senza.
- **Nuova** `missione_offerta_png`: una missione offerta a un PG da parte di un PNG (lo stato «offerta a»): la
  missione, il PG, il PNG (con il nome di allora), una nota, lo stato (aperta, accettata, rifiutata, ritirata), l'ora
  vera e del mondo, la partecipazione nata.
Nessuna conversione: i finali di prima restano senza EXP, le righe di ricompensa di prima senza missione.

Idempotente: ogni passo solo se serve. All'indietro la tabella si toglie e le colonne si ricostruiscono via (le
tabelle tengono il contatore degli id, come la 0117).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0123'
down_revision = '0122'
branch_labels = None
depends_on = None

OFF = "missione_offerta_png"
STATI = ("aperta", "accettata", "rifiutata", "ritirata")


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0123", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _in(col: str, valori: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def upgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    ricostruita = _revisione("0107_blocco3_catalogo.py")._Ricostruita
    if "missione_finale" in tab and "exp_pct" not in _colonne(conn, "missione_finale"):
        with ricostruita(conn, "missione_finale", autoincrement=True) as b:
            b.add_column(sa.Column("exp_pct", sa.Float(), nullable=True))
            b.create_check_constraint(b.f("ck_missione_finale_exp_pct"), "exp_pct IS NULL OR exp_pct >= 0")
    if ({"ricompensa", "missione_partecipazione"} <= tab
            and "partecipazione_id" not in _colonne(conn, "ricompensa")):
        with ricostruita(conn, "ricompensa", autoincrement=True) as b:
            b.add_column(sa.Column("partecipazione_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_ricompensa_partecipazione_id_missione_partecipazione"),
                                 "missione_partecipazione", ["partecipazione_id"], ["id"], ondelete="SET NULL")
            b.create_index(b.f("ix_ricompensa_partecipazione_id"), ["partecipazione_id"], unique=False)
    tab = _tabelle(conn)
    if OFF not in tab and {"missione", "characters", "npcs", "missione_partecipazione"} <= tab:
        op.create_table(
            OFF,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("missione_id", sa.Integer(), nullable=False),
            sa.Column("a_pg_id", sa.Integer(), nullable=False),
            sa.Column("da_npc_id", sa.Integer(), nullable=True),
            sa.Column("da_nome", sa.String(length=120), nullable=False, server_default=""),
            sa.Column("nota", sa.String(length=300), nullable=False, server_default=""),
            sa.Column("stato", sa.String(length=10), nullable=False, server_default="aperta"),
            sa.Column("creata_at", sa.String(length=40), nullable=False, server_default=""),
            sa.Column("ora", sa.Integer(), nullable=True),
            sa.Column("decisa_at", sa.String(length=40), nullable=True),
            sa.Column("partecipazione_id", sa.Integer(), nullable=True),
            sa.CheckConstraint(_in("stato", STATI), name=op.f(f"ck_{OFF}_stato")),
            sa.ForeignKeyConstraint(["missione_id"], ["missione.id"], name=op.f(f"fk_{OFF}_missione_id_missione"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["a_pg_id"], ["characters.id"], name=op.f(f"fk_{OFF}_a_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["da_npc_id"], ["npcs.id"], name=op.f(f"fk_{OFF}_da_npc_id_npcs"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["partecipazione_id"], ["missione_partecipazione.id"],
                                    name=op.f(f"fk_{OFF}_partecipazione_id_missione_partecipazione"),
                                    ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{OFF}")),
            sqlite_autoincrement=True)
        for col in ("missione_id", "a_pg_id", "da_npc_id"):
            op.create_index(op.f(f"ix_{OFF}_{col}"), OFF, [col], unique=False)


def downgrade() -> None:
    conn = op.get_bind()
    tab = _tabelle(conn)
    if OFF in tab:
        op.drop_table(OFF)
    ricostruita = _revisione("0107_blocco3_catalogo.py")._Ricostruita
    if "ricompensa" in tab and "partecipazione_id" in _colonne(conn, "ricompensa"):
        with ricostruita(conn, "ricompensa", autoincrement=True) as b:
            b.drop_index(b.f("ix_ricompensa_partecipazione_id"))
            b.drop_constraint(b.f("fk_ricompensa_partecipazione_id_missione_partecipazione"), type_="foreignkey")
            b.drop_column("partecipazione_id")
    if "missione_finale" in tab and "exp_pct" in _colonne(conn, "missione_finale"):
        with ricostruita(conn, "missione_finale", autoincrement=True) as b:
            b.drop_constraint(b.f("ck_missione_finale_exp_pct"), type_="check")
            b.drop_column("exp_pct")
