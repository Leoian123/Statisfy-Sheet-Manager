"""I regni, le risposte del 02/12 (D309–D318; scelte tecniche 4082–4099).

Revisione 0068 (precedente: 0067).
- **I culti con la quota (D314)**: tabella nuova `regno_culto` (un dio e la sua quota su cento, come i popoli); il
  culto maggioritario emerge dalla quota più alta, quindi `regno.culto_id` se ne va: il culto che c'era diventa un
  culto con quota 100.
- **Baratto e moneta non definita (D311)**: `regno.baratto` (una scelta del regno). Una moneta vuota prima voleva dire
  baratto: lo resta per ogni regno, tranne quelli del seme per cui l'autore non ha detto baratto (Libertaria,
  Eldermoor, Raijin, Traysimos), che diventano «non definita» (= la corona di Valeria).
- **La missione di un regno (D310, D274)**: `missione_partecipazione.regno_id` (il regno come titolare, nello stesso
  vincolo `titolare` del PG e del gruppo) e `missione_offerta.a_regno_id` (il regno come destinatario di un'offerta,
  nel vincolo `destinatario`).
- **Il seme di prima diventa quello nuovo** (solo le righe ancora uguali al seme di prima: ciò che il Master ha
  cambiato resta com'è): Mysteria usa la corona (D312: la «Corona di Mysteria» si archivia se nessun regno la usa
  più); i seggi di Mysteria prendono i nomi delle casate (D317: 7 con un nome e 4 da nominare; il dodicesimo seggio,
  vuoto, si toglie: Aureus è in esilio); i mandati degli arcialchimisti di Valheim valgono 7 anni da 360 giorni
  (D315); le sette torri di Valheim diventano possedimenti (D309, con la funzione della 0067: un dato e un caricatore
  soli).

Idempotente: ogni tabella e colonna si crea o si toglie solo se serve; i dati si cambiano solo se sono ancora quelli
del seme di prima; le torri si seminano solo se Valheim non ne ha.

Tornando indietro: `regno.culto_id` torna con il culto maggioritario (gli altri culti si perdono, con il registro);
il baratto torna a essere «nessuna moneta» (una moneta non definita si leggerà come baratto, con il registro); le
partecipazioni aperte di un regno si chiudono senza finale e tutte perdono il regno (resta il nome), le offerte a un
regno si tolgono, con il registro. Il seme nuovo resta: nomi dei seggi, torri, monete sono dati validi anche prima.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0068'
down_revision = '0067'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

GIORNO = 86400
MANDATO_PRIMA, MANDATO_DOPO = 7 * 365 * GIORNO, 7 * 360 * GIORNO  # D315
NON_DEFINITA = ("libertaria", "eldermoor", "raijin", "traysimos")  # D311: nessuna moneta, e l'autore non dice baratto
ROMANI = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII")
TITOLARE_PRIMA = ("(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) = 1 OR "
                  "(stato = 'chiusa' AND pg_id IS NULL AND gruppo_id IS NULL)")
TITOLARE_DOPO = ("(pg_id IS NOT NULL) + (gruppo_id IS NOT NULL) + (regno_id IS NOT NULL) = 1 OR "
                 "(stato = 'chiusa' AND pg_id IS NULL AND gruppo_id IS NULL AND regno_id IS NULL)")
DESTINATARIO_PRIMA = "(a_pg_id IS NOT NULL) + (a_gruppo_id IS NOT NULL) = 1"
DESTINATARIO_DOPO = "(a_pg_id IS NOT NULL) + (a_gruppo_id IS NOT NULL) + (a_regno_id IS NOT NULL) = 1"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String), sa.Column("stato", sa.String),
                sa.Column("updated_at", sa.String))
regno = sa.Table("regno", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
                 sa.Column("culto_id", sa.Integer), sa.Column("moneta_id", sa.Integer), sa.Column("baratto", sa.Boolean))
culto = sa.Table("regno_culto", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno_id", sa.Integer),
                 sa.Column("dio_id", sa.Integer), sa.Column("quota", sa.Integer))
cambio = sa.Table("regno_cambio", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno_id", sa.Integer),
                  sa.Column("moneta_id", sa.Integer), sa.Column("in_moneta_id", sa.Integer), sa.Column("tasso", sa.Float))
seggio = sa.Table("seggio", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno_id", sa.Integer),
                  sa.Column("nome", sa.String), sa.Column("descrizione", sa.Text), sa.Column("mandato_s", sa.Integer),
                  sa.Column("pg_id", sa.Integer), sa.Column("npc_id", sa.Integer), sa.Column("ordine", sa.Integer),
                  sa.Column("insediato_ora", sa.Integer))
elettore = sa.Table("seggio_elettore", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("seggio_id", sa.Integer), sa.Column("elettore_seggio_id", sa.Integer))
possedimento = sa.Table("possedimento", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("nome", sa.String), sa.Column("tipo_id", sa.Integer), sa.Column("regno_id", sa.Integer),
                        sa.Column("amm_seggio_id", sa.Integer))
evento = sa.Table("regno_evento", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("seggio_id", sa.Integer))
partecipazione = sa.Table("missione_partecipazione", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("regno_id", sa.Integer), sa.Column("stato", sa.String),
                          sa.Column("chiusa_at", sa.String))
offerta = sa.Table("missione_offerta", md, sa.Column("id", sa.Integer, primary_key=True),
                   sa.Column("a_regno_id", sa.Integer))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _revisione_0067():
    """La 0067, per il suo seme (`MONDO`, `semina_torri`): un dato e un caricatore soli (scelta 4002)."""
    percorso = Path(__file__).resolve().parent / "0067_regni.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0067_da_0068", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0063."""

    def __init__(self, conn, tabella: str, autoincremento: bool = True):
        self.conn, self.tabella, self.autoincremento = conn, tabella, autoincremento

    def _seq(self):
        if self.conn.dialect.name != "sqlite" or not sa.inspect(self.conn).has_table("sqlite_sequence"):
            return None
        return self.conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == self.tabella))

    def __enter__(self):
        self.ultimo = self._seq() if self.autoincremento else None
        kw = {"sqlite_autoincrement": True} if self.autoincremento else {}
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, **kw)
        self.batch = op.batch_alter_table(self.tabella, schema=None, copy_from=prima, recreate='always')
        return self.batch.__enter__()

    def __exit__(self, *exc):
        esito = self.batch.__exit__(*exc)
        if exc[0] is None and self.ultimo is not None:
            ora = self._seq()
            if ora is None:
                self.conn.execute(sa.insert(sqlite_sequence).values(name=self.tabella, seq=self.ultimo))
            elif ora < self.ultimo:
                self.conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == self.tabella)
                                  .values(seq=self.ultimo))
        return esito


