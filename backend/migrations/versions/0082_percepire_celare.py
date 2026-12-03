"""Percepire e celare (D354, D372): il dato dei due comportamenti passivi della visione.

Revisione 0082 (precedente: 0081).
- **Espandi** `abilita_dato`: `campo_visione` (un campo della visione, "" = il portatore in sé) e `grado_visione`
  (0 nulla … 4 intero), pieni insieme o vuoti insieme. Il CHECK `un_dato` conta anche il campo: esattamente uno
  degli otto. «Percepire»: chi possiede l'abilità vede quel campo altrui con quel grado (un grado in meno se la sua
  lettura è sotto la furtività di chi guarda). «Celare»: chi la possiede fa partire da quel grado chi guarda il suo
  campo (tranne chi lo percepisce con lettura pari o superiore alla sua furtività).

Nessuna conversione: nessuna abilità ha oggi questi comportamenti.

Idempotente: con le colonne già presenti non fa nulla. All'indietro: le righe del dato «percepire» e «celare» e i due
comportamenti si tolgono, con il registro (il programma di prima non li conosce), poi le due colonne.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0082'
down_revision = '0081'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

UN_DATO_PRIMA = ("(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) "
                 "+ (statistica_id IS NOT NULL) + (derivata IS NOT NULL) + (status_id IS NOT NULL) "
                 "+ (abilita_indicata_id IS NOT NULL) = 1")
UN_DATO = UN_DATO_PRIMA[:-4] + " + (campo_visione IS NOT NULL) = 1"
CAMPI = ("", "vita", "risorse", "statistiche", "livello", "difese", "status", "abilita")
COMPORTAMENTI = ("percepire", "celare")
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori: tuple[str, ...]) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0054."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, sqlite_autoincrement=True)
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


def upgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("abilita_dato") or "campo_visione" in _colonne(conn, "abilita_dato"):
        return
    with _Ricostruita(conn, "abilita_dato") as b:
        b.add_column(sa.Column("campo_visione", sa.String(length=20), nullable=True))
        b.add_column(sa.Column("grado_visione", sa.Integer(), nullable=True))
        b.drop_constraint(b.f("ck_abilita_dato_un_dato"), type_="check")
        b.create_check_constraint(b.f("ck_abilita_dato_un_dato"), UN_DATO)
        b.create_check_constraint(b.f("ck_abilita_dato_campo_visione"),
                                  "campo_visione IS NULL OR " + _in("campo_visione", CAMPI))
        b.create_check_constraint(b.f("ck_abilita_dato_visione_con_grado"),
                                  "(campo_visione IS NULL) = (grado_visione IS NULL)")
        b.create_check_constraint(b.f("ck_abilita_dato_grado_visione"),
                                  "grado_visione IS NULL OR grado_visione BETWEEN 0 AND 4")


def downgrade() -> None:
    conn = op.get_bind()
    if not sa.inspect(conn).has_table("abilita_dato") or "campo_visione" not in _colonne(conn, "abilita_dato"):
        return
    dato = sa.Table("abilita_dato", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("campo_visione", sa.String))
    righe = conn.scalar(sa.select(sa.func.count()).select_from(dato).where(dato.c.campo_visione.is_not(None))) or 0
    if righe:
        log.warning("D372 (0082): %s righe del dato «percepire» e «celare» tolte (il programma di prima non le "
                    "conosce).", righe)
        conn.execute(sa.delete(dato).where(dato.c.campo_visione.is_not(None)))
    flag = sa.Table("voce_flag", sa.MetaData(), sa.Column("voce_id", sa.Integer), sa.Column("flag", sa.String))
    if sa.inspect(conn).has_table("voce_flag"):
        con = conn.scalar(sa.select(sa.func.count()).select_from(flag).where(flag.c.flag.in_(COMPORTAMENTI))) or 0
        if con:
            log.warning("D372 (0082): %s abilità perdono «percepire» o «celare».", con)
            conn.execute(sa.delete(flag).where(flag.c.flag.in_(COMPORTAMENTI)))
    with _Ricostruita(conn, "abilita_dato") as b:
        for c in ("grado_visione", "visione_con_grado", "campo_visione", "un_dato"):
            b.drop_constraint(b.f(f"ck_abilita_dato_{c}"), type_="check")
        b.drop_column("grado_visione")
        b.drop_column("campo_visione")
        b.create_check_constraint(b.f("ck_abilita_dato_un_dato"), UN_DATO_PRIMA)
