# Flusso del crafting: che cosa è sopravvissuto alla discussione (23/12)

Stato: **ciò che l'autore ha detto è registrato in D643–D678** (24/12): se questo documento dice altro, valgono quelle.
Nel programma ci sono le opere e il lavoro al banco: come valgono oggi sta in [REGOLE/crafting.md](REGOLE/crafting.md). Ciò che è ancora aperto sta nel §11.

| Argomento | Decisione | Argomento | Decisione |
|---|---|---|---|
| una regola per ogni mestiere, compatibilità | D643 | requisiti per equipaggiare | D649 |
| ricetta e bottone | D644 | influssi | D650 |
| progetto, preset, promesse, ambizione | D645 | rielaborare | D651 |
| passaggi, stop, avvisi, stanchezza | D646 | crescita del mestiere | D652 |
| difetto | D647 | «si dona, non si vende» | D653 |
| potenza, qualità, rarità, doni | D648 | bottino e forbice; evolutivi | D654, D657, D662; D655 |
| costo di un'opera | D656 | per chi è l'oggetto, e la difficoltà | D658, D659 |
| materiali e usura | D660, D661 | pezzi, ricette dei pezzi, versioni | D669, D670, D671 |

Prende il posto della proposta di [STUDIO_CRAFTING.md](STUDIO_CRAFTING.md) (§3, §5 e §6). Di quello studio restano
validi l'inventario di ciò che c'è già (§1) e la regola del costo (§4).

Ogni regola porta un segno:

- **[A]** l'ha detta l'autore;
- **[I]** è un'ipotesi di chi assiste: non è confermata, anche se nessuno l'ha contestata.

**In breve.** Un'opera è fatta di pezzi **[A]** (D669). Chi crea dice che cosa ogni pezzo deve saper fare: è un problema da
risolvere con un'abilità e con del tempo. Provare lo risolve, risolverlo dà la ricetta, e la ricetta si riusa e si migliora **[A]** (D670, D671). I tiri dicono quanto bene è fatta; maestria, statistica e materiale dicono quanto è potente.
Ogni promessa ha la sua potenza, finché l'opera ha posto: poi le promesse se lo dividono **[A]** (D667).

---

## 1. Il flusso

```mermaid
flowchart TD
    A[Che cosa voglio creare?] --> B{Conosco la ricetta?}
    B -- sì, premo il bottone --> C[Passa il tempo, i materiali spariscono]
    C --> D[Oggetto della ricetta, qualità base. Riesce sempre]
    B -- sì, lo faccio a mano --> G
    B -- no, lo invento --> E[Dico per chi è, scelgo i pezzi pronti e quelli nuovi]
    E --> F[Il Master approva: difficoltà e abilità ammesse]
    F --> G[Scelgo un pezzo nuovo e quanto lavorare]
    G --> H[Il programma tira: ogni passaggio dà o toglie punti]
    H --> I{Come va?}
    I -- pezzo perso --> J[Materiali nuovi: solo quel pezzo riparte, un po' più facile]
    J --> G
    I -- voglio di più --> K{Ho ancora forze?}
    K -- sì --> G
    K -- no --> L[Riposo, oppure insisto da stanco]
    L --> G
    I -- mi fermo --> M[Qualità e potenza, il Master conferma la rarità]
    M --> N[Oggetto, con i suoi pregi e i suoi difetti]
    N --> O[Ogni pezzo riuscito ha la sua ricetta]
    O -- lo rimetto in un'altra opera --> A
    O -- la miglioro --> P[Una versione: una voce sale, una scende]
```

## 2. I passi, uno per uno

### Il pezzo, prima di tutto

- **L'unità è il pezzo [A]** (D669): un gruppo di passaggi con uno scopo. Dove questo documento dice «promessa», parla di ciò
  che un pezzo deve saper fare.
- **L'abilità la dice il gesto, non l'oggetto [A]**: il manico intagliato è Intaglio, la lama battuta è Forgia. Chi non
  sa fare un pezzo lo compra o lo fa fare.
- **La base resta un blocco [A]**: se ne stacca un pezzo solo per farlo in un altro modo. Un pezzo senza promessa non ha potenza e non
  prende posto **[I]**. Unire i pezzi è gratis **[A]**.
- **Un gesto che non si conosce [I]**, da confermare: approvato dal Master, si tira come grado I, e l'abilità resta a chi porta a
  termine il pezzo. Senza, con le formule di oggi, chi non ha il grado I non riesce mai.
- **Il Master legge un pezzo una volta sola [A]**: poi è una scheda (abilità, difficoltà, materiali, tempo) e il programma la
  riusa. Più il gioco va avanti, meno serve.
- Le scelte vere sono tre: che cosa rischio, quando mi fermo, in che cosa divento il migliore.

| Livello | Chi lo capisce |
|---|---|
| L'opera: una spada per una guardia | il Master, quando la approva |
| Il pezzo: «manico in frassino, robusto», Intaglio | il Master, una volta sola |
| Il passaggio: un tiro | nessuno: è un numero |
| Perché il frassino regge e la quercia no | è racconto: il programma non lo chiede **[A]** |

### Passo 1. Scegliere la strada

| Strada | Quando | Risultato |
|---|---|---|
| **Bottone** | conosco la ricetta | riesce sempre, a qualità base **[A]** |
| **A mano, con ricetta** | conosco la ricetta e voglio di più | la ricetta fa da preset: può venire migliore, con un difetto o andare persa, e insegna di più **[A]** (D663) |
| **Invenzione** | non c'è ricetta | può fallire **[I]** |

Una ricetta è una richiesta di crafting già accettata: rispettati materiali e passi, l'esito è positivo **[A]**. Dice quali
materiali servono e quanti pezzi escono; il bottone dura quanto ci si metterebbe di solito a mano, e non si insiste da stanchi
**[A]** (D668; ALGORITMI, A26).

- **Che a mano possa venire meglio è un segreto di gioco [A]**: il programma non lo dice in modo esplicito, chi prova lo
  scopre.
- **A mano la ricetta è un preset, quindi è un lavoro a mano come gli altri [A]** (D663): si rischiano il difetto e il
  pezzo. Che riesca sempre vale solo per il bottone.
- **Ogni ricetta può avere un requisito [A]**, e il requisito sale con il valore dell'oggetto, in preziosi o in potenza
  **[A]**. Il programma ne suggerisce uno (ALGORITMI, A16), chi scrive la ricetta lo cambia o lo toglie **[I]**.
- **Chi non ha una classe di produzione può usare la ricetta, se la ricetta non chiede proprio la classe [A]**, ma può
  fallire **[A]**: tira i passaggi come in un lavoro a mano, con il grado che ha, e se fallisce perde i materiali **[A]** (D663). Con Forgia I una ricetta Comune riesce
  nel 73% dei casi; senza nemmeno il grado I non riesce mai.
- Chi non ha il requisito non può usare la ricetta **[A]**: la vende, la porta a chi può o la tiene. Il Master può fare
  un'eccezione **[I]**.

### Passo 2. Progettare (solo per un'invenzione)

