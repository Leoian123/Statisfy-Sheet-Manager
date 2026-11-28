"""D152: il dominio è un albero come le sfere, un dominio per dio (docs/migrazione/archivio/D152.md).

Revisione 0047 (precedente: 0046).
- **Espandi**: colonna `dominio.genitore_id` (FK a `dominio.voce_id`, vuota = un dominio da cui ne derivano altri ma
  che non deriva da nessuno). Il danno di un dominio derivato è anche danno del suo genitore (D41).
- **Un dominio per dio**: `dio.dominio_id` diventa obbligatorio e unico (indice unico `ix_dio_dominio_id`).
- **Trasforma**. Gli dei si trovano per **chiave**, mai per nome:
  - un dominio che più dei condividono resta al dio originario (a parità, al dio più vecchio); ogni altro dio riceve
    un dominio suo, derivato da quello che condivideva;
  - un dio senza dominio riceve un dominio suo, derivato dal dominio di Luxor (`luxor`); se Luxor non c'è, senza
    genitore;
  - il nome del dominio nuovo è quello di D152 per gli dei di partenza (`NOMI`: Solaria «Sole», Verdania «Natura»,
    Ferrum «Forgia», Morteus «Morte», Tempestus «Tempesta», Venenum «Sussurro»), «Dominio di <nome del dio>» per
    gli altri. Un nome che è già un tipo di danno (una sfera, un dominio, uno status, anche come altro nome) prende il
    nome del dio fra parentesi, poi un numero: due tipi di danno con lo stesso nome indicherebbero quello sbagliato.
    Una voce di tipo dominio con quel nome rimasta senza dominio (tornando indietro oltre la 0010 le voci restano) si
    riusa, come fa la 0010;
  - il dominio di un dio di partenza figlio (`GENITORI`) che non ha un genitore deriva da quello del suo dio padre
    (è ciò che rimette l'albero tornando avanti dopo essere tornati indietro).
  I nomi sono valori di partenza: il Master li rinomina. Le meccaniche salvate non cambiano: il tipo di danno di un
  miracolo lo dà il dominio del suo dio al momento dell'uso (app/abilita.py, `mech_di_miracolo`), e una resistenza alla
  Luce copre anche il Sole per derivazione.

Idempotente: la colonna si aggiunge se manca, l'indice diventa unico se non lo è; rieseguita, nessun dominio è più
condiviso e nessun dio ne è senza.

Tornando indietro: l'indice torna non unico e il dominio facoltativo, la colonna `genitore_id` si toglie e **si perde
la derivazione** (il registro dice quali): i domini derivati restano domini a sé, con gli stessi id, e una resistenza
alla Luce non copre più il Sole. Nessun dio cambia dominio.

Rieseguita dopo la 0048 (senza `dio.originario`), l'originario è il dio il cui dominio non ha genitore (D155).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0047'
down_revision = '0046'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# D152, per chiave del dio: il nome del dominio derivato (valore di partenza) e il dio dal cui dominio deriva.
NOMI = {"solaria": "Sole", "verdania": "Natura", "ferrum": "Forgia",
        "morteus": "Morte", "tempestus": "Tempesta", "venenum": "Sussurro"}
GENITORI = {"solaria": "luxor", "verdania": "luxor", "ferrum": "luxor",
            "morteus": "umbranis", "tempestus": "umbranis", "venenum": "umbranis"}
DIO_DI_PARTENZA = "luxor"  # un dio senza dominio ne riceve uno derivato dal suo
TIPI_DANNO = ("sfera", "dominio", "status")  # le voci che sono (o possono essere) tipi di danno

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
sfera = sa.Table("sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
dominio = sa.Table("dominio", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("genitore_id", sa.Integer))
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
               sa.Column("dominio_id", sa.Integer), sa.Column("originario", sa.Boolean))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _indice(conn) -> dict | None:
    return next((i for i in sa.inspect(conn).get_indexes("dio") if i["name"] == "ix_dio_dominio_id"), None)


def _obbligatorio(conn) -> bool:
    return not next(c for c in sa.inspect(conn).get_columns("dio") if c["name"] == "dominio_id")["nullable"]


# ---------------------------------------------------------------- i nomi

def _nomi_presi(conn) -> set[str]:
    """I nomi (in forma di confronto) che sono già un tipo di danno o il nome di un dominio."""
    presi = set(conn.scalars(sa.select(voce.c.nome_norm).where(voce.c.tipo.in_(TIPI_DANNO))))
    presi |= set(conn.scalars(sa.select(voce_alias.c.testo_norm).join(voce, voce.c.id == voce_alias.c.voce_id)
                              .where(voce.c.tipo.in_(TIPI_DANNO))))
    presi |= {norm(c) for c in conn.scalars(sa.select(sfera.c.codice))}
    return presi


def _nome_libero(conn, voluto: str, nome_dio: str) -> str:
    presi = _nomi_presi(conn)
    candidati = [voluto, f"{voluto} ({nome_dio})"] + [f"{voluto} ({nome_dio}) {n}" for n in range(2, 100)]
    nome = next(c for c in candidati if norm(c) not in presi)
    if nome != voluto:
        log.warning("D152 (0047): «%s» è già un tipo di danno; il dominio di %s si chiama «%s».", voluto, nome_dio, nome)
    return nome


# ---------------------------------------------------------------- la trasformazione

def _nuovo_dominio(conn, voluto: str, nome_dio: str, genitore_id: int | None) -> tuple[int, str]:
    """Il dominio nuovo di un dio: (id, nome). Una voce di tipo dominio con quel nome che non è più un dominio (la
    lascia così chi torna indietro oltre la revisione 0010: le voci non si cancellano) si riusa, come fa la 0010."""
    vecchia = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "dominio", voce.c.sottotipo == "",
                                                     voce.c.nome_norm == norm(voluto),
                                                     voce.c.id.not_in(sa.select(dominio.c.voce_id))))
    if vecchia is not None:
        conn.execute(dominio.insert().values(voce_id=vecchia, genitore_id=genitore_id))
        return vecchia, voluto
    nome = _nome_libero(conn, voluto, nome_dio)
    ora = _ora()
    vid = conn.execute(voce.insert().values(tipo="dominio", sottotipo="", nome=nome, nome_norm=norm(nome),
                                            descrizione=None, stato="definita", created_at=ora, updated_at=ora,
                                            version=1)).inserted_primary_key[0]
    conn.execute(dominio.insert().values(voce_id=vid, genitore_id=genitore_id))
    return vid, nome


def _converti(conn) -> None:
    domini = {r.voce_id: r.genitore_id for r in conn.execute(sa.select(dominio.c.voce_id, dominio.c.genitore_id))}
    # D155 (revisione 0048): rieseguita dopo che `originario` è stato tolto, l'originario è il dio il cui dominio non
    # ha genitore
    if "originario" in _colonne(conn, "dio"):
        flag = dio.c.originario
    else:
        flag = sa.case((dio.c.dominio_id.in_(sa.select(dominio.c.voce_id).where(dominio.c.genitore_id.is_(None))), True),
                       else_=False).label("originario")
    dei = conn.execute(sa.select(dio.c.voce_id, dio.c.chiave, dio.c.dominio_id, flag, voce.c.nome)
                       .join(voce, voce.c.id == dio.c.voce_id).order_by(dio.c.voce_id)).all()
    # chi tiene un dominio condiviso: l'originario, poi il più vecchio
    padrone: dict[int, int] = {}
    for g in sorted((g for g in dei if g.dominio_id is not None), key=lambda g: (not g.originario, g.voce_id)):
        padrone.setdefault(g.dominio_id, g.voce_id)
    dominio_di = {g.chiave: g.dominio_id for g in dei}
    nati = []
    for g in dei:
        if g.dominio_id is not None and padrone[g.dominio_id] == g.voce_id:
            continue
        if g.dominio_id is not None:
            genitore = g.dominio_id
        else:
            genitore = dominio_di.get(DIO_DI_PARTENZA)
        nuovo, nome = _nuovo_dominio(conn, NOMI.get(g.chiave) or f"Dominio di {g.nome}", g.nome, genitore)
        conn.execute(dio.update().where(dio.c.voce_id == g.voce_id).values(dominio_id=nuovo))
        dominio_di[g.chiave], domini[nuovo] = nuovo, genitore
        nati.append((g.chiave, nome, genitore))
    if nati:
        log.info("D152 (0047): %s domini nuovi, uno per dio (chiave, nome, genitore): %s.", len(nati), nati)
    # il dominio di un dio di partenza figlio, senza genitore, deriva da quello del suo dio padre
    for figlio, padre in GENITORI.items():
        mio, suo = dominio_di.get(figlio), dominio_di.get(padre)
        if mio is not None and suo is not None and mio != suo and domini.get(mio) is None:
            conn.execute(dominio.update().where(dominio.c.voce_id == mio).values(genitore_id=suo))
            domini[mio] = suo
            log.info("D152 (0047): il dominio di %s deriva da quello di %s.", figlio, padre)


# ---------------------------------------------------------------- avanti e indietro

def upgrade() -> None:
    conn = op.get_bind()
    if "genitore_id" not in _colonne(conn, "dominio"):
        prima = sa.Table("dominio", sa.MetaData(), autoload_with=conn)
        with op.batch_alter_table("dominio", schema=None, copy_from=prima, recreate="always") as batch_op:
            batch_op.add_column(sa.Column("genitore_id", sa.Integer(), nullable=True))
            batch_op.create_foreign_key(batch_op.f("fk_dominio_genitore_id_dominio"), "dominio",
                                        ["genitore_id"], ["voce_id"])
        with op.batch_alter_table("dominio", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_dominio_genitore_id"), ["genitore_id"], unique=False)
    _converti(conn)
    indice = _indice(conn)
    if indice is None or not indice["unique"] or not _obbligatorio(conn):
        with op.batch_alter_table("dio", schema=None) as batch_op:
            if indice is not None:
                batch_op.drop_index("ix_dio_dominio_id")
            batch_op.alter_column("dominio_id", existing_type=sa.Integer(), nullable=False)
            batch_op.create_index("ix_dio_dominio_id", ["dominio_id"], unique=True)


def downgrade() -> None:
    conn = op.get_bind()
    indice = _indice(conn)
    if indice is None or indice["unique"] or _obbligatorio(conn):
        with op.batch_alter_table("dio", schema=None) as batch_op:
            if indice is not None:
                batch_op.drop_index("ix_dio_dominio_id")
            batch_op.alter_column("dominio_id", existing_type=sa.Integer(), nullable=True)
            batch_op.create_index("ix_dio_dominio_id", ["dominio_id"], unique=False)
    if "genitore_id" not in _colonne(conn, "dominio"):
        return
    nomi = {r.id: r.nome for r in conn.execute(sa.select(voce.c.id, voce.c.nome).where(voce.c.tipo == "dominio"))}
    derivati = [(nomi.get(r.voce_id), nomi.get(r.genitore_id)) for r in conn.execute(
        sa.select(dominio.c.voce_id, dominio.c.genitore_id).where(dominio.c.genitore_id.is_not(None))
        .order_by(dominio.c.voce_id))]
    if derivati:
        log.warning("D152: %s domini perdono il genitore (il programma di prima non ha la derivazione dei domini; "
                    "restano domini a sé, e una resistenza al genitore non li copre più): %s.", len(derivati), derivati)
    with op.batch_alter_table("dominio", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_dominio_genitore_id"))
    prima = sa.Table("dominio", sa.MetaData(), autoload_with=conn)
    with op.batch_alter_table("dominio", schema=None, copy_from=prima, recreate="always") as batch_op:
        batch_op.drop_constraint(batch_op.f("fk_dominio_genitore_id_dominio"), type_="foreignkey")
        batch_op.drop_column("genitore_id")
