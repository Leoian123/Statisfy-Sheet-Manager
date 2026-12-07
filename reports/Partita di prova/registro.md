# Partita di prova con un giocatore LLM

Il Master è l'autore; il giocatore è l'agente `giocatore` (`.claude/agents/giocatore.md`, senza strumenti);
il tramite è la sessione di Claude Code, che vede entrambi i ruoli. Database: una copia di `statisfy.db`
nella scratchpad, mai il DB vero.

## Regola del tramite

Al giocatore passa solo:
1. le parole del Master, così come sono;
2. il testo dello schermo come lo vede il giocatore: il frontend nel pannello browser, con il **suo** login
   (il Master usa il proprio browser). Le azioni che il giocatore dichiara sullo schermo le esegue il tramite,
   alla lettera; se un'azione non si può eseguire così com'è detta, è un'osservazione.

Il giocatore parte da zero: una persona che apre STATISFY per la prima volta, senza account né PG.

Ogni pacchetto mandato al giocatore è riportato qui sotto, turno per turno.

## Che cosa si misura a ogni turno

**Il passaggio di informazioni**
- Che cosa ha dato il server al giocatore (rotte, quantità).
- Che cosa ha usato il giocatore per decidere.
- Che cosa ha chiesto e non c'era (un buco della visione o dell'interfaccia).
- Fughe: il giocatore sa qualcosa che non doveva sapere.

**Il lato del tavolo (giocatore)**
- La dichiarazione si traduce in un gesto senza interpretare? Quanti passi, quali 422.
- Che cosa ha confuso il giocatore («Fuori dal gioco»).

**Il lato del Master**
- Quanti passi e quali schermate per applicare l'esito.
- Che cosa il Master ha dovuto decidere a mano che il programma poteva proporre.
- Attriti, attese, errori.

**Le proposte**
- Per il tavolo, per il Master, per la visione. Ogni proposta cita il turno che l'ha fatta nascere.

## Che cosa migliorare (dalla prima prova, fino al turno 14)

Una riga per voce; fra parentesi il turno da cui nasce. **Difetto** = il programma sbaglia; **Attrito** = funziona
ma pesa sul giocatore o sul Master; **Pezzo mancante** = una cosa che non c'è (va deciso se serve);
**Testo** = parole o etichette. Nulla è ancora deciso né corretto.

**Difetti**
1. Le Vesti Sacre dicono «Difesa magica 5» ma indossate non contano (1,6 invece di ~7,4); il valore è nella
   descrizione, non nella meccanica o nel calcolo. Da controllare tutte le dotazioni di partenza (13, 14).
2. Il regno di partenza è preselezionato sul primo in ordine alfabetico (Abyssos): chi conferma senza guardare
   parte nel posto sbagliato (10, confermato da Steve al turno 10).
3. L'anteprima della creazione calcola «con l'equipaggiamento di partenza indossato», ma il PG nasce con tutto in
   borsa: i numeri visti scegliendo non sono quelli del PG appena nato (12).

**Pezzi mancanti**
4. Nessun modo di entrare da soli: niente «Registrati», niente invito; l'account lo crea solo il Master (1).
   Scelta di prodotto: registrazione aperta, con approvazione del Master, o link d'invito.
5. Il giocatore non può scrivere il proprio aspetto: la creazione non lo chiede e il profilo lo cambia solo il
   Master (3).
6. I regni alla creazione sono tutti uguali: manca il consigliato / nascosto / visibile ma muto del tavolo
   (la visione applicata a chi non ha ancora un PG) (5).
7. Nessun «per iniziare guarda qui» dopo la creazione; le quattro icone non dicono da dove cominciare (11).
8. Nessun posto dice quanto fa un colpo con l'arma impugnata (14); l'anteprima non mostra il bonus EXP che la
   descrizione di INT nomina (9).
9. Il riquadro del calcolo non elenca che cosa si indossa e che cosa entra nel conto (proposta di Steve, 14).
10. Nessun legame fra classe e regno che permetta un avviso come quello del Master su Valheim (6); il Chierico ha
    un miracolo di Luxor senza una riga di reputazione con lui (11).

