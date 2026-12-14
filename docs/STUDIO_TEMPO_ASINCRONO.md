# Studio — il tempo asincrono: il presente di ciascuno (04/12)

Richiesta dell'autore (04/12, rispondendo alla domanda R-2 delle routine): «come fanno due personaggi a fare cose
differenti a parità di tempo? Manca un pezzo: la gestione asincrona del tempo per i giocatori. Ognuno va a ritmi e
giornate diverse, quindi il programma dovrebbe gestire istantanee differenti dello stato del gioco a seconda di dove si
trova chi nel tempo.» E ancora: «come fa giocatore B che sta indietro, nel caso impattasse a livello mondiale, ad
influenzare giocatore A che sta già nel futuro? Era uno dei classici problemi del tavolo».

Già deciso dall'autore: **un presente per ogni PG, con istantanee dello stato del gioco**; **il Master può fermare un
PG che è avanti** finché gli altri non lo raggiungono; **gli annunci globali** sono uno strumento utile ma non
indispensabile. Il riepilogo del 4 dicembre (punto 13) apre lo studio: prima il modello e le domande, niente codice.

Si appoggia alla ricerca ([reports/Tempo asincrono fra giocatori.md](../reports/Tempo%20asincrono%20fra%20giocatori.md)
e le note in `research_notes/Tempo asincrono fra giocatori/`), alla prova della serata
([reports/Prove al tavolo/Serata.md](../reports/Prove%20al%20tavolo/Serata.md) §4), agli studi del
[calendario](migrazione/STUDIO_CALENDARIO.md) e delle [routine](migrazione/STUDIO_ROUTINE.md), e al canone di Tempus
e Spatium (`statisfy/Magic.txt.txt`).

**Stato (05/12)**: il primo passo (§5) è fatto, con le risposte dell'autore del 5 dicembre: D468–D474, revisione
`0108`, codice in `app/presenti.py` e `/api/presenti`. Il resto dello studio resta un modello, ancora senza codice.

**Stato (12/12)**: dopo Post_Migrazione_1 (D486–D539) e la pulizia del nucleo, lo studio è aggiornato nella §8: che
cosa è cambiato sotto, che cosa manca per ripartire.

## 0. Il problema in parole semplici

**Al tavolo.** La stagione 2024/25 si è fermata per questo. Ogni giocatore gioca nei giorni in cui può, e dopo qualche
mese un PG è al giorno 160, un altro al 130, un terzo al 100. Finché stanno lontani non succede niente. Il problema
nasce quando quello indietro tocca il mondo (uccide il re di Valeria) e quello avanti è già passato da Valeria al
giorno 150, con il re vivo. Il Master può solo vietare l'azione, fermare chi è avanti o lasciare che il mondo si
contraddica.

