# Prova al tavolo: crescita del personaggio e studio fra le sessioni

Data: 4 dicembre 2026. Prova fatta sull'API vera (`fastapi.testclient.TestClient(app.main.app)`) con un DB nuovo nella
cartella di lavoro (`seed.reset()`), come Master (`master`) e come giocatore (`giocatore1`). Il DB reale e i file del
repository non sono stati toccati. Tutte le chiamate stanno nel registro della prova
(`C:\Users\giuse\AppData\Local\Temp\claude\s\637024191879\scratchpad\prova_crescita\log.txt`).

Il PG della prova: **Nerina**, maga creata dal giocatore (`POST /api/characters`, classe Mago, Accademia di Traysimos).

---

## 1. Che cosa ha funzionato

- **D66 rispettato.** Tre usi registrati a mano su Aqua (`POST /api/abilita/istanze/2/usi`): `usi` passa a 3, grado e
  percentuale restano `1 · 0%`. L'uso dal giocatore di un'abilità senza meccanica dà un 422 chiaro.
- **Avanzamento del Master.** `POST /api/abilita/istanze/2/avanza {"punti":250}` porta Aqua da I 0,3% a III 50,3%, con
  `passi` grado per grado. Anche i decimali funzionano (`0.3` = un uso in combattimento secondo la Progressione).
- **Prestito, blocco e insight (D88, D89) tornano con i numeri di D89.**
  - Prestito (titolo «Benedizione delle Maree», Aqua VI vincolata): `+10` punti a grado III → `cambio 4.096`, 50,3% → 91,26%.
    Tolto il titolo, la barra personale riappare com'era.
  - Blocco (status «Sigillo della Siccità» con `blocco: {abilita_id: 83, grado: 1}`): `+10` → `cambio 0.3906`, 91,26% → 95,17%.
  - Insight «ricevuto» (titolo non vincolato, Aqua II mentre era III 95,17%) → IV 36,04%; insight «percorso» (Aqua V
    mentre era IV 36,04%) → `punti 136.04`, V 85,03%. Ogni insight apre un avviso leggibile per il Master.
  - Il giocatore sceglie da solo `separa` (201): Aqua IV 36,04% torna com'era e nasce Aqua V 0% a parte.
- **Il Grado X apre da solo la richiesta di specializzazione** (D2, D32, D139): `avanza {"punti":60}` sull'istanza a
  IX 50% → `richiesta_id: 4`, autore `sistema`, destinatario il giocatore, testo che spiega cosa succede.
- **Il ramo «Aqua: Flusso» come evoluzione**: il giocatore lo propone (`POST /api/richieste-abilita/evoluzione` con
  `nuova`), il Master accetta e nasce la skill nel catalogo, sotto Aqua, al grado I, con i suoi gradi fino a X.
- **Incantesimo proposto fra le sessioni** (`POST /api/tickets/incanti`), accettato con modifiche (nome e livello),
  entra al **Grado I · 1%** come dice il canone. La variante del giocatore sul proprio incantesimo si propone (201).
- **Routine R-1**: proposta del giocatore → richiesta «routine» → accettata → `PUT /quando` ricorrente → agenda con i
  blocchi. Cambiare il nome è libero; cambiare i passi la rimette in `proposta` e apre una richiesta nuova (D390).
- **Permessi** coerenti e con messaggi in italiano (vedi §6).

---

## 2. Bug (riproduzione esatta)

### B1. Accettare «con modifiche» un incantesimo cambiandone il livello non ricalcola costo e ricarica

1. Giocatore: `POST /api/tickets/incanti` con «Corrente Guida», Aqua, `level: 2` → contenuto con
   `livello_lancio: 2`, `costi: [{risorsa: "voce:9", valore: 60}]`, `cooldown: {valore: 1}`.
2. Master: `POST /api/tickets/6/decisione {"esito":"accettata_modificata","contenuto":{...,"nome":"Corrente del Flusso","livello_lancio":3}}` → 200.
3. `GET /api/richieste-abilita/6/contesto` → `["Livello di lancio","3"], ["Costo e ricarica","60 MP · ricarica 1 turni"]`, `avviso: ""`.
   `GET /api/characters/7/abilita` → `livello_lancio: 3, costi: [{"risorsa":"MP","valore":60.0}]`.

- **Atteso** (Magic.txt, «Il livello richiesto»): con L = 3 il mana è 10 × 3 × 4 = **120** e la ricarica è ⌈3/2⌉ = **2**
  turni; oppure almeno un `avviso` che costo e ricarica sono rimasti quelli del livello 2.
