# Spec: il viaggio nel tempo, il socket e il grafo delle condizioni

Stato al 14/12/2026, seconda stesura. Documento di specifica, non di decisione: raccoglie ciò che l'autore ha deciso,
ciò che ha detto o approvato in discussione e non è ancora registrato, e ciò che resta aperto. La fonte di verità restano
le decisioni (`docs/migrazione/DECISIONI_GAME_DESIGN.md`); lo studio è `docs/STUDIO_TEMPO_ASINCRONO.md` §10–§11; il
confronto con la letteratura è `reports/Viaggio nel tempo analogie e giochi.md`.

Ogni punto porta uno di questi segni:

| Segno | Significato |
|---|---|
| **[D5xx]** | Deciso e registrato |
| **[detto 14/12]** | Detto o approvato dall'autore in discussione, da registrare (D550 e seguenti) |
| **[ipotesi]** | Proposta che l'autore non ha ancora confermato |
| **[aperto]** | Domanda per l'autore (§9) |
| **[verifica]** | Da controllare nel codice prima di costruire |
| **[misura]** | Problema possibile: si misura in una campagna vera, si decide solo se compare |

Nel codice oggi ci sono il presente di ogni PG, la frontiera, le letture che osservano e il recupero (D540–D542); le
copie del seme D543 sono nel ramo `Post_Migrazione_1_istantanee`. Tempus, il ramo, il merge, il paradosso, il socket e
il grafo delle condizioni non esistono ancora nel codice.

## 1. Termini

| Termine | Significato |
|---|---|
| Presente | La data a cui è un PG (D468) |
| Frontiera | Il minimo dei presenti di chi conta; va solo avanti **[D470, D549]** |
| Storia fissata | Il tempo sotto la frontiera |
| Zona in movimento | Dalla frontiera al presente più avanzato |
| Tempo proprio | Il tempo vissuto da chi viaggia; va solo avanti **[D545]** |
| Giocato | Ciò che un PG ha visto o toccato dopo una data **[D542, D544]** |
| Condizione (nodo) | Uno stato o un ruolo di un'entità a una data: «l'amante di Valeric il 320» **[detto 14/12]** |
| Evento (arco) | Un gesto che richiede alcune condizioni e, se avviene, ne produce altre **[detto 14/12]** |
| Socket temporale | L'insieme degli archi di un viaggio, con innesto, direzione e condizione di ritorno **[detto 14/12]** |
| Finestra | Le condizioni di un socket non ancora verificate, con la loro scadenza **[detto 14/12]** |
| Spatium | Il viaggio nel presente (nello spazio); non apre un socket **[detto 14/12]** |
| Viaggio nell'ipotetico | Il viaggio oltre il presente più avanzato **[ipotesi: il nome]**; «prestito» è già un termine del vocabolario |

## 2. Dove si può andare

| Zona | Chi ci entra | Che cosa lascia |
|---|---|---|
| Sotto la portata della passiva | Nessuno: le copie del mondo sono buttate **[D549]** | — |
| Storia fissata | Solo chi ha una passiva, entro la sua portata **[D549]** | Un socket verso il passato |
| Zona in movimento, indietro | Tempus basta **[D549]** | Un socket verso il passato |
| Avanti fino al presente più avanzato | Tempus: lo usa il PG o qualcuno nel futuro lo porta avanti. Il salto non fa vivere il tempo: niente rigenerazione né ricariche, quindi conviene poco. Senza Tempus c'è il recupero **[detto 14/12, D541]** | Niente: chi salta è solo più avanti |
| Oltre il presente più avanzato | Solo con una passiva, entro la sua portata **[detto 14/12]** | Un socket verso il futuro |
| Oltre l'ora del mondo | Si può; il Master riceve una richiesta per preparare quel tratto, il gioco va avanti **[detto 14/12]** | — |

- I PNG che viaggiano nel tempo sono rimandati all'arrivo dell'LLM, per limitarne il deus ex machina **[detto 14/12]**.

## 3. Il modello: un grafo di condizioni

**[detto 14/12]**, salvo dove è segnato altro. Struttura presa dalle reti condizioni/eventi di Petri, senza il loro
motore (§10).