- Il giocatore compone il lavoro: quali passaggi e quanti li decide lui **[A]**.
- **Parte da chi userà l'oggetto [A]** (D658): il requisito è un obiettivo scelto all'inizio, insieme al tempo e ai mezzi che
  ci sono. Per un avventuriero mediocre la spada giusta è la migliore che lui riesce a impugnare, e può essere un
  capolavoro quanto quella di un campione.
- **Parte da un preset di base [A]**: il progetto «spada» ha già tutte le caratteristiche di una spada, e le promesse si
  aggiungono. Una spada che ha di suo solo «scanalatura che fischia» taglia comunque, come una spada qualsiasi. Chi inventa
  qualcosa di mai visto può partire senza preset **[I]**.
- **Un preset è una conoscenza dell'artigiano [A]**, e si ottiene in due modi: da una **ricetta**, oppure **scomponendo un
  oggetto**. Chi scompone una spada di base ha il preset della spada di base. Scomporre consuma l'oggetto; si impara
  la base, e più l'oggetto è forte più la base è pregevole **[A]** (D665; ALGORITMI, A25). I pregi non si imparano **[I]**.
  Il preset chiede un grado, come una ricetta, e scomporre un capolavoro fa fare un balzo al mestiere: è ciò che si ha in
  cambio dell'oggetto perso **[A]** (D666).
- Dice quanto in alto vuole puntare, cioè l'**ambizione** dell'opera (passo 6) **[A]**.
- Scrive le **promesse**, cioè che cosa l'oggetto deve saper fare. Ogni promessa è un problema da risolvere. Si
  promette solo ciò che va **oltre il preset**: sono le promesse a delineare l'oggetto **[A]** (D665), oltre al preset, agli influssi
  e ai doni. Che cosa ne racconta chi lo vende è un affare di vendita, non del crafting **[A]**.
- Per ogni promessa propone l'abilità e la statistica, e il Master le conferma: le decide il senso della promessa, non la
  statistica più alta di chi lavora **[A]** (D664). Problemi diversi chiedono competenze diverse **[A]**: battere usa Forza,
  incastonare Destrezza, calcolare Intelligenza **[I]**.
- La **difficoltà sta dentro la promessa** **[I]**: «affilatura che regge sull'acciaio» è più dura di «lama affilata» perché fa di più. Chi
  promette cose facili ottiene un oggetto che fa cose facili.
- Le promesse sono libere, non un elenco, così non escono sempre le solite spade **[A]**.
  Si scrivono come si parla in bottega: «lama più leggera», «bilanciamento migliore», «robusta» **[A]** (D685). Il Master le traduce in
  abilità dell'oggetto con i pezzi che esistono già (D119).

### Passo 3. L'approvazione del Master

- È una richiesta, come per un incantesimo improvvisato (D13, D543) **[A]**. Non blocca il gioco.
- Il programma propone la **difficoltà** dall'ambizione e dalla fascia di chi userà l'oggetto **[A]**: più l'oggetto rende
  oltre quella fascia, più è duro. Tecniche, materiali e processi migliori scontano solo quel sovrappiù: la
  base la affronta la maestria **[A]** (D659; ALGORITMI, A21). Il Master la corregge per ogni promessa **[I]** e dice quali abilità sono
  ammesse **[A]** (D664).
- Se manca qualcosa può aggiungerlo, fare una domanda, o tenerlo per dopo: la porta che un giorno non chiude più **[A]**.
- Non serve un LLM: il programma confronta scelte e dati, non legge il racconto **[I]**.

### Passo 4. Lavorare

- Ogni passaggio costa tempo **[A]**, di più se l'opera è più rara **[A]** (D668; ALGORITMI, A26), e il programma ne tira più d'uno con un gesto solo **[A]**.
- **Chi crea mette degli stop dove vuole [A]**, sulle fasi che per lui sono critiche, come i punti di arresto quando si
  cerca un errore in un programma. Il lavoro corre fino allo stop, poi decide lui. L'avviso sotto zero ferma sempre, anche
  senza stop.
- Un passaggio riuscito dà 1, 2 o 3 punti alla promessa; uno mancato ne **toglie** **[A]** altrettanti **[I]**.
- Il tiro contiene una parte di caso che va da −x a +x e che la maestria riduce, fino a farne solo un bonus **[A]**. Il
  principiante può avere fortuna; il maestro non ne ha bisogno.
- **Le abilità hanno una compatibilità fra loro [A]**: gemelle 80%, compatibili 60%, diverse 30%. Si
  trasferisce solo il modificatore del tiro, e solo fino al grado X: un fabbro XXX tira come un orafo VI, ma non ne ha la
  potenza né la mano ferma (ALGORITMI, A18). Senza un legame scritto non passa niente **[A]** (D664).
- Conta l'abilità principale, con piccoli bonus dalle ausiliarie; la formula può essere cambiata da altre fonti
  (talenti, status, luoghi) **[A]**. Un'ausiliaria vale da subito, a qualunque grado, ma solo dove c'entra
  **[A]**; se c'entra lo dice chi approva **[A]**. Tutte insieme non pesano mai quanto la principale **[A]** (D664): altrimenti un maestro XXX di Forgia batterebbe un orafo al suo primo anello.
- **Prima di perdere il pezzo ci sono degli avvisi [A]**, per ciò che nasce da zero come per ciò che si rielabora. Il
  primo avviso è scendere sotto zero: il lavoro si ferma e chi crea sceglie se chiudere lì o insistere. A
  −3 il pezzo è perso con i suoi materiali, e gli altri restano **[A]** (D669). Il tentativo dopo è un po' più facile, fino a un
  tetto **[A]** (D670; ALGORITMI, A27).
- **Chi scende sotto zero tira il difetto, e la possibilità di base è 100% [A]**, anche se poi risale e riesce. Il tiro si
  fa **a fine lavoro [A]**, a parte: i punti dicono se la promessa è mantenuta, il tiro dice se c'è
  il difetto, e poi quale. **Ogni promessa andata male tira il suo [A]** (D663): un oggetto può uscire con più difetti.
- **Il Master prende i difetti da una lista che esiste già, e ne può creare di nuovi [A].** Sono passive del catalogo con
  un'etichetta «difetto» **[I]**. L'avviso dice che si rischia un difetto, non quale: lo si legge sull'oggetto finito **[A]** (D663).
- **Un difetto abbassa di un gradino la qualità e la rarità dell'oggetto [A]** (D687): capolavoro → eccelso → buono → base →
  povero → scadente. Sotto scadente **si rompe [A]**: il pezzo se si crea, l'oggetto se si rielabora.
- **Quel 100% si ritocca con passive e attive del catalogo [A]**, con i modificatori di sempre (`imposta`, `somma`,
  `aumenta`, D17), fra 0 e 100 **[I]**: un talento lo abbassa a 60, un altro lo imposta a 0, una maledizione tiene il
  difetto anche a chi avrebbe un talento. I numeri della tabella valgono a 100%.

Le percentuali qui sotto sono calcolate prima di D687, quando sotto i 3 punti la promessa non c'era.

