"""Le risposte dell'autore del 5 dicembre, blocco 3 — gli oggetti: l'arma che colpisce con il suo danno base, il
danno e il valore dalla rarità, la dotazione di partenza che dà ciò che promette, il kit comune, le monete a caso e i
drop rari (D455–D460; 2026-12-05).

Revisione 0105 (precedente: 0104).
- **Espandi** `oggetto`: `danno_base` (D456: il danno base di un'arma, «Base 20»; vuoto = dalla rarità
  dell'oggetto). `rarita`: `valore_oggetto` (D457: il valore in corone di un oggetto della rarità che non scrive il
  suo; vuoto = nessuno, e il seme lo lascia vuoto: il canone non lo dice).
- **Il seme** (`semina`; è anche il seme dei DB nuovi, app/classi.py `assicura_dotazione`):
  - l'attiva «Colpo d'arma» (D456): l'attacco con l'arma, con la formula «arma» (il danno base dell'arma × il molt.
    fisico), come l'attacco base;
  - le quattro armi delle classi (Creazione personaggio) hanno il loro danno base e l'uso «Colpo d'arma» mentre sono
    indossate (D165, D175: con l'arma pronta l'attacco base lascia il posto al suo);
  - le protezioni e le armi che promettono un numero lo danno mentre sono indossate (D455): una passiva con il nome
    dell'oggetto (il «bonus» di D82, come lo scrive l'editor delle fonti) e la concessione vincolata che la dà;
  - il kit comune (D459): gli oggetti che mancano e le concessioni delle quattro classi di partenza;
  - le monete a caso e i drop rari (D458) delle creature della Valle, come concessioni della specie.
  Ciò che c'è già non si tocca: un uso, un danno base o una concessione scritti dal Master restano suoi.

Idempotente. Tornando indietro (`downgrade`): **si perdono** il danno base delle armi e il valore delle rarità
(le due colonne); il seme resta (sono voci e concessioni del catalogo come le altre; il programma di prima le legge
senza il danno base, con i parametri nuovi delle concessioni ignorati).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0105'
down_revision = '0104'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# D456: l'attacco con l'arma, come l'attacco base del motore (engine.basic_attack) ma con la formula «arma»: il danno
# base dell'arma che lo esegue (`oggetto.danno_base`, o la sua rarità) × il molt. fisico di chi colpisce
ATTACCO = "Colpo d'arma"
ATTACCO_DESCRIZIONE = ("Il colpo con l'arma: il suo danno base × il moltiplicatore del danno fisico. È l'uso delle "
                       "armi; con un'arma pronta prende il posto dell'attacco base.")
# D456: le armi delle classi (Creazione personaggio, «Base 20/18/15/20») → il danno base
ARMI = {"Spada di Ferro": 20.0, "Bastone di Frassino": 18.0, "Daga Affilata": 15.0, "Mazza Benedetta": 20.0}
# D455: ciò che promettono la protezione e l'arma, mentre sono indossate: (bersaglio, derivata o codice della risorsa,
# parametro, tipo, valore). «Difesa equip» e «Blocco scudo» sono i parametri delle formule di difesa, difesa magica e
# blocco (D412); evasione e critico sono punti percentuali della derivata; il Mana è il massimo della risorsa MP.
BONUS = {
    "Armatura di Cuoio Rinforzato": [("derivata", "difesa", "armatura", "somma", 5.0)],
    "Vesti Sacre": [("derivata", "difesaMag", "armatura", "somma", 5.0)],
    "Scudo di Legno": [("derivata", "blocco", "scudo", "somma", 20.0)],
    "Armatura di Cuoio Morbido": [("derivata", "evasione", None, "somma", 10.0)],
    "Daga Affilata": [("derivata", "critico", None, "somma", 5.0)],
    "Bastone di Frassino": [("risorsa_max", "MP", None, "aumenta", 10.0)],
}
# D459: il kit comune (claude/Zona_Alba_Chiara.txt, «Dotazione comune a tutti»; l'autore 05/12: «kit comune (20
# corone, frecce)»): nome, categoria, descrizione, impilabile. Le frecce sono dell'autore: il canone non dice quante
OGGETTI = (
    ("Borsa da cintura", "Equipaggiamento", "Una borsa da cintura, per le monete e le piccole cose.", False),
    ("Borraccia", "Equipaggiamento", "Una borraccia di cuoio.", False),
    ("Razione", "Cibo e bevande", "Una razione da viaggio.", True),
    ("Vestiti di Valeria", "Equipaggiamento", "Tunica, brache e stivali di Valeria.", False),
    ("Frecce", "Munizioni", "Frecce comuni.", True),
    ("Dente di topo", "Componenti di creature", "Il dente di un topo gigante: un drop raro.", True),
)
CLASSI = ("Guerriero", "Mago", "Ladro", "Chierico")
# (oggetto, quantità). Provvisorio dove il canone tace: le 20 frecce (scelta tecnica 5531)
KIT = (("Corona", {"quantita": 20}), ("Borsa da cintura", None), ("Borraccia", None), ("Razione", {"quantita": 2}),
       ("Vestiti di Valeria", None), ("Frecce", {"quantita": 20}))
# D458: le monete a caso e i drop rari delle creature della Valle (claude/Zona_Alba_Chiara.txt, colonna «Drop»).
# Provvisorio dove il canone tace (scelta tecnica 5532): le frecce del goblin (1–5) e la probabilità del dente (10%)
DROP = {"Goblin esploratore": (("Corona", {"quantita": 2, "quantita_max": 6}),
                               ("Frecce", {"quantita": 1, "quantita_max": 5})),
        "Topo gigante": (("Dente di topo", {"quantita": 1, "probabilita": 10.0}),)}

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("valore", sa.Float),
                   sa.Column("impilabile", sa.Boolean), sa.Column("uso_id", sa.Integer),
                   sa.Column("uso_vale_se", sa.String), sa.Column("danno_base", sa.Float))
oggetto_categoria = sa.Table("oggetto_categoria", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                             sa.Column("categoria_id", sa.Integer, primary_key=True))
categoria_oggetto = sa.Table("categoria_oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("risorsa_id", sa.Integer), sa.Column("derivata", sa.String),
                        sa.Column("parametro", sa.String), sa.Column("tipo", sa.String), sa.Column("valore", sa.Float))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                       sa.Column("parametri", sa.JSON), sa.Column("vincolata", sa.Boolean),
                       sa.Column("vale_se", sa.String))
sqlite_sequence = sa.Table("sqlite_sequence", md, sa.Column("name", sa.String), sa.Column("seq", sa.Integer))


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
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0101."""

    def __init__(self, conn, tabella: str, autoincrement: bool = True):
        self.conn, self.tabella, self.auto = conn, tabella, autoincrement

    def __enter__(self):
        self.ultimo = _ultimo_id(self.conn, self.tabella) if self.auto else None
        prima = sa.Table(self.tabella, sa.MetaData(), autoload_with=self.conn,
                         **({"sqlite_autoincrement": True} if self.auto else {}))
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