### 3.1 Nodi e archi

- **Un nodo è una condizione**: che cosa si legge, di quale entità, a quale data. Un tipo solo: uno stato o un ruolo
  letto a una data. Conta lo stato, non la strada: «Valeric è morto», non importa come.
- **Un arco è un evento**: richiede alcuni nodi e, se avviene, ne produce altri. L'effetto stesso è un nodo prodotto
  («la corona va al consorte»), non «Erica è regina» **[ipotesi: va confermato, §9 domanda 5]**.
- Il valore atteso sta sul legame fra evento e nodo, non nel nodo: Erica si aspetta «amante = Erica», Jermaine
  «amante = Jermaine», lo stesso nodo.
- **Più socket condividono un nodo** se leggono la stessa cosa della stessa entità nello stesso giorno. Il sistema non
  indovina equivalenze: «Valeric vivo il 320» e «il 321» sono due nodi.
- In memoria: le copie del mondo alla frontiera (D543), il grafo sopra la frontiera, la cronaca dei passaggi di stato.
  **Il mondo contiene solo ciò che è confermato; il grafo contiene ciò che attende.** Niente sta in due posti.

### 3.2 Il socket

| Parte | Che cos'è |
|---|---|
| Innesto | Il momento in cui parte il viaggio |
| Direzione | Passato o futuro |
| Registro di eventi | Gli archi del viaggio, cioè un cammino nel grafo |
| Condizione di ritorno | Quando il viaggio finisce |
| Finestra | I nodi del socket non ancora verificati |

### 3.3 Da dove vengono le condizioni

- **Di sistema**, ricavate in modo deterministico: ciò che l'evento cita esiste ancora, ciò che è unico è ancora libero,
  valgono le condizioni della concessione nel catalogo.
- **Narrate**, scritte dal Master quando il socket nasce, mai dopo, con una riga di cronaca. Quelle che si scrivono come
  stato le legge il sistema; il Master giudica solo quelle che non diventano dati («il popolo ama Lucia»).
- Per default: quelle di sistema più quelle narrate; mai la fotografia intera del mondo **[ipotesi]**.
- Motivo: chi conduce, anche un LLM, non deve poter riscrivere gli eventi a suo comodo. È un'eccezione voluta al
  principio 9 (D10, D30), e va scritta come tale.

### 3.4 Gli stati di un nodo

| Stato | Quando |
|---|---|
| Ipotetico | La sua data è sopra la frontiera |
| In attesa | La frontiera ha passato la data, ma un ramo aperto ha un arco che vi scrive |
| Confermato | Letto: il mondo di quel giorno ha il valore atteso |
| Divergente | Letto: il valore è un altro; gli archi che lo richiedevano cadono |
| Riaperto | Chi ha la passiva ha scritto sotto la frontiera in quel nodo; si rilegge |

## 4. Come si gestisce la timeline

Il programma reagisce a cinque momenti, e in ognuno fa solo calcoli.

1. **Si apre un viaggio.** Nasce il socket; i suoi archi e i loro nodi entrano nel grafo come ipotetici. I nodi che un
   ramo verso il passato può toccare diventano «in attesa».
2. **La frontiera avanza.** Ogni nodo con data sotto la frontiera e senza rami aperti che vi scrivono si legge con
   `leggi_a` e diventa confermato o divergente. Poi si seguono gli archi in uscita: ciò che dipendeva da un nodo caduto
   cade (la cascata). Gli eventi si applicano uno per uno, in ordine, ciascuno se i suoi nodi reggono **[ipotesi]**.
3. **Un ramo si chiude.** I suoi nodi «in attesa» si liberano e si verificano al passo 2 successivo.
4. **Chi ha la passiva scende sotto la frontiera.** I nodi in cui scrive si riaprono e il loro contatore di riaperture
   sale; si rifà la cascata. Il paradosso è il numero di nodi che cambiano esito, moltiplicato per riapertura (seme
   D26) e pesato da chi li aveva visti (D545).
5. **Un giocatore guarda.** Il suo diario si aggiorna con gli stati attuali dei nodi che lo riguardano. Solo ora scopre
   una divergenza o una riapertura, a meno che abbia un innesco di allarme (§9 domanda 6).