- **Effettivo**: 60 MP e 1 turno, senza avviso. Il Master che al tavolo alza il livello per bilanciare in realtà
  rende l'incantesimo più conveniente. (Minore: «1 turni».)

### B2. Il Mago nasce senza il Dardo e senza sfera, mentre la classe e il Grimorio lo promettono

`POST /api/characters` (classe Mago) → `abilita: [(1,'Incantatore','passiva',1,0)]`. Nel catalogo non c'è nessun
incantesimo (`GET /api/abilita`: solo All In, Incantatore, Protezione dal backlash, Re dei Giochi). La classe dice
«Abilità iniziale: Dardo Magico (20 MP, ricarica 1 turno)»; l'oggetto Grimorio Basilare dice «Dardo Magico + 2 slot
liberi». Il canone (Magic.txt, Creazione personaggio) dice **Dardo arcano**, sfera Vis.

- **Atteso**: il PG mago riceve il Dardo arcano (e la conoscenza di Vis a un grado iniziale), o la classe non lo promette.
- **Effettivo**: un testo che promette un'abilità che non esiste, con due nomi diversi (Magico/arcano).

### B3. Il giocatore deve indicare `contesto_id` per una routine, ma non può leggere i contesti

`GET /api/tempo/contesti` come giocatore → **403** «Operazione riservata al Master.» Eppure `POST /api/routine`
richiede `contesto_id`. Ho dovuto leggere gli id come Master (Meditazione = 7). Nel frontend (`frontend/src`) non c'è
ancora nessuna schermata delle routine, quindi oggi un giocatore non può scriverne una da solo.

---

## 3. Attriti per il tavolo

- **Due richieste per un solo concetto.** Al Grado X di Aqua il giocatore vuole «la teoria del Flusso». Il programma
  apre la **specializzazione** (che può concedere solo una passiva o un'attiva, senza gradi) e accetta a parte
  un'**evoluzione** (un ramo skill, con i gradi). Al tavolo ho dovuto usarle tutte e due: la passiva «Sensibilità
  alle correnti» per la specializzazione e il ramo «Aqua: Flusso» per la teoria. Il giocatore non capisce quale delle
  due sia la teoria.
- **Lanciare «con la teoria» peggiora il lancio.** Il ramo compare nel paradigma degli incantesimi di Aqua, ma è al grado I:
  `anteprima {"nodi":[5]}` → `"Overcast: Aqua grado 1, sotto il livello richiesto 3 (scarto 2)"`; il lancio vero ha
  dato `Backlash! ... gravità 8, Backlash minore`. Con il nodo Aqua X lo stesso incantesimo non rischia nulla. Il
  programma non dà a chi «usa la teoria» nessun motivo per farlo: chi la studia viene punito.
- **L'avanzamento non dice perché.** `POST /avanza {"punti":15,"motivo":"Ha spiegato come il mana scorre..."}` → 422
  «motivo: campo non ammesso». La discussione con cui il giocatore ha convinto il Master (D392) resta nei messaggi di
  un ticket ormai chiuso, staccata dai punti che ha prodotto.
- **Il contesto della specializzazione dice «usata 0 volte».** Gli usi stavano sull'istanza di Aqua di prima del
  `separa`; l'istanza che arriva a X ne ha 0. Il Master che deve definire la specializzazione «in base all'uso» (D2)
  non vede l'uso.
- **La crescita naturale non rallenta con il grado.** Senza prestito o blocco il cambio è sempre 1: ogni grado costa
  100 punti, dal I al X (`avanza 250` = due gradi e mezzo da I a III). `rapporto_gradi` pesa solo su insight, prestito
  e blocco. La «Progressione tipica» (24 mesi per arrivare a X) e la tabella dei guadagni (+0,3% per uso, +0,1% per ora
  di pratica) stanno solo nella testa del Master: nessuna rotta converte `usi` o ore di studio in punti proposti.
- **Righe senza significato sulla scheda.** Le passive («Incantatore», «Sensibilità alle correnti») arrivano con
  `grado: 1, x: 10, padroneggiata: false`, come se avessero un percorso.
- **Il prestito mostra due righe di Aqua**: l'istanza personale (III, `barra_nascosta: true`) e la riga del livello
  concesso (VI 0%, con `personale: {grado 3, pct 91.26}`). Il giocatore vede comunque il proprio progresso nell'API,
  anche se D89 dice che la barra «non si vede» (vale solo se la UI la nasconde).
- **Meditazione non rigenera il mana.** Quattro ore di studio della maga in Meditazione: `recuperato: {}`, MP 250/310.
  Il contesto ha solo la rigenerazione del KI.
- Preparazione della prova: `STATISFY_SECRET=prova` è rifiutata (servono 32 caratteri); ho usato una chiave più lunga.

---

## 4. Differenze fra canone e app

| Canone | App |
|---|---|
| D392 / Progressione: la teoria «è la specializzazione di fine ciclo (D32), **con i suoi gradi**» | La specializzazione concede solo passive o attive: `accettata_modificata` con `nuova.tipo: "skill"` → 422 «il tipo è «passiva» oppure «attiva»». I gradi li ha solo il ramo dell'evoluzione |
| Magic.txt: incantesimo consolidato «scrivendolo in uno slot del grimorio (subito, senza pratica)» oppure con la pratica, «Grado I all'1%» | `origin: "grimorio"` e `"pratica"` danno lo stesso risultato (I · 1%, `PCT_INCANTESIMO`). Il Grimorio è un oggetto con il testo «2 slot liberi» e nient'altro: con tre incantesimi `grimorio` accettati (Corrente del Flusso, Deviazione del Flusso, Marea Lenta) nessun limite |
| Grimorio Basilare con il Dardo arcano | Nessun Dardo nel catalogo; la classe dice «Dardo Magico» (B2) |
| Magic.txt: mana = 10 × L × (L+1), ricarica ⌈L/2⌉ | Giusti all'invio, non ricalcolati quando il Master cambia L (B1) |
| Progressione, «Vantaggi per grado»: +2% precisione, +1% danno per grado | Non applicati a una skill qualsiasi (nella Forgia ci sono solo come `weapon_grade_rows`, cioè dati). Non ho verificato se valgono per le armi |
| Magic.txt: «la teoria non avanza da sola, il giocatore ricava incantesimi o teorie nuove» | Un incantesimo dichiara solo le **sfere**; non c'è modo di dire che deriva dalla teoria «Aqua: Flusso» (vedi §5) |
| Progressione: «Mese 24+: Stile Specializzato» e i suoi prerequisiti (Spada X, reputazione, patto…) | Il ramo si apre con una richiesta, senza nessun requisito oltre il ciclo chiuso: i prerequisiti stanno solo nella decisione del Master |

---

## 5. Pezzi che mancano per «progettare il proprio percorso di studio» (D392)

Li elenco come pezzi che servono a tutto il sistema, non come casi da gestire.

1. **Una fonte che concede un'abilità con i gradi.** Oggi la specializzazione concede passive e attive; il ramo con i
   gradi nasce solo dall'evoluzione. Manca il pezzo «chi chiude il ciclo riceve un nodo con i gradi» (o la regola che
   la teoria è l'evoluzione, e la specializzazione è un'altra cosa). Questa scelta è dell'autore: D392 e D112 oggi
   dicono cose diverse.
