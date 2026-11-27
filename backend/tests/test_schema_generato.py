"""`docs/migrazione/SCHEMA_TABELLE.md` è generato dai modelli: se cambia lo schema e non si rigenera, questo fallisce."""
from scripts.schema_md import FILE, genera


def test_schema_tabelle_is_up_to_date():
    assert FILE.exists(), "Manca SCHEMA_TABELLE.md: .venv\\Scripts\\python -m scripts.schema_md da backend/"
    assert FILE.read_text(encoding="utf-8") == genera(), \
        "SCHEMA_TABELLE.md non è aggiornato: .venv\\Scripts\\python -m scripts.schema_md da backend/"
