"""Oggetti, pacchetto A: le fondamenta (docs/migrazione/archivio/OGGETTI_A.md; D159–D163, D168, D169; D59).

Revisione 0049 (precedente: 0048).
- **Espandi**: `voce.tipo` accetta `categoria_oggetto` e `oggetto`. Tabelle nuove:
  - `categoria_oggetto` (la categoria, D159) e `categoria_oggetto_genitore` (i suoi genitori, uno per riga: D160);
  - `oggetto` (la definizione, D163: valore in corone come contratto D161, peso, durabilità massima, se si impila,
    livello richiesto), `oggetto_categoria` (le sue categorie), `oggetto_slot` (gli slot che occupa: alternative di
    insiemi di slot, scelta 3010), `oggetto_requisito` (requisiti sulle statistiche, per id);
  - `oggetto_istanza` (la copia di un portatore: PG, PNG o esemplare di creatura, esattamente uno; quantità,
    durabilità attuale, alternativa di slot in cui è indossata).
- **Seed**: la tassonomia dell'autore (D159 completata da D169) e le monete Corona (valore 1) e Scellino (valore 1/20
  di corona, seed provvisorio D26) sotto Valori → Monete (D161). Solo se il catalogo degli oggetti è vuoto.
- **Contrai** (D161, D59): da `characters` spariscono `inventory`, `item_bonus`, `equip` (i valori scritti a mano
  dal Master), `corone` e `scellini`. **Nulla si converte**: gli inventari si azzerano con il resto dei dati dei
  personaggi (D161, D59). Il registro dice quante schede avevano qualcosa; i dati di prima restano nella copia del
  database fatta prima della migrazione (migrations/runner.py). `classe.equip_iniziale` resta: diventa una concessione
  di oggetti con il pacchetto B (D170).

Idempotente: le tabelle si creano solo se mancano, il seed solo sul catalogo vuoto, le colonne si tolgono solo se ci
sono.

Tornando indietro: le colonne di `characters` tornano **vuote** (inventario, bonus ed equipaggiamento vuoti, monete a
0), con i vincoli di prima (NOT NULL, nessun valore predefinito nel database). Le tabelle nuove si tolgono con le
istanze (il registro dice quante) e con le voci di tipo `categoria_oggetto` e `oggetto`.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0049'
down_revision = '0048'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPI_PRIMA = ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza',
              'titolo', 'creatura', 'dominio', 'categoria_skill')
TIPI_DOPO = TIPI_PRIMA + ('categoria_oggetto', 'oggetto')
TIPI_NUOVI = ('categoria_oggetto', 'oggetto')
SLOT = ("testa", "collo", "spalle", "mantello", "torso", "polsi", "mani", "cintura", "gambe", "piedi", "anello1",
        "anello2", "ninnolo1", "ninnolo2", "manoPrincipale", "manoSecondaria")
UN_PORTATORE = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"

# Stessi dati di app/oggetti.py (TASSONOMIA, SOTTO, MONETE): una revisione non importa l'app.
TASSONOMIA = (
    ("Equipaggiamento", ("Armi", "Armature", "Scudi", "Accessori", "Munizioni")),
    ("Consumabili", ("Pozioni", "Cibo e bevande", "Pergamene magiche", "Consumabili utilitari", "Tinture alchemiche")),
    ("Materiali", ("Risorse grezze", "Materiali raffinati", "Componenti di creature", "Componenti arcane")),
    ("Reagenti", ("Catalizzatori", "Polveri arcane", "Essenze elementali", "Incensi rituali", "Sigilli magici")),
    ("Strumenti", ("Strumenti di raccolta", "Strumenti di lavorazione")),
    ("Reliquie", ("Chiavi", "Sigilli", "Mappe", "Artefatti antichi")),
    ("Valori", ("Monete", "Lingotti monetari", "Voucher", "Contratti", "Licenze")),
    ("Arredi", ("Mobili", "Decorazioni", "Trofei", "Illuminazione", "Tappeti", "Librerie")),
    ("Pet Items", ("Uova", "Sigilli di evocazione", "Equipaggiamento per pet", "Cibo per pet", "Armature per mount")),
    ("Libri", ("Libri abilità", "Grimori", "Tomi", "Diari")),
)
SOTTO = (
    ("Armi", ("Armi a una mano", "Armi a due mani", "Armi ad asta", "Armi da tiro", "Armi da lancio", "Armi magiche")),
    ("Armature", ("Armature leggere", "Armature medie", "Armature pesanti")),
    ("Accessori", ("Anelli", "Collane", "Amuleti", "Bracciali", "Cinture", "Orecchini", "Talismani", "Mantelli",
                   "Spille")),
)
MONETE = (("Corona", 1.0, "La moneta d'oro dei regni: l'unità di conto del valore (D161)."),
          ("Scellino", 0.05, "La moneta minore."))
CATEGORIA_MONETE = "Monete"

# tabella → [(colonna, tipo, valore vuoto con cui torna nel downgrade)]
VUOTO_LISTA, VUOTO_OGGETTO = "[]", "{}"
COLONNE = [("corone", sa.Integer(), "0"), ("scellini", sa.Integer(), "0"), ("item_bonus", sa.JSON(), VUOTO_OGGETTO),
           ("equip", sa.JSON(), VUOTO_OGGETTO), ("inventory", sa.JSON(), VUOTO_LISTA)]

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("origine_voce_id", sa.Integer))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer))
fonte_statistica = sa.Table("fonte_statistica", md, sa.Column("id", sa.Integer, primary_key=True),
                            sa.Column("fonte_id", sa.Integer))
categoria_oggetto = sa.Table("categoria_oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
categoria_oggetto_genitore = sa.Table("categoria_oggetto_genitore", md,
                                      sa.Column("categoria_id", sa.Integer, primary_key=True),
                                      sa.Column("genitore_id", sa.Integer, primary_key=True))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("valore", sa.Float),
                   sa.Column("peso", sa.Float), sa.Column("impilabile", sa.Boolean))
oggetto_categoria = sa.Table("oggetto_categoria", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                             sa.Column("categoria_id", sa.Integer, primary_key=True))
oggetto_istanza = sa.Table("oggetto_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                           sa.Column("oggetto_id", sa.Integer), sa.Column("pg_id", sa.Integer),
                           sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
                           sa.Column("quantita", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))

TABELLE = ("oggetto_istanza", "oggetto_requisito", "oggetto_slot", "oggetto_categoria", "oggetto",
           "categoria_oggetto_genitore", "categoria_oggetto")  # in ordine di cancellazione


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


# ---------------------------------------------------------------- voce.tipo

def _tipi_ammessi(conn) -> str:
    for ck in sa.inspect(conn).get_check_constraints("voce"):
        if ck.get("name") == "ck_voce_tipo":
            return str(ck.get("sqltext") or "")
    return ""


def _ultimo_id(conn) -> int | None:
    return conn.scalar(sa.select(sa.func.max(voce.c.id)))


def _ripristina_ultimo_id(conn, ultimo: int | None) -> None:
    """Il contatore degli id di `voce` (AUTOINCREMENT, D113) non scende sotto `ultimo`: un id dato non si riusa."""
    if ultimo is None or conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == "voce"))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name="voce", seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == "voce").values(seq=ultimo))


def _tipi_voce(conn, tipi) -> None:
    """Il vincolo su `voce.tipo` diventa quello indicato: la tabella si ricostruisce, le righe restano."""
    seq = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == "voce")) \
        if conn.dialect.name == "sqlite" and sa.inspect(conn).has_table("sqlite_sequence") else None
    ultimo = max(x for x in (_ultimo_id(conn), seq, 0) if x is not None)
    with op.batch_alter_table('voce', schema=None, copy_from=_riflessa(conn, 'voce', sqlite_autoincrement=True),
                              recreate='always') as batch_op:
        batch_op.drop_constraint(batch_op.f('ck_voce_tipo'), type_='check')
        batch_op.create_check_constraint(batch_op.f('ck_voce_tipo'), _in('tipo', tipi))
    _ripristina_ultimo_id(conn, ultimo or None)


# ---------------------------------------------------------------- tabelle

def _crea_tabelle(conn) -> None:
    presenti = _tabelle(conn)
    if "categoria_oggetto" not in presenti:
        op.create_table(
            "categoria_oggetto",
            sa.Column("voce_id", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f("fk_categoria_oggetto_voce_id_voce")),
            sa.PrimaryKeyConstraint("voce_id", name=op.f("pk_categoria_oggetto")))
    if "categoria_oggetto_genitore" not in presenti:
        op.create_table(
            "categoria_oggetto_genitore",
            sa.Column("categoria_id", sa.Integer(), nullable=False),
            sa.Column("genitore_id", sa.Integer(), nullable=False),
            sa.CheckConstraint("categoria_id <> genitore_id", name=op.f("ck_categoria_oggetto_genitore_distinti")),
            sa.ForeignKeyConstraint(["categoria_id"], ["categoria_oggetto.voce_id"],
                                    name=op.f("fk_categoria_oggetto_genitore_categoria_id_categoria_oggetto"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["genitore_id"], ["categoria_oggetto.voce_id"],
                                    name=op.f("fk_categoria_oggetto_genitore_genitore_id_categoria_oggetto"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("categoria_id", "genitore_id", name=op.f("pk_categoria_oggetto_genitore")))
        with op.batch_alter_table("categoria_oggetto_genitore", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_categoria_oggetto_genitore_genitore_id"), ["genitore_id"], unique=False)
    if "oggetto" not in presenti:
        op.create_table(
            "oggetto",
            sa.Column("voce_id", sa.Integer(), nullable=False),
            sa.Column("valore", sa.Float(), nullable=True),
            sa.Column("peso", sa.Float(), nullable=True),
            sa.Column("durabilita_max", sa.Integer(), nullable=True),
            sa.Column("impilabile", sa.Boolean(), server_default="0", nullable=False),
            sa.Column("livello_richiesto", sa.Integer(), nullable=True),
            sa.CheckConstraint("valore IS NULL OR valore >= 0", name=op.f("ck_oggetto_valore")),
            sa.CheckConstraint("peso IS NULL OR peso >= 0", name=op.f("ck_oggetto_peso")),
            sa.CheckConstraint("durabilita_max IS NULL OR durabilita_max >= 1", name=op.f("ck_oggetto_durabilita_max")),
            sa.CheckConstraint("livello_richiesto IS NULL OR livello_richiesto >= 1",
                               name=op.f("ck_oggetto_livello_richiesto")),
            sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f("fk_oggetto_voce_id_voce")),
            sa.PrimaryKeyConstraint("voce_id", name=op.f("pk_oggetto")))
    if "oggetto_categoria" not in presenti:
        op.create_table(
            "oggetto_categoria",
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("categoria_id", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f("fk_oggetto_categoria_oggetto_id_oggetto"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["categoria_id"], ["categoria_oggetto.voce_id"],
                                    name=op.f("fk_oggetto_categoria_categoria_id_categoria_oggetto"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("oggetto_id", "categoria_id", name=op.f("pk_oggetto_categoria")))
        with op.batch_alter_table("oggetto_categoria", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_oggetto_categoria_categoria_id"), ["categoria_id"], unique=False)
    if "oggetto_slot" not in presenti:
        op.create_table(
            "oggetto_slot",
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("alternativa", sa.Integer(), nullable=False),
            sa.Column("slot", sa.String(length=20), nullable=False),
            sa.CheckConstraint("alternativa >= 1", name=op.f("ck_oggetto_slot_alternativa")),
            sa.CheckConstraint(_in("slot", SLOT), name=op.f("ck_oggetto_slot_slot")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f("fk_oggetto_slot_oggetto_id_oggetto"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("oggetto_id", "alternativa", "slot", name=op.f("pk_oggetto_slot")))
    if "oggetto_requisito" not in presenti:
        op.create_table(
            "oggetto_requisito",
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("statistica_id", sa.Integer(), nullable=False),
            sa.Column("valore", sa.Float(), nullable=False),
            sa.CheckConstraint("valore > 0", name=op.f("ck_oggetto_requisito_valore")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"],
                                    name=op.f("fk_oggetto_requisito_oggetto_id_oggetto"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["statistica_id"], ["statistica.voce_id"],
                                    name=op.f("fk_oggetto_requisito_statistica_id_statistica")),
            sa.PrimaryKeyConstraint("oggetto_id", "statistica_id", name=op.f("pk_oggetto_requisito")))
        with op.batch_alter_table("oggetto_requisito", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_oggetto_requisito_statistica_id"), ["statistica_id"], unique=False)
    if "oggetto_istanza" not in presenti:
        op.create_table(
            "oggetto_istanza",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("oggetto_id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=True),
            sa.Column("npc_id", sa.Integer(), nullable=True),
            sa.Column("creatura_id", sa.Integer(), nullable=True),
            sa.Column("quantita", sa.Integer(), server_default="1", nullable=False),
            sa.Column("durabilita", sa.Integer(), nullable=True),
            sa.Column("alternativa", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.String(length=40), server_default="", nullable=False),
            sa.CheckConstraint(UN_PORTATORE, name=op.f("ck_oggetto_istanza_portatore")),
            sa.CheckConstraint("quantita >= 1", name=op.f("ck_oggetto_istanza_quantita")),
            sa.CheckConstraint("durabilita IS NULL OR durabilita >= 0", name=op.f("ck_oggetto_istanza_durabilita")),
            sa.CheckConstraint("alternativa IS NULL OR alternativa >= 1", name=op.f("ck_oggetto_istanza_alternativa")),
            sa.ForeignKeyConstraint(["oggetto_id"], ["oggetto.voce_id"], name=op.f("fk_oggetto_istanza_oggetto_id_oggetto")),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_oggetto_istanza_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_oggetto_istanza_npc_id_npcs"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["creatura_id"], ["creatura_istanza.id"],
                                    name=op.f("fk_oggetto_istanza_creatura_id_creatura_istanza"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_oggetto_istanza")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("oggetto_istanza", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_oggetto_istanza_oggetto_id"), ["oggetto_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_oggetto_istanza_pg_id"), ["pg_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_oggetto_istanza_npc_id"), ["npc_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_oggetto_istanza_creatura_id"), ["creatura_id"], unique=False)


# ---------------------------------------------------------------- seed

def _nuova_voce(conn, tipo: str, nome: str, descrizione: str | None, ora: str) -> int:
    """La voce con quel nome, se c'è già (stesso tipo), altrimenti nuova e definita."""
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.sottotipo == "",
                                                 voce.c.nome_norm == norm(nome)))
    if vid is not None:
        return vid
    return conn.execute(voce.insert().values(tipo=tipo, sottotipo="", nome=nome, nome_norm=norm(nome),
                                             descrizione=descrizione, stato="definita", created_at=ora,
                                             updated_at=ora, version=1)).inserted_primary_key[0]


