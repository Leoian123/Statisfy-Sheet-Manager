"""Le risposte dell'autore del 10 dicembre: ciò che la dotazione di partenza promette, i buoni della locanda, il
valore degli oggetti per rarità (D521; 2026-12-10).

Revisione 0130 (precedente: 0129). Nessuna colonna né tabella nuova: solo il seme, con i pezzi che ci sono.
- **Vesti di Stoffa** (D521): oltre a «+3 Regen Mana» (D476, revisione 0109) danno **+2 Difesa magica** mentre sono
  indossate. È una riga in più della passiva «Vesti di Stoffa» (il «bonus» di D82, come le Vesti Sacre di D455): la
  derivata `difesaMag`, parametro `armatura`, `somma 2`.
- **Simbolo Sacro, «Focus divino»** (D521): la passiva «Simbolo Sacro», concessa vincolata mentre l'oggetto è
  indossato (in mano secondaria), con una riga sulla **potenza** dei miracoli (`aumenta 10`: +10%, seme provvisorio,
  D26). Il bersaglio `potenza` senza un miracolo indicato vale per tutti i miracoli di chi la porta.
- **Il buono della locanda** (D521): l'oggetto «Buono per una notte alla locanda» (categoria «Voucher», impilabile),
  con l'uso «Notte alla locanda» (un'attiva di solo testo, `narrativo`) che **consuma** una copia; si usa mentre è
  posseduto. Il kit comune ne dà 3: oggi il kit sta nelle quattro classi di partenza (D459), e lì si aggiunge la
  concessione (× 3). La «Dotazione comune» come fonte sola chiede un pezzo che non c'è (D521-T).
- **Il valore di un oggetto per rarità** (D457, D521): `rarita.valore_oggetto` dove è vuoto, con il valore del file
  del seme (`app/seme/catalogo.json`, sezione `rarita`, la stessa fonte del seed di un DB nuovo, come la 0101): 10
  corone per una Comune, × 5 a ogni gradino (seme provvisorio, D26).
Ciò che c'è già non si tocca: una riga, una concessione, un uso o un valore scritti dal Master restano suoi.

Il seme è anche quello dei DB nuovi (app/classi.py `assicura_risposte_10_12`, l'ultimo passo del seed): su un DB nuovo
che non ha ancora gli oggetti la revisione non semina nulla, così gli id delle voci del file del seme non cambiano
(D467).

Idempotente. Tornando indietro (`downgrade`): i valori delle rarità uguali a quelli del seme tornano vuoti (come li
lasciava la 0105); le voci, le righe e le concessioni restano (sono catalogo come le altre, e il programma di prima le
legge).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import json
import logging
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from alembic import op
import sqlalchemy as sa


revision = '0130'
down_revision = '0129'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

SEME = Path(__file__).resolve().parents[2] / "app" / "seme" / "catalogo.json"

# D521: ciò che due oggetti della dotazione danno mentre sono indossati (il «bonus» di D82): oggetto → [(bersaglio,
# derivata, parametro, tipo, valore)]. «Focus divino» +10% è un seme provvisorio (D26)
BONUS = {
    "Vesti di Stoffa": [("derivata", "difesaMag", "armatura", "somma", 2.0)],
    "Simbolo Sacro": [("potenza", None, None, "aumenta", 10.0)],
}
# D521: il buono della locanda e il suo uso
BUONO = "Buono per una notte alla locanda"
BUONO_DESCRIZIONE = "Vale una notte alla locanda: un letto e un pasto caldo. Usarlo lo consuma."
BUONO_CATEGORIA = "Voucher"
NOTTE = "Notte alla locanda"
NOTTE_DESCRIZIONE = "Passare una notte alla locanda con un buono: il Master racconta la notte."
NOTTE_TESTO = "Una notte alla locanda: un letto, un pasto caldo e un riparo fino al mattino."
BUONI_NEL_KIT = 3  # le «3 notti alla locanda» del canone (D521)
CLASSI = ("Guerriero", "Mago", "Ladro", "Chierico")  # il kit comune sta oggi nelle classi di partenza (D459)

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
                   sa.Column("uso_consuma", sa.Boolean), sa.Column("uso_vale_se", sa.String))
oggetto_categoria = sa.Table("oggetto_categoria", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                             sa.Column("categoria_id", sa.Integer, primary_key=True))
categoria_oggetto = sa.Table("categoria_oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("risorsa_id", sa.Integer), sa.Column("derivata", sa.String),
                        sa.Column("parametro", sa.String), sa.Column("tipo", sa.String), sa.Column("valore", sa.Float))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                       sa.Column("parametri", sa.JSON), sa.Column("vincolata", sa.Boolean),
                       sa.Column("vale_se", sa.String))
rarita = sa.Table("rarita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String),
                  sa.Column("valore_oggetto", sa.Float))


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


def seme_rarita() -> dict[str, float]:
    """{chiave: valore_oggetto} delle rarità del file del seme dell'app (D414, D457): le vuote non ci sono."""
    dati = json.loads(SEME.read_text(encoding="utf-8"))
    # dalla revisione 0134 le rarità stanno fra le voci del file
    righe = dati.get("rarita") or [v["dati"] for v in dati["voci"] if v["tipo"] == "rarita"]
    return {r["chiave"]: float(r["valore_oggetto"]) for r in righe
            if r.get("valore_oggetto") is not None}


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


