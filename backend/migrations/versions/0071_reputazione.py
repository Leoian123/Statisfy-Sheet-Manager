"""La reputazione per id (D333–D336; scelte tecniche 4220–4239).

Revisione 0071 (precedente: 0070).
- **Scale e fasce** (D334): `voce.tipo` ammette `scala_reputazione`; tabelle `scala_reputazione` (il bersaglio: png,
  dio, organizzazione, e per un'organizzazione anche un tipo; la portata) e `fascia_reputazione` (nome e valore da cui
  comincia). Il seme (`semina_scale`, che usa anche l'app su un DB nuovo): PNG ±10, organizzazioni ±100, regni ±1000
  (Ostile, Diffidente, Neutrale, Amico, Venerato), dei ±100 con le loro fasce (Blasfemo, Inviso, Ignoto, Gradito,
  Eletto).
- **La reputazione** (D333): `reputazione` (un PG verso un PNG, un dio o un'organizzazione: esattamente uno; il
  valore), con la storia `reputazione_evento` (il cambio, il valore dopo, il motivo, da dove: master, missione,
  innesco, conversione).
- **Da dove cambia** (D335): `missione_reputazione` (un finale o un obiettivo dà o toglie reputazione verso il
  committente o un'altra entità) e `innesco_reputazione` (a un'ora, ricorrente o no; il Master lo registra).
- **La conversione**: ogni riga di `characters.reputation` ({scope, target, value, range, label}) diventa una riga di
  `reputazione` se il bersaglio si trova per nome (un PNG, un dio, un'organizzazione; nome o alias, senza
  ambiguità), con un evento «conversione». **La gilda** (`characters.gilda`, {nome, ruolo}) diventa un'appartenenza
  all'organizzazione con quel nome, con il rango che ha il nome del ruolo (nasce se manca). Ciò che non si trova
  resta, leggibile, in `profile.alleanze` («Reputazione (da collegare): …», «Gilda (da collegare): …»): nessun dato
  perso, il registro lo elenca. Poi le colonne `gilda` e `reputation` si tolgono.

Idempotente: ogni passo solo se serve (la conversione solo finché le colonne ci sono).

Tornando indietro le colonne tornano: la reputazione dalle righe (con la scala e la fascia di adesso come «range» e
«label», il tipo del bersaglio come «scope») più le annotazioni, che si tolgono dal profilo; la gilda dall'annotazione
o dalla prima organizzazione del PG che non è un party né un regno. Le tabelle nuove si tolgono (il registro dice
quante righe di storia, di missioni e di inneschi si perdono).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0071'
down_revision = '0070'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPO = "scala_reputazione"
FASCE = (("Ostile", -1.0), ("Diffidente", -0.6), ("Neutrale", -0.2), ("Amico", 0.2), ("Venerato", 0.6))
FASCE_DEI = (("Blasfemo", -1.0), ("Inviso", -0.6), ("Ignoto", -0.2), ("Gradito", 0.2), ("Eletto", 0.6))
# Il seme delle scale (D334): nome, bersaglio, tipo di organizzazione (per nome) o nessuno, portata, fasce
SCALE = (("Reputazione verso i PNG", "png", None, 10, FASCE),
         ("Reputazione verso le organizzazioni", "organizzazione", None, 100, FASCE),
         ("Reputazione verso i regni", "organizzazione", "Regno", 1000, FASCE),
         ("Reputazione verso gli dei", "dio", None, 100, FASCE_DEI))
DA_COLLEGARE_REP = "Reputazione (da collegare): "
DA_COLLEGARE_GILDA = "Gilda (da collegare): "
NESSUNA = {"", "—", "-", "nessuna", "nessuna gilda"}

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("stato", sa.String))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String),
                      sa.Column("gilda", sa.JSON), sa.Column("reputation", sa.JSON), sa.Column("profile", sa.JSON))
npcs = sa.Table("npcs", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("name", sa.String))
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True))
regno = sa.Table("regno", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("tipo_id", sa.Integer))
rango = sa.Table("rango", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("regno_id", sa.Integer),
                 sa.Column("nome", sa.String), sa.Column("ordine", sa.Integer))
appartenenza = sa.Table("appartenenza", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("regno_id", sa.Integer), sa.Column("pg_id", sa.Integer),
                        sa.Column("rango_id", sa.Integer), sa.Column("esclusiva_tipo_id", sa.Integer),
                        sa.Column("entrato_at", sa.String))
campaigns = sa.Table("campaigns", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("ora_gioco", sa.Integer))
scala = sa.Table("scala_reputazione", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                 sa.Column("bersaglio", sa.String), sa.Column("tipo_organizzazione_id", sa.Integer),
                 sa.Column("portata", sa.Integer))
fascia = sa.Table("fascia_reputazione", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("scala_id", sa.Integer), sa.Column("nome", sa.String), sa.Column("da", sa.Integer))
reputazione = sa.Table("reputazione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                       sa.Column("npc_id", sa.Integer), sa.Column("dio_id", sa.Integer),
                       sa.Column("regno_id", sa.Integer), sa.Column("valore", sa.Integer))
evento = sa.Table("reputazione_evento", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("pg_id", sa.Integer), sa.Column("npc_id", sa.Integer), sa.Column("dio_id", sa.Integer),
                  sa.Column("regno_id", sa.Integer), sa.Column("bersaglio_nome", sa.String),
                  sa.Column("delta", sa.Integer), sa.Column("valore_dopo", sa.Integer), sa.Column("motivo", sa.String),
                  sa.Column("origine", sa.String), sa.Column("creato_at", sa.String), sa.Column("ora", sa.Integer))

UN_BERSAGLIO = "(npc_id IS NOT NULL) + (dio_id IS NOT NULL) + (regno_id IS NOT NULL) = 1"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0071", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


R67 = _revisione("0067_regni.py")
R68 = _revisione("0068_regni_risposte.py")
R70 = _revisione("0070_organizzazioni.py")


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _json(x, vuoto):
    if isinstance(x, str):
        try:
            x = json.loads(x)
        except ValueError:
            return vuoto
    return x if isinstance(x, type(vuoto)) else vuoto


# ---------------------------------------------------------------- il seme delle scale

def semina_scale(conn) -> int:
    """**Le scale di partenza** (D334): quelle che mancano (per bersaglio e tipo) nascono con le loro fasce; quelle
    che ci sono restano come il Master le ha lasciate. Ritorna quante ne nascono."""
    fatte, ora = 0, _ora()
    for nome, bersaglio, tipo_nome, portata, fasce in SCALE:
        tipo_id = None
        if tipo_nome is not None:
            tipo_id = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == R70.TIPO,
                                                             voce.c.nome_norm == R67.norm(tipo_nome)))
            if tipo_id is None:
                continue
        q = sa.select(scala.c.voce_id).where(scala.c.bersaglio == bersaglio)
        q = q.where(scala.c.tipo_organizzazione_id.is_(None) if tipo_id is None
                    else scala.c.tipo_organizzazione_id == tipo_id)
        if conn.scalar(q) is not None:
            continue
        vid = R67._voce(conn, TIPO, nome, None, ora)
        conn.execute(scala.insert().values(voce_id=vid, bersaglio=bersaglio, tipo_organizzazione_id=tipo_id,
                                           portata=portata))
        for n, quota in fasce:
            conn.execute(fascia.insert().values(scala_id=vid, nome=n, da=round(quota * portata)))
        fatte += 1
    return fatte


def _scala_di(conn, col: str, bid: int):
    """(portata, [(nome, da)]) della scala che vale per il bersaglio, come app/reputazione.scala_di."""
    if col == "regno_id":
        t = conn.scalar(sa.select(regno.c.tipo_id).where(regno.c.voce_id == bid))
        s = conn.execute(sa.select(scala).where(scala.c.bersaglio == "organizzazione",
                                                scala.c.tipo_organizzazione_id == t)).first() \
            or conn.execute(sa.select(scala).where(scala.c.bersaglio == "organizzazione",
                                                   scala.c.tipo_organizzazione_id.is_(None))).first()
    else:
        s = conn.execute(sa.select(scala).where(scala.c.bersaglio == ("png" if col == "npc_id" else "dio"))).first()
    if s is None:
        return 0, []
    fs = conn.execute(sa.select(fascia.c.nome, fascia.c.da).where(fascia.c.scala_id == s.voce_id)
                      .order_by(fascia.c.da)).all()
    return s.portata, [(f.nome, f.da) for f in fs]


# ---------------------------------------------------------------- le tabelle nuove

def _crea_tabelle(conn) -> None:
    t = _tabelle(conn)
    fk, pk, uq, ck = R67._fk, R67._pk, R67._uq, R67._ck
    if "scala_reputazione" not in t:
        n = "scala_reputazione"
        op.create_table(n, sa.Column("voce_id", sa.Integer(), nullable=False),
                        sa.Column("bersaglio", sa.String(length=20), nullable=False),
                        sa.Column("tipo_organizzazione_id", sa.Integer(), nullable=True),
                        sa.Column("portata", sa.Integer(), nullable=False),
                        ck(n, "bersaglio", "bersaglio IN ('png', 'dio', 'organizzazione')"),
                        ck(n, "tipo", "tipo_organizzazione_id IS NULL OR bersaglio = 'organizzazione'"),
                        ck(n, "portata", "portata >= 1"),
                        fk(n, "voce_id", "voce"), fk(n, "tipo_organizzazione_id", "voce", ondelete="CASCADE"),
                        pk(n, "voce_id"), uq(n, "bersaglio", "tipo_organizzazione_id"))
        R67._indici(n, "tipo_organizzazione_id")
    if "fascia_reputazione" not in t:
        n = "fascia_reputazione"
        op.create_table(n, R67._id(), sa.Column("scala_id", sa.Integer(), nullable=False),
                        sa.Column("nome", sa.String(length=40), nullable=False),
                        sa.Column("da", sa.Integer(), nullable=False),
                        fk(n, "scala_id", "scala_reputazione", "voce_id", "CASCADE"), pk(n),
                        uq(n, "scala_id", "nome"), uq(n, "scala_id", "da"), sqlite_autoincrement=True)
        R67._indici(n, "scala_id")
    def bersagli():  # colonne nuove per ogni tabella (una colonna sta in una tabella sola)
        return [sa.Column(c, sa.Integer(), nullable=True) for c in ("npc_id", "dio_id", "regno_id")]
    if "reputazione" not in t:
        n = "reputazione"
        op.create_table(n, R67._id(), sa.Column("pg_id", sa.Integer(), nullable=False),
                        *bersagli(),
                        sa.Column("valore", sa.Integer(), server_default="0", nullable=False),
                        ck(n, "bersaglio", UN_BERSAGLIO),
                        fk(n, "pg_id", "characters", ondelete="CASCADE"), fk(n, "npc_id", "npcs", ondelete="CASCADE"),
                        fk(n, "dio_id", "dio", "voce_id", "CASCADE"), fk(n, "regno_id", "regno", "voce_id", "CASCADE"),
                        pk(n), uq(n, "pg_id", "npc_id"), uq(n, "pg_id", "dio_id"), uq(n, "pg_id", "regno_id"),
                        sqlite_autoincrement=True)
        R67._indici(n, "pg_id", "npc_id", "dio_id", "regno_id")
    if "reputazione_evento" not in t:
        n = "reputazione_evento"
        op.create_table(n, R67._id(), sa.Column("pg_id", sa.Integer(), nullable=False),
                        *bersagli(),
                        sa.Column("bersaglio_nome", sa.String(length=120), server_default="", nullable=False),
                        sa.Column("delta", sa.Integer(), nullable=False),
                        sa.Column("valore_dopo", sa.Integer(), nullable=False),
                        sa.Column("motivo", sa.String(length=500), server_default="", nullable=False),
                        sa.Column("origine", sa.String(length=20), nullable=False),
                        sa.Column("partecipazione_id", sa.Integer(), nullable=True),
                        sa.Column("creato_at", sa.String(length=40), server_default="", nullable=False),
                        sa.Column("ora", sa.Integer(), server_default="0", nullable=False),
                        ck(n, "origine", "origine IN ('master', 'missione', 'innesco', 'conversione')"),
                        fk(n, "pg_id", "characters", ondelete="CASCADE"), fk(n, "npc_id", "npcs", ondelete="SET NULL"),
                        fk(n, "dio_id", "dio", "voce_id", "SET NULL"),
                        fk(n, "regno_id", "regno", "voce_id", "SET NULL"),
                        fk(n, "partecipazione_id", "missione_partecipazione", ondelete="SET NULL"), pk(n),
                        sqlite_autoincrement=True)
        R67._indici(n, "pg_id", "npc_id", "dio_id", "regno_id", "partecipazione_id")
    if "missione_reputazione" not in t:
        n = "missione_reputazione"
        op.create_table(n, R67._id(), sa.Column("finale_id", sa.Integer(), nullable=True),
                        sa.Column("obiettivo_id", sa.Integer(), nullable=True),
                        sa.Column("verso_committente", sa.Boolean(), server_default="0", nullable=False),
                        *bersagli(),
                        sa.Column("valore", sa.Integer(), nullable=False),
                        ck(n, "elemento", "(finale_id IS NOT NULL) + (obiettivo_id IS NOT NULL) = 1"),
                        ck(n, "verso", "verso_committente + (npc_id IS NOT NULL) + (dio_id IS NOT NULL) + "
                                       "(regno_id IS NOT NULL) = 1"),
                        ck(n, "valore", "valore <> 0"),
                        fk(n, "finale_id", "missione_finale", ondelete="CASCADE"),
                        fk(n, "obiettivo_id", "missione_obiettivo", ondelete="CASCADE"),
                        fk(n, "npc_id", "npcs", ondelete="CASCADE"), fk(n, "dio_id", "dio", "voce_id", "CASCADE"),
                        fk(n, "regno_id", "regno", "voce_id", "CASCADE"), pk(n), sqlite_autoincrement=True)
        R67._indici(n, "finale_id", "obiettivo_id")
    if "innesco_reputazione" not in t:
        n = "innesco_reputazione"
        op.create_table(n, R67._id(), sa.Column("pg_id", sa.Integer(), nullable=False),
                        *bersagli(),
                        sa.Column("delta", sa.Integer(), nullable=False),
                        sa.Column("testo", sa.String(length=500), server_default="", nullable=False),
                        sa.Column("prossima_ora", sa.Integer(), nullable=False),
                        sa.Column("ogni_s", sa.Integer(), nullable=True),
                        sa.Column("attivo", sa.Boolean(), server_default="1", nullable=False),
                        ck(n, "bersaglio", UN_BERSAGLIO), ck(n, "ogni_s", "ogni_s IS NULL OR ogni_s > 0"),
                        ck(n, "delta", "delta <> 0"),
                        fk(n, "pg_id", "characters", ondelete="CASCADE"), fk(n, "npc_id", "npcs", ondelete="CASCADE"),
                        fk(n, "dio_id", "dio", "voce_id", "CASCADE"), fk(n, "regno_id", "regno", "voce_id", "CASCADE"),
                        pk(n), sqlite_autoincrement=True)
        R67._indici(n, "pg_id")


# ---------------------------------------------------------------- la conversione

def _per_nome(conn, nome: str, scope: str):
    """(colonna, id) del bersaglio con quel nome, o None se non c'è o è ambiguo. L'ambito di prima («PNG»,
    «Cosmica»…) dice dove cercare prima; se lì non c'è, si cerca ovunque."""
    k = R67.norm(nome)
    if not k:
        return None
    alias = sa.select(voce_alias.c.voce_id).where(voce_alias.c.testo_norm == k)
    trovati = {
        "npc_id": [i for i, n in conn.execute(sa.select(npcs.c.id, npcs.c.name).order_by(npcs.c.id)).all()
                   if R67.norm(n) == k],
        "dio_id": list(conn.scalars(sa.select(dio.c.voce_id).join(voce, voce.c.id == dio.c.voce_id)
                                    .where(sa.or_(voce.c.nome_norm == k, voce.c.id.in_(alias))))),
        "regno_id": list(conn.scalars(sa.select(regno.c.voce_id).join(voce, voce.c.id == regno.c.voce_id)
                                      .where(sa.or_(voce.c.nome_norm == k, voce.c.id.in_(alias))))),
    }
    s = R67.norm(scope)
    prima = "npc_id" if s in ("png", "npc", "personaggio") else "dio_id" if s in ("cosmica", "dio", "divina") else None
    if prima and len(trovati[prima]) == 1:
        return prima, trovati[prima][0]
    tutti = [(c, i) for c, ids in trovati.items() for i in ids]
    return tutti[0] if len(tutti) == 1 else None


