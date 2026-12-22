"""La pressione del mercato si conta in valore, non in copie (D637, D637-T; corregge la 0153).

Revisione 0155 (precedente: 0154):
- `pressione` e `pressione_ritocco`: la colonna `copie` diventa `valore` (nella moneta di conto).
- **Ciò che era scritto in copie si toglie, non si converte** (D59): quanto valesse in monete non si sa, e un numero
  inventato sposterebbe i prezzi. Le righe di `pressione` sono una memoria del registro: il Master le rifà con
  «Ricostruisci dal registro». Le correzioni di `pressione_ritocco` si perdono.
- **Il flag `giro` delle categorie si toglie**, per lo stesso motivo: era in copie al giorno. Una categoria senza un giro
  non ha un mercato (D6) finché il Master non lo riscrive, in valore al giorno.

Un DB nuovo prende i giri dal file del seme, che è già in valore. Idempotente: se la colonna si chiama già `valore` non
si tocca nulla. All'indietro vale lo stesso: la colonna torna `copie`, e ciò che era in valore si toglie.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0155'
down_revision = '0154'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

voce_flag = sa.table("voce_flag", sa.column("voce_id", sa.Integer), sa.column("flag", sa.String))
TABELLE = ("pressione", "pressione_ritocco")


def _rinomina(prima: str, dopo: str) -> None:
    conn = op.get_bind()
    cambiate = False
    for nome in TABELLE:
        if prima not in {c["name"] for c in sa.inspect(conn).get_columns(nome)}:
            continue
        n = conn.execute(sa.delete(sa.table(nome))).rowcount
        if n:
            log.warning("%s: tolte %s righe, scritte in un'altra unità", nome, n)
        # RENAME COLUMN: la tabella non si ricostruisce, e il contatore degli id resta
        op.alter_column(nome, prima, new_column_name=dopo, existing_type=sa.Float(), existing_nullable=False)
        cambiate = True
    if cambiate:
        n = conn.execute(sa.delete(voce_flag).where(voce_flag.c.flag == "giro")).rowcount
        if n:
            log.warning("giro: tolto da %s categorie, il Master lo riscrive nella nuova unità", n)


def upgrade() -> None:
    _rinomina("copie", "valore")


def downgrade() -> None:
    _rinomina("valore", "copie")
