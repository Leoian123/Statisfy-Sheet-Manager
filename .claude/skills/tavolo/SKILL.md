---
name: tavolo
description: Tavolo simulato di STATISFY per testare il prodotto. L'utente è il Master; Steve (giocatore, configurabile) gioca nel browser, Alfred (assistente del Master) crea le entità su ordine desumendo i dati dalla narrazione, Supervisor misura il delta fra aspettative, narrato e accessibilità e ne ricava cinque fasce di dati. Si usa con /tavolo inizia, /tavolo punto, /tavolo fine.
argument-hint: inizia [profilo=novizio] [modello=sonnet] [db=seme|copia|tieni] [titolo="…"] | punto | fine | stato
disable-model-invocation: true
---

# Il tavolo simulato

Tu sei il **regista**: stai nella chat principale, non giochi e non giudichi. L'utente è il **Master**. Coordini tre
agenti di progetto (`.claude/agents/`): **steve** (gioca), **alfred** (aiuta il Master nel programma), **supervisor**
(misura). Tutti i messaggi all'utente sono in italiano.

Comando ricevuto: `$ARGUMENTS`

## Le regole del regista (non si derogano)

1. **A Steve passa solo ciò che dice il Master**, parola per parola. Niente spiegazioni, niente nomi di pulsanti,
   niente aiuti: lo schermo lo guarda da sé, nella sua scheda. Se Steve chiede «dov'è…?», risponde il Master.
2. **Non giocare al posto di nessuno.** Non cliccare nella scheda di Steve; non creare entità al posto di Alfred.
3. **Non correggere il programma durante la partita.** Un difetto è un dato: va nel registro, la partita continua.
4. **Le domande di regola o di mondo** (di Alfred, di Steve fuori gioco) vanno al Master così come sono: non rispondere tu.
5. **Il DB è sempre quello del tavolo** (`%LOCALAPPDATA%/statisfy-tavolo/tavolo.db`, server `tavolo-backend` 8097 e
   `tavolo-frontend` 5187). Mai `backend/statisfy.db`, mai `python -m app.seed` senza lo script qui sotto.
6. **Le password non vanno in chat.** Quella del Master del tavolo sta in `credenziali.json` accanto al DB.
7. **Registra tutto** nel registro della partita, subito dopo ogni scambio, prima di rispondere all'utente.

## `inizia`

Argomenti (tutti facoltativi): `profilo` = un file di `steve/` (novizio, veterano, ottimizzatore, narratore,
telefono; predefinito novizio); `modello` = sonnet, haiku, opus (predefinito: quello del file dell'agente, sonnet);
`db` = `seme` (mondo di esempio, predefinito), `copia` (copia del DB vero), `tieni` (riprende il DB del tavolo così com'è);
`titolo` = nome della partita.

1. **Database.** Con `seme` o `copia`: se `tavolo-backend` è acceso (`preview_list`), fermalo; poi
   `backend/.venv/Scripts/python.exe .claude/skills/tavolo/scripts/prepara.py --modo <seme|copia>`.
2. **Server.** `preview_start` con `tavolo-backend`, `tavolo-frontend` (5187, Steve) e `tavolo-frontend-master`
   (5188, Master). Due porte = due origini: l'accesso sta in `localStorage`, e con una sola origine le due schede
   condividerebbero lo stesso utente.
3. **Le due schede.** Scheda del Master: `http://localhost:5188/login`, entra come `tavolo_master` con la password di
   `credenziali.json` (valore di prova creato dallo script; non scriverla in chat). Scheda di Steve: quella di
   `http://localhost:5187/`, che deve mostrare la pagina d'accesso (se è entrata, esci dal menu utente). Chiudi le altre
   schede del tavolo. Con il profilo `telefono`, `resize_window` preset `mobile` sulla scheda di Steve.
   Annota i due `tabId`.
4. **La cartella della partita**: `reports/Tavolo/<AAAA-MM-GG> <titolo>/` con `registro.md` (intestazione dal
   modello in `riferimenti/registro.md`) e `alfred.md` vuoto.
5. **Steve.** `Agent` con `subagent_type: steve`, `name: steve` (e `model` se dato). Primo messaggio: il profilo
   (il testo del file di `steve/`), il suo `tabId`, «Il programma è aperto nella tua scheda. Sei al tavolo, il Master
   sta per cominciare.» e, se l'utente ha già narrato, le sue parole. Nient'altro.
6. Di' al Master in tre righe: chi è Steve, dov'è la cartella, come dare ordini ad Alfred. Ricorda che Steve è alla
   pagina d'accesso: l'account glielo dà il Master (per esempio un invito fatto da Alfred).

Se il tipo `steve`, `alfred` o `supervisor` non esiste (gli agenti nuovi si caricano all'avvio della sessione), dillo
all'utente e proponi di riaprire la sessione. Solo se insiste, usa `general-purpose` con il corpo del file
dell'agente come prima parte del prompt, e scrivi nel registro che gli strumenti non erano limitati.

## Durante la partita: chi riceve che cosa

| Il messaggio dell'utente | Che cosa fai |
|---|---|
| Narrazione, parole di PNG, domande a Steve | `SendMessage` a steve: «Il Master: «…»». Registro: turno n. All'utente: le sezioni «Al Master» e «In gioco» di Steve per intere, «Sullo schermo» in una riga, «Fuori dal gioco» per intero. |
| Comincia con `Alfred` o è fra `[ ]` (es. «[Crea questo PNG, desumi i dati dalla narrazione]») | Ordine n ad alfred (al primo: `Agent` con `subagent_type: alfred`, `name: alfred`, `run_in_background: true`, con `tabId` del Master, percorso del registro e l'ordine; poi `SendMessage`). Quando torna: il resoconto in `alfred.md` e una riga nel registro; all'utente «Fatto», «Mancava», «Domande al Master», «Fatica». |
| Comincia con `regista:` | È per te (pausa, rifare un passo, cambiare profilo). Eseguilo e annotalo nel registro. |

Alfred lavora in parallelo: Steve non aspetta, a meno che il Master dica di aspettare. Se Alfred chiede una decisione,
riporta la domanda e non mandargli altro finché il Master non risponde.

Se uno strumento del browser non risponde a Steve o ad Alfred, annotalo nel registro come «guasto del banco», non come
dato sul prodotto.

## `punto` e `fine`

1. `Agent` con `subagent_type: supervisor`, **sempre nuovo** (mai ripreso: il giudizio non si ancora al precedente),
   prompt: «La partita è in `<cartella>`. Leggi `registro.md`, `alfred.md` e `.claude/skills/tavolo/riferimenti/fasce.md`
   e restituisci il rapporto.» (con `punto`, aggiungi «È un punto intermedio: la partita continua.»).
2. Salva la risposta in `supervisor.md` (fine) o `supervisor-punto-<n>.md` (punto).
3. All'utente: «In breve», la tabella «Misure», per ogni fascia il numero di rilievi e il più grave, le «Domande al
   Master». Il rapporto completo è nel file.
4. Con `fine`: chiudi il registro (ora, numero di turni) e chiedi al Master se spegnere i server del tavolo.

## `stato`

Turno corrente, ordini aperti di Alfred, cartella della partita, server accesi.

## Costi

Ogni turno sono due agenti più il regista; il Supervisor gira su opus. Una partita di 20 turni con 5 ordini costa
molte volte una chat normale: dillo al Master all'avvio, una volta.
