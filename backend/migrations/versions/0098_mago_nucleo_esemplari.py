"""Il Mago con il Dardo arcano, il nucleo magico come skill, le ricariche degli esemplari (D396–D400; 2026-12-04).

Revisione 0098 (precedente: 0097).
- **Il seme del catalogo** (`semina`, solo su un DB che ha già il catalogo; su un DB vuoto lo usa il seed dell'app dopo
  le classi, app/classi.py `assicura_mago`):
  - **«Dardo arcano»** (D397): l'incantesimo di Vis, 20 MP, ricarica 1 turno, colpisce sempre (senza tiro per
    colpire), etichette Vis e «Proiettile» (un'etichetta del catalogo: se non c'è nasce abbozzo, come la crea
    `etichette.trova_o_crea`). Un incantesimo che si chiama ancora «Dardo Magico» si **rinomina per id** (il nome
    di prima resta un altro nome); se c'è già un «Dardo arcano» si lascia com'è;
  - **la classe «Mago» concede**, non vincolate, la conoscenza di Vis al grado I e «Dardo arcano» al grado I (D397;
    «Grimorio Basilare» la concedeva già). Chi ha già la classe le riceve adesso, come quando il Master aggiunge una
    concessione non vincolata (`concessioni.imposta`): un'istanza sua al grado I, se non la conosce già, e la
    consegna contata;
  - il testo «Dardo Magico» nelle descrizioni della classe «Mago» e di «Grimorio Basilare» diventa «Dardo arcano»;
  - **«Nucleo magico»** (D398): una skill con i suoi gradi e il flag `nucleo_magico` (la categoria «Generale», se
    c'è); le tre regole del divisore della moltiplicazione magica (`magia_divisore_base` 100, `_passo` 10,
    `_minimo` 10), se mancano.
- **Contrai** `characters`: la colonna `magia` (il nucleo e i talenti scritti a mano) si toglie (D398). **Conversione
  fedele (D59)**: chi aveva nucleo + talenti > 0 riceve un'istanza sua di «Nucleo magico» al grado nucleo + talenti
  (al massimo X: il divisore non scende sotto il minimo già al grado 9).
- **Le abilità della specie sugli esemplari** (D400): la specie diventa una fonte che l'esemplare detiene e che lo
  vincola. Ogni esemplare che c'è riceve, per ogni concessione di abilità della sua specie, l'istanza che l'app gli
  darebbe: per una vincolata il livello concesso (`concessione_id`, al grado della concessione), per una non
  vincolata un'istanza sua al grado della concessione (se non la conosce già) e la consegna contata.
- **Espandi** `ricarica` e `passiva_spesa` (D400): la colonna `creatura_id` (l'esemplare, ON DELETE CASCADE), il
  vincolo del portatore diventa «esattamente uno fra PG, PNG ed esemplare», UNIQUE(creatura_id, abilita_id). Le
  tabelle si ricostruiscono tenendo il contatore degli id (AUTOINCREMENT), come la 0097.

Idempotente. Tornando indietro (`downgrade`): `characters.magia` torna, con il nucleo = il grado più alto di «Nucleo
magico» (talenti 0); **si perdono** le ricariche e lo scudo speso degli esemplari (il registro dice quante righe), le
istanze vincolate degli esemplari alle concessioni della loro specie e le tre regole del divisore. Restano nel catalogo «Dardo arcano», «Nucleo magico», le concessioni del Mago e le istanze:
il programma di prima le legge come ogni voce.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0098'
down_revision = '0097'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

DARDO = "Dardo arcano"
DARDO_PRIMA = "Dardo Magico"
DARDO_DESCRIZIONE = "Un proiettile di energia arcana che colpisce sempre."
PROIETTILE = "Proiettile"
MAGO = "Mago"
GRIMORIO = "Grimorio Basilare"
VIS = "Vis"
MP = "MP"
NUCLEO = "Nucleo magico"
NUCLEO_FLAG = "nucleo_magico"
NUCLEO_DESCRIZIONE = ("Il nucleo da cui nasce la magia di chi lancia: ogni grado abbassa il divisore della "
                      "moltiplicazione magica (D398).")
NUCLEO_CATEGORIA = "Generale"
GRADO_MAX = 10
# D398, D26: i numeri del divisore della moltiplicazione magica, max(minimo, base − passo × gradi)
REGOLE = {"magia_divisore_base": 100.0, "magia_divisore_passo": 10.0, "magia_divisore_minimo": 10.0}
_UN_PORTATORE = "(pg_id IS NOT NULL) + (npc_id IS NOT NULL) + (creatura_id IS NOT NULL) = 1"
_DUE_PORTATORI = "(pg_id IS NULL) <> (npc_id IS NULL)"
CON_ESEMPLARE = ("ricarica", "passiva_spesa")

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer), sa.Column("sfera_id", sa.Integer),
                   sa.Column("categoria_id", sa.Integer), sa.Column("livello_lancio", sa.Integer))
incantesimo_sfera = sa.Table("incantesimo_sfera", md, sa.Column("abilita_id", sa.Integer, primary_key=True),
                             sa.Column("sfera_id", sa.Integer, primary_key=True),
                             sa.Column("grado_richiesto", sa.Integer))
sfera = sa.Table("sfera", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
categoria_skill = sa.Table("categoria_skill", md, sa.Column("voce_id", sa.Integer, primary_key=True))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                       sa.Column("parametri", sa.JSON), sa.Column("vincolata", sa.Boolean))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("concessione_id", sa.Integer), sa.Column("pg_id", sa.Integer),
                    sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
                    sa.Column("quante", sa.Integer), sa.Column("ultima_at", sa.String))
creatura_istanza = sa.Table("creatura_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                            sa.Column("creatura_id", sa.Integer))
pg_classe = sa.Table("pg_classe", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                     sa.Column("npc_id", sa.Integer), sa.Column("classe_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("creatura_id", sa.Integer),
                      sa.Column("abilita_id", sa.Integer), sa.Column("grado", sa.Integer), sa.Column("pct", sa.Float),
                      sa.Column("cicli_chiusi", sa.Integer), sa.Column("usi", sa.Integer),
                      sa.Column("acquisita_at", sa.String), sa.Column("concessione_id", sa.Integer),
                      sa.Column("provvisoria", sa.Boolean), sa.Column("fuso_in_id", sa.Integer),
                      sa.Column("particolarita_id", sa.Integer))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("magia", sa.JSON))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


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


def _ultimo_id(conn, tabella: str):
    if conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return None
    return conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))


class _Ricostruita:
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0097."""

    def __init__(self, conn, tabella: str):
        self.conn, self.tabella = conn, tabella

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella)
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn, sqlite_autoincrement=True)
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


