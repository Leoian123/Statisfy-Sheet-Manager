import atexit
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
from contextlib import closing
from pathlib import Path

# Chi lancia pytest con PYTHONDONTWRITEBYTECODE (la shell di Claude Code lo imposta) non salva il bytecode: ogni worker
# ricompilava l'app e riscriveva gli assert dei 200 file di test, 10-40 s a giro. Qui si salva, ma fuori dal progetto.
if sys.dont_write_bytecode:
    sys.dont_write_bytecode = False
    sys.pycache_prefix = str(Path(tempfile.gettempdir()) / "statisfy-pycache")

# Ogni processo di pytest (anche ogni worker di pytest-xdist) ha la sua cartella temporanea e il suo DB: il DB reale
# (backend/statisfy.db) non è mai raggiungibile. Con xdist il processo che coordina carica questo file per primo, e i
# worker ereditano da lui la cartella comune: dentro ci sono le loro cartelle (la pulizia finale è una) e i DB modello,
# che si costruiscono una volta per giro. Docs: docs/TEST.md
_tmp = Path(tempfile.mkdtemp(prefix="statisfy-test-", dir=os.environ.get("STATISFY_TEST_COMUNE")))
_COMUNE = Path(os.environ.setdefault("STATISFY_TEST_COMUNE", str(_tmp)))
_DB = _tmp / "test.db"
_MODELLO = _COMUNE / "modello.db"  # il DB in testa con il seed
os.environ["STATISFY_DB_URL"] = f"sqlite:///{_DB.as_posix()}"
os.environ["STATISFY_BCRYPT_ROUNDS"] = "4"
os.environ["STATISFY_SECRET_FILE"] = str(_tmp / "secret_key")  # niente file nella cartella backend durante i test
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@atexit.register
def _pulisci() -> None:
    if "app.db" in sys.modules:
        sys.modules["app.db"].engine.dispose()  # su Windows un file aperto non si cancella
    shutil.rmtree(_tmp, ignore_errors=True)


import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlalchemy.engine import Engine  # noqa: E402

from app import config  # noqa: E402
from app.auth import login_limiter  # noqa: E402
from app.db import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import reset  # noqa: E402
from contratto import Contratto  # noqa: E402

app.add_middleware(Contratto)  # D530: ogni risposta si confronta con il modello della sua rotta

assert config.DATABASE_URL == os.environ["STATISFY_DB_URL"] and str(engine.url.database) == _DB.as_posix(), \
    "i test devono usare solo il DB temporaneo"


def _script_directory_una_volta() -> None:
    """Alembic rilegge e ricompila tutte le revisioni a ogni `ScriptDirectory.from_config` (a ogni `prepara`,
    `command.upgrade/downgrade`, `testa()`): ~0,25 s ogni volta. Nei test le revisioni non cambiano, quindi la
    cartella si carica una volta per processo; i moduli delle revisioni restano gli stessi oggetti (i test non li
    modificano)."""
    from alembic.script import ScriptDirectory
    originale = ScriptDirectory.from_config.__func__
    caricate: dict[str, ScriptDirectory] = {}

    def from_config(cls, cfg):
        chiave = str(cfg.get_alembic_option("script_location"))
        if chiave not in caricate:
            caricate[chiave] = originale(cls, cfg)
        return caricate[chiave]
    ScriptDirectory.from_config = classmethod(from_config)


def _copia_db(da: Path, a: Path) -> None:
    """Copia coerente di un DB SQLite sopra un altro (API di backup: sostituisce tutto, anche uno schema tornato
    a una revisione vecchia da un test di migrazione)."""
    with closing(sqlite3.connect(da)) as src, closing(sqlite3.connect(a)) as dst:
        dst.execute("PRAGMA synchronous=OFF")
        dst.execute("PRAGMA journal_mode=OFF")  # la destinazione si riscrive tutta: niente da salvare
        src.backup(dst)


def _una_volta_per_giro(f: Path, costruisci) -> Path:
    """Il DB modello `f`, costruito dal primo worker che lo chiede (`costruisci(percorso)`); gli altri lo aspettano.
    Il blocco è una cartella (crearla riesce a uno solo); il file prende il suo nome solo quando è finito."""
    blocco, scadenza = f.with_suffix(".blocco"), time.monotonic() + 600
    while not f.exists():
        try:
            blocco.mkdir()
        except (FileExistsError, PermissionError):  # PermissionError: su Windows, la cartella si sta cancellando
            if time.monotonic() > scadenza:
                raise RuntimeError(f"Il modello {f.name} non arriva: il worker che lo costruiva si è fermato?")
            time.sleep(0.05)
            continue
        try:
            if not f.exists():
                parziale = f.with_suffix(".parziale")
                parziale.unlink(missing_ok=True)
                costruisci(parziale)
                os.replace(parziale, f)
        finally:
            blocco.rmdir()
    return f


# I file che sono ancora la copia intatta di un modello: {file: (modello, impronta)}. L'impronta è la dimensione più
# l'intestazione di SQLite, che contiene il contatore delle modifiche: ogni scrittura confermata lo cambia.
_copie_intatte: dict[Path, tuple[Path, tuple]] = {}


def _impronta(f: Path) -> tuple:
    try:
        with open(f, "rb") as h:
            return f.stat().st_size, h.read(100)
    except OSError:
        return ()


def _copia_modello(modello: Path, f: Path) -> None:
    _copia_db(modello, f)
    _copie_intatte[f] = (modello, _impronta(f))


