"""Le etichette sono voci del catalogo (D368; scelte tecniche 4850–4899).

Revisione 0078 (precedente: 0077).
- **`voce.tipo` ammette `etichetta`** (la tabella `voce` si ricostruisce con il vincolo nuovo, come nella 0067, 0070 e
  0071; le righe e il contatore degli id restano). Nessuna tabella nuova: un'etichetta è solo la sua voce (nome, altri
  nomi, descrizione, stato).
- **Converti** (D1, D368): nelle meccaniche salvate (`abilita.mech`, `particolarita.mech`) ogni etichetta scritta come
  **testo** diventa il riferimento `voce:<id>`: fra le etichette (`etichette`), nel rider (`rider[].etichetta`) e
  citata con `#` («dopo un'abilità» `trigger.abilita` con l'evento `dopo_abilita`, le combo `interazioni[].dopo`, la
  `fusione`), dove il `#` resta (`#voce:<id>`). Il testo si cerca come lo cerca il programma (senza maiuscole, accenti
  e spazi doppi), nell'ordine di `abilita.mech_da_nomi`: una **sfera** (codice o nome), un **dio** (nome o altro
  nome), un'**etichetta** che c'è già (nome o altro nome); se non c'è, l'etichetta **nasce abbozzo** (D6) con quel
  nome, una sola per nome. Un'etichetta che è già un riferimento resta com'è.
- Il registro dice quante meccaniche sono cambiate, quanti riferimenti, quali etichette sono nate e quali sono state
  riusate.

Idempotente: una seconda esecuzione non trova testo da convertire e non crea nulla.

All'indietro: ogni riferimento a un'etichetta torna il suo nome (con il `#` dove c'era), le voci `etichetta` (con i
loro altri nomi e flag) si tolgono e il vincolo torna quello della 0077. Le sfere e gli dei restano riferimenti, come
prima della 0078.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import copy
import importlib.util
import logging
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0078'
down_revision = '0077'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPO = "etichetta"
PREFISSO = "voce:"
_RIF = re.compile(r"^voce:([0-9]{1,12})$")
# le tabelle con una meccanica salvata (JSON): {tabella: chiave}
CON_MECH = (("abilita", "voce_id"), ("particolarita", "id"))


def _revisione(file: str):
    """Un'altra revisione, da file: la 0067 (`_tipi_voce`), la 0070 (`_tipi_voce_ora`)."""
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0078", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R70 = _revisione("0070_organizzazioni.py")