# ---------------------------------------------------------------- il seme

def _trova(conn, tipo: str, sottotipo: str | None, nome: str) -> int | None:
    """La voce con quel nome o altro nome (stesso tipo; sottotipo se indicato), la più vecchia."""
    n = norm(nome)
    filtro = [voce.c.tipo == tipo] + ([voce.c.sottotipo == sottotipo] if sottotipo is not None else [])
    vid = conn.scalar(sa.select(voce.c.id).where(*filtro, voce.c.nome_norm == n).order_by(voce.c.id).limit(1))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                          .where(*filtro, voce_alias.c.testo_norm == n).order_by(voce.c.id).limit(1))
    return vid


def _nuova_voce(conn, tipo: str, sottotipo: str, nome: str, descrizione: str | None, stato: str = "definita") -> int:
    ora = _ora()
    return conn.execute(voce.insert().values(tipo=tipo, sottotipo=sottotipo, nome=nome, nome_norm=norm(nome),
                                             descrizione=descrizione, stato=stato, created_at=ora, updated_at=ora,
                                             version=1)).inserted_primary_key[0]


def _alias(conn, vid: int, testo: str) -> None:
    if conn.scalar(sa.select(voce_alias.c.id).where(voce_alias.c.voce_id == vid,
                                                    voce_alias.c.testo_norm == norm(testo))) is None:
        conn.execute(voce_alias.insert().values(voce_id=vid, testo=testo, testo_norm=norm(testo)))


def _flag(conn, vid: int, f: str) -> None:
    if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == vid, voce_flag.c.flag == f)) is None:
        conn.execute(voce_flag.insert().values(voce_id=vid, flag=f, valore=None))


