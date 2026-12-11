# STATISFY — come si lavora qui

Gestionale web del gioco di ruolo STATISFY: backend FastAPI + SQLAlchemy + SQLite in `backend/`, frontend React +
Vite + TypeScript in `frontend/`. Chi ha ragione (autore, decisioni, codice) e dove cercare lo dice la guida
importata al §4.

## 1. Perimetro

- Si lavora **solo dentro questa cartella**. Se una cosa qui non c'è, lo si dice: non la si cerca in altre cartelle
  o in altri progetti dell'utente.
- Il livello LLM (un modello che fa da Master, il Forum) **non si costruisce finché l'utente non lo dice**: prima si
  chiudono i punti aperti.
- Lingua: italiano in ogni testo per l'utente (risposte, riepiloghi, domande), nei documenti, nell'interfaccia, nei
  messaggi di commit. I brief per i subagenti possono essere in inglese.

## 2. Grammatica e contenuti

**La grammatica** sono i pezzi del motore: abilità passiva, abilità attiva, status, condizione, innesco,
modificatore, durata, concessione, formula, e i loro elenchi chiusi (comportamenti, operazioni e eventi di `mech`,
nomi dei flag). Cambia solo con il codice e ha **una fonte sola**.
**I contenuti** sono tutto ciò che il mondo contiene e tutti i numeri delle regole: voci del catalogo, valori in
`regola`, formule, seme. Li scrive il Master come dati, e il motore li applica senza saperne il nome.

- Giusto (grammatica): `mech.EVENTS` è definito una volta (`backend/app/mech.py:34`) e validato lì; chi ne ha bisogno lo
  importa. Le posizioni sono `rules.POSITIONS`, e l'asse della distanza che «sposta» percorre ne è una parte
  (`rules.DISTANZE`), non un secondo elenco (D524).
- Sbagliato (grammatica), com'era prima di D528: gli atteggiamenti dei PNG erano `png/dati.ATTEGGIAMENTI` (`backend/app/png/dati.py:47`) e di
  nuovo, scritti a mano, nelle regole di partenza di `backend/app/regole.py` e in `frontend/src/lib/png.ts`: se ne
  cambiava uno, gli altri no. Ora `regole.py` li importa e il frontend li riceve.
- Giusto (contenuto): le statistiche derivate sono voci del catalogo con la formula come dato (D412); la durata del
  turno è la regola `turno_secondi`, e il frontend la riceve dal server (D524).
- Sbagliato (contenuto), com'era prima di D535: le razze dell'ambientazione che il wizard proponeva erano testi nel
  codice (`rules.RACE_TEMPLATES`), invece che voci del catalogo delle razze. Ora sono voci.

**Vocabolari del motore e vocabolari del mondo.** Un vocabolario del motore è chiuso: il motore ha un ramo di codice
per ogni valore, quindi sta in Python, in un punto solo, e il frontend lo riceve dal server invece di ricopiarlo. Un
vocabolario del mondo è aperto: ogni valore è una voce del catalogo con il suo id, e il Master ne aggiunge senza
toccare il codice.

- Giusto (motore): i nomi dei flag sono `catalogo.FLAGS` (`backend/app/catalogo.py:38`), validati in un solo punto; i
  vocabolari che il client mostra gli arrivano con i nomi da `app/vocabolari.py` (`GET /api/rules`, D524).
- Sbagliato (motore), com'era prima di D528: i testi della Forgia ricopiavano i numeri delle regole («Mana = 10 × L ×
  (L+1)»), che il Master può cambiare. Ora li leggono con `regola(…)` di `frontend/src/lib/vocabolari.ts`.
- Giusto (mondo): il tipo di relazione fra regni e il tipo di legame della mappa sono voci del catalogo
  (`tipo_relazione`, `tipo_legame`), indicate per id.
- Sbagliato (mondo), com'era prima di D535: i tipi di skill del wizard della Forgia erano un elenco nel codice
  (`rules.SKILL_TYPES`), mentre le categorie di skill erano già voci del catalogo (`categoria_skill`). Ora il wizard
  sceglie quelle, per id.

## 3. Prima di aggiungere una colonna, una costante, un enum o un tipo

Rispondi in ordine; la prima risposta «sì» decide.

1. **Indica un'entità del mondo** (abilità, status, classe, razza, oggetto, regno, PNG…)? → un id con la sua FK verso
   il catalogo o la tabella dell'entità. Mai il nome, mai una stringa come «pg:3», mai un id dentro un JSON se può
   essere una colonna. Se l'entità non ha ancora un id e un catalogo, proponi l'entità: niente ripieghi a testo.
2. **È un numero o una scelta che il Master potrebbe voler cambiare?** → una riga in `regola` o una voce del catalogo,
   con un valore di partenza provvisorio (D26). Mai una costante nel codice.
