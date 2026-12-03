"""Pacchetto C: la portata (D192), il danno e la cura a turno di una passiva fuori dagli scontri (D198), le varianti
di un miracolo come fonti (D199, D200; scelte tecniche 3450–3549).

Revisione 0054 (precedente: 0053).

- **Espandi**
  - `abilita_dato.abilita_indicata_id` (D192, D121): il dato del comportamento «portata» di un'abilità passiva, le
    abilità del catalogo che raggiungono chi la possiede ovunque si trovi (foreign key verso `abilita`). Il CHECK
    `un_dato` conta anche lei: esattamente uno dei sette.
  - `pg_abilita.scatto_s` (D198, 0): i secondi dall'ultimo scatto del danno o della cura a turno di un'abilità
    passiva fuori dagli scontri, come `status_istanza.scatto_s` per uno status perenne (D48).
- **Trasforma** (D113 con D199, D200: la scelta 3391 finisce): ogni variante di un miracolo rimasta una meccanica
  sull'istanza (usava la potenza o infliggeva danno) diventa una fonte, come la 0053 ha fatto con le altre. Nasce
  l'abilità passiva «‹Miracolo›: variante di ‹personaggio›» con la meccanica che la variante aggiungeva e la condizione
  «usando quel miracolo o un suo discendente»; il personaggio riceve la sua istanza. Il tipo di danno dei suoi effetti
  diventa quello che l'istanza dava loro (il dominio del dio del miracolo: prima lo imponeva la lettura), scritto
  sulla passiva: d'ora in poi resta quello (D200). L'effetto con base `potenza` usa la potenza del miracolo in uso
  (D199). Né il seed né i dati veri ne hanno (D59).

Tornando indietro (`downgrade`):
- una variante di un miracolo che concede una passiva con la potenza o con un danno torna una meccanica sull'istanza
  (quella della passiva) e il personaggio perde l'istanza tenuta dalla variante; l'abilità resta nel catalogo;
- le righe del dato «portata» e il comportamento «portata» si tolgono, con il registro (il programma di prima non
  conosce la portata), poi le due colonne.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; idempotente; nessun SQL testuale.
"""
import copy
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0054'
down_revision = '0053'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

UN_DATO_PRIMA = ("(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) "
                 "+ (statistica_id IS NOT NULL) + (derivata IS NOT NULL) + (status_id IS NOT NULL) = 1")
