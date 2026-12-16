# Time Warp (Virtual Time) e rollback netcode come analogie del tempo asincrono di STATISFY

Note di ricerca (14/12/2026). Fonti primarie dove raggiungibili: le slide del corso di Fujimoto (SIGSIM courseware,
testo estratto dai PDF), l'header e la guida di GGPO, la documentazione di GGRS, la serie di Infil. Il paper di
Jefferson 1985 esiste solo come scansione (copia LLNL, non leggibile come testo): le sue frasi arrivano dal riassunto
con citazioni di Adrian Colyer, quindi sono **secondarie** (citazioni fedeli ma non verificate sulla pagina).
Breathing Time Buckets e Moving Time Window: articoli originali non raggiunti; ciò che ne dico è segnato «a memoria» o
«secondario». Lato STATISFY ho letto D543–D549 in `docs/migrazione/DECISIONI_GAME_DESIGN.md` (righe 5223–5348) e
`docs/STUDIO_TEMPO_ASINCRONO.md` §11 (righe 555–631).

Tabella di sintesi della corrispondenza (dettagli e fonti nelle sezioni):

| Time Warp / netcode | STATISFY | Verdetto |
|---|---|---|
| LVT | presente del PG | regge |
| GVT | frontiera | regge solo in parte: GVT include i messaggi in volo e la monotonia è derivata, non decretata; il vero «GVT» per buttare le copie è frontiera − portata massima |
| LP inattivo con LVT = +∞ | PG che «non conta» | regge, con un buco: chi rientra sotto la frontiera |
| fossil collection | buttare le copie sotto la portata | regge, ma spostata: in TW si butta sotto GVT, qui sotto GVT − portata |
| straggler | scrittura nel passato (Tempus) | regge sulla forma, non sul senso: in TW è un errore d'ordine, qui un atto voluto |
| lazy cancellation | merge pulito | vicino, non uguale; granularità diversa |
| lazy re-evaluation | — (salto della ricomputazione pigra) | utile solo per le letture |
| output commit | giocato | **invertito**: TW non mostra nulla prima del commit, STATISFY mostra tutto e poi gestisce il conflitto |
| eventi sopra GVT provvisori | futuro ipotetico | regge, ma il commit va legato alla frontiera, non all'ora del mondo |
| risk-free / BTB (messaggi trattenuti) | ramo visibile solo a chi c'è (D549) | regge bene |
| throttling / scheduling contro chi fa rollback | fatica temporale (D545) | regge |
| finestra mobile (MTW), max prediction frames | ampiezza della zona in movimento | manca in STATISFY |
| spettatori con soli input confermati | chi è fuori dal ramo lo vede alla fusione (D549, D548) | regge |
| checksum / SyncTest | — | manca: idea per i test |

## 1. Il GVT corrisponde davvero alla frontiera (minimo dei tempi locali, monotono)? Che cosa si rompe?

### Takeaway
Solo in parte. Il GVT di Jefferson è il minimo dei clock locali **e** dei timestamp dei messaggi spediti e non ancora
elaborati; la sua monotonia è una conseguenza (nessun rollback può scendere sotto di esso), non una regola imposta. La
frontiera di STATISFY ignora ciò che è «in volo» (rami aperti, conseguenze differite, annunci) e impone la monotonia
per decreto: così un ramo aperto sopra la frontiera può fondersi, alla fine del viaggio, sotto una frontiera che nel
frattempo l'ha superato. E la passiva che scende sotto la frontiera non ha equivalente in Time Warp, dove sotto il GVT
non si torna mai.

