"""La maestria in una promessa, quanto vale un'abilità in un'opera, e che cosa si dà ai propri oggetti (D696, D697, D698).

Revisione 0166 (precedente: 0165).
- **Espandi** `pezzo`: `maestria_id`, la skill di chi sa fare quella promessa (una sola per pezzo).
- **Espandi** `abilita`: `rarita_id`, a quale rarità vale in un'opera; `dona_id`, che cosa una passiva dà agli oggetti creati.
- **Semina** le derivate «Velocità nel lavoro» e «Tenuta nel lavoro». In un DB nuovo vengono dal file del seme; un DB che ha già
  un catalogo le riceve qui.
Nessuna conversione: le colonne nascono vuote, cioè non dette.

Idempotente: ciò che c'è già non si tocca. All'indietro colonne e derivate si tolgono; le skill delle maestrie restano nel
catalogo come abilità qualunque.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""

from alembic import op
import sqlalchemy as sa


revision = '0166'
down_revision = '0165'
branch_labels = None
depends_on = None

DERIVATE = (
    ("velocita_lavoro", "Velocità nel lavoro", 24,
     "In quanto tempo si fa un passaggio: 200% = la metà. La statistica del pezzo aggiunge il resto (D696)."),
    ("tenuta_lavoro", "Tenuta nel lavoro", 25, "Quanta fatica costa un passaggio: 200% = la metà (D696)."))
# (tabella, colonna, verso, unica)
COLONNE = (("pezzo", "maestria_id", "abilita", True), ("abilita", "rarita_id", "rarita", False),
           ("abilita", "dona_id", "abilita", False))
CK = "ck_abilita_dona"

md = sa.MetaData()
derivata = sa.Table("derivata", md, sa.Column("chiave", sa.String), sa.Column("nome", sa.String),
                    sa.Column("formato", sa.String), sa.Column("fonte", sa.String), sa.Column("ordine", sa.Integer),
                    sa.Column("prima_delle_rigenerazioni", sa.Boolean), sa.Column("parametri", sa.JSON),
                    sa.Column("formula", sa.JSON), sa.Column("coda_formula", sa.String),
                    sa.Column("coda_spiegazione", sa.String), sa.Column("nota", sa.Text))


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    for tabella in ("pezzo", "abilita"):
        nuove = [c for c in COLONNE if c[0] == tabella and c[1] not in _colonne(conn, tabella)]
        if not nuove:
            continue
        with op.batch_alter_table(tabella, schema=None) as b:
            for _, c, verso, unica in nuove:
                b.add_column(sa.Column(c, sa.Integer(), nullable=True))
                b.create_foreign_key(b.f(f"fk_{tabella}_{c}_{verso}"), verso, [c], ["voce_id"])
                if unica:
                    b.create_unique_constraint(b.f(f"uq_{tabella}_{c}"), [c])
                else:
                    b.create_index(b.f(f"ix_{tabella}_{c}"), [c], unique=False)
            if tabella == "abilita":
                b.create_check_constraint(b.f(CK), "dona_id IS NULL OR (sottotipo = 'passiva' AND dona_id <> voce_id)")
    scritte = set(conn.scalars(sa.select(derivata.c.chiave)))
    for chiave, nome, ordine, nota in DERIVATE:
        if scritte and chiave not in scritte:
            conn.execute(sa.insert(derivata).values(
                chiave=chiave, nome=nome, formato="int", fonte="Regole (D696)", ordine=ordine,
                prima_delle_rigenerazioni=False, parametri={"base": 100}, formula={"parametro": "base"},
                coda_formula="%", coda_spiegazione="%", nota=nota))


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.delete(derivata).where(derivata.c.chiave.in_([d[0] for d in DERIVATE])))
    for tabella in ("abilita", "pezzo"):
        vecchie = [c for c in COLONNE if c[0] == tabella and c[1] in _colonne(conn, tabella)]
        if not vecchie:
            continue
        with op.batch_alter_table(tabella, schema=None) as b:
            if tabella == "abilita":
                b.drop_constraint(b.f(CK), type_="check")
            for _, c, verso, unica in vecchie:
                b.drop_constraint(b.f(f"fk_{tabella}_{c}_{verso}"), type_="foreignkey")
                if unica:
                    b.drop_constraint(b.f(f"uq_{tabella}_{c}"), type_="unique")
                else:
                    b.drop_index(b.f(f"ix_{tabella}_{c}"))
                b.drop_column(c)
