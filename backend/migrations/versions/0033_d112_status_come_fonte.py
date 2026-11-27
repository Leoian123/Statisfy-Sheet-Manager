"""D112, lo status come fonte: i modificatori e i comportamenti degli status diventano abilità passive concesse
(docs/migrazione/archivio/PIANO_D112.md §4, docs/migrazione/archivio/D112_C.md; D112, D82, D81).

Revisione 0033 (precedente: 0032, fondamenta di D112).
- **Trasforma** (solo dati):
  - *Modificatori.* Ogni status che porta righe di `modificatore` le cede a un'**abilità passiva** nuova, che
    concede in modo **vincolato** (vale finché lo status è addosso). Le righe restano le stesse, con il loro id:
    cambia solo a chi appartengono (`voce_id`) e la fonte scritta (`passiva`). I nomi sono **proposti** (D26), li
    rivede l'autore: «Corpo provato dalla morte» per lo status con il flag `malus_morte`, «Esperienza della
    rinascita» per quello con `bonus_morte`, «Tutto sul piatto» per lo status «All In» (il solo nome che questa
    revisione conosce, come la 0018 che lo ha creato); per ogni altro status «Effetto di ‹nome dello status›».
  - *Comportamenti.* Ogni flag di comportamento scritto su uno status (`COMPORTAMENTI`: «salta il turno», «assorbe
    danni»…) passa a un'abilità passiva che porta quel flag: **una per comportamento, non una per status**. Lo
    status la concede in modo vincolato e il flag si toglie dalla sua voce. La passiva di un comportamento è la più
    vecchia che porta già quel flag; se non c'è nasce con il nome proposto.
  - Dove il nome proposto è già di uno status o di un'abilità (o un loro altro nome), la passiva nasce con
    « (passiva)» in coda: «Furto di vita (passiva)».
  - Sugli status restano i flag che li descrivono: quando finiscono (`si_rompe_colpito`, `si_rompe_agisce`,
    `termina_con_scontro`, `persiste_alla_morte`, `rimosso_dal_riposo`, `avvisa_scadenza`), come si legge il valore
    (`valore_negativo`), `invisibilita`, `malus_morte`, `bonus_morte`.
- **Contrai**: `status.mech`. Era previsto per gli effetti propri dello status; è vuoto per tutti e con D112 uno
  status non ha effetti propri.
- **Non fa**: non crea le istanze delle abilità concesse per chi ha già uno status addosso. I numeri non ne hanno
  bisogno (il calcolo legge ciò che lo status concede dalla definizione); l'istanza nasce la prima volta che gli
  status o le fonti di quel personaggio cambiano.

Idempotente: rieseguita non crea doppioni (uno status senza righe proprie e senza flag di comportamento non si
tocca; una passiva che porta già il comportamento si riusa; una concessione che c'è già non si ripete).

Tornando indietro (`downgrade`) torna `status.mech`, vuota, e il programma di prima ritrova ciò che legge:
- **i comportamenti tornano flag degli status** che li concedevano in modo vincolato (un derivato li eredita come
  prima);
- **i modificatori tornano righe dello status**, con il loro id, quando la passiva che li porta è concessa
  (vincolata) da quello status soltanto: è il caso di ogni passiva creata qui.
Le abilità passive e le concessioni create qui **restano nel catalogo** (una voce non si cancella): quelle dei
modificatori vuote, quelle dei comportamenti con il loro flag, che il programma di prima non legge. **Si perde**: i
modificatori di una passiva che anche un'altra fonte concede restano su di lei (il programma di prima li conta come
passive conosciute, senza stack né intensità). Risalendo, la revisione ritrova passive e concessioni e non crea
doppioni. Prima di tornare indietro si fa la copia del database.

Regole (D5): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0033'
down_revision = '0032'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

PASSIVA = "passiva"
SUFFISSO = "passiva"
NOME_MAX = 120

# I comportamenti (app.catalogo.COMPORTAMENTI) con il nome proposto per la passiva che li porta (app.status.SEED_PASSIVE)
# e il testo di sempre del flag (app.catalogo.FLAGS), che diventa la descrizione. Contratto provato da un test.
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
# Le passive che prendono le righe dei tre status di partenza: {flag dello status: (nome, descrizione)} e, per
# «All In», il nome dello status (app.modificatori.SEED_PASSIVE_MORTE, app.titoli.SEED)
PASSIVE_PER_FLAG = {
    "malus_morte": ("Corpo provato dalla morte", "−10% a ogni statistica, per ogni stack dello status che la concede."),
    "bonus_morte": ("Esperienza della rinascita", "+50 al Bonus EXP."),
}
STATUS_ALL_IN = "All In"
PASSIVA_ALL_IN = ("Tutto sul piatto", "Il Bonus Fortuna si calcola come Fortuna / 1.")
EFFETTO_DI = "Effetto di {nome}"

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
                   sa.Column("mech", sa.JSON), sa.Column("mech_versione", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("parent_id", sa.Integer))
status_mech = sa.table("status", sa.column("voce_id", sa.Integer), sa.column("mech", sa.JSON))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                        sa.Column("fonte", sa.String))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer), sa.Column("vincolata", sa.Boolean),
                       sa.Column("parametri", sa.JSON))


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


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _con_fonte(conn, valore: str) -> dict:
    """`fonte` da scrivere su una riga di `modificatore`, solo se la colonna c'è: la revisione 0037 (D113 §2) la toglie,
    e un database già più avanti può rieseguire questa revisione (un test che la marca e risale)."""
    return {"fonte": valore} if "fonte" in {c["name"] for c in sa.inspect(conn).get_columns("modificatore")} else {}


# ---------------------------------------------------------------- le passive

def nome_libero(conn, proposto: str) -> str:
    """Il nome con cui nasce una passiva: quello proposto; se è già il nome (o un altro nome) di uno status o di
    un'abilità, «Nome (passiva)», poi «Nome (passiva 2)»… Come app.status.nome_passiva_libero."""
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
    """Lo status concede la passiva in modo vincolato. Una concessione che c'è già non si ripete e non si tocca."""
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


