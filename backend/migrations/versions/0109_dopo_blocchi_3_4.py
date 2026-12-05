"""Le risposte del 5 dicembre dopo i blocchi 3 e 4: ogni dio ha il suo dominio, la rigenerazione come bersaglio dei
modificatori, il bonus contro un'etichetta, le osservazioni e i luoghi nel tempo asincrono (D475–D484; 2026-12-05).

Revisione 0109 (precedente: 0108).
- **Ogni dio ha il suo dominio** (D475, riporta D158; rivede D466): `dio.dominio_id` torna obbligatorio. Un dio
  rimasto senza dominio ne riceve uno con il suo nome (o «Dominio di <nome>» se quel nome è già preso), radice, con un
  avviso nel log: la stessa via dell'indietro della 0107.
- **La rigenerazione di una risorsa** (D476) è un bersaglio dei modificatori: `modificatore.bersaglio_tipo` prende
  `rigenerazione`, con `risorsa_id` obbligatorio («+3 Regen Mana»).
- **Il bonus contro un'etichetta** (D477): `modificatore.contro_etichetta_id` (una voce `etichetta`, D368; vuota = la
  riga vale sempre) e la tabella nuova `voce_etichetta` (le etichette che una specie, una razza o uno status porta).
- **I luoghi e le osservazioni nel tempo asincrono** (D481): `tocco_tempo` e `contatto_tempo` prendono
  `su_possedimento_id` (un luogo) e `modo` (`tocco` o `lettura`: il PG ha agito sull'entità o l'ha letta). I vincoli
  «una sola entità» contano la colonna nuova.
- **Il seme** (`semina`; è anche il seme dei DB nuovi, app/etichette.py `assicura_seed`): l'etichetta «Non-morto»,
  portata dalla specie «Custode d'ossa»; ciò che «Vesti di Stoffa» e «Mazza Benedetta» promettono, mentre sono
  indossate (D455): una passiva con il nome dell'oggetto e la concessione vincolata che la dà — «+3 Regen Mana» (una
  riga `rigenerazione` del Mana, `somma 3`) e «+10% vs non-morti» (una riga sul moltiplicatore del danno fisico,
  `aumenta 10`, contro «Non-morto»). Ciò che c'è già non si tocca.

Idempotente. Tornando indietro (`downgrade`): il dio torna a poter restare senza dominio (i domini dati restano); le
righe `rigenerazione` si tolgono e la colonna `contro_etichetta_id` si perde (con un avviso nel log), con la tabella
`voce_etichetta`; tocchi e contatti su un luogo si tolgono e la colonna `modo` si perde. Il seme resta (voci e
concessioni del catalogo come le altre): le due passive restano senza la riga che la revisione di prima non sa leggere.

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


revision = '0109'
down_revision = '0108'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

RIGENERAZIONE = "rigenerazione"
BERSAGLI_PRIMA = ('statistica', 'derivata', 'risorsa_max', 'potenza', 'usi_ricarica', 'costo', 'intensita_status',
                  'contributo', 'rischio_backlash', 'tempo_lancio')
BERSAGLI = (*BERSAGLI_PRIMA, RIGENERAZIONE)
BERSAGLIO_COERENTE_PRIMA = (
    "(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'derivata' AND derivata IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL "
    "AND risorsa_id IS NULL AND derivata IS NULL AND parametro IS NULL) OR "
    "(bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata IS NULL AND parametro IS NULL "
    "AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL "
    "AND derivata IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'contributo' AND statistica_id IS NOT NULL AND parametro IS NOT NULL "
    "AND parametro IN ('fattore', 'divisore') "
    "AND risorsa_id IS NULL AND derivata IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'rischio_backlash' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL) OR "
    "(bersaglio_tipo = 'tempo_lancio' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL)")
BERSAGLIO_COERENTE = BERSAGLIO_COERENTE_PRIMA + (
    " OR "
    "(bersaglio_tipo = 'rigenerazione' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata IS NULL "
    "AND parametro IS NULL AND abilita_id IS NULL)")
ENTITA_PRIMA = ("(su_pg_id IS NOT NULL) + (su_npc_id IS NOT NULL) + (su_creatura_id IS NOT NULL) + "
                "(su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) = 1")
ENTITA = ("(su_pg_id IS NOT NULL) + (su_npc_id IS NOT NULL) + (su_creatura_id IS NOT NULL) + "
          "(su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) + (su_possedimento_id IS NOT NULL) = 1")
MODO = "modo IN ('tocco', 'lettura')"

# il seme: l'etichetta, chi la porta, ciò che due oggetti della dotazione promettono (D455) e ora danno
NON_MORTO = "Non-morto"
NON_MORTO_DESCR = "Chi non è più vivo e cammina ancora: scheletri, spettri, zombi (D477)."
PORTANO_NON_MORTO = ("Custode d'ossa",)  # specie del bestiario della Valle
# (oggetto: [(bersaglio, derivata o codice della risorsa, tipo, valore, etichetta contro cui vale)])
BONUS = {
    "Vesti di Stoffa": [(RIGENERAZIONE, "MP", "somma", 3.0, None)],
    "Mazza Benedetta": [("derivata", "moltFis", "aumenta", 10.0, NON_MORTO)],
}

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("risorsa_id", sa.Integer), sa.Column("derivata", sa.String),
                        sa.Column("parametro", sa.String), sa.Column("tipo", sa.String), sa.Column("valore", sa.Float),
                        sa.Column("contro_etichetta_id", sa.Integer))
voce_etichetta = sa.Table("voce_etichetta", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                          sa.Column("etichetta_id", sa.Integer, primary_key=True))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                       sa.Column("parametri", sa.JSON), sa.Column("vincolata", sa.Boolean),
                       sa.Column("vale_se", sa.String))
tocco_tempo = sa.Table("tocco_tempo", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("su_possedimento_id", sa.Integer))
contatto_tempo = sa.Table("contatto_tempo", md, sa.Column("id", sa.Integer, primary_key=True),
                          sa.Column("su_possedimento_id", sa.Integer))


def _revisione(file: str):
    percorso = Path(__file__).resolve().parent / file
    spec = importlib.util.spec_from_file_location(f"statisfy_revisione_{file[:4]}_da_0109", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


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


def _in(colonna: str, valori) -> str:
    return f"{colonna} IN (" + ", ".join(f"'{v}'" for v in valori) + ")"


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


def _etichetta(conn) -> int:
    """D477: l'etichetta «Non-morto» (quella che c'è già, altrimenti nasce) e le specie che la portano."""
    eid = _trova(conn, "etichetta", None, NON_MORTO)
    if eid is None:
        eid = _nuova_voce(conn, "etichetta", "", NON_MORTO, NON_MORTO_DESCR)
    for specie in PORTANO_NON_MORTO:
        sid = _trova(conn, "creatura", None, specie)
        if sid is not None and conn.scalar(sa.select(voce_etichetta.c.voce_id).where(
                voce_etichetta.c.voce_id == sid, voce_etichetta.c.etichetta_id == eid)) is None:
            conn.execute(voce_etichetta.insert().values(voce_id=sid, etichetta_id=eid))
    return eid


def _bonus(conn, etichette: dict[str, int]) -> dict[str, int]:
    """D476, D477 (come D455): la passiva con il nome dell'oggetto e la concessione vincolata, mentre è indossato.
    {oggetto: passiva}."""
    out = {}
    for nome, righe in BONUS.items():
        oid = _trova(conn, "oggetto", None, nome)
        if oid is None:
            continue
        pid = _trova(conn, "abilita", "passiva", nome)
        if pid is None:
            mods = []
            for bersaglio, chi, tipo, valore, contro in righe:
                rid = None
                if bersaglio == RIGENERAZIONE:
                    rid = conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.codice == chi))
                    if rid is None:
                        break
                mods.append({"bersaglio_tipo": bersaglio, "risorsa_id": rid,
                             "derivata": chi if bersaglio == "derivata" else None, "parametro": None,
                             "tipo": tipo, "valore": valore,
                             "contro_etichetta_id": etichette.get(contro) if contro else None})
            else:
                pid = _nuova_voce(conn, "abilita", "passiva", nome, f"Bonus di «{nome}».")
                conn.execute(abilita.insert().values(voce_id=pid, sottotipo="passiva", mech=None, mech_versione=1))
                conn.execute(sa.insert(modificatore), [{"voce_id": pid, **m} for m in mods])
        if pid is None:
            continue
        if conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == oid,
                                                         concessione.c.oggetto_id == pid).limit(1)) is None:
            conn.execute(concessione.insert().values(fonte_id=oid, oggetto_id=pid, parametri=None, vincolata=True,
                                                     vale_se="indossato"))
        out[nome] = pid
    return out


def semina(conn) -> dict:
    """Il seme della revisione, anche per i DB nuovi (app/etichette.py `assicura_seed`). Ritorna gli id."""
    t = _tabelle(conn)
    if not {"voce", "abilita", "oggetto", "concessione", "modificatore", "voce_etichetta"} <= t \
            or "contro_etichetta_id" not in _colonne(conn, "modificatore"):
        return {}
    # un DB nuovo che non ha ancora né la specie né gli oggetti (li scrive il seed dell'app, dopo le revisioni): niente,
    # così gli id delle voci del file del seme non cambiano (D467)
    if not any(_trova(conn, t, None, n) is not None
               for t, n in [*(("creatura", s) for s in PORTANO_NON_MORTO), *(("oggetto", o) for o in BONUS)]):
        return {}
    eid = _etichetta(conn)
    return {"non_morto": eid, "bonus": _bonus(conn, {NON_MORTO: eid})}


# ---------------------------------------------------------------- lo schema

def _ricostruita(conn, tab: str, autoincrement: bool = True):
    return _revisione("0107_blocco3_catalogo.py")._Ricostruita(conn, tab, autoincrement=autoincrement)


def _ha_rigenerazione(conn) -> bool:
    return any(RIGENERAZIONE in str(c.get("sqltext") or "")
               for c in sa.inspect(conn).get_check_constraints("modificatore"))


def _modificatore_avanti(conn) -> None:
    if "modificatore" not in _tabelle(conn):
        return
    nuova = "contro_etichetta_id" not in _colonne(conn, "modificatore")
    if not nuova and _ha_rigenerazione(conn):
        return
    with _ricostruita(conn, "modificatore") as b:
        if not _ha_rigenerazione(conn):
            b.drop_constraint(b.f("ck_modificatore_bersaglio"), type_="check")
            b.drop_constraint(b.f("ck_modificatore_bersaglio_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_modificatore_bersaglio_tipo"), _in("bersaglio_tipo", BERSAGLI))
            b.create_check_constraint(b.f("ck_modificatore_bersaglio"), BERSAGLIO_COERENTE)
        if nuova:
            b.add_column(sa.Column("contro_etichetta_id", sa.Integer(), nullable=True))
            b.create_foreign_key(b.f("fk_modificatore_contro_etichetta_id_voce"), "voce", ["contro_etichetta_id"],
                                 ["id"])


def _modificatore_indietro(conn) -> None:
    if "modificatore" not in _tabelle(conn):
        return
    if _ha_rigenerazione(conn):
        n = conn.execute(modificatore.delete().where(modificatore.c.bersaglio_tipo == RIGENERAZIONE)).rowcount
        if n:
            log.warning("0109 indietro: tolte %d righe di modificatore sulla rigenerazione.", n)
    c = "contro_etichetta_id" in _colonne(conn, "modificatore")
    if c:
        n = conn.scalar(sa.select(sa.func.count()).select_from(modificatore)
                        .where(modificatore.c.contro_etichetta_id.is_not(None))) or 0
        if n:
            log.warning("0109 indietro: %d righe di modificatore perdono l'etichetta contro cui valevano.", n)
    if not c and not _ha_rigenerazione(conn):
        return
    with _ricostruita(conn, "modificatore") as b:
        if _ha_rigenerazione(conn):
            b.drop_constraint(b.f("ck_modificatore_bersaglio"), type_="check")
            b.drop_constraint(b.f("ck_modificatore_bersaglio_tipo"), type_="check")
            b.create_check_constraint(b.f("ck_modificatore_bersaglio_tipo"), _in("bersaglio_tipo", BERSAGLI_PRIMA))
            b.create_check_constraint(b.f("ck_modificatore_bersaglio"), BERSAGLIO_COERENTE_PRIMA)
        if c:
            b.drop_constraint(b.f("fk_modificatore_contro_etichetta_id_voce"), type_="foreignkey")
            b.drop_column("contro_etichetta_id")


def _voce_etichetta(conn) -> None:
    if "voce_etichetta" in _tabelle(conn):
        return
    op.create_table(
        "voce_etichetta",
        sa.Column("voce_id", sa.Integer(), nullable=False),
        sa.Column("etichetta_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["voce_id"], ["voce.id"], name=op.f("fk_voce_etichetta_voce_id_voce"),
                                ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["etichetta_id"], ["voce.id"], name=op.f("fk_voce_etichetta_etichetta_id_voce"),
                                ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("voce_id", "etichetta_id", name=op.f("pk_voce_etichetta")))
    op.create_index(op.f("ix_voce_etichetta_etichetta_id"), "voce_etichetta", ["etichetta_id"], unique=False)


def _tempo_avanti(conn) -> None:
    for tab, indice in (("tocco_tempo", True), ("contatto_tempo", False)):
        if tab not in _tabelle(conn) or "su_possedimento_id" in _colonne(conn, tab):
            continue
        with _ricostruita(conn, tab) as b:
            b.add_column(sa.Column("su_possedimento_id", sa.Integer(), nullable=True))
            b.add_column(sa.Column("modo", sa.String(length=10), nullable=False, server_default="tocco"))
            b.drop_constraint(b.f(f"ck_{tab}_entita"), type_="check")
            b.create_check_constraint(b.f(f"ck_{tab}_entita"), ENTITA)
            b.create_check_constraint(b.f(f"ck_{tab}_modo"), MODO)
            b.create_foreign_key(b.f(f"fk_{tab}_su_possedimento_id_possedimento"), "possedimento",
                                 ["su_possedimento_id"], ["id"], ondelete="CASCADE")
            if indice:
                b.create_index(b.f(f"ix_{tab}_su_possedimento_id"), ["su_possedimento_id"], unique=False)


def _tempo_indietro(conn) -> None:
    for tab, indice in (("tocco_tempo", True), ("contatto_tempo", False)):
        if tab not in _tabelle(conn) or "su_possedimento_id" not in _colonne(conn, tab):
            continue
        t = tocco_tempo if tab == "tocco_tempo" else contatto_tempo
        n = conn.execute(t.delete().where(t.c.su_possedimento_id.is_not(None))).rowcount
        if n:
            log.warning("0109 indietro: tolte %d righe di %s su un luogo.", n, tab)
        with _ricostruita(conn, tab) as b:
            if indice:
                b.drop_index(b.f(f"ix_{tab}_su_possedimento_id"))
            b.drop_constraint(b.f(f"fk_{tab}_su_possedimento_id_possedimento"), type_="foreignkey")
            b.drop_constraint(b.f(f"ck_{tab}_modo"), type_="check")
            b.drop_constraint(b.f(f"ck_{tab}_entita"), type_="check")
            b.create_check_constraint(b.f(f"ck_{tab}_entita"), ENTITA_PRIMA)
            b.drop_column("modo")
            b.drop_column("su_possedimento_id")


def upgrade() -> None:
    conn = op.get_bind()
    _revisione("0107_blocco3_catalogo.py")._dio(conn, facoltativo=False)  # D475: ogni dio ha il suo dominio
    _modificatore_avanti(conn)
    _voce_etichetta(conn)
    _tempo_avanti(conn)
    semina(conn)


def downgrade() -> None:
    conn = op.get_bind()
    _tempo_indietro(conn)
    if "voce_etichetta" in _tabelle(conn):
        op.drop_table("voce_etichetta")
    _modificatore_indietro(conn)
    _revisione("0107_blocco3_catalogo.py")._dio(conn, facoltativo=True)