### Cited Findings
- Ogni processo ha un clock virtuale locale che «changes only between events»; un processo senza messaggi porta il
  clock a +∞ — [Colyer su Jefferson 1985](https://blog.acolyer.org/2015/08/20/virtual-time/) (secondaria).
- Definizione: «GVT is the minimum of (i) all virtual times in all virtual clocks at time r» e (ii) i tempi virtuali
  di invio dei messaggi spediti ma non ancora elaborati; operativamente un limite inferiore che include i messaggi non
  ancora confermati e quelli in coda non elaborati; può essere stimato in ritardo («low watermark») — [Colyer su
  Jefferson 1985](https://blog.acolyer.org/2015/08/20/virtual-time/).
- Monotonia: «Because local clocks always move forward, GVT always moves forward» (i clock locali possono tornare
  indietro, ma i rollback non scendono sotto il GVT) — [Colyer su Jefferson
  1985](https://blog.acolyer.org/2015/08/20/virtual-time/).
- Fujimoto: «GVT(t): lower bound on time stamp of any future rollback at wallclock time t», serve a «commit I/O
  operations, reclaim memory»; tutti i rollback sono causati da un messaggio (o antimessaggio) che arriva nel passato
  di un LP, quindi contano i messaggi in transito; le antimessage ancora nella coda di uscita non contano, solo quelle
  spedite — [Fujimoto, Computing GVT](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-12-ComputingGlobalVirtualTime.pdf).
- I due problemi del calcolo distribuito: *transient message problem* (messaggi spediti e non ricevuti) e
  *simultaneous reporting problem* (minimi locali riportati in istanti diversi). Samadi: ack per ogni messaggio e ack
  «marcati» dopo il report. Mattern: due tagli consistenti, colori degli LP e dei messaggi, contatori vettoriali,
  asincrono e senza ack; GVT = min(minimi locali lungo C2, timestamp dei messaggi rossi) — [Fujimoto, Computing
  GVT](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-12-ComputingGlobalVirtualTime.pdf);
  [Fujimoto, Global Control](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-13-TimeWarpGlobalControl.pdf).
- Con la *message sendback* serve una nuova definizione di GVT: minimo fra i timestamp di ricezione degli eventi non
  (o parzialmente) elaborati e i timestamp di **invio** dei messaggi rimandati indietro in transito — [Fujimoto, Memory
  Management](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-15-MemoryManagement.pdf).
- Località (lato conservativo, LBTS): «The distance from LPA to LPB is the minimum amount of simulated time that must
  elapse for an event in LPA to affect LPB»; LBTS_i = min_j(N_j + D_ji); esempio degli aeroporti: con le distanze un
  evento alle 10:45 a JFK si elabora insieme a uno alle 10:00 a SAN — [Fujimoto, Synchronous Algorithms
  II](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-10-SynchronousAlgorithms2.pdf).
- STATISFY: «La frontiera va solo avanti. Resta il presente più indietro fra chi conta, ma non torna mai indietro: chi
  viaggia nel passato non la sposta»; sotto la frontiera si va solo con una passiva — D549,
  `docs/migrazione/DECISIONI_GAME_DESIGN.md:5328-5332`.
- STATISFY: il ramo si fonde quando il viaggio finisce; sopra la frontiera si apre con Tempus — D549, righe 5330-5338.

### Inferences
- **LVT = presente del PG regge.** Anche «PG che non conta» ha un equivalente esatto: l'LP senza messaggi con clock
  +∞. Ma in Time Warp quell'LP può ricevere un messaggio e tornare finito, sempre sopra il GVT. In STATISFY, se un PG
  che «non contava» rientra con un presente sotto la frontiera, è uno straggler sotto il GVT: serve una regola (o
  rientra alla frontiera, o il suo rientro è un viaggio con passiva). Non ho trovato nelle decisioni lette come si
  rientra fra «chi conta».
- **Il buco principale: i rami aperti sono messaggi in transito.** Un ramo aperto all'ora T (sopra la frontiera, per
  D549) porterà una scrittura a T quando si fonde. In Time Warp un messaggio in volo con timestamp T trattiene il GVT
  ≤ T; con la frontiera di D549 («chi viaggia non la sposta») gli altri PG possono superare T, la frontiera sale oltre T
  e la fusione arriva **nella storia fissata** senza passiva. Correzione alla Time Warp: frontiera = min(presenti di
  chi conta, ora d'origine dei rami aperti, ora delle conseguenze differite non ancora atterrate). Resta monotona,
  perché un ramo si apre solo sopra la frontiera: viene solo trattenuta. Alternativa: dichiarare che una fusione
  finita sotto la frontiera è come un viaggio con passiva. È un punto da proporre all'autore (tocca D549), non da
  scegliere.
- **La passiva sotto la frontiera rompe l'analogia.** In TW sotto il GVT il passato è commesso e i fossili sono
  buttati. In STATISFY il punto davvero irreversibile («lower bound on any future rollback», Fujimoto) è
  **frontiera − portata massima della campagna**: è quello il GVT nel senso di Fujimoto, e coincide con dove D549 butta
  le copie. La frontiera è invece il GVT «di base», per chi non ha la passiva.
- **Monotonia decretata vs derivata.** In TW la monotonia regge perché nessuno straggler può avere timestamp sotto il
  GVT (il GVT li conta). In STATISFY la monotonia è una regola: va bene, ma tutto ciò che può scrivere sotto (passiva,
  fusione tardiva) deve avere una regola sua, perché il calcolo non lo impedisce.
- **Samadi e Mattern servono poco**: STATISFY ha un server e un DB solo, il minimo è una query, non c'è la fotografia
  distribuita. La lezione utile è solo «conta ciò che è in volo».
- **Idea dalla località (LBTS con distanze)**: una frontiera per PG, min sui presenti degli altri + il tempo di viaggio
  sulla mappa, lascerebbe libero chi è lontano. Però la memoria del progetto dice che le distanze della mappa sono
  contratti futuri non vincolanti: idea da tenere lì, non da proporre ora.

### Gaps
- Il testo originale di Jefferson 1985 (§ su GVT, ricezione dei messaggi a +∞) non è stato letto direttamente:
  scansione non estraibile.
- Non ho verificato nel codice come oggi si calcola «chi conta» né se un ramo aperto trattiene la frontiera.

## 2. Che cosa fanno i sistemi Time Warp per limitare profondità del rollback e memoria? Quale corrisponde alla «portata»?

### Takeaway
Time Warp non limita la profondità verso il passato (è limitata dal GVT per costruzione); limita **l'ottimismo verso
il futuro** (finestre, blocco, rollback artificiale, cancelback) e la memoria (fossil collection, salvataggio
incrementale o rado). La portata di STATISFY non corrisponde a nessuno di questi: è una fossil collection spostata in
basso di una finestra. Ciò che manca a STATISFY è l'altra metà: un limite a quanto il PG più avanti può staccarsi dalla
frontiera.

### Cited Findings
- Fossil collection: «any message with a virtual receive time less than GVT can be discarded»; si buttano anche tutti
  gli stati salvati più vecchi del GVT tranne uno — [Colyer su Jefferson
  1985](https://blog.acolyer.org/2015/08/20/virtual-time/). Varianti: batch dopo ogni GVT («reclaim memory and commit
  I/O operations») o al volo, riusando un buffer solo se il suo timestamp è sotto il GVT — [Fujimoto, Global
  Control](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-13-TimeWarpGlobalControl.pdf).
- Il problema: Time Warp usa molta più memoria del sequenziale anche con la fossil collection; «Memory consumption can
  be unbounded because an LP can execute arbitrarily far ahead of other LPs». Rimedi elencati: salvataggio rado o
  incrementale, pruning, blocco degli LP troppo ottimisti, rollback per recuperare memoria, message sendback — [Fujimoto,
  Memory Management](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-15-MemoryManagement.pdf).
- Message sendback: si restituisce un messaggio al mittente, che di solito fa rollback al tempo di invio; si possono
  rimandare solo messaggi con tempo di invio > GVT — stessa fonte.
- Cancelback (Jefferson 1990, «Virtual Time II: Storage Management»): estensione di Time Warp che affianca alla fossil
  collection un modo per liberare memoria quando manca; senza di essa il comportamento di Time Warp «can be unstable»;
  Lin e Preiss la descrivono come il primo protocollo di memoria ottimale — [secondario, risultati di ricerca su
  Jefferson 1990 e Lin-Preiss](https://www.cs.mcgill.ca/~carl/cancelback.pdf) (il PDF non è stato letto).
- Protocolli «storage optimal»: memoria O(M) del sequenziale; basta tenere gli eventi con tempo di invio < GVT e tempo di
  ricezione > GVT, tutto il resto si può cancellare (si ricrea). Artificial rollback: quando finisce la memoria si
  ordinano gli LP per tempo, si riporta il più avanti al tempo del secondo, e così via — [Fujimoto, Memory
  Management](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-15-MemoryManagement.pdf).
- Altri protocolli ottimistici, «Principal goal: avoid excessive optimistic execution»: finestre («only execute events
  in a moving window (simulated time, memory)»), risk-free («only send messages when they are guaranteed to be
  correct»), rollback aggiuntivi, ibridi, «scheduling-based: discriminate against LPs rolling back too much»,
  adattivi — stessa fonte. Fra i contro dell'ottimismo: «rollback thrashing may occur».
- Moving Time Window: eventi elaborati solo in una finestra di tempo simulato sopra il GVT, attribuita a Sokol et al.
  1988 / Sokol e Stucky 1990 — [secondario, risultati di
  ricerca](https://www.informs-sim.org/wsc98papers/067.PDF) (articolo originale non letto).
- Breathing Time Buckets (Steinman, SPEEDES) — **a memoria, non verificato**: gli eventi si elaborano in modo
  ottimistico ma i messaggi generati non escono finché il ciclo non raggiunge l'«event horizon» (il minimo timestamp
  dei nuovi messaggi del ciclo); quindi niente antimessaggi fra processori. È la forma «risk-free» elencata da
  Fujimoto.
- Salvataggio dello stato: copia di tutto prima di ogni evento (costosa in memoria); **rado** ogni N eventi con
  «coast forward» fino a T, durante il quale bisogna «turn off message sends», altrimenti si causano rollback anche
  sotto il GVT; **incrementale**: un «change log» col valore precedente, rollback scorrendo il log al contrario;
  **reverse computation**: si calcola l'inverso invece di salvare — [Fujimoto, State
  Saving](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-14-TimeWarpStateSaving.pdf).
- STATISFY: «Quanto indietro è un dato della passiva… Il mondo ricorda com'erano le cose fino alla portata più lunga fra
  le passive della campagna; sotto non ricorda nulla» — D549, righe 5333-5335. «Si ricorda com'era prima di ogni
  cambio» — D543, riga 5234. Fatica temporale: +10% al costo degli incantesimi, ogni viaggio ne aggiunge — D545,
  righe 5273-5275; D549 riga 5342.

### Inferences
- **Portata = orizzonte della fossil collection, non una finestra di ottimismo.** In TW si butta sotto il GVT; in
  STATISFY sotto frontiera − portata massima. È coerente col §1: quello è il vero GVT dell'irreversibile.
- **Conseguenza da segnalare**: la portata più lunga della campagna decide la memoria di tutti. In TW la memoria è
  legata a quanto gli LP corrono avanti; qui anche a quanto lontano arriva la passiva più forte. Una passiva nuova con
  portata maggiore non può recuperare copie già buttate: va detto all'autore che alzare la portata vale solo da allora
  in avanti (è conforme a D549 «sotto non ricorda nulla», ma va scritto).
- **D543 è salvataggio incrementale** (change log con il valore di prima). La copia a T usata come base del merge è un
  checkpoint. La lezione del *coast forward*: ricalcolare lo stato da un checkpoint (il tempo pigro dei PNG, D388) deve
  **spegnere gli effetti collaterali** (inneschi, annunci, conseguenze): se il calcolo pigro fa scattare un innesco ogni
  volta che si legge, lo fa scattare due volte. Da controllare nel codice e da coprire con un test.
- **Storage optimal**: basta conservare ciò che attraversa il confine (inviato sotto, atterra sopra). In STATISFY sono
  le conseguenze differite e gli annunci non ancora arrivati (D548): devono sopravvivere alla potatura delle copie.
- **Ciò che manca: una finestra (MTW).** Più la zona in movimento è larga (frontiera → presente più avanzato), più ciò
  che è giocato cresce e più i merge vanno al Master: è l'equivalente del rollback thrashing. Una regola del Master
  (D26, seme provvisorio) «distanza massima dalla frontiera», oltre la quale chi è avanti aspetta o chi è indietro
  recupera (D541), è la Moving Time Window. Proposta per l'autore: cambia il tavolo (chi è avanti può dover aspettare).
- **Cancelback e artificial rollback non si traducono**: riportano indietro l'LP più avanti, cioè cancellerebbero il
  gioco di un giocatore. Al tavolo l'equivalente accettabile è solo il **blocco** (il più avanti aspetta), non il
  rollback.
- **La fatica temporale è throttling** del tipo «scheduling-based: discriminate against LPs rolling back too much»:
  penalizza chi provoca riscritture ripetute. Corrispondenza buona.
- **BTB / risk-free = il ramo di D549**: chi è nel ramo agisce in modo ottimistico ma nessun effetto esce verso gli
  altri prima della fusione; quindi niente annullamenti a catena verso terzi. È la scelta che in letteratura elimina gli
  antimessaggi.

### Gaps
- Testo di Jefferson 1990 (cancelback), Sokol 1988 (MTW) e Steinman (BTB) non letti: definizioni da fonti secondarie o
  a memoria.
- Non so se STATISFY abbia già un limite all'ampiezza della zona in movimento: non l'ho trovato in D543–D549.

## 3. Lazy cancellation e lazy re-evaluation: definizioni esatte; il merge pulito è una delle due?

### Takeaway
Nessuna delle due esattamente. La lazy cancellation confronta **i messaggi rigenerati** con quelli già spediti e
annulla solo quelli diversi; la lazy re-evaluation confronta **stato e coda d'ingresso** e, se coincidono, salta in
avanti. Il merge di STATISFY confronta l'effetto del gesto (B − A) con ciò che i PG hanno visto o toccato: è parente
della lazy cancellation (ciò che è uscito verso gli altri e non cambia non si corregge), ma a grana di entità e con un
giudice umano quando l'uscita cambia. È più vicino al controllo ottimistico di concorrenza dei database (validazione
dell'insieme letto), che Jefferson cita fra le applicazioni del Virtual Time.

### Cited Findings
- Lazy cancellation: «re-execution after rollback may generate the same messages as the original execution»; al
  rollback non si spediscono subito gli antimessaggi, si ricalcola in avanti e «only send anti-message if recomputation
  does NOT produce the same message again». Costi: confronto dei messaggi, «delay in canceling wrong computations», più
  memoria. «Empirical data indicate 10% improvement typical» — [Fujimoto, Memory
  Management](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-15-MemoryManagement.pdf).
- Lazy re-evaluation: «re-execution of event after rollback may be produce same result (LP state)»; non si buttano gli
  stati dei calcoli annullati; durante il ricalcolo, «if the state vector and input queue match that of the original
  execution, immediately "jump forward"». Funziona «if straggler does not affect LP state (query events)»;
  «Typically does not improve overall performance» — stessa fonte. Sommario: «Conventional wisdom is lazy
  re-evaluation costs outweigh the benefits».
- Tesi di West (1988): lazy re-evaluation fino al 38% meglio della lazy cancellation in applicazioni specifiche, con
  fino a 25 volte la memoria del sequenziale — [secondario, risultato di ricerca su
  West](https://eecs.ceas.uc.edu/~paw/classes/ece975/sp2011/papers/west-88.pdf) (PDF non letto).
- Cancellazione aggressiva (quella di base di Jefferson): al rollback si spediscono gli antimessaggi per tutto ciò che è
  stato inviato dopo il tempo del rollback; un messaggio e il suo antimessaggio nella stessa coda «immediately
  annihilate one another» — [Colyer su Jefferson 1985](https://blog.acolyer.org/2015/08/20/virtual-time/).
- Retrazione ≠ cancellazione: la retrazione è un annullamento chiesto dall'applicazione (togliere un evento
  programmato), la cancellazione è dell'esecutivo e trasparente — [Fujimoto, Memory
  Management](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-15-MemoryManagement.pdf).
- Jefferson presenta il Virtual Time anche per il «database concurrency control» — [risultato di ricerca
  sull'abstract](https://www.academia.edu/123891749/Virtual_time).
- STATISFY: merge pulito se il cambio non tocca il giocato; giocato = ciò che un PG ha visto o toccato dopo l'ora del
  cambio; si controllano l'entità cambiata e i fatti che la citano, le conseguenze più lontane le racconta il Master;
  «L'effetto del cambio è solo ciò che il gesto cambia» — D544, righe 5247-5254. Contano come osservazione le letture
  che mostrano lo stato di un'entità — D542, righe 5213-5216.

### Inferences
- **B − A è proprio l'insieme che la lazy cancellation annullerebbe**: A è l'esecuzione originale, B la riesecuzione
  con lo straggler; si correggono solo le differenze. Fin qui coincide.
- **Differenza 1, la grana.** La lazy cancellation confronta il messaggio intero; D542 conta come osservazione la
  lettura di un'entità intera. Così un PG che ha guardato la scheda di un regno dopo T rende «in conflitto» ogni cambio
  a quel regno, anche se il dato cambiato non era sulla scheda o era uguale in A e in B. Miglioramento alla lazy
  cancellation: conflitto solo se **il valore osservato** in A differisce da quello in B. Richiede di salvare che cosa
  è stato mostrato, non solo che l'entità è stata vista: è un cambio del modello del giocato, da chiedere all'autore.
- **Differenza 2, la cascata.** In TW gli antimessaggi si propagano da soli a tutti i dipendenti (fino al GVT, «no
  domino effect» oltre l'inizio). D544 taglia la cascata al primo livello (entità + fatti che la citano) e affida il
  resto al racconto: è una difesa voluta contro il rollback a catena, che TW non ha.
- **Differenza 3, la riesecuzione.** Per calcolare B bisogna rigiocare sopra base + gesto i fatti dei PG datati dopo T
  (D540). In TW e in GGPO la riesecuzione con gli stessi input è sempre valida; qui un input di un giocatore può
  diventare impossibile (il lupo è già morto, la spada non c'è più): è esattamente il punto in cui serve il Master. È il
  confine dell'analogia: gli input umani non sono indipendenti dal contesto.
- **Lazy re-evaluation serve solo per le letture**: un'osservazione (D542) è un «query event», non cambia lo stato.
  Quindi un merge che tocca solo entità lette ma non cambiate da nessun fatto successivo può saltare il ricalcolo. Per
  il resto la letteratura dice che non conviene.

### Gaps
- Non ho la definizione originale di Gafni (1988) della lazy cancellation: uso le slide di Fujimoto.
- Non ho verificato nel codice (`D544-T` è «da costruire») come si intende calcolare A e B.

## 4. Output commit: regola esatta; «ciò che un giocatore ha visto» è equivalente?

### Takeaway
La regola di Jefferson: un output verso il mondo esterno si esegue fisicamente **solo quando il GVT supera** il tempo di
ricezione del messaggio che lo contiene; prima resta trattenuto, così il mondo esterno non vede mai nulla di
provvisorio. Il giocato di STATISFY è il contrario: il giocatore vede subito lo stato provvisorio sopra la frontiera, e
ciò che ha visto diventa un vincolo da gestire dopo. Equivalente come concetto (l'output verso un umano è
irreversibile), opposto come politica: TW previene, STATISFY rileva e fa giudicare. La politica di STATISFY è quella
della rollback netcode, che mostra subito i frame speculativi e corregge a vista.

### Cited Findings
- «Output can only be physically performed when GVT exceeds the virtual receive time» del messaggio con il comando;
  dopo, nessun antimessaggio può annullarlo, e gli output escono in ordine di tempo — [Colyer su Jefferson
  1985](https://blog.acolyer.org/2015/08/20/virtual-time/).
- Si trattano come I/O anche il rilascio di memoria («Only release memory when GVT has advanced past…») e gli errori:
  «do not abort program until the error is committed» — [Fujimoto, Memory
  Management](https://sigsim.acm.org/conf/mskr/Courseware/Fujimoto/Slides/FujimotoSlides-15-MemoryManagement.pdf).
- GGPO mostra subito il frame speculativo: «What the current player sees at the current frame may be correct, but it
  may not be»; durante la riesecuzione non si disegna e l'audio aspetta — [GGPO
  README](https://raw.githubusercontent.com/pond3r/ggpo/master/doc/README.md).
- Gli artefatti visibili della correzione: i personaggi possono «suddenly jump around a little bit», le mosse remote
  appaiono già avanzate di qualche frame — [Infil, Rollback Netcode](https://words.infil.net/w02-netcode-p4.html).
- STATISFY: «Il giocato è ciò che un PG ha visto o toccato (D481, D542), dopo l'ora del cambio» — D544, riga 5250;
  «La cronaca resta com'era, con il segno della fusione… il diario di Lyra dice ancora "morto", con "fuso dal ramo di
  Erica"» — D549, righe 5345-5346; «La storia di chi viaggia è giocato» — D549, riga 5347.

### Inferences
- **Giocato = l'insieme degli output già eseguiti prima del commit.** In TW questo insieme è vuoto per costruzione. In
  STATISFY non può esserlo, perché il gioco consiste nel mostrare il mondo ai giocatori sopra la frontiera; l'unica
  alternativa TW (non mostrare nulla finché la frontiera non passa) bloccherebbe chi è avanti. Quindi la scelta di
  STATISFY è obbligata, non un difetto.
- **La cronaca con il segno della fusione (D263, D549) è il «teletrasporto» della netcode** reso narrativo: la
  correzione resta visibile invece di essere nascosta. Coerente con D263 (ciò che è chiuso resta come storia).
- **Idea da TW, «tratta come I/O ciò che è irreversibile»**: fra gli effetti di un ramo, quelli irreversibili per il
  mondo (morte di un PG, un annuncio a tutti, la distruzione di un oggetto unico) potrebbero essere trattenuti fino
  alla fusione, come gli errori in TW non abortiscono finché non sono commessi. D549 già lo fa per la visibilità (chi è
  fuori dal ramo non lo vede prima della fusione), quindi è più una conferma che una proposta.
- **Dove l'equivalenza cede**: in TW l'output è un fatto binario (eseguito o no). Il giocato di STATISFY ha un peso (il
  paradosso per «chi l'ha visto», D545): più osservatori, più costo. TW non ha nulla del genere; è un'aggiunta di
  STATISFY, non un'analogia.

### Gaps
- Il testo di Jefferson sulle «outside world» commit non è stato letto in originale.

## 5. Rollback netcode: previsione degli altri giocatori, finestra massima, desync, spettatori; che idee per il futuro ipotetico?

### Takeaway
GGPO e GGRS eseguono subito con l'input locale, prevedono l'input remoto (di solito «ripete l'ultimo»), salvano lo
stato a ogni frame, e quando arriva l'input vero diverso caricano e rigiocano; un limite fisso di frame previsti (8 in
GGPO e GGRS) oltre il quale il gioco si ferma; un ritardo d'ingresso fisso sotto il quale la previsione non serve;
checksum per scoprire le divergenze; spettatori che ricevono solo input confermati. Per STATISFY la lezione più forte:
la routine approvata di un PG (D381) è la sua «previsione dell'input», e il futuro ipotetico è esecuzione speculativa
che va confermata quando la **frontiera** (non l'ora del mondo) supera la data. Attenzione: il futuro ipotetico non è
ancora deciso (studio §11.5, domande aperte).

### Cited Findings
- Previsione ed esecuzione speculativa: «GGPO predicts what the other player is likely to do based on past inputs»;
  se la previsione era sbagliata il motore torna «to a frame before the erroneously speculated inputs» e rigioca.
  Requisiti: motore «fully deterministic», salvataggio e caricamento dello stato, avanzamento frame per frame. Latenze
  tipiche 5-150 ms, cioè circa 1-9 frame a 60 FPS — [GGPO README](https://raw.githubusercontent.com/pond3r/ggpo/master/doc/README.md).
- La previsione di Infil: si duplica l'ultimo input noto del giocatore remoto; se era giusta, nessun rollback. Il
  ritardo d'ingresso si fissa all'inizio e «never changes»; il rollback copre ciò che arriva oltre (0-8 frame a scelta,
  3 fissi in Killer Instinct e Injustice 2) — [Infil](https://words.infil.net/w02-netcode-p4.html).
- GGRS: predittori `PredictRepeatLast` e `PredictDefault` — [GGRS setup](https://docs.rs/crate/ggrs/latest/source/docs/setup.md).
- Finestra massima: `GGPO_MAX_PREDICTION_FRAMES` = 8 — [ggponet.h](https://raw.githubusercontent.com/pond3r/ggpo/master/src/include/ggponet.h);
  quando GGPO «has reached its internal prediction limit», `ggpo_synchronize_inputs` non restituisce OK e «you should
  not advance your game state» — [GGPO Developer
  Guide](https://raw.githubusercontent.com/pond3r/ggpo/master/doc/DeveloperGuide.md). GGRS: predizione massima 8 per
  default; con 0 «game stalls until all remote inputs are confirmed» (lockstep) — [GGRS
  sessions](https://docs.rs/crate/ggrs/latest/source/docs/sessions.md).
- Sincronizzazione del tempo: l'evento `GGPO_EVENTCODE_TIMESYNC` con `frames_ahead` dice al client quanti frame è
  avanti (e quindi di rallentare); `ggpo_set_frame_delay` cambia il ritardo d'ingresso — [ggponet.h](https://raw.githubusercontent.com/pond3r/ggpo/master/src/include/ggponet.h).
- Desync: `save_game_state` può calcolare un checksum dello stato; `ggpo_start_synctest` fa un rollback a ogni frame per
  trovare errori di determinismo — [GGPO Developer Guide](https://raw.githubusercontent.com/pond3r/ggpo/master/doc/DeveloperGuide.md);
  [ggponet.h](https://raw.githubusercontent.com/pond3r/ggpo/master/src/include/ggponet.h). GGRS: rilevamento desync
  con un intervallo; SyncTest «simulates a rollback and re-runs the last n frames» e confronta i checksum; *sparse
  saving*: «Only save state at the last confirmed frame» — [GGRS sessions](https://docs.rs/crate/ggrs/latest/source/docs/sessions.md).
- Spettatori: «The host broadcasts all confirmed inputs to the spectator»; se lo spettatore è più di 10 frame indietro
  accelera — [GGRS sessions](https://docs.rs/crate/ggrs/latest/source/docs/sessions.md). GGPO: `GGPO_MAX_SPECTATORS`
  = 32 — [ggponet.h](https://raw.githubusercontent.com/pond3r/ggpo/master/src/include/ggponet.h).
- STATISFY: recupero a forfait con le routine approvate (D381) — D541, righe 5198-5203; chi è fuori dal ramo lo scopre
  alla fusione «come un annuncio» — D549, riga 5343; un annuncio arriva a ciascuno al suo presente — D548, riga 5318.
- STATISFY, futuro: lo studio §11 non è deciso; domanda aperta se ciò che chi è nel futuro vede «fissa il futuro per
  chi arriva dopo», «resta una possibilità che si può ancora cambiare (come la proiezione di Achron)», o vale solo al
  ritorno — `docs/STUDIO_TEMPO_ASINCRONO.md:621-622`.

### Inferences
- **La previsione dell'input esiste già: è la routine.** Per un PG che non gioca un tratto, la routine approvata
  (D381, D541) è ciò che «ripete l'ultimo input». Un futuro ipotetico oltre tutti si può calcolare supponendo che gli
  altri PG seguano le loro routine; quando ciascuno ci arriva davvero, se ha fatto ciò che prevedeva la routine i fatti
  sono confermati (previsione giusta, nessun rollback), se ha fatto altro è una previsione sbagliata e i fatti
  ipotetici che dipendono da lui cadono o vanno al Master. È la seconda lettura dello studio (la proiezione di Achron)
  resa con un pezzo che c'è già. Da proporre, non da scegliere (§11.5 è aperto).
- **Il commit va legato alla frontiera.** In TW e in GGPO un fatto speculativo diventa definitivo quando tutti gli input
  fino a quel tempo sono confermati, cioè quando il minimo dei tempi lo supera. Se il futuro ipotetico fosse confermato
  dall'**ora del mondo** (il tempo del Master) e l'ora del mondo può stare sopra la frontiera, un PG ancora indietro
  potrebbe invalidare un fatto già «confermato». Regola sicura: confermato quando la frontiera passa la data e nessuno
  l'ha contraddetto. Non so come oggi si relazionano ora del mondo e frontiera: va verificato prima di proporlo.
- **La finestra massima (8 frame) è la Moving Time Window della netcode**: oltre il limite si ferma chi è avanti. È lo
  stesso pezzo mancante del §2 (distanza massima dalla frontiera, regola del Master), con lo stesso esito al tavolo
  (aspettare). `frames_ahead` suggerisce l'interfaccia: mostrare a ciascuno quanto è avanti rispetto alla frontiera e
  proporre il recupero a chi è indietro (D541).
- **Ritardo d'ingresso**: equivale a datare ogni gesto un po' più avanti per lasciare tempo agli altri. Al tavolo non ha
  senso: non lo propongo.
- **Spettatori con soli input confermati = D549 e D548**: chi non è nel ramo lo vede solo fuso, e l'annuncio arriva al
  suo presente. Corrispondenza buona; il «catch-up» degli spettatori è il recupero di D541.
- **Checksum e SyncTest sono l'idea più concreta per i test**: rigiocare dalla copia a T i fatti datati fino a oggi
  (il calcolo di A del merge) e confrontare con lo stato vero. Se differiscono, il motore non è deterministico e la base
  del merge è sbagliata: ogni merge diventerebbe falso. Un test «SyncTest» che lo fa su un seme di prova sarebbe la
  verifica di D544-T. *Sparse saving* (salva solo all'ultimo frame confermato) corrisponde a tenere copie solo alla
  frontiera e alle sue portate: conferma la scelta di D549.
- **Dove l'analogia cede**: GGPO assume un motore deterministico e input sempre validi, finestre di 100 ms e due
  giocatori; STATISFY ha giorni di gioco, molti PG, un Master che decide e input che possono diventare impossibili. Il
  rollback in GGPO è invisibile e gratuito; in STATISFY il viaggio è una meccanica con un costo (fatica, paradosso).
  Inoltre in GGPO il rollback corregge un errore di previsione; in STATISFY Tempus crea una causalità nuova voluta: non
  esiste una «linea vera» da ripristinare.

### Gaps
- Non ho letto il codice di GGPO per vedere come gestisce il rollback oltre `GGPO_MAX_PREDICTION_FRAMES` (solo header e
  guida: si ferma).
- Non ho trovato talk GDC primari sul rollback (es. Mortal Kombat/Injustice) in questa ricerca.
- La relazione fra «ora del mondo» e frontiera in STATISFY e la definizione esatta di «futuro ipotetico confermato
  dall'ora del mondo» non stanno nelle decisioni lette: lo studio §11 la lascia aperta.