| Chi lavora, per una promessa di base | Riuscita pulita | Se scende sotto zero e insiste: riuscita con difetto | Perso |
|---|---|---|---|
| Grado I, difficoltà 50 | 44% | 28% | 28% |
| Grado IV, 90 | 41% | 31% | 28% |
| Grado V, 90 | 72% | 25% | 2% |
| Grado VI, 110 | 35% | 33% | 32% |

- **Il critico negativo non avvisa [A]**: il pezzo è perso subito, qualunque sia il punteggio. È un passaggio mancato di
  40 o più **[I]**: capita solo su lavori molto sopra le proprie capacità, e la maestria lo fa sparire.

| Grado e difficoltà | Critico prima di ogni avviso | Se insiste, riesce |
|---|---|---|
| I, 50 | mai | 72% |
| I, 70 | 24% | 8% |
| IV, 90 | mai | 72% |
| IV, 110 | 12% | 1% |
| VI, 110 | mai | 68% |

- **L'ultima parola è del Master [A]** (D664): alla fine dà l'ok alla riuscita di ogni promessa o ne ritocca i numeri. Il
  programma tira e propone.
- Pezzo perso vuol dire materiali di quel pezzo persi, o l'oggetto rotto se si stava rielaborando. **Un'idea approvata resta
  approvata [A]**: si riprova, o si rifà a mano, senza chiedere di nuovo.

### Passo 5. Stancarsi

- La Vitalità dice quanti passaggi si reggono in un giorno; l'artigiano combatte la stanchezza oltre al tempo **[A]**.
- **Una buona bottega fa fare più passaggi al giorno [A]** (D659): il lavoro non diventa più facile, finisce prima.
- Oltre il limite si può insistere, con un malus che si somma; un talento o una statistica, come una futura Forza di
  volontà, lo riducono **[A]** (ALGORITMI, A13). La stanchezza è uno status che il riposo toglie
  (D56) **[I]**.

### Passo 6. L'oggetto finito

> **Potenza di una promessa = maestria × statistica × materiale × qualità**

- **Ogni promessa ha la sua potenza [A].** Il taglio decide il danno, la tenuta decide la durata. La più debole è il
  punto in cui l'oggetto cede, non il limite di tutto il resto.
- **Un materiale ha due qualità distinte [A]** (D659): quanto è **potente**, che entra qui, e quanto è **lavorabile**, che aiuta a
  far stare l'oggetto in una fascia bassa (A21). L'osso di drago può essere potente e ostinato, il mithril leggero e docile
  (esempi **[I]**): si sceglie secondo chi userà l'oggetto, non il più caro.
- Le statistiche contano senza tetto, anche oltre 1000: non dicono *se* ci riesci, ma *quanto lo fai meglio degli
  altri* **[A]**. Moltiplicarle per la maestria è **[I]**, sul modello dei miracoli (D67).
- La **qualità** di una promessa viene dai suoi punti. **Un capolavoro è il risultato migliore che quel progetto poteva
  dare [A]**, non la cosa migliore del mondo: anche un chiodo può esserlo. L'oggetto intero porta il nome della qualità
  più bassa fra le sue promesse **[A]** (D665).
- **La rarità ha un calcolo di base: un braccio di ferro fra pregi e difetti [A].** I pregi sono ciò che l'oggetto dà:
  danno, punti, abilità passive e attive concesse. La formula **[I]**:

> **Forza dell'oggetto = somma delle potenze dei pregi. Poi ogni difetto toglie un gradino di rarità (D687).**

| Forza | 10 | 50 | 250 | 1.250 | 6.250 | 31.250 | 156.250 | 781.250 |
|---|---|---|---|---|---|---|---|---|
| Da qui è | Comune | Non comune | Raro | Epico | Unico | Leggendario | Mitico | Divino |

- Le soglie sono le stesse del valore in corone (D521). Cinque pregi uguali valgono un gradino di rarità in più **[I]**.
- La potenza si può leggere **al contrario**, da ciò che l'oggetto fa: danno 310 vale 11.300, +40% al primo colpo vale
  6.250. Così il conto funziona anche su un oggetto
  scritto a mano **[I]**.
- Un'abilità senza numeri (per esempio «nessun requisito») non ha una potenza che si calcola: chi approva dice a quale
  rarità vale, e il conto usa quella **[I]**.
- **Il bottino ha un calcolo a sé [A]**: pesca oggetti già scritti e non li modifica (D662; ALGORITMI, A24). In comune con ciò che si crea ha le **fasce della forbice** fra
  efficienza e requisiti: quanto l'oggetto rende come arma, armatura, oggetto o pozione, contro quanto chiede per usarlo
  **[A]** (ALGORITMI, A19 e A20). Su ciò che si crea la forbice non è un controllo: il freno è trovare chi sa fare
  l'oggetto **[A]**.
- **Ogni oggetto ha una sola fascia della forbice, uguale per tutti [A]** (D657). Accanto si mostra, come informazione, da
  che livello lo usa ogni profilo di classe: così si vede che un'arma ottima che chiede Intelligenza non serve al guerriero.
- I requisiti non entrano nel conto della rarità: chiedere poco è un obiettivo, non un pregio **[A]** (D658).
- Il Master conferma o corregge (D10: il sistema calcola e mostra, il Master giudica) **[I]**.
- Il danno segue la potenza della promessa che ferisce, così gli oggetti scalano **[A]** nel principio, **[I]** nella
  formula.
- **Ogni opera ha un limite alla potenza che può accogliere [A]**: un chiodo poco, una spada di più. Il limite è
  dell'oggetto, non dell'artigiano, che continua a crescere senza fine.
- **Il limite vale per l'opera intera, e le promesse se lo dividono [A]** (D667): se le potenze sommate lo superano, chi
  crea dice a quali togliere. Una promessa sola prende tutto il posto, tre se lo spartiscono; per averne tre piene si alza
  l'ambizione. Così tante promesse facili non fanno un oggetto più raro di quello a cui si puntava (ALGORITMI, A3).
- Il limite non è fisso per tipo: lo sceglie chi progetta, con l'**ambizione** dell'opera, e più è alto più le promesse
  sono difficili **[A]**. Altrimenti «una spada» si fermerebbe per tutti allo stesso punto, e una leggendaria non
  nascerebbe mai. Il Master lo conferma quando approva **[I]**.
- **A mano non c'è altro limite che quello di una progettazione sbagliata [A]**: l'ambizione la sceglie chi progetta, e può
  sceglierla alta quanto vuole.
- Il dono di un talento si aggiunge dopo il limite **[A]**. Un talento che alza la rarità di un gradino netto è roba da
  **Unico in su [A]**.
- **Un oggetto ha requisiti e statistiche sue, come nei giochi classici [A].** I requisiti dicono di che cosa c'è bisogno
  per **equipaggiarlo**: chi non li ha non lo equipaggia, chi li ha lo usa intero. Oggi il programma li mostra e non
  vieta nulla (D10, D30): qui cambia.
