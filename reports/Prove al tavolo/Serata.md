# Prova al tavolo: una serata qualunque

Data: 4 dicembre 2026. Ramo `main` a `547a77b` (revisione 0096).
Tutto è passato dall'API vera (`TestClient(app.main.app)`) su un DB nuovo, nella cartella di prova
(`…/scratchpad/prova_serata/prova.db`, creato con `app.seed.reset()`). Il DB vero e i file del repository non sono
stati toccati. Le chiamate fatte sono 312, registrate una per una in `…/prova_serata/log.txt`.

Nota sull'ambiente: `STATISFY_SECRET=prova` viene rifiutata all'avvio («serve una chiave casuale di almeno 32
caratteri»). Ho usato una chiave lunga e di prova.

**Il tavolo.** Il Master è `master`. I tre giocatori hanno creato i loro PG con la creazione guidata
(`POST /api/characters`):
- Brann, guerriero, di giocatore1 (id 7);
- Lyra, maga, di giocatore2 (id 8);
- Aldo, chierico di Luxor, di giocatore3 (id 9).

Tutti partono dal regno di Valeria. I nemici sono la specie Lupo grigio (livello 3, Comune) e il Capobranco
(livello 5, Raro).

---

## 1. Che cosa ha funzionato

- **Creazione del PG.** Una chiamata sola: il PG nasce con la classe, le risorse piene e l'equipaggiamento della
  classe nella borsa.
- **Gesto unico fuori dagli scontri.** Le tre azioni hanno dato stima e applicazione chiare, con il costo pagato e lo
  storico scritto:
  - la pozione di Brann: «Brann recupera 80 HP», `consumata: true`;
  - l'Analisi di Lyra su un PNG;
  - il miracolo Cura di Aldo, con la potenza spiegata nei passi: «potenza 53 (50 + 0,1 × Fede 30) = 53».
- **La visione.** Dopo l'Analisi, Lyra vede il Capitano Orsino «intero». `visione/spiega` dice il perché:
  «L'ha analizzato: lo vede intero finché dura «Rivelato»». Nello scontro un giocatore vede i compagni con la vita
  esatta e i nemici solo a parole («Gravemente ferito»), con `vista` per ogni campo.
- **Lo scontro.**
  - L'ordine d'iniziativa è scritto nel registro.
  - Chi è a terra salta il turno da solo.
  - Uno status messo dal Master a metà scontro dalla rotta degli status (Sanguinamento su un lupo) agisce alla
    prossima azione: «Sanguinamento su Lupo grigio B… subisce 10 danni», poi «Terminati…».
  - «Esce dallo scontro» (la fuga del Capobranco) funziona.
  - «Uno schieramento non ha più combattenti in piedi» avvisa la fine.
- **Annulla.** Quattro passi indietro riportano Lyra da 0 a 280 HP, anche sulla scheda. Riportano indietro anche
  l'orologio (8.640.006 → 8.640.000).
- **Dopo lo scontro.**
  - Il dado del bottino (`drop-profile` e `drop-roll`) funziona.
  - `oggetti/dai` e lo scambio fra giocatori (`…/oggetti/{id}/passa`) funzionano.
  - La regola della morte su un livello 1 dà `protected: true` e il respawn al 50%.
- **Il tempo.**
  - `tempo/avanza` rigenera e scala gli status.
  - Il riposo con `char_ids` e `muove_orologio:false` fa quello che dice.
  - Il diario prende la data di gioco, anche retrodatata o futura.
  - Gli inneschi scattano quando l'orologio li raggiunge e tornano a «non scattati» se l'orologio torna indietro.
- **Le sessioni.** `POST /api/campaign/session` apre la 16 all'ora di gioco attuale. La porzione «sessione ultima»
  si legge.

---

## 2. Bug (con riproduzione)