3. **Vale solo per un tipo, un nome o una fonte** («per gli scudi», «per le specializzazioni»)? → niente colonna né
   ramo: si scrive con i pezzi (una condizione dell'abilità, una concessione, un parametro). Se i pezzi non bastano,
   **manca un pezzo**: chiedi quale, non «che cosa deve succedere in questo caso» (D112, D119).
4. **È grammatica del motore?** → se esiste già, importala da dove sta; se è nuova, chiedi prima di scriverla.
5. **Si lega a un portatore** (PG, PNG, esemplare)? → una colonna `portatore_id` verso `portatore` (D522, D522-T), che
   ammette ogni portatore. Tipi, classi ed etichette stanno in `backend/app/portatore.py`.
6. **È un tipo TypeScript?** → rispecchia ciò che il server manda; non ridefinire tipi, etichette o elenchi che il
   server già fornisce.
7. **Nessuna delle precedenti** → è un dettaglio tecnico: vedi l'albero qui sotto.

### Chiedere o decidere da solo

| La scelta riguarda… | Che cosa fai |
|---|---|
| il tuo modo di lavorare (strumenti, ordine dei passi, subagenti) | Decidi: la strada che porta al risultato con meno fatica. Non chiedere. |
| un valore che il Master può cambiare dall'interfaccia | Usa un valore di partenza, annotalo come seme provvisorio (D26), vai avanti. Non chiedere. |
| un dettaglio innocuo: comportamento identico, facile da disfare, nessun modello nuovo | Decidi e annotalo in una riga in «Scelte tecniche» di `DECISIONI_TECNICHE.md` (D31). |
| una regola del gioco, il modello dei dati, un vocabolario chiuso, un'entità o un campo nuovo | **Chiedi prima di scrivere il codice**, dicendo che cosa cambia e che cosa diventa difficile da disfare. Nel dubbio, è questo caso. Precisa D31 (parole dell'utente, 27/11). La risposta dell'autore va in `DECISIONI_GAME_DESIGN.md` se è una regola, in `DECISIONI_TECNICHE.md` se è il modo di realizzarla. |

Se l'utente è assente e ha chiesto di andare avanti, per l'ultima riga segui questa scala:
1. cerca un precedente nelle decisioni e nel codice, e citalo;
2. trasforma la scelta in un dato;
3. scegli l'opzione più economica da disfare;
4. scrivi «Da confermare» in `DECISIONI_TECNICHE.md`, con l'alternativa e il costo del cambio;
5. un numero di regola irreversibile, che tocca il bilanciamento e non ha precedenti, resta vuoto con «Da decidere».

### Dove si scrive una decisione

| Che cosa | Dove |
|---|---|
| che cos'è il gioco: quali pezzi esistono e che cosa fanno, chi decide, che cosa succede al tavolo | `docs/migrazione/DECISIONI_GAME_DESIGN.md`. La scrive solo l'autore; niente riferimenti all'implementazione. |
| come il programma lo realizza: come i dati sono salvati e validati, revisioni, rotte, interfaccia, test | `docs/migrazione/DECISIONI_TECNICHE.md`, citando le decisioni di game design da cui viene. |
| come si lavora | Qui, in una riga. Il testo intero sta in «Processo» di `DECISIONI_TECNICHE.md`. |
| ciò che mostra senza decidere (mappe, schemi, prototipi) | Un artefatto (§6). |

- **I numeri non cambiano.** Una decisione nuova prende il numero successivo comune ai due file; l'indice è
  `docs/migrazione/DECISIONI.md`. I rimandi «superata da» valgono fra i due file.
- **Il testo di una decisione non si riscrive.** Una decisione che mescola le due cose si divide: la parte di game
  design tiene il numero, la parte tecnica diventa `Dn-T` e la cita.

### Decisioni di processo

- **D14**: un'entità alla volta, seguendo le dipendenze. Il programma funziona con un Master umano, senza un LLM.
- **D26-P**: un valore che il Master cambia dall'interfaccia non si chiede. Si usa come seme provvisorio.
- **D31**: si chiedono le regole del gioco. Le scelte di costruzione le prende chi implementa (vedi la tabella
  qui sopra).
- **D119-P**: «che cosa deve succedere in questo caso?» non si chiede. Si chiede solo quale pezzo manca.
- **D365**: il pet in combattimento sta nel passo 2 dei famigli, dopo la visione (D354).
- **D460**: le domande ancora aperte per l'autore stanno in `docs/migrazione/DOMANDE_IN_SOSPESO.md`.

## 4. I principi