- **Requisiti e potere sono legati solo debolmente [A]**: di solito chi chiede di più può dare di più, ma nessuna formula
  ricava l'uno dall'altro. Il legame può anche non esserci: un'arma potente può non chiedere nulla. Superare il requisito non migliora l'oggetto: uno stuzzicadenti resta uno stuzzicadenti,
  qualunque sia la statistica di chi lo impugna.
- Fra i requisiti c'è anche il **livello**: il programma ha già il campo, facoltativo come gli altri. Serve a una cosa che
  le statistiche non fanno: gli oggetti indossati alzano le statistiche ma non il livello, quindi ferma chi si arrampica da
  un pezzo al successivo (§8) **[I]**.
- Il programma può suggerire un requisito dalla rarità, da ignorare liberamente **[I]**.
- **Le discrepanze sono gioco, non errori da correggere [A].** Il requisito è un dato dell'oggetto, e cambia in molti modi:
  - **rielaborare**: un fabbro prende una spada e ne abbassa i requisiti, rischiando di romperla;
  - **commissionare su misura**: chi ha abbastanza Forza si fa fare l'arma per sé;
  - **cambiare statistica**: chi non ha Forza ma ha un buon Vis si fa fare un'arma che si solleva con l'Intelligenza;
  - **il Master** abbassa i requisiti di un oggetto, oppure ne rende esente un personaggio, per un oggetto o per tutti;
  - **l'arma stessa** può avere una passiva che toglie i suoi requisiti.
- **Il programma propone anche i numeri degli effetti [A]**, dalla potenza della promessa che li porta. Ogni tipo di
  effetto ha un passo, e il numero è *passo × gradino*: il gradino è 1 a potenza 10 e sale di 1 ogni volta che la potenza
  si moltiplica per 5, anche a metà strada e senza fine **[I]**. Un effetto senza passo lo scrive il Master, che corregge
  anche gli altri **[I]**.
- **I bonus alle statistiche sono in punti, non in percentuale [A].** I punti seguono la stessa curva del danno: per
  raddoppiarli serve una potenza 5 volte più alta **[I]**.
- **Non tutto è una promessa.** Un talento può agire su ciò che si crea, per esempio alzandone la rarità **[A]**. È un
  **dono**: nessuno lo ha dovuto tirare (vedi §5). Che possa aggiungere anche una proprietà, o che il dono venga da un
  materiale, è **[I]**.
- Un talento concede e non agisce (D113): il dono è quindi un'abilità passiva concessa dal talento, che vale mentre si
  crea **[I]**. Così la può concedere anche una classe o un titolo, senza regole a parte (D112, D121).
- Una promessa rimasta aperta è un vantaggio che manca, non un difetto: il difetto viene
  dall'essere scesi sotto zero (passo 4). «La lama si scheggia, perché?» ha una risposta, e risolverlo è un nuovo lavoro, anche di un altro artigiano **[I]**, a partire dall'idea dell'autore di ragionare per problemi e soluzioni.

- **Un oggetto può nascere anche con qualcosa che nessuno ha promesso, mai a caso: per un influsso [A].** L'influsso è
  qualcosa che è fluito nel lavoro senza che l'artigiano se ne accorgesse: la magia usata più di una volta per superare un
  ostacolo, il giorno, una statistica. Dà una possibilità minima, circa 0,1%, che l'oggetto ne prenda la natura
  (ALGORITMI, A14).
- Il programma non interpreta le frasi: **conta fatti [I]**. Un passaggio ricorda l'abilità usata, e l'etichetta
  dell'abilità dice se è magica; il calendario dice il giorno; lo stato dell'artigiano dice il resto. Quando il giocatore
  lo dice solo a parole, lo segna il Master.
- Un influsso è una voce del catalogo **[I]**: la condizione che lo fa nascere, quante volte serve, la possibilità, che
  cosa lascia nell'oggetto. È fatto con i pezzi di sempre (D119), e passive e attive ne ritoccano la possibilità. Ciò che
  lascia è un pregio, e conta nella rarità.
- **Che cosa ne vede il giocatore [A]:** un aumento di statistica finisce nel mucchio, sommato agli altri numeri, e nessuno
  lo segnala; un'abilità in più si legge nella descrizione dell'oggetto, ma non da dove viene. L'origine la vede il
  Master (D354) **[I]**.
- **Fatto con una certa maestria, un oggetto può essere evolutivo [A]** (§12).

### Passo 7. Dopo

- **Un oggetto finito si può rielaborare [A]**, per esempio per abbassarne i requisiti, con il rischio di romperlo. È un
  lavoro come gli altri, che parte dall'oggetto invece che dai materiali: la promessa è ciò che deve cambiare **[I]**.
- **Quanto si perde dipende da quanto va male [A].** Un risultato davvero pessimo rompe l'oggetto per sempre; altrimenti si
  danneggia, e prende una passiva che lo indebolisce: un **difetto**, che dipende dalla promessa fatta. Con i punti
  del passo 4 **[I]**:

| Punti della promessa | Che cosa succede |
|---|---|
| 3 o più | riuscita |
| da 0 a 2 | non è cambiato nulla: si può continuare o lasciar perdere |
| −1 o −2 | a fine lavoro si tirerà il difetto (di base 100%); se ci si ferma la promessa manca, se si insiste si può ancora mantenere |
| −3, o un critico negativo | rotto per sempre |

- Il lavoro si ferma da solo appena scende sotto zero, e chi lavora sceglie: **fermarsi col difetto, o rischiare l'oggetto per
  mantenere almeno la promessa** **[A]**. A difficoltà 90 il grado IV che insiste riesce nel 72% dei casi (nel 31% con un difetto)
  e perde l'oggetto nel 28%; se si ferma riesce nel 41% e lo danneggia nel 59%.
- Il difetto lo propone chi approva, insieme alla promessa: «lama più leggera» può lasciare l'arma sbilanciata (meno
  precisione), «filo più sottile» può lasciarla fragile **[I]**. Toglierlo è un altro lavoro, e l'oggetto
  risale di un gradino **[A]**, fino alla qualità che aveva prima del difetto **[A]** (D665).
- **Lavorare fa crescere il mestiere come una routine [A]**: il programma conta i lavori e propone il progresso, il Master
  lo accetta in blocco (D66, D381). Vale quindi anche il rendimento decrescente delle routine, contato sulla fonte: qui
  la fonte è la ricetta o il tipo di opera **[A]** (D666). Mille chiodi insegnano sempre meno; cambiare opera lo ripristina.
- **La ricetta insegna quanto un solo passaggio; a mano insegna ogni passaggio [A]** (ALGORITMI, A17).
- **Un oggetto può portare scritto «si dona, non si vende» [A]**: il vincolo di cessione, un pezzo nuovo. Blocca la vendita
  e il baratto, lascia passare il dono; lo mette il Master o l'opera **[A]** (D666).
- **Chi mantiene una promessa ha la ricetta di quel pezzo [A]** (D670), e lo rimette in altre opere senza tirare. Un pezzo pronto
  vale fino all'ambizione a cui è stato risolto **[I]**, da confermare (ALGORITMI, A28). Un'opera tutta di pezzi pronti si fa
  col bottone **[I]**.
