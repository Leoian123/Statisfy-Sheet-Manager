"""D113 §3, anatomia di una fonte: le statistiche che un titolo, una classe, una razza o un talento dà
(docs/migrazione/archivio/PIANO_D113.md §6, docs/migrazione/archivio/D113_C.md).

Revisione 0038 (precedente: 0037).
- **Espandi**: due tabelle nuove.
  - `fonte_statistica`: le statistiche che una fonte dà, una riga per statistica (`fonte_id`, `statistica_id`,
    `valore` mai 0, `vincolata`), unica per fonte e statistica;
  - `dono_statistica`: un bonus non vincolato consegnato a un PG o a un PNG, che resta suo anche se perde la fonte
    (`fonte_statistica_id` vuoto se la riga è stata tolta, `fonte_id` per la spiegazione, `at`).
- **Trasforma** (scelta di costruzione, PIANO_D113 §6.4): un'abilità passiva P che è **soltanto** un bonus fisso a
  delle statistiche diventa righe della lista delle fonti che la concedono. P si converte se:
  - ogni sua riga di `modificatore` è `statistica` + `somma`, con un valore (almeno una riga);
  - non ha flag, meccanica, condizione d'uso (`vale_usando_id`), altri nomi;
  - la concedono solo titoli, classi, razze o talenti (nessuno status, nessuna specializzazione), ogni concessione con
    `parametri`, `rarita` e `limite_consegne` vuoti;
  - nessuna sua istanza è del personaggio (consegnata in modo non vincolato, data a mano, da una specializzazione) e
    nessuna consegna non vincolata è stata contata: una consegna fatta non si ricostruisce come dono senza indovinare;
  - le istanze vincolate (il livello concesso, che si ricalcola in lettura) non hanno nulla di loro: nessuna riga di
    nessuna tabella le indica;
  - le righe che nascerebbero non si scontrano con una riga della fonte già scritta con un altro «vincolata», e non
    sommano a 0.
  Per ogni concessione K di P nasce una riga per statistica in `fonte_statistica`, con `vincolata` di K (righe della
  stessa statistica si sommano). Poi le istanze vincolate a K, le consegne di K e K si tolgono. P si cancella (voce,
  abilità, righe) se nessuna riga di nessuna tabella la indica più (le foreign key verso `voce.id` e
  `abilita.voce_id`, lette con l'ispettore); altrimenti resta nel catalogo, non più concessa, e il registro dice
  perché. Nel dubbio P resta com'è: tutto il resto resta un'abilità.
  Sui dati veri (alla 0035) non c'è nulla da convertire: «Re dei Giochi» porta un parametro di una derivata,
  «Incantatore» un flag.

Idempotente: le tabelle si creano se mancano; rieseguita, la conversione non trova più nulla.

Tornando indietro (`downgrade`) ogni fonte che ha righe torna a concedere, per ogni valore di «vincolata», una
passiva che porta quelle righe (`somma` sulla statistica, come il gesto «bonus» di D82), con il nome della fonte (o
«‹fonte›: STR +5», se il nome è già di un'altra passiva). Chi la ha la ha come il programma di prima se l'aspetta, e
i numeri non cambiano: per le righe vincolate l'istanza vincolata di chi ha la fonte adesso (per una classe: la classe
attuale o una sua madre); per le non vincolate un'istanza sua, con la consegna contata, per chi ne ha ricevuto un
dono. **Si perde** un dono che la passiva non rappresenta (ricevuto più volte, con un valore che la riga non ha più,
di una riga tolta): il registro dice quanti. Risalendo, le passive vincolate tornano righe; quelle consegnate restano
passive del personaggio (una consegna fatta non si ricostruisce come dono).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import math
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0038'
down_revision = '0037'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

# Le fonti che hanno una lista di statistiche (app.statistiche_fonte.TIPI_FONTE). Contratto provato da un test.
TIPI_FONTE = ("titolo", "talento", "classe", "razza")
PASSIVA = "passiva"
NOME_MAX = 120
DESCRIZIONE_BONUS = "Bonus di «{fonte}»."  # come app.concessioni.aggiungi_bonus
NON_RIGHE = "non porta righe"
NON_BONUS = "porta righe che non sono un bonus fisso a una statistica"

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer),
                   sa.Column("vale_usando_id", sa.Integer))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer), sa.Column("vincolata", sa.Boolean),
                       sa.Column("parametri", sa.JSON), sa.Column("rarita", sa.String),
                       sa.Column("limite_consegne", sa.Integer))
consegna = sa.Table("consegna", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("concessione_id", sa.Integer))
pg_abilita = sa.Table("pg_abilita", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("abilita_id", sa.Integer),
                      sa.Column("concessione_id", sa.Integer))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String))
fonte_statistica = sa.Table("fonte_statistica", md, sa.Column("id", sa.Integer, primary_key=True),
                            sa.Column("fonte_id", sa.Integer), sa.Column("statistica_id", sa.Integer),
                            sa.Column("valore", sa.Float), sa.Column("vincolata", sa.Boolean))


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# Durante `converti` lo schema non cambia (tocca solo i dati): le tabelle lette dal DB, i loro nomi e le foreign key
# si leggono una volta sola e si tengono qui. Prima ogni conteggio rileggeva la tabella e quelle che indica, decine
# di secondi su un DB con il seed. Fuori da `converti` è None e ogni lettura è nuova.
_letture: dict | None = None


def _riflessa(conn, nome: str) -> sa.Table:
    if _letture is None:
        return sa.Table(nome, sa.MetaData(), autoload_with=conn)
    return sa.Table(nome, _letture.setdefault("md", sa.MetaData()), autoload_with=conn)


def _tabelle(conn) -> set[str]:
    if _letture is None:
        return set(sa.inspect(conn).get_table_names())
    if "tabelle" not in _letture:
        _letture["tabelle"] = set(sa.inspect(conn).get_table_names())
    return _letture["tabelle"]


def _modificatore(conn) -> sa.Table:
    """`modificatore` com'è adesso: con la colonna `fonte` fino alla 0037 (pacchetto B), senza dopo."""
    return sa.Table("modificatore", sa.MetaData(), autoload_with=conn)