# ---------------------------------------------------------------- D82, D112: i modificatori degli status

def _passiva_da_riusare(conn, status_id: int, proposto: str) -> tuple[int, str] | None:
    """Risalendo dopo essere tornati indietro: la passiva che portava le righe di quello status prima che tornassero
    su di lui. La si riconosce così: è una passiva **vuota** (nessuna riga, nessun flag) che nessun'altra fonte
    concede, e che lo status concede già in modo vincolato; oppure, se tornando più indietro le concessioni degli
    status sono state tolte (revisione 0023), quella che porta il nome proposto. Così andare avanti e indietro non
    lascia doppioni."""
    def vuota_e_solo_sua(pid: int) -> bool:
        if conn.scalar(sa.select(sa.func.count()).select_from(modificatore).where(modificatore.c.voce_id == pid)):
            return False
        if conn.scalar(sa.select(sa.func.count()).select_from(voce_flag).where(voce_flag.c.voce_id == pid)):
            return False
        if conn.scalar(sa.select(abilita.c.mech).where(abilita.c.voce_id == pid)):  # ha una meccanica sua: non è vuota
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
    """Ogni status che porta righe di `modificatore` le cede a una passiva nuova, che concede in modo vincolato.
    Dopo, nessuno status ha più righe. Ritorna [(status, passiva, quante righe)]."""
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
            proposta = (EFFETTO_DI.format(nome=nomi[sid]), f"Ciò che «{nomi[sid]}» fa ai numeri di chi lo porta.")
        pid, nome = _passiva_da_riusare(conn, sid, proposta[0]) or _nuova_passiva(conn, *proposta)
        righe = conn.execute(sa.update(modificatore).where(modificatore.c.voce_id == sid)
                             .values(voce_id=pid, **_con_fonte(conn, "passiva"))).rowcount
        _concedi(conn, sid, pid)
        nate.append((nomi[sid], nome, righe))
    return nate


# ---------------------------------------------------------------- D112: i comportamenti degli status

def _passiva_del_comportamento(conn, flag: str) -> tuple[int, str, bool]:
    """La passiva che porta quel comportamento: la più vecchia che ha già il flag, altrimenti nasce adesso.
    Ritorna (id, nome, è nata adesso)."""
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
    """Ogni flag di comportamento scritto su uno status passa alla passiva di quel comportamento, che lo status
    concede in modo vincolato; il flag si toglie dallo status. Ritorna {nate: [(flag, passiva)], concessioni: n,
    flag: n}."""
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


def trasforma(conn) -> dict:
    """La parte sui dati, da sola: {modificatori: [(status, passiva, righe)], comportamenti: {nate, concessioni,
    flag}}. Rieseguita non trova più nulla da fare."""
    return {"modificatori": passive_dai_modificatori(conn), "comportamenti": passive_dai_comportamenti(conn)}


# ---------------------------------------------------------------- revisione