### B1. La Cura su un alleato a terra cura chi la lancia, senza dirlo
Scontro in corso, Brann (p7) a 0 HP, è il turno di Aldo:
```
POST /api/scontri/{sid}/azione {version, attore:"p9", abilita:"ist:5" (Cura), bersagli:["p7"]}
→ 200 eventi: ["Aldo usa Cura su Brann.", "Aldo recupera 0 HP. HP 340."]
   (il round dopo: "Aldo usa Cura su Brann.", "Aldo recupera 25 HP. HP 340.")
```
- **Atteso:** la cura va a Brann; oppure, se un PG a terra non si può scegliere, un 422 come per i nemici. Un lupo
  che attacca Lyra a terra riceve infatti `422 «Lyra è a terra: non può essere scelto come bersaglio.»`.
- **Reale:** il bersaglio diventa in silenzio chi lancia. La riga dice anche «su Brann», quindi il tavolo crede che
  Brann sia stato curato.

### B2. La ricarica presa fuori dallo scontro entra nello scontro nuovo
```
POST /api/gesto {chi: pg 7, abilita:"ist:2" (Attacco Possente, ricarica 3 turni), bersagli:[voce Manichino], modo:"applica"} → 200
POST /api/scontri {pg_ids:[7,8,9], creature:[…]} → 200
POST /api/scontri/{sid}/azione {attore:"p7", abilita:"ist:2", bersagli:["n1"]}
→ 422 «Attacco Possente è in ricarica (3 turni).»   (al round 2: «(2 turni)»)
```
- **Atteso** (API.md, scontri): «Uno scontro nuovo comincia senza ricariche a turni per chi entra (scelta 3660)».
- **Reale:** la ricarica della scheda (D226, una sola ricarica) resta. La regola scritta e il comportamento non
  coincidono, e va deciso quale delle due vale.

### B3. La specie non dà le sue abilità agli esemplari nello scontro
```
POST /api/catalogo/creature {nome:"Capobranco", livello_base:5, rarita:"raro",
     concessioni:[{oggetto_id: <Morso>, vincolata:true}, {oggetto_id: <Ululato paralizzante>, vincolata:true}]} → 201
     (la voce mostra «Morso (skill) · finché ha la fonte», «Ululato paralizzante (skill) · finché ha la fonte»)
POST /api/scontri {…, creature:[{creatura_id: 386, count:1, size:"Media"}]}
→ combattente n3 Capobranco: abilita = ["Attacco"]
```
- **Atteso** (API.md, Bestiario): «`concessioni`… le abilità… che la specie dà ai suoi esemplari».
- **Reale:** il Capobranco ha solo l'attacco base. Il Master non ha potuto usare l'Ululato e i lupi non hanno potuto
  mordere con la loro abilità.

### B4. La Fede data da un dio non conta finché il PG non ha la riga della statistica
```
POST /api/catalogo/statistiche {codice:"FED", nome:"Fede", flags:["fede"]} → 201
PATCH /api/catalogo/dei/23 {statistiche:[{statistica_id:380, valore:30, vincolata:true}]} → 200, note: []
POST /api/devozione/pg/9 {dio_id:23} → 201, note: []; devozioni[0].statistiche: «FED +30 · finché ha la fonte»
GET /api/characters/9 → stats senza FED; abilita Cura: potenza {fede: 0, valore: 50}
```
- **Workaround:** il Master manda l'elenco intero `stats` con una riga FED a zero (`PATCH /api/characters/9`). Solo
  allora la potenza diventa `{fede: 30, valore: 53}`.
- **Atteso:** la Fede del dio vale per il devoto. Se serve la riga, la devozione la aggiunge, o almeno lo dice in
  `note`.
- **Reale:** la scheda dice «FED +30» e il miracolo usa 0, senza nessun avviso.

### B5. La riga del bersaglio sulla scheda non dice l'esito
Dopo `Aldo usa Cura su Brann` (gesto fuori dallo scontro), il registro della scheda di Brann ha
«T1 · Aldo usa Cura su Brann.» ma non «Brann recupera 53 HP». Quella riga sta solo nel registro di Aldo. Il
giocatore di Brann non legge quanto ha recuperato.