def _prepara_da_vuoto_una_volta() -> None:
    """`prepara(url)` su un file che non c'è (o vuoto) esegue tutta la catena delle revisioni (~5 s): molti test
    di migrazione partono così da un `tmp_path`. La catena gira davvero una volta per giro, su un DB modello; le altre
    volte il file riceve una copia di quel modello e l'esito è lo stesso ({da: None, a: testa, copia: None}). Ogni
    altro caso (DB con tabelle, con dati, a un'altra revisione) passa da `prepara` vero."""
    from migrations import runner
    originale = runner.prepara

    def costruisci(f: Path) -> None:
        esito = originale(f"sqlite:///{f.as_posix()}", copia=False)
        assert esito == {"da": None, "a": runner.testa(), "copia": None}, esito

    def prepara(url: str | None = None, *, copia: bool = True) -> dict:
        f = runner._file_sqlite(url) if url is not None else None
        if f is None or not f.parent.is_dir() or (f.exists() and f.stat().st_size > 0):
            return originale(url, copia=copia)
        _copia_modello(_una_volta_per_giro(_COMUNE / "modello-vuoto.db", costruisci), f)
        return {"da": None, "a": runner.testa(), "copia": None}
    runner.prepara = prepara


def _confronto_con_i_modelli_per_schema() -> None:
    """`verifica` confronta lo schema del DB con i modelli (`compare_metadata`: legge tutte le tabelle, ~1 s). Lo
    chiama ogni `prepara` che migra e quasi ogni prova di migrazione, e i test ripassano dagli stessi schemi (in testa,
    o tornati in testa dopo un'andata e ritorno). L'esito dipende solo dallo schema (il testo di `sqlite_master`: le
    tabelle, gli indici, i vincoli) e dai modelli, che nei test non cambiano: qui si calcola una volta per schema e per
    processo. Gli altri controlli di `verifica` (integrità, foreign key, revisione) restano quelli di sempre."""
    import hashlib
    from migrations import runner
    originale = runner.compare_metadata
    esiti: dict[bytes, list] = {}

    def compare_metadata(ctx, metadata):
        conn = ctx.connection
        if conn is None or conn.dialect.name != "sqlite":
            return originale(ctx, metadata)
        righe = conn.exec_driver_sql("SELECT type, name, tbl_name, sql FROM sqlite_master UNION ALL "
                                     "SELECT type, name, tbl_name, sql FROM sqlite_temp_master").fetchall()
        firma = hashlib.blake2b(repr((id(metadata), sorted(map(tuple, righe), key=repr))).encode()).digest()
        if firma not in esiti:
            esiti[firma] = originale(ctx, metadata)
        return list(esiti[firma])
    runner.compare_metadata = compare_metadata


def _rilettura_senza_tabelle_collegate() -> None:
    """Rileggere una tabella dal DB (`Table(…, autoload_with=…)`, e quindi ogni `batch_alter_table` di Alembic) fa
    rileggere a SQLAlchemy anche tutte quelle a cui porta una foreign key, e poi quelle a cui portano loro: scendendo
    e risalendo la catena delle revisioni erano 4400 riletture invece di 600, quasi due terzi del tempo. Alle revisioni
    basta la tabella chiesta: le foreign key restano, con il nome della tabella. Il DB che ne esce è identico
    (verificato confrontando il dump dopo aver sceso e risalito la catena da otto revisioni)."""
    from sqlalchemy.engine.reflection import Inspector
    originale = Inspector.reflect_table

    def reflect_table(self, table, include_columns, exclude_columns=(), resolve_fks=True, *altro, **altri):
        return originale(self, table, include_columns, exclude_columns, False, *altro, **altri)
    Inspector.reflect_table = reflect_table


@event.listens_for(Engine, "connect")
def _senza_fsync(dbapi_conn, _record) -> None:
    """Nei test i DB sono temporanei: SQLite non aspetta il disco a ogni commit (su Windows ~5-10 ms l'uno).
    Transazioni, lock e foreign key restano quelli di sempre; cambia solo la durata dopo un crash della macchina."""
    if isinstance(dbapi_conn, sqlite3.Connection):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA synchronous=OFF")
        cur.close()


_script_directory_una_volta()
_prepara_da_vuoto_una_volta()
_confronto_con_i_modelli_per_schema()
_rilettura_senza_tabelle_collegate()


def _modello() -> Path:
    """Il DB come lo lascia `app.seed.reset()` (schema in testa + seed), costruito una sola volta per giro."""
    def costruisci(f: Path) -> None:
        engine.dispose()
        reset()
        engine.dispose()
        _copia_db(_DB, f)
    return _una_volta_per_giro(_MODELLO, costruisci)


def pytest_sessionstart(session) -> None:
    """Con xdist il processo che coordina non fa test: prepara il modello mentre i worker si avviano."""
    if session.config.getoption("numprocesses", None) and not hasattr(session.config, "workerinput"):
        threading.Thread(target=_modello, daemon=True).start()


def pytest_configure(config) -> None:
    """pytest-xdist di suo dà a ogni worker un blocco di test di fila (~33): a blocchi di 2 il lavoro si divide bene."""
    if getattr(config.option, "maxschedchunk", 0) is None:
        config.option.maxschedchunk = 2


@pytest.fixture(scope="session")
def _db_modello() -> Path:
    """Prima ogni test ricostruiva il DB da capo (~1,4 s); ora ogni test ne riceve una copia (pochi ms)."""
    return _modello()


@pytest.fixture
def client(_db_modello, request):
    """Il client dell'app su un DB appena seminato: identico, per il test, a `reset()` + avvio dell'app."""
    engine.dispose()  # nessuna connessione aperta sul DB che si sta per sostituire
    _copia_modello(_db_modello, _DB)
    login_limiter.reset()
    with TestClient(app) as c:
        yield c
    _le_copie_tornano(request)
    engine.dispose()


def _le_copie_tornano(request) -> None:
    """D609, dopo **ogni** test: il registro dei movimenti e le borse coincidono (`registro.squilibri`). Una via che
    cambia una quantità senza scrivere il suo movimento fa fallire il test che la percorre. Un test che scrive le
    borse a mano, apposta, lo dice con `@pytest.mark.borse_a_mano`."""
    if request.node.get_closest_marker("borse_a_mano") or not _DB.exists():
        return
    import sqlalchemy as sa
    from app import guadagno, registro
    from app.db import SessionLocal
    with SessionLocal() as db:
        if not sa.inspect(db.connection()).has_table("movimento"):  # un test che ha portato il DB a una revisione di prima
            return
        fuori = registro.squilibri(db)
        costi = guadagno.differenze(db) if sa.inspect(db.connection()).has_table("costo_medio") else []
    assert not fuori, f"Il registro dei movimenti e le borse non coincidono (D609): {fuori[:5]}"
    assert not costi, f"Il costo medio non è quello che si rilegge dal registro (D610): {costi[:5]}"


