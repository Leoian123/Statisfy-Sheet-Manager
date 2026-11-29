"""Pacchetto B (flussi): il tempo per ogni portatore, l'incantesimo fra le richieste, la variante come fonte, la carica
sull'istanza di un oggetto (D6, D13, D15, D29, D73, D113, D125, D166; scelte tecniche 3350–3449).

Revisione 0053 (precedente: 0051; il pacchetto A può aggiungere la 0052, e all'unione le revisioni si ricuciono).

- **Espandi**
  - `pg_risorsa.massimo` (D15, D29, D125): il massimo di un esemplare di creatura, scritto dallo scontro. CHECK
    `massimo`: c'è solo per un esemplare, e non è negativo. Gli esemplari di prima restano senza: vale il valore
    attuale (app/risorse.py `dell_esemplare`).
  - `oggetto.uso_cariche`, `oggetto.uso_ricarica_s` (D166, D73): la carica sull'istanza e in quanti secondi torna.
    CHECK: le cariche solo con l'uso, la ricarica solo con le cariche.
  - `oggetto_istanza.cariche_spese` (0) e `oggetto_istanza.ricarica_s` (vuota): le cariche spese da una copia e il
    tempo che manca perché tornino.
  - `tickets`: il tipo di decisione `incantesimo` (D6, D13): la proposta di un incantesimo entra nel canale unico.
- **Trasforma**
  - Ogni richiesta di incantesimo ancora attiva (kind `incanto`, aperta o in esame) si chiude come `ritirata`, con
    la risposta che dice perché: si approvava con una rotta sua, che non c'è più. La bozza resta nella richiesta,
    da leggere; il giocatore la manda di nuovo dal wizard, e diventa una richiesta di decisione.
  - **Varianti come fonti** (D113): ogni variante che non concede ancora un'abilità diventa una fonte, come la 0034
    ha fatto con le specializzazioni. Nasce nel catalogo l'abilità passiva «‹Abilità›: variante di ‹personaggio›»
    (con un numero se il nome c'è già) con la meccanica che la variante aggiungeva e la condizione «usando quell'abilità
    o un suo discendente»; la variante la indica (`abilita_id`), la sua meccanica diventa vuota e il personaggio
    riceve l'istanza dell'abilità (`pg_abilita.particolarita_id`). **Resta com'era** la variante di un miracolo che
    usa la potenza o infligge danno (domanda aperta all'autore: app/pg_abilita.py `resta_sull_istanza`).
- **Contrai**: `particolarita`, CHECK `abilita`: una specializzazione ha sempre la sua abilità (la variante può).

Tornando indietro (`downgrade`):
- le colonne e il tipo `incantesimo` si tolgono. Una richiesta `incantesimo` diventa una richiesta di contenuto
  (kind `contenuto`), con il suo testo: il programma di prima non sa deciderla;
- una variante convertita torna una meccanica sull'istanza (quella dell'abilità che concedeva) e il personaggio
  perde l'istanza tenuta dalla variante; l'abilità resta nel catalogo. Le richieste ritirate restano ritirate.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0053'
down_revision = '0051'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

CK_MASSIMO = "massimo IS NULL OR (creatura_id IS NOT NULL AND massimo >= 0)"
CK_USO_CARICHE = "uso_cariche IS NULL OR (uso_id IS NOT NULL AND uso_cariche >= 1)"
CK_USO_RICARICA = "uso_ricarica_s IS NULL OR (uso_cariche IS NOT NULL AND uso_ricarica_s >= 1)"
CK_SPESE = "cariche_spese >= 0"
CK_RICARICA = "ricarica_s IS NULL OR ricarica_s > 0"
TIPI_PRIMA = ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo',
              'class_up')
TIPI_DOPO = TIPI_PRIMA + ('incantesimo',)
CK_ABILITA_PRIMA = "(tipo = 'specializzazione') = (abilita_id IS NOT NULL)"
CK_ABILITA_DOPO = "tipo <> 'specializzazione' OR abilita_id IS NOT NULL"
CAMPI_AGGIUNTA = ("effetti", "interazioni", "rider", "etichette")
OP_DANNO = ("danno", "danno_e_cura")
NOME_MAX = 120
RITIRATA = ("Chiusa dalla revisione 0053 (D6, D13): la proposta di un incantesimo ora è una richiesta di decisione, "
            "che il Master accetta, accetta con modifiche o rifiuta. Rimanda la bozza dal wizard «Incantesimo».")

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("creata_da", sa.Integer),
                sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer),
                   sa.Column("vale_usando_id", sa.Integer))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("istanza_id", sa.Integer), sa.Column("tipo", sa.String), sa.Column("mech", sa.JSON),
                         sa.Column("concessa_da", sa.Integer), sa.Column("abilita_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer), sa.Column("grado", sa.Integer),
                      sa.Column("pct", sa.Float), sa.Column("cicli_chiusi", sa.Integer), sa.Column("usi", sa.Integer),
                      sa.Column("acquisita_at", sa.String), sa.Column("provvisoria", sa.Boolean),
                      sa.Column("particolarita_id", sa.Integer))
tickets = sa.Table("tickets", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("kind", sa.String),
                   sa.Column("status", sa.String), sa.Column("answer", sa.Text), sa.Column("decisione_tipo", sa.String),
                   sa.Column("closed_at", sa.String), sa.Column("updated_at", sa.String),
                   sa.Column("seen_by_author", sa.Boolean))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _in(col: str, valori) -> str:
    return f"{col} IN ({', '.join(repr(v) for v in valori)})"


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _vincoli(conn, tabella: str) -> dict[str, str]:
    return {c["name"]: c.get("sqltext") for c in sa.inspect(conn).get_check_constraints(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0034."""

    def __init__(self, conn, tabella: str, auto: bool = False):
        self.conn, self.tabella, self.auto = conn, tabella, auto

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


