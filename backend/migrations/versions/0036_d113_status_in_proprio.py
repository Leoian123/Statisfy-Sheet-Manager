"""D113, lo status agisce in proprio: ciò che la revisione 0033 aveva spostato dagli status su abilità passive
concesse torna sugli status (docs/migrazione/archivio/PIANO_D113.md §4.1, docs/migrazione/archivio/D113_A.md; D113, D112, D119).

Revisione 0036 (precedente: 0035).
- **Espandi**: `voce` si ricostruisce con `AUTOINCREMENT`, così l'id di una voce cancellata qui non viene mai dato a
  un'altra (regola 2316). Il contatore parte dall'id più alto che c'era prima di cancellare.
- **Trasforma** (solo dati). Per ogni concessione K di uno status S verso un'abilità passiva P:
  - se K e P sono **come li ha lasciati la 0033** (vedi sotto) e P non è mai stata modificata:
    - *P porta un comportamento*: il flag torna su S, K si cancella;
    - *P porta i modificatori di S*: le righe di P tornano su S (stesso id, `voce_id` = S, `fonte` = `attiva`) se K
      è la sola concessione di P, e K si cancella; se P la concede anche un'altra fonte, nulla si tocca e il
      registro lo dice;
  - altrimenti nulla si tocca: S continua a concedere P, e il registro lo dice.
  Poi ogni P della 0033 mai modificata **si cancella** (voce, abilità, flag) solo se nessuna fonte la concede più e
  nessuna riga di nessuna tabella la indica (foreign key verso `voce.id` e `abilita.voce_id` elencate con
  l'ispettore di SQLAlchemy, e i testi JSON che scrivono `voce:<id>` o `"abilita_id": <id>`). Nel dubbio si tiene.
- **Che cosa riconosce come «della 0033»** (dalla forma, mai dal solo nome):
  - *passiva di un comportamento*: un solo flag, ed è un comportamento; il nome che la 0033 dà a quel flag (anche
    con « (passiva)» o « (passiva N)» in coda); la descrizione che la 0033 scrive (il testo del flag con il punto);
  - *passiva dei modificatori*: «Corpo provato dalla morte», «Esperienza della rinascita», «Tutto sul piatto»
    oppure «Effetto di ‹nome dello status che la concede›» (con il suffisso eventuale), con la descrizione che la
    0033 scrive per quel nome; nessun flag;
  - in tutti e due i casi: nessun altro nome, meccanica vuota, nessuna condizione d'uso, nessuna riga di
    `modificatore` per la passiva di un comportamento;
  - *mai modificata*: `voce.version` = 1, `created_at` = `updated_at`, `stato` = `definita`;
  - *concessione della 0033*: dalla S allo P, vincolata, senza parametri, rarità o limite di consegne, e nessuna
    riga la indica (istanze, consegne, insight).

Idempotente: rieseguita non trova più nulla da fare (le concessioni che restano si annotano di nuovo nel registro).

Tornando indietro (`downgrade`) si riesegue la trasformazione della 0033 (codice copiato qui, D5): comportamenti e
modificatori degli status ripassano su abilità passive concesse in modo vincolato, che nascono con id nuovi. `voce`
resta con `AUTOINCREMENT`.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0036'
down_revision = '0035'  # all'unione resta '0035': il pacchetto A è il primo della catena 0036 → 0037 → 0038
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PASSIVA = "passiva"
SUFFISSO = "passiva"
NOME_MAX = 120

# Ciò che la 0033 ha scritto, copiato com'era (D5: nessun import da altre revisioni). {comportamento: (nome della
# passiva, testo del flag)}: la descrizione è il testo con il punto finale.
COMPORTAMENTI = {
    "salta_turno": ("Turno saltato", "Salta il turno"),
    "immobilizzato": ("Movimento bloccato", "Non può muoversi né schivare"),
    "silenzio": ("Voce spezzata", "Non può lanciare incantesimi o miracoli"),
    "disarmo": ("Mani vuote", "Non può attaccare con le armi"),
    "provocazione": ("Bersaglio obbligato", "Deve bersagliare chi lo ha provocato"),
    "charme": ("Volontà piegata", "Attacca i propri alleati"),
    "confuso": ("Bersagli a caso", "Sceglie bersagli a caso"),
    "non_bersagliabile": ("Non bersagliabile", "Non può essere scelto come bersaglio"),
    "invulnerabile": ("Nessun danno", "Non subisce danni"),
    "marchio": ("Danni subiti aumentati", "Subisce +valore% danni"),
    "vulnerabilita": ("Debolezza a un tipo di danno", "Subisce +valore% danni del tipo indicato"),
    "resistenza": ("Resistenza a un tipo di danno", "Subisce −valore% danni del tipo indicato"),
    "anti_cura": ("Cure ridotte", "Cure ricevute −valore%"),
    "danno_bonus": ("Danni inflitti modificati", "Infligge +valore% danni"),
    "furto_vita": ("Furto di vita", "Si cura del valore% del danno inflitto"),
    "riflesso": ("Danno riflesso", "Restituisce il valore% del danno subito"),
    "scudo": ("Assorbimento dei danni", "Assorbe danni fino a valore"),
    "salvavita": ("Ultimo respiro", "Resta a 1 HP invece di morire (una volta)"),
    "legame": ("Danno condiviso", "Il valore% del danno subito passa a chi ha creato il legame"),
    "azioni_extra": ("Azione principale in più", "+valore azioni principali per turno"),
    "reazioni_extra": ("Reazione in più", "+valore reazioni per turno"),
    "lanci_doppi": ("Due incantesimi con un'azione", "Può lanciare due incantesimi con una sola azione"),
    "stat_mod": ("Statistica modificata", "Statistica modificata di valore%"),
    "non_ostile": ("Non attacca per primo", "Non attacca per primo"),
    "rivelato": ("Sempre visibile", "Non può diventare invisibile"),
    "tick_danno": ("Danno a ogni turno", "Subisce valore danni (× stack) a inizio turno"),
    "tick_cura": ("Cura a ogni turno", "Recupera valore HP (× stack) a inizio turno"),
}
PASSIVE_PER_FLAG = {
    "malus_morte": ("Corpo provato dalla morte", "−10% a ogni statistica, per ogni stack dello status che la concede."),
    "bonus_morte": ("Esperienza della rinascita", "+50 al Bonus EXP."),
}
STATUS_ALL_IN = "All In"
PASSIVA_ALL_IN = ("Tutto sul piatto", "Il Bonus Fortuna si calcola come Fortuna / 1.")
EFFETTO_DI = "Effetto di {nome}"
EFFETTO_DESCRIZIONE = "Ciò che «{nome}» fa ai numeri di chi lo porta."
# le passive dei modificatori con un nome fisso: {nome: descrizione}
PASSIVE_FISSE = {n: d for n, d in [*PASSIVE_PER_FLAG.values(), PASSIVA_ALL_IN]}
# un testo JSON che indica una voce: `voce:<id>` (le meccaniche) o `"abilita_id": <id>`
RIF_JSON = re.compile(r'voce:(\d+)|"abilita_id"\s*:\s*(\d+)')

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("creata_da", sa.Integer),
                sa.Column("x_ciclo", sa.Integer), sa.Column("created_at", sa.String), sa.Column("updated_at", sa.String),
                sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo", sa.String), sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer),
                   sa.Column("vale_usando_id", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                        sa.Column("fonte", sa.String))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer), sa.Column("vincolata", sa.Boolean),
                       sa.Column("parametri", sa.JSON), sa.Column("rarita", sa.String),
                       sa.Column("limite_consegne", sa.Integer))
sqlite_master = sa.table("sqlite_master", sa.column("type", sa.String), sa.column("name", sa.String),
                         sa.column("sql", sa.String))
sqlite_sequence = sa.table("sqlite_sequence", sa.column("name", sa.String), sa.column("seq", sa.Integer))


def _con_fonte(conn, valore: str) -> dict:
    """`fonte` da scrivere su una riga di `modificatore`, solo se la colonna c'è: la revisione 0037 (D113 §2) la toglie,
    e un database già più avanti può rieseguire questa revisione (un test che la marca e risale)."""
    return {"fonte": valore} if "fonte" in {c["name"] for c in sa.inspect(conn).get_columns("modificatore")} else {}

def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _riflessa(conn, nome: str, **kw) -> sa.Table:
    """La tabella com'è adesso (colonne, vincoli, foreign key, indici): la ricrea il batch, con ciò che cambia."""
    return sa.Table(nome, sa.MetaData(), autoload_with=conn, **kw)