**Attriti**
11. **Le classi non raccontano niente** (fuori partita): quattro rettangoli uguali, nessuna immagine, icona o
    colore, nessuna frase d'atmosfera né ruolo; una carta e mezza per schermata, impossibile confrontarle. «La tua
    voce ha fatto il lavoro che lo schermo non fa.»
12. La scelta della classe non si annuncia: nessun «Scegli», nessuno stato iniziale; si scopre provando (8).
13. Vestirsi è un compito non spiegato: tre azioni a ogni PG nuovo; si deduce da «Indossato» vuoto (12, 13).
14. La scheda si apre sulla linguetta «Titoli» vuota invece che su ciò che il PG può fare (11).
15. Il regno sta nel riepilogo, dopo le statistiche, quando l'attenzione è calata; l'avviso finale parla di nome
    e statistiche, non del regno (10).

**Testi e accessibilità**
16. «Concede» ed «Equipaggiamento» ripetono gli stessi oggetti; «× 1 · una volta, e resta» è lingua del
    catalogo (8, fuori partita).
17. Riepilogo: «Equipaggiamento: Lo dà il Master» contro la dotazione mostrata al passo 2 (10).
18. «Potenza non ancora definita» nel dettaglio di un miracolo di partenza (12).
19. «Il dio chiude le ferite di un alleato»: non dice se chi lancia è un alleato di sé (3, 12).
20. Accessibilità: quattro link senza nome nell'intestazione; carte delle classi non interattive; «Indossa» che si
    annuncia «Occupa Torso»; «⇄» e «✕» (7, 8, 12).

**Da non toccare (confermati dalla prova)**
- I quattro passi numerati della creazione (7).
- L'anteprima delle derivate al passo delle statistiche (9: «esattamente ciò che mi mancava»).
- Il calcolo al passaggio con i numeri usati: ha fatto trovare il difetto 1 al giocatore da solo (14).
- Il bordo dorato della selezione; «Tutto ciò che porta è indossato» (fuori partita, 13).

**Limiti della prova** (per leggere la lista con giudizio)
- Steve è un giocatore troppo diligente: legge tutto, non sbaglia i conti, non clicca a caso.
- Legge solo testo: il giudizio visivo (11) passa da una descrizione del tramite.
- Il lato del Master nel programma non è ancora stato provato.

## Turni

### Turno 1 — l'accoglienza (fuori dal programma)

Pacchetto a Steve: solo le parole del Master (nessuno schermo). Steve gira come agente generico su Sonnet con la
persona di `giocatore.md` e l'ordine di non usare strumenti: il tipo `giocatore` è caricato all'avvio della sessione
con la versione senza strumenti validi e la sessione lo rifiuta.

Risposta: Steve, 27 anni, magazziniere notturno, casual arrivato tardi, capsula a rate; esplorare, artigiano o
supporto; paura di perdere tutto e di restare indietro. Domande: la morte ha conseguenze serie? L'account lo dà il
Master o lo crea lui?

Osservazioni:
- **Tavolo.** La prima cosa che il nuovo giocatore chiede è la morte: il programma ha la regola (−1,5 livelli, −3
  per Hubris) ma nessun posto dove un giocatore la legge prima di giocare.
- **Tavolo e Master.** «Mi dai tu un account o lo creo io?»: nel programma lo crea solo il Master; manca un invito
  o un percorso di ingresso che il giocatore possa seguire da solo.
- **Canone.** «Restare indietro rispetto a chi gioca da mesi» è la paura dell'asincronia vista dal giocatore.

### Turno 2 — dentro la capsula, il nome

Pacchetto a Steve: solo le parole del Master, con la finestra del Sistema «Nome:___».

Risposta: il PG si chiama **Steve**; chiede se serve un cognome o un titolo; «sullo schermo» cerca un Conferma o un
Avanti; in gioco osserva il vuoto. Fuori dal gioco: non sa se la creazione prevede altre scelte (classe, aspetto,
statistiche) o se arrivano dopo.

Osservazioni:
- **Tavolo.** La finestra del Sistema del Master è già, nella finzione, il primo passo della creazione guidata del
  programma (`POST /api/characters`: nome, classe, statistiche, regno). Il giocatore si aspetta i passi
  successivi e non sa quanti sono: un'indicazione «passo 1 di 4» toglierebbe il dubbio.
