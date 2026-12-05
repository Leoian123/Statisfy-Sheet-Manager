"""Le prove al tavolo del 5 dicembre: il livello di lancio senza tetto, costo e ricarica dalla regola, la traccia dei
cambi di regola (D417–D419; 2026-12-05).

Revisione 0102 (precedente: 0101).
- **Ricostruita** `abilita`:
  - il CHECK `livello_lancio` perde il tetto `<= 10` (D417): il livello più alto è la regola
    `magia_livello_massimo` (D410), non un numero dello schema;
  - nascono `costo_dalla_regola` e `ricarica_dalla_regola` (D418): vero = il costo in Mana al lancio (la ricarica
    in turni) scritto nella meccanica è quello delle regole della magia per il livello dell'incantesimo, e si
    ricalcola alla lettura quando le regole cambiano; falso = è un valore del Master e resta suo.
  - Il seme: per ogni incantesimo con livello e meccanica, il flag è vero se il valore scritto coincide con quello
    delle regole del DB (le regole che mancano valgono il seme). È lo stesso confronto che app/abilita.py fa
    creando o modificando un incantesimo (`alle_regole`), così un DB nuovo e uno migrato coincidono.
- **Nuova** `regola_cambio` (D419): la traccia di ogni cambio di regola (quale, prima, dopo, chi, quando, sessione,
  ora di gioco).

Idempotente. Tornando indietro (`downgrade`): si toglie `regola_cambio` (la traccia si perde, il registro dice
quante righe); `abilita` perde i due flag e riprende il tetto 10 (un incantesimo sopra il 10 scende a 10, con un
avviso nel log): il programma di prima legge i valori scritti nella meccanica.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import math

from alembic import op
import sqlalchemy as sa


revision = '0102'
down_revision = '0101'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CK_PRIMA = "livello_lancio IS NULL OR (sottotipo = 'incantesimo' AND livello_lancio >= 1 AND livello_lancio <= 10)"
CK_DOPO = "livello_lancio IS NULL OR (sottotipo = 'incantesimo' AND livello_lancio >= 1)"
# i valori di seme delle regole della magia (app/seme/catalogo.json, sezione `regole`): valgono se il DB non le ha
SEME_MAGIA = {"magia_costo_coefficiente": 10.0, "magia_combinazione_costo": 1.5, "magia_ricarica_divisore": 2.0,
              "magia_ricarica_minima": 1.0}

md = sa.MetaData()
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("sottotipo", sa.String), sa.Column("mech", sa.JSON),
                   sa.Column("livello_lancio", sa.Integer), sa.Column("costo_dalla_regola", sa.Boolean),
                   sa.Column("ricarica_dalla_regola", sa.Boolean))
incantesimo_sfera = sa.Table("incantesimo_sfera", md, sa.Column("abilita_id", sa.Integer),
                             sa.Column("sfera_id", sa.Integer))
sqlite_sequence = sa.Table("sqlite_sequence", md, sa.Column("name", sa.String), sa.Column("seq", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0101."""

    def __init__(self, conn, tabella: str, autoincrement: bool = True):
        self.conn, self.tabella, self.auto = conn, tabella, autoincrement

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella) if self.auto else None
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         **({"sqlite_autoincrement": True} if self.auto else {}))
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


# ---------------------------------------------------------------- il seme

def _regole(conn) -> dict:
    r = dict(SEME_MAGIA)
    if "regola" in _tabelle(conn):
        for k, v in conn.execute(sa.select(regola.c.chiave, regola.c.valore)
                                 .where(regola.c.chiave.in_(list(SEME_MAGIA)))):
            r[k] = float(v)
    return r


def _costo(r: dict, livello: int, combo: bool) -> int:
    """app/rules.py `spell_cost`, con le regole del DB."""
    x = r["magia_costo_coefficiente"] * livello * (livello + 1) * (r["magia_combinazione_costo"] if combo else 1)
    return int(math.floor(x + 0.5))


def _ricarica(r: dict, livello: int) -> int:
    """app/rules.py `spell_cd`, con le regole del DB."""
    div = r["magia_ricarica_divisore"] or 1
    return max(int(r["magia_ricarica_minima"]), math.ceil(livello / div))


