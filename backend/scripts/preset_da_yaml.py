"""**Una volta sola** (D515, passo P-2 dello studio dei preset): scrive `app/seme/preset.json`, il file di partenza dei
preset dei PNG, dai file YAML di `backend/png/` (`app/png/da_yaml.py`). Da lì il seed dell'app (app/preset.py,
`assicura_seed`) e la revisione 0126 li scrivono nel database; `python -m scripts.seme_json` li porta nel seme del
catalogo. Dopo P-8 i file YAML non ci sono più e il file di partenza si ritocca a mano (o con l'import JSON del
catalogo). Dalla cartella backend:

    .venv/Scripts/python -m scripts.preset_da_yaml
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "app" / "seme" / "preset.json"
NOTA = ("I preset dei PNG di partenza (D515), costruiti una volta dai file YAML di backend/png/ "
        "(python -m scripts.preset_da_yaml). I riferimenti sono per nome, come nell'import JSON del catalogo; un regno "
        "si indica con la sua chiave (D289), un possedimento con il nome. Li scrivono nel database la revisione 0126 e "
        "il seed dell'app (app/preset.py).")


def main() -> int:
    from app.png import da_yaml
    out = {"nota": NOTA, **da_yaml.per_il_seme()}
    FILE.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Scritto {FILE} ({len(out['preset'])} preset, {len(out['spunti'])} spunti).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