# Per i test delle regole pure, che non hanno un database: gli id del catalogo sono finti ma coerenti.
_ID_STAT = {"STR": 1, "DEX": 2, "VIT": 3, "INT": 4}
CONTESTI_FINTI = {"combattimento": 201, "fuori": 202, "meditazione": 203}
RIPOSO_FINTO = 204  # il contesto del riposo (D56, passo 6c-3): nasce per ultimo, dopo gli altri


def voci_seme(tipo: str) -> list[dict]:
    """Le voci di un tipo nel file del seme (app/seme/catalogo.json, D529: la sola fonte del catalogo di partenza),
    nell'ordine in cui sono nate."""
    from app import quadro
    return sorted((v for v in quadro.sezione("voci") if v["tipo"] == tipo), key=lambda v: v["id"])


def flag_seme(voce: dict) -> list[str]:
    return [r["flag"] for r in (voce.get("righe") or {}).get("voce_flag", ())]


def definizioni_seed() -> list[dict]:
    """Le risorse di partenza del catalogo nella forma che `rules` legge, senza database: Vita, Mana, Stamina e KI (il
    legame dei pet non sta su una scheda scritta a mano)."""
    from app import rules
    codici = {v["nome"]: v["dati"]["codice"] for v in voci_seme("statistica")}
    voci = [v for v in voci_seme("risorsa") if "legame_pet" not in flag_seme(v)]
    ris = {v["dati"]["codice"]: 101 + i for i, v in enumerate(voci)}
    cod_ris = {v["nome"]: v["dati"]["codice"] for v in voci}
    ctx = {"Combattimento": CONTESTI_FINTI["combattimento"], "Fuori combattimento": CONTESTI_FINTI["fuori"],
           "Meditazione": CONTESTI_FINTI["meditazione"]}

    def termine(t):
        stat, molt, div = t["statistica_id"], rules.clean(t["moltiplicatore"]), rules.clean(t["divisore"])
        ref = codici[stat["nome"]] if stat else cod_ris[t["risorsa_max_id"]["nome"]]
        return {"stat_id": _ID_STAT.setdefault(ref, 50 + len(_ID_STAT)) if stat else None,
                "risorsa_id": None if stat else ris[ref], "ref": ref, "molt": molt, "div": div}

    def formula(f):
        return {"base": rules.clean(f["base"]), "fonte": f["fonte"], "termini": [termine(t) for t in f["termini"]]}

    def regola(rid, r, contesto):
        return {"id": rid, "contesto_id": contesto, "ogni": r["ogni_secondi"], "chiave": r["chiave"],
                "etichetta": r["etichetta"], "unita": r["unita"], "formula": formula(r["formula_id"])}
    out = []
    for v in voci:
        d, righe = v["dati"], v["righe"]["risorsa_rigenerazione"]
        rid, mx = ris[d["codice"]], formula(d["formula_max_id"])
        per = {r["contesto_id"]["nome"]: r for r in righe}
        out.append({"id": rid, "code": d["codice"].lower(), "codice": d["codice"], "name": v["nome"],
                    "colore": d["colore"], "di_sistema": "di_sistema" in flag_seme(v), "note": v["descrizione"], "aspetto": d["aspetto"],
                    "archiviata": False,
                    "segue": [t["stat_id"] for t in mx["termini"]] if "segue_statistica" in flag_seme(v) else [],
                    "max": mx,
                    "regen": [regola(1000 + rid * 10 + i, per[n], c) for i, (n, c) in enumerate(ctx.items()) if n in per]})
    for d, v in zip(out, voci):  # la regola del riposo, uguale per ogni risorsa: una parte del massimo ogni ora
        r = next(r for r in v["righe"]["risorsa_rigenerazione"] if r["contesto_id"]["nome"] == "Riposo")
        d["regen"].append(regola(2000 + d["id"], r, RIPOSO_FINTO))
    return out


def con_risorse(c: dict) -> dict:
    """Una scheda scritta a mano in un test (solo `stats` con i codici) come la preparano le API: ogni riga di
    statistica con il suo id e la scheda con le risorse che possiede (quelle di partenza del catalogo)."""
    from app import rules
    defs = definizioni_seed()
    stats = [{**r, "stat_id": r.get("stat_id", _ID_STAT.setdefault(r["code"], 50 + len(_ID_STAT)))} for r in c.get("stats") or []]
    return {**c, "stats": stats, "risorse": rules.owned_resources(defs, stats)}


def sfere_seed() -> list[dict]:
    """Le sfere di partenza del catalogo nella forma che `rules` legge, senza database."""
    voci = voci_seme("sfera")
    ids = {v["nome"]: 301 + i for i, v in enumerate(voci)}
    return [{"id": ids[v["nome"]], "key": d["codice"], "name": v["nome"], "it": d["elemento"], "field": v["descrizione"],
             "flags": flag_seme(v), "compat": d["compat_predefinita"],
             "giudizi": {ids[r["altra_id"]["nome"]]: r["giudizio"] for r in (v.get("righe") or {}).get("sfera_compatibilita", ())},
             "nota": d["nota_compat"],
             "meta": {"name": d["metamagia_nome"], "text": d["metamagia_testo"]} if d["metamagia_nome"] else None,
             "note_gradi": None, "archiviata": False} for v in voci for d in (v["dati"],)]


def sfere_forgia() -> list[dict]:
    """Le sfere di partenza come la Forgia le riceve."""
    return [{"key": s["key"], "it": s["it"], "field": s["field"], **({"pure": True} if "sfera_pura" in s["flags"] else {})}
            for s in sfere_seed()]


