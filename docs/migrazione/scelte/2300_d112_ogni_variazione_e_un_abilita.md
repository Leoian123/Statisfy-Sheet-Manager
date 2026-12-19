# Scelte tecniche: D112: ogni variazione è un'abilità concessa da una fonte (2300–2419)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D112: ogni variazione è un'abilità concessa da una fonte (2300–2419)

Piano in [PIANO_D112.md](../archivio/PIANO_D112.md). Cinque pacchetti, ognuno con il suo file: [D112_A.md](../archivio/D112_A.md) (fondamenta), [D112_B.md](../archivio/D112_B.md) (la specializzazione come fonte e il motore), [D112_C.md](../archivio/D112_C.md) (lo status come fonte), [D112_D.md](../archivio/D112_D.md) (interfaccia e parole), [D112_E.md](../archivio/D112_E.md) (i comportamenti da ogni fonte, **in scrittura**). Revisioni `0032` (A), `0033` (C), `0034` (B). I numeri 2344–2359 e 2387–2389 sono liberi.

In breve:
- una **specializzazione** indica un'abilità del catalogo e la concede; non ha effetti né modificatori suoi;
- uno **status** concede, vincolate, le abilità passive che portano i suoi comportamenti e i suoi numeri; *Superato da D113: lo status agisce in proprio e può anche concedere abilità (blocco «D113–D122»).*
- **quando un'abilità passiva vale** lo dice la sua condizione d'uso (`abilita.vale_usando_id`): «usando l'abilità X o un suo discendente». Vuota = sempre;
- due bersagli nuovi dei modificatori: `costo` e `intensita_status`;
- superate: le scelte 1119, 1503, 1510, 1716–1724, 1957 e il blocco 2100–2133 (segnate una per una).

Qui sotto le scelte sono in forma breve, con gli stessi numeri dei file dei pacchetti: il testo completo è lì.

**Pacchetto A — fondamenta: schema e condizione d'uso (2300–2319)**

