# Stato del prodotto — 1 dicembre 2026

Ramo di lavoro: `migrazione/entita`, **190 commit davanti a `main`**, tutti solo in locale (niente push).
Decisioni dell'autore: **D1–D243** in [DECISIONI.md](migrazione/DECISIONI.md). Revisione del database: **0059**.

## In una riga

Il gestionale fa già da **calcolatrice al tavolo**: chi usa quale abilità su chi, con stima e applicazione, per PG,
PNG e creature dell'incontro, senza dover aprire uno scontro. Manca soprattutto che ogni creatura sia *sé stessa*
(oggi tutte le creature di un livello si somigliano) e che il giocatore veda dell'avversario solo ciò che gli spetta.

## Che cosa funziona (provato nel browser su copie dei dati)

| Area | Stato | Prova |
|---|---|---|
| **Gesto unico** (D224): chi agisce, abilità, uno o più bersagli, stima → applica | Fatto | Tavolo 01/12 (0058, 0059) |
| Bersagli limitati a ciò che l'abilità raggiunge; bersaglio a terra spiegato | Fatto | Tavolo 01/12 |
| **Rettifica del Master** (D225) su PG, PNG ed esemplari; spariti Danno/Cura/Spendi | Fatto | Tavolo 01/12 |
| **Simulatore** = stima del gesto, anche con creature inventate | Fatto | Tavolo 01/12 |
| **Incontro della Forgia** (D234–D242): «Avvia» fa nascere un esemplare per creatura, sospendi/riprendi con le ferite, «Turno successivo» fa passare il tempo (veleni, durate, ricariche), «Scontro» riusa gli stessi esemplari | Fatto | Tavolo 01/12 (0059) |
| PNG e creature senza statistiche con i numeri della scala del livello (D233, D238) | Fatto | Test |
| Nucleo headless `portatore_motore` (carica → motore puro → salva) usato da plancia, tempo, gesto e scontro | Fatto | Test |
| Scontro strutturato come strato facoltativo: ricarica unica (D226), posizione (D227), «Annulla» completo (D228) | Fatto | Test |
| Oggetti: cariche, consumo, usi come abilità, miracoli come uso (D159–D188) | Fatto | Tavolo 30/11 |
| Status, immunità, tempo fuori dagli scontri, proposte del giocatore | Fatto | Tavolo 30/11 |
| Vista del giocatore: dell'avversario nome e fascia di livello (D231, D243) | Fatto nella lista e nella stima | Test |

## Qualità

- **Test backend**: 1557 (serie intera a 2 processi, ~10 minuti). L'unico test instabile (concorrenza) era un
  difetto del test — un critico raddoppiava il danno atteso — corretto oggi: 8 esecuzioni parallele su 8 verdi.
- **Test frontend**: 219, controllo dei tipi pulito.
- **Migrazioni**: ogni revisione provata su una copia in sola lettura dei dati veri, andata e ritorno, «Tutto a posto».
- Ogni regola in [REGOLE/](migrazione/REGOLE/) porta il nome del test che la verifica.

## Dati veri

- Il database vero è alla **0057**: al prossimo riavvio del server passerà da solo a 0058 e 0059 (con la sua copia
  di sicurezza). Verificato su copia: «Tutto a posto».
- Al rilascio sul server i dati verranno azzerati (D59): le revisioni non convertono i dati vecchi.

## Aperto

**Da progettare con l'autore**
1. **D205 — i dati della specie**: massimi, rigenerazione, statistiche e abilità di una creatura dalla sua specie
   (oggi tutte le creature usano la scala del livello). Anche i famigli.
2. **Percezione dell'avversario** (D243): livelli graduali concessi da abilità, fino alla scheda intera.
3. **D209 — il contratto dei miracoli** (monopolio fra miracoli legati).

**Da fare, già chiaro**
- Il giocatore legge ancora la vita esatta dei nemici nel registro del gesto e nella plancia dello scontro (andrà
  filtrata dalla percezione).
- Interfaccia per far entrare i PNG in uno scontro (oggi solo dalla rotta).
- L'«Usa» dell'inventario è ancora un pannello a sé (sotto fa già il gesto unico).
- Piccole cose: «recupera 0 HP» a vita piena nel registro; un incontro si può chiudere a scontro aperto.

**Mai provato a mano**: lo scudo di una passiva dentro uno scontro, la procedura guidata degli incantesimi.

**Integrazione**: il ramo è lontano da `main` (190 commit). Prima del rilascio servono l'unione in `main`, il push e
la prova del rilascio ([DEPLOY.md](DEPLOY.md)).

Dettagli punto per punto: [DA_RIVEDERE.md](migrazione/DA_RIVEDERE.md).
