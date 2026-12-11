# Passo 7c — L'uso delle abilità

Terza parte del [piano del passo 7](PASSO7_PIANO.md). Applica [DECISIONI.md](../DECISIONI.md) D2, D3, D10, D11, D30, D41, D55 e D59. Le scelte di costruzione sono le righe 234–272 di «Scelte tecniche». È unito sopra il passo 7d e gli editor del catalogo.

## Cosa è stato migrato

Revisione `0015`. Nessun valore dei personaggi cambia.

- **Lo storico d'uso**: tre tabelle nuove, vuote.
  - Ogni uso di un'abilità: quando, in quale scontro e round, su chi, insieme a cosa, con che esito.
  - I nodi con cui è stata eseguita, uno per riga.
  - I nodi allegati a un tiro, con il bonus di ciascuno.
- **L'origine di uno status**: al posto del nome dell'abilità c'è il riferimento all'istanza che l'ha causato.
  - Nei dati reali nessuno status aveva un'origine: non c'era nulla da collegare.
- **Due campi sul catalogo delle abilità**: il livello di lancio (incantesimi) e l'efficacia.
- **Le meccaniche già nel catalogo** passano ai riferimenti anche per risorse, etichette di sfera, abilità citate, statistiche e specie evocate.
  - Nei dati reali il catalogo ha solo le dieci conoscenze delle sfere, senza meccanica: nulla da riscrivere.

## Cosa fa ora il programma

- **Si usa solo ciò che viene dal catalogo** (D59).
  - Scontro, «Usa abilità», simulatore e tiri leggono le abilità della sezione «Abilità».
  - Le abilità scritte sulle schede non sono offerte. Se una richiesta le indica, il server rifiuta.
  - Talenti e titoli portano ancora le loro passive.
- **L'abilità effettiva**: la meccanica del catalogo più le varianti del personaggio.
  - Ogni specializzazione entra nello scontro come passiva sempre attiva.
  - Se la definizione cambia nel catalogo, cambia alla prossima azione anche in uno scontro aperto.
- **Il paradigma** (D10): con quale nodo esegui l'abilità.
  - Skill: un nodo del suo albero. Parte da lei stessa.
  - Incantesimo: un nodo per ogni sua sfera, nell'albero della conoscenza di quella sfera. Parte dalla radice.
  - Più nodi dello stesso albero solo se ciascuno è padroneggiato; i gradi si sommano.
  - La scelta si salva con l'uso, per id dei nodi.
- **Le tre letture del grado** sono tre funzioni: complessivo, del nodo, padronanza. Nessuna concede o vieta nulla.
- **L'overcast** (D30) si calcola al lancio, sul nodo scelto.
  - Non blocca. Si vede prima di confermare, nel registro e nello storico.
  - Il Master lo toglie o lo rimette dopo.
- **I quattro punti di SCHEMA §7**, come deciso.
  - La Forgia mostra il grado e il livello di lancio come informazione.
  - Nessun blocco all'assegnazione e nessun «forza»: resta l'avviso «non ha ancora studiato Aqua».
  - Il Grado VII per gli incantesimi combinati non c'è più.
  - Il grado in una sfera viene dalla conoscenza della sfera nel catalogo, non dal nome di una skill.
- **Nessun nome usato come riferimento.**
  - Dentro una meccanica: risorse, sfere, abilità citate, statistiche del catalogo e specie evocate sono riferimenti.
  - Nel motore: ricariche, usi, storico, effetti mantenuti e in attesa indicano l'abilità con l'id dell'istanza.
  - Nel registro si leggono i nomi.
- **La padronanza** è scritta alla lettera (grado di adesso almeno X) in un punto solo.

## Cosa cambia al tavolo

L'elenco completo è in [SCHEMA.md](../SCHEMA.md) §12, punti 74–89. In breve:

1. **Le abilità delle schede non si usano più.** I cinque PG di oggi in scontro hanno solo l'attacco base finché non dai loro abilità dal catalogo.
2. **Usando un'abilità scegli il nodo.** Due nodi padroneggiati si combinano.
3. **L'overcast compare al lancio** e il Master lo può togliere.
4. **La Forgia non blocca più per le sfere.**
5. **Ai tiri si allegano le abilità del catalogo.**
6. **I numeri delle stesse meccaniche non cambiano.**

## Verifica sui dati reali (25/11/2026)

Fatta su copie di `backend/statisfy.db`, aperto in sola lettura, alla revisione 0011.

