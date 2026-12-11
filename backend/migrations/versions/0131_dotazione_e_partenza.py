"""La dotazione comune, «Incantatore» vincolata, la partenza da un luogo, l'istantanea della missione rifiutata
(D527; 2026-12-11).

Revisione 0131 (precedente: 0130).
- **`voce.tipo` ammette `dotazione`** (la tabella `voce` si ricostruisce con il vincolo nuovo, come nella 0129): una
  fonte che ogni PG ha dalla nascita (app/fonti_mondo.py). Nessuna tabella propria: è solo `voce`.
- **`characters.luogo_di_partenza_id`** (FK `possedimento`, ON DELETE SET NULL): il luogo da cui il PG è partito,
  quando non è partito da un regno. **`possedimento.partenza`**: il Master dice che da lì si può partire (no).
- **`missione_offerta_png.istantanea`** (JSON): la missione com'era per chi l'ha rifiutata. Le righe di prima restano
  senza, e si leggono come prima (D525).
- **Il seme** (`semina`), anche l'ultimo passo del seed dei DB nuovi (app/dotazioni.py, `assicura_seed`):
  - «Dotazione comune» prende le concessioni che le quattro classi di partenza hanno **identiche** (stesso oggetto,
    parametri, vincolo, stato, limite): una riga si sposta, le altre tre si tolgono e le loro consegne passano a
    quella. Per ogni PG che c'è già la dotazione conta come ricevuta: il kit lo ha avuto dalla sua classe, o è nato
    prima del kit (D459), e nessuno lo riceve adesso;
  - la concessione di «Incantatore» del «Mago» diventa **vincolata** (le specializzazioni la ereditano, D80): per chi
    ha come classe attuale «Mago» o una sua specializzazione l'istanza consegnata diventa quella vincolata, e chi non
    ce l'ha la riceve. A chi è di un'altra classe resta la sua (nel registro, quanti sono).
  Il seed gira anche con lo schema di dopo la 0132 (D522): `_schema` sceglie le colonne del portatore che trova.
  Su un DB senza utenti (nuovo) la revisione non semina nulla: gli id delle voci del file del seme non cambiano (D467).

Idempotente. Tornando indietro: le concessioni di «Dotazione comune» tornano su ognuna delle quattro classi, le altre
dotazioni si tolgono con ciò che concedono (ciò che è consegnato resta); «Incantatore» torna non vincolata e le istanze
tornano dei personaggi; le tre colonne si tolgono.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0131'
down_revision = '0130'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TIPO = "dotazione"
NOME = "Dotazione comune"
DESCRIZIONE = "Ciò che ogni personaggio ha dalla nascita, qualunque sia la sua classe."
CLASSI = ("Guerriero", "Mago", "Ladro", "Chierico")
MAGO = "Mago"
INCANTATORE = "Incantatore"
FLAG_INCANTATORE = "incantatore"
LUOGO = "luogo_di_partenza_id"


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0131", percorso)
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
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
voce_etichetta = sa.Table("voce_etichetta", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                          sa.Column("etichetta_id", sa.Integer, primary_key=True))
missione_allegato = sa.Table("missione_allegato", md, sa.Column("id", sa.Integer, primary_key=True),
                             sa.Column("voce_id", sa.Integer))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))
characters = sa.Table("characters", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("portatore_id", sa.Integer))  # `portatore_id`: solo dopo la 0132
classe = sa.Table("classe", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                       sa.Column("parametri", sa.JSON(none_as_null=True)), sa.Column("vincolata", sa.Boolean),
                       sa.Column("rarita_id", sa.Integer), sa.Column("limite_consegne", sa.Integer),
                       sa.Column("vale_se", sa.String))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True),
                      sa.Column("concessione_id", sa.Integer))
insight = sa.Table("insight", md, sa.Column("id", sa.Integer, primary_key=True),
                   sa.Column("concessione_id", sa.Integer))
status_istanza = sa.Table("status_istanza", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("origine_voce_id", sa.Integer))
PORTATORI = ("pg_id", "npc_id", "creatura_id")


class _Schema:
    """Le tabelle con il portatore, con le colonne di adesso o con quella della 0132 (il seed dei DB nuovi)."""

    def __init__(self, conn):
        dopo = "portatore_id" in _colonne(conn, "consegna")
        self.portatori = ("portatore_id",) if dopo else PORTATORI
        self.pg = "portatore_id" if dopo else "pg_id"  # la colonna di un PG, e il suo id lì
        self.id_pg = characters.c.portatore_id if dopo else characters.c.id
        m, intero = sa.MetaData(), sa.Integer

        def tavola(nome, portatori, *colonne):
            return sa.Table(nome, m, sa.Column("id", intero, primary_key=True),
                            *(sa.Column(c, intero) for c in portatori), *colonne)
        self.consegna = tavola("consegna", self.portatori, sa.Column("concessione_id", intero),
                               sa.Column("quante", intero), sa.Column("ultima_at", sa.String))
        self.pg_abilita = tavola("pg_abilita", self.portatori[:2], sa.Column("abilita_id", intero),
                                 sa.Column("grado", intero), sa.Column("acquisita_at", sa.String),
                                 sa.Column("concessione_id", intero), sa.Column("fuso_in_id", intero),
                                 sa.Column("particolarita_id", intero))
        self.pg_classe = tavola("pg_classe", self.portatori[:2], sa.Column("classe_id", intero))

    def chi(self, r, portatori=None) -> tuple[str, int]:
        """(colonna, id) del portatore di una riga."""
        return next((c, getattr(r, c)) for c in portatori or self.portatori if getattr(r, c) is not None)


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _tabelle(conn) -> set[str]:
    return set(sa.inspect(conn).get_table_names())


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _trova(conn, tipo: str, nome: str) -> int | None:
    """La voce con quel nome o altro nome, la più vecchia."""
    n = norm(nome)
    vid = conn.scalar(sa.select(voce.c.id).where(voce.c.tipo == tipo, voce.c.nome_norm == n).order_by(voce.c.id).limit(1))
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_alias, voce_alias.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == tipo, voce_alias.c.testo_norm == n).order_by(voce.c.id).limit(1))
    return vid


def _classi(conn) -> list[int] | None:
    """Gli id delle quattro classi di partenza; None se ne manca una."""
    ids = [_trova(conn, "classe", n) for n in CLASSI]
    return None if None in ids else ids


# ---------------------------------------------------------------- la dotazione comune

def _uguale(r) -> tuple:
    return (r.oggetto_id, json.dumps(r.parametri or None, sort_keys=True), bool(r.vincolata), r.rarita_id,
            r.limite_consegne, r.vale_se)


def _righe(conn, fonte: int) -> list:
    return list(conn.execute(sa.select(concessione).where(concessione.c.fonte_id == fonte).order_by(concessione.c.id)))


def _passa(conn, da: int, a: int) -> None:
    """Ciò che indica la concessione `da` indica `a` (consegne, istanze vincolate, insight); poi `da` si toglie."""
    sch = _Schema(conn)
    consegna = sch.consegna
    for r in list(conn.execute(sa.select(consegna).where(consegna.c.concessione_id == da))):
        col, pid = sch.chi(r)
        dove = sa.and_(consegna.c.concessione_id == a, consegna.c[col] == pid)
        gia = conn.execute(sa.select(consegna).where(dove)).first()
        if gia is None:
            conn.execute(consegna.update().where(consegna.c.id == r.id).values(concessione_id=a))
        else:
            conn.execute(consegna.update().where(dove).values(quante=max(gia.quante, r.quante)))
            conn.execute(consegna.delete().where(consegna.c.id == r.id))
    for t in (pg_abilita, insight):
        conn.execute(t.update().where(t.c.concessione_id == da).values(concessione_id=a))
    conn.execute(concessione.delete().where(concessione.c.id == da))


def _dotazione(conn) -> dict:
    """Le concessioni identiche delle quattro classi passano a «Dotazione comune»: {dotazione, spostate}."""
    classi = _classi(conn)
    if classi is None:
        return {}
    ora = _ora()
    did = _trova(conn, TIPO, NOME)
    if did is None:
        did = conn.execute(voce.insert().values(tipo=TIPO, sottotipo="", nome=NOME, nome_norm=norm(NOME),
                                                descrizione=DESCRIZIONE, stato="definita", created_at=ora,
                                                updated_at=ora, version=1)).inserted_primary_key[0]
    sue = {_uguale(r): r.id for r in _righe(conn, did)}
    oggetti = {k[0] for k in sue}
    per_classe = [{_uguale(r): r.id for r in _righe(conn, k)} for k in classi]
    sch = _Schema(conn)
    consegna, col_pg = sch.consegna, sch.pg
    pg = list(conn.scalars(sa.select(sch.id_pg).order_by(characters.c.id)))
    spostate = 0
    for chiave, prima in per_classe[0].items():
        if not all(chiave in altre for altre in per_classe[1:]):
            continue
        tenuta = sue.get(chiave)
        nuova = tenuta is None
        if nuova:
            if chiave[0] in oggetti:  # la dotazione dà già quell'oggetto, ma scritto diverso: decide il Master
                continue
            conn.execute(concessione.update().where(concessione.c.id == prima).values(fonte_id=did))
            tenuta = prima
        for altre in per_classe[1:] if nuova else per_classe:
            _passa(conn, altre[chiave], tenuta)
        # per chi c'è già la dotazione conta come ricevuta
        hanno = set(conn.scalars(sa.select(consegna.c[col_pg]).where(consegna.c.concessione_id == tenuta)))
        for pid in pg:
            if pid not in hanno:
                conn.execute(consegna.insert().values(concessione_id=tenuta, quante=1, ultima_at=ora, **{col_pg: pid}))
        spostate += 1
    return {"dotazione": did, "spostate": spostate}


# ---------------------------------------------------------------- «Incantatore» vincolata

def _incantatore(conn) -> int | None:
    """La passiva «Incantatore»: quella con quel nome, altrimenti la prima con il flag."""
    vid = _trova(conn, "abilita", INCANTATORE)
    if vid is None:
        vid = conn.scalar(sa.select(voce.c.id).join(voce_flag, voce_flag.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == "abilita", voce_flag.c.flag == FLAG_INCANTATORE)
                          .order_by(voce.c.id).limit(1))
    return vid


def _concessione_del_mago(conn) -> tuple:
    """(classe «Mago», passiva «Incantatore», la concessione della prima alla seconda); ciò che manca è None."""
    mago, inc = _trova(conn, "classe", MAGO), _incantatore(conn)
    if mago is None or inc is None:
        return mago, inc, None
    return mago, inc, conn.execute(sa.select(concessione).where(concessione.c.fonte_id == mago,
                                                                concessione.c.oggetto_id == inc)).first()


def _ramo(conn, radice: int) -> set[int]:
    """La classe e tutte le sue specializzazioni."""
    madri = {r.voce_id: r.parent_id for r in conn.execute(sa.select(classe))}
    out, fronte = {radice}, {radice}
    while fronte:
        fronte = {k for k, m in madri.items() if m in fronte} - out
        out |= fronte
    return out


def _vincola(conn) -> dict:
    """La concessione di «Incantatore» del «Mago» diventa vincolata: {legate, nate, lasciate}."""
    mago, inc, c = _concessione_del_mago(conn)
    if c is None or c.vincolata:
        return {}
    ora = _ora()
    sch = _Schema(conn)
    consegna, pg_abilita, pg_classe = sch.consegna, sch.pg_abilita, sch.pg_classe
    conn.execute(concessione.update().where(concessione.c.id == c.id).values(vincolata=True))
    ramo = _ramo(conn, mago)
    attuale: dict[tuple[str, int], int] = {}
    ha_mago: set[tuple[str, int]] = set()
    for r in conn.execute(sa.select(pg_classe).order_by(pg_classe.c.id)):
        chi = sch.chi(r, sch.portatori[:2])
        attuale[chi] = r.classe_id  # l'ultima acquisita è l'attuale (D18)
        if r.classe_id == mago:
            ha_mago.add(chi)
    out = {"legate": 0, "nate": 0, "lasciate": 0}
    for (col, pid), kid in attuale.items():
        sue = list(conn.execute(sa.select(pg_abilita).where(
            pg_abilita.c[col] == pid, pg_abilita.c.abilita_id == inc).order_by(pg_abilita.c.id)))
        if kid not in ramo:
            if (col, pid) in ha_mago and sue:
                out["lasciate"] += 1
            continue
        if sue:
            mia = next((r for r in sue if r.concessione_id is None and r.particolarita_id is None
                        and r.fuso_in_id is None), None)
            if (col, pid) not in ha_mago or mia is None:  # non gliel'ha consegnata «Mago»: resta com'è
                continue
            conn.execute(pg_abilita.update().where(pg_abilita.c.id == mia.id).values(concessione_id=c.id))
            out["legate"] += 1
        else:
            conn.execute(pg_abilita.insert().values(**{col: pid}, abilita_id=inc, grado=1, acquisita_at=ora,
                                                    concessione_id=c.id))
            out["nate"] += 1
        dove = sa.and_(consegna.c.concessione_id == c.id, consegna.c[col] == pid)
        if conn.scalar(sa.select(consegna.c.id).where(dove)) is None:  # è già valsa per lui: nessun insight (D95)
            conn.execute(consegna.insert().values(concessione_id=c.id, **{col: pid}, quante=1, ultima_at=ora))
    if out["lasciate"]:
        log.warning("Revisione 0131: %d personaggi che sono stati «Mago» e ora sono di un'altra classe tengono "
                    "«Incantatore» (era loro): se non vale più, si toglie dalla scheda.", out["lasciate"])
    return out


def semina(conn) -> dict:
    """Il seme della revisione, anche per i DB nuovi (app/dotazioni.py `assicura_seed`)."""
    if not {"voce", "classe", "concessione", "consegna", "pg_abilita", "pg_classe"} <= _tabelle(conn):
        return {}
    return {**_dotazione(conn), "incantatore": _vincola(conn)}


# ---------------------------------------------------------------- lo schema

def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    tipi = R70._tipi_voce_ora(conn)
    if tipi and TIPO not in tipi:
        R67._tipi_voce(conn, tipi + [TIPO])
    if "possedimento" in t and "partenza" not in _colonne(conn, "possedimento"):
        op.add_column("possedimento", sa.Column("partenza", sa.Boolean(), server_default="0", nullable=False))
    if "missione_offerta_png" in t and "istantanea" not in _colonne(conn, "missione_offerta_png"):
        op.add_column("missione_offerta_png", sa.Column("istantanea", sa.JSON(), nullable=True))
    if {"characters", "possedimento"} <= t and LUOGO not in _colonne(conn, "characters"):
        with R107._Ricostruita(conn, "characters", autoincrement=False) as b:
            b.add_column(sa.Column(LUOGO, sa.Integer(), nullable=True))
            b.create_foreign_key(b.f(f"fk_characters_{LUOGO}_possedimento"), "possedimento", [LUOGO], ["id"],
                                 ondelete="SET NULL")
            b.create_index(b.f(f"ix_characters_{LUOGO}"), [LUOGO], unique=False)
    if "users" in t and conn.scalar(sa.select(sa.func.count()).select_from(users)):
        fatto = semina(conn)
        if fatto.get("spostate"):
            log.info("Revisione 0131: %d concessioni delle classi di partenza passano a «%s».", fatto["spostate"], NOME)
        if fatto.get("incantatore"):
            log.info("Revisione 0131: «%s» del «%s» è vincolata (%s).", INCANTATORE, MAGO, fatto["incantatore"])


# ---------------------------------------------------------------- all'indietro

def _togli_concessione(conn, cid: int) -> None:
    """Toglie la concessione: le istanze che teneva diventano del personaggio, le consegne se ne vanno."""
    for t in (pg_abilita, insight):
        conn.execute(t.update().where(t.c.concessione_id == cid).values(concessione_id=None))
    consegna = _Schema(conn).consegna
    conn.execute(consegna.delete().where(consegna.c.concessione_id == cid))
    conn.execute(concessione.delete().where(concessione.c.id == cid))


def _torna_alle_classi(conn, r, classi: list[int]) -> None:
    """Una concessione di «Dotazione comune» torna su ognuna delle quattro classi che non dà già quell'oggetto."""
    liberi = [k for k in classi if conn.scalar(sa.select(concessione.c.id).where(
        concessione.c.fonte_id == k, concessione.c.oggetto_id == r.oggetto_id).limit(1)) is None]
    if not liberi:
        _togli_concessione(conn, r.id)
        return
    conn.execute(concessione.update().where(concessione.c.id == r.id).values(fonte_id=liberi[0]))
    valori = {c: getattr(r, c) for c in ("oggetto_id", "parametri", "vincolata", "rarita_id", "limite_consegne",
                                         "vale_se")}
    consegna = _Schema(conn).consegna
    consegne = list(conn.execute(sa.select(consegna).where(consegna.c.concessione_id == r.id)))
    for k in liberi[1:]:
        cid = conn.execute(concessione.insert().values(fonte_id=k, **valori)).inserted_primary_key[0]
        for x in consegne:
            conn.execute(consegna.insert().values(concessione_id=cid, quante=x.quante, ultima_at=x.ultima_at,
                                                  **{c: getattr(x, c) for c in PORTATORI}))


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    _, _, c = _concessione_del_mago(conn)
    if c is not None and c.vincolata:
        conn.execute(concessione.update().where(concessione.c.id == c.id).values(vincolata=False))
        conn.execute(pg_abilita.update().where(pg_abilita.c.concessione_id == c.id).values(concessione_id=None))
    ids = list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == TIPO).order_by(voce.c.id)))
    comune = _trova(conn, TIPO, NOME)
    classi = _classi(conn) or []
    for vid in ids:
        for r in _righe(conn, vid):
            if vid == comune:
                _torna_alle_classi(conn, r, classi)
            else:
                _togli_concessione(conn, r.id)
    altre = [i for i in ids if i != comune]
    if altre:
        log.warning("Revisione 0131, all'indietro: %d dotazioni del Master si tolgono con ciò che concedono.", len(altre))
    if ids:
        conn.execute(status_istanza.update().where(status_istanza.c.origine_voce_id.in_(ids))
                     .values(origine_voce_id=None))
        for tab in (voce_alias, voce_flag, voce_etichetta, missione_allegato):
            if tab.name in t:
                conn.execute(tab.delete().where(tab.c.voce_id.in_(ids)))
        conn.execute(voce.delete().where(voce.c.id.in_(ids)))
    tipi = R70._tipi_voce_ora(conn)
    if TIPO in tipi:
        R67._tipi_voce(conn, [x for x in tipi if x != TIPO])
    if "characters" in t and LUOGO in _colonne(conn, "characters"):
        with R107._Ricostruita(conn, "characters", autoincrement=False) as b:
            b.drop_index(b.f(f"ix_characters_{LUOGO}"))
            b.drop_constraint(b.f(f"fk_characters_{LUOGO}_possedimento"), type_="foreignkey")
            b.drop_column(LUOGO)
    if "missione_offerta_png" in t and "istantanea" in _colonne(conn, "missione_offerta_png"):
        op.drop_column("missione_offerta_png", "istantanea")
    if "possedimento" in t and "partenza" in _colonne(conn, "possedimento"):
        op.drop_column("possedimento", "partenza")
