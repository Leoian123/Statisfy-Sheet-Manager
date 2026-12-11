"""Passo 1 della migrazione a entità (D5): Alembic, foreign key attive, copie datate, verificatore, catalogo `voce`."""
import re
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app import catalogo
from app.db import SessionLocal, engine
from app.models import Character, Voce
from conftest import pre_alembic
from migrations.runner import MigrazioneFallita, corrente, prepara, testa, verifica

MIGRAZIONI = Path(__file__).resolve().parents[1] / "migrations"


def _url(tmp_path, nome="db.db"):
    return f"sqlite:///{(tmp_path / nome).as_posix()}"


# ---------------------------------------------------------------- foreign key

def test_foreign_keys_are_on_for_every_connection(client):
    with engine.connect() as c:
        assert c.execute(text("PRAGMA foreign_keys")).scalar() == 1
    with SessionLocal() as db:
        db.add(Character(owner_id=9999, name="Orfano", name_key="orfano"))
        with pytest.raises(IntegrityError):
            db.commit()


# ---------------------------------------------------------------- migrazioni

def test_empty_db_gets_full_schema_without_copy(tmp_path):
    url = _url(tmp_path)
    esito = prepara(url)
    assert esito == {"da": None, "a": testa(), "copia": None}
    eng = create_engine(url)
    assert corrente(eng) == testa() and verifica(eng) == []
    assert prepara(url)["copia"] is None  # già in testa: non tocca nulla
    assert list(tmp_path.iterdir()) == [tmp_path / "db.db"]
    eng.dispose()


def test_pre_alembic_db_is_adopted_with_a_dated_copy(tmp_path):
    url = _url(tmp_path)
    prepara(url)
    pre_alembic(url)
    eng = create_engine(url)
    with eng.begin() as c:
        c.execute(text("INSERT INTO users (username, password_hash, display_name, role) VALUES ('m', 'h', 'M', 'master')"))
    esito = prepara(url)
    assert esito["da"] is None and esito["a"] == testa()
    copia = Path(esito["copia"])
    assert re.fullmatch(r"db-backup-\d{4}-\d{2}-\d{2}-\d{6}-pre-" + testa() + r"\.db", copia.name) and copia.exists()
    assert "alembic_version" not in inspect(create_engine(f"sqlite:///{copia.as_posix()}")).get_table_names()
    with eng.connect() as c:  # i dati restano
        assert c.execute(text("SELECT username FROM users")).scalars().all() == ["m"]
    assert verifica(eng) == []
    eng.dispose()


def _vecchi_legami(url, segreto="NULL", rivelato="'[]'"):
    """Un DB di prima di Alembic con le colonne dei segreti ancora nei legami (come il DB reale)."""
    prepara(url)
    pre_alembic(url)
    eng = create_engine(url)
    with eng.begin() as c:
        c.execute(text("ALTER TABLE legami ADD COLUMN segreto JSON"))
        c.execute(text("ALTER TABLE legami ADD COLUMN rivelato_a JSON NOT NULL DEFAULT '[]'"))
        c.execute(text("INSERT INTO users (username, password_hash, display_name, role) VALUES ('m', 'h', 'M', 'master')"))
        for nome in ("Ada", "Ugo"):  # i due capi del legame: senza, la 0133 lo toglie
            c.execute(text("INSERT INTO mappa_persone (nome, nota, created_at) VALUES (:n, '', '')"), {"n": nome})
        c.execute(text("INSERT INTO legami (autore_id, da, a, tipo, nota, reciproco, visibilita, visibile_a, segreto, "
                       f"rivelato_a, created_at, updated_at) VALUES (1, 'per:1', 'per:2', 'alleato', 'n', 0, 'tutti', '[]', "
                       f"{segreto}, {rivelato}, '', '')"))
    return eng


def test_old_secret_columns_are_dropped_when_empty(tmp_path):
    url = _url(tmp_path)
    eng = _vecchi_legami(url)
    prepara(url)
    cols = {c["name"] for c in inspect(eng).get_columns("legami")}
    assert not {"segreto", "rivelato_a"} & cols
    with eng.connect() as c:
        assert c.execute(text("SELECT nota FROM legami")).scalars().all() == ["n"]
    eng.dispose()


def test_old_secret_columns_with_data_stop_the_migration(tmp_path):
    url = _url(tmp_path)
    eng = _vecchi_legami(url, segreto="'\"un segreto\"'")
    with pytest.raises(RuntimeError, match="segreto"):
        prepara(url)
    # nulla è cambiato: niente revisione registrata, colonne e dati al loro posto
    assert "alembic_version" not in inspect(eng).get_table_names() or corrente(eng) is None
    assert {"segreto", "rivelato_a"} <= {c["name"] for c in inspect(eng).get_columns("legami")}
    eng.dispose()