def _riferimenti(conn, verso: dict[str, str]) -> list[tuple[str, str]]:
    """Le colonne (tabella, colonna) che hanno una foreign key verso una delle colonne indicate ({tabella: colonna}),
    lette con l'ispettore."""
    chiave = ("riferimenti", tuple(sorted(verso.items())))
    if _letture is not None and chiave in _letture:
        return _letture[chiave]
    out = _leggi_riferimenti(conn, verso)
    if _letture is not None:
        _letture[chiave] = out
    return out


def _leggi_riferimenti(conn, verso: dict[str, str]) -> list[tuple[str, str]]:
    ispettore = sa.inspect(conn)
    out = []
    for t in ispettore.get_table_names():
        for fk in ispettore.get_foreign_keys(t):
            dest = verso.get(fk["referred_table"])
            if dest is None:
                continue
            for col, rif in zip(fk["constrained_columns"], fk["referred_columns"]):
                if rif == dest:
                    out.append((t, col))
    return sorted(set(out))


def _conta(conn, tabella: str, colonna: str, valori, *, tranne: dict | None = None) -> int:
    t = _riflessa(conn, tabella)
    q = sa.select(sa.func.count()).select_from(t).where(t.c[colonna].in_(list(valori)))
    for c, esclusi in (tranne or {}).items():
        q = q.where(t.c[c].not_in(list(esclusi)))
    return int(conn.scalar(q) or 0)


def _vuoto(v) -> bool:
    return v is None or v == {} or v == [] or v == ""


# ---------------------------------------------------------------- crea le tabelle