### B6. Documentazione: il giocatore vede i PNG fra i bersagli del gesto
API.md dice: «Un giocatore: `chi` = i suoi PG; `bersagli` = PG ed esemplari (non i PNG)». Invece
`GET /api/gesto/entita?come=7` di giocatore1 elenca Marta, Orsino e Teodoro. Il giocatore può anche colpire un PNG
amico: `POST /api/gesto` con Attacco di Brann su Fra' Teodoro risponde 200. Al tavolo il comportamento attuale è
utile (l'Analisi su un PNG), ma la documentazione va allineata.

---

## 3. Attriti per un tavolo vero

**Preparare la prima serata costa al Master circa 20 chiamate di catalogo prima che qualcuno possa agire.**
- Le classi promettono un'abilità nella descrizione («Abilità iniziale: Attacco Possente…», «Dardo Magico…»,
  «Cura Minore…») ma concedono solo oggetti. Un PG appena creato ha `GET /api/characters/7/abilita → {abilita: []}`.
- Il catalogo di partenza ha un solo miracolo (Cura) e nessuna skill da combattimento.
- Il bestiario è vuoto.
- Ho dovuto creare io, una per una:
  - Attacco Possente, Dardo Magico, Analisi, Morso, Ululato, Sorso curativo;
  - le due specie;
  - la pozione e il suo uso;
  - la statistica Fede.
- Poi ho dovuto assegnare ogni abilità al suo PG.

**I gruppi non seguono il tavolo.**
- I PG nuovi non entrano in nessun gruppo: il Master deve crearne uno.
- `GET /api/tempo/contesti` propone come portatori Kelvin, Eric, Corax… (il primo gruppo), non i tre al tavolo.
- `POST /api/forge/party/rest {}` (il «Riposo del gruppo» senza scelta) ha fatto riposare Kelvin, Eric, Corax,
  Deniel, Connor e Dante, e ha spostato l'orologio di 8 ore per tutti. Fuori dagli scontri non c'è un «Annulla».
- `GET /api/forge/board` mostra tutti e nove i PG come `party`.

**Lo scontro.**
- La scala delle creature non regge il livello 1. Il Capobranco (livello 5, Raro) ha 3.780 HP. Il suo attacco base:
  «Lyra subisce 1.257 danni fisico. HP 0.» (Lyra ne ha 280), poi «Brann subisce 1.067». Un lupo di livello 3 ha
  100 HP. Senza la stima prima dell'incontro, il Master lo scopre al primo colpo.
- «Annulla» non dice che cosa annulla. Ogni passo scrive solo «Master: ultima azione annullata.», e per tornare
  prima del colpo del Capobranco sono serviti 4 passi: fine turno ×3 e l'azione. Il Master va alla cieca, e i
  giocatori vedono sparire le righe senza spiegazione.
- Il giocatore non trova lo scontro sulla scheda: il registro del PG non riceve le righe dello scontro. Dopo la
  chiusura, la scheda di Brann finisce ancora con «Manichino subisce 27 danni».
- Una ricarica fuori dagli scontri si misura in turni: dopo il gesto, `stima` risponde 422 «in ricarica (3 turni)»
  invece di dare la stima con un avviso.
- Non c'è nessuna reazione: nessuna classe di partenza ha un'abilità a reazione, quindi la finestra non si è mai
  aperta.
- Uno status messo durante il turno del portatore perde subito 6 secondi alla fine di quel turno. Il Sanguinamento
  da 18 s ha colpito 2 volte, non 3.

**Il dopo scontro.**
- **L'EXP.** Uno scontro aperto con `POST /api/scontri` (senza incontro della Forgia) non ha una chiusura con l'EXP.
  Il Master ha scritto `exp_pct` a mano su ogni PG.
- **Il bottino è testo.**
  - Va ribattuto a mano quello che lo scontro già sa: `drop-profile` vuole nome, livello, rarità, taglia e numero
    delle creature.
  - Il risultato («Oggetto Comune (Materiale raro)», «2× Materiali di lupo grigio») non esiste nel catalogo. Il
    Master ha creato «Pelle di lupo grigio» e poi l'ha data.
  - Gli esemplari morti hanno borse vuote (`GET /api/oggetti/creatura/1 → istanze: []`).

**Che cosa il Master deve ricordare fuori dall'app.**
- Chi è a terra dopo lo scontro: Brann resta a 0 HP, senza `death`, finché il Master non lo decide.
- Che il Capobranco è fuggito ed è vivo: resta fra i portatori, senza un segno nel calendario.
- Che la porzione «sessione ultima» cambia sessione: dopo `POST /api/campaign/session`, la porzione «Serata 16»
  legge la 17.

