# Rapporto del Supervisor: Prima serata, punto intermedio al turno 150 (turni 101–150)

## In breve
In questi 50 turni (21:09–23:49) la storia corre: sei scontri, una missione dopo l'altra, la corte di Lumengarde. Alfred ha ricevuto 45 ordini (52–96). Il programma ha retto due prove chieste al punto 100: il level up dall'EXP di uno scontro (ord. 68, T120) e l'oggetto con un Uso (la pozione, T107–108, T146). La fatica di Alfred scende (2,4 contro 2,7). Quella di Steve sale (2,4 contro 1,9), ma una buona parte viene dal banco (latenze di 5–10 s) e da «Butta» prima della correzione. Pesano quattro rilievi:
1. **Il testo degli oggetti non si legge.** Steve non legge mai la lettera, la mappa, il biglietto e le carte (T101, 122, 125, 135, 140, 150). Il testo esiste, ma solo nel tooltip nativo della riga, cioè nascosto (N26).
2. **Lo scontro tiene una sua copia delle risorse e degli status.** La pozione bevuta dalla scheda non arriva allo scontro (T108), il Mana diverge (T117) e il Veleno non agisce (T134). È un difetto (N27).
3. **Il giocatore non dà nulla ai PNG.** Lettera, Corone, fiala e pane passano da «Butta» o dallo «Sposta» del Master. La lista «A chi» mostra PG che Vesper non conosce (N28, N29).
4. **Le missioni affidate da un PNG.** Il pezzo c'è: «Rivela a…» del Master, poi «Me la prendo» del giocatore. Però nessuno dei due l'ha visto, e «Guarda come Vesper» nasconde proprio quel pulsante (N30).

Dopo il commit 7747b4d (turno 145): **«Butta» è chiuso** (T147). **La scheda che non si aggiorna è quasi chiusa**: in sei turni non c'è stato nessun dato vecchio. **«Passa» dell'inventario non è stato provato.** Le «Novità» sono entrate al T150 e hanno fatto solo la loro istantanea: il vero test arriva con l'ordine 97.

## Misure (turni 101–150)
| Misura | Valore |
|---|---|
| Turni / ordini ad Alfred | 50 turni (101–150) / 45 ordini (52–96). Il 95 è stato rifatto dopo la pagina bianca |
| Fatica media di Steve (1–5) / massima | 2,4 / 4 (T129 accettare la missione, T138 «Butta» e il valore degli oggetti). 21 turni a 3. 5 turni a 1, di sola scena (T102, 110, 113, 132, 148). Media T131–144: 2,9 (latenze del banco). Media T145–150: 2,2 |
| Fatica media di Alfred (1–5) / massima | 2,4 su 45 resoconti / 4 (ord. 74: Corone, EXP a mano, alias). Tre ordini a 1 (84, 88, 89) |
| Aiuti chiesti da Steve al Master | circa 7 sul programma (T101 leggere la lettera, T103 dare a Conan, T115 «25 MP» sulla pozione, T121 la mappa assente, T126 «Butta» muto, T129 accettare, T138 il valore e «Butta»). In più ci sono i suggerimenti non chiesti della regia (vedi Artefatti) |
| A↔S: trovato / costoso / nascosto / diverso / manca | circa 18 / 7 / 9 / 7 / 13 |
| N↔S: rappresentato / forzato / costoso / manca / incoerente | circa 20 / 12 / 6 / 12 / 7 |
| A↔N: allineato / sorpresa / frustrazione / oscuro | circa 35 / 4 / 7 / 5 |

I conteggi sono approssimati e contano osservazioni distinte.

## 1. Il delta fra aspettativa, narrato e strumento: i casi più forti
| Delta | Esito | Turno | Citazione |
|---|---|---|---|
| A↔S | nascosto | T101, T122 | «ho cliccato sul nome e passato il mouse sopra, e non si apre nessuna descrizione» |
| N↔S | incoerente | T108 (DB) | «pg_risorsa di Vesper a HP 209 / MP 165, ma lo stato dello scontro aperto ha ancora p7 hp 151, mp 190» |
| N↔S | manca | T103 | «Conan NON c'è, perché è un PNG» |
| A↔S | nascosto | T129 | «non riesco né a leggerla né ad accettarla» (il pezzo «Me la prendo» esiste) |
| N↔S | manca | T144 | «la scelta di «immobilizzare», «disarmare», «colpire per stordire» o «arrendersi»» |
| N↔S | forzato | ord. 96 | «Fratello Ugo in arresto … L'ho scritto nel campo «In questi giorni»» |
| A↔N | frustrazione | T116, T131 | «il +15 di Silenzio non è entrato nel tiro» |
| A↔S | diverso | T147 | «Il testo del pannello dice «non vanno a nessuno»: sembra una perdita, non una paga» |
| N↔S | incoerente | T129, T130 | «Scade «Merrow fermato o il re avvisato» … fra 7 giorni e 3 ore»: è una missione chiusa |
| A↔N | oscuro | T120 | «Evasione 11% → 1,2% (−9,8%)», mentre la scheda dà poi 11,2% |
| A↔S | manca | T138 | «Non riesco a vedere il valore degli oggetti da nessuna parte» |
| A↔N | sorpresa utile | T120 | «HP 400/400, MP 220/220»: il level up riempie le risorse |
| A↔N | frustrazione | T142 | «Colpo Furtivo che fa 17 come un attacco normale: non capisco perché costi 10 SP» |