def crea_tabelle(conn) -> None:
    tabelle = _tabelle(conn)
    if "fonte_statistica" not in tabelle:
        op.create_table(
            "fonte_statistica",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("fonte_id", sa.Integer(), nullable=False),
            sa.Column("statistica_id", sa.Integer(), nullable=False),
            sa.Column("valore", sa.Float(), nullable=False),
            sa.Column("vincolata", sa.Boolean(), server_default="0", nullable=False),
            sa.CheckConstraint("valore <> 0", name=op.f("ck_fonte_statistica_valore")),
            sa.ForeignKeyConstraint(["fonte_id"], ["voce.id"], name=op.f("fk_fonte_statistica_fonte_id_voce")),
            sa.ForeignKeyConstraint(["statistica_id"], ["statistica.voce_id"],
                                    name=op.f("fk_fonte_statistica_statistica_id_statistica")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_fonte_statistica")),
            sa.UniqueConstraint("fonte_id", "statistica_id", name=op.f("uq_fonte_statistica_fonte_id_statistica_id")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("fonte_statistica", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_fonte_statistica_fonte_id"), ["fonte_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_fonte_statistica_statistica_id"), ["statistica_id"], unique=False)
    if "dono_statistica" not in tabelle:
        op.create_table(
            "dono_statistica",
            sa.Column("id", sa.Integer(), nullable=False),
            sa.Column("pg_id", sa.Integer(), nullable=True),
            sa.Column("npc_id", sa.Integer(), nullable=True),
            sa.Column("statistica_id", sa.Integer(), nullable=False),
            sa.Column("valore", sa.Float(), nullable=False),
            sa.Column("fonte_statistica_id", sa.Integer(), nullable=True),
            sa.Column("fonte_id", sa.Integer(), nullable=False),
            sa.Column("at", sa.String(length=40), server_default="", nullable=False),
            sa.CheckConstraint("(pg_id IS NULL) <> (npc_id IS NULL)", name=op.f("ck_dono_statistica_portatore")),
            sa.ForeignKeyConstraint(["fonte_id"], ["voce.id"], name=op.f("fk_dono_statistica_fonte_id_voce")),
            sa.ForeignKeyConstraint(["fonte_statistica_id"], ["fonte_statistica.id"],
                                    name=op.f("fk_dono_statistica_fonte_statistica_id_fonte_statistica"),
                                    ondelete="SET NULL"),
            sa.ForeignKeyConstraint(["npc_id"], ["npcs.id"], name=op.f("fk_dono_statistica_npc_id_npcs"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["pg_id"], ["characters.id"], name=op.f("fk_dono_statistica_pg_id_characters"),
                                    ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["statistica_id"], ["statistica.voce_id"],
                                    name=op.f("fk_dono_statistica_statistica_id_statistica")),
            sa.PrimaryKeyConstraint("id", name=op.f("pk_dono_statistica")),
            sqlite_autoincrement=True)
        with op.batch_alter_table("dono_statistica", schema=None) as batch_op:
            batch_op.create_index(batch_op.f("ix_dono_statistica_fonte_id"), ["fonte_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_dono_statistica_fonte_statistica_id"), ["fonte_statistica_id"],
                                  unique=False)
            batch_op.create_index(batch_op.f("ix_dono_statistica_npc_id"), ["npc_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_dono_statistica_pg_id"), ["pg_id"], unique=False)
            batch_op.create_index(batch_op.f("ix_dono_statistica_statistica_id"), ["statistica_id"], unique=False)


# ---------------------------------------------------------------- la conversione

def _perche_no(conn, mod: sa.Table, pid: int) -> tuple[str | None, list, list, list]:
    """Se la passiva P si converte: (None, righe, concessioni, istanze vincolate) oppure (perché no, …)."""
    righe = conn.execute(sa.select(mod.c.id, mod.c.bersaglio_tipo, mod.c.statistica_id, mod.c.tipo, mod.c.valore)
                         .where(mod.c.voce_id == pid).order_by(mod.c.id)).all()
    ks = conn.execute(sa.select(concessione, voce.c.tipo.label("fonte_tipo"))
                      .join(voce, voce.c.id == concessione.c.fonte_id)
                      .where(concessione.c.oggetto_id == pid).order_by(concessione.c.id)).mappings().all()
    if not righe:
        return NON_RIGHE, [], [], []
    if any(r.bersaglio_tipo != "statistica" or r.tipo != "somma" or r.statistica_id is None or r.valore is None
           for r in righe):
        return NON_BONUS, [], [], []
    a = conn.execute(sa.select(abilita.c.mech, abilita.c.vale_usando_id).where(abilita.c.voce_id == pid)).first()
    if a is None or not _vuoto(a.mech) or a.vale_usando_id is not None:
        return "ha una meccanica o una condizione d'uso", [], [], []
    if conn.scalar(sa.select(sa.func.count()).select_from(voce_flag).where(voce_flag.c.voce_id == pid)):
        return "porta un flag", [], [], []
    if conn.scalar(sa.select(sa.func.count()).select_from(voce_alias).where(voce_alias.c.voce_id == pid)):
        return "ha un altro nome", [], [], []
    for k in ks:
        if k["fonte_tipo"] not in TIPI_FONTE:
            return f"la concede anche una voce di tipo «{k['fonte_tipo']}»", [], [], []
        if not _vuoto(k["parametri"]) or k["rarita"] is not None or k["limite_consegne"] is not None:
            return "una concessione ha dei parametri", [], [], []
    if "particolarita" in _tabelle(conn) and _conta(conn, "particolarita", "abilita_id", [pid]):
        return "la concede una specializzazione", [], [], []
    kids = [k["id"] for k in ks]
    proprie = conn.scalar(sa.select(sa.func.count()).select_from(pg_abilita).where(
        pg_abilita.c.abilita_id == pid, sa.or_(pg_abilita.c.concessione_id.is_(None),
                                               pg_abilita.c.concessione_id.not_in(kids))))
    if proprie:
        return "qualcuno la ha come istanza sua (consegnata, data a mano o da una specializzazione)", [], [], []
    libere = [k["id"] for k in ks if not k["vincolata"]]
    if libere and conn.scalar(sa.select(sa.func.count()).select_from(consegna).where(consegna.c.concessione_id.in_(libere))):
        return "è già stata consegnata in modo non vincolato", [], [], []
    vincolate = list(conn.scalars(sa.select(pg_abilita.c.id).where(pg_abilita.c.concessione_id.in_(kids))))
    if vincolate:
        for t, c in _riferimenti(conn, {"pg_abilita": "id"}):
            if _conta(conn, t, c, vincolate):
                return f"un'istanza vincolata ha qualcosa di suo (in «{t}»)", [], [], []
    return None, list(righe), list(ks), vincolate


def _righe_volute(conn, righe, ks) -> tuple[str | None, dict]:
    """{(fonte_id, statistica_id): (valore, vincolata, riga esistente o None)} oppure il perché no."""
    per_stat: dict[int, float] = {}
    for r in righe:
        per_stat[r.statistica_id] = per_stat.get(r.statistica_id, 0.0) + float(r.valore)
    volute: dict[tuple[int, int], list] = {}
    for k in ks:
        for sid, v in per_stat.items():
            chiave = (k["fonte_id"], sid)
            if chiave in volute:
                if volute[chiave][1] != bool(k["vincolata"]):
                    return "la stessa fonte la concede vincolata e non vincolata", {}
                volute[chiave][0] += v
                continue
            gia = conn.execute(sa.select(fonte_statistica.c.id, fonte_statistica.c.valore, fonte_statistica.c.vincolata)
                               .where(fonte_statistica.c.fonte_id == k["fonte_id"],
                                      fonte_statistica.c.statistica_id == sid)).first()
            if gia is not None and bool(gia.vincolata) != bool(k["vincolata"]):
                return "la fonte ha già una riga per quella statistica, con un altro «vincolata»", {}
            volute[chiave] = [v + (float(gia.valore) if gia is not None else 0.0), bool(k["vincolata"]),
                              gia.id if gia is not None else None]
    for valore, _, _ in volute.values():
        if not math.isfinite(valore) or valore == 0:
            return "le righe sommerebbero a 0", {}
    return None, volute


def _togli_concessioni(conn, kids: list[int], vincolate: list[int]) -> None:
    """Toglie le istanze vincolate (il livello concesso, verificato senza nulla di suo), ciò che indica le
    concessioni (le consegne; l'insight perde il riferimento) e le concessioni."""
    if vincolate:
        conn.execute(pg_abilita.delete().where(pg_abilita.c.id.in_(vincolate)))
    for t, c in _riferimenti(conn, {"concessione": "id"}):
        tab = _riflessa(conn, t)
        if tab.c[c].nullable and t != "pg_abilita":
            conn.execute(tab.update().where(tab.c[c].in_(kids)).values({c: None}))
        else:
            conn.execute(tab.delete().where(tab.c[c].in_(kids)))
    conn.execute(concessione.delete().where(concessione.c.id.in_(kids)))


def _chi_la_indica(conn, pid: int) -> list[str]:
    """Le tabelle che indicano ancora la passiva, oltre alle sue righe e alla sua riga di `abilita`."""
    out = []
    for t, c in _riferimenti(conn, {"voce": "id", "abilita": "voce_id"}):
        if (t, c) in (("abilita", "voce_id"), ("modificatore", "voce_id")):
            continue
        if _conta(conn, t, c, [pid]):
            out.append(t)
    return sorted(set(out))


def converti(conn) -> dict:
    """La parte sui dati, da sola: {convertite: [(passiva, [fonti], righe nate o cambiate)], restano: [(passiva,
    perché)], tenute: [(passiva, [tabelle che la indicano])]}. Rieseguita non trova più nulla da fare."""
    global _letture
    _letture = {}
    try:
        return _converti(conn)
    finally:
        _letture = None


def _converti(conn) -> dict:
    mod = _modificatore(conn)
    esito: dict = {"convertite": [], "restano": [], "tenute": []}
    passive = conn.execute(sa.select(voce.c.id, voce.c.nome)
                           .where(voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA,
                                  voce.c.id.in_(sa.select(concessione.c.oggetto_id)))
                           .order_by(voce.c.id)).all()
    for pid, nome in passive:
        perche, righe, ks, vincolate = _perche_no(conn, mod, pid)
        if perche is None:
            perche, volute = _righe_volute(conn, righe, ks)
        if perche is not None:
            esito["restano"].append((nome, perche))
            continue
        for (fonte_id, sid), (valore, vincolata, gia) in volute.items():
            if gia is None:
                conn.execute(fonte_statistica.insert().values(fonte_id=fonte_id, statistica_id=sid, valore=valore,
                                                              vincolata=vincolata))
            else:
                conn.execute(fonte_statistica.update().where(fonte_statistica.c.id == gia).values(valore=valore))
        _togli_concessioni(conn, [k["id"] for k in ks], vincolate)
        fonti = sorted({conn.scalar(sa.select(voce.c.nome).where(voce.c.id == k["fonte_id"])) for k in ks})
        esito["convertite"].append((nome, fonti, len(volute)))
        chi = _chi_la_indica(conn, pid)
        if chi:
            esito["tenute"].append((nome, chi))
            continue
        conn.execute(mod.delete().where(mod.c.voce_id == pid))
        conn.execute(abilita.delete().where(abilita.c.voce_id == pid))
        conn.execute(voce.delete().where(voce.c.id == pid))
    return esito


# ---------------------------------------------------------------- tornando indietro

def _nome_libero(conn, candidati: list[str]) -> str:
    """Il primo nome dei candidati che nessuna abilità passiva ha (nome o altro nome); poi l'ultimo con un numero."""
    def preso(n: str) -> bool:
        k = norm(n)
        passive = sa.and_(voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA)
        if conn.scalar(sa.select(voce.c.id).where(passive, voce.c.nome_norm == k).limit(1)) is not None:
            return True
        return conn.scalar(sa.select(voce_alias.c.id).join(voce, voce.c.id == voce_alias.c.voce_id)
                           .where(passive, voce_alias.c.testo_norm == k).limit(1)) is not None
    for n in candidati:
        if not preso(n):
            return n
    i = 2
    while preso(f"{candidati[-1]} ({i})"):
        i += 1
    return f"{candidati[-1]} ({i})"


def _n(x: float) -> str:
    s = str(int(x)) if float(x).is_integer() else str(x).replace(".", ",")
    return ("+" if x >= 0 else "−") + s.lstrip("-")


def _vincolati(conn, fonte_id: int, tipo: str) -> list[tuple[str, int]]:
    """Per chi le righe vincolate di quella fonte valgono adesso, come [("pg_id" | "npc_id", id)]: chi ha il titolo,
    il talento, la razza; per una classe, chi ha come classe attuale (l'ultima acquisita) lei o una sua
    specializzazione (la stessa regola di app.concessioni.vincolanti)."""
    def t(nome: str) -> sa.Table:
        return sa.Table(nome, sa.MetaData(), autoload_with=conn)
    if tipo == "titolo":
        pt = t("pg_titolo")
        return [("pg_id", i) for i in conn.scalars(sa.select(pt.c.pg_id).where(pt.c.titolo_id == fonte_id).distinct())]
    if tipo == "talento":
        pt = t("pg_talento")
        return [("pg_id", p) if p is not None else ("npc_id", n)
                for p, n in conn.execute(sa.select(pt.c.pg_id, pt.c.npc_id).where(pt.c.talento_id == fonte_id))]
    if tipo == "razza":
        pg, png = t("characters"), t("npcs")
        return [*(("pg_id", i) for i in conn.scalars(sa.select(pg.c.id).where(pg.c.razza_id == fonte_id))),
                *(("npc_id", i) for i in conn.scalars(sa.select(png.c.id).where(png.c.razza_id == fonte_id)))]
    if tipo == "classe":
        pc, cl = t("pg_classe"), t("classe")
        genitori = dict(conn.execute(sa.select(cl.c.voce_id, cl.c.parent_id)).all())
        ultime = dict(conn.execute(sa.select(pc.c.pg_id, pc.c.classe_id).order_by(pc.c.id)).all())  # l'ultima vince
        out = []
        for pg_id, k in sorted(ultime.items()):
            visti = set()
            while k is not None and k not in visti:
                if k == fonte_id:
                    out.append(("pg_id", pg_id))
                    break
                visti.add(k)
                k = genitori.get(k)
        return out
    return []


def in_passive(conn, *, con_doni: bool) -> dict:
    """Ogni fonte con righe torna a concedere una passiva per ogni valore di «vincolata», e chi la ha la ha come il
    programma di prima se l'aspetta: per una riga vincolata, l'istanza vincolata (il livello concesso) di chi ha la
    fonte adesso; per una non vincolata, un'istanza sua (con la consegna contata) per chi ne ha ricevuto almeno un
    dono. Un dono che la passiva non rappresenta (ricevuto più volte, con un valore che la riga non ha più, di una
    riga tolta) si perde. Ritorna {passive, istanze, doni_persi}."""
    mod = _modificatore(conn)
    con_fonte = "fonte" in mod.c
    pa, cg = (sa.Table(n, sa.MetaData(), autoload_with=conn) for n in ("pg_abilita", "consegna"))
    doni = []
    if con_doni:
        ds = sa.Table("dono_statistica", sa.MetaData(), autoload_with=conn)
        doni = conn.execute(sa.select(ds.c.pg_id, ds.c.npc_id, ds.c.fonte_statistica_id, ds.c.valore)).all()
    rappresentati: set[tuple] = set()
    esito = {"passive": 0, "istanze": 0, "doni_persi": 0}
    righe = conn.execute(sa.select(fonte_statistica, voce.c.nome.label("fonte"), voce.c.tipo.label("fonte_tipo"),
                                   statistica.c.codice)
                         .join(voce, voce.c.id == fonte_statistica.c.fonte_id)
                         .join(statistica, statistica.c.voce_id == fonte_statistica.c.statistica_id)
                         .order_by(fonte_statistica.c.fonte_id, fonte_statistica.c.vincolata.desc(),
                                   fonte_statistica.c.id)).mappings().all()
    gruppi: dict[tuple[int, bool], list] = {}
    for r in righe:
        gruppi.setdefault((r["fonte_id"], bool(r["vincolata"])), []).append(r)
    for (fonte_id, vincolata), gr in gruppi.items():
        fonte = gr[0]["fonte"]
        testi = ", ".join(f"{r['codice']} {_n(r['valore'])}" for r in gr)
        lungo = f"{fonte}: {testi}"[:NOME_MAX - 6].rstrip()
        nome, ora = _nome_libero(conn, [fonte[:NOME_MAX], lungo]), _ora()
        pid = conn.execute(voce.insert().values(
            tipo="abilita", sottotipo=PASSIVA, nome=nome, nome_norm=norm(nome),
            descrizione=DESCRIZIONE_BONUS.format(fonte=fonte), stato="definita", created_at=ora, updated_at=ora,
            version=1)).inserted_primary_key[0]
        conn.execute(abilita.insert().values(voce_id=pid, sottotipo=PASSIVA, mech=sa.null(), mech_versione=1))
        for r in gr:
            valori = dict(voce_id=pid, bersaglio_tipo="statistica", statistica_id=r["statistica_id"], tipo="somma",
                          valore=float(r["valore"]))
            if con_fonte:
                valori["fonte"] = "passiva"
            conn.execute(mod.insert().values(**valori))
        kid = conn.execute(concessione.insert().values(fonte_id=fonte_id, oggetto_id=pid, vincolata=vincolata,
                                                       parametri=sa.null())).inserted_primary_key[0]
        esito["passive"] += 1
        if vincolata:
            chi = _vincolati(conn, fonte_id, gr[0]["fonte_tipo"])
        else:
            valori_riga = {r["id"]: float(r["valore"]) for r in gr}
            chi = []
            for p, n, rid, v in doni:
                if rid in valori_riga:
                    col_id = ("pg_id", p) if p is not None else ("npc_id", n)
                    if col_id not in chi:
                        chi.append(col_id)
                    if float(v) == valori_riga[rid] and (col_id, rid) not in rappresentati:
                        rappresentati.add((col_id, rid))
        for col, i in chi:
            conn.execute(pa.insert().values({col: i, "abilita_id": pid, "grado": 1, "acquisita_at": ora,
                                             "concessione_id": kid if vincolata else None}))
            if not vincolata:
                conn.execute(cg.insert().values({col: i, "concessione_id": kid, "quante": 1, "ultima_at": ora}))
            esito["istanze"] += 1
    esito["doni_persi"] = len(doni) - len(rappresentati)
    return esito


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    crea_tabelle(conn)
    esito = converti(conn)
    for nome, fonti, n in esito["convertite"]:
        log.info("D113: l'abilità passiva «%s» era un bonus fisso a delle statistiche: ora sono %s righe delle "
                 "statistiche che dà %s.", nome, n, ", ".join(f"«{f}»" for f in fonti))
    for nome, chi in esito["tenute"]:
        log.warning("D113: «%s» resta nel catalogo, non più concessa: la indica ancora %s. Controlla.",
                    nome, ", ".join(chi))
    for nome, perche in esito["restano"]:  # le passive che non sono un bonus fisso non si nominano: sono abilità
        if perche not in (NON_RIGHE, NON_BONUS):
            log.info("D113: «%s» resta un'abilità passiva concessa: %s.", nome, perche)


def downgrade() -> None:
    conn = op.get_bind()
    tabelle = _tabelle(conn)
    if "fonte_statistica" in tabelle:
        esito = in_passive(conn, con_doni="dono_statistica" in tabelle)
        if esito["passive"]:
            log.warning("D113: %s liste di statistiche sono tornate abilità passive concesse dalle loro fonti "
                        "(%s istanze per chi le ha).", esito["passive"], esito["istanze"])
        if esito["doni_persi"]:
            log.warning("D113: %s bonus consegnati (doni di statistiche) non hanno una passiva che li rappresenti e si "
                        "perdono. Restano nella copia del database.", esito["doni_persi"])
    if "dono_statistica" in tabelle:
        op.drop_table("dono_statistica")
    if "fonte_statistica" in tabelle:
        op.drop_table("fonte_statistica")