- **Programma.** «Steve» passa le regole del nome (3–15 lettere o cifre, unico).

### Turno 3 — lo specchio e le classi

Pacchetto a Steve: solo le parole del Master (specchio, aspetto, quattro classi).

Risposta: aspetto invariato; sceglie il **Chierico** («base sicura», incuriosito da luce e ombre). Domande: la
cura funziona anche su di me? L'artigianato si impara da un maestro o anche da soli? Fuori dal gioco: non sa che
cosa cambia fra le classi (statistiche? limiti sulle armi?) né che cosa siano «altre particolarità»; si aspetta una
scheda con i numeri e non l'ha ancora vista.

Confronto con il programma (`GET /api/classi/creazione` da giocatore): le dotazioni coincidono, tranne le
**monete** del Guerriero (nel programma il denaro lo dà il Master, D161). Cura Minore è un miracolo di **Luxor**:
il Chierico nasce con un miracolo di un dio che il giocatore non ha ancora nominato (reputazione con Luxor:
Ignoto per chi parte).

Osservazioni:
- **Programma, aspetto.** Lo specchio offre l'aspetto, il programma no: la creazione non chiede il profilo e il
  profilo lo cambia solo il Master. Il giocatore non può scrivere il proprio aspetto.
- **Tavolo.** Il giocatore vuole i numeri prima di scegliere («che cosa cambia davvero tra le classi»). La
  creazione del programma mostra `concede` per classe ma non le differenze di statistiche (le classi di
  partenza non ne danno: le statistiche si scelgono a parte con 20 punti). Va detto, o il giocatore pensa che
  ci siano.
- **Canone.** Il Chierico pesca un miracolo di Luxor senza aver scelto il dio: è un aggancio narrativo (luce e
  ombre), ma il giocatore non lo sa ancora.

### Turno 4 — le statistiche

Pacchetto a Steve: solo le parole del Master (quattro statistiche, 20 punti, consiglio).

Risposta: FOR 14, DES 12, INT 16, VIT 18 (somma 20, valida per `POST /api/characters`). Chiede conferma che i 20
punti siano in totale. Fuori dal gioco: «20 punti da distribuire in ognuna di esse» era ambiguo; non sa che cosa
cambiano le statistiche né che cosa valgano 14 o 18.

Anteprima del programma (`POST /api/rules/preview` da giocatore): HP 370, MP 210, SP 180, difesa 1,8, critico
5,3%, moltiplicatore magico 1,16, rigenerazione 1,8 HP/min, lettura 11,6 e altre 15 derivate.

Osservazioni:
- **Tavolo.** Il giocatore sceglie al buio: il programma ha già l'anteprima live delle derivate, il tavolo a voce
  no. Mostrargliela mentre distribuisce è la risposta alla sua domanda.
- **Master.** Il «due ultime cose» ne ha elencata una: la seconda (il regno) è rimasta implicita, e il giocatore
  non l'ha notata. Una creazione con i passi numerati lo eviterebbe anche al Master.
- **Regole.** Cura Minore cura 40–60 HP su 370: circa un sesto della vita di un Chierico appena nato, a 25 MP su
  210 (8 lanci). Da tenere d'occhio quando proverà la cura.
- **Master (sua lettura).** Il regno non notato non è un difetto del giocatore: davanti alle statistiche si
  ottimizza il primo impatto, non il dopo. Per il Master la scelta delle statistiche iniziali è la più
  importante prima del livello 5: il programma deve aiutarla (anteprima delle derivate) più di ogni altro passo.

### Turno 5 — la mappa dei regni

Pacchetto a Steve: solo le parole del Master (la mappa con il filtro: Valeria, Qadesh, Mysteria, Valheim; le voci
«????» a filtro tolto; Frostland visibile, «solo ghiaccio»).

Confronto con il programma (`GET /api/regni/partenza` da giocatore): 12 regni, tutti visibili e tutti
sceglibili, con la frase «opportunità»: Abyssos, Accademia di Traysimos, Boudicca, Eldermoor, Frostland, Impero
Celeste, Libertaria, Mysteria, Qadesh, Raijin, Valeria, Valheim.

