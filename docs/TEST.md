# Test del backend

## Come si lanciano

Dalla cartella `backend/`, con il venv del progetto:

```
# veloce: in parallelo su tutti i core (pytest-xdist, in requirements.txt)
.venv\Scripts\python -m pytest -q -n auto

# senza le prove delle revisioni
.venv\Scripts\python -m pytest -q -n auto -m "not revisione"

# un solo processo (per un file o un test, o per leggere l'output in ordine)
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m pytest -q tests/test_admin.py::test_deactivate_blocks_login_and_tokens
```

- `-n auto` avvia un worker per core logico; `-n 8` ne fissa il numero. Ogni worker paga una volta l'avvio
  (import dell'app e raccolta dei test, qualche secondo): per un solo file conviene il processo singolo.
- **Tempi** (11/12, `-n auto` con 16 worker, 8 core, nessun'altra serie in corso): ~2:50 tutta la serie (2139 test), ~2:25 senza `revisione`.
  Con altri lavori sulla macchina i tempi salgono anche del 30%. Prima dello stesso giorno: ~5,3 min.
- **Marcatore `revisione`**: le 38 prove che scendono e risalgono la catena delle revisioni. Stanno nella serie
  normale; chi ne scrive una nuova la segna con `@pytest.mark.revisione`.
- `--durations=30` elenca i test più lenti (con `setup` e `call` separati).
- **Prove delle migrazioni** (D520): `test_migrazioni.py` prova il meccanismo e la catena intera delle revisioni, e
  ogni revisione recente ha le sue prove nella serie normale. Le prove su DB vecchi delle revisioni fino alla 0094,
  che il DB vero ha già passato, sono state ritirate il 10/12: facevano girare codice di revisioni vecchie sullo schema
  e sul seme di oggi, e si rompevano a ogni cambio (47 su 142 non passavano più). Non c'è più una serie `storico` a
  parte.
- Con poca CPU: `-n 2`. Quasi tutto il tempo sono le richieste all'app e i loro calcoli (il processore, non il disco).
- **Prove della memoria fra richieste** (`test_memo.py`): scrivono il DB anche da fuori dall'app (una connessione
  `sqlite3` grezza, `_copia_db` del modello sopra `_DB` senza `engine.dispose()`), sempre e solo sul DB temporaneo.
- Se manca il frontend compilato, `STATISFY_FRONTEND_DIST` indica la cartella `frontend/dist` da servire.

## Come sono organizzate le fixture (`backend/tests/conftest.py`)

**Isolamento.** All'import, `conftest.py` crea una cartella temporanea per processo (`statisfy-test-…`) e imposta
`STATISFY_DB_URL`, `STATISFY_SECRET_FILE` e `STATISFY_BCRYPT_ROUNDS=4` prima di importare l'app. Un `assert`
controlla che l'engine dell'app punti a quel file: il DB reale (`backend/statisfy.db`) non è raggiungibile.
Con pytest-xdist ogni worker è un processo a sé, con la sua cartella e il suo DB. Le cartelle dei worker stanno
dentro quella del processo che coordina (`STATISFY_TEST_COMUNE`), che alla fine le cancella tutte; lì stanno anche
i DB modello, gli unici file in comune.

**DB modello, uno per giro.** I modelli (`modello.db`, `modello-vuoto.db`, `modello-senza-esempi.db`,
`…-pre-alembic.db`) li costruisce una volta sola il primo che li chiede (`_una_volta_per_giro`, con una cartella come
blocco); gli altri worker li aspettano e li copiano. Quello del seed lo prepara il processo che coordina mentre i
worker si avviano. Prima ogni worker rifaceva la catena delle revisioni e il seed (~35 s ciascuno, in 16 insieme).

**Bytecode.** Con `PYTHONDONTWRITEBYTECODE` (la shell di Claude Code lo imposta) ogni worker ricompilava l'app e
riscriveva gli assert di 200 file. `conftest.py` in quel caso salva il bytecode in `%TEMP%/statisfy-pycache`, fuori
dal progetto: la raccolta dei test passa da ~22 s a ~5 s.

**Ordine.** Le prove `revisione` partono per prime e xdist distribuisce i test a blocchi di 2: le più lunghe non
restano in fondo, né tutte allo stesso worker.

**`client` (per test).** Prima ogni test ricostruiva il DB da capo (svuota, `prepara`, seed: ~1,4 s). Ora:

1. `_db_modello` (una volta per giro) esegue il vero `app.seed.reset()` e salva il risultato come `modello.db`;
2. `client` copia `modello.db` sopra il DB del test con l'API di backup di SQLite (pochi ms), azzera il limitatore
   dei login e avvia l'app con `TestClient(app)` (lifespan compresa).

Ogni test riceve quindi lo stesso DB che gli dava `reset()`, anche dopo un test che ha riportato lo schema a una
revisione vecchia. Una differenza voluta: i contatori `AUTOINCREMENT` ripartono uguali a ogni test (prima
crescevano da un test all'altro), quindi gli id non dipendono più dall'ordine dei test.

**Fixture di login:** `master`, `p1`, `p2` (header `Authorization`), sopra `client`.

**Migrazioni.** Quattro scorciatoie, solo nei test, che non cambiano ciò che il codice vede:

- `ScriptDirectory.from_config` di Alembic si carica una volta per processo (le revisioni non cambiano durante i
  test): prima ogni `prepara`, `command.upgrade/downgrade` e `testa()` rileggeva e ricompilava tutte le revisioni.
- `prepara(url)` su un file che non esiste (o vuoto) esegue davvero tutta la catena la prima volta in ogni giro,
  su `modello-vuoto.db`; le volte dopo copia quel modello e ritorna lo stesso esito. Un DB con tabelle o dati passa
  sempre dal `prepara` vero.
- `pre_alembic(url)` su un DB che è ancora la copia intatta di un modello (stessa dimensione e stessa intestazione
  SQLite, che contiene il contatore delle modifiche) usa un risultato calcolato una volta; altrimenti esegue il
  downgrade vero.
- Rileggere una tabella dal DB non rilegge anche quelle collegate dalle foreign key (`resolve_fks=False`): scendere e
  risalire la catena costa meno della metà. Il DB che ne esce è lo stesso: confrontato il dump da otto revisioni
  (0001, 0047, 0060, 0070, 0075, 0090, 0102, 0125), all'andata e al ritorno.

**Revisione 0038.** `converti` rileggeva dal DB (con tutte le tabelle collegate) una tabella a ogni conteggio: ~36 s
su un DB con il seed, pagati da ogni test che torna sotto la 0038 e risale. Ora durante `converti` le letture dello
schema si fanno una volta (lo schema lì non cambia, solo i dati): stesso risultato, verificato confrontando il dump
del DB, in meno di un secondo.

**«Senza esempi».** `senza_titoli_di_esempio` (la fixture `senza_esempi`, chiesta da ~400 test) costava ~0,2 s a
test. Se il DB del test è ancora la copia intatta del modello del seed, il risultato è sempre lo stesso (non scrive
orari né valori del momento: verificato confrontando il dump di due esecuzioni): la prima volta in ogni giro si
calcola e si salva come `modello-senza-esempi.db`, le volte dopo si copia. Dopo un login o dati del test si esegue
com'è.

**Confronto con i modelli.** `verifica` confronta lo schema con i modelli (`compare_metadata`, ~1 s su tutte le
tabelle), a ogni `prepara` che migra e in quasi ogni prova di migrazione. L'esito dipende solo dal testo di
`sqlite_master` e dai modelli: nei test si ricorda per schema, una volta per processo. Integrità, foreign key e
revisione si controllano sempre.

Provato e scartato: ricordare per schema anche le letture dello schema durante le migrazioni (le PRAGMA di ogni
`Inspector`). Ogni passo cambia lo schema, e riconoscerlo costa quanto rileggerlo: la catena andava più piano.

**SQLite senza fsync.** Su ogni connessione dei test `PRAGMA synchronous=OFF`: i DB sono temporanei, transazioni,
lock e foreign key restano gli stessi.

## Scrivere un test nuovo

Basta lo stile di sempre: chiedere `client` (e `master`, `p1`…) e, per le migrazioni, usare `prepara`, `pre_alembic`,
`command.downgrade(_config(c), …)` su `config.DATABASE_URL` o su un file in `tmp_path`. Le scorciatoie valgono da
sole. Da evitare: file scritti fuori da `tmp_path` o dalla cartella temporanea, porte di rete fisse, stato globale
dell'app cambiato senza `monkeypatch` (con xdist un worker esegue molti test di fila).