def mech_dardo(mp_id: int, vis_id: int, proiettile_id: int) -> dict:
    """La meccanica di «Dardo arcano» nella forma in cui il catalogo la salva (mech v1, riferimenti per id): 20 MP,
    ricarica 1 turno, al lancio un danno di Vis su un nemico a distanza, senza tiro per colpire."""
    return {"v": 1, "tipo": "incantesimo",
            "costi": [{"risorsa": f"voce:{mp_id}", "valore": 20.0, "per": "lancio", "status": ""}],
            "cooldown": {"valore": 1, "unita": "turni"}, "usi": None, "timing": "mio_turno", "azione": "principale",
            "durata": {"tipo": "istantaneo", "turni": 0, "interrompibile": True}, "tiro_colpire": False,
            "rischio": 0.0, "etichette": [f"voce:{vis_id}", f"voce:{proiettile_id}"],
            "effetti": [{"trigger": {"evento": "al_lancio", "chi": "se", "abilita": "", "soglia": 0.0},
                         "bersaglio": {"lato": "nemico", "forma": "singolo", "n": 1, "raggio": 0.0, "calo": 0.0,
                                       "portata": "distanza"},
                         "azione": {"op": "danno", "status": "", "stack": 1, "turni": 0, "stat": "", "valore": 0.0,
                                    "pct": 0.0, "risorsa": "", "modo": "", "nome": "", "hp": 0.0,
                                    "eccesso_scudo": False, "polarita": "", "testo": ""},
                         "formula": {"base": "incantesimo", "min": 0.0, "max": 0.0, "dadi": "", "pct": 0.0,
                                     "di": "bersaglio", "quale": "max", "molt": "nessuno", "tipo": f"voce:{vis_id}",
                                     "penetrazione": 0.0, "sfera": ""},
                         "condizioni": [], "scaling": [], "probabilita": 100.0, "critico": 0.0, "ritardo": 0,
                         "figli": []}],
            "interazioni": [], "rider": [], "fusione": []}


def _dardo(conn) -> int | None:
    """«Dardo arcano» (D397): rinomina per id un «Dardo Magico» che c'è già, altrimenti nasce. None se il catalogo
    non ha ancora la sfera Vis o la risorsa MP."""
    vis = conn.scalar(sa.select(sfera.c.voce_id).where(sfera.c.codice == VIS))
    mp = conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.codice == MP))
    if vis is None or mp is None:
        return None
    did = _trova(conn, "abilita", "incantesimo", DARDO)
    if did is not None:
        return did
    prima = _trova(conn, "abilita", "incantesimo", DARDO_PRIMA)
    if prima is not None:  # per id, mai per nome a programma avviato: il nome di prima resta un altro nome
        conn.execute(voce.update().where(voce.c.id == prima).values(nome=DARDO, nome_norm=norm(DARDO),
                                                                    updated_at=_ora()))
        _alias(conn, prima, DARDO_PRIMA)
        return prima
    pid = _trova(conn, "etichetta", None, PROIETTILE)
    if pid is None:
        pid = _nuova_voce(conn, "etichetta", "", PROIETTILE, None, stato="abbozzo")
    did = _nuova_voce(conn, "abilita", "incantesimo", DARDO, DARDO_DESCRIZIONE)
    conn.execute(abilita.insert().values(voce_id=did, sottotipo="incantesimo", mech=mech_dardo(mp, vis, pid),
                                         mech_versione=1, livello_lancio=1))
    conn.execute(incantesimo_sfera.insert().values(abilita_id=did, sfera_id=vis, grado_richiesto=None))
    return did