Osservazioni:
- **Pezzo mancante?** Al tavolo la scelta del regno ha tre stati: **consigliato** (nel filtro), **nascosto**
  («????»), **visibile ma muto** (Frostland, solo ghiaccio). Il programma ne ha uno: tutti uguali. È la visione
  applicata alla creazione: che cosa il Master rivela al giocatore prima che abbia un PG.
- **Tavolo.** Le descrizioni del Master sono scene (torri, bassifondi, delegazioni); quelle del programma sono una
  riga di «opportunità». La riga basta a scegliere, la scena fa venire voglia.

Risposta: sceglie **Valheim** (gilde, apprendisti, un maestro per il mestiere; Mysteria gli mette ansia, Valeria
è lenta, Qadesh troppo grande). Domande: i «????» si sbloccano più avanti o per ciò che fa? Frostland ha qualcosa di
speciale? Fuori dal gioco: che cosa fa il filtro; il punto di partenza è il primo respawn?

- **Programma, respawn.** La morte ha `respawn: "checkpoint" | "here"`, ma il punto di respawn non è un dato del PG
  che il giocatore possa vedere; il regno di partenza non lo diventa da solo.
- **Creazione chiusa nella finzione:** Steve, Chierico, FOR 14 DES 12 INT 16 VIT 18, Valheim. Tutto valido per
  `POST /api/characters` (Valheim è fra i regni di partenza).

### Turno 6 — l'avvertenza su Valheim

Pacchetto a Steve: solo le parole del Master (a Valheim un Chierico ha poco da spartire, le chiese sono altrove).

Risposta: conferma **Valheim** («cane sciolto», le classi non sono fisse, viaggerà se servirà una chiesa). Domanda:
a Valheim ci sono piccoli luoghi di culto o guaritori? Fuori dal gioco: quanto pesa il regno sul resto; apprezza
l'avviso prima della scelta («scoprirlo dopo ore sarebbe frustrante»).

Osservazioni:
- **Master.** Prima correzione preventiva del Master: la coerenza fra classe e regno l'ha vista lui. Il
  programma non lega nulla (classe, culti dei regni, chiese di Luxor) e non può avvisare.
- **Tavolo.** Il giocatore apprezza l'avviso prima della scelta irreversibile: nel programma la conferma della
  creazione è il punto in cui un avviso servirebbe.

### L'account di Steve (fra i turni)

Il tramite, come Master e su richiesta dell'autore, crea l'account `steve` (`POST /api/admin/users`, password
provvisoria generata dal server, salvata nella scratchpad della partita). Primo accesso dal frontend nel pannello
browser: la schermata obbligatoria «Nuova password» («Benvenuto, Steve. Il Master ti ha dato una password
provvisoria: scegline una tua per continuare.»); la password la sceglie il tramite (una credenziale non passa dal
giocatore). Dopo il cambio il programma porta **subito** a `/crea`, la creazione guidata.

Che cosa vede Steve: «Creazione guidata — Il System registra un nuovo Immortale. Quattro passaggi…», i passi
numerati **1 Nome, 2 Classe, 3 Statistiche, 4 Riepilogo**, e il passo 1 con «[SISTEMA] Connessione neurale
stabilita».

Correzione di un'osservazione: al turno 2 avevo scritto che serviva un «passo 1 di 4»; il programma **ce l'ha
già**. Era la creazione a voce del tavolo a non averlo. Il linguaggio del programma (Immortale, [SISTEMA],
connessione neurale) è lo stesso della narrazione del Master. Il regno non ha un passo suo: da verificare dove
compare (statistiche o riepilogo).

### Turno 7 — passo 1, il nome (schermo vero)

Pacchetto: il testo dello schermo del passo 1 (`get_page_text`). Steve scrive «Steve», controlla la regola,
preme «Avanti →». Eseguito alla lettera: nome accettato, passo 2. Fuori dal gioco: «il campo non ha un testo di
esempio, non sono certo di dove cliccare»; i quattro passi gli sono chiari.

Osservazioni:
- **Tramite (errore mio).** Il campo aveva il segnaposto «Es. Kaelen», ma `get_page_text` non legge i segnaposto:
  Steve ha lamentato una mancanza che c'era. D'ora in poi il pacchetto unisce il testo della pagina e gli
  elementi interattivi (`read_page`), con segnaposto ed etichette.
