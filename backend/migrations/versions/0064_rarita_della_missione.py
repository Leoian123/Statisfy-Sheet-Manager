"""La rarità di una missione è necessaria (D275; scelta tecnica 3926).

Revisione 0064 (precedente: 0063). **Solo dati e un vincolo**, nessuna colonna nuova.

Una missione nasce con la sua rarità: non esiste più una missione «da stimare». `missione.rarita` diventa NOT NULL e
il vincolo `rarita` non ammette più il vuoto. Una missione rimasta senza rarità (fatta dalle schermate del passo 2,
dove la rarità si poteva lasciare vuota) prende la più bassa, **comune**: è il valore che il programma non può
indovinare, e il registro dice quante e quali, perché il Master le riguardi. I dati veri vengono cancellati
all'hosting (D59), quindi la scelta riguarda solo una prova in locale.

Idempotente: rieseguita, trova la colonna già NOT NULL e non fa nulla.

Tornando indietro (`downgrade`) la colonna torna facoltativa con il vincolo di prima; le rarità restano quelle che
sono (nessun dato si perde).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0064'
down_revision = '0063'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RARITA = ("comune", "non_comune", "raro", "epico", "unico", "leggendario", "mitico", "divino")
DOPO = f"rarita IN ({', '.join(repr(v) for v in RARITA)})"
PRIMA = "rarita IS NULL OR " + DOPO
PARTENZA = "comune"

md = sa.MetaData()
missione = sa.Table("missione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("titolo", sa.String),
                    sa.Column("rarita", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _colonna(conn):
    """La colonna `missione.rarita` come la vede l'ispettore, o None se la tabella non c'è."""
    ins = sa.inspect(conn)
    if "missione" not in set(ins.get_table_names()):
        return None
    return next((c for c in ins.get_columns("missione") if c["name"] == "rarita"), None)


def _ultimo_id(conn):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == "missione"))


def _ricostruisci(conn, nullable: bool, vincolo: str) -> None:
    """Il batch che ricostruisce `missione` tenendo il contatore degli id (AUTOINCREMENT), come la 0061 e la 0063."""
    ultimo = _ultimo_id(conn)
    prima = sa.Table("missione", sa.MetaData(), autoload_with=conn, sqlite_autoincrement=True)
    with op.batch_alter_table("missione", schema=None, copy_from=prima, recreate='always') as b:
        b.drop_constraint(b.f("ck_missione_rarita"), type_="check")
        b.alter_column("rarita", existing_type=sa.String(length=20), nullable=nullable)
        b.create_check_constraint(b.f("ck_missione_rarita"), vincolo)
    if ultimo is not None:
        ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == "missione"))
        if ora is None:
            conn.execute(sa.insert(sqlite_sequence).values(name="missione", seq=ultimo))
        elif ora < ultimo:
            conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == "missione").values(seq=ultimo))


def upgrade() -> None:
    conn = op.get_bind()
    col = _colonna(conn)
    if col is None or not col["nullable"]:
        return
    vuote = conn.execute(sa.select(missione.c.id, missione.c.titolo).where(missione.c.rarita.is_(None))
                         .order_by(missione.c.id)).all()
    if vuote:
        conn.execute(sa.update(missione).where(missione.c.rarita.is_(None)).values(rarita=PARTENZA))
        log.warning("Missioni: %s senza rarità prendono «comune» (D275), da riguardare: %s.", len(vuote),
                    "; ".join(f"{i} «{t}»" for i, t in vuote))
    _ricostruisci(conn, False, DOPO)


def downgrade() -> None:
    conn = op.get_bind()
    col = _colonna(conn)
    if col is None or col["nullable"]:
        return
    _ricostruisci(conn, True, PRIMA)
