"""Il tempo asincrono, il primo passo: un presente per ogni PG, la frontiera, il fermo, il contatto come avviso, i
partecipanti degli eventi (D468–D474; studio del tempo asincrono §5; 2026-12-05).

Revisione 0108 (precedente: 0107).
- **`tempo_vissuto` si estende ai PG** (D468): la colonna `pg_id` (una riga per PG, il suo presente) e `in_conta`
  (D470: il PG conta per la frontiera; il Master lo toglie e lo rimette). Il vincolo `ck_tempo_vissuto_portatore`
  accetta il terzo portatore. Ogni PG che c'è nasce all'ora di adesso della campagna: nessuno diverge, niente cambia.
- **Nuova** `tocco_tempo` (D473): che cosa ha toccato un PG (un altro PG, un PNG, un esemplare, la copia di un oggetto,
  un regno o un'organizzazione) e a quale suo presente.
- **Nuova** `contatto_tempo` (D473): gli avvisi di contatto per il Master, con i due presenti e la sua decisione.
- **Nuova** `evento_partecipante` (D474): i PG che partecipano a un evento (un innesco «evento», D383).
- **La regola** `tempo_scarto_massimo_giorni` (D471): oltre quanti giorni di gioco davanti alla frontiera un PG si
  ferma da sé; 0 (il seme) = solo il Master lo ferma.
- **Lo status «Fermo nel tempo»** (D471, D112, D113): con i flag `fermo_nel_tempo` e `non_dissolvibile`, neutro,
  perenne. Chi lo porta non vive tempo. Si semina (`semina`) solo su un DB che ha già il catalogo degli status: su un
  DB nuovo lo crea il seed dell'app (app/presenti.py, `assicura_seed`).

Idempotente: ogni passo solo se serve. Tornando indietro (`downgrade`): le tre tabelle nuove si tolgono (avvisi,
tocchi e partecipanti si perdono), le righe dei PG di `tempo_vissuto` si tolgono e la tabella torna com'era; la regola
e lo status «Fermo nel tempo» (con le sue istanze) si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0108'
down_revision = '0107'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TV = "tempo_vissuto"
REGOLA_SCARTO = "tempo_scarto_massimo_giorni"
FERMO = "Fermo nel tempo"
FERMO_DESCR = ("Chi lo porta è fermo nel tempo (D471): non vive tempo finché il Master non glielo toglie. Scrive il "
               "diario e il forum, imposta le routine, ma il suo presente non si muove. Lo concede il Master, oppure "
               "arriva da sé quando il PG è avanti alla frontiera più della regola «scarto massimo».")
FLAG_FERMO = "fermo_nel_tempo"
FLAG_STATUS = (FLAG_FERMO, "non_dissolvibile")
_ENTITA = ("(su_pg_id IS NOT NULL) + (su_npc_id IS NOT NULL) + (su_creatura_id IS NOT NULL) + "
           "(su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) = 1")

md = sa.MetaData()
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("ora_gioco", sa.Integer))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True))
tempo_vissuto = sa.Table(TV, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("npc_id", sa.Integer),
                         sa.Column("creatura_id", sa.Integer), sa.Column("ora", sa.Integer),
                         sa.Column("pg_id", sa.Integer), sa.Column("in_conta", sa.Boolean))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                  sa.Column("parent_id", sa.Integer), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("dispellabile", sa.Boolean),
                  sa.Column("unibile", sa.Boolean))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("status_id", sa.Integer))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0108", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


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


def _orologio(conn) -> int:
    if "campaigns" not in _tabelle(conn):
        return 0
    return int(conn.scalar(sa.select(campaigns.c.ora_gioco).order_by(campaigns.c.id).limit(1)) or 0)


# ---------------------------------------------------------------- il seme

def fermo(conn) -> int | None:
    """Lo status del fermo: il primo status con il flag `fermo_nel_tempo`."""
    return conn.scalar(sa.select(status.c.voce_id).join(voce_flag, voce_flag.c.voce_id == status.c.voce_id)
                       .where(voce_flag.c.flag == FLAG_FERMO).order_by(status.c.voce_id).limit(1))


def semina(conn) -> int | None:
    """Lo status «Fermo nel tempo» con i suoi flag, se manca, e la regola dello scarto massimo. Lo usa anche l'app su
    un DB nuovo (app/presenti.py, `assicura_seed`). Un nome già preso da un altro status diventa «Fermo nel tempo
    (presenti)». Ritorna l'id dello status (None se il catalogo degli status non c'è ancora)."""
    t = _tabelle(conn)
    if "regola" in t and conn.scalar(sa.select(regola.c.chiave).where(regola.c.chiave == REGOLA_SCARTO)) is None:
        conn.execute(sa.insert(regola).values(chiave=REGOLA_SCARTO, valore=0.0))
    if not {"status", "voce", "voce_flag"} <= t or not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return None  # un DB vuoto: lo status lo crea il seed dell'app, dopo il catalogo
    sid = fermo(conn)
    if sid is not None:
        return sid
    nome = FERMO
    if conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                              voce.c.nome_norm == norm(nome))) is not None:
        nome = f"{FERMO} (presenti)"
    ora = _ora()
    sid = conn.execute(voce.insert().values(tipo="status", sottotipo="", nome=nome, nome_norm=norm(nome),
                                            descrizione=FERMO_DESCR, stato="definita", created_at=ora,
                                            updated_at=ora, version=1)).inserted_primary_key[0]
    conn.execute(status.insert().values(voce_id=sid, parent_id=None, polarita="neutro", dispellabile=False,
                                        durata_suggerita_s=None, unibile=False))
    for f in FLAG_STATUS:
        conn.execute(voce_flag.insert().values(voce_id=sid, flag=f, valore=None))
    return sid


def presenti(conn) -> int:
    """Ogni PG senza presente lo riceve all'ora di adesso della campagna (D468). Quanti ne scrive."""
    if not {TV, "characters"} <= _tabelle(conn) or "pg_id" not in _colonne(conn, TV):
        return 0
    hanno = set(conn.scalars(sa.select(tempo_vissuto.c.pg_id).where(tempo_vissuto.c.pg_id.is_not(None))))
    ora = _orologio(conn)
    righe = [{"npc_id": None, "creatura_id": None, "pg_id": i, "ora": ora, "in_conta": True}
             for i in conn.scalars(sa.select(characters.c.id).order_by(characters.c.id)) if i not in hanno]
    if righe:
        conn.execute(sa.insert(tempo_vissuto), righe)
    return len(righe)


