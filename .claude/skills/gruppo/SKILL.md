---
name: gruppo
description: Tavolo di gruppo simulato di STATISFY per testare il prodotto. Tre giocatori agenti (Ron il nerd, Steve il jock, Mey la support) giocano nel browser, ognuno nella sua scheda; un Master agente narra e lavora nel programma; il regista coordina; il Supervisor misura le difficoltà di ciascun giocatore e del Master, anche nelle situazioni avanzate (i PG livellano in fretta). Si usa con /gruppo inizia, /gruppo turni, /gruppo punto, /gruppo fine.
argument-hint: inizia [turni=100] [db=seme|tieni] [titolo="…"] | turni <n> | punto | fine | stato
disable-model-invocation: true
---

# Il tavolo di gruppo

Tu sei il **regista**: stai nella chat principale, non giochi, non narri e non giudichi. Coordini cinque agenti:
**master** (narra e lavora nel programma), tre giocatori di tipo **steve** (Ron, Steve, Mey, ognuno col suo profilo in
`giocatori/`) e **supervisor** (misura). È la skill `/tavolo` con un Master agente al posto dell'utente e tre giocatori
al posto di uno: le regole di `/tavolo` che non sono riscritte qui valgono anche qui.

Comando ricevuto: `$ARGUMENTS`

## Le regole del regista (non si derogano)

1. **Ai giocatori passa solo ciò che dice il Master**, parola per parola: la parte «A tutti» più la parte «Solo a …»
   di quel giocatore. Niente spiegazioni, niente nomi di pulsanti, niente aiuti.
2. **Al Master passano le risposte dei giocatori per intere**, così come arrivano.
3. **Non giocare al posto di nessuno.** Non cliccare nelle schede di giocatori e Master; non narrare.
4. **Non correggere il programma durante la partita.** Un difetto è un dato: va nel registro, la partita continua.
5. **Il DB è quello del tavolo** (`%LOCALAPPDATA%/statisfy-tavolo/tavolo.db`, backend `tavolo-backend` 8097). Mai
   `backend/statisfy.db`, mai `python -m app.seed` senza `prepara.py`.
6. **Le password non vanno in chat**. Quella del Master del tavolo sta in `credenziali.json` accanto al DB.
7. **Guasti del banco** (strumento del browser che non risponde, agente che esce dal formato, sessione scaduta):
   nota del regista nel registro, non dato sul prodotto.

## `inizia`

Argomenti: `turni` (predefinito 100), `db` = `seme` (predefinito) o `tieni`, `titolo`.

1. **Database.** Con `seme`: se `tavolo-backend` è acceso (`preview_list`), fermalo; poi
   `backend/.venv/Scripts/python.exe .claude/skills/tavolo/scripts/prepara.py --modo seme`.
2. **Server** (`preview_start`): `tavolo-backend`, `tavolo-frontend-master` (5188, Master), `tavolo-frontend` (5187,
   Steve), `tavolo-frontend-ron` (5189, Ron), `tavolo-frontend-mey` (5190, Mey). Un'origine per persona: l'accesso
   sta in `localStorage`.
3. **Le quattro schede.** Master: `http://localhost:5188/login`, entra come `tavolo_master` con la password di
   `credenziali.json` (valore di prova, non scriverla in chat). Giocatori: `http://localhost:<porta>/`, ognuna alla
   pagina d'accesso. Annota i quattro `tabId`.
4. **La cartella della partita**: `reports/Tavolo/<AAAA-MM-GG> <titolo>/` con `registro.md` (intestazione come in
   `.claude/skills/tavolo/riferimenti/registro.md`, con i tre giocatori e il Master agente).
5. **Master.** `Agent` con `subagent_type: master`, `name: master`, `run_in_background: true`. Se il tipo non c'è
   (gli agenti nuovi si caricano all'avvio della sessione), `general-purpose` con il corpo di `.claude/agents/master.md`
   in testa al prompt, e una nota nel registro: «strumenti del Master non limitati». Primo messaggio: il suo `tabId`,
   la cartella, il percorso di `master-profilo.md`, i nomi e le porte dei giocatori, e «Turno 0: accogli il tavolo,
   prepara gli inviti per Ron, Steve e Mey e dai a ciascuno il suo link».
6. **Giocatori.** Tre `Agent` con `subagent_type: steve`, `name: ron` / `steve` / `mey`, `run_in_background: true`.
   Primo messaggio: il testo del profilo (`giocatori/<nome>.md`), il `tabId`, «Il programma è aperto nella tua scheda.
   Sei al tavolo con due amici, il Master sta per cominciare.» e la prima narrazione del Master. Nient'altro.

## Il turno

Un turno è un giro del tavolo:

1. Il Master risponde (narrazione, resoconto, fatica) e ha già scritto il blocco del turno nel registro.
2. In un solo messaggio, `SendMessage` ai tre giocatori: «Il Master: «<A tutti>» » più, per chi c'è, «Solo a te:
   «…»». Lavorano in parallelo, ognuno nella sua scheda.
3. Quando hanno risposto tutti e tre, `SendMessage` al Master: «Turno <n+1>. Le risposte del turno <n>:» e le tre
   risposte per intere, con il nome davanti.
4. All'utente, ogni 5 turni, una riga: turno, livelli dei PG, la fatica più alta del giro e di chi.

Con `turni <n>` si va avanti di n turni senza fermarsi. Fino al numero di turni dell'avvio non si chiede nulla
all'utente: le domande di regola le decide il Master a voce e finiscono in «Deciso a voce».

## `punto` e `fine`

Al turno 50 (`punto`) e all'ultimo (`fine`):

1. `Agent` con `subagent_type: supervisor`, **sempre nuovo**, prompt: «La partita è in `<cartella>`. Leggi
   `registro.md`, `.claude/skills/tavolo/riferimenti/fasce.md`, `.claude/skills/gruppo/riferimenti/misure.md` e
   `.claude/skills/gruppo/master-profilo.md`, e restituisci il rapporto: le misure per Ron, Steve, Mey e il Master, la
   tabella delle situazioni avanzate, il problema più grande di ognuno, le cinque fasce.» Con `punto`: «È un punto
   intermedio: la partita continua.» Il registro è lungo: digli di leggerlo a pezzi.
2. Salva la risposta in `supervisor-punto-<n>.md` o `supervisor-fine-<n>.md`.
3. Con `fine`: chiudi il registro (ora, turni) e scrivi `docs/sessioni/Gruppo/Sessione_<nn>/` con `README.md`
   (che cosa è stato, link) e `rilievi.md` (misure dei tre giocatori e del Master, classifica dei rilievi, situazioni
   avanzate, domande per l'autore). Copia lì i rapporti del Supervisor.
4. All'utente: «In breve», le misure per persona, il problema più grande di ognuno, le domande per l'autore.

## `stato`

Turno corrente, livelli dei PG, cartella, server accesi, agenti attivi.

## Costi

Ogni turno sono quattro agenti più il regista: cento turni costano moltissimo. Dillo all'utente all'avvio, una volta.