md = sa.MetaData()
voce = sa.Table(
    "voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
    sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
    sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
    sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
sfera = sa.Table("sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))


def _norm(testo) -> str:
    """Come app/catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _nomi_di(conn, tipo: str) -> dict[str, int]:
    """{nome o altro nome in forma di confronto: id} delle voci di un tipo; i nomi vengono prima degli altri nomi."""
    out: dict[str, int] = {}
    ids = []
    for vid, n in conn.execute(sa.select(voce.c.id, voce.c.nome_norm).where(voce.c.tipo == tipo).order_by(voce.c.id)):
        out.setdefault(n, vid)
        ids.append(vid)
    if ids:
        for vid, n in conn.execute(sa.select(voce_alias.c.voce_id, voce_alias.c.testo_norm)
                                   .where(voce_alias.c.voce_id.in_(ids)).order_by(voce_alias.c.id)):
            out.setdefault(n, vid)
    return out


def _effetti(m: dict):
    def giu(effs):
        for e in effs or []:
            if isinstance(e, dict):
                yield e
                yield from giu(e.get("figli"))
    yield from giu(m.get("effetti"))
    yield from giu([i.get("effetto") for i in m.get("interazioni") or [] if isinstance(i, dict)])
    yield from giu([r.get("effetto") for r in m.get("rider") or [] if isinstance(r, dict)])


def _campi(m: dict, fn) -> None:
    """Passa ogni etichetta della meccanica da `fn(testo, citata) -> testo`: `citata` = scritta con il `#` (un'abilità
    citata che è un'etichetta). Le abilità citate senza `#` non sono etichette e non si toccano."""
    if isinstance(m.get("etichette"), list):
        m["etichette"] = [fn(x, False) if isinstance(x, str) else x for x in m["etichette"]]
    for r in m.get("rider") or []:
        if isinstance(r, dict) and isinstance(r.get("etichetta"), str) and r["etichetta"].strip():
            r["etichetta"] = fn(r["etichetta"], False)

    def cit(x):
        return fn(x, True) if isinstance(x, str) and x.strip().startswith("#") else x
    for e in _effetti(m):
        tr = e.get("trigger")
        if isinstance(tr, dict) and tr.get("evento") == "dopo_abilita" and tr.get("abilita"):
            tr["abilita"] = cit(tr["abilita"])
    for i in m.get("interazioni") or []:
        if isinstance(i, dict) and i.get("dopo"):
            i["dopo"] = cit(i["dopo"])
    if isinstance(m.get("fusione"), list):
        m["fusione"] = [cit(x) for x in m["fusione"]]


class _Conta:
    def __init__(self):
        self.meccaniche = self.cambiate = self.convertiti = 0
        self.nate: dict[str, int] = {}
        self.riusate: dict[str, int] = {}


def _meccaniche(conn, tabelle: set[str]):
    for tabella, chiave in CON_MECH:
        if tabella not in tabelle:
            continue
        t = sa.Table(tabella, sa.MetaData(), sa.Column(chiave, sa.Integer, primary_key=True), sa.Column("mech", sa.JSON))
        for pk, m in conn.execute(sa.select(t.c[chiave], t.c.mech).where(t.c.mech.is_not(None))).all():
            if isinstance(m, dict):
                yield t, t.c[chiave], pk, m


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "voce" not in tabelle:
        return
    tipi = R70._tipi_voce_ora(conn)
    if tipi and TIPO not in tipi:
        R67._tipi_voce(conn, tipi + [TIPO])
    sfere: dict[str, int] = {}
    if "sfera" in tabelle:
        for vid, codice in conn.execute(sa.select(sfera.c.voce_id, sfera.c.codice)):
            sfere.setdefault(_norm(codice), vid)
    for n, vid in _nomi_di(conn, "sfera").items():
        sfere.setdefault(n, vid)
    dei = _nomi_di(conn, "dio")
    etichette = _nomi_di(conn, TIPO)
    ora = _ora()
    conta = _Conta()

    def rif(testo: str, citata: bool) -> str:
        t = testo.strip().lstrip("#").strip()
        if not t or _RIF.match(t):
            return testo
        n = _norm(t)
        vid = sfere.get(n) or dei.get(n)
        if vid is None:
            vid = etichette.get(n)
            if vid is None:
                vid = conn.execute(voce.insert().values(
                    tipo=TIPO, sottotipo="", nome=re.sub(r"\s+", " ", t)[:120], nome_norm=n, descrizione=None,
                    stato="abbozzo", created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
                etichette[n] = vid
                conta.nate[t] = vid
            elif vid not in conta.nate.values():
                conta.riusate.setdefault(t, vid)
        conta.convertiti += 1
        return ("#" if citata else "") + f"{PREFISSO}{vid}"

    for t, col, pk, m in list(_meccaniche(conn, tabelle)):
        conta.meccaniche += 1
        nuova = copy.deepcopy(m)
        _campi(nuova, rif)
        if isinstance(nuova.get("etichette"), list):  # due nomi della stessa etichetta: una volta sola
            nuova["etichette"] = list(dict.fromkeys(nuova["etichette"]))
        if nuova != m:
            conta.cambiate += 1
            conn.execute(sa.update(t).where(col == pk).values(mech=nuova))
    log.info("Revisione 0078: %d meccaniche lette, %d cambiate, %d etichette convertite per id; %d etichette nate "
             "abbozzo, %d riusate.", conta.meccaniche, conta.cambiate, conta.convertiti, len(conta.nate),
             len(set(conta.riusate.values())))
    for nome, vid in sorted(conta.nate.items()):
        log.info("Revisione 0078: nata l'etichetta «%s» (voce %d), abbozzo da completare.", nome, vid)
    for nome, vid in sorted(conta.riusate.items()):
        log.info("Revisione 0078: «%s» è l'etichetta già nel catalogo (voce %d).", nome, vid)


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "voce" not in tabelle:
        return
    nomi = dict(conn.execute(sa.select(voce.c.id, voce.c.nome).where(voce.c.tipo == TIPO)).all())
    tornati = 0

    def nome(testo: str, citata: bool) -> str:
        nonlocal tornati
        t = testo.strip().lstrip("#").strip()
        g = _RIF.match(t)
        if g and int(g.group(1)) in nomi:
            tornati += 1
            return ("#" if citata else "") + nomi[int(g.group(1))]
        return testo

    if nomi:
        for t, col, pk, m in list(_meccaniche(conn, tabelle)):
            nuova = copy.deepcopy(m)
            _campi(nuova, nome)
            if nuova != m:
                conn.execute(sa.update(t).where(col == pk).values(mech=nuova))
        ids = sorted(nomi)
        conn.execute(sa.delete(voce_alias).where(voce_alias.c.voce_id.in_(ids)))
        if "voce_flag" in tabelle:
            conn.execute(sa.delete(voce_flag).where(voce_flag.c.voce_id.in_(ids)))
        conn.execute(sa.delete(voce).where(voce.c.id.in_(ids)))
    tipi = R70._tipi_voce_ora(conn)
    if TIPO in tipi:
        R67._tipi_voce(conn, [x for x in tipi if x != TIPO])
    log.info("Revisione 0078, all'indietro: %d riferimenti a etichette tornati nomi, %d etichette tolte dal catalogo.",
             tornati, len(nomi))
