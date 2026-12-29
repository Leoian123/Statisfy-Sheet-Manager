# Rilascio in produzione

Un solo processo: il backend FastAPI serve le API (`/api/...`) e il frontend compilato (`frontend/dist`).
Davanti serve qualcosa che faccia l'HTTPS: l'app non gestisce i certificati. Oggi la strada scelta è **il PC del Master
con un tunnel** (§0, D726-T); da §1 in poi c'è il rilascio a mano, che serve per un server Linux.

## 0. Sul proprio PC, con un tunnel

**La prima volta**, dalla cartella del programma (ambiente già pronto: README, «Primo avvio»):

```powershell
powershell -ExecutionPolicy Bypass -File avvio\avvia.ps1 -CreaMaster NOME
```

Chiede la password e prepara il database in `%USERPROFILE%\StatisfyDati` (un'altra cartella: `-Dati`), con catalogo,
Aethermoor e la campagna al giorno 0. Non usa e non tocca `backend/statisfy.db`.

**Ogni volta che si gioca**:

```powershell
powershell -ExecutionPolicy Bypass -File avvio\avvia.ps1
```

Copia il database, ricompila l'interfaccia e avvia il server su `http://127.0.0.1:8010`. Con `-CopiaIn "D:\Copie"` ogni
copia va anche in un'altra cartella: usane una su un altro disco o sincronizzata, o un guasto al PC porta via tutto.
Se backend o frontend hanno modifiche fuori da un commit si ferma, perché le revisioni a metà arriverebbero sui dati
veri; `-Forza` lo supera.

**Il tunnel**, in un secondo terminale, con `cloudflared` di Cloudflare installato:

```powershell
cloudflared tunnel --url http://127.0.0.1:8010
```

Stampa un indirizzo `https://….trycloudflare.com` da dare ai giocatori. È pensato per le prove: **cambia a ogni avvio**, e
con lui i link d'invito già mandati, che vanno aperti sostituendo l'inizio dell'indirizzo. Per un indirizzo fisso
servono un account Cloudflare, un dominio e un tunnel con nome.

- Gli inviti si creano aprendo il programma **dall'indirizzo del tunnel**: il link prende l'indirizzo della pagina.
- Il PC deve restare acceso: disattiva la sospensione per la serata.
- Il tunnel rende il programma raggiungibile da Internet: Master e giocatori usano password vere.
- **Ripristinare una copia**: ferma il server, metti da parte `StatisfyDati\statisfy.db`, copia al suo posto un file di
  `StatisfyDati\copie` con quel nome e riavvia.

**Sul telefono** (D727) il programma si installa dal browser, dall'indirizzo `https://`:

- Android, Chrome: menu ⋮ → «Aggiungi a schermata Home» o «Installa app».
- iPhone, Safari: Condividi → «Aggiungi alla schermata Home». Può chiedere di nuovo l'accesso.

L'app resta legata all'indirizzo da cui è stata installata: con un tunnel che lo cambia a ogni avvio, l'icona smette di
funzionare. Installala quando l'indirizzo è fisso.

**Le voci di catalogo del DB di sviluppo** si portano con Mondo → Catalogo: esporta di là, importa di qua.

## 1. Preparazione

```bash
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
```

```bash
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Linux/macOS: .venv/bin/python
.venv/Scripts/python -m pytest -q
```

## 2. Variabili d'ambiente

| Variabile | Produzione | Note |
|---|---|---|
| `STATISFY_ENV` | `production` | Spegne `/docs`, `/redoc`, `/openapi.json`; aggiunge HSTS. |
| `STATISFY_SECRET` | chiave casuale ≥ 32 caratteri | Firma dei login. `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Se manca, viene generata in `STATISFY_SECRET_FILE` (default `backend/.secret_key`). Cambiarla disconnette tutti. |
| `STATISFY_DB_URL` | es. `sqlite:////srv/statisfy/statisfy.db` | Cartella fuori dal codice, con backup. |
| `STATISFY_CORS_ORIGINS` | vuota | Serve solo se il frontend è su un'altra origine; `*` viene ignorato. |
| `STATISFY_FRONTEND_DIST` | default `frontend/dist` | Stringa vuota = non servire il frontend. |
| `STATISFY_TICKET_ARCHIVE_DAYS` | default `7` | Giorni tra la chiusura di una richiesta e l'archivio (0 = subito). |
| `STATISFY_BCRYPT_ROUNDS` | non impostare | Default 12; i test usano 4. |

## 3. Avvio

```bash
cd backend
STATISFY_ENV=production STATISFY_SECRET=... STATISFY_DB_URL=sqlite:////srv/statisfy/statisfy.db \
  .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1 --proxy-headers
```

All'avvio il server applica le migrazioni dello schema (Alembic, `backend/migrations`). Prima di migrare un DB con
dati ne salva una copia datata accanto al file (`…-backup-AAAA-MM-GG-hhmmss-pre-REV.db`) e controlla integrità e
foreign key; se un controllo fallisce il server non parte e la copia resta. Si può migrare anche a mano, a server
fermo: `.venv/bin/python -m migrations`; `.venv/bin/python -m migrations verifica` controlla senza modificare.

- **Un solo worker**: SQLite e il limitatore dei tentativi di login vivono nel processo.
- Con `STATISFY_ENV=production` un DB nuovo riceve catalogo, Aethermoor e la campagna al giorno 0 (D726), ma **non**
  utenti, personaggi o PNG di esempio. Dopo il primo avvio crea il Master con
  `python -m app.users create <nome> --role master` (password chiesta a terminale). I giocatori entrano
  con un link d'invito, o li crea il Master dalla pagina **Amministrazione** (password provvisoria).
  Non copiare in produzione un DB di sviluppo (password = nome utente).
- Healthcheck: `GET /api/health` → `{"status": "ok"}`.

## 4. Proxy HTTPS (esempio Caddy)

```
statisfy.example.it {
  reverse_proxy 127.0.0.1:8000
  request_body { max_size 7MB }
}
```

## 5. Già pronto nell'app

- Header di sicurezza su tutte le risposte (CSP chiusa per le API, CSP stretta per le pagine con gli script inline
  autorizzati per hash, `X-Frame-Options: DENY`, `nosniff`, `Referrer-Policy: no-referrer`, HSTS in produzione).
- Limiti dei corpi (1 MB JSON, 6 MB import), rifiuto di NaN/Infinity, limite dei tentativi di login.
- Blocco ottimistico su schede, voci della Forgia, pagine del diario e richieste (409 invece di sovrascrivere).
- Richieste al Master chiuse archiviate in automatico (all'avvio e a ogni lettura dell'elenco).

## 6. Backup

Sul PC la copia la fa l'avvio (§0). A mano o da un'attività programmata, da `backend/`, anche a server acceso:
`python -m scripts.copia_db DB CARTELLA [SECONDA_CARTELLA]`; controlla la copia e tiene le ultime 14. Prova il ripristino avviando l'app su una copia con `STATISFY_DB_URL`.
Le copie fatte prima delle migrazioni (`…-backup-…-pre-REV.db`) si tengono finché la nuova versione non è provata.

## 7. Account e sessioni

- Pagina **Amministrazione** (solo Master): crea account, cambia ruoli e nomi, genera password provvisorie, disattiva,
  disconnette, assegna i personaggi; ogni operazione finisce nel registro. Resta sempre almeno un Master attivo.
- «Il mio account» (ogni utente): nome visibile, cambio password, «Esci da tutti i dispositivi».
- «Esci» revoca subito il token di quel dispositivo; esci ovunque, cambio password, password provvisoria, cambio di ruolo e
  disattivazione invalidano tutti i token dell'utente. La sessione vale 7 giorni
  dall'ultimo uso (D505).
- Recupero da terminale (server spento o acceso): `python -m app.users passwd <nome>` e `python -m app.users activate <nome>`
  (es. Master disattivato per errore). `python -m app.users list` mostra anche gli account disattivati.

## 8. Limiti noti

- Limite dei tentativi di login e tetti di diario/richieste sono nel processo: un solo worker, si azzerano al riavvio.
- Dipendenze aggiornate il 21/11/2026 (FastAPI 0.162.2, starlette 1.10.0: corrette CVE-2025-62727 e CVE-2025-54121).
  bcrypt resta 4.2.1: la 5.0 rifiuta le password oltre 72 byte invece di troncarle, da valutare a parte.
- Nessun limite di frequenza oltre al login e ai tetti per utente (30 richieste al giorno, 1.000 pagine di diario).