**Nell'app di oggi** (Serata.md §4). Brann va al mercato da solo per un giorno, Lyra e Aldo restano due ore alla
locanda. Con `tempo/avanza` e `muove_orologio:false` (D268) Brann rigenera e consuma i suoi status, ma l'app **non sa
che ha un suo presente**: il suo innesco a T0+20h non scatta nel suo giorno, un suo scontro sposta l'orologio di tutti,
Fra' Teodoro è al presente della campagna, calendario e visione leggono l'«adesso» comune. Spostare l'orologio avanti e
poi indietro è peggio: se Brann **agisce** su Teodoro nel suo futuro, Teodoro resta nel futuro per tutti (D388:
«L'orologio che torna indietro non toglie il tempo vissuto»).

**Il nodo.** «Ogni divergenza resta nella testa del Master» (la serata). La stagione non si è rotta perché i giocatori
erano a mesi di distanza, ma perché nessuno sapeva dire **quali di quei mesi si toccavano** (la ricerca).

## 1. Che cosa c'è già (dal codice)

| Pezzo | Dove | Che cosa fa oggi rispetto al tempo |
|---|---|---|
| **L'orologio della campagna** (D261, D269, D270) | `campaigns.ora_gioco`, `tempo.avanza_orologio`, `imposta_orologio`, `registra_orologio` | un solo «adesso» per tutti; lo muovono «Il tempo passa», il riposo del gruppo, i turni e i round degli scontri; «Annulla» lo riporta indietro |
| **Il tempo di qualcuno** (D15, D268) | `tempo.avanza_tempo(portatori, secondi, contesto)` | rigenera, consuma gli status, scala le ricariche dei portatori scelti; l'orologio può restare fermo |
| **Il tempo pigro** (D379, D388) | `TempoVissuto` (una riga per PNG o esemplare, `ora`), `tempo.vivi` | chi legge un PNG o un esemplare gli fa vivere, come riposo, il tempo fino all'orologio; **i PG no**; una marca sola, sovrascritta: lo stato vecchio non resta |
| **Gli inneschi** (D358) | `app/inneschi.py`: `rimasti`, `scatti`, `dopo` | funzioni pure di `adesso`; lo scatto si **calcola in lettura**; il Master lo **registra**, e solo allora l'azione scrive |
| **Il calendario** (D379–D387) | `app/calendario.py`, `leggi(finestra, lettore)` | una lettura delle fonti, con la visione di chi guarda; `quando` (passato, in corso, futuro) è rispetto all'unico adesso |
| **Le routine** (D381, D390) | `app/routine.py` | il blocco è un innesco «routine»; R-2 (risolvere il blocco) è **in pausa** proprio per questo studio |
| **La visione** (D354, D371–D373) | `app/visione.py` | chi vede che cosa, con che grado, perché; si calcola in lettura; i fatti nel tempo (D382) sono narrativo |
| **Il gesto** (D224) e il nucleo del portatore | `app/gesto.py`, `app/portatore_motore.py` | carica → motore puro → salva; lo scontro è uno strato facoltativo |
| **Lo storico d'uso** (D2, D391) | `UsoAbilita.at` | datato in **ora reale** (stringa), non in ora di gioco |
| **Le sessioni e il diario** (D389) | `SessioneTavolo`, `journal_entries.ora_gioco` | la pagina ha la sua ora di gioco (all'adesso, correggibile); la sessione ricorda un'ora d'inizio sola |

Due fatti contano: **gli inneschi sono già asincroni per costruzione** (lo scatto è una funzione di `adesso` letta al
momento: passargli il presente di un PG basta perché scattino nel suo giorno), e **`TempoVissuto` è già metà del pezzo
nuovo**, una marca «fin qui ho vissuto», ma una sola e sovrascritta: un PNG si legge solo all'ora più avanti a cui
qualcuno l'ha portato, ed è la rottura della via B.

## 2. Il modello proposto

### Risultato finale ideale

> **Ogni PG vive il suo presente sullo stesso tempo del mondo.** Due PG lontani possono stare a mesi di distanza senza
> che nessuno debba fare niente. Il programma sa sempre quanta storia è ancora in movimento, e **segnala solo i
> contatti**: un PG che tocca qualcosa che un altro ha già vissuto più avanti. Il Master decide solo quelli, con
> pochi strumenti che sono dati: differire, far pagare, orientare, fermare. Nessun motore nuovo. Il presente è una
> marca, la frontiera un minimo, il contatto un confronto fra marche.

### 2.1 Il presente di ogni PG

Ogni PG ha un **presente**: l'ora dell'orologio fino a cui ha vissuto. Si muove solo quando il PG vive del tempo (il
Master lo fa passare per lui, uno scontro, una sua routine). Dove serve un «adesso», il PG legge al suo presente: il
calendario e i conti alla rovescia, i suoi inneschi e scadenze, la data del diario, lo stato dei PNG che incontra. Il
Master vede tutti i presenti come cursori sullo stesso asse del calendario.

### 2.2 La frontiera

La **frontiera** è il minimo dei presenti dei PG attivi (il Global Virtual Time di Time Warp, nella ricerca). **Sotto**
tutti hanno già vissuto quel tempo: niente lo cambia più, la storia si consolida. **Sopra** è vissuto solo da alcuni.
La storia in movimento è lunga quanto lo scarto massimo fra i PG, non quanto la campagna. È alla lettera il canone:
«Ciò che tutti hanno già vissuto è storia fissata [...] Ciò che solo alcuni hanno vissuto è ancora in movimento».

### 2.3 Storia fissata e storia provvisoria: si fissa solo ciò che è osservato

| Zona | Che cos'è | Chi la può cambiare |
|---|---|---|
| **Fissata** | sotto la frontiera | nessuno (VIAGGIARE NEL TEMPO: «Nella storia fissata il viaggio è impossibile») |
| **Vissuta da altri** | sopra la frontiera, ciò che un PG più avanti ha **osservato o toccato** | chi è indietro può contraddirla solo con un costo: un **contatto** che il Master decide (§2.4) |
| **Libera** | sopra la frontiera, ciò che nessuno più avanti ha osservato | chi ci arriva per primo; per chi non c'è ancora arrivato il futuro è probabilistico |

È il **canone per osservazione** della ricerca (Blades in the Dark: un flashback non è un viaggio nel tempo). Se un PG è
stato nella capitale al giorno 100 senza vedere il ponte nord, chi è al giorno 60 lo distrugge senza conflitto. La
superficie da proteggere diventa piccola, se **il programma registra che cosa ha osservato ciascuno, e quando**: oggi la
visione dice che cosa un PG *può* vedere, non che cosa gli è stato *mostrato*.

### 2.4 Il contatto: stesso luogo, stesso tempo

Il canone: «una contraddizione nasce solo quando due vite si toccano nello stesso luogo e nello stesso tempo», e «la
distanza è anche tempo» (il **lookahead** della sincronizzazione conservativa). Un **contatto** è un PG al presente T
che agisce su un'entità (PNG, esemplare, oggetto, regno, luogo) già **vissuta più avanti di T** da un altro: la marca
c'è già (`TempoVissuto.ora` > T). Non è un errore: il programma lo **segnala** al Master con i due presenti e ciò che
l'altro ha osservato. Se nessuno più avanti ha osservato quel dato, il contatto è vuoto e l'azione passa. Finché non c'è
la mappa (STUDIO_MAPPA) ogni entità condivisa toccata è «stesso luogo»; poi la distanza allarga il margine.

### 2.5 Le conseguenze differite

L'azione di chi è indietro con un effetto sul mondo **non cambia subito ciò che un altro ha già vissuto**: pianta un
innesco (D358) che **atterra più avanti** (domanda 6). La causa sta nel passato di chi agisce, l'effetto nel futuro di
tutti: la contraddizione è esclusa per costruzione. Serve una ragione nella finzione (la notizia viaggia, il Sistema
elabora). Il pezzo esiste: un innesco con un'azione verso un'entità per id, una voce del calendario.

### 2.6 L'aggregazione alla frontiera

Le pressioni che si sommano (reputazione per `delta`, D335; statistiche dei regni; denaro; popolazione) non hanno
bisogno di ordine: i contributi si accumulano e **si applicano quando la frontiera supera il loro periodo**, come il
tick di Elite Dangerous o il turno di un play-by-mail. Non vale per i fatti puntuali (uccidere, prendere un oggetto
unico).

### 2.7 Il recupero di chi è indietro

Meglio **far muovere chi è indietro** che fermare chi è avanti: salta in avanti e vive l'intervallo **a forfait**,
come il tempo pigro dei PNG (D388), riposando o con le sue routine approvate (D381). Perde il gioco di
quell'intervallo, ma ha gli esiti delle sue abitudini; il motore ha quasi tutto per calcolarlo.

### 2.8 Il fermo del Master

Il Master può **fermare** un PG avanti: non vive tempo finché la frontiera non lo raggiunge o il Master lo sblocca. Il
modello lo rende raro (scarto troppo grande, non ogni contatto). Per D112/D113 è uno status «Fermo nel tempo» concesso
dal Master, non un caso speciale (domanda 10).

### 2.9 Gli annunci globali

Un annuncio del Sistema («il re di Valeria è morto») è un **fatto fissato per tutti a una data**, come la barra
globale di Warframe, l'unica conseguenza davvero condivisa trovata dalla ricerca. Nel modello è un evento del mondo
pubblico (D383) e un criterio di fissità. Resta da dire quando arriva a chi è indietro (domanda 12). Utile, non
indispensabile.

### 2.10 La fisica di Tempus e Spatium

La proposta è che **questo modello sia la fisica del mondo, non solo una regola del tavolo**: il canone ha già il
presente di ciascuno, la storia fissata, il movimento, la distanza che è tempo, il portale che «avvicina anche i tempi
di chi la attraversa». Così regole del tavolo e regole della magia non possono divergere. Tre conseguenze, con pezzi
esistenti:
- **Il paradosso è un backlash.** Contraddire ciò che altri hanno già vissuto «costa enormemente» e «ogni paradosso
  scatena un backlash, tanto più devastante quanto più grande è la contraddizione». La pipeline di D391 (punti,
  probabilità, gravità, fasce come status) può prendere la grandezza del contatto come fattore. È il «paradosso con
  costo» della ricerca (TimeWatch, Continuum), già scritto nel canone.
- **Spostare il proprio presente** (Tempus dal Grado V) è un'abilità che agisce sul presente del PG, solo nella zona
  in movimento.
- **Un teletrasporto** (Spatium) accorcia la distanza, quindi il margine: due PG che si raggiungono con un portale
  vanno messi allo stesso presente.

### Due esempi

**Brann al mercato.** Il presente di Brann va a T0+24h e il suo fabbro scatta nel suo giorno. Se Brann solo guarda
Teodoro, non scrive niente (la visione registra che l'ha visto a T0+20h). Se lo colpisce, la marca di Teodoro va a
T0+20h; quando Lyra e Aldo, a T0+2h, vanno da lui è un **contatto**. Il Master sceglie: Teodoro com'era alle 2 (le
istantanee, §3), il fatto di Brann differito, Lyra e Aldo che recuperano, o la contraddizione con un costo.

**B indietro uccide il re.** A, al giorno 150, ha visto il re vivo al 140; B, al 110, lo uccide. Contatto con un fatto
osservato. **Novikov**: il re sopravvive ferito. **Differita**: il re muore al 110, ma notizia e successione atterrano
oltre il 150 (il corpo era nascosto). **Paradosso con costo**: la morte vale subito e B paga un backlash di Tempus
grande quanto la contraddizione. Il default è la domanda 5.

## 3. Sui pezzi esistenti: che cosa serve a ciascuno

Pezzi, non casi: ogni modulo impara a leggere «adesso» come **il presente di chi legge o agisce**, e a dire la marca
di ciò che scrive.

| Modulo | Che cosa serve |
|---|---|
| **Orologio** (D261, D269, D270) | Diventa la frontiera, o resta «l'ora del mondo» del Master (domanda 1). Gli scontri muovono solo il presente di chi partecipa (oggi tutti, Serata A3); così «Annulla». |
| **Tempo vissuto** (D388) | Si estende ai PG: il presente è la loro marca. PNG ed esemplari vivono fino al presente **di chi li legge**. Leggere un'entità sotto la sua marca chiede le **istantanee**: versioni datate delle entità condivise, solo sopra la frontiera («l'ultima versione non posteriore a T»); sotto si consolidano. |
| **Inneschi** (D358) | `scatti`/`rimasti` ricevono il presente del proprietario; quelli del mondo la frontiera o il presente di chi legge (domanda 6). La registrazione (una scrittura) avviene alla frontiera o diventa differita. Azione nuova per l'aggregazione. |
| **Calendario** (D379–D389) | `quando` e i conti alla rovescia sul presente del lettore; il Master vede i cursori e la frontiera; una fonte nuova, i contatti. D379 punto 3 si riapre, entro la storia in movimento. |
| **Routine** (D381, D390) | Il blocco si risolve quando **il presente del PG** ci passa sopra: la risposta che R-2 aspettava. |
| **Visione** (D354) | Il grado si calcola sullo stato **al presente di chi guarda**; un **registro delle osservazioni** (chi ha visto che cosa, a che ora) dice se un contatto è vuoto. |
| **Gesto e scontro** (D224) | Prima di applicare, il nucleo confronta la marca dei bersagli col presente dell'attore e segnala il contatto. Uno scontro porta i partecipanti allo **stesso presente** (domanda 8). `UsoAbilita` prende l'ora di gioco, per ordinare i fatti. |
| **Diario e sessioni** (D389) | La pagina prende il presente del PG; la sessione ricorda i presenti di chi c'era, e «l'ultima sessione» di un PG va dal suo presente d'inizio a quello di fine. |
| **Missioni** (D248) | Le scadenze si leggono al presente dei PG; una missione condivisa a presenti diversi è un contatto, non una regola sua. |
| **Backlash** (D391) | Un fattore, la grandezza del paradosso, se si sceglie il paradosso con costo. |
| **Mappa** (contratto) | Distanza e velocità delle notizie danno il margine del contatto; finché non c'è, è zero. |

## 4. Le alternative considerate e perché no

| Alternativa | Perché no (o non da sola) |
|---|---|
| **Orologio unico** (oggi; West Marches) | È ciò che ha fermato la stagione. |
| **Blocco di tutti** (lockstep, «tutti pronti») | Tutti al passo del più lento; resta come fermo mirato (§2.8). |
| **Phasing** (shard, layer, canoni multipli) | Le viste non si riconciliano mai: si perde il mondo comune. |
| **Annullamento selettivo** (Time Warp, GGPO) | Scelte, dadi del server (D369) e ciò che è già stato raccontato non si rieseguono. |
| **Storia bitemporale per tutto** | Fowler la sconsiglia se si può vietare la retroattività; le istantanee servono solo sopra la frontiera. |
| **Time jail con scuderia** | Con un solo protagonista è il blocco del giocatore. |
| **Grana grossa** (stagioni, Ars Magica) | Il calendario è a secondi; al più una tolleranza del contatto. |
| **Solo delta commutativi** (CRDT) | Convergono ma non rispettano l'intenzione (l'ultima spada); solo per §2.6. |
| **Solo Novikov** | Se il giocatore vuole l'esito incompatibile diventa un binario; resta uno strumento. |

