# Stima di effort: il sistema regno per intero

2 dicembre 2026. Riferimento: il disegno D289–D308 e lo [studio della mappa](STUDIO_MAPPA.md).

## Correzione del 2 dicembre (pomeriggio)

La prima stima usava come unità la «giornata» delle missioni, che conteneva anche le attese delle risposte (notti
comprese), gli agenti in fila uno dopo l'altro e le serie di test a bassa CPU. Misurato sul lavoro reale: un passo di
schermate è ~1–1,5 ore di agente più ~15 minuti di verifica e ~30 di prova al tavolo. **I regni usabili al tavolo
(pezzi 2–4) sono quindi ~4–5 ore di lavoro**, meno se schermate del Master e del giocatore partono in parallelo
(toccano file diversi); **il sistema regno senza mappa né simulazione ~3–5 giornate piene**. Restano larghe le stime
dei pezzi da progettare (percezione, simulazione, mappa): lì il tempo è il disegno con l'autore, non il codice. Le
tabelle qui sotto sono quelle di prima, da leggere con questa correzione.

## Come è fatta la stima

Le giornate sono **giornate di lavoro come quelle di questi giorni**: un agente che costruisce, io che verifico e
unisco, le domande all'autore fra un passo e l'altro. Il riferimento sono i passi già fatti:

| Lavoro già fatto | Tempo reale |
|---|---|
| Missioni per intero (passi 1, 1b, 1c, 2, 3, due giri di risposte, prova al tavolo) | ~1,5 giornate |
| Regni, passo 1 (backend, revisione 0067, 19 test) | ~1 ora di agente + ~30 min di verifica |
| Un passo di schermate del Master con prova nel browser | ~1–1,5 ore di agente |

Sono escluse le attese per le risposte dell'autore: ogni giro di domande finora ne ha prodotte 4–11, e il loro
ritmo decide quasi tutto il calendario. Le forbici dicono quanto è incerto ciascun pezzo.

## Il sistema regno, pezzo per pezzo

| # | Pezzo | Stato | Stima | Incertezza |
|---|---|---|---|---|
| 1 | Entità e regole del backend (regno, pezzi, possedimenti, vassallaggio, dominio, seggi, inneschi, cittadinanza) | **fatto** (passo 1) | — | — |
| 2 | Risposte alle 10 domande del passo 1 e ritocchi | da fare | 0,3 g | bassa |
| 3 | Schermate del Master: regni e pezzi, possedimenti (passaggi di mano, posizione), seggi e successione con «insedia», vassalli e contratti, inneschi e avvisi sulla plancia, storia | **fatto** (passo 2, da provare al tavolo) | 1–1,5 g | media |
| 4 | Viste del giocatore: regni pubblici, cittadinanza, i suoi possedimenti e il suo dominio | da fare | 0,5 g | bassa |
| 5 | Il regno come titolare e destinatario di una missione (D274), con le regole su chi incassa e chi conosce | contratto | 0,5 g | media |
| 6 | Gilde (le torri di Valheim, la gilda mercantile di Boudicca, titolari di missioni e possedimenti) — è anche il passo «reputazione e gilde» della migrazione | da fare | 1–1,5 g | media |
| 7 | Reputazione verso regni e gilde per id | da fare | 0,5 g | bassa |
| 8 | Rivendicazioni come casus belli (D305) | contratto | 0,5–1 g | media |
| 9 | Casato e legami fra PNG sulla mappa relazionale (D303): oggi la mappa dei legami è di un PG | contratto | 1,5–2,5 g | alta (tocca Legami) |
| 10 | Calendario (giorni, mesi, stagioni; oggi l'anno vale 365 giorni) | contratto | 0,5–1 g | bassa |
| 11 | Percezione graduale, una sola per avversari e regni (D243, D308): abilità di politica, diplomazia, analisi economica | contratto | 1,5–3 g | alta (va progettata) |
| 12 | Contratto di vassallaggio con trasferimento vero del dovuto (oggi il programma propone, il Master registra) | da fare | 0,5 g | bassa |
| 13 | Simulazione del mercato e geopolitica (prezzi che si muovono, guerre e alleanze che pesano sulle statistiche) | contratto | 4–8 g | molto alta (emergente, da progettare) |

**Senza la mappa e senza la simulazione (pezzi 2–12): 8–13 giornate.**
**Con la simulazione del mercato e della geopolitica (pezzo 13): 12–21 giornate.**

## La mappa emergente

Dallo [studio di fattibilità](STUDIO_MAPPA.md) (geografia a esagoni separata dalla politica; i confini emergono da
chi tiene i possedimenti, frenati da monti e mare; piani separati per Abyssos, l'Impero Celeste, il cielo di
Traysimos; calcolo nel backend, disegno in SVG senza dipendenze nuove):

| Fase | Contenuto | Stima |
|---|---|---|
| MVP | segnalini dei possedimenti, piani, storia delle posizioni con il cursore del tempo, il Master trascina i luoghi; nessun confine | 4–6 g |
| + confini emergenti | portata dei possedimenti, celle conquistate, terra di nessuno che emerge | 10–15 g in tutto |
| Completa | editor della geografia, rotte fra piani, nebbia per i giocatori (dopo la percezione), etichette, telefono | 26–41 g in tutto |

I due dati che servono alla mappa (la posizione con la sua storia e la portata) sono **già nel modello** del
passo 1: la mappa si potrà fare dopo senza smontare i regni.

## Totale

| Perimetro | Stima |
|---|---|
| Regni utilizzabili al tavolo (pezzi 2–4) | 2–2,5 g |
| Tutto il concordato tranne mappa e simulazione | 8–13 g |
| + simulazione del mercato e geopolitica | 12–21 g |
| + mappa MVP | 16–27 g |
| + mappa completa con confini emergenti e nebbia | 38–62 g |

## Ordine consigliato

1. Pezzi 2–4: i regni diventano usabili al tavolo (2–2,5 g).
2. Pezzi 6–7 insieme al passo «reputazione e gilde» della migrazione: chiudono anche la migrazione.
3. Pezzo 5 e 12: missioni di regno e vassallaggio vero.
4. Mappa MVP: dà subito un «vedere il mondo» senza il rischio dei confini.
5. Percezione graduale e calendario, poi casato e legami fra PNG.
6. Confini emergenti, poi la simulazione: sono le due parti più ambiziose, conviene arrivarci con il resto stabile.

## Rischi

- **Il ritmo delle domande** è il fattore più grande: ogni pezzo «contratto» ha bisogno di un giro di disegno con
  l'autore prima del codice.
- **Percezione e simulazione** sono emergenti: senza un prototipo sul mondo vero le stime restano larghe.
- **Legami fra PNG** toccano una parte scritta prima della migrazione (la mappa dei legami di un PG).
- **Confini credibili** sulla mappa: lo si sa solo con un prototipo (lo dice anche lo studio).
