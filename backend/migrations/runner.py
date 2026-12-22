"""Applicazione delle migrazioni dello schema (D5) e verificatore di integrità.

Unico punto in cui lo schema cambia: all'avvio del server, da `python -m migrations` e da `python -m app.users`.
- Prima di ogni migrazione di un DB con dati si fa una copia datata accanto al file (`…-backup-AAAA-MM-GG-hhmmss-pre-REV.db`).
- Il verificatore deve passare prima e dopo: integrità del file, foreign key, schema uguale ai modelli, revisione in testa.
- Qui (e solo qui, con env.py e il listener di app/db.py) ci sono istruzioni PRAGMA testuali (D23).
"""
from __future__ import annotations

import sqlite3
import warnings
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, pool
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import SAWarning

HERE = Path(__file__).resolve().parent
INI = HERE.parent / "alembic.ini"
# D539: la prima revisione su disco, che riassume le precedenti, e l'ultimo commit che le aveva ancora tutte.
PRIMA, COMMIT_DELLA_CATENA = "0136", "1d40634"


class MigrazioneFallita(RuntimeError):
    pass


@contextmanager
def _senza_avviso_sui_cicli():
    """`pg_abilita` e `particolarita` si indicano a vicenda (D112). Uno schema letto dal database non sa in che
    ordine metterle, e SQLAlchemy avvisa: qui le foreign key sono spente e l'ordine non conta."""
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*sort tables.*", category=SAWarning)
        yield


def _config(conn=None) -> Config:
    cfg = Config(str(INI))
    cfg.set_main_option("script_location", str(HERE))
    if conn is not None:
        cfg.attributes["connection"] = conn
    return cfg


def testa() -> str:
    return ScriptDirectory.from_config(_config()).get_current_head()


def corrente(engine: Engine) -> str | None:
    with engine.connect() as c:
        return MigrationContext.configure(c).get_current_revision()


def verifica(engine: Engine, schema: bool = True) -> list[str]:
    """Problemi trovati (lista vuota = tutto a posto)."""
    problemi: list[str] = []
    with engine.connect() as c:
        if c.dialect.name == "sqlite":
            esito = [r[0] for r in c.exec_driver_sql("PRAGMA integrity_check").fetchall()]
            if esito != ["ok"]:
                problemi += [f"integrità: {x}" for x in esito[:10]]
            fk = c.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
            problemi += [f"foreign key violata: tabella {t}, riga {r}, verso {p}" for t, r, p, _ in fk[:10]]
        if schema:
            from app import models  # noqa: F401  registra le tabelle nella metadata
            from app.db import Base
            ctx = MigrationContext.configure(c, opts={"compare_type": True, "render_as_batch": True})
            rev = ctx.get_current_revision()
            if rev != testa():
                problemi.append(f"revisione {rev}, attesa {testa()}")
            diff = compare_metadata(ctx, Base.metadata)
            problemi += [f"schema diverso dai modelli: {d}" for d in diff[:20]]
    return problemi


CONSERVAZIONE_MAX = 20  # quante differenze si elencano: oltre, si dice quante sono


def conservazione(engine: Engine) -> list[str]:
    """**Il registro dei movimenti e le borse coincidono?** (D609, `registro.squilibri`). Una riga per ogni portatore e
    oggetto in cui non coincidono (lista vuota = le copie tornano). Solo lettura. Sta fuori da `verifica`, che decide
    se una migrazione è riuscita e se il server parte: una differenza qui dice che una via ha cambiato una borsa senza
    scrivere il suo movimento, e non deve fermare né l'una né l'altro. Un DB senza il registro non ha nulla da dire."""
    from sqlalchemy.orm import Session

    from app import catalogo, registro
    from app import portatore as PT
    with engine.connect() as c:
        if not inspect(c).has_table("movimento"):
            return []
        with Session(bind=c) as db:
            fuori = registro.squilibri(db)
            righe = []
            for x in fuori[:CONSERVAZIONE_MAX]:
                chi = PT.entita(db, x["portatore_id"])
                nome = getattr(chi, "name", None) or f"portatore {x['portatore_id']}"
                cosa = catalogo.nome(db, x["oggetto_id"]) or f"oggetto {x['oggetto_id']}"
                righe.append(f"conservazione: {nome}, «{cosa}»: il registro dice {x['registro']}, "
                             f"le borse {x['borse']}")
            if len(fuori) > CONSERVAZIONE_MAX:
                righe.append(f"conservazione: altre {len(fuori) - CONSERVAZIONE_MAX} differenze")
            db.rollback()
    return righe


def _file_sqlite(url: str) -> Path | None:
    u = make_url(url)
    if u.get_backend_name() != "sqlite" or not u.database or u.database == ":memory:":
        return None
    return Path(u.database)


