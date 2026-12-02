"""Gli status nelle meccaniche per id (D1, D4, D356; scelte tecniche 4650–4659).

Revisione 0077 (precedente: 0076).
- **Converti** (D1, D4): nelle meccaniche salvate (`abilita.mech`, `particolarita.mech`) ogni status indicato con il
  **nome** diventa il suo riferimento, la forma che la meccanica usa già per ogni altra entità: `voce:<id>` per lo
  status di un'azione («rimuovi», «consuma»), di una condizione, di uno scaling, di un costo in stack e di una combo
  (`consuma_status`); l'**id** (un intero) per lo status di un'applicazione (`azione.applicazione.status_id`, D131),
  anche quando era scritto `voce:<id>`. Il nome si cerca come lo cerca il programma (`status.risolvi`): senza
  maiuscole, accenti e spazi doppi, fra i nomi e gli altri nomi delle voci di tipo `status`.
- Un nome che non è uno status del catalogo **resta com'è** e va nel registro come avviso: nessuno status si inventa
  (D4, D59). Il programma lo tratta come prima (un'etichetta senza meccanica, scelta tecnica 200) e l'editor lo segna
  da sostituire.
- **D356, lo status abbozzo**: nessuna colonna nuova. Lo stato `abbozzo` è della voce (`voce.stato`, D6) e vale già
  per ogni tipo, status compresi: qui non c'è nulla da aggiungere.

Idempotente: un riferimento resta un riferimento; una seconda esecuzione non trova nomi da convertire.

Tornando indietro non c'è nulla da disfare: la forma per id è quella che il programma della 0076 scrive e legge già
(un nome lo traduceva in id in un punto solo). I nomi di prima non si riscrivono: il registro lo dice.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import copy
import logging
import re
import unicodedata

from alembic import op
import sqlalchemy as sa


revision = '0077'
down_revision = '0076'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PREFISSO = "voce:"
_RIF = re.compile(r"^voce:([0-9]{1,12})$")
# le tabelle con una meccanica salvata (JSON): {tabella: chiave}
CON_MECH = (("abilita", "voce_id"), ("particolarita", "id"))

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("nome_norm", sa.String))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("voce_id", sa.Integer), sa.Column("testo_norm", sa.String))


def _norm(testo) -> str:
    """Come app/catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _status(conn) -> tuple[set[int], dict[str, int]]:
    """Gli id degli status del catalogo e {nome o altro nome in forma di confronto: id}. I nomi vengono prima degli
    altri nomi, come in `status.risolvi`."""
    ids, nomi = set(), {}
    for vid, n in conn.execute(sa.select(voce.c.id, voce.c.nome_norm).where(voce.c.tipo == "status")):
        ids.add(vid)
        nomi.setdefault(n, vid)
    if ids and "voce_alias" in sa.inspect(conn).get_table_names():
        for vid, n in conn.execute(sa.select(voce_alias.c.voce_id, voce_alias.c.testo_norm)
                                   .where(voce_alias.c.voce_id.in_(sorted(ids))).order_by(voce_alias.c.id)):
            nomi.setdefault(n, vid)
    return ids, nomi


def _effetti(m: dict):
    def giu(effs):
        for e in effs or []:
            if isinstance(e, dict):
                yield e
                yield from giu(e.get("figli"))
    yield from giu(m.get("effetti"))
    yield from giu([i.get("effetto") for i in m.get("interazioni") or [] if isinstance(i, dict)])
    yield from giu([r.get("effetto") for r in m.get("rider") or [] if isinstance(r, dict)])


class _Conta:
    def __init__(self):
        self.meccaniche = self.cambiate = self.convertiti = 0
        self.ignoti: dict[str, int] = {}


def converti_mech(m, ids: set[int], nomi: dict[str, int], conta: _Conta):
    """La meccanica con gli status per riferimento; `conta` registra i convertiti e i nomi che non si trovano.
    Ritorna (meccanica, cambiata?)."""
    if not isinstance(m, dict):
        return m, False
    out = copy.deepcopy(m)
    cambiata = False

    def rif(testo, intero: bool):
        nonlocal cambiata
        if isinstance(testo, int) and not isinstance(testo, bool):
            return testo
        t = str(testo or "").strip()
        if not t:
            return testo
        g = _RIF.match(t)
        if g:  # già un riferimento: l'applicazione lo vuole intero (D131)
            if intero:
                cambiata = True
                conta.convertiti += 1
                return int(g.group(1))
            return testo
        sid = nomi.get(_norm(t))
        if sid is None:
            conta.ignoti[t] = conta.ignoti.get(t, 0) + 1
            return testo
        cambiata = True
        conta.convertiti += 1
        return sid if intero else f"{PREFISSO}{sid}"

    def campo(d, chiave, intero=False):
        if isinstance(d, dict) and d.get(chiave) not in (None, ""):
            d[chiave] = rif(d[chiave], intero)

    for e in _effetti(out):
        az = e.get("azione")
        if isinstance(az, dict):
            campo(az, "status")
            campo(az.get("applicazione"), "status_id", intero=True)
        for c in (e.get("condizioni") or []) + (e.get("scaling") or []):
            campo(c, "status")
    for c in out.get("costi") or []:
        campo(c, "status")
    for i in out.get("interazioni") or []:
        campo(i, "consuma_status")
    return out, cambiata


def upgrade() -> None:
    conn = op.get_bind()
    tabelle = set(sa.inspect(conn).get_table_names())
    if "voce" not in tabelle:
        return
    ids, nomi = _status(conn)
    conta = _Conta()
    for tabella, chiave in CON_MECH:
        if tabella not in tabelle:
            continue
        t = sa.Table(tabella, sa.MetaData(), sa.Column(chiave, sa.Integer, primary_key=True), sa.Column("mech", sa.JSON))
        for pk, m in conn.execute(sa.select(t.c[chiave], t.c.mech).where(t.c.mech.is_not(None))).all():
            if not isinstance(m, dict):
                continue
            conta.meccaniche += 1
            nuova, cambiata = converti_mech(m, ids, nomi, conta)
            if cambiata:
                conta.cambiate += 1
                conn.execute(sa.update(t).where(t.c[chiave] == pk).values(mech=nuova))
    log.info("Revisione 0077: %d meccaniche lette, %d cambiate, %d riferimenti a status convertiti per id, "
             "%d nomi non trovati.", conta.meccaniche, conta.cambiate, conta.convertiti, sum(conta.ignoti.values()))
    for nome, n in sorted(conta.ignoti.items()):
        log.warning("Revisione 0077: «%s» (%d volte) non è uno status del catalogo: resta scritto così, l'editor delle "
                    "meccaniche lo segna da sostituire (D4: nessuno status si inventa).", nome, n)


def downgrade() -> None:
    log.info("Revisione 0077, all'indietro: nulla da disfare. Gli status per id sono la forma che la 0076 scrive e "
             "legge già; i nomi di prima non si riscrivono.")