- **Programma.** Nell'intestazione ci sono quattro link senza nome (due a `/crea`, `/richieste`, `/diario`):
  un giocatore che usa un lettore di schermo, o un agente, non sa che cosa sono.

### Turno 8 — passo 2, la classe

Pacchetto: il testo del passo 2 (le quattro classi con «Concede» ed «Equipaggiamento»).

Osservazioni preliminari (prima della risposta):
- **Programma, accessibilità.** Le carte delle classi non risultano elementi interattivi: nell'albero ci sono solo
  i bottoni dei passi, «← Indietro» e «Avanti →» e due bottoni senza nome. Scegliere una classe con tastiera o
  lettore di schermo non è evidente.
- **Programma, testi.** «Concede» ed «Equipaggiamento» ripetono gli stessi oggetti; «una volta, e resta» è
  linguaggio del catalogo, non del giocatore.

Risposta: sceglie il Chierico; non trova un pulsante «Scegli» e prova a cliccare il riquadro, chiedendo se si
evidenzia. Fuori dal gioco: nessun segnale di quale classe sia scelta di default; ipotizza il senso di «una volta,
e resta»; «grado 1» non gli dice quanti HP o MP avrà.

Esecuzione: clic sul titolo «Chierico» → bordo dorato, il passo 3 si accende; «Avanti →».
- **Programma.** La selezione funziona ma non si annuncia: nessun «Scegli», nessuno stato di partenza, e la carta
  non è un elemento interattivo per l'accessibilità. Un giocatore la trova provando.

### Turno 9 — passo 3, le statistiche

Pacchetto: testo del passo 3 con i nomi dei pulsanti («Aumenta STR»…).

Osservazioni preliminari:
- **Tavolo vs programma.** Il programma dice ciò che il Master a voce non aveva detto: si può scendere fino a 1
  per avere punti extra, con penalità sotto 10. E ha l'anteprima delle derivate che Steve chiedeva al turno 4.
- **Programma.** In questo passo «← Indietro» e «Avanti →» non risultano fra gli elementi interattivi (probabilmente
  disabilitati finché restano punti): giusto, ma la ragione è solo nella riga «Distribuisci ancora 20 punti».

Risposta: rifà i conti dall'anteprima (8 Cure circa), rifiuta di scendere sotto 10 («troppo nuovo per fare il
furbo»), ripete FOR 14 DES 12 INT 16 VIT 18 e prevede HP 370, MP 210, SP 180, 78 kg. Fuori dal gioco: «bella
l'anteprima, è esattamente ciò che mi mancava»; non capisce quanto vale il «bonus EXP» di INT (l'anteprima non lo
mostra); non sa se difesa 1 è tanto o poco.

Esecuzione: i numeri coincidono con la sua previsione. (Un mio primo tentativo con 20 clic istantanei via
script ne ha registrato uno solo: limite del mio strumento, non del programma; rifatto con clic veri.)
- **Programma.** L'anteprima mostra 9 derivate: il bonus EXP che la descrizione di INT nomina non c'è. Nessun
  riferimento per capire se un valore è alto o basso.

### Turno 10 — passo 4, il riepilogo e il regno

Pacchetto: il riepilogo e il menu del regno.

Osservazioni preliminari, gravi:
- **Programma, regno preselezionato.** Il menu del regno parte su **Abyssos** (il primo in ordine alfabetico), e il
  riepilogo scrive già «Regno di partenza: Abyssos». Chi preme [CONFERMA] senza guardare parte sotto il mare.
  Il regno è l'unica scelta che il programma fa al posto del giocatore.
- **Programma, testo contraddittorio.** Il passo 2 elenca l'«Equipaggiamento» della classe; il riepilogo dice
  «Equipaggiamento: Lo dà il Master dal catalogo degli oggetti».
- **Tavolo vs programma.** «È un'indicazione: nessun bonus né malus» sul regno; il Master al turno 6 ha avvisato
  che Valheim pesa per un Chierico. Meccanicamente è vero, narrativamente no.
- **Programma.** Il regno non ha un passo suo: sta nel riepilogo, dopo le statistiche, dove (lettura del Master al
  turno 5) l'attenzione è già calata. L'avviso finale parla di nome e statistiche, non del regno.