def _consegna_ai_maghi(conn, mago: int, cid: int, oggetto_id: int) -> int:
    """Chi ha già la classe riceve la concessione nuova (non vincolata): un'istanza sua al grado I, se non conosce già
    l'abilità di suo, e la consegna contata. Ritorna a quanti."""
    n = 0
    for pg_id, npc_id in conn.execute(sa.select(pg_classe.c.pg_id, pg_classe.c.npc_id)
                                      .where(pg_classe.c.classe_id == mago).order_by(pg_classe.c.id)).all():
        chi = {"pg_id": pg_id} if pg_id is not None else {"npc_id": npc_id}
        col = pg_abilita.c.pg_id if pg_id is not None else pg_abilita.c.npc_id
        if conn.scalar(sa.select(consegna.c.id).where(consegna.c.concessione_id == cid,
                                                      (consegna.c.pg_id if pg_id is not None else consegna.c.npc_id)
                                                      == (pg_id if pg_id is not None else npc_id))) is not None:
            continue
        sua = conn.scalar(sa.select(pg_abilita.c.id).where(col == (pg_id if pg_id is not None else npc_id),
                                                           pg_abilita.c.abilita_id == oggetto_id,
                                                           pg_abilita.c.concessione_id.is_(None),
                                                           pg_abilita.c.particolarita_id.is_(None)).limit(1))
        if sua is None:
            conn.execute(pg_abilita.insert().values(**chi, abilita_id=oggetto_id, grado=1, pct=0.0, cicli_chiusi=0,
                                                    usi=0, acquisita_at=_ora(), provvisoria=False))
        conn.execute(consegna.insert().values(concessione_id=cid, **chi, quante=1, ultima_at=_ora()))
        n += 1
    return n


def _mago(conn, dardo: int) -> None:
    """La classe «Mago» concede la conoscenza di Vis e «Dardo arcano», al grado I, non vincolate (D397)."""
    mago = _trova(conn, "classe", "", MAGO)
    vis = conn.scalar(sa.select(sfera.c.voce_id).where(sfera.c.codice == VIS))
    conoscenza = conn.scalar(sa.select(abilita.c.voce_id).where(abilita.c.sfera_id == vis)) if vis is not None else None
    if mago is None:
        return
    for oid in (conoscenza, dardo):
        if oid is None or conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == mago,
                                                                        concessione.c.oggetto_id == oid)) is not None:
            continue
        cid = conn.execute(concessione.insert().values(fonte_id=mago, oggetto_id=oid, parametri={"grado": 1},
                                                       vincolata=False)).inserted_primary_key[0]
        _consegna_ai_maghi(conn, mago, cid, oid)
    for vid in (mago, _trova(conn, "oggetto", "", GRIMORIO)):
        if vid is None:
            continue
        d = conn.scalar(sa.select(voce.c.descrizione).where(voce.c.id == vid))
        if d and DARDO_PRIMA in d:
            conn.execute(voce.update().where(voce.c.id == vid).values(descrizione=d.replace(DARDO_PRIMA, DARDO)))


def _nucleo(conn) -> int:
    """La skill «Nucleo magico» con il flag `nucleo_magico` (D398): quella che ha già il flag, altrimenti nasce."""
    gia = conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == NUCLEO_FLAG)
                      .order_by(voce_flag.c.voce_id).limit(1))
    if gia is not None:
        return gia
    nid = _trova(conn, "abilita", "skill", NUCLEO)
    if nid is None:
        cat = _trova(conn, "categoria_skill", "", NUCLEO_CATEGORIA)
        cat = cat if cat is not None and conn.scalar(sa.select(categoria_skill.c.voce_id)
                                                     .where(categoria_skill.c.voce_id == cat)) is not None else None
        nid = _nuova_voce(conn, "abilita", "skill", NUCLEO, NUCLEO_DESCRIZIONE)
        conn.execute(abilita.insert().values(voce_id=nid, sottotipo="skill", mech=sa.null(), mech_versione=1,
                                             categoria_id=cat))
    _flag(conn, nid, NUCLEO_FLAG)
    return nid


def regole(conn) -> int:
    """Le regole del divisore che mancano, con il valore di partenza. Ritorna quante ne ha scritte."""
    if "regola" not in _tabelle(conn):
        return 0
    presenti = set(conn.scalars(sa.select(regola.c.chiave)))
    nuove = [{"chiave": k, "valore": v} for k, v in REGOLE.items() if k not in presenti]
    if nuove:
        conn.execute(sa.insert(regola), nuove)
    return len(nuove)


def semina(conn) -> dict:
    """«Dardo arcano», le concessioni del Mago, «Nucleo magico» con il suo flag (D397, D398). Solo su un DB che ha già
    il catalogo delle abilità; è anche ciò che usa l'app su un DB nuovo (app/classi.py, `assicura_mago`), dopo le
    classi. Ritorna {dardo, nucleo} (id); vuoto se il catalogo non c'è ancora."""
    if not {"voce", "abilita", "sfera", "risorsa", "concessione"} <= _tabelle(conn) \
            or not conn.scalar(sa.select(sa.func.count()).select_from(sfera)):
        return {}
    dardo = _dardo(conn)
    if dardo is not None:
        _mago(conn, dardo)
    return {"dardo": dardo, "nucleo": _nucleo(conn)}


