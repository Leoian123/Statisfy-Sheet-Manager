"""D113 §4–§6: «Re dei Giochi» sul contributo della Fortuna, «All In» → «Sfortuna», «alla scadenza applica»
(docs/migrazione/PIANO_D113.md §7.5, §8.1; docs/migrazione/D113_D.md).

Revisione 0039 (precedente: 0038).
- **Espandi**: due colonne su `status`, «alla scadenza applica» (D113 §6): `alla_scadenza_status_id` (FK a
  `status.voce_id`) e `alla_scadenza_secondi`. CHECK: tutte e due vuote, oppure tutte e due piene con i secondi da 1
  in su (`ck_status_alla_scadenza`); lo status indicato non è lo status stesso (`ck_status_alla_scadenza_altro`).
- **Trasforma** (solo dati, §7.5). Le voci si trovano **per struttura, mai per nome**:
  - la Fortuna F = la statistica con il flag `fortuna`. Un DB che non ne ha nessuna (appena creato: le statistiche
    emergenti nascono con le schede) ma ha le righe di prima di R o di A la riceve come la fa nascere il seed
    (codice «LCK», nome «Fortuna», flag `fortuna`, `crea_fortuna`); tornando indietro resta;
  - la passiva R = l'abilità passiva con la riga `derivata bonusFortuna, parametro divisore, imposta 50`, concessa
    in modo vincolato da una fonte; quella fonte è il titolo T;
  - lo status A = lo status con la riga `derivata bonusFortuna, parametro divisore, imposta 1`; se ce n'è più di uno,
    quello che applica l'attiva concessa da T;
  - l'attiva = l'abilità attiva che T concede e la cui meccanica applica A (`voce:<id>`).
  Che cosa fa:
  - T: una riga in `fonte_statistica`, F +10, vincolata (descrizione invariata);
  - R: la riga diventa `contributo` F, `fattore`, `imposta 2` (stesso id);
  - l'attiva: meccanica invariata (ricarica di un giorno, A per 10 turni = 60 secondi); se non è più così il
    registro lo dice e non si tocca: l'ha cambiata il Master;
  - A: la riga diventa `contributo` F, `divisore`, `imposta 1` (stesso id) e nasce la riga `fattore`, `imposta 1`;
    via il flag `avvisa_scadenza`; alla scadenza applica S per 86400 secondi;
  - S, lo status nuovo «Sfortuna»: negativo, stack massimi 1, durata suggerita 86400, **non dissolvibile**, con le
    righe `contributo` F `divisore imposta 1` e `fattore imposta −1`. Uno status che ha già quelle due righe (e
    nessun'altra) si riusa.
  Le descrizioni di R, dell'attiva e di A si cambiano solo se sono ancora il testo del seed di prima.
  Un pezzo che manca o che c'è più di una volta non si tocca, e il registro lo dice; ciò che dipende da lui
  (T dipende da R, l'attiva da T e da A, S da A) nemmeno. Righe `bonusFortuna/divisore` con altri valori non si
  toccano (registro).

Idempotente: le colonne si aggiungono se mancano; rieseguita, la trasformazione non trova più le righe di prima.

Tornando indietro (`downgrade`) i dati tornano come li scriveva il seed di prima (trovati per struttura, nella
forma nuova): R e A riprendono la riga `bonusFortuna/divisore` (50 e 1), A il flag `avvisa_scadenza`; la riga
`fattore` di A e la riga F +10 di T si tolgono; le descrizioni tornano quelle di prima se sono ancora quelle nuove.
S si cancella se nessuna riga di nessuna tabella la indica (foreign key lette con l'ispettore, testi che scrivono
`voce:<id>`), altrimenti resta, e il registro lo dice. Poi le due colonne spariscono: **si perde** ogni «alla
scadenza applica» scritto dal Master (il registro dice quanti).

Regole (D5, D23): le tabelle si definiscono qui, mai importando i modelli dell'app; nessun SQL testuale.
"""
import json
import logging
import re
import unicodedata
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa


revision = '0039'
down_revision = '0038'
branch_labels = None
depends_on = None

log = logging.getLogger("alembic.runtime.migration")

FLAG_FORTUNA = "fortuna"
FLAG_AVVISO = "avvisa_scadenza"
DERIVATA, PARAMETRO = "bonusFortuna", "divisore"
CONTRIBUTO = "contributo"
DIVISORE_R, DIVISORE_A = 50.0, 1.0
FATTORE_R = 2.0
FORTUNA_TITOLO = 10.0
SECONDI_SFORTUNA = 86400
RICARICA_ALL_IN = {"valore": 1, "unita": "giorni"}  # D73: un giorno (24 ore)
TURNI_ALL_IN = 10                                    # 10 turni × 6 secondi = 60 secondi
SEED_FORTUNA = ("LCK", "Fortuna")                    # come app.titoli.SEED_FORTUNA