La frontiera globale continua ad avanzare per le copie e per il recupero: aspettano solo i nodi toccati da un ramo
aperto (§5, C1).

## 5. Le contraddizioni e come si sciolgono (TRIZ)

| # | Contraddizione | Separazione | Da Petri | Soluzione |
|---|---|---|---|---|
| C1 | La frontiera deve avanzare, ma un ramo aperto non deve essere superato (era I2) | Nello spazio | Località causale | Conferma per nodo: aspettano solo i nodi in cui un ramo aperto scrive |
| C2 | Il Master ha potere sul mondo, ma non deve decidere chi vince un viaggio (era I1) | Secondo la condizione | Archi di lettura | Tutti agiscono solo sul mondo, le condizioni lo leggono. Regola unica: **un fatto visto con condizioni scritte si risolve rileggendole; un fatto visto senza condizioni va al Master (D544)**. Se il Master decide un fatto naturale, i nodi che leggono quel mondo si rileggono da soli |
| C3 | Correggere il passato è possibile, ma le guerre fra viaggiatori non devono durare per sempre | Nel tempo | Svolgimento aciclico | Ogni correzione è un evento nuovo con una data nuova; il contatore di riaperture rende ogni giro più caro. La ricorsione è il conflitto fra viaggiatori |
| C4 | Sapere che cosa sarebbe successo senza simulare mondi | Strutturale | Reti di occorrenze | Copie solo alla frontiera; sopra, solo il grafo; una condizione si legge quando serve |
| C5 | Il futuro visto è utile ma non reale | Secondo la condizione | Marcatura | Stati del nodo (§3.4): il mondo mostra solo i confermati, il diario tutto |
| C6 | Il futuro dei PNG va previsto, ma le routine tirano dadi | Azione preliminare | Conflitto strutturale | Il dado di un PNG prende il seme da (entità, data): due letture dello stesso giorno danno lo stesso tiro **[ipotesi, scelta tecnica]** |

Con C2 non serve una precedenza fra socket e D544. Due futuri incompatibili per la stessa data (il buco a3 del rapporto)
puntano allo stesso nodo: è un ruolo conteso, e vince uno solo.

## 6. Conflitti e paradosso

- Il paradosso pesa per chi l'ha visto, per la fatica temporale e per quanto cambia **[D545]**. «Quanto cambia» è il
  numero di nodi che cambiano esito a cascata **[detto 14/12]**.
- Un ruolo conteso lo vince chi lo occupa il giorno in cui serve, non chi ci è arrivato per primo **[detto 14/12]**.
- Chi scende sotto la frontiera e tocca un nodo di un socket altrui lo riapre: conflitto fra viaggiatori. Se tocca un
  fatto naturale visto, va al Master (D544) **[detto 14/12]**.
- Chi è stato corretto se ne accorge alla prossima volta che guarda (D542); la riapertura non manda annunci, quelli di
  D548 restano per gli eventi pubblici **[detto 14/12]**.

## 7. Il ritorno e le conseguenze

- Chi torna porta ciò che è del tempo proprio: esperienza, livelli, conoscenza, segreti. I fatti del mondo valgono dalla
  loro data: il titolo preso al 345 vale dal 345 **[detto 14/12]**.
- Il viaggio nel futuro serve ad acquisire informazioni e ad assicurarsi «l'interesse composto di un cambio»; finisce
  nell'ipotetico; gli unici imprevedibili sono i giocatori **[detto 14/12]**.
- La fatica temporale resta finché non si passa un turno intero al presente dell'istanza più vecchia **[D545]**.

| Chi | Dove vede le conseguenze | Quando |
|---|---|---|
| Il mondo | Solo i nodi confermati | Alla verifica |
| Chi ha viaggiato | Il diario: gli eventi del socket con lo stato dei loro nodi | Quando guarda |
| Il Master | La finestra: nodi aperti, scadenze, chi occupa ora i ruoli contesi, divergenze come richieste (D13) | Sempre |
| Tutti | La cronaca: ogni passaggio di stato con il segno del socket | Sempre |

## 8. Incoerenze