def _intero(x) -> int:
    try:
        return int(round(float(x)))
    except (TypeError, ValueError):
        return 0


def _riga_testo(r: dict) -> str:
    v, rng = r.get("value"), r.get("range")
    num = f"{_num(v)}/{_num(rng)}" if v is not None else ""
    return " ".join(x for x in (str(r.get("scope") or "").strip(), num, str(r.get("label") or "").strip()) if x)


def _num(x) -> str:
    try:
        f = float(x)
    except (TypeError, ValueError):
        return "0"
    return str(int(f)) if f == int(f) else str(f)


def _annota(profilo: dict, righe: list[str]) -> dict:
    if not righe:
        return profilo
    testo = str(profilo.get("alleanze") or "")
    nuove = [x for x in righe if x not in testo.splitlines()]
    return {**profilo, "alleanze": "\n".join(([testo] if testo else []) + nuove)} if nuove else profilo


def _gilda_in_appartenenza(conn, pg_id: int, nome: str, ruolo: str, ora: str) -> bool:
    """La gilda trovata per nome diventa un'appartenenza (con il rango del ruolo). Falso se non si può (non c'è,
    è ambigua, o il PG sta già in un'altra organizzazione dello stesso tipo esclusivo)."""
    k = R67.norm(nome)
    alias = sa.select(voce_alias.c.voce_id).where(voce_alias.c.testo_norm == k)
    org = list(conn.execute(sa.select(regno.c.voce_id, regno.c.tipo_id).join(voce, voce.c.id == regno.c.voce_id)
                            .where(sa.or_(voce.c.nome_norm == k, voce.c.id.in_(alias)))).all())
    if len(org) != 1:
        return False
    oid, tipo = org[0]
    if conn.scalar(sa.select(appartenenza.c.id).where(appartenenza.c.regno_id == oid,
                                                      appartenenza.c.pg_id == pg_id)) is not None:
        return True
    esclusivo = conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == tipo,
                                                                 voce_flag.c.flag == "esclusiva")) is not None
    if esclusivo and conn.scalar(sa.select(appartenenza.c.id).where(appartenenza.c.pg_id == pg_id,
                                                                    appartenenza.c.esclusiva_tipo_id == tipo)):
        return False
    rid = None
    if ruolo:
        rid = conn.scalar(sa.select(rango.c.id).where(rango.c.regno_id == oid, rango.c.nome == ruolo[:80]))
        if rid is None:
            rid = conn.execute(rango.insert().values(regno_id=oid, nome=ruolo[:80], ordine=0)).inserted_primary_key[0]
    conn.execute(appartenenza.insert().values(regno_id=oid, pg_id=pg_id, rango_id=rid,
                                              esclusiva_tipo_id=tipo if esclusivo else None, entrato_at=ora))
    return True