- **Una ricetta si migliora per versioni [A]** (D671): una voce sale e una scende, fra tempo, materiali, grado richiesto,
  requisiti e qualità (ALGORITMI, A29). La qualità del bottone sale solo fin dove si è già arrivati a mano **[A]**.
- **Farne una ricetta per altri è una richiesta [A]** (D644): serve a chi vuole insegnare, a chi ha una bottega, a chi vuole
  aprire una fabbrica. Doni, influssi ed effetti nati dalla storia di quell'oggetto non passano nella ricetta **[A]** (D666).
- Il costo dell'oggetto è quello dei materiali più il lavoro pagato ad altri **[A]** (D656). I casi particolari (più
  cose che escono, un lavoro fallito) sono nello [studio](STUDIO_CRAFTING.md) §4 **[I]**.
- Il programma mostra il guadagno per giorno di lavoro: otto mesi su una spada devono ripagarsi **[A]** nella domanda,
  **[I]** nel modo.

### Prima e dopo: materiali e usura

Deciso in D660, a patto che siano **regole e non grammatica [A]**: contenuti che il Master cambia. I numeri sono in A22 e A23.

| Regola | Con quali pezzi si scrive | Che cosa manca |
|---|---|---|
| Raccogliere | un lavoro senza materiali in entrata; che cosa si trova lo dice ciò che il luogo «produce» (D299) | niente oltre al lavoro (§10) |
| Il materiale speciale | il bottino di una creatura (D553), un luogo, uno scambio | niente: è contenuto |
| Smontare | un lavoro in cui entra l'oggetto ed escono materiali e preset | niente oltre al lavoro; quanta parte torna è una regola |
| Consumarsi a ogni scontro | gli status «In uso» e «Usura» (sotto) | che un oggetto possa avere addosso uno status |
| Riparare prima di zero | una ricetta che toglie «Usura»: riesce sempre (D644) | la stessa cosa |
| A zero non si usa | un requisito dell'oggetto (D649): «non ha lo status Rotta» | i requisiti che vietano (§10), capaci di leggere questa condizione |

**Il giro dell'usura [A]** (D661), tutto contenuto del Master:

1. quando la spada colpisce, o l'armatura è colpita, prende **«In uso»**: dieci minuti, un accumulo al massimo;
2. ogni altro colpo lo rinnova e non lo somma;
3. passato quel tempo scade, e alla scadenza applica **4 «Usura»**, senza fine;
4. quando «Usura» arriva alla durabilità dell'oggetto diventa **«Rotta»**.

Provato nel motore di oggi, in memoria e su un personaggio al posto della spada (24/12): con durabilità 60 si rompe al 15º
scontro, con uno o con dieci colpi; con 960 al 240º. Che cosa ha insegnato la prova:

- due scontri senza tempo in mezzo contano come uno;
- «Usura» deve dichiarare un massimo di accumuli alto: senza, il motore si ferma a 99 e un oggetto oltre quella durabilità non si
  rompe mai;
- ciò che nasce da una soglia dura un turno (regola `soglia_stack_turni`). «Rotta» resta se alla scadenza applica sé stessa,
  senza fine: si può già scrivere (D119, D131).

**Da costruire:** lo status sulla copia dell'oggetto, l'effetto che ha per bersaglio l'oggetto che lo porta, e la soglia letta
dalla durabilità della copia.

## 3. Che cosa regge tutto

- **Una regola sola per ogni mestiere [A].** «Craft» è l'azione padre, Forgiare e Cucinare i figli **[A]**; i figli sono
  voci del catalogo, non codice **[I]**. La parentela è solo delle azioni: Forgia e Oreficeria restano abilità separate e si
  aiutano da subito, senza aspettare il grado X (il limite di D65 vale per i rami di uno stesso albero) **[A]**.
- **Le classi di produzione hanno un gioco loro [A]**: ricette, invenzioni, materiali da cercare. Non sono classi
  ausiliarie.
- **Articolato, non pesante [A]**: chi vuole preme un bottone, chi vuole entra nell'expertise sommersa.
- **Il programma non recita il passo dopo passo [A]**: tira e fa i conti, il racconto resta al tavolo.

## 4. Un esempio intero

