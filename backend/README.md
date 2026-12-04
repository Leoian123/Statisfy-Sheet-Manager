# STATISFY Sheet Manager — backend

API FastAPI che implementa il contratto in `../docs/API.md`. Le regole (formule, creazione, level up,
combattimento, morte) sono in `app/rules.py` (funzioni pure, porting di `mockup/rules.js`).

## Setup
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Avvio (dalla cartella `backend`)
```
.venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload
```
Al primo avvio crea `statisfy.db` (SQLite) e lo popola con i dati di seed se è vuoto.
Per ricreare un DB di prova da zero: `STATISFY_DB_URL` su un file di prova, poi `.venv\Scripts\python -m app.seed --reset`. Senza `STATISFY_DB_URL`, o su un file `.db` di questa cartella, il comando si ferma con un messaggio; sul DB vero serve il flag esplicito `--anche-il-db-vero`.

Variabili d'ambiente (facoltative):
- `STATISFY_SECRET` — segreto JWT, almeno 32 caratteri casuali. Se manca, al primo avvio ne viene generato
  uno e salvato in `backend/.secret_key` (escluso da git; `STATISFY_SECRET_FILE` per un altro percorso).
  Cancellare il file invalida tutte le sessioni.
- `STATISFY_DB_URL` — URL SQLAlchemy del DB (default `sqlite:///backend/statisfy.db`)

## Schema del database (Alembic)
Lo schema cambia solo con le revisioni in `migrations/versions/` (D5 di `docs/migrazione/DECISIONI.md`).
All'avvio il server porta il DB all'ultima revisione: prima fa una copia datata accanto al file
(`statisfy-backup-AAAA-MM-GG-hhmmss-pre-REV.db`) e controlla il DB prima e dopo. Lo stesso da terminale:
```
.venv\Scripts\python -m migrations            # applica le migrazioni
.venv\Scripts\python -m migrations verifica   # integrità, foreign key, schema uguale ai modelli
```
Nuova revisione (dopo aver cambiato `app/models.py`), su un DB già all'ultima revisione:
```
.venv\Scripts\python -m alembic revision --autogenerate -m "descrizione" --rev-id 0004
```
Poi si rilegge il file generato: le tabelle si definiscono nella revisione, mai importando i modelli dell'app.

Documentazione interattiva: http://127.0.0.1:8000/docs

## Test
```
.venv\Scripts\python -m pytest -q -n auto      # in parallelo (pytest-xdist)
.venv\Scripts\python -m pytest -q              # un solo processo
```
Ogni test usa un DB SQLite temporaneo appena seminato (una copia del modello preparato una volta per processo).
Dettagli: [docs/TEST.md](../docs/TEST.md).

## Utenti di sviluppo (solo seed)
| username | password | ruolo |
|---|---|---|
| master | master | master (Il Narratore) |
| giocatore1 … giocatore6 | uguale allo username | player (Giocatore 1 … 6) |

PG: Kelvin → giocatore1, Eric → 2, Corax → 3, Deniel → 4, Connor → 5, Dante → 6.