def _conta(conn, q) -> int:
    return conn.scalar(sa.select(sa.func.count()).select_from(q.subquery())) or 0


# ---------------------------------------------------------------- `voce` con AUTOINCREMENT

def ha_autoincrement(conn, tabella: str = "voce") -> bool:
    """La tabella è stata creata con AUTOINCREMENT? (SQLite lo scrive nel suo schema.) Fuori da SQLite: sì."""
    if conn.dialect.name != "sqlite":
        return True
    sql = conn.scalar(sa.select(sqlite_master.c.sql).where(sqlite_master.c.type == "table",
                                                          sqlite_master.c.name == tabella))
    return "AUTOINCREMENT" in str(sql or "").upper()


def _ripristina_ultimo_id(conn, tabella: str, ultimo: int | None) -> None:
    """Il contatore degli id della tabella non scende sotto `ultimo`: un id già dato non si riusa mai."""
    if ultimo is None or conn.dialect.name != "sqlite" or not sa.inspect(conn).has_table("sqlite_sequence"):
        return
    ora = conn.scalar(sa.select(sqlite_sequence.c.seq).where(sqlite_sequence.c.name == tabella))
    if ora is None:
        conn.execute(sa.insert(sqlite_sequence).values(name=tabella, seq=ultimo))
    elif ora < ultimo:
        conn.execute(sa.update(sqlite_sequence).where(sqlite_sequence.c.name == tabella).values(seq=ultimo))