# Le descrizioni del seed di prima (revisione 0018, app.titoli.SEED fino alla 0038) e quelle nuove (§7.5)
PRIMA = {
    "passiva": "Il Bonus Fortuna si calcola come Fortuna / 50 invece di Fortuna / 100.",
    "attiva": "Per 10 turni il Bonus Fortuna si calcola come Fortuna / 1. Sostituisce il divisore della passiva.",
    "status": "Il Bonus Fortuna si calcola come Fortuna / 1. Quando finisce, il Master decide la conseguenza.",
}
DOPO = {
    "passiva": "Il contributo della Fortuna vale il doppio, in ogni formula che la legge.",
    "attiva": "Per 60 secondi il contributo della Fortuna è integrale: il valore pieno, senza divisore. Ricarica: 24 ore.",
    "status": "Il contributo della Fortuna è integrale. Alla scadenza arriva la Sfortuna.",
}
SFORTUNA = {"nome": "Sfortuna", "polarita": "cattivo", "stack_max": 1, "durata_suggerita_s": SECONDI_SFORTUNA,
            "dispellabile": False,
            "descrizione": "Il contributo della Fortuna è il valore pieno con il segno invertito: si restituisce il "
                           "prestito di All In.",
            # (parametro, valore) delle righe `contributo` sulla Fortuna, tutte `imposta`
            "righe": (("divisore", 1.0), ("fattore", -1.0))}
RIGHE_A = (("divisore", 1.0), ("fattore", 1.0))
RIF_VOCE = re.compile(r"voce:(\d+)")

md = sa.MetaData()
voce = sa.Table("voce", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("tipo", sa.String),
                sa.Column("sottotipo", sa.String), sa.Column("nome", sa.String), sa.Column("nome_norm", sa.String),
                sa.Column("descrizione", sa.Text), sa.Column("stato", sa.String), sa.Column("created_at", sa.String),
                sa.Column("updated_at", sa.String), sa.Column("version", sa.Integer))
voce_alias = sa.Table("voce_alias", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("voce_id", sa.Integer),
                      sa.Column("testo_norm", sa.String))
voce_flag = sa.Table("voce_flag", md, sa.Column("voce_id", sa.Integer, primary_key=True),
                     sa.Column("flag", sa.String, primary_key=True), sa.Column("valore", sa.JSON))
statistica = sa.Table("statistica", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("codice", sa.String),
                      sa.Column("di_sistema", sa.Boolean))
abilita = sa.Table("abilita", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("sottotipo", sa.String),
                   sa.Column("mech", sa.JSON))
concessione = sa.Table("concessione", md, sa.Column("id", sa.Integer, primary_key=True), sa.Column("fonte_id", sa.Integer),
                       sa.Column("oggetto_id", sa.Integer), sa.Column("vincolata", sa.Boolean))
modificatore = sa.Table("modificatore", md, sa.Column("id", sa.Integer, primary_key=True),
                        sa.Column("voce_id", sa.Integer), sa.Column("bersaglio_tipo", sa.String),
                        sa.Column("abilita_id", sa.Integer), sa.Column("statistica_id", sa.Integer),
                        sa.Column("risorsa_id", sa.Integer), sa.Column("derivata", sa.String),
                        sa.Column("parametro", sa.String), sa.Column("tipo", sa.String), sa.Column("valore", sa.Float),
                        sa.Column("status_id", sa.Integer))
fonte_statistica = sa.Table("fonte_statistica", md, sa.Column("id", sa.Integer, primary_key=True),
                            sa.Column("fonte_id", sa.Integer), sa.Column("statistica_id", sa.Integer),
                            sa.Column("valore", sa.Float), sa.Column("vincolata", sa.Boolean))
dono_statistica = sa.Table("dono_statistica", md, sa.Column("id", sa.Integer, primary_key=True),
                           sa.Column("fonte_statistica_id", sa.Integer))
status = sa.Table("status", md, sa.Column("voce_id", sa.Integer, primary_key=True), sa.Column("polarita", sa.String),
                  sa.Column("durata_suggerita_s", sa.Integer), sa.Column("stack_max", sa.Integer),
                  sa.Column("dispellabile", sa.Boolean), sa.Column("alla_scadenza_status_id", sa.Integer),
                  sa.Column("alla_scadenza_secondi", sa.Integer))
TIPI_FONTE = ("titolo", "talento", "classe", "razza")  # chi ha una lista di statistiche (revisione 0038)


