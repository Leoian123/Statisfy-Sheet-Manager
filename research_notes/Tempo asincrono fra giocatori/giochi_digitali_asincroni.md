# Giochi digitali con mondo persistente condiviso: ritmi diversi e azioni asincrone (alternative a phasing e freeze)

Legenda fonti: **[U]** = ufficiale (sviluppatore/editore, documentazione o regolamento del gioco); **[C]** = comunità (wiki, forum, guide di fan); **[S]** = stampa/terzi.
Legenda costo (stima mia, non da fonte): **B** basso, **M** medio, **A** alto, riferito a un motore con stato per-personaggio e un solo orologio di campagna.

Nota di metodo: i fatti sono in "Cited Findings" con fonte. I cataloghi di pattern (come funziona / punti di forza / limiti / costo) stanno in "Inferences" perché la generalizzazione a pattern e la stima del costo sono mie, costruite sui fatti citati.

---

## 1. Multiplayer asincrono che condivide le conseguenze sul mondo senza condividere il tempo

### Takeaway
I giochi che riescono a condividere conseguenze senza un tempo comune usano tre mosse ricorrenti: (a) rendono le conseguenze condivise **additive e non causali** (tracce, strutture, messaggi: Souls, Death Stranding), (b) **accumulano** i contributi e li applicano tutti insieme a una **frontiera periodica** (tick giornaliero di Elite Dangerous), oppure (c) tengono un solo tempo reale ma ne **deformano localmente la velocità** dove serve (TiDi di EVE), lasciando fuori dalla deformazione i timer "da orologio al polso". Nessuno di questi giochi permette a un'azione "nel passato" di riscrivere ciò che un altro giocatore ha già vissuto: l'effetto atterra sempre nel presente del mondo.

### Cited Findings

