# Studio — La visione nel tempo: limiti, memoria delle osservazioni, usi

Stato: **chiuso il 20/12/2026**. Tutte le domande hanno risposta (D575, D578, D587, D588, D591–D596): dove lo studio dice altro valgono le decisioni. Le domande per l'autore sono in §8; nessuna decisione si registra
finché l'autore non dice «salva». Niente codice e niente revisioni in questo studio.

Che cos'è. La visione (D354) è il pezzo che dice chi vede che cosa, con quale grado e perché. L'autore (14/12): «più
andiamo avanti più è evidente che il componente di pregio nella nostra architettura è la visione […] da lì nasceranno
anche cose future importantissime come l'emergenza della mappa di gioco e il valore che un determinato esploratore ha
rispetto ad un altro»; «Sulla visione vive tutto il concetto di avventura e di scambio informazioni alla base del
gioco». Questo studio cerca i limiti della visione di oggi e propone come renderla robusta.

Rapporto con gli altri documenti.
- [migrazione/STUDIO_VISIONE.md](migrazione/STUDIO_VISIONE.md) è lo studio con cui D354 è stato progettato e chiuso
  (03–04/12, D371–D373). Resta com'è: questo studio parte da dove quello finisce.
- [SPEC_VIAGGIO_NEL_TEMPO.md](SPEC_VIAGGIO_NEL_TEMPO.md) §6.1 e §9 (effetto garante, domande G1–G5 e 10) e
  [STUDIO_TEMPO_ASINCRONO.md](STUDIO_TEMPO_ASINCRONO.md) §5.2 (registro delle osservazioni) dipendono da ciò che si
  decide qui.
- La mappa del mondo non esiste ancora (i suoi contratti restano non vincolanti): qui si dice solo che cosa la visione
  deve saper fare perché la mappa possa emergere, non com'è fatta la mappa.

Come leggere i riferimenti: `file:riga` è il codice del ramo `Post_Migrazione_1_istantanee` al 14/12; `Dn` è una
decisione ([indice](migrazione/DECISIONI.md)). Le fonti esterne sono marcate **[P]** primaria, **[S]** secondaria.

---

## 1. Lo stato di oggi (dal codice)

### 1.1 Il lettore unico

`backend/app/visione.py` (638 righe) è l'unico lettore: ogni uscita che mostra un dato di altri chiede lì il grado
(`grado`, `visione.py:486`), e il Master chiede il perché (`spiega`, `visione.py:491`).

| Pezzo | Com'è oggi | Dove |
|---|---|---|
| Gradi | nulla < esiste (il nome) < minimo (la fascia, lo stato a parole) < esatto (il valore) < intero (tutto) | `models.py:88`, `visione.py:71–72` |
| Campi di un portatore | il portatore in sé, vita, risorse, statistiche, livello, difese, status, abilità, legame (elenco chiuso) | `models.py:85`, `visione.py:73` |
| Chi guarda | un PG, un PNG, un esemplare, un'organizzazione; i membri ereditano finché ne fanno parte (D371) | `visione.py:84–85`, `311–321` |
| Dati con campi | PG, PNG, esemplare | `visione.py:86`, `111` |
| Dati sì/no | istanza di status; legame, segreto di un legame, missione, obiettivo, finale, relazione fra regni (D373); innesco, seggio, vassallaggio, evento dei regni, evento della reputazione, posizione di un possedimento (D382); regno nascosto (D489); parte del testo di un oggetto (D507); altro nome di un PNG (D508) | `visione.py:87–106`, `112–114` |
| Righe scritte | tabella `visione`: una per osservatore, dato, campo e fonte; due fonti scritte, `master` e `altri` | `models.py:3490–3583` |

### 1.2 Le fonti e la loro precedenza (`Lettore.fonti`, `visione.py:337–368`)

1. **Il Master rivela** (riga `master`): vince su tutto, **anche se abbassa**; la riga del PG vince su quelle delle sue
   organizzazioni, la riga sul campo su quella sul portatore in sé (`_del_master`, `visione.py:323–335`).
2. **Esserne parte** (calcolata): sé stesso e il proprio famiglio interi; dei compagni di gruppo vita e risorse esatte
   (`visione.py:354–359`, `CAMPI_DEI_COMPAGNI` riga 78).
3. **Averlo analizzato** (calcolata, D372): uno status con il flag «rivelato» applicato da chi guarda dà il portatore
   intero finché dura (`analizzati`, `visione.py:291–308`).
4. **Percepire** (calcolata, D372): una passiva con il comportamento «percepire» dà il suo grado su un campo; se la
   lettura di chi guarda è sotto la furtività del portatore, un grado in meno (`visione.py:383–388`). Soglia fissa,
   niente dadi (D371).
