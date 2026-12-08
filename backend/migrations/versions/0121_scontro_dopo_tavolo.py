"""Lo scontro dopo il tavolo: stordire, la vita dei nemici a fasce, l'uso degli oggetti (D506; tavolo simulato del 7
dicembre, risposte dell'8 dicembre).

Revisione 0121 (precedente: 0120).
- **Lo status «Privo di sensi»** (D506, D112, D113): con i flag `privo_di_sensi` (lo status di base che il motore
  applica a chi è colpito «per stordire» e arriva a 0), `salta_turno` e `termina_con_scontro` (D51: finisce con lo
  scontro; prima lo toglie il Master). Cattivo, perenne. Si semina (`semina`) solo su un DB che ha già il catalogo
  degli status: su un DB nuovo lo crea il seed dell'app (app/fasce_vita.py, `assicura_seed`).
- **Nuova** `fascia_vita` (D506): le fasce della vita a parole che il Master scrive (nome e soglia in % del
  massimo), al posto della regola `stato_grave_sotto` (D371). Nascono dalla regola: Illeso 100, Ferito sopra la
  soglia della regola (50 se non scritta), Gravemente ferito sopra 0. La riga della regola si toglie.
- **Espandi** `oggetto`: `uso_valore` (D506: il numero fisso dell'effetto dell'uso, «cura 80», al posto delle formule
  dell'abilità; vuoto = le formule) e `uso_costo` (D506: l'uso paga i costi dell'abilità; no = l'oggetto non costa
  Mana né altro, solo l'azione e la copia se consuma). Gli oggetti di prima nascono con `uso_costo` = no.
- **La regola** `exp_fuggiti_fattore` (D506: chi fugge non dà EXP) passa a 0 se è ancora il seme di D430 (0,5).

Idempotente: ogni passo solo se serve. Tornando indietro: lo status (con le sue istanze) si toglie, la regola
`stato_grave_sotto` torna dalla fascia sopra lo 0 e `fascia_vita` si toglie, le due colonne di `oggetto` si tolgono, la
regola dei fuggiti torna a 0,5 se è 0.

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


revision = '0121'
down_revision = '0120'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PRIVO = "Privo di sensi"
PRIVO_DESCR = ("Colpito «per stordire» e arrivato a 0 (D506): resta a terra, vivo, e salta il turno. Finisce con lo "
               "scontro o quando il Master lo toglie. Alla chiusura chi è privo di sensi parte «catturato».")
FLAG_PRIVO = "privo_di_sensi"
FLAG_STATUS = (FLAG_PRIVO, "salta_turno", "termina_con_scontro")
GRAVE = "stato_grave_sotto"
FUGGITI = "exp_fuggiti_fattore"
FV = "fascia_vita"

md = sa.MetaData()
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
fascia_vita = sa.Table(FV, md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("nome", sa.String),
                       sa.Column("soglia", sa.Float))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0121", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


# ---------------------------------------------------------------- il seme

def privo(conn) -> int | None:
    """Lo status di chi è privo di sensi: il primo status con il flag `privo_di_sensi`."""
    return conn.scalar(sa.select(status.c.voce_id).join(voce_flag, voce_flag.c.voce_id == status.c.voce_id)
                       .where(voce_flag.c.flag == FLAG_PRIVO).order_by(status.c.voce_id).limit(1))


def semina_status(conn) -> int | None:
    """Lo status «Privo di sensi» con i suoi flag, se manca. Un nome già preso da un altro status diventa «Privo di
    sensi (scontro)». Ritorna l'id (None se il catalogo degli status non c'è ancora)."""
    t = _tabelle(conn)
    if not {"status", "voce", "voce_flag"} <= t or not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return None  # un DB vuoto: lo status lo crea il seed dell'app, dopo il catalogo
    sid = privo(conn)
    if sid is not None:
        return sid
    nome = PRIVO
    if conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                              voce.c.nome_norm == norm(nome))) is not None:
        nome = f"{PRIVO} (scontro)"
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    sid = conn.execute(voce.insert().values(tipo="status", sottotipo="", nome=nome, nome_norm=norm(nome),
                                            descrizione=PRIVO_DESCR, stato="definita", created_at=ora,
                                            updated_at=ora, version=1)).inserted_primary_key[0]
    conn.execute(status.insert().values(voce_id=sid, parent_id=None, polarita="cattivo", dispellabile=True,
                                        durata_suggerita_s=None, unibile=True))
    for f in FLAG_STATUS:
        conn.execute(voce_flag.insert().values(voce_id=sid, flag=f, valore=None))
    return sid


def fasce_seme(soglia_grave: float | None) -> list[dict]:
    """Le fasce di partenza: quelle di D371, con la soglia di «Ferito» dalla regola di prima."""
    s = 50.0 if soglia_grave is None else float(soglia_grave)
    return [{"nome": "Illeso", "soglia": 100.0}, {"nome": "Ferito", "soglia": s},
            {"nome": "Gravemente ferito", "soglia": 0.0}]


def semina_fasce(conn) -> int:
    """Le fasce della vita, se la tabella è vuota (dalla regola `stato_grave_sotto`, poi tolta). Quante ne scrive."""
    t = _tabelle(conn)
    if FV not in t or conn.scalar(sa.select(sa.func.count()).select_from(fascia_vita)):
        return 0
    grave = conn.scalar(sa.select(regola.c.valore).where(regola.c.chiave == GRAVE)) if "regola" in t else None
    righe = fasce_seme(grave)
    conn.execute(sa.insert(fascia_vita), righe)
    if "regola" in t:
        conn.execute(sa.delete(regola).where(regola.c.chiave == GRAVE))
    return len(righe)


def semina(conn) -> dict:
    """Il seme della revisione, anche per i DB nuovi (app/fasce_vita.py `assicura_seed`)."""
    return {"privo": semina_status(conn), "fasce": semina_fasce(conn)}


# ---------------------------------------------------------------- avanti e indietro

def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if FV not in t:
        op.create_table(
            FV,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=60), nullable=False),
            sa.Column("soglia", sa.Float(), nullable=False),
            sa.CheckConstraint("soglia >= 0 AND soglia <= 100", name=op.f("ck_fascia_vita_soglia")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_fascia_vita")),
            sa.UniqueConstraint("soglia", name=op.f("uq_fascia_vita_soglia")),
            sqlite_autoincrement=True)
    if "oggetto" in t and "uso_valore" not in _colonne(conn, "oggetto"):
        with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, "oggetto", autoincrement=False) as b:
            b.add_column(sa.Column("uso_valore", sa.Float(), nullable=True))
            b.add_column(sa.Column("uso_costo", sa.Boolean(), nullable=False, server_default="0"))
            b.create_check_constraint(b.f("ck_oggetto_uso_valore"),
                                      "uso_valore IS NULL OR (uso_id IS NOT NULL AND uso_valore >= 0)")
    if "regola" in t:
        conn.execute(sa.update(regola).where(regola.c.chiave == FUGGITI, regola.c.valore == 0.5).values(valore=0.0))
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "oggetto" in t and "uso_valore" in _colonne(conn, "oggetto"):
        with _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, "oggetto", autoincrement=False) as b:
            b.drop_constraint(b.f("ck_oggetto_uso_valore"), type_="check")
            b.drop_column("uso_costo")
            b.drop_column("uso_valore")
    if FV in t:
        if "regola" in t and conn.scalar(sa.select(regola.c.chiave).where(regola.c.chiave == GRAVE)) is None:
            sotto = conn.scalar(sa.select(fascia_vita.c.soglia).where(fascia_vita.c.soglia > 0,
                                                                      fascia_vita.c.soglia < 100)
                                .order_by(fascia_vita.c.soglia).limit(1))
            if sotto is not None and 1 <= sotto <= 99:
                conn.execute(sa.insert(regola).values(chiave=GRAVE, valore=float(sotto)))
        op.drop_table(FV)
    if "regola" in t:
        conn.execute(sa.update(regola).where(regola.c.chiave == FUGGITI, regola.c.valore == 0.0).values(valore=0.5))
    if {"status", "voce", "voce_flag"} <= t:
        sid = privo(conn)
        if sid is not None:
            if "status_istanza" in t:
                n = conn.execute(sa.delete(status_istanza).where(status_istanza.c.status_id == sid)).rowcount
                if n:
                    log.warning("0121 indietro: tolte %s istanze di «%s».", n, PRIVO)
            conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id == sid))
            conn.execute(sa.delete(status).where(status.c.voce_id == sid))
            conn.execute(sa.delete(voce).where(voce.c.id == sid))