Il modello tiene ciò che la ricerca giudica davvero diverso da phasing e blocco: il vincolo sull'entità, il canone per
osservazione, la conseguenza differita, l'accumulo a frontiera, il recupero forfettario.

## 5. Il primo passo minimo

**Il presente di ogni PG, senza istantanee.**

1. **Il presente è una marca**: `TempoVissuto` esteso ai PG, nato all'orologio di oggi, così nulla cambia finché
   nessuno diverge.
2. **Far vivere il tempo a un PG muove il suo presente** (D268 reso visibile: l'app ricorda che Brann è avanti); uno
   scontro muove solo i presenti di chi partecipa.
3. **La frontiera è calcolata** e la plancia del Master la mostra con i presenti e il fermo.
4. **Inneschi, calendario e diario di un PG leggono il suo presente.**
5. **Il contatto è solo un avviso** al Master, con i due presenti. Niente istantanee né differite automatiche: il
   Master decide a voce, come oggi, ma lo **sa**.

Chiude le rotture 1, 2 e 5 della serata (inneschi, scontro che muove tutti, calendario) e rende visibile la 4 (Teodoro
nel futuro per tutti) come contatto; la chiudono le istantanee. Sblocca R-2. Se tutti i presenti coincidono, il
programma si comporta come oggi. Dopo, in ordine: il registro delle osservazioni, le istantanee, le differite proposte
dal contatto, l'aggregazione, il recupero con le routine, il paradosso come backlash.

### 5.1 Fatto (05/12, D468–D474, revisione `0108`)

- **Un presente per ogni PG** (D468): la riga di `TempoVissuto` del PG, nata all'orologio; il gruppo non ha una riga,
  il suo presente è quello comune dei membri. L'orologio resta l'ora del mondo, mosso dal Master.
- **Vivere muove solo quel presente** (D469): `/api/tempo/avanza`, riposo, turno dell'incontro e round dello scontro
  strutturato muovono i presenti di chi vive il tempo; «Annulla» riporta indietro solo chi combatteva.
- **La frontiera calcolata** (D470): il presente più indietro fra chi conta; il Master toglie o rimette un PG dalla
  conta. La plancia del Master mostra orologio, frontiera, presenti sullo stesso asse.
- **Il fermo** (D471): lo status «Fermo nel tempo» (flag `fermo_nel_tempo`) ferma il presente; il Master lo dà e lo
  toglie; oltre lo scarto massimo (`tempo_scarto_massimo_giorni`, 0 = mai) arriva da sé.
- **Il PG legge il suo presente** (D472): inneschi, calendario, diario.
- **Il contatto è un avviso** (D473): un PG agisce su ciò che un altro ha toccato più avanti; il Master decide canone,
  paradosso o backlash di Tempus (una fascia del backlash, con il suo status).
- **Gli eventi del mondo reale** (D474): partecipanti dichiarati; avviso se uno è già all'inizio e un altro no; chi non
  partecipa non conta per la frontiera durante l'evento.
- Se tutti i presenti coincidono, tutto va come prima.

### 5.2 Che cosa viene dopo

Dopo il blocco 4 (D480–D484, revisione 0109) sono fatti: chi entra in un gruppo indietro lo raggiunge (chi è avanti
resta, con un avviso al Master); i contatti nascono anche da regni e luoghi toccati, dall'oggetto passato e dalle
letture; le scadenze delle missioni di un PG leggono il suo presente; il fermo non ferma uno scontro aperto. Confermati:
la correzione dell'orologio muove solo chi era all'orologio, chi non partecipa a un evento ed è indietro conta per la
frontiera, lo scarto massimo resta 0.

1. Il registro delle osservazioni (che cosa un PG ha visto, e a che ora): fissa la storia sotto la frontiera e fa
   nascere i contatti anche dalle letture. **In parte (D481)**: il registro minimo c'è (`tocco_tempo` con il modo
   «lettura», un'ora per PG ed entità); oggi lo scrive la scheda pubblica di un regno. Le altre letture (la scheda di
   un PNG, la visione, il forum) e la storia fissata sotto la frontiera restano da fare.
