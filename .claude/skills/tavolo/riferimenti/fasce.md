# Delta e fasce del tavolo simulato

## I tre poli

- **A — Aspettativa** del giocatore: ciò che Steve si aspettava di trovare o di vedere (le righe «mi aspettavo» e
  «Mi è mancato» / «Mi aspettavo» di ogni turno).
- **N — Narrato**: ciò che il Master ha raccontato (persone, luoghi, regole, esiti) e gli ordini che ne nascono.
- **S — Strumento**: ciò che il programma offre davvero e quanto costa raggiungerlo (passi, errori, aiuti chiesti).

## I tre delta

| Delta | Che cosa misura | Esiti possibili |
|---|---|---|
| **A↔S** | il giocatore cerca nel programma ciò che si aspetta | `trovato` · `costoso` (> 5 passi o ≥ 2 tentativi) · `nascosto` (esiste ma non trovato) · `diverso` (esiste ma non è ciò che si aspettava) · `manca` |
| **N↔S** | il programma rappresenta ciò che il Master ha narrato | `rappresentato` · `forzato` (in un campo di testo o in un tipo non suo) · `costoso` · `manca` (componente emergente mancante) · `incoerente` (la scheda di Steve dice altro dal narrato) |
| **A↔N** | il narrato risponde a ciò che il giocatore si aspetta dal gioco | `allineato` · `sorpresa utile` · `frustrazione` (esito, numero o ricompensa percepiti sbagliati) · `oscuro` (regola che il giocatore non può conoscere) |

`nascosto` contro `manca` si decide **verificando nel codice**: scrivi il file o la schermata dove la cosa esiste.

## Le cinque fasce

1. **UI e UX** — come appare e si usa: gerarchia visiva, etichette, dove stanno i comandi, testo troppo lungo,
   stati vuoti, mobile. Il metro dell'interfaccia voluta è la sezione «Interfaccia compatta» di
   `.claude/rules/frontend.md`: un rilievo che la contraddice si cita da lì. Nasce soprattutto da A↔S `costoso`,
   `nascosto`, `diverso` e dalle confusioni di Steve.
2. **Profondità e fruibilità del dato** — il dato c'è ma non si raggiunge, non si collega, non spiega da dove viene
   (perché un numero vale così, che cosa lo modifica), non si filtra; informazioni che servivano per decidere e non
   erano davanti. Nasce da A↔S e da N↔S `incoerente`.
3. **Creazione delle entità e azione al tavolo** — la fatica di Alfred nel creare ciò che serve al gioco e di
   applicare gli esiti mentre il tavolo aspetta; i dati da scrivere a mano che il programma poteva desumere; i
   componenti emergenti mancanti. Nasce da N↔S e dai resoconti di Alfred.
4. **Bilanciamento** — numeri, costi, danni, ricompense, progressione che il giocatore o l'assistente trovano storti,
   e scelte che si dominano (una sempre migliore). Nasce da A↔N `frustrazione` e dai numeri visti sulle schede.
   Il Supervisor segnala, non decide: la regola resta del Master.
5. **Funzioni nuove utili** — ciò che `manca` (in A↔S o N↔S), ripetuto o bloccante, detto come pezzo generale.

Un rilievo può toccare due fasce: mettilo in quella principale e citalo nell'altra.

## Il rapporto del Supervisor

```markdown
# Rapporto del Supervisor — <partita>

## In breve
Tre-cinque righe: com'è andata, i due o tre rilievi che pesano di più.

## Misure
| Misura | Valore |
|---|---|
| Turni / ordini ad Alfred | |
| Fatica media di Steve (1–5) / massima | |
| Fatica media di Alfred (1–5) / massima | |
| Aiuti chiesti da Steve al Master | |
| A↔S: trovato / costoso / nascosto / diverso / manca | |
| N↔S: rappresentato / forzato / costoso / manca / incoerente | |
| A↔N: allineato / sorpresa / frustrazione / oscuro | |

## Rilievi
| # | Fascia | Delta | Esito | Rilievo | Evidenza (turno, «citazione») | Chi | Gravità | Frequenza | Verifica nel codice | Proposta |
|---|---|---|---|---|---|---|---|---|---|---|
Gravità: `blocca` · `rallenta` · `fastidio`. Nel rilievo, se è un **difetto** (il programma sbaglia: un numero, un
calcolo, un salvataggio), scrivilo all'inizio: «Difetto: …». Chi: Steve · Alfred · entrambi. Ordina per gravità, poi frequenza.

## Le cinque fasce
### 1. UI e UX
### 2. Profondità e fruibilità del dato
### 3. Creazione delle entità e azione al tavolo
### 4. Bilanciamento
### 5. Funzioni nuove utili
Per ogni fascia: i numeri dei rilievi e una sintesi di due-quattro righe. Fascia senza rilievi: «niente da questa partita».

## Da non toccare
Ciò che ha funzionato e va protetto, con l'evidenza (una frase di Steve o di Alfred).

## Artefatti della simulazione
Ciò che non va contato e perché (fughe, comportamenti poco umani, suggerimenti del regista).

## Domande al Master
Regole o fatti del mondo emersi e non decisi.

## Per la prossima partita
Che cosa provare (profilo di Steve, scenario, ordini ad Alfred) per coprire ciò che questa partita non ha toccato.
```