def _nuova_voce(conn, tipo: str, sottotipo: str, nome: str, descrizione: str | None) -> int:
    ora = _ora()
    return conn.execute(voce.insert().values(tipo=tipo, sottotipo=sottotipo, nome=nome, nome_norm=norm(nome),
                                             descrizione=descrizione, stato="definita", created_at=ora, updated_at=ora,
                                             version=1)).inserted_primary_key[0]


def mech_attacco() -> dict:
    """La meccanica di «Colpo d'arma» (mech v1, come la salva il catalogo): l'attacco base con la formula «arma»."""
    return {"v": 1, "tipo": "attacco", "costi": [], "cooldown": {"valore": 0, "unita": "turni"}, "usi": None,
            "timing": "mio_turno", "azione": "principale",
            "durata": {"tipo": "istantaneo", "turni": 0, "interrompibile": True}, "tiro_colpire": True,
            "rischio": 0.0, "etichette": [],
            "effetti": [{"trigger": {"evento": "al_lancio", "chi": "se", "abilita": "", "soglia": 0.0},
                         "bersaglio": {"lato": "nemico", "forma": "singolo", "n": 1, "raggio": 0.0, "calo": 0.0,
                                       "portata": "mischia"},
                         "azione": {"op": "danno", "status": "", "stack": 1, "turni": 0, "stat": "", "valore": 0.0,
                                    "pct": 0.0, "risorsa": "", "modo": "", "nome": "", "hp": 0.0,
                                    "eccesso_scudo": False, "polarita": "", "testo": ""},
                         "formula": {"base": "arma", "min": 0.0, "max": 0.0, "dadi": "", "pct": 0.0,
                                     "di": "bersaglio", "quale": "max", "molt": "moltFis", "tipo": "fisico",
                                     "penetrazione": 0.0, "sfera": ""},
                         "condizioni": [], "scaling": [], "probabilita": 100.0, "critico": 0.0, "ritardo": 0,
                         "figli": []}],
            "interazioni": [], "rider": [], "fusione": []}


