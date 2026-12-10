"""I tipi di legame della mappa come voci del catalogo (D519; mappa A001, tema T3).

Revisione 0129 (precedente: 0128).
- **`voce.tipo` ammette `tipo_legame`** (la tabella `voce` si ricostruisce con il vincolo nuovo, come nella 0126).
- **`tipo_legame`**: la voce di un tipo di legame, con il tono (il colore della freccia: positivo, neutro, teso,
  negativo) e l'ordine nell'elenco. Il nome della voce è l'etichetta («Mentore di»). Un tipo nascosto dal Master è
  una voce archiviata.
- **`legami.tipo_id`** e **`segreti_legami.tipo_id`** prendono il posto della chiave di testo (`tipo`): indicano il
  tipo per id, con la sua chiave esterna.
- **`legami_impostazioni`** si toglie: i tipi che il Master aveva rinominato, nascosto, riordinato o aggiunto
  diventano voci, nello stesso ordine.
- **Il seme** (`semina`): gli 11 tipi di partenza, che prima erano `TIPI_BASE` nel codice. Si semina su un DB che ha
  già utenti; su un DB nuovo li crea il seed dell'app (`app/tipi_legame.py`, `assicura_seed`) dopo il catalogo del
  seme, come per i preset (0126).

**Conversione, non ricreazione** (scelta dell'utente, 10/12): ogni tipo che c'è (di base o aggiunto, con etichetta,
tono, ordine e «nascosto») diventa una voce, e legami e segreti prendono il suo id. È lo stesso tipo, non una fusione
di nomi simili (D59). Una chiave usata da un legame che nessun elenco conosce (un dato rovinato) diventa una voce con
quel nome e tono neutro.

Idempotente: ogni passo solo se serve. All'indietro: la chiave di testo torna (quella di base per i tipi di base,
`x_…` per gli altri), con `legami_impostazioni` ricostruita dalle voci; le voci `tipo_legame` e la loro tabella si
tolgono, il vincolo torna quello della 0128.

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


revision = '0129'
down_revision = '0128'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPO = "tipo_legame"
TONI = ("positivo", "neutro", "teso", "negativo")
# I tipi di partenza: chiave di prima → (nome, tono). Erano `TIPI_BASE` in app/routers/legami.py; la chiave serve solo
# a convertire i dati di prima e a tornare indietro.
BASE: dict[str, tuple[str, str]] = {
    "famiglia": ("Famiglia", "positivo"),
    "amore": ("Amore", "positivo"),
    "amicizia": ("Amicizia", "positivo"),
    "alleanza": ("Alleanza", "positivo"),
    "mentore": ("Mentore di", "positivo"),  # da → a: «da» fa da mentore ad «a» (si legge «Kelvin → Mentore di → Eric»)
    "conoscenza": ("Conoscenza", "neutro"),
    "lavoro": ("Lavoro", "neutro"),
    "debito": ("Debito / favore", "teso"),
    "rivalita": ("Rivalità", "teso"),
    "ostilita": ("Ostilità", "negativo"),
    "paura": ("Paura", "negativo"),
}
_CHIAVE = re.compile(r"^[a-z0-9_]{1,20}$")


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0129", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R70 = _revisione("0070_organizzazioni.py")
R107 = _revisione("0107_blocco3_catalogo.py")
norm = R67.norm

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("voce_id", sa.Integer))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
voce_etichetta = sa.Table("voce_etichetta", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                          sa.Column("etichetta_id", sa.Integer, primary_key=True))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))
tipo_legame = sa.Table(TIPO, md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("tono", sa.String),
                       sa.Column("ordine", sa.Integer))
legami = sa.Table("legami", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                  sa.Column("tipo_id", sa.Integer))
segreti = sa.Table("segreti_legami", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                   sa.Column("tipo_id", sa.Integer))
impostazioni = sa.Table("legami_impostazioni", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("tipi", sa.JSON), sa.Column("version", sa.Integer))


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _crea_tabella(conn) -> None:
    if TIPO in _tabelle(conn):
        return
    op.create_table(TIPO,
                    sa.Column("voce_id", sa.Integer(), nullable=False),
                    sa.Column("tono", sa.String(length=10), server_default="neutro", nullable=False),
                    sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
                    sa.CheckConstraint("tono IN (" + ", ".join(f"'{t}'" for t in TONI) + ")",
                                       name=op.f(f"ck_{TIPO}_tono")),
                    sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f(f"fk_{TIPO}_voce_id_voce")),
                    sa.PrimaryKeyConstraint("voce_id", name=op.f(f"pk_{TIPO}")))


def _tipo(conn, nome: str, tono: str, ordine: int, archiviata: bool, ora: str) -> int:
    """La voce del tipo con quel nome (la ritrova se c'è) e la sua riga; tono e ordine solo se la riga è nuova."""
    vid = R67._voce(conn, TIPO, nome, None, ora)
    if archiviata:
        conn.execute(voce.update().where(voce.c.id == vid).values(stato="archiviata"))
    if conn.scalar(sa.select(tipo_legame.c.voce_id).where(tipo_legame.c.voce_id == vid)) is None:
        conn.execute(tipo_legame.insert().values(voce_id=vid, tono=tono if tono in TONI else "neutro", ordine=ordine))
    return vid


def semina(conn) -> list[int]:
    """I tipi di partenza (idempotente): quelli che mancano nascono definiti, in coda all'elenco."""
    ora = _ora()
    dopo = conn.scalar(sa.select(sa.func.max(tipo_legame.c.ordine))) if TIPO in _tabelle(conn) else None
    nati: list[int] = []
    for i, (nome, tono) in enumerate(BASE.values()):
        esiste = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == TIPO, voce.c.nome_norm == norm(nome)))
        if esiste is None:
            nati.append(_tipo(conn, nome, tono, (dopo + 1 + i) if dopo is not None else i, False, ora))
    return nati