La guida qui sotto è la fonte unica dei principi (una riga ciascuno, con l'ID della decisione), del vocabolario, di
chi ha ragione e di quando una decisione è chiusa. Il dettaglio di ogni principio è nella decisione citata (indice: `docs/migrazione/DECISIONI.md`);
le regole come valgono oggi in `docs/migrazione/REGOLE/`.

@docs/migrazione/GUIDA_PER_LE_CONVERSAZIONI.md

## 5. Comandi

Tutti da `backend/` salvo dove è scritto; l'ambiente è `backend/.venv`.

**Il DB vero** è `backend/statisfy.db` e lo usa il server dell'utente. Ogni comando che apre un DB (seed, reset,
script, prove a mano) va con `STATISFY_DB_URL` puntato su un file di prova fuori da `backend/`. Mai
`--anche-il-db-vero`. Il server, a ogni avvio, migra il DB vero all'ultima revisione su disco (con una copia di
sicurezza): una revisione scritta arriva sul DB vero al primo riavvio, bozze comprese.

| Cosa | Comando |
|---|---|
| Test backend | `.venv\Scripts\python -m pytest -q -n auto`; con poca CPU `-n 2`; un solo test senza `-n` |
| Controllo dei tipi del frontend | da `frontend/`: `npx tsc -b` (non `tsc --noEmit -p .`, che non controlla nulla) |
| Test del frontend | da `frontend/`: `npm test` |
| Applicare le migrazioni | `STATISFY_DB_URL=… .venv\Scripts\python -m migrations` |
| Verificare un DB | `STATISFY_DB_URL=… .venv\Scripts\python -m migrations verifica` |
| Nuova revisione | dopo `app/models.py`: `.venv\Scripts\python -m alembic revision --autogenerate -m "…" --rev-id <numero successivo>`, poi rileggi il file |
| Rigenerare lo schema documentato | `.venv\Scripts\python -m scripts.schema_md` (dopo ogni revisione che cambia lo schema) |
| Riscrivere il seme | `.venv\Scripts\python -m scripts.seme_json` (dopo una modifica al seed) |
| Rigenerare il contratto col frontend | dopo una modifica ai modelli di risposta (`app/risposte`): `STATISFY_DB_URL=… .venv\Scripts\python -m scripts.openapi_json`, poi da `frontend/`: `npm run tipi` |
| DB di prova da zero | `STATISFY_DB_URL=sqlite:///C:/…/prova.db .venv\Scripts\python -m app.seed --reset` |
| Server di sviluppo | `.claude/launch.json`: `backend` (8000) e `frontend` (5174) |

Dettagli dei test in `docs/TEST.md`; avvio e struttura nel `README.md`.

**Ramo e consegna.**
- Lavora sul ramo in cui ti trovi. Non creare, cambiare o unire rami, e non fare push, senza l'ok esplicito
  dell'utente. I commit locali vanno bene quando il lavoro è verificato.
- Un subagente che scrive codice lavora nel suo worktree. Nei worktree `frontend/node_modules` è un collegamento
  (junction) alla cartella principale: prima di `git worktree remove` staccalo con
  `(Get-Item -LiteralPath <percorso> -Force).Delete()`, o git cancella il `node_modules` vero. Se succede:
  `npm install` in `frontend/` della cartella principale.
- Nei brief ai subagenti ripeti le regole del DB vero e i comandi qui sopra.

## 6. Artefatti

Un artefatto **mostra, non decide**: una mappa, uno schema, un prototipo, una pagina pubblicata. Le regole per
scriverne uno:
- **Dove.** Sta in `docs/artefatti/`, con una riga nel registro `docs/artefatti/ARTEFATTI.md` (colonne: ID, data,
  tema, tipo, revisione, decisioni, stato, file). Un artefatto esterno, per esempio una pagina pubblicata, entra nel
  registro come link.
- **Numero.** L'ID è `Axxx`, assegnato in ordine di data.
- **Intestazione.** In testa al file c'è un commento HTML (in un file svg, un commento XML):
  ```
  <!-- ARTEFATTO
  id: A001
  tipo: stato # stato | soluzione | confronto
  stato: attuale # attuale | proposta | accettato → Dxxx | realizzato | superato da Axxx
  data: AAAA-MM-GG
  ramo: …
  revisione_schema: …
  coppia: — # per una «soluzione»: lo «stato» che risolve
  decisioni: [Dxxx, …]
  lato: tecnica # game design | tecnica | entrambi
  -->
  ```
- **Valori mancanti.** Se data, ramo o revisione non si ricavano, scrivi «sconosciuta».
- **Il contenuto non si modifica.** Un artefatto esistente non si riscrive: se le cose cambiano, se ne fa uno nuovo
  e il vecchio diventa «superato da».
- **Accettato.** Una proposta accettata cambia stato in «accettato → Dxxx», e la decisione sta nel suo file.