def semina(conn) -> dict:
    """D418: i flag «dalla regola» degli incantesimi, dal confronto fra la meccanica e le regole. Ritorna
    {costo, ricarica} (quanti incantesimi seguono la regola)."""
    if "costo_dalla_regola" not in _colonne(conn, "abilita"):
        return {"costo": 0, "ricarica": 0}
    r = _regole(conn)
    mana = conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.codice == "MP"))
    rif = None if mana is None else f"voce:{mana}"
    sfere: dict[int, int] = {}
    for aid, in conn.execute(sa.select(incantesimo_sfera.c.abilita_id)):
        sfere[aid] = sfere.get(aid, 0) + 1
    n = {"costo": 0, "ricarica": 0}
    righe = conn.execute(sa.select(abilita.c.voce_id, abilita.c.mech, abilita.c.livello_lancio)
                         .where(abilita.c.sottotipo == "incantesimo", abilita.c.livello_lancio.is_not(None))).all()
    for aid, mech, livello in righe:
        m = mech if isinstance(mech, dict) else {}
        costo = next((k for k in m.get("costi") or [] if isinstance(k, dict) and k.get("per", "lancio") == "lancio"
                      and k.get("risorsa") == rif), None)
        cd = m.get("cooldown") or {}
        c = costo is not None and abs(float(costo.get("valore") or 0) - _costo(r, livello, sfere.get(aid, 0) > 1)) < 1e-9
        k = cd.get("unita") == "turni" and int(cd.get("valore") or 0) == _ricarica(r, livello)
        conn.execute(abilita.update().where(abilita.c.voce_id == aid)
                     .values(costo_dalla_regola=c, ricarica_dalla_regola=k))
        n["costo"] += c
        n["ricarica"] += k
    return n


# ---------------------------------------------------------------- lo schema

def _abilita(conn) -> None:
    if "costo_dalla_regola" in _colonne(conn, "abilita"):
        return
    with _Ricostruita(conn, "abilita", autoincrement=False) as b:
        b.drop_constraint(b.f("ck_abilita_livello_lancio"), type_="check")
        b.create_check_constraint(b.f("ck_abilita_livello_lancio"), CK_DOPO)
        b.add_column(sa.Column("costo_dalla_regola", sa.Boolean(), nullable=False, server_default="0"))
        b.add_column(sa.Column("ricarica_dalla_regola", sa.Boolean(), nullable=False, server_default="0"))


def _regola_cambio(conn) -> None:
    if "regola_cambio" in _tabelle(conn):
        return
    op.create_table(
        "regola_cambio",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("chiave", sa.String(length=40), nullable=False),
        sa.Column("prima", sa.Float(), nullable=True),
        sa.Column("dopo", sa.Float(), nullable=False),
        sa.Column("utente_id", sa.Integer(), nullable=True),
        sa.Column("at", sa.String(length=40), nullable=False),
        sa.Column("sessione", sa.Integer(), nullable=False),
        sa.Column("ora_gioco", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["utente_id"], ["users.id"], name=op.f("fk_regola_cambio_utente_id_users"),
                                ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_regola_cambio")),
        sqlite_autoincrement=True,
    )
    with op.batch_alter_table("regola_cambio", schema=None) as b:
        b.create_index(b.f("ix_regola_cambio_chiave"), ["chiave"], unique=False)
        b.create_index(b.f("ix_regola_cambio_utente_id"), ["utente_id"], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    _abilita(conn)
    _regola_cambio(conn)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if "regola_cambio" in _tabelle(conn):
        n = conn.scalar(sa.select(sa.func.count()).select_from(sa.table("regola_cambio")))
        if n:
            log.warning("D419 (0102): %s cambi di regola tracciati si perdono.", n)
        op.drop_table("regola_cambio")
    if "costo_dalla_regola" in _colonne(conn, "abilita"):
        alti = conn.execute(abilita.update().where(abilita.c.livello_lancio > 10).values(livello_lancio=10)).rowcount
        if alti:
            log.warning("D417 (0102): %s incantesimi sopra il livello 10 scendono a 10.", alti)
        with _Ricostruita(conn, "abilita", autoincrement=False) as b:
            b.drop_constraint(b.f("ck_abilita_livello_lancio"), type_="check")
            b.create_check_constraint(b.f("ck_abilita_livello_lancio"), CK_PRIMA)
            b.drop_column("ricarica_dalla_regola")
            b.drop_column("costo_dalla_regola")