def _concedi(conn, fonte: int, oggetto_id: int, parametri: dict | None, *, vincolata: bool = False,
             vale_se: str | None = None) -> int:
    """La concessione della fonte: quella che c'è già (anche scritta diversa dal Master), altrimenti nasce."""
    cid = conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == fonte,
                                                        concessione.c.oggetto_id == oggetto_id).limit(1))
    if cid is None:
        cid = conn.execute(concessione.insert().values(fonte_id=fonte, oggetto_id=oggetto_id, parametri=parametri,
                                                       vincolata=vincolata, vale_se=vale_se)).inserted_primary_key[0]
    return cid


def _bonus(conn) -> dict[str, int]:
    """La passiva con il nome dell'oggetto (quella che c'è già, altrimenti nasce), le sue righe che mancano (una
    riga con lo stesso bersaglio e la stessa derivata c'è già: resta com'è) e la concessione vincolata, mentre
    l'oggetto è indossato. {oggetto: passiva}."""
    out = {}
    for nome, righe in BONUS.items():
        oid = _trova(conn, "oggetto", None, nome)
        if oid is None:
            continue
        pid = _trova(conn, "abilita", "passiva", nome)
        if pid is None:
            pid = _nuova_voce(conn, "abilita", "passiva", nome, f"Bonus di «{nome}».")
            conn.execute(abilita.insert().values(voce_id=pid, sottotipo="passiva", mech=None, mech_versione=1))
        for bersaglio, derivata, parametro, tipo, valore in righe:
            c = sa.and_(modificatore.c.voce_id == pid, modificatore.c.bersaglio_tipo == bersaglio,
                        modificatore.c.derivata == derivata if derivata is not None
                        else modificatore.c.derivata.is_(None))
            if conn.scalar(sa.select(modificatore.c.id).where(c).limit(1)) is None:
                conn.execute(modificatore.insert().values(voce_id=pid, bersaglio_tipo=bersaglio, risorsa_id=None,
                                                          derivata=derivata, parametro=parametro, tipo=tipo,
                                                          valore=valore))
        _concedi(conn, oid, pid, None, vincolata=True, vale_se="indossato")
        out[nome] = pid
    return out