def semina(conn) -> dict[str, int]:
    """La tassonomia (D159, D169) e le monete (D161), solo se il catalogo degli oggetti è vuoto. {cosa: quante}."""
    fatte = {"categorie": 0, "monete": 0}
    ora = _ora()
    ids: dict[str, int] = {}
    if not conn.scalar(sa.select(sa.func.count()).select_from(categoria_oggetto)):
        def categoria(nome: str, genitore: int | None) -> int:
            cid = _nuova_voce(conn, "categoria_oggetto", nome, None, ora)
            conn.execute(categoria_oggetto.insert().values(voce_id=cid))
            if genitore is not None:
                conn.execute(categoria_oggetto_genitore.insert().values(categoria_id=cid, genitore_id=genitore))
            fatte["categorie"] += 1
            return cid
        for macro, figli in TASSONOMIA:
            ids[macro] = categoria(macro, None)
            for f in figli:
                ids[f] = categoria(f, ids[macro])
        for padre, figli in SOTTO:
            for f in figli:
                ids[f] = categoria(f, ids[padre])
    if not conn.scalar(sa.select(sa.func.count()).select_from(oggetto)):
        monete = ids.get(CATEGORIA_MONETE) or conn.scalar(
            sa.select(voce.c.id).join(categoria_oggetto, categoria_oggetto.c.voce_id == voce.c.id)
            .where(voce.c.nome_norm == norm(CATEGORIA_MONETE)))
        for nome, valore, descr in MONETE:
            oid = _nuova_voce(conn, "oggetto", nome, descr, ora)
            conn.execute(oggetto.insert().values(voce_id=oid, valore=valore, peso=None, impilabile=True))
            if monete is not None:
                conn.execute(oggetto_categoria.insert().values(oggetto_id=oid, categoria_id=monete))
            fatte["monete"] += 1
    return fatte