def dei_forgia() -> list[dict]:
    """Gli dei di partenza come la Forgia li riceve (senza il dominio radice)."""
    return [{"key": d["chiave"], "name": v["nome"], "domain": d["dominio_id"]["nome"], "epithet": d["epiteto"],
             "sphere": v["descrizione"], "tone": d["tono"], "affine": d["affini"], "vows": d["voti"]}
            for v in voci_seme("dio") for d in (v["dati"],)]


def dei_seed() -> list[dict]:
    """Gli dei di partenza del catalogo nella forma che `rules` legge, senza database."""
    domini = {d["nome"]: d for d in domini_seed()}
    per_id = {d["id"]: d["nome"] for d in domini.values()}
    return [{**g, "id": 401 + i, "domain_id": domini[g["domain"]]["id"],
             "domain_root": per_id[domini[g["domain"]]["catena"][-1]], "archiviata": False}
            for i, g in enumerate(dei_forgia())]


def domini_seed() -> list[dict]:
    """I domini divini di partenza (quelli degli dei, con il loro albero: D152), senza database, nell'ordine in cui
    sono nati (prima quelli che non derivano da nessuno)."""
    from app.dei import catene
    degli_dei = {g["domain"] for g in dei_forgia()}
    voci = [v for v in voci_seme("dominio") if v["nome"] in degli_dei]
    ids = {v["nome"]: 451 + i for i, v in enumerate(voci)}
    genitori = {ids[v["nome"]]: ids[v["dati"]["genitore_id"]["nome"]] if v["dati"]["genitore_id"] else None for v in voci}
    cat = catene(genitori)
    return [{"id": i, "nome": n, "archiviata": False, "genitore_id": genitori[i], "catena": cat[i]}
            for n, i in ids.items()]


def status_del_motore() -> list[dict]:
    """Gli status di partenza del motore di combattimento nel file del seme, senza quelli aggiunti dopo (STATUS_PASSO9,
    STATUS_AGGIUNTI)."""
    return [v for v in voci_seme("status") if v["nome"] not in STATUS_PASSO9 + STATUS_AGGIUNTI]


def status_seed() -> dict:
    """Gli status di partenza del catalogo nella forma che il motore legge, senza database, con i tipi di danno del
    catalogo di partenza (sfere, domini e status: app/tipi_danno.py)."""
    from app import status, tipi_danno as TD
    voci = status_del_motore()
    ids = {v["nome"]: 501 + i for i, v in enumerate(voci)}
    base = TD.tabella(sfere_seed(), domini_seed())

    def tipo(v):  # il riferimento del tipo di danno predefinito, come lo scrive `status.crea`
        rif = v["dati"]["tipo_danno_voce_id"]
        return TD.rif_voce(ids[v["nome"]]) if rif and rif["nome"] == v["nome"] else \
            TD.risolvi(base, rif["nome"] if rif else v["dati"]["tipo_danno_sistema"])
    defs = [{
        "id": ids[v["nome"]], "nome": v["nome"], "descrizione": v["descrizione"], "parent_id": None,
        "catena": [ids[v["nome"]]], "unibile": d["unibile"], "polarita": d["polarita"],
        "durata_suggerita_s": d["durata_suggerita_s"], "stack_max": d["stack_max"], "soglia": d["soglia"],
        "diventa_id": ids[d["diventa_id"]["nome"]] if d["diventa_id"] else None, "mech": None,
        "dispellabile": d["dispellabile"], "tipo_danno": tipo(v), "flags": sorted(flag_seme(v)),
        "flags_propri": sorted(flag_seme(v)), "alias": [], "archiviata": False} for v in voci for d in (v["dati"],)]
    return status.tabella(defs, tipi_danno=TD.tabella(sfere_seed(), domini_seed(), defs))


def senza_id_regni(scheda: dict) -> dict:
    """La scheda con il regno di partenza e la cittadinanza per nome (D291, D298): scendendo sotto la revisione 0067 i
    regni se ne vanno e risalendo rinascono con id nuovi; il regno resta lo stesso (lo riconosce il nome)."""
    return {**scheda, **{k: (scheda[k] or {}).get("nome") for k in ("regno_di_partenza", "cittadinanza") if k in scheda}}


def senza_gilda_e_reputazione(scheda: dict) -> dict:
    """La scheda senza la gilda e la reputazione (D330, D333): scendendo sotto la revisione 0070 le gilde e le
    associazioni se ne vanno, e risalendo la 0071 non le ricrea (le annota nelle alleanze, da collegare), mentre il seed
    le consegna. Le annotazioni si tolgono dalle alleanze."""
    scheda = {k: v for k, v in scheda.items() if k not in ("gilda", "reputation")}
    if isinstance((scheda.get("profile") or {}).get("alleanze"), str):
        scheda["profile"] = {**scheda["profile"], "alleanze": "\n".join(
            x for x in scheda["profile"]["alleanze"].split("\n") if "(da collegare)" not in x).rstrip("\n")}
    return scheda


def senza_id_risorse(scheda: dict) -> dict:
    """L'uscita di un PG senza gli id delle risorse del catalogo: cambiano se il catalogo è ricreato in un altro
    ordine (seed di sviluppo o revisione), mentre tutto il resto deve restare identico. Lo stesso per l'id della
    statistica nei termini delle formule (`derived[].contributi`, D113 §5)."""
    derivate = [{**d, "contributi": [{k: v for k, v in t.items() if k != "statistica_id"} for t in d["contributi"]]}
                if d.get("contributi") else d for d in scheda.get("derived") or []]
    # Le copie degli oggetti non si confrontano: un DB riportato prima della revisione 0049 e rimigrato le perde
    # (D59, D161), mentre il seed le consegna con la classe (D170, pacchetto B degli oggetti)
    # Nemmeno i famigli (D344, D349): un DB di prima con i pet scritti sulla scheda, risalendo la 0074, li ha come
    # esemplari legati, mentre i dati di esempio non ne hanno (scelta 4336); la conversione la prova test_d344_d350.py
    scheda = {k: v for k, v in senza_gilda_e_reputazione(senza_id_regni(scheda)).items() if k not in ("oggetti", "famigli")}
    # D343: una maledizione di esempio, scendendo sotto la revisione 0073, torna scritta sulla scheda e risalendo
    # rinasce come status e istanza con id e orario nuovi: resta la stessa (nome, descrizione, durata)
    mal = {m["nome"] for m in scheda.get("maledizioni") or []}
    nuovi = ("id", "status_id", "applicata_at")
    togli = lambda xs, tutte: [{k: v for k, v in x.items() if k not in nuovi} if tutte or x.get("nome") in mal else x  # noqa: E731
                               for x in xs]
    if "maledizioni" in scheda:
        scheda = {**scheda, "maledizioni": togli(scheda["maledizioni"], True), "status": togli(scheda.get("status") or [], False)}
    return {**scheda, "risorse": [{k: v for k, v in r.items() if k != "id"} for r in scheda.get("risorse") or []],
            **({"derived": derivate} if "derived" in scheda else {})}