def assicura_autoincrement(conn) -> bool:
    """`voce` con AUTOINCREMENT, e il contatore all'id più alto che c'è adesso. Ritorna vero se l'ha ricostruita."""
    ultimo = conn.scalar(sa.select(sa.func.max(voce.c.id)))
    rifatta = False
    if not ha_autoincrement(conn):
        with op.batch_alter_table('voce', schema=None, copy_from=_riflessa(conn, 'voce', sqlite_autoincrement=True),
                                  recreate='always'):
            pass
        rifatta = True
    _ripristina_ultimo_id(conn, 'voce', ultimo)
    return rifatta


# ---------------------------------------------------------------- che cosa è «della 0033»

def _con_suffisso(nome: str, base: str) -> bool:
    """`nome` è `base`, oppure `base (passiva)` / `base (passiva N)`, come li scrive la 0033."""
    b, n = norm(str(base)[:NOME_MAX - 14]), norm(nome)
    return n == b or re.fullmatch(re.escape(b) + r" \(" + SUFFISSO + r"(?: \d+)?\)", n) is not None


def _passive(conn) -> dict[int, dict]:
    """{id: ciò che serve a riconoscere la forma} di ogni abilità passiva del catalogo."""
    out = {}
    for r in conn.execute(sa.select(voce.c.id, voce.c.nome, voce.c.descrizione, voce.c.stato, voce.c.version,
                                    voce.c.created_at, voce.c.updated_at, abilita.c.mech, abilita.c.vale_usando_id)
                          .join(abilita, abilita.c.voce_id == voce.c.id)
                          .where(voce.c.tipo == "abilita", abilita.c.sottotipo == PASSIVA)):
        out[r.id] = {"id": r.id, "nome": r.nome, "descrizione": r.descrizione, "mech": r.mech,
                     "vale_usando_id": r.vale_usando_id,
                     "intatta": r.version == 1 and r.created_at == r.updated_at and r.stato == "definita",
                     "flags": [], "alias": 0, "righe": 0}
    if not out:
        return out
    for vid, flag in conn.execute(sa.select(voce_flag.c.voce_id, voce_flag.c.flag).where(voce_flag.c.voce_id.in_(list(out)))):
        out[vid]["flags"].append(flag)
    for vid, n in conn.execute(sa.select(voce_alias.c.voce_id, sa.func.count()).where(voce_alias.c.voce_id.in_(list(out)))
                               .group_by(voce_alias.c.voce_id)):
        out[vid]["alias"] = n
    for vid, n in conn.execute(sa.select(modificatore.c.voce_id, sa.func.count())
                               .where(modificatore.c.voce_id.in_(list(out))).group_by(modificatore.c.voce_id)):
        out[vid]["righe"] = n
    return out


