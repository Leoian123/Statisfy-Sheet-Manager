"""La libertà della magia: le sfere senza un numero massimo, lo status «Apoteosi» (2026-12-04).

Revisione 0096 (precedente: 0095).
- **Le sfere di un incantesimo** sono quante si vuole, almeno una, distinte: il limite di tre stava solo nel
  programma (la Forgia, la richiesta), mai nel database. Nessuna tabella cambia.
- **Il seme del catalogo** (`semina`, solo su un DB che ha già il catalogo degli status; su un DB vuoto lo usa il seed
  dell'app dopo le fasce del backlash, app/backlash.py): lo status **«Apoteosi»** (buono, senza genitore, senza durata
  suggerita: la decide il Master quando lo applica) con una riga `rischio_backlash` che **imposta 0** i punti di rischio
  di chi lo porta. È solo un dato: il motore non lo conosce, e il rischio della meccanica è nei punti
  (`rules.backlash_esito`), quindi «imposta 0» azzera anche quello. Uno status che c'è già con quel nome non si tocca:
  è del Master.

Idempotente. Tornando indietro (`downgrade`) non si toglie nulla: lo status è un dato che il programma di prima sa
leggere (la riga `rischio_backlash` la conosce dalla 0095).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0096'
down_revision = '0095'
branch_labels = None
depends_on = None

RISCHIO = "rischio_backlash"
# {nome: (descrizione, polarità, [(tipo, valore)] le righe sul rischio di backlash)}
APOTEOSI = ("Apoteosi",
            "Stato temporaneo di chi sta ascendendo a scala mitica o divina: le leggi del mondo si piegano e il backlash "
            "non lo tocca; ogni volta lo avvicina all'ascensione.",
            "buono", [("imposta", 0.0)])

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer),
                  sa.Column("polarita", sa.String), sa.Column("durata_suggerita_s", sa.Integer),
                  sa.Column("dispellabile", sa.Boolean))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("tipo", sa.String), sa.Column("valore", sa.Float))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def semina(conn) -> dict:
    """Lo status «Apoteosi» con la sua riga sul rischio di backlash, se manca. Solo su un DB che ha già il catalogo
    degli status; è anche ciò che usa l'app su un DB nuovo (app/backlash.py, `assicura_seed`). Ritorna {apoteosi (id)};
    vuoto se il catalogo degli status non c'è ancora."""
    if not {"status", "voce", "modificatore"} <= _tabelle(conn) \
            or not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return {}
    nome, descrizione, polarita, righe = APOTEOSI
    ora = _ora()
    sid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                                 voce.c.nome_norm == norm(nome)))
    nuovo = sid is None
    if nuovo:
        sid = conn.execute(voce.insert().values(tipo="status", sottotipo="", nome=nome, nome_norm=norm(nome),
                                                descrizione=descrizione, stato="definita", created_at=ora,
                                                updated_at=ora, version=1)).inserted_primary_key[0]
    if conn.scalar(sa.select(status.c.voce_id).where(status.c.voce_id == sid)) is None:
        conn.execute(status.insert().values(voce_id=sid, parent_id=None, polarita=polarita, durata_suggerita_s=None,
                                            dispellabile=True))
        nuovo = True
    if nuovo:
        conn.execute(modificatore.insert(), [{"voce_id": sid, "bersaglio_tipo": RISCHIO, "tipo": t, "valore": v}
                                             for t, v in righe])
    return {"apoteosi": sid}


def upgrade() -> None:
    semina(op.get_bind())


def downgrade() -> None:
    pass  # nulla da togliere: lo status è un dato che il programma di prima sa leggere
