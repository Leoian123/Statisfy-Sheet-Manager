"""Riscrive `app/seme/catalogo.json` (D414): il catalogo di partenza di un DB nuovo, nel formato dell'import JSON (D355).

Le sezioni `regole`, `rarita`, `derivate` e `tabelle` del file sono la fonte: il seed e le revisioni 0101 e 0106 le
leggono da lì, e qui si tengono come sono. Le sezioni `voci` e `combinazioni_status` invece le scrive il seed del codice
(`app.seed.seed`): questo comando lo fa girare su un DB nuovo in una cartella temporanea, esporta il catalogo e le
riscrive. Dopo una modifica al seed del codice, dalla cartella backend:

    .venv\\Scripts\\python -m scripts.seme_json

Non apre mai un DB che esiste già: imposta da sé `STATISFY_DB_URL` su un file temporaneo prima di caricare l'app.
Un test (tests/test_d410_d415.py) fallisce se il file non coincide con il seed di oggi.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

NOTA = ("Il catalogo di partenza di un DB nuovo (D414): voci, combinazioni fra status, regole, rarità, derivate e tabelle "
        "di nomi, nel formato dell'import JSON (D355). Regole, rarità, derivate e tabelle di nomi sono la fonte del seed "
        "e delle revisioni 0101 e 0106; voci e combinazioni fra status le riscrive `python -m scripts.seme_json` dal "
        "seed del codice, e un test controlla che coincidano.")


def scrivi(file: Path, esportato: dict, attuale: dict) -> None:
    """Il file del seme: le sezioni di fonte come sono, voci e combinazioni dall'export."""
    out = {"formato": esportato["formato"], "versione": esportato["versione"], "nota": NOTA,
           "regole": attuale["regole"], "rarita": attuale["rarita"], "derivate": attuale["derivate"],
           "tabelle": attuale["tabelle"],
           "voci": esportato["voci"], "combinazioni_status": esportato["combinazioni_status"]}
    file.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main() -> int:
    cartella = Path(tempfile.mkdtemp(prefix="statisfy-seme-"))
    os.environ["STATISFY_DB_URL"] = f"sqlite:///{(cartella / 'seme.db').as_posix()}"
    os.environ.setdefault("STATISFY_SECRET_FILE", str(cartella / "secret_key"))
    try:
        from app import catalogo_json, quadro
        from app.db import SessionLocal, engine
        from app.seed import seed
        from migrations.runner import prepara
        prepara(os.environ["STATISFY_DB_URL"], copia=False)
        with SessionLocal() as db:
            seed(db, dal_codice=True)  # D467: il seed dal file legge proprio questo file
            esportato = catalogo_json.esporta(db)
        engine.dispose()
        attuale = quadro.file_del_seme()
        for k in ("regole", "rarita", "derivate", "tabelle"):
            if esportato[k] != attuale[k]:
                print(f"La sezione «{k}» del DB seminato non è quella del file: controlla il seed.", file=sys.stderr)
                return 1
        scrivi(quadro.SEME, esportato, attuale)
        print(f"Scritto {quadro.SEME} ({len(esportato['voci'])} voci).")
        return 0
    finally:
        shutil.rmtree(cartella, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