2300. **La `0032` segue la `0031`.** Solo aggiunte. Non legge e non tocca `characters` e `npcs`.
2301. **La condizione d'uso è di ogni abilità passiva**, non di chi la concede. Vale per tutta l'abilità: ogni suo effetto e ogni sua riga di modificatore.
2302. **Il database garantisce due regole** (`ck_abilita_vale_usando`): solo su una passiva, mai verso sé stessa. Che l'abilità indicata esista lo garantisce la foreign key.
2303. **La condizione non indica un'altra abilità passiva**: una passiva non si usa. Lo rifiuta il servizio. Skill, incantesimi, miracoli e attive sono ammessi, anche archiviati.
2304. **Nessuna regola di cancellazione** su `vale_usando_id` e `particolarita.abilita_id`: un'abilità del catalogo si archivia, non si cancella.
2305. **Un solo punto decide se una riga vale**: `calcolo.nel_contesto`. Se l'abilità della condizione non è fra quelle in uso la riga tace, con il motivo «vale solo usando «X» o un suo discendente».
2306. **«Discendente» si legge dagli antenati dell'azione**: in uso sono le abilità usate con tutti i loro antenati (`attivi`). «Usando Spada» è vera usando Spada, Iaido o Scherma; «usando Iaido» è falsa usando Scherma.
2307. **Il test del «ramo fratello» è scritto con due condizioni**: il piano diceva che con Scherma in uso «usando Spada» tace, ma Scherma discende da Spada. Vale D112.
2308. **I valori di chi agisce si ricalcolano** anche per una riga con una condizione d'uso vera (`routers/scontri.uso_azione`).
2309. **Il bersaglio `costo`**: `risorsa_id` facoltativo (vuoto = ogni costo dell'azione). `calcolo.costo` applica D17 e ferma il risultato a zero.
2310. **Il bersaglio `intensita_status`**: colonna nuova `modificatore.status_id`, obbligatoria per questo bersaglio e vietata per gli altri. Vale anche per gli status che ne derivano.
2311. **I due bersagli stanno su ciò che porta modificatori**, come gli altri.
2312. **In `modificatori.py`** `status_id` è aggiunto in scrittura, lettura, nomi e testo. Nessun comportamento di prima cambia.
2313. **`in_azione` nel vocabolario dei modificatori**: i bersagli e le derivate che un'azione legge per chi agisce. Serve all'avviso dell'editor: nulla è rifiutato.
2314. **`pg_abilita` e `particolarita` si indicano a vicenda** (`use_alter` nel modello; l'avviso di SQLAlchemy sull'ordine è spento in `migrations/runner.py`).
2315. **Un'istanza ha al più una fonte che la tiene in vita** (`ck_pg_abilita_una_fonte`): `concessione_id` e `particolarita_id` mai insieme.
2316. **Gli id non si riusano**: la `0032` ricostruisce tre tabelle e riporta i contatori degli id al valore di prima.
2317. **Tornando indietro dalla `0032`** si perdono le righe con i due bersagli nuovi e le condizioni d'uso (quelle passive valgono sempre). Il registro dice quante.
2318. **Un test confronta tutto lo schema**, tabella per tabella, fra un database nato dalle revisioni e uno nato dai modelli: colonne, foreign key, indici, CHECK, unicità (`test_d112_a.py`).
2319. **I test che fissavano lo schema seguono le aggiunte**, senza cambiare ciò che provano.

**Pacchetto B — la specializzazione come fonte, e il motore (2320–2343)**

2320. **La specializzazione è una riga con un riferimento**: `particolarita.abilita_id`. La sua `mech` è sempre vuota. `ck_particolarita_abilita`: una specializzazione ha sempre l'abilità, una variante mai.
2321. **Che cosa si può concedere**: un'abilità passiva o attiva del catalogo, non archiviata. È il solo controllo. Resta D69, che vale per ogni fonte: il tetto di critico e blocco lo cambia solo ciò che concede un talento. *Superata da D116 (scelte 2533, 2534): nessun controllo sul tipo di fonte del tetto; l'abilità vale chiunque la conceda, e l'editor avvisa (2535).*
2322. **Due fonti, la stessa abilità: la regola delle concessioni.** Nessun rifiuto. Di una passiva o di un'attiva il personaggio ha una sola istanza. Se la ha già, la specializzazione nasce e il ciclo si chiude senza una seconda istanza. Finita la fonte che la teneva, l'istanza passa a un'altra fonte che la concede ancora; sparisce quando non la concede più nessuno.
2323. **Un solo punto crea le istanze concesse da una specializzazione**: `pg_abilita.allinea_specializzazioni`, idempotente.
2324. **Un'istanza concessa da una specializzazione non si toglie a mano**: si perde togliendo la specializzazione.
2325. **Non si fonde** (D100): è di un'abilità passiva o attiva, che non ha gradi né cicli.
2326. **«Crea e concedi» usa il corpo del catalogo** (`nuova` = il corpo di `POST /api/abilita`), in una sola transazione: se la specializzazione non può nascere, l'abilità non resta nel catalogo.
2327. **«Vale usando» non è della specializzazione.** Il server accetta qualsiasi valore, anche vuoto. Proporre l'abilità del ciclo è un aiuto dell'interfaccia.
2328. **Una specializzazione non si corregge**: si corregge l'abilità nel catalogo, oppure si toglie la specializzazione. `PATCH` resta per le varianti.
2329. **Una richiesta scritta prima di D112** (con `mech` e `modificatori`) si legge come «da definire».
2330. **`engine.vale` è il solo punto che decide** nel motore. L'azione porta `attivi`: l'abilità usata, i nodi del paradigma e i loro antenati. L'attacco base e le abilità delle creature non mettono in uso nulla. La regola è la stessa della scheda (`calcolo.condizione_vera`).
2331. **Usi per ricarica e potenza si leggono «usando quell'abilità»**: contano le righe la cui condizione è vera con l'abilità e i suoi antenati. I nodi di sfera scelti al lancio non si aggiungono.
2332. **Le righe di costo e intensità viaggiano con la passiva** verso il motore. Quelle di un'abilità avuta per uno status si leggono dallo stato, dal vivo: così non contano due volte.
2333. *(→ game design, da rivedere)* **Il costo** non scende mai sotto zero. Vale per i costi in una risorsa, al lancio e a turno; stack e cariche non cambiano.
2334. **L'intensità di uno status** cambia solo se chi lo causa sta compiendo un'azione. Applicato dal Master o da uno scatto non cambia. Il numero resta scritto sull'istanza.
2335. **Gli effetti «al lancio» di una passiva che vale si aggiungono all'azione**, sugli stessi bersagli e con lo stesso tiro. Anche per una passiva senza condizione d'uso: si aggiungono a ogni azione, attacco base compreso. Domanda in DOMANDE_IN_SOSPESO. *La domanda ha risposta in D115: vale per ogni azione, con un avviso nell'editor (scelta 2573).*
2336. **Ciò che un'azione crea riapre la stessa azione** (effetto mantenuto, canalizzazione, bomba, trappola). Uno status non tiene sveglia nessuna passiva fuori dalle azioni.
2337. **Gli scontri salvati prima di D112 si caricano senza errori**: `esclusi`, le voci `spec:` e `specializzazioni` su uno status si ignorano.
2338. **La `0034` segue la `0033`** (nata dopo la `0032`, ricucita all'unione).
2339. **La conversione.** Ogni specializzazione di prima diventa una passiva «‹Abilità›: maestria del ciclo ‹n›», con la meccanica e le righe di prima e la condizione «usando ‹l'abilità›». Il registro segna «DA RIVEDERE» quelle con bonus a statistiche, massimi o difese o con effetti «sempre»: con la condizione d'uso non agiscono.
2340. **Che cosa la `0034` toglie**: `modificatore.particolarita_id` con i suoi vincoli (`voce_id` diventa obbligatorio) e la tabella `status_istanza_specializzazione`. Tornando indietro tornano, vuote.
2341. **La provenienza** dice anche l'abilità avuta da una specializzazione: `fonte_tipo: "specializzazione"`, `fonte_id` vuoto.
2342. **Fuori dall'elenco dei file del pacchetto**: `calcolo.spiega` porta `condizione`; `modificatori.valide_per_nuova`; gli aiuti di due file di test.
2343. **Tornare indietro oltre la `0032` e poi avanti** dà alle specializzazioni un'abilità nuova, vuota. Succede solo nei test.

**Pacchetto C — lo status come fonte (2360–2386)**

*Superato in gran parte da D113: la `0036` (pacchetto A) rimette sugli status comportamenti e righe e toglie le passive e le concessioni della `0033`. Le scelte cambiate sono segnate una per una.*

2360. **La `0033` segue la `0032`.** Solo dati, più una colonna tolta (`status.mech`). *I dati che la `0033` ha spostato tornano sugli status con la `0036` (D113, scelte 2500–2508).*
2361. **Quali flag restano sullo status** (`status.FLAG_PROPRI`): `si_rompe_colpito`, `si_rompe_agisce`, `invisibilita`, `valore_negativo`, `termina_con_scontro`, `persiste_alla_morte`, `malus_morte`, `bonus_morte`, `rimosso_dal_riposo`, `avvisa_scadenza`. Gli altri 27 sono comportamenti e stanno sulle passive. *Superata da D113 (pacchetto A, scelta 2501): ogni flag di `status.FLAG_STATUS`, comportamenti compresi, sta di nuovo sullo status; `FLAG_PROPRI` è tolto.*
2362. **Una passiva per comportamento**: la più vecchia passiva non archiviata con quel flag. Il programma la cerca dal flag, mai dal nome. *Superata da D113 (scelte 2501, 2505): la `0036` toglie queste passive, riconosciute dalla forma.*
2363. **I nomi** sono quelli del piano. Se il nome c'è già nasce con « (passiva)» in coda: nei dati di partenza succede una volta, «Furto di vita (passiva)». *Superata da D113: quelle passive non esistono più (scelta 2501).*
2364. **Le tre passive dei modificatori**: «Corpo provato dalla morte» (lo status con `malus_morte`), «Esperienza della rinascita» (`bonus_morte`), «Tutto sul piatto» (lo status «All In»). Ogni altro status con righe proprie: «Effetto di ‹nome›». *Superata da D113: la `0036` riporta le righe sugli status e toglie le tre passive (scelta 2501); la `0039` riconosce «All In» dalla struttura, non dal nome (scelta 2576).*
2365. **`modificatore.fonte` sulle righe spostate diventa `passiva`.** Se la riga conta come attiva o passiva lo decide da dove il portatore ha l'abilità (2370). *Superata da D113 §2: la colonna `modificatore.fonte` non c'è più (`0037`, scelte 2520–2523); in corso o permanente lo decide chi porta la riga.*
2366. **La revisione non crea le istanze per chi ha già uno status addosso**: i numeri non ne hanno bisogno. Nei dati veri non c'è nessuno status addosso. *Superata da D113: non ci sono istanze da creare, lo status porta da sé ciò che fa (pacchetto A).*
2367. **Tornando indietro dalla `0033`** comportamenti e modificatori tornano sugli status. Passive e concessioni restano nel catalogo. *Vale ancora per la `0033`. Oggi è la `0036` a riportare tutto sugli status (scelta 2501), e la sua discesa rifà la `0033` (scelta 2508).*
2368. **`status.definizioni` ricompone** flag e righe dalle passive concesse in modo vincolato, proprie ed ereditate. Una concessione non vincolata non conta. *Superata da D113 (pacchetto A): `status.definizioni` non ricompone più nulla; legge flag e righe dello status, propri ed ereditati.*
2369. **Per i numeri vale la definizione, non l'istanza dell'abilità**: così una creatura, che non ha abilità del catalogo, e un personaggio leggono le stesse righe. *Superata da D113 (pacchetto A): il salto è tolto; una passiva concessa da uno status conta come ogni altra, effetto permanente, e non scala con gli stack (scelta 2512).*
2370. **Attivo o passivo (D17)**: una riga avuta per uno status addosso è `attiva`, attivata quando lo status è stato applicato. Domanda in DOMANDE_IN_SOSPESO. *Superata da D113 §2 (scelta 2520): una riga di uno status è un effetto in corso, una riga di un'abilità passiva un effetto permanente, chiunque la conceda. La domanda è chiusa.*
2371. **Il nome nella spiegazione** è quello dell'abilità; sotto, lo status con gli stack («da Debolezza post-mortem ×2»). Con uno status nascosto (D53) il giocatore non legge né l'uno né l'altro. *Superata da D113 (scelta 2518): le righe sono dello status, senza un'abilità in mezzo; con uno status nascosto portano solo `nascosto`.*
2372. **Lo status «Modifica»** legge ancora bersaglio e valore dall'istanza; nella spiegazione porta il nome della passiva «Statistica modificata». *Superata da D113 (pacchetto A): «Modifica» si riconosce dal flag `stat_mod` della definizione; la passiva «Statistica modificata» concessa dallo status non c'è più.*
2373. **Una passiva con una condizione d'uso concessa da uno status**: sulla scheda vale durante l'azione giusta; verso il motore le sue righe non viaggiano. Limite noto, da chiudere con il pacchetto E. *Superata da D113 (pacchetto A, scelta 2513): una passiva concessa da uno status è un'abilità come le altre e arriva al motore con `uso.per_motore`.*
2374. **Una riga senza valore su una passiva** è accettata: vale l'intensità di chi concede (l'istanza dello status, o `parametri.valore` della concessione). Senza un'intensità tace, e la spiegazione dice «manca l'intensità».
2375. **`parametri.valore` sulla concessione di un'abilità**: un numero, accanto a `grado`.
2376. **`imposta_di_voce` rifiuta uno status**, con il messaggio delle altre fonti (D82). *Superata da D113 (pacchetto A): `imposta_di_voce` accetta le righe di uno status; `/api/status` le scrive in `modificatori`.*
2377. **I due gesti rapidi** degli status (`comportamenti`, `bonus`) aggiungono concessioni e non tolgono mai. *Superata da D113 (scelta 2514): `comportamenti` e `bonus` su uno status rispondono 422 a tutti (D118).*
2378. **Un comportamento scritto in `flags` è rifiutato**, non tradotto in silenzio. *Superata da D113 (pacchetto A): `flags` accetta ogni flag di `FLAG_STATUS`, comportamenti compresi.*
2379. **Il bonus di uno status nasce vincolato.** *Superata da D113 (scelta 2515): ogni concessione nasce non vincolata se non è detto altrimenti, anche da uno status (D82).*
2380. **D53 e l'abilità concessa**: una passiva avuta per uno status nascosto non compare nella scheda del giocatore. Per un'attiva o una skill resta com'era. *Corretta da D113 (scelta 2513): un'abilità avuta per uno status nascosto si vede, passiva o attiva, senza il nome dello status.*
2381. **Stessa passiva da uno status e posseduta di suo**: contano entrambe. Domanda in DOMANDE_IN_SOSPESO.
2382. **Il seed** scrive lo stesso catalogo della revisione. Un test li confronta.
2383. **`Status.mech` tolta dal modello.**
2384. **`flags[].modificatore` in `/api/status`**: vero = è un comportamento; falso = è un flag dello status. *Rivista da D113 (pacchetto A): resta, per raggruppare i flag nell'editor; ma ogni flag, comportamento compreso, si scrive sullo status.*
2385. **`status` nel vocabolario dei modificatori**, per il bersaglio `intensita_status`.
2386. **I test che fissavano il catalogo** sono aggiornati dove leggevano righe o comportamenti sullo status.

**Pacchetto D — interfaccia e parole (2390–2399)**

2390. **«Vale usando» è un campo del modulo dell'abilità.** Da Mondo → Abilità parte vuoto; dalla chiusura di un ciclo parte sull'abilità del ciclo. Si cambia e si toglie.
2391. **Una sola forma per «scegli o crea l'abilità concessa»**, usata dalla scheda e dalla richiesta di specializzazione.
2392. **Una specializzazione non si riscrive: si toglie.** La matita resta per le varianti.
2393. **La provenienza sulla scheda** («dalla specializzazione di Dardo Arcano, ciclo 1») si ricava dai due id.
2394. **Un solo editor dei modificatori**, senza limiti per chi concede. L'editor delle concessioni ha il campo «intensità» anche per un'abilità passiva. *Corretta da D113 (scelta 2516): l'editor delle concessioni non ha più la proprietà `status`; il campo «intensità» c'è per ogni fonte.*
2395. **I due bersagli nuovi nell'editor**: «Costo dell'azione» (risorsa facoltativa) e «Intensità di uno status applicato» (status obbligatorio).
2396. **Gli avvisi non bloccano**: una riga con condizione d'uso su un valore che nessuna azione legge; l'effetto «quando vieni colpito» con una condizione d'uso. Si salva lo stesso.
2397. **Lo status nell'editor**: si scrivono le concessioni e i flag «quando finisce e altre regole»; comportamenti e numeri si leggono soltanto, ricomposti dal server. *Superata da D113 (pacchetto A, §4.5 del piano): comportamenti e righe dello status si scrivono di nuovo nel suo editor; le concessioni restano per ciò che lo status concede.*
2398. **L'interfaccia non afferma ciò che non sa**: senza `vale_usando` non scrive «vale sempre».
2399. **Il test sulle parole guarda i sorgenti del frontend**, commenti compresi.

**Pacchetto E — i comportamenti da ogni fonte (2400–2419)**

Dettagli in [D112_E.md](../archivio/D112_E.md). Il motore legge i comportamenti da ogni abilità passiva posseduta, qualunque fonte la conceda (piano §10), rispettando la condizione d'uso e senza contare due volte ciò che arriva da uno status. Chiude i limiti della scelta 2373 e del punto 8 di §4.3 del piano. Nessuna revisione.

2400. **La via scelta: l'abilità passiva porta i suoi comportamenti, e `statuses`/`has` li leggono.**
2401. **La forma di ciò che `statuses` restituisce per una passiva.**
2402. **L'intensità di un comportamento di una passiva.**
2403. **Niente doppio conteggio: l'istanza avuta per uno status non porta comportamenti.** *Superata da D113 (pacchetto A): `uso._per_uno_status` è tolta; una passiva concessa da uno status porta i suoi comportamenti come ogni altra, e lo status porta i suoi.*
2404. **Due fonti diverse non sono un doppio conteggio.**
2405. **La condizione d'uso di un comportamento dato da uno status sta sull'istanza.** *Superata da D113 (scelta 2510): un comportamento proprio di uno status non ha condizione d'uso.*
2406. **Come `statuses` sa che cosa il combattente sta usando.**
2407. **Fuori dalle proprie azioni la condizione d'uso è falsa, anche per un comportamento.**
2408. **Le righe con una condizione d'uso di uno status viaggiano nella tabella del motore.** *Superata da D113 (scelta 2510): la tabella del motore non porta più condizioni sulle righe degli status.*
2409. **Nessun doppio conteggio fra scheda e motore per quelle righe.**
2410. **Lo status «Modifica» con una condizione d'uso.** *Superata da D113 (scelte 2510, 2561): niente condizione d'uso sullo status; `porta` legge solo vero o falso.*
2411. **Ciò che un comportamento consuma resta scritto sul combattente.** *Superata da D119 (PIANO_D113 §13.1, scelte 2564–2566): consumare lo scudo o il salvavita di una passiva è un uso, che la fa ricaricare come dice la sua meccanica; senza ricarica torna intero subito dopo.*
2412. **Danno e cura a turno di una passiva.**
2413. **Comportamenti che chiedono un dato dell'istanza.** *Superata da D121 (scelte 2610–2619): il dato sta sull'abilità, per id, è una lista ed è obbligatorio; senza il dato il comportamento non agisce (2614).*
2414. **`mod` di un'istanza già nello stato di uno scontro aperto non si ricompone.**

2415–2419 sono liberi.

**Unione**

- La catena delle revisioni è `0031` → `0032` → `0033` → `0034` → `0035`.
- **Il test sulle parole c'è anche per il backend**: `tests/test_d112_parole.py` cerca in tutta `backend/app` (codice, messaggi, documentazione nel codice), senza escludere nessun file, con la stessa regola del frontend (scelta 2399).
- L'aggiunta a D107 (la colonna `pg_statistica.titoli`, revisione `0035`) è nelle scelte 2225–2228.