**Il riassunto della sessione non racconta la sessione.** La lettura della porzione della sessione 16 contiene le
relazioni fra regni, le missioni e le reputazioni di Kelvin del seed. Non contiene niente della serata: lo scontro,
la morte di Brann, il miracolo, il bottino, le pagine di diario. Il diario non è un genere del calendario. Contiene
anche la «Sessione 15», perché le due sessioni cominciano alla stessa ora.

**La sessione non si chiude.** Esiste solo «apri la prossima». La 16 finisce quando nasce la 17.

**Varie.**
- Gli HP restano con i decimali sulle schede («hp: 218.4», «313.6»).
- `GET /api/png` risponde 404 (la sezione PNG ha altre rotte): non è un problema, l'ho segnato solo per chi esplora.

---

## 4. Il tempo asincrono: che cosa permette l'app e dove si rompe

**La situazione.** Alle 10:00 dell'11 Quarto mese (T0 = 8.676.024) Brann va al mercato da solo per un giorno, mentre
Lyra e Aldo restano due ore alla locanda. Ho preparato:
- su Fra' Teodoro uno status «Rivelato» di 12 ore;
- un innesco di Brann a T0+20h, «Il fabbro ha finito la spada di Brann»;
- un evento del mondo a T0+6h, «Fiera di Valeria».

### Via A: «il tempo passa solo per Brann» (`tempo/avanza` con `muove_orologio:false`)

| passo | chiamata | che cosa succede |
|---|---|---|
| A1 | `tempo/avanza {char_ids:[7], secondi:86400, muove_orologio:false}` | Brann rigenera (`hp +270`). L'orologio resta a T0. `inneschi: []`: il suo fabbro, a T0+20h, **non scatta** nel suo giorno. |
| A2 | gesto di Brann nel suo giorno | La ricarica (18 s) parte **dopo** il giorno vissuto. Nessuno la farà più scalare: a fine serata Brann ha ancora `turns: 1, secondi: 6`. |
| A3 | scontro del solo Brann contro un lupo | I round spostano **l'orologio di tutti**: +12 s anche per Lyra e Aldo (D261). |
| A4 | Brann va da Teodoro | Il PNG vive fino all'orologio, non fino al giorno di Brann: «Rivelato» ha ancora 43.188 s. Per Brann, 24 ore dopo, è ancora rivelato. |
| A5 | diario di Brann con `ora_gioco: T0+86400` | Accettato e datato «12 Quarto mese · 10:00». È l'unico posto in cui il presente di Brann esiste, ed è un testo. |
| A6 | `GET /api/calendario?pg_id=7` | `adesso` = «11 Quarto mese · 10:00», lo stesso per tutti. |
| A7 | `tempo/avanza [8,9] 7200` | L'orologio va a T0+2h. Teodoro: 35.988 s. |
| A8 | `tempo/avanza [8,9] 79200` (per raggiungere Brann) | Solo ora scatta «Brann: Il fabbro ha finito la spada», insieme alla fiera. Il Master lo riceve quando Brann ha già finito la sua giornata. |
| A9 | sessioni | La sessione 16 non sa che Brann ha giocato un giorno in più. |

**Che cosa regge la via A.** Le risorse e gli status sulla scheda di Brann, a patto che il Master ricordi:
- di non includere Brann nei passaggi di tempo degli altri;
- che Brann è avanti di un giorno.

L'app non lo registra da nessuna parte.

**Dove si rompe:**
1. gli inneschi di Brann seguono l'orologio comune, non il suo;
2. uno scontro di Brann muove il tempo di tutti;
3. ciò che Brann fa dopo il suo passaggio di tempo (ricariche, status nuovi) resta congelato;
4. PNG ed esemplari che Brann incontra sono al presente della campagna, non al suo;
5. calendario e visione leggono tutto all'«adesso» comune.

### Via B: «sposto l'orologio avanti per Brann, poi lo riporto indietro» (`PUT /api/tempo/orologio`)

