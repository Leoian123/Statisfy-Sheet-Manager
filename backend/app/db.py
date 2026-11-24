from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from . import config

# timeout: quanto una scrittura aspetta il lock di SQLite prima di «database is locked» (default 5 s)
engine = create_engine(config.DATABASE_URL, connect_args={"check_same_thread": False, "timeout": 15})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Nomi dei vincoli stabili (D5): Alembic li usa per modificarli e ricostruire le tabelle con SQLite.
NAMING = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING)


@event.listens_for(engine, "connect")
def _foreign_keys_on(dbapi_conn, _record) -> None:
    """Le foreign key valgono su ogni connessione (D5): SQLite le ignora finché non le si attiva.
    È l'unica istruzione SQL testuale del codice applicativo (D23)."""
    if engine.dialect.name == "sqlite":
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