Kelvin ha Forgia V, Ignis III, Forza 100, Destrezza 80, Vitalità 20 (6 passaggi al giorno). Il capitano vuole una spada
con la **lama affilata** (difficoltà 60, con Forza) e la **tempra robusta** (difficoltà 90, con Destrezza; qui Ignis c'entra).
Kelvin punta a eccelso: 9 punti per promessa.

| Giorno | Promessa | Passaggi | Punti |
|---|---|---|---|
| 1 | Lama affilata | 118, 94, 126, 101 | 3, 5, 8, **11** |
| 1 | Tempra robusta | 126, 129 | 2, 4 |
| 2 | Tempra robusta | 124, 117 | 6, 8 |
| 2 | Tempra robusta | 87: colpo sbagliato | 7 |
| 2 | Tempra robusta | 113 | **9** |

- **Qualità:** 11 e 9 punti, quindi tutte e due eccellenti (×1,25). Il materiale è comune (×1).
- **Taglio:** 5 × 100 × 1,25 = **625**, cioè danno circa 89.
- **Tenuta:** 5,6 × 80 × 1,25 = **560**: decide la durata, e non abbassa il taglio.
- **Risultato:** proposta «Raro». Il Master conferma.

È una partita simulata scelta perché contenesse un errore. In 8.000 partite servono di solito 11 passaggi. I giorni
della tabella sono di prima di D668: ora un passaggio su un'opera Rara vale 4, e la stessa spada chiede circa una settimana.

## 5. La prova con un oggetto vero: «La Promessa di Thanatos»

Una lancia a due mani nata al tavolo: Epica, portata a Unica dal talento «Artigiano dei Ricordi», masterwork, attacco
310, durabilità 890, quattro proprietà. Il Master racconta; qui si guarda che cosa può proporre il programma.

**I numeri tornano.** Un artigiano con maestria VI e statistica 250 che fa un capolavoro in materiale comune:
6 × 250 × 1,5 = 2.250, cioè **Epico**, danno circa 155. Un gradino di rarità vale ×5: 11.250, **Unico**, danno circa
**309**. La scheda dice 310, e un'arma Unica nel gioco va da 250 a 500. L'artigiano è inventato per la prova: quello vero
non è scritto sulla scheda.

| Sulla scheda | Oggi | Come |
|---|---|---|
| Nome, descrizione, tipo, due mani, peso, rarità | **c'è** | campi dell'oggetto; una lancia unica può essere una voce sua del catalogo |
| Attacco 310 | **c'è**, a mano | danno base scritto (D456); manca chi lo calcola |
| Durabilità 890 | **a metà** | il numero c'è, ma niente la fa scendere (D167) |
| Qualità masterwork | **manca** | non c'è dove scriverla |
| Sigillo di Thanatos: Danno Vero sotto il 15% | **c'è**, provato | danno «puro», che ignora difesa e resistenze, con la condizione «vita sotto %» |
| Eco di Eros: primo attacco +40% | **c'è**, provato, ma scomodo | servono due status d'appoggio. La via naturale, «un uso per scontro» su una passiva che scatta quando colpisci, oggi **non viene rispettata**: scatta a ogni colpo |
| Eco Narrativa: +15 su perdita, amore, addio | **a metà** | l'oggetto si allega al tiro con il suo bonus (D499), ma lo sceglie il giocatore: il tiro non sa di che cosa si parla |
| Memoria Intatta: si dona, non si vende | **manca** | nessun oggetto può rifiutare una vendita |
| Epico → Unico per un talento | **manca** | un talento non può agire su ciò che si crea |

**Che cosa ha insegnato al flusso.**

1. Eros e Thanatos sono promesse. L'Eco Narrativa è un **dono** del talento, e la Memoria Intatta una conseguenza della
   storia: nessuno le ha tirate. Per questo il passo 6 ora distingue promesse e doni.
2. **La potenza deve dire anche quanto vale un effetto.** I passi di A9 ([ALGORITMI](ALGORITMI.md)) sono tarati su questa lancia: a potenza 11.250
   (gradino 5,4) il programma proporrebbe +43% al primo colpo, soglia 16% e +16 alle prove. La scheda dice 40, 15 e 15.
   È una taratura su un caso solo, non una conferma: serve provarla su altri oggetti nati al tavolo.
3. **La rarità torna.** Danno 310 (11.300) più tre effetti da 6.250 fanno circa 30.000: **Unico**, come dice la scheda, e
   appena sotto il Leggendario. Con un difetto sul danno scende a 24.400, sempre Unico. Se avesse solo il danno, un difetto
   la porterebbe da Unico a Epico. Durabilità e Memoria Intatta non sono contate.
4. Una promessa poetica non dice da sola con che cosa si risolve: quale abilità serva per «come una prima parola
   d'amore» lo decide il Master quando approva.

## 6. Numeri di partenza

Formule e numeri stanno in [ALGORITMI.md](ALGORITMI.md), che ne è la fonte: A1–A6, A13, A18, A21 e A26 per il lavoro, A22 e A23 per usura e materiali, A7–A12, A14–A16 per
l'oggetto, A17 per la crescita, A19 e A20 per i requisiti, A25 per lo scomporre.
Sono tutti provvisori e modificabili dal Master (D26). Gli esempi numerici di questo documento valgono con quei numeri.

## 7. Dove il flusso non regge ancora

Trovati montando i pezzi insieme, che finora erano stati provati separatamente.

1. **Il chiodo «Unico»: risolto** dal limite dell'opera. Il bottone dà l'oggetto com'è scritto nella ricetta.
2. **Il maestro troppo veloce: risolto in parte** dall'ambizione. Con le difficoltà di A3 il grado V riesce quasi sempre
   in un'opera Rara (98%) e di rado in una Epica (12%); il X arriva all'Unica, il XX alla Mitica. La Leggendaria sta in
   mezzo, e fra X e XX non c'è nessun grado (D100): vedi §8, tensione 1.
   Il confine era netto: un gradino sotto si riesce sempre, uno sopra mai o quasi. Ora i tentativi persi lo ammorbidiscono
   (A27): il grado IV arriva a un Epico in media in 7,6 tentativi.
3. **Otto mesi su una spada: risolto** dalla durata dei passaggi (D668). Un'Unica con tre promesse chiede circa un mese e mezzo; un
   capolavoro Mitico con tre promesse, circa sette mesi (A26).
4. **Scegliere l'abilità migliore è ovvio.** Le scelte vere sono che cosa promettere, quanto lavorare, se insistere da
   stanchi e a chi chiedere aiuto.
5. **La potenza non è il prezzo.** Se lo diventasse, chi ha solo una statistica enorme si arricchirebbe subito.
6. **La fascia della difficoltà è stretta**, ed è la causa del confine netto. A 90, per mettere insieme 3 punti, il grado III riesce nel 22% dei casi, il IV
   nel 72%, il V nel 97%.
7. **Negli effetti la qualità si sente poco.** Fra la stessa lancia base e capolavoro il primo colpo passa da +41% a +43%.
   Il danno invece sale del 19%.
8. **Le percentuali non hanno fine.** Una soglia di vita non può superare 100%, e un bonus che si applica a un danno già
   cresciuto cresce due volte. I passi vanno provati sulle opere più grandi.
9. **Il tempo del Master.** Difficoltà, abilità e traduzione per ogni pezzo nuovo: va cronometrato. I pezzi già risolti non
   chiedono nulla (D669).
10. **Materiali e usura: decisi** (D660). I numeri non sono provati al tavolo.

## 8. A lungo termine: le tensioni con ciò che esiste

Controllo del 23/12 su codice, seme e decisioni, con una simulazione. Ogni tensione è una contraddizione TRIZ: due cose
giuste che si escludono. Si cerca di avere tutte e due, usando prima ciò che il programma ha già. Le soluzioni sono **[I]**.

| # | Da una parte | Dall'altra | Che cosa succede oggi | Soluzione | Principio TRIZ |
|---|---|---|---|---|---|
| 1 | La Leggendaria deve stare oltre il X | dopo X si passa a XX (D100) | il X da solo non ci arriva mai | la raggiunge chi è a X con altri mestieri a X: 68% con uno, 100% con tre. Oppure un XX | unire: lo specialista e l'eclettico ci arrivano per strade diverse |
| 2 | L'opera deve premiare chi la fa | chi la riceve non deve saltare 200 livelli | a livello 50 un artigiano dedicato (statistica 560, grado X) fa un'arma **Unica, danno 252**; quella tipica del suo livello è da 30–60 | **decisa dall'autore**: i requisiti per equipaggiare. Con il suggerimento di 1.000, a livello 50 l'Unica non la impugna ancora nessuno. Farne una **per** un livello 50 passa da difficoltà 130 a 176, fuori portata del grado X (A21) | separare per condizione |
| 3 | Le statistiche crescono senza fine | l'artigiano può indossare ciò che crea e ricominciare | se i punti crescono quanto la potenza esplode: 2.100, 6.510, 15.771… | punti sulla curva del danno: ogni giro aggiunge meno del precedente e si ferma. Statistica 1.000, grado X, 14 capolavori tutti sulla stessa statistica: +816, +1.056, +1.114, poi fermo a +1.131 | freno già dentro la formula |
| 4 | Un'opera eccelsa deve rendere | il mercato non deve essere una zecca | **non è un problema**: chi compra deve avere le monete, e senza lo scambio non avviene (`backend/app/valute.py:240`). Un'Unica vale 6.250 corone, cioè tutto il giro d'armi di 312 giorni in un luogo di riferimento | nessuna regola nuova (autore: chi la compra senza fallire?). Chi può pagarla è raro, e va trovato | usare una risorsa presente: la borsa |
| 5 | Ogni opera è diversa | il catalogo non deve riempirsi di copie | la qualità non ha posto, e una voce per ogni opera lo gonfia | l'opera è un oggetto nuovo, fuori dall'elenco del Master; le copie uguali indicano la stessa riga (D682) | separare l'insieme dalla parte |
| 6 | Lavorare a mano deve far crescere | l'uso non fa crescere (D66) | niente expertise | **c'è già**: le routine contano gli usi e il Master accetta il progresso in blocco (D381, D541) | usare una risorsa presente |
| 7 | Un'opera può durare mesi | il gioco non deve fermarsi | l'artigiano resta indietro sul calendario | un lavoro lungo o ripetuto è una **routine**: approvata una volta, va avanti da sola. È anche il bottone | azione preparata prima |
| 8 | Le regole cambieranno (D26) | gli oggetti già fatti no | se si ricalcola, una spada venduta cambia da sola | i numeri si scrivono sulla copia quando l'opera finisce, e restano (D263) | copia al posto dell'originale |

**La prova delle curve (23/12).** Due prove indipendenti, dal lato di chi crea (statistiche da 10 a 100.000) e di chi usa
(livelli da 1 a oltre 600), poi il giudizio di un esperto di crafting e MMO. I numeri qui sotto sono stati rifatti a parte.

| Curva | Voto | Esito |
|---|---|---|
| Danno | 9 | resta |
| Potenza | 8 | resta |
| Punti | 7 | restano; il giro dell'artigiano si ferma in tutti i 18.450 casi provati |
| Limite e difficoltà | 7 | restano; corretto il bordo, che cadeva sulla rarità dopo |
| Effetti in percentuale | 5 | restano: chi non equipaggia l'oggetto non li ha |
| Requisito usato in proporzione | 3 | **tolto dall'autore (24/12)**: requisiti classici |

Con i requisiti classici i tre difetti trovati spariscono da soli: un oggetto più raro non rende meno (o si equipaggia o
no), chi ha Forza 11 non equipaggia un Unico, e un livello 1 non ha gli effetti di un Divino.

Che cosa resta debole:

- **La scala.** I punti di un pezzo aiutano a equipaggiare il successivo (D177 esclude solo i punti del pezzo stesso). Con
  15 pezzi tutti sulla stessa statistica e chi li regala, da 160 si arriva ai Rari, ma da 560 si sale fino ai Divini. Con 5 pezzi no: da 560 ci si ferma agli Epici, da 1.000 agli Unici. Se
  capita, si contano solo le statistiche senza oggetti (cambierebbe D177), oppure si mette un requisito di livello.
- **Il limite dell'opera ferma anche la statistica**: un grado X con materiale raro non migliora più il suo capolavoro
  Unico oltre 694. Da lì la statistica fa risparmiare materiali e passaggi; per salire serve più mestiere.
- Armature, magie e abilità di classe non sono provate.

**Da tenere d'occhio, senza una regola nuova.**

- **Quanti soldi hanno i PNG.** I preset non danno monete: la borsa la scrive il Master, ed è lei il vero limite del
  mercato. Una vendita «al mondo», cioè a nessuno, quel limite non ce l'ha.
- **I fabbri PNG sono troppo bravi.** Il preset «Fabbro» dà Forgia da VI a IX: con la scala di A2 e A3 ogni fabbro di
  villaggio farebbe armi Epiche. È un dato: si abbassa la fascia, o si scrive a che ambizione lavora di solito.
- **Quattordici pezzi sulla stessa statistica la raddoppiano**, o la triplicano con materiali rari. È il caso peggiore, e
  l'opera che ne esce fa dal 39% al 64% di danno in più. I punti sono tarati sui titoli del regolamento (Comune +2, Raro
  +10: `statisfy/Sistema_Status_Sociale.txt`), che però sono uno per volta: se è troppo, si alza il divisore.