# ---------------------------------------------------------------- avanti e indietro

def _tempo_vissuto_ai_pg(conn) -> None:
    if TV not in _tabelle(conn) or "pg_id" in _colonne(conn, TV):
        return
    op.add_column(TV, sa.Column("pg_id", sa.Integer(), nullable=True))
    op.add_column(TV, sa.Column("in_conta", sa.Boolean(), nullable=False, server_default="1"))
    with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TV) as b:
        b.drop_constraint(b.f("ck_tempo_vissuto_portatore"), type_="check")
        b.create_check_constraint(b.f("ck_tempo_vissuto_portatore"),
                                  "(npc_id IS NOT NULL) + (creatura_id IS NOT NULL) + (pg_id IS NOT NULL) = 1")
        b.create_foreign_key(b.f("fk_tempo_vissuto_pg_id_characters"), "characters", ["pg_id"], ["id"],
                             ondelete="CASCADE")
        b.create_unique_constraint(b.f("uq_tempo_vissuto_pg_id"), ["pg_id"])


def _colonne_entita(con_indice: bool) -> list:
    return [sa.Column("su_pg_id", sa.Integer(), nullable=True), sa.Column("su_npc_id", sa.Integer(), nullable=True),
            sa.Column("su_creatura_id", sa.Integer(), nullable=True),
            sa.Column("su_oggetto_id", sa.Integer(), nullable=True),
            sa.Column("su_regno_id", sa.Integer(), nullable=True)]