2. **Il legame fra abilità e nodo da cui derivano.** Un incantesimo ha solo `sfere`; manca un riferimento per id del tipo
   «questo incantesimo nasce dalla teoria X», che il Master possa leggere quando concede gli avanzamenti e che dica al
   paradigma con quale nodo si lancia di solito.
3. **Il grado a cui agisce un nodo figlio.** Un ramo al grado I sotto una madre a X agisce al grado I e va in overcast.
   Manca un dato che dica a che grado agisce un nodo appena nato sotto una madre padroneggiata. Potrebbe essere lo
   stesso meccanismo del prestito (D89), con la madre come fonte.
4. **L'avanzamento come cosa che si propone, si motiva e si dà.** Manca una richiesta di decisione «avanzamento»
   (`{istanza_id, punti proposti, motivazione, allegati: incantesimi o abilità}`). Il Master la accetta, anche
   ritoccata, e il programma registra la fonte, come fa già l'insight con `fonte`/`fonte_id`. Lo stesso pezzo
   servirebbe come **ricompensa** (oggi una missione dà un'abilità, non punti su un'istanza:
   `GET /api/missioni/voci` → Aqua: Flusso `si_da: true`, niente punti) e, quando l'autore lo riprenderà, come esito di una
   routine.
5. **Il registro dello studio.** `avanza` non accetta né un motivo né una fonte; resta solo `passi`. Manca lo storico degli
   avanzamenti per istanza, leggibile anche dal giocatore («perché sono a II 40%?»), come esiste già per gli usi.
6. **La capacità di un oggetto come contenitore di abilità** (gli slot del grimorio): quante abilità contiene, quali,
   e che effetto ha l'origine «grimorio» rispetto alla «pratica». Oggi è solo il testo di un oggetto.
