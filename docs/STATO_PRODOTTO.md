# Stato del prodotto — 22 dicembre 2026

Ramo: **`main`**, il solo su cui si lavora. Dal 22 dicembre contiene tutto `Post_Migrazione_1`.
Decisioni: **D1–D685** in [DECISIONI.md](migrazione/DECISIONI.md). Revisione del
database: **0158**. Ciò che è aperto sta in una coda sola: [DOMANDE_IN_SOSPESO.md](migrazione/DOMANDE_IN_SOSPESO.md).

## In una riga

Il gestionale fa da **calcolatrice al tavolo** e da **memoria del mondo**: chi usa quale abilità su chi (stima e
applicazione) per PG, PNG ed esemplari; specie e famigli; organizzazioni, regni e reputazione; missioni; chi sa che
cosa (la visione); un calendario che raccoglie tutto ciò che è datato. Ogni voce del gioco ha un id e si cita per id.
L'integrazione con un modello linguistico è solo un contratto: il programma funziona senza.

## Che cosa c'è

| Area | Che cosa fa | Decisioni |
|---|---|---|
| **Gesto unico** | chi agisce, quale abilità, su quali bersagli; stima → applica, anche senza scontro | D224 |
| **Scontro** | strato facoltativo sopra il nucleo headless: ordine, turni, «Annulla», posizione | D226–D228 |
| **Catalogo per id** | abilità, status, etichette, statistiche, risorse, contesti, oggetti, specie; «Da completare»; import ed export JSON | D355–D360, D368 |
| **Abilità e progresso** | gradi, cicli, insight, prestito, blocco, specializzazioni, richieste di decisione | D61–D122 |
| **Status e tempo** | durate in secondi, danni e cure a turno, ricariche, riposo, tempo fuori dagli scontri | D15, D36–D58 |
| **Oggetti** | cariche, consumo, usi come abilità, miracoli come uso | D159–D188 |
| **Specie e famigli** | statistiche e crescita della specie; pet in campo con l'azione bonus, stalle, legame (0–100), morte; abilità di comando sui propri pet | D344–D353, D375–D378 |
| **Maledizioni** | il Maleficium; maledizioni come status anche su PNG ed esemplari | D340–D343, D361–D366 |
| **Organizzazioni e regni** | regni, casati, gilde, party come una sola organizzazione; possedimenti, seggi, vassallaggi, relazioni, culti, monete; reputazione per id con fasce | D289–D339 |
| **Missioni** | obiettivi, finali con scadenze, condivisione, ricompense, missioni di regno | D244–D288 |
| **Inneschi** | una sola tabella per tutto ciò che scatta a un'ora: avvisi, contratti di vassallaggio, reputazione, eventi, routine | D358 |
| **La visione** | chi vede che cosa e perché: scontro e gesto come li vede il PG, percepire, celare, Analisi, legami, missioni, regni | D354, D370–D374 |
| **Dadi del tavolo** | i giocatori danno i propri tiri solo se il Master lo permette | D369 |
| **Il calendario** | calendari come dato (Aethermoor, il mondo reale); lettura unica di ciò che è datato con la visione; eventi del Master, personali e proposti; vista mese, settimana, agenda; cicli che concedono; porzioni e confronto; il tempo pigro di PNG ed esemplari; le sessioni del tavolo con l'ora di gioco; il diario datato | D379–D389 |
| **Le routine** | il modello di un'abitudine del PG, l'approvazione del Master una volta, quando si fa (un innesco), i blocchi che si sovrappongono con la scelta di chi prevale; si vivono nel recupero di chi è indietro; l'esito di ogni blocco resta nel calendario, e un altro PG ne legge quanto ne sa (revisione 0165); un manuale insegna fino a un grado, poi la routine si ferma (revisione 0167); un libro dice quanto è difficile, e il programma propone i punti secondo quanto il PG ne capisce (revisione 0169); un libro può avere una trappola, e chi cade resta a terra mentre il Master riceve un avviso (revisione 0170); la caccia nei terreni di caccia, uno contro uno, con EXP e bottino, e lo scontro che passa al tavolo quando serve (revisione 0172); i branchi, i pet e i compagni che cacciano insieme (revisione 0174); la trappola o la maledizione messa su una copia sola, dal Master o con un'abilità, anche in uno scontro, con le regole di ogni status (revisioni 0176, 0177); le routine degli altri si scoprono incontrandoli o seguendoli (revisione 0179); studiare al tavolo, con il libro che resta aperto mentre il tempo passa (revisione 0181); le schermate | D381, D390, D541, D693, D695, D699, D702, D703, D706, D707, D710, D711, D714, D715, D717, D719 |
| **La magia libera e il backlash dai dati** | il livello richiesto e lo scarto; probabilità e gravità del backlash dagli stessi punti, con pesi e soglie come regole; i fattori della situazione come modificatori di status e passive; il d100 al lancio; le fasce come status; incantesimi con quante sfere si vuole; lo status Apoteosi | D391–D394 |
| **La serata al tavolo** | chi è al tavolo in ogni sessione (le azioni di gruppo toccano solo i presenti); le abilità di partenza di Guerriero, Ladro e Chierico e il bestiario della Valle con ciò che lascia; lo scontro chiuso dà l'EXP (regola del canone, numeri come dati) e il bottino ai presenti; il racconto della sessione, filtrato dalla visione (revisione 0100) | D406–D409 |
| **Le regole come dati** | i numeri del gioco che erano nel codice (magia, miracoli, morte, creazione, level up, creature, taglie, Forgia, motore) sono regole che il Master cambia; le derivate della scheda sono un catalogo con la formula come dato; le rarità sono un catalogo; il catalogo di partenza è un file JSON solo (`backend/app/seme/catalogo.json`); il frontend parla solo con il backend (via il mock); il piano per l'hosting (revisione unica, portatore unico) (revisione 0101) | D410–D415 |
| **Le prove al tavolo del 5 dicembre** | le correzioni delle due prove (il PG tornato in vita, le creature dalla scala, la reazione che si vede, gli MP a chi non ne ha, l'attacco base nel racconto, il caduto che esce resta sconfitto, i 422 in italiano); il livello di lancio fino alla regola; l'improvvisato con la ricarica del suo livello; costo e ricarica dalla regola finché il Master non ne scrive uno, la scheda dice ciò che si paga; la traccia dei cambi di regola; la crescita di una rarità nuova; la correzione del backlash che restituisce la vita; la stima che avvisa invece di rifiutare; il racconto di chi era al tavolo; il level up del giocatore con l'EXP; la vita a 0 dal Master che fa cadere (revisione 0102) | D416–D425 |
| **La creazione semplice delle voci** | una sola via per creare ogni voce del catalogo (`POST /api/catalogo/voci`): il tipo, il nome e le poche scelte che la definiscono; un nome al posto di un id solo alla soglia, con un 422 che elenca le voci se è ambiguo; l'oggetto con ciò che fa in un gesto; la risposta è la voce creata. Ciò che una regola sa calcolare non si scrive: l'incantesimo nuovo prende costo e ricarica dalle regole, la specie mostra i numeri della scala, la rarità e la derivata nuove hanno la chiave dal nome (nessuna revisione) | D426–D427 |
| **Le risposte del 5 dicembre** | il grado si eredita dagli antenati padroneggiati e si somma solo al X; il nodo della specializzazione va via con lei; un nemico fuggito dà metà dell'EXP (regola); salendo di livello l'avanzo resta e le risorse sono piene; una regola cambiata vale subito anche in campo; il tempo di lancio in scontro è una canalizzazione interrompibile; chi combatte prende EXP e bottino; il Mana di PNG ed esemplari dal livello; lo scarto ferma anche il danno fisso; il frazionamento del grado e la reazione improvvisata come capacità concesse; il Master corregge il livello di un improvvisato; il visto nasconde le sfere ignote e salta chi è inerme (a 0 HP); il pet a 0 HP è inerme; la correzione del backlash rifà i bersagli; la ricarica dell'idea scorre col vissuto; un'intensità non detta vale 1 (regola); «nessuno al tavolo» è uno stato a sé (revisione 0103) | D428–D445 |
| **Le risposte del 5 dicembre, blocco 2** | la fusione si compone parte per parte con le tendine, partendo dal valore più favorevole, fra due fonti di base (di più con la capacità «fusione_ampia»); il grimorio insegna a creare un incantesimo: il giocatore lo descrive a parole e il Master lo contestualizza in una richiesta, che accettata occupa uno slot (anche scrivere un improvvisato nel grimorio è una richiesta); il Grimorio Basilare è Epico e gli oggetti hanno una rarità; al X il giocatore propone la sua specializzazione a parole; l'editor delle fasce del backlash nell'area Master; il racconto dice cadute e rialzi, improvvisati e backlash, e il diario sta nella sessione della sua data (revisione 0104) | D446–D450 |
| **Le risposte del 5 dicembre, blocco 3 — il motore** | la correzione del livello di un improvvisato ricalcola il Mana (restituito o tolto); il famiglio sale di livello con l'avanzo e le risorse piene; ogni passiva concessa senza intensità vale 1, anche nei comportamenti; confermati il Mana perso del lancio interrotto, le reazioni istantanee e la ricarica dell'idea sul più lungo fra orologio e vissuto | D451–D454 |
| **Le risposte del 5 dicembre, blocco 3 — gli oggetti** | le armi delle classi colpiscono con il loro danno base («Colpo d'arma», mentre sono indossate: prima l'attacco usava l'arma della regola del livello); danno base e valore di un oggetto, se non scritti, vengono dalla sua rarità; la dotazione di partenza dà ciò che promette mentre è indossata (difesa, difesa magica, blocco, evasione, critico, Mana); il kit comune (20 corone, borsa, borraccia, 2 razioni, vestiti, 20 frecce) dalle quattro classi; monete a caso e drop rari come concessioni della specie (revisione 0105). «+3 Regen Mana» e «+10% vs non-morti» arrivano con D476 e D477 | D455–D460 |
| **Le risposte del 5 dicembre, blocco 3: le costanti come dati** | la durata del turno, i valori del motore per chi non li scrive, il grado X di partenza e gli usi per ricarica sono regole che il Master cambia; i gradi di potere, i profili del bottino, le zone magiche, le linee di potere, le metamagie e la scala del favore sono tabelle del catalogo che viaggiano nell'import JSON; i testi d'aiuto della Forgia della magia dicono i numeri delle regole (revisione 0106) | D461–D463 |
| **Le risposte del 5 dicembre, blocco 3: il catalogo** | la rarità si indica per id (alla soglia anche chiave o nome); costo e ricarica di un incantesimo non scritti vengono dalla regola da ogni via (editor, modifica, Forgia, richieste, import), «gratis» è uno 0 scritto; predefiniti correggibili: la specie senza rarità ha quella tipica del suo livello, la rarità nuova copia i numeri della precedente, lo status senza polarità è neutro, il dio senza dominio non ne ha finché il Master non lo scrive; il seed di un DB nuovo legge il catalogo dal file del seme, con gli id del file (revisione 0107) | D464–D467 |
| **Le risposte del 5 dicembre, blocco 4: il tempo asincrono, il primo passo** | un presente per ogni PG (l'orologio resta l'ora del mondo); vivere tempo muove solo il presente di chi lo vive, e «Annulla» riporta indietro solo chi combatteva; la frontiera calcolata (il presente più indietro fra chi conta, la conta si toglie e rimette); «Fermo nel tempo» dal Master o oltre lo scarto massimo; inneschi, calendario e diario di un PG leggono il suo presente; il contatto è un avviso al Master (canone, paradosso o backlash di Tempus); gli eventi del mondo reale con i partecipanti; la plancia del Master mostra presenti, frontiera, fermo e avvisi (revisione 0108) | D468–D474 |
| **Le risposte del 5 dicembre, dopo i blocchi 3 e 4** | ogni dio ha di nuovo il suo dominio, e il dominio figlio senza dio risponde al dio del padre (Luxor); «+3 Regen Mana» (la rigenerazione come bersaglio, sulle Vesti di Stoffa) e «+10% contro i non-morti» (un bonus contro un'etichetta del bersaglio, sulla Mazza Benedetta; le etichette che specie, razze e status portano); la rarità nuova copia anche la crescita; lo status nato al volo è neutro; chi entra in un gruppo indietro lo raggiunge, chi è avanti resta con un avviso; i contatti anche da regni, luoghi, oggetti passati e letture; le scadenze delle missioni di un PG al suo presente; il fermo non ferma uno scontro aperto; la dotazione di partenza della classe nasce indossata (revisione 0109) | D475–D485 |
| **La scelta della classe, dalla partita di prova** | il passo 2 della creazione con le carte delle classi (colore, icona, ruolo) e, sotto, la classe scelta con l'illustrazione, la frase d'atmosfera, «Adatto a» e «Che cosa ricevi»; il Master scrive come ogni classe si presenta nell'editor delle classi; l'anteprima della creazione è il PG che nascerebbe (con la dotazione indossata); il regno di partenza non è più preselezionato (revisione 0110) | D486 |
| **Ingresso e accesso** | si entra con un link d'invito; il Master decide in quali regni si può entrare, ognuno con una carta che racconta lo stile di gioco; la sessione resta aperta mentre si gioca, con un avviso prima della scadenza; chi ha perso la password riceve dal Master un link di rientro | D487, D489, D505 |
| **Creazione e scheda** | avvisi del Master sulle combinazioni poco adatte; il primo dio del Chierico si guadagna; la Cura Minore cura chiunque; la scheda si apre su ciò che il PG può fare, con «Che cosa conta» dietro un pulsante; si nasce umani e la razza si cambia in gioco | D490–D494, D538 |
| **Il lavoro del Master** | modificare più cose insieme; creare in blocco ciò che si racconta insieme; il lato del Master al tavolo; i PNG dell'archivio nel wizard Incontro | D495, D496, D502, D512 |
| **Dopo la prima serata al tavolo** | le novità del giocatore; la scheda dell'oggetto e il suo testo a parti; il tiro che mostra il calcolo; l'offerta fra PG e PNG; il layout stabile; i difetti dello scontro e fuori; «per stordire», i nemici a fasce, gli oggetti come comando e la scheda Bilanciamento; le persone (custodia, alias, PNG che combatte); le missioni proposte dai PNG; il tempo, la luna e le strade; il nome noto ovunque; le conferme dentro la pagina | D497–D511, D513 |
| **Preset dei PNG e mondo** | i preset sono voci del catalogo, con le abilità di contesto; il nome del mondo è un dato della campagna | D514–D516 |
| **Il modello dei dati** | i dati che si perdevano (B3–B6); il portatore unico, che può avere tutto; un vocabolario, una fonte; gli ultimi numeri di regola e gli elenchi del mondo escono dal codice; il catalogo di un DB nuovo viene da un file solo; i tipi del frontend sono generati dal contratto del server; i riferimenti tipati; un concetto, un posto | D517–D520, D522–D524, D526, D528–D530, D533–D535 |
| **Le risposte del 10 e 11 dicembre** | la dotazione comune come fonte di ogni PG; il turno, la morte e le organizzazioni del giocatore; gli usi al giorno e «Nuovo scontro»; la fiducia dei PNG come nota del Master; le scelte provvisorie confermate | D521, D525, D527, D531, D532, D536, D539 |
| **La revisione unica** | le migrazioni compresse nella 0136, che fa lo schema intero; un DB più vecchio si ferma senza essere toccato | D539 |
| **Il tempo di ciascuno, dopo il primo passo** | i fatti di un PG portano il suo presente; chi è indietro recupera giocando o a forfait; le letture che osservano; il programma tiene le copie di com'erano PNG ed esemplari (revisione 0142), che le letture del giocatore non usano ancora; chi rientra nella conta riparte dalla frontiera | D540–D542, D561, D569 |
| **Le risposte del tavolo di gruppo del 16 dicembre** | l'improvvisato del giocatore come richiesta; gli effetti di talenti, razze e oggetti scritti dove il Master li incontra; un costo in ogni risorsa; il motivo di una correzione; «Annulla» che conserva i dadi; gli esiti e il bottino della chiusura; le offerte che danno una fonte, con «Rimanda»; il critico e i dadi in chiaro; la proposta di chiudere una missione; «A terra» come status e «inerme» a 0 HP; la scala dei talenti per livello (revisioni 0138–0141, 0143); i PNG incontrati nei Legami, con «Presenta» del Master (revisione 0144) | D543–D560, D570, D586 |
| **La memoria** | un PG e un PNG ricordano ciò che hanno visto, com'era; i registri e la cronaca non cambiano quando si impara qualcosa dopo; i ricordi si raccontano, anche falsi, e si depositano nell'archivio di un'organizzazione; il Master dà un permesso o una notizia; i luoghi si conoscono un pezzo alla volta, con la data, e di una cosa si può sapere solo che c'è | D587, D588, D591–D593, D595, D596 |
| **Le opere e i requisiti** | un oggetto creato da qualcuno ha numeri, promesse, qualità e difetti suoi; il Master le crea dal catalogo o rielabora una copia sola; chi non ha i requisiti di un oggetto non lo equipaggia. (revisione 0158) | D649, D682, D682-T |
| **Il lavoro dell'artigiano** | il Master scrive pezzi, progetti e mestieri che si aiutano, e apre un lavoro; chi lavora tira un passaggio alla volta o fino a uno stop, con fatica, tempo, materiali, avvisi e pezzi persi; il Master conferma e nasce l'opera, con il suo costo. Un difetto toglie un gradino di qualità e di rarità, e sotto Scadente si rompe. Con la ricetta, chi è del mestiere preme un bottone e riesce sempre; un pezzo risolto si rimette in altre opere senza tirare; chi riesce con un'abilità che non ha la impara. Il giocatore propone un progetto e il Master lo approva; di ciò che ha già fatto può chiedere la ricetta, e una ricetta si vende con un'offerta. Attrezzi, tecniche e il luogo in cui si lavora contano mentre si usa quell'abilità; i materiali portano all'oggetto le loro righe, che chi gioca legge solo dopo esserci riuscito. Per ogni progetto, e mentre si compone una proposta, si legge dove si arriverebbe e quante volte ci si riesce; prima di cominciare si può dare meno forza a una promessa (revisione 0173). A lavoro finito il programma propone quanto hanno imparato la promessa e il mestiere, in una richiesta sola per personaggio | D643–D670, D686-T, D687, D688, D691, D704, D705, D708, D712 |
| **Il motore economico** | pagare in monete, con il resto; lo scambio e l'offerta al prezzo, con il perché di ogni prezzo; il cambio di valuta; il registro dei movimenti e che cosa si annulla; paghe, debiti, tributi e casse, a scadenza; il mercato che si muove da solo e i luoghi collegati; il guadagno e le passive del mercante; gli eventi che, mentre durano, pesano sui luoghi (una carestia); la sezione Economia, dove il giocatore legge solo ciò che il suo PG conosce (revisione 0156) | D605–D641 |

Le regole così come valgono oggi, ognuna con il test che la verifica: [REGOLE/](migrazione/REGOLE/).
Il contratto delle rotte: [API.md](API.md). Lo schema delle tabelle: [SCHEMA_TABELLE.md](migrazione/SCHEMA_TABELLE.md).

## Qualità

- **Test backend**: 2493, serie intera in parallelo (`pytest -n auto`, circa 5 minuti; vedi [TEST.md](TEST.md)).
- **Test frontend**: 448, controllo dei tipi (`npx tsc -b`) pulito.
- **Revisione del database**: la catena parte dalla 0136 (D539) e arriva alla 0156; `test_migrazioni.py` prova la copia di sicurezza, le foreign
  key e il rifiuto di un DB troppo vecchio.

## Dati veri

- Il database vero (`backend/statisfy.db`) è alla **0155**: passa alla 0156 al prossimo avvio del server, che prima ne
  fa una copia. La copia di prima del 4 dicembre è conservata, portata alla
  0136, in `backend/statisfy-ripristino-0136.db`.
- Un DB più vecchio della 0136 si porta alla 0136 con il programma del commit `1d40634`, l'ultimo con la catena intera.
- Al rilascio sul server i dati verranno azzerati (D59): le revisioni non convertono i dati vecchi.

## Aperto

**Deciso, da costruire**
- **Il viaggio nel tempo** e il resto del tempo asincrono (D468–D474, D480–D484): il resto del registro delle
  osservazioni (oggi le letture di un regno, D481), le
  istantanee, le differite, l'aggregazione, il recupero scelto dal giocatore, gli annunci per presente, Tempus e i
  portali, il paradosso nel backlash ([STUDIO_TEMPO_ASINCRONO.md](STUDIO_TEMPO_ASINCRONO.md) §5.2, §8). Ripreso il 12/12:
  fatti il 13/12 i fatti di un PG al suo presente (D540), il recupero di chi è indietro con R-2 (D541) e le letture
  che osservano (D542). Il seme delle istantanee (D561, revisione 0142) tiene le
  copie; il passo dopo sono le letture del giocatore dalla copia. Decisi e da costruire: scrivere nel passato e il ramo
  di chi viaggia (D562, D563, D566, D567), la crescita datata dei PNG (D564), il viaggio nel futuro e il
  paradosso (D574–D585, D594, D597–D604). Le domande della
  [spec](SPEC_VIAGGIO_NEL_TEMPO.md) sono chiuse; restano da confermare le tre ipotesi segnate nel suo testo.

- **Le routine, ciò che resta**: il costo del viaggio verso il terreno di caccia, che aspetta la mappa (D709); l'ecosistema fra i terreni di caccia, che arriva con la mappa (D710)
  ([STUDIO_ROUTINE.md](migrazione/STUDIO_ROUTINE.md)).

**Da fare, con uno studio già scritto**
- Il crafting e le professioni ([FLUSSO_CRAFTING.md](migrazione/FLUSSO_CRAFTING.md), D643–D678): portano il
  costo di ciò che si forgia (D632, D656), poi l'incantamento (D163). Gli influssi ci sono (D723), e i materiali
  che reagiscono o passano un effetto (D724).
  Usura, riparazione e raccolta ci sono (D716), e così lo scomporre e le versioni delle ricette (D718).
- La mappa dei luoghi e dei regni ([STUDIO_MAPPA.md](migrazione/STUDIO_MAPPA.md)).

**Da fare, ancora senza studio**
- La chat fra giocatori.

**Il motore economico, ciò che manca** ([REGOLE/oggetti.md](migrazione/REGOLE/oggetti.md), «Da fare nel programma»)
- Un PNG senza monete non paga dal mondo; fra due giocatori l'annullamento di uno scambio passa dal Master.
- Che cosa cambia per un periodo quanto gira una categoria è rimandato (D630).

**Contratti ancora senza codice**
- D209, i miracoli analoghi fra dei diversi; il PNG immortale; la missione segreta che si apre a un'ora; il
  carico degli oggetti (D167).
- Il modello linguistico (D14): verrà quando l'autore lo dirà.

Dettagli punto per punto: [DA_RIVEDERE.md](migrazione/DA_RIVEDERE.md).