def forma_0033(p: dict, nome_status: str) -> str | None:
    """`comportamento` o `modificatori` se la passiva `p` ha la forma che la 0033 dà a ciò che toglie allo status
    `nome_status`; None altrimenti. Non guarda se è stata modificata dopo (`intatta`)."""
    if p["alias"] or p["mech"] or p["vale_usando_id"] is not None:
        return None
    if len(p["flags"]) == 1 and p["flags"][0] in COMPORTAMENTI and not p["righe"]:
        nome, testo = COMPORTAMENTI[p["flags"][0]]
        if _con_suffisso(p["nome"], nome) and p["descrizione"] == f"{testo}.":
            return "comportamento"
        return None
    if p["flags"]:
        return None
    for nome, descrizione in PASSIVE_FISSE.items():
        if _con_suffisso(p["nome"], nome) and p["descrizione"] == descrizione:
            return "modificatori"
    if (_con_suffisso(p["nome"], EFFETTO_DI.format(nome=nome_status))
            and p["descrizione"] == EFFETTO_DESCRIZIONE.format(nome=nome_status)):
        return "modificatori"
    return None


def _riferimenti(conn, tabella_puntata: str, colonna_puntata: str, *, tranne: set[tuple[str, str]] = frozenset()) -> list[tuple[str, str]]:
    """[(tabella, colonna)] delle foreign key che puntano a `tabella_puntata.colonna_puntata`, lette dall'ispettore
    (una foreign key su più colonne conta per la colonna che punta a quella indicata)."""
    isp = sa.inspect(conn)
    out = []
    for t in isp.get_table_names():
        for fk in isp.get_foreign_keys(t):
            if fk["referred_table"] != tabella_puntata:
                continue
            for col, puntata in zip(fk["constrained_columns"], fk["referred_columns"]):
                if puntata == colonna_puntata and (t, col) not in tranne and (t, col) not in out:
                    out.append((t, col))
    return out


def _indicate_nei_testi(conn) -> set[int]:
    """Gli id scritti nei testi del database come `voce:<id>` o `"abilita_id": <id>` (meccaniche, stati di scontro,
    contenuti di richieste…). Una passiva indicata così non si cancella."""
    isp = sa.inspect(conn)
    out: set[int] = set()
    for t in isp.get_table_names():
        if t.startswith("sqlite_") or t == "alembic_version":
            continue
        for c in isp.get_columns(t):
            tipo = str(c["type"]).upper()
            if not any(x in tipo for x in ("JSON", "TEXT", "CHAR", "CLOB")):
                continue
            col = sa.column(c["name"])
            tab = sa.table(t, col)
            for (v,) in conn.execute(sa.select(col).select_from(tab).where(
                    sa.or_(sa.cast(col, sa.String).like("%voce:%"), sa.cast(col, sa.String).like("%abilita_id%")))):
                for a, b in RIF_JSON.findall(str(v)):
                    out.add(int(a or b))
    return out


def _indicata(conn, pid: int, rif_voce, rif_abilita, nei_testi: set[int]) -> str | None:
    """Perché la passiva `pid` non si può cancellare: la prima riga che la indica; None se nessuna."""
    for t, col in [*rif_voce, *rif_abilita]:
        tab = sa.table(t, sa.column(col))
        if conn.scalar(sa.select(sa.func.count()).select_from(tab).where(tab.c[col] == pid)):
            return f"{t}.{col}"
    if pid in nei_testi:
        return "un testo che la indica (voce:<id> o abilita_id)"
    return None


# ---------------------------------------------------------------- la trasformazione

