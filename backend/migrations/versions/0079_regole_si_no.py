"""Una regola del Master può valere 0: le regole sì/no (regola `dadi_del_tavolo`).

Revisione 0079 (precedente: 0078).
- **`regola.valore >= 0`** al posto di `> 0`: la tabella `regola` si ricostruisce con il vincolo nuovo (le righe
  restano). Serve alle regole sì/no, che valgono 1 (sì) o 0 (no); la prima è `dadi_del_tavolo` (app/regole.py): se i
  giocatori possono dare i propri tiri. La sua riga la scrive il programma all'avvio (`regole.semina`), come ogni
  regola che manca: la revisione non la crea.

Idempotente: con il vincolo già nuovo non fa nulla.

All'indietro: le righe che valgono 0 (una regola sì/no messa a «no») si tolgono, poi il vincolo torna `> 0`.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0079'
down_revision = '0078'
branch_labels = None
depends_on = None

NUOVO = "valore >= 0"
VECCHIO = "valore > 0"

regola = sa.Table("regola", sa.MetaData(), sa.Column("chiave", sa.String, primary_key=True),
                  sa.Column("valore", sa.Float))


def _vincolo(conn) -> str | None:
    """Il testo del vincolo `ck_regola_valore` com'è oggi, senza spazi doppi."""
    for ck in sa.inspect(conn).get_check_constraints("regola"):
        if ck.get("name") == "ck_regola_valore":
            return " ".join(str(ck.get("sqltext") or "").split())
    return None


def _ricostruisci(conn, testo: str) -> None:
    prima = sa.Table("regola", sa.MetaData(), autoload_with=conn)
    with op.batch_alter_table("regola", schema=None, copy_from=prima, recreate="always") as b:
        b.drop_constraint(b.f("ck_regola_valore"), type_="check")
        b.create_check_constraint(b.f("ck_regola_valore"), testo)


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("regola") or _vincolo(conn) == NUOVO:
        return
    _ricostruisci(conn, NUOVO)


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("regola") or _vincolo(conn) == VECCHIO:
        return
    conn.execute(sa.delete(regola).where(regola.c.valore <= 0))
    _ricostruisci(conn, VECCHIO)