2. Le istantanee: lo stato di un'entità a una data, letto dal presente di chi guarda.
3. Le conseguenze differite proposte dal contatto.
4. L'aggregazione alla frontiera.
5. Il recupero di chi è indietro, scelto dal giocatore (con le routine, R-2).
6. Gli annunci globali per presente.
7. Tempus che sposta il proprio presente, e i portali (Spatium).
8. Il paradosso come fattore del backlash.

## 6. Rischi

- **Il PG abbandonato tiene ferma la frontiera per sempre**: serve una regola (domanda 11).
- **Il «sottile equilibrio»** (parole dell'autore su R-2). Il presente per PG tocca orologio, tempo pigro, scontri e
  «Annulla». Il passo minimo deve restare identico a oggi quando i presenti coincidono, e i test devono provarlo.
- **Le istantanee costano.** Lo spazio è limitato dallo scarto massimo, ma `portatore_motore` deve imparare a leggere
  «a T»: il punto delicato, come lo fu il tempo pigro.
- **La gratificazione ritardata** della conseguenza differita va provata al tavolo (la ricerca).
- **Il lavoro del Master si sposta, non sparisce**: ogni contatto non vuoto è suo; il registro delle osservazioni li
  rende pochi.
- **Il forum e l'LLM.** Il forum del tavolo è già scritto da un LLM: un post datato al presente di chi scrive racconta
  il futuro a chi è indietro. Le letture dell'LLM devono passare dal presente del PG, come già dalla visione.
- **Il mondo reale della finzione** (D380): se l'asincronia vale anche lì (campionati, Guild Wars), si complica.

## 7. Domande per l'autore

Solo domande di regola e di modello. Le risposte vengono prima di qualunque codice.

1. **Che cos'è l'orologio della campagna** con i presenti per PG? Diventa la frontiera (il minimo, calcolato), resta
   «l'ora del mondo» che il Master muove per gli eventi del mondo, o è il presente del Master?
2. **Chi ha un presente.** Solo i PG? Un gruppo (D125) che gioca insieme condivide un presente? PNG ed esemplari
   restano pigri e vivono fino al presente di chi li legge?
3. **Che cosa si fissa sopra la frontiera.** Tutto ciò che un PG più avanti ha vissuto, solo ciò che ha **osservato**
   (visto o toccato), o solo ciò che ha **cambiato**? Il canone dice «vissuto»; la ricerca consiglia «osservato».
4. **Lo stesso luogo, senza mappa.** Finché non ci sono i luoghi, ogni entità condivisa toccata conta come contatto?
   Quando la mappa ci sarà, la distanza (giorni di viaggio, velocità di una notizia) allarga il margine come dice
   «la distanza è anche tempo»?
5. **Il default di un contatto non vuoto.** Quando chi è indietro contraddice ciò che un altro ha già vissuto, la
   strada di partenza è vietare, differire, far pagare (paradosso → backlash di Tempus), o far orientare l'esito al
   Master (Novikov)? Oppure è sempre il Master a scegliere caso per caso?
6. **Dove atterra una conseguenza differita.** Alla frontiera, oltre il presente più avanzato, o a una data scelta dal
   Master? E un evento del mondo (D383) scatta per ciascuno al suo presente o alla frontiera?
7. **L'aggregazione.** Quali effetti si sommano (reputazione, statistiche dei regni, denaro, popolazione), e con che
   cadenza si applicano (il giorno, la settimana, la stagione)?
8. **Due PG che si incontrano** a presenti diversi: chi è indietro recupera fino al presente dell'altro, o l'incontro
   avviene al presente di chi è indietro e quello avanti «torna» (possibile solo con Tempus, sopra la frontiera)?
9. **Il recupero di chi è indietro.** A forfait (riposo, routine approvate) o giocato? Lo sceglie il giocatore o il
   Master? Ha un costo oltre al gioco perso?
10. **Il fermo.** Che cosa può fare un PG fermo: diario, forum, impostare routine, niente? Il fermo è solo manuale, o
    scatta da sé oltre uno scarto massimo che è una regola della campagna?
11. **Il PG assente a lungo.** Dopo quanto (una regola) esce dal calcolo della frontiera, e quando torna recupera a
    forfait?
12. **Gli annunci globali.** Un annuncio arriva a ciascuno quando il suo presente raggiunge la data del fatto, o a
    tutti subito, anche a chi per lui è nel futuro? Un fatto annunciato diventa storia fissata?
13. **Il mondo reale della finzione** (D380). L'asincronia vale anche lì (il forum, i campionati, le Guild Wars), o il
    calendario reale è uno solo per tutti?
14. **La fisica di Tempus e Spatium.** Il modello diventa la fisica del mondo? Spostare il proprio presente con Tempus
    (dal Grado V, solo nella zona in movimento) è un'abilità ammessa? Il paradosso entra nel backlash (D391) come
    fattore grande quanto la contraddizione?
15. **«Annulla» (D270)** con i presenti: riporta indietro solo i presenti di chi era nello scontro?
16. **Lo stato del mondo a una data** (D379 punto 3, riaperto). Il Master può guardare il mondo a qualunque ora sopra
    la frontiera, o solo ai presenti dei PG? Sotto la frontiera la storia si consolida e le istantanee si buttano?
17. **Il primo passo.** Va bene partire dal §5 (presente per PG, frontiera, contatto come avviso, nessuna istantanea),
    con R-2 che riparte subito dopo?

## 8. Aggiornamento del 12/12: dopo Post_Migrazione_1

Il primo passo (§5.1, §5.2) è nel codice e i suoi test passano (`test_presenti.py` e i test del tempo, 39 su 39 il
12/12). Le decisioni D486–D539 non hanno toccato il modello del tempo asincrono: lo hanno lasciato aperto (D533) e
gli hanno cambiato il terreno sotto.

### 8.1 Che cosa è cambiato sotto lo studio

| Cambio | Dove | Che cosa vuol dire per il tempo asincrono |
|---|---|---|
| **Il portatore unico** (D522, revisione 0132) | `tempo_vissuto.portatore_id` verso `portatore` (`backend/app/models.py:3628`) | il presente è già una marca di qualunque portatore: PNG ed esemplari pigri e PG stanno nella stessa tabella. Tocchi e contatti restano dalla parte di un PG (`pg_id` verso `characters`), con l'altro capo tipato (portatore, oggetto, regno). |
| **Ogni registro dice quando allo stesso modo** (D533, T7) | `app/adesso.py:46`, `quando(db, ora_gioco)` | ogni riga ha sessione, ora vera e ora di gioco. Ma **l'ora di gioco è quasi ovunque l'orologio della campagna**, non il presente di chi agisce: usi delle abilità (`app/uso.py:679`, `:824`, `:858`), ricompense (`app/ricompense.py:92`, `:361`), reputazione (`app/reputazione.py:263`), eventi dei regni (`app/regni.py:1239`). Solo i tiri (`app/routers/table.py:241`, D504) e il diario (D472) prendono il presente del PG. È il dato da cui partono l'ordine dei fatti e le istantanee (§3, riga «Gesto e scontro»). |
| **`contatto_tempo.ora_gioco`** | D533, «Da confermare» | è l'orologio, accanto ai due presenti: si può togliere con una revisione se lo studio vuole altro. |
| **Il nucleo non importa il dominio** (commit `bb83acd`, scelte 5800–5802) | `app/adesso.py`, `app/catena.py`, `tests/test_architettura_import.py` | l'«adesso» del tavolo ha un modulo suo, sotto tutto il resto: è il punto unico dove insegnare al codice a leggere «a T». Rende più economiche le istantanee (§6, «Le istantanee costano»). |
| **Le strade e la luna** (D510) | `app/viaggi.py`, `distanza` in ore | le distanze ci sono come dati, ma restano un contratto della mappa futura, **senza pezzi che ne dipendano**: il margine del contatto (§2.4) resta zero. |
| **Una migrazione sola** (D539, revisione 0136) | `migrations/` | le revisioni dei prossimi passi partono dalla 0137; al rilascio i dati si azzerano (D59). |

### 8.2 Che cosa è aperto, per numero di domanda (§7)

Le risposte del 5/12 (D468–D474, D480–D484) chiudono le domande 1, 2, 3, 4, 5, 8, 10, 11, 13, 14, 15 e 17. Restano:

| Domanda | Che cosa manca | Serve per |
|---|---|---|
| **6** | dove atterra una conseguenza differita (frontiera, oltre il presente più avanzato, data del Master), e se un evento del mondo scatta per ciascuno al suo presente | §5.2 punto 3 |
| **7** | quali effetti si sommano e con che cadenza | §5.2 punto 4 |
| **9** | il recupero: a forfait o giocato, chi lo sceglie, se costa | §5.2 punto 5 e R-2 |
| **12** | gli annunci: quando arrivano a chi è indietro, se fissano la storia | §5.2 punto 6 |
| **16**, seconda metà | il Master guarda il mondo a qualunque ora sopra la frontiera o solo ai presenti dei PG; sotto la frontiera le versioni si buttano | §5.2 punto 2 |
| **nuova (18)** | l'ora di gioco dei registri di un PG (usi, ricompense, reputazione) è il suo presente? D472 lo dice per diario, calendario e inneschi; estenderlo agli altri registri per analogia va chiesto (guida §1, punto 7). **Raccomandata: sì.** Senza, le istantanee non sanno ordinare i fatti di chi è avanti. | §5.2 punti 1 e 2 |

### 8.3 Che cosa manca per ripartire

**A. Chiudere il primo passo (solo documenti, nessuna domanda).** *Fatto il 12/12*: `REGOLE/tempo_e_durate.md` ha la sezione «Il presente di ciascuno», `REGOLE/missioni.md` la scadenza al presente (D482), D261, D270, D379 e D388 portano l'avviso «Precisata da». Resta la contraddizione su R-2, che è una domanda. Per la guida (§7) una decisione è chiusa quando il
file di REGOLE/ è aggiornato. Non lo è:
- `REGOLE/tempo_e_durate.md` non cita nessuna fra D468–D474 e D480–D484 e dice ancora «un orologio unico, l'"adesso"
  del mondo, uguale per tutti» e «"Annulla" riporta indietro anche l'orologio»; mancano il presente, la frontiera, la
  conta, il fermo, i contatti, gli eventi con i partecipanti, con i test di `test_presenti.py`;
- D261, D270, D379 e D388 non portano l'avviso «precisata da D468/D469/D472»;
- `REGOLE/routine.md` e `STATO_PRODOTTO.md` dicono R-2 ferma «finché il tempo asincrono non è ripreso», mentre D468
  dice «poi riparte R-2». Va scritto quale delle due vale.

**B. Le risposte dell'autore** della §8.2. Non servono tutte insieme: ogni passo ha la sua.

**C. Due scelte di modello da chiedere prima del codice** (CLAUDE.md §3):
- **Le istantanee**: quali entità hanno versioni datate (PNG, esemplari, oggetti, regni, possedimenti) e se la versione
  è una copia intera dello stato o un registro dei cambi. È il pezzo più costoso e il «sottile equilibrio» (§6):
  `portatore_motore` deve leggere a T.
- **Il registro delle osservazioni esteso**: quali letture contano come osservazione (la scheda di un PNG, la visione,
  il calendario, il forum). Oggi solo la scheda pubblica di un regno chiama `presenti.osserva`
  (`app/routers/regni.py:113`); i tocchi arrivano da gesto, scontro, oggetti passati e regni. *Deciso e fatto il
  13/12 (D542)*: osservano le letture che mostrano lo stato (la scheda di un regno o di un luogo, la visione rivelata
  dal Master), non elenchi e mappe.

**D. Ciò che non serve per iniziare**: la mappa (il margine resta zero, D473), il modello linguistico e il forum (§6,
fuori dal perimetro finché l'autore non lo dice), il mondo reale della finzione (D474 lo ha già risolto con gli
avvisi).

**Risposte del 12/12**: la domanda 18 e la 9 sono chiuse. D540: ogni fatto di un PG è datato al suo presente.
D541: chi è indietro recupera giocando o a forfait, a scelta; il salto lo chiede il giocatore e lo approva il Master,
senza altro costo; R-2 riparte insieme al recupero. Restano aperte la 6, la 7, la 12 e la seconda metà della 16.

### 8.4 L'ordine proposto

1. **A**, subito: REGOLE/ e avvisi, senza codice; il primo passo diventa chiuso.
2. **Domanda 18 e il registro delle osservazioni** (§5.2 punto 1). *D540 fatta il 13/12 (D540-T); le letture che
   osservano decise e fatte il 13/12 (D542: ciò che mostra lo stato, cioè la scheda di un regno o di un luogo e la
   visione rivelata dal Master; non elenchi e mappe).* Registri al presente di chi agisce, le letture che
   osservano. Piccolo, nessuna entità nuova; prepara tutto il resto.
3. **Il recupero di chi è indietro con R-2** (domanda 9): il pezzo che il tavolo usa di più, perché ferma meno
   persone; le routine lo aspettano dal 4/12. *Fatto il 13/12 (D541-T, revisione 0137).*
4. **Le istantanee** (domanda 16 e scelta C): il pezzo grosso, dopo che i registri sanno ordinare i fatti.
5. Differite, aggregazione, annunci, Tempus e portali, paradosso nel backlash: ognuno con la sua domanda.

## 9. Le istantanee: il seme, e TRIZ su ogni tensione (14/12)

Lo studio di fattibilità è l'artefatto [A005](artefatti/A005_istantanee_fattibilita.html). L'autore ha risposto alla
prima metà della domanda 16 (il Master guarda il mondo a qualunque ora sopra la frontiera) e ha chiesto un MVP del
**seme**: la copia dello stato di un'entità presa prima che cambi, fatta rivivere con il tempo pigro fino all'ora di
chi legge. La seconda metà della 16 (le copie sotto la frontiera si buttano?) resta aperta.

### 9.1 Il seme, in una frase

Una copia vale per un intervallo **[da, a)**: lo stato dell'entità da quando ha cominciato a valere (`da`) fino al
cambio che l'ha superato (`a`). Chi legge all'ora T prende la copia con `da ≤ T < a` e la fa vivere da `da` a T col tempo
pigro; se T sta oltre l'ultimo cambio, legge l'entità vera, come oggi. Una copia nasce solo se `a` supera la frontiera:
con tutti i presenti uguali non ne nasce nessuna.

### 9.2 Le tensioni, una per una

Per ognuna: la contraddizione, il principio TRIZ che la scioglie, e che cosa resta coerente con le decisioni.

1. **Il tempo pigro scrive mentre legge** (`tempo.py:372–379`). *Contraddizione*: la lettura deve portare avanti
   l'entità (per mostrarla al presente di chi legge) e non deve cancellare com'era prima.
   *Principi*: azione preliminare (10) e auto-servizio (25). La copia si prende **dentro `vivi`**, prima di `_avanza`,
   nella stessa transazione: se la lettura non salva, non resta né l'avanzamento né la copia (oggi una lettura senza
   salvare non scrive, D388); se salva, restano tutti e due. *Coerenza*: `vivi` resta l'unico punto del tempo pigro.

