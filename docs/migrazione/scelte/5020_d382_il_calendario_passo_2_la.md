# Scelte tecniche: D382: il calendario, passo 2 — la lettura unica e la visione dei fatti nel tempo (5020–5029)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D382: il calendario, passo 2 — la lettura unica e la visione dei fatti nel tempo (5020–5029)

5020. **Il registro delle fonti** (`app/calendario.py`): ogni sistema registra all'import una funzione `(db, finestra, lettore) -> voci`, come le reazioni all'orologio. Oggi: missioni (partecipazioni e scadenze dei finali, in app/missioni.py), inneschi (app/inneschi.py), mandati, vassallaggi, relazioni, storia dei regni e posizioni (app/regni.py), reputazione (app/reputazione.py). Nessuna tabella nuova: le voci si leggono dalle tabelle di sempre.
5021. **Una voce ha una forma sola** (`calendario.voce`): ora, fine, genere, il dato della visione, testo, entità per id con il nome, stato della fonte; la lettura aggiunge `quando` (passato, in corso, futuro) e la data nei calendari. Un intervallo senza fine è «in corso».
5022. **La finestra** di partenza va da un mese prima a tre mesi dopo l'adesso; al massimo 50 anni di gioco; un innesco ricorrente dà al massimo 1000 volte per finestra; la lettura si tronca a 3000 voci (`troncato`).
5023. **La visione dei fatti nel tempo** (revisione 0087): sei colonne nuove in `visione` (`di_innesco_id`, `di_seggio_id`, `di_vassallaggio_id`, `di_evento_id`, `di_reputazione_evento_id`, `di_posizione_id`), narrativo sì/no. Chi è parte lo dicono i moduli: `regni.parte_di` e `reputazione.parte_di`; il nome `regni.nome_nel_tempo` e `reputazione.nome_evento`.
5024. **Le missioni nel calendario di un PG** sono le partecipazioni di cui è titolare lui o una sua organizzazione, della missione che conosce; le scadenze, dei finali che conosce. Una partecipazione chiusa senza missione la vede solo il Master.
5025. **Chi guarda**: il Master senza `pg_id` vede tutto; con `pg_id` come quel PG. Il giocatore guarda con un suo PG, altrimenti il primo (D371: niente unione).
5026. **L'interfaccia della visione** conosce i tipi nuovi (`frontend/src/api/visione.ts`); il client della lettura è `frontend/src/api/calendario.ts`, per la vista del passo 4.
5027. **I test** sono in `backend/tests/test_calendario_lettura.py`.

**D383 — gli eventi (il calendario, passo 3; revisione 0088)**

