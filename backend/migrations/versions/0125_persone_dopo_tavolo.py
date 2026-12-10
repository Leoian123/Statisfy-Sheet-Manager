"""Le persone dopo il tavolo (D508, risposte dell'autore dell'8 dicembre al tavolo simulato del 7 dicembre).

Revisione 0125 (precedente: 0124).
- **Gli status della sorte di una persona**: «In custodia», «In arresto», «Fuggito», status del catalogo che il
  Master dà a un PNG (o a chiunque porti status). Senza effetti: neutri, perenni, non si dissolvono (D508: gli effetti
  sono quelli che lo status dichiara, e il Master li aggiunge nel catalogo). Si seminano (`semina`) solo su un DB che
  ha già utenti: su un DB nuovo li crea il seed dell'app (app/persone.py, `assicura_seed`).
- **Espandi** `npcs`: `si_trova_id` (dove si trova adesso, un possedimento; separato da dove vive, D496; sparito il
  possedimento, il PNG resta senza luogo) e `specie_id` (la specie del Bestiario da cui viene un PNG promosso da un
  esemplare).
- **Nuova** `png_alias`: gli altri nomi di un PNG (`npc_id`, CASCADE; un nome una volta per PNG).
- **Espandi** `visione`: il dato può essere anche un alias (`di_alias_id`, CASCADE); il CHECK `dato` conta i
  diciannove.
- **Espandi** `regno` (le organizzazioni): `sede_id` (un possedimento) e `nel_regno_id` (il regno a cui appartiene,
  al più uno), entrambi facoltativi, SET NULL.
- **Allarga** il CHECK `ck_pg_risorsa_massimo`: il massimo scritto sulla riga può essere anche di un PNG (un PNG
  promosso da un esemplare tiene il massimo che lo scontro aveva scritto per l'esemplare, D508).
- **Espandi** `rango`: `guida` (sì/no, falso per i ranghi di prima): i ranghi che guidano l'organizzazione.
Nessuna conversione: prima di questa revisione nessuno di questi dati esisteva (D59).

Idempotente: ogni passo solo se serve. All'indietro: le visioni sugli alias si tolgono, poi la colonna e il CHECK
della 0122, la tabella degli alias, le colonne; gli status seminati si tolgono con le loro istanze.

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


revision = '0125'
down_revision = '0124'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

ALIAS = "png_alias"
COL = "di_alias_id"
DATO_PRIMA = ("(di_pg_id IS NOT NULL) + (di_npc_id IS NOT NULL) + (di_creatura_id IS NOT NULL) "
              "+ (di_status_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) "
              "+ (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) "
              "+ (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) "
              "+ (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) "
              "+ (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) "
              "+ (di_regno_id IS NOT NULL) + (di_parte_id IS NOT NULL) = 1")
DATO = DATO_PRIMA[:-4] + f" + ({COL} IS NOT NULL) = 1"
MASSIMO_PRIMA = "massimo IS NULL OR (creatura_id IS NOT NULL AND massimo >= 0)"
MASSIMO = "massimo IS NULL OR ((creatura_id IS NOT NULL OR npc_id IS NOT NULL) AND massimo >= 0)"

# D508: le tre sorti di una persona. Nessun flag: gli effetti li dichiara lo status, e il Master li aggiunge
STATUS_SORTE = (
    ("In custodia", "Una persona tenuta in custodia (D508): il luogo è «Si trova a» del PNG. Gli effetti sono quelli "
                    "che lo status dichiara: aggiungili nel catalogo."),
    ("In arresto", "Una persona in arresto (D508): il luogo è «Si trova a» del PNG. Gli effetti sono quelli che lo "
                   "status dichiara: aggiungili nel catalogo."),
    ("Fuggito", "Una persona fuggita (D508): «Si trova a» dice dove, se si sa. Gli effetti sono quelli che lo status "
                "dichiara: aggiungili nel catalogo."),
)

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                  sa.Column("parent_id", sa.Integer), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("dispellabile", sa.Boolean),
                  sa.Column("unibile", sa.Boolean))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("status_id", sa.Integer))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0125", percorso)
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

def _status_di_nome(conn, nome: str) -> int | None:
    return conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == "status", voce.c.sottotipo == "",
                                                  voce.c.nome_norm == norm(nome)))


def semina(conn, *, dal_seed: bool = False) -> dict[str, int | None]:
    """Gli status della sorte di una persona che mancano (un nome già preso resta com'è: è già uno status). Ritorna
    {nome: id} (vuoto se non è il momento). Dalla revisione solo su un DB che ha già utenti: su un DB appena creato
    li scrive il seed dell'app (`dal_seed`, app/persone.py), dopo il catalogo del seme, perché le voci nate qui
    prenderebbero gli id che il file del seme dà ad altre (come la 0124)."""
    t = _tabelle(conn)
    if not {"status", "voce"} <= t or not conn.scalar(sa.select(sa.func.count()).select_from(status)):
        return {}
    if not dal_seed and ("users" not in t or conn.scalar(sa.select(users.c.id).limit(1)) is None):
        return {}
    out: dict[str, int | None] = {}
    ora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for nome, descr in STATUS_SORTE:
        sid = _status_di_nome(conn, nome)
        if sid is None:
            sid = conn.execute(voce.insert().values(tipo="status", sottotipo="", nome=nome, nome_norm=norm(nome),
                                                    descrizione=descr, stato="definita", created_at=ora,
                                                    updated_at=ora, version=1)).inserted_primary_key[0]
            conn.execute(status.insert().values(voce_id=sid, parent_id=None, polarita="neutro", dispellabile=False,
                                                durata_suggerita_s=None, unibile=True))
        out[nome] = sid
    return out


# ---------------------------------------------------------------- avanti e indietro

def _check(conn, tab: str, nome: str) -> str | None:
    """Il testo del CHECK `nome` della tabella, come lo legge il database."""
    return next((c["sqltext"] for c in sa.inspect(conn).get_check_constraints(tab) if c["name"] == nome), None)


def _ricostruita(conn, tab: str, autoincrement: bool):
    return _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, tab, autoincrement=autoincrement)


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "npcs" in t and "si_trova_id" not in _colonne(conn, "npcs"):
        with _ricostruita(conn, "npcs", False) as b:
            b.add_column(sa.Column("si_trova_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("specie_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_npcs_si_trova_id_possedimento"), "possedimento", ["si_trova_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_foreign_key(b.f("fk_npcs_specie_id_creatura"), "creatura", ["specie_id"], ["voce_id"])
            b.create_index(b.f("ix_npcs_si_trova_id"), ["si_trova_id"])
            b.create_index(b.f("ix_npcs_specie_id"), ["specie_id"])
    if "npcs" in t and ALIAS not in t:
        op.create_table(
            ALIAS,
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("npc_id", sa.Integer(), nullable=False),
            sa.Column("nome", sa.String(length=100), nullable=False),
            sa.Column("created_at", sa.String(length=40), nullable=False, server_default=""),
            sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f(f"fk_{ALIAS}_npc_id_npcs"), ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{ALIAS}")),
            sa.UniqueConstraint("npc_id", "nome", name=op.f(f"uq_{ALIAS}_npc_id_nome")),
            sqlite_autoincrement=True)
        op.create_index(op.f(f"ix_{ALIAS}_npc_id"), ALIAS, ["npc_id"], unique=False)
    t = _tabelle(conn)
    if "visione" in t and ALIAS in t and COL not in _colonne(conn, "visione"):
        with _ricostruita(conn, "visione", True) as b:
            b.add_column(sa.Column(COL, sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_visione_{COL}_{ALIAS}"), ALIAS, [COL], ["id"], ondelete="CASCADE")
            b.drop_constraint(b.f("ck_visione_dato"), type_="check")
            b.create_check_constraint(b.f("ck_visione_dato"), DATO)
        op.create_index(op.f(f"ix_visione_{COL}"), "visione", [COL], unique=False)
    if "regno" in t and "sede_id" not in _colonne(conn, "regno"):
        with _ricostruita(conn, "regno", False) as b:
            b.add_column(sa.Column("sede_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("nel_regno_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_regno_sede_id_possedimento"), "possedimento", ["sede_id"], ["id"],
                                 ondelete="SET NULL")
            b.create_foreign_key(b.f("fk_regno_nel_regno_id_regno"), "regno", ["nel_regno_id"], ["voce_id"],
                                 ondelete="SET NULL")
            b.create_index(b.f("ix_regno_sede_id"), ["sede_id"])
            b.create_index(b.f("ix_regno_nel_regno_id"), ["nel_regno_id"])
    if "rango" in t and "guida" not in _colonne(conn, "rango"):
        with _ricostruita(conn, "rango", True) as b:
            b.add_column(sa.Column("guida", sa.Boolean(), nullable=False, server_default="0"))
    if "pg_risorsa" in t and _check(conn, "pg_risorsa", "ck_pg_risorsa_massimo") != MASSIMO:
        with _ricostruita(conn, "pg_risorsa", False) as b:
            b.drop_constraint(b.f("ck_pg_risorsa_massimo"), type_="check")
            b.create_check_constraint(b.f("ck_pg_risorsa_massimo"), MASSIMO)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if {"status", "voce"} <= t:
        for nome, _ in STATUS_SORTE:
            sid = _status_di_nome(conn, nome)
            if sid is None:
                continue
            if "status_istanza" in t:
                n = conn.execute(sa.delete(status_istanza).where(status_istanza.c.status_id == sid)).rowcount
                if n:
                    log.warning("0125 indietro: tolte %s istanze di «%s».", n, nome)
            if "voce_flag" in t:
                vf = sa.Table("voce_flag", sa.MetaData(), autoload_with=conn)
                conn.execute(sa.delete(vf).where(vf.c.voce_id == sid))
            conn.execute(sa.delete(status).where(status.c.voce_id == sid))
            conn.execute(sa.delete(voce).where(voce.c.id == sid))
    if "rango" in t and "guida" in _colonne(conn, "rango"):
        with _ricostruita(conn, "rango", True) as b:
            b.drop_column("guida")
    if "pg_risorsa" in t and _check(conn, "pg_risorsa", "ck_pg_risorsa_massimo") == MASSIMO:
        pr = sa.Table("pg_risorsa", sa.MetaData(), autoload_with=conn)
        n = conn.execute(sa.update(pr).where(pr.c.npc_id.is_not(None), pr.c.massimo.is_not(None))
                         .values(massimo=None)).rowcount
        if n:
            log.warning("D508 (0125): %s massimi scritti sulle righe dei PNG tolti.", n)
        with _ricostruita(conn, "pg_risorsa", False) as b:
            b.drop_constraint(b.f("ck_pg_risorsa_massimo"), type_="check")
            b.create_check_constraint(b.f("ck_pg_risorsa_massimo"), MASSIMO_PRIMA)
    if "regno" in t and "sede_id" in _colonne(conn, "regno"):
        with _ricostruita(conn, "regno", False) as b:
            b.drop_index(b.f("ix_regno_nel_regno_id"))
            b.drop_index(b.f("ix_regno_sede_id"))
            b.drop_constraint(b.f("fk_regno_nel_regno_id_regno"), type_="foreignkey")
            b.drop_constraint(b.f("fk_regno_sede_id_possedimento"), type_="foreignkey")
            b.drop_column("nel_regno_id")
            b.drop_column("sede_id")
    if "visione" in t and COL in _colonne(conn, "visione"):
        v = sa.Table("visione", sa.MetaData(), autoload_with=conn)
        tolte = conn.execute(sa.delete(v).where(v.c[COL].is_not(None))).rowcount
        if tolte:
            log.warning("D508 (0125): %s visioni sugli alias dei PNG tolte (il programma di prima non le conosce).",
                        tolte)
        op.drop_index(op.f(f"ix_visione_{COL}"), table_name="visione")
        with _ricostruita(conn, "visione", True) as b:
            b.drop_constraint(b.f("ck_visione_dato"), type_="check")
            b.drop_constraint(b.f(f"fk_visione_{COL}_{ALIAS}"), type_="foreignkey")
            b.drop_column(COL)
            b.create_check_constraint(b.f("ck_visione_dato"), DATO_PRIMA)
    if ALIAS in t:
        a = sa.Table(ALIAS, sa.MetaData(), autoload_with=conn)
        n = conn.execute(sa.select(sa.func.count()).select_from(a)).scalar() or 0
        if n:
            log.warning("D508 (0125): %s alias dei PNG tolti.", n)
        op.drop_index(op.f(f"ix_{ALIAS}_npc_id"), table_name=ALIAS)
        op.drop_table(ALIAS)
    if "npcs" in t and "si_trova_id" in _colonne(conn, "npcs"):
        with _ricostruita(conn, "npcs", False) as b:
            b.drop_index(b.f("ix_npcs_specie_id"))
            b.drop_index(b.f("ix_npcs_si_trova_id"))
            b.drop_constraint(b.f("fk_npcs_specie_id_creatura"), type_="foreignkey")
            b.drop_constraint(b.f("fk_npcs_si_trova_id_possedimento"), type_="foreignkey")
            b.drop_column("specie_id")
            b.drop_column("si_trova_id")