| passo | che cosa succede |
|---|---|
| B0–B1 | L'anteprima non dà avvisi. Dopo il salto, il Master vede scattare insieme la fiera e il fabbro (giusto per Brann). |
| B2 | Brann non rigenera: il salto non è tempo vissuto. Il Master deve fare anche `avanza` per lui. |
| B3 | Teodoro, letto a T0+24h: nessuno status. Se Brann si limita a guardarlo, la lettura non salva. |
| B4 | Indietro a T0: gli inneschi tornano a `scattato: 0` e spariscono dagli avvisi. Se il Master non li ha registrati, li perde fino al prossimo passaggio. |
| B6 | Lyra e Aldo da Teodoro a T0+2h: «Rivelato» 36.000 s. Corretto, **perché Brann l'aveva solo guardato**. |
| B8–B9 | Se invece Brann **agisce** su Teodoro nel suo giorno (`gesto` Attacco su `npc 3`, 200), il tempo vissuto da Teodoro si salva. Tornati a T0, Teodoro non ha più «Rivelato» per nessuno: per Lyra e Aldo, a due ore dall'inizio, le 12 ore sono già finite. |

**Dove si rompe la via B.** Basta un'azione di Brann sul mondo «nel suo futuro» perché quell'entità resti nel
futuro per tutti. D388: «L'orologio che torna indietro non toglie il tempo vissuto». Restano indietro anche:
- gli avvisi già visti;
- le scadenze, se ci fossero state missioni aperte, come dice l'anteprima.

Il salto avanti e indietro è anche fragile per il Master, perché è una sequenza di passi da non sbagliare:
1. sposta l'orologio avanti;
2. fai vivere il tempo a Brann;
3. gioca;
4. registra gli avvisi;
5. riporta l'orologio indietro;
6. ricordati che Brann è avanti.

**In sintesi.** L'app permette al Master di far vivere a un PG un tempo che gli altri non vivono, per le sue risorse
e i suoi status. Non permette che quel PG abbia un **suo presente**: inneschi, scontri, PNG, calendario, visione e
sessioni conoscono un orologio solo. Ogni divergenza resta nella testa del Master.

---

## 5. Raccomandazioni, dalla più utile per la prossima serata

1. **Un tavolo che sa chi gioca.** Il gruppo della sessione aperta dovrebbe essere quello proposto ovunque: riposo,
   tempo, plancia, candidati dello scontro. I PG nuovi dovrebbero entrarci alla creazione. Oggi il riposo «di
   default» ha toccato sei PG assenti e spostato l'orologio di 8 ore, senza un modo di tornare indietro.
2. **Correggere i tre bug che falsano il combattimento:**
   - B1: la cura su chi è a terra va a chi la lancia;
   - B3: le abilità della specie non arrivano agli esemplari;
   - B2: la ricarica fuori dallo scontro entra nello scontro, contro la regola scritta.
   Con questi tre bug, cure e mostri non fanno quello che il Master ha preparato.
3. **Un contenuto di partenza giocabile.** Le classi di creazione dovrebbero concedere davvero l'abilità che
   promettono. Servono qualche specie di base e la Fede che vale per il devoto (B4). Oggi la prima serata chiede
   circa 20 chiamate di catalogo prima del primo gesto.
4. **Chiusura dello scontro con EXP e bottino veri.** Uno scontro dovrebbe avere la stessa chiusura degli incontri
   della Forgia: EXP ai partecipanti e il profilo di drop preso dai suoi esemplari. Il bottino dovrebbe essere fatto
   di oggetti del catalogo da dare con un clic. Anche «Annulla» dovrebbe dire che cosa annulla.
5. **Una lettura della sessione che racconti la serata.** Nella porzione della sessione dovrebbero entrare lo
   scontro (apertura e chiusura), le morti, le pagine di diario datate e gli oggetti passati di mano. Senza il seed
   di prima: la 16 non dovrebbe contenere la 15. Oggi il Master non ha un «che cosa è successo stasera» e lo tiene
   a mente.

Il tempo asincrono resta fuori da questa classifica: è il punto aperto «in pausa, con l'autore». La sezione 4 dice
con esattezza dove l'app di oggi si ferma.