def converti(conn) -> dict:
    """Le colonne `reputation` e `gilda` diventano righe (vedi in cima). Ritorna i conteggi."""
    conti = {"reputazioni": 0, "reputazioni_da_collegare": 0, "gilde": 0, "gilde_da_collegare": 0}
    ora = _ora()
    adesso = conn.scalar(sa.select(campaigns.c.ora_gioco).order_by(campaigns.c.id).limit(1)) or 0
    for c in conn.execute(sa.select(characters).order_by(characters.c.id)).all():
        note: list[str] = []
        for r in _json(c.reputation, []):
            if not isinstance(r, dict):
                continue
            trovato = _per_nome(conn, str(r.get("target") or ""), str(r.get("scope") or ""))
            valore = _intero(r.get("value"))
            if trovato is None or conn.scalar(sa.select(reputazione.c.id).where(
                    reputazione.c.pg_id == c.id, getattr(reputazione.c, trovato[0]) == trovato[1])) is not None:
                note.append(f"{DA_COLLEGARE_REP}{r.get('target') or ''} — {_riga_testo(r)}")
                conti["reputazioni_da_collegare"] += 1
                log.warning("Revisione 0071: la reputazione di %s verso «%s» non ha un bersaglio (o è doppia): resta "
                            "nelle alleanze.", c.name, r.get("target"))
                continue
            col, bid = trovato
            conn.execute(reputazione.insert().values(pg_id=c.id, valore=valore, **{col: bid}))
            conn.execute(evento.insert().values(pg_id=c.id, bersaglio_nome=str(r.get("target") or "")[:120],
                                                delta=valore, valore_dopo=valore,
                                                motivo=f"Dalla scheda: {_riga_testo(r)}"[:500], origine="conversione",
                                                creato_at=ora, ora=adesso, **{col: bid}))
            conti["reputazioni"] += 1
        g = _json(c.gilda, {})
        nome, ruolo = str(g.get("nome") or "").strip(), str(g.get("ruolo") or "").strip()
        if R67.norm(nome) not in NESSUNA:
            if _gilda_in_appartenenza(conn, c.id, nome, ruolo, ora):
                conti["gilde"] += 1
            else:
                note.append(f"{DA_COLLEGARE_GILDA}{nome}" + (f" — {ruolo}" if ruolo else ""))
                conti["gilde_da_collegare"] += 1
                log.warning("Revisione 0071: la gilda «%s» di %s non è un'organizzazione: resta nelle alleanze.",
                            nome, c.name)
        if note:
            conn.execute(sa.update(characters).where(characters.c.id == c.id)
                         .values(profile=_annota(_json(c.profile, {}), note)))
    log.info("Revisione 0071: reputazioni %s convertite, %s da collegare; gilde %s convertite, %s da collegare.",
             conti["reputazioni"], conti["reputazioni_da_collegare"], conti["gilde"], conti["gilde_da_collegare"])
    return conti


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "characters" not in t or "regno" not in t:
        return
    tipi = R70._tipi_voce_ora(conn)
    if TIPO not in tipi:
        R67._tipi_voce(conn, tipi + [TIPO])
    _crea_tabelle(conn)
    semina_scale(conn)
    colonne = _colonne(conn, "characters")
    if "reputation" in colonne or "gilda" in colonne:
        if {"reputation", "gilda"} <= colonne:
            converti(conn)
        with R68._Ricostruita(conn, "characters", autoincremento=False) as b:
            for col in ("gilda", "reputation"):
                if col in colonne:
                    b.drop_column(col)