def _norm(testo: str) -> str:
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _effetti(effs):
    for e in effs or []:
        if isinstance(e, dict):
            yield e
            yield from _effetti(e.get("figli"))


def _resta(sottotipo: str, mech: dict) -> bool:
    """La variante di un miracolo che usa la potenza o infligge danno resta sull'istanza (pg_abilita.resta_sull_istanza)."""
    if sottotipo != "miracolo":
        return False
    for e in _effetti(mech.get("effetti")):
        if (e.get("formula") or {}).get("base") == "potenza" or (e.get("azione") or {}).get("op") in OP_DANNO:
            return True
    return False


# ---------------------------------------------------------------- varianti come fonti (D113)

def _converti_varianti(conn) -> None:
    righe = conn.execute(
        sa.select(particolarita.c.id, particolarita.c.mech, particolarita.c.concessa_da, pg_abilita.c.abilita_id,
                  pg_abilita.c.pg_id, pg_abilita.c.npc_id, voce.c.nome, voce.c.sottotipo)
        .join(pg_abilita, pg_abilita.c.id == particolarita.c.istanza_id).join(voce, voce.c.id == pg_abilita.c.abilita_id)
        .where(particolarita.c.tipo == "variante", particolarita.c.abilita_id.is_(None))
        .order_by(particolarita.c.id)).all()
    if not righe:
        return
    presi = {n for n, in conn.execute(sa.select(voce.c.nome_norm).where(voce.c.tipo == "abilita",
                                                                         voce.c.sottotipo == "passiva"))}
    ora = _ora()
    fatte = restate = 0
    for pid, mech, concessa_da, nodo, pg_id, npc_id, nodo_nome, sottotipo in righe:
        mech = mech if isinstance(mech, dict) else {}
        if _resta(sottotipo, mech):
            restate += 1
            log.warning("Variante %s (D113): «%s» è un miracolo e la variante usa la potenza o infligge danno: resta "
                        "una meccanica sull'istanza (domanda aperta all'autore).", pid, nodo_nome)
            continue
        chi = conn.scalar(sa.select(characters.c.name).where(characters.c.id == pg_id)) if pg_id is not None else \
            conn.scalar(sa.select(npcs.c.name).where(npcs.c.id == npc_id))
        base = f"{nodo_nome}: variante di {chi or 'personaggio'}"[:NOME_MAX - 6]
        nome = next(n for n in (base if k == 1 else f"{base} ({k})" for k in range(1, 10 ** 6)) if _norm(n) not in presi)
        presi.add(_norm(nome))
        vid = conn.execute(sa.insert(voce).values(
            tipo="abilita", sottotipo="passiva", nome=nome, nome_norm=_norm(nome),
            descrizione=f"Variante di «{nodo_nome}» (D113): vale usando quell'abilità o un suo discendente.",
            stato="definita", creata_da=concessa_da, created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
        passiva = {"v": 1, "tipo": "passiva", **{c: list(mech.get(c) or []) for c in CAMPI_AGGIUNTA}}
        conn.execute(sa.insert(abilita).values(voce_id=vid, sottotipo="passiva", mech=passiva, mech_versione=1,
                                               vale_usando_id=nodo))
        conn.execute(sa.update(particolarita).where(particolarita.c.id == pid)
                     .values(abilita_id=vid, mech={"v": 1, **{c: [] for c in CAMPI_AGGIUNTA}}))
        conn.execute(sa.insert(pg_abilita).values(
            pg_id=pg_id, npc_id=npc_id, abilita_id=vid, grado=1, pct=0.0, cicli_chiusi=0, usi=0, acquisita_at=ora,
            provvisoria=False, particolarita_id=pid))
        fatte += 1
        log.warning("Variante %s (D113): di «%s» → abilità passiva «%s» (id %s), che vale usando «%s».", pid, nodo_nome,
                    nome, vid, nodo_nome)
    log.warning("Varianti (D113): %s convertite in abilità concesse, %s restano sull'istanza.", fatte, restate)


def _riporta_varianti(conn) -> None:
    righe = conn.execute(sa.select(particolarita.c.id, particolarita.c.abilita_id, abilita.c.mech)
                         .join(abilita, abilita.c.voce_id == particolarita.c.abilita_id)
                         .where(particolarita.c.tipo == "variante")).all()
    for pid, aid, mech in righe:
        mech = mech if isinstance(mech, dict) else {}
        conn.execute(sa.delete(pg_abilita).where(pg_abilita.c.particolarita_id == pid))
        conn.execute(sa.update(particolarita).where(particolarita.c.id == pid).values(
            abilita_id=None, mech={"v": 1, **{c: list(mech.get(c) or []) for c in CAMPI_AGGIUNTA}}))
    if righe:
        log.warning("Varianti (D113): %s tornano una meccanica sull'istanza; le abilità che concedevano restano nel "
                    "catalogo.", len(righe))


# ---------------------------------------------------------------- upgrade / downgrade

def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "pg_risorsa" in t and "massimo" not in _colonne(conn, "pg_risorsa"):
        with _Ricostruita(conn, "pg_risorsa") as b:
            b.add_column(sa.Column("massimo", sa.Float(), nullable=True))
            b.create_check_constraint(b.f("ck_pg_risorsa_massimo"), CK_MASSIMO)
    if "oggetto" in t and "uso_cariche" not in _colonne(conn, "oggetto"):
        with _Ricostruita(conn, "oggetto") as b:
            b.add_column(sa.Column("uso_cariche", sa.Integer(), nullable=True))
            b.add_column(sa.Column("uso_ricarica_s", sa.Float(), nullable=True))
            b.create_check_constraint(b.f("ck_oggetto_uso_cariche"), CK_USO_CARICHE)
            b.create_check_constraint(b.f("ck_oggetto_uso_ricarica_s"), CK_USO_RICARICA)
    if "oggetto_istanza" in t and "cariche_spese" not in _colonne(conn, "oggetto_istanza"):
        with _Ricostruita(conn, "oggetto_istanza", auto=True) as b:
            b.add_column(sa.Column("cariche_spese", sa.Integer(), nullable=False, server_default="0"))
            b.add_column(sa.Column("ricarica_s", sa.Float(), nullable=True))
            b.create_check_constraint(b.f("ck_oggetto_istanza_cariche_spese"), CK_SPESE)
            b.create_check_constraint(b.f("ck_oggetto_istanza_ricarica_s"), CK_RICARICA)
    if "tickets" in t:
        if "'incantesimo'" not in str(_vincoli(conn, "tickets").get("ck_tickets_decisione_tipo") or ""):
            with _Ricostruita(conn, "tickets") as b:
                b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
                b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                          "decisione_tipo IS NULL OR " + _in("decisione_tipo", TIPI_DOPO))
        ora = _ora()
        n = conn.execute(sa.update(tickets).where(tickets.c.kind == "incanto",
                                                  tickets.c.status.in_(("aperta", "in_esame")))
                         .values(status="ritirata", answer=RITIRATA, closed_at=ora, updated_at=ora,
                                 seen_by_author=False)).rowcount
        if n:
            log.warning("Richieste di incantesimo (D6, D13): %s ancora attive chiuse come «ritirate»; la bozza resta "
                        "da leggere.", n)
    if "particolarita" in t:
        # prima il vincolo nuovo (una variante può indicare un'abilità), poi la conversione
        if str(_vincoli(conn, "particolarita").get("ck_particolarita_abilita") or "") != CK_ABILITA_DOPO:
            with _Ricostruita(conn, "particolarita", auto=True) as b:
                if "ck_particolarita_abilita" in _vincoli(conn, "particolarita"):
                    b.drop_constraint(b.f("ck_particolarita_abilita"), type_="check")
                b.create_check_constraint(b.f("ck_particolarita_abilita"), CK_ABILITA_DOPO)
        _converti_varianti(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "particolarita" in t and str(_vincoli(conn, "particolarita").get("ck_particolarita_abilita") or "") != CK_ABILITA_PRIMA:
        _riporta_varianti(conn)
        with _Ricostruita(conn, "particolarita", auto=True) as b:
            if "ck_particolarita_abilita" in _vincoli(conn, "particolarita"):
                b.drop_constraint(b.f("ck_particolarita_abilita"), type_="check")
            b.create_check_constraint(b.f("ck_particolarita_abilita"), CK_ABILITA_PRIMA)
    if "tickets" in t and "'incantesimo'" in str(_vincoli(conn, "tickets").get("ck_tickets_decisione_tipo") or ""):
        n = conn.execute(sa.update(tickets).where(tickets.c.decisione_tipo == "incantesimo")
                         .values(kind="contenuto", decisione_tipo=None)).rowcount
        if n:
            log.warning("Richieste di incantesimo: %s diventano richieste di contenuto (il programma di prima non sa "
                        "deciderle).", n)
        with _Ricostruita(conn, "tickets") as b:
            b.drop_constraint(b.f("ck_tickets_decisione_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_tickets_decisione_tipo"),
                                      "decisione_tipo IS NULL OR " + _in("decisione_tipo", TIPI_PRIMA))
    if "oggetto_istanza" in t and "cariche_spese" in _colonne(conn, "oggetto_istanza"):
        with _Ricostruita(conn, "oggetto_istanza", auto=True) as b:
            b.drop_constraint(b.f("ck_oggetto_istanza_cariche_spese"), type_="check")
            b.drop_constraint(b.f("ck_oggetto_istanza_ricarica_s"), type_="check")
            b.drop_column("cariche_spese")
            b.drop_column("ricarica_s")
    if "oggetto" in t and "uso_cariche" in _colonne(conn, "oggetto"):
        with _Ricostruita(conn, "oggetto") as b:
            b.drop_constraint(b.f("ck_oggetto_uso_ricarica_s"), type_="check")
            b.drop_constraint(b.f("ck_oggetto_uso_cariche"), type_="check")
            b.drop_column("uso_ricarica_s")
            b.drop_column("uso_cariche")
    if "pg_risorsa" in t and "massimo" in _colonne(conn, "pg_risorsa"):
        with _Ricostruita(conn, "pg_risorsa") as b:
            b.drop_constraint(b.f("ck_pg_risorsa_massimo"), type_="check")
            b.drop_column("massimo")