# ---------------------------------------------------------------- upgrade / downgrade

def _converti_magia(conn, nucleo: int | None) -> None:
    """D398, D59: nucleo + talenti scritti a mano diventano il grado di un'istanza sua di «Nucleo magico»."""
    if nucleo is None:
        return
    n = 0
    for cid, magia in conn.execute(sa.select(characters.c.id, characters.c.magia)).all():
        m = magia if isinstance(magia, dict) else {}
        try:
            gradi = int(m.get("nucleo") or 0) + int(m.get("talenti") or 0)
        except (TypeError, ValueError):
            gradi = 0
        if gradi <= 0 or conn.scalar(sa.select(pg_abilita.c.id).where(pg_abilita.c.pg_id == cid,
                                                                      pg_abilita.c.abilita_id == nucleo)) is not None:
            continue
        conn.execute(pg_abilita.insert().values(pg_id=cid, abilita_id=nucleo, grado=min(gradi, GRADO_MAX), pct=0.0,
                                                cicli_chiusi=0, usi=0, acquisita_at=_ora(), provvisoria=False))
        n += 1
    if n:
        log.warning("D398 (0098): %s personaggi ricevono «Nucleo magico» al grado del nucleo e dei talenti scritti "
                    "a mano.", n)


def _grado(parametri) -> int:
    try:
        return min(max(int((parametri or {}).get("grado") or 1), 1), GRADO_MAX)
    except (TypeError, ValueError, AttributeError):
        return 1


def esemplari(conn) -> int:
    """D400: ogni esemplare riceve le abilità che la sua specie concede, come le darebbe l'app (`famigli`, la specie
    come fonte): una vincolata come livello concesso, una non vincolata consegnata. Ritorna quante istanze nascono."""
    if not {"creatura_istanza", "concessione", "pg_abilita", "consegna"} <= _tabelle(conn):
        return 0
    n = 0
    righe = conn.execute(sa.select(creatura_istanza.c.id, concessione.c.id, concessione.c.oggetto_id,
                                   concessione.c.parametri, concessione.c.vincolata)
                         .join(concessione, concessione.c.fonte_id == creatura_istanza.c.creatura_id)
                         .join(voce, voce.c.id == concessione.c.oggetto_id).where(voce.c.tipo == "abilita")
                         .order_by(creatura_istanza.c.id, concessione.c.id)).all()
    for eid, cid, aid, par, vincolata in righe:
        if vincolata:
            if conn.scalar(sa.select(pg_abilita.c.id).where(pg_abilita.c.creatura_id == eid,
                                                            pg_abilita.c.concessione_id == cid)) is None:
                conn.execute(pg_abilita.insert().values(creatura_id=eid, abilita_id=aid, grado=_grado(par), pct=0.0,
                                                        cicli_chiusi=0, usi=0, acquisita_at=_ora(),
                                                        concessione_id=cid, provvisoria=False))
                n += 1
            continue
        if conn.scalar(sa.select(consegna.c.id).where(consegna.c.concessione_id == cid,
                                                      consegna.c.creatura_id == eid)) is not None:
            continue
        if conn.scalar(sa.select(pg_abilita.c.id).where(pg_abilita.c.creatura_id == eid, pg_abilita.c.abilita_id == aid,
                                                        pg_abilita.c.concessione_id.is_(None))) is None:
            conn.execute(pg_abilita.insert().values(creatura_id=eid, abilita_id=aid, grado=_grado(par), pct=0.0,
                                                    cicli_chiusi=0, usi=0, acquisita_at=_ora(), provvisoria=False))
            n += 1
        conn.execute(consegna.insert().values(concessione_id=cid, creatura_id=eid, quante=1, ultima_at=_ora()))
    if n:
        log.warning("D400 (0098): %s istanze di abilità della specie nascono sugli esemplari.", n)
    return n


