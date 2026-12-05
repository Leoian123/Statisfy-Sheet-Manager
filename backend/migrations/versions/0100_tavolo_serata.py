"""Chi è al tavolo, il contenuto di partenza giocabile, l'EXP e il bottino come dati, la sessione che si racconta
(D406–D409; 2026-12-04).

Revisione 0100 (precedente: 0099).
- **Nuova** `sessione_presenza` (D406): una riga per PG presente in una sessione del tavolo (UNIQUE sessione + PG).
  Il Master la scrive quando apre la sessione e la cambia durante; le azioni di gruppo toccano solo i presenti.
- **Nuova** `ricompensa` (D408): ciò che un PG riceve alla chiusura di uno scontro o di un incontro: l'EXP (in %)
  oppure un oggetto del catalogo con la quantità (il bottino, monete comprese), con la sessione e l'ora di gioco.
- **Espandi** `scontri` (D409): `sessione`, `ora_inizio`, `ora_fine` (la sessione del tavolo e le ore di gioco).
  **Espandi** `uso_abilita` (D409): `sessione`, `ora_gioco`. Vuote per le righe di prima.
- **Espandi** `creatura` (D407): `taglia` (Fragile, Normale, Robusta; vuota = non definita), che la specie propone a
  una riga di creature come livello e rarità (D68). La tabella si ricostruisce (CHECK).
- **Le regole dell'EXP** (D408, Progressione §2; D26): pari livello 2%, ±1 per livello di differenza, fra 0 e 10%,
  bersagli inermi la metà, dal livello 10 la metà e dal 50 un quarto. Si scrivono se mancano.
- **Il seme del catalogo** (`semina`, solo su un DB che ha già il catalogo; su un DB nuovo lo usa il seed dell'app dopo
  i PG di esempio, app/classi.py `assicura_partenza`):
  - **le abilità iniziali delle classi** (D407, Creazione personaggio): «Attacco Possente» (skill, 15 SP, +50% danno
    fisico, ricarica 3 turni) concessa da «Guerriero», «Colpo Furtivo» (skill, 10 SP, critico +100% se invisibile,
    ricarica 2 turni) da «Ladro», «Cura Minore» (miracolo di Luxor, 25 MP, 40–60 HP, ricarica 1 turno) da
    «Chierico». Concessioni non vincolate al grado I, come il Mago (D397). Un'abilità con quel nome e quel tipo che
    c'è già si usa com'è; una concessione che c'è già non si ripete;
  - **il bestiario della Valle** (D407, claude/Zona_Alba_Chiara.txt): Topo gigante, Lupo di prateria, Lupo
    capobranco, Cinghiale, Goblin esploratore, Custode d'ossa, con livello di base, rarità Comune e taglia del
    canone. Ciò che lasciano (pelli, carne, zanna, mappa) sono oggetti del catalogo che la specie concede ai suoi
    esemplari, non vincolati: ogni esemplare nasce con il suo bottino nella borsa. Una specie con quel nome che c'è già
    non si tocca.
- **Chi ha già una classe** riceve la sua abilità iniziale adesso (solo nell'`upgrade`, non nel seme dei DB nuovi:
  i PG di esempio restano come sono, D59), come quando il Master aggiunge una concessione non vincolata.

Idempotente. Tornando indietro (`downgrade`): **si perdono** le presenze, le ricompense registrate (il registro dice
quante; l'EXP data e gli oggetti passati di mano restano sulle schede), la taglia delle specie, la sessione e l'ora di
gioco di scontri e usi e le regole dell'EXP. Restano nel catalogo le abilità, le concessioni, le specie e gli oggetti
del seme: il programma di prima li legge come ogni voce.

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0100'
down_revision = '0099'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

TAGLIE = ("Fragile", "Normale", "Robusta")
# D408, D26: i numeri dell'EXP (Progressione_Personaggio_Completo.txt, Sezione 2). Gli stessi di app/regole.py
REGOLE = {"exp_pari_livello": 2.0, "exp_per_livello": 1.0, "exp_minimo": 0.0, "exp_massimo": 10.0,
          "exp_inermi_fattore": 0.5, "exp_scalino1_livello": 10.0, "exp_scalino1_fattore": 0.5,
          "exp_scalino2_livello": 50.0, "exp_scalino2_fattore": 0.25}

# D407: le abilità iniziali delle classi (Creazione personaggio.txt). `costo` = (codice della risorsa, valore)
ABILITA = (
    {"classe": "Guerriero", "nome": "Attacco Possente", "tipo": "skill", "categoria": "Combattimento",
     "descrizione": "Un colpo con tutta la forza: +50% di danno fisico con l'arma.", "costo": ("SP", 15.0),
     "ricarica": 3},
    {"classe": "Ladro", "nome": "Colpo Furtivo", "tipo": "skill", "categoria": "Combattimento",
     "descrizione": "Un colpo preciso con l'arma; se chi colpisce non è visto (Invisibile), il critico è certo.",
     "costo": ("SP", 10.0), "ricarica": 2},
    {"classe": "Chierico", "nome": "Cura Minore", "tipo": "miracolo", "dio": "luxor",
     "descrizione": "Il dio chiude le ferite minori di un alleato: 40–60 HP.", "costo": ("MP", 25.0), "ricarica": 1},
)
# D407: gli oggetti che le creature della Valle lasciano (claude/Zona_Alba_Chiara.txt): nome, valore in corone,
# categoria, descrizione
OGGETTI = (
    ("Pelle di topo", 1.0, "Componenti di creature", "La pelle di un topo gigante."),
    ("Pelle di lupo", 8.0, "Componenti di creature", "La pelle di un lupo di prateria."),
    ("Carne", None, "Cibo e bevande", "Carne fresca di selvaggina."),
    ("Zanna di cinghiale", 5.0, "Componenti di creature", "La zanna di un cinghiale."),
    ("Mappa grezza", None, "Mappe", "Una mappa goblin, tracciata a carboncino."),
)
# D407: le specie della Valle (claude/Zona_Alba_Chiara.txt; tutte di rarità Comune): nome, livello di base, taglia,
# descrizione, ciò che lasciano
SPECIE = (
    ("Topo gigante", 1, "Fragile", "Granai e mulino. Branchi di 3–5: mordono e fuggono.", ("Pelle di topo",)),
    ("Lupo di prateria", 3, "Normale",
     "Fattorie di notte, Sentiero delle Rovine. Caccia in coppia o a branchi di tre o quattro, attacca il più debole, "
     "fugge al 30% della vita.", ("Pelle di lupo", "Carne")),
    ("Lupo capobranco", 5, "Robusta", "Sentiero delle Rovine. Guida il branco, risponde agli ululati.",
     ("Pelle di lupo", "Carne")),
    ("Cinghiale", 5, "Robusta", "Bosco dei Noccioli. Solitario, carica se disturbato, poi si sbilancia.",
     ("Carne", "Zanna di cinghiale")),
    ("Goblin esploratore", 4, "Fragile",
     "Margine di Silverleaf. Arciere: resta a distanza, cauto, segnala agli altri.", ("Mappa grezza",)),
    ("Custode d'ossa", 10, "Normale",
     "Rovine. Armato di lancia, falcetto o mazza di pietra. La luce del sole lo danneggia; debole ai colpi contundenti, "
     "quasi immune ai colpi di punta. Si rialza ogni notte.", ()),
)

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer),
                   sa.Column("categoria_id", sa.Integer), sa.Column("dio_id", sa.Integer))
categoria_skill = sa.Table("categoria_skill", md, sa.Column("voce_id", sa.Integer, primary_key=True))
categoria_oggetto = sa.Table("categoria_oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True))
risorsa = sa.Table("risorsa", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
dio = sa.Table("dio", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("chiave", sa.String))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
oggetto = sa.Table("oggetto", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("valore", sa.Float),
                   sa.Column("impilabile", sa.Boolean))
oggetto_categoria = sa.Table("oggetto_categoria", md, sa.Column("oggetto_id", sa.Integer, primary_key=True),
                             sa.Column("categoria_id", sa.Integer, primary_key=True))
creatura = sa.Table("creatura", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                    sa.Column("livello_base", sa.Integer), sa.Column("rarita", sa.String),
                    sa.Column("taglia", sa.String))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True),
                       sa.Column("fonte_id", sa.Integer), sa.Column("oggetto_id", sa.Integer),
                       sa.Column("parametri", sa.JSON), sa.Column("vincolata", sa.Boolean))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("concessione_id", sa.Integer), sa.Column("pg_id", sa.Integer),
                    sa.Column("npc_id", sa.Integer), sa.Column("quante", sa.Integer), sa.Column("ultima_at", sa.String))
pg_classe = sa.Table("pg_classe", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                     sa.Column("npc_id", sa.Integer), sa.Column("classe_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("pg_id", sa.Integer),
                      sa.Column("npc_id", sa.Integer), sa.Column("abilita_id", sa.Integer), sa.Column("grado", sa.Integer),
                      sa.Column("pct", sa.Float), sa.Column("cicli_chiusi", sa.Integer), sa.Column("usi", sa.Integer),
                      sa.Column("acquisita_at", sa.String), sa.Column("concessione_id", sa.Integer),
                      sa.Column("provvisoria", sa.Boolean), sa.Column("particolarita_id", sa.Integer))
regola = sa.Table("regola", md, sa.Column("chiave", sa.String, primary_key=True), sa.Column("valore", sa.Float))
ricompensa = sa.Table("ricompensa", md, sa.Column("id", sa.Integer, primary_key=True))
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
    """Il batch che ricostruisce una tabella tenendo il contatore degli id (AUTOINCREMENT), come la 0099."""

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


def _effetto(op_: str, lato: str, portata: str, formula: dict, *, condizioni=(), scaling=(), critico=0.0) -> dict:
    """Un effetto nella forma in cui il catalogo lo salva (mech v1), come `mech_dardo` della 0098."""
    return {"trigger": {"evento": "al_lancio", "chi": "se", "abilita": "", "soglia": 0.0},
            "bersaglio": {"lato": lato, "forma": "singolo", "n": 1, "raggio": 0.0, "calo": 0.0, "portata": portata},
            "azione": {"op": op_, "status": "", "stack": 1, "turni": 0, "stat": "", "valore": 0.0, "pct": 0.0,
                       "risorsa": "", "modo": "", "nome": "", "hp": 0.0, "eccesso_scudo": False, "polarita": "",
                       "testo": ""},
            "formula": {"base": "arma", "min": 0.0, "max": 0.0, "dadi": "", "pct": 0.0, "di": "bersaglio",
                        "quale": "max", "molt": "nessuno", "tipo": "fisico", "penetrazione": 0.0, "sfera": "",
                        **formula},
            "condizioni": list(condizioni), "scaling": list(scaling), "probabilita": 100.0, "critico": float(critico),
            "ritardo": 0, "figli": []}


def _condizione(test: str, status_id: int) -> dict:
    return {"soggetto": "se", "test": test, "status": f"voce:{status_id}", "valore": 0.0, "testo": "", "entro": 0}


def mech_di(nome: str, tipo: str, risorsa_id: int, costo: float, ricarica: int, invisibile: int | None) -> dict | None:
    """La meccanica di un'abilità iniziale (D407), con i riferimenti per id. None se manca un pezzo del catalogo."""
    if nome == "Attacco Possente":  # +50% di danno fisico con l'arma: il +50% dal grado I (come il modello di prima)
        effetti = [_effetto("danno", "nemico", "mischia", {}, scaling=[
            {"da": "grado", "status": "", "evento": "", "sfera": "", "passo": 50.0, "max": 50.0}])]
        tiro = True
    elif nome == "Colpo Furtivo":  # visto: il colpo dell'arma; invisibile: lo stesso colpo con il critico certo
        if invisibile is None:
            return None
        effetti = [_effetto("danno", "nemico", "mischia", {}, condizioni=[_condizione("non_ha_status", invisibile)]),
                   _effetto("danno", "nemico", "mischia", {}, condizioni=[_condizione("ha_status", invisibile)],
                            critico=100.0)]
        tiro = True
    else:  # Cura Minore: 40–60 HP a un alleato, senza tiro per colpire
        effetti = [_effetto("cura", "alleato", "distanza", {"base": "intervallo", "min": 40.0, "max": 60.0,
                                                            "tipo": "magico"})]
        tiro = False
    return {"v": 1, "tipo": tipo,
            "costi": [{"risorsa": f"voce:{risorsa_id}", "valore": costo, "per": "lancio", "status": ""}],
            "cooldown": {"valore": ricarica, "unita": "turni"}, "usi": None, "timing": "mio_turno",
            "azione": "principale", "durata": {"tipo": "istantaneo", "turni": 0, "interrompibile": True},
            "tiro_colpire": tiro, "rischio": 0.0, "etichette": [], "effetti": effetti, "interazioni": [], "rider": [],
            "fusione": []}