| # | Incoerenza | Stato |
|---|---|---|
| I1 | D544 contro il socket su un fatto con condizioni già visto | Sciolta da C2 |
| I2 | Un ramo aperto superato dalla frontiera | Sciolta da C1 |
| I3 | Un PG rimesso nella conta sotto la frontiera (D470 e D549) | Aperta, §9 domanda 1 |
| I4 | Conferma con l'ora del mondo invece che con la frontiera | Sciolta dal modello: conferma la frontiera (§4 passo 2) |
| I5 | L'annuncio della riapertura (D548) | Sciolta: la riapertura si scopre guardando |

## 9. Domande per l'autore

Ricalcolate dopo il modello a grafo. Chiuse dal modello: frontiera o ora del mondo (I4), chi stabilisce la smentita
(§3.3), il ramo aperto superato (C1), la precedenza fra socket e D544 (C2).

**Il modello dei dati, da chiedere prima del codice (CLAUDE.md §3):**

1. **Il rientro nella conta (I3).** Un PG rimesso nella conta con il presente sotto la frontiera rientra alla frontiera
   con il recupero (D541), o il rientro vale come un viaggio con la passiva? Ipotesi: rientra alla frontiera.
2. **Le relazioni fra persone come fatto del mondo.** Verificato nel codice (§11.1): il sovrano esiste (il seggio, con
   la storia degli insediamenti), consorte e amante no. Il legame della mappa non basta: è la percezione di chi lo
   prova, non ha date del gioco e può avere un segreto. Il pezzo che manca è **una relazione fra due portatori, vera
   nel mondo, con un tipo del catalogo e un inizio e una fine sull'orologio della campagna**. Tre strade:
   (a) una tabella gemella di `regno_relazione` (D296), ma fra portatori; (b) i legami del Master (senza PG) diventano
   la verità del mondo e prendono le date; (c) un'organizzazione di tipo «casato» o «coppia», con membri e ranghi.
   Ipotesi: (a), che ha il precedente di D296 e non tocca il significato dei legami.
2b. **La successione al consorte.** Le leggi di successione di oggi conoscono solo l'elezione (`rieleggibile`,
   `candidati_elettori`). «La corona va al consorte» richiede un flag nuovo delle leggi di successione, che è
   grammatica. Ipotesi: si aggiunge solo quando una campagna lo usa; nell'esempio vale come regola narrata.
3. **Il nodo e il legame come entità.** Nodo = (entità, che cosa, data), con l'entità indicata per id; legame = (evento,
   nodo, richiede o produce, valore atteso). Ipotesi: sì.

**Le regole del gioco:**

4. **Che cosa fanno gli altri PG nella proiezione del futuro**: seguono la loro routine approvata (D381), restano fermi,
   o non compaiono? Ipotesi: la routine approvata.
5. **L'effetto come nodo prodotto, sul ruolo**: «la corona va al consorte», non «Erica è regina», così chi occupa il
   ruolo eredita senza che nessuno decida. Ipotesi: sì.
6. **L'allarme**: un innesco «quando un nodo di un mio socket viene riaperto» è grammatica nuova (`mech.EVENTS`). Si
   aggiunge? Ipotesi: no finché non serve; chi è stato corretto se ne accorge guardando.
7. **Mentre un fatto naturale aspetta il Master**, i nodi che ne dipendono restano «in attesa» come per un ramo aperto?
   Ipotesi: sì; il mondo intanto resta senza il ramo.
8. **Una regola cambiata dal Master** vale da quando la cambia o da sempre? Decide con quali regole si rileggono i nodi.
   Ipotesi: da sempre, A e B con le stesse regole.
9. **L'esperienza guadagnata in un futuro che diverge** resta (tempo proprio), quindi si può «farmare». Basta la fatica
   temporale, o serve un freno in più? Ipotesi: basta la fatica.
10. **Il giocato dei fatti naturali**: conta l'entità vista o il valore visto (D542)? Per i fatti con socket la
    risposta la dà il nodo. Ipotesi: l'entità.
11. **La portata ottenuta dopo** vale da quando la si ha e non recupera copie già buttate. Basta una conferma.
12. **Il nome**: «viaggio nell'ipotetico» per il viaggio oltre tutti.

## 10. Che cosa prendiamo da Petri, e che cosa no

