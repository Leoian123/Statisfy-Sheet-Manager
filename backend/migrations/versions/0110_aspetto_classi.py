"""Come una classe si presenta a chi la sceglie creando un personaggio (D486; partita di prova del 5 dicembre, la
scelta della classe «A+»; 2026-12-05).

Revisione 0110 (precedente: 0109).
- **`classe` ha cinque colonne nuove** (D486): `ruolo` (due o tre parole, «Cura e supporto»), `atmosfera` (una frase),
  `adatto_a` (per chi è), `colore` (#rrggbb) e `icona` (una chiave del vocabolario delle icone che il programma
  disegna). Vuote = non ancora scritte. Dicono come la classe si mostra, non che cosa dà.
- **Le quattro classi di partenza** (Guerriero, Ladro, Chierico, Mago), se ci sono e hanno i campi vuoti, ricevono i
  valori del seme (gli stessi di `classi.ASPETTO_SEED`, contratto provato da un test). Quelle che il Master ha già
  scritto non si toccano.

Idempotente: ogni passo solo se serve. Tornando indietro (`downgrade`): le cinque colonne si tolgono (ciò che vi è
scritto si perde).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0110'
down_revision = '0109'
branch_labels = None
depends_on = None

COLONNE = (("ruolo", 40), ("atmosfera", 200), ("adatto_a", 200), ("colore", 7), ("icona", 20))

SEME = {
    "Guerriero": {"ruolo": "Prima linea", "atmosfera": "Non indietreggia davanti alle sfide.",
                  "adatto_a": "chi vuole stare davanti e reggere l'urto per tutti", "colore": "#9c3b32",
                  "icona": "scudo"},
    "Ladro": {"ruolo": "Danni furtivi", "atmosfera": "Colpisce duro quando nessuno lo nota.",
              "adatto_a": "chi preferisce l'agguato al duello", "colore": "#3f5a46", "icona": "pugnale"},
    "Chierico": {"ruolo": "Cura e supporto", "atmosfera": "Più è forte la luce, più sono lunghe le ombre.",
                 "adatto_a": "chi vuole restare in piedi e tenere in piedi gli altri", "colore": "#c99a2e",
                 "icona": "sole"},
    "Mago": {"ruolo": "Magia a distanza", "atmosfera": "La magia è complessa, anche per un cupcake.",
             "adatto_a": "chi vuole capire come funziona il mondo, prima di piegarlo", "colore": "#3d5fa8",
             "icona": "stella"},
}

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome", sa.String))
classe = sa.Table("classe", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                  *(sa.Column(c, sa.String) for c, _ in COLONNE))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0110", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def semina(conn) -> int:
    """I valori del seme alle classi di partenza che hanno i campi tutti vuoti. Ritorna quante ne ha scritte."""
    if not {"voce", "classe"} <= _tabelle(conn) or "icona" not in _colonne(conn, "classe"):
        return 0
    n = 0
    for nome, valori in SEME.items():
        righe = conn.execute(sa.select(classe).join(voce, voce.c.id == classe.c.voce_id)
                             .where(voce.c.tipo == "classe", voce.c.nome == nome)).mappings().all()
        for r in righe:
            if any(r[c] for c, _ in COLONNE):
                continue
            conn.execute(sa.update(classe).where(classe.c.voce_id == r["voce_id"]).values(**valori))
            n += 1
    return n


def upgrade() -> None:
    conn = op.get_bind()
    if "classe" not in _tabelle(conn):
        return
    gia = _colonne(conn, "classe")
    for c, n in COLONNE:
        if c not in gia:
            op.add_column("classe", sa.Column(c, sa.String(length=n), nullable=False, server_default=""))
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if "classe" not in _tabelle(conn):
        return
    gia = _colonne(conn, "classe")
    togliere = [c for c, _ in COLONNE if c in gia]
    if not togliere:
        return
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, "classe") as b:
        for c in togliere:
            b.drop_column(c)
