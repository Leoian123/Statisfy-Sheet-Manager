# STATISFY Sheet Manager

Gestionale di schede personaggio e del mondo per il GDR STATISFY: calcolatrice al tavolo (chi usa quale abilità su
chi, con stima e applicazione), catalogo del gioco per id, specie e famigli, organizzazioni e regni, missioni, chi sa
che cosa, calendario. Che cosa c'è oggi e che cosa è aperto: [docs/STATO_PRODOTTO.md](docs/STATO_PRODOTTO.md).

| Cartella | Contenuto |
|---|---|
| `backend/` | API FastAPI + SQLite (SQLAlchemy, revisioni Alembic in `backend/migrations/`). Un modulo per sistema in `backend/app/`; le formule pure in `backend/app/rules.py`, il motore in `backend/app/engine.py` |
| `frontend/` | App React + Vite + TypeScript |
| `backend/app/png/` | Il motore dei PNG; i preset sono voci del catalogo (Mondo → Catalogo → Preset): vedi `backend/app/png/LEGGIMI.md` |
| `docs/STATO_PRODOTTO.md` | Stato del prodotto: che cosa c'è, qualità, dati veri, che cosa è aperto |
| `docs/API.md` | Contratto API fra frontend e backend |
| `docs/migrazione/DECISIONI.md` | Indice delle decisioni (D1–…): `DECISIONI_GAME_DESIGN.md` (il gioco, le decide l'autore) e `DECISIONI_TECNICHE.md` (come il programma lo realizza, con le scelte tecniche) |
| `docs/migrazione/REGOLE/` | Le regole come valgono oggi, ognuna con il test che la verifica |
| `docs/migrazione/STUDIO_*.md` | Gli studi di progettazione (visione, calendario, routine, denaro, mappa, inserimento) |
| `docs/migrazione/SCHEMA_TABELLE.md` | Lo schema delle tabelle, generato dai modelli |
| `docs/TEST.md`, `docs/DEPLOY.md` | Come girano i test; il rilascio in produzione |
| `mockup/` | Prototipo di design approvato (riferimento visivo) |
| `statisfy/` | Regolamento del gioco |

## Primo avvio

Backend (Windows, dalla cartella del progetto):

```bash
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt
```

Frontend:

```bash
npm --prefix frontend install
```

## Avvio in sviluppo

Due terminali:

```bash
backend/.venv/Scripts/python -m uvicorn app.main:app --app-dir backend --port 8000
```

```bash
npm --prefix frontend run dev
```

Poi apri http://localhost:5174. Al primo avvio il backend crea `backend/statisfy.db` con i dati di esempio.

## Utenti di sviluppo

| Utente | Password | Ruolo |
|---|---|---|
| master | master | Master: vede tutte le schede, PNG, quest e questioni |
| giocatore1 … giocatore6 | uguale al nome utente | Giocatore: vede solo i propri PG (giocatore1 ha Kelvin) |

Sono solo per lo sviluppo locale.

## Altri comandi

- Test backend: `.venv/Scripts/python -m pytest -n auto -q` (da `backend/`, in parallelo, circa 3 minuti; vedi `docs/TEST.md`)
- Mettere online il programma dal proprio PC: `avvio/avvia.ps1`, spiegato in `docs/DEPLOY.md` §0
- Test frontend (logica pura, test runner di Node 22, nessuna dipendenza in più): `npm --prefix frontend test`; controllo dei tipi: `npx tsc -b` (da `frontend/`)
- Schema delle tabelle da rigenerare dopo una revisione: `.venv/Scripts/python -m scripts.schema_md` (da `backend/`)
- Frontend contro un backend su un'altra porta: variabile `STATISFY_API` (es. `http://127.0.0.1:8011`) prima di `npm --prefix frontend run dev`
- Ricreare un database di prova con i dati di esempio: `STATISFY_DB_URL=sqlite:///C:/percorso/prova.db backend/.venv/Scripts/python -m app.seed --reset` (da `backend/`). Senza `STATISFY_DB_URL`, o su un file `.db` della cartella `backend`, il comando si ferma; sul DB vero serve il flag esplicito `--anche-il-db-vero` (scelta 5350)
- Controllare e riordinare il catalogo di partenza (`backend/app/seme/catalogo.json`) dopo averlo modificato: `.venv/Scripts/python -m scripts.seme_json` (da `backend/`)
- Mockup (archivio di riferimento visivo, le regole vere sono solo nel backend): `python mockup/serve.py`
- Controllo dei preset dei PNG e prove sui PNG già scritti: Mondo → PNG → Controlla (i test le girano sul database di prova)
