"""Gli elenchi del mondo escono dal codice (D535; 2026-12-11).

Revisione 0135 (precedente: 0133).
- **`voce.tipo` ammette `ambiente`, `categoria_bottino`, `modo_acquisizione`, `rapporto_razze`** (la tabella `voce` si
  ricostruisce con il vincolo nuovo, come nella 0129), ognuno con la sua tabella `{voce_id, ordine}`.
- **`categoria_skill.primo_grado`** (testo, vuoto): la proposta della Forgia per il Grado I di una skill nuova.
- **`scala_reputazione.bersaglio` ammette `affinita`**: le parole dell'affinità di un PNG.
- **Il seme**, solo su un DB con utenti (un DB nuovo prende tutto dal file del seme, D467): le voci degli elenchi e la
  scala «Affinità dei PNG» che mancano, il testo del Grado I delle categorie che il codice conosceva (dove è vuoto), e
  come abbozzo le razze dell'ambientazione che nessuna voce ha già come nome o altro nome. Alle razze che il catalogo
  ha già (`DESCRIZIONI`) va la descrizione dell'ambientazione, dove la loro è vuota (D538).
- **La libreria della Forgia** (`forge_entries.data`): l'ambiente di un incontro, il modo di acquisizione di una skill e
  i rapporti di una razza diventano id; un testo che non è nessuna voce resta com'è.

Idempotente. Tornando indietro: la libreria torna ai nomi (un nome aggiunto dal Master compreso), le voci dei quattro
elenchi e le scale dell'affinità si tolgono, le colonne e i vincoli tornano quelli di prima. Le razze restano.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import importlib.util
import logging
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0135'
down_revision = '0133'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

ELENCHI = {
    "ambiente": ["Foresta", "Montagna", "Grotta o dungeon", "Città", "Deserto", "Ghiacci", "Mare o costa", "Palude",
                 "Sottosuolo", "Rovine", "Piano oscuro"],
    "categoria_bottino": ["Arma", "Armatura", "Accessorio", "Consumabile", "Materiale raro", "Pergamena o libro"],
    "modo_acquisizione": [("Level up", "Level up (abilità di classe ogni 5 livelli)"), ("Libro", "Libro (tomi rari)"),
                          ("Quest training", "Quest training con un PNG Maestro"), ("Titolo", "Inclusa in un titolo"),
                          ("Sviluppo organico", "Sviluppo organico (rarissimo)")],
    "rapporto_razze": ["Alleati", "Cordiali", "Neutrali", "Diffidenti", "Ostili"],
}
_MESTIERE = "Dopo un lavoro completo fatto sotto la guida di un PNG che pratica il mestiere."
PRIMO_GRADO = {"Combat": "Al primo uso vero in combattimento.", "Craft": _MESTIERE, "Gathering": _MESTIERE}
DESCRIZIONI = {
    "Elfo": "Longevi, custodi della magia naturale, legati all'Albero Mondo; saggi ma distaccati dalle faccende dei "
            "mortali.\nOrigine: Eldermoor",
    "Nano": "Artigiani della forgia dalla resistenza leggendaria, in clan patriarcali fondati sull'onore."
            "\nOrigine: Montagne\nRapporti: Umani (Alleati)",
    "Dragonide": "Discendenti dei draghi, in tribù dove il potere magico fa la gerarchia; respirano l'elemento del "
                 "loro lignaggio.\nOrigine: Regioni vulcaniche",
    "Elementale minore": "Origine: Qadesh",
}
RAZZE = [
    ("Drow", "Elfi corrotti dall'oscurità, esiliati nelle caverne: una società crudele e raffinata."
             "\nOrigine: Profondità"),
    ("Svirfneblin", "Gnomi delle profondità, minatori che comunicano con vibrazioni nella roccia."
                    "\nOrigine: Profondità"),
    ("Duergar", "Nani grigi con poteri psionici, forgiano metalli impossibili alla luce dei funghi."
                "\nOrigine: Profondità"),
    ("Halfling", "Origine: Eldermoor"),
]
AFFINITA = "affinita"
SCALA, PORTATA = "Affinità dei PNG", 10
FASCE = [("odio mortale", -10), ("ostilità", -9), ("diffidenza", -7), ("sospetto", -4), ("indifferenza", -1),
         ("neutralità", 0), ("simpatia", 1), ("apprezzamento", 2), ("rispetto", 5), ("devozione", 8), ("adorazione", 10)]
BERSAGLI = ("png", "dio", "organizzazione")


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0135", percorso)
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
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.DateTime),
                sa.Column("updated_at", sa.DateTime), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
voce_etichetta = sa.Table("voce_etichetta", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                          sa.Column("etichetta_id", sa.Integer, primary_key=True))
missione_allegato = sa.Table("missione_allegato", md, sa.Column("id", sa.Integer, primary_key=True),
                             sa.Column("voce_id", sa.Integer))
users = sa.Table("users", md, sa.Column("id", sa.Integer, primary_key=True))
razza = sa.Table("razza", md, sa.Column("voce_id", sa.Integer, primary_key=True))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                   sa.Column("categoria_id", sa.Integer))
categoria_skill = sa.Table("categoria_skill", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                           sa.Column("primo_grado", sa.Text))
scala = sa.Table("scala_reputazione", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                 sa.Column("bersaglio", sa.String), sa.Column("portata", sa.Integer))
fascia = sa.Table("fascia_reputazione", md, sa.Column("id", sa.Integer, primary_key=True),
                  sa.Column("scala_id", sa.Integer), sa.Column("nome", sa.String), sa.Column("da", sa.Integer))
forge_entries = sa.Table("forge_entries", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("kind", sa.String), sa.Column("data", sa.JSON), sa.Column("abilita_id", sa.Integer))
elenco = {t: sa.Table(t, md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("ordine", sa.Integer))
          for t in ELENCHI}


def _ora() -> datetime:
    """Adesso, in UTC senza fuso: dalla 0133 gli istanti sono date."""
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


def _voce(conn, tipo: str, nome: str, descrizione: str | None, ora: datetime, stato: str = "definita") -> int:
    return conn.execute(voce.insert().values(tipo=tipo, sottotipo="", nome=nome, nome_norm=norm(nome),
                                             descrizione=descrizione, stato=stato, created_at=ora, updated_at=ora,
                                             version=1)).inserted_primary_key[0]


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


# ---------------------------------------------------------------- il seme

def semina(conn) -> dict[str, int]:
    """Ciò che manca a un DB che c'era già (idempotente): {che cosa: quante righe nuove}."""
    ora = _ora()
    nate = {"voci": 0, "razze": 0, "descrizioni": 0, "primo_grado": 0, "scala": 0}
    for tipo, valori in ELENCHI.items():
        t = elenco[tipo]
        ultimo = conn.scalar(sa.select(sa.func.max(t.c.ordine)))
        posto = 0 if ultimo is None else ultimo + 1
        for x in valori:
            nome, descr = x if isinstance(x, tuple) else (x, None)
            if _trova(conn, tipo, nome) is not None:
                continue
            conn.execute(t.insert().values(voce_id=_voce(conn, tipo, nome, descr, ora), ordine=posto))
            posto += 1
            nate["voci"] += 1
    for nome, testo in PRIMO_GRADO.items():
        vid = _trova(conn, "categoria_skill", nome)
        if vid is not None:
            nate["primo_grado"] += conn.execute(categoria_skill.update().where(
                categoria_skill.c.voce_id == vid, categoria_skill.c.primo_grado.is_(None))
                .values(primo_grado=testo)).rowcount
    for nome, descr in RAZZE:
        if _trova(conn, "razza", nome) is None:
            vid = _voce(conn, "razza", nome, descr, ora, "abbozzo")
            conn.execute(razza.insert().values(voce_id=vid))
            nate["razze"] += 1
    for nome, descr in DESCRIZIONI.items():
        nate["descrizioni"] += conn.execute(voce.update().where(
            voce.c.id == _trova(conn, "razza", nome), sa.func.coalesce(voce.c.descrizione, "") == "")
            .values(descrizione=descr)).rowcount
    if (conn.scalar(sa.select(scala.c.voce_id).where(scala.c.bersaglio == AFFINITA)) is None
            and _trova(conn, "scala_reputazione", SCALA) is None):
        vid = _voce(conn, "scala_reputazione", SCALA, None, ora)
        conn.execute(scala.insert().values(voce_id=vid, bersaglio=AFFINITA, portata=PORTATA))
        for nome, da in FASCE:
            conn.execute(fascia.insert().values(scala_id=vid, nome=nome, da=da))
        nate["scala"] = 1
    return nate