2. **Il tempo pigro va solo avanti** (`tempo.py:368`). *Contraddizione*: per leggere al giorno 10 un'entità già al 12
   serve andare indietro, ma il tempo pigro sa solo andare avanti.
   *Principi*: copia (26) e scartare e rigenerare (34). Non si insegna al tempo pigro a tornare indietro: in un punto di
   salvataggio si rimette la copia al posto delle righe vere, si lascia andare avanti il tempo pigro di sempre fino a
   T, si legge, si annulla il punto di salvataggio (`catalogo_json.py:934` lo usa già). *Coerenza*: lo stato vero è uno
   solo e nessuno scrive mai su una copia (D473: chi è indietro agisce sull'entità vera, ed è un contatto).

3. **Scritture che non passano dalla sessione** (11 istruzioni dirette in `persone.py` e `regni.py`, le cascate).
   *Contraddizione*: un ascoltatore del salvataggio dovrebbe vederle tutte, ma alcune lo saltano.
   *Principi*: estrazione (2) e universalità (6). La copia non nasce in un ascoltatore: nasce **dove si legge**, perché
   ogni regola legge l'entità prima di cambiarla (`serialize.bearer_input` e `status_istanze._righe` chiamano `vivi`).
   Le scritture di `persone.py` ripuntano ogni tabella con una colonna verso `portatore`: la tabella delle copie ha
   quella colonna, quindi le copie seguono l'esemplare promosso a PNG senza codice in più. Quelle di `regni.py`
   riguardano i regni, fuori dall'MVP (tensione 8). *Retroazione* (23): gli scenari (§9.4) contano i buchi.

4. **Lo stato di un portatore sta in molte tabelle**. *Contraddizione*: una copia a pezzi è fragile, una copia di
   tutto è pesante.
   *Principi*: unione (5) e universalità (6). Una copia è **una riga sola**, con le righe delle tabelle che il tempo e
   il gesto cambiano: risorse, status addosso (con le loro aggiunte), ricariche, scudo speso, scatti, oggetti, più le
   colonne dell'entità che cambiano (dove si trova, la scheda, vivo, esperienza). L'elenco sta in un punto solo
   (`app/istantanee.py`), come chiede la §2 di CLAUDE.md. Ciò che cambia solo con la progressione (gradi, statistiche,
   titoli) non sta nella copia: non lo cambia il tempo.

5. **Gli ascoltatori si sommano** (`status_istanze.py:1694` rifà il salvataggio fino a 5 volte). *Sciolta*: per la
   tensione 3 non c'è un ascoltatore nuovo (estrazione, 2). Una copia per entità e per ora la garantisce già `_visti`,
   la memoria del tempo pigro per transazione.

6. **«Annulla» di uno scontro** (`routers/scontri.py:1236–1262`). *Contraddizione*: «Annulla» riporta lo stato a
   prima, ma le copie prese nel round annullato racconterebbero un passato che non c'è stato.
   *Principi*: azione contraria (13) e auto-servizio (25). «Annulla» toglie le copie con `a` oltre l'ora a cui riporta
   l'orologio. Fuori dall'MVP, con un test. Un difetto che c'è già: «Annulla» non riporta indietro la marca del tempo
   vissuto di PNG ed esemplari; va corretto a parte.

7. **La frontiera costa** (`presenti.frontiera` legge fermi, eventi e conta). *Principio*: sostituire con un
   equivalente più economico (27, oggetti economici). Il seme usa la frontiera prudente: il presente più indietro fra
   i PG in conta, con una sola istruzione e senza scrivere (scelta 5834). Al più nasce una copia in più, mai una in
   meno; e nessuna memoria da tenere in pari.

8. **Regni e luoghi hanno già una storia** (`regno_relazione.dall_ora/all_ora`, `possedimento_posizione.da_ora/a_ora`).
   *Contraddizione*: copie e intervalli datati racconterebbero due volte la stessa cosa (CLAUDE.md §2, una fonte sola).
   *Principio*: qualità locale (3): ogni entità ricorda nel modo che le è proprio. Regni e luoghi fuori dall'MVP; come
   ricordano si chiede prima del codice.

9. **L'arrotondamento non è additivo** (domanda 2, aperta). *Contraddizione*: «copia fino al 10» e poi «fino al 12»
   può differire da «copia fino al 12» per l'arrotondamento a ogni scatto.
   *Principio*: trasformare il danno in vantaggio (22). Non si nasconde: gli scenari misurano questa perdita da sola,
   ed è un dato per rispondere alla domanda 2. Lo stato vero non passa mai da una copia, quindi la perdita resta nelle
   letture di chi è indietro.

10. **Lo spazio** (`tempo_scarto_massimo_giorni` = 0). *Principi*: separazione nel tempo e scartare e rigenerare
    (34): le copie con `a` sotto la frontiera non servono a nessuno. Finché la seconda metà della domanda 16 è aperta
    l'MVP **non butta niente** (la scelta più economica da disfare) e gli scenari misurano quante copie nascono.

Tre tensioni nuove, trovate scrivendo il seme:

11. **Chi è indietro scrive sull'entità avanti** (contatto, D473). Il suo colpo va sull'entità vera; le copie fra il
    suo presente e la marca dell'entità non lo vedono. È voluto: lo decide il Master. Gli scenari lo misurano a parte.
12. **Una marca che salta senza copia**. Un esemplare morto, o un combattente dello scontro aperto, ha la marca spostata
    senza che il tempo pigro lo cambi (`tempo.py:370–373`): lì il seme si prende lo stesso, così l'intervallo resta
    senza buchi. Resta un buco dove la marca si sposta fuori dal tempo pigro (`tempo.ha_vissuto` dopo uno scontro):
    l'intervallo [da, a) lo rende visibile, e chi legge in un buco legge l'entità vera («buco»). *Principio*:
    retroazione (23).
13. **Il Master corregge all'ora del mondo un'entità già più avanti**: la correzione vale da lì in poi per chi è
    avanti, non per chi è indietro. Come la 11, si misura.

### 9.3 Che cosa fa l'MVP

- La tabella delle copie (revisione 0138): portatore, `da`, `a`, lo stato in JSON.
- Il seme dentro `vivi`, quando l'ora d'arrivo supera la frontiera.
- `istantanee.leggi_a(db, portatore, T)`: lo stato a T, in un punto di salvataggio annullato.
- PNG ed esemplari. Oggetti posseduti dentro la copia del loro portatore. Regni e luoghi no (tensione 8).
- Nessuna lettura del giocatore cambia ancora: gesto, visione e vista dello scontro passano dalla copia al passo 2.

### 9.4 Gli scenari che misurano la perdita

`backend/scripts/istantanee_scenari.py` costruisce un DB di prova con situazioni vere: Teodoro colpito da chi è avanti
e letto da chi è indietro, veleni e ricariche che scorrono, il Master che corregge, chi è indietro che colpisce, letture
avanti e indietro nel tempo. Ogni scenario si gioca due volte su due copie dello stesso DB: **in ordine di gioco** (come
i giocatori lo giocano, ognuno al suo presente) e **in ordine di tempo** (come se tutti avessero giocato insieme). Il
secondo è il riferimento: la perdita è ciò che la lettura a T del primo dice di diverso dal secondo, campo per campo,
divisa per causa (arrotondamento, contatto, correzione del Master, buco).

### 9.5 Fatto (14/12, D543, D543-T, revisione 0138)

Sul ramo `Post_Migrazione_1_istantanee`: la tabella delle copie, il seme nel tempo pigro, `tempo.leggi_a`, i test
(`test_d543_istantanee.py`) e gli scenari. Al primo giro: 82 campi confrontati in 9 scenari; senza seme 29 diversi dal
riferimento, col seme 2, entrambi voluti (il contatto e la correzione del Master). Nessuna perdita da arrotondamento
negli scenari giocati: il riposo porta presto le risorse al massimo, e la domanda 2 resta da provare con scenari più
lunghi senza riposo. Il passo dopo: le letture del giocatore dalla copia (scelta 5838).

## 10. Le risposte del 14/12 e la radice 4

### 10.1 Che cosa è deciso

Tesi e antitesi sull'idea presa da Versu (anteprima della riscrittura, grandezza del paradosso, fatti che dipendono da
fatti), poi le domande all'autore ordinate per radici. Le risposte sono **D544–D548**:

