"""Contrazione: i dati scritti prima del catalogo si buttano (docs/migrazione/archivio/D107.md; D107, D5, D59).

Revisione 0031 (precedente: 0030). Solo **contrai**: nessuna tabella nuova, nessuna trasformazione.
- `characters`: spariscono le colonne `skills` e `active_skills` (skill, skill attive, incantesimi e miracoli scritti
  sulla scheda), `stats` e `resources` (i valori stanno in `pg_statistica` e `pg_risorsa`), `titles` e `talents`
  (titoli e talenti si ricreano dal catalogo), `classe` (le classi stanno in `pg_classe`).
- `npcs`: sparisce la colonna `race` (la razza è `razza_id`).
- `characters.profile`: da ogni riga si toglie la chiave `razza` (la razza è `razza_id`). Il resto del profilo resta.

Nulla si converte (D59): ciò che era scritto in quelle colonne **si perde**. Prima di ogni migrazione il programma
fa una copia datata del database (migrations/runner.py): è lì che i dati di prima restano leggibili.

Tornando indietro (`downgrade`) le colonne tornano, **vuote** (liste e oggetti vuoti, testo vuoto), con gli stessi
vincoli di prima (NOT NULL, nessun valore predefinito nel database). I dati non tornano, e nemmeno `profile.razza`.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging

from alembic import op
import sqlalchemy as sa


revision = '0031'
down_revision = '0030'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# tabella → [(colonna, tipo, valore vuoto con cui torna nel downgrade)]
VUOTO_LISTA, VUOTO_OGGETTO = "[]", "{}"
COLONNE = {
    "characters": [("classe", sa.String(length=100), ""), ("stats", sa.JSON(), VUOTO_LISTA),
                   ("resources", sa.JSON(), VUOTO_OGGETTO), ("titles", sa.JSON(), VUOTO_LISTA),
                   ("skills", sa.JSON(), VUOTO_LISTA), ("active_skills", sa.JSON(), VUOTO_LISTA),
                   ("talents", sa.JSON(), VUOTO_LISTA)],
    "npcs": [("race", sa.String(length=100), "")],
}
CHIAVE_PROFILO = "razza"

md = sa.MetaData()
# solo ciò che serve a togliere `razza` dal profilo
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("profile", sa.JSON))


def _riflessa(conn, nome: str) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn)


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _pieno(v) -> bool:
    return v not in (None, "", [], {})


def togli_razza_dal_profilo(conn) -> int:
    """Toglie la chiave `razza` dal profilo di ogni personaggio. Ritorna quanti profili la portavano con un testo."""
    scritte = 0
    for pid, profilo in conn.execute(sa.select(characters.c.id, characters.c.profile)).all():
        if isinstance(profilo, dict) and CHIAVE_PROFILO in profilo:
            scritte += bool(str(profilo[CHIAVE_PROFILO] or "").strip())
            conn.execute(sa.update(characters).where(characters.c.id == pid)
                         .values(profile={k: v for k, v in profilo.items() if k != CHIAVE_PROFILO}))
    return scritte


def _quanti_pieni(conn, tabella: str, colonna: str, tipo) -> int:
    t = sa.Table(tabella, sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True), sa.Column(colonna, tipo))
    return sum(1 for (v,) in conn.execute(sa.select(t.c[colonna])).all() if _pieno(v))


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = set(sa.inspect(conn).get_table_names())
    if "characters" in tabelle and "profile" in _colonne(conn, "characters"):
        n = togli_razza_dal_profilo(conn)
        if n:
            log.warning("Contrazione (D107): la razza scritta nel profilo di %s personaggi si perde.", n)
    for tabella, colonne in COLONNE.items():
        if tabella not in tabelle:
            continue
        presenti = _colonne(conn, tabella)
        da_togliere = [(c, tipo) for c, tipo, _ in colonne if c in presenti]
        if not da_togliere:
            continue
        for c, tipo in da_togliere:
            n = _quanti_pieni(conn, tabella, c, tipo)
            if n:
                log.warning("Contrazione (D107): %s.%s aveva un valore su %s righe. Si perde: resta nella copia del "
                            "database fatta prima della migrazione.", tabella, c, n)
        with op.batch_alter_table(tabella, schema=None, copy_from=_riflessa(conn, tabella), recreate='always') as batch_op:
            for c, _ in da_togliere:
                batch_op.drop_column(c)


def downgrade() -> None:
    # Le colonne tornano vuote, con i vincoli di prima: NOT NULL e nessun valore predefinito nel database (il
    # predefinito serve solo a riempire le righe che ci sono, poi si toglie). I dati non tornano.
    conn = op.get_bind()
    tabelle = set(sa.inspect(conn).get_table_names())
    for tabella, colonne in COLONNE.items():
        if tabella not in tabelle:
            continue
        presenti = _colonne(conn, tabella)
        mancanti = [x for x in colonne if x[0] not in presenti]
        if not mancanti:
            continue
        with op.batch_alter_table(tabella, schema=None, copy_from=_riflessa(conn, tabella), recreate='always') as batch_op:
            for c, tipo, vuoto in mancanti:
                batch_op.add_column(sa.Column(c, tipo, nullable=False, server_default=vuoto))
        with op.batch_alter_table(tabella, schema=None, copy_from=_riflessa(conn, tabella), recreate='always') as batch_op:
            for c, tipo, _ in mancanti:
                batch_op.alter_column(c, existing_type=tipo, existing_nullable=False, server_default=None)