# ---------------------------------------------------------------- contrazione di `characters`

def _pieno(v) -> bool:
    return v not in (None, "", [], {}, 0)


def quante_scritte(conn) -> dict[str, int]:
    """Per ogni colonna che sparisce, quante schede vi avevano qualcosa (una lista o un valore non vuoto, non zero)."""
    presenti = _colonne(conn, "characters")
    out = {}
    for c, tipo, _ in COLONNE:
        if c not in presenti:
            continue
        t = sa.Table("characters", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True), sa.Column(c, tipo))
        valori = [v for (v,) in conn.execute(sa.select(t.c[c])).all()]
        if c == "equip":  # i tre valori scritti a mano (difesa, difesa magica, blocco): 0 vuol dire «nessuno»
            valori = [v for v in valori if isinstance(v, dict) and any(_pieno(x) for x in v.values())]
        out[c] = sum(1 for v in valori if _pieno(v))
    return out


def upgrade() -> None:
    conn = op.get_bind()
    if "'oggetto'" not in _tipi_ammessi(conn):
        _tipi_voce(conn, TIPI_DOPO)
    _crea_tabelle(conn)
    fatte = semina(conn)
    if any(fatte.values()):
        log.info("Oggetti (0049): %s categorie e %s monete nel catalogo (D159, D169, D161). Lo Scellino vale 1/20 di "
                 "corona: seed provvisorio (D26), il Master lo corregge.", fatte["categorie"], fatte["monete"])
    if "characters" not in _tabelle(conn):
        return
    presenti = _colonne(conn, "characters")
    via = [c for c, _, _ in COLONNE if c in presenti]
    if not via:
        return
    for c, n in quante_scritte(conn).items():
        if n:
            log.warning("Contrazione (D161, D59): characters.%s aveva un valore su %s schede. Si perde: resta nella "
                        "copia del database fatta prima della migrazione. Gli oggetti si ridanno dal catalogo.", c, n)
    with op.batch_alter_table("characters", schema=None, copy_from=_riflessa(conn, "characters"),
                              recreate='always') as batch_op:
        for c in via:
            batch_op.drop_column(c)


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    # Le colonne tornano vuote, con i vincoli di prima: NOT NULL e nessun valore predefinito nel database (il
    # predefinito serve solo a riempire le righe che ci sono, poi si toglie). I dati non tornano.
    if "characters" in tabelle:
        presenti = _colonne(conn, "characters")
        mancanti = [x for x in COLONNE if x[0] not in presenti]
        if mancanti:
            with op.batch_alter_table("characters", schema=None, copy_from=_riflessa(conn, "characters"),
                                      recreate='always') as batch_op:
                for c, tipo, vuoto in mancanti:
                    batch_op.add_column(sa.Column(c, tipo, nullable=False, server_default=vuoto))
            with op.batch_alter_table("characters", schema=None, copy_from=_riflessa(conn, "characters"),
                                      recreate='always') as batch_op:
                for c, tipo, _ in mancanti:
                    batch_op.alter_column(c, existing_type=tipo, existing_nullable=False, server_default=None)
    if "oggetto_istanza" in tabelle:
        n = conn.scalar(sa.select(sa.func.count()).select_from(oggetto_istanza)) or 0
        if n:
            log.warning("Oggetti (0049): %s istanze di oggetti si perdono (il programma di prima ha l'inventario "
                        "scritto sulla scheda).", n)
    for t in TABELLE:
        if t in tabelle:
            op.drop_table(t)
    ids = sa.select(voce.c.id).where(voce.c.tipo.in_(TIPI_NUOVI))
    if "concessione" in tabelle:
        n = conn.execute(sa.delete(concessione).where(sa.or_(concessione.c.fonte_id.in_(ids),
                                                             concessione.c.oggetto_id.in_(ids)))).rowcount
        if n:
            log.warning("Oggetti (0049): %s concessioni di o verso un oggetto si tolgono.", n)
    if "fonte_statistica" in tabelle:
        conn.execute(sa.delete(fonte_statistica).where(fonte_statistica.c.fonte_id.in_(ids)))
    conn.execute(sa.update(status_istanza).where(status_istanza.c.origine_voce_id.in_(ids)).values(origine_voce_id=None))
    conn.execute(sa.delete(voce_alias).where(voce_alias.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id.in_(ids)))
    conn.execute(sa.delete(voce).where(voce.c.tipo.in_(TIPI_NUOVI)))
    if "'oggetto'" in _tipi_ammessi(conn):
        _tipi_voce(conn, TIPI_PRIMA)