- **I bonus si sommano senza tetto** (REGOLE, modificatori). Gli slot sono 16: sedici «+43% al primo colpo» diversi
  fanno +688%. La stessa abilità da due oggetti conta una volta sola (D116), quindi gli effetti comuni devono essere
  **una** voce del catalogo e non una nuova per ogni opera.
- **La forza conta due volte**: nella potenza dell'arma e nel danno di chi la impugna (moltiplicatore 1 + Forza ÷ 100).
  Chi forgia per sé è molto più forte di chi forgia per altri.

## 9. Che cosa è caduto, e perché

| Idea | Perché è caduta |
|---|---|
| Tabella delle proprietà dei materiali da compilare prima | troppo lavoro per il Master (primo dibattito). Restano due sole qualità (D659), e un materiale senza valori è normale in tutte e due |
| Tre fasi uguali per tutto | i passaggi li decide chi progetta |
| Ogni passaggio più difficile del precedente | l'autore preferisce il caso che si riduce con la maestria |
| Un errore vale zero | bastava insistere per arrivare al capolavoro |
| Ausiliarie senza limite | il fabbro XXX batteva l'orafo di grado VI |
| Il Master scrive tutti i problemi | circa 24 campi per una casa (secondo dibattito) |
| Il giocatore scrive i problemi liberamente | si può vendere fumo; ora scrive promesse |
| La promessa più debole decide tutta la potenza | promettere di più peggiorava l'oggetto: conveniva una promessa sola |
| Statistiche nel tiro, con un tetto di ±20 | le statistiche devono scalare senza fine e dire chi è migliore |
| Bonus alle statistiche in percentuale | l'autore vuole punti; il giro infinito lo ferma la curva |
| Usare un oggetto in proporzione alla statistica («usi ciò che reggi») | legava potere e statistica: bastava salire di livello per rendere forte qualsiasi oggetto |
| La ricetta è per forza un'abilità | era un'assunzione di chi assiste: per l'autore è una richiesta già accettata |
| Le cause di un fallimento, i motivi di un miglioramento, il montaggio come pezzo | per l'autore si andava troppo in basso: servirebbe un modello che capisce. Il fondo è il pezzo (D669) |
| Un LLM che giudica i passaggi | non serve finché c'è un Master |

## 10. Che cosa serve al programma

Come salvarlo è proposto in [SPEC_CRAFTING_DATI.md](SPEC_CRAFTING_DATI.md) (26/12), da approvare: un'opera è un oggetto nuovo (D682).

- **C'è già:** le skill con i loro gradi, le richieste (D13), il tiro con soglia e margine (D499), il tempo e il riposo
  (D15, D56), la scala delle rarità con valore e danno (D456), il motore economico.
- **Si può già fare a mano:** un oggetto unico come la lancia del §5, creato dal Master come voce del catalogo.
- **Il preset di un progetto**: la conoscenza di un oggetto del catalogo, legata per id a chi la possiede, e lo scomporre
  che la dà.
- **La lista dei difetti** e **le compatibilità fra abilità** (ALGORITMI, A18).
- **Manca, in ordine:**
  1. **l'opera e i suoi pezzi**: il lavoro in corso, con abilità, promessa, passaggi, punti e tentativi persi di ogni pezzo; **la
     ricetta di un pezzo**, di chi l'ha risolto, e le sue **versioni**;
  2. **il calcolo della potenza**, che legge il grado di un'abilità, **i passi degli effetti**, e **la scheda proposta** già compilata, che il Master
     corregge e conferma;
  3. **la qualità** sull'oggetto;
  4. **il dono**: un talento che agisce su ciò che si crea, e che può anche cambiare le regole del lavoro, per esempio
     la possibilità del difetto: serve un bersaglio nuovo per i modificatori;
  5. **gli influssi**: il lavoro che ricorda i fatti (abilità usate, giorno, luogo) e le voci del catalogo che li leggono;
  6. **il vincolo di cessione**: si dona, non si vende;
  7. **la richiesta «fanne una ricetta per altri»**: un tipo nuovo nell'elenco chiuso delle richieste;
  8. l'uso per scontro rispettato dalle passive che scattano su un evento;
  9. i contenuti: oggi l'unica skill di mestiere è Forgia, e non ci sono né l'acciaio né il legno.