def _invisibile(conn) -> int | None:
    """Lo status dell'invisibilità: quello con il flag `invisibilita`, altrimenti quello che si chiama «Invisibile»."""
    sid = conn.scalar(sa.select(voce_flag.c.voce_id).join(status, status.c.voce_id == voce_flag.c.voce_id)
                      .where(voce_flag.c.flag == "invisibilita").order_by(voce_flag.c.voce_id).limit(1))
    return sid if sid is not None else _trova(conn, "status", None, "Invisibile")


def _abilita_iniziale(conn, s: dict) -> int | None:
    """L'abilità iniziale di una classe: quella che c'è già (nome e tipo), altrimenti nasce. None se manca un pezzo."""
    gia = _trova(conn, "abilita", s["tipo"], s["nome"])
    if gia is not None:
        return gia
    rid = conn.scalar(sa.select(risorsa.c.voce_id).where(risorsa.c.codice == s["costo"][0]))
    if rid is None:
        return None
    dio_id = None
    if s["tipo"] == "miracolo":
        if "dio" not in _tabelle(conn):
            return None
        dio_id = conn.scalar(sa.select(dio.c.voce_id).where(dio.c.chiave == s["dio"]))
        if dio_id is None:
            return None
    m = mech_di(s["nome"], s["tipo"], rid, s["costo"][1], s["ricarica"], _invisibile(conn))
    if m is None:
        return None
    cat = _trova(conn, "categoria_skill", None, s["categoria"]) if s.get("categoria") else None
    aid = _nuova_voce(conn, "abilita", s["tipo"], s["nome"], s["descrizione"])
    conn.execute(abilita.insert().values(voce_id=aid, sottotipo=s["tipo"], mech=m, mech_versione=1,
                                         categoria_id=cat, dio_id=dio_id))
    return aid