**Prendiamo**: la struttura condizioni/eventi; gli archi di lettura (una condizione si legge, non si consuma); il
conflitto strutturale (due archi che vogliono valori diversi nello stesso nodo); la località causale (chi non è
collegato non aspetta); lo svolgimento aciclico (una correzione è un nodo nuovo, non una riscrittura). Tre calcoli:
la cascata (una visita del grafo), il conflitto, l'indipendenza.

**Non prendiamo**: il consumo dei gettoni, un motore che simula la rete, l'analisi di tutti gli stati raggiungibili.

Fonti a memoria, non verificate in questa sessione: le reti condizioni/eventi (Petri), le reti contestuali (Montanari e
Rossi), le reti colorate (Jensen), i processi ramificati e le strutture di eventi (Nielsen, Plotkin, Winskel 1981).

## 11. Verifiche nel codice

### 11.1 Fatta il 14/12: le relazioni fra entità

| Che cosa | Nel codice | Leggibile a una data? |
|---|---|---|
| Sovrano, carica | `Seggio` (`models.py:3188`): chi siede (`portatore_id`), il titolo che dà, la legge di successione, `insediato_ora` | Sì, dalla storia: `regno_evento` registra ogni insediamento con l'ora di gioco (`regni.py:1719`) |
| Titolo posseduto | `PgTitolo` (`models.py:2345`): unico garantito dal database | No: `acquisito_at` è l'ora reale, non quella del gioco. Serve la data di D546-T |
| Relazione fra regni | `RegnoRelazione` (`models.py:3012`): tipo del catalogo, `dall_ora` e `all_ora` sull'orologio della campagna | Sì: è il modello da imitare |
| Legame fra persone | `Legame` (`models.py:485`): freccia della mappa, tipo del catalogo, di chi lo prova (`char_id`), con segreti a parte | No: nessuna data di gioco, ed è percezione, non verità |
| Consorte, amante | Non esistono | — |
| Successione | `legge_successione` con i flag `rieleggibile` e `candidati_elettori` (`catalogo.py:454`) | Solo elezione: nessuna eredità |

Le copie del seme D543 (`istantanee.TABELLE`) non contengono seggi, titoli né legami: per leggerli a una data passata
servono le loro storie datate, non le copie.

### 11.2 Ancora da fare

- Le routine e la vita pigra dei PNG tirano dadi? Se sì, serve C6.
- Durante un ricalcolo (una lettura passata, una verifica di nodo) possono partire inneschi, annunci o righe di cronaca?
  Compreso `status_istanze._prima_del_commit` dentro un punto di salvataggio annullato.
- Il denaro può scendere sotto zero? Se no, le somme di D548 non sono libere per i prelievi nel passato.
- Test da scrivere (alla SyncTest di GGPO): dalla copia a T si rivive fino a oggi e si confronta con lo stato vero.

## 12. Da misurare

Distanza massima fra frontiera e chi è più avanti; tetto ai rami aperti; profondità del salto come costo; quanti nodi
restano in attesa e per quanto; quante divergenze nascono; quanto costa una lettura passata; copie a intervalli regolari.
Si decide solo se il problema compare.

## 13. Che cosa regge della letteratura

| Analogia | Esito |
|---|---|
| Frontiera come «ormai fissato» (Belnap) | Regge |
| Tempo proprio come tempo personale (Lewis 1976) | Regge |
| Fatti datati e cronaca come dati bitemporali | Regge, se la cronaca solo si aggiunge |
| Socket come scrittura provvisoria con controllo (Bayou) | Regge; il grafo è più ricco: nodi condivisi, ruoli contesi, cascata |
| Grafo di condizioni ed eventi (Petri) | Regge come struttura (§10) |
| Frontiera come GVT (Time Warp) | A metà; il pezzo mancante (ciò che è in volo) è C1 |
| Viaggio nel passato come Deutsch | Sbagliata: il ramo è di Lewis, la fusione è di Novikov |
| Conferma come post-selezione (Lloyd) | Rovesciata: noi lasciamo agire e scartiamo la previsione |
| Pratiche sociali di Versu | Regge come forma: condizioni valutate sullo stato |