def login(client, username, password=None):
    r = client.post("/api/auth/login", json={"username": username, "password": password or username})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture
def master(client):
    return login(client, "master")


@pytest.fixture
def p1(client):
    return login(client, "giocatore1")


@pytest.fixture
def p2(client):
    return login(client, "giocatore2")


# ---------- Abilità del catalogo per i test (passo 7c: si usano solo quelle, D59) ----------

def dai_abilita(client, master, pg_id, nome, mech=None, *, tipo=None, grado=1, portatore="pg", **campi) -> dict:
    """Mette nel catalogo l'abilità `nome` (se non c'è già) e la dà al personaggio: è il modo in cui un test prepara
    un'abilità che si può usare. `tipo` = quello dell'abilità; senza, si ricava dalla meccanica (un attacco o una
    passiva diventano una skill). Ritorna {istanza_id, abilita_id, chiave (quella con cui il motore la indica)}."""
    if tipo is None:
        tipo = (mech or {}).get("tipo") if (mech or {}).get("tipo") in ("incantesimo", "miracolo") else "skill"
    cat = client.get("/api/abilita", headers=master).json()
    a = next((x for x in cat["abilita"] if x["nome"].lower() == nome.lower() and x["tipo"] == tipo), None)
    if a is None:
        corpo = {"tipo": tipo, "nome": nome, **({"mech": mech} if mech else {}), **campi}
        if tipo == "miracolo" and "dio_id" not in corpo:
            corpo["dio_id"] = cat["dei"][0]["id"]
        r = client.post("/api/abilita", json=corpo, headers=master)
        assert r.status_code == 201, r.text
        aid = r.json()["id"]
    else:
        aid = a["id"]
    r = client.post(f"/api/abilita/portatori/{portatore}/{pg_id}", json={"abilita_id": aid, "grado": grado}, headers=master)
    assert r.status_code == 201, r.text
    return {"istanza_id": r.json()["id"], "abilita_id": aid, "chiave": f"ist:{r.json()['id']}"}