def _concedi(conn, fonte: int, oggetto_id: int, parametri: dict) -> int:
    """La concessione non vincolata (D80) della fonte: quella che c'è già, altrimenti nasce."""
    cid = conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == fonte,
                                                        concessione.c.oggetto_id == oggetto_id))
    if cid is None:
        cid = conn.execute(concessione.insert().values(fonte_id=fonte, oggetto_id=oggetto_id, parametri=parametri,
                                                       vincolata=False)).inserted_primary_key[0]
    return cid


def _classi(conn) -> dict[str, int]:
    """Le abilità iniziali e le concessioni delle classi (D407). Ritorna {nome dell'abilità: id}."""
    out = {}
    for s in ABILITA:
        aid = _abilita_iniziale(conn, s)
        classe = _trova(conn, "classe", None, s["classe"])
        if aid is None:
            continue
        out[s["nome"]] = aid
        if classe is not None:
            _concedi(conn, classe, aid, {"grado": 1})
    return out


def _oggetto(conn, nome: str, valore, categoria: str, descrizione: str) -> int:
    oid = _trova(conn, "oggetto", None, nome)
    if oid is not None:
        return oid
    oid = _nuova_voce(conn, "oggetto", "", nome, descrizione)
    conn.execute(oggetto.insert().values(voce_id=oid, valore=valore, impilabile=True))
    cid = conn.scalar(sa.select(voce.c.id).join(categoria_oggetto, categoria_oggetto.c.voce_id == voce.c.id)
                      .where(voce.c.nome_norm == norm(categoria)).order_by(voce.c.id).limit(1))
    if cid is not None:
        conn.execute(oggetto_categoria.insert().values(oggetto_id=oid, categoria_id=cid))
    return oid


