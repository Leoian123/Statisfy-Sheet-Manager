# Passo 6b — Status addosso, durate in secondi, creature come esemplari

Applica [SCHEMA.md](../SCHEMA.md) §4.6 e §4.6b e [DECISIONI.md](../DECISIONI.md) D4, D12, D15, D19 e la scelta tecnica 14. Le scelte di costruzione sono le righe 100–121 di «Scelte tecniche». Completa il passo 6: il [6a](PASSO6A.md) aveva portato gli status nel catalogo.

**Dentro un singolo scontro non cambia nulla**: stessi numeri, stesso registro (verificato sui dati reali, vedi sotto). Cambia ciò che è scritto in «Cosa cambia al tavolo», ed è tutto già deciso (SCHEMA §12, punti 4–6).

## Cosa è stato migrato

- **Tabelle nuove** (revisione `0009`): `status_istanza` (gli status addosso a qualcuno), `creatura` (le voci del bestiario) e `creatura_istanza` (i singoli esemplari).
- **Tabella cambiata**: `pg_risorsa` ha in più il portatore «creatura», per i PV degli esemplari. Le righe esistenti sono rimaste identiche.
- **Dati**: nessuno da trasformare.
  - Gli status vivevano solo negli scontri; quelli chiusi sono istantanee e non sono stati toccati.
  - Nessun incontro salvato aveva creature da convertire.
  - Bestiario ed esemplari nascono vuoti: si riempiono quando una creatura entra in uno scontro.

## Cosa fa ora il programma

- **Uno status addosso è una riga salvata**, legata allo status del catalogo e a chi lo porta: PG, PNG o creatura. Il database rifiuta una riga senza portatore o con due.
- **Tre sole operazioni la scrivono**: applica, rimuovi, modifica (allunga, accorcia, rendi perenne, cambia gli stack). Stanno in un modulo solo, `backend/app/status_istanze.py`.
- **Il Master le usa su chiunque, in qualunque momento.** Lo status si sceglie dal catalogo; un nome che non c'è viene rifiutato.
- **Le durate sono in secondi.** In combattimento si mostrano in turni (6 secondi = 1 turno). Una sola funzione le fa scalare, dentro e fuori dagli scontri. I perenni non scadono mai.
- **Lo scontro lavora su una copia** degli status: la rilegge dalle righe salvate prima di ogni azione e riporta le differenze dopo, nello stesso salvataggio. Se il salvataggio dello scontro fallisce non resta scritto nulla.
- **Ogni creatura di uno scontro è un esemplare salvato** di una voce del bestiario, con i suoi PV e i suoi status.
  - Il nome scritto nella riga dell'incontro diventa una voce in un punto solo: si cerca per nome o alias, altrimenti nasce come abbozzo (D6).
  - Sulla plancia la creatura resta «n1», «n2»…
- **Le evocazioni** restano nello stato dello scontro fino al passo 7.
- **Le combinazioni (D12)** indicano chi porta gli status con il suo id e possono nascere anche fuori dagli scontri.

## Cosa cambia al tavolo

1. **Gli status restano addosso dopo lo scontro** (SCHEMA §12, punto 4).
   - Chi chiude lo scontro con «Scudo, 3 turni» lo ha ancora.
   - Nello scontro successivo entra con gli status che ha: un PG rimasto «Stordito» salta il primo turno.
2. **Il tempo li fa scadere anche fuori dagli scontri.** «Il tempo passa» dell'Area Master toglie i secondi a tutti gli status a tempo dei PG scelti, in qualsiasi contesto. Il risultato elenca gli status terminati, e il PG riceve una riga nel registro.
3. **Anche la «Fine turno» della plancia di un PG è tempo che passa**: i suoi status perdono 6 secondi. Gli effetti scritti a mano e le ricariche restano in turni, come prima.
4. **Il Master dà uno status in qualunque momento** (SCHEMA §12, punto 5). Plancia di gioco del PG, sezione Combattimento → **«Status addosso»**:
   - «+ Applica status»: status del catalogo, durata (turni, minuti, ore, giorni o perenne) e intensità;
   - la matita cambia durata e stack, la ✕ toglie lo status;
   - il giocatore vede l'elenco ma non lo può cambiare. Passando sopra a uno status si leggono descrizione e durata.
5. **Valgono le regole dello scontro anche fuori**: stack che si sommano, 3 Gelo → Congelato, chi è rivelato non diventa invisibile.
6. **Le combinazioni nascono anche fuori dagli scontri** (SCHEMA §12, punto 6). Per un PG la richiesta si può accettare anche dopo la chiusura dello scontro.
7. **Uno status dato o tolto dal Master a scontro aperto** compare nello scontro alla prossima azione (come già le risorse cambiate dalla plancia).