## Rilievi
«N» indica un rilievo nuovo o rivisto in questa parte e continua la numerazione del punto 100. «conf. Nx» rimanda al rapporto del punto 100, «conf. #x» al rapporto della prima parte.

| # | Fascia | Delta | Esito | Rilievo | Evidenza (turno, «citazione») | Chi | Gravità | Frequenza | Verifica nel codice | Proposta |
|---|---|---|---|---|---|---|---|---|---|---|
| N26 | 2 (anche 1) | A↔S | nascosto | Descrizione, valore e peso di un oggetto stanno solo nel tooltip nativo (`title`) della riga dell'inventario. Steve non li vede mai, né al clic né passando il mouse. Così lettera, mappa, biglietto, carte e pane si leggono solo perché il Master li racconta, e il valore non si trova. Una parte può essere del banco: lo strumento di Steve potrebbe non catturare i tooltip nativi. Resta che un testo lungo dentro un tooltip non si legge. | T101 «nessuna descrizione»; T122 «non compare nessun testo né tooltip»; T138 «nulla compare»; ord. 69 «nessun posto per il testo da leggere» | entrambi | blocca (la trama passa dagli oggetti) | molto ripetuto (T101, 104, 122, 125, 135, 138, 140, 150) | `components/Inventory.tsx:103` (`title={dettaglioIstanza(...)}`); `lib/oggetti.ts:42-52` (descrizione, peso, valore); il server li manda al giocatore (`backend/app/oggetti.py:811-816`) | La riga dell'oggetto si apre al clic e mostra descrizione, valore e peso. Il tooltip resta per le righe brevi |
| N27 | 3 (anche 2) | N↔S | incoerente | Difetto: lo scontro tiene una sua copia di risorse e status. Le scritture fatte dalla scheda durante lo scontro non arrivano allo scontro: la pozione (+58), il Mana dopo Silenzio, il Veleno dato dalla plancia del PG, che non toglie Vita. Lo scontro si riallinea solo a una sua scrittura (ord. 59). Uno status a un nemico non si dà dallo scontro. | T108 nota DB «due copie delle risorse che non si parlano»; T117 «MP 190 (la scheda dice 165)»; T134 «400/400 dopo il turno»; ord. 52 «non c'è un punto per dare uno status a un nemico»; ord. 80 | entrambi | blocca (numeri sbagliati, correzioni a mano) | ripetuto (T108, 109, 117, 118, 134; ord. 52, 59, 80). Conf. #1 | Status presi all'avvio (`components/combat/BattleParts.tsx:136-137`). Nessun «Applica status» in `components/combat` | Una fonte sola: lo scontro legge risorse e status dal portatore, oppure si riallinea a ogni scrittura della scheda. Status applicabili dalla carta del combattente |
| N28 | 3 (anche 5) | N↔S / A↔S | manca + diverso | Il giocatore non dà niente ai PNG. «Passa» va solo ai PG, quindi per pagare un PNG si usa «Butta» («non vanno a nessuno»). Comprare costa due schermate al Master (Corone fuori, oggetto dentro). Non c'è prezzo né venditore. | T103 «Conan NON c'è»; T146 «Un pulsante «Dai» per dare Corone a un PNG»; T147 «sembra una perdita, non una paga»; T150; ord. 63 «la vendita non ha venditore né prezzo»; ord. 85 «l'acquisto si fa in due schermate» | entrambi | rallenta | molto ripetuto (T103, 113, 138, 140, 146, 147, 150; ord. 55, 63, 74, 85, 87) | Solo PG: `backend/app/routers/oggetti_pg.py:95-99`, `components/oggetti/GestioneOggetti.tsx:328`, testo `:367`. Lo «Sposta» del Master va a PNG e creature (ord. 55) | «Dai a…» del giocatore verso i PNG che conosce, con l'evento. Lo scambio (Corone contro oggetto) come un solo gesto |
| N29 | 2 | A↔S | incoerente | Difetto di visione: «A chi» di «Passa» elenca tutti i PG del DB, anche quelli che Vesper non ha mai incontrato. | T103 «Kelvin … «Eric» … nomi di altri giocatori che non conosco» | Steve | fastidio | 1 | `routers/oggetti_pg.py:98`: tutti i `Character` tranne sé, senza visione | La lista letta dalla visione (chi il PG conosce) |
| N30 | 3 (anche 1) | A↔S / N↔S | nascosto | Missione affidata da un PNG. Il pezzo esiste: il Master «Rivela a…», la missione va fra le «Conosciute», il giocatore apre la riga e preme «Me la prendo» (D280). Steve clicca la riga e non si apre: è un `<button>`, quindi probabilmente la pagina si è spostata o il componente si è rimontato prima del 145, da verificare. Alfred guarda «come Vesper», il pulsante è nascosto a chi è Master, e conclude che «non esiste un Offri»: il Master apre a mano. | T129 «nessun pulsante «Accetta»» (fatica 4); ord. 75 «Nessun tasto «Accetta/Prendi»»; ord. 76 «non è un pulsante» (ipotesi errata) | entrambi | rallenta | 1 caso, 3 ordini | `components/missioni/Giocatore.tsx:353` (riga = button), `:456-459` («Me la prendo» solo `!master`); `backend/app/missioni.py:2515-2538` | «Guarda come» mostra anche i comandi del giocatore (spenti). Un segno sulla Conosciuta appena rivelata |
| N35 | 3 (anche 5) | N↔S | manca | Conf. N1, N2, N12, si allarga. Lo scontro ha solo il turno base. Mancano un'azione fisica libera (afferrare, disarmare, immobilizzare, proteggere), il colpo non letale e la cattura. La pozione sta sotto «Magia» a 25 MP (l'Auto-GM lo chiama difetto: da verificare se il Mana si paga davvero). Lorgar e Conan restano «Imposta HP» senza nota. L'apprendista mago non ha abilità. | T133 ««Improvvisa» è solo magia»; T141 «nessuna azione per «mettersi in mezzo»»; T143; T144 «un modo di fermare il nemico senza fargli danni»; ord. 58 «costa 25 MP»; ord. 91 «non ha campo nota»; nota ord. 89 | entrambi | rallenta | molto ripetuto (T106, 133, 141, 143, 144; ord. 58, 66, 89, 91) | La soglia del colpo compare solo in «Dadi del tavolo» (`components/combat/ActionPanel.tsx:270`). `PngIn` già nel server (N12) | Un gesto «a testo» nello scontro (dichiarato, lo applica il Master), «Oggetti» come comando, l'esito «catturato». Il PNG come combattente (N12) |
| N34 | 3 | N↔S | forzato + manca | Il destino delle persone non ha un posto: prigioniero, arreso, catturato, in arresto, alias («Merren è Merrow»). Una creatura del Bestiario non diventa PNG (Barbarossa rifatto da zero). L'incontro non riusa un esemplare (l'apprendista fuggito rinasce nuovo). | ord. 60 ««preso» non esiste»; ord. 69 «prigionia … senza posto»; ord. 74 «nessun legame «stessa persona/alias»»; ord. 92 «l'uscita più vicina a «arreso»»; ord. 96; T135 «un campo per le persone in custodia» | Alfred (anche Steve) | rallenta | molto ripetuto (ord. 60, 61, 64, 69, 70, 74, 87, 92, 96). Conf. N15, N17 | — | Uno stato del PNG con il luogo (in custodia, in arresto, fuggito); un'identità con più nomi; promuovere un esemplare a PNG; l'incontro che sceglie esemplari esistenti |
| N36 | 2 (anche 4) | A↔S | manca | Conf. N4, N5, N7. Il tiro non riceve ciò che il programma sa. Silenzio dichiara «Furtività +15 per 10 minuti», ma non entra nel tiro né in «Status addosso». La soglia abbassata a voce (45→40) non arriva al giocatore. La lettera citata nella richiesta non si allega. Lettura 11,4 non conta. Non c'è un verdetto. | T112 «la statistica Lettura 11,4 nel tiro (non entra)»; T116 «che Silenzio contasse nel numero»; T127 «Qui la soglia è ancora 45»; T127 «Nessun oggetto, nessuna lettera»; T131 «Nessuno status addosso» | entrambi | rallenta | molto ripetuto (T111, 112, 115, 116, 127, 131) | Già al punto 100 (`PlanciaGiocatore.tsx:340-361`; `modificatori.py:126-131`) | Silenzio applica uno status con il modificatore sulla Furtività. La richiesta ha una soglia modificabile che arriva al giocatore. Allegati: derivate e oggetti |
| N38 | 2 (anche 3) | A↔S / N↔S | diverso + forzato | Conf. N6, N10. Missioni dal lato del giocatore: «Nessun obiettivo, per ora» sopra un finale aperto, obiettivi e finali non spiegati, «riuscita» con 2 di 3, scadenza solo relativa, datore assente nella riga di «Gioca». L'EXP della ricompensa è solo testo: Alfred la scrive a mano tre volte, e una volta finisce nel campo sbagliato (N39). Gli obiettivi non hanno scadenza e la missione non ha un campo EXP. | T123 «Nessun obiettivo, per ora» insieme a un obiettivo «aperto»; T124 «non dice la data»; T128 «OBIETTIVI 2 DI 3 con «riuscita»»; ord. 74 «le ricompense solo testo le dai tu»; ord. 95 «non esiste un campo EXP» | entrambi | rallenta | ripetuto (T123, 124, 128, 130, 135, 136, 149; ord. 70, 71, 74, 81, 82, 95) | — | L'EXP come ricompensa vera assegnata alla chiusura. La data del mondo accanto al «fra». «Facoltativo» sull'obiettivo. Il datore nella riga |
| N32 | 2 (anche 1) | A↔S | manca | Conf. N6. Nessun avviso quando arriva qualcosa: level up (la testata diceva ancora «Lv 1»), oggetti, missione aperta, pet, reputazione. «Level up» è grigio con «Serve il 100%» quando il salto è già avvenuto, e nessun segno dice «hai punti da spendere». Dal T150 ci sono le Novità: in prova. | T120 «La finestra non si apre da sola»; T121 «un avviso «ricevuto»»; T125; T135 ««Pet 1» senza avviso»; T139 | Steve | rallenta | molto ripetuto (T110, 120, 121, 125, 128, 130, 135, 139, 146) | Le Novità (`backend/app/novita.py:92-110`) coprono livello, EXP, oggetti, status, missioni, pet e reputazione. Non coprono gli obiettivi spuntati (`:79-85`: solo lo stato), i punti liberi né le richieste di tiro | Si misura nei turni 151–200 |
| N43 | 3 | N↔S | costoso | Conf. N8, N24. «Il tempo passa» ripropone tutti i 7 PG a ogni apertura: un'ora è passata per tutti (ord. 61). L'ora del mondo si legge in cifre solo nel toast, poi va ricavata dall'Agenda. Non ci sono attività «veglia» e «viaggio». Il calendario del giocatore segna +1 h. | ord. 61 «passato per tutti e 7 i portatori»; ord. 93, 94 «si azzera ogni volta»; ord. 94 «non c'è nessuna veglia, guardia o viaggio»; ord. 70 «lo scarto di un'ora» | Alfred (anche Steve, T148) | rallenta | molto ripetuto | `components/TempoWin.tsx:63-65` (proposti e altri già scelti), `:94` (orologio solo nel toast) | Come al punto 100, più l'ora del mondo fissa in testata |
| N44 | 3 | N↔S | costoso | Conf. N18. La Forgia › Incontro: il gruppo parte con 7 PG e il livello 101. Non si riusano esemplari. La libreria non ha «Modifica»: per cambiare la rarità di Merrow l'incontro si rifà. Le creature non hanno abilità. Nessun avviso prima di salvare un «Impossibile». | ord. 62 «di nuovo con 7 PG e livello 101»; ord. 64 «non ha «Modifica»»; ord. 78 «rifare l'incontro per una sola rarità»; nota ord. 89 «senza abilità» | Alfred | rallenta | ripetuto (ord. 55, 62, 64, 77, 78, 87, 89) | `forge/wizardsWorld.tsx:187-189` (già visto) | Il gruppo dai presenti; «Modifica» in libreria; abilità dal Bestiario |
| N41 | 1 (anche 2) | A↔S | diverso | Conf. N21, N11, N17. La plancia di scontro: «Scegli un bersaglio valido» con il bersaglio già scelto; l'uscito resta disegnato e il gettone non si toglie; i nomi sono troncati; gli HP dei nemici sono solo barre; la barra grigia di «a terra» si legge come Vita quasi finita; l'anteprima «17 danno» sembra certa; il critico non è annunciato. | T117 «in rosso a bersaglio già scelto»; T133 «barra quasi vuota» (equivoco, ord. 80); T141 «come se fosse certo»; T143 «il pawn AD ancora in plancia» | Steve (anche Alfred) | fastidio | molto ripetuto (T105–144) | Conf. `BattleB1.tsx:305` | La probabilità di colpire accanto al danno; il gettone dell'uscito tolto; il nome intero al passaggio del mouse |
| N45 | 3 (anche 5) | N↔S | manca | Gli oggetti come dato. Manca una nota segreta o un testo che si sveli per gradi. Manca la categoria «Documenti». Non c'è il legame fra arma e munizione. «Difesa 5» è solo testo. I bonus valgono solo sulle statistiche base. Un oggetto non ha un effetto suo (cura fissa). L'Uso si scrive nel Catalogo, non nella Forgia. | ord. 96 «un oggetto ha una sola descrizione, visibile a tutti»; ord. 72, 76 «non c'è «Documenti»»; ord. 83 «Difesa 5 è solo testo»; ord. 75; ord. 54 «cura 80 Vita non è realizzabile» | Alfred | rallenta | ripetuto | Conf. N1 (`ComportamentoOggetto.tsx:89-118`) | Una descrizione per gradi, come «Rivela a…» per i PNG. La Difesa come statistica (vedi Domande) |
| N46 | 3 (anche 4) | N↔S | costoso | Il generatore dei PNG dà livelli e tratti fuori ruolo (Ugo, monaco di cucina, Lv 45; Ser Ottone Lv 38; Gualtiero Lv 22; un re «rancoroso»). Mancano i ruoli monaco, cappellano e cavaliere. Un errore fuorviante: «guardia in città senza fascia di livello». | ord. 72 «Lv 38 e 26 anni pescati: poco credibili»; ord. 82 «Errore fuorviante del generatore»; ord. 87; ord. 95 | Alfred | fastidio | ripetuto (ord. 62, 72, 74, 82, 87, 95) | — | Fasce di livello per ruolo; ruoli come dati del preset |
| N31 | 2 | A↔N | oscuro | Difetto: l'anteprima del level up non conta i bonus degli oggetti. L'Evasione scende da 11% a 1,2% perché manca il +10 del Cuoio Morbido. | T120 «Evasione 11% → 1,2% (−9,8%) … la scheda dà poi 11,2%» | Steve | fastidio | 1 | `pages/LevelUp.tsx:58-59` manda solo `stats` e `magia`; `backend/app/routers/rules.py:20-29` non legge l'equipaggiamento | L'anteprima calcolata sulla scheda intera del PG, più i punti in sospeso |
| N33 | 2 | N↔S | incoerente | Difetto: «Prossimamente» mostra come futura la scadenza di un finale già raggiunto. | T129 «una scadenza di una missione già chiusa»; T130 (seconda volta) | Steve | fastidio | 2 | `backend/app/missioni.py:2652-2655` manda `stato` «raggiunto»; `components/calendario/Prossimamente.tsx` non legge `stato` | Le voci con uno stato si segnano (raggiunto, scaduto) o escono da «Prossimamente» |
| N37 | 1 | A↔S | costoso | Conf. N25, ora con la causa. «Rispondi con un tiro» porta il pulsante «Lancia» al centro con uno scorrimento animato, e il primo clic cade nel vuoto. Lo stesso accade a «Tira e applica» quando compare l'avviso di overcast. Il motivo vecchio rimasto (T127, T131) non si spiega col codice, che lo sostituisce: da verificare (probabile screenshot in ritardo). | T112 «Il primo clic su «Lancia» non ha lanciato (la pagina si è spostata)»; T131 «il pulsante scende di sotto» | Steve | fastidio | ripetuto (T112, 115, 127, 131) | `pages/PlanciaGiocatore.tsx:229-236` (`scrollIntoView` smooth); `:231` `setReason(x.what)` | Scorrimento istantaneo, o il pulsante fermo mentre il riquadro cambia |
| N39 | 3 | — | — | Difetto di salvaguardia: «Modifica» della Finestra di stato salva Lv 59 (al posto dell'EXP 59%) senza dire che il salto è di 57 livelli. Nessun danno rimasto (T136). | ord. 82 «Vesper è stato Lv 59 per qualche secondo» | Alfred | fastidio | 1 | — | L'anteprima dell'effetto prima di salvare (livello, punti, statistiche) |
| N42 | 1 | — | — | Una pagina bianca senza messaggio né «Riprova». La causa è del banco (HMR), il rilievo vale comunque. | Nota ord. 95 «manca un error boundary» | regista | fastidio | 1 | Nessun `componentDidCatch` o `ErrorBoundary` in `frontend/src` | Un confine d'errore con «Ricarica» |
| N14 (aggiorn.) | 1 | A↔S | diverso | «Butta» si apre (chiuso dopo il 145), ma la quantità parte ancora dal massimo. Lo stesso vale per «Togli» del Master. | ord. 74 «quantità precompilata a tutte le copie (125)»; ord. 85 «propone tutta la pila (125)» | entrambi | fastidio | ripetuto | `GestioneOggetti.tsx:348` `useState(String(istanza.quantita))` | Quantità di partenza 1 |
| N47 | 1 | A↔S | costoso | Gli oggetti nuovi finiscono in fondo alla Borsa, che scorre nel suo riquadro. Il pannello «Usa» compare sotto la lista. La scheda «Reputazione» è tagliata a destra. | T122 «la mappa, ultima riga, non si vede se non si scorre»; T146 «bisogna scorrere in fondo»; T125 «si vede solo «Reputaz»» | Steve | fastidio | 3 | — | Il pannello d'uso accanto alla riga; i nuovi segnati (le Novità possono bastare) |
| B5 | 4 | A↔N | frustrazione | Conf. B1. Merrow Lv 10 raro: Vita 6480, danno 1890, «Impossibile». L'Auto-GM lo rifà comune. La stima resta «Impossibile» anche per scontri vinti con poco danno, perché pesa il danno pieno e non la probabilità di colpire. | ord. 77 «Raro ×27, grado³»; ord. 78 «i nemici hanno mancato 8 attacchi su 10» | Alfred | rallenta | 4 incontri | — | Domanda al Master |
| B6 | 4 | A↔N | frustrazione | L'armatura «Difesa 5» vale meno del Cuoio Morbido (+10% Evasione vero): una scelta che ne domina un'altra solo perché un numero è testo. | T139 «Difesa 2 sulla scheda e Difesa 5 sul corsetto»; ord. 83 | entrambi | fastidio | 1 | — | Domanda al Master |
| B7 | 4 | A↔N | frustrazione | L'EXP non segue il pericolo: +7% per lo scontro con il sicario, +19% per quelli prima. Nel dialogo di chiusura l'apprendista fuggito è spuntato. Conf. B2: il Colpo Furtivo, se il bersaglio vede, fa 17 come l'attacco base. | T145 «non sembra legato alla gravità dello scontro»; ord. 92; T142 | entrambi | fastidio | 2 | Conf. `ChiusuraScontro.tsx:81` (N17) | Domanda al Master |
| B8 | 4 | A↔N | — | Un solo atto porta la reputazione a «Amico» (+500), metà della scala. | ord. 72 «un solo atto porta a metà della scala» | Alfred | fastidio | 1 | — | Domanda al Master |

### Dopo il commit 7747b4d (dal turno 145): che cosa si è chiuso
| Rilievo | Prima del 145 | Dal 145 | Stato |
|---|---|---|---|
| «Butta» del giocatore non si apre (conf. N14) | T126, T127, T138: «nessun pannello», «35 secondi» | T147: «il pannello «Butta «Corona»» è comparso … Corona ×68» al primo tentativo | **Chiuso.** Resta la quantità che parte dal massimo (N14) |
| «Passa» dell'inventario che si chiude | Non osservato in questa parte (T103: aperto e annullato) | Non provato | **Non verificato**: da provare nei turni 151–200 |
| La scheda che non si aggiorna | Quasi ogni turno: «dopo aver cambiato schermata», «la pagina vecchia» (T121, 122, 123, 128, 136, 139, 140) | T145–150: EXP, Vita, Corone, pozione e pane letti giusti. Al T149 Steve cambia ancora schermata, per abitudine | **Quasi chiuso**: sei turni sono pochi, da confermare |
| Nessun segno d'attesa | T119 «Non c'è nessun segno che dica «sto calcolando»» | Steve non nomina la barra «in corso» e scrive ancora «ritardi continui» (T146), che sono del banco | **Non osservato** |
| Doppi clic | ord. 74: «facile ripetere l'azione e togliere il doppio» | Nessun doppio dopo il 145 | Probabilmente chiuso |

### Le Novità (un turno solo, T150)
Fatto: Steve preme «Novità» e legge «Niente di nuovo», mentre il pane è appena arrivato. Interpretazione: la prima lettura fa solo l'istantanea (nota del regista), quindi non è un dato contro il pezzo. Steve però ne trae che «l'avviso non registra gli oggetti». Si aspettava «un contatore rosso».

Da osservare nei turni 151–200:
- con l'ordine 97, se il contatore compare senza che Steve lo cerchi, e quanto ci mette a notarlo;
- quali voci arrivano: oggetti, EXP, livello, missione aperta, pet, reputazione, status;
- quali non arrivano, perché il codice non le copre: obiettivi spuntati («1 di 3»), punti liberi da spendere, richieste di tiro, Vita recuperata col riposo (`novita.py:79-85, 92-110`);
- se l'EXP dice da dove viene (oggi solo «EXP: 59% → 66%»): è la metà mancante di N6;
- se i gesti dello stesso Steve (Butta, pozione) fanno rumore o vengono assorbiti;
- se «Segna tutto come letto» e il contatore restano coerenti fra «Gioca» e «Personaggio»;
- se dopo le Novità calano i «Mi è mancato: un avviso» (oggi in 9 turni su 50).

### Il punto 100: che cosa si conferma
| Rilievo del punto 100 | Stato al turno 150 |
|---|---|
| N1 oggetti in scontro | **In parte risolto**: con un Uso la pozione si beve dall'inventario (T108, T146) e compare nello scontro sotto «Magia» con «25 MP». Manca ancora il comando «Oggetti» (T106, T143) |
| N2 sorpresa | Confermato: fatta con «Passa» uno per uno (ord. 56, 79) |
| N3, N4, N5, N7 tiri | Confermati (N36). La richiesta ora arriva e si trova (T116, T131) |
| N6 avvisi | Confermato (N32). Dal T150 c'è il pezzo delle Novità |
| N8, N24 tempo | Confermati (N43) |
| N9 chi conosco | Confermato (T148 «un elenco di persone e luoghi») |
| N10 missioni | Confermato e allargato (N38) |
| N12 alleati PNG | Confermato (ord. 66, 91; nota T143) |
| N15 mondo nel testo | **In parte migliorato**: i luoghi diventano possedimenti (Bosco delle Querce ord. 63, Locanda del Giglio ord. 95), con «Vive a» (D496). Restano prigionieri, alias e cariche (N34) |
| N17 fuga e resa | Confermato (ord. 60, 81, 92) |
| N18 wizard incontro | Confermato (N44) |
| N19 massimi 348/198 | Visto fino al T117. Dopo il level up non più |
| N25 primo clic su «Lancia» | Confermato, con la causa (N37) |
| B1, B2 | Confermati (B5, B7) |

## 2. Le cinque fasce
### 1. UI e UX
N37, N41, N42, N47, N14; anche N26, N30. Molte cose ci sono ma non si vedono: il testo degli oggetti in un tooltip, «Me la prendo» dentro una riga, l'uso della pozione sotto la lista. Dove la pagina si sposta da sola, il clic va a vuoto. Dopo il 145 il problema più sentito (Butta) è chiuso.

### 2. Profondità e fruibilità del dato
N26, N29, N31, N32, N33, N36, N38. Il giocatore non legge ciò che possiede (testi, valori) e non sa da dove arrivano EXP e cambi. Il tiro ignora ciò che il programma stesso dichiara (Silenzio +15). Due difetti di lettura: l'anteprima del level up e «Prossimamente».

### 3. Creazione delle entità e azione al tavolo
N27, N28, N30, N34, N35, N39, N43, N44, N45, N46. Alfred lavora più leggero (2,4) e tre ordini sono a fatica 1. Il costo si sposta sui pezzi mancanti: il destino delle persone (arresto, prigionia, alias), le azioni fuori dal turno base, lo scambio con i PNG, l'EXP scritta a mano. Il difetto più serio è N27: lo scontro e la scheda si contraddicono.

### 4. Bilanciamento
B5–B8, più N46. La rarità moltiplica tutto per 27 e la stima ignora la probabilità di colpire. Un'armatura domina l'altra perché la Difesa è testo. L'EXP non segue il pericolo. La reputazione va a metà della scala in un atto. Sono segnalazioni: la regola resta del Master.

### 5. Funzioni nuove utili (come pezzi)
- **leggere un oggetto** al clic (descrizione, valore, peso) e una **descrizione per gradi** con nota segreta;
- **dare a un PNG** e **scambiare** (Corone contro oggetto) dal giocatore, con l'evento;
- **una fonte sola** per risorse e status fra scheda e scontro, e status applicabili nello scontro;
- un **gesto «a testo» nello scontro** (afferrare, proteggere, disarmare), il **colpo non letale** e l'esito **catturato**;
- lo **stato di una persona** (in custodia, in arresto, con il luogo) e l'**identità con più nomi**;
- la **promozione di un esemplare** a PNG e il **riuso** degli esemplari negli incontri;
- l'**EXP come ricompensa vera** di una missione, la **scadenza** degli obiettivi, l'obiettivo **facoltativo**;
- l'**ora del mondo** fissa e le attività **veglia** e **viaggio**;
- **«Guarda come»** fedele ai comandi del giocatore.

## Da non toccare
- **Il level up da EXP di scontro**: «[SISTEMA] Vesper: +19% EXP · LEVEL UP → Lv 2» (ord. 68). La distribuzione è chiara: «il percorso è chiaro» (T120).
- **La pozione con un Uso**, fuori scontro: «Vesper recupera 40 HP. HP 355.» (T146). «Stima» dà «cura: 40-60» (T108).
- **La richiesta di tiro con «Rispondi con un tiro»**: «stavolta il primo clic su «Lancia» ha funzionato» (T116). La soglia scritta nella nota viene letta (T131).
- **Silenzio**: l'avviso di overcast e il backlash prima del lancio, l'effetto dichiarato, i MP giusti: «Mana: da 190/198 a 165/198 (−25, giusto)» (T115).
- **Le missioni in «Gioca» e nella scheda**, una volta trovate: «La missione c'è e l'ho trovata subito» (T123). La chiusura consegna l'oggetto da sola: «l'«Anello del giglio d'oro» … arriva da solo a Vesper» (ord. 82).
- **Il Diario e il Racconto**: «Il Diario è chiaro» (T137), «SCONTRI · 8 … EXP E BOTTINO · 7».
- **La reputazione leggibile** («Valeria · Regno · Amico +500», T125) e **il pet** (ord. 77 «immediati»).
- **I possedimenti come luoghi** con «Vive a» (ord. 63, 95).
- **«Butta» dopo il 145** (T147) e la scheda che si rilegge.

## Artefatti della simulazione
- **Fatti del banco, non del programma**:
  - le corse fra ordine e scena ai T121 e T139 (Steve cerca la mappa e il corsetto prima che Alfred li dia). Resta valido solo l'«avviso ricevuto»;
  - la pagina bianca dopo l'ordine 94 (HMR di un'altra sessione);
  - le latenze di 5–10 s sentite da Steve (il server risponde in 5–330 ms). Pesano sulla sua fatica dei T131–147: le «tante attese» non vanno contate;
  - la scheda di Steve trovata su «Level up» al T145 (l'altra sessione);
  - il pulsante «Novità» visibile al T149 prima del previsto;
  - la scheda tab-3 del Master che Steve nota nel suo elenco (T150).
- **Tooltip nativi**: lo strumento di Steve forse non cattura i `title` del browser. Spiega una parte di N26 e il «valore» di T138, ma non toglie il rilievo sul testo lungo.
- **Riassunti di contesto nel registro** al T117 (Steve) e all'ordine 58 (Alfred): il messaggio del Master è un riassunto. Non contare quei turni come dati sul testo del Master.
- **Suggerimenti della regia** (le «scoperte» che seguono non sono dati di trovabilità):
  - T107: «è nascosto in un posto dove non te lo aspetti»;
  - T120: «Vai a cercare il tuo level up»;
  - T124: «si legge in Personaggio › Missioni aprendo la riga»;
  - T127: il riquadro «Che cosa conta» da chiudere;
  - T138: «passando con il mouse sugli oggetti», più l'avviso che «Butta» arriva dopo parecchi secondi;
  - T150: «è il pulsante «Novità»».
- **Diagnosi dell'Auto-GM date come fatti al giocatore**: «quel "25 MP" è un difetto» (T116, non verificato); «"Butta" … risponde con molti secondi di ritardo» (T128: era il rimontaggio, corretto da 7747b4d).
- **Ipotesi sbagliate di Alfred**: la riga «Conosciuta» «non è un pulsante» (ord. 76) e «non esiste un Offri» (ord. 75). Il codice dice il contrario (N30), e la causa è anche «Guarda come».
- **Errore umano di Alfred**: Lv 59 (ord. 82). È un comportamento credibile e il rilievo sulla salvaguardia vale.
- **Regole decise dall'Auto-GM** (vanno nelle Domande, non sono regole):
  - il level up riempie le risorse (T121);
  - la sorpresa fatta con «Passa»;
  - Merrow comune invece che raro (ord. 77);
  - «+15%» letto come +15 punti (ord. 74);
  - «Fermare Merrow era un di più» (T126);
  - la resa del sicario senza tiro (T144);
  - Gaspare diverso da npc 21 (ord. 92);
  - Ugo lasciato a Lv 45 (ord. 95);
  - l'orologio indietro di mezz'ora lasciato così (ord. 94);
  - la Persuasione abbassata a 40 per «parole buone» (T127).

## Domande al Master (solo nuove)
1. **Level up e risorse.** Salire di livello riempie Vita, Mana e Stamina (decisione dell'Auto-GM, T121)?
2. **Pozioni.** Un oggetto usato in scontro paga il costo dell'abilità che lo usa (25 MP)? La cura di una pozione dipende dalla Fede di chi la beve, come la Cura Minore, o un oggetto può avere un effetto suo (cura fissa)?
3. **Catturati e arresi.** Che EXP dà un nemico preso vivo, arreso o catturato, rispetto al caduto e al fuggito? Un PG che fugge dà 0 (ord. 52, accettato dall'Auto-GM)?
4. **Colpo non letale.** Esiste una regola per mettere fuori combattimento senza uccidere, o per immobilizzare e disarmare?
5. **EXP delle missioni.** «+15%» sono 15 punti della barra del livello? La ricompensa EXP deve diventare un dato assegnato alla chiusura?
6. **Obiettivi e finali.** Un finale riuscito con un obiettivo ancora aperto lascia l'obiettivo vivo, lo chiude, o lo sposta in una nuova missione («Fermare Merrow»)?
7. **Reputazione.** Un atto solo può valere +500 («Amico»)? La magistratura è un'organizzazione a sé o il regno?
8. **Difesa.** È una statistica di gioco? Un'armatura «Difesa 5» deve contare, e come rispetto all'Evasione?
9. **Stima di difficoltà.** Deve pesare la probabilità di colpire, e non solo il danno pieno?
10. **Livelli dei PNG generati.** Un monaco di cucina a Lv 45 e un ciambellano a Lv 38 vanno bene, o servono fasce per ruolo?
11. **Viaggio.** Velocità a cavallo, distanze fra luoghi, veglia: sono dati del mondo, o restano narrati?
12. **Recupero.** Due ore di riposo danno +45 HP e +25 MP: è voluto? A fine scontro non si recupera nulla (T145)?
13. **Commercio.** Si compra e si vende al valore dell'oggetto? Con quale margine, e chi lo decide?
14. **Silenzio.** Una ricarica di 99 turni per un effetto di 10 minuti: va bene, o la ricarica è «una volta per notte» in ore di gioco?
15. **Orologio.** Lo scarto di mezz'ora fra narrato e programma (ord. 94) e quello di +1 h del calendario del giocatore (ord. 70, 71) vanno riallineati?
16. **Rarità della missione.** Va scelta ogni volta, o serve un valore di partenza (ord. 95)?
17. **Decisioni dell'Auto-GM da rivedere**:
    - Re Edmondo Lv 40;
    - Ser Ottone Lv 38;
    - Gualtiero Lv 22;
    - l'anello del giglio +1 DEX;
    - il pane «Unico»;
    - Merren e Merrow solo nel testo;
    - Gaspare diverso da npc 21;
    - la Persuasione scesa a voce;
    - Riddic dice il vero (T112).

## Per i turni 151–200
**Da provare**
- **Novità**: vedi l'elenco sopra. È la misura principale.
- **«Me la prendo»**: Alfred rivela una missione a Vesper con «Rivela a…». Steve la apre fra le Conosciute e la prende da sé. Si misura se la riga ora si apre (dopo 7747b4d) e se il pulsante si trova senza aiuto.
- **«Passa» dell'inventario**: con un secondo PG del gruppo, o almeno aperto e annullato, per chiudere la verifica del 7747b4d.
- **Leggere un oggetto**: Steve tiene il mouse fermo 2–3 s su una riga. Se lo strumento non mostra i tooltip nativi, va annotato come banco.
- **Silenzio fatto con uno status** (ancora non provato): Alfred lo collega a uno status «Silenzioso» con il +15 sulla Furtività. Si guarda se compare in «Status addosso» e se cambia la Furtività della scheda.
- **Uno scontro con una scrittura dalla scheda in mezzo** (pozione o status), per rimisurare N27 dopo i correttivi, se ce ne saranno.
- **Organizzazioni** (mai toccate): Vesper entra nella guardia del giglio o in un consiglio. Seggi e ranghi dal Master, lettura dalla scheda.
- **Improvvisa**: Steve compone davvero un incantesimo.

**Banco**
- Sempre prima l'ordine, poi la scena che ne dipende.
- Nessuna sessione che modifica il frontend durante la partita.
- Annotare le latenze del ciclo di schermate, così la fatica di Steve si separa da quella del programma.
- Niente suggerimenti di posizione nei messaggi del Master (T107, T124, T138): dire «cerca», non «dove».

File letti:
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\supervisor-punto-100.md`
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\registro.md` (turni 101–150 e note)
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\alfred.md` (ordini 52–96)
- `C:\Project\Statisfy Sheet Manager\.claude\skills\tavolo\riferimenti\fasce.md`

File verificati nel codice:
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\Inventory.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\lib\oggetti.ts`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\oggetti\GestioneOggetti.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\missioni\Giocatore.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\pages\LevelUp.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\pages\PlanciaGiocatore.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\calendario\Prossimamente.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\combat\ActionPanel.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\combat\BattleParts.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\TempoWin.tsx`
- `C:\Project\Statisfy Sheet Manager\backend\app\routers\oggetti_pg.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\routers\rules.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\missioni.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\oggetti.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\novita.py`