def mech_notte() -> dict:
    """La meccanica di «Notte alla locanda» (mech v1, come la salva il catalogo): un'azione libera su di sé, di solo
    testo (`narrativo`): il Master racconta la notte."""
    return {"v": 1, "tipo": "skill", "costi": [], "cooldown": {"valore": 0, "unita": "turni"}, "usi": None,
            "timing": "mio_turno", "azione": "libera",
            "durata": {"tipo": "istantaneo", "turni": 0, "interrompibile": True}, "tiro_colpire": False,
            "rischio": 0.0, "etichette": [],
            "effetti": [{"trigger": {"evento": "al_lancio", "chi": "se", "abilita": "", "soglia": 0.0},
                         "bersaglio": {"lato": "se", "forma": "singolo", "n": 1, "raggio": 0.0, "calo": 0.0,
                                       "portata": "mischia"},
                         "azione": {"op": "narrativo", "status": "", "stack": 1, "turni": 0, "stat": "", "valore": 0.0,
                                    "pct": 0.0, "risorsa": "", "modo": "", "nome": "", "hp": 0.0,
                                    "eccesso_scudo": False, "polarita": "", "testo": NOTTE_TESTO},
                         "formula": {"base": "fissa", "min": 0.0, "max": 0.0, "dadi": "", "pct": 0.0,
                                     "di": "bersaglio", "quale": "max", "molt": "nessuno", "tipo": "",
                                     "penetrazione": 0.0, "sfera": ""},
                         "condizioni": [], "scaling": [], "probabilita": 100.0, "critico": 0.0, "ritardo": 0,
                         "figli": []}],
            "interazioni": [], "rider": [], "fusione": []}


def _buono(conn) -> dict:
    """L'uso «Notte alla locanda», il buono che lo consuma e le sue concessioni nel kit delle classi di partenza."""
    nid = _trova(conn, "abilita", "attiva", NOTTE)
    if nid is None:
        nid = _nuova_voce(conn, "abilita", "attiva", NOTTE, NOTTE_DESCRIZIONE)
        conn.execute(abilita.insert().values(voce_id=nid, sottotipo="attiva", mech=mech_notte(), mech_versione=1))
    bid = _trova(conn, "oggetto", None, BUONO)
    if bid is None:
        bid = _nuova_voce(conn, "oggetto", "", BUONO, BUONO_DESCRIZIONE)
        conn.execute(oggetto.insert().values(voce_id=bid, valore=None, impilabile=True, uso_id=nid, uso_consuma=True,
                                             uso_vale_se="posseduto"))
        cat = conn.scalar(sa.select(voce.c.id).join(categoria_oggetto, categoria_oggetto.c.voce_id == voce.c.id)
                          .where(voce.c.nome_norm == norm(BUONO_CATEGORIA)).order_by(voce.c.id).limit(1))
        if cat is not None:
            conn.execute(oggetto_categoria.insert().values(oggetto_id=bid, categoria_id=cat))
    kit = 0
    for classe in CLASSI:
        kid = _trova(conn, "classe", None, classe)
        if kid is not None:
            _concedi(conn, kid, bid, {"quantita": BUONI_NEL_KIT})
            kit += 1
    return {"notte": nid, "buono": bid, "kit": kit}


def _valori_rarita(conn) -> int:
    """D457, D521: il valore di un oggetto per rarità, dove è vuoto, dal file del seme. Ritorna quanti ne scrive."""
    n = 0
    for chiave, valore in seme_rarita().items():
        n += conn.execute(rarita.update().where(rarita.c.chiave == chiave, rarita.c.valore_oggetto.is_(None))
                          .values(valore_oggetto=valore)).rowcount or 0
    return n


def semina(conn) -> dict:
    """Il seme della revisione, anche per i DB nuovi (app/classi.py `assicura_risposte_10_12`). Ritorna gli id."""
    t = _tabelle(conn)
    if not {"voce", "abilita", "oggetto", "concessione", "modificatore", "rarita"} <= t \
            or "valore_oggetto" not in _colonne(conn, "rarita"):
        return {}
    out = {"rarita": _valori_rarita(conn)}
    # un DB nuovo che non ha ancora gli oggetti (li scrive il seed dell'app, dopo le revisioni): niente voci, così gli
    # id delle voci del file del seme non cambiano (D467)
    if not any(_trova(conn, "oggetto", None, n) is not None for n in BONUS):
        return out
    return {**out, "bonus": _bonus(conn), **_buono(conn)}


def upgrade() -> None:
    semina(op.get_bind())


def downgrade() -> None:
    conn = op.get_bind()
    if "rarita" not in _tabelle(conn) or "valore_oggetto" not in _colonne(conn, "rarita"):
        return
    for chiave, valore in seme_rarita().items():
        conn.execute(rarita.update().where(rarita.c.chiave == chiave, rarita.c.valore_oggetto == valore)
                     .values(valore_oggetto=None))