def rettifica(client, h, pid, codice: str, valore, *, tipo: str = "pg", atteso: int = 200) -> dict:
    """D225: la rettifica del Master porta la risorsa `codice` del portatore a `valore` (senza scudi né difese).
    Ritorna la risposta (`character` per un PG)."""
    from app import risorse
    from app.db import SessionLocal
    with SessionLocal() as db:
        rid = risorse.per_codice(db, codice)["id"]
    r = client.post("/api/rettifiche", json={"portatore": {"tipo": tipo, "id": pid}, "risorsa_id": rid, "valore": valore},
                    headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def istanza(client, pg_id, nome: str) -> int | None:
    """L'id dell'istanza con cui il PG conosce l'abilità del catalogo che si chiama così; None se non la conosce.
    È una comodità dei test, che scrivono i nomi: il server accetta solo id, e il nome lo cerca qui il test."""
    if getattr(client, "_master_test", None) is None:
        client._master_test = login(client, "master")
    r = client.get(f"/api/characters/{pg_id}", headers=client._master_test)
    if r.status_code == 401:  # il test ha cambiato la password o disattivato il Master: niente comodità
        return None
    x = next((a for a in r.json().get("abilita") or [] if a["nome"] == nome), None)
    return x["id"] if x else None


def chiave(client, attore, nome: str) -> str:
    """La chiave con cui un'azione di scontro indica l'abilità `nome` del combattente `attore` ("p1"): quella
    dell'istanza del catalogo se il PG la conosce, altrimenti il nome com'è (l'attacco base, le creature)."""
    testo = str(attore)
    if not (testo.startswith("p") and testo[1:].isdigit()):
        return nome
    iid = istanza(client, int(testo[1:]), nome)
    return f"ist:{iid}" if iid is not None else nome


# ---------------------------------------------------------------- passo 9: titoli
# Ciò che il passo 9 aggiunge al catalogo di partenza (D9): lo status «All In», la passiva «Re dei Giochi», l'attiva
# «All In», il titolo «Re dei Giochi». Lo scrivono la revisione 0018 (DB con un catalogo) e il file del seme.
# I test dei passi precedenti confrontano il loro catalogo senza queste voci.
STATUS_PASSO9 = ("All In", "Sfortuna")  # D113 §4: «Sfortuna» arriva alla scadenza di «All In»
# D341, D343 (revisione 0073): la radice del ramo delle maledizioni e la maledizione di esempio di Kelvin
STATUS_MALEDIZIONI = ("Maledizione", "Braccio degli antichi")
# D344 (revisione 0074): lo status del legame fra un PG e i suoi pet
STATUS_FAMIGLI = ("Legame permanente",)
# D391 (revisione 0095): le fasce del backlash e i fattori situazionali del suo rischio
STATUS_BACKLASH = ("Backlash minore", "Backlash moderato", "Backlash maggiore", "Backlash grave", "Backlash catastrofico",
                   "Fatica magica", "Turbamento emotivo", "Concentrazione spezzata", "Zona antimagia")
# 2026-12-04 (revisione 0096): lo stato di chi ascende, che imposta 0 i punti di rischio di backlash
STATUS_APOTEOSI = ("Apoteosi",)
# D471 (revisione 0108): lo status di chi è fermo nel tempo
STATUS_TEMPO = ("Fermo nel tempo",)
# D506 (revisione 0121): chi è colpito «per stordire» resta a 0 Vita, privo di sensi
STATUS_D506 = ("Privo di sensi",)
# D508 (revisione 0125): la sorte di un PNG dopo il tavolo
STATUS_D508 = ("In custodia", "In arresto", "Fuggito")
# D559: buttato a terra, senza toccare la vita
STATUS_D559 = ("A terra",)
# gli status che il seed aggiunge dopo il catalogo di partenza del motore (D341, D344, D391, 0096, 0108)
STATUS_AGGIUNTI = STATUS_MALEDIZIONI + STATUS_FAMIGLI + STATUS_BACKLASH + STATUS_APOTEOSI + STATUS_TEMPO + STATUS_D506 + STATUS_D508 + STATUS_D559 + ("Stanchezza", "In uso", "Usura", "Rotta")
ABILITA_PASSO9 = ("Re dei Giochi", "All In")
# Il miracolo di partenza (D16, D61): «Cura», di Luxor. Lo crea il seed, e la revisione 0022 nei DB esistenti
MIRACOLI_SEED = ("Cura",)
# D83: la passiva che porta il flag `incantatore`, concessa da «Mago» (tests/test_d83.py)
PASSIVE_D83 = ("Incantatore",)


# D112 → D113: le abilità passive che la revisione 0033 aveva fatto concedere agli status di partenza. Dalla 0036 lo
# status agisce in proprio e quelle passive non ci sono più (tests/test_d113_a.py): l'elenco è vuoto
PASSIVE_D112: tuple[str, ...] = ()
# D391 (revisione 0095): la passiva che abbassa il rischio di backlash
PASSIVE_BACKLASH = ("Protezione dal backlash",)
# D397, D398 (revisione 0098): l'incantesimo del Mago e la skill del nucleo magico
ABILITA_MAGO = ("Dardo arcano", "Nucleo magico")
# D407 (revisione 0100): le abilità di partenza di Guerriero, Ladro e Chierico, il bestiario minimo e i suoi drop
ABILITA_PARTENZA = ("Attacco Possente", "Colpo Furtivo", "Cura Minore")
# D455, D456 (revisione 0105): l'attacco delle armi e le passive dei bonus della dotazione iniziale
ABILITA_OGGETTI = ("Colpo d'arma", "Armatura di Cuoio Rinforzato", "Vesti Sacre", "Scudo di Legno",
                   "Armatura di Cuoio Morbido", "Daga Affilata", "Bastone di Frassino",
                   "Vesti di Stoffa", "Mazza Benedetta",  # D476, D477 (revisione 0109): +3 Regen Mana, contro i non-morti
                   "Simbolo Sacro", "Notte alla locanda")  # D521 (revisione 0130): Focus divino, l'uso del buono
# D515 (revisione 0126): la skill del mestiere del «Fabbro»
ABILITA_PRESET = ("Forgia",)
# i contenuti di partenza del crafting (scelte 6033-6035): mestieri, ciò che danno i pezzi, i difetti, gli usi
ABILITA_PRESET += ("Intaglio", "Cuoio e cucito", "Cucina", "Alchimia", "Mangiare", "Bere",
                   "Filo fine", "Arma bilanciata", "Portata lunga", "Bordo che para", "Cuoio che regge", "Non passa l'acqua",
                   "Filo che si sbecca", "Sbilanciata in punta", "Troppo pesante in mano", "Manico che balla", "Doghe che non chiudono",
                   "Sottile in un punto", "Cuciture che tirano", "Rigido alle giunture", "Beve l'acqua", "Scricchiola",
                   "Odore che si sente da lontano")
ABILITA_PRESET += ("Estrazione",)  # la raccolta (D716)
ABILITA_PRESET += ("Martello a misura", "Punto da sellaio", "Tempra in olio")  # attrezzi e tecniche d'esempio (D704)
# D459: il kit comune che ogni PG riceve alla nascita, oltre alla dotazione della classe (D527: «Dotazione comune»)
KIT_COMUNE = ("Borsa da cintura", "Borraccia", "Corona", "Frecce", "Razione", "Vestiti di Valeria",
              "Buono per una notte alla locanda")  # D521 (revisione 0130)
BESTIARIO_SEED = ("Topo gigante", "Lupo di prateria", "Lupo capobranco", "Cinghiale", "Goblin esploratore",
                  "Custode d'ossa",
                  "Topo dei Ghiacci", "Wyrm del Fuoco")  # D726: voci del Master, per ora solo il nome
ABILITA_PRESET += ("Morso glaciale", "Mimetismo nella neve")  # D726, come sopra
OGGETTI_BESTIARIO = ("Pelle di topo", "Pelle di lupo", "Carne", "Zanna di cinghiale", "Mappa grezza")


def senza_passo9_status(tab: dict) -> dict:
    """Una tabella `status.per_scontro` (o la sua forma con i nomi) senza gli status del passo 9."""
    via = {d.get("id") for d in tab["def"].values() if d.get("nome") in STATUS_PASSO9} - {None}
    return {**tab, "def": {k: d for k, d in tab["def"].items() if d.get("nome") not in STATUS_PASSO9},
            "nomi": {k: v for k, v in tab["nomi"].items() if v not in via and v not in STATUS_PASSO9}}


_SENZA_ESEMPI = _COMUNE / "modello-senza-esempi.db"  # il modello del seed dopo `senza_titoli_di_esempio`


def senza_titoli_di_esempio() -> None:
    """Toglie ai PG di esempio i titoli del catalogo che il seed dà loro (app/seed.py `_titoli_di_esempio`) e ne
    porta i bonus nella colonna «Altro», così i numeri restano quelli di prima. Serve ai test che tornano a una
    revisione di prima del passo 9 e poi risalgono: `pg_titolo` lì non esiste e i titoli dati si perderebbero (D59:
    nessuna conversione), quindi la fotografia «prima» si prende già senza di loro.
    Costa ~0,2 s e lo chiedono circa 400 test (la fixture `senza_esempi`): se il DB del test è ancora la copia intatta
    del modello del seed (niente scritto dopo la copia), il risultato è sempre lo stesso, quindi si calcola davvero la
    prima volta in ogni giro e le volte dopo si copia (non scrive orari né valori che dipendono dal momento:
    verificato confrontando il dump). Altrimenti (un login, dati del test) si esegue com'è."""
    modello = _copie_intatte.get(_DB)
    if modello is None or modello[0] != _MODELLO or _impronta(_DB) != modello[1]:
        _senza_titoli_di_esempio_vero()
        return
    engine.dispose()

    def costruisci(f: Path) -> None:
        _senza_titoli_di_esempio_vero()
        engine.dispose()
        _copia_db(_DB, f)
    _copia_modello(_una_volta_per_giro(_SENZA_ESEMPI, costruisci), _DB)


def _senza_titoli_di_esempio_vero() -> None:
    from sqlalchemy import delete, select
    from app import concessioni, modificatori, pg_abilita, statistiche, statistiche_fonte, titoli
    from app.db import SessionLocal
    from app.models import Abilita, Character, Concessione, FonteStatistica, Modificatore, PgAbilita, PgTitolo, Voce
    with SessionLocal() as db:
        passive: set[int] = set()
        righe_fonte: set[int] = set()
        for c in db.scalars(select(Character).order_by(Character.id)).unique():
            tid = list(db.scalars(select(PgTitolo.titolo_id).where(PgTitolo.pg_id == c.id)))
            if not tid:
                continue
            bonus: dict[int, float] = {}
            for t in tid:
                # D113 §3: i titoli di esempio danno i loro bonus come statistiche del titolo, vincolate
                for r in statistiche_fonte.di_fonte(db, t):
                    righe_fonte.add(r["id"])
                    if r["vincolata"]:
                        bonus[r["statistica_id"]] = bonus.get(r["statistica_id"], 0) + r["valore"]
                # D82: il bonus di un titolo è la passiva che concede (per quelli di esempio vincolata: va via con il titolo)
                for x in concessioni.di_fonti(db, [t]).get(t, []):
                    for m in modificatori.righe_della_voce(db, x["oggetto_id"]):
                        passive.add(x["oggetto_id"])
                        if m.bersaglio_tipo == "statistica" and m.tipo == "somma":
                            bonus[m.statistica_id] = bonus.get(m.statistica_id, 0) + m.valore
                titoli.togli(db, c, t)
            for r in list(db.scalars(select(PgAbilita).where(PgAbilita.pg_id == c.id, PgAbilita.abilita_id.in_(passive)))):
                pg_abilita.rimuovi(db, r)
            righe = statistiche.righe(c)
            for r in righe:
                r["altro"] = rules_num(r.get("altro")) + bonus.get(r["stat_id"], 0)
            statistiche.salva(db, c, righe)
        # le passive di esempio escono anche dal catalogo: prima del passo 9 non esistevano. Solo qui, in un aiuto dei
        # test, si cancella una voce: il programma non lo fa mai. Lo stesso per le righe dei titoli di esempio (D113)
        if righe_fonte:
            db.execute(delete(FonteStatistica).where(FonteStatistica.id.in_(righe_fonte)))
        if passive:
            db.execute(delete(Concessione).where(Concessione.oggetto_id.in_(passive)))
            db.execute(delete(Modificatore).where(Modificatore.voce_id.in_(passive)))
            db.execute(delete(Abilita).where(Abilita.voce_id.in_(passive)))
            db.execute(delete(Voce).where(Voce.id.in_(passive)))
        db.commit()
    senza_classi_e_razze_di_esempio()


def passive_di_esempio() -> set[int]:
    """Gli id delle abilità passive che i titoli di esempio concedono (D82: sono i loro bonus). I test che contano «le
    abilità del catalogo» o «le abilità di un PG» le lasciano fuori: sono dati di esempio, non il catalogo di partenza."""
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import Concessione, PgTitolo, Voce
    with SessionLocal() as db:
        return set(db.scalars(select(Concessione.oggetto_id).join(Voce, Voce.id == Concessione.oggetto_id)
                              .where(Concessione.fonte_id.in_(select(PgTitolo.titolo_id)),
                                     Voce.tipo == "abilita", Voce.sottotipo == "passiva")))


def senza_esempio(righe: list[dict], chiave: str = "abilita_id") -> list[dict]:
    """Un elenco di abilità (del catalogo con `chiave="id"`, di un PG con `abilita_id`) senza le passive di esempio."""
    via = passive_di_esempio()
    return [r for r in righe if r.get(chiave) not in via]


def senza_classi_e_razze_di_esempio() -> None:
    """Toglie ai PG di esempio la classe del catalogo e ai PNG di esempio la razza che il seed dà loro (passo 11).
    Serve agli stessi test di `senza_titoli_di_esempio`: tornando a una revisione di prima del passo 11 `pg_classe` e
    `razza_id` non esistono e ciò che è stato dato si perde (D59), quindi la fotografia «prima» si prende senza."""
    from sqlalchemy import select
    from app import classi, razze
    from app.db import SessionLocal
    from app.models import Character, Npc, PgClasse
    with SessionLocal() as db:
        for c in db.scalars(select(Character).order_by(Character.id)).unique():
            for kid in list(db.scalars(select(PgClasse.classe_id).where(PgClasse.pg_id == c.id))):
                classi.togli(db, c, kid)
            razze.assegna(db, c, None)
        for n in db.scalars(select(Npc)):
            razze.assegna(db, n, None)
        db.commit()


def senza_maledizioni_di_esempio() -> None:
    """Toglie ai PG di esempio le maledizioni che il seed mette loro addosso (D341, revisione 0073: «Braccio degli
    antichi» di Kelvin è uno status). Serve ai test che contano gli status addosso a un PG di esempio: la maledizione
    è un dato di esempio, non ciò che provano. Il catalogo (il Maleficium, «Maledizione», le maledizioni) resta."""
    from sqlalchemy import delete
    from app import maledizioni
    from app.db import SessionLocal
    from app.models import StatusIstanza
    with SessionLocal() as db:
        db.execute(delete(StatusIstanza).where(StatusIstanza.pg_id.is_not(None),
                                               StatusIstanza.status_id.in_(maledizioni.ramo(db))))
        db.commit()


def id_classe(nome: str) -> int:
    """L'id della classe del catalogo con quel nome: i test indicano una classe come fa il programma, per id."""
    from app import classi
    from app.db import SessionLocal
    with SessionLocal() as db:
        return classi.per_nome(db, nome).voce_id


def id_regno(chiave: str) -> int:
    """L'id del regno con quella chiave (D291, revisione 0067): i test indicano un regno come fa il programma, per id."""
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import Regno
    with SessionLocal() as db:
        return db.scalar(select(Regno.voce_id).where(Regno.chiave == chiave))


def id_gruppo(nome: str = "Gruppo di Alba Chiara") -> int:
    """L'id del gruppo (un'organizzazione di tipo Party, D332, revisione 0070: l'id è quello della sua voce)."""
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.models import Regno, Voce
    with SessionLocal() as db:
        return db.scalar(select(Regno.voce_id).join(Voce, Voce.id == Regno.voce_id).where(Voce.nome == nome))


def id_razza(nome: str) -> int:
    from app import razze
    from app.db import SessionLocal
    with SessionLocal() as db:
        return razze.per_nome(db, nome).voce_id


def rules_num(v) -> float:
    from app import rules
    return rules.num(v)


def titoli_come_modificatori(c: dict) -> dict:
    """Una scheda scritta a mano (già passata da `con_risorse`) con la colonna «Titoli» delle sue righe portata nei
    modificatori `somma` di un titolo posseduto, come li dà il catalogo dal passo 9 (D21, D25): così i test delle
    regole pure tengono i loro numeri. La colonna scritta non conta più."""
    from app import rules
    mods = [{"bersaglio_tipo": "statistica", "statistica_id": r["stat_id"], "tipo": "somma", "effetto": "permanente",
             "valore": float(r["titoli"]), "istanza_id": None, "ordine": ["", i],
             "origine": {"tipo": "voce", "id": 900, "nome": "Titoli di esempio", "voce_tipo": "titolo"}}
            for i, r in enumerate(c.get("stats") or []) if r.get("titoli")]
    return rules.con_modificatori(c, mods)


def consegne_senza_oggetti():
    """La query del conto delle consegne (`consegna.quante`) senza quelle degli oggetti concessi: dal pacchetto B degli
    oggetti (D170) le classi dei PG di esempio consegnano il loro equipaggiamento iniziale, e quelle consegne si
    contano come ogni altra. Fuori anche le abilità di partenza delle classi (D407, revisione 0100), che i PG di esempio
    nati con una classe ricevono."""
    from sqlalchemy import select as _select
    from app.models import Concessione, Consegna, Voce
    return (_select(Consegna.quante).join(Concessione, Concessione.id == Consegna.concessione_id)
            .join(Voce, Voce.id == Concessione.oggetto_id)
            .where(Voce.tipo != "oggetto", Voce.nome.not_in(ABILITA_PARTENZA)).order_by(Consegna.id))


@pytest.fixture
def senza_esempi(client):
    """Per i test che guardano le abilità del catalogo e dei personaggi: i PG di esempio senza i titoli (e quindi senza
    le passive dei loro bonus, D82), le classi, le razze e le maledizioni che il seed dà loro. Un modulo la rende automatica con
    `pytestmark = pytest.mark.usefixtures("senza_esempi")`."""
    senza_titoli_di_esempio()
    senza_maledizioni_di_esempio()


@pytest.fixture
def senza_maledizioni(client):
    """Per i test che contano gli status addosso ai PG di esempio: senza le maledizioni che il seed dà loro (D341). Un
    modulo la rende automatica con `pytestmark = pytest.mark.usefixtures("senza_maledizioni")`."""
    senza_maledizioni_di_esempio()


def status_per_nome(voc: dict) -> dict:
    """Il vocabolario degli status dell'editor delle meccaniche (`GET /api/forge/meta` → `mech.status`) nella forma di
    prima di D356, per nome e senza id: le prove che scendono e risalgono le revisioni lo confrontano, e gli status
    rinati hanno id nuovi."""
    return {**voc, "status": {v["nome"]: {k: x for k, x in v.items() if k not in ("id", "nome", "alias", "abbozzo")}
                              for v in voc["status"].values()}}


TIPI_LEGAME_DI_PARTENZA = {
    "famiglia": "Famiglia", "amore": "Amore", "amicizia": "Amicizia", "alleanza": "Alleanza", "mentore": "Mentore di",
    "conoscenza": "Conoscenza", "lavoro": "Lavoro", "debito": "Debito / favore", "rivalita": "Rivalità",
    "ostilita": "Ostilità", "paura": "Paura"}


def tipo_legame(chiave: str) -> int:
    """D519: l'id di un tipo di legame di partenza dalla chiave che aveva prima della revisione 0129 («amicizia»): il
    nome è quello che ha nel seme."""
    from sqlalchemy import select
    from app import tipi_legame as TL
    from app.catalogo import norm
    from app.db import SessionLocal
    from app.models import Voce
    nome = TIPI_LEGAME_DI_PARTENZA[chiave]
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == TL.TIPO, Voce.nome_norm == norm(nome)))


def con_bonus_exp(pg_id: int, pct: float) -> float:
    """L'EXP che un PG prende davvero: quella guadagnata per il suo Bonus EXP (D527), letto dalla scheda."""
    from app import ricompense
    from app.db import SessionLocal
    from app.models import Character
    with SessionLocal() as db:
        return ricompense.con_bonus(db.get(Character, pg_id), pct)
