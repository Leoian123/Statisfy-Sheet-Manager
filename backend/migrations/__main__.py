"""Da terminale, nella cartella backend:

    .venv\\Scripts\\python -m migrations            applica le migrazioni (con copia datata del DB)
    .venv\\Scripts\\python -m migrations verifica   controlla integrità, foreign key e schema, e che il registro dei
                                                  movimenti coincida con le borse (D609), senza modificare nulla

Il DB è quello di STATISFY_DB_URL (predefinito backend/statisfy.db). Lo stesso avviene all'avvio del server.
"""
import sys

from sqlalchemy import create_engine, pool

from migrations.runner import MigrazioneFallita, conservazione, corrente, prepara, testa, verifica


def main(argv: list[str]) -> int:
    from app import config
    if argv[:1] == ["verifica"]:
        eng = create_engine(config.DATABASE_URL, poolclass=pool.NullPool)
        try:
            problemi = verifica(eng)
            if corrente(eng) == testa():  # su uno schema di un'altra revisione il registro non si legge
                problemi += conservazione(eng)
            print(f"Revisione {corrente(eng)} (ultima: {testa()}).")
        finally:
            eng.dispose()
        for p in problemi:
            print(" -", p)
        print("Tutto a posto." if not problemi else f"{len(problemi)} problemi.")
        return 1 if problemi else 0
    if argv:
        print(__doc__)
        return 2
    try:
        esito = prepara()
    except MigrazioneFallita as e:
        print(e)
        return 1
    if esito["da"] == esito["a"]:
        print(f"Già all'ultima revisione ({esito['a']}).")
    else:
        print(f"Migrato da {esito['da'] or 'nessuna revisione'} a {esito['a']}."
              + (f" Copia di prima: {esito['copia']}" if esito["copia"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