- **Migrazione**, due copie: dalla 0011 e dal database com'era prima di ogni revisione. In tutti e due i casi fino alla `0015`, e `python -m migrations verifica` risponde «Tutto a posto».
- **Confronto delle risposte.** Prima = programma del passo 7d alla `0014`, con 32 abilità di prova scritte sulle schede di Kelvin ed Eric. Dopo = programma nuovo alla `0015`, con le stesse abilità create nel catalogo e date agli stessi PG.
  - Stesso copione dei passi precedenti: schede, Forgia, simulatore, uso di abilità, uno scontro via API, i 74 modelli e un copione nel motore.
  - **115.058 valori confrontati. Nessun numero diverso**: danni, cure, punti vita, risorse, status, durate.
  - 162 differenze, tutte nella forma:

    | Quante | Che cosa |
    |---|---|
    | 24 | l'elenco delle abilità: prima quelle della scheda, dopo quelle del catalogo |
    | 22 + 22 | l'origine di uno status: l'istanza e la definizione dell'abilità |
    | 22 + 10 | campi nuovi: il paradigma nell'anteprima, l'uso registrato nella risposta |
    | 22 + 2 | campi nuovi, vuoti: la statistica del catalogo di uno status, la specie di un evocato |
    | 17 | l'origine di uno status causato da un'abilità che non è del catalogo: vuota invece del nome |
    | 10 + 6 | il simulatore: prova le abilità del catalogo, e le indica con la chiave |
    | 4 | il testo di un rifiuto (le due abilità che non si possono più scrivere) |
    | 1 | `combo_grade` tolto dai dati della Forgia |

  - Due abilità di prova non si possono più scrivere nel catalogo: usano «Carica», che non è uno status (D43).

## Prova nel browser

Su un database di prova, come Master, leggendo la pagina.

- Scheda di Kelvin, «Abilità»: «Spada» X dice «padroneggiata» e «grado complessivo dell'albero 20».
- «+ Dai un'abilità» → «Dardo Arcano»: nell'elenco si legge «Livello di lancio: 5».
- Plancia, «Usa abilità»: compaiono solo «Dardo Arcano» (20 MP) e «Spada» (5 SP).
- «Dardo Arcano»: la riga «Vis» ha due chip, «Vis 3» acceso e «Vis: Fisica quantica 7». Sotto: «grado 3 · overcast» e l'avviso.
- Toccando «Vis: Fisica quantica»: «grado 7», l'avviso sparisce.
- Di nuovo «Vis», «Tira e applica»: il registro dice «Paradigma: Vis (grado 3).» e «Overcast: Vis grado 3, sotto il livello di lancio 5…».
- Scontro, «Abilità» → «Spada»: stima 100 danni. Toccando «Spada: Iaido»: «grado 20», stima 200. «Conferma»: «Lupo subisce 200 danni fisico.»
- Scheda, «Dardo Arcano» → «Usata 1 volta»: la riga dell'uso con il chip «overcast». Toccandolo diventa «overcast tolto».
- A 375 punti di larghezza non c'è scroll orizzontale.

Non provati nel browser: gli allegati ai tiri, la Forgia senza blocchi, i due campi nuovi dell'editor delle abilità, la finestra di reazione, uno schermo stretto dello scontro. Sono coperti dai test.

## Test

- Backend: 789 test. I nuovi sono in `tests/test_passo7c.py` (23). Quelli che usavano abilità scritte sulle schede ora le danno dal catalogo.
- Frontend: controllo dei tipi senza errori, 105 test. I nuovi sono in `tests/paradigma.test.ts` (6).

## Rimane da fare

- **Quattro domande sulle regole** in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), sezione «Passo 7c». Resta aperta anche la prima di «Passo 7b», sulla padronanza dopo la chiusura di un ciclo.
- **Dare le abilità ai personaggi.** Senza, in scontro hanno solo l'attacco base.
- **I PNG negli scontri**: oggi il Master ne registra l'uso a mano.
- **Un evocato non è ancora un esemplare salvato**: porta l'id della sua specie, ma vive nello stato dello scontro, con i punti vita scritti nell'effetto (passo 9).
- **Modificare una statistica del catalogo** («+10% STR») si salva con il suo riferimento, ma sui numeri agirà con i modificatori (passo 8). Oggi agiscono le modifiche alle statistiche di combattimento.
- **La contrazione delle colonne vecchie** (`skills`, `active_skills`) si propone a fine passo, con conferma (D5).
- I punti da rivedere sono in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Passo 7c».