def _bestiario(conn) -> dict[str, int]:
    """Le specie della Valle e ciò che lasciano (D407). Una specie che c'è già non si tocca. {nome: id}."""
    if not {"oggetto", "creatura", "categoria_oggetto"} <= _tabelle(conn):
        return {}
    oggetti = {n: _oggetto(conn, n, v, c, d) for n, v, c, d in OGGETTI}
    out = {}
    for nome, livello, taglia, descrizione, lascia in SPECIE:
        gia = _trova(conn, "creatura", None, nome)
        if gia is not None:
            out[nome] = gia
            continue
        sid = _nuova_voce(conn, "creatura", "", nome, descrizione)
        # la rarità per chiave fino alla 0106, per id dalla 0107 (D464): il seed dei DB nuovi riusa questo seme
        if "rarita_id" in _colonne(conn, "creatura"):
            r = sa.Table("rarita", sa.MetaData(), sa.Column("id", sa.Integer), sa.Column("chiave", sa.String))
            rar = {"rarita_id": conn.scalar(sa.select(r.c.id).where(r.c.chiave == "comune"))}
            tab = sa.Table("creatura", sa.MetaData(), sa.Column("voce_id", sa.Integer, primary_key=True),
                           sa.Column("livello_base", sa.Integer), sa.Column("rarita_id", sa.Integer),
                           sa.Column("taglia", sa.String))
        else:
            rar, tab = {"rarita": "comune"}, creatura
        conn.execute(tab.insert().values(voce_id=sid, livello_base=livello, taglia=taglia, **rar))
        for o in lascia:
            _concedi(conn, sid, oggetti[o], {"quantita": 1})
        out[nome] = sid
    return out