def test_verifier_finds_broken_foreign_keys_and_blocks_migration(tmp_path):
    url = _url(tmp_path)
    prepara(url)
    pre_alembic(url)
    eng = create_engine(url)
    with eng.begin() as c:  # una riga orfana entrata quando le foreign key erano spente
        c.execute(text("PRAGMA foreign_keys=OFF"))
        c.execute(text("INSERT INTO characters (owner_id, name, name_key, classe, level, exp_pct, regno, pvp, corone, "
                       "scellini, gilda, stats, item_bonus, equip, magia, resources, titles, skills, active_skills, "
                       "talents, inventory, pets, curses, quests, reputation, combat) VALUES (77, 'X', 'x', '', 1, 0, '', "
                       "'Bianco', 0, 0, '{}', '[]', '{}', '{}', '{}', '{}', '[]', '[]', '[]', '[]', '[]', '[]', '[]', "
                       "'[]', '[]', '{}')"))
    assert any("foreign key violata" in p for p in verifica(eng, schema=False))
    with pytest.raises(MigrazioneFallita, match="prima della migrazione"):
        prepara(url)
    assert not [p for p in tmp_path.iterdir() if "backup" in p.name]  # nessuna copia: non si è migrato nulla
    eng.dispose()


def test_models_match_the_last_revision(client):
    assert corrente(engine) == testa()
    assert verifica(engine) == []


def test_only_pragma_as_textual_sql_in_migrations():
    """D23: nelle migrazioni l'unico SQL testuale ammesso sono le istruzioni PRAGMA."""
    pat = re.compile(r"\btext\(|exec_driver_sql|\.execute\(\s*f?[\"']")
    hits = [f"{f.name}:{i}: {line.strip()}" for f in MIGRAZIONI.rglob("*.py")
            for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
            if pat.search(line) and "PRAGMA" not in line]
    assert hits == []


def test_revisions_do_not_import_app_models():
    """D5: le revisioni definiscono le proprie tabelle e non usano i modelli dell'app."""
    for f in (MIGRAZIONI / "versions").glob("*.py"):
        assert not re.search(r"^\s*(from|import)\s+app\b", f.read_text(encoding="utf-8"), re.M), f.name


# ---------------------------------------------------------------- catalogo

def test_create_and_find_by_name_or_alias(client):
    with SessionLocal() as db:
        # nomi che il catalogo di partenza non ha (dal passo 11 «Umano», «Elfo»… sono razze del seed)
        umano = catalogo.crea(db, "razza", "  Orco ")
        assert (umano.nome, umano.nome_norm, umano.stato, umano.sottotipo) == ("Orco", "orco", "abbozzo", "")
        catalogo.aggiungi_alias(db, umano, "Orchi")
        catalogo.aggiungi_alias(db, umano, "Orchessa")
        db.commit()
        assert catalogo.trova(db, "razza", "ORCHESSA").id == umano.id
        assert [v.id for v in catalogo.cerca(db, "orc", "razza")] == [umano.id]  # D515: anche lo spunto «porca miseria»
        with pytest.raises(catalogo.VoceNonValida, match="Esiste già"):
            catalogo.crea(db, "razza", "orchi")  # già un alias
        elfo = catalogo.crea(db, "razza", "Troll")
        with pytest.raises(catalogo.VoceNonValida, match="indica già"):
            catalogo.aggiungi_alias(db, elfo, "Orchessa")


def test_names_are_unique_within_the_same_kind_of_ability(client):
    """D34: un miracolo e un incantesimo possono avere lo stesso nome; due incantesimi no; il dio non conta."""
    with SessionLocal() as db:
        catalogo.crea(db, "abilita", "Cura", sottotipo="incantesimo")  # il miracolo «Cura» c'è già: è di partenza (D61)
        with pytest.raises(catalogo.VoceNonValida):
            catalogo.crea(db, "abilita", "Cura", sottotipo="miracolo")
        with pytest.raises(catalogo.VoceNonValida, match="Sottotipo"):
            catalogo.crea(db, "abilita", "Senza tipo")
        with pytest.raises(catalogo.VoceNonValida, match="Sottotipo"):
            catalogo.crea(db, "razza", "Nano", sottotipo="incantesimo")
        db.commit()


def test_database_enforces_kind_and_uniqueness(client):
    with SessionLocal() as db:
        db.add(Voce(tipo="inventato", nome="X", nome_norm="x"))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        db.add_all([Voce(tipo="classe", nome="Bardo", nome_norm="bardo"),
                    Voce(tipo="classe", nome="BARDO", nome_norm="bardo")])
        with pytest.raises(IntegrityError):
            db.commit()


def test_flags_are_a_closed_vocabulary(client):
    with SessionLocal() as db:
        fede = catalogo.crea(db, "statistica", "Fede")
        catalogo.imposta_flag(db, fede, "fede")
        assert catalogo.ha_flag(db, fede.id, "fede") and not catalogo.ha_flag(db, fede.id, "fortuna")
        with pytest.raises(catalogo.VoceNonValida, match="Flag sconosciuto"):
            catalogo.imposta_flag(db, fede, "volare")
        catalogo.togli_flag(db, fede, "fede")
        assert not catalogo.ha_flag(db, fede.id, "fede")


def test_archived_entries_leave_search_but_stay(client):
    with SessionLocal() as db:
        v = catalogo.crea(db, "classe", "Guardiano del Faro")
        catalogo.archivia(db, v)
        db.commit()
        assert catalogo.cerca(db, "guardiano") == []
        assert [x.id for x in catalogo.cerca(db, "guardiano", archiviate=True)] == [v.id]
        assert db.scalar(select(Voce).where(Voce.id == v.id)).stato == "archiviata"
