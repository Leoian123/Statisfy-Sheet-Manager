"""La Cura Minore cura chiunque: chi la lancia, un alleato o un nemico (D492; partita di prova del 5 dicembre, risposta
dell'autore del 7 dicembre).

Revisione 0112 (precedente: 0111).
- **Il miracolo «Cura Minore»** nato con la revisione 0100: il bersaglio dei suoi effetti passa da `alleato` a
  `qualsiasi` e la descrizione dice a chi arriva. Solo se è ancora come la 0100 l'ha scritto: un bersaglio o una
  descrizione che il Master ha già cambiato non si toccano.

Idempotente: ogni passo solo se serve. Tornando indietro (`downgrade`): i valori della 0100, solo se sono ancora quelli
di questa revisione.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import copy

from alembic import op
import sqlalchemy as sa


revision = '0112'
down_revision = '0111'
branch_labels = None
depends_on = None

NOME = "Cura Minore"
PRIMA = ("alleato", "Il dio chiude le ferite minori di un alleato: 40–60 HP.")
DOPO = ("qualsiasi", "Il dio chiude le ferite minori di chiunque: chi la lancia, un alleato o un nemico. 40–60 HP.")

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome", sa.String), sa.Column("descrizione", sa.Text))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON))


def _passa(conn, da: tuple[str, str], a: tuple[str, str]) -> int:
    """Porta la Cura Minore da `da` (lato, descrizione) ad `a`, pezzo per pezzo e solo dove vale ancora `da`."""
    if not {"voce", "abilita"} <= set(sa.inspect(conn).get_table_names()):
        return 0
    righe = conn.execute(sa.select(voce.c.id, voce.c.descrizione, abilita.c.mech)
                         .join(abilita, abilita.c.voce_id == voce.c.id)
                         .where(voce.c.tipo == "abilita", voce.c.nome == NOME, abilita.c.sottotipo == "miracolo")).all()
    n = 0
    for vid, descrizione, mech in righe:
        if descrizione == da[1]:
            conn.execute(sa.update(voce).where(voce.c.id == vid).values(descrizione=a[1]))
            n += 1
        if isinstance(mech, dict) and mech.get("effetti"):
            nuova = copy.deepcopy(mech)
            cambiata = False
            for e in nuova["effetti"]:
                b = e.get("bersaglio") if isinstance(e, dict) else None
                if isinstance(b, dict) and b.get("lato") == da[0]:
                    b["lato"] = a[0]
                    cambiata = True
            if cambiata:
                conn.execute(sa.update(abilita).where(abilita.c.voce_id == vid).values(mech=nuova))
                n += 1
    return n


def upgrade() -> None:
    _passa(op.get_bind(), PRIMA, DOPO)


def downgrade() -> None:
    _passa(op.get_bind(), DOPO, PRIMA)