def norm(testo) -> str:
    """Stessa forma di confronto di app.catalogo.norm: minuscola, senza accenti né spazi in eccesso."""
    t = unicodedata.normalize("NFKD", str(testo or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", t).strip().casefold()


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in sa.inspect(conn).get_columns(tabella)}


def _ha_colonne(conn) -> bool:
    return "alla_scadenza_status_id" in _colonne(conn, "status")


# ---------------------------------------------------------------- lo schema

def _aggiungi_colonne(conn) -> None:
    prima = sa.Table("status", sa.MetaData(), autoload_with=conn)
    with op.batch_alter_table("status", schema=None, copy_from=prima, recreate="always") as batch_op:
        batch_op.add_column(sa.Column("alla_scadenza_status_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("alla_scadenza_secondi", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(batch_op.f("fk_status_alla_scadenza_status_id_status"), "status",
                                    ["alla_scadenza_status_id"], ["voce_id"])
        batch_op.create_check_constraint(
            batch_op.f("ck_status_alla_scadenza"),
            "(alla_scadenza_status_id IS NULL AND alla_scadenza_secondi IS NULL) OR "
            "(alla_scadenza_status_id IS NOT NULL AND alla_scadenza_secondi IS NOT NULL AND alla_scadenza_secondi >= 1)")
        batch_op.create_check_constraint(
            batch_op.f("ck_status_alla_scadenza_altro"),
            "alla_scadenza_status_id IS NULL OR alla_scadenza_status_id <> voce_id")


def _togli_colonne(conn) -> None:
    prima = sa.Table("status", sa.MetaData(), autoload_with=conn)
    with op.batch_alter_table("status", schema=None, copy_from=prima, recreate="always") as batch_op:
        batch_op.drop_constraint(batch_op.f("ck_status_alla_scadenza_altro"), type_="check")
        batch_op.drop_constraint(batch_op.f("ck_status_alla_scadenza"), type_="check")
        batch_op.drop_constraint(batch_op.f("fk_status_alla_scadenza_status_id_status"), type_="foreignkey")
        batch_op.drop_column("alla_scadenza_secondi")
        batch_op.drop_column("alla_scadenza_status_id")


# ---------------------------------------------------------------- trovare le voci per struttura

def fortuna(conn, *, avvisa: bool = True) -> int | None:
    """La Fortuna: la statistica con il flag `fortuna`. None se non c'è o se ce n'è più di una (registro)."""
    ids = list(conn.scalars(sa.select(statistica.c.voce_id).join(voce_flag, voce_flag.c.voce_id == statistica.c.voce_id)
                            .where(voce_flag.c.flag == FLAG_FORTUNA).order_by(statistica.c.voce_id)))
    if len(ids) != 1:
        if avvisa:
            log.warning("D113 (0039): %s statistiche con il flag «fortuna»: nulla si tocca.", len(ids) or "nessuna")
        return None
    return ids[0]


def crea_fortuna(conn) -> int | None:
    """Un DB senza la Fortuna (appena creato: le statistiche emergenti nascono con le schede) che ha «Re dei Giochi»
    riceve la Fortuna come la fa nascere il seed (app.titoli.SEED_FORTUNA, app.statistiche.trova_o_crea): codice
    «LCK», nome «Fortuna», flag `fortuna`, e la riga che ogni voce che modifica allo stesso modo tutte le statistiche
    dà anche a lei (app.modificatori.copri_statistica). Se il codice o il nome sono già di un'altra statistica non
    nasce (registro)."""
    codice, nome = SEED_FORTUNA
    if conn.scalar(sa.select(sa.func.count()).select_from(statistica).where(statistica.c.codice == codice)) or \
            conn.scalar(sa.select(sa.func.count()).select_from(voce).where(voce.c.tipo == "statistica",
                                                                          voce.c.nome_norm == norm(nome))):
        log.warning("D113 (0039): nessuna statistica ha il flag «fortuna», e «%s» / «%s» sono già di un'altra "
                    "statistica: la Fortuna non nasce e nulla si tocca.", codice, nome)
        return None
    altre = set(conn.scalars(sa.select(statistica.c.voce_id)))
    ora = _ora()
    fid = conn.execute(voce.insert().values(tipo="statistica", sottotipo="", nome=nome, nome_norm=norm(nome),
                                            descrizione=None, stato="definita", created_at=ora, updated_at=ora, version=1)
                       ).inserted_primary_key[0]
    conn.execute(statistica.insert().values(voce_id=fid, codice=codice, di_sistema=False))
    conn.execute(voce_flag.insert().values(voce_id=fid, flag=FLAG_FORTUNA, valore=None))
    per_fonte: dict[tuple, set[int]] = {}
    for vid, tipo, valore, sid in conn.execute(
            sa.select(modificatore.c.voce_id, modificatore.c.tipo, modificatore.c.valore, modificatore.c.statistica_id)
            .where(modificatore.c.bersaglio_tipo == "statistica")):
        per_fonte.setdefault((vid, tipo, valore), set()).add(sid)
    for (vid, tipo, valore), coperte in sorted(per_fonte.items(), key=lambda x: x[0][0]):
        if altre and altre <= coperte:
            conn.execute(modificatore.insert().values(voce_id=vid, bersaglio_tipo="statistica", statistica_id=fid,
                                                      tipo=tipo, valore=valore))
    log.info("D113 (0039): la Fortuna nasce (%s, id %s) per «Re dei Giochi».", codice, fid)
    return fid


def _con_riga(conn, tipo_voce: str, sottotipo: str | None, **riga) -> list[tuple[int, int]]:
    """Le voci di quel tipo con una riga di `modificatore` così: [(voce_id, id della riga)]."""
    q = (sa.select(modificatore.c.voce_id, modificatore.c.id).join(voce, voce.c.id == modificatore.c.voce_id)
         .where(voce.c.tipo == tipo_voce).order_by(modificatore.c.voce_id, modificatore.c.id))
    if sottotipo is not None:
        q = q.where(voce.c.sottotipo == sottotipo)
    for k, v in riga.items():
        q = q.where(modificatore.c[k] == v)
    return [tuple(r) for r in conn.execute(q)]


def _righe_bonus_fortuna(conn, tipo_voce: str, sottotipo: str | None, valore: float) -> list[tuple[int, int]]:
    return _con_riga(conn, tipo_voce, sottotipo, bersaglio_tipo="derivata", derivata=DERIVATA, parametro=PARAMETRO,
                     tipo="imposta", valore=valore)


def _altre_righe_bonus_fortuna(conn) -> None:
    """Righe `bonusFortuna/divisore` con valori che non sono quelli del seed: non si toccano, il registro le dice."""
    q = (sa.select(modificatore.c.voce_id, modificatore.c.tipo, modificatore.c.valore, voce.c.nome)
         .join(voce, voce.c.id == modificatore.c.voce_id)
         .where(modificatore.c.bersaglio_tipo == "derivata", modificatore.c.derivata == DERIVATA,
                modificatore.c.parametro == PARAMETRO)
         .where(sa.or_(modificatore.c.tipo != "imposta", modificatore.c.valore.is_(None),
                       modificatore.c.valore.not_in([DIVISORE_R, DIVISORE_A]))))
    for vid, tipo, valore, nome in conn.execute(q):
        log.warning("D113 (0039): «%s» (%s) ha una riga «Bonus Fortuna: divisore %s %s»: non si tocca.",
                    nome, vid, tipo, valore)


def _concedenti(conn, oggetto_id: int) -> list[int]:
    """Le fonti che concedono quella voce in modo vincolato."""
    return list(conn.scalars(sa.select(concessione.c.fonte_id).where(concessione.c.oggetto_id == oggetto_id,
                                                                    concessione.c.vincolata.is_(True))
                             .order_by(concessione.c.fonte_id)))


def _effetti(mech) -> list[dict]:
    """Gli effetti di una meccanica, figli compresi."""
    if isinstance(mech, str):
        try:
            mech = json.loads(mech)
        except ValueError:
            return []
    out, coda = [], list((mech or {}).get("effetti") or []) if isinstance(mech, dict) else []
    while coda:
        e = coda.pop(0)
        if isinstance(e, dict):
            out.append(e)
            coda += list(e.get("figli") or [])
    return out


def _applica(mech, status_id: int) -> list[dict]:
    """Gli effetti della meccanica che applicano quello status (per riferimento)."""
    return [e for e in _effetti(mech) if isinstance(e.get("azione"), dict)
            and e["azione"].get("op") == "status_applica" and e["azione"].get("status") == f"voce:{status_id}"]


def _attive_di(conn, fonte_id: int) -> list[tuple[int, object]]:
    """Le abilità attive che la fonte concede: [(id, meccanica)]."""
    return [tuple(r) for r in conn.execute(
        sa.select(abilita.c.voce_id, abilita.c.mech).join(concessione, concessione.c.oggetto_id == abilita.c.voce_id)
        .where(concessione.c.fonte_id == fonte_id, abilita.c.sottotipo == "attiva").order_by(abilita.c.voce_id))]


def _nome(conn, vid) -> str:
    return conn.scalar(sa.select(voce.c.nome).where(voce.c.id == vid)) or f"voce {vid}"


def _tipo(conn, vid) -> str | None:
    return conn.scalar(sa.select(voce.c.tipo).where(voce.c.id == vid))


def _descrivi(conn, vid: int, da: str, a: str, cosa: str, esito: dict) -> None:
    """La descrizione cambia solo se è ancora il testo di prima."""
    ora = conn.scalar(sa.select(voce.c.descrizione).where(voce.c.id == vid))
    if (ora or "") == da:
        conn.execute(voce.update().where(voce.c.id == vid).values(descrizione=a))
        esito["descrizioni"].append(cosa)
    elif (ora or "") != a:
        log.warning("D113 (0039): la descrizione di «%s» (%s) non è quella del seed: resta com'è.", _nome(conn, vid), vid)


def _toccata(conn, vid: int) -> None:
    conn.execute(voce.update().where(voce.c.id == vid).values(updated_at=_ora(), version=voce.c.version + 1))


def _imposta_flag(conn, vid: int, flag: str, presente: bool) -> bool:
    c = conn.scalar(sa.select(sa.func.count()).select_from(voce_flag).where(voce_flag.c.voce_id == vid,
                                                                           voce_flag.c.flag == flag))
    if presente and not c:
        conn.execute(voce_flag.insert().values(voce_id=vid, flag=flag, valore=None))
        return True
    if not presente and c:
        conn.execute(voce_flag.delete().where(voce_flag.c.voce_id == vid, voce_flag.c.flag == flag))
        return True
    return False


def _righe_contributo(conn, vid: int, stat_id: int) -> dict[str, list[tuple[int, str, float | None]]]:
    """Le righe `contributo` di una voce sulla Fortuna: {parametro: [(id, tipo, valore)]}."""
    out: dict = {}
    for rid, par, tipo, val in conn.execute(
            sa.select(modificatore.c.id, modificatore.c.parametro, modificatore.c.tipo, modificatore.c.valore)
            .where(modificatore.c.voce_id == vid, modificatore.c.bersaglio_tipo == CONTRIBUTO,
                   modificatore.c.statistica_id == stat_id).order_by(modificatore.c.id)):
        out.setdefault(par, []).append((rid, tipo, val))
    return out


def _ha_esattamente(conn, vid: int, stat_id: int, righe) -> bool:
    """La voce ha esattamente quelle righe (`imposta`) e nessun'altra riga di `modificatore`."""
    tutte = conn.scalar(sa.select(sa.func.count()).select_from(modificatore).where(modificatore.c.voce_id == vid))
    if tutte != len(righe):
        return False
    rc = _righe_contributo(conn, vid, stat_id)
    return all([(t, v) for _, t, v in rc.get(par, [])] == [("imposta", val)] for par, val in righe)


def _nuova_riga(conn, vid: int, stat_id: int, parametro: str, valore: float) -> None:
    conn.execute(modificatore.insert().values(voce_id=vid, bersaglio_tipo=CONTRIBUTO, statistica_id=stat_id,
                                              parametro=parametro, tipo="imposta", valore=valore))


def _a_contributo(conn, riga_id: int, stat_id: int, parametro: str, valore: float) -> None:
    conn.execute(modificatore.update().where(modificatore.c.id == riga_id).values(
        bersaglio_tipo=CONTRIBUTO, statistica_id=stat_id, derivata=None, parametro=parametro, tipo="imposta",
        valore=valore))


def _a_bonus_fortuna(conn, riga_id: int, valore: float) -> None:
    conn.execute(modificatore.update().where(modificatore.c.id == riga_id).values(
        bersaglio_tipo="derivata", statistica_id=None, derivata=DERIVATA, parametro=PARAMETRO, tipo="imposta",
        valore=valore))


def _nome_preso(conn, nome: str) -> bool:
    n = norm(nome)
    if conn.scalar(sa.select(sa.func.count()).select_from(voce).where(voce.c.tipo == "status", voce.c.nome_norm == n)):
        return True
    return bool(conn.scalar(sa.select(sa.func.count()).select_from(voce_alias)
                            .join(voce, voce.c.id == voce_alias.c.voce_id)
                            .where(voce.c.tipo == "status", voce_alias.c.testo_norm == n)))


def _sfortuna(conn, stat_id: int, esito: dict) -> int | None:
    """Lo status «Sfortuna»: uno che ha già le sue due righe (e nessun'altra) si riusa, altrimenti nasce. None se il
    nome è già di un altro status (registro)."""
    for (sid,) in conn.execute(sa.select(status.c.voce_id).order_by(status.c.voce_id)):
        if _ha_esattamente(conn, sid, stat_id, SFORTUNA["righe"]):
            return sid
    if _nome_preso(conn, SFORTUNA["nome"]):
        log.warning("D113 (0039): il nome «%s» è già di un altro status, che non ne ha le righe: lo status non nasce "
                    "e «All In» non ha nulla da applicare alla scadenza. Correggi dall'editor degli status.",
                    SFORTUNA["nome"])
        return None
    ora = _ora()
    sid = conn.execute(voce.insert().values(
        tipo="status", sottotipo="", nome=SFORTUNA["nome"], nome_norm=norm(SFORTUNA["nome"]),
        descrizione=SFORTUNA["descrizione"], stato="definita", created_at=ora, updated_at=ora, version=1)
    ).inserted_primary_key[0]
    conn.execute(status.insert().values(voce_id=sid, polarita=SFORTUNA["polarita"], stack_max=SFORTUNA["stack_max"],
                                        durata_suggerita_s=SFORTUNA["durata_suggerita_s"],
                                        dispellabile=SFORTUNA["dispellabile"]))
    for par, val in SFORTUNA["righe"]:
        _nuova_riga(conn, sid, stat_id, par, val)
    esito["sfortuna"] = sid
    return sid


def _unico(cosa: str, candidati: list) -> object | None:
    if len(candidati) == 1:
        return candidati[0]
    if not candidati:
        log.warning("D113 (0039): %s non c'è: quel pezzo non si tocca.", cosa)
    else:
        log.warning("D113 (0039): %s c'è più di una volta (%s): quel pezzo non si tocca.", cosa, candidati)
    return None


# ---------------------------------------------------------------- la trasformazione

def trasforma(conn) -> dict:
    """La parte sui dati (§7.5). Ritorna che cosa ha fatto: {fortuna, passiva, titolo, attiva, status, sfortuna,
    descrizioni}."""
    esito: dict = {"fortuna": None, "fortuna_nata": None, "passiva": None, "titolo": None, "attiva": None,
                   "status": None, "sfortuna": None, "descrizioni": []}
    F = fortuna(conn, avvisa=False)
    nessuna = not conn.scalar(sa.select(sa.func.count()).select_from(voce_flag).join(statistica, statistica.c.voce_id == voce_flag.c.voce_id)
                              .where(voce_flag.c.flag == FLAG_FORTUNA))
    if F is None and nessuna and (_righe_bonus_fortuna(conn, "abilita", "passiva", DIVISORE_R)
                                  or _righe_bonus_fortuna(conn, "status", None, DIVISORE_A)):
        F = esito["fortuna_nata"] = crea_fortuna(conn)
    if F is None:
        fortuna(conn)  # il registro dice perché
        return esito
    esito["fortuna"] = F
    _altre_righe_bonus_fortuna(conn)
    # R e T: la passiva con «divisore = 50», concessa in modo vincolato da una fonte
    coppie = []
    for pid, rid in _righe_bonus_fortuna(conn, "abilita", "passiva", DIVISORE_R):
        fonti = _concedenti(conn, pid)
        if not fonti:
            log.warning("D113 (0039): la passiva «%s» (%s) ha «Bonus Fortuna: divisore = 50» ma nessuno la concede: "
                        "non si tocca.", _nome(conn, pid), pid)
        coppie += [(pid, rid, t) for t in fonti]
    rt = _unico("la passiva «Bonus Fortuna: divisore = 50» concessa da una fonte", coppie)
    R, riga_R, T = rt if rt else (None, None, None)
    # A: lo status con «divisore = 1»; se più d'uno, quello che applica l'attiva concessa da T
    candidati_A = _righe_bonus_fortuna(conn, "status", None, DIVISORE_A)
    attive = _attive_di(conn, T) if T is not None else []
    if len(candidati_A) > 1 and attive:
        candidati_A = [(sid, rid) for sid, rid in candidati_A if any(_applica(m, sid) for _, m in attive)]
    a = _unico("lo status «Bonus Fortuna: divisore = 1»", candidati_A)
    A, riga_A = a if a else (None, None)

    if R is not None:
        _a_contributo(conn, riga_R, F, "fattore", FATTORE_R)
        _descrivi(conn, R, PRIMA["passiva"], DOPO["passiva"], "passiva", esito)
        _toccata(conn, R)
        esito["passiva"] = R
        if _tipo(conn, T) not in TIPI_FONTE:
            log.warning("D113 (0039): «%s» (%s) concede la passiva ma non ha una lista di statistiche: la Fortuna +10 "
                        "non si scrive.", _nome(conn, T), T)
        else:
            gia = conn.execute(sa.select(fonte_statistica.c.valore, fonte_statistica.c.vincolata)
                               .where(fonte_statistica.c.fonte_id == T, fonte_statistica.c.statistica_id == F)).first()
            if gia is None:
                conn.execute(fonte_statistica.insert().values(fonte_id=T, statistica_id=F, valore=FORTUNA_TITOLO,
                                                              vincolata=True))
                esito["titolo"] = T
            else:
                log.warning("D113 (0039): «%s» (%s) dà già la Fortuna (%s, vincolata %s): non si tocca.",
                            _nome(conn, T), T, gia[0], bool(gia[1]))
    if A is not None:
        _a_contributo(conn, riga_A, F, "divisore", 1.0)
        _nuova_riga(conn, A, F, "fattore", 1.0)
        _imposta_flag(conn, A, FLAG_AVVISO, False)
        _descrivi(conn, A, PRIMA["status"], DOPO["status"], "status", esito)
        S = _sfortuna(conn, F, esito)
        if S is not None:
            conn.execute(status.update().where(status.c.voce_id == A).values(
                alla_scadenza_status_id=S, alla_scadenza_secondi=SECONDI_SFORTUNA))
        _toccata(conn, A)
        esito["status"] = A
    else:
        log.warning("D113 (0039): senza «All In» la «Sfortuna» non nasce.")
    # l'attiva: concessa da T, applica A
    if T is not None and A is not None:
        x = _unico("l'attiva che il titolo concede e che applica «All In»", [(i, m) for i, m in attive if _applica(m, A)])
        if x is not None:
            aid, mech = x
            m = json.loads(mech) if isinstance(mech, str) else (mech or {})
            if m.get("cooldown") != RICARICA_ALL_IN or any(e["azione"].get("turni") != TURNI_ALL_IN for e in _applica(m, A)):
                log.warning("D113 (0039): la meccanica di «%s» (%s) non è più quella del seed (ricarica %s): resta "
                            "com'è.", _nome(conn, aid), aid, m.get("cooldown"))
            _descrivi(conn, aid, PRIMA["attiva"], DOPO["attiva"], "attiva", esito)
            _toccata(conn, aid)
            esito["attiva"] = aid
    log.info("D113 (0039): %s", esito)
    return esito


# ---------------------------------------------------------------- tornando indietro

def _riferimenti(conn, tabella_puntata: str, colonna_puntata: str) -> list[tuple[str, str]]:
    isp = sa.inspect(conn)
    out = []
    for t in isp.get_table_names():
        for fk in isp.get_foreign_keys(t):
            if fk["referred_table"] != tabella_puntata:
                continue
            for col, rif in zip(fk["constrained_columns"], fk["referred_columns"]):
                if rif == colonna_puntata:
                    out.append((t, col))
    return sorted(set(out))


def _indicata(conn, vid: int, *, tranne: set[tuple[str, str]]) -> str | None:
    """La prima riga (fuori dalle sue) che indica la voce `vid`: foreign key verso `voce.id` e `status.voce_id`, e i
    testi che scrivono `voce:<id>`. None se nessuna."""
    for tabella_puntata, colonna_puntata in (("voce", "id"), ("status", "voce_id")):
        for t, col in _riferimenti(conn, tabella_puntata, colonna_puntata):
            if (t, col) in tranne:
                continue
            tab = sa.table(t, sa.column(col))
            if conn.scalar(sa.select(sa.func.count()).select_from(tab).where(tab.c[col] == vid)):
                return f"{t}.{col}"
    isp = sa.inspect(conn)
    for t in isp.get_table_names():
        if t.startswith("sqlite_") or t == "alembic_version":
            continue
        for c in isp.get_columns(t):
            if not any(x in str(c["type"]).upper() for x in ("JSON", "TEXT", "CHAR", "CLOB")):
                continue
            col = sa.column(c["name"])
            for (v,) in conn.execute(sa.select(col).select_from(sa.table(t, col))
                                     .where(sa.cast(col, sa.String).like(f"%voce:{vid}%"))):
                if str(vid) in RIF_VOCE.findall(str(v)):
                    return f"{t}.{c['name']}"
    return None


def torna(conn) -> dict:
    """La trasformazione al contrario, sulle voci trovate nella forma nuova. Ritorna {passiva, titolo, attiva,
    status, sfortuna (cancellata o no), perse (le coppie «alla scadenza» del Master che si perdono)}."""
    esito: dict = {"passiva": None, "titolo": None, "attiva": None, "status": None, "sfortuna": None,
                   "descrizioni": [], "perse": 0}
    F = fortuna(conn)
    if F is None:
        return esito
    # R e T
    coppie = []
    for pid, rid in _con_riga(conn, "abilita", "passiva", bersaglio_tipo=CONTRIBUTO, statistica_id=F,
                              parametro="fattore", tipo="imposta", valore=FATTORE_R):
        if conn.scalar(sa.select(sa.func.count()).select_from(modificatore).where(modificatore.c.voce_id == pid)) == 1:
            coppie += [(pid, rid, t) for t in _concedenti(conn, pid)]
    rt = _unico("la passiva «contributo della Fortuna: fattore = 2» concessa da una fonte", coppie)
    if rt:
        R, riga_R, T = rt
        _a_bonus_fortuna(conn, riga_R, DIVISORE_R)
        _descrivi(conn, R, DOPO["passiva"], PRIMA["passiva"], "passiva", esito)
        esito["passiva"] = R
        tolte = [fid for fid, in conn.execute(sa.select(fonte_statistica.c.id).where(
            fonte_statistica.c.fonte_id == T, fonte_statistica.c.statistica_id == F,
            fonte_statistica.c.valore == FORTUNA_TITOLO, fonte_statistica.c.vincolata.is_(True)))]
        for fid in tolte:
            if conn.scalar(sa.select(sa.func.count()).select_from(dono_statistica)
                           .where(dono_statistica.c.fonte_statistica_id == fid)):
                continue
            conn.execute(fonte_statistica.delete().where(fonte_statistica.c.id == fid))
            esito["titolo"] = T
        for aid, _ in _attive_di(conn, T):
            if conn.scalar(sa.select(voce.c.descrizione).where(voce.c.id == aid)) == DOPO["attiva"]:
                _descrivi(conn, aid, DOPO["attiva"], PRIMA["attiva"], "attiva", esito)
                esito["attiva"] = aid
    # A e S
    candidati = [(sid,) for (sid,) in conn.execute(sa.select(status.c.voce_id).order_by(status.c.voce_id))
                 if _ha_esattamente(conn, sid, F, RIGHE_A)]
    a = _unico("lo status «contributo della Fortuna: divisore = 1, fattore = 1»", candidati)
    S = None
    if a:
        A = a[0]
        rc = _righe_contributo(conn, A, F)
        _a_bonus_fortuna(conn, rc["divisore"][0][0], DIVISORE_A)
        conn.execute(modificatore.delete().where(modificatore.c.id == rc["fattore"][0][0]))
        _imposta_flag(conn, A, FLAG_AVVISO, True)
        _descrivi(conn, A, DOPO["status"], PRIMA["status"], "status", esito)
        S = conn.scalar(sa.select(status.c.alla_scadenza_status_id).where(status.c.voce_id == A))
        conn.execute(status.update().where(status.c.voce_id == A).values(alla_scadenza_status_id=None,
                                                                         alla_scadenza_secondi=None))
        esito["status"] = A
    esito["perse"] = conn.scalar(sa.select(sa.func.count()).select_from(status)
                                 .where(status.c.alla_scadenza_status_id.is_not(None))) or 0
    if esito["perse"]:
        log.warning("D113 (0039): %s «alla scadenza applica» scritti dal Master si perdono (il programma di prima non "
                    "li conosce).", esito["perse"])
    conn.execute(status.update().values(alla_scadenza_status_id=None, alla_scadenza_secondi=None))
    if S is not None and _ha_esattamente(conn, S, F, SFORTUNA["righe"]):
        perche = _indicata(conn, S, tranne={("modificatore", "voce_id"), ("status", "voce_id"), ("voce_flag", "voce_id"),
                                            ("voce_alias", "voce_id")})
        if perche:
            log.warning("D113 (0039): «%s» (%s) resta nel catalogo: la indica %s.", _nome(conn, S), S, perche)
            esito["sfortuna"] = "resta"
        else:
            conn.execute(modificatore.delete().where(modificatore.c.voce_id == S))
            conn.execute(voce_flag.delete().where(voce_flag.c.voce_id == S))
            conn.execute(voce_alias.delete().where(voce_alias.c.voce_id == S))
            conn.execute(status.delete().where(status.c.voce_id == S))
            conn.execute(voce.delete().where(voce.c.id == S))
            esito["sfortuna"] = "cancellata"
    log.info("D113 (0039), indietro: %s", esito)
    return esito


def upgrade() -> None:
    conn = op.get_bind()
    if not _ha_colonne(conn):
        _aggiungi_colonne(conn)
    trasforma(conn)


def downgrade() -> None:
    conn = op.get_bind()
    if not _ha_colonne(conn):
        return  # già fatta
    torna(conn)
    _togli_colonne(conn)
