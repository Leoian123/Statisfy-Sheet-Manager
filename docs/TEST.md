# Test del backend

## Come si lanciano

Dalla cartella `backend/`, con il venv del progetto:

```
# veloce: in parallelo su tutti i core (pytest-xdist, in requirements.txt)
.venv\Scripts\python -m pytest -q -n auto

# un solo processo (per un file o un test, o per leggere l'output in ordine)
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m pytest -q tests/test_admin.py::test_deactivate_blocks_login_and_tokens
```

- `-n auto` avvia un worker per core logico; `-n 8` ne fissa il numero. Ogni worker paga una volta l'avvio
  (import dell'app e costruzione del DB modello, qualche secondo): per un solo file conviene il processo singolo.
- Tempi misurati su questa macchina Windows (8 core, 1328 test): prima 51–55 min in un processo; ora ~14,5 min in
  un processo e ~3,5 min con `-n auto` o `-n 8` (16 worker non fanno meglio di 8).
- `--durations=30` elenca i test più lenti (con `setup` e `call` separati).
- **Prove storiche delle migrazioni** (`storico`, da `pytest.ini` e `tests/conftest.py`): le prove su DB vecchi delle
  revisioni che il DB vero ha già passato (fino a `ULTIMA_REVISIONE_STORICA`, oggi 0094) non girano di solito: erano
  la metà del tempo della serie e non proteggono niente di nuovo (D59). Restano sempre nella serie normale le prove
  di `test_migrazioni.py`, quelle delle revisioni più recenti e quelle che una regola in `REGOLE/` cita come sua
  prova. Si lanciano a parte con `-m storico` (o tutto con `-m ""`), prima di un rilascio o toccando una migrazione;
  quando il DB vero avanza si alza `ULTIMA_REVISIONE_STORICA`. Una prova di migrazione che il nome non fa
  riconoscere si segna a mano con `@pytest.mark.storico` (oggi `test_closed_fights_are_frozen_snapshots` e
  `test_creature_rarity_names_become_keys_and_back`).
- Con poca CPU: `-n 2`. Misure del 02/12 (dopo la revisione 0071): serie normale 1514 test, da ~6,5–7,8 min a
  ~5,6 min; storiche 140 test, da ~9 min a ~7,5 min. Cosa resta: nella serie normale ~85% del tempo sono le
  richieste all'app (in media ~45 ms l'una, ~12 000 richieste: `GET /api/characters/{id}`, `POST /api/abilita`,
  `POST /api/tempo/avanza` le più care); nelle storiche ogni prova scende e risale la catena delle revisioni
  (5–10 s, quasi tutto lettura dello schema da parte di SQLAlchemy e di Alembic, anche su un DB vuoto).
  Giro TRIZ 5 (scelte 4450–4456: la memoria del catalogo che resiste alle scritture dello stato, `app/memo.py`):
  istruzioni SQL −12% sulle rotte misurate (fino a −43% su `POST /api/tempo/avanza`), serie normale da 374 s a
  353 s di pytest con `-n 2` (1541 test); storiche 140 test, 549 s.
  D367 (scelte 4750–4758: la memoria del catalogo resta fra le richieste, con `PRAGMA data_version`): istruzioni SQL
  7985 → 6489 (−19%) sulle 313 richieste misurate. Serie normale con `-n 2`, prima e dopo una dietro l'altra:
  393 s → 364 s di pytest (1572 test, +7 in `test_memo.py`); una prima coppia, con altro lavoro sulla macchina, aveva
  dato 428 s → 467 s: con altri processi in corso le misure oscillano di ±10%. Storiche: 140 test, 592 s (la catena
  delle revisioni, non le richieste). Nei test la memoria fra richieste vale poco per costruzione: ogni `client`
  chiude le connessioni e copia il modello, e la connessione nuova la butta.
  **Prove della memoria fra richieste** (`test_memo.py`): scrivono il DB anche da fuori dall'app (una connessione
  `sqlite3` grezza, `_copia_db` del modello sopra `_DB` senza `engine.dispose()`), sempre e solo sul DB temporaneo.
- Se manca il frontend compilato, `STATISFY_FRONTEND_DIST` indica la cartella `frontend/dist` da servire.

## Come sono organizzate le fixture (`backend/tests/conftest.py`)

**Isolamento.** All'import, `conftest.py` crea una cartella temporanea per processo (`statisfy-test-…`) e imposta
`STATISFY_DB_URL`, `STATISFY_SECRET_FILE` e `STATISFY_BCRYPT_ROUNDS=4` prima di importare l'app. Un `assert`
controlla che l'engine dell'app punti a quel file: il DB reale (`backend/statisfy.db`) non è raggiungibile.
Con pytest-xdist ogni worker è un processo a sé, con la sua cartella e il suo DB: i test non condividono nulla.
La cartella si cancella alla fine del processo.

**`client` (per test).** Prima ogni test ricostruiva il DB da capo (svuota, `prepara`, seed: ~1,4 s). Ora:

1. `_db_modello` (una volta per processo) esegue il vero `app.seed.reset()` e salva il risultato come `modello.db`;
2. `client` copia `modello.db` sopra il DB del test con l'API di backup di SQLite (pochi ms), azzera il limitatore
   dei login e avvia l'app con `TestClient(app)` (lifespan compresa).

Ogni test riceve quindi lo stesso DB che gli dava `reset()`, anche dopo un test che ha riportato lo schema a una
revisione vecchia. Una differenza voluta: i contatori `AUTOINCREMENT` ripartono uguali a ogni test (prima
crescevano da un test all'altro), quindi gli id non dipendono più dall'ordine dei test.

**Fixture di login:** `master`, `p1`, `p2` (header `Authorization`), sopra `client`.

**Migrazioni.** Tre scorciatoie, solo nei test, che non cambiano ciò che il codice vede:

- `ScriptDirectory.from_config` di Alembic si carica una volta per processo (le revisioni non cambiano durante i
  test): prima ogni `prepara`, `command.upgrade/downgrade` e `testa()` rileggeva e ricompilava tutte le revisioni.
- `prepara(url)` su un file che non esiste (o vuoto) esegue davvero tutta la catena la prima volta in ogni processo,
  su `modello-vuoto.db`; le volte dopo copia quel modello e ritorna lo stesso esito. Un DB con tabelle o dati passa
  sempre dal `prepara` vero.
- `pre_alembic(url)` su un DB che è ancora la copia intatta di un modello (stessa dimensione e stessa intestazione
  SQLite, che contiene il contatore delle modifiche) usa un risultato calcolato una volta; altrimenti esegue il
  downgrade vero.

**Revisione 0038.** `converti` rileggeva dal DB (con tutte le tabelle collegate) una tabella a ogni conteggio: ~36 s
su un DB con il seed, pagati da ogni test che torna sotto la 0038 e risale. Ora durante `converti` le letture dello
schema si fanno una volta (lo schema lì non cambia, solo i dati): stesso risultato, verificato confrontando il dump
del DB, in meno di un secondo.

**«Senza esempi».** `senza_titoli_di_esempio` (la fixture `senza_esempi`, chiesta da ~400 test) costava ~0,2 s a
test. Se il DB del test è ancora la copia intatta del modello del seed, il risultato è sempre lo stesso (non scrive
orari né valori del momento: verificato confrontando il dump di due esecuzioni): la prima volta in ogni processo si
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
