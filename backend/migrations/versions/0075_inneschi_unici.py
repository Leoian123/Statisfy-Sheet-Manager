"""Un innesco solo per tutti i sistemi (D358; scelte tecniche 4550–4569).

Revisione 0075 (precedente: 0074).
- **La tabella unica `innesco`**: quando scatta (`prossima_ora`), ogni quanto (`ogni_s`), attivo o fermo, il testo,
  chi lo possiede per id (un'organizzazione `regno_id`, un vassallaggio `vassallaggio_id` o un PG `pg_id`: uno solo),
  la missione da proporre, e l'effetto: un'**azione** (`azione`, il nome di un tipo di azione dell'app) con i suoi
  dati verso un'entità per id (il bersaglio `bersaglio_npc_id` | `bersaglio_dio_id` | `bersaglio_regno_id`, `delta`;
  la misura `misura_id`, `percentuale` | `quantita`). Il nome dell'azione non ha un CHECK: un tipo di azione nuovo
  non ricostruisce la tabella (scelta 4552).
- **La conversione**: ogni riga di `innesco_regno` diventa un innesco con lo **stesso id** (la storia dei regni,
  `regno_evento.innesco_id`, continua a indicarlo): `dovuto` se è di un vassallaggio (il contratto, D306), `avviso`
  se è di un regno (D302). Ogni riga di `innesco_reputazione` diventa un innesco `reputazione` del PG verso lo stesso
  bersaglio, con un id nuovo (dopo quelli dei regni). `regno_evento.innesco_id` indica `innesco`. Poi le due tabelle
  di prima si tolgono.

Idempotente: ogni passo solo se serve (la conversione solo finché le tabelle di prima ci sono).

Tornando indietro: gli inneschi `avviso` e `dovuto` di un'organizzazione o di un vassallaggio tornano in
`innesco_regno` con lo stesso id; quelli `reputazione` in `innesco_reputazione`; gli altri (un `avviso` di un PG, i
tipi di azione arrivati dopo) si perdono (registro). La storia dei regni torna a indicare `innesco_regno` (vuota dove
l'innesco si è perso).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0075'
down_revision = '0074'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

T = "innesco"
VECCHIA_REGNI = "innesco_regno"
VECCHIA_REPUTAZIONE = "innesco_reputazione"

md = sa.MetaData()
innesco = sa.Table(
    T, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("azione", sa.String),
    sa.Column("regno_id", sa.Integer), sa.Column("vassallaggio_id", sa.Integer), sa.Column("pg_id", sa.Integer),
    sa.Column("testo", sa.String), sa.Column("prossima_ora", sa.Integer), sa.Column("ogni_s", sa.Integer),
    sa.Column("attivo", sa.Boolean), sa.Column("missione_id", sa.Integer), sa.Column("bersaglio_npc_id", sa.Integer),
    sa.Column("bersaglio_dio_id", sa.Integer), sa.Column("bersaglio_regno_id", sa.Integer),
    sa.Column("delta", sa.Integer), sa.Column("misura_id", sa.Integer), sa.Column("percentuale", sa.Float),
    sa.Column("quantita", sa.Float))
innesco_regno = sa.Table(
    VECCHIA_REGNI, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno_id", sa.Integer),
    sa.Column("vassallaggio_id", sa.Integer), sa.Column("testo", sa.String), sa.Column("prossima_ora", sa.Integer),
    sa.Column("ogni_s", sa.Integer), sa.Column("attivo", sa.Boolean), sa.Column("misura_id", sa.Integer),
    sa.Column("percentuale", sa.Float), sa.Column("quantita", sa.Float), sa.Column("missione_id", sa.Integer))
innesco_reputazione = sa.Table(
    VECCHIA_REPUTAZIONE, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
    sa.Column("npc_id", sa.Integer), sa.Column("dio_id", sa.Integer), sa.Column("regno_id", sa.Integer),
    sa.Column("delta", sa.Integer), sa.Column("testo", sa.String), sa.Column("prossima_ora", sa.Integer),
    sa.Column("ogni_s", sa.Integer), sa.Column("attivo", sa.Boolean))
regno_evento = sa.Table("regno_evento", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("innesco_id", sa.Integer))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0075", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R68 = _revisione("0068_regni_risposte.py")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _fk_di(conn, tabella: str, colonna: str) -> str | None:
    """La tabella che la colonna indica (None se nessuna)."""
    for f in sa.inspect(conn).get_foreign_keys(tabella):
        if f["constrained_columns"] == [colonna]:
            return f["referred_table"]
    return None


# ---------------------------------------------------------------- lo schema

def crea_innesco(conn) -> None:
    if T in _tabelle(conn):
        return
    op.create_table(
        T, R67._id(), sa.Column("azione", sa.String(length=30), nullable=False),
        R67._int("regno_id"), R67._int("vassallaggio_id"), R67._int("pg_id"), R67._str("testo", 500),
        R67._int("prossima_ora", False), R67._int("ogni_s"), R67._vero("attivo", "1"), R67._int("missione_id"),
        R67._int("bersaglio_npc_id"), R67._int("bersaglio_dio_id"), R67._int("bersaglio_regno_id"),
        R67._int("delta"), R67._int("misura_id"), R67._num("percentuale"), R67._num("quantita"),
        R67._ck(T, "bersaglio", "(bersaglio_npc_id IS NOT NULL) + (bersaglio_dio_id IS NOT NULL) + "
                                "(bersaglio_regno_id IS NOT NULL) <= 1"),
        R67._ck(T, "delta", "delta IS NULL OR delta <> 0"),
        R67._ck(T, "dovuto", "(percentuale IS NULL) OR (quantita IS NULL)"),
        R67._ck(T, "ogni_s", "ogni_s IS NULL OR ogni_s > 0"),
        R67._ck(T, "proprietario", "(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) + (pg_id IS NOT NULL) = 1"),
        R67._fk(T, "bersaglio_dio_id", "dio", "voce_id", "CASCADE"),
        R67._fk(T, "bersaglio_npc_id", "npcs", ondelete="CASCADE"),
        R67._fk(T, "bersaglio_regno_id", "regno", "voce_id", "CASCADE"),
        R67._fk(T, "missione_id", "missione", ondelete="SET NULL"), R67._fk(T, "misura_id", "voce"),
        R67._fk(T, "pg_id", "characters", ondelete="CASCADE"),
        R67._fk(T, "regno_id", "regno", "voce_id", "CASCADE"),
        R67._fk(T, "vassallaggio_id", "vassallaggio", ondelete="CASCADE"), R67._pk(T), sqlite_autoincrement=True)
    R67._indici(T, "pg_id", "regno_id", "vassallaggio_id")


def _storia_verso(conn, verso: str) -> None:
    """`regno_evento.innesco_id` indica `verso` (SET NULL), se non lo fa già."""
    if "regno_evento" not in _tabelle(conn):
        return
    prima = _fk_di(conn, "regno_evento", "innesco_id")
    if prima == verso:
        return
    with R68._Ricostruita(conn, "regno_evento") as b:
        if prima is not None:
            b.drop_constraint(b.f(f"fk_regno_evento_innesco_id_{prima}"), type_="foreignkey")
        b.create_foreign_key(b.f(f"fk_regno_evento_innesco_id_{verso}"), verso, ["innesco_id"], ["id"],
                             ondelete="SET NULL")


# ---------------------------------------------------------------- la conversione

def converti(conn) -> dict:
    """Le righe delle due tabelle di prima diventano inneschi (vedi in cima). {regni, contratti, reputazione}."""
    conti = {"regni": 0, "contratti": 0, "reputazione": 0}
    t = _tabelle(conn)
    if VECCHIA_REGNI in t:
        for r in conn.execute(sa.select(innesco_regno).order_by(innesco_regno.c.id)).all():
            if conn.scalar(sa.select(innesco.c.id).where(innesco.c.id == r.id)) is not None:
                continue
            contratto = r.vassallaggio_id is not None
            conn.execute(innesco.insert().values(
                id=r.id, azione="dovuto" if contratto else "avviso", regno_id=None if contratto else r.regno_id,
                vassallaggio_id=r.vassallaggio_id, pg_id=None, testo=r.testo or "", prossima_ora=r.prossima_ora,
                ogni_s=r.ogni_s, attivo=bool(r.attivo), missione_id=r.missione_id,
                misura_id=r.misura_id if contratto else None, percentuale=r.percentuale if contratto else None,
                quantita=r.quantita if contratto else None))
            conti["contratti" if contratto else "regni"] += 1
    if VECCHIA_REPUTAZIONE in t:
        for r in conn.execute(sa.select(innesco_reputazione).order_by(innesco_reputazione.c.id)).all():
            conn.execute(innesco.insert().values(
                azione="reputazione", pg_id=r.pg_id, testo=r.testo or "", prossima_ora=r.prossima_ora,
                ogni_s=r.ogni_s, attivo=bool(r.attivo), bersaglio_npc_id=r.npc_id, bersaglio_dio_id=r.dio_id,
                bersaglio_regno_id=r.regno_id, delta=r.delta))
            conti["reputazione"] += 1
    log.info("Revisione 0075: %s inneschi di regni, %s contratti di vassallaggio e %s inneschi di reputazione nella "
             "tabella unica.", conti["regni"], conti["contratti"], conti["reputazione"])
    return conti


def _togli(conn, nome: str, indici: tuple[str, ...]) -> None:
    if nome not in _tabelle(conn):
        return
    presenti = {i["name"] for i in sa.inspect(conn).get_indexes(nome)}
    for c in indici:
        if f"ix_{nome}_{c}" in presenti:
            op.drop_index(op.f(f"ix_{nome}_{c}"), table_name=nome)
    op.drop_table(nome)


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "regno" not in t or "vassallaggio" not in t or "characters" not in t:
        return
    crea_innesco(conn)
    if VECCHIA_REGNI in t or VECCHIA_REPUTAZIONE in t:
        converti(conn)
    _storia_verso(conn, T)
    _togli(conn, VECCHIA_REGNI, ("regno_id", "vassallaggio_id"))
    _togli(conn, VECCHIA_REPUTAZIONE, ("pg_id",))


# ---------------------------------------------------------------- indietro

def _crea_vecchie(conn) -> None:
    t = _tabelle(conn)
    if VECCHIA_REGNI not in t:
        R67._crea(VECCHIA_REGNI)
    if VECCHIA_REPUTAZIONE not in t:
        n = VECCHIA_REPUTAZIONE
        op.create_table(n, R67._id(), sa.Column("pg_id", sa.Integer(), nullable=False),
                        *[sa.Column(c, sa.Integer(), nullable=True) for c in ("npc_id", "dio_id", "regno_id")],
                        sa.Column("delta", sa.Integer(), nullable=False),
                        sa.Column("testo", sa.String(length=500), server_default="", nullable=False),
                        sa.Column("prossima_ora", sa.Integer(), nullable=False),
                        sa.Column("ogni_s", sa.Integer(), nullable=True),
                        sa.Column("attivo", sa.Boolean(), server_default="1", nullable=False),
                        R67._ck(n, "bersaglio", "(npc_id IS NOT NULL) + (dio_id IS NOT NULL) + (regno_id IS NOT NULL) = 1"),
                        R67._ck(n, "ogni_s", "ogni_s IS NULL OR ogni_s > 0"), R67._ck(n, "delta", "delta <> 0"),
                        R67._fk(n, "pg_id", "characters", ondelete="CASCADE"),
                        R67._fk(n, "npc_id", "npcs", ondelete="CASCADE"),
                        R67._fk(n, "dio_id", "dio", "voce_id", "CASCADE"),
                        R67._fk(n, "regno_id", "regno", "voce_id", "CASCADE"), R67._pk(n), sqlite_autoincrement=True)
        R67._indici(n, "pg_id")


def downgrade() -> None:
    conn = op.get_bind()
    if T not in _tabelle(conn):
        return
    _crea_vecchie(conn)
    tornati: set[int] = set()
    persi = 0
    for r in conn.execute(sa.select(innesco).order_by(innesco.c.id)).all():
        if r.azione in ("avviso", "dovuto") and (r.regno_id is not None or r.vassallaggio_id is not None):
            if conn.scalar(sa.select(innesco_regno.c.id).where(innesco_regno.c.id == r.id)) is None:
                conn.execute(innesco_regno.insert().values(
                    id=r.id, regno_id=r.regno_id, vassallaggio_id=r.vassallaggio_id, testo=r.testo or "",
                    prossima_ora=r.prossima_ora, ogni_s=r.ogni_s, attivo=bool(r.attivo), misura_id=r.misura_id,
                    percentuale=r.percentuale, quantita=r.quantita, missione_id=r.missione_id))
            tornati.add(r.id)
        elif (r.azione == "reputazione" and r.pg_id is not None and r.delta
              and (r.bersaglio_npc_id, r.bersaglio_dio_id, r.bersaglio_regno_id) != (None, None, None)):
            conn.execute(innesco_reputazione.insert().values(
                pg_id=r.pg_id, npc_id=r.bersaglio_npc_id, dio_id=r.bersaglio_dio_id, regno_id=r.bersaglio_regno_id,
                delta=r.delta, testo=r.testo or "", prossima_ora=r.prossima_ora, ogni_s=r.ogni_s,
                attivo=bool(r.attivo)))
        else:
            persi += 1
            log.warning("Revisione 0075 indietro: l'innesco %s («%s», azione %s) non ha una tabella di prima e si "
                        "perde.", r.id, r.testo, r.azione)
    if persi:
        log.warning("Revisione 0075 indietro: %s inneschi persi.", persi)
    if "regno_evento" in _tabelle(conn):
        conn.execute(sa.update(regno_evento).where(regno_evento.c.innesco_id.is_not(None),
                                                   regno_evento.c.innesco_id.not_in(tornati or [-1]))
                     .values(innesco_id=None))
    _storia_verso(conn, VECCHIA_REGNI)
    _togli(conn, T, ("pg_id", "regno_id", "vassallaggio_id"))