Risposta: **se ne accorge**: «il regno è preimpostato su Abyssos, e io avevo scelto Valheim». Nota che i regni
sono 12, non i 4 della mappa; chiede se l'equipaggiamento lo riceve adesso o lo dà il Master. Fuori dal gioco:
«se non avessi riletto, sarei partito nel posto sbagliato».

Esecuzione: Valheim nel menu, [CONFERMA]. PG creato (id 9 sulla copia), il programma porta alla scheda.
- **Conferma dal giocatore** del difetto del regno preselezionato. Se ne è accorto perché aveva appena scelto a
  voce: un giocatore che arriva al programma senza la scena del Master non avrebbe avuto il promemoria.

### Turno 11 — la scheda

Pacchetto: la «Finestra di stato» (risorse, statistiche, 23 derivate, schede dei dettagli); tolto solo un riquadro
di dettaglio della Destrezza rimasto aperto dal passaggio del mouse.

Osservazioni preliminari:
- **Programma.** La scheda si apre sulla linguetta «Titoli» (0 titoli), non su ciò che il PG ha: Abilità 1,
  Inventario 3. Per un PG appena nato la prima cosa da vedere è ciò che può fare.
- **Programma.** Reputazione 0: il Chierico nasce con un miracolo di Luxor ma senza una riga di reputazione con lui.
- **Programma.** Il riquadro di dettaglio della Destrezza era aperto senza che nessuno l'avesse chiesto (il mouse
  del tramite era su quel punto dopo il clic su [CONFERMA]): un dettaglio al passaggio che compare all'apertura.

Risposta: si orienta da solo (inventario 3, abilità 1 = la dotazione e la Cura); chiede che cosa sono «Soldato
Semplice» e «PvP Bianco», se l'equipaggiamento è già addosso, che cosa fanno Iniziativa, Lettura, Furtività. Vuole
guardare inventario e abilità prima di muoversi. Fuori dal gioco: tanti numeri, utile «passa sopra»; manca un
«per iniziare guarda qui»: le quattro icone (Personaggio, Gioca, Richieste, Diario) non dicono da dove cominciare;
«Soldato Semplice» è un titolo o un rango?

### Turno 12 — inventario e abilità

Esecuzione: linguette «Inventario» e «Abilità».

Osservazioni:
- **Programma, contraddizione.** All'anteprima della creazione «valori calcolati … con l'equipaggiamento di
  partenza della classe indossato»; dopo la conferma i tre oggetti sono **nella borsa**, nulla indossato. I
  numeri visti alla creazione non sono quelli del PG appena nato (difesa e simili, se gli oggetti ne danno).
- **Programma, accessibilità.** Il pulsante visibile «Indossa» si annuncia come «Occupa Torso» / «Occupa Mano
  secondaria»; «⇄» e «✕» si annunciano «Passa» e «Butta».
- **Regole.** Cura Minore: «ferite minori di un alleato», meccanica «a un alleato». Non dice se il lanciatore conta
  come alleato: è la domanda di Steve del turno 3, ancora senza risposta.
- **Programma.** «Potenza non ancora definita» nel dettaglio di un miracolo di partenza: testo interno che un
  giocatore legge.
- **Tavolo.** Il nome di **Luxor** compare per la prima volta qui, sulla riga della Cura: il giocatore scopre il
  suo dio dall'inventario delle abilità, non dalla narrazione.

Risposta: deduce che deve indossare tutto («l'ho dedotto da INDOSSATO vuoto»); chiede chi è Luxor (dio del mondo o
del sistema?), che cosa vuol dire «0%» e se «Potenza non ancora definita» rende la cura provvisoria; vuole
equipaggiarsi e provare la cura. Fuori dal gioco: in quale slot va il Simbolo Sacro; «CD» dedotto come ricarica.

### Turno 13 — equipaggiarsi

Esecuzione: Mazza in mano principale (menu), Vesti Sacre e Simbolo Sacro con «Indossa». (Nel frattempo l'autore
aveva cliccato «Gioca» nel pannello del giocatore: riportata la scheda prima di eseguire.)