# ---------------------------------------------------------------- indietro

_RIGA = re.compile(r"^(?P<target>.*?) — (?P<scope>.*?) ?(?P<value>-?\d+(?:\.\d+)?)/(?P<range>-?\d+(?:\.\d+)?) ?"
                   r"(?P<label>.*)$")


def _da_annotazione(testo: str) -> dict:
    m = _RIGA.match(testo)
    if m is None:
        target, _, resto = testo.partition(" — ")
        return {"scope": resto, "target": target, "value": 0, "range": 0, "label": ""}
    v, r = float(m["value"]), float(m["range"])
    return {"scope": m["scope"], "target": m["target"], "value": int(v) if v == int(v) else v,
            "range": int(r) if r == int(r) else r, "label": m["label"]}


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "characters" not in t:
        return
    colonne = _colonne(conn, "characters")
    if "reputation" not in colonne:
        with R68._Ricostruita(conn, "characters", autoincremento=False) as b:
            b.add_column(sa.Column("gilda", sa.JSON(), server_default="{}", nullable=False))
            b.add_column(sa.Column("reputation", sa.JSON(), server_default="[]", nullable=False))
        insieme_o_citt = set(conn.scalars(sa.select(voce_flag.c.voce_id).where(
            voce_flag.c.flag.in_(("viaggiano_insieme", "cittadinanza")))))
        for c in conn.execute(sa.select(characters.c.id, characters.c.profile)).all():
            rep: list[dict] = []
            if "reputazione" in t:
                for r in conn.execute(sa.select(reputazione).where(reputazione.c.pg_id == c.id)
                                      .order_by(reputazione.c.id)).all():
                    col = next(k for k in ("npc_id", "dio_id", "regno_id") if getattr(r, k) is not None)
                    bid = getattr(r, col)
                    if col == "npc_id":
                        nome, scope = conn.scalar(sa.select(npcs.c.name).where(npcs.c.id == bid)), "PNG"
                    else:
                        nome = conn.scalar(sa.select(voce.c.nome).where(voce.c.id == bid))
                        scope = "Dio" if col == "dio_id" else conn.scalar(sa.select(voce.c.nome).where(
                            voce.c.id == conn.scalar(sa.select(regno.c.tipo_id).where(regno.c.voce_id == bid))))
                    portata, fs = _scala_di(conn, col, bid)
                    label = next((n for n, d in reversed(fs) if r.valore >= d), fs[0][0] if fs else "")
                    rep.append({"scope": scope or "", "target": nome or "", "value": r.valore, "range": portata,
                                "label": label, "id": f"el-rep{r.id}"})
            profilo = _json(c.profile, {})
            righe = str(profilo.get("alleanze") or "").splitlines()
            restano, gilda = [], None
            for x in righe:
                if x.startswith(DA_COLLEGARE_REP):
                    rep.append({**_da_annotazione(x[len(DA_COLLEGARE_REP):]), "id": f"el-ann{len(rep)}"})
                elif x.startswith(DA_COLLEGARE_GILDA) and gilda is None:
                    nome, _, ruolo = x[len(DA_COLLEGARE_GILDA):].partition(" — ")
                    gilda = {"nome": nome, "ruolo": ruolo}
                else:
                    restano.append(x)
            if gilda is None and "appartenenza" in t:
                for a in conn.execute(sa.select(appartenenza.c.regno_id, appartenenza.c.rango_id)
                                      .where(appartenenza.c.pg_id == c.id).order_by(appartenenza.c.id)).all():
                    tipo = conn.scalar(sa.select(regno.c.tipo_id).where(regno.c.voce_id == a.regno_id))
                    if tipo in insieme_o_citt:
                        continue
                    gilda = {"nome": conn.scalar(sa.select(voce.c.nome).where(voce.c.id == a.regno_id)) or "",
                             "ruolo": conn.scalar(sa.select(rango.c.nome).where(rango.c.id == a.rango_id)) or ""}
                    break
            valori = {"reputation": rep, "gilda": gilda or {"nome": "—", "ruolo": ""}}
            if len(restano) != len(righe):
                valori["profile"] = {**profilo, "alleanze": "\n".join(restano)}
            conn.execute(sa.update(characters).where(characters.c.id == c.id).values(**valori))
    for n, indici in (("innesco_reputazione", ("pg_id",)), ("missione_reputazione", ("finale_id", "obiettivo_id")),
                      ("reputazione_evento", ("pg_id", "npc_id", "dio_id", "regno_id", "partecipazione_id")),
                      ("reputazione", ("pg_id", "npc_id", "dio_id", "regno_id")),
                      ("fascia_reputazione", ("scala_id",)), ("scala_reputazione", ("tipo_organizzazione_id",))):
        if n in _tabelle(conn):
            k = conn.scalar(sa.select(sa.func.count()).select_from(sa.table(n)))
            if k and n in ("innesco_reputazione", "missione_reputazione", "reputazione_evento"):
                log.warning("Revisione 0071 indietro: %s righe di %s tolte.", k, n)
            for c in indici:
                op.drop_index(op.f(f"ix_{n}_{c}"), table_name=n)
            op.drop_table(n)
    ids = list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == TIPO)))
    if ids:
        R70._togli_voci(conn, ids, "scale di reputazione")
    tipi = R70._tipi_voce_ora(conn)
    if TIPO in tipi:
        R67._tipi_voce(conn, [x for x in tipi if x != TIPO])