- **D544**: si scrive nel passato con un merge: pulito se non tocca il giocato (ciò che un PG ha visto o toccato), al
  Master se lo tocca; si controllano l'entità e i fatti che la citano; il bersaglio reagisce a quell'ora. Si costruisce
  a tre vie (D544-T): base = la copia, A = base senza gesto, B = base con il gesto, effetto = B − A.
- **D545**: il tempo proprio di chi viaggia va solo avanti; il paradosso pesa per chi l'ha visto, quanto cambia (solo i
  conflitti, con un peso per genere) e la fatica temporale, uno status a +10% sul costo degli incantesimi.
- **D546**: la crescita dei PNG diventa un fatto datato con prima e dopo; chi è indietro non la vede; regni e luoghi
  ricordano con le date (D546-T).
- **D547**: quando si può reagire lo dice la condizione della reazione («vede chi attacca»).
- **D548**: la differita atterra dopo l'ultima osservazione (domanda 6); si sommano misure di regni e luoghi,
  reputazione, denaro e mercati, ma non ciò che è unico (domanda 7); un annuncio arriva al presente di ciascuno e conta
  come visto da allora (domanda 12).
- **Correzione**: la tensione 9 della §9.2 e l'artefatto A005 dicono «domanda 2 aperta». È sbagliato: D38 (24/11) l'ha
  chiusa. La rigenerazione è un ritmo sul tempo trascorso, con i decimali (`rules.regen_gain`), e vivere a pezzi o
  tutto insieme dà lo stesso risultato. I conflitti finti del merge vengono invece dalle regole cambiate fra l'ora del
  cambio e oggi, e il merge a tre vie li toglie.