5. **Saperlo da un altro** (riga `altri`, con chi l'ha detto in `da_portatore_id`; `visione.py:360–366`).
6. Senza fonti, **il grado di partenza**: la regola `visione_partenza_<campo>` (`regole.py:720`), che una passiva
   «celare» del portatore abbassa per tutti, salvo chi lo percepisce con lettura ≥ furtività (`visione.py:389–393`).

Fra le fonti 2–6 vale il grado più alto (`visione.py:367`). Il narrativo ha le sue regole di «parte» e di partenza,
una per tipo di dato (`_narrativo`, `visione.py:422–469`), ed è sì/no (`visione.py:546`). Il campo «legame» lo mostrano
solo il Master, percepire e saperlo da un altro (D377; `visione.py:81`, `351–352`). Uno status nascosto (D53) non lo
scopre nessuna percezione (D372; `visione.py:348–350`).

### 1.3 Chi scrive le righe

- `rivela` (`visione.py:536–561`) scrive o sovrascrive la riga; `togli` (`visione.py:564–569`) la cancella.
- La rotta è `PUT /api/visione`, **solo del Master** (`routers/visione.py:29`, `101–110`). Anche le righe `altri` le
  scrive il Master: nessuna azione di un giocatore o di un PNG crea oggi un «me l'ha detto lui».
- Altri moduli scrivono righe `master` per conto loro (l'autore di un legame, chi conosce una missione, chi propone
  un evento: scelta tecnica 5830).

### 1.4 L'osservazione nel tempo

- `tocco_tempo` (`models.py:3664`, D473, D481): una riga per PG ed entità condivisa (portatore, copia di oggetto,
  regno, possedimento), con l'**ora più avanti** a cui l'ha toccata o letta e il `modo` ∈ {tocco, lettura}
  (`models.py:3660`).
- `presenti.osserva` (`presenti.py:448`) registra una lettura; `presenti.osserva_dato` (`presenti.py:472–478`, D542)
  la registra quando il Master scrive una visione per un PG, riducendo il dato alla sua entità (`entita_del_dato`,
  `presenti.py:454–469`).
- I punti che osservano oggi sono **due**: la scheda pubblica di un regno (`routers/regni.py:113`) e la scrittura di
  una visione (`routers/visione.py:108`).
- Serve a una cosa sola: l'avviso di contatto al Master (D473), quando un PG indietro guarda o tocca ciò che un altro
  ha già cambiato più avanti.

### 1.5 Le decisioni collegate

| Decisione | Che cosa fissa |
|---|---|
| D53 | Uno status nascosto agisce ma il giocatore non lo vede |
| D243, D308, D328 | La percezione graduale di avversari, regni e domini: «un solo pezzo» |
| D267, D274 | Si condivide solo ciò che si conosce |
| D354 | Un pezzo solo: chi, che cosa, con quale grado, perché; lettura contro furtività |
| D370 | Un legame è di chi lo prova; il Master lo rivela a PG scelti |
| D371 | Stato a parole, soglia fissa, compagni, un PG e non un utente, l'organizzazione osserva |
| D372 | Formule di lettura e furtività, celare, Analisi, status nascosti |
| D373 | Il narrativo: pubblico = grado di partenza; le copie della condivisione restano |
| D376, D377 | Il legame di un pet non lo vede nemmeno il padrone |
| D382, D383 | I fatti nel tempo sono narrativo sì/no; un PG sa ciò di cui è parte |
| D473, D481 | Il contatto è un avviso; nasce anche dalle letture |
| D489 | Il regno nascosto «????» |
| D507, D508 | Le parti del testo di un oggetto; gli altri nomi di un PNG |
| D542 | Quali letture contano come osservazione |
| D561, D562, D564 | Chi è indietro trova il mondo com'era; il «giocato»; regni e luoghi ricordano con le date |

---

## 2. I limiti, ciascuno con la sua prova

Il difetto di fondo è uno e gli altri ne discendono: **una riga di visione è un permesso, non un'informazione**. Dice
«puoi vedere», e ogni volta che si guarda mostra il valore vero di adesso. Il programma sa che cosa un PG *può*
vedere, non che cosa *ha visto* né che cosa *crede*.

| # | Limite | Prova | Che cosa non si può fare |
|---|---|---|---|
| L1 | **Nessuna memoria.** Né data di gioco, né grado visto, né valore mostrato | `visione` ha solo `at`, l'ora reale di scrittura (`visione.py:129–130`, `558`; `models.py:3582`); `tocco_tempo` tiene entità e ora, non campo né grado né valore (`models.py:3664–3690`) | Dire «che cosa sapeva Lyra il giorno 300»; il «giocato» al grado visto (spec, domanda 10) |
| L2 | **Le informazioni non invecchiano.** «Saperlo da un altro» è telepatia permanente | La riga `altri` dà un grado, e il valore si legge vivo (`visione.py:360–366`); nessuna scadenza, nessuna data | Una notizia vecchia; una mappa superata; il vantaggio di chi è appena stato sul posto |
| L3 | **Finita la fonte, si dimentica tutto.** | Analisi vale «finché dura» lo status (`visione.py:291–308`); i compagni solo finché nel gruppo (`visione.py:358`); le organizzazioni solo le attive (`visione.py:315`) | Ricordare la scheda di chi si è analizzato ieri; ricordare ciò che si sapeva da membri |
| L4 | **I luoghi non sono dati della visione.** Solo la posizione (sì/no) e il regno nascosto (sì/no) | `DATI` non ha il possedimento (`visione.py:86–106`); la scheda di un luogo è solo del Master (scelta tecnica 5832) | La mappa di un PG; un luogo noto per sentito dire; conoscere una città senza conoscerne i numeri |
| L5 | **Il narrativo è sì/no.** | `visione.py:546`; `_controlla` vieta i campi (`visione.py:481–484`) | Sapere che una missione esiste senza conoscerne il testo; sapere che due regni hanno una relazione senza sapere quale |
| L6 | **Regni e domini non hanno gradi**, benché D308 e D328 chiedano una percezione graduale «come per l'avversario» | `DATI` non ha il dominio né campi per il regno | Diplomazia e analisi economica che leggono un altro regno |
| L7 | **I nodi del viaggio nel tempo non sono osservabili.** | Non esistono come entità; l'effetto garante (spec §6.1) chiede «appena un altro PG lo osserva» | L'effetto garante, le finestre degli osservatori (G3, G4) |
| L8 | **L'osservazione registrata perde campo e grado**, e copre due sole letture | `entita_del_dato` riduce all'entità (`presenti.py:454–469`); due sole chiamate (§1.4). Percepire, Analisi, compagni e la vista dello scontro non registrano nulla | Sapere che cosa un PG ha visto in uno scontro; distinguere «ha visto il nome» da «ha visto la scheda» |
| L9 | **Solo i PG osservano nel tempo.** | `presenti.py:476`: chi non è un PG «non ha un presente: niente» | PNG e organizzazioni come testimoni, informatori, spie |
| L10 | **Percepire non ha luogo né momento.** Chi ha la passiva percepisce ogni portatore del mondo, ovunque sia | `_passivi` legge solo le passive senza condizione d'uso (`visione.py:218–233`); `_calcolate` non guarda dove sono i due (`visione.py:370–393`) | Il valore dell'esploratore: esserci andato non conta |
| L11 | **La soglia toglie al più un grado**, uguale per ogni campo | `visione.py:384–388`; lettura e furtività sono una per portatore (D372) | Un bersaglio molto furtivo resta leggibile quasi quanto uno distratto |
| L12 | **Nessuna voce può essere falsa.** Il sistema mostra sempre il valore vero al grado concesso | Nessun valore nella riga (`models.py:3575–3582`). Solo i legami della mappa sono «ciò che il PG crede» (D370) | Voci sbagliate, mappe truccate, il doppio gioco di un informatore |
| L13 | **La catena di chi l'ha detto è lunga un passo**, e non si controlla che chi l'ha detto lo sapesse | `da_portatore_id` unico (`models.py:3577`); `rivela` non guarda la visione di `da` (`visione.py:548`) | Risalire alla fonte prima; «si condivide solo ciò che si conosce» (D267) fuori dalle missioni |
| L14 | **Il Master riscrive senza traccia.** La riga si sovrascrive o si cancella | `visione.py:558`, `564–569`; nessuna storia delle righe | Il vincolo anti-LLM: chi conduce non deve poter cambiare in silenzio ciò che un PG sa |
| L15 | **La visione legge «adesso», non il presente del PG.** | `visione.py` non legge mai il presente né un'ora (nessuna occorrenza); gruppo, organizzazioni, passive e status sono quelli correnti | Con i presenti sfasati (D540–D542, D561–D564) chi è indietro può vedere con una passiva presa dopo. Da verificare (§9) |
| L16 | **I giocatori non si scambiano informazioni nel programma.** | La rotta è solo del Master (§1.3) | Il mercato delle informazioni; oggi passa tutto a voce e il Master ricopia |
| L17 | **Gli oggetti hanno solo il testo a parti.** Statistiche, proprietario, posizione di una copia non sono dati della visione | `DATI` ha solo `parte` (`visione.py:103–104`) | Stimare un oggetto a gradi; sapere chi ha la reliquia |

Due osservazioni sui limiti.
- L1, L2, L3, L8, L12 e L14 sono lo stesso buco visto da lati diversi: manca la registrazione di ciò che è stato
  mostrato. Li chiude un pezzo solo (§3).
- L4, L5, L6, L7 e L17 sono un altro buco: **quali cose sono dati della visione, e con quanti gradi**. Li chiude
  l'estensione del dominio della visione, che è indipendente dalla memoria (§3.6).
- L10 e L11 sono regole del gioco, non difetti del modello: si chiedono all'autore (§8).

---

## 3. Il modello a due strati

### 3.1 L'idea

- **Strato 1, la visione** (c'è già): *che cosa puoi vedere adesso*, con quale grado e perché. È una capacità. Resta
  l'unico pezzo della segretezza (D354).
- **Strato 2, la memoria delle osservazioni** (nuovo): *che cosa hai visto*, quando, a quale grado, con quale valore,
  e da chi l'hai saputo. È un fatto registrato. Non ha regole sue su chi può vedere: scrive solo ciò che lo strato 1
  ha mostrato, o ciò che un altro ha raccontato.

La verità sta nelle tabelle del mondo; la visione dice quanta se ne può leggere; la memoria tiene ciò che ne è
arrivato a ciascuno. Sono tre cose distinte e nessuna riscrive le altre.

### 3.2 Che cosa contiene un'osservazione

| Campo | Che cos'è | Perché serve |
|---|---|---|
| osservatore | un portatore o un'organizzazione (come nella visione) | L9: anche PNG e organizzazioni ricordano |
| dato, campo | gli stessi della visione, per id | lo stesso dominio dei due strati |
| grado | il grado a cui è stato mostrato | il «giocato» al grado visto; il valore dell'esploratore |
| valore | ciò che è stato mostrato a quel grado: «Ferito», oppure 38 | L1, L12: la credenza può non coincidere più con il vero |
| ora del fatto | l'ora di gioco a cui il valore era vero | la freschezza; il nodo del viaggio nel tempo (§4.2) |
| ora appresa | il presente dell'osservatore quando l'ha saputo | «che cosa sapeva il giorno 300»; il contatto (D473) |
| vista fino a | l'ultima ora a cui l'ha rivisto uguale | non scrivere una riga a ogni lettura (§3.4) |
| fonte | vista da sé, detta da un altro, rivelata dal Master | il perché, come nello strato 1 |
| da chi, da quale osservazione | chi l'ha detto e la sua riga di origine | L13: la catena fino alla fonte prima |
| scritta quando, da chi | l'ora reale e l'autore dell'atto (il sistema, il Master, un giocatore) | L14: la verifica; una correzione è una riga nuova |

Gli assi del tempo sono tre, non due come nei dati bitemporali (§5.3): quando il fatto vale nel gioco, il presente
dell'osservatore che lo apprende, l'ora reale in cui la riga è scritta. Vero, falso e «superato» non si salvano: si
calcolano confrontando il valore con il mondo all'ora che interessa.

Per un'osservazione vista da sé le due ore coincidono. Per una raccontata l'ora del fatto è quella dell'osservazione
di origine: **l'età viaggia con la notizia**. Jermaine racconta il giorno 310 ciò che ha visto il 300: chi ascolta
riceve una notizia del giorno 300.

### 3.3 Le alternative

| | Che cosa si fa | Chiude | Costo | Giudizio |
|---|---|---|---|---|
| A0 | Niente: resta solo la visione | — | zero | Domanda 10 e effetto garante restano senza base |
| A1 | `tocco_tempo` prende campo e grado, senza valore | L8, in parte L1 | una revisione piccola | Il valore si ricostruisce dalla storia del mondo: non regge dove la storia è potata o non datata, e nessuna voce può essere falsa (L12) |
| A2 | Memoria con il valore, **solo l'ultima** per osservatore, dato, campo | L1, L2, L3, L8, L12 | una tabella | «Che cosa sapeva il giorno 300» non si può chiedere: serve al merge del viaggio nel passato |
| A3 | Memoria con il valore, **a intervalli**: una riga finché ciò che si vede non cambia, poi una nuova | A2 più L14 e il merge | una tabella, potatura | **Proposta** |
| A4 | Registro di ogni risposta mostrata a un giocatore | tutto | cresce con le letture, non con i fatti | Troppo: registra le letture, non la conoscenza |
| A5 | L'informazione come oggetto dell'inventario (una mappa, un rapporto) | lo scambio, il furto | riusa gli oggetti (D507) | Non sostituisce la memoria: è un **portatore di ricordi** in più (§4.5) |

Perché il valore salvato (A3) e non ricostruito (A1):
- le copie dello stato si tengono solo vicino alla frontiera (spec, C4), mentre un ricordo può essere più vecchio;
- una regola cambiata dal Master (le fasce della vita) cambierebbe a ritroso ciò che un PG ha visto, contro «ciò che è
  scritto si legge com'è» (spec, domanda 8) e contro D263;
- una voce falsa ha bisogno di un valore suo.

### 3.4 Quando si scrive, e quanto cresce

> **Corretto da D587 (20/12).** Si scrive quando accade un fatto di gioco, non quando si apre una pagina.

- **Si scrive quando si mostra**, nel punto in cui il lettore unico dà un'uscita a un osservatore. Una lettura che
  scrive c'è già: il tempo pigro (`tempo.py:372–379`) e `presenti.osserva`.
- **Si scrive solo se cambia.** Se grado e valore sono quelli dell'ultima riga, si sposta «vista fino a». Le righe
  crescono con i *cambi visti*, non con le letture.
- **Uno scontro scrive alla fine**, non a ogni round: durante lo scontro c'è già il suo registro. Alla chiusura ogni
  partecipante ricorda lo stato finale che vedeva di ciascun altro.
- **Stima** (da misurare, §9): 6 PG, 30 dati visti a sessione ciascuno, 3 campi, metà cambiati: circa 270 righe a
  sessione, 13.500 in 50 sessioni. Per SQLite è poco. Il rischio vero è un punto che scrive a ogni round o a ogni
  apertura di pagina: per questo la regola «solo se cambia».

### 3.5 La potatura

- Sotto la frontiera nessuno scrive più nel passato senza la passiva (D567): di ogni terna osservatore, dato, campo
  basta **l'ultima riga prima della frontiera** (o prima della portata più lunga), più tutte quelle dopo.
- È la stessa regola delle copie dello stato (spec, C4): un criterio solo per due registri.
- La potatura toglie la storia dei ricordi, mai il ricordo: l'ultima cosa saputa resta per sempre.
- Nessun oblio di sistema: un ricordo invecchia, non sparisce (§5, NetHack).

### 3.6 Il dominio: che cosa è un dato, e con quanti gradi

Indipendente dalla memoria, e necessario per la mappa:

| Estensione | Oggi | Proposta | Precedente interno |
|---|---|---|---|
| Il luogo (possedimento) | non è un dato | un dato con campi suoi (esistenza, posizione, titolare, numeri, chi c'è) e la scala intera dei gradi | i portatori (D354) |
| Il narrativo | sì/no | ammette anche «esiste»: sai che c'è una missione, un segreto, una relazione, senza il contenuto | il regno «????» (D489) fa già questo per un caso |
| Il regno e il dominio | sì/no, solo i nascosti | campi e gradi, come chiedono D308 e D328 | i portatori |
| La copia di un oggetto | solo le parti del testo | campi (proprietà, proprietario, dove si trova) | D507 |
| Il nodo del viaggio nel tempo | non esiste | **nessun tipo nuovo**: un nodo è (dato, campo, ora), cioè un'osservazione con l'ora del fatto nel futuro (§4.2) | — |

I campi sono un vocabolario chiuso del motore (`models.py:85`): ogni estensione va chiesta prima del codice
(CLAUDE.md §3, punto 4).

### 3.7 Che cosa cambia nello strato 1

- **«Saperlo da un altro» passa allo strato 2.** Non è una capacità di vedere: è un'informazione ricevuta, con la sua
  età. Nella visione restano il Master e le fonti calcolate.
- **Le righe del Master hanno un dal e un al sull'orologio di gioco** e si chiudono invece di sovrascriversi, come le
  relazioni fra regni (D296) e come D564 chiede a regni e luoghi. Così la visione si può leggere «al presente del PG»
  (L15) e il Master non riscrive senza traccia (L14).
- **Ciò che il Master rivela** oggi è un permesso che dura. Con la memoria può essere anche una notizia data una
  volta: «ti dico che Orsino ha 40 di vita» scrive un ricordo e non apre una finestra permanente.
- `tocco_tempo` resta per i tocchi; le letture diventano derivabili dalla memoria (l'ora più avanti di un'osservazione
  vista da sé su quell'entità). Gli avvisi di contatto restano quelli di D542: pochi e significativi.

### 3.8 Che cosa vede il giocatore

Di ogni dato, due cose distinte e mai fuse:
- **adesso**: ciò che la visione gli dà in questo momento, se può vederlo;
- **l'ultima volta**: il ricordo, con il grado, «visto il giorno 312, 8 giorni fa» e la fonte («me l'ha detto
  Jermaine»), mostrato quando è di grado più alto di ciò che vede adesso o quando adesso non vede nulla.

Esempio. Lyra ha analizzato Orsino il giorno 312: vita 40 su 60, scheda intera. Lo status «Rivelato» finisce. Il 320
lo rivede: adesso «Ferito» (la fascia, grado minimo); l'ultima volta «40 su 60, giorno 312». Oggi il 320 Lyra non sa
più niente (L3).

---

## 4. Gli usi, uno per uno

### 4.1 Il «giocato» al grado visto (spec, domanda 10)

Oggi «giocato» è l'entità che un PG ha visto (D542, D562). Con la memoria è **il valore che ha visto, al suo grado**.
- Lyra il 312 ha visto Orsino «Ferito». Erica torna al 311 e gli toglie 2 punti di vita: da 40 a 38, stessa fascia.
  Ciò che Lyra ha visto non cambia: nessun conflitto, il merge è pulito.
- Se Lyra l'aveva analizzato e aveva visto 40, il cambio a 38 tocca il giocato: va al Master (D562).
- Conseguenza al tavolo: chi guarda meglio fissa di più. Un esploratore con la percezione alta rende il passato più
  rigido per i viaggiatori; un gruppo distratto lo lascia più libero.

### 4.2 L'effetto garante (spec §6.1, G1–G5)

- Un nodo è (entità, che cosa, data). Un'osservazione è (osservatore, dato, campo, ora del fatto, valore, grado). **Un
  nodo osservato è un'osservazione con quell'ora del fatto**: non serve un secondo registro.
- G3, «che cosa vuol dire osservare»: la fonte dell'osservazione lo dice. Vista da sé garantisce, a qualunque grado; una voce
  (detta da un altro) no (D578).
- G4, «un nodo o tutto il socket»: le osservazioni sono per dato e campo, quindi si garantisce il nodo. È il modello
  a rispondere, non un caso (confermato: D579).
- La finestra per impedire: esiste per chi ha l'osservazione, dal momento in cui l'ha appresa fino all'ora del fatto.
  «Chi non sa non ha la finestra» (G2) diventa «chi non ha la riga».
- Esempio. Jermaine il 305 vede, nella proiezione di Erica, il matrimonio del 320. Ha una riga: dato = la relazione,
  ora del fatto 320, appresa 305, vista da sé. Il nodo è garantito; la finestra di Jermaine va dal 305 al 320.

### 4.3 La mappa emergente

- **La mappa di un PG è la sua memoria dei luoghi.** Non c'è una «mappa del gruppo» nel sistema: c'è ciò che ognuno
  ha visto o si è fatto dire.
- Mappe diverse: Lock è stato a Valheim (posizione esatta, numeri al grado minimo, giorno 290); Eric ne ha solo
  sentito parlare (esiste, detto da un mercante il 280).
- Mappe vecchie: il 330 Valheim è passata di mano. Lock lo vedrà quando ci torna o quando qualcuno glielo dice; fino
  ad allora la sua mappa dice il titolare del 290, con la data accanto.
- Ciò che serve dalla mappa futura, senza vincolarla: che un luogo sia un dato con campi (§3.6) e che «esserci» sia
  una condizione leggibile dalla visione (§8, R1). Distanze e viaggi restano suoi contratti.

### 4.4 Il valore di un esploratore

Tre misure, tutte già nei dati:
1. **il grado**: percepire alto e lettura sopra la furtività danno osservazioni di grado più alto (D372);
2. **la freschezza**: l'ora del fatto più recente;
3. **la copertura**: quanti dati e quanti campi ha in memoria che gli altri non hanno.

Esempio. Due esploratori tornano dalle Rovine. Brann: «c'è un drago» (esiste, giorno 300). Lyra: «drago, livello nella
fascia 120–199, ferito, visto ieri» (minimo su livello e vita, giorno 309). Il programma può mostrare la differenza
senza giudicarla: il prezzo lo fanno i giocatori e il Master (D10).

Perché questo valga, percepire deve dipendere dall'esserci (L10): oggi chi ha la passiva vede tutto da casa.

### 4.5 Lo scambio e il mercato delle informazioni

- **Raccontare** copia un'osservazione dalla memoria di chi parla a quella di chi ascolta: fonte «detta da», origine
  la riga di chi parla, ora del fatto invariata, grado non più alto dell'origine.
- **Copiare non consuma**: chi racconta conserva ciò che sa (come in Caves of Qud, §5). Il valore non viene dalla
  scarsità delle copie ma da grado, freschezza e fiducia nella fonte.
- **Si racconta solo ciò che si ricorda** (D267 esteso a ogni dato): è il controllo che oggi manca (L13).
- **Le mappe vendute**: un oggetto che porta ricordi (alternativa A5). Chi lo legge copia in memoria le osservazioni
  che contiene, con fonte «da una mappa di…». Si ruba, si perde, si copia, si falsifica con i pezzi degli oggetti.
- **Percezione e verità.** Il ricordo è ciò che il PG crede; la verità sta nel mondo. È la stessa coppia dei legami
  della mappa (ciò che un PG prova, D370) contro le relazioni fra personaggi (ciò che è, spec §9 risposta 2).
- **Le voci false.** Una voce falsa è un'osservazione il cui valore non viene da una riga vera. La scrive il Master
  (come le dicerie marcate di B2, §5); un PG mente solo se una concessione glielo permette (D112: ciò che di base non
  si fa, una concessione lo permette). Chi la riceve non vede nessuna etichetta. Si scopre guardando di persona:
  l'osservazione vista da sé affianca la voce e la smentisce.
- Esempio. Un informatore PNG vende a Eric «il conte è a Valheim» (detto il 300, fatto del 298). Era vero il 298. Il
  302 il conte parte. Eric arriva il 305 e non lo trova: nessuno ha mentito, la notizia era vecchia. Con una voce
  falsa il fatto del 298 non sarebbe mai esistito, e solo il Master lo saprebbe.

### 4.6 I segreti e la loro diffusione

- «Chi lo sa» diventa una domanda al registro: tutte le osservazioni su quel dato, con chi l'ha detto a chi e quando.
  Il Master vede l'albero della diffusione di un segreto.
- Il valore di un segreto dipende da quanti lo sanno (Crusader Kings 3, §5): il registro lo conta.
- Con «esiste» nel narrativo (§3.6) c'è il grado intermedio: Lock sa che Eric ha un segreto su di lui, non quale.

### 4.7 Il viaggio nel futuro come acquisizione di informazioni

- Il viaggiatore riporta **osservazioni con l'ora del fatto nel futuro**, viste da sé nella proiezione. La spec dice
  che riporta conoscenza ed esperienza, non i fatti del mondo: la memoria è esattamente quel bagaglio.
- Ogni sua osservazione è un nodo che lui stesso garantisce? No: per la spec garantisce «un altro PG». La fonte e
  l'osservatore lo distinguono senza una regola in più.
- Se racconta, chi ascolta riceve una voce su un fatto futuro: è la domanda G3.
- Il futuro diverge: il ricordo resta, e diventa una credenza falsa per obsolescenza. Nessuna correzione automatica.

### 4.8 PNG e organizzazioni come osservatori

- **Un'organizzazione ha un archivio**: le osservazioni che i membri le depositano (fonte «detta da» il membro). I
  membri la leggono finché ne fanno parte (strato 1, D371); ciò che leggono diventa un ricordo loro, che resta
  quando escono.
- **Un PNG ricorda** ciò che il Master o lo scontro gli fanno vedere. Non ha un presente: l'ora è quella del fatto.
  Così un PNG è un testimone («chi ha visto Lock alle Rovine?») e un informatore che vende ciò che ha in memoria.
- Per chi condurrà al posto del Master, la memoria di un PNG è il limite di ciò che quel PNG può dire: un vincolo
  leggibile, non una promessa (§6, T4).

---

## 5. I precedenti

Ricerca del 14/12/2026 in tre filoni; le note complete, con ciò che non è stato verificato, sono in
`research_notes/La visione nel tempo/`. Qui solo ciò che pesa sulla proposta. **[P]** primaria, **[S]** secondaria, **[SEP]**
Stanford Encyclopedia of Philosophy, **[n.v.]** non verificato su fonte.

**Il risultato principale: non c'è un precedente diretto.** Nessun progetto trovato salva insieme osservatore, campo,
grado, data di gioco e valore mostrato. I videogiochi non hanno un Master; gli strumenti da tavolo non hanno memoria
nel tempo. L'incrocio sarebbe nostro, e nessuno ne ha provato la tenuta: è un motivo per partire piccoli (§8, M1).

### 5.1 Nebbia di guerra e «ultimo visto»

| Precedente | Che cosa tiene | Che cosa si prende | Dove siamo diversi per scelta |
|---|---|---|---|
| StarCraft, Warcraft, Age of Empires: tre stati della casella [P] Blizzard, guida agli elementi della mappa; [S] Liquipedia | L'edificio com'era all'ultima vista, anche se poi distrutto | Si mostra il valore dell'ultima osservazione, non quello vero | L'età è binaria (grigio); a noi serve la data, perché i presenti sono sfasati |
| Dungeon Crawl Stone Soup, `map_cell` [P] codice sorgente, `map-cell.h` | Terreno, oggetto e mostro *ricordati*, più **come lo si sa**: visto, mappato per magia, rilevato, vecchia posizione | Il perché salvato dentro il ricordo. È il precedente di codice più vicino | Non ha date |
| NetHack, pergamena dell'amnesia [S] NetHack wiki | Faceva dimenticare la mappa; nelle versioni recenti non più | Argomento **contro** l'oblio di sistema | Se serve, l'oblio è un contenuto del Master |
| Roll20 Explorer Mode, Foundry [P] documentazione | La nebbia per utente, salvata; le aree già viste in grigio | Il modo di mostrare «ricordato, non visto ora» | Sono per utente e per scena; da noi guarda un PG (D371) |
| Bannerlord, «visto l'ultima volta a X, N giorni fa» [S] forum del 2020 | Luogo e giorni trascorsi per ogni eroe | La riga da mostrare | I giocatori l'hanno presa per un difetto perché non diceva come si aggiorna: da noi la fonte è sempre visibile |

### 5.2 Mappe, cartografi, dicerie al tavolo

| Precedente | Che cosa fa | Che cosa si prende | Dove siamo diversi |
|---|---|---|---|
| West Marches (Ben Robbins) [P] «Grand Experiments: West Marches, part 2» | La mappa sul tavolo della taverna la disegnano i giocatori, è inesatta, e il Master non la corregge. Tavolo aperto con date diverse, come il nostro | La mappa è un artefatto dei personaggi, distinta dalla verità | Lì è una sola per tutti; da noi è la memoria di ciascuno, e una comune nasce solo se qualcuno la deposita (§4.8) |
| Keep on the Borderlands (B2), tabella delle dicerie [S] trascrizioni; scansione originale [n.v.] | Dicerie vere e false; la marca «F» la vede solo il Master | Il falso lo decide il Master e al giocatore arriva senza etichetta | Da noi la diceria punta a un dato per id, non è un testo libero |
| The One Ring, Ryuutama: ruoli di viaggio [S] | Guida, esploratore, cartografo come ruoli del gruppo | Niente | Il ruolo vale durante il viaggio e non lascia un dato rivendibile; e un elenco di ruoli è un elenco chiuso (D112) |
| Kriegsspiel con arbitro (Reisswitz, Verdy) [S] | L'arbitro tiene la mappa vera, mostra a ciascuno solo ciò che ha in vista, consegna i rapporti in ritardo o non li consegna | È il nostro Master. Il rapporto ha una data di invio e una di arrivo | Da noi l'arbitro non decide che cosa si vede: lo calcola la visione, e lui può solo aggiungere (§6, T3) |

### 5.3 Conoscenza e credenze come dato

| Precedente | Che cosa fa | Che cosa si prende | Dove si rompe per noi |
|---|---|---|---|
| **Talk of the Town** (Ryan, Summerville, Mateas, Wardrip-Fruin, AIIDE 2015) [P] letto | Ogni personaggio ha credenze per attributo: valore, predecessore, lista di prove, forza. Ogni prova ha tipo, fonte, luogo, tempo. Nove tipi di prova, fra cui osservazione, affermazione, bugia, origliare, mutazione, oblio | Credenza diversa dal vero; la fonte sulla prova; la catena dei predecessori; **il sistema sa che una bugia è una bugia anche se chi la riceve no** | Mutazione, confabulazione e oblio sono il sistema che riscrive in silenzio ciò che un personaggio sa: è ciò che vietiamo. La forza è un numero che decade, non un grado. L'accuratezza è salvata rispetto al «mondo attuale», che con i presenti sfasati non esiste. È una simulazione di PNG: il gioco non è mai uscito |
| **Versu** (Evans e Short, IEEE TCIAIG 2014) [P] letto | Uno stato del mondo solo e condiviso; le credenze false si scrivono caso per caso e si sovrascrivono. Gli autori: i malintesi «non si possono realizzare pienamente» | Conferma per assenza: una verità più un filtro è la nostra visione di oggi | Nessuna storia, nessuna credenza per agente: è il limite L1 |
| Dwarf Fortress [P] diari di sviluppo 2013 e 2016 | Fatto → testimone → voce, tenuta per testa e ripassata parlando; la notizia non si diffonde all'istante; sei livelli di conoscenza del luogo di un artefatto | La voce punta a un evento con id; la catena dei testimoni | Il falso era solo in progetto. Tarn Adams ha evitato la memoria fallibile perché al giocatore «sembrerebbe un bug»: una credenza vecchia va mostrata con la sua età |
| Caves of Qud, segreti e rito dell'acqua [S] wiki | Il segreto è una voce del diario; scambiarlo non lo toglie a chi lo dà; si scambia una volta sola | Vendere un'informazione è copiarla | «Una volta sola» è un limite di sistema (D112) |
| Crusader Kings 3, segreti e ganci [P] diario 5, solo estratti | Il segreto è un'entità; conoscerlo dà una leva che si perde quando diventa pubblico | Il segreto (dato) è distinto dal conoscerlo (riga per osservatore); il valore dipende da quanti lo sanno | Sì/no |
| F.E.A.R. (Orkin, AIIDE 2005) [P] letto | Un fatto in memoria con una confidenza per attributo | Il grado per campo ha un precedente nell'IA dei giochi | È una cache che si sovrascrive, senza provenienza |

Dalla teoria:
- **Logica epistemica** [SEP]: la conoscenza è fattiva (ciò che si sa è vero), la credenza no. La visione di oggi
  legge la verità ed è del primo tipo; la memoria è del secondo. Sono due tipi diversi: non è la stessa tabella con
  una colonna in più. Un annuncio privato non cambia ciò che gli altri credono: è «il Master rivela a un PG».
  I modelli a mondi possibili sono troppo pesanti: si prendono le distinzioni, non il calcolo.
- **Logica della giustificazione** [SEP]: «F per la ragione t», con ragioni che si compongono. «Me l'ha detto B, che
  l'aveva analizzato» è una catena di righe: il perché della visione, portato nel tempo.
- **Revisione delle credenze e sistemi di mantenimento della verità** (AGM [SEP]; Doyle, de Kleer [S]): danno le
  dipendenze interrogabili («chi crede questo per via di X?»). **Non si prende** la ritrattazione automatica: quando
  una fonte si rivela falsa, il personaggio non lo sa. La dipendenza è una vista per il Master.
- **Provenienza** (W3C PROV-DM [P]): «derivato da», «fonte primaria», e l'invalidazione come fatto nuovo, non come
  cancellazione. Sulla verità non dice nulla.
- **Dati bitemporali** [S]: due assi, validità e registrazione. A noi ne servono tre (§3.2).
- **Controllo degli accessi** [S]: ruoli ≈ esserne parte; attributi ≈ percepire; capacità che si passano e che chi
  delega può solo attenuare ≈ saperlo da un altro. Il punto di rottura è la ragione dei due strati: **un accesso si
  revoca, un sapere no**.

### 5.4 Progetti di gioco con soluzioni simili

| Progetto | Soluzione | Che cosa si prende | Che cosa no |
|---|---|---|---|
| **pf2e-bestiary-tracking** per Foundry [P] wiki del modulo | Il Master rivela una creatura **campo per campo**; per proprietà sceglie fasce al posto dei numeri; un campo di **misinformazione** mostrato al posto del vero | È il più vicino: fascia o esatto per campo, e il falso come valore mostrato, con il vero accanto per il Master | Uno stato solo per il gruppo e senza tempo; lo fa tutto il Master a mano |
| Pathfinder 2e, Recall Knowledge [P] regolamento | Con un fallimento critico il Master risponde il falso | Il falso nasce da una regola, non dall'arbitrio | Un tiro; da noi soglia fissa (D371) |
| Stellaris, Intel (2021) [P] diario 194 | Un punteggio per impero che apre livelli su cinque categorie; un «rapporto» alza una categoria per un tempo; l'informazione persa resta mostrata come «stale» | Il dato vecchio mostrato come vecchio; il rapporto a tempo è già «averlo analizzato finché dura» | Un numero unico da cui discendono tutti i livelli: noi abbiamo gradi per campo con un perché |
| Hearts of Iron IV [P] diario «Intelligence» | Quattro percentuali; ogni fonte ha un tetto suo e decade da sola | Ogni fonte con il suo tetto: è il nostro «perché» | Nessuna memoria di ciò che si era visto |
| Dominions 5, rapporti degli esploratori [S] wiki | L'errore del numero mostrato dipende da **come** lo si è saputo (0% scrutamento, 10% spia, 30% comandante, 50% altro) | L'argomento più forte per salvare il valore mostrato: non si può ricalcolare | L'errore casuale è una regola nuova, da chiedere |
| EVE Online, segnalibri condivisi [P] e mappatori dei wormhole [S] | Cartelle di un'organizzazione con livelli d'accesso; ogni voce ha «ultimo aggiornamento» e può avere una **scadenza** sua | Il miglior precedente per l'archivio di un'organizzazione; un dato può dichiarare quanto dura | La cancellazione automatica alla scadenza: da noi invecchia e resta |
| Elite Dangerous, dati di esplorazione [S] forum | Il dato viaggia con la nave e si perde se è distrutta prima della vendita; il credito va a chi vende per primo | «Osservato» distinto da «consegnato»: il valore dell'esploratore nasce nel ritorno | La perdita alla morte come regola di sistema (D112) |
| Minecraft, mappe [S] wiki | La mappa è un oggetto; le copie restano vive; una mappa bloccata è congelata | Copia viva contro copia congelata: una mappa venduta è un'istantanea | Nessuna data |
| Valheim, tavolo del cartografo [S] | «Registra» e «leggi»: la fusione è un atto esplicito in un luogo | L'archivio di un luogo dove si deposita e si legge | La fusione perde chi ha visto che cosa |
| Sunless Sea, rapporti di porto [S] wiki | L'informazione è un oggetto che si porta e si consegna | Il sapere come cosa che si porta | L'oggetto è vuoto: è solo valuta |
| Foundry VTT, Kanka, World Anvil, Fantasy Grounds [P] documentazione | Permessi sull'intero documento o sì/no; «mostra una volta» distinto dal permesso; un nome di ripiego per chi non è identificato | «Mostra una volta» (§3.7); il nome di ripiego per il grado «esiste» | Nessuno ha gradi per campo, data o valore visto |

Gli schemi che ricorrono:
1. **Sapere come riga per osservatore** contro **sapere come oggetto**. La riga risponde a «che cosa so»; l'oggetto a
   «che cosa posso dare, perdere, vendere». Chi vuole il commercio finisce per avere entrambi: per questo A5 (§3.3)
   affianca la memoria e non la sostituisce.
2. **Abbassare il livello e buttare il valore** contro **tenere il valore vecchio con la data**. Per un gioco con i
   presenti sfasati regge solo il secondo.
3. **Il falso come valore mostrato**, con la verità accanto solo per chi conduce.
4. **La fusione come atto esplicito**, mai automatica.
5. **Il Master che rivela e vince su tutto** esiste solo negli strumenti da tavolo, e lì nessuno registra quando e con
   quale valore.

Non coperto dalla ricerca, da dire per onestà: Shadow Empire (solo forum), Civilization e lo scambio di mappe,
Subterfuge, Forbidden Lands, Ultraviolet Grasslands, i MUD con «ricorda chi si è presentato», la tesi di Ryan su Talk
of the Town (non scaricabile), Diplomacy e Hanabi (solo a memoria). Nessuna conclusione di questo studio poggia su di
loro.

---

## 6. Le contraddizioni e come si sciolgono (TRIZ)

| # | Contraddizione | Principio | Come si scioglie |
|---|---|---|---|
| T1 | **Ricordare tutto** (il giocato, il garante, la mappa) **e restare leggeri** | Separazione nel tempo; azione parziale | Si scrive solo quando ciò che si vede cambia, e uno scontro scrive alla fine (§3.4). Sotto la frontiera resta l'ultima riga per terna (§3.5) |
| T2 | **La verità è una** e **ognuno crede una cosa diversa** | Separazione nello spazio | Tre posti: il mondo (vero), la visione (quanto se ne legge), la memoria (ciò che è arrivato). Vero e falso si calcolano dal confronto, non si salvano |
| T3 | **Il Master rivela** (vince su tutto, D354) **e il sistema calcola** (D10) | Separazione per condizione | Nello strato 1 il Master vince, come oggi. Nello strato 2 il Master aggiunge righe marcate come sue e non tocca quelle scritte dal sistema |
| T4 | **Chi conduce deve poter dire qualunque cosa** e **non deve poter riscrivere ciò che un PG sa** (anti-LLM) | Il contrario; trasformare il danno in vantaggio | Non si impedisce di scrivere: ogni scrittura è un fatto visibile. La memoria cresce soltanto; una correzione è una riga nuova con autore e ora reale; il giocatore vede «corretto dal Master». Un LLM che conduce può mentire a un PG, non cambiare il suo passato |
| T5 | **Vedere adesso** e **presenti sfasati**: «adesso» non è lo stesso per tutti | Separazione nel tempo | Due ore su ogni riga: quando il fatto vale e quando lo si apprende. La visione letta al presente del PG, non all'ora del server (L15) |
| T6 | **Un'informazione si copia gratis** e **deve avere un valore** (il mercato) | Passare a un'altra dimensione | Il valore non sta nel numero di copie ma in grado, freschezza e fonte, che una copia non migliora: non supera il grado dell'origine e porta l'età con sé |
| T7 | **Registrare tutto ciò che si legge** e **«pochi contatti, tutti significativi»** (D542) | Estrazione | La memoria registra; l'avviso di contatto resta un filtro sopra, con le regole di D542 |
| T8 | **Un pezzo solo per la segretezza** (D354) e **due strati** | Annidamento | La memoria non decide chi vede: scrive solo ciò che il lettore unico ha mostrato. Il pezzo resta uno, con un registro |
| T9 | **Nessun oblio** e **informazioni che perdono valore** | Parametri che cambiano | Il ricordo non sparisce: invecchia. L'età è un dato mostrato, non un decadimento del grado |
| T10 | **Campi chiusi del motore** e **un mondo aperto** (luoghi, oggetti, regni: quali campi?) | — | **Non sciolta.** I campi sono grammatica (`models.py:85`). È la domanda M7 |

---

## 7. I principi da rispettare

| Principio | Come lo rispetta la proposta | Dove può rompersi |
|---|---|---|
| D354, un pezzo solo | La memoria non ha regole sue di accesso | Se un modulo scrivesse ricordi senza passare dal lettore |
| D112, niente eccezioni | Nessuna regola per tipo di dato: un ricordo è un ricordo. Mentire, dimenticare, degradare una voce sono concessioni o contenuti, non limiti di sistema | «Nessuna percezione scopre uno status nascosto» (D372) è già una regola per tipo: non si estende |
| D119, si chiede il pezzo che manca | I pezzi nuovi proposti sono tre, nominati: l'osservazione (entità), raccontare (operazione), il luogo come dato | «Che cosa succede se una voce è falsa» non si chiede: si descrive con i pezzi |
| D10, D30, il sistema calcola e il Master giudica | Il programma mostra grado, età e fonte; non dice quanto vale un'informazione né se una voce è credibile | Un punteggio di «affidabilità» calcolato sarebbe un giudizio: non si propone |
| D13, le richieste non bloccano | Un giocatore che racconta non aspetta il Master (ipotesi R3) | Se raccontare diventasse una richiesta, il mercato si ferma a ogni scambio |
| D26, semi provvisori | Il grado minimo che garantisce, i gradi persi raccontando, la soglia sopra cui una lettura è un ricordo: righe di `regola` | — |
| D59, i dati vecchi non si convertono | Le righe `altri` di oggi non hanno età né valore: non diventano ricordi, si ricreano | Da contare quante sono (§9) |
| D1, riferimenti per id | Osservatore, dato, chi l'ha detto, riga di origine: tutti per id | Il valore mostrato è uno stato salvato, come i resoconti (D263): contiene valori, non riferimenti |
| D263, ciò che è chiuso resta come storia | Il valore visto resta com'era anche se le regole cambiano | — |
| CLAUDE.md §3 | Entità nuova, vocabolario delle fonti e campi nuovi: si chiedono prima del codice (M1, M7) | — |

---

## 8. Le domande per l'autore

Ordinate perché una risposta ne chiuda altre. Ognuna dice che cosa cambia al tavolo e l'ipotesi che vale senza
risposta. Nessuna è decisa.

### 8.1 Il modello dei dati (prima del codice, CLAUDE.md §3)

**M1. La memoria delle osservazioni esiste come entità?** Osservatore, dato, campo, grado, valore mostrato, ora del
fatto, ora appresa, fonte, da chi.
*Al tavolo:* un PG ricorda ciò che ha visto anche quando non lo vede più, con la data accanto.
*Chiude:* L1, L2, L3, L8, L12, L14; dà la base a domanda 10 e all'effetto garante. Un «no» ferma M2–M4, M8, R2–R9.
*Ipotesi:* sì, partendo da un solo uso (il giocato al grado visto) e allargando dopo, perché non c'è un precedente che
ne provi la tenuta (§5).
**Risposta (20/12, D587):** sì.

**M2. Il valore visto si salva o si ricostruisce dalla storia del mondo?**
*Al tavolo:* salvato, una voce può essere falsa e un ricordo sopravvive a una regola cambiata; ricostruito, no.
*Ipotesi:* salvato (§3.3).
**Risposta (20/12, D587):** si salva.

**M3. Si tiene la storia dei ricordi o solo l'ultimo?**
*Al tavolo:* con la storia si può chiedere «che cosa sapeva Lyra il giorno 300», che serve al merge di chi torna
indietro; con l'ultimo solo «che cosa sa adesso».
*Ipotesi:* la storia a intervalli, potata alla frontiera come le copie dello stato (§3.5).
**Risposta (20/12, D587):** la storia.

**M4. «Saperlo da un altro» passa dalla visione alla memoria?**
*Al tavolo:* oggi chi ha saputo una cosa una volta la vede aggiornata per sempre; dopo, sa ciò che gli è stato detto,
con la data di allora.
*Ipotesi:* sì. Le righe di oggi si ricreano (D59).
**Risposta (20/12, D591):** sì.

**M5. Le righe del Master nella visione prendono un dal e un al di gioco, e si chiudono invece di sovrascriversi?**
*Al tavolo:* chi è indietro vede con ciò che gli era stato rivelato al suo giorno, non dopo; il Master vede la storia
di ciò che ha rivelato e tolto.
*Chiude:* L14, L15.
*Ipotesi:* sì, come le relazioni fra regni (D296) e come D564 per regni e luoghi.
**Risposta (20/12, D592):** sì.

**M6. Come si indica «il dato»?** Oggi la visione ha diciassette colonne, una per tipo di dato, di cui una sola piena
(`models.py:3511–3516`). La memoria le ripeterebbe.
*Alternativa:* un registro dei dati, come `portatore` per PG, PNG ed esemplari (D522).
*Al tavolo:* niente. Cambia quanto costa aggiungere un tipo di dato.
*Ipotesi:* le stesse colonne della visione, perché è la strada più economica da disfare; il registro è un riordino a
parte.
**Risposta (20/12, D587-T):** le stesse colonne della visione.

**M7. Quali cose diventano dati con campi e gradi?** Il luogo, il regno e il dominio (D308, D328), la copia di un
oggetto; e il narrativo ammette «esiste»?
*Al tavolo:* «so che a nord c'è una città, non so di chi è»; «so che Eric ha un segreto su di me, non quale».
*Ipotesi:* il luogo per primo, con i campi che servono alla mappa, e «esiste» per il narrativo; il resto quando una
campagna lo usa. I campi sono vocabolario del motore: l'elenco va approvato.
**Risposta (20/12, D595 e D596):** il luogo, in quattro parti, e «esiste» per il narrativo; il resto quando servirà.

**M8. Il nodo del viaggio nel tempo è (dato, campo, ora), senza un tipo di dato nuovo?**
*Al tavolo:* niente di visibile. Risponde a G4 (si osserva il nodo, non il socket).
*Ipotesi:* sì. Dipende dalla risposta 3 della spec («nodo e legame: sì»).
**Risposta (19/12, D575 e D579):** sì, un nodo è un'entità, che cosa se ne legge e quando.

### 8.2 Le regole del gioco

**R1. Di ciò che non hai davanti, che cosa vedi: com'è adesso o com'era l'ultima volta?** È la domanda da cui
dipendono la mappa e il valore dell'esploratore.
*Al tavolo:* con «adesso» (oggi) chi ha Percepire legge chiunque da casa sua; con «l'ultima volta» bisogna andarci, o
farselo dire.
*Chiude:* L10; orienta R2 e R10.
*Ipotesi:* finché la mappa non c'è resta com'è oggi, e il ricordo si mostra accanto. Quando ci sarà la mappa,
«esserci» diventa una condizione dell'abilità che percepisce (D112), non una regola di sistema.
**Risposta (20/12, D588):** sul presente resta com'è; il passato resta come lo si è visto, e non si sblocca mai
retroattivamente.

**R2. Quali letture diventano ricordi?** Tutto ciò che il programma mostra a un PG, o solo sopra un grado?
*Al tavolo:* se conta anche il solo nome, ogni elenco fissa il passato per i viaggiatori; se serve un grado, gli
elenchi non pesano.
*Ipotesi:* è un ricordo ciò che è mostrato dal grado «minimo» in su, più l'esistenza dei luoghi. Gli avvisi di
contatto restano quelli di D542.
**Risposta (20/12, D593):** qualunque grado, ma solo da un fatto di gioco.

**R3. Raccontare: chi lo fa, e che cosa passa?**
(a) lo fa il giocatore da sé, senza attendere il Master; (b) passa per una richiesta; (c) solo il Master, come oggi.
E il grado: uguale, o più basso a ogni passaggio?
*Al tavolo:* con (a) i giocatori si scambiano e si vendono informazioni nel programma; con (c) tutto resta a voce.
*Ipotesi:* (a); si racconta solo ciò che si ricorda (D267), allo stesso grado; i gradi persi sono una regola con
valore di partenza zero (D26).
**Risposta (20/12, D591):** (a), il giocatore da sé.

**R4. Si può mentire?**
*Al tavolo:* una voce falsa arriva senza etichetta e si scopre solo andando a vedere.
*Ipotesi:* il Master sempre. Un PG o un PNG solo con una concessione (D112); senza, racconta ciò che ricorda.
**Risposta (20/12, D591):** sì, chiunque, senza una concessione.

**R5. Una voce garantisce un fatto futuro (spec, G3)? E con quale grado minimo?**
*Al tavolo:* se la voce garantisce, basta che Erica racconti il suo futuro per renderlo difficile da impedire.
**Risposta (19/12, D578):** garantisce solo ciò che è visto da sé, a qualunque grado; una voce no.

**R6. Il «giocato» è il valore visto al suo grado (spec, domanda 10)?**
*Al tavolo:* chi ha visto «Ferito» non blocca un cambio da 40 a 38; chi ha visto 40 sì.
*Ipotesi:* sì, la stessa della spec. Senza la memoria (M1) resta l'entità, come oggi.
**Risposta (20/12, D594):** sì; ciò che si è toccato conta sempre, un racconto mai.

**R7. Chi ascolta vede l'età e la fonte? E fin dove risale la catena?**
*Al tavolo:* «me l'ha detto Jermaine, è del giorno 300». Se vede anche da chi l'ha saputo Jermaine, gli informatori
perdono il loro segreto.
*Ipotesi:* vede l'età e chi gliel'ha detto; il resto della catena lo vede solo il Master.
**Risposta (20/12, D591):** vede chi gliel'ha detto e il giorno dichiarato; la catena solo il Master.

**R8. Un ricordo si può perdere?**
*Ipotesi:* no. Invecchia soltanto. Se un contenuto deve far dimenticare, manca un pezzo («rimuovi un ricordo») e si
chiede allora.
**Risposta (20/12, D587):** no.

**R9. PNG e organizzazioni: chi scrive i loro ricordi?**
*Al tavolo:* un PNG testimone; l'archivio di una gilda che i membri leggono e che resta loro quando escono.
*Ipotesi:* un'organizzazione ricorda ciò che i membri le depositano; un PNG ciò che il Master gli fa vedere e ciò che
vede negli scontri a cui partecipa. Chi esce da un'organizzazione tiene ciò che ha letto.
**Risposta (20/12, D593):** come nell'ipotesi; l'archivio può contenere anche il falso.

**R10. La soglia fra lettura e furtività toglie sempre un solo grado (L11)?**
*Al tavolo:* oggi il ladro migliore del mondo si legge quasi come un passante.
*Ipotesi:* resta com'è. Se serve di più, i gradi persi diventano una formula sulla differenza.
**Risposta (20/12, D593):** resta un grado solo.

**R11. Ciò che il Master rivela è di base un permesso che dura o una notizia data una volta?**
*Ipotesi:* restano entrambi; di base il permesso, come oggi.
**Risposta (20/12, D592):** entrambi, a scelta del Master ogni volta.

Ordine consigliato: M1, R1, poi M2–M5 in blocco, R6 e R5 (chiudono domanda 10 e G3–G4 della spec), R3–R4 (lo scambio),
M7 (la mappa), il resto.

---

## 9. Verifiche nel codice e cose da misurare

Verifiche:
1. **Dove si «mostra».** `Lettore.grado` è chiamato sia per calcolare sia per mostrare (`vista_scontro`,
   `visione.py:501`): trovare tutti i punti in cui un'uscita va a un giocatore (i moduli che la usano sono 29) e
   stabilire se esiste un punto solo in cui agganciare la scrittura.
2. **L15.** Scrivere un test: un PG indietro, una passiva «percepire» presa dopo il suo presente; che cosa vede? E
   con un'organizzazione in cui è entrato dopo?
3. **Il valore mostrato a ogni grado.** Per ogni campo, che cosa esce a «minimo» (la fascia: `fasce_vita`,
   `visione.py:533`) e se è una forma stabile da salvare.
4. **Le righe `altri` esistenti.** Contarle su una copia del DB vero (mai sul DB vero): se sono zero, M4 non costa
   nulla.
5. **La fine di uno scontro.** Se alla chiusura è disponibile ciò che ogni partecipante vedeva di ciascun altro.
6. **`tocco_tempo` derivabile.** Se gli avvisi di contatto da lettura (D481, D542) si possono calcolare dalla memoria
   senza cambiare i test esistenti.
7. **Le regole di «parte» del narrativo** (`_narrativo`, `visione.py:422–469`): sono sette rami per tipo di dato.
   Con M7 crescerebbero: valutare se diventano dati dei moduli.
8. **I legami della mappa** (`Legame`, `models.py:485`): sono già «ciò che un PG crede» senza data di gioco. Vedere se
   sono un caso della memoria o restano un pezzo a parte.

Da misurare:
- quante osservazioni nascono in una sessione vera con la regola «solo se cambia» (la stima di §3.4 è a tavolino);
- il costo di scrivere durante una lettura, sulla pagina più pesante (la scheda di uno scontro);
- quante righe restano dopo la potatura alla frontiera;
- quanti dati diversi un PG vede in una sessione: è la dimensione vera della sua mappa.