def _elenco_di_prima(conn) -> list[tuple[str, str, str, bool]]:
    """[(chiave, etichetta, tono, nascosto)] come li mostrava il codice di prima (`legami.tipi`): quelli salvati dal
    Master nel loro ordine, poi i tipi di base che non aveva toccato. Le voci rovinate si saltano."""
    out: dict[str, tuple[str, str, str, bool]] = {}
    if impostazioni.name in _tabelle(conn):
        for (tipi,) in conn.execute(sa.select(impostazioni.c.tipi).where(impostazioni.c.id == 1)):
            for t in tipi or []:
                if not isinstance(t, dict):
                    continue
                k, label, tono = t.get("key"), t.get("label"), t.get("tono")
                if not isinstance(k, str) or not _CHIAVE.match(k) or k in out:
                    continue
                if not isinstance(label, str) or not label.strip() or tono not in TONI:
                    continue
                out[k] = (k, " ".join(label.split())[:30], tono, bool(t.get("nascosto")))
    for k, (nome, tono) in BASE.items():
        out.setdefault(k, (k, nome, tono, False))
    return list(out.values())


def _converti(conn) -> dict[str, int]:
    """Ogni tipo di prima diventa una voce: {chiave: id}. Due etichette uguali (non dovrebbe accadere) vanno nella
    stessa voce."""
    ora = _ora()
    per_chiave: dict[str, int] = {}
    for i, (k, label, tono, nascosto) in enumerate(_elenco_di_prima(conn)):
        per_chiave[k] = _tipo(conn, label, tono, i, nascosto, ora)
    usate = set(conn.scalars(sa.select(legami.c.tipo).distinct()))
    if "segreti_legami" in _tabelle(conn) and "tipo" in _colonne(conn, "segreti_legami"):
        usate |= {x for x in conn.scalars(sa.select(segreti.c.tipo).distinct()) if x}
    for k in sorted(usate - set(per_chiave)):
        per_chiave[k] = _tipo(conn, k, "neutro", len(per_chiave), False, ora)
        log.warning("Revisione 0129: il tipo di legame «%s» non era in nessun elenco: diventa una voce.", k)
    return per_chiave