- **Fatti che dipendono da fatti**: accantonati; li sostituisce «l'entità e i fatti che la citano» (D544).

### 10.2 La radice 4: viaggiare nella storia fissata

La domanda dell'autore: se viaggio nella storia fissata, ritocco gli eventi giocati o narro una fase parallela? È il
paradosso di «Ritorno al futuro». Con le decisioni del 14/12 si scompone così:

1. **Il confine si sposta da solo.** La frontiera è il presente più indietro fra chi conta (D470): un PG che viaggia
   sotto la frontiera, se conta, la porta con sé, e la storia fissata torna in movimento. La domanda vera è se chi
   viaggia lì conta.
2. **Il merge vale anche lì?** Sopra la frontiera il giocato è ciò che un PG ha visto o toccato (D544). Sotto, tutti
   hanno vissuto tutto, ma non tutti hanno visto tutto: il merge permetterebbe cambi puliti anche lì. Il costo è che per
   leggere com'era un'entità sotto la frontiera servirebbero ricordi di ogni cambio, anche con i presenti uguali: la
   «storia bitemporale per tutto» che la §4 aveva scartato.
3. **La cronaca.** Quando il Master accetta un cambio che contraddice il giocato, il diario e i registri lo raccontano
   come prima (D263, ciò che è chiuso resta come storia), corretti, o come due versioni?
4. **Il viaggiatore e la sua storia** (Marty che svanisce dalla foto): un cambio che toglie la ragione del viaggio o la
   storia di chi viaggia.

### 10.3 La radice 4 chiusa: ogni viaggio è un ramo (D549)

La contraddizione era nel modello: la frontiera è una misura (il presente più indietro) e il canone la usava come muro
per chi la misura; chi viaggiava sotto la portava con sé. La risposta dell'autore la stratifica: la frontiera va solo
avanti, ogni viaggio apre un ramo che non la sposta, e attraversarla lo concede una passiva (D112). Il ramo si fonde al
ritorno con il merge a tre vie (D544-T); i rami annidati si fondono a catena; la cronaca tiene il segno delle fusioni.
La memoria si tiene fino alla portata più lunga fra le passive (domanda 16 chiusa).

