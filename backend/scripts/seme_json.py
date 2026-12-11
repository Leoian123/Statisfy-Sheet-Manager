"""Riscrive in ordine `app/seme/catalogo.json` (D414, D529): il catalogo di partenza di un DB nuovo, nel formato
dell'import JSON (D355). **Il file è la fonte**: si modifica a mano (una voce nuova senza `id` riceve il primo libero;
una regola nuova in `app/regole.py` si aggiunge da sé con il suo valore di partenza), poi, dalla cartella backend:

    .venv\\Scripts\\python -m scripts.seme_json [esportazione.json]

Il comando importa il file in un DB nuovo in una cartella temporanea, lo riesporta e lo riscrive: un file sbagliato si
ferma qui, con gli errori dell'import, e il file resta com'è. Con `esportazione.json` (il file scaricato da Mondo →
Catalogo) aggiunge prima ciò che il Master ha creato o cambiato dall'interfaccia.

Non apre mai un DB che esiste già: imposta da sé `STATISFY_DB_URL` su un file temporaneo prima di caricare l'app.
Un test (tests/test_d410_d415.py) fallisce se il file non coincide con il catalogo di un DB nuovo.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

NOTA = ("Il catalogo di partenza di un DB nuovo (D414, D529): voci, combinazioni fra status, regole, rarità, derivate e "
        "tabelle di nomi, nel formato dell'import JSON (D355). È la fonte: si modifica qui, poi "
        "`python -m scripts.seme_json` lo controlla e lo rimette in ordine.")


def main(argv: list[str]) -> int:
    cartella = Path(tempfile.mkdtemp(prefix="statisfy-seme-"))
    os.environ["STATISFY_DB_URL"] = f"sqlite:///{(cartella / 'seme.db').as_posix()}"
    os.environ.setdefault("STATISFY_SECRET_FILE", str(cartella / "secret_key"))
    try:
        from app import catalogo_json, quadro, seed
        from app.db import Base, SessionLocal, engine
        try:
            Base.metadata.create_all(engine)  # solo le tabelle: ciò che c'è viene dal file, non dai semi delle revisioni
            with SessionLocal() as db:
                seed.semina_catalogo(db)
                for altro in argv:
                    esito = catalogo_json.importa(db, json.loads(Path(altro).read_text(encoding="utf-8")), applica=True)
                    if not esito.get("applicato"):
                        raise RuntimeError(f"{altro} non si importa: {esito.get('errori')}")
                esportato = catalogo_json.esporta(db)
        except RuntimeError as e:
            print(e, file=sys.stderr)
            return 1
        finally:
            engine.dispose()
        attuale = quadro.file_del_seme()
        out = {"formato": esportato["formato"], "versione": esportato["versione"], "nota": NOTA,
               # una sezione che non cambia resta scritta com'è (1 e non 1.0)
               **{k: attuale[k] if esportato[k] == attuale.get(k) else esportato[k]
                  for k in ("regole", "rarita", "derivate", "tabelle", "voci", "combinazioni_status")}}
        quadro.SEME.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Scritto {quadro.SEME} ({len(out['voci'])} voci).")
        return 0
    finally:
        shutil.rmtree(cartella, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
