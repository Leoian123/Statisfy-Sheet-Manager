# Studio di fattibilità — la mappa emergente e modificabile

Stato: studio (02/12), nessun codice. Riferimenti: D289, D292–D296, D304, D307, D308, D261/D269. Nessuna decisione è presa qui: le scelte da approvare sono in fondo (§7).

---

## 0. Che cosa vuol dire «mappa emergente»

Una mappa in cui **nessuno disegna confini**. I confini sono una *conseguenza* di dati che il sistema dei regni ha già o avrà comunque:

- chi tiene quali possedimenti (titolare, catena di vassallaggio, D293/D306/D307);
- dove stanno i possedimenti (la posizione che cambia sull'orologio, D295);
- com'è fatta la terra sotto (mare, monti, foreste: una geografia che non si «tiene»).

Il Master modifica il mondo cambiando pezzi (sposta un porto, passa una città a Qadesh, rompe un vassallaggio) e la mappa si ricalcola. L'ora della campagna sceglie *quale* mappa (oggi, o il giorno 40). La percezione sceglie *quanto* se ne vede (D308).

Corollario importante: **il sistema dei regni funziona senza mappa** (D289: «territorio facoltativo»; un khanato mobile non ha geografia). La mappa è una vista, mai una fonte di verità sul possesso.

---

## 1. Requisiti derivati dalle decisioni

**Funzionali (comuni)**
- R1. Un possedimento può avere una posizione; la posizione ha una storia sull'orologio (D295, D296). Senza posizione non compare, ma esiste.
- R2. Il colore/confine di una zona deriva dal titolare e, risalendo, dalla catena di vassallaggio; si sceglie fino a che livello mostrarla (regno / grandi vassalli / tutti) (D293).
- R3. Le province emergenti (D294) e quelle con nome (Tilea) si vedono come unione delle zone dei possedimenti contenuti (contenitore, D295).
- R4. Una zona senza governo è terra di nessuno e così appare (D304); i Liberi Confini dovrebbero *emergere* come terra non assegnata, non essere disegnati.
- R5. Più «piani»: il continente occidentale, l'Impero Celeste (altro continente), Abyssos (sotto il mare), Traysimos (in volo), Raijin oltre il mare delle nebbie. Nessuno di questi deve essere un caso speciale nel codice (D112).
- R6. Entità che si muovono: Boudicca lungo la costa, le navi di Libertaria che si dividono e si riuniscono (nuovi possedimenti / possedimenti contenuti, non un caso della mappa), le orde, l'accademia volante.
- R7. Storia: la mappa a un'ora qualunque (slider del tempo), da cui leggere guerre e passaggi di mano.

**Per il Master**
- M1. Aggiungere un luogo cliccando sulla mappa; trascinarlo (= nuova posizione con l'ora corrente, non una correzione della storia, salvo scelta esplicita).
- M2. Cambiare titolare dal pannello del possedimento; la mappa segue.
- M3. Modificare la geografia (mare/terra, monti, fiumi come costi) con un pennello, raramente.
- M4. «Guarda come…» un PG, come già in Legami.

**Per i giocatori**
- G1. Vedono solo ciò che il loro PG sa (D308: percezione graduale; il Master può rivelare). Nessuna informazione nascosta deve arrivare al browser.
- G2. Funziona su telefono (sola lettura, pan/zoom, tocco per i dettagli: coerente con «dettaglio al passaggio»).

**Per un LLM futuro**
- L1. Interrogare la geografia senza immagini: «chi tiene la zona di X», «vicini di Valeria», «distanza/percorso fra A e B», «chi confina con chi all'ora T».
- L2. Agire con le stesse azioni del Master (sposta, passa di mano), con la stessa storia.

---

## 2. Approcci a confronto

### 2.1 Griglia (esagoni o quadrati) con celle possedute a mano
Ogni cella ha un proprietario scritto nel DB; la mappa è un mosaico.
- Pro: semplicissima, adiacenza banale, coordinate intere, matematica identica in Python e TypeScript ([Red Blob Games, Hexagonal Grids](https://www.redblobgames.com/grids/hexagons/)); bordi tracciabili lungo i lati ([Hex region borders](https://www.redblobgames.com/x/1541-hex-region-borders/)).
- Contro: **non è emergente**: il proprietario per cella è proprio il «confine disegnato a mano» che vogliamo evitare, e duplica il possesso (la città dice Qadesh, le celle dicono Valeria: due verità). Bordi a dente di sega se la griglia è grossa.
- Adatta: come **supporto geografico** sì; come fonte del possesso no.

### 2.2 Voronoi / diagrammi di potenza dai possedimenti
Ogni possedimento posizionato è un «seme»; la sua zona è la cella di Voronoi attorno; con i pesi (abitanti, tipo) diventa un *power diagram*, dove i semi più grandi prendono più area ([d3-weighted-voronoi](https://github.com/Kcnarf/d3-weighted-voronoi/blob/master/README.md)). Le zone dello stesso titolare (risalendo la catena) si fondono.
- Pro: puramente emergente; pochi dati; bello da vedere.
- Contro, concreti: (a) **instabilità**: aggiungere un villaggio ridisegna i vicini, anche di un altro regno; (b) il Voronoi puro ignora mare e monti (una città costiera prende mezzo mare; si può ritagliare con una maschera di terra, ma la frontiera taglia le catene montuose); (c) nel power diagram un seme può restare **senza cella** o fuori dalla propria cella (avvertenza esplicita del README sopra); (d) senza un raggio massimo non esiste terra di nessuno: tutto il piano viene spartito, i Liberi Confini spariscono (contro R4).
- Adatta: l'idea sì, la geometria pura no.

### 2.3 Solo grafo (luoghi + adiacenze)
La mappa è un grafo disegnato: nodi = possedimenti, archi = strade/rotte/confini.
- Pro: è quello che l'LLM legge meglio (L1); il progetto ha già un visualizzatore SVG di grafi con pan/zoom, schermo intero e vista mobile (`frontend/src/pages/Legami.tsx`, senza dipendenze esterne); costo minimo.
- Contro: non è una «mappa» per i giocatori; le adiacenze vanno mantenute a mano (lavoro, ed è disegno di confini in un'altra forma).
- Adatta: ottimo **MVP** e ottima API; non il punto d'arrivo.

### 2.4 Generatori procedurali (Azgaar's Fantasy Map Generator)
FMG costruisce una mesh di Voronoi su punti fissi, poi altezze, biomi, culture, stati e province come **attributi per cella** (`cells.state`, `cells.province`…) ([wiki Data model](https://github.com/Azgaar/Fantasy-Map-Generator/wiki/Data-model)); l'autore stesso scrive che il modello è poco definito e incoerente. È un'**applicazione** (in migrazione a TypeScript, render SVG/WebGL, file `.map` proprio), non una libreria ([repo](https://github.com/Azgaar/Fantasy-Map-Generator)). Licenza: le fonti recenti la danno MIT ([DeepWiki](https://deepwiki.com/Azgaar/Fantasy-Map-Generator)), gist vecchi GPL-3.0: **da verificare sul file LICENSE** prima di copiare codice.
- Pro: la lezione chiave è giusta: **mesh geografica fissa + attributi per cella**. Può servire come strumento esterno per *disegnare la geografia iniziale* (altezze, coste) da importare una volta.
- Contro: riusarne il codice significa importare un mondo intero (stati generati, culture) che contraddice «il Master decide» e il modello a pezzi; il formato `.map` è interno e instabile.
- Adatta: ispirazione e, al più, import facoltativo della geografia. Niente codice incorporato.

### 2.5 Mesh fissa + assegnazione emergente (ibrido proposto)
Si separano due strati:
1. **Geografia**: una mesh fissa (esagoni fini, oppure celle di Voronoi da punti fissi — la scelta di [Red Blob, polygon map generation](https://www.redblobgames.com/maps/polygon-map-generation/) e di FMG), con per cella un terreno (mare, pianura, monte, foresta…) da catalogo, ognuno con un *costo di attraversamento*.
2. **Politica, calcolata**: ogni possedimento posizionato «irradia» dalla sua cella con un riempimento multi-sorgente a costo (Dijkstra sulla mesh), con una **portata** che è un numero del suo tipo (D295: «i suoi numeri»), eventualmente scalata dagli abitanti. Ogni cella va al seme che la raggiunge al costo minore; oltre la portata di tutti, la cella resta **di nessuno**.

Come si comportano i casi del mondo, senza eccezioni:
- Monti e mare frenano: i confini seguono le creste da soli.
- Liberi Confini: emergono come celle che nessuno raggiunge (R4). Valheim, neutrale, ha la sua piccola zona dentro.
- Tilea: le sue città sono tenute da Qadesh → le celle sono di Qadesh; la rivendicazione di Valeria (D305) è un altro strato (tratteggio), non un confine.
- Boudicca, navi, orde, Traysimos: il tipo ha portata 0 (o piccola) → sono segnalini che si muovono, non macchie. Se il Master dà a un'orda una portata, l'orda «occupa» dove passa: è un numero, non un caso.
- Vassallaggio: la cella ha un titolare diretto; il colore si sceglie risalendo la catena fino al livello mostrato (R2).
- Stabilità: la mesh non cambia mai; aggiungere un villaggio sposta solo le celle che il villaggio raggiunge prima di altri (pareggi risolti per id: deterministico).
- Pro: emergente, stabile, rispetta la geografia, ha la terra di nessuno, si interroga facilmente (L1: adiacenza = celle confinanti di titolari diversi).
- Contro: serve un minimo di editor della geografia; i confini «a esagono» vanno ammorbiditi al rendering se si vuole un aspetto cartografico.

### 2.6 Rendering vettoriale senza tile
Tutto quanto sopra si disegna come vettori: un tracciato per terreno e uno per regno (bordi fusi), non uno per cella. Le tile (immagini a pezzi, come in Leaflet con [CRS.Simple](https://leafletjs.com/examples/crs-simple/crs-simple.html)) servono per immagini enormi dipinte a mano, che qui non abbiamo e che non sarebbero emergenti.

### Piani (R5)
Un **piano** è un'entità di catalogo (Continente occidentale, Continente orientale, Fondale, Cielo…) con la sua mesh. Una posizione è *(piano, x, y)*. Abyssos ha i suoi possedimenti sul piano «Fondale», con la sua geografia; Traysimos sta sul piano «Cielo» o sul continente con portata 0 (scelta del Master, non del codice). I passaggi fra piani (porto verso il fondale, rotta per l'Impero Celeste, il mare delle nebbie) sono **collegamenti** di catalogo fra due punti, con un costo: servono al percorso dell'LLM e alla percezione (Raijin è oltre un collegamento che quasi nessuno conosce).

---

## 3. Modello dei dati proposto (sopra il possedimento)

In DB (la verità, poca):
- `piano` (id, nome, larghezza, altezza, tipo di mesh, seme della mesh). Catalogo.
- `terreno` (id, nome, costo, colore) — catalogo; `cella_terreno` (piano_id, cella, terreno_id), **solo le celle diverse dal terreno di default** del piano. 6.000–20.000 celle per piano: poche decine di KB in SQLite.
- `posizione_possedimento` (possedimento_id, piano_id, x, y, da_ora, a_ora). Coordinate continue in unità del piano (non indici di cella: una nave sta *fra* due celle). Una riga per tratto; l'ora attuale è la riga con `a_ora` nulla. Interpolazione lineare fra due righe facoltativa (rotte).
- `portata` come numero del tipo di possedimento (catalogo), sovrascrivibile sul singolo possedimento come gli altri numeri.
- `collegamento` (id, piano_a, x_a, y_a, piano_b, x_b, y_b, costo, tipo da catalogo).
- La geografia **non** è un possedimento: non si tiene, non si conquista. Una regione con nome che si tiene (Tilea) resta un possedimento contenitore senza posizione propria: la sua forma è l'unione delle celle dei contenuti.

Calcolato, mai salvato come verità (al più in cache per (campagna, piano, ora, versione dei dati)):
- assegnazione cella → possedimento → titolare → catena;
- tracciati dei confini, adiacenze fra titolari, province emergenti;
- la mappa «come la vede» un PG.

Dove si calcola: **nel backend, in Python puro**, una sola implementazione. Motivi: l'LLM e le API la usano senza browser; la percezione filtra *prima* del calcolo (il PG riceve la mappa costruita solo con ciò che sa: niente fughe di dati, e i confini «sbagliati» che crede sono quelli giusti per lui). Con la griglia esagonale non serve nessuna libreria (né scipy né altro): adiacenza e Dijkstra su 20.000 celle sono decine di millisecondi. È un nucleo headless riusabile (il percorso fra luoghi serve anche a viaggi e missioni).

---

## 4. Rendering nel frontend

Oggi il frontend dipende solo da React e react-router: è un vincolo da rispettare.

| Opzione | Peso | Licenza | Note |
|---|---|---|---|
| SVG a mano (come Legami.tsx) | 0 | — | pan/zoom, schermo intero, mobile già scritti; centinaia di tracciati + migliaia di segnalini vanno bene se i confini arrivano già fusi |
| [d3-delaunay](https://github.com/d3/d3-delaunay) | piccolo (su [Delaunator](https://npmjs.com/package/delaunator)) | ISC | serve solo se si sceglie la mesh di Voronoi invece degli esagoni, o per ammorbidire i bordi |
| Canvas 2D | 0 | — | per lo strato terreno se le celle visibili superano ~10.000 su telefono |
| Leaflet + CRS.Simple | ~40 KB gzip ([fonte](https://blog.logrocket.com/?p=196043)) | BSD-2 | dà zoom/pan e livelli; ma coordinate [y, x], pensato per tile: duplica ciò che Legami.tsx già fa |
| PixiJS (WebGL) | ~226 KB gzip in v7 ([fonte](https://svelte-pixi-4d6qmvkc6-mattjennings.vercel.app/guides/reducing-bundle-size)) | MIT | eccessivo per centinaia/migliaia di luoghi |

Proposta: **SVG riusando il motore di pan/zoom di Legami** (va estratto in un componente comune: è comunque un guadagno), strato terreno come pochi tracciati fusi per tipo di terreno (o canvas se serve), confini e segnalini in SVG. Zero dipendenze nuove nella fase MVP e in quella dei confini. Prestazioni: il backend manda contorni fusi (centinaia di poligoni), non 20.000 celle; il carico sul telefono resta quello di Legami.

---

## 5. Rischi e incognite (quello che è davvero difficile)

1. **Credibilità dei confini emergenti.** Il riempimento a costo dà confini plausibili solo se la geografia ha monti e fiumi sensati; con una pianura vuota escono tondi da bolle. Mitigazione: geografia curata una volta (o importata da FMG); costi del terreno come dati regolabili. Rischio reale di «non sembra Valeria»: va visto su un prototipo, non deciso a tavolino.
2. **Controllo del Master senza eccezioni.** Il Master vorrà «spostare il confine di due esagoni». Disegnare la cella a mano rompe l'emergenza. Strumenti leciti: aggiungere un possedimento (una marca di confine, un forte) con la sua portata, regolare una portata, ritoccare un terreno. Se non basta, è un pezzo che manca (D119), da chiedere, non da improvvisare.
3. **Etichette.** Mettere «Qadesh» dentro una forma irregolare senza sovrapposizioni è il problema classico più faticoso della cartografia; MVP: etichetta al baricentro della zona più grande, dimensione per area; migliorie dopo.
4. **Storia e prestazioni.** Lo slider del tempo ricalcola a ogni ora: con cache per «versione dei dati» e calcolo da 10–100 ms è accettabile; trascinare lo slider velocemente richiede di campionare (solo gli istanti in cui qualcosa cambia).
5. **Percezione.** D308 è «da progettare». Senza quel pezzo la nebbia può essere solo «il Master rivela questo possedimento/questa zona». La nebbia per celle esplorate (dove il PG è stato) è un dato in più per PG: contratto, non MVP.
6. **Modifica della storia.** Trascinare un luogo crea un nuovo tratto; correggere un errore deve invece riscrivere il tratto. Due azioni distinte nell'interfaccia, o si sporca la storia.
7. **Navi che si dividono (Libertaria).** È tutto nel modello dei possedimenti (nasce un possedimento nuovo, con la sua posizione dal momento della divisione); la mappa non deve sapere niente. Verificare che il backend dei regni gestisca la nascita di un possedimento a un'ora data.
8. **Dati cancellati all'hosting** (memoria del progetto): la geografia è un dato di campagna/catalogo, va prevista nei semi o in un export/import, altrimenti si ridisegna ogni volta.
9. **Dipendenza dal backend dei regni in corso.** La posizione con storia e la portata vanno concordate ora con chi lo sta scrivendo, prima che il modello si chiuda.

---

## 6. Piano a fasi (giorni-persona con sviluppo assistito da agenti, come nel progetto)

**Fase 0 — senza mappa (0 gg in più).** Il sistema dei regni regge da solo: elenchi, albero dei possedimenti per contenitore, catena di vassallaggio, storia. Già in costruzione.

**Fase 1 — MVP «mappa a segnalini» (4–6 gg).**
Piani (catalogo), `posizione_possedimento` con storia, API «stato del piano all'ora T» filtrata per percezione semplice (il Master rivela); componente pan/zoom estratto da Legami; segnalini colorati per titolare al livello scelto; trascinamento del Master = nuovo tratto; slider dell'ora; collegamenti come linee. Nessun confine. Già utile per Boudicca, le orde, «dov'è chi».

**Fase 2 — confini emergenti (6–9 gg).**
Griglia esagonale per piano, maschera terra/mare, catalogo terreni con costo, portata nei numeri del tipo, assegnazione con Dijkstra multi-sorgente in Python, contorni fusi, terra di nessuno, province come unione, adiacenze in API per l'LLM, cache. Test sulla determinazione dei pareggi e sulla stabilità (un villaggio aggiunto tocca solo le celle vicine).

**Fase 3 — editor della geografia (5–8 gg).**
Pennello del terreno, livello del mare, fiumi come costo; import facoltativo della geografia da un export di FMG (2–3 gg di questi, solo se la licenza e il formato lo consentono); semi della geografia per i dati cancellati all'hosting.

**Fase 4 — movimento e rotte (3–5 gg).**
Rotte a tappe con ore, interpolazione, percorso a costo minimo fra luoghi (nucleo riusabile per viaggi e missioni), rivendicazioni come tratteggio.

**Fase 5 — percezione e nebbia (4–7 gg, dopo il pezzo D308).**
Mappa «come la vede» un PG, zone note per abilità/rivelazione, collegamenti segreti (il mare delle nebbie), celle esplorate (contratto).

**Fase 6 — rifinitura (4–6 gg).**
Etichette, bordi ammorbiditi, legenda, telefono, prestazioni su migliaia di luoghi, strumenti per l'LLM.

**Totali indicativi:** MVP 4–6 gg; mappa emergente utilizzabile (fasi 1–2) 10–15 gg; completa (1–6) **26–41 gg**. Le stime sono per questo codice e questo modo di lavorare; l'incertezza maggiore è nella fase 2 (credibilità dei confini) e nella 5 (dipende da un pezzo non ancora progettato).

---

**Contratto che aspetta la mappa (27/12, D709, D709-T):** il viaggio di una routine di caccia. La mappa deve dire dove si trova un PG quando parte; il calcolo
dalle distanze (D510) c'è già, in `terreni.viaggio`.

## 7. Raccomandazione

1. **Non fare la mappa adesso**, ma **chiudere ora nel modello dei regni i due dati che la rendono possibile**: la posizione con storia *(piano, x, y, da_ora, a_ora)* e la «portata» come numero del tipo di possedimento. Costa poco e evita una migrazione dopo.
2. Approccio: **ibrido mesh fissa + assegnazione emergente (§2.5)**, con **griglia esagonale** come mesh: nessuna dipendenza, stessa matematica in Python e TypeScript, adiacenze gratuite per l'LLM, terra di nessuno e confini lungo i monti senza disegnarli. Voronoi puro e power diagram: scartati come fonte dei confini (instabili, ignorano la geografia, nessuna terra di nessuno); d3-delaunay eventualmente solo per estetica.
3. Calcolo **nel backend** (nucleo headless, filtrato dalla percezione prima del calcolo); frontend **SVG riusando il pan/zoom di Legami**, niente Leaflet né Pixi.
4. Azgaar FMG: ispirazione per il modello «attributi per cella», eventuale import della sola geografia; niente codice incorporato.
5. Partire dall'MVP a segnalini (4–6 gg) e passare ai confini solo dopo aver visto un prototipo sul mondo vero (Valeria, Qadesh, Tilea, Liberi Confini).

**Da approvare (scelte di modello, non regole di gioco):** piano come entità di catalogo; geografia separata dai possedimenti; portata come numero del tipo; calcolo dei confini nel backend; griglia esagonale come mesh.