Da costruire, in ordine: la frontiera a cricchetto; lo stato di un ramo che dura più sessioni (la strada più
economica: copie legate al ramo, con lo stesso giro di `leggi_a` per ogni gesto); la fusione; la pulizia delle copie
sotto la portata. Nessuna domanda di regola aperta sul tempo asincrono, salvo i dettagli che il codice farà emergere.

## 11. Il viaggio nel futuro (studio del 14/12)

Il passato è deciso (D544–D549). Il futuro no: questa sezione lo ricava dalle stesse regole e lo confronta con i giochi
che ci hanno già provato. Niente qui è deciso: le domande sono in §11.5.

### 11.1 Che cosa hanno fatto altri

| Gioco | Che cosa fa | Che cosa ci serve |
|---|---|---|
| **Achron** (strategia in tempo reale) | Le unità viaggiano avanti e indietro (*chronoport*). I cambi nel passato arrivano al presente con le **onde del tempo**, a velocità fissa; il futuro è una proiezione che si può ancora cambiare finché l'onda non passa. Ogni viaggio costa energia. | L'annuncio che arriva al presente di ciascuno (D548) è la nostra onda; il costo di ogni viaggio è la fatica temporale (D545). |
| **Continuum** (gioco di ruolo, 1999) | Nessun mondo parallelo. Il paradosso (*frag*) colpisce chi cambia il proprio passato **o il futuro che ha già visto** (il suo *Yet*). La distanza percorribile dipende dal livello (*Span*). | Ciò che hai visto ti vincola: è la nostra osservazione che fissa (D542, D544), estesa al futuro. Lo *Span* è la portata come dato (D549). |
| **TimeWatch** (GUMSHOE) | Ogni viaggio consuma un po' di stabilità cronale, «abbastanza da impedire salto dopo salto»; il paradosso ne consuma di più. | Uguale alla fatica temporale più il paradosso (D545). |
| **Tavoli aperti e West Marches** | Ogni personaggio ha la sua data e la porta in pari prima di unirsi a una spedizione; il tempo saltato si riassume con prove o attività di riposo. | È il presente di ciascuno (D468) e il recupero (D541). |

Nessuno dei quattro ha un mondo condiviso e persistente in cui **ciò che un viaggiatore vede nel futuro vincola chi ci
arriverà dopo**: Continuum lo fa solo per il viaggiatore stesso. È il punto in cui il nostro modello è nuovo.

### 11.2 Il futuro, in tre tratti

Dal presente P di chi viaggia:

1. **Da P fino al presente più avanzato** (Erica che salta fino a Brann). È tempo già vissuto da altri, non da lei.
   Andarci non riscrive nulla: arrivata lì, Erica è allo stesso presente di Brann e agisce come chiunque, con i contatti
   di sempre. Ci sono già due modi di arrivarci: il **recupero** (D541), che fa vivere il tempo (riposo, routine) e
   quindi muove il tempo proprio, e un **salto** con Tempus, che sposta il presente senza farlo vivere. Per D545 il salto
   non ricarica né rigenera nulla: si arriva com'eri. Il tratto saltato non ha fatti: dov'era Erica lo racconta il
   Master.
2. **Oltre il presente più avanzato** (il futuro che nessuno ha vissuto). Chi ci arriva diventa il più avanzato, come
   oggi Brann quando vive più degli altri: PNG ed esemplari vivono fino al suo presente (D388), il calendario e gli
   inneschi scattano al suo presente (D472). Il punto delicato: **ciò che vede e tocca è giocato** (D542, D544), quindi
   fissa quel futuro per chi ci arriverà dopo. È lo *Yet* di Continuum, ma per tutto il tavolo. Il secondo punto
   delicato: il Master può non aver ancora preparato il mondo lì (gli eventi che muove all'ora del mondo).
3. **Il ritorno dal futuro.** Tornare al punto di partenza è un viaggio nel passato, dentro la zona in movimento: un
   ramo (D549). Ciò che ha fatto nel futuro l'ha vissuto lui, quindi è giocato: contraddirlo tornando indietro è un
   conflitto, come il caso di Marty (D549). Ciò che sa non è una scrittura: lo porta con sé senza costo.

### 11.3 La simmetria

Con il passato, la zona naturale di Tempus è la **zona in movimento**, fra la frontiera e il presente più avanzato: lì
il mondo è vissuto almeno da qualcuno. Fuori ci sono due margini, e il passato ne ha già regolato uno:

| Margine | Che cosa c'è | Regola |
|---|---|---|
| Sotto la frontiera | la storia fissata, vissuta da tutti | solo con una passiva, fino alla sua portata (D549) |
| Oltre il presente più avanzato | il futuro che nessuno ha vissuto | da decidere: la simmetria suggerisce una passiva, con la sua portata |

Con la simmetria Tempus resta un pezzo solo: di base si muove dove qualcuno ha vissuto, e le passive aprono i due
margini.

### 11.4 Ramo o no

D549 dice che ogni viaggio apre un ramo, che si fonde quando il viaggio finisce. Per il futuro ci sono due letture:

- **Il salto di sola andata** finisce appena arrivato: il ramo si fonde subito, cioè non c'è. Erica è semplicemente più
  avanti.
- **L'andata e ritorno** è un ramo solo: ciò che Erica fa nel futuro resta nel ramo e diventa vero quando torna. Finché
  è lì, chi è allo stesso presente non la incontra nel mondo comune. È coerente con D549, ma strano al tavolo: Brann e
  Erica allo stesso giorno 12 non si vedrebbero.

La prima lettura è più semplice e non chiede pezzi nuovi oltre al ramo del ritorno (§11.2, punto 3).

### 11.5 Le domande per l'autore

1. **Fino a chi è più avanti**: oltre al recupero (D541), Tempus può far saltare il presente senza vivere il tempo?
2. **Oltre tutti**: di base no e lo apre una passiva con la sua portata (la simmetria), oppure basta Tempus, oppure non
   si può?
3. **Ciò che chi è nel futuro vede e tocca** fissa il futuro per chi arriva dopo (giocato, D544), resta una possibilità
   che si può ancora cambiare (come la proiezione di Achron), o diventa vero solo quando torna?
4. **L'andata e ritorno**: il salto di sola andata non è un ramo e il ritorno è un ramo nel passato (§11.4, prima
   lettura), oppure tutto il viaggio è un ramo solo?
5. **L'ora del mondo**: chi va oltre tutti può superare l'ora del mondo, cioè arrivare dove il Master non ha ancora
   mosso il mondo?

Fonti: [Achron](https://en.wikipedia.org/wiki/Achron), [Continuum](https://en.wikipedia.org/wiki/Continuum_(role-playing_game)),
[TimeWatch](https://pelgranepress.com/2016/09/21/an-overview-of-timewatch-for-gumshoe-gms-part-one-characters/),
[il presente di ciascuno nei tavoli aperti](https://thealexandrian.net/?p=49681). Le regole di Continuum e la meccanica
delle onde di Achron vengono da riassunti, non dai manuali.