# ---------------------------------------------------------------- la libreria della Forgia

CAMPI = {"encounters": ("env", "ambiente_id", "ambiente"), "skills": ("method", "metodo_id", "modo_acquisizione")}
RAPPORTO = ("rel", "rapporto_id", "rapporto_razze")


def _agli_id(conn, d: dict, testo: str, campo: str, tipo: str) -> dict:
    vid = _trova(conn, tipo, d[testo]) if isinstance(d.get(testo), str) and d[testo].strip() else None
    return d if vid is None else {**{k: v for k, v in d.items() if k != testo}, campo: vid}


def _ai_nomi(conn, d: dict, testo: str, campo: str, _tipo: str) -> dict:
    if campo not in d:
        return d
    nome = conn.scalar(sa.select(voce.c.nome).where(voce.c.id == d[campo])) if d[campo] is not None else None
    return {**{k: v for k, v in d.items() if k != campo}, **({testo: nome} if nome is not None else {})}


def _libreria(conn, converti) -> int:
    """Ogni voce della libreria con `converti` applicata ai suoi campi: quante sono cambiate."""
    n = 0
    for r in list(conn.execute(sa.select(forge_entries).where(
            forge_entries.c.kind.in_((*CAMPI, "races"))).order_by(forge_entries.c.id))):
        d = r.data
        if not isinstance(d, dict):
            continue
        if r.kind == "races":
            rel = d.get("relations")
            nuovo = {**d, "relations": [converti(conn, x, *RAPPORTO) if isinstance(x, dict) else x for x in rel]} \
                if isinstance(rel, list) else d
        else:
            nuovo = converti(conn, d, *CAMPI[r.kind])
        if converti is _ai_nomi and r.kind == "skills" and not nuovo.get("type"):
            # il programma di prima mostra il tipo della skill: il nome della sua categoria
            nome = conn.scalar(sa.select(voce.c.nome).join(abilita, abilita.c.categoria_id == voce.c.id)
                               .where(abilita.c.voce_id == r.abilita_id)) if r.abilita_id is not None else None
            nuovo = {**nuovo, "type": nome} if nome else nuovo
        if nuovo != d:
            conn.execute(forge_entries.update().where(forge_entries.c.id == r.id).values(data=nuovo))
            n += 1
    return n