def trasforma(conn) -> dict:
    """La parte sui dati, da sola. Ritorna {flag: [(status, flag)], righe: [(status, passiva, n)], concessioni: n,
    passive: [nome], tenute: [testo], restano: [testo]}: `tenute` = concessioni lasciate come sono, `restano` =
    passive della 0033 che non si cancellano. Rieseguita, le prime quattro sono vuote."""
    esito = {"flag": [], "righe": [], "concessioni": 0, "passive": [], "tenute": [], "restano": []}
    stati = dict(conn.execute(sa.select(voce.c.id, voce.c.nome).join(status, status.c.voce_id == voce.c.id)).all())
    if not stati:
        return esito
    passive = _passive(conn)
    candidate = conn.execute(
        sa.select(concessione).where(concessione.c.fonte_id.in_(list(stati)),
                                     concessione.c.oggetto_id.in_(list(passive) or [-1]))
        .order_by(concessione.c.id)).all()
    if not candidate:
        return esito
    rif_conc = _riferimenti(conn, "concessione", "id")
    della_0033: set[int] = set()
    for k in candidate:
        s_id, p = k.fonte_id, passive[k.oggetto_id]
        forma = forma_0033(p, stati[s_id])
        k_0033 = (bool(k.vincolata) and not k.parametri and k.rarita is None and k.limite_consegne is None
                  and not any(conn.scalar(sa.select(sa.func.count()).select_from(sa.table(t, sa.column(c)))
                                          .where(sa.column(c) == k.id)) for t, c in rif_conc))
        if forma is None or not p["intatta"] or not k_0033:
            esito["tenute"].append(f"«{stati[s_id]}» continua a concedere «{p['nome']}»: non è come l'ha lasciata la "
                                   "revisione 0033 (modificata dopo, o nata altrove), controlla")
            continue
        della_0033.add(p["id"])
        if forma == "comportamento":
            flag = p["flags"][0]
            if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == s_id,
                                                                voce_flag.c.flag == flag)) is None:
                conn.execute(voce_flag.insert().values(voce_id=s_id, flag=flag, valore=sa.null()))
                esito["flag"].append((stati[s_id], flag))
        else:
            altre = conn.scalar(sa.select(sa.func.count()).select_from(concessione).where(
                concessione.c.oggetto_id == p["id"], concessione.c.id != k.id)) or 0
            if altre:
                esito["tenute"].append(f"«{stati[s_id]}» continua a concedere «{p['nome']}»: la concede anche "
                                       "un'altra fonte, e i suoi modificatori restano suoi; controlla")
                continue
            n = conn.execute(sa.update(modificatore).where(modificatore.c.voce_id == p["id"])
                             .values(voce_id=s_id, **_con_fonte(conn, "attiva"))).rowcount
            p["righe"] = 0
            esito["righe"].append((stati[s_id], p["nome"], n))
        conn.execute(concessione.delete().where(concessione.c.id == k.id))
        esito["concessioni"] += 1
    if not della_0033:
        return esito
    # poi, passiva per passiva: si cancella solo se nessuno la concede più e nessuna riga la indica
    rif_voce = _riferimenti(conn, "voce", "id", tranne={("voce_flag", "voce_id"), ("abilita", "voce_id")})
    rif_abilita = _riferimenti(conn, "abilita", "voce_id")
    nei_testi = _indicate_nei_testi(conn)
    for pid in sorted(della_0033):
        p = passive[pid]
        concessa = conn.scalar(sa.select(sa.func.count()).select_from(concessione).where(concessione.c.oggetto_id == pid))
        perche = "la concede ancora una fonte" if concessa else _indicata(conn, pid, rif_voce, rif_abilita, nei_testi)
        if perche:
            esito["restano"].append(f"«{p['nome']}» resta nel catalogo: {perche}")
            continue
        conn.execute(voce_flag.delete().where(voce_flag.c.voce_id == pid))
        conn.execute(abilita.delete().where(abilita.c.voce_id == pid))
        conn.execute(voce.delete().where(voce.c.id == pid))
        esito["passive"].append(p["nome"])
    return esito


# ---------------------------------------------------------------- tornando indietro: la 0033, copiata (D5)