def regole(conn) -> int:
    """Le regole dell'EXP che mancano, con il valore di partenza. Ritorna quante ne ha scritte."""
    if "regola" not in _tabelle(conn):
        return 0
    presenti = set(conn.scalars(sa.select(regola.c.chiave)))
    nuove = [{"chiave": k, "valore": v} for k, v in REGOLE.items() if k not in presenti]
    if nuove:
        conn.execute(sa.insert(regola), nuove)
    return len(nuove)


def semina(conn) -> dict:
    """Le abilità iniziali delle classi con le loro concessioni e il bestiario della Valle con ciò che lascia (D407).
    Solo su un DB che ha già il catalogo; è anche ciò che usa l'app su un DB nuovo (app/classi.py,
    `assicura_partenza`). Ritorna {abilita: {nome: id}, specie: {nome: id}}; vuoto se il catalogo non c'è ancora."""
    if not {"voce", "abilita", "risorsa", "concessione", "classe"} <= _tabelle(conn) \
            or "taglia" not in _colonne(conn, "creatura"):
        return {}
    return {"abilita": _classi(conn), "specie": _bestiario(conn)}


def consegna_a_chi_ha_la_classe(conn, ids: dict[str, int]) -> int:
    """Chi ha già la classe riceve la sua abilità iniziale (non vincolata): un'istanza sua al grado I, se non la conosce
    già di suo, e la consegna contata, come la 0098 per il Mago. Ritorna quante consegne."""
    n = 0
    for s in ABILITA:
        aid, classe = ids.get(s["nome"]), _trova(conn, "classe", None, s["classe"])
        if aid is None or classe is None:
            continue
        cid = _concedi(conn, classe, aid, {"grado": 1})
        for pg_id, npc_id in conn.execute(sa.select(pg_classe.c.pg_id, pg_classe.c.npc_id)
                                          .where(pg_classe.c.classe_id == classe).order_by(pg_classe.c.id)).all():
            chi = {"pg_id": pg_id} if pg_id is not None else {"npc_id": npc_id}
            col_c = consegna.c.pg_id if pg_id is not None else consegna.c.npc_id
            col_a = pg_abilita.c.pg_id if pg_id is not None else pg_abilita.c.npc_id
            pid = pg_id if pg_id is not None else npc_id
            if conn.scalar(sa.select(consegna.c.id).where(consegna.c.concessione_id == cid, col_c == pid)) is not None:
                continue
            sua = conn.scalar(sa.select(pg_abilita.c.id).where(col_a == pid, pg_abilita.c.abilita_id == aid,
                                                               pg_abilita.c.concessione_id.is_(None),
                                                               pg_abilita.c.particolarita_id.is_(None)).limit(1))
            if sua is None:
                conn.execute(pg_abilita.insert().values(**chi, abilita_id=aid, grado=1, pct=0.0, cicli_chiusi=0,
                                                        usi=0, acquisita_at=_ora(), provvisoria=False))
            conn.execute(consegna.insert().values(concessione_id=cid, **chi, quante=1, ultima_at=_ora()))
            n += 1
    if n:
        log.warning("D407 (0100): %s personaggi ricevono l'abilità iniziale della loro classe.", n)
    return n


