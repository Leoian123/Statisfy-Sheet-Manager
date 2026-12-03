"""Ambiente Alembic (D5).

- Le revisioni lavorano con `render_as_batch=True`: con SQLite ogni modifica a una tabella la ricostruisce.
- Durante le revisioni le foreign key sono disattivate (la ricostruzione di una tabella le violerebbe di passaggio);
  alla fine `PRAGMA foreign_key_check` deve essere vuoto, altrimenti la migrazione fallisce e nulla viene salvato.
- La metadata dei modelli serve solo per generare le revisioni e per controllare che il DB corrisponda ai modelli:
  le revisioni non importano mai i modelli dell'app.
"""
from alembic import context
from sqlalchemy import create_engine, pool

from app import config as app_config
from app import models  # noqa: F401  registra le tabelle nella metadata
from app.db import Base

TARGET = Base.metadata


def _migrate(conn) -> None:
    sqlite = conn.dialect.name == "sqlite"
    if sqlite:
        conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
        conn.commit()
    # transactional_ddl: tutte le revisioni in una sola transazione; se una fallisce non resta nulla a metà
    context.configure(connection=conn, target_metadata=TARGET, render_as_batch=True, compare_type=True,
                      transactional_ddl=True)
    try:
        with context.begin_transaction():
            context.run_migrations()
            if sqlite:
                bad = conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
                if bad:
                    raise RuntimeError(f"Foreign key violate dopo la migrazione: {bad[:10]}")
    finally:
        if sqlite:
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
            conn.commit()


def run() -> None:
    if context.is_offline_mode():
        raise SystemExit("Le migrazioni si applicano solo su un database vero (niente modalità offline).")
    conn = context.config.attributes.get("connection")
    if conn is not None:
        _migrate(conn)
        return
    eng = create_engine(app_config.DATABASE_URL, poolclass=pool.NullPool)
    try:
        with eng.connect() as c:
            _migrate(c)
    finally:
        eng.dispose()


run()