- **Per i requisiti:**
  - **c'è già**: sono facoltativi e valgono su qualunque statistica del catalogo, quindi anche Intelligenza al posto di
    Forza; un oggetto può concedere una passiva anche solo se posseduto (D164);
  - **c'è già il blocco**: chi non li raggiunge non equipaggia (D649, D682-T);
  - **manca un pezzo solo per ogni sconto ed esenzione**: un modificatore che ha per bersaglio i requisiti di un oggetto
    **[I]**. Portato da una passiva o da uno status del personaggio lo rende esente; portato da una passiva dell'arma ne
    toglie i requisiti. Per l'arma va detto che questa passiva conta, mentre oggi ciò che un oggetto dà non vale per i
    suoi requisiti (D177);
  - **c'è già il requisito di quella copia sola**: chi rielabora una spada ne fa un'opera, con i suoi requisiti e i suoi
    difetti (D682).
- **Il danno non ha ancora un effetto**: la durabilità è un numero che non fa scattare nulla. Le regole ci sono (D660, D661), il programma no.
- **Nome, rarità, qualità e difetti di un'opera** stanno in un oggetto nuovo (D682); mancano la qualità e il legame con la base. Se lo stesso pezzo
  servirà al bottino modificato, dopo l'MVP, non è deciso (D662).

## 11. Che cosa deve decidere l'autore

Ciò che ha detto è in D643–D678. Resta aperto:

1. **Come si misura la forbice** (D654; una proposta è in ALGORITMI, A20); è un'etichetta da leggere, non ferma il resto (D662). La fascia è una sola per oggetto,
   con le classi come informazione (D657); il livello di un requisito e quello a cui un oggetto rende sono in prova (A20).
2. **Fino a dove vale un pezzo pronto** (D670): proposto, fino all'ambizione a cui è stato risolto (A28).
3. **Come nasce un'abilità che non si ha** (D669): proposto, si tira come grado I e resta a chi porta a termine il pezzo.

Le ipotesi che erano regole del gioco l'autore le ha rilette il 24/12 (D663–D666). Tolti i punti 2 e 3, gli **[I]** rimasti sono numeri, che stanno in
[ALGORITMI.md](ALGORITMI.md) e cambia il Master (D26), o modi di costruire.

Già risposto dall'autore il 23 e 24/12: un oggetto può avere anche ciò che nessuno ha promesso, se viene da un influsso, di cui
vede l'effetto ma non l'origine; si può insistere da stanchi, con un malus che talenti e statistiche riducono;
lavorare fa crescere il mestiere come una routine, a mano molto più che col bottone; farne una ricetta per altri è una richiesta a parte;
una ricetta può avere un requisito, che sale con il valore, e chi non ha la
classe la può usare se non è richiesta; un oggetto può portare scritto «si dona, non si vende»;
due mestieri si aiutano da subito, se è pertinente; un talento può agire su ciò che si crea; il programma propone anche i numeri degli
effetti; ogni opera ha un limite alla potenza che accoglie, e lo
sceglie chi progetta con l'ambizione, che alza la difficoltà; un oggetto ha requisiti per
equipaggiarlo e statistiche sue, legati solo debolmente o per nulla; i requisiti si rielaborano, si tolgono e hanno esenzioni;
la rarità ha un calcolo di base, un braccio di ferro fra pregi e difetti; le formule si prendono per ora così come sono in
[ALGORITMI.md](ALGORITMI.md), e la matematica si rivedrà;
un lavoro andato male danneggia o perde l'oggetto secondo quanto va male, creato o rielaborato che sia: prima ci sono degli
avvisi e chi lavora sceglie se fermarsi o rischiare, ma un critico negativo non lascia scelta; chi scende sotto zero
tira a fine lavoro un difetto, con una possibilità che di base è 100% e che passive e attive ritoccano; il difetto abbassa la
qualità di un gradino, fino a scadente, e un altro lavoro lo può togliere; i bonus alle statistiche sono in punti; il pezzo troppo caro non chiede una regola: lo ferma la borsa di chi compra.

**Prima del codice**, una prova su carta di una sera, con persone vere: dieci chiodi col bottone, un pezzo di spada da scoprire, uno
stufato con le stesse regole, uno scudo che riusa il pezzo scoperto, una versione migliore, un'invenzione. Se lo stufato chiede regole sue,
se un lavoro supera i cinque minuti, o se il riuso non fa risparmiare tempo a tutti, il flusso va rivisto.
La scheda da stampare è [A016](../artefatti/A016_prova_su_carta_crafting.html).

**Dopo l'MVP: di che cosa è fatto un mestiere.** Uno studio, chiesto dall'autore il 24/12, che scomponga ogni mestiere nelle
sue parti e ci applichi il principio di Pareto, per limitare i tuttologi. Fino ad allora valgono i tre gradini di A18.

## 12. Contratto: gli evolutivi

Detto dall'autore il 24/12. **Non si costruisce ora**: è più lavoro da LLM, ma ciò che si costruisce deve lasciargli posto.

- **Un evolutivo è un oggetto, una classe o un'abilità** con una rarità di base, che può evolvere **usandolo [A]**.
- Ogni volta che riempie i requisiti di evoluzione sale alla **rarità successiva**, che gli concede **un'abilità sulla base
  del giocatore [A]**.
- Un oggetto fatto con una certa maestria può nascere evolutivo **[A]** (ALGORITMI, A15).
- Senza LLM, ogni evoluzione è una richiesta al Master, che sceglie l'abilità (D13) **[I]**. Il programma mostra quanta forza
  manca alla rarità successiva (A11) **[I]**.

**Che cosa deve lasciare aperto chi costruisce prima:**

- la copia di un oggetto ha una rarità e abilità sue, diverse da quelle di partenza (D163): per un'opera, passando a un oggetto nuovo (D682);
- si contano gli usi per copia, e si ricorda da chi e come è stata usata;
- i requisiti di evoluzione sono dati, uno per gradino di rarità, non codice.

**Da conciliare con le decisioni di oggi:**

- **D18**: un talento sale di rarità spendendo un punto, non usandolo. I talenti non sono fra gli evolutivi nominati.
- **D2**: per una skill «evoluzione» è già il ramo che si apre a fine ciclo. Servirà un nome diverso.
- **D66**: l'uso da solo non fa crescere. Qui l'uso riempie dei requisiti e poi decide il Master: va detto se è una deroga.
- Classi e abilità evolutive hanno bisogno di una rarità sul singolo personaggio: da verificare quando si costruisce.
