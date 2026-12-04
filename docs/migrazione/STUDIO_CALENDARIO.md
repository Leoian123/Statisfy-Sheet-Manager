# Studio — il calendario: linea del tempo, scadenze, risvolti (04/12)

Richiesta dell'autore (04/12): «controlla quali sono i contratti legati al tempo ed iniziamo a pensare ad un calendario,
che gestisca sia le timeline che gli effettivi risvolti nel tempo». Il Master segna eventi sulla linea del tempo con
una descrizione; i giocatori si segnano eventi, appuntamenti e contano le scadenze; le scadenze delle missioni si vedono
come in un calendario di Teams; una **porzione** del calendario si istanzia per le analisi «differenziali» del Master.
Progettazione con TRIZ, con lo sforzo e il guadagno a lungo termine (contratti, e soprattutto l'LLM).

Seconda stesura (04/12, su richiesta dell'autore: «bisogna contestualizzare anche futuri interventi»): il §0 dice il
contesto di gioco, il §2 mette in fila tutti gli interventi futuri che toccano il tempo, il §3 aggiunge le
contraddizioni che ne vengono (C9–C11). Le risposte già date (D379) restano valide; le domande nuove sono nel §7.

Nessun codice ancora.

## 0. Il contesto: due mondi, un orologio

L'ambientazione (`statisfy/`) ha **due tempi nella finzione**, non uno:

- **Aethermoor**, il mondo del gioco (`Ambientazione.txt`). Ha le sue **ere** (Genesi 0–500, Guerre Divine 500–800,
  Grande Alleanza 1200–1250, Era dei Regni 1250–1847), un **anno corrente**, il 1844, e un **evento futuro che nessun
  abitante conosce**: la Guerra della Primavera del 1847. Ha **cicli** che cambiano il gioco: le *Stagioni Magiche*
  (il potere magico fluttua in cicli cosmici di sette anni), le *Eclissi del Destino* (le barriere fra le dimensioni si
  assottigliano), la **luna piena** (bonus ai rituali lunari, `Combat.txt`), la notte. Ha **ricorrenze** locali: il
  Festival del Drago Dormiente di Raijin, sette giorni all'equinozio d'autunno (`Supplemento.txt`).
- **Il mondo reale della finzione**, dove i personaggi sono giocatori di un MMO (`Sistema_Meta_Gioco.txt`). Ha il suo
  calendario (il World Championship ad agosto, le Guild Wars ogni trimestre, che controllano risorse per tre mesi), le
  sessioni nelle capsule (massimo 10–12 ore, pause, 6 ore fra una sessione e l'altra) e un **rapporto fisso**:
  un'ora reale sono tre ore di Aethermoor.

Il programma ha già scelto l'asse: **l'orologio della campagna conta i secondi di gioco dall'apertura dell'MMO**
(D269). Un orologio solo basta per tutti e due i mondi: la data di Aethermoor e quella del mondo reale sono due
**letture** dello stesso numero (la seconda divisa per tre). Nessuno dei due è un caso speciale.

Un terzo tempo, fuori dalla finzione, è **il tavolo vero** (le sessioni di gioco dell'autore e dei giocatori, oggi il
numero `session` delle pagine del diario). D379 lo ha tenuto fuori: un appuntamento è sempre nel tempo di gioco.

## 1. Che cosa porta già un'ora di gioco (dal codice)

Il programma ha **due tempi**, e il calendario sta sul secondo:

- **Il tempo vissuto dai portatori** (D15): `tempo.avanza_tempo(portatori, secondi, contesto)`. Rigenera, consuma gli
  status, scala le ricariche. Vale per chi è scelto, non per il mondo.
- **L'orologio della campagna** (D261, D268–D270): `campaign.ora_gioco`, l'«adesso» in secondi dall'apertura
  dell'MMO (giorno 0; la campagna è al giorno 100). Chi ne dipende si registra con `tempo.registra_orologio` e reagisce
  a ogni spostamento, in avanti o indietro. Oggi reagiscono solo le missioni.

Ciò che è già datato sull'orologio:

| Dove | Che cosa | Passato o futuro |
|---|---|---|
| `missione_partecipazione` | `aperta_ora`, `chiusa_ora` | passato |
| `missione_finale` | `scadenza_s`, `scade_a`, `scaduto_at`: le scadenze | futuro (e scaduto) |
| `innesco` (D358) | `prossima_ora`, `ogni_s`: una volta o ricorrente, con un'azione verso un'entità per id | futuro |
| `seggio` | `insediato_ora` + `mandato_s` (D300) | futuro: fine del mandato |
| `vassallaggio`, `regno_relazione` | `dall_ora`, `all_ora` | intervalli |
| `possedimento_posizione` | `da_ora`, `a_ora`: dove sta nel tempo | intervalli |
| `regno_evento`, `reputazione_evento` | `ora`: la storia | passato |
| `tickets` kind `avviso` | creati in ora **reale** (`creato_at`), non di gioco | — |
| `journal` (il diario) | `session` (numero della sessione del tavolo), `created_at` reale; **nessuna ora di gioco** | — |

Come si legge oggi: `tempo.calendario(secondi)` è il **solo** punto che dirà che giorno è (scelta 3888), ma ritorna
solo `{secondi}`; lo schermo mostra «Giorno N · hh:mm» (`lib/missioni.ts`, scelta 3913); l'anno ha 360 giorni, dodici
mesi da 30 (D315), ma nessuno lo sa calcolare.

Le condizioni delle passive oggi sono una sola: «usando l'abilità X» (`calcolo.condizione_vera`, D112). Nessuna
legge l'ora, la notte o la luna.

## 2. Gli interventi futuri che toccano il tempo

### 2.1 I contratti già scritti

| Contratto | Decisione | Che cosa gli serve dal tempo |
|---|---|---|
| **Il calendario unico** (giorni, mesi, stagioni) | D261, D315, scelte 3888, 4075 | è questo studio |
| **Ogni esemplare vivo vive il tempo** | D205, D379 | il tempo pigro (C7) |
| **L'innesco di una missione segreta** («un dato tempo narrativo, un dato PNG») | D254 | un innesco datato con l'azione «apri missione» |
| **Estendere il mandato** di una missione per facoltà | D274, scelte 4035, 4071 | scadenze spostate da chi ha autorità |
| **La mappa emergente**: possedimenti che si muovono, la mappa a un'ora qualunque | D295, STUDIO_MAPPA R6–R7 | la posizione come intervallo; il cursore del tempo condiviso con il calendario |
| **La durabilità**, la riparazione | D167 | tempo d'uso (dei portatori, non dell'orologio) |
| **La valutazione degli sforzi** di una missione (Master, poi LLM) | D252 | che cosa è successo nella missione, in ordine |
| **L'LLM** in generale | D14 | sapere che ora è, che cosa è successo, che cosa scade |

### 2.2 Gli interventi previsti dagli altri studi

| Intervento | Dove | Che cosa gli serve dal tempo |
|---|---|---|
| **Il denaro nel tempo**: la stalla per periodo, tasse e tributi, mantenimento, il contratto di vassallaggio che trasferisce davvero | STUDIO_DENARO righe 1, 8; STIMA_REGNI 12 | inneschi ricorrenti con un'azione «paga» del nucleo del denaro |
| **La simulazione del mercato e della geopolitica** (prezzi che si muovono, guerre che pesano) | STIMA_REGNI 13 | un passo della simulazione per periodo (giorno, mese, stagione) |
| **Rivendicazioni, casus belli, guerre** | STIMA_REGNI 8 | intervalli (la guerra dal… al…), la storia |
| **I servizi**: addestramento, alloggio, cure | STUDIO_DENARO riga 5 | durate («tre giorni di addestramento») |
| **Il crafting** | D162 | tempo di lavorazione (tempo dei portatori nel contesto «lavoro») |
| **Il diario legato alle missioni** | D255, DA_RIVEDERE «Missioni, passo 3» | la data di gioco di una pagina, non solo il numero di sessione |
| **La percezione graduale** (avversari e regni) | D243, D308 | niente: ma la visione che il calendario usa è la stessa |

### 2.3 Ciò che l'ambientazione chiede (non ancora decisioni)

| Che cosa | Da dove | Che forma prende sul tempo |
|---|---|---|
| **Le ere e l'anno corrente** (1844) | Ambientazione | una lettura del calendario: l'apertura dell'MMO cade in una data di Aethermoor |
| **La Guerra della Primavera** (1847), che nessuno conosce | Ambientazione | un evento del Master nascosto finché non lo rivela (D379) |
| **Le Stagioni Magiche** (sette anni), le **eclissi**, la **luna piena**, la **notte** | Ambientazione, Combat | **cicli**: periodi che si ripetono e che cambiano il gioco (C9) |
| **Festival e ricorrenze** (il Drago Dormiente all'equinozio) | Supplemento | eventi ricorrenti sul calendario di Aethermoor, legati a un regno |
| **Il calendario del mondo reale**: campionato ad agosto, Guild Wars trimestrali | Sistema_Meta_Gioco | una seconda lettura dello stesso orologio (C4) |
| **Le sessioni nelle capsule** (durata massima, pause, 6 ore fra le sessioni) | Sistema_Meta_Gioco | tempo dei giocatori-personaggi nel mondo reale: fuori dal calendario per ora |
| **L'età** dei personaggi (un daimyo di 67 anni) | Supplemento | una data di nascita letta dal calendario; oggi l'età è testo |

### 2.4 Il layer LLM

Il blocco «AMBIENTE» del `Combat.txt` («Condizioni: Notte, luna piena (bonus ai rituali lunari)») è esattamente ciò che
un narratore LLM deve poter scrivere **dai dati**, senza inventarlo. Gli serve, sempre:

1. **Dove siamo nel tempo**: la data in tutte e due le letture, l'ora del giorno, i cicli in corso.
2. **Che cosa vale adesso per via del tempo**: gli status e i modificatori che i cicli danno (C9).
3. **Che cosa è successo** in una finestra, per entità, con la visione del PG per cui agisce (le porzioni).
4. **Che cosa sta per succedere** che il PG sa: scadenze, appuntamenti, eventi rivelati.
5. **Una via sola per scrivere**: la richiesta di evento al Master (D379).

## 3. TRIZ

### Risultato finale ideale

> **Il calendario non esiste come sistema nuovo.** Ogni fatto datato vive già dove vive oggi; il calendario è una
> **lettura** dell'orologio che li raccoglie, li mostra a chi li può vedere e dice che giorno è, **in ogni mondo**. I
> risvolti del tempo (la luna piena, la stagione magica) non sono codice nuovo: sono **fonti** che concedono status,
> come ogni altra fonte. L'unico pezzo davvero nuovo è ciò che nessuno scrive ancora: una nota datata scritta da una
> persona.

### Risorse già presenti

- **L'innesco unico** (D358): quando, ogni quanto, di chi, un'azione verso un'entità per id, un testo. Ha già l'azione
  «niente» e l'avviso al Master. Un evento del Master è un innesco; un promemoria ricorrente è un innesco con `ogni_s`.
- **Il registro delle reazioni all'orologio** (`registra_orologio`): un punto solo dove l'orologio dice «mi sono mosso».
- **La visione** (D354): chi vede che cosa e perché. Il PG vede ciò che sa; il Master tutto; «il Master rivela».
- **Le fonti e le concessioni** (D112, D113, D264): ogni variazione è un'abilità o uno status concesso da una fonte, e
  una fonte può stare fuori dal catalogo (una missione; «domani un dungeon o un evento»).
- **Le richieste** (`tickets`): il canale fra giocatore e Master, con i tipi e le decisioni.
- **Le storie** (`regno_evento`, `reputazione_evento`): fatti passati già datati, con i nomi di allora.
- **`inneschi.rimasti/passata/scatti/dopo`**: il conto alla rovescia e le ricorrenze sono già scritti.

### Contraddizioni e come si sciolgono

**C1. Il calendario deve contenere tutto, ma nessun dato deve stare in due posti.**
*Principi: intermediario (24), dinamicità (15).*
Il calendario è una **proiezione**: ogni sistema registra una **fonte del calendario**
(`calendario.registra_fonte(nome, fn(db, finestra, osservatore) -> voci)`), come oggi registra una reazione all'orologio.
Una voce ha sempre la stessa forma: `{ora, fine?, genere, entita: {tipo, id}, testo, fonte: {tipo, id}, stato}`.
Missioni, inneschi, mandati, vassallaggi, storie: un adattatore ciascuno, nessuna tabella copiata. Ogni intervento del
§2 aggiunge una fonte e compare nel calendario senza toccarlo.

**C2. Il Master deve vedere tutto, il giocatore solo ciò che sa.**
*Principio: qualità locale (3).*
Ogni fonte chiede alla visione per l'osservatore (un PG, non un utente: [STUDIO_VISIONE.md](STUDIO_VISIONE.md) §6).
Le fonti non decidono i casi: la visione dice il grado. Un obiettivo segreto, un innesco del Master o la Guerra della
Primavera restano nascosti finché il Master non li rivela.

**C3. La linea del tempo racconta il passato, il calendario pianifica il futuro.**
*Principio: universalità (6).*
Sono lo stesso asse: una voce prima dell'adesso è storia, dopo è scadenza o appuntamento. Una vista sola con un cursore
sull'«adesso»; spostare l'orologio (D269) sposta solo il cursore. Lo stesso cursore servirà alla mappa a un'ora
qualunque (STUDIO_MAPPA R7): un solo «guarda il mondo all'ora T».

**C4. Le date devono avere un nome (anno 1844, il mese, la stagione), in due mondi, ma il numero sotto è uno.**
*Principi: parametrizzazione (35), dinamicità (15), «un'altra dimensione» (17).*
**Un calendario è un dato del catalogo, e ce ne possono essere più d'uno**: ciascuno dice come si legge l'orologio
(l'anno e la data a cui corrisponde lo zero, il rapporto con il tempo di gioco, mesi con nome e lunghezza, giorni
della settimana, ere). Aethermoor (rapporto 1, anno 1844 al giorno 100) e il mondo reale (rapporto 1/3) sono due righe,
non due codici; un calendario di Raijin o di Qadesh, se mai servisse, è una riga in più. `tempo.calendario(secondi)`
ritorna la data in ognuno. Il frontend non calcola più date (scelta 3913 superata): le formatta l'API. Il seed è
12 × 30 (D315).

**C5. Il giocatore vuole contare le scadenze come in Teams, ma il tempo non passa da solo (D15).**
*Principio: separazione nel tempo.*
Il conto alla rovescia è in **tempo di gioco** («fra 3 giorni e 4 ore»): si aggiorna quando l'orologio si muove, non
con l'ora del tavolo (D379).

**C6. Il Master vuole analisi «differenziali» precise, ma registrare ogni cambiamento costa a ogni scrittura.**
*Principi: segmentazione (1), azione preliminare (10), «fare un po' meno» (16).*
Tre livelli, di costo crescente; D379 sceglie i primi due:
1. **La porzione**: una finestra `[da, a]` più un filtro (entità, generi, fonti), salvata con un nome. Mostra le voci
   di quella finestra raggruppate per entità.
2. **Il differenziale delle voci**: due porzioni a confronto, con i **delta** dove la fonte li conosce già
   (reputazione: `delta`; regni: chi passa a chi; missioni: obiettivi spuntati).
3. ~~**Il differenziale dello stato**~~ (com'era un PG al giorno 100): fuori (D379).

**C7. Ogni esemplare deve vivere il tempo (D205), ma far scorrere tutto il mondo a ogni spostamento costa.**
*Principi: azione preliminare (10), «fare dopo».*
Ogni portatore fuori dal gruppo ricorda **l'ora del mondo fino a cui ha vissuto**. Quando qualcuno lo legge (uno
scontro, la scheda, il calendario), vive il tempo che gli manca con `avanza_tempo` nel contesto del riposo, poi
riparte. Il risultato è lo stesso, perché il tempo non dipende da come si divide (D38, D48). Vale per creature e PNG
(D379).

**C8. L'LLM deve avere sempre la temporalità di gioco, ma non deve leggere dieci sistemi diversi.**
*Principio: intermediario (24).*
Il calendario diventa il **suo strumento del tempo** (§2.4): una lettura, con id e con la visione del PG per cui
agisce. Scrivere è una richiesta al Master (D13, D379).

**C9. Il tempo deve avere risvolti nel gioco (la luna piena potenzia i rituali, la stagione magica la magia), ma
nessun sistema deve leggere la data per decidere un caso (D112, D119).**
*Principi: intermediario (24), «trasformare il danno in vantaggio» (22): usare la fonte che c'è già.*
Un **ciclo** è un dato del calendario: un periodo che si ripete (ogni 29 giorni la luna piena, una notte; ogni sette
anni la stagione magica alta, un anno; la notte, ogni giorno dalle 20 alle 6). Un ciclo **è una fonte**: mentre dura,
**concede uno status** (D113) a chi ne è toccato (tutti, o chi sta in un luogo quando ci sarà la mappa). Lo status fa
ciò che ogni status fa: un modificatore, anche condizionato («usando un rituale lunare», la condizione d'uso che c'è
già). Nessuna condizione nuova «se è notte», nessun nome nel codice. Quando il ciclo finisce lo status si toglie,
come una concessione che si spegne. Per l'LLM l'elenco degli status di tempo in corso è il blocco «Condizioni».
Lo stesso vale per un **evento** che dura (la Guerra della Primavera, un'eclissi): può concedere uno status finché dura.

**C10. Le date devono valere per sempre, ma il Master può spostare l'orologio e cambiare il calendario.**
*Principio: separazione fra dato e lettura.*
Tutto ciò che è datato resta in **secondi sull'orologio**; nessuna tabella scrive «12 del mese di X». Se il Master
cambia i mesi, cambiano solo le letture. Spostare l'orologio (D269) avvisa delle scadenze attraversate come oggi, e i
cicli si ricalcolano dall'ora (sono funzioni dell'ora, non righe da aggiornare).

**C11. Le «sessioni» devono servire alle porzioni («che cosa è successo dall'ultima sessione»), ma D379 tiene fuori il
tempo del tavolo.**
*Principio: intermediario (24).*
Non serve una data reale: basta che una sessione del tavolo ricordi **l'ora di gioco a cui è cominciata**. Allora
«l'ultima sessione» è una porzione come le altre, e il diario può avere la data di gioco delle sue pagine. È un
contratto piccolo; vedi la domanda 3 del §7.

### La soluzione in pezzi

| Pezzo | Che cos'è | Nuovo o riusato |
|---|---|---|
| **I calendari** | dati del catalogo (Aethermoor, mondo reale) + `tempo.calendario(secondi)` che li legge | nuovo, piccolo |
| **I cicli** | periodi ripetuti di un calendario, che concedono uno status mentre durano | nuovo; la concessione è riusata |
| **Le fonti del calendario** | un registro di adattatori, una voce di forma unica | nuovo, piccolo; adattatori sui sistemi esistenti |
| **L'evento** | un innesco (D358) con un testo e un'azione: «niente» (nota), «avvisa il Master», «concedi uno status finché dura», o una vera | riusato; azioni nuove se servono |
| **L'evento personale del giocatore** | un innesco di cui è proprietario il suo PG, visibile solo a lui (e al Master) | riusato |
| **La richiesta di evento** | il giocatore (o l'LLM) propone un evento del mondo, il Master accetta | riusato (`tickets`) |
| **La porzione** | finestra + filtro con un nome, del Master | nuovo, piccolo |
| **La vista** | mese / settimana / agenda come Teams, il cursore sull'adesso, i conti alla rovescia, i cicli in corso | nuovo (frontend) |
| **Il tempo pigro** (D205) | `vissuto_fino_a` sui portatori fuori dal gruppo | nuovo |

## 4. Sforzo

Stime in giorni di lavoro come in [STIMA_REGNI.md](STIMA_REGNI.md); i test sono compresi.

| Passo | Contenuto | Sforzo | Rischio |
|---|---|---|---|
| 1 ✅ | I calendari come dato: revisione, editor del Master, `tempo.calendario` che dice la data in ogni calendario, tutte le API e lo schermo che la mostrano da lì (**fatto**, scelte 5010–5018) | 1,5–2 g | basso |
| 2 ✅ | Le fonti e la lettura unica `GET /api/calendario` (finestra, osservatore, visione) con gli adattatori di missioni, inneschi, mandati, vassallaggi e relazioni, storie (**fatto**, D382, scelte 5020–5027) | 2–3 g | medio: la visione per ogni fonte |
| 3 ✅ | Gli eventi: del Master (testo, a chi è rivelato, ricorrenza) e personali del giocatore; la richiesta di evento (**fatto**, D383, scelte 5030–5038) | 1,5–2,5 g | basso: è l'innesco |
| 4 ✅ | La vista mese / settimana / agenda, sulla plancia del Master e nella pagina del PG (**fatto**, D384, scelte 5040–5048) | 3–4 g | medio: tutta interfaccia |
| 5 ✅ | I cicli che concedono status (C9), anche per gli eventi che durano (**fatto**, D385, scelte 5050–5056; agli esemplari D386, scelte 5060–5066) | 2–3 g | medio: la concessione deve accendersi e spegnersi con l'orologio, anche all'indietro |
| 6 ✅ | Le porzioni e il differenziale delle voci (**fatto**, D387, scelte 5070–5078) | 1,5–2 g | basso |
| 7 ✅ | Il tempo pigro per creature e PNG (D205) (**fatto**, D388, scelte 5080–5087) | 2–3 g | medio: tocca il caricamento dei portatori |
| 8 ✅ | Le sessioni con l'ora di gioco, il diario datato (C11) (**fatto**, D389, scelte 5090–5096) | 0,5–1 g | basso |

**Il nucleo (passi 1–4): 8–11,5 giorni. Tutto (1–8): 14–20,5 giorni.**

L'ordine conta più del totale: il passo 1 è la base di tutto; il 2 è quello che serve all'LLM; il 5 è quello che dà i
«risvolti».

## 5. Guadagno a lungo termine

### Per gli interventi futuri (§2)

| Intervento | Senza calendario | Con il calendario |
|---|---|---|
| Denaro periodico (stalle, tasse, tributi) | ogni sistema il suo «ogni quanto», la sua vista, il suo avviso | un innesco ricorrente con l'azione «paga»; compare da sé |
| Missione segreta (D254) | un meccanismo suo | un innesco «apri missione», nascosto finché scatta |
| Mappa nel tempo (R7) | un cursore suo | lo stesso cursore del calendario |
| Simulazione di mercato e geopolitica | un suo passo del tempo | una reazione per periodo del calendario (il mese, la stagione) |
| Stagioni magiche, luna, eclissi, festival | codice per ciascuno, o niente | cicli ed eventi che concedono status: dati del Master |
| Guerre, rivendicazioni | date scritte nel testo | intervalli sull'orologio, nella storia |
| Diario, valutazione degli sforzi (D252) | il numero di sessione | le porzioni |

Stima: ogni intervento con delle date costa 0,5 g di calendario invece di 1–2 g di vista, avvisi e date proprie. Sugli
otto interventi del §2 che hanno date sono circa **5–10 giorni risparmiati**, oltre al fatto che le date si leggono
allo stesso modo ovunque.

### Per l'LLM (il guadagno maggiore)

- **Contesto temporale sempre esatto**: data nei due mondi, ora del giorno, cicli in corso. Un narratore senza questi
  dati inventa la luna piena; con questi dati non può sbagliarla.
- **Gli effetti del tempo sono status**, quindi l'LLM non deve conoscere regole del tempo: legge gli status come per
  ogni altra cosa e il motore li applica.
- **Nessun segreto esce**: le letture passano dalla visione del PG per cui agisce; la Guerra della Primavera non
  compare finché il Master non la rivela.
- **Memoria narrativa**: «che cosa è successo dall'ultima sessione» è una porzione, non un riassunto da inventare.
- **Una via sola per scrivere**: la richiesta di evento, decisa dal Master. Più avanti, un LLM che fa il Master userà
  le stesse rotte del Master (STUDIO_MAPPA L2).

### Che cosa costa

- Ogni sistema nuovo con delle date deve scrivere la sua fonte (piccola, ma è una regola da ricordare: va nella guida,
  come la visione).
- La lettura unica deve restare veloce con molte fonti: le fonti filtrano per finestra nella loro query, mai dopo.
- I cicli che concedono status devono essere giusti anche quando l'orologio torna indietro (D270): è il punto da
  progettare con cura nel passo 5.

## 6. Risposte dell'autore (04/12) — D379

1. **Solo tempo di gioco.** Un asse solo, l'orologio della campagna.
2. **Gli eventi del Master sono nascosti finché li rivela**; il giocatore ha eventi personali e **propone** eventi del
   mondo con una richiesta.
3. **Il confronto delle voci** (livelli 1 e 2 di C6). Lo stato del mondo a una data resta fuori.
4. **Il tempo pigro vale per creature e PNG** fuori dal gruppo, nel contesto del riposo.

## 7. Domande nuove (dalla seconda stesura; risposte in §8)

1. **Due calendari** (C4): oltre a quello di Aethermoor serve anche la lettura del mondo reale della finzione (date
   reali dei giocatori-personaggi, il campionato, le Guild Wars), con il rapporto di un'ora reale per tre di gioco?
2. **I cicli hanno risvolti meccanici** (C9): la luna piena, la notte, le stagioni magiche, le eclissi concedono
   status che il motore applica, o per ora si mostrano soltanto e il Master decide a voce?
3. **Le sessioni del tavolo** (C11): una sessione ricorda l'ora di gioco a cui è cominciata, così «dall'ultima
   sessione» è una porzione e il diario ha la data di gioco?
4. **L'ordine**: si parte dal passo 1 (i calendari come dato) o prima serve altro (per esempio chiudere il denaro, che
   userà gli inneschi ricorrenti)?

## 8. Risposte dell'autore (04/12) — D380

1. **Tutti e due i calendari**, Aethermoor e il mondo reale della finzione, sullo stesso orologio.
2. **I cicli concedono status** (C9): luna piena, notte, stagioni magiche, eclissi, ed eventi che durano.
3. **Le sessioni ricordano l'ora di gioco** (C11): il passo 8 entra nel piano.
4. **Si parte dal passo 1**, i calendari come dato.