Tutto il resto è identico.

## Cosa non cambia (e resta da decidere)

- **«Usa abilità» dalla scheda** trasforma ancora gli status in «effetti» della plancia.
- **Fuori dagli scontri uno status non fa danno né cura**: scade e basta.
- **Morte, rinascita e «Nuovo scontro»** della plancia non toccano gli status addosso.

Sono domande sulle regole: [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 6b».

## Verifica sui dati reali (24/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura. Il DB reale non è stato modificato.

1. **Base comune**: una copia portata alla revisione `0008` con il programma di prima; a Kelvin ed Eric le 32 abilità di prova del passo 6a.
2. **Prima**: una copia della base, con il programma di prima.
3. **Dopo**: un'altra copia della base, portata da `0008` a `0009` con il programma nuovo; `python -m migrations verifica` risponde «Tutto a posto».
4. **Da zero**: una copia intatta (il DB reale è senza revisione) portata fino a `0009`: «Tutto a posto»; 25 righe di risorse come prima, tabelle nuove vuote.

Stessi copioni del passo 6a, con i tiri del server a seme fisso:

| Risposte | Quante | Differenze |
|---|---|---|
| Regole (`/api/rules`) | 1 | 0 |
| Opzioni della Forgia | 1 | 0 |
| Elenco e schede dei personaggi | 1 + 8 | 0 |
| Abilità usabili dalla scheda | 8 | 0 |
| Simulatore (ogni PG, con e senza bonus ai danni) | 16 | 0 |
| Uso di un'abilità dalla scheda (anteprima e uso) | 20 | 0 |
| Scontro dalle API: 58 passi | 58 | 0 |
| Schede dopo l'uso e dopo lo scontro | 4 | 0 |
| Motore: tutti i 74 modelli con i PG veri | 74 | 0 |
| Motore: copione di 28 status applicati e 12 turni | 40 | 0 |

- Confrontate **554 istanze di status** e **3.548 righe di registro**: stessi nomi, stack, turni, valori, stesso ordine. Anche la versione dello scontro avanza come prima.
- **Non contati come differenze**, perché sono dati in più e nessuno è cambiato:
  - `status` sulla scheda di un PG (22 risposte, sempre vuoto: alla fine del copione nessuno aveva status addosso);
  - `durata_s` su ogni istanza (554; sempre uguale a turni × 6);
  - `istanza`, l'id della riga salvata (61);
  - `creatura_id` sui combattenti-creatura (54);
  - `origine` sul Congelato nato dalla soglia (25);
  - gli orari (155).
- Dopo il copione, nella copia: 1 voce di bestiario («Lupo», abbozzo), 2 esemplari con i loro PV, nessun vincolo violato.

**Le differenze volute**, provate sulla stessa copia con un secondo copione:

| Passo | Risultato |
|---|---|
| Kelvin chiude lo scontro con Scudo, Forma: Lupo e Modifica | Li ha ancora sulla scheda: 18, 30 e 12 secondi |
| Passano 12 secondi | Scade la Modifica; Scudo 6 s, Forma 18 s |
| Il Master dà Stordito a Eric per 60 secondi | «Eric: Stordito (10 turni)» |
| Regola Bruciatura + Gelo → Congelato, poi il Master dà i due a Eric | Nasce la richiesta, con `pg_id` |
| Il Master accetta | Via i due, Congelato per 6 secondi |
| Secondo scontro | Kelvin entra con Scudo e Forma, Eric con Spine, Stordito e Congelato |
| Passa un giorno | Tutti gli status a tempo scadono |

## Test

- Backend: 633 test (611 di prima + 22 nuovi in `tests/test_status_istanze.py`). Cinque test del 6a aggiornati alla nuova forma della richiesta di combinazione e alle chiavi nuove; due del passo 4 all'elenco delle reazioni al tempo.
- Frontend: controllo dei tipi senza errori, 64 test. La sezione «Status addosso» è stata provata nel browser su un database di prova.

## Rimane da fare (non in questo passo)

- **Editor del bestiario** e scelta della voce dalla Forgia degli incontri (oggi la voce nasce dal nome all'avvio dello scontro).
- **Schermata per gli status di PNG e creature**: le rotte ci sono, la schermata è solo sulla plancia dei PG.
- **Aggiornare SCHEMA.md §4.6** con i tre campi in più, se li approvi.
- **Sei domande** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md); i punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 6b».
