# Scelte tecniche: D88, D89, D90: insight, prestito e blocco, consegne degli status (1400–1426)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D88, D89, D90: insight, prestito e blocco, consegne degli status (1400–1426)

Riassunto in [D88_D90.md](../archivio/D88_D90.md). Revisione `0024`.

**La conversione fra gradi**

1400. **Una sola funzione, in un file senza database**: `app/progresso.py` (`peso`, `cambio`, `avanza`). Insight, prestito e blocco sono la stessa chiamata: cambia solo il grado a cui si agisce.
1401. **Il rapporto 1,6 sta nella tabella `regola`** (`chiave`, `valore`), che solo `app/regole.py` legge e scrive. L'elenco delle regole è chiuso nel codice, con il valore di partenza e i limiti (da 1 a 10). La revisione e il seed scrivono la riga; il Master la cambia da `PUT /api/regole/{chiave}`. Cambiarla non ricalcola ciò che è già stato dato.
1402. **«Dare un avanzamento» è un'operazione nuova** (`POST /api/abilita/istanze/{id}/avanza`), in punti percentuali. `PATCH` resta la correzione a mano di grado e percentuale, senza cambio.
1403. **Il grado a cui si agisce, per il cambio**: il livello concesso se è sopra ciò che il personaggio ha da sé; altrimenti il grado dell'istanza che avanza; poi il blocco lo limita. Le altre istanze sue (D62) non amplificano: chi riapprende un'abilità che ha a X matura sulla nuova istanza al grado di quella. Vedi DOMANDE_IN_SOSPESO.
1404. **Il cambio si ricalcola a ogni grado**, e con lui il grado a cui si agisce: un prestito smette di amplificare quando il personaggio lo raggiunge.
1405. *(→ game design, da rivedere)* **Al grado X la percentuale si ferma al 100%.** I punti in più tornano nella risposta (`avanzo`) con un avviso al Master: non si applicano e non spariscono. Vedi DOMANDE_IN_SOSPESO.

**Il blocco**

1406. **Tre colonne su `status_istanza`**: `blocco_abilita_id` (FK `abilita`, ON DELETE CASCADE), `blocco_grado`, `blocco_rami`. Qualsiasi status del catalogo può fare da blocco: lo sceglie il Master. Nessuno status nuovo nel seed.
1407. **Un blocco si applica con `status_istanze.blocca`**, che non passa dalle regole degli stack: ogni blocco è un'istanza a sé, anche dello stesso status. Il personaggio deve conoscere l'abilità, che deve avere i gradi (incantesimo, miracolo, skill); il grado va da 1 a X.
1408. **Un blocco limita e basta** (`min`): sopra il grado del personaggio non fa nulla. Limita anche un livello concesso. Due blocchi sulla stessa abilità: il grado più basso e il moltiplicatore dei rami più basso.
1409. **Che cosa un blocco non tocca**: grado, percentuale e cicli dell'istanza; la padronanza; il grado complessivo dell'albero; le specializzazioni, che restano attive.
1410. **Il moltiplicatore dei rami vale per ogni discendente** dell'abilità bloccata (`abilita.catena`), a qualsiasi profondità, anche se l'abilità bloccata non è a X. Si applica ai punti prima del cambio. Con 0 nulla viene scritto e la risposta porta l'avviso (`avvisi`); non nasce una richiesta.
1411. **Nello scontro il blocco viaggia con l'istanza dello status** (`blocco` nello stato del motore): se un «Annulla» la ricrea, resta un blocco.

**La scheda**

1412. **`grado_abilita` è il grado a cui il personaggio agisce.** Campi nuovi di ogni abilità: `grado_proprio`, `prestito`, `blocco`, `progresso_rami`, `barra_nascosta`.
1413. **La barra nascosta la nasconde la schermata.** La risposta porta ancora grado e percentuale dell'istanza: servono al Master, e il giocatore li conosceva già.
1414. **«Senza progresso» = grado I, 0%, nessun ciclo chiuso** (`pg_abilita.senza_progresso`). Sostituisce la soglia dell'1% della scelta 1304.
1415. **Sul livello concesso varianti e specializzazioni sono rifiutate** (422). Corregge la scelta 1316. Un livello concesso a X non apre la richiesta di specializzazione e non propone l'evoluzione. Un ramo del personaggio sotto un livello concesso resta possibile (scelta 1315).

**L'insight**

1416. **Un insight è 100 punti maturati al grado ricevuto**, con la funzione unica: quindi anche lui ricalcola il cambio a ogni grado. Chi è al V, 30% e riceve il V arriva al VI, 18,75%, non al VI, 30%.
1417. **Quando una ricezione è un insight**: la consegna di una non vincolata a chi conosce già l'abilità; l'arrivo di una fonte che la concede in modo vincolato. Non lo è tornare a una classe lasciata, né una concessione vincolata aggiunta a una fonte che il personaggio ha già, né una concessione che da vincolata diventa non vincolata. Vedi DOMANDE_IN_SOSPESO.
1418. **«La ha già»** = ha un'istanza sua, compresa quella nata dal prestito se contiene un progresso. Il contenitore ancora vuoto non conta: la consegna lo conferma e basta.
1419. **Su quale istanza** (D62): quella di grado più alto fra le sue che sono almeno al grado ricevuto e non sono a X; a parità la più recente.
1420. *(→ game design, da rivedere)* **Se la ha solo a X** l'insight non si applica e non si scarta: nasce un avviso per il Master. Vedi DOMANDE_IN_SOSPESO.
1421. **Tabella `insight`**: l'istanza, l'abilità e la concessione per id, il grado ricevuto, i punti, l'istanza prima e dopo, lo stato (`applicato`, `annullato`, `riappreso`), l'avviso. Solo `app/insight.py`.
1422. **Cambiare, annullare e riapprendere valgono finché l'istanza è rimasta com'era dopo l'insight.** Altrimenti 409: la corregge il Master a mano.
1423. **Riapprendere al posto dell'insight** è un'azione del giocatore sul suo PG, senza approvazione, come «torna ai fondamentali» (scelta 1101). Per un PNG il Master annulla l'insight e riapprende a mano.

**Le consegne**

1424. **`concessione.limite_consegne`** (da 1 a 999, vuoto = senza limite) vale per ogni fonte, non solo per gli status. Il conto è nella tabella `consegna`, una riga per concessione e portatore; solo `app/consegne.py`.
1425. **Si conta ogni ricezione riuscita**: una consegna, un insight, l'arrivo di una fonte con una concessione vincolata. Per una concessione vincolata il limite ferma solo l'insight: l'accesso si calcola in lettura e resta. Cambiare il limite non consegna nulla. Il conto parte da zero con la revisione.
1426. **L'avviso dell'editor** lo calcola il server (`avviso` sulla concessione) e, prima di salvare, la schermata: solo per uno status che consegna un'abilità non vincolata senza limite.