def upgrade() -> None:
    conn = op.get_bind()
    esito = trasforma(conn)
    for nome_status, nome_passiva, righe in esito["modificatori"]:
        log.info("D112: %s modificatori di «%s» (status) sono ora dell'abilità passiva «%s», che lo status concede "
                 "finché è addosso. Nome proposto: rivedilo.", righe, nome_status, nome_passiva)
    c = esito["comportamenti"]
    for flag, nome_passiva in c["nate"]:
        log.info("D112: il comportamento «%s» è ora dell'abilità passiva «%s». Nome proposto: rivedilo.",
                 flag, nome_passiva)
    if c["flag"]:
        log.info("D112: %s flag di comportamento tolti dagli status; %s concessioni vincolate status → abilità "
                 "passiva create.", c["flag"], c["concessioni"])
    if 'mech' in _colonne(conn, 'status'):
        pieni = sum(1 for m in conn.scalars(sa.select(status_mech.c.mech)) if m)
        if pieni:
            log.warning("D112: %s status avevano una meccanica propria (`status.mech`), che si perde: uno status non "
                        "ha effetti propri.", pieni)
        with op.batch_alter_table('status', schema=None, copy_from=_riflessa(conn, 'status'),
                                  recreate='always') as batch_op:
            batch_op.drop_column('mech')


def downgrade() -> None:
    conn = op.get_bind()
    if 'mech' not in _colonne(conn, 'status'):
        with op.batch_alter_table('status', schema=None, copy_from=_riflessa(conn, 'status'),
                                  recreate='always') as batch_op:
            batch_op.add_column(sa.Column('mech', sa.JSON(), nullable=True))
    # i comportamenti tornano flag degli status che li concedevano in modo vincolato: il programma di prima li legge lì
    righe = conn.execute(
        sa.select(concessione.c.fonte_id, voce_flag.c.flag)
        .select_from(concessione.join(status, status.c.voce_id == concessione.c.fonte_id)
                     .join(voce, voce.c.id == concessione.c.oggetto_id)
                     .join(voce_flag, voce_flag.c.voce_id == concessione.c.oggetto_id))
        .where(concessione.c.vincolata.is_(True), voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA,
               voce_flag.c.flag.in_(list(COMPORTAMENTI)))).all()
    tornati = 0
    for sid, flag in sorted(set(righe)):
        if conn.scalar(sa.select(voce_flag.c.voce_id).where(voce_flag.c.voce_id == sid, voce_flag.c.flag == flag)) is None:
            conn.execute(voce_flag.insert().values(voce_id=sid, flag=flag, valore=sa.null()))
            tornati += 1
    if tornati:
        log.warning("D112: %s comportamenti sono tornati flag degli status. Le abilità passive e le concessioni "
                    "restano nel catalogo.", tornati)
    # i modificatori tornano righe dello status, quando la passiva che li porta è concessa (vincolata) da quello
    # status soltanto: è il caso di ogni passiva creata da questa revisione. Passiva e concessione restano
    coppie = conn.execute(
        sa.select(concessione.c.fonte_id, concessione.c.oggetto_id)
        .select_from(concessione.join(status, status.c.voce_id == concessione.c.fonte_id)
                     .join(voce, voce.c.id == concessione.c.oggetto_id))
        .where(concessione.c.vincolata.is_(True), voce.c.tipo == "abilita", voce.c.sottotipo == PASSIVA)
        .order_by(concessione.c.id)).all()
    tornate = restate = 0
    for sid, pid in coppie:
        righe = conn.scalar(sa.select(sa.func.count()).select_from(modificatore).where(modificatore.c.voce_id == pid)) or 0
        if not righe:
            continue
        altre = conn.scalar(sa.select(sa.func.count()).select_from(concessione).where(
            concessione.c.oggetto_id == pid, concessione.c.fonte_id != sid)) or 0
        if altre:
            restate += righe
            continue
        conn.execute(sa.update(modificatore).where(modificatore.c.voce_id == pid).values(voce_id=sid, **_con_fonte(conn, "attiva")))
        tornate += righe
    if tornate:
        log.warning("D112: %s modificatori sono tornati righe degli status. Le abilità passive che li portavano "
                    "restano nel catalogo, vuote e concesse.", tornate)
    if restate:
        log.warning("D112: %s modificatori restano su abilità passive concesse anche da altre fonti: non tornano "
                    "sugli status. Il programma di prima li conta come passive conosciute, senza stack né intensità.",
                    restate)