def backup(url: str, etichetta: str) -> Path | None:
    """Copia datata e coerente del DB (API di backup di SQLite: funziona anche con il server acceso)."""
    src = _file_sqlite(url)
    if src is None or not src.exists():
        return None
    dst = src.with_name(f"{src.stem}-backup-{datetime.now():%Y-%m-%d-%H%M%S}-pre-{etichetta}{src.suffix}")
    with sqlite3.connect(src) as a, sqlite3.connect(dst) as b:
        a.backup(b)
    return dst


def _conosciuta(rev: str | None) -> bool:
    """La revisione è fra quelle su disco? (D539: la prima è la 0136, che riassume le precedenti)."""
    return rev in {s.revision for s in ScriptDirectory.from_config(_config()).walk_revisions()}


def prepara(url: str | None = None, *, copia: bool = True) -> dict:
    """Porta il DB all'ultima revisione. DB vuoto: crea lo schema. Un DB di prima della revisione 0136 (o di un
    programma più nuovo) si ferma qui, senza toccarlo (D539). Ritorna {da, a, copia}."""
    if url is None:
        from app import config
        url = config.DATABASE_URL
    eng = create_engine(url, poolclass=pool.NullPool)
    try:
        prima = corrente(eng)
        fine = testa()
        if prima == fine:
            return {"da": prima, "a": fine, "copia": None}
        with eng.connect() as c:
            dati = bool(set(inspect(c).get_table_names()) - {"alembic_version"})
        salvata = None
        if dati and not _conosciuta(prima):
            raise MigrazioneFallita(
                f"DB alla revisione {prima or 'iniziale'}, che questo programma non conosce. Se è più vecchio della "
                f"{PRIMA}, prima va portato alla {PRIMA} con il programma del commit {COMMIT_DELLA_CATENA}. "
                "Il DB non è stato toccato.")
        if dati:
            guasti = verifica(eng, schema=False)
            if guasti:
                raise MigrazioneFallita("DB non integro prima della migrazione: " + "; ".join(guasti))
            if copia:
                salvata = backup(url, fine)
        with eng.connect() as c:
            command.upgrade(_config(c), "head")
        guasti = verifica(eng)
        if guasti:
            raise MigrazioneFallita("Verifica dopo la migrazione fallita: " + "; ".join(guasti)
                                    + (f". Copia del DB di prima: {salvata}" if salvata else ""))
        return {"da": prima, "a": fine, "copia": str(salvata) if salvata else None}
    finally:
        eng.dispose()


def svuota(url: str, *, anche_il_db_vero: bool = False) -> None:
    """Toglie tutti i dati (solo `python -m app.seed --reset` e test). Se lo schema è già all'ultima revisione
    svuota le tabelle e lo tiene; altrimenti toglie anche le tabelle, così `prepara` lo ricrea da capo.
    Si ferma sul DB vero senza `anche_il_db_vero` (`app.config.proteggi_db_vero`)."""
    from app.config import proteggi_db_vero
    proteggi_db_vero("svuotare il DB", url, anche_il_db_vero=anche_il_db_vero)
    eng = create_engine(url, poolclass=pool.NullPool)
    try:
        from app import models  # noqa: F401  registra le tabelle nella metadata
        from app.db import Base
        if corrente(eng) != testa() or not set(Base.metadata.tables) <= set(inspect(eng).get_table_names()):
            return azzera(url, anche_il_db_vero=anche_il_db_vero)
        from sqlalchemy import MetaData
        md = MetaData()
        md.reflect(eng)
        with eng.connect() as c:
            if c.dialect.name == "sqlite":
                c.exec_driver_sql("PRAGMA foreign_keys=OFF")
                c.commit()
            with _senza_avviso_sui_cicli():
                tabelle = list(reversed(md.sorted_tables))
            for t in tabelle:
                if t.name != "alembic_version":
                    c.execute(t.delete())
            c.commit()
    finally:
        eng.dispose()


def azzera(url: str, *, anche_il_db_vero: bool = False) -> None:
    """Toglie tutte le tabelle (anche alembic_version). Si ferma sul DB vero senza `anche_il_db_vero`."""
    from sqlalchemy import MetaData

    from app.config import proteggi_db_vero
    proteggi_db_vero("togliere le tabelle del DB", url, anche_il_db_vero=anche_il_db_vero)
    eng = create_engine(url, poolclass=pool.NullPool)
    try:
        md = MetaData()
        md.reflect(eng)
        with eng.connect() as c:
            if c.dialect.name == "sqlite":
                c.exec_driver_sql("PRAGMA foreign_keys=OFF")
                c.commit()
            with _senza_avviso_sui_cicli():
                md.drop_all(c)
            c.commit()
    finally:
        eng.dispose()