def _attacco(conn) -> int:
    aid = _trova(conn, "abilita", "attiva", ATTACCO)
    if aid is None:
        aid = _nuova_voce(conn, "abilita", "attiva", ATTACCO, ATTACCO_DESCRIZIONE)
        conn.execute(abilita.insert().values(voce_id=aid, sottotipo="attiva", mech=mech_attacco(), mech_versione=1))
    return aid


def _armi(conn, attacco: int) -> dict[str, int]:
    """D456: il danno base e l'uso delle armi delle classi, dove mancano. {nome: id}."""
    out = {}
    for nome, danno in ARMI.items():
        oid = _trova(conn, "oggetto", None, nome)
        if oid is None:
            continue
        out[nome] = oid
        conn.execute(oggetto.update().where(oggetto.c.voce_id == oid, oggetto.c.danno_base.is_(None))
                     .values(danno_base=danno))
        conn.execute(oggetto.update().where(oggetto.c.voce_id == oid, oggetto.c.uso_id.is_(None))
                     .values(uso_id=attacco, uso_vale_se="indossato"))
    return out


def _concedi(conn, fonte: int, oggetto_id: int, parametri: dict | None, *, vincolata: bool = False,
             vale_se: str | None = None) -> int:
    """La concessione della fonte: quella che c'è già, altrimenti nasce."""
    cid = conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == fonte,
                                                        concessione.c.oggetto_id == oggetto_id).limit(1))
    if cid is None:
        cid = conn.execute(concessione.insert().values(fonte_id=fonte, oggetto_id=oggetto_id, parametri=parametri,
                                                       vincolata=vincolata, vale_se=vale_se)).inserted_primary_key[0]
    return cid


def _bonus(conn) -> dict[str, int]:
    """D455: la passiva con il nome dell'oggetto e la concessione vincolata, mentre è indossato. {oggetto: passiva}."""
    out = {}
    for nome, righe in BONUS.items():
        oid = _trova(conn, "oggetto", None, nome)
        if oid is None:
            continue
        pid = _trova(conn, "abilita", "passiva", nome)
        if pid is None:
            mods = []
            for bersaglio, chi, parametro, tipo, valore in righe:
                rid = None
                if bersaglio == "risorsa_max":
                    rid = conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.codice == chi))
                    if rid is None:
                        break
                mods.append({"bersaglio_tipo": bersaglio, "risorsa_id": rid,
                             "derivata": chi if bersaglio == "derivata" else None, "parametro": parametro,
                             "tipo": tipo, "valore": valore})
            else:
                pid = _nuova_voce(conn, "abilita", "passiva", nome, f"Bonus di «{nome}».")
                conn.execute(abilita.insert().values(voce_id=pid, sottotipo="passiva", mech=None, mech_versione=1))
                conn.execute(sa.insert(modificatore), [{"voce_id": pid, **m} for m in mods])
        if pid is None:
            continue
        _concedi(conn, oid, pid, None, vincolata=True, vale_se="indossato")
        out[nome] = pid
    return out