def nome_libero(conn, proposto: str) -> str:
    """Il nome con cui nasce una passiva: quello proposto; se è già il nome (o un altro nome) di uno status o di
    un'abilità, «Nome (passiva)», poi «Nome (passiva 2)»… Come la revisione 0033."""
    tipi = voce.c.tipo.in_(("status", "abilita"))

    def preso(n: str) -> bool:
        k = norm(n)
        if conn.scalar(sa.select(voce.c.id).where(tipi, voce.c.nome_norm == k).limit(1)) is not None:
            return True
        return conn.scalar(sa.select(voce_alias.c.id).join(voce, voce.c.id == voce_alias.c.voce_id)
                           .where(tipi, voce_alias.c.testo_norm == k).limit(1)) is not None
    base = str(proposto)[:NOME_MAX - 14]
    candidato, i = base, 1
    while preso(candidato):
        candidato = f"{base} ({SUFFISSO})" if i == 1 else f"{base} ({SUFFISSO} {i})"
        i += 1
    return candidato


def _nuova_passiva(conn, proposto: str, descrizione: str) -> tuple[int, str]:
    nome, ora = nome_libero(conn, proposto), _ora()
    pid = conn.execute(voce.insert().values(
        tipo="abilita", sottotipo=PASSIVA, nome=nome, nome_norm=norm(nome), descrizione=descrizione, stato="definita",
        created_at=ora, updated_at=ora, version=1)).inserted_primary_key[0]
    conn.execute(abilita.insert().values(voce_id=pid, sottotipo=PASSIVA, mech=sa.null(), mech_versione=1))
    return pid, nome


def _concedi(conn, status_id: int, passiva_id: int) -> bool:
    gia = conn.scalar(sa.select(concessione.c.id).where(concessione.c.fonte_id == status_id,
                                                         concessione.c.oggetto_id == passiva_id).limit(1))
    if gia is not None:
        return False
    conn.execute(concessione.insert().values(fonte_id=status_id, oggetto_id=passiva_id, vincolata=True,
                                             parametri=sa.null()))
    return True


def _status_con_nome(conn) -> dict[int, str]:
    return dict(conn.execute(sa.select(voce.c.id, voce.c.nome).join(status, status.c.voce_id == voce.c.id)
                             .order_by(voce.c.id)).all())


def _passiva_da_riusare(conn, status_id: int, proposto: str) -> tuple[int, str] | None:
    def vuota_e_solo_sua(pid: int) -> bool:
        if conn.scalar(sa.select(sa.func.count()).select_from(modificatore).where(modificatore.c.voce_id == pid)):
            return False
        if conn.scalar(sa.select(sa.func.count()).select_from(voce_flag).where(voce_flag.c.voce_id == pid)):
            return False
        if conn.scalar(sa.select(abilita.c.mech).where(abilita.c.voce_id == pid)):
            return False
        return not conn.scalar(sa.select(sa.func.count()).select_from(concessione).where(
            concessione.c.oggetto_id == pid, concessione.c.fonte_id != status_id))
    concesse = conn.scalars(
        sa.select(concessione.c.oggetto_id).select_from(concessione.join(voce, voce.c.id == concessione.c.oggetto_id))
        .where(concessione.c.fonte_id == status_id, concessione.c.vincolata.is_(True), voce.c.tipo == "abilita",
               voce.c.sottotipo == PASSIVA).order_by(concessione.c.id)).all()
    per_nome = conn.scalars(sa.select(voce.c.id).where(voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA,
                                                       voce.c.nome_norm == norm(proposto))).all()
    for pid in [*concesse, *per_nome]:
        if vuota_e_solo_sua(pid):
            return pid, conn.scalar(sa.select(voce.c.nome).where(voce.c.id == pid))
    return None


def passive_dai_modificatori(conn) -> list[tuple[str, str, int]]:
    nomi = _status_con_nome(conn)
    con_righe = [sid for sid in nomi if conn.scalar(
        sa.select(sa.func.count()).select_from(modificatore).where(modificatore.c.voce_id == sid))]
    nate = []
    for sid in con_righe:
        flags = set(conn.scalars(sa.select(voce_flag.c.flag).where(voce_flag.c.voce_id == sid)))
        proposta = next((PASSIVE_PER_FLAG[f] for f in PASSIVE_PER_FLAG if f in flags), None)
        if proposta is None and norm(nomi[sid]) == norm(STATUS_ALL_IN):
            proposta = PASSIVA_ALL_IN
        if proposta is None:
            proposta = (EFFETTO_DI.format(nome=nomi[sid]), EFFETTO_DESCRIZIONE.format(nome=nomi[sid]))
        pid, nome = _passiva_da_riusare(conn, sid, proposta[0]) or _nuova_passiva(conn, *proposta)
        righe = conn.execute(sa.update(modificatore).where(modificatore.c.voce_id == sid)
                             .values(voce_id=pid, **_con_fonte(conn, "passiva"))).rowcount
        _concedi(conn, sid, pid)
        nate.append((nomi[sid], nome, righe))
    return nate