**EVE Online: shard unico, tempo reale, Time Dilation (TiDi)**
- Il dev blog originale (CCP Veritas, 22 aprile 2011) spiega che il server sovraccarico accodava i task senza gestione esplicita, con attese di 5 secondi o più per turno di scheduler; l'obiettivo è degradare tenendo quasi vuota la coda. **[U]** — [CCP, "Introducing Time Dilation (TiDi)"](https://www.eveonline.com/article/introducing-time-dilation-tidi)
- Soluzione: rallentare **l'orologio di gioco**. Moduli, fisica, viaggi, warp, ricarica scudi dipendono dal tempo, quindi dilatarlo ne riduce il carico. Il fattore è regolato dinamicamente a piccoli incrementi e torna al 100% quando il carico sparisce. **[U]** — [CCP, "Introducing Time Dilation (TiDi)"](https://www.eveonline.com/article/introducing-time-dilation-tidi)
- Regola di perimetro dichiarata dall'autore: se un giocatore guarderebbe l'orologio al polso per sapere quando una cosa finisce, quella cosa **non** va dilatata. I timer di rinforzo sono esclusi, perché dilatarli permetterebbe di manipolare il momento in cui scadono. **[U]** — [CCP, "Introducing Time Dilation (TiDi)"](https://www.eveonline.com/article/introducing-time-dilation-tidi)
- Alternative scartate nel blog: abbassare la frequenza della fisica (solo ~5-10% del carico), allungare i cicli dei moduli (cambierebbe il design), multithreading (guadagno inferiore alle attese per il costo). **[U]** — [CCP, "Introducing Time Dilation (TiDi)"](https://www.eveonline.com/article/introducing-time-dilation-tidi)
- Scenario d'esempio nel blog (flotta ~1600 navi): orologio a ~5% al warp-in, ~30% a scontro avviato, ~60% a ~1200 ingaggiati, ~10% al salto di ritirata, 100% a fine scontro. Costo dichiarato: tutto lo scontro è visibilmente più lento. **[U]** — [CCP, "Introducing Time Dilation (TiDi)"](https://www.eveonline.com/article/introducing-time-dilation-tidi)
- TiDi si applica **per nodo** (l'hardware che ospita una regione/sistema), non a tutto il cluster; non tocca il tempo del server né ciò che ne dipende (industria, addestramento skill, timer di riparazione delle strutture); il limite è il 10% della velocità normale. **[C]** — [EVE University Wiki, "Time Dilation"](https://wiki.eveuniversity.org/Time_Dilation)
- Nel seguito del 2012 CCP Veritas difende la scelta per-nodo ("tra non fare TiDi e farla per nodo, credo di aver scelto bene") e riporta tempi di risposta dei moduli sotto il secondo per la gran parte di due grandi battaglie. **[U]** — [CCP, "Time Dilation – How's That Going?"](https://www.eveonline.com/article/time-dilation-hows-that-going)
- Nota di conflitto: il blog del 2011 non fissa il minimo (dice solo che ci sarà e che 0,1% è inutile); il 10% viene dalla wiki comunitaria. — [CCP](https://www.eveonline.com/article/introducing-time-dilation-tidi); [EVE Uni](https://wiki.eveuniversity.org/Time_Dilation)

**Elite Dangerous: Background Simulation (BGS) a tick**
- Aggiornamento sviluppatori del 2016: l'influenza delle fazioni è calcolata su un tick **circa giornaliero**. **[U]** — [Frontier, Dev Update 07/01/2016](https://community.elitedangerous.com/node/362)
- Frontier descrive la BGS come un insieme coerente di calcoli giornalieri su tutti i sistemi popolati; quando nel 2019 ha corretto un bug di elaborazione dell'influenza, la correzione ha avuto effetto "dal tick successivo della simulazione delle fazioni". **[U]** — [Frontier forum, "Background Simulations – addressing thoughts on tick consistency"](https://forums.frontier.co.uk/threads/elite-dangerous-background-simulations-addressing-thoughts-on-tick-consistency.614365/latest); [Frontier forum, "Action taken to address recent BGS issues"](https://forums.frontier.co.uk/threads/elite-dangerous-action-taken-to-address-recent-bgs-issues.611225)
- Spiegazione comunitaria: l'attività del periodo viene **aggregata** e applicata come variazione di influenza delle fazioni minori al tick, circa ogni 24 ore alla stessa ora; gli stati (guerra, boom, carestia, espansione...) cambiano solo ai tick. **[C]** — [Steam discussion](https://steamcommunity.com/app/359320/discussions/0/2248931052740194184); [Inara logbook](https://inara.cz/elite/logbook/82996)
- Il Powerplay ha un tick proprio, **settimanale**: due cadenze diverse convivono sullo stesso mondo. **[C]** — [yesxorno, "ED BGS and PP2"](https://yesxorno.substack.com/p/ed-bgs-and-pp2)
- I server gestiscono matchmaking e la BGS, che "non è in tempo reale" (risposta di forum, non verificata su fonte ufficiale). **[C]** — [Frontier forum](https://forums.frontier.co.uk/goto/post?id=3512215)
- Tutte le piattaforme sono collegate alla stessa BGS (fonte wiki, non ufficiale). **[C]** — [TV Tropes, Elite Dangerous](https://tvtropes.org/pmwiki/pmwiki.php/Videogame/EliteDangerous)
- Limiti osservati: l'ora del tick non è perfettamente costante e alcuni sistemi a volte "saltano" il tick (segnalazioni aneddotiche di giocatori). **[C]** — [Frontier forum, "Tracking the Tick"](https://forums.frontier.co.uk/goto/post?id=3563457)

**Dark Souls / Demon's Souls: tracce asincrone**
- Intento dichiarato da Miyazaki (intervista 2011): il sistema dei messaggi funziona perché "sai che altre persone affrontano la stessa difficoltà". **[S, citazione diretta]** — [GameSpot, Dark Souls Q&A](https://www.gamespot.com/articles/dark-souls-qanda/1100-6298175)
- Miyazaki voleva una "presenza multiplayer dentro il gioco single-player": Demon's Souls lo fa con i messaggi e con le figure spettrali che camminano. **[S]** — [Gematsu, 2011](https://www.gematsu.com/2011/02/dark-souls-miyazaki-on-dlc-multiplayer-demo-and-more)
- In Demon's Souls toccando una macchia di sangue si vede per pochi istanti il fantasma della morte di un altro giocatore; i messaggi avvertono dei pericoli. **[S]** — [GamesRadar, retrospettiva Demon's Souls](https://gamesradar.com/how-demons-souls-became-one-of-playstations-toughest-yet-most-rewarding-challenges)
- Dark Souls 2 (director Yui Tanimura): la maggior parte dei messaggi è utile; i giocatori votano i messaggi e quelli più votati restano più a lungo sulla mappa (curatela per voto + decadimento). **[S]** — [GameWatcher, 2014](https://gamewatcher.com/news/2014-02-09-the-majority-of-dark-souls-2-messages-are-helpful-says-from-software)

**Death Stranding: Social Strand System**
- I giocatori non si incontrano in sessioni condivise: influenzano i mondi altrui indirettamente lasciando attrezzatura, casse, veicoli, costruendo ponti e rifugi; le strade e i sentieri più battuti si consolidano in percorsi più veloci. **[S]** — [PC Gamer](https://pcgamer.com/quiet-co-operation-with-other-players-makes-death-stranding-special); [GameSpot, guida multiplayer](https://gamespot.com/gallery/death-stranding-multiplayer-guide-explaining-how-t/2900-3159/)
- Le strutture altrui diventano visibili **solo dopo** che il giocatore ha collegato quell'area alla rete (in Death Stranding 2: "quando un'area va online vedi le strutture lasciate dagli altri"). La condivisione è quindi sbloccata dal progresso personale, zona per zona. **[S]** — [Kotaku, Death Stranding 2 chiral network](https://kotaku.com/death-stranding-2-chiral-network-multiplayer-connect-1851785246)
- Migliorare il multiplayer asincrono è stato un obiettivo esplicito della Director's Cut. **[S]** — [Shacknews](https://shacknews.com/article/125784/a-big-goal-of-death-stranding-directors-cut-was-improving-the-asynchronous-multiplayer)

**Foxhole: guerra persistente a cicli**
- La guerra continua che tu sia collegato o no; la logistica è interamente dei giocatori. **[C]** — [TV Tropes, Foxhole](https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Foxhole)
- Gli shard sono istanze separate della World Conquest (~4000 giocatori contemporanei ciascuna); con l'update 1.64 i due shard rimasti sono stati fusi in uno solo ("LIVE"). **[C]** — [Foxhole Wiki, "World Conquest"](https://foxhole.wiki.gg/wiki/War)
- La guerra finisce quando una fazione raggiunge i Victory Points necessari; poi la mappa si azzera e si ricomincia. Entrare in una guerra già al culmine è difficile per i nuovi. **[S]** — [PCGamesN](https://www.pcgamesn.com/foxhole/longest-deadliest-war)
- Fragilità sociale del modello: lo "sciopero" dei giocatori logistici ha contribuito ad allungare la Guerra 87 a 35 giorni e 17 ore. **[S]** — [NME](https://www.nme.com/news/foxhole-ends-second-longest-war-with-logistics-union-likely-to-continue-striking-3164693)

**Warframe / Destiny 2: eventi di mondo con obiettivo comune**
- Warframe, Fomorian Sabotage: se il Fomorian non viene distrutto entro il tempo indicato, distrugge il Relay, che resta **permanentemente** in rovina e non più accessibile (versione originale dell'evento; da quando è ricorrente il timer indica solo la fine dell'evento). **[U, wiki ufficiale]** — [Warframe Wiki, "Fomorian Sabotage"](https://wiki.warframe.com/w/Sabotage/Fomorian)
- Warframe, eventi con barra di progresso globale: Operation Atramentum (progresso comunitario nel tab Eventi) ed Epoch Operation: Taubound (i giocatori raccolgono carburante per avanzare verso un nuovo sistema stellare). **[U/S]** — [Warframe Wiki, "Operation: Atramentum"](https://wiki.warframe.com/w/Operation:_Atramentum?oldid=2759477); [Inven Global](https://www.invenglobal.com/articles/27254/warframe-launches-epoch-operation-taubound-community-event)
- Destiny 2, Community Challenge: obiettivi globali (es. 50 milioni di nemici PvE sconfitti con armi scelte) che premiano con un emblema, cioè ricompense cosmetiche e non cambi di mondo. **[U]** — [Bungie, This Week in Destiny](https://www.bungie.net/7/en/News/Article/twid_04_30_2026)

### Inferences

**Catalogo pattern (sezione 1)**

| # | Pattern | Come funziona | Giochi | Punti di forza | Limiti | Costo |
|---|---|---|---|---|---|---|
| 1.1 | **Tracce asincrone additive** | Ogni giocatore vive nel proprio mondo; riceve un campione di "resti" lasciati da altri (messaggi, morti, strutture). Le tracce aggiungono, non tolgono né contraddicono; sono curate per voto e decadono. | Demon's/Dark Souls, Death Stranding | Zero paradossi: nessuna traccia invalida ciò che l'altro ha vissuto. Nessun bisogno di orologio comune. | Le conseguenze sono deboli (aiuti, indizi, infrastruttura). Non regge conflitto né scarsità (due giocatori non possono contendersi la stessa cosa). | B |
| 1.2 | **Sblocco della condivisione col progresso personale** | Le tracce altrui compaiono solo nelle zone che il giocatore ha già "collegato". Il progresso personale è la chiave che apre la finestra sugli altri. | Death Stranding | Chi è avanti non vede effetti in zone/tempi che non ha raggiunto; l'ordine narrativo personale è protetto. | Vale per zone, non per istanti: serve una nozione di "area raggiunta". | B-M |
| 1.3 | **Accumulo e applicazione a frontiera (tick di aggregazione)** | Le azioni dei giocatori non cambiano subito lo stato del mondo: versano contributi in un secchio. A cadenza fissa un calcolo unico trasforma i secchi nel nuovo stato (influenza, stati di fazione). | Elite Dangerous BGS (giornaliero), Powerplay (settimanale) | L'ordine interno al periodo è irrilevante: chi agisce prima o dopo nello stesso intervallo conta uguale. Robusto a ritmi diversissimi. Più cadenze possono convivere. | Risposta ritardata (fino a un tick). Opaco per il giocatore. Solo effetti aggregabili (somme, pressioni), non eventi puntuali. | M |
| 1.4 | **Tempo unico con dilatazione locale** | Un solo orologio di mondo, ma la velocità con cui scorre in una "regione" (nodo) può scendere; fuori da lì il tempo corre normale. I timer strategici restano sul tempo vero. | EVE Online (TiDi) | Mantiene causalità e mondo unico senza istanze. Degrada con grazia. La distinzione "tempo locale dilatabile / tempo d'orologio non dilatabile" è un criterio di progetto esplicito. | Chi è nella regione lenta resta indietro rispetto al resto del mondo: rinforzi e viaggi da fuori arrivano "accelerati". Esperienza lenta. | A |
| 1.5 | **Mondo che continua senza di te + azzeramento a ciclo** | Il mondo avanza in tempo reale anche a giocatore assente; il ciclo (guerra/stagione) finisce e tutto riparte. | Foxhole | Semplice: un solo tempo, nessuna riconciliazione. L'azzeramento limita il danno del distacco fra veterani e ritardatari. | Chi è assente subisce. Entrare a ciclo avanzato è duro. Dipende dalla buona volontà di ruoli ingrati (logistica). | B (ma cambia la natura del gioco) |
| 1.6 | **Evento globale con contatore e scadenza reale** | Barra di progresso unica; tutti contribuiscono quando vogliono entro una finestra; l'esito (anche permanente) si applica a tutti alla scadenza. | Warframe (Fomorian, Atramentum, Taubound), Destiny 2 (Community Challenge) | Conseguenze di mondo vere e condivise senza sincronizzare nessuno. | L'esito è uno per tutti: chi non ha partecipato lo trova fatto. Richiede una scadenza su un tempo comune. | B-M |

**Osservazioni trasversali**
- In tutti i casi l'effetto di un'azione viene **datato al momento in cui il mondo lo incorpora**, mai al momento "di gioco" di chi l'ha compiuta. È la differenza chiave rispetto al problema posto (giocatore indietro che agisce su un mondo già vissuto da chi è avanti): questi giochi non permettono scritture nel passato, permettono solo scritture nel presente comune.
- La regola di CCP ("se guarderesti l'orologio, non si dilata") suggerisce di dividere esplicitamente i processi in due classi: quelli legati al tempo **personale/locale** (durate di azioni, ricariche) e quelli legati al tempo **di mondo** (scadenze, eventi a calendario).
- Il pattern 1.3 è l'alternativa più diretta a phasing e freeze quando le conseguenze sono **pressioni** (reputazione, prezzi, controllo di un territorio): si può lasciare ogni giocatore sul proprio orologio e far atterrare i contributi alla frontiera successiva.

### Gaps
- **Architettura server di Death Stranding e dei Souls**: non ho trovato fonti che spieghino come vengono campionate/distribuite strutture e messaggi (quanti giocatori per "pool", criteri di selezione). Solo comportamento visibile al giocatore.
- **Elden Ring**: nessuna fonte specifica raccolta; presumo lo stesso modello dei Souls, non verificato.
- **Elite Dangerous, modalità Solo / Gruppo privato / Open sulla stessa BGS**: è nozione comune nella comunità ma non ho trovato una fonte ufficiale che lo dichiari nelle ricerche fatte. Idem per i Community Goals.
- **Animal Crossing fra isole con date diverse**: nessuna fonte spiega cosa succede quando si visita un'isola il cui orologio differisce (vedi sezione 4).
- Nessun talk GDC Vault specifico su questi sistemi è stato reperito e letto; le fonti sono dev blog, interviste e wiki.

---

## 2. Turni simultanei e tick: come un tick globale sincronizza giocatori con livelli di attività diversi

### Takeaway
Il modello "ordini raccolti in qualunque momento, risolti tutti insieme alla frontiera" (WeGo) è la soluzione più matura per ritmi diversi: il giocatore lento e quello veloce contano uguale dentro lo stesso tick. Le varianti differiscono su **quando scatta la frontiera**: a orologio fisso (Neptune's Pride, Olympia, Atlantis), quando tutti hanno finito (Screeps), o "il primo fra scadenza e tutti pronti" (quickhost di Dominions). I problemi tipici sono il turno saltato ("stale") e l'ordine di risoluzione dei conflitti, risolto con fasi ordinate e priorità predefinite.

### Cited Findings

**Screeps: istantanea + intenti + applicazione atomica**
- All'inizio del tick lo stato del mondo è congelato com'era alla fine del precedente; le modifiche hanno effetto solo all'inizio del tick successivo. **[U]** — [Screeps Docs, "Understanding game loop, time and ticks"](https://docs.screeps.com/game-loop.html)
- I comandi non cambiano subito lo stato: sono accodati come **intenti** (dopo `creep.move()`, un `creep.attack()` nello stesso tick parte ancora dalla vecchia posizione). **[U]** — [Screeps Docs](https://docs.screeps.com/game-loop.html)
- Gli intenti sono applicati tutti insieme e indipendentemente; i conflitti (due creep verso la stessa casella, ordini contraddittori) si risolvono con **priorità predefinite**; un attacco reciproco non è un conflitto e due creep possono morire nello stesso tick. **[U]** — [Screeps Docs](https://docs.screeps.com/game-loop.html)
- Il tick successivo inizia solo quando il `main` di **tutti** i giocatori ha finito; la durata del tick non è fissa e dipende dal carico; ogni script ha un tetto di CPU per tick, superato il quale viene interrotto (così un giocatore non può rallentare tutti). **[U]** — [Screeps Docs, game loop](https://docs.screeps.com/game-loop.html); [Screeps Docs, "How does CPU limit work"](https://docs.screeps.com/cpu-limit.html)
- La documentazione sull'ordine delle azioni simultanee è giudicata poco chiara dagli stessi giocatori. **[C]** — [Screeps forum](https://screeps.com/forum/topic/2483/simultaneous-actions-clarification/2)

**Neptune's Pride: tick orari, ordini in qualunque momento**
- "Non proprio tempo reale, tutto avviene a tick": un tick è un'ora di tempo di gioco; le flotte si muovono solo alla fine di ogni ora intera. **[U]** — [Iron Helmet, Triton Codex FAQ](https://np.ironhelmet.com/help/faq)
- Il gioco dura settimane; ci si collega quando si vuole per controllare e dare nuovi ordini. **[U]** — [Iron Helmet, Triton Codex intro](https://np.ironhelmet.com/help/intro)
- Tutti gli eventi cadono su tick interi; un tick reale può durare 15, 30, 60 o 120 minuti secondo la partita. **[C]** — [Iron Helmet forum, "Tic Tocs"](https://forum.ironhelmet.com/t/tic-tocs/5605)

**Dominions: quickhost e turni "stale"**
- Quickhost a 24 ore: il turno viene elaborato 24 ore dopo il precedente **oppure** appena tutti hanno inviato, quello che arriva prima. Di solito 24 h nei primi 20-30 turni, poi 48 h, a volte 72 h a fine partita. **[C]** — [Steam, Dominions 5 discussion](https://steamcommunity.com/app/722060/discussions/0/1733213724906953419)
- Turno "stale" = turno non inviato prima dell'elaborazione; è una penalità sentita, e i gruppi allungano il timer o mettono in pausa l'hosting per evitarla. **[C]** — [Quarter to Three, thread Dominions 5](https://forum.quartertothree.com/t/dominions-5-multiplayer-warriors-of-the-feint-2018-stabby-stabby-edition/132684?page=48); [Steam, Dominions 4 discussion](https://steamcommunity.com/app/259060/discussions/0/135511294067390109)

**Play-by-mail / play-by-email**
- Atlantis: il server raccoglie gli ordini a intervalli regolari (spesso una settimana), esegue un turno e manda a ciascuno un rapporto. **[C]** — [Wikipedia, "Atlantis PbeM"](https://wikipedia.com/wiki/Atlantis_PbeM)
- Atlantis: **un turno = un mese di gioco**. A inizio mese ogni unità può fare azioni rapide (comprare, vendere, combattere: "ore, non il mese intero"), poi **un solo** ordine lungo un mese (MOVE, BUILD, PRODUCE, STUDY, TAX, WORK...). **[U, regolamento]** — [Atlantis PBEM Rules](https://atlantis-pbem.com/rules)
- Atlantis: l'ordine fra fasi risolve i conflitti (PILLAGE prima di TAX: chi tassa una regione saccheggiata quel mese non incassa); il movimento è risolto un esagono alla volta per tutte le unità, con battaglie dopo ogni passo. **[U, regolamento]** — [Atlantis PBEM Rules](https://atlantis-pbem.com/rules)
- Atlantis: il motore non si occupa di posta; applica solo il file di ordini (separazione fra trasporto degli ordini e risoluzione). **[C]** — [Atlantis Gamemaster's Guide](https://prankster.com/project/docs/admin.htm)
- Olympia: turni una volta a settimana (mercoledì, ordini entro le 18:00 Eastern); dentro il turno il programma esegue gli ordini dei personaggi **in parallelo**; gli ordini non finiti proseguono nel turno dopo e quelli arrivati tardi vanno in coda per il successivo. **[U, regolamento]** — [Olympia G2 rules, "Submitting"](https://ftp.funet.fi/pub/doc/games/play-by-mail/olympia-g2/g2rules/002-submitting.html)
- Categoria generale: i giochi a esecuzione simultanea sono detti "phase-based" o "WeGo"; Diplomacy ne è l'esempio più noto. **[C]** — [Wikipedia, "Timekeeping in games"](https://Www.wikipedia.org/wiki/Turn_based)
- Hyborian War (PBM): ordini elaborati simultaneamente ogni 16 o 28 giorni. **[C]** — [Wikipedia, "Hyborian War"](https://Wikipedia.com/wiki/Hyborian_War)

### Inferences

**Catalogo pattern (sezione 2)**

| # | Pattern | Come funziona | Giochi | Punti di forza | Limiti | Costo |
|---|---|---|---|---|---|---|
| 2.1 | **WeGo a scadenza fissa** | Ordini raccolti in finestra; alla scadenza si risolve tutto insieme; chi non ha inviato salta (o prosegue l'ordine in corso). | Olympia, Atlantis, Diplomacy, Hyborian War | Massima tolleranza ai ritmi diversi: basta un contatto per finestra. Prevedibile. | Il gioco va alla velocità del calendario, non dei giocatori. Turno saltato = penalità. | M |
| 2.2 | **Frontiera "tutti pronti o scadenza"** | Il turno scatta appena tutti hanno inviato, oppure a timer. | Dominions (quickhost) | Veloce quando tutti sono attivi, limitato quando qualcuno è lento. | Il più lento detta il ritmo fino al timer; serve una politica per lo stale. | M |
| 2.3 | **Frontiera "quando tutti hanno finito" con tetto di lavoro** | Il tick avanza solo quando ogni partecipante ha concluso, ma ognuno ha un budget massimo. | Screeps | Nessuno resta indietro per costruzione; il budget impedisce di bloccare gli altri. | Funziona perché i "giocatori" sono script; con umani diventa 2.2. | M |
| 2.4 | **Istantanea + intenti + applicazione atomica** | Tutti decidono guardando lo stesso stato congelato; le azioni sono dichiarazioni d'intento; la risoluzione applica tutto in blocco con regole di priorità. | Screeps (esplicito); implicito in PBM e Diplomacy | Elimina l'ordine d'arrivo come fattore: chi invia prima non ha vantaggio. Deterministico e riproducibile. | Servono regole di conflitto complete; il giocatore non vede l'esito fino alla risoluzione. | M-A |
| 2.5 | **Fasi ordinate dentro il turno** | Il turno copre un periodo lungo di gioco (un mese); dentro, le categorie di ordini si risolvono in sequenza fissa (azioni rapide, poi una sola azione lunga; saccheggio prima di tassa; movimento a passi). | Atlantis | I conflitti fra ordini simultanei hanno esito definito senza arbitro. Il "budget" di un turno è chiaro: N azioni brevi + 1 lunga. | La sequenza va progettata e documentata; casi limite numerosi. | M |
| 2.6 | **Ordini che durano oltre la frontiera / code** | Un ordine non finito continua nel turno dopo; gli ordini tardivi si accodano. | Olympia | Il giocatore poco attivo non perde il turno: il personaggio continua a fare ciò che stava facendo. | Reattività bassa; un ordine lungo può diventare sbagliato a mondo cambiato. | B-M |
| 2.7 | **Tick continuo a orologio con ordini liberi** | Il mondo avanza a tick brevi su orologio reale; gli ordini si danno quando si vuole e valgono dal tick successivo. | Neptune's Pride | Nessuna scadenza percepita; adatto a partite di settimane. | Premia chi si collega più spesso (reagisce a più tick). | B-M |

**Osservazioni trasversali**
- Il tick risolve il problema dei ritmi diversi **quantizzando il tempo condiviso**: dentro la finestra i giocatori sono liberi, alla frontiera sono tutti allineati. È un "freeze" molto più morbido di quello noto: nessuno viene fermato mentre gioca, semplicemente la parte **condivisa** del mondo avanza a scatti.
- Il caso "giocatore indietro" diventa il caso "turno non inviato": le risposte collaudate sono tre, cioè saltare (stale), continuare l'ordine in corso (Olympia), o aspettare con un tetto (quickhost).
- Atlantis mostra che un turno può coprire **molto tempo di gioco** (un mese) con poche decisioni: utile dove i giocatori avanzano a blocchi di tempo di gioco diversi.
- La separazione di Screeps fra "stato letto" (istantanea) e "stato scritto" (intenti applicati dopo) è il modo più pulito per rendere l'esito indipendente dall'ordine in cui i giocatori si sono collegati.

### Gaps
- **Neptune's Pride**: nessuna fonte dichiara esplicitamente la regola di risoluzione di ordini simultanei allo stesso tick; "simultaneo" è una mia deduzione dal modello a tick.
- **Starweb**: trovata solo la definizione (PBM spaziale a fine chiusa), nessun dettaglio su cadenza e risoluzione.
- **Travian**: nessuna fonte raccolta; non incluso nei fatti. (Per conoscenza generale è a tempo reale continuo con code di costruzione e viaggi con orario d'arrivo, ma non l'ho verificato.)
- **Diplomacy**: citato solo come esempio di categoria da Wikipedia; nessuna fonte primaria sulle regole di risoluzione.
- **Dominions**: le fonti sono solo forum; non ho trovato documentazione ufficiale su quickhost e stale.
- **Atlantis**: la sezione "Sequence of Events" completa del regolamento non è stata letta (pagina troncata); manca anche cosa succede senza ordini.

---

## 3. Tecniche MMO oltre il phasing

### Takeaway
Fuori dal phasing, gli MMO non riconciliano le linee temporali: **riducono la distanza** fra giocatori (scalatura di livello, recupero, XP riposata, azzeramenti stagionali) e **dividono lo spazio** in copie (shard, layer, megaserver) per motivi di carico, non di coerenza narrativa. Le conseguenze "permanenti" sul mondo aperto sono un punto debole dichiarato dagli stessi sviluppatori (ArenaNet), che le spostano in contenuto a episodi o in istanze.

### Cited Findings

**Guild Wars 2: megaserver, scalatura, eventi dinamici, Living World**
- Megaserver (2014): descritto da ArenaNet come un bilanciatore di carico pesato per i giocatori; attivato inizialmente sulle mappe di livello 1-15, città e lobby PvP. **[U]** — [ArenaNet, "Introducing the Megaserver System"](https://www.guildwars2.com/en/news/introducing-the-megaserver-system/)
- Il WvW resta fuori dal megaserver per conservare identità e competizione dei mondi. **[U]** — [ArenaNet, "The Megaserver System: Guilds and the Future"](https://guildwars2.com/en/news/the-megaserver-system-guilds-and-the-future)
- Con il megaserver i boss mondiali e gli eventi di mappa passano a un orario reale fisso. **[U]** — [ArenaNet, "The Megaserver System: World Bosses and Events"](https://www.guildwars2.com/en/news/the-megaserver-system-world-bosses-and-events/)
- Scalatura: il sistema abbassa livello e statistiche del giocatore a quelli dei mostri della zona, mantenendo una difficoltà globale. **[C]** — [Wikipedia, "Guild Wars 2"](https://www.Wikipedia.org/wiki/Guild_Wars_2)
- Mike O'Brien: il gioco ti abbassa di livello dinamicamente perché il mondo resti divertente ovunque; nel WvW ti alza per farti competere con chiunque. **[S, intervista]** — [TIME Techland](https://techland.time.com/?p=144282)
- Eventi dinamici al posto delle missioni tradizionali. **[U]** — [ArenaNet, "Dynamic Events"](https://guildwars2.com/en/the-game/dynamic-events/)
- Limite ammesso: il sistema di eventi al lancio **non poteva cambiare il mondo in modo permanente**; da qui le stagioni del Living World. **[U]** — [ArenaNet, "Living World in Guild Wars 2"](https://www.guildwars2.com/en/news/living-world-in-guild-wars-2/)
- "Il mondo aperto non è sempre il luogo migliore per far svolgere la storia": alcuni momenti narrativi sono in contenuto istanziato. **[U]** — [ArenaNet, "Designing the Living World"](https://guildwars2.com/en/news/designing-the-living-world)
- Talk GDC sugli eventi dinamici (non letto, solo individuato). **[U]** — [GDC Vault, "Designing Guild Wars 2 Dynamic Events"](https://gdcvault.com/play/1013691/Designing-Guild-Wars-2-Dynamic)

**WoW Classic: layering contro sharding**
- Layering = più copie dell'intero reame in parallelo; scelto nel 2019 al posto dello sharding (per zona), che avrebbe richiesto centinaia di shard per zona. Pensato come temporaneo per code e stabilità al lancio. **[S]** — [Blizzard Watch, 2019](https://blizzardwatch.com/2019/05/14/say-goodbye-sharding-wow-classic-will-use-new-layering-system-manage-server-population/); [Wowhead](https://es.classic.wowhead.com/news/layering-in-classic-wow-291722)
- Non si sceglie il layer a mano: si cambia entrando in un gruppo. I giocatori hanno sfruttato il cambio di layer per raccogliere risorse più in fretta. **[S]** — [EarlyGame](https://earlygame.com/gaming/world-of-warcraft-how-to-change-layers); [TechRadar](https://www.techradar.com/news/wow-classic-cheat-is-spoiling-the-game-for-some-players-so-blizzard-is-taking-action)
- Uno sviluppatore Blizzard: un layer "è in realtà sharding con molto nastro adesivo", con problemi nella Season of Discovery. **[S]** — [PC Gamer](https://pcgamer.com/the-server-tech-that-saved-wow-10-years-ago-is-causing-problems-for-classics-season-of-discovery-dev-reveals-a-layer-is-actually-just-sharding-with-a-lot-of-sticky-tape)

**Recupero, XP riposata, stagioni**
- XP riposata (MultiVersus): bonus che si riempie da scollegati; pensato per far tornare ogni giorno invece di giocare ore di fila, e permette a chi gioca meno di non restare indietro. **[S]** — [GamesRadar](https://www.gamesradar.com/multiversus-rested-xp); [Prima Games](https://primagames.com/?p=61530)
- Azzeramento stagionale (Ragnarok Online 3): ogni stagione è un nuovo punto di partenza senza rifare i livelli; serve anche a contenere l'inflazione delle statistiche. **[S]** — [Inquirer Technology](https://technology.inquirer.net/146988/ragnarok-online-3-adopts-season-system-to-end-grinding-fatigue)
- Recupero crescente (WARDOGS): bonus XP e sconti dai venditori per i personaggi di basso livello, che **aumentano settimana per settimana** lungo la stagione. **[S]** — [games.gg](https://games.gg/wardogs/guides/wardogs-catch-up-mechanic-extended-vendor-discounts-guide/)
- Skyforge: sistema di recupero introdotto per ridurre il divario fra nuovi e veterani. **[U]** — [Skyforge](https://sf.my.games/en/node/1289)
- Tensione nota: il recupero sminuisce i traguardi di chi è arrivato prima (resoconto di seconda mano, da verificare). **[S]** — [finalboss.io](https://finalboss.io/mmo-progression-patch-whiplash-and-bad-design-in-wow-and-ffxiv)

**Eventi a tempo e cambi permanenti**: vedi Warframe e Destiny 2 nella sezione 1 (Relay distrutto in permanenza; sfide comunitarie con premio cosmetico).

### Inferences

**Catalogo pattern (sezione 3)**

| # | Pattern | Come funziona | Giochi | Punti di forza | Limiti | Costo |
|---|---|---|---|---|---|---|
| 3.1 | **Shard / layer / megaserver** | Più copie dello stesso spazio; i giocatori sono assegnati a una copia per carico o affinità (gruppo, gilda). | WoW Classic, GW2, Foxhole | Scala bene; riunisce chi vuole giocare insieme. | Non risolve la coerenza: le copie hanno storie diverse o stato condiviso minimo. Sfruttabile (cambio di layer per risorse). | M-A |
| 3.2 | **Scalatura di livello** | Il giocatore avanti viene abbassato (o quello indietro alzato) al livello del contenuto. | GW2 | Giocatori a progressi diversi condividono lo stesso luogo e lo stesso evento senza copie separate. | Risolve il divario di **potenza**, non quello di **tempo/storia**. | M |
| 3.3 | **Eventi ciclici a orario** | Il mondo aperto contiene solo cose che si ripetono (boss a orario, eventi a catena); niente resta cambiato. | GW2 | Nessuna riconciliazione: qualunque giocatore, in qualunque momento, trova uno stato valido. | Il mondo non ha memoria; ammesso come limite da ArenaNet. | B |
| 3.4 | **Storia a episodi + istanze per i momenti irreversibili** | I cambi permanenti arrivano per tutti a data reale (episodi); i momenti personali irreversibili stanno in istanza. | GW2 Living World | Tutti condividono la stessa "data di mondo"; il personale resta personale. | Chi arriva dopo ha perso l'episodio o lo rivive come replica. | M |
| 3.5 | **Meccaniche di recupero** | Bonus proporzionali al ritardo (XP riposata, bonus crescenti nella stagione, sconti). | MultiVersus, WARDOGS, Skyforge | Accorcia il divario invece di gestirlo; costa poco. | Percepito come svalutazione da chi è avanti. Riguarda la progressione, non la causalità. | B |
| 3.6 | **Azzeramento stagionale** | A intervalli tutti ripartono da uno stato comune. | Ragnarok Online 3, Foxhole (per guerra) | Limita per costruzione quanto possono divergere i giocatori. | Distrugge continuità: inadatto a una campagna narrativa lunga. | B (tecnico), alto (di design) |
| 3.7 | **Cambio permanente da evento globale a scadenza** | Vedi 1.6. | Warframe | Unico caso trovato di conseguenza permanente davvero condivisa. | Uno per tutti, a data reale. | B-M |

**Osservazioni trasversali**
- Nessuna tecnica MMO trovata permette a un giocatore "indietro nel tempo di gioco" di modificare ciò che un giocatore "avanti" ha già vissuto: il tempo di gioco per-giocatore **non esiste** in questi sistemi, esiste solo il progresso (livello, capitolo). Il problema posto è quindi più vicino ai PBM (sezione 2) e ai mondi a tempo personale (sezione 4) che agli MMO.
- Dagli MMO si prendono però due idee utili: tenere nel mondo condiviso solo ciò che è **ciclico o aggregato** (3.3, 1.3) e spostare l'**irreversibile** in spazi personali o in eventi a data comune (3.4).

### Gaps
- **"World tiers" (Diablo 4 e simili)**: la ricerca non ha restituito fonti; non incluso nei fatti.
- **Rubber-banding della progressione**: nessuna fonte di design autorevole trovata; coperto solo indirettamente da XP riposata e recupero.
- **Annunci globali di server**: nessuna fonte specifica.
- Non ho trovato un saggio autorevole di uno sviluppatore sul recupero; le fonti sono stampa e guide.
- Le fonti ArenaNet sono del 2013-2014: descrivono il progetto di allora, non necessariamente lo stato attuale.

---

## 4. "Tempo personale contro tempo di mondo": mondi che avanzano solo quando giochi e come si riconciliano all'incontro

### Takeaway
I giochi con tempo personale usano due strategie: **non simulare ciò che nessuno osserva** (chunk di Minecraft: il tempo lì semplicemente non passa) oppure **ricalcolare al rientro** dal tempo trascorso (giochi idle: "il tempo offline è un unico enorme dt"). Quando più giocatori condividono un mondo, la riconciliazione trovata è quasi sempre una **barriera di sincronizzazione** a un confine naturale (in Stardew Valley il giorno finisce solo quando tutti dormono). Non ho trovato giochi commerciali che fondano davvero due linee temporali personali divergenti.

### Cited Findings

**Minecraft: il tempo passa solo dove qualcuno guarda**
- Java Edition: i chunk caricati come "entity ticking" (in pratica quelli entro la distanza di simulazione) sono aggiornati a ogni tick di gioco; il numero di blocchi scelti per i tick casuali è dato da `random_tick_speed` (predefinito 3). **[C]** — [Minecraft Wiki, "Tick"](https://minecraft.fandom.com/Tick)
- I chunk non caricati non vengono elaborati per niente: meccanismi di redstone e fattorie lì si fermano. **[C]** — [Minecraft Wiki, "Chunk"](https://minecraft.fandom.com/wiki/Chunk)
- Bedrock: sono aggiornati i chunk entro la distanza di simulazione o dichiarati con `/tickingarea` (zone tenute sempre attive). **[C]** — [Minecraft Wiki, "Tick"](https://minecraft.fandom.com/Tick)
- Mod "Unloaded Activity": al ricaricamento **calcola direttamente** lo stato del blocco dato il numero di tick mancati, invece di eseguire la funzione di tick per ogni tick perso. **[C]** — [Modrinth, "Unloaded Activity"](https://modrinth.com/mod/unloaded-activity)
- Mod "The Block Keeps Ticking": simula invece i tick dei blocchi e la crescita nei chunk non caricati (approccio opposto). **[C]** — [Modrinth, "The Block Keeps Ticking"](https://modrinth.com/mod/the-block-keeps-ticking)
- Conflitto fra versioni della wiki sulla regola dei 128 blocchi per i tick casuali; la formulazione più recente dice che conta se il chunk riceve il tick, non la distanza del singolo blocco. — [Minecraft Wiki, "Tick"](https://minecraft.fandom.com/Tick)

**Giochi idle: progresso offline come valutazione pigra**
- Schema tipico: si salva lo stato con una marca temporale; al caricamento si calcolano i secondi trascorsi e si paga produzione × tempo, con un tetto. Il tempo offline è "un unico enorme dt passato allo stesso ciclo". **[C, sviluppatore]** — [DEV Community](https://dev.to/dev48v/an-idle-clicker-has-no-engine-and-no-sprites-its-one-raf-loop-paying-you-production-x-k03)
- Alternativa in forma chiusa: approssimare il progresso offline in modo deterministico senza simulare ogni tick. Variante grezza: reddito medio × tempo offline. **[C]** — [itch.io, post di sviluppatore](https://itch.io/post/14654594)
- Costo della simulazione fedele: la logica finisce mantenuta in due posti; la simulazione non deve far scattare eventi d'interfaccia né obiettivi. **[C]** — [itch.io](https://itch.io/post/14655139); [Unity Discussions](https://discussions.unity.com/t/increase-a-variable-while-game-is-offline-666215/666215)
- Il tempo va preso da una fonte fidata (server) e non dall'orologio del dispositivo, secondo il bisogno. **[C]** — [Godot Q&A](https://ask.godotengine.org/147267/how-compare-time-when-leaved-last-time-game-with-current-time)
- Clicker Heroes ha un articolo ufficiale sul progresso offline (individuato, non letto). **[U]** — [Clicker Heroes blog](https://blog.clickerheroes.com/offline-progression-in-clicker-heroes/embed/)
- Matematica dei giochi idle (individuato, non letto). **[S]** — [Game Developer, "The Math of Idle Games, Part III"](https://gamedeveloper.com/design/the-math-of-idle-games-part-iii)

**Animal Crossing: mondo ancorato all'orologio reale**
- Il "viaggio nel tempo" si fa disattivando la sincronizzazione dell'orologio della console e cambiando la data. Andando avanti, il gioco si comporta come se non avessi giocato per quel periodo; andando indietro, tutta l'isola torna indietro con te. **[C]** — [Ostermiller blog](https://blog.ostermiller.org/?p=624); [Nintendo Life, guida](https://www.nintendolife.com/guides/animal-crossing-new-horizons-how-to-time-travel-what-happens-when-you-time-travel)
- Conseguenze di un salto in avanti troppo lungo: deterioramento (es. raccolto andato a male); per gli eventi a data serve risincronizzare l'orologio. **[S]** — [Screen Rant](https://screenrant.com/animal-crossing-time-travel-consequences-punish-cockroaches-upgrades/); [Game Rant](https://gamerant.com/animal-crossing-new-horizons-time-travel-good-bad/)
- In New Leaf 1.9.0, tornare indietro di cinque giorni o più azzera i personaggi speciali in visita della settimana di destinazione (lo stato futuro non viene conservato). **[C]** — [Nookipedia, "Time travel"](https://www.nookipedia.com/wiki/Time_travel)
- Gli sviluppatori ritengono che giocare senza viaggio nel tempo sia meglio nel lungo periodo. **[S]** — [GamesRadar](https://www.gamesradar.com/animal-crossing-new-horizons-developers-think-playing-without-time-travels-best-in-the-long-run)

**Stardew Valley multigiocatore: barriera a fine giornata**
- Tutti i giocatori devono dormire (o svenire) contemporaneamente perché si passi al riepilogo notturno, e tutti devono confermare prima che il gioco salvi e cominci il giorno dopo; chi è a letto vede quanti mancano. **[C, wiki ufficiale della comunità]** — [Stardew Valley Wiki, "Day Cycle"](https://www.stardewvalleywiki.com/Day_Cycle)
- In multigiocatore il gioco non va in pausa automaticamente: l'orologio è unico e continua a correre. **[C]** — [Stardew Valley Wiki, "Time"](https://stardewvalleywiki.com/Time)
- Esistono mod di server che fanno dormire automaticamente l'host a un'ora fissa per non bloccare gli altri. **[C]** — [Nexus Mods](https://nexusmods.com/stardewvalley/mods/2677)

### Inferences

**Catalogo pattern (sezione 4)**

| # | Pattern | Come funziona | Giochi | Punti di forza | Limiti | Costo |
|---|---|---|---|---|---|---|
| 4.1 | **Tempo solo dove c'è un osservatore** | Lo spazio è diviso in celle; avanza solo la cella con un giocatore vicino; le altre restano ferme all'ultimo istante osservato. | Minecraft | Nessun calcolo sprecato; ogni zona ha di fatto un proprio orologio. | Incoerenze visibili (il campo lontano non cresce). Due giocatori in zone diverse producono zone con "età" diverse. | B |
| 4.2 | **Recupero pigro in forma chiusa** | Ogni entità tiene "ultimo aggiornamento"; alla prossima lettura si calcola lo stato dal tempo trascorso con una formula, senza rieseguire i passi. | Giochi idle; mod Unloaded Activity | Il mondo sembra essere andato avanti da solo; costo proporzionale alle letture, non al tempo. Coerente con qualunque salto. | Vale solo per processi con formula (crescita, produzione, decadimento). Eventi discreti e interazioni fra entità non si chiudono in formula. | M |
| 4.3 | **Recupero per ri-simulazione** | Al rientro si rieseguono i passi mancati (magari accelerati). | Mod The Block Keeps Ticking; alcuni idle | Fedele; riusa la logica normale. | Costoso; logica duplicata o effetti collaterali da sopprimere (notifiche, obiettivi). | M-A |
| 4.4 | **Zone sempre attive dichiarate** | Alcune aree sono marcate come sempre simulate, indipendentemente dai giocatori. | Minecraft (`/tickingarea`, spawn chunk) | Permette di scegliere cosa nel mondo ha tempo "vero" continuo. | Costo fisso; va deciso a mano cosa merita. | B |
| 4.5 | **Ancoraggio all'orologio reale** | Il tempo di gioco è il calendario vero; l'assenza è tempo passato. | Animal Crossing | Tutti i mondi sono automaticamente alla stessa data: l'incontro non richiede riconciliazione. | Nessun controllo del ritmo da parte del giocatore; si aggira manomettendo l'orologio. | B |
| 4.6 | **Barriera di sincronizzazione a confine naturale** | Dentro l'unità (il giorno) ciascuno fa ciò che vuole; l'unità si chiude solo quando tutti sono pronti. | Stardew Valley | Semplice e comprensibile; il confine è diegetico (dormire). | È un freeze morbido: il più lento trattiene tutti. Funziona con gruppi piccoli. | B |

**Lettura per il caso in esame (orologio per-personaggio in un mondo condiviso)**
- 4.1 + 4.2 insieme danno un modello in cui ogni **luogo o entità di mondo** ha la propria marca temporale e viene portato avanti in modo pigro fino all'istante di chi lo osserva. Il conflitto nasce solo quando un giocatore arriva in un luogo la cui marca è **più avanti** del proprio orologio personale (lo ha già fatto avanzare qualcun altro): è esattamente il caso "giocatore indietro". I giochi trovati non lo risolvono, lo **evitano** (Minecraft e Stardew con orologio unico, Animal Crossing con orologio reale).
- La combinazione più vicina a una soluzione senza phasing né freeze totale, ricavata dai pattern trovati: (a) processi di mondo in forma chiusa e pigri (4.2); (b) conseguenze fra giocatori solo come contributi aggregati applicati a frontiere (1.3) o come tracce additive (1.1); (c) barriera di sincronizzazione **solo** quando due personaggi condividono davvero luogo e momento (4.6, limitata ai presenti come la TiDi è limitata al nodo, 1.4); (d) azioni di chi è indietro datate al presente del luogo, non al suo orologio personale (regola osservata in tutta la sezione 1).
- La regola CCP "tempo locale dilatabile / tempo d'orologio non dilatabile" si traduce qui in: durate personali sul tempo del personaggio, scadenze di mondo sul calendario di campagna.

### Gaps
- **Majesty**: nessuna fonte trovata né cercata con esito; non risulta pertinente al tema (non ho elementi per confermare un modello a tempo personale).
- **Riconciliazione vera fra due linee temporali personali divergenti**: non ho trovato alcun gioco commerciale che la faccia; tutti impongono un orologio unico al momento dell'incontro. La letteratura rilevante è probabilmente fuori dai giochi (simulazione distribuita a eventi discreti: sincronizzazione conservativa e ottimistica, "Time Warp" con rollback), che non rientrava nel perimetro e non è stata ricercata.
- **Animal Crossing, visita fra isole con date diverse**: nessuna fonte tecnica; solo articoli d'opinione sul disturbo arrecato agli altri.
- **Minecraft multigiocatore**: non ho fonti su effetti percepiti quando giocatori lontani tengono attive zone diverse (età diverse delle zone); è una deduzione dal modello dei chunk.
- Gli articoli di Clicker Heroes e di Game Developer sulla matematica idle sono stati individuati ma non letti: formule e tetti specifici non sono verificati.