Osservazioni:
- **Regole o catalogo, grave.** Le Vesti Sacre dicono «Difesa magica 5», ma indossate la difesa magica resta 1,6
  (dal server: `bonus 0`, `explain 16/10`). Con la formula sarebbe 1,6 + 5 × 1,16 = 7,4. La descrizione promette
  un numero che la meccanica dell'oggetto non dà: o la voce del catalogo non ha il valore come dato, o il
  calcolo non lo legge. Da verificare nel catalogo (le altre dotazioni di partenza probabilmente uguali).
- **Programma.** Tre azioni per vestirsi a ogni PG nuovo; la creazione potrebbe consegnare la dotazione già
  indossata, come l'anteprima lasciava credere.
- **Programma.** Il Simbolo Sacro occupa la mano secondaria senza chiederlo: giusto, ma il giocatore se lo
  aspettava al collo; la riga lo dice solo al passaggio del mouse.

Risposta: **trova da solo il difetto della difesa magica** («le Vesti Sacre dicono Difesa magica 5, eppure è
rimasta 1,6… ho ricaricato») e distingue bene la difesa fisica (corretta). Vuole leggere il calcolo al passaggio.
Fuori dal gioco: inventario chiaro, «Indossa» intuitivo; manca quanto fa davvero un colpo di mazza (Base 20 più
la Forza?).

### Turno 14 — il calcolo al passaggio

Esecuzione: passaggio su «Difesa magica». Il riquadro: «= 16/10 = 1,6», nessuna voce delle vesti.
- **Programma, buono.** Il dettaglio al passaggio mostra la formula **e i numeri usati**: il giocatore può
  verificare da solo che l'armatura non entra nel calcolo. È lo strumento che rende visibile il difetto.
- **Programma.** Nessun posto dice quanto fa un attacco con l'arma impugnata (Base 20 × moltiplicatore fisico):
  la domanda più naturale dopo essersi armati.

Risposta: rifà il conto (1,6 + 5 × 1,16 ≈ 7,4), segnala un possibile bug senza darlo per certo; «se fossi un
giocatore vero mi sentirei preso in giro dalla descrizione dell'oggetto». Proposta sua: nel riquadro del calcolo
un elenco di «che cosa indosso e che cosa conta», per vedere subito un oggetto ignorato. Aspetta il via del Master.

### Fuori partita — la resa grafica del Chierico (domanda del Master)

Pacchetto: una descrizione neutra dello screenshot del passo 2, scritta dal tramite (Steve legge solo testo: il
giudizio visivo passa dalla descrizione, è un limite del metodo), accanto alla narrazione dello specchio.

Risposta: «una doccia fredda… sullo schermo il Chierico è un modulo da compilare». Le quattro classi identiche
(nessuna immagine, icona, colore); troppo scorrimento (una carta e mezza per schermata, impossibile confrontarle);
«Concede» ed «Equipaggiamento» ripetuti e «× 1 · una volta, e resta» come rumore; manca l'anima: nessun ruolo,
nessuna atmosfera, la frase sulle ombre sparita. Si aspettava quattro carte visibili insieme, ciascuna con
immagine o icona e colore, una frase d'atmosfera e un'etichetta di ruolo, i dettagli tecnici a richiesta. Il bordo
dorato della selezione va bene. «La tua voce ha fatto il lavoro che lo schermo non fa. Se avessi trovato solo lo
schermo, avrei scelto a caso o il Guerriero, perché è il primo» (sullo schermo il primo è il Chierico: ricordo
impreciso, il senso resta).

### Fuori partita — tre mockup del passo 2

Mockup: `mockup_classi.html` nella scratchpad della sessione (A carte affiancate 2×2, B lo specchio una classe alla
volta, C elenco e dettaglio). A Steve una descrizione neutra di ciascuno.

Scelta di Steve: **A**, perché vede tutte le classi insieme, colore + icona + ruolo le distinguono subito, la frase
sulle ombre è sulla carta, i dettagli sono a richiesta. Prenderebbe **dalla B** l'illustrazione grande della classe
scelta (sotto la griglia) e il pulsante «Scelgo il Chierico →» al posto di «Avanti →»; **dalla C** la riga «Adatto
a:» («risponde alla mia vera domanda da nuovo: fa per me?»). Scarta B come forma (le frecce: «da impaziente mi
fermerei alla prima») e C («somiglia troppo a oggi»). Avvertenza sua: nella griglia stretta la frase d'atmosfera
deve restare corta. L'ultima parola è del Master.