def _passiva_del_comportamento(conn, flag: str) -> tuple[int, str, bool]:
    riga = conn.execute(sa.select(voce.c.id, voce.c.nome).join(voce_flag, voce_flag.c.voce_id == voce.c.id)
                        .where(voce_flag.c.flag == flag, voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA)
                        .order_by(voce.c.id).limit(1)).first()
    if riga is not None:
        return riga[0], riga[1], False
    proposto, testo = COMPORTAMENTI[flag]
    pid, nome = _nuova_passiva(conn, proposto, f"{testo}.")
    conn.execute(voce_flag.insert().values(voce_id=pid, flag=flag, valore=sa.null()))
    return pid, nome, True


def passive_dai_comportamenti(conn) -> dict:
    ordine = {f: i for i, f in enumerate(COMPORTAMENTI)}
    righe = conn.execute(sa.select(voce_flag.c.voce_id, voce_flag.c.flag)
                         .join(status, status.c.voce_id == voce_flag.c.voce_id)
                         .where(voce_flag.c.flag.in_(list(COMPORTAMENTI)))).all()
    righe = sorted(righe, key=lambda r: (r[0], ordine[r[1]]))
    esito = {"nate": [], "concessioni": 0, "flag": 0}
    passive: dict[str, int] = {}
    for sid, flag in righe:
        if flag not in passive:
            pid, nome, nata = _passiva_del_comportamento(conn, flag)
            passive[flag] = pid
            if nata:
                esito["nate"].append((flag, nome))
        esito["concessioni"] += _concedi(conn, sid, passive[flag])
        conn.execute(voce_flag.delete().where(voce_flag.c.voce_id == sid, voce_flag.c.flag == flag))
        esito["flag"] += 1
    return esito


def come_la_0033(conn) -> dict:
    """La trasformazione della 0033, rieseguita: {modificatori: [(status, passiva, righe)], comportamenti: {nate,
    concessioni, flag}}."""
    return {"modificatori": passive_dai_modificatori(conn), "comportamenti": passive_dai_comportamenti(conn)}


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    if assicura_autoincrement(conn):
        log.info("D113: `voce` ricostruita con AUTOINCREMENT: l'id di una voce cancellata non si riusa.")
    esito = trasforma(conn)
    for nome_status, flag in esito["flag"]:
        log.info("D113: il comportamento «%s» è tornato sullo status «%s».", flag, nome_status)
    for nome_status, nome_passiva, n in esito["righe"]:
        log.info("D113: %s modificatori dell'abilità passiva «%s» sono tornati sullo status «%s».", n, nome_passiva,
                 nome_status)
    if esito["concessioni"]:
        log.info("D113: %s concessioni status → abilità passiva della revisione 0033 tolte.", esito["concessioni"])
    if esito["passive"]:
        log.info("D113: %s abilità passive della revisione 0033 cancellate: %s.", len(esito["passive"]),
                 ", ".join(esito["passive"]))
    for testo in esito["tenute"]:
        log.warning("D113: %s.", testo)
    for testo in esito["restano"]:
        log.warning("D113: %s.", testo)


def downgrade() -> None:
    conn = op.get_bind()
    esito = come_la_0033(conn)
    n_mod = sum(r for _, _, r in esito["modificatori"])
    c = esito["comportamenti"]
    if n_mod or c["flag"]:
        log.warning("D113 (indietro): %s modificatori e %s comportamenti degli status ripassano su abilità passive "
                    "concesse, come dopo la revisione 0033 (%s passive nuove). `voce` resta con AUTOINCREMENT.",
                    n_mod, c["flag"], len(c["nate"]) + len(esito["modificatori"]))
