"""Le personalità di un PNG (D589, D590, D589-T).

Revisione 0146 (precedente: 0145).
- **Espandi** `npcs`: `corpo_id` (una personalità indica il PNG che ha il corpo) e `in_scena_id` (sul corpo: quale
  personalità si incontra adesso; vuoto = lui stesso).
- **Espandi** `uso_abilita` e `status_istanza`: `volto_id`, la personalità in scena di chi ha agito o l'ha causato.
- **Espandi** `visione`: `di_identita_id` (di chi è in realtà una personalità), e il CHECK `dato` lo conta.
Nessuna conversione: prima ogni PNG era una persona sola, e tutto nasce vuoto.

Idempotente: una colonna che c'è già non si riaggiunge. All'indietro ogni personalità torna un PNG a sé, e le visioni
sull'identità si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
from alembic import op
import sqlalchemy as sa


revision = '0146'
down_revision = '0145'
branch_labels = None
depends_on = None

CK = "ck_visione_dato"
DATI = ("portatore", "status", "legame", "segreto", "missione", "obiettivo", "finale", "relazione", "innesco", "seggio",
        "vassallaggio", "evento", "reputazione_evento", "posizione", "regno", "parte", "alias")
NUOVE = {"npcs": (("corpo_id", "SET NULL"), ("in_scena_id", "SET NULL")), "status_istanza": (("volto_id", "SET NULL"),),
         "uso_abilita": (("volto_id", "SET NULL"),), "visione": (("di_identita_id", "CASCADE"),)}
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _ck(dati) -> str:
    return " + ".join(f"(di_{d}_id IS NOT NULL)" for d in dati) + " = 1"


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0089."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         sqlite_autoincrement=self.tabella != "npcs")
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None and self.ultimo is not None:
            ora = self.conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == self.tabella))
            if ora is None:
                self.conn.execute(sa.insert(sqlite_sequence).values(name=self.tabella, seq=self.ultimo))
            elif ora < self.ultimo:
                self.conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == self.tabella)
                                  .values(seq=self.ultimo))
        return esito


def _colonne(conn, tabella: str) -> set:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def upgrade() -> None:
    conn = op.get_bind()
    for tabella, colonne in NUOVE.items():
        ci_sono = _colonne(conn, tabella)
        mancano = [(c, via) for c, via in colonne if c not in ci_sono]
        if not mancano:
            continue
        with _Ricostruita(conn, tabella) as b:
            for c, via in mancano:
                b.add_column(sa.Column(c, sa.Integer(), nullable=True))
                b.create_index(b.f(f"ix_{tabella}_{c}"), [c], unique=False)
                b.create_foreign_key(b.f(f"fk_{tabella}_{c}_npcs"), "npcs", [c], ["id"], ondelete=via)
            if tabella == "visione":
                b.drop_constraint(b.f(CK), type_="check")
                b.create_check_constraint(b.f(CK), _ck((*DATI, "identita")))


def downgrade() -> None:
    conn = op.get_bind()
    visione = sa.table("visione", sa.column("di_identita_id", sa.Integer))
    if "di_identita_id" in _colonne(conn, "visione"):
        op.execute(visione.delete().where(visione.c.di_identita_id.is_not(None)))
    for tabella, colonne in reversed(NUOVE.items()):
        ci_sono = _colonne(conn, tabella)
        tolte = [c for c, _ in colonne if c in ci_sono]
        if not tolte:
            continue
        with _Ricostruita(conn, tabella) as b:
            if tabella == "visione":
                b.drop_constraint(b.f(CK), type_="check")
                b.create_check_constraint(b.f(CK), _ck(DATI))
            for c in tolte:
                b.drop_constraint(b.f(f"fk_{tabella}_{c}_npcs"), type_="foreignkey")
                b.drop_index(b.f(f"ix_{tabella}_{c}"))
                b.drop_column(c)