7. **I suggerimenti di guadagno come dati.** La tabella dei guadagni (per uso, per ora, per vittoria) potrebbe essere una
   regola del tavolo che propone i punti al Master, a partire da `usi` e dalle ore di routine. Il Master conferma, come
   vuole D66.

---

## 6. Permessi: giocatore e Master sul PG del giocatore

| Azione | Giocatore | Master |
|---|---|---|
| Creare il proprio PG | 201 | sì |
| Imparare un'abilità (`POST /api/abilita/portatori/pg/7`) | 403 | 201 |
| Avanzare / correggere grado e % (`/avanza`, `PATCH /istanze`) | 403 | 200 |
| Registrare usi a mano | no (usa l'abilità dalla scheda) | 201 |
| Usare un'abilità propria, anteprima, scelta dei nodi | 200 | sì |
| Leggere lo storico degli usi (`GET /istanze/5/usi`) | 403 | 200 |
| Leggere le regole (`GET /api/regole`, il `rapporto_gradi`) | 403 | 200 |
| Insight: `separa` / `riapprendi` | 201 / 409 se l'istanza è cambiata | sì, più `PATCH` e `annulla` |
| Insight: `PATCH /api/insight/2` | 403 | 200 |
| Proporre evoluzione, variante (incantesimo), incantesimo | 201 | anche deciderle |
| Proporre la specializzazione | 422 (la apre il sistema o il Master) | sì |
| Chiudere il ciclo a mano (`/specializzazioni`) | 403 | sì |
| Riapprendere da capo (`/abilita/4/riapprendi`) | 201, senza approvazione | sì |
| Togliere un'abilità | 403 | sì |
| Routine: creare, rinominare, pianificare, cambiare passi | sì (i passi la rimettono in approvazione) | sì, già approvate |
| Leggere i contesti per le routine | 403 (B3) | 200 |
| Vedere l'inventario da `/api/oggetti/pg/7` | 403 (lo vede nella scheda, `oggetti`) | 200 |
| `PATCH /api/characters/7 {"level":5}` | 403 «Solo il Master può modificare: level.» | sì |
| PG di un altro giocatore | 404 | sì |

Una cosa da notare: il giocatore può riapprendere da solo, senza limiti né approvazione (D62). Può quindi aprire
istanze nuove quando vuole, mentre ogni altro passo della crescita richiede il Master.

---

## 7. Routine (D390, R-1): che cosa fanno oggi

- Routine «Studio del Flusso» (Meditazione; Aqua: Flusso 2 h, Aqua 1 h), accettata, ricorrente ogni giorno per 3 h:
  l'agenda mostra 7 blocchi.
- `POST /api/tempo/avanza {"secondi":14400,"contesto_id":7}` passa sopra il primo blocco (8643600–8654400):
  `inneschi: []`, Aqua: Flusso resta `1 · 15% · 1 uso`, nessun avviso e nessuna richiesta. Il blocco passato sparisce
  dall'agenda e non lascia traccia.
- È il comportamento atteso del passo R-1: il tempo dentro un blocco (R-2) è fermo per scelta dell'autore e qui non lo
  progetto. Lo annoto solo: oggi una routine è una promessa nel calendario e non produce né usi né punti.

---

## 8. Le cinque raccomandazioni, in ordine

1. **Correggere B1**: quando il Master cambia `livello_lancio` (o le sfere) in un'accettazione con modifiche, ricalcolare
   costo e ricarica con la stessa funzione della Forgia, o almeno mostrare un `avviso`. È un bug che al tavolo cambia
   i numeri senza che nessuno se ne accorga.
2. **Chiedere all'autore che cosa è la teoria nel programma** (D392 contro D112): la specializzazione con i gradi
   (pezzo 1) oppure l'evoluzione, documentata come tale. Così il giocatore fa una richiesta sola, e il contesto mostra gli usi
   di tutto il nodo e non di un'istanza sola.
3. **Un solo pezzo «avanzamento con fonte e motivo»** (pezzi 4 e 5): una richiesta di decisione, una ricompensa e una riga
   di registro. Serve al percorso di studio, alle missioni di studio e, più avanti, alle routine.
4. **Legare gli incantesimi alla teoria e decidere a che grado agisce un nodo nuovo** (pezzi 2 e 3): oggi chi lancia
   con la propria teoria va in overcast e rischia il backlash.
5. **Sistemare l'inizio del mago e l'accesso alle routine**: il Dardo arcano nel catalogo e nella classe (B2), gli slot
   del grimorio come capacità di un oggetto (pezzo 6), e una rotta da cui il giocatore legge i contesti (B3), prima
   della schermata delle routine.