# ---------------------------------------------------------------- lo schema

def _bersagli(conn, valori) -> None:
    """Il vincolo su `scala_reputazione.bersaglio` diventa quello indicato: la tabella si ricostruisce."""
    with R107._Ricostruita(conn, "scala_reputazione", autoincrement=False) as b:
        b.drop_constraint(b.f("ck_scala_reputazione_bersaglio"), type_="check")
        b.create_check_constraint(b.f("ck_scala_reputazione_bersaglio"), R67._in("bersaglio", valori))


def _ha_affinita(conn) -> bool:
    return any(c["name"] == "ck_scala_reputazione_bersaglio" and f"'{AFFINITA}'" in (c.get("sqltext") or "")
               for c in sa.inspect(conn).get_check_constraints("scala_reputazione"))


def upgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    tipi = R70._tipi_voce_ora(conn)
    mancano = [x for x in ELENCHI if x not in tipi]
    if tipi and mancano:
        R67._tipi_voce(conn, tipi + mancano)
    for tipo in ELENCHI:
        if tipo not in t:
            op.create_table(tipo,
                            sa.Column("voce_id", sa.Integer(), nullable=False),
                            sa.Column("ordine", sa.Integer(), server_default="0", nullable=False),
                            sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f(f"fk_{tipo}_voce_id_voce")),
                            sa.PrimaryKeyConstraint("voce_id", name=op.f(f"pk_{tipo}")))
    if "primo_grado" not in _colonne(conn, "categoria_skill"):
        op.add_column("categoria_skill", sa.Column("primo_grado", sa.Text(), nullable=True))
    if not _ha_affinita(conn):
        _bersagli(conn, (*BERSAGLI, AFFINITA))
    if "users" in t and conn.scalar(sa.select(sa.func.count()).select_from(users)):
        log.info("Revisione 0135: nel catalogo nascono %s.", semina(conn))
    if "forge_entries" in t:
        n = _libreria(conn, _agli_id)
        if n:
            log.info("Revisione 0135: %d voci della libreria della Forgia indicano gli elenchi per id.", n)


# ---------------------------------------------------------------- all'indietro

def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "voce" not in t:
        return
    if "forge_entries" in t:
        _libreria(conn, _ai_nomi)
    scale = list(conn.scalars(sa.select(scala.c.voce_id).where(scala.c.bersaglio == AFFINITA)))
    ids = scale + list(conn.scalars(sa.select(voce.c.id).where(voce.c.tipo.in_(tuple(ELENCHI)))))
    if scale:
        conn.execute(fascia.delete().where(fascia.c.scala_id.in_(scale)))
        conn.execute(scala.delete().where(scala.c.voce_id.in_(scale)))
    for tipo in ELENCHI:
        if tipo in t:
            op.drop_table(tipo)
    if ids:
        for tab in (voce_alias, voce_flag, voce_etichetta, missione_allegato):
            if tab.name in t:
                conn.execute(tab.delete().where(tab.c.voce_id.in_(ids)))
        conn.execute(voce.delete().where(voce.c.id.in_(ids)))
    if _ha_affinita(conn):
        _bersagli(conn, BERSAGLI)
    if "primo_grado" in _colonne(conn, "categoria_skill"):
        op.drop_column("categoria_skill", "primo_grado")
    tipi = R70._tipi_voce_ora(conn)
    if any(x in tipi for x in ELENCHI):
        R67._tipi_voce(conn, [x for x in tipi if x not in ELENCHI])
