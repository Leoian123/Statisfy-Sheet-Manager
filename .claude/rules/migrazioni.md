---
paths:
  - "backend/migrations/**"
  - "backend/app/models.py"
---

# Modelli e migrazioni

- Lo schema cambia solo con una revisione in `backend/migrations/versions/` (D5). Le tabelle si definiscono nella
  revisione, mai importando i modelli dell'app.
- **Una revisione scritta su disco arriva sul DB vero al primo riavvio del server dell'utente**, perché il server
  migra all'avvio. Per questo:
  - una revisione si scrive in un worktree o si prova solo con `STATISFY_DB_URL` su una copia;
  - nessuna revisione distruttiva senza l'ok dell'utente, e mai su dati che il tavolo usa ancora.
- Dopo una revisione che cambia lo schema: `python -m scripts.schema_md` (rigenera
  `docs/migrazione/SCHEMA_TABELLE.md`, che `tests/test_schema_generato.py` controlla) e, se cambia il seme,
  `python -m scripts.seme_json`.
- Una revisione ha le sue prove nella serie normale; le prove su DB vecchi di revisioni che il DB vero ha già passato
  non si tengono a parte (D520).
- I dati scritti prima del catalogo non si convertono (D59): si costruiscono catalogo ed editor.
- Ogni elenco chiuso in un CHECK è grammatica del motore: deve avere una sola fonte in Python, importata da chi la usa.