# ---------------------------------------------------------------- lo schema

def _schema(conn) -> None:
    t = _tabelle(conn)
    if "taglia" not in _colonne(conn, "creatura"):
        with _Ricostruita(conn, "creatura", autoincrement=False) as b:
            b.add_column(sa.Column("taglia", sa.String(length=20), nullable=True))
            b.create_check_constraint(b.f("ck_creatura_taglia"),
                                      "taglia IS NULL OR taglia IN (" + ", ".join(f"'{x}'" for x in TAGLIE) + ")")
    if "sessione" not in _colonne(conn, "scontri"):
        with op.batch_alter_table("scontri", schema=None) as b:
            b.add_column(sa.Column("sessione", sa.Integer(), nullable=True))
            b.add_column(sa.Column("ora_inizio", sa.Integer(), nullable=True))
            b.add_column(sa.Column("ora_fine", sa.Integer(), nullable=True))
    if "sessione" not in _colonne(conn, "uso_abilita"):
        with op.batch_alter_table("uso_abilita", schema=None) as b:
            b.add_column(sa.Column("sessione", sa.Integer(), nullable=True))
            b.add_column(sa.Column("ora_gioco", sa.Integer(), nullable=True))
    if "sessione_presenza" not in t:
        op.create_table('sessione_presenza',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('sessione_id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=False),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_sessione_presenza_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['sessione_id'], ['sessione_tavolo.id'],
                                    name=op.f('fk_sessione_presenza_sessione_id_sessione_tavolo'), ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_sessione_presenza')),
            sa.UniqueConstraint('sessione_id', 'pg_id', name=op.f('uq_sessione_presenza_sessione_id_pg_id')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('sessione_presenza', schema=None) as b:
            b.create_index(b.f('ix_sessione_presenza_sessione_id'), ['sessione_id'], unique=False)
            b.create_index(b.f('ix_sessione_presenza_pg_id'), ['pg_id'], unique=False)
    if "ricompensa" not in t:
        op.create_table('ricompensa',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('pg_id', sa.Integer(), nullable=False),
            sa.Column('scontro_id', sa.Integer(), nullable=True),
            sa.Column('incontro_id', sa.Integer(), nullable=True),
            sa.Column('exp_pct', sa.Float(), nullable=True),
            sa.Column('oggetto_id', sa.Integer(), nullable=True),
            sa.Column('quantita', sa.Integer(), nullable=True),
            sa.Column('da_creatura_id', sa.Integer(), nullable=True),
            sa.Column('sessione', sa.Integer(), nullable=True),
            sa.Column('ora_gioco', sa.Integer(), nullable=True),
            sa.Column('assegnata_da', sa.Integer(), nullable=True),
            sa.Column('at', sa.String(length=40), server_default='', nullable=False),
            sa.CheckConstraint('(exp_pct IS NULL) <> (oggetto_id IS NULL)', name=op.f('ck_ricompensa_cosa')),
            sa.CheckConstraint('exp_pct IS NULL OR exp_pct >= 0', name=op.f('ck_ricompensa_exp_pct')),
            sa.CheckConstraint('(oggetto_id IS NULL) = (quantita IS NULL)', name=op.f('ck_ricompensa_quantita')),
            sa.CheckConstraint('quantita IS NULL OR quantita >= 1', name=op.f('ck_ricompensa_quantita_positiva')),
            sa.ForeignKeyConstraint(['assegnata_da'], ['users.id'], name=op.f('fk_ricompensa_assegnata_da_users'),
                                    ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['da_creatura_id'], ['creatura_istanza.id'],
                                    name=op.f('fk_ricompensa_da_creatura_id_creatura_istanza'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['incontro_id'], ['forge_entries.id'],
                                    name=op.f('fk_ricompensa_incontro_id_forge_entries'), ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['oggetto_id'], ['oggetto.voce_id'], name=op.f('fk_ricompensa_oggetto_id_oggetto')),
            sa.ForeignKeyConstraint(['pg_id'], ['characters.id'], name=op.f('fk_ricompensa_pg_id_characters'),
                                    ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['scontro_id'], ['scontri.id'], name=op.f('fk_ricompensa_scontro_id_scontri'),
                                    ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id', name=op.f('pk_ricompensa')),
            sqlite_autoincrement=True)
        with op.batch_alter_table('ricompensa', schema=None) as b:
            b.create_index(b.f('ix_ricompensa_pg_id'), ['pg_id'], unique=False)
            b.create_index(b.f('ix_ricompensa_scontro_id'), ['scontro_id'], unique=False)
            b.create_index(b.f('ix_ricompensa_incontro_id'), ['incontro_id'], unique=False)
            b.create_index(b.f('ix_ricompensa_oggetto_id'), ['oggetto_id'], unique=False)
            b.create_index(b.f('ix_ricompensa_sessione'), ['sessione'], unique=False)


def upgrade() -> None:
    conn = op.get_bind()
    _schema(conn)
    regole(conn)
    ids = semina(conn)
    consegna_a_chi_ha_la_classe(conn, ids.get("abilita") or {})


def downgrade() -> None:
    conn = op.get_bind()
    t = _tabelle(conn)
    if "ricompensa" in t:
        n = conn.scalar(sa.select(sa.func.count()).select_from(ricompensa))
        if n:
            log.warning("D408 (0100): %s ricompense registrate si perdono (l'EXP e gli oggetti restano sulle schede).",
                        n)
        op.drop_table("ricompensa")
    if "sessione_presenza" in t:
        op.drop_table("sessione_presenza")
    if "sessione" in _colonne(conn, "uso_abilita"):
        with _Ricostruita(conn, "uso_abilita") as b:
            b.drop_column("ora_gioco")
            b.drop_column("sessione")
    if "sessione" in _colonne(conn, "scontri"):
        with _Ricostruita(conn, "scontri", autoincrement=False) as b:
            b.drop_column("ora_fine")
            b.drop_column("ora_inizio")
            b.drop_column("sessione")
    if "taglia" in _colonne(conn, "creatura"):
        with _Ricostruita(conn, "creatura", autoincrement=False) as b:
            b.drop_constraint(b.f("ck_creatura_taglia"), type_="check")
            b.drop_column("taglia")
    if "regola" in t:
        conn.execute(sa.delete(regola).where(regola.c.chiave.in_(list(REGOLE))))