def _oggetto(conn, nome: str, categoria: str, descrizione: str, impilabile: bool) -> int:
    oid = _trova(conn, "oggetto", None, nome)
    if oid is not None:
        return oid
    oid = _nuova_voce(conn, "oggetto", "", nome, descrizione)
    conn.execute(oggetto.insert().values(voce_id=oid, valore=None, impilabile=impilabile))
    cid = conn.scalar(sa.select(voce.c.id).join(categoria_oggetto, categoria_oggetto.c.voce_id == voce.c.id)
                      .where(voce.c.nome_norm == norm(categoria)).order_by(voce.c.id).limit(1))
    if cid is not None:
        conn.execute(oggetto_categoria.insert().values(oggetto_id=oid, categoria_id=cid))
    return oid


def _kit_e_drop(conn) -> dict:
    """D458, D459: gli oggetti che mancano, il kit comune dalle classi di partenza e i drop delle creature."""
    for n, c, d, imp in OGGETTI:
        _oggetto(conn, n, c, d, imp)
    out = {"kit": 0, "drop": 0}
    for classe in CLASSI:
        kid = _trova(conn, "classe", None, classe)
        if kid is None:
            continue
        for nome, par in KIT:
            oid = _trova(conn, "oggetto", None, nome)
            if oid is not None:
                _concedi(conn, kid, oid, par)
                out["kit"] += 1
    for specie, righe in DROP.items():
        sid = _trova(conn, "creatura", None, specie)
        if sid is None:
            continue
        for nome, par in righe:
            oid = _trova(conn, "oggetto", None, nome)
            if oid is not None:
                _concedi(conn, sid, oid, par)
                out["drop"] += 1
    return out


def semina(conn) -> dict:
    """Il seme della revisione, anche per i DB nuovi (app/classi.py `assicura_dotazione`). Ritorna gli id."""
    if not {"voce", "abilita", "oggetto", "concessione", "modificatore"} <= _tabelle(conn) \
            or "danno_base" not in _colonne(conn, "oggetto"):
        return {}
    attacco = _attacco(conn)
    return {"attacco": attacco, "armi": _armi(conn, attacco), "bonus": _bonus(conn), **_kit_e_drop(conn)}


# ---------------------------------------------------------------- lo schema

def upgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "oggetto" in tabelle and "danno_base" not in _colonne(conn, "oggetto"):
        with _Ricostruita(conn, "oggetto", autoincrement=False) as b:
            b.add_column(sa.Column("danno_base", sa.Float(), nullable=True))
            b.create_check_constraint(b.f("ck_oggetto_danno_base"), "danno_base IS NULL OR danno_base >= 0")
    if "rarita" in tabelle and "valore_oggetto" not in _colonne(conn, "rarita"):
        with _Ricostruita(conn, "rarita") as b:
            b.add_column(sa.Column("valore_oggetto", sa.Float(), nullable=True))
            b.create_check_constraint(b.f("ck_rarita_valore_oggetto"), "valore_oggetto IS NULL OR valore_oggetto >= 0")
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "oggetto" in tabelle and "danno_base" in _colonne(conn, "oggetto"):
        n = conn.scalar(sa.select(sa.func.count()).select_from(oggetto).where(oggetto.c.danno_base.is_not(None))) or 0
        if n:
            log.warning("0105 indietro: si perde il danno base di %d oggetti.", n)
        with _Ricostruita(conn, "oggetto", autoincrement=False) as b:
            b.drop_constraint(b.f("ck_oggetto_danno_base"), type_="check")
            b.drop_column("danno_base")
    if "rarita" in tabelle and "valore_oggetto" in _colonne(conn, "rarita"):
        with _Ricostruita(conn, "rarita") as b:
            b.drop_constraint(b.f("ck_rarita_valore_oggetto"), type_="check")
            b.drop_column("valore_oggetto")