UN_DATO = UN_DATO_PRIMA[:-4] + " + (abilita_indicata_id IS NOT NULL) = 1"
PORTATA = "portata"  # app/catalogo.py: il comportamento «portata» di un'abilità passiva (D192)
CAMPI_AGGIUNTA = ("effetti", "interazioni", "rider", "etichette")
OP_DANNO = ("danno", "danno_e_cura")
NOME_MAX = 120
PREFISSO = "voce:"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("creata_da", sa.Integer),
                sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer),
                   sa.Column("vale_usando_id", sa.Integer), sa.Column("dio_id", sa.Integer))
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("dominio_id", sa.Integer))
particolarita = sa.Table("particolarita", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("istanza_id", sa.Integer), sa.Column("tipo", sa.String), sa.Column("mech", sa.JSON),
                         sa.Column("concessa_da", sa.Integer), sa.Column("abilita_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer), sa.Column("grado", sa.Integer),
                      sa.Column("pct", sa.Float), sa.Column("cicli_chiusi", sa.Integer), sa.Column("usi", sa.Integer),
                      sa.Column("acquisita_at", sa.String), sa.Column("provvisoria", sa.Boolean),
                      sa.Column("particolarita_id", sa.Integer))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0053."""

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


def _effetti(m: dict):
    """Ogni effetto di una meccanica (dict), figli, interazioni e rider compresi."""
    def giu(effs):
        for e in effs or []:
            if isinstance(e, dict):
                yield e
                yield from giu(e.get("figli"))
    yield from giu(m.get("effetti"))
    yield from giu([i.get("effetto") for i in m.get("interazioni") or [] if isinstance(i, dict) and i.get("effetto")])
    yield from giu([r.get("effetto") for r in m.get("rider") or [] if isinstance(r, dict) and r.get("effetto")])


def _potenza_o_danno(mech: dict) -> bool:
    """La meccanica usa la potenza o infligge danno (ciò che la 0053 lasciava sull'istanza, scelta 3391)."""
    return any((e.get("formula") or {}).get("base") == "potenza" or (e.get("azione") or {}).get("op") in OP_DANNO
               for e in _effetti(mech))


def _col_dominio(mech: dict, dominio_id) -> dict:
    """La meccanica con il tipo di danno che l'istanza dava a ogni danno: il dominio del dio (D41, com'era)."""
    out = {"v": 1, "tipo": "passiva", **{c: list(mech.get(c) or []) for c in CAMPI_AGGIUNTA}}
    if dominio_id is None:
        return out
    out = copy.deepcopy(out)
    for e in _effetti(out):
        if isinstance(e.get("formula"), dict) and (e.get("azione") or {}).get("op") in OP_DANNO:
            e["formula"]["tipo"] = f"{PREFISSO}{dominio_id}"
    return out


# ---------------------------------------------------------------- le varianti di un miracolo come fonti (D199, D200)

def _converti_varianti(conn) -> None:
    righe = conn.execute(
        sa.select(particolarita.c.id, particolarita.c.mech, particolarita.c.concessa_da, pg_abilita.c.abilita_id,
                  pg_abilita.c.pg_id, pg_abilita.c.npc_id, voce.c.nome, dio.c.dominio_id)
        .join(pg_abilita, pg_abilita.c.id == particolarita.c.istanza_id).join(voce, voce.c.id == pg_abilita.c.abilita_id)
        .join(abilita, abilita.c.voce_id == pg_abilita.c.abilita_id)
        .outerjoin(dio, dio.c.voce_id == abilita.c.dio_id)
        .where(particolarita.c.tipo == "variante", particolarita.c.abilita_id.is_(None),
               abilita.c.sottotipo == "miracolo")
        .order_by(particolarita.c.id)).all()
    if not righe:
        return
    presi = {n for n, in conn.execute(sa.select(voce.c.nome_norm).where(voce.c.tipo == "abilita",
                                                                         voce.c.sottotipo == "passiva"))}
    ora = _ora()
    fatte = 0
    for pid, mech, concessa_da, nodo, pg_id, npc_id, nodo_nome, dominio_id in righe:
        mech = mech if isinstance(mech, dict) else {}
        if not any(mech.get(c) for c in CAMPI_AGGIUNTA):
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
        conn.execute(sa.insert(abilita).values(voce_id=vid, sottotipo="passiva", mech=_col_dominio(mech, dominio_id),
                                               mech_versione=1, vale_usando_id=nodo))
        conn.execute(sa.update(particolarita).where(particolarita.c.id == pid)
                     .values(abilita_id=vid, mech={"v": 1, **{c: [] for c in CAMPI_AGGIUNTA}}))
        conn.execute(sa.insert(pg_abilita).values(
            pg_id=pg_id, npc_id=npc_id, abilita_id=vid, grado=1, pct=0.0, cicli_chiusi=0, usi=0, acquisita_at=ora,
            provvisoria=False, particolarita_id=pid))
        fatte += 1
        log.warning("Variante %s (D199, D200): del miracolo «%s» → abilità passiva «%s» (id %s), che vale usando «%s».",
                    pid, nodo_nome, nome, vid, nodo_nome)
    if fatte:
        log.warning("Varianti di miracoli (D199, D200): %s convertite in abilità concesse.", fatte)


def _riporta_varianti(conn) -> None:
    miracolo = abilita.alias("miracolo")
    righe = conn.execute(
        sa.select(particolarita.c.id, abilita.c.mech)
        .join(abilita, abilita.c.voce_id == particolarita.c.abilita_id)
        .join(pg_abilita, pg_abilita.c.id == particolarita.c.istanza_id)
        .join(miracolo, miracolo.c.voce_id == pg_abilita.c.abilita_id)
        .where(particolarita.c.tipo == "variante", miracolo.c.sottotipo == "miracolo")).all()
    n = 0
    for pid, mech in righe:
        mech = mech if isinstance(mech, dict) else {}
        if not _potenza_o_danno(mech):
            continue
        conn.execute(sa.delete(pg_abilita).where(pg_abilita.c.particolarita_id == pid))
        conn.execute(sa.update(particolarita).where(particolarita.c.id == pid).values(
            abilita_id=None, mech={"v": 1, **{c: list(mech.get(c) or []) for c in CAMPI_AGGIUNTA}}))
        n += 1
    if n:
        log.warning("Varianti di miracoli (D199, D200): %s tornano una meccanica sull'istanza; le abilità che "
                    "concedevano restano nel catalogo.", n)


# ---------------------------------------------------------------- upgrade / downgrade

def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "abilita_dato" in t and "abilita_indicata_id" not in _colonne(conn, "abilita_dato"):
        with _Ricostruita(conn, "abilita_dato", auto=True) as b:
            b.add_column(sa.Column("abilita_indicata_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_abilita_dato_abilita_indicata_id_abilita"), "abilita",
                                 ["abilita_indicata_id"], ["voce_id"])
            b.drop_constraint(b.f("ck_abilita_dato_un_dato"), type_="check")
            b.create_check_constraint(b.f("ck_abilita_dato_un_dato"), UN_DATO)
    if "pg_abilita" in t and "scatto_s" not in _colonne(conn, "pg_abilita"):
        with _Ricostruita(conn, "pg_abilita", auto=True) as b:
            b.add_column(sa.Column("scatto_s", sa.Integer(), nullable=False, server_default="0"))
    if {"particolarita", "pg_abilita", "abilita"} <= t:
        _converti_varianti(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if {"particolarita", "pg_abilita", "abilita"} <= t:
        _riporta_varianti(conn)
    if "pg_abilita" in t and "scatto_s" in _colonne(conn, "pg_abilita"):
        with _Ricostruita(conn, "pg_abilita", auto=True) as b:
            b.drop_column("scatto_s")
    if "abilita_dato" in t and "abilita_indicata_id" in _colonne(conn, "abilita_dato"):
        dato = sa.Table("abilita_dato", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("abilita_indicata_id", sa.Integer))
        righe = conn.scalar(sa.select(sa.func.count()).select_from(dato).where(dato.c.abilita_indicata_id.is_not(None))) or 0
        if righe:
            log.warning("D192 (0054): %s righe del dato «portata» tolte (il programma di prima non conosce la "
                        "portata).", righe)
            conn.execute(sa.delete(dato).where(dato.c.abilita_indicata_id.is_not(None)))
        flag = sa.Table("voce_flag", sa.MetaData(), sa.Column("voce_id", sa.Integer), sa.Column("flag", sa.String))
        con = conn.scalar(sa.select(sa.func.count()).select_from(flag).where(flag.c.flag == PORTATA)) or 0
        if con:
            log.warning("D192 (0054): %s abilità perdono il comportamento «portata».", con)
            conn.execute(sa.delete(flag).where(flag.c.flag == PORTATA))
        with _Ricostruita(conn, "abilita_dato", auto=True) as b:
            b.drop_constraint(b.f("ck_abilita_dato_un_dato"), type_="check")
            b.drop_constraint(b.f("fk_abilita_dato_abilita_indicata_id_abilita"), type_="foreignkey")
            b.drop_column("abilita_indicata_id")
            b.create_check_constraint(b.f("ck_abilita_dato_un_dato"), UN_DATO_PRIMA)
