# Rapporto del Supervisor: Prima serata, fine della partita al turno 200 (turni 151–200, con la partita intera)

## In breve
Gli ultimi 50 turni (23:51 dell'8 dicembre – 12:18; Auto-GM tranne T164–165) sono i più leggeri per Steve: fatica media 1,7, contro 2,4 nei turni 101–150. Per Alfred restano a 2,4. Ci sono stati 29 ordini, dal 97 al 125, più il 104 bis e il 104 ter. Due pezzi provati per la prima volta hanno funzionato senza aiuto:
- **le Novità**: Steve vede il contatore da solo al T152 e lo apre al T153;
- **«Me la prendo»**: T153 e T185.

Il level up fatto dal giocatore e il Diario hanno retto. La partita però si è fermata due volte:
- **la sessione scade dopo 12 ore** (T162–163);
- **«Improvvisa» non arriva mai a una stima** in quattro turni (T167–170, fatica 4 tre volte di fila).

I rilievi che pesano di più sull'intera partita:
1. il giocatore **non ha un elenco delle persone che conosce**: chiesto circa 15 volte, 7 soltanto in quest'ultima parte;
2. i **tiri liberi** non hanno soglia, modificatore, caratteristica né verdetto: circa 22 tiri;
3. lo **scontro** ha solo il turno base («uccidere o non fare nulla», T160);
4. **persone come dato**: compagni, prigionieri, nomi;
5. **dare ai PNG**;
6. **testo degli oggetti**;
7. **EXP data a mano**.

Molte correzioni (D498–D502) sono già nei rami `scheda-oggetto`, `tiro-matematica`, `offerta`, `layout-stabile` e `lato-master`, ma non sono ancora unite: Steve non le ha viste. In questo rapporto quei rilievi sono quindi «confermati, con la correzione in attesa».

## Misure
| Misura | Turni 151–200 | Partita intera (0–200) |
|---|---|---|
| Turni / ordini ad Alfred | 50 turni / 29 ordini (97–125, più 104 bis e 104 ter) | 200 turni / 125 ordini |
| Fatica media di Steve (1–5) / massima | 1,7 su 49 turni (il T200 è un bilancio) / 4 (T168, 169, 170: Improvvisa). Senza i turni fermi per il banco (T162, 163, 166): 1,6. 7 turni senza nessun clic (T157, 176, 186, 188, 191, 192, 198) | circa 2,0 (2,2 / 1,9 / 2,4 / 1,7 per quarto) / 4 (T129, T138, T168–170) |
| Fatica media di Alfred (1–5) / massima | 2,4 su 30 resoconti (il 125 non la dà) / 5 all'ord. 104 (accesso, banco), 4 all'ord. 104 bis (`confirm()` del browser). I passi crescono: ord. 122 circa 95, ord. 118 circa 85, ord. 97 circa 75, ord. 124 circa 70 | circa 2,5 (2,6 / 2,7 / 2,4 / 2,4) |
| Aiuti chiesti da Steve al Master | circa 8. Sul programma: T151 «quale è il mio numero da battere?», T156 (Difesa, catenella), T167 (un bersaglio «nessuno»), T168–170 (come scrivere l'effetto). Di accesso: T162, T163. T166 è del banco | circa 40 |
| A↔S: trovato / costoso / nascosto / diverso / manca | circa 25 / 5 / 5 / 8 / 16 | — |
| N↔S: rappresentato / forzato / costoso / manca / incoerente | circa 25 / 8 / 6 / 13 / 7 | — |
| A↔N: allineato / sorpresa / frustrazione / oscuro | circa 35 / 4 / 6 / 7 | — |

I conteggi sono approssimati e contano osservazioni distinte. La fatica bassa di Steve viene in parte dai turni di sola scena. Dal T179 il Master gli dice dove guardare (vedi Artefatti).

## 1. Il delta fra aspettativa, narrato e strumento: i casi più forti (151–200)
| Delta | Esito | Turno | Citazione |
|---|---|---|---|
| A↔S | manca | T182 | «La donna non la trovo. Ho cercato nei posti dove avrebbe senso» (sei posti) |
| N↔S | manca | T160 | «mi pesa dover scegliere fra uccidere e non fare nulla» (il Cantore a 15 HP, il colpo fa 17) |
| A↔S | diverso + nascosto | T168 | «Effetto 1: «Danno» chiede il tipo di danno (D127)» e «Albert · nemico» |
| A↔S | manca | T175 | «un campo «modificatore» accanto a «Allegati»» |
| A↔S | manca (bloccante) | T162 | «sono stato buttato fuori senza avviso» |
| N↔S | manca | ord. 112 | «il programma non ha i «compagni» di un PG» |
| N↔S | manca (in interfaccia) | ord. 122 | «Il nome di un PNG dell'archivio non si cambia da nessuna parte» |
| N↔S | costoso | ord. 113 | «il +15% diventa +3 e l'avanzo del 12% si perde» |
| N↔S | costoso | ord. 121, 124 | «Obiettivi e finali vanno scritti due volte»; «Il modello e la partecipazione si erano separati» |
| A↔N | oscuro | T155 | DEX da 19 a 24: «Immagino che la catenella dia +5 Destrezza» (era la fine del Torpore) |
| A↔N | frustrazione | T194 | «riuscita» senza consegna: «chi decide se è riuscita?» |
| N↔S | incoerente | T152 | «600 turni» nel Registro contro «60 min» nello status |
| N↔S | incoerente | T173, T187 | «Prossimamente» segna 22:00 con l'orologio alle 21:00, e 11:00 con l'orologio alle 10:00 |
| A↔S | trovato | T153 | «stavolta si è aperta con un clic … «Me la prendo»» |
| A↔N | sorpresa utile | ord. 99, T154 | il Torpore «scade da solo»: «Gli SP sono tornati a 235/235» |
| A↔N | sorpresa utile | ord. 122 | il finale «si accende da solo appena la condizione è vera» |

## Rilievi (turni 151–200)
«F» indica un rilievo nuovo o rivisto in questa parte. «conf. Nx» rimanda ai punti 100 e 150.

| # | Fascia | Delta | Esito | Rilievo | Evidenza (turno, «citazione») | Chi | Gravità | Frequenza | Verifica nel codice | Proposta |
|---|---|---|---|---|---|---|---|---|---|---|
| F13 | 1 | A↔S | manca | La sessione scade dopo 12 ore, a metà scontro e senza avviso. Il giocatore non rientra da solo. Il Master deve dettargli una password provvisoria. | ord. 104 «la sua scheda è tornata su /login senza avviso, a scontro in corso»; T162 «buttato fuori senza avviso»; T163 «partita ferma»; ord. 108 «Non c'è un «Password dimenticata»» | entrambi | blocca | 1 episodio, 4 voci | `backend/app/config.py:80` `TOKEN_HOURS = 12`; `auth.py:97` (scadenza fissa, nessun rinnovo) | Già deciso l'8 dicembre: rinnovo finché l'utente è attivo, avviso prima della scadenza, link di rientro monouso |
| F9 | 1 (anche 5) | A↔S | nascosto + diverso | Improvvisa fuori scontro non arriva mai a una stima. Il campo «Che cosa fa» è testo libero che nessuno legge. La meccanica parte da un effetto «Danno» su un bersaglio «nemico», nell'editor sotto le sfere, e Steve non la trova. Le sfere scelte non si distinguono da quelle non scelte. L'errore parla in gergo («D127»). La lista dei modelli era alta una riga (T170), poi leggibile (T171). | T168 «perché la descrizione sia diventata «Danno»»; T169 «il testo «Danno» che resta anche dopo che l'ho tolto»; T167 «non vedo che siano evidenziate»; T170 «una striscia di quattro pixel»; T200 fra le tre fatiche | Steve | blocca | 4 turni di fila, fatica 3-4-4-4 | Effetto di partenza: `components/mech/MechEditor.tsx:75-77` (`lato: "nemico"`, `op: "danno"`). Testo non letto: `components/combat/ComponiImprovvisato.tsx:112-113`. **Difetto**: i chip delle sfere (`:117`) usano `aria-pressed`, ma nessuno stile lo segna (esiste solo `.ua-chips .chip[aria-pressed]` in `styles/use-ability.css:21`). Messaggio: `backend/app/mech.py:413` | La scelta dell'effetto (danno, status, cura…) in cima, prima delle sfere. Il bersaglio «nessuno» per la prova. Le sfere scelte evidenziate. I codici D### fuori dai testi del giocatore. I modelli posseduti in cima |
| F1 | 2 (anche 5) | A↔S | manca | Il giocatore non ha un elenco delle persone che conosce. La visione esiste, ma non porta il PNG davanti al giocatore: Liria, rivelata «esatto», si vede solo dal Master «come Vesper». Legami vuoti, Pet unico posto per chi viaggia con lui. Non ci sono posti per indizi, piani e promesse, se non il Diario a testo. | T182 «ho cercato in sei posti»; T192 «un elenco delle persone conosciute»; T196; T197; T198 «chi ho promesso cosa»; T199 «la mappa è vuota»; T200 fatica n. 1; ord. 116 «trovare dove la vede il giocatore costa tre schermate» | entrambi | rallenta | molto ripetuto: 7 volte qui, circa 15 nella partita. Conf. N9 | Nessuna pagina del giocatore elenca PNG conosciuti. «Presenti» è solo del Master (`pages/Plancia.tsx:126`, `components/presenti/Presenti.tsx`) | «Chi conosco» nel Diario, letto dalla visione: nome o nomi noti, stato, luogo, organizzazione. Pagine del Diario collegabili a quelle entità |
| F5 | 2 (anche 4) | A↔S | manca | Il tiro libero non ha soglia, modificatore, caratteristica né verdetto. Il Master conta a voce (+15, +5, +10) e inventa la soglia (DEX×2, INT×2). Il verso del bonus con «Sotto» non è spiegato. Non è chiaro che cosa significhino «Critico» e «Supercritico». | T151 «quale è il mio numero da battere?»; T174 «34 o 4»; T175 «Forza (13) o Destrezza (24)»; T190 «un campo «soglia» accanto al tiro»; T193 «Critico su un tiro Sotto»; T195 | Steve | rallenta | molto ripetuto: 8 tiri qui (T151, 154, 172, 174, 175, 187, 190, 193, 195), circa 22 nella partita. Conf. #4, N3–N5, N36 | Correzione nel ramo `tiro-matematica` (D499), non unito | Unire e provare: soglia nella richiesta e nel tiro libero, modificatori dichiarati, esito e margine |
| F14 | 3 (anche 1) | N↔S | manca + incoerente | Lo scontro ha solo il turno base. Manca il colpo non letale, con l'anteprima sempre a «17». Silenzio si lancia solo su di sé. Un avviso «Overcast» compare sull'attacco con la daga. La Guardia uscita resta sulla plancia. «Scegli un bersaglio valido» è rosso a bersaglio scelto. «Vesper 25» nell'ordine di turno contro «Iniziativa 12,4» nella scheda. Le conferme del Master usano `confirm()`. Il riepilogo segna il Cantore fra i «Caduti». Il Diario dice «Guardiano · sconfitta, 0 turni». | T158; T159 «la riga GD è ancora lì»; T160; ord. 104 bis; ord. 109 «segna il Cantore fra i «Caduti»»; T181 | entrambi | rallenta | ripetuto. Conf. N35, N41 | Già al punto 150 (`BattleB1.tsx:305`, `ActionPanel.tsx:270`). Le regole sono decise l'8 dicembre («per stordire», «Privo di sensi», catturato) | Unire D502 e costruire «per stordire». L'uscito tolto dalla plancia. Le conferme dentro la pagina |
| F2 | 3 | N↔S | manca | Il destino delle persone non ha un posto: compagni, prigionieri, custodia. La Guardia dell'incontro sparisce alla chiusura. La Prima Voce prigioniera esiste solo nel racconto. | ord. 106 «La Guardia non è un PNG … resta solo nel racconto»; ord. 112 «non ha i «compagni» di un PG»; T177 «una prigioniera o una compagna nel programma»; T182 | entrambi | rallenta | ripetuto: circa 16 nella partita. Conf. N15, N17, N34 | Regole decise l'8 dicembre (status di custodia, «Si trova a», promozione dell'esemplare). Non costruito | Status «In custodia» e «In arresto» con «Si trova a». Un legame PG→PNG con ruolo (compagno, prigioniero, scorta) letto nella scheda del PG. Promuovere un esemplare a PNG |
| F3 | 3 | N↔S | manca (in interfaccia) | Il nome di un PNG non si cambia dall'Archivio, anche quando la storia lo rivela (Liria, Ilian). Lo stesso per il Cantore e Merren/Merrow. Il carattere e la «Voce» sono in sola lettura e contraddicono il sigillo. | ord. 122 «né per Liria né per Ilian»; ord. 112 «Tratti in sola lettura»; ord. 115, 116 «La «Voce» … non si può renderla muta» | Alfred | rallenta | ripetuto (ord. 74, 100, 112, 115, 116, 122) | **Il server accetta già `nome`**: `backend/app/routers/png.py:92-94` (`SchedaPatch`), `api/png.ts:160`. `pages/Png.tsx:318,382,396,449` non lo manda mai | Il campo nome nella scheda del PNG, più gli alias decisi l'8 dicembre. «Voce» e «Tratti» riscrivibili come gli altri campi |
| F4 | 3 (anche 5) | N↔S / A↔S | manca + diverso | Il giocatore non dà niente ai PNG. «Passa» va solo ai PG. Il Master fa la stessa cosa con «Sposta» (ord. 117, 125): la differenza è solo di permesso e di interfaccia. L'elenco «A chi» è un menu nativo che Steve non vede. | T183 «Nel programma non riesco a lasciare la catenella a Ottone»; T176 «un modo di «dare» un oggetto (pane) a lei»; ord. 117 «la stessa operazione con due elenchi «A chi» diversi» | entrambi | rallenta | molto ripetuto: circa 16 nella partita. Conf. N28 | Ramo `offerta` (D500), non unito. Solo PG: `routers/oggetti_pg.py:95-99` | Unire e provare con un PNG conosciuto, letto dalla visione (chiude anche N29) |
| F6 | 3 (anche 4) | N↔S | costoso | L'EXP non ha un gesto. Si riscrive la percentuale assoluta: senza motivo né registro, con il tetto a 100 (l'avanzo si perde), senza il bonus EXP dell'1,1%. Le Novità sommano le fonti in una riga sola. | ord. 113 «il +15% diventa +3»; ord. 122 «il bonus EXP del 1,1% non viene applicato»; ord. 124; T161 «solo «66% → 97%»» | entrambi | rallenta | molto ripetuto: 4 ordini qui, circa 12 nella partita. Conf. #7, N6, N38 | D502 nel ramo `lato-master` (anteprima). L'EXP del finale è decisa l'8 dicembre, non costruita | EXP come dato del finale e come gesto con delta, motivo e registro. La riga delle Novità dice la fonte |
| F8 | 3 (anche 2) | N↔S / A↔S | costoso + diverso | Il modello della missione e la partecipazione divergono senza segnale. Obiettivi e finali vanno scritti due volte. La condizione «tutti gli obiettivi» si spunta una per una. Al giocatore l'obiettivo di una strada alternativa compare fra le cose da fare. I finali non dicono quali obiettivi li accendono. La chiusura non dice al giocatore con quale finale. | ord. 121 «vanno scritti due volte»; ord. 124 «Vesper aveva 4 obiettivi, il modello 2»; T189 «non so come toglierla»; T192 «non so quale finale conta»; T194 | entrambi | rallenta | ripetuto (ord. 107, 113, 121, 122, 124; T189, 192, 194, 197) | Non verificato nel codice: lo descrivono Alfred e la schermata | Un cambio del modello che si propaga alle partecipazioni aperte, con l'avviso di divergenza. L'obiettivo legato ai finali che apre. Il finale scritto nella riga chiusa e nella Novità |
| F7 | 3 | N↔S / A↔S | manca + diverso | Una missione senza titolare non si può offrire: diventa «Conosciuta», e il giocatore la prende con «Me la prendo». Funziona, ma Steve la cerca fra le «Offerte». Il secondo clic con «per il mio gruppo» non è chiaro. | ord. 118 «Le offerte … nascono solo da una partecipazione già aperta»; T153 «mi aspettavo … «Offerte» con «Accetta» e «Rifiuta»»; T165 punto 7 | entrambi | fastidio | 2 casi (ord. 98, 118). Conf. N30 | Ramo `offerta` (D500), non unito. Regola decisa l'8 dicembre | Unire e provare con un datore PNG |
| F10 | 2 | N↔S / A↔S | incoerente | Ore che non tornano. Le Novità e il Registro usano l'ora vera (00:03, 12:04), le missioni l'ora del mondo (23:00). «Prossimamente» segna un'ora in più dell'orologio del Tavolo. Due schermate del Master differiscono di un'ora. L'ora del mondo non sta in un punto fisso. | T153 «non ho capito la data di gioco»; T172 «11:18 contro «le tre»»; T173 «22:00 contro mezzanotte»; T187 «11:00 (non 10:00)»; T194 «Novità dice 12:04 e la missione 23:00»; ord. 97 «Plancia 12:02, Tavolo 11:02» | entrambi | rallenta | molto ripetuto: 8 turni e 1 ordine qui. Conf. N24, N43 | «Prossimamente» legge `calendari.leggi(db, tempo.ora_di_gioco)` (`backend/app/calendario.py:104-155`). `calendari.data` applica inizio e rapporto del calendario (`calendari.py:50-79`). Da verificare quale lettura usa il Tavolo: la differenza costante di un'ora fa pensare a due letture diverse | Una sola lettura dell'ora. L'ora del mondo fissa in testata. Ora vera solo al passaggio del mouse (deciso l'8 dicembre) |
| F11 | 2 | A↔S / N↔S | nascosto + incoerente | Gli status non dicono che cosa fanno. Il −5 DEX del Torpore non si legge, e la SP che scende sembra uno «scatto». «Status finito» non dice che cosa torna. Il testo è troncato. Le durate differiscono («600 turni» e «60 min», «100 turni» e «10 min»). Silenzio non è uno status. Uno status a un PNG passa dalle Maledizioni e non si rivela. | T152 «non conosco numeri di penalità»; T155 la catenella «+5»; T174 «100 turni» e «10 min»; T172, T190 «Nessuno status addosso»; ord. 115; ord. 116 «Gli status non si possono rivelare» | entrambi | rallenta | ripetuto: 7 turni e 2 ordini qui. Conf. N7, N11 | `novita.py:98` dice solo il nome dello status. Il resto è in «Difetti da correggere» di `punti-aperti.md` (2, 3) | Lo status con i suoi effetti in cifre al passaggio del mouse. «Status finito: DEX torna 24». Una sola unità di durata. Silenzio come status. Status nella scheda PNG e nella Visione |
| F12 | 2 (anche 1) | A↔S | nascosto | Il testo degli oggetti non si legge: la lettera di Ilmo, la runa della maschera. Il peso della cassa si ricava dai totali. **Aggravato**: Steve tiene il mouse fermo e prova il clic, senza risultato. | T184 «ho cliccato sul nome e ho tenuto il mouse sopra, e non si apre niente»; T177 «leggere la runa»; T187 «ho dedotto 20 kg dalla differenza» | Steve | rallenta | molto ripetuto: circa 13 nella partita. Conf. N26 | Ramo `scheda-oggetto` (D498 «Leggi»), non unito | Unire e provare per primo nella prossima partita |
| F16 | 3 | N↔S | manca | Le organizzazioni non hanno sede, regno, capo come dato né visibilità. Non si rivelano. La Casata Electrum esiste due volte (il seggio 9 di Mysteria e l'organizzazione 475). Nocturn è solo un seggio, quindi il gettone non lega Vesper a niente. Il nome è troncato nella scheda. | ord. 98 «sede, capo e offerta mancano come campi»; ord. 112 «nessun campo «regno» né «visibilità»»; ord. 113 «il doppione»; T155 «La Guardia del Gig…»; T196 | Alfred (anche Steve) | rallenta | 4 ordini e 3 turni | Regno, sede e ranghi di guida decisi l'8 dicembre; visibilità e legame col seggio no (Domande) | Come deciso, più una domanda sul legame seggio ↔ organizzazione |
| F17 | 3 | N↔S | manca + costoso | Dati del mondo che mancano: dove si trova un PG; un oggetto posato in un luogo (deposito); un avviso quando l'orologio supera un evento («Luna nuova» passa a «13 ore fa» in silenzio); «fino a» e più fasi in «Il tempo passa», con i chip che non si leggono; un campo «aspetto» del PNG («quinta volta»); un avviso di carico; il genere di partenza sbagliato nel generatore. | ord. 109 «la posizione di un PG fuori dallo scontro non esiste»; ord. 121 «Un oggetto non si può posare»; ord. 110 «non scatta e non si segnala»; ord. 101 «un clic di Alfred è finito al contrario»; ord. 120 «nessun avviso» sul carico, genere «donna» | Alfred | rallenta | ripetuto. Conf. N43, N45, N46 | «Il tempo passa» già al punto 150 (`TempoWin.tsx:63-65,94`) | Evento del calendario che scatta in Richieste. Un contenitore di oggetti con titolare PG, PNG o possedimento. «Si trova a» (deciso l'8 dicembre). Campo «aspetto» |
| F18 | 3 (anche 2) | N↔S / A↔N | costoso + oscuro | La reputazione si cambia solo da Campagna › Organizzazioni › Reputazione: «Verso» ha circa 60 voci senza ricerca, e «moderato» va tradotto a mano in un numero. Il giocatore legge «Neutrale −100» senza scala né motivo. | ord. 97 «Tre tentativi sbagliati»; ord. 123 «circa 60 voci … senza ricerca»; T196 ««Neutrale −100» sembra una contraddizione» | entrambi | fastidio | 2 ordini e 1 turno. Conf. B8 | — | La ricerca in «Verso», un cambio per fasce, la scala al passaggio del mouse per il giocatore |
| F15 | 1 (anche 2) | A↔S | diverso | Le Novità funzionano, con delle lacune. Il pannello resta aperto dopo «Segna lette» e copre la scheda. Le voci lette restano. Non arrivano l'ingresso in un'organizzazione, gli obiettivi spuntati, un finale nuovo, né il finale con cui si chiude una missione. L'EXP non dice la fonte. | T153 «il pannello è rimasto aperto»; T156; T197; T155 «dell'ingresso nell'organizzazione»; T189 «il nuovo finale comparisse con un avviso»; T194 «il nome del finale scelto» | Steve | fastidio | ripetuto (T153, 155, 156, 161, 177, 189, 194, 197) | `components/Novita.tsx:75-76,110`: si chiude solo con un clic fuori o Esc. `backend/app/novita.py:79-85` (la partecipazione porta solo lo `stato`), `:92-110` (nessuna sezione per organizzazioni e obiettivi) | «Segna lette» chiude. Il finale e la ricompensa nella riga di chiusura. Sezioni per organizzazioni e obiettivi |
| F19 | 2 | A↔N | oscuro | Difetto, confermato: l'anteprima del level up dà Evasione −9,8% e non aggiorna Vita e Mana. Due frasi si contraddicono («salvate sul server» e «alla conferma»). «Conferma distribuzione» si vede solo scorrendo. | T180 «Evasione 11,3% → 1,5% (−9,8%) … Vita e Mana non salivano»; T179 «dicono due cose diverse» | Steve | fastidio | 2 (T120, T180). Conf. N31 | `pages/LevelUp.tsx:58-59`; `routers/rules.py:20-29` (punto 150) | Come al punto 150 |
| F21 | 1 | A↔S | diverso | Etichette che non si capiscono: «Corona ×30 · per ciascuno», «0 di 2» (obiettivi o persone?), «In corso da 9 g 17 h di gioco», la casella «per il mio gruppo», «Albert · nemico». | T185; T178 «non so da dove parta il conteggio»; T153; T168 | Steve | fastidio | 4 turni | «nemico» viene dal bersaglio di partenza (`MechEditor.tsx:76`) | Il testo completo al passaggio del mouse |
| F23 | 3 | N↔S | manca | Creare un PNG non chiede chi lo conosce già: il Master dimentica la visione (T181). Rivelare un PNG «tutto» mostra anche i campi del Master. | T181 «nessuno l'ha rivelato a Vesper»; ord. 122 «Vesper legge anche i campi del Master» | Alfred | fastidio | 2 | — | Alla creazione, «Chi lo conosce già?» con i presenti proposti. Una rivelazione per campi con quelli del Master esclusi in partenza |

## 2. Che cosa è successo ai rilievi dei punti 100 e 150
| Rilievo | Stato nei turni 151–200 | Evidenza |
|---|---|---|
| N32/N6 avvisi | **Risolto in gran parte** dalle Novità. Restano le lacune di F15 | T152 contatore visto senza aiuto; T153 «Come previsto»; T155, 161, 177, 179, 185, 194, 197, 200 |
| N30 «Me la prendo» nascosto | **Risolto in uso**: la riga si apre, il pulsante si trova. Resta l'aspettativa «Offerte» (F7) | T153 fatica 2; T185 «si prende in due clic», fatica 1 |
| «Passa» che si chiude da solo (7747b4d) | **Verificato chiuso**: il pannello resta aperto finché Steve preme Esc | T183 |
| Scheda che non si aggiorna | **Chiuso nei dati**: nessun valore vecchio letto in 50 turni. Steve cambia schermata per abitudine e cita ancora la «pagina vecchia» | T152, T165 contro T180 «stessi valori» |
| «Rispondi con un tiro» con il motivo vecchio | **Risolto**: il motivo si compila da solo | T154 «stavolta il motivo è diventato «Persuasione» da solo» |
| N37 primo clic su «Lancia» perso | **Confermato** | T154 «al primo clic, a pagina spostata, non è successo nulla» |
| N36 tiri | **Confermato e ripetuto** (F5) | 8 tiri |
| N35 scontro | **Confermato**, il caso più chiaro (F14) | T160 |
| N34 destino persone | **Allargato** al nome e ai compagni (F2, F3) | ord. 106, 112, 122 |
| N28 dare ai PNG | **Confermato**, e chiarito: è una questione di permesso e di interfaccia (F4) | T183; ord. 117 |
| N26 testo oggetti | **Aggravato** (F12) | T184 |
| N38 missioni ed EXP | **Confermato e allargato** (F6, F8) | ord. 113, 121, 124 |
| N31 anteprima del level up | **Confermato** (F19) | T180 |
| N41 plancia di scontro | **Confermato** (F14) | T158–160 |
| N43 tempo | **Confermato** (F10, F17) | ord. 101, 109, 110 |
| N44 incontro dalla Forgia | **Confermato**: il Cantore (PNG 34) diventa una creatura Lv 8 senza magia | ord. 102 |
| N46 generatore | **Confermato**: Kesh Lv 35, l'uomo col cappuccio Lv 31, genere «donna» | ord. 118, 120 |
| N47 oggetti nuovi in fondo | **Confermato** | T184 «ultima riga della borsa»; T187 |
| N27 scontro con una copia delle risorse | **Non rimisurato**: nessuna scrittura dalla scheda durante uno scontro | — |
| N29 «A chi» con PG sconosciuti | **Non verificabile**: menu nativo, Steve non lo vede | T183 |
| N33 «Prossimamente» con un finale raggiunto | **Non osservato** | — |
| N14 quantità dal massimo, N39, N42 | **Non osservati** | — |
| Silenzio fatto con uno status (prova chiesta) | **Non fatto**: Silenzio continua a non essere uno status | T172, T190 |
| Organizzazioni (prova chiesta) | **Provate** (F16) | ord. 98, 112 |
| Improvvisa (prova chiesta) | **Provata, fallita** (F9) | T167–170 |
| B5 stima | **Confermato**: «Mortale» per uno scontro vinto. EXP +11% contro il 14% stimato | ord. 102, 106 |
| B6 Difesa | **Confermato**. Regola decisa l'8 dicembre: niente «Difesa» | T156, T157 |
| B7 EXP e pericolo | **Confermato**: le percentuali le decide l'Auto-GM | ord. 106, 122, 124 |
| Ipotesi «la riga Conosciuta non è un pulsante» (ord. 76) | **Smentita** | T153 |
| N19 massimi diversi | **Non più visto**: smentito di fatto | — |

## 3. Classifica dei rilievi dell'intera partita (i più forti in cima)
| Pos. | Rilievo | Turni e ordini che lo provano | Ripetizioni | Stato a fine partita |
|---|---|---|---|---|
| 1 | **Elenco delle persone conosciute** (e indizi, promesse, legami del giocatore) | T76, 78, 79, 82, 88, 148, 177, 181, 182, 192, 196, 197, 198, 199, 200; ord. 38, 116 | circa 15 (Steve), 2 (Alfred). Prima fatica del bilancio di Steve | Manca. Non ancora deciso |
| 2 | **Tiri liberi senza soglia, bonus, caratteristica né verdetto** | T55, 60, 61, 67, 81, 96, 98, 111, 112, 115, 116, 127, 131, 151, 154, 172, 174, 175, 187, 190, 193, 195; ord. 27, 33, 40, 49, 50, 100 | circa 22 tiri. Terza fatica del bilancio | Ramo `tiro-matematica`, non unito |
| 3 | **Scontro con il solo turno base**: non letale, gesti, oggetti, sorpresa, PNG alleati | T83, 99, 106, 133, 141, 143, 144, 158, 159, 160; ord. 41–43, 52, 58, 66, 89, 91 | circa 18. Seconda fatica del bilancio | Regole decise l'8 dicembre; D502 in parte; non costruito |
| 4 | **Compagni, prigionieri, destino e nomi delle persone** (alias, nome non modificabile) | ord. 60, 61, 64, 69, 70, 74, 87, 92, 96, 100, 106, 112, 115, 116, 122; T135, 177, 182 | circa 18 | Regole decise; il nome si cambia già lato server (F3) |
| 5 | **Dare oggetti e Corone ai PNG, scambiare** | T103, 113, 138, 140, 146, 147, 150, 176, 183, 188; ord. 55, 63, 74, 85, 87, 117 | circa 16 | Ramo `offerta`, non unito |
| 6 | **EXP senza gesto, senza fonte, senza avanzo né bonus** | ord. 38, 47, 70, 71, 74, 81, 82, 95, 106, 113, 122, 124; T75, 94, 145, 161, 194 | circa 17 | Regola decisa (EXP del finale); non costruito |
| 7 | **Testo degli oggetti illeggibile** (anche valore e peso) | T101, 104, 122, 125, 135, 138, 140, 150, 177, 184, 187; ord. 69, 96 | circa 13 | Ramo `scheda-oggetto`, non unito |
| 8 | **Missioni**: offerta senza titolare, modello contro partecipazione, finali e obiettivi non spiegati, scadenze relative | T66, 123, 124, 128, 129, 130, 153, 185, 189, 192, 194, 197; ord. 37–38, 75, 76, 98, 107, 113, 118, 121, 122, 124 | circa 22, sparsi | Offerta nel ramo; modello e partecipazione aperto |
| 9 | **Orari**: ora vera contro ora del mondo, +1 h in «Prossimamente», ora del mondo non fissa | T68, 148, 153, 171, 172, 173, 177, 187, 189, 190, 194, 195; ord. 41, 70, 71, 94, 97 | circa 17 | Deciso (ora del mondo); il +1 h è da verificare nel codice |
| 10 | **«Il tempo passa»**: chip illeggibili, nessun «fino a», veglia e viaggio, eventi che non scattano | ord. 30, 33, 34, 37, 39, 40, 46–49, 61, 93, 94, 101, 107, 109, 110, 112 | circa 18 (solo Alfred) | Deciso in parte; non costruito |
| 11 | **Status** non visibili, senza effetto in cifre, non rivelabili, durate incoerenti; Silenzio non è uno status | T70, 95, 97, 131, 152, 155, 172, 174, 175, 190; ord. 48, 52, 97, 115, 116 | circa 15 | Fra i difetti in `punti-aperti.md` |
| 12 | **Scontro e scheda con due copie delle risorse** (difetto) | T108, 109, 117, 118, 134; ord. 52, 59, 80 | 8 | In parte in D502; non rimisurato |
| 13 | **Improvvisa** che legge «Danno», sfere invisibili | T167–170, T200 | 5 turni, blocca | Nuovo, da correggere |
| 14 | **Sessione di 12 ore** e rientro dettato dal Master | T162, 163; ord. 104, 108 | 1 episodio, blocca | Deciso; non costruito |
| 15 | **Organizzazioni e reputazione**: campi mancanti, posto nascosto, scala oscura | ord. 72, 74, 97, 98, 112, 113, 123; T155, 196 | circa 9 | Deciso in parte |
| 16 | **Forgia › Incontro e generatore PNG** (gruppo di 7, livello 101, nessun riuso, livelli fuori ruolo) | ord. 34, 40, 49, 55, 62, 64, 72, 77, 78, 82, 87, 95, 102, 118, 120 | circa 15 (Alfred) | D502 in parte; preset da ripensare |
| 17 | **Interfaccia**: primo clic perso, messaggi della plancia, pannello delle Novità, nomi troncati | T81, 96, 112, 115, 117, 127, 131, 133, 141, 153, 154, 155, 156, 158, 197 | circa 15, fastidio | Ramo `layout-stabile` per il primo clic |

## 4. Le cinque fasce
### 1. UI e UX
F13, F9, F15, F21; anche F12, F14. Due blocchi veri: la sessione che scade senza avviso e Improvvisa, dove ciò che conta (l'effetto) sta sotto e ciò che il giocatore scrive («Che cosa fa») non conta. Il resto è attrito: il pannello delle Novità che non si chiude, le etichette che vanno indovinate, il primo clic che va a vuoto.

### 2. Profondità e fruibilità del dato
F1, F5, F10, F11, F12, F19; anche F8, F18. Il programma sa più di quanto mostri. La visione c'è, l'elenco delle persone no. Lo status agisce (−5 DEX), ma non dice di farlo. Le ore vengono da due letture diverse. Il risultato peggiore è il T155: Steve attribuisce alla catenella un +5 DEX che era la fine del Torpore.

### 3. Creazione delle entità e azione al tavolo
F2, F3, F4, F6, F7, F8, F14, F16, F17, F23. La fatica di Alfred resta media (2,4), ma i passi per ordine crescono: 70–95 negli ordini di missione. Il costo sta nelle doppie scritture fra modello e partecipazione, nell'EXP a mano e nei dati del mondo che non hanno posto (compagni, posizione, deposito, nome). Molte domande ormai hanno una regola dell'8 dicembre e aspettano soltanto il pezzo.

### 4. Bilanciamento
Conferme di B5, B6, B7, B8 e F18. Il Supervisor segnala, non decide:
- La stima «Mortale» non corrisponde all'esito.
- L'EXP dello scontro (+11%) è sotto la stima (14%).
- Le EXP delle missioni (+20, +15, +10, +15) le sceglie l'Auto-GM al momento.
- Il tetto al 100% cancella l'avanzo.
- Silenzio va in overcast a ogni lancio (Ventus grado 0) e nessuno lo toglie.
- Le soglie dei tiri liberi (×2 della caratteristica) sono inventate turno per turno.

### 5. Funzioni nuove utili (come pezzi)
- **«Chi conosco»** del giocatore, letto dalla visione, con nomi, stato e luogo, e pagine del Diario collegabili alle entità.
- **La scelta dell'effetto** in Improvvisa, prima delle sfere, e un bersaglio «nessuno».
- **Un legame PG→PNG con ruolo** (compagno, prigioniero, scorta) e gli status di custodia con «Si trova a».
- **Un gesto EXP** con delta, motivo, registro, bonus e avanzo, e l'EXP come dato del finale.
- **La propagazione** dal modello alle partecipazioni aperte, con l'avviso di divergenza; l'obiettivo legato al finale.
- **Un contenitore di oggetti** con titolare PG, PNG o possedimento (deposito).
- **Un evento del calendario che scatta** in Richieste.
- **Il nome del PNG modificabile** dall'interfaccia (il server lo accetta già) e gli alias.
- **Le Novità per sezioni** anche per organizzazioni, obiettivi e finali.
- **La sessione** che si rinnova e il link di rientro.

## Da non toccare
- **Novità**: «Le «Novità»: il pulsante con il contatore e l'elenco di ciò che cambia … Mi dava subito la prova che il Master mi aveva dato qualcosa» (T200, prima cosa piaciuta). Il contatore è stato trovato senza aiuto al T152–153. I «Mi è mancato: un avviso» scendono da 9 turni su 50 (101–150) a 4 (T153, 177, 189, 195).
- **Missioni con «Me la prendo»**: «La missione si legge e si prende in due clic» (T185, fatica 1). Il lato del Master vede la partecipazione all'istante (ord. 119: «si collega bene al lato del Master»).
- **I finali che si accendono da soli**: «Il finale con «Chiudi» si accende da solo appena la condizione è vera» (ord. 122), con il resoconto «Riuscita con … Obiettivi fatti 4 di 4» (ord. 124).
- **Diario e Racconto della sessione**: «Scrivere il Diario è semplice e veloce» (T199, fatica 1), con la data di gioco proposta da sola e il racconto che si riempie da solo.
- **Il level up fatto dal giocatore**: «I punti sono confermati e restano dopo il ricaricamento» (T180). Il +1 automatico e le derivate sono aggiornati (T179).
- **Silenzio con la stima prima del lancio**: «costo, overcast e Backlash 10% gravità 3», MP 220→195 giusti (T172); il backlash arriva come status (T174).
- **Lo status che scade da solo**: il Torpore «scade da solo», DEX e SP tornano (ord. 99, T154).
- **La richiesta di tiro che compila il motivo** (T154) e la barra «Apri la plancia di scontro» con il puntino (T158).
- **«Sposta» del Master** fra PNG e PG, che arriva fra le Novità (ord. 117, 125, T200).
- **«Password provvisoria»** trovata in 7 passi (ord. 108). Il percorso è giusto, ma il rientro va cambiato (F13).

## Artefatti della simulazione
- **Latenze di 5–10 s** sentite da Steve (T158, 165, 200): il server risponde in 5–330 ms (nota del T165). Non vanno contate, nemmeno nel suo bilancio.
- **La password provvisoria rifiutata** (T163) è una regola dell'agente, non un comportamento umano. Il rilievo sul rientro autonomo resta valido.
- **«Aethermoor» dimenticato** (T164): memoria dell'agente dopo la compattazione. Vale solo il rilievo minore «il nome del mondo non compare».
- **«Preview not found»** (T166) e il cambio delle schede (seed, tab-1): banco.
- **Il limite di 15 azioni per turno** lascia lavori a metà: il level up (T179), il tiro rinviato (T189), la catenella non controllata (T199). Non sono dati sul programma.
- **Riassunti di contesto** nel registro al T152 (Steve) e agli ordini 112 e 121 (Alfred): quel testo non viene dal Master.
- **Suggerimenti di posizione** dopo la regola del punto 150, contaminano la trovabilità:
  - T169 «cerca tu come dire al programma che l'effetto è uno status»;
  - T172 «il programma ti dice che ore sono»;
  - T173 «Il programma ora dovrebbe dirti che è il 4 Quinto»;
  - T179 «guarda le Novità e la scheda»;
  - T189 «Nella missione … ora c'è qualcosa di nuovo: guardala»;
  - T194, 196, 197, 200 «guarda le Novità».
  
  Solo T152–155 e T185 sono prove pulite delle Novità e di «Me la prendo».
- **Regole decise dall'Auto-GM** (vanno nelle Domande):
  - la soglia DEX×2 = 58 e INT×2 = 42;
  - il bonus che si sottrae con «Sotto» e i malus +5 e +10;
  - la resa del Cantore senza tiro;
  - le EXP delle missioni;
  - la Corona per Mysteria;
  - il tetto al 100%;
  - la spiegazione di «Neutrale −100»;
  - la luna al 4 Quinto.
- **Inferenze di Steve** credibili e da contare (sono dati di oscurità): il +5 DEX attribuito alla catenella (T155) e lo «scatto» che toglie SP (T152).

## Errori di banco del regista (separati dai difetti del programma)
1. **Ordine 125 mandato insieme al turno 199**, non prima, contro la regola del banco (nota all'ord. 125).
2. **Alba narrata prima dell'orologio** (T195): Steve legge 10 Quinto 00:00. Corretto al T196.
3. **Visione del PNG dimenticata** alla creazione della Prima Voce (T181): Steve cerca invano. Il prodotto ne ricava F23.
4. **Contraddizione dell'Auto-GM**: al T162 «Ottone ti promette tre uomini fidati per la notte della luna nuova»; al T174 «gli uomini di Ottone sono rimasti a Lumengarde». La nota del T173 («mai concordati per le Rovine») è inesatta: l'errore è del Master, non di Steve.
5. **Suggerimenti di posizione** dopo il T179, contro la regola chiesta al punto 150 (elenco sopra).
6. **Sessione del Master scaduta** (ord. 104) e **correzione di `confirm()` persa** dopo la ricarica (ord. 104 bis). Fatti del banco; i rilievi di prodotto restano (F13, F14).
7. **Il T156** «Il programma non ha niente di nuovo da farti fare» toglie a Steve un motivo per esplorare la scheda.

**Difetti del programma** (non di banco) visti in questa parte:
- le sfere di Improvvisa non si vedono scelte;
- «600 turni» contro «60 min»;
- l'anteprima del level up;
- l'«Overcast» sulla daga;
- l'uscito che resta sulla plancia;
- il Cantore fra i «Caduti»;
- il «Guardiano · sconfitta, 0 turni» nel Diario;
- «Combattimento · Turno 2» senza scontro;
- il pannello delle Novità che non si chiude;
- l'ora del Tavolo contro quella di «Prossimamente» (+1 h, da verificare).

## Domande al Master (aperte o parcheggiate nei turni 151–200)
1. **Avanzo di EXP oltre il 100%** (ord. 113, parcheggiata). Passa al livello dopo, come per il famiglio (D452)? Un'EXP sola può far salire di più livelli?
2. **Bonus EXP** (1,1%). Vale anche per l'EXP data dal Master o dal finale (ord. 122, 124)?
3. **Soglia del tiro libero.** DEX×2 (T190) e INT×2 (T193, T195) sono stati decisi al momento, **da confermare**: è un valore di partenza che il programma può proporre, o resta sempre scelto dal Master?
4. **Verso dei modificatori con «Sotto»** (T175: 19 − 15 = 4; i malus +5 e +10 si sommano). Che cosa danno «Critico» (2–9) e «Supercritico» (1) in un tiro libero (T154, T193)?
5. **Caratteristica del tiro**: «presa e forza» è Forza o Destrezza (T175)? Lo dice il Master caso per caso?
6. **Corona di Mysteria contro Corona di Valeria** (T185–186: «valgono più delle vostre»; per la lore 2,3 a 1). Una moneta sola o due oggetti?
7. **Silenzio.** Solo su di sé o anche su altri (T158)? L'overcast a ogni lancio (Ventus grado 0) va tolto dal Master, o Vesper deve studiare Ventus?
8. **Organizzazioni.** Possono essere nascoste e rivelate? Che legame c'è fra un seggio di regno e un'organizzazione (Casata Electrum doppia, ord. 113)? Nocturn va resa organizzazione?
9. **Reputazione.** Quanto vale «moderato» (−100 su ±1000, ord. 123)? Serve un cambio per fasce? Il giocatore deve vedere la scala o il motivo («Neutrale −100», T196)?
10. **Visione «tutto»** di un PNG (ord. 122): quali campi vede il giocatore («Vuole», «In questi giorni»)?
11. **Status di un PNG.** Il sigillo di Liria si rivela al giocatore, e come (ord. 115, 116)?
12. **Esito della missione.** Un finale alternativo senza paga è «riuscita» (T194)? L'esito è un dato del finale?
13. **Obiettivi delle strade alternative.** Devono comparire fra le cose da fare (T189)?
14. **EXP decise al momento**: missioni +20, +15, +10, +15; scontro +11 contro una stima di 14. Da confermare.
15. **Iniziativa.** «Vesper 25» nell'ordine di turno e «Iniziativa 12,4» nella scheda sono due grandezze o un difetto (T158)?
16. **Carico.** Superare il «Carico massimo» ha un effetto (ord. 120)?
17. **Deposito.** Un oggetto lasciato in una stanza va rappresentato (ord. 121), o resta in inventario come deciso al tavolo?

## Il bilancio di Steve al turno 200, confrontato con i dati
| Che cosa dice Steve | Che cosa dicono i dati | Giudizio |
|---|---|---|
| Piace 1: le Novità | Trovate da solo (T152–153). Ogni cambio coperto è arrivato (oggetti, status, EXP, missioni, reputazione). Gli avvisi mancati scendono da 9 a 4 | **Confermato**. Le lacune (F15) sono vere ma minori |
| Piace 2: le missioni | «Me la prendo» a fatica 2 e 1; obiettivi letti in un clic (T178). Però la chiusura non gli ha detto il finale due volte (T194, T197) | **Confermato in parte**: il giudizio vale per la lettura, meno per la chiusura |
| Piace 3: il Diario | T199 fatica 1, racconto ricco | **Confermato**. Steve non ha notato che i Legami del Diario sono vuoti per costruzione (F1) |
| Fatica 1: le persone | 7 richieste in 50 turni, sei posti cercati al T182, «Passa» solo ai PG al T183 | **Confermato**: è il rilievo più forte della partita |
| Fatica 2: scontro e Improvvisa | T160 «uccidere o non fare nulla»; T168–170 fatica 4, i valori più alti della parte | **Confermato** |
| Fatica 3: tiri a mano, più attese, pagina vecchia, ore, sessione | Tiri: confermato (8 tiri, nessuna soglia). Ore: confermato (F10). Sessione: confermato (F13). **Attese: smentito come dato del programma** (5–330 ms, il resto è banco). **Pagina vecchia: smentito nei dati**: nessun valore sbagliato letto dal T145 | Tre su cinque confermati |
| «fatica 1-2 nell'ultima parte» | Media 1,7 | **Confermato**, ma 7 turni senza nessun clic abbassano la media |
| «mi dicevi "è un limite del programma" troppe volte» | Detto in modo esplicito almeno 5 volte qui: T157 (Difesa), T170 («lasciamo perdere»), T183 («è un difetto del programma»), T189 («è un suo limite»), T190 («è il programma che lo mette in lista») | **Confermato** |
| «Tornerei: sì, per il mondo e le storie» | Il giudizio al Master vero (T164: «vivo e coerente») concorda | Dato qualitativo coerente |

## Per la prossima partita
**Prima di giocare**
- Unire i rami `scheda-oggetto`, `tiro-matematica`, `offerta`, `layout-stabile` e `lato-master`. Rinnovare la sessione, o almeno annotare l'ora d'ingresso.

**Da provare**
1. **Leggere un oggetto** (una lettera con un testo a parti).
2. **Un tiro libero** con soglia, modificatore ed esito.
3. **Dare a un PNG e scambiare** (pagare l'oste).
4. **Una missione offerta da un PNG** con «Accetta» e «Rifiuta».
5. **Un colpo «per stordire»**, un PNG alleato nello scontro e la promozione di un esemplare.
6. **Silenzio come status** con il +15 nel tiro.
7. **Improvvisa** dopo la correzione dell'effetto e delle sfere.
8. **Una scrittura dalla scheda durante uno scontro**, per rimisurare N27.

**Profilo di Steve**
- Un secondo giocatore (o un secondo PG) per «Passa», le offerte fra PG e «A chi».
- Un profilo diverso: guerriero diretto, o giocatore da telefono, per coprire l'interfaccia mobile mai toccata.

**Ordini ad Alfred**
- Un PNG che cambia nome a metà storia.
- Un prigioniero che viaggia con il gruppo.
- Un evento del calendario che deve scattare.
- Una modifica del modello di missione con partecipazioni aperte.

**Banco**
- L'ordine sempre prima della scena.
- Nessun «guarda le Novità» o «guarda la missione»: dire «cerca».
- Controllare che il racconto non contraddica le promesse già fatte (T162 e T174).
- Togliere il limite di 15 azioni nei turni di prova, o dichiararlo nei rilievi.

File letti:
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\registro.md` (turni 150–200 e note)
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\alfred.md` (ordini 97–125)
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\supervisor-punto-100.md`
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\supervisor-punto-150.md`
- `C:\Project\Statisfy Sheet Manager\reports\Tavolo\2026-12-07 Prima serata\punti-aperti.md`
- `C:\Project\Statisfy Sheet Manager\.claude\skills\tavolo\riferimenti\fasce.md`

File verificati nel codice:
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\combat\ComponiImprovvisato.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\mech\MechEditor.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\styles\use-ability.css`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\Novita.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\components\calendario\Prossimamente.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\pages\Png.tsx`
- `C:\Project\Statisfy Sheet Manager\frontend\src\api\png.ts`
- `C:\Project\Statisfy Sheet Manager\frontend\src\pages\Plancia.tsx`
- `C:\Project\Statisfy Sheet Manager\backend\app\novita.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\calendario.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\calendari.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\tempo.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\routers\png.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\mech.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\config.py`
- `C:\Project\Statisfy Sheet Manager\backend\app\auth.py`