def upgrade() -> None:
    conn = op.get_bind()
    ids = semina(conn)
    regole(conn)
    if "magia" in _colonne(conn, "characters"):
        _converti_magia(conn, ids.get("nucleo"))
        with op.batch_alter_table("characters", schema=None, recreate="always") as b:
            b.drop_column("magia")
    esemplari(conn)
    for t in CON_ESEMPLARE:
        if t in _tabelle(conn) and "creatura_id" not in _colonne(conn, t):
            with _Ricostruita(conn, t) as b:
                b.add_column(sa.Column("creatura_id", sa.Integer(), nullable=True))
                b.create_foreign_key(b.f(f"fk_{t}_creatura_id_creatura_istanza"), "creatura_istanza",
                                     ["creatura_id"], ["id"], ondelete="CASCADE")
                b.create_index(b.f(f"ix_{t}_creatura_id"), ["creatura_id"], unique=False)
                b.create_unique_constraint(b.f(f"uq_{t}_creatura_id_abilita_id"), ["creatura_id", "abilita_id"])
                b.drop_constraint(b.f(f"ck_{t}_portatore"), type_="check")
                b.create_check_constraint(b.f(f"ck_{t}_portatore"), _UN_PORTATORE)


def downgrade() -> None:
    conn = op.get_bind()
    if {"creatura_istanza", "concessione", "pg_abilita"} <= _tabelle(conn):
        ids = [r for (r,) in conn.execute(
            sa.select(pg_abilita.c.id).join(creatura_istanza, creatura_istanza.c.id == pg_abilita.c.creatura_id)
            .join(concessione, concessione.c.id == pg_abilita.c.concessione_id)
            .where(concessione.c.fonte_id == creatura_istanza.c.creatura_id)).all()]
        if ids:
            conn.execute(sa.delete(pg_abilita).where(pg_abilita.c.id.in_(ids)))
            log.warning("D400 (0098): %s istanze vincolate degli esemplari alla loro specie si tolgono.", len(ids))
    for t in CON_ESEMPLARE:
        if t in _tabelle(conn) and "creatura_id" in _colonne(conn, t):
            tab = sa.table(t, sa.column("creatura_id", sa.Integer))
            via = conn.execute(sa.delete(tab).where(tab.c.creatura_id.is_not(None))).rowcount
            if via:
                log.warning("D400 (0098): %s righe di «%s» degli esemplari si perdono (il programma di prima non "
                            "le conosce).", via, t)
            with _Ricostruita(conn, t) as b:
                b.drop_constraint(b.f(f"ck_{t}_portatore"), type_="check")
                b.create_check_constraint(b.f(f"ck_{t}_portatore"), _DUE_PORTATORI)
                b.drop_constraint(b.f(f"uq_{t}_creatura_id_abilita_id"), type_="unique")
                b.drop_index(b.f(f"ix_{t}_creatura_id"))
                b.drop_constraint(b.f(f"fk_{t}_creatura_id_creatura_istanza"), type_="foreignkey")
                b.drop_column("creatura_id")
    if "characters" in _tabelle(conn) and "magia" not in _colonne(conn, "characters"):
        with op.batch_alter_table("characters", schema=None, recreate="always") as b:
            b.add_column(sa.Column("magia", sa.JSON(), nullable=True))
        nucleo = conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.flag == NUCLEO_FLAG)
                             .order_by(voce_flag.c.voce_id).limit(1))
        gradi = {}
        if nucleo is not None:
            for pg_id, g in conn.execute(sa.select(pg_abilita.c.pg_id, pg_abilita.c.grado).where(
                    pg_abilita.c.abilita_id == nucleo, pg_abilita.c.pg_id.is_not(None))).all():
                gradi[pg_id] = max(gradi.get(pg_id, 0), int(g or 0))
        for (cid,) in conn.execute(sa.select(characters.c.id)).all():
            conn.execute(characters.update().where(characters.c.id == cid)
                         .values(magia={"nucleo": gradi.get(cid, 0), "talenti": 0}))
        with op.batch_alter_table("characters", schema=None, recreate="always") as b:
            b.alter_column("magia", existing_type=sa.JSON(), nullable=False)
    if "regola" in _tabelle(conn):
        conn.execute(sa.delete(regola).where(regola.c.chiave.in_(list(REGOLE))))