def _ck(b, tabella: str, nome: str, testo: str) -> None:
    b.drop_constraint(b.f(f"ck_{tabella}_{nome}"), type_="check")
    b.create_check_constraint(b.f(f"ck_{tabella}_{nome}"), testo)


def _regno(conn, chiave: str):
    return conn.scalar(sa.select(regno.c.voce_id).where(regno.c.chiave == chiave))


def _oggetto(conn, nome: str):
    return conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "oggetto", voce.c.nome == nome))


# ---------------------------------------------------------------- avanti

def _culti_e_baratto(conn) -> None:
    """D314, D311: `regno_culto`; `regno.culto_id` diventa un culto con quota 100 e se ne va; `regno.baratto`."""
    if "regno_culto" not in _tabelle(conn):
        op.create_table(
            "regno_culto", sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("regno_id", sa.Integer(), nullable=False), sa.Column("dio_id", sa.Integer(), nullable=False),
            sa.Column("quota", sa.Integer(), nullable=False),
            sa.CheckConstraint("quota >= 1 AND quota <= 100", name=op.f("ck_regno_culto_quota")),
            sa.ForeignKeyConstraint(["dio_id"], ["dio.voce_id"], name=op.f("fk_regno_culto_dio_id_dio"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["regno_id"], ["regno.voce_id"], name=op.f("fk_regno_culto_regno_id_regno"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_regno_culto")),
            sa.UniqueConstraint("regno_id", "dio_id", name=op.f("uq_regno_culto_regno_id_dio_id")),
            sqlite_autoincrement=True)
        op.create_index(op.f("ix_regno_culto_dio_id"), "regno_culto", ["dio_id"], unique=False)
        op.create_index(op.f("ix_regno_culto_regno_id"), "regno_culto", ["regno_id"], unique=False)
    colonne = _colonne(conn, "regno")
    if "culto_id" in colonne:
        gia = set(conn.scalars(sa.select(culto.c.regno_id)))
        for rid, did in conn.execute(sa.select(regno.c.voce_id, regno.c.culto_id)
                                     .where(regno.c.culto_id.is_not(None))).all():
            if rid not in gia:
                conn.execute(culto.insert().values(regno_id=rid, dio_id=did, quota=100))
    if "culto_id" in colonne or "baratto" not in colonne:
        with _Ricostruita(conn, "regno", autoincremento=False) as b:
            if "culto_id" in colonne:
                b.drop_index(b.f("ix_regno_culto_id"))
                b.drop_constraint(b.f("fk_regno_culto_id_dio"), type_="foreignkey")
                b.drop_column("culto_id")
            if "baratto" not in colonne:
                b.add_column(sa.Column("baratto", sa.Boolean(), server_default="0", nullable=False))
        if "baratto" not in colonne:
            # prima una moneta vuota era il baratto (D299): lo resta, tranne per i regni del seme che l'autore non
            # dice a baratto (D311: non definita = la corona di Valeria)
            conn.execute(sa.update(regno).where(regno.c.moneta_id.is_(None),
                                                regno.c.chiave.is_(None) | regno.c.chiave.not_in(NON_DEFINITA))
                         .values(baratto=True))


def _titolari_regno(conn) -> None:
    """D310, D274: il regno come titolare di una partecipazione e come destinatario di un'offerta."""
    t = _tabelle(conn)
    tab = "missione_partecipazione"
    if tab in t and "regno_id" not in _colonne(conn, tab):
        with _Ricostruita(conn, tab) as b:
            b.add_column(sa.Column("regno_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_missione_partecipazione_regno_id_regno"), "regno", ["regno_id"],
                                 ["voce_id"], ondelete="SET NULL")
            b.create_index(b.f("ix_missione_partecipazione_regno_id"), ["regno_id"], unique=False)
            _ck(b, tab, "titolare", TITOLARE_DOPO)
    tab = "missione_offerta"
    if tab in t and "a_regno_id" not in _colonne(conn, tab):
        with _Ricostruita(conn, tab) as b:
            b.add_column(sa.Column("a_regno_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_missione_offerta_a_regno_id_regno"), "regno", ["a_regno_id"], ["voce_id"],
                                 ondelete="CASCADE")
            b.create_index(b.f("ix_missione_offerta_a_regno_id"), ["a_regno_id"], unique=False)
            _ck(b, tab, "destinatario", DESTINATARIO_DOPO)


def _mysteria(conn, mondo) -> None:
    """D312, D317: la moneta e i seggi di Mysteria, se sono ancora quelli del seme di prima."""
    mys = _regno(conn, "mysteria")
    if mys is None:
        return
    vecchia, corona = _oggetto(conn, "Corona di Mysteria"), _oggetto(conn, "Corona")
    if vecchia is not None and corona is not None:
        conn.execute(sa.update(regno).where(regno.c.voce_id == mys, regno.c.moneta_id == vecchia)
                     .values(moneta_id=corona))
        conn.execute(sa.delete(cambio).where(cambio.c.regno_id == mys, cambio.c.moneta_id == vecchia,
                                             cambio.c.in_moneta_id == corona, cambio.c.tasso == 2.3))
        usata = conn.scalar(sa.select(sa.func.count()).select_from(regno).where(regno.c.moneta_id == vecchia)) or 0
        usata += conn.scalar(sa.select(sa.func.count()).select_from(cambio).where(
            (cambio.c.moneta_id == vecchia) | (cambio.c.in_moneta_id == vecchia))) or 0
        if not usata and conn.execute(sa.update(voce).where(voce.c.id == vecchia, voce.c.stato != "archiviata")
                                      .values(stato="archiviata", updated_at=_ora())).rowcount:
            log.info("Regni (0068): la «Corona di Mysteria» non esiste (D312): archiviata.")
    casate = mondo.CASATE_DI_MYSTERIA
    tenuti = []
    for i, romano in enumerate(ROMANI, 1):
        s = conn.execute(sa.select(seggio).where(seggio.c.regno_id == mys, seggio.c.nome == f"Capofamiglia {romano}",
                                                 seggio.c.pg_id.is_(None), seggio.c.npc_id.is_(None))).first()
        if s is None:
            continue
        if i <= len(casate):
            nome, descr = casate[i - 1]
            conn.execute(sa.update(seggio).where(seggio.c.id == s.id)
                         .values(nome=nome, descrizione=s.descrizione or descr, ordine=i))
            continue
        legato = (conn.scalar(sa.select(sa.func.count()).select_from(elettore).where(
            (elettore.c.seggio_id == s.id) | (elettore.c.elettore_seggio_id == s.id))) or 0) + (conn.scalar(
                sa.select(sa.func.count()).select_from(evento).where(evento.c.seggio_id == s.id)) or 0)
        if legato:
            tenuti.append(s.nome)
            continue
        conn.execute(sa.update(possedimento).where(possedimento.c.amm_seggio_id == s.id).values(amm_seggio_id=None))
        conn.execute(sa.delete(seggio).where(seggio.c.id == s.id))
    if tenuti:
        log.warning("Regni (0068): Mysteria ha 11 seggi (D317), ma %s resta: ha elettori o una storia.",
                    ", ".join(tenuti))


def _valheim(conn, mondo) -> None:
    """D315: i mandati di 7 anni da 365 giorni diventano di 7 anni da 360; D309: le torri, se Valheim non ne ha."""
    val = _regno(conn, "valheim")
    if val is None:
        return
    conn.execute(sa.update(seggio).where(seggio.c.regno_id == val, seggio.c.mandato_s == MANDATO_PRIMA)
                 .values(mandato_s=MANDATO_DOPO))
    torre = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "tipo_possedimento", voce.c.nome == "Torre"))
    if torre is None or conn.scalar(sa.select(possedimento.c.id).where(possedimento.c.regno_id == val,
                                                                        possedimento.c.tipo_id == torre).limit(1)):
        return
    citta = conn.scalar(sa.select(possedimento.c.id).where(possedimento.c.regno_id == val,
                                                           possedimento.c.nome == "Valheim"))
    n = mondo.semina_torri(conn, val, citta, _ora())
    if n:
        log.info("Regni (0068): le %s torri di Valheim sono possedimenti (D309).", n)


def upgrade() -> None:
    conn = op.get_bind()
    if "regno" not in _tabelle(conn):
        return
    _culti_e_baratto(conn)
    _titolari_regno(conn)
    if conn.scalar(sa.select(sa.func.count()).select_from(regno)):
        mondo = _revisione_0067()
        _mysteria(conn, mondo)
        _valheim(conn, mondo)


# ---------------------------------------------------------------- indietro

def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    tab = "missione_offerta"
    if tab in t and "a_regno_id" in _colonne(conn, tab):
        n = conn.execute(sa.delete(offerta).where(offerta.c.a_regno_id.is_not(None))).rowcount
        if n:
            log.warning("Regni (0068): %s offerte a un regno si perdono (D274).", n)
        with _Ricostruita(conn, tab) as b:
            _ck(b, tab, "destinatario", DESTINATARIO_PRIMA)
            b.drop_index(b.f("ix_missione_offerta_a_regno_id"))
            b.drop_constraint(b.f("fk_missione_offerta_a_regno_id_regno"), type_="foreignkey")
            b.drop_column("a_regno_id")
    tab = "missione_partecipazione"
    if tab in t and "regno_id" in _colonne(conn, tab):
        aperte = conn.execute(sa.update(partecipazione).where(partecipazione.c.regno_id.is_not(None),
                                                              partecipazione.c.stato == "aperta")
                              .values(stato="chiusa", chiusa_at=_ora())).rowcount
        tutte = conn.execute(sa.update(partecipazione).where(partecipazione.c.regno_id.is_not(None))
                             .values(regno_id=None)).rowcount
        if tutte:
            log.warning("Regni (0068): %s partecipazioni di un regno restano con il solo nome (D263); %s, aperte, si "
                        "chiudono senza finale (il programma di prima non ha i regni come titolari).", tutte, aperte)
        with _Ricostruita(conn, tab) as b:
            _ck(b, tab, "titolare", TITOLARE_PRIMA)
            b.drop_index(b.f("ix_missione_partecipazione_regno_id"))
            b.drop_constraint(b.f("fk_missione_partecipazione_regno_id_regno"), type_="foreignkey")
            b.drop_column("regno_id")
    if "regno" not in t:
        return
    colonne = _colonne(conn, "regno")
    if "culto_id" not in colonne or "baratto" in colonne:
        if "baratto" in colonne:
            n = conn.scalar(sa.select(sa.func.count()).select_from(regno).where(
                regno.c.moneta_id.is_(None), regno.c.baratto.is_(False))) or 0
            if n:
                log.warning("Regni (0068): %s regni con la moneta non definita (la corona, D311) si leggeranno come "
                            "baratto.", n)
        with _Ricostruita(conn, "regno", autoincremento=False) as b:
            if "culto_id" not in colonne:
                b.add_column(sa.Column("culto_id", sa.Integer(), nullable=True))
                b.create_foreign_key(b.f("fk_regno_culto_id_dio"), "dio", ["culto_id"], ["voce_id"])
                b.create_index(b.f("ix_regno_culto_id"), ["culto_id"], unique=False)
            if "baratto" in colonne:
                b.drop_column("baratto")
    if "regno_culto" in t:
        persi = 0
        for rid in conn.scalars(sa.select(culto.c.regno_id).distinct()).all():
            righe = conn.execute(sa.select(culto.c.dio_id).where(culto.c.regno_id == rid)
                                 .order_by(culto.c.quota.desc(), culto.c.id)).scalars().all()
            conn.execute(sa.update(regno).where(regno.c.voce_id == rid).values(culto_id=righe[0]))
            persi += len(righe) - 1
        if persi:
            log.warning("Regni (0068): %s culti non maggioritari si perdono (D314: il programma di prima ne tiene uno).",
                        persi)
        op.drop_table("regno_culto")