5030. **Un evento è un innesco** con l'azione «evento» (`app/eventi.py`): nessuna tabella nuova. La tabella `innesco` ammette un proprietario al più (nessuno = del mondo: il tipo «mondo», senza id) e ha tre colonne nuove: `durata_s`, `pubblico`, `avvisa`.
5031. **Il mondo solo per gli eventi**: un'azione dice di chi può essere; «evento» è del mondo, di un'organizzazione o di un PG. La durata è un dato dell'azione «evento» (un'altra azione la rifiuta); al massimo cento anni di gioco.
5032. **«Avvisami» è di ogni innesco** (`avvisa`): un'azione dice il valore di partenza (l'evento no, le altre sì; gli inneschi di prima restano sì). Senza, scattato non è un avviso, «Il tempo passa» non lo nomina e registrarlo è un 409 («non c'è niente da registrare»).
5033. **Pubblico è di ogni innesco**: per la visione è un grado di partenza «lo sa», come una relazione pubblica.
5034. **Nel calendario** un evento ha il genere «evento» (lo dice l'azione); con una durata è un intervallo e compare anche se è cominciato prima della finestra e dura ancora. Un evento che non avvisa non è mai «scattato»: le sue volte passate restano nel calendario.
5035. **Gli eventi personali** li scrive il giocatore da `/api/calendario/eventi`: del suo PG, non avvisano, non pubblici; li cambia e li toglie solo lui (o il Master), e da lì non tocca gli inneschi che non sono eventi né «avvisa» e «pubblico».
5036. **La richiesta di un evento** è una decisione «evento» (`tickets.decisione_tipo` lo ammette): l'ora si fissa quando il giocatore la propone («fra 10 giorni» da allora, non da quando il Master decide). Accettata, l'evento nasce del mondo, non avvisa, e il PG che l'ha proposto lo sa (una visione del Master, con la nota).
5037. **Un evento del mondo con «avvisami»** compare fra gli avvisi dei regni senza regno (come un innesco di un vassallaggio senza regni); registrato non va in nessuna storia.
5038. **L'interfaccia** per ora conosce i tipi (`api/inneschi.ts`, `api/calendario.ts`, «Evento proposto» fra le richieste, il cui contenuto si mostra e si ritocca come testo); le maschere sono del passo 4. I test sono in `backend/tests/test_calendario_eventi.py`.

**D384 — la vista del calendario (il calendario, passo 4)**

5040. **La disposizione è una libreria pura** (`frontend/src/lib/vistaCalendario.ts`, provata in `tests/vistaCalendario.test.ts`): i giorni, la griglia del mese, la settimana, gli spostamenti, la finestra da chiedere al server, dove va ogni voce, il conto alla rovescia. Le date le legge `lib/calendario.ts`, chi vede che cosa il server: la vista non decide nessun caso.
5041. **Una voce che dura** sta nel giorno in cui comincia (▸) e in quello in cui finisce (◂); se finisce lo stesso giorno, una volta sola. Se è cominciata prima del periodo mostrato (una relazione, una missione in corso) sta sopra la griglia, «In corso», non su ogni giorno.
5042. **Il conto alla rovescia** è in tempo di gioco, con le due unità più grandi che ci stanno («fra 3 giorni e 4 ore», un anno = 360 giorni); si aggiorna quando l'orologio si muove (il riquadro rilegge ogni 30 secondi).
5043. **Il calendario della griglia** è il principale; se ce n'è più d'uno si sceglie. L'ora di una voce è letta in quello. Il dettaglio di una voce dice la data in tutti i calendari.
5044. **L'agenda** mostra 30 giorni dal giorno scelto, solo quelli con qualcosa (e l'adesso); un giorno del mese con più di tre voci dice «+N altre» e apre l'agenda su quel giorno.
5045. **Chi guarda**: il Master «Tutto» o «Come» un PG; il giocatore con un suo PG (se ne ha più d'uno sceglie). Il riquadro sulla plancia del PG guarda con quel PG.
5046. **Gli eventi dalla vista**: «Nuovo evento» (o doppio clic su un giorno) apre la maschera sul giorno scelto alle 08:00. Il Master sceglie di chi (il mondo, un'organizzazione, un PG), pubblico e «avvisami»; il giocatore un evento personale o la proposta al Master (pubblico e il perché). Un clic su un evento che chi guarda può cambiare (il Master tutti, il giocatore i suoi) dà «Cambia» ed «Elimina»; il Master ha anche il collegamento alla Visione per rivelarlo.
5047. **Il testo di un evento del mondo** nel calendario è il solo testo, senza «il mondo:» davanti.
5048. **Le rotte**: `/master/calendario` (Campagna → Calendario) e `/calendario` (Diario → Calendario), `?pg=` sceglie il PG.

**D385 — i cicli che concedono (il calendario, passo 5)**

5050. **Un evento è una fonte delle concessioni** come una missione: la colonna `concessione.innesco_id` (revisione 0089), sempre vincolata, nessun oggetto (si darebbe per sempre). Le regole e l'editor sono quelli delle missioni.
5051. **Quando dura**: senza durata mai; una volta sola, da `prossima_ora` per `durata_s`, se è attivo o registrato (registrato, `prossima_ora` resta la sua); se ricorre, la volta in corso (o quella prima, appena registrato), solo se attivo. Fermato dal Master non concede.
5052. **Gli status concessi si leggono all'ora del gioco**, senza righe: l'orologio indietro li toglie e li ridà da sé. Le abilità hanno le righe del motore: le riallinea l'orologio quando un evento passa da «dura» a «non dura» (o il contrario), nei due versi, e lo cambiano e lo tolgono anche il Master che sposta o elimina l'evento e un membro che entra o esce da un'organizzazione.
5053. **Chi tocca**: del mondo tutti i PG e i PNG; di un'organizzazione i membri (se non è archiviata), di un PG lui. Gli esemplari: D386 (scelte 5060–5066).
5054. **La rotta**: `PUT /api/inneschi/{id}/concessioni` (Master); un innesco che non è un evento: 422. L'evento letto dice `concessioni` e `dura`.
5055. **Nel calendario** il dettaglio di un evento, per il Master, ha «Concede mentre dura» (con «dura adesso»); un evento senza durata dice che è un istante.
5056. **La reazione all'orologio** riceve anche l'ora di prima (`registra_orologio(..., prima=True)`): serve a capire che cosa ha smesso o cominciato a durare.

**D386 — gli eventi concedono anche agli esemplari (il calendario, passo 5)**

5060. **L'esemplare è il terzo portatore del motore delle concessioni**: status vincolati letti all'ora del gioco, abilità vincolate come istanze con `creatura_id`, la prima volta e l'insight. `consegna` e `insight` hanno la colonna `creatura_id` (revisione 0090). Le altre fonti (titoli, classi, razze, talenti, oggetti, devozione, missioni, status) per un esemplare restano vuote: oggi gli concedono solo gli eventi.
5061. **Le passive di un esemplare contano** nei suoi modificatori (`COLONNA_ABILITA`): le sue e quelle concesse. Le abilità della specie restano lette dalla specie (`famigli.abilita_di`, D346), come prima.
5062. **Il comportamento «estende ai pet»** (`estende_ai_pet`) è di una passiva senza dato e senza condizione d'uso. Lo legge `eventi.estende_ai_pet`; un pet è toccato da un evento del PG o della sua organizzazione se è vivo, con il padrone e il padrone ha la passiva.
5063. **Quando si riallinea un esemplare**: quando nasce, muore o torna in vita (rettifica del Master), viene legato, sciolto, affidato o reclamato (`eventi.esemplare_cambiato`); quando il padrone entra o esce da un'organizzazione; quando le abilità del padrone si riallineano (`concessioni.registra_seguaci`: i suoi pet lo seguono) o il Master gli dà o toglie a mano una passiva «estende ai pet» (`pg_abilita.quando_cambiano`). Gli status non hanno bisogno di nulla: si leggono da sé.
5064. **Un esemplare morto in scontro** perde subito gli status concessi (si leggono da sé); le sue abilità concesse restano fino al prossimo riallineamento (l'orologio, una rettifica): morto non le usa.
5065. **Nella scheda del pet** un'abilità concessa ha `da` = `concessa` e il nome della fonte; non si toglie a mano.
5066. **Gli insight di un esemplare** hanno `creatura_id` e li vede il Master (nell'elenco di tutti); l'avviso non ha un PG.

**D387 — le porzioni e il confronto (il calendario, passo 6)**

5070. **Una porzione è una tabella** (`porzione`, revisione 0091): il nome (unico, senza badare alle maiuscole), la finestra (`da_ora`/`a_ora` o `prima_s`/`dopo_s`, un CHECK vuole una delle due), i generi e le entità come elenchi JSON di id (`{tipo, id}`: un filtro che tocca tipi diversi non ha una chiave esterna sola), il PG con cui guardare. Non è catalogo: non viaggia con l'esportazione.
5071. **La lettura di una porzione è la lettura unica** del calendario con la sua finestra, il suo filtro e la visione del suo PG; nessuna lettura nuova.
5072. **I delta li dice la fonte**, nella voce (`delta`): la reputazione dà il cambio verso il bersaglio, la storia dei regni dà −1 a chi perde un possedimento e +1 a chi lo prende. Un sistema nuovo aggiunge i suoi delta e il confronto li somma senza toccarlo; le misure di oggi sono `reputazione` e `possedimenti`.
5073. **Il riepilogo conta, non decide**: per entità e genere, le voci, quante cominciano e quante finiscono nella finestra (le missioni aperte e chiuse sono questo), e i delta sommati per misura e verso. Con un filtro di entità mostra solo quelle; le voci di nessuno (il mondo) stanno in fondo.
5074. **Il confronto** legge le due porzioni adesso e le affianca entità per entità, con la differenza B − A. Nell'interfaccia A è quella che comincia prima, così B − A dice che cosa è cambiato.
5075. **L'ora di gioco della spunta** (`missione_obiettivo.spuntato_ora`) si scrive dove si scrive la spunta (a mano, con il conteggio pieno, alla nascita); togliere la spunta la toglie; la copia di una partecipazione la copia se la spunta è la stessa. L'obiettivo spuntato è il genere `obiettivo` del calendario, con la visione dell'obiettivo.
5076. **Le rotte** sono sotto `/api/calendario` (`/porzioni`, `/porzioni/{id}/lettura`, `/confronto`), solo per il Master.
5077. **Nell'interfaccia** il Master ha in Campagna → Calendario la scheda «Porzioni» (`?vista=porzioni`): l'elenco a lato, il modulo (nome, la finestra, i generi, le entità scelte fra quelle che compaiono nel calendario, «Guarda come»), la lettura (il riepilogo e le voci) e «Confronta con».
5078. **Un conto senza inizio né fine nella finestra** (una relazione cominciata prima e ancora aperta) si scrive «in corso»; ▸ e ◂ compaiono solo se non sono zero.

**D388 — il tempo pigro (il calendario, passo 7)**

5080. **Fino a che ora ha vissuto** sta in una tabella sua (`tempo_vissuto`, revisione 0092), una riga per PNG o esemplare: recuperare il tempo non è cambiare il PNG, e la sua versione (il blocco ottimistico) resta quella. La riga nasce con il portatore, all'ora di gioco di allora; la revisione dà a quelli che c'erano l'ora di adesso (nessun tempo arretrato).
5081. **«Quando qualcuno lo legge»** è la lettura dei dati per le regole (`serialize.bearer_input`) e degli status addosso (`status_istanze`): ogni via che usa lo stato di un PNG o di un esemplare passa da lì, quindi chi scrive scrive sempre su uno stato in pari. Il conto si fa una volta per transazione.
5082. **Una lettura che non salva** (una scheda, un elenco) mostra lo stato in pari ma non lo scrive: alla prossima lettura il conto si rifà, uguale. Così due letture insieme non si pestano i piedi e non scrivono mai sopra una modifica fatta nel frattempo.
5083. **Il tempo che manca** si vive con `avanza_tempo` nel contesto del «Riposo del gruppo» (quello con il flag, mai per nome); senza quel contesto il portatore resta indietro finché il Master non ne indica uno.
5084. **Chi è scelto quando il tempo passa** (il Master, il riposo, il turno di un incontro) prima recupera, poi vive i secondi scelti; da lì ha vissuto fino all'ora nuova, anche oltre l'orologio se il Master non lo muove (D268).
5085. **In uno scontro** i combattenti vivono i turni nel motore: a ogni round che fa avanzare l'orologio hanno vissuto fino all'ora nuova. Finché lo scontro è aperto non recuperano a riposo il tempo che passa fuori (il Master che lo fa passare per un altro): il loro tempo è quello dello scontro. «Annulla» che riporta indietro l'orologio non rifà vivere nulla.
5086. **L'orologio indietro** (D269, D270) non toglie il tempo vissuto: chi ha vissuto oltre riprende a vivere quando l'orologio lo supera di nuovo.
5087. **Un esemplare morto** non vive, ma il tempo passa anche per lui: rianimato, non recupera il tempo da morto.

**D389 — le sessioni con l'ora di gioco, il diario datato (il calendario, passo 8)**

5090. **Le sessioni** stanno in una tabella loro (`sessione_tavolo`, revisione 0093): il numero e l'ora di gioco d'inizio (vuota: non si sa). Il contatore resta `Campaign.session`; «Nuova sessione» (`sessioni.apri`) lo fa crescere e scrive la riga all'ora di adesso. La revisione (e il seed) dà una riga a ogni sessione da 1 alla corrente: la corrente all'ora di adesso, le altre vuote.
5091. **Il Master scrive o toglie l'ora d'inizio** di una sessione già cominciata (`PATCH /api/calendario/sessioni/{numero}`); una sessione che non c'è ancora è 404. L'elenco lo leggono tutti.
5092. **Una sessione dura** dal suo inizio a un secondo prima dell'inizio della prima sessione dopo che ha un'ora; l'ultima fino ad adesso. Se l'orologio è tornato indietro la finestra non è mai più corta di un istante.
5093. **La porzione di sessione** è un terzo modo della finestra (`sessione_numero` o `sessione_ultima`; il vincolo della tabella dice i tre modi): mandarne uno toglie gli altri. Una sessione senza ora d'inizio ha la porzione ma non la finestra: la lettura (e il confronto) è 409 finché il Master non la scrive.
5094. **La voce del calendario** è «Sessione N» all'ora d'inizio, genere «sessione», di nessuna entità (il mondo), per tutti; il dato è la riga della sessione, per id.
5095. **La pagina del diario** ha `ora_gioco`: nuova, l'ora di adesso (o quella mandata); l'autore la cambia con `PATCH`. Le pagine di prima non l'hanno. L'API la dà già letta nei calendari (`data_gioco`); il raggruppamento per numero di sessione resta.
5096. **Le schermate**: sotto le porzioni, le sessioni dalla più recente con l'ora d'inizio e la matita per scriverla (`DataGioco`); il modulo della porzione ha il terzo modo con la scelta della sessione o dell'ultima. Nel diario la data di gioco è sulla riga della pagina; il compositore dice «adesso» (o la data della pagina) e «Un altro giorno» apre i campi della data.