def _fk_entita(tab: str) -> list:
    return [sa.ForeignKeyConstraint(["su_pg_id"], ["characters.id"], name=op.f(f"fk_{tab}_su_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["su_npc_id"], ["npcs.id"], name=op.f(f"fk_{tab}_su_npc_id_npcs"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["su_creatura_id"], ["creatura_istanza.id"],
                                    name=op.f(f"fk_{tab}_su_creatura_id_creatura_istanza"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["su_oggetto_id"], ["oggetto_istanza.id"],
                                    name=op.f(f"fk_{tab}_su_oggetto_id_oggetto_istanza"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["su_regno_id"], ["regno.voce_id"], name=op.f(f"fk_{tab}_su_regno_id_regno"),
                                    ondelete="CASCADE")]


def _tabelle_nuove(conn) -> None:
    t = _tabelle(conn)
    if "tocco_tempo" not in t:
        op.create_table(
            "tocco_tempo",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=False),
            *_colonne_entita(True),
            sa.Column("ora", sa.Integer(), nullable=False),
            sa.CheckConstraint(_ENTITA, name=op.f("ck_tocco_tempo_entita")),
            sa.CheckConstraint("ora >= 0", name=op.f("ck_tocco_tempo_ora")),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_tocco_tempo_pg_id_characters"),
                                    ondelete="CASCADE"),
            *_fk_entita("tocco_tempo"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_tocco_tempo")),
            sqlite_autoincrement=True)
        for c in ("pg_id", "su_pg_id", "su_npc_id", "su_creatura_id", "su_oggetto_id", "su_regno_id"):
            op.create_index(op.f(f"ix_tocco_tempo_{c}"), "tocco_tempo", [c], unique=False)
    if "contatto_tempo" not in t:
        op.create_table(
            "contatto_tempo",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=False),
            sa.Column("presente", sa.Integer(), nullable=False),
            sa.Column("altro_pg_id", sa.Integer(), nullable=False),
            sa.Column("presente_altro", sa.Integer(), nullable=False),
            *_colonne_entita(False),
            sa.Column("sessione", sa.Integer(), nullable=True),
            sa.Column("at", sa.String(length=40), server_default="", nullable=False),
            sa.Column("scelta", sa.String(length=10), nullable=True),
            sa.Column("fascia", sa.String(length=20), nullable=True),
            sa.Column("status_istanza_id", sa.Integer(), nullable=True),
            sa.Column("nota", sa.String(length=500), server_default="", nullable=False),
            sa.Column("decisa_at", sa.String(length=40), nullable=True),
            sa.Column("decisa_da", sa.Integer(), nullable=True),
            sa.CheckConstraint(_ENTITA, name=op.f("ck_contatto_tempo_entita")),
            sa.CheckConstraint("presente >= 0 AND presente_altro >= 0", name=op.f("ck_contatto_tempo_presenti")),
            sa.CheckConstraint("scelta IS NULL OR scelta IN ('canone', 'paradosso', 'backlash')",
                               name=op.f("ck_contatto_tempo_scelta")),
            sa.CheckConstraint("(scelta = 'backlash') = (fascia IS NOT NULL)", name=op.f("ck_contatto_tempo_fascia")),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_contatto_tempo_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["altro_pg_id"], ["characters.id"],
                                    name=op.f("fk_contatto_tempo_altro_pg_id_characters"), ondelete="CASCADE"),
            *_fk_entita("contatto_tempo"),
            sa.ForeignKeyConstraint(["status_istanza_id"], ["status_istanza.id"],
                                    name=op.f("fk_contatto_tempo_status_istanza_id_status_istanza"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["decisa_da"], ["users.id"], name=op.f("fk_contatto_tempo_decisa_da_users"),
                                    ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_contatto_tempo")),
            sqlite_autoincrement=True)
        for c in ("pg_id", "altro_pg_id"):
            op.create_index(op.f(f"ix_contatto_tempo_{c}"), "contatto_tempo", [c], unique=False)
    if "evento_partecipante" not in t:
        op.create_table(
            "evento_partecipante",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("innesco_id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(["innesco_id"], ["innesco.id"],
                                    name=op.f("fk_evento_partecipante_innesco_id_innesco"), ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_evento_partecipante_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_evento_partecipante")),
            sa.UniqueConstraint("innesco_id", "pg_id", name=op.f("uq_evento_partecipante_innesco_id_pg_id")),
            sqlite_autoincrement=True)
        for c in ("innesco_id", "pg_id"):
            op.create_index(op.f(f"ix_evento_partecipante_{c}"), "evento_partecipante", [c], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    _tempo_vissuto_ai_pg(conn)
    presenti(conn)
    _tabelle_nuove(conn)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    for tab in ("evento_partecipante", "contatto_tempo", "tocco_tempo"):
        if tab in t:
            op.drop_table(tab)
    if TV in t and "pg_id" in _colonne(conn, TV):
        n = conn.execute(sa.delete(tempo_vissuto).where(tempo_vissuto.c.pg_id.is_not(None))).rowcount
        if n:
            log.info("0108 indietro: tolti i presenti di %s PG.", n)
        with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, TV) as b:
            b.drop_constraint(b.f("uq_tempo_vissuto_pg_id"), type_="unique")
            b.drop_constraint(b.f("fk_tempo_vissuto_pg_id_characters"), type_="foreignkey")
            b.drop_constraint(b.f("ck_tempo_vissuto_portatore"), type_="check")
            b.create_check_constraint(b.f("ck_tempo_vissuto_portatore"),
                                      "(npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1")
            b.drop_column("in_conta")
            b.drop_column("pg_id")
    if "regola" in t:
        conn.execute(sa.delete(regola).where(regola.c.chiave == REGOLA_SCARTO))
    if {"status", "voce", "voce_flag"} <= t:
        sid = fermo(conn)
        if sid is not None:
            if "status_istanza" in t:
                n = conn.execute(sa.delete(status_istanza).where(status_istanza.c.status_id == sid)).rowcount
                if n:
                    log.warning("0108 indietro: tolte %s istanze di «%s».", n, FERMO)
            conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id == sid))
            conn.execute(sa.delete(status).where(status.c.voce_id == sid))
            conn.execute(sa.delete(voce).where(voce.c.id == sid))