def _sposta_colonna(conn, tabella: str, t: sa.Table, per_chiave: dict[str, int], obbligatoria: bool) -> None:
    if "tipo" not in _colonne(conn, tabella):
        return
    if "tipo_id" not in _colonne(conn, tabella):
        op.add_column(tabella, sa.Column("tipo_id", sa.Integer(), nullable=True))
    for k, vid in per_chiave.items():
        conn.execute(t.update().where(t.c.tipo == k).values(tipo_id=vid))
    with R107._Ricostruita(conn, tabella, autoincrement=False) as b:
        b.drop_column("tipo")
        if obbligatoria:
            b.alter_column("tipo_id", existing_type=sa.Integer(), nullable=False)
        b.create_foreign_key(op.f(f"fk_{tabella}_tipo_id_{TIPO}"), TIPO, ["tipo_id"], ["voce_id"])
        b.create_index(op.f(f"ix_{tabella}_tipo_id"), ["tipo_id"], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    tipi = R70._tipi_voce_ora(conn)
    if tipi and TIPO not in tipi:
        R67._tipi_voce(conn, tipi + [TIPO])
    _crea_tabella(conn)
    per_chiave: dict[str, int] = {}
    di_prima = "legami" in t and "tipo" in _colonne(conn, "legami")
    ci_sono_legami = di_prima and conn.scalar(sa.select(sa.func.count()).select_from(legami)) > 0
    utenti = conn.scalar(sa.select(sa.func.count()).select_from(users))
    if di_prima and (utenti or ci_sono_legami):
        per_chiave = _converti(conn)
        log.info("Revisione 0129: %d tipi di legame nel catalogo.", len(set(per_chiave.values())))
    elif utenti and semina(conn):
        log.info("Revisione 0129: i tipi di legame di partenza che mancavano.")
    if "legami" in t:
        _sposta_colonna(conn, "legami", legami, per_chiave, obbligatoria=True)
    if "segreti_legami" in t:
        _sposta_colonna(conn, "segreti_legami", segreti, per_chiave, obbligatoria=False)
    if impostazioni.name in t:
        op.drop_table(impostazioni.name)


# ---------------------------------------------------------------- all'indietro

def _chiave_nuova(nome: str, usate: set[str]) -> str:
    base = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")[:18] or "tipo"
    k, n = f"x_{base}", 2
    while k in usate:
        suf = str(n)
        k, n = f"x_{base[:18 - len(suf)]}{suf}", n + 1
    return k


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    per_nome = {norm(n): k for k, (n, _) in BASE.items()}
    righe = []
    if TIPO in t:
        righe = list(conn.execute(sa.select(voce.c.id, voce.c.nome, voce.c.stato, tipo_legame.c.tono)
                                  .join(tipo_legame, tipo_legame.c.voce_id == voce.c.id)
                                  .order_by(tipo_legame.c.ordine, voce.c.id)))
    usate: set[str] = set()
    per_id: dict[int, str] = {}
    elenco = []
    for vid, nome, stato, tono in righe:
        k = per_nome.get(norm(nome))
        if k is None or k in usate:
            k = _chiave_nuova(nome, usate)
        usate.add(k)
        per_id[vid] = k
        elenco.append({"key": k, "label": nome[:30], "tono": tono, "nascosto": stato == "archiviata"})
    for tabella, tab, obbl in (("legami", legami, True), ("segreti_legami", segreti, False)):
        if tabella not in t or "tipo_id" not in _colonne(conn, tabella):
            continue
        if "tipo" not in _colonne(conn, tabella):
            op.add_column(tabella, sa.Column("tipo", sa.String(length=20), nullable=True))
        for vid, k in per_id.items():
            conn.execute(tab.update().where(tab.c.tipo_id == vid).values(tipo=k))
        with R107._Ricostruita(conn, tabella, autoincrement=False) as b:
            b.drop_index(op.f(f"ix_{tabella}_tipo_id"))
            b.drop_constraint(op.f(f"fk_{tabella}_tipo_id_{TIPO}"), type_="foreignkey")
            b.drop_column("tipo_id")
            if obbl:
                b.alter_column("tipo", existing_type=sa.String(length=20), nullable=False)
    if impostazioni.name not in t:
        op.create_table(impostazioni.name,
                        sa.Column("id", sa.Integer(), nullable=False),
                        sa.Column("tipi", sa.JSON(), nullable=True),
                        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
                        sa.PrimaryKeyConstraint("id", name=op.f("pk_legami_impostazioni")))
    if elenco:
        conn.execute(impostazioni.insert().values(id=1, tipi=elenco, version=1))
    ids = list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == TIPO)))
    if TIPO in t:
        op.drop_table(TIPO)
    if ids:
        conn.execute(sa.delete(voce_alias).where(voce_alias.c.voce_id.in_(ids)))
        for tab in (voce_flag, voce_etichetta):
            if tab.name in t:
                conn.execute(sa.delete(tab).where(tab.c.voce_id.in_(ids)))
        conn.execute(sa.delete(voce).where(voce.c.id.in_(ids)))
    tipi = R70._tipi_voce_ora(conn)
    if TIPO in tipi:
        R67._tipi_voce(conn, [x for x in tipi if x != TIPO])
