# Da rivedere al ritorno

Punti emersi mentre la migrazione procedeva senza l'autore (24/11/2026). Nessuno cambia ciò che succede al tavolo
rispetto a prima, salvo dove è scritto. Le domande sulle regole del gioco, se ce ne sono, stanno in
[DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md).

## Passo 3 — Statistiche

1. **Flag di nascita (scelta tecnica 33).** Una statistica nuova con codice LCK nasce con il flag `fortuna`; con
   codice FED/FEDE o nome "Fede" nasce con il flag `fede`. Dopo la nascita conta solo il flag.
   - Perché: oggi non esiste un modo, né nelle API né nelle schermate, per mettere o togliere un flag. Senza questa
     regola, aggiungere la Fede a un PG smetterebbe di far funzionare i miracoli.
   - Attenzione: INVENTARI riga 16 chiede "nessun riconoscimento per codice o nome". Qui il riconoscimento avviene
     una volta sola, alla nascita. Va tolto quando esisterà l'editor dei flag del catalogo.
   - **Editor fatto** (Mondo → Catalogo → Statistiche, [EDITOR_CATALOGO.md](EDITOR_CATALOGO.md)): i flag si mettono e si tolgono da lì. La regola di
     nascita **non l'ho tolta** (scelta tecnica 305): vale ancora per una statistica che nasce da una scheda, perché
     toglierla cambierebbe ciò che succede aggiungendo «LCK» a un PG. Dimmi se la vuoi via.
2. **Il nome di una statistica è del catalogo (scelta tecnica 34).** Rinominare una statistica dalla scheda di un PG
   la rinomina per tutti. Prima il nome era della singola scheda. È la conseguenza del modello a entità (D1).
3. **Manca l'editor del catalogo delle statistiche**: cambiare codice, nome o flag di una statistica emergente.
   È lavoro di interfaccia, non incluso nello schema approvato.
   - **Fatto**: Mondo → Catalogo → Statistiche ([EDITOR_CATALOGO.md](EDITOR_CATALOGO.md)).

## Passo 4 — Risorse e tempo

1. **Il KI segue ancora la statistica KI (scelta tecnica 49).** Chi ha la statistica ha la barra del KI, senza che il
   Master debba assegnarla.
   - Perché: è ciò che succede oggi, e non esiste ancora una schermata per assegnare una risorsa a un personaggio.
   - Attenzione: INVENTARI §3.1 dice che una risorsa del catalogo «si possiede solo se è stata assegnata». La
     domanda è in DOMANDE_IN_SOSPESO (n. 1). Per passare all'assegnazione a mano basta togliere l'etichetta interna.
2. **Quattro campi in più rispetto allo schema approvato (scelta tecnica 52)**, tutti di sola presentazione:
   `formula.fonte`, e su `risorsa_rigenerazione` `chiave`, `etichetta`, `unita`. Senza, la scheda non sarebbe
   rimasta identica («Regen KI in combattimento», «VIT / 10 HP/min», «Regole (confermata il 19/11/2026)»).
   In più `pg_risorsa.attuale` può essere vuoto, che significa «al massimo» (scelta tecnica 48).
3. **Arrotondamento e secondi avanzati (scelta tecnica 53).** Ogni scatto è arrotondato all'intero e il resto dei
   secondi si perde. Conseguenza: con VIT 4 la rigenerazione degli HP è 0,4 al minuto, cioè 0 per sempre. È lo
   stesso arrotondamento di oggi a fine turno, ma fuori dagli scontri è nuovo: domanda n. 2.
4. **Il KI negli scontri ora sale di un intero (scelta tecnica 54)**: +17 invece di +16,83 a turno per Corax. È
   l'unica differenza di numeri di questo passo.
5. **Gli HP si rigenerano davvero** quando il Master fa passare il tempo fuori combattimento (SCHEMA §12, punto 2),
   con il valore «Regen HP» mostrato sulla scheda, bonus degli oggetti compresi.
6. **Mancano gli editor**: creare una risorsa o un contesto, cambiare una formula o una rigenerazione, assegnare una
   risorsa a un personaggio. Il programma sa già farlo (e i test lo provano), ma non c'è ancora né una rotta né una
   schermata: sono previsti con gli editor del catalogo. Fino ad allora valgono i valori di partenza.
   - **Fatto**: Mondo → Catalogo → Risorse ([EDITOR_CATALOGO.md](EDITOR_CATALOGO.md)): risorse, formule, rigenerazioni per contesto, contesti
     («Riposo» compreso) e assegnazione ai PG.
7. **Far passare il tempo non tocca effetti e ricariche della scheda**, che oggi contano i turni: scalano solo a fine
   turno, come prima. La durata degli status in secondi arriva al passo 6 (D15). Domanda n. 3.
8. **La rigenerazione nello scontro è calcolata all'inizio dello scontro** (scelta tecnica 55), come già i massimi:
   se una statistica cambia a scontro in corso, vale dal prossimo scontro.
9. **Gli scontri vanno chiusi prima di applicare la revisione** (D4): nello stato di uno scontro aperto il KI stava
   in campi che non esistono più. Nel DB reale non ci sono scontri aperti.
10. **La modalità dimostrativa del frontend** (senza server) tiene una sua copia delle formule e un elenco di prova
    delle risorse; il pannello «Il tempo passa» lì non è disponibile, come già la mappa dei legami e i PNG.
11. **Sezione PNG, modello «personaggio»**: è un'opzione dei preset oggi non usata. Se un giorno si attiva, vita, mana
    e stamina vengono dalle formule del catalogo solo nella rotta del combattimento del PNG; il testo «100 + VIT × 15»
    mostrato lì è ancora scritto a mano.
12. **Nello scontro il Master corregge a mano solo Vita, Mana e Stamina** di un combattente, come oggi; per il KI
    passa dalla plancia del personaggio.

## Passo 5 — Sfere e dei

1. **Campi in più rispetto allo schema approvato (scelta tecnica 69)** e una tabella in più, `sfera_compatibilita`
   (scelta tecnica 70). SCHEMA.md §3.3 elenca solo tipo di danno, analoga, opposta e note sui gradi per la sfera, e
   dominio, epiteto, tono e voti per il dio.
   - Perché: compatibilità, metamagie di sfera, «sfera pura», «originario» e nature affini stavano negli elenchi del
     programma e la Forgia li mostra. Senza un posto nel catalogo sarebbero rimasti nel codice.
   - Attenzione: SCHEMA.md non è stato modificato. Se approvi, va aggiornato lì.
2. **Analoga, opposta e note sui gradi sono vuote (scelta tecnica 72).** Nessuna regola le legge ancora. Domanda n. 1.
3. **I tipi di danno delle meccaniche non vengono ancora dalle sfere (scelta tecnica 73).** D3 dice che la sfera è
   l'unica fonte. Oggi la sfera ha il suo tipo di danno, ma tre elenchi restano nel programma: quello delle meccaniche
   (`mech.py`) e quelli delle resistenze nell'uso di un'abilità e nel simulatore.
   - Perché: la meccanica si controlla in molti punti senza database; cambiarla è lavoro del passo 7, con le abilità.
   - Conseguenza: una sfera nuova non ha ancora un tipo di danno utilizzabile nelle meccaniche.
   - In quegli elenchi ci sono anche Luce, Ombra e Veleno, che non sono sfere. Domanda n. 2.
4. **Riferimenti per nome che restano fino al passo 7**, tutti dentro dati non ancora migrati:
   - il grado in una sfera si cerca ancora come skill di tipo «Knowledge» con il nome della sfera (D3: Eric resta a
     grado 0 fino al passo 7);
   - `spheres: ["Vis"]` sulle abilità e le sfere delle bozze: codice della sfera, tradotto in un punto solo;
   - `god` sui miracoli salvati e il favore nella reputazione: nome del dio. La potenza del miracolo nello scontro
     confronta ancora i due nomi fra loro, senza passare dal catalogo;
   - le zone magiche («Vulcano: Ignis +2, Aqua −2») sono un elenco del programma che indica le sfere per codice;
   - i modelli di meccanica e gli status di partenza («Bruciatura» di tipo Ignis) nominano le sfere.
5. **Rinominare una sfera non cambia il suo codice.** Il nome è della voce; il codice è ciò che i dati salvati
   scrivono e ciò che la Forgia mostra oggi sui pulsanti. Finché non c'è un editor non si può cambiare nessuno dei due.
   - **Editor fatto** (Mondo → Catalogo → Magia): il nome si cambia. Il **codice resta fisso** (scelta tecnica 304):
     le abilità scritte sulle schede e le bozze lo salvano, e cambiandolo non troverebbero più la sfera.
6. **Mancano gli editor**: creare o modificare una sfera, i giudizi di compatibilità, un dio. Il programma sa già
   farlo (i test creano una sfera «Gravitas» e un dio «Aurora» e i wizard li usano), ma non c'è né una rotta né una
   schermata.
   - **Fatto**: Mondo → Catalogo → Magia ([EDITOR_CATALOGO.md](EDITOR_CATALOGO.md)): sfere con i giudizi di compatibilità, dei, domini divini.
7. **Il testo «sfera pura» dentro il campo di Spatium e Tempus** («… · sfera pura») è parte della descrizione, come
   prima: se togli l'etichetta a una sfera, quel testo va corretto a mano.
8. **«Umbris» è un alias di Umbranis (scelta tecnica 75)**: vale per la ricerca. Una reputazione scritta verso
   «Umbris» non è ancora riconosciuta come favore di Umbranis: lo sarà quando il favore punterà al dio per id.
9. **La modalità dimostrativa del frontend** (senza server) non ha la Forgia: non c'è nessun elenco di sfere o dei da
   tenere allineato.

## Passo 6a — Catalogo degli status

1. **Il passo 6 è diviso in due.** 6a (questo): catalogo degli status, etichette interne, regole di combinazione e la
   loro richiesta. 6b (da fare): gli status salvati sul personaggio (`status_istanza`), le durate in secondi con
   `avanza_tempo`, le creature come esemplari. Fino al 6b gli status vivono solo nello stato dello scontro, in
   turni, e spariscono quando lo scontro si chiude: come prima.
2. **Un campo in più rispetto allo schema approvato (scelta tecnica 89)**: `status.tipo_danno`. SCHEMA.md §3.6 non
   è stato modificato: se approvi, va aggiornato lì. Due etichette interne nuove oltre ai modificatori di prima
   (scelta tecnica 82): `invisibilita` e `valore_negativo`, da aggiungere all'elenco della §11.
3. **Due differenze di comportamento, tutte e due volute da D4** (domande 1 e 3 del passo 6):
   - «veleno» minuscolo in un'abilità è il Veleno del catalogo; prima era un'etichetta senza effetto;
   - una trasformazione toglie anche uno status «Forma» applicato direttamente.
   Nei dati reali non c'è nessuno dei due casi.
4. **Una differenza nelle risposte (scelta tecnica 92)**: nell'elenco degli status di `GET /api/forge/meta`, Gelo ha
   ora `"mod": {}`. Il frontend lo tratta già come facoltativo.
5. **L'editor delle meccaniche lascia ancora scrivere un nome di status nuovo** («Status nuovo: positivo/negativo»).
   - Perché: non esiste ancora l'editor del catalogo dove crearlo, e due modelli della Forgia usano un nome libero.
   - Cosa succede: il nome resta un'etichetta senza meccanica e non diventa mai una voce (lo prova un test).
   - Da fare con l'editor del catalogo: togliere il testo libero dall'editor delle meccaniche (D4) e decidere
     «Bagnato» e «Carica» (DOMANDE_IN_SOSPESO).
   - **Fatto** ([EDITOR_CATALOGO.md](EDITOR_CATALOGO.md), scelta tecnica 300): nell'editor delle meccaniche lo status si sceglie da un elenco, e il
     server rifiuta uno status che non è nel catalogo quando la meccanica arriva da un editor (catalogo delle abilità,
     Forgia, richieste di incantesimo). «Bagnato» e «Carica» erano già decisi (D42, D43): nessun modello usa più un
     nome libero. Le abilità già scritte sulle schede non si toccano.
6. **Le meccaniche salvate tengono il nome dello status, non l'id (scelta tecnica 86).** D4 dice che il contenuto
   passa da nome a id: avviene al passo 7, quando le abilità diventano entità. Fino ad allora rinominare uno status
   nel catalogo scollega le abilità che lo nominano con il vecchio nome; si rimedia lasciando il vecchio nome come
   alias. Oggi non c'è modo di rinominare uno status dalle schermate.
   - **Ora si rinomina** da Mondo → Catalogo → Status, e il nome di prima resta da solo fra gli altri nomi (scelta
     tecnica 310): le abilità che lo scrivono lo ritrovano.
7. **Status di base di un'etichetta (scelta tecnica 84).** Se un giorno il Master crea un secondo status senza
   genitore con l'etichetta «scudo», l'effetto «scudo» continua a usare il più vecchio. Per cambiarlo servirà una
   scelta esplicita nell'editor del catalogo.
   - **L'editor lo mostra e lo lascia cambiare** (scelta tecnica 313): la scheda dello status dice «è quello che il
     motore applica da solo per: scudo». Vale il più vecchio fra quelli di base non archiviati: archiviando quello,
     passa al successivo. Un campo apposta per sceglierlo vorrebbe una colonna nuova: non l'ho aggiunta.
8. **Il portatore di una richiesta di combinazione è «il combattente n1 dello scontro 3»** fino al 6b (SCHEMA §4.6b
   lo prevede). Una richiesta rimasta aperta dopo la chiusura dello scontro non si può più accettare: va rifiutata a
   mano. Non le chiudo d'ufficio: D24 non prevede uno stato per questo.
9. **Nessuna richiesta di combinazione fuori dagli scontri** (scelta tecnica 97): uso di un'abilità dalla scheda e
   simulatore non ne aprono.
10. **Il Master toglie ancora uno status da un combattente indicandolo con il testo mostrato** (`remove_status`),
    come prima: serve a distinguere «Forma: Lupo» da «Forma: Orso». Passa all'id dell'istanza al 6b.
11. **Mancano editor e schermate**: creare o modificare uno status, crearne un derivato, vedere e scrivere le regole
    di combinazione. Le regole hanno già le rotte (docs/API.md); creare uno status è pronto nel programma, senza
    rotta. La richiesta di combinazione compare fra le richieste del Master come «Decisione», con il contenuto per id:
    una finestra che mostri i nomi e i pulsanti accetta/modifica/rifiuta è lavoro di interfaccia.
    - **Fatto l'editor** (Mondo → Catalogo → Status, [EDITOR_CATALOGO.md](EDITOR_CATALOGO.md)): creare, derivare, modificare, archiviare, e le regole
      di combinazione. La finestra per rispondere a una richiesta di combinazione resta da fare: non è un editor.
12. **Annullare un'azione dello scontro non ritira le richieste di combinazione già aperte.** Se dopo l'annullamento
    i due status non ci sono più, accettarla dà l'errore del punto 8 e si rifiuta.
13. **Il DB reale non è ancora stato migrato da nessun passo** (è senza revisione): la prima volta che il server
    parte applica le revisioni dalla 0001 alla 0008 in una sola transazione, con la copia datata. L'ho provato su
    una copia: «Tutto a posto».

## Passo 6b — Status addosso, durate, creature

1. **Differenze visibili, tutte decise** (SCHEMA §12, punti 4–6). L'elenco completo è in [PASSO6B.md](archivio/PASSO6B.md),
   «Cosa cambia al tavolo»:
   - gli status restano addosso a PG e creature dopo la chiusura dello scontro, ed entrano nello scontro successivo;
   - il tempo fatto passare dal Master e la «Fine turno» della plancia fanno scalare gli status addosso a un PG;
   - il Master dà, toglie e modifica uno status in qualunque momento (sezione «Status addosso» della plancia);
   - le combinazioni nascono anche fuori dagli scontri, e per un PG si accettano anche a scontro chiuso;
   - uno status dato o tolto dal Master a scontro aperto compare nello scontro alla prossima azione.
   Dentro un singolo scontro numeri e registro sono identici (verificato sui dati reali: 0 differenze).
2. **Differenze nelle risposte del programma**, tutte in aggiunta:
   - scheda del PG: elenco nuovo `status`;
   - stato dello scontro: su ogni status `durata_s`, `istanza` (l'id della riga salvata) e, se c'è, `origine`; sui
     combattenti-creatura `creatura_id`;
   - «Il tempo passa»: per ogni PG l'elenco `scaduti`, e la riga del registro nomina gli status terminati;
   - correzione del Master nello scontro: campo nuovo `rimuovi_istanza` (quello vecchio resta);
   - **richiesta di combinazione: il contenuto è cambiato** (scelta tecnica 115). Al posto di `turni` c'è `durata_s`, e
     compaiono `pg_id`, `npc_id`, `creatura_id`. Nei dati reali non c'è nessuna richiesta di questo tipo.
3. **Lo scontro tiene una copia degli status, non solo gli id (scelta tecnica 101).** SCHEMA §4.6 dice «lo stato dello
   scontro conserva solo gli id delle istanze»; §4.6b dice «lo scontro continua a lavorare sullo stato… con la stessa
   sincronizzazione che oggi esiste per i PG». Ho seguito la seconda.
   - Perché: il motore non tocca il database, anteprima e «Annulla» lavorano su copie dello stato, e lo scontro chiuso
     deve restare un'istantanea leggibile.
   - Conseguenza: fra un'azione e l'altra la plancia mostra la copia. Uno status cambiato fuori dallo scontro si vede
     alla prossima azione, non subito.
4. **Tre campi in più rispetto allo schema approvato (scelta tecnica 103)** su `status_istanza`: `etichetta`, `chiave`,
   `polarita`. SCHEMA.md non è stato modificato: se approvi, va aggiornato lì.
   - `statistica_id`, previsto dallo schema per «Modifica», resta vuoto: le modifiche di oggi riguardano precisione,
     evasione e simili, che non sono statistiche del catalogo. Si decide al passo 8, con i modificatori.
5. **Chi ha causato uno status non si salva (scelta tecnica 104).** Dentro lo scontro in cui nasce tutto funziona come
   prima. In uno scontro successivo lo status non ha più un autore: domanda n. 4.
6. **Gli esemplari delle creature restano salvati dopo lo scontro**, con PV e status, e nessuno li toglie.
   - Non danno fastidio, ma si accumulano: 2 per ogni scontro con due lupi.
   - Da decidere con il bestiario: tenerli come storico, o toglierli alla chiusura dello scontro.
7. **La voce del bestiario nasce dal nome, all'avvio dello scontro (scelta tecnica 110).** SCHEMA §4.6b prevede che la
   Forgia degli incontri scelga o crei la voce.
   - Oggi la riga dell'incontro tiene ancora il nome: «Lupo» e «lupo» trovano la stessa voce, «Lupi» ne crea un'altra.
   - Si rimedia con un alias, ma non c'è ancora una schermata per il bestiario.
   - Livello e rarità della riga vanno all'esemplare; quelli della voce restano vuoti.
8. **«Usa abilità» dalla scheda non è cambiato**: gli status diventano ancora «effetti» della plancia, e gli status
   addosso al PG non entrano nel calcolo. Il passo 6a lo annunciava per il 6b (scelta tecnica 97).
   - Perché: gli effetti della plancia hanno regole loro (HP a turno, assorbimento) che gli status fuori dagli scontri
     non hanno. Sostituirli cambierebbe ciò che succede al tavolo: domanda n. 5.
9. **La «Fine turno» della plancia a scontro aperto** fa scalare gli status del PG di 6 secondi in più, oltre alla fine
   turno dello scontro. Succedeva già per la rigenerazione: sono due strumenti da non usare insieme.
10. **Solo i PG nella schermata.** Le rotte valgono anche per PNG ed esemplari di creature; la sezione «Status addosso»
    c'è solo sulla plancia dei PG. In uno scontro il Master toglie uno status a chiunque, come prima.
11. **«Il tempo passa» vale solo per i PG**, come al passo 4. Per le creature il tempo passa solo nello scontro.
12. **Durata predefinita (scelta tecnica 108).** Senza una durata vale quella suggerita dallo status e, se manca, lo
    status è perenne. Oggi nessuno status ne ha una (domanda n. 4 del passo 6a).
13. **Gli scontri vanno chiusi prima di applicare la revisione** (D4). Uno scontro lasciato aperto funziona ancora, ma i
    suoi status diventano righe salvate solo alla prima azione. Nel DB reale non ci sono scontri aperti.
14. **«Mantenuto: stop» ora rilegge risorse e status** prima di agire, come ogni altra azione dello scontro. Prima era
    l'unica che non lo faceva.
15. **Il DB reale non è ancora stato migrato da nessun passo**: al primo avvio applica le revisioni dalla 0001 alla 0009
    in una sola transazione, con la copia datata. Provato su una copia: «Tutto a posto».

## Passo 6c-1 — D37, D38, D39 (ricariche), D40, D41, D43

1. **Il passo 6c è diviso in due.** 6c-1 (questo): rigenerazione esatta, coppia statistica-risorsa, ricariche che
   scalano con il tempo, sfere senza analoga e opposta, tipi di danno per riferimento, cariche come risorse. 6c-2 (da
   fare): le decisioni sugli status (D42, D47–D53) e la parte di D39 sugli effetti della plancia, che con D52
   diventano status. **Gli «effetti» della plancia non sono stati toccati**: scalano ancora solo con «Fine turno».
2. **Lo schema approvato è cambiato in quattro punti**, tutti decisi (SCHEMA.md è aggiornato: §2, §3.2, §3.3, §3.6,
   §4.2, §4.6, §11):
   - `sfera` ha perso `analoga_id`, `opposta_id` (D40) e `tipo_danno` (D41: scelta tecnica 134);
   - tabella nuova `dominio` e colonna `dio.dominio_id`; `voce.tipo` accetta `dominio`;
   - `status.tipo_danno` (testo) è diventato `tipo_danno_sistema` + `tipo_danno_voce_id`; `status_istanza` ha in più
     `tipo_danno_voce_id` (scelta tecnica 139);
   - `risorsa.aspetto`.
3. **`dio.dominio` (testo) è rimasto nel database**, non più letto né aggiornato (scelta tecnica 135). Si toglie quando
   lo confermi, come le vecchie colonne di statistiche e risorse. Un dio creato da ora in poi lo lascia vuoto.
4. **Cambi nelle risposte del programma**:
   - i valori delle risorse (`resources`, `risorse[].value`, `risorse[].turno`, `recuperato` di «Il tempo passa»)
     possono avere decimali. Il frontend li arrotonda quando li mostra; chi usa le API direttamente li vede esatti;
   - ogni risorsa ha in più `aspetto`; «Il tempo passa» ha in più `pronte`;
   - `GET /api/status`: `tipo_danno` di uno status è un riferimento (`fisico`, oppure `voce:<id>`), non più un nome;
   - ogni status addosso ha in più `tipo_danno` (il riferimento); `chiave` resta ciò che si mostra (il nome);
   - nello stato salvato di uno scontro, `stat` di una resistenza o di un danno a turno è il riferimento. Ciò che le
     schermate ricevono resta il nome.
5. **Una barra può mostrare un numero che non basta a pagare** (99,6 si legge 100): è l'unica domanda aperta
   (DOMANDE_IN_SOSPESO, passo 6c-1). Il comportamento è quello di sempre; prima il caso non poteva capitare perché i
   valori erano interi.
6. **Gli errori di arrotondamento sono trascurabili ma esistono.** I valori si salvano con dieci decimali: un'ora
   fatta passare un secondo per volta può differire da un'ora tutta insieme di meno di un milionesimo di punto. Il
   test di proprietà lo controlla con quella tolleranza.
7. **Ricariche: quelle «in tempo reale» degli scontri non scalano.** Una ricarica scritta in ore o giorni («1 giorni»)
   resta un testo, dentro lo scontro, come prima. D39 riguarda le ricariche a turni della plancia.
8. **Ricariche: la «Fine turno» della plancia a scontro aperto** le fa scalare come già fa con risorse e status
   (punto 9 del passo 6b). Le ricariche dello scontro sono un elenco separato, dentro lo scontro.
9. **«Chi è immune allo status Veleno è immune al suo danno» (D41) non è stato scritto**: oggi non esiste nessuna
   immunità a uno status, quindi non c'è nulla da collegare. La struttura lo permette (il danno porta l'id dello
   status): si fa quando esistono le immunità, con i modificatori (passo 8).
10. **Il tipo di danno di un miracolo non deriva ancora dal dominio del suo dio** (D41): i miracoli diventano entità
    al passo 7. Il dominio è pronto: ogni dio ha il suo, per id, ed è già un tipo di danno. Fino ad allora la
    meccanica di un miracolo indica il tipo a mano, scegliendolo dall'elenco.
11. **Le meccaniche salvate tengono il nome del tipo di danno** (scelta tecnica 137), come già per status, sfere e
    risorse. Rinominare una sfera o un dominio scollegherebbe le abilità che li nominano con il vecchio nome; oggi
    non c'è modo di rinominarli dalle schermate.
12. **Un tipo di danno sconosciuto non viene più rifiutato dove non c'è il catalogo.** Prima `Mech` lo controllava da
    sola, contro un elenco fisso. Ora lo controllano i punti che salvano (modifica della scheda, Forgia, evoluzioni,
    wizard del giocatore). Il motore, se incontra un nome che non conosce, lo tratta come un tipo senza resistenze.
13. **Non esiste ancora una schermata per le risorse del catalogo.** Creare una risorsa a tacche, darle una
    rigenerazione negativa, assegnarla a un personaggio: tutto pronto nel programma e provato dai test, ma senza
    rotte né schermate. Arrivano con gli editor del catalogo. Il contatore a tacche è già disegnato dove oggi ci
    sono le barre (scheda, plancia di gioco, scontro).
    - **Fatto**: Mondo → Catalogo → Risorse ([EDITOR_CATALOGO.md](EDITOR_CATALOGO.md)).
14. **Modello 47 della Forgia** (scelta tecnica 142): parte da «30 MP» per una skill. È un esempio da ritoccare, come
    tutti i modelli; il testo dice di scegliere la risorsa.
15. **I test che usavano «Carica» come etichetta** ora usano una risorsa di prova («Furia», creata dentro il test) per
    le cariche, e un nome qualsiasi («Fradicio») dove serviva solo un'etichetta senza meccanica.
16. **Il DB reale non è ancora stato migrato da nessun passo**: al primo avvio applica le revisioni dalla 0001 alla
    0010 in una sola transazione, con la copia datata. Provato su una copia: «Tutto a posto».

## Passo 6c-2 — D42, D47–D54: un solo elenco di status

Riassunto in [PASSO6C2.md](archivio/PASSO6C2.md); scelte di costruzione 146–173 in DECISIONI_TECNICHE; ciò che cambia al tavolo in
SCHEMA §12, punti 37–50. Tre domande sulle regole in DOMANDE_IN_SOSPESO, sezione «Passo 6c-2».

1. **Revisione `0011`.** Aggiunge due colonne a `status_istanza` e scrive nel catalogo tre status, quattro etichette
   interne e le durate suggerite. Nessun valore dei personaggi cambia. Tornando indietro: le due colonne, le
   etichette e le durate si tolgono, i tre status restano nel catalogo, ogni status addosso torna visibile.
2. **Due campi in più rispetto allo schema su ogni status addosso**: `visibile_al_giocatore` (D53) e `scatto_s`
   (scelta tecnica 152). Il secondo non l'hai chiesto: serve perché un veleno perenne scatti allo stesso modo
   comunque si divida il tempo. Sono già in SCHEMA §4.6: dimmi se li approvi.
3. **Le durate suggerite sono una proposta** (D47): la tabella è in PASSO6C2. La migrazione le scrive solo dove la
   durata era vuota. Da allora «senza durata» vuol dire «quella suggerita», non più «perenne»: per un perenne il
   Master sceglie «perenne» nel modulo.
4. **I due status della morte non cambiano i numeri** (scelta 159): −10% e +50% EXP si applicano ancora a mano,
   finché non arrivano i modificatori (passo 8). Nomi, testi e durate sono valori di partenza. Che restino addosso a
   una seconda morte e si rinnovino è una scelta mia: vedi DOMANDE_IN_SOSPESO.
5. **Fuori dagli scontri uno status a turno non ha un autore** (scelta 155). Conseguenza curiosa, uguale a quella di
   uno status rimasto addosso che entra nello scontro successivo: chi ha addosso sia un veleno sia «Furto di vita» si
   cura di una parte del danno del proprio veleno. In uno scontro la cura va a chi ha applicato il veleno.
6. **Il limite di 20.000 scatti per volta** (scelta 154) si incontra solo con uno status perenne a turno e mesi di
   tempo in una chiamata, quando gli HP continuano a cambiare. Il messaggio dice di far passare il tempo in più
   volte. È un numero scritto in `backend/app/tempo.py`.
7. **Ciò che uno status nascosto non può nascondere** (scelta 170):
   - gli effetti sui numeri (gli HP scendono, un colpo fa meno danno);
   - i passi di calcolo di un'azione e della sua anteprima, che dicono «Resistenza 40%», «Marchio +10%» o «Lupo A è
     invulnerabile» senza il nome dello status (nel registro, invece, il giocatore legge «Lupo A non subisce danni»);
   - «Kelvin è silenziato» o «è disarmato», quando prova a fare ciò che lo status gli impedisce.
   Se serve nascondere anche questo, dimmelo: i passi si possono togliere a chi non è il Master.
8. **Il registro della plancia di un PG è uno solo**, letto dal Master e dal giocatore. Per uno status nascosto ci va
   solo la forma senza nome («−5 HP», «altro −15 HP», «Uno scudo assorbe 4 danni»): anche il Master, lì, non legge il
   nome. Lo trova nell'elenco degli status (con l'etichetta «nascosto») e nella risposta di «Il tempo passa».
9. **Non c'è una schermata per dare uno status nascosto a una creatura o a un PNG.** La rotta c'è
   (`POST /api/status/portatori/creatura/{id}`); la schermata è solo sulla plancia dei PG, come dal passo 6b. Nello
   scontro il Master vede gli status nascosti con il bordo tratteggiato e il simbolo ◌.
10. **«Usa abilità» dalla scheda ora tiene conto degli status** (scelta 161). È ciò che D52 chiede, ma cambia più di
    quanto sembra: chi è stordito non usa abilità dalla scheda, lo Scudo del bersaglio assorbe, gli stack si sommano.
    Un bersaglio «a voce» o la creatura di un incontro della Forgia non sono portatori salvati: gli status che
    ricevono si perdono, come prima.
11. **Gli effetti scritti a mano rimasti nei dati** (scelta 164): nei dati reali non ce ne sono (verificato sulla
    copia: l'elenco della migrazione è vuoto). Se in un altro database ce ne fossero, la plancia li mostra sotto
    «Effetti di prima (non agiscono più)» e la migrazione li elenca nel suo registro. La rotta per toglierli resta.
12. **Il database di sviluppo non ha più i tre effetti d'esempio di Kelvin** (Emorragia, Scudo Magico,
    Concentrazione). I test che li usavano ora danno a Kelvin gli status corrispondenti.
13. **Cambi nelle risposte del programma**:
    - `POST /api/characters/{id}/combat/effects` non esiste più (405);
    - `combat.effects` c'è solo se nei dati sono rimasti effetti di prima;
    - ogni status addosso ha in più `visibile` e `flags`; la scheda letta da un giocatore non contiene gli status
      nascosti;
    - `death` ha in più `status` e `persi`; `malus` e `bonus` sono ricavati dai due status (vuoti se non applicati);
    - «Il tempo passa» ha in più `scatti` e `a_terra`;
    - `GET /api/status` ha in più `turno_secondi`; ogni definizione ha la sua `durata_suggerita_s`;
    - la plancia di comando del Master ha `status` al posto di `effects`; i candidati di uno scontro hanno `status`;
    - nello stato di uno scontro uno status nascosto porta `nascosto`, e una riga di registro può portare `per`
      («master» o «giocatori»): chi legge riceve solo le sue.
14. **Il valore di una risorsa per difetto vale anche nei registri degli scontri** (D54): a parità di valore, una riga
    «HP 17.129» di prima ora dice «HP 17.128». Nel confronto sui dati reali sono 152 righe su 3.547.
15. **La finta API del frontend** (`npm run dev:mock`) non ha status addosso: lì il danno non passa da nessuno scudo. *Chiuso da D411: il mock non c'è più.*
16. **D39 per gli status** («il tempo consuma gli effetti, e gli effetti agiscono») è coperto così: le durate scalano
    dal passo 6b, gli effetti per turno agiscono da questo (D48), le ricariche dal 6c-1.
17. **La «Fine turno» della plancia senza un contesto del turno di scontro** (se il Master lo archiviasse) fa scalare
    solo le ricariche, come prima: status e risorse non reagiscono. Oggi il contesto c'è sempre.
18. **Il database reale è alla revisione 0010** (dal 24/11/2026, con la copia datata accanto). Al prossimo avvio del
    programma passa alla 0011, con un'altra copia. Provato su una copia: «Tutto a posto», sia dalla 0010 sia dal
    database com'era prima di ogni revisione.

## Passo 6c-3 — D55, D56, D57: chi tocca gli status, riposo, morire di nuovo

Riassunto in [PASSO6C3.md](archivio/PASSO6C3.md); scelte di costruzione 174–193 in DECISIONI_TECNICHE; ciò che cambia al tavolo in
SCHEMA §12, punti 51–57. Una domanda sulle regole in DOMANDE_IN_SOSPESO, sezione «Passo 6c-3».

1. **Il database reale è stato migrato mentre questo passo era in corso, e non dai comandi di questo passo.** Un
   server del programma è stato avviato sul database reale (porta 8000, la configurazione «backend» di
   `.claude/launch.json`, che non indica un database di prova) il 25/11/2026:
   - alle 00:30 lo ha portato dalla 0010 alla 0011 (copia di prima: `statisfy-backup-2026-11-25-003052-pre-0011.db`);
   - alle 00:42, riavviato, lo ha portato alla 0012 con **una bozza** di questa revisione (copia di prima:
     `statisfy-backup-2026-11-25-004223-pre-0012.db`).
   La bozza differisce dalla revisione finale in un punto solo: aveva riscritto il testo di «Debolezza post-mortem»
   in «−10% a tutte le statistiche per ogni stack.». Il resto è uguale (contesto «Riposo» con quattro regole, tre
   colonne nuove, malus senza limite di stack). Nessuno status addosso nel database reale.
   **Deciso (25/11/2026)**: ripristinato. Il server è stato avviato dall'autore, che non aveva creato dati dopo le
   00:42; `statisfy.db` è tornato alla copia di prima della 0012 (revisione 0011) e il database con la bozza è messo da
   parte come `statisfy-2026-11-25-bozza-0012.db`. Al prossimo avvio si applica la 0012 finale. Finché la migrazione è
   in corso, ogni revisione nuova scritta su disco migra il database reale al primo avvio del server.
2. **Revisione `0012`.** Aggiunge tre colonne a `status_istanza` (l'origine), crea il contesto «Riposo» con una regola
   di rigenerazione per risorsa, toglie il limite di uno stack al malus della morte. Nessun valore dei personaggi
   cambia. Tornando indietro: vedi la scelta 193.
3. **Tre campi in più su ogni status addosso rispetto allo schema** (scelte 174–177): `veicolo`, `origine_abilita`,
   `usata_da_pg_id`. Sono già in SCHEMA §4.6: dimmi se li approvi. In particolare:
   - il nome dell'abilità è un testo, contro la regola «riferimenti per id». È provvisorio: l'abilità diventa una voce
     al passo 7, e lì questo campo va convertito e tolto. L'alternativa era non scrivere quale abilità fino al passo 7;
   - «chi l'ha usata» è solo un PG. Un PNG o una creatura che usa un'abilità lascia il campo vuoto.
4. **Ciò che un giocatore fa ancora agli status senza usare un'abilità** (scelta 179). Non sono le tre operazioni a
   mano, ma li cambiano:
   - il danno che si segna da solo consuma il suo Scudo;
   - la «Fine turno» della sua plancia fa passare 6 secondi: uno status scade, un veleno scatta;
   - segnare la propria morte toglie gli status e applica i due della morte.
   Se una di queste deve essere solo del Master, dimmelo.
5. **Il tiro lo può dire il giocatore**, come prima: i dadi sono sul tavolo. Per un'abilità con un'intensità «da 5 a
   8» può quindi dichiarare 8. Non può uscire dall'intervallo scritto nella meccanica.
6. **«Usa abilità» dalla scheda non controlla il turno né le azioni rimaste** (fuori da uno scontro non ci sono
   turni). Costi, ricariche e status che impediscono di agire valgono. Non è nuovo.
7. **I valori di partenza del riposo sono miei** (scelte 182–183): 8 ore proposte, un ottavo del massimo ogni ora per
   ogni risorsa. Li ho scelti perché il riposo di 8 ore dia ciò che dava prima. Si cambiano nei dati: non c'è ancora
   una schermata per le regole di rigenerazione.
8. **Una risorsa creata dopo questa revisione non si rigenera nel riposo** finché non le dai una regola per quel
   contesto. Prima il riposo riempiva qualsiasi risorsa posseduta.
9. **Un riposo breve non è più un «tutto pieno».** Dieci minuti di riposo danno un quarantottesimo delle risorse. Chi
   usava «Riposo del gruppo» dopo ogni scontro per azzerare tutto ora deve scegliere 8 ore, o usare «Al massimo» PG
   per PG.
10. **Riposo con un veleno perenne addosso.** Il veleno agisce a ogni turno del riposo: in 8 ore sono 4.800 scatti, e
    il PG può arrivare a zero HP riposando (il messaggio lo dice: «HP a zero»). Oltre 20.000 scatti per PG, cioè
    più di 33 ore con uno status a turno perenne, il riposo risponde di farlo in più volte e non cambia nulla per
    nessuno (scelta 154).
11. **Chi è morto e non è rinato riposa come gli altri**: gli HP si rigenerano. Era così anche prima.
12. **Il malus della morte non ha un tetto** (scelta 189): dieci morti nell'ora sarebbero −100%. Oggi non cambia i
    numeri; quando arrivano i modificatori (passo 8) conviene dargli un massimo di stack dall'editor.
    - L'editor c'è: Mondo → Catalogo → Status, «Debolezza post-mortem», campo «Stack massimi».
13. **Una sola durata per tutti gli stack del malus** (scelta 190): l'ora riparte dall'ultima morte. L'alternativa,
    ogni morte con la sua ora, vuole un'istanza per morte invece degli stack: dimmi se la preferisci.
14. **Cambi nelle risposte del programma**:
    - `POST /api/forge/party/rest`: accetta `secondi` al posto di `clear_effects` (che ora è rifiutato, 422);
      risponde anche `secondi`, `contesto` e `personaggi` (come «Il tempo passa», più `tolti`); 409 se non c'è un
      contesto del riposo;
    - `GET /api/tempo/contesti`: ogni contesto ha `riposo`; in più `riposo: {contesto_id, nome, secondi}`;
    - ogni status addosso ha `veicolo`, `origine_abilita`, `usata_da_pg_id`, `usata_da`;
    - nello stato di uno scontro uno status nato da un'abilità porta `abilita` (e, se letto dalle tabelle, `veicolo`
      e `usata_da_pg`);
    - `death.status[]` ha `stack`; `death.malus` dice «(×2)» quando gli stack sono più di uno;
    - l'editor delle meccaniche non riceve più `stack_max: 1` per «Debolezza post-mortem».
15. **La schermata del riposo** è una riga sola sulla plancia del Master: quanto, unità, «Riposa». Le regole del
    riposo si leggono passando sopra al pulsante. Non sceglie i PG: riposa tutto il gruppo, come prima.

## Passo 7a — Il catalogo delle abilità

Riassunto in [PASSO7A.md](archivio/PASSO7A.md); scelte di costruzione 194–212 in DECISIONI_TECNICHE; ciò che cambia al tavolo in
SCHEMA §12, punti 58–62. Una domanda sulle regole in DOMANDE_IN_SOSPESO, sezione «Passo 7a».

1. **Questo passo è stato scritto in una copia di lavoro separata**, non nella cartella da cui avvii il programma: la
   revisione `0013` non è ancora sul disco del programma che usi e il database reale non è stato toccato (è alla
   0011, com'era). Quando il ramo viene unito, al primo avvio il server porta il database alla `0013`, con la solita
   copia datata.
2. **Revisione `0013`.** Crea `abilita`, `incantesimo_sfera` e `categoria_skill`, aggiunge a `voce` il tipo
   `categoria_skill` e un vincolo, scrive dieci categorie e dieci conoscenze di sfera. Nessun valore dei personaggi
   cambia. Tornando indietro: vedi la scelta 212.
3. **Due campi e una tabella in più rispetto allo schema** (scelte 195 e 196), già riportati in SCHEMA §3.4: dimmi se
   li approvi.
   - Il tipo dell'abilità ripetuto accanto all'abilità. Lo schema chiedeva un controllo del database «il dio è
     obbligatorio per i miracoli e vietato agli altri», ma il tipo sta in un'altra tabella e un controllo non può
     guardarla. Ripetere il tipo, con il database che garantisce che sia uguale a quello della voce, rende possibile
     quel controllo e altri tre. L'alternativa era farli verificare solo al programma.
   - La categoria della skill e la tabella delle categorie (D60).
4. **L'elenco di partenza delle categorie** (scelta 197) è una proposta: dieci voci da 29 categorie libere. Guardalo
   in Mondo → Abilità. In particolare «Primaria» (8 skill di Corax, quasi tutte di combattimento) e «Arcana» (3 di
   Eric) non le ho accorpate a nulla perché non erano doppioni evidenti.
5. **Le conoscenze delle sfere si chiamano come la sfera** («Vis», «Aqua»), non come le scrivevano le schede
   («Acqua»). «Gravità» è un altro nome di Spatium (D36). Si rinominano dall'editor; gli altri nomi delle altre sfere
   («Acqua» per Aqua) non li ho aggiunti: sono dati delle schede di oggi, che non si convertono (D59).
6. **«Assegna a un PG» scrive ancora la copia sulla scheda** (scelta 207). Le abilità date ai PG fra questo passo e
   il 7c sono quindi abilità «di oggi»: dal 7c non si useranno più, e andranno assegnate di nuovo dal catalogo. Se
   preferisci che la Forgia smetta subito di assegnare, è un cambio piccolo.
7. **Un nome doppio ora ferma il wizard di incantesimi e miracoli** (scelta 205). È la regola di D34, ma prima era
   un avviso: è l'unica cosa che al tavolo si nota di questo passo, oltre alla scheda nuova.
8. **Dentro la meccanica non tutto è ancora un riferimento** (scelta 201). Tipi di danno e status sì. Restano scritti
   come prima il codice della risorsa del costo, le etichette e le abilità citate per nome. Le abilità citate hanno
   bisogno dell'istanza del personaggio (7b) e dell'uso (7c): le ho lasciate a quel passo.
9. **Le etichette di un incantesimo non sono ancora derivate dalle sue sfere.** D3 dice che si derivano e non si
   scrivono a mano. Il catalogo ha già le sfere come righe proprie e ne deriva i tipi di danno; le etichette dentro la
   meccanica sono ancora quelle scritte dal wizard («Vis»). Si sistemano al 7c, dove vengono lette.
10. **Il motore con i riferimenti agli status** (scelta 202): funziona, ma tre testi del registro scriverebbero il
    riferimento al posto del nome (lo status rimosso, quello consumato, «servono N stack di…»). Oggi nessuna abilità
    usata li contiene, perché quelle delle schede hanno i nomi. Da sistemare al 7c.
11. **Una richiesta di incantesimo approvata con un nome già nel catalogo** usa la definizione che c'è (scelta 206),
    anche se la bozza del giocatore ha una meccanica diversa: sulla scheda arriva la copia della bozza, nel catalogo
    resta la definizione di prima. Fino al 7b le due cose sono indipendenti.
12. **Una sfera creata in futuro deve ricevere la sua conoscenza.** La funzione c'è (`abilita.assicura_conoscenze`),
    ma oggi nessuna schermata crea sfere: va richiamata dall'editor delle sfere quando ci sarà.
    - **Fatto**: creare una sfera da Mondo → Catalogo → Magia le dà la sua conoscenza (lo prova un test).
13. **La modalità di prova del frontend** (senza server) mostra il catalogo vuoto e non salva.
14. **I test del server vogliono il frontend compilato.** Un test (`test_api.py`, effetti vecchi) si aspetta 405 e
    riceve 404 se `frontend/dist` non c'è, come nella copia di lavoro: lì i test sono stati fatti girare indicando la
    cartella `dist` del programma con `STATISFY_FRONTEND_DIST`. Non dipende da questo passo.

## Passo 7b — Le abilità dei personaggi

Riassunto in [PASSO7B.md](archivio/PASSO7B.md); scelte di costruzione 213–233 in DECISIONI_TECNICHE; ciò che cambia al tavolo in
SCHEMA §12, punti 63–73. Due domande sulle regole in DOMANDE_IN_SOSPESO, sezione «Passo 7b».

1. **Questo passo è stato scritto in una copia di lavoro separata**, non nella cartella da cui avvii il programma: la
   revisione `0014` non è sul disco del programma che usi e il database reale non è stato toccato (è alla 0011,
   com'era). Quando il ramo viene unito, al primo avvio il server porta il database alla `0014`, con la solita copia
   datata.
2. **Revisione `0014`.** Crea `pg_abilita` e `particolarita`, vuote. Nessun dato trasformato, nessun valore dei
   personaggi cambia. Tornando indietro: vedi la scelta 233.
3. **Da questo passo ciò che assegni dalla Forgia non si usa in scontro fino al passo 7c.** È la conseguenza più
   visibile al tavolo (SCHEMA §12, punto 69). L'abilità finisce nel catalogo e il personaggio la conosce, ma scontri e
   «Usa abilità» leggono ancora le abilità vecchie. Se prima del 7c serve un'abilità usabile, per ora si può solo
   scriverla fra le vecchie con le API: dalla scheda non si modificano più (punto 6).
4. **Tre differenze rispetto allo schema**, già riportate in SCHEMA §4.3 e §4.4: dimmi se le approvi.
   - Due vincoli in più sulle istanze, perché sia il database a garantire che un ramo e la sua skill madre siano
     dello stesso personaggio (scelta 214).
   - «Concessa da» è obbligatorio, e chi ha concesso una particolarità non si elimina (scelta 230).
   - La meccanica di una particolarità è obbligatoria: senza, non aggiunge nulla.
5. **Che la definizione di un ramo derivi da quella della madre non lo garantisce il database**, ma il programma
   (scelta 214). Per farlo fare al database bisognerebbe ripetere sull'istanza la skill da cui deriva la definizione,
   come ho fatto per il tipo al passo 7a (scelta 195). Non l'ho fatto: il catalogo ora rifiuta di cambiare «deriva da»
   a una skill che qualcuno conosce (scelta 215), e l'istanza nasce in un punto solo. Se preferisci anche il vincolo
   del database, è una revisione piccola.
6. **Le abilità vecchie dalla scheda non si modificano più** (scelta 229): le quattro sezioni non hanno il pulsante
   «Modifica». Il server le accetta ancora. Fino al 7c sono le sole che si usano: se vuoi poterle ritoccare dalla
   scheda fino ad allora, rimettere il pulsante è una riga.
7. **Un PG appena creato nasce ancora con l'abilità di classe scritta sulla scheda**, alla vecchia maniera. Le classi
   diventano voci del catalogo al passo 11: fino ad allora l'abilità di classe non ha una definizione a cui puntare.
   Con il 7c quella copia non si userà più: va deciso lì (o dare l'abilità dal catalogo alla creazione).
8. **«Definisci evoluzione» lavora ancora sulle abilità vecchie**: scrive la passiva sulla scheda. Lo sostituiscono le
   richieste del passo 7d, che useranno le funzioni di questo passo.
9. **La Forgia controlla ancora le sfere sulle skill vecchie.** «Non possiede Vis Grado I» si calcola sulle skill
   scritte sulla scheda, non su quelle del catalogo. Sono i quattro punti di SCHEMA §7, previsti per il 7c.
10. **Aprire un ramo a mano non richiede il grado X** (scelta 217): è nelle domande. Lo stesso per la
    specializzazione che riporta al grado I (scelta 218).
11. **Non c'è un limite al numero di varianti** di un incantesimo o di un miracolo, né per ciclo né in tutto. Lo
    schema non ne indica uno.
12. **Le specializzazioni non agiscono ancora.** Si salvano e si leggono; sui numeri agiranno con i modificatori
    (passo 8). Anche le varianti: fanno parte dell'abilità effettiva, che il motore userà dal 7c.
13. **I PNG scritti a mano non hanno una schermata per le abilità.** Il riquadro è in Mondo → PNG → Archivio, che
    mostra solo i PNG nati dai preset. Per gli altri esistono le rotte, non la schermata.
14. **L'editor di una particolarità scrive solo effetti ed etichette** (scelta 231).
15. **Due Master che modificano insieme la stessa istanza**: vince l'ultimo. Le istanze non hanno il numero di
    versione che hanno le schede; con un solo Master non serve.
16. **Durante la prova nel browser** il server di sviluppo del frontend ha riscritto la sua cartella di lavoro dentro
    `frontend/node_modules/.vite` della cartella del programma (la copia di lavoro usa quei moduli). È una cache che
    si rigenera da sola; nessun altro file di quella cartella è stato toccato.
17. **Provato nel browser**: dare un'abilità, aprire un ramo, assegnare una specializzazione, la plancia, le sezioni
    vecchie, lo schermo stretto. **Non provato nel browser**, coperto dai test del server: varianti, correggere grado
    e percentuale, togliere, il riquadro dei PNG, l'assegnazione dalla Forgia.

## Passo 7c — L'uso delle abilità

Riassunto in [PASSO7C.md](archivio/PASSO7C.md); scelte di costruzione 234–272 in DECISIONI_TECNICHE; ciò che cambia al tavolo in
SCHEMA §12, punti 74–89. Quattro domande sulle regole in DOMANDE_IN_SOSPESO, sezione «Passo 7c».

1. **Questo passo è stato scritto in una copia di lavoro separata**: la revisione `0015` non è sul disco del programma
   che usi e il database reale non è stato toccato (è alla 0011). Quando il ramo viene unito, al primo avvio il
   server porta il database alla `0015`, con la solita copia datata.
2. **Dopo questo passo i cinque PG in scontro hanno solo l'attacco base**, finché non dai loro abilità dal catalogo.
   È D59, ma è la cosa che si nota di più: le 139 abilità delle schede non si usano più.
3. **Revisione `0015`.** Crea `uso_abilita`, `uso_nodo`, `roll_nodo`. Su `status_istanza` toglie `origine_abilita` e
   aggiunge `origine_pg_abilita_id`. Su `abilita` aggiunge `livello_lancio` ed `efficacia`. Riscrive con i riferimenti
   le meccaniche già nel catalogo. Nei dati reali non c'è nulla da riscrivere e nessuno status aveva un'origine.
4. **Campi in più rispetto allo schema**, già riportati in SCHEMA §3.4, §4.6 e §4.7: dimmi se li approvi.
   - `abilita.livello_lancio` e `abilita.efficacia` (scelte 250 e 251). Senza il primo non c'è nulla con cui
     confrontare il grado al lancio; senza il secondo un incantesimo della Forgia cambierebbe potenza.
   - Cinque colonne su `uso_abilita` (scelta 254) e due su `roll_nodo` (scelta 260).
5. **Con quale grado agisce un incantesimo** (scelta 249) e **da quale nodo si parte** (scelta 246): sono nelle domande.
6. **L'overcast non cambia nessun numero** (scelta 252). Oggi è un'informazione: registro, storico, «+2 al backlash»
   scritto. Se vuoi che alzi davvero il rischio di contraccolpo, va deciso quanto.
7. **Il contraccolpo resta com'era**: la percentuale è nella meccanica, e quando scatta decide il Master.
8. **I miracoli sulle schede non si usano più**, come ogni abilità vecchia. Quelli del catalogo usano la potenza
   `a + b × Fede` del passo 7d.
9. **Un talento o un titolo con una meccanica che si lancia non entra più nello scontro** (scelta 235). Nei dati reali
   nessuno ne ha.
10. **L'abilità di classe di un PG appena creato** è ancora scritta sulla scheda alla vecchia maniera: non si usa.
    Resta il punto 7 di «Passo 7b».
11. **Uno scontro aperto prima dell'aggiornamento** prosegue: alla prima azione le abilità si rileggono dal catalogo.
    Ricariche e mantenuti delle abilità vecchie restano nello stato senza effetto. Nel database reale non ci sono
    scontri aperti.
12. **I tiri fatti prima** con una skill allegata si leggono com'erano: il nome era scritto nel tiro.
13. **«Ripeti ultimo» sui tiri** salta le skill di prima e lo dice.
14. **L'opzione «forza»** resta nelle rotte della Forgia e delle richieste di incantesimo (scelta 270). Per gli
    incantesimi non fa più nulla.
15. **Un'evocazione con un nome nuovo crea una voce nel bestiario**, come abbozzo, quando salvi l'abilità (scelta 243).
    Scrivendo «Spirito» e poi «Spirito del Fuoco» nascono due specie: si accorpano da Mondo → Catalogo → Bestiario.
16. **Uno status che modifica una statistica del catalogo** si salva con il riferimento (`statistica_id`), ma non
    cambia ancora nessun numero: lo faranno i modificatori del passo 8. Era già così con il codice scritto a mano.
17. **I PNG non entrano negli scontri** (scelta 271). Le loro abilità si preparano per il motore come quelle di un PG,
    ma un PNG combattente non esiste ancora. Il Master ne registra l'uso a mano; la schermata non c'è, c'è la rotta.
18. **Il giocatore non vede lo storico d'uso** delle sue abilità: lo vede il Master.
19. **Il simulatore indica le abilità con la loro chiave.** Le sezioni «Abilità» vuote danno un simulatore con il solo
    attacco base.
20. **La modalità di prova del frontend** (senza server) non ha abilità del catalogo: «Usa abilità» è vuoto.
21. **Il confronto prima/dopo** ha usato 30 abilità di prova date dal catalogo a Kelvin ed Eric su una copia. Due delle
    32 di prima non si possono più scrivere: usano «Carica», che non è uno status del catalogo (D43).
22. **Durante le prove** il controllo dei tipi del frontend ha scritto il suo file di lavoro in
    `frontend/node_modules/.tmp` della cartella del programma (la copia di lavoro usa quei moduli). Il server di
    sviluppo no: la sua cache è andata in una cartella temporanea.
23. **Provato nel browser**: dare un'abilità, la scelta del nodo e l'overcast in «Usa abilità», due nodi combinati in
    uno scontro, lo storico e l'overcast tolto dal Master, lo schermo stretto. **Non provato nel browser**, coperto
    dai test: gli allegati ai tiri, la Forgia senza blocchi, i campi nuovi dell'editor, la finestra di reazione.

## Editor del catalogo

Riassunto in [EDITOR_CATALOGO.md](EDITOR_CATALOGO.md); scelte di costruzione 300–320 in DECISIONI_TECNICHE; ciò che cambia al tavolo in SCHEMA §12, punti
300–308. Una domanda sulle regole in DOMANDE_IN_SOSPESO, sezione «Editor del catalogo».

1. **È stato scritto in una copia di lavoro separata**, sul ramo `migrazione/entita` com'era al passo 7a, mentre il
   passo 7b procedeva in un'altra. Non tocca le abilità dei personaggi. I numeri delle scelte tecniche (300–320) e dei
   punti di SCHEMA §12 (300–308) restano con questi numeri (vedi «Scelte tecniche», numerazione a blocchi).
2. **Nessuna revisione nuova.** Le tabelle c'erano tutte. Non ho trovato nulla che chiedesse una colonna in più, con
   una eccezione che ho lasciato com'è: scegliere a mano lo «status di base» di un flag (punto 7 del passo 6a).
3. **Uno status che non è nel catalogo ora è rifiutato dagli editor** (scelta 300). Corregge le scelte 87 e 200, che
   lo lasciavano passare come etichetta. È ciò che D4 chiede («negli altri editor solo scelta, niente testo libero»).
   - Dove vale: Mondo → Abilità, i wizard della Forgia (skill, incantesimo, miracolo), le richieste di incantesimo
     dei giocatori, anche quando le approvi.
   - Dove non vale: le abilità già scritte sulle schede e le loro modifiche dalla scheda. Lì un'etichetta funziona
     come prima. Passa tutto al catalogo con i passi 7b e 7c.
   - Nei dati reali nessuna meccanica ha uno status fuori catalogo: non si ferma nulla.
4. **Cambiare il codice di una statistica emergente è permesso, ma lascia indietro ciò che lo scrive.** Le formule
   delle risorse la indicano per id e la seguono. Requisiti degli oggetti, bonus dei titoli e meccaniche già salvati
   scrivono ancora il codice: dopo il cambio vanno corretti a mano. La scheda lo dice nel suggerimento del campo.
   Se preferisci, il codice si può bloccare come per risorse e sfere: è una riga.
5. **Il codice di una risorsa e di una sfera, e la chiave di un dio, non si cambiano** (scelta 304). Sono ciò che i
   dati salvati scrivono. Il nome sì, sempre.
6. **Fede e Fortuna: una statistica sola per flag** (scelta 302). L'editor rifiuta di metterlo a una seconda finché
   la prima lo tiene. Una statistica nata da una scheda con il codice «FED» mentre un'altra ha già la Fede riceve
   comunque il flag (regola di nascita, scelta 305): in quel caso, raro, l'editor mostra le due e ne correggi una.
7. **Le quattro statistiche di sistema non ricevono Fede né Fortuna** (scelta 303). Le formule le cercano fra le
   emergenti. Se un giorno vuoi che la Fortuna sia la Destrezza, è una regola da decidere.
8. **Archiviare il contesto del riposo ferma il «Riposo del gruppo»** finché non ne scegli un altro (il programma lo
   dice: 409). Vale lo stesso per il contesto del turno: senza, a fine turno nulla si rigenera. Era già così per come
   sono scritti i due punti che li cercano; ora c'è un pulsante che lo rende possibile.
9. **Assegnare una risorsa dall'editor vale solo per i PG.** Il programma sa darla anche a un PNG, ma i PNG non hanno
   ancora statistiche né una scheda dove vederla.
10. **Togliere «mostra sulla scheda» a una rigenerazione** le toglie la chiave: il bonus di un oggetto che la
    indicava non vale più. Rimettendola nasce una chiave nuova. La scheda lo dice nel suggerimento.
11. **Il colore di una risorsa** è uno dei colori del tema oppure un colore scelto a mano: quello scelto a mano non
    cambia fra tema chiaro e scuro.
12. **Rinominare un dio**: il miracolo del catalogo lo segue (lo indica per id). Il favore scritto nella reputazione
    di una scheda e i miracoli scritti sulle schede tengono ancora il nome: la Forgia li ritrova dal nome di prima
    (scelta 310), ma il confronto «favore verso il dio del miracolo» nello scontro confronta i due nomi fra loro e
    con un nome cambiato a metà non corrisponde. Si chiude al passo 7c.
13. **Togliere «è un tipo di danno» a uno status** è rifiutato se un altro status ne infligge il danno. Non controlla
    le meccaniche delle abilità che lo usano come tipo: lì il tipo resterebbe scritto e si mostrerebbe come
    riferimento. Conviene archiviare lo status invece di togliergli il tipo.
14. **La categoria di uno status è un elenco chiuso**, oggi solo «forma» (scelta 312): è il motore a decidere cosa fa
    una categoria. Prima il programma accettava un testo qualsiasi, che non faceva nulla.
15. **Il bestiario non entra ancora negli incontri.** La riga di un incontro resta un nome scritto, che trova o crea
    la specie (D6). Livello e rarità della specie non si propongono: domanda in DOMANDE_IN_SOSPESO.
16. **Una specie archiviata si riusa se riscrivi il suo nome in un incontro**: l'esemplare la indica, e la specie
    resta archiviata. Non nasce un doppione.
17. **La rarità di una creatura è il nome di oggi** («Non Comune»), non la chiave stabile di D18, che non è ancora
    stata introdotta: quando lo sarà, questa colonna si converte con le altre.
18. **Gli editor sono una scheda sola, «Catalogo», con cinque sezioni** (scelta 301), invece di cinque schede in più
    accanto ad «Abilità»: Mondo ne avrebbe avute undici. Se preferisci anche «Abilità» lì dentro, è uno spostamento.
19. **La modalità di prova del frontend** (senza server) mostra le cinque sezioni vuote e non salva.
20. **Il pannello del browser non ha risposto bene durante la prova**: alcune schermate le ho controllate dal
    contenuto della pagina invece che in immagine. L'elenco è in [EDITOR_CATALOGO.md](EDITOR_CATALOGO.md).

## Passo 7d — Richieste sulle abilità e potenza dei miracoli

Riassunto in [PASSO7D.md](archivio/PASSO7D.md). Le scelte sono le righe 400–426 di «Scelte tecniche».

1. **Un miracolo del catalogo non si usa ancora in scontro**: lo fa il passo 7c. Il calcolo della potenza è provato
   nel motore, ma va collegato con una riga quando il 7c entra (vedi «Da collegare» in PASSO7D.md). Lo stesso per la
   richiesta di specializzazione quando il grado sale con l'uso.
2. **Il Master può ancora aprire un ramo a mano** fuori dalla chiusura di un ciclo, con l'avviso (scelta 406). Se
   vuoi che anche a mano sia vietato, è una riga.
3. **Un intervallo o dei dadi, in un modello convertito, diventano la media**: il miracolo non oscilla più. La base
   `potenza` è una percentuale e non ha un minimo e un massimo.
4. **Il modello «incantesimo» convertito vale 22,5** e non cresce con il grado. Vedi la domanda del passo 7d.
5. **Un miracolo non può più usare «15–30 × efficacia» né il moltiplicatore magico**: l'editor non li propone e il
   server li rifiuta. Chi ne aveva scritto uno così dovrebbe riscriverlo; nei dati reali non ce ne sono.
6. **Il favore non fa più nulla da solo.** La reputazione verso un dio resta sulla scheda, ma nessun calcolo la
   legge. Per farlo contare serve uno status con «potenza dei miracoli», che non è fra quelli di partenza.
7. **«Fuori dominio» nel wizard è solo un'etichetta**: non alza più il favore richiesto, che non esiste.
8. **Voti, tabù e «contro la volontà del dio» restano testi** nella libreria della Forgia: nessun effetto.
9. **La specializzazione di un miracolo non può usare la potenza** (scelta 414). Agirà con i modificatori (passo 8).
10. **Chi ha proposto una skill nuova ne risulta il creatore nel catalogo**, anche se il Master l'ha riscritta
    accettando con modifiche.
11. **Un miracolo richiesto non si modifica dopo l'invio**: il giocatore lo ritira e lo rimanda (scelta 413).
12. **La richiesta di specializzazione resta aperta se il Master abbassa il grado sotto X**: accettarla dà l'errore
    «il ciclo si chiude al grado X». Va rifiutata a mano.
13. **Il punto 12 dell'editor del catalogo si chiude qui**: il confronto «favore verso il dio del miracolo» nello
    scontro non esiste più.
14. **La schermata delle decisioni per la combinazione di status è quella generica**: mostra il contenuto con gli id
    e, se le alternative sono più d'una, si sceglie scrivendo i due id. Funziona ma non è comoda.
15. **La scala del favore resta fra i dati della Forgia** (`favor`), ma il wizard non la usa più.
16. **Nella prova del browser il pannello non dava immagini**: ho letto testi ed elementi. L'elenco di ciò che non ho
    provato è in PASSO7D.md.

## Correzioni dopo l'audit dei passi 7a–7d

Riassunto in [AUDIT_7.md](archivio/AUDIT_7.md). Le scelte sono le righe 500–516 di «Scelte tecniche». I numeri restano questi (numerazione a blocchi, vedi «Scelte tecniche»).

**Revisione `0016`.** È stata scritta in una copia di lavoro separata: non è sul disco del programma finché il ramo non viene unito. Al primo avvio dopo l'unione il server porta il database alla `0016`, con la solita copia datata. Il passo 8 (modificatori) parte da qui: la sua revisione è la `0017`. Sui dati reali la `0016` aggiunge la colonna e i vincoli e non cambia nessun valore.

1. **Non l'ho aperto nel browser.** Le modifiche all'interfaccia sono piccole (campo «Codice» bloccato, il flag della schermata delle decisioni) e passano il controllo dei tipi e i test. Vale la pena guardare: Forgia → libreria, Plancia → libreria, Mondo → Catalogo → Statistiche, una richiesta di variante nelle decisioni.
2. **La parte facoltativa B non è fatta** (scelta 514): l'editor delle meccaniche manda ancora il nome dello status.
3. **Il codice di una statistica emergente non si cambia più** (scelta 505). Se ti serviva cambiarlo, dimmelo: l'alternativa è aspettare che oggetti, titoli e razze diventino entità.
4. **Il riepilogo di un miracolo nato da una richiesta è cambiato**: ora porta anche la natura e le azioni, come quelli della Forgia.

Ciò che scrive ancora un nome o un codice dove esiste un id, e perché l'ho lasciato:

5. **`forge_entries.name` e `data.name` di una voce con definizione**: il nome al momento del salvataggio. La colonna è obbligatoria. Quando la voce si mostra vale il nome del catalogo.
6. **`data.assignedTo`**: il PG scelto nel wizard, doppione di `assigned_to`. Non letto dal programma dopo il salvataggio.
7. **Id di PG dentro il JSON, senza foreign key**: `party` ed `expByPc` di un incontro, `assignments[].char_id`. Sono id, non nomi. Per dare loro un vincolo servirebbero tabelle.
8. **La voce di un PNG** tiene una copia della scheda del PNG com'era alla creazione (`data.npc`, con il suo id). È del passo dei PNG.
9. **Classi, razze, titoli, oggetti** non sono ancora entità. Nelle loro voci restano per nome: la skill iniziale di una classe scelta dalla libreria (`abLib`) e la classe di provenienza, i titoli precedente, successivo e incompatibili, le razze nelle relazioni. Per codice: le statistiche (`mods`, `bonus`, `req`, `keyStats`) e la risorsa di una skill (`res`). I codici non cambiano più.
10. **Le richieste di incantesimo** (`tickets.meta`): la bozza del giocatore (con chiavi e codici, stabili) e il riepilogo mostrato sono la fotografia della proposta. Non sono riferimenti letti dal programma, tranne la bozza quando il Master approva.
11. **Le abilità scritte sulle schede prima del catalogo** (`skills`, `active_skills`) tengono `god` e `spheres` per nome. D59: non si convertono.
12. **`scontri.encounter_id`** indica una voce della libreria senza foreign key. Non era fra le cose trovate; aggiungerla vuol dire ricostruire `scontri`.
13. **`status_istanze.py` legge la tabella `status` direttamente**, mentre `status.py` si dice il solo modulo che la legge. È l'area del passo 8 e non l'ho toccata. Lo stesso per `status.crea`, che accetta ancora il nome di un tipo di danno (scelta 510).
14. **Le rotte della Forgia leggono `campaigns`, `characters` e `npcs` direttamente.** Era così e non era fra le cose trovate.

## Passo 8 — I modificatori

Riassunto in [PASSO8.md](archivio/PASSO8.md).

1. **Il valore di una riga può essere vuoto** (scelta 604): SCHEMA §3.8 dice solo `valore REAL`. Serviva per non perdere il favore «al 20%» deciso quando si applica lo status. Dimmi se lo approvi.
2. **«Tutte le statistiche» sono undici righe**, una per statistica (scelta 606). Una statistica nuova viene coperta da sola; una che modifichi a mano in modo diverso dalle altre no.
   - Nell'editor c'è il pulsante «A tutte le statistiche».
3. **Il malus della morte non ha ancora un tetto** (punto 12 del passo 6c-3): dieci morti nell'ora sono −100% e le statistiche vanno a zero. Ora conta. Il campo «Stack massimi» dello status è il modo per metterlo.
4. **La fonte non si sceglie nell'editor** (scelta 601). D17 dice che è un dato del modificatore: lo è, ma lo scrive il programma dal tipo di chi concede.
5. **Parametri delle formule**: ne hanno uno solo cinque derivate (scelta 610). Se vuoi poter cambiare altro (la base del Carico, il divisore del critico) va dichiarato nel programma.
6. **Il Bonus EXP non viene applicato da nessun calcolo.** Lo «Slancio di rinascita» lo alza di 50, ma l'EXP la assegni tu.
7. **A scontro aperto la scheda si rilegge a ogni azione** (scelta 615). Prima i numeri di un PG erano quelli dell'ingresso nello scontro.
   - Vale anche per un oggetto cambiato o una statistica corretta dal Master a scontro aperto.
   - Il danno dell'arma resta quello dell'ingresso.
8. **Uno status che cambia una statistica (non una derivata) a scontro aperto vale dall'azione successiva**, non dentro la stessa azione.
9. **Il simulatore non carica gli status**, come prima; però le statistiche che legge dalla scheda li contano. Un PG con il malus della morte nel simulatore è indebolito.
10. **L'anteprima della creazione e del level up non conta gli status** (scelta 627).
11. **La scheda di combattimento di un PNG** (sezione PNG) conta gli status che il PNG ha addosso nei massimi delle risorse, non nelle altre righe: quelle sono calcolate dal generatore.
12. **Gli oggetti che danno Fede non entrano nella potenza**: era già così. Entreranno quando gli oggetti saranno entità.
13. **`status.mech` resta una colonna vuota** (scelta 621). Proposta: toglierla con le contrazioni finali.
14. **Le immunità non sono state fatte** (punto 9 del passo 6c-1): non sono uno dei quattro bersagli di un modificatore. *Fatto nel pacchetto A del motore (scelta 3303): l'immunità a uno status è un comportamento di un'abilità passiva.*
15. **Nello stato salvato di uno scontro c'è un campo in più**, `calcolo`, solo per i PG che hanno bonus su una statistica di combattimento. Chi guarda lo scontro non lo riceve.
16. **Durante il lavoro `tsc -b` ha riscritto due file di cache** nella cartella principale (`frontend/node_modules/.tmp/*.tsbuildinfo`), passando dal collegamento a `node_modules`. Non sono file del progetto. Dopo l'avviso ho usato una cartella a parte.
17. **Nella prova del browser il pannello non era a schermo**: ho letto testi ed elementi. L'elenco di ciò che non ho provato è in PASSO8.md.

## Passo 9 — Titoli e concessioni

Riassunto in [PASSO9.md](archivio/PASSO9.md).

1. **Sui dati reali i titoli di oggi smettono di contare** (scelte 711–712, D21 con D59). Eric, Corax, Kelvin e Connor perdono il valore della colonna «Titoli»: la STR di Eric scende di 213, e con le statistiche scendono massimi, derivate, rigenerazione, statistiche di combattimento. Finché non ricrei i titoli nel catalogo e non li dai, i numeri sono più bassi. Ho provato che è l'unica differenza: ricreando i 39 titoli delle schede nel catalogo, con gli stessi bonus, il confronto torna identico in ogni numero.
2. **Un'abilità concessa ha un'istanza** (scelta 703), mentre SCHEMA §3.7b dice «calcolato in lettura». È ciò che serve per usarla; il prezzo è che togliendo il titolo se ne va anche il suo storico d'uso.
3. **Una passiva del catalogo cambia i numeri di chiunque la conosca** (scelta 709), non solo di chi la riceve da un titolo. Oggi nessuna passiva dei dati reali ha modificatori.
4. **«Re dei Giochi» ha rarità vuota** e l'attiva non ha costo né ricarica: due valori da decidere tu (vedi DOMANDE_IN_SOSPESO, «Passo 9»).
5. **L'avviso alla scadenza** è un tipo di richiesta nuovo (`avviso`), non una richiesta di decisione: non ha nulla da eseguire. Arriva solo quando lo status scade, non quando viene tolto o dissolto.
6. **Il motore scrive nello stato di uno scontro gli status scaduti a fine turno** (`scaduti`); la rotta li legge e li toglie a ogni azione. Chi usa il motore senza salvare (il simulatore) li lascia lì, senza effetti.
7. **I dati di esempio** (sviluppo e test) hanno ora i titoli delle schede nel catalogo, posseduti dai PG (scelta 720). Due titoli con lo stesso nome e bonus diversi su due schede di esempio sono diventati due titoli («Amici dei Draghi» e «Amici dei Draghi (Corax)»).
8. **Il diario allega ancora i titoli scritti sulla scheda** (scelta 723): è una fotografia, non un riferimento. Lo stesso valeva per le skill dopo il passo 7.
9. **La Forgia del titolo sceglie ancora per nome** il titolo da cui evolve e quelli incompatibili: il nome diventa un titolo in un punto solo (`titoli.per_nome`) quando si salva o si assegna. Gli incompatibili restano un controllo sul nome.
10. **Il suggerimento «Talento» del tiro riconosce ancora per nome il talento «Re dei Giochi»**: è codice di prima sui talenti scritti sulla scheda (passo 10). Il Bonus Fortuna del tiro è già quello calcolato con il titolo.
11. **La Forgia di uno scontro (`/api/forge/board`) mostra anche gli status di tratto**, con `id` vuoto.
12. **Tornando alla 0017 le abilità concesse restano ai personaggi** come abilità loro (scelta 721): il programma di prima non sa che venivano da un titolo.

## Passo 10 — Talenti

Riassunto in [PASSO10.md](archivio/PASSO10.md).

1. **Un talento può cambiare i numeri e concedere abilità** (scelta 802), con i meccanismi dei titoli. SCHEMA §3.7 e §3.8 e D18 lo prevedono; lo stesso D18 mette «effetti meccanici dei talenti» fra le cose da non fare adesso. Ho tenuto tutte e due: i meccanismi ci sono, vuoti, e un talento di suo resta una descrizione. Se preferisci un talento di solo testo, si tolgono le due sezioni dall'editor.
2. **Il catalogo è vuoto e nessun talento è stato convertito** (scelta 800). Sulle schede reali ce ne sono 30: Corax 20, Kelvin 8, Deniel 1, Dante 1. SCHEMA §8b ne contava 17 (Corax 8, Kelvin 8, Deniel 1): i dati sono cambiati da allora.
3. **Il talento «Re dei Giochi» di Dante resta scritto sulla scheda.** Per D18 è un titolo: il titolo c'è nel catalogo dal passo 9 e non lo ha nessuno. Non ho toccato né l'uno né l'altro (D59).
4. **Il Bonus Fortuna sulla plancia è sempre una voce a parte** (scelta 809). Per Dante prima era attaccato al talento. Il valore proposto è lo stesso.
5. **I PNG possono possedere talenti nello schema e nel servizio, ma non c'è una schermata** (scelta 803). L'unica via oggi è il programma; l'ho provata con un test.
6. **Un talento scritto sulla scheda con una meccanica passiva non entra più in uno scontro** (scelta 807). Nei dati reali nessuno ne ha una. Nei test di prima nessuno lo provava.
7. **Una pagina di diario con un talento allegato prima del passo 10 viene rifiutata se la salvi di nuovo con i suoi allegati**, finché non togli quello: era scelto per nome. Nei dati reali non ce n'è nessuna. Per i titoli il diario legge ancora la scheda (scelta 723).
8. **I tiri fatti prima con un talento allegato per nome restano com'erano** nel registro. «Ripeti ultimo» non li riaggancia. Nei dati reali non ce n'è nessuno.
9. **L'anteprima del level up non vede i bonus dei talenti.** `POST /api/rules/preview` lavora sulle righe che il client manda e conosce solo la colonna «Titoli». Vale già per i bonus di uno status e di una specializzazione. L'ho letto nel codice, non l'ho provato.
10. **Tornando alla 0018 le definizioni dei talenti restano nel database come voci** (scelta 815), invisibili al programma di prima. Risalendo tornano, senza la rarità.
11. **I dati di esempio non hanno talenti nel catalogo** (scelta 814): in sviluppo l'editor si apre vuoto.
12. **Restano nel programma, senza più un uso, i pezzi dei talenti scritti a mano**: lo schema `TalentIn`, il controllo della rarità in `rules.sheet_errors`, la voce `talents` dell'editor delle liste nel frontend. Vanno via con la contrazione di `characters.talents`.
13. **La Forgia di classi e razze scrive ancora testo libero** per il «percorso talenti» e i «talenti razziali». È materia del passo 11.
14. **`magia.talenti`** è un numero della scheda (i gradi di talento magico), non un riferimento: non l'ho toccato (SCHEMA §1).
15. **Chiude il punto 10 del passo 9**: il suggerimento «Talento» del tiro non riconosce più nessun nome.
16. **L'editor delle concessioni è un pezzo solo**, usato da titoli e talenti (`components/ConcessioniEditor.tsx`). I testi che dicevano «si perde con il titolo» sulle abilità e sugli status concessi ora dicono «con ciò che lo concede».
17. **Nel diario, il dettaglio di un tiro allegato** ora somma tutti i bonus (abilità, titoli, talenti): prima contava solo quelli salvati dentro il tiro.
18. **Non ho provato le schermate nel browser.** Vedi PASSO10.md.

## Passo 11 — Classi e razze

Riassunto in [PASSO11.md](archivio/PASSO11.md).

1. **Le schermate nuove non sono state aperte in un browser.** Passano il controllo dei tipi e i test; vanno guardate.
2. **Sui dati reali la classe negli elenchi è vuota** finché non la assegni (scelta 917): Master, Plancia, Forgia, simulatore, mappa dei legami mostrano la classe del catalogo. Sulla scheda e nell'elenco dei personaggi il testo di prima si legge in grigio.
3. **Un personaggio nuovo non ha più l'abilità iniziale** (scelta 912). È la differenza più visibile per chi crea un personaggio.
4. **`classe.equip_iniziale` non era nello schema** (scelta 907), e l'editor non lo modifica: una classe nuova resa «sceglibile alla creazione» non ha equipaggiamento.
5. **Contano tutte le classi acquisite** (scelta 902): è una lettura di SCHEMA §3.8, non una tua decisione.
6. **`classe` non è più un campo bloccato** ma un campo del Master rifiutato (scelta 916): al giocatore la risposta è passata da 422 a 403.
7. **I preset dei PNG non sono stati toccati** (scelta 918). Compongono ancora per chiave di file (`umano`), e nella scheda del PNG restano `razza` e `provenienza.razza` con quella chiave. La razza del catalogo è `npcs.razza_id`. Una chiave senza razza nel catalogo crea un abbozzo.
8. **I rapporti fra razze della Forgia restano testo** («Umani: Alleati»): lo schema non ha una tabella per loro.
9. **Abilità iniziale, equipaggiamento e talenti di una classe della Forgia restano testo** nella voce di libreria (scelta 924). `abLib` sceglie ancora una skill della libreria per nome, dentro il wizard.
10. **I modelli di razza della Forgia non sono nel catalogo** (scelta 910): salvando «Elfi di Eldermoor» nasce una razza diversa da «Elfo».
11. **Il diario e gli altri testi liberi** che nominano una classe o una razza restano testo.
12. **La modalità dimostrativa del frontend** (`npm run dev:mock`) non ha i cataloghi: lì la classe resta un testo e le classi un elenco. *Chiuso da D411: il mock non c'è più.*
13. **La richiesta `voce_catalogo` copre solo classi e razze** (scelta 919). D13 la nomina per «voci di catalogo proposte dai giocatori» in generale.
14. **Tornando alla revisione di prima le voci restano nel catalogo** senza la loro tabella (scelta 925), come «Re dei Giochi» per la 0018.
15. **Unione con il passo 10**: vedi PASSO11.md, «Rimane da fare».

## D68 — Il Bestiario propone livello e rarità all'incontro

Scelte 1200–1207 in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

1. **Le schermate non sono state aperte in un browser.** Passano il controllo dei tipi e i test; il campo del nome con l'elenco delle specie va guardato (avvio dello scontro, «Aggiungi nemici», passo «Creature» dell'incontro).
2. **Un nome già nel Bestiario propone anche senza scegliere la specie** (scelta 1202). Chi chiama l'API con il solo nome «Lupo» e senza livello riceve il livello della specie «Lupo», non più 1. Le schermate mandano sempre livello e rarità, quindi lì conta ciò che vedi scritto.
3. **Dare un nome proprio scioglie il legame, nelle schermate** (scelta 1206): se scegli «Lupo delle nevi» e poi scrivi «Capobranco», la riga non indica più la specie e «Capobranco» nascerà come specie nuova. L'API accetta specie e nome proprio insieme; nelle schermate manca un campo separato.
4. **Il livello di base di una specie va da 0 a 9.999, quello di una riga della Forgia da 1 a 999.** Una specie di livello 0 o oltre 999 arriva scritta nella riga e il passo chiede di correggerla. Nello scontro al volo non c'è limite.
5. **L'esemplare non salva la rarità** (scelta 1205): dopo la nascita si legge solo da Vita e Danno.
6. **Le righe degli incontri salvati prima** hanno la rarità con il nome e nessuna specie: funzionano come prima, e la specie si trova per nome all'avvio dello scontro. Non le ho convertite.
7. **Una bozza di incontro lasciata aperta prima di D68** ha la rarità con il nome: il campo la mostra com'è e il server la accetta.
8. **Il Bestiario della Forgia si legge quando apri la pagina**: una specie creata in un'altra scheda compare dopo aver ricaricato. Il server completa comunque la riga se il nome è il suo.
9. **Ho toccato due righe di `rules.py`** (testo dell'EXP e materiali del bottino) perché mostrino il nome della rarità anche quando la riga porta la chiave.


## Dopo D61–D82 — parte A: concessioni vincolate e bonus come passive (D69, D76, D80, D82)

Dettagli in [D80_D82.md](archivio/D80_D82.md).

### Passive generate da D82

**Nei due database reali la revisione 0021 non genera nessuna passiva**: nessun titolo, talento, classe o razza ha modificatori. Cambia solo le due concessioni di «Re dei Giochi», che diventano vincolate.

**Come nasce un nome** (li puoi cambiare tutti da Mondo → Abilità):

| Chi lo genera | Nome proposto |
|---|---|
| Revisione 0021, per una fonte che aveva modificatori | il nome della fonte; se è già di un'altra passiva, «Nome (bonus)», poi «Nome (bonus 2)» |
| «Aggiungi un bonus» nell'editor, titoli e razze della Forgia, dati di esempio | il nome della fonte; se è già di un'altra passiva, «Nome: STR +5»; poi «Nome: STR +5 (2)» |

**Dati di esempio (sviluppo e test)**: una passiva per ogni titolo di esempio, con lo stesso nome del titolo. Non esistono in un database reale.

| Titolo (fonte) | Passiva generata | Che cosa porta | Chi ha il titolo |
|---|---|---|---|
| Amici dei Draghi | Amici dei Draghi | STR +50, DEX +50, VIT +50, INT +50, CHA +50, WIS +50 | Eric |
| Amici dei Draghi (Corax) | Amici dei Draghi (Corax) | STR +50, DEX +50, VIT +50, INT +50, SHA +50, KI +50, CHA +50 | Corax |
| Amico delle scaglie Blu | Amico delle scaglie Blu | VIT +5, INT +10 | Eric |
| Artigiano Talentuoso | Artigiano Talentuoso | DEX +5, VIT +5, FIN +10 | Kelvin |
| Cacciatore di Maghi | Cacciatore di Maghi | DEX +5, VIT +10, INT +5 | Eric, Corax |
| Cacciatori degli Abissi | Cacciatori degli Abissi | STR +20, DEX +25, VIT +50 | Eric |
| Come Russel | Come Russel | STR +30, DEX +30, VIT +30, INT +30, SHA +30, KI +30, CHA +30 | Corax |
| Confessore della Madre | Confessore della Madre | SHA +50 | Corax |
| Domatore delle Epoche | Domatore delle Epoche | AUT +50 | Kelvin |
| EROE DELL'ECLISSI | EROE DELL'ECLISSI | VIT +20, INT +25, CHA +30 | Eric, Connor |
| Fratello d'Armi del Passo dell'Aquila | Fratello d'Armi del Passo dell'Aquila | STR +8, VIT +10 | Eric, Connor |
| Il Primo Agente dei Nocturn | Il Primo Agente dei Nocturn | VIT −20, INT +15, SHA +30, CHA +20 | Corax |
| Il Primo Passo verso l'Artigiano | Il Primo Passo verso l'Artigiano | FIN +50 | Kelvin |
| La Santa del Mattatoio | La Santa del Mattatoio | DEX +10, VIT +8, INT +6, SHA +10 | Corax |
| Maestro dell'accademia Magica di Valeria | Maestro dell'accademia Magica di Valeria | INT +30 | Eric |
| Mano destra e Mano sinistra del dottore | Mano destra e Mano sinistra del dottore | VIT +15 | Eric |
| Mano DX e Mano Sx del Doc | Mano DX e Mano Sx del Doc | VIT +15 | Corax |
| Pioniere di Karak'Ktur | Pioniere di Karak'Ktur | VIT +30 | Eric |
| Pionoere di Abyssos | Pionoere di Abyssos | VIT +10, INT +10, CHA +15 | Eric |
| Portatore di Calamità | Portatore di Calamità | STR +50, DEX +50, VIT +50, INT +50, CHA +50, WIS +50 | Eric |
| Portatore di Eclissi | Portatore di Eclissi | VIT +12, INT +8, CHA +10 | Eric |
| Portatori di Calamità | Portatori di Calamità | STR +50, DEX +50, VIT +50, INT +50, SHA +50, KI +50, CHA +50 | Corax |
| Prima Maestra | Prima Maestra | DEX +25 | Corax |
| Primo Erudito | Primo Erudito | STR +50, DEX +50, VIT +50, INT +50, CHA +50, WIS +50 | Eric |
| Primo Maestro della Sfera del Flusso | Primo Maestro della Sfera del Flusso | DEX +10, VIT +8, INT +15 | Eric |
| Primo Monaco | Primo Monaco | DEX +15, VIT +15, KI +10 | Corax |
| Questo Matrimonio non s'ha da fare | Questo Matrimonio non s'ha da fare | STR +5, VIT +10 | Eric, Connor |
| Re dei Giochi | Re dei Giochi | Bonus Fortuna sui tiri: divisore = 50 |  |
| Sangue di Oni | Sangue di Oni | STR +50, VIT +35 | Corax |
| Signore dei Nani | Signore dei Nani | VIT +50, CHA +30 | Eric |
| Uccisore del Corvo | Uccisore del Corvo | STR +30, DEX +30, VIT +30, INT +30, CHA +30, WIS +30 | Eric |
| Underdog | Underdog | DEX +50 | Corax |

Se «Re dei Giochi» avesse avuto un modificatore diretto, la passiva si sarebbe chiamata «Re dei Giochi (bonus)», perché «Re dei Giochi» è già la passiva del divisore (lo prova un test).

### Scelte da rivedere

1. **Un bonus non vincolato resta quando togli la fonte** (D80 alla lettera). Togli un titolo: il +5 resta nel totale ed esce dalla colonna «Titoli». Per questo i bonus dei **titoli e delle razze della Forgia** e dei titoli di esempio nascono **vincolati** (scelta 1009): se preferisci il predefinito anche lì, l'evoluzione di un titolo sommerebbe i bonus del vecchio e del nuovo.
2. **La revisione, invece, converte non vincolato** (scelta 1008), come dice D80 per ciò che esiste. Nei dati reali non converte nulla.
3. **Nell'editor il bonus nuovo nasce non vincolato** (il predefinito). Per un titolo va spuntato «vincolato» se deve sparire con il titolo.
4. **Le passive dei bonus compaiono fra le abilità del personaggio**, una per bonus. Con molti titoli l'elenco si allunga.
5. ~~Finché D81 non è fatto, un'abilità vincolata che smette di valere perde le sue specializzazioni e il suo storico d'uso (scelta 1002).~~ **Fatto con D81**: vedi «Dopo D61–D82 — D81».
6. **I flag di classe non seguono la classe attuale** (scelta 1004): vedi DOMANDE_IN_SOSPESO.
7. **Un talento non vincolato che cambia il tetto**: perso il talento, la passiva resta ma il tetto no (scelta 1011). È l'unico caso in cui una passiva consegnata smette di fare qualcosa.
8. **Sul tetto vale anche `somma`** (scelta 1012); D69 nomina `imposta` e `aumenta`.
9. **«Togliere» il tetto non ha un valore speciale**: lo porti a 100 o più (scelta 1012).
10. **In scontro il tetto ora taglia anche ciò che uno status aggiunge dal vivo** (scelta 1010): cambia un comportamento di prima. Un PNG o una creatura non porta un tetto, com'era. *Corretto nel pacchetto A del motore (D69, scelta 3300): anche PNG e creature hanno il tetto.*
11. **Se alzi la rarità di una definizione, i possessori sotto salgono** (scelta 1013). L'alternativa era rifiutare la modifica.
12. **Uno status che era concesso «finché si possiede la fonte» e diventa non vincolato con la revisione** non viene applicato a chi ha già la fonte: la revisione lo scrive nel registro. Nei dati reali non ce ne sono.
13. **Lo status vincolato si chiama ancora `tratto`** nelle risposte e nello stato dello scontro (scelta 1014).
14. **La modalità dimostrativa del frontend** calcola ancora il tetto come un numero fisso.
15. **Tornando alla revisione 0020** si perde quali concessioni erano `tratto`, e i modificatori non tornano sulle fonti.

## Dopo D61–D82, parte B — Istanze multiple, grado nella sfera, potenza dei miracoli, ricariche lunghe

Riassunto in [D61_D73.md](archivio/D61_D73.md).

1. **Le schermate nuove non sono state aperte in un browser.** Passano il controllo dei tipi e i test; vanno guardate.
2. **«Torna ai fondamentali» non passa da te** (scelta 1101). D62 dice che lo sceglie il giocatore, senza limiti. Se vuoi approvarlo, diventa una richiesta.
3. **Con una specializzazione valgono solo le sue passive, non quelle della disciplina madre** (scelta 1118). È D64 alla lettera; la domanda è in DOMANDE_IN_SOSPESO.
4. **Tacciono solo le passive che agiscono in un'azione** (scelta 1119): un bonus fisso a una statistica dato da una specializzazione resta sempre attivo, qualunque nodo si scelga.
5. **Una skill eseguita con una sua specializzazione non conta un uso su di sé** (scelta 1120): lo conta la specializzazione.
6. **Un ramo non si esegue più con la skill madre** (scelta 1117). Prima si poteva; è il «non vale il contrario» di D64.
7. **Nel pannello d'azione due istanze della stessa abilità sono due voci** (scelta 1113): «Dardo Arcano (1ª istanza)» e «(2ª istanza)». Valgono lo stesso grado; cambia quale delle due registra l'uso e ha la ricarica.
8. **Ogni istanza ha la sua ricarica** (scelta 1133): con due «Dardo Arcano» si lancia l'uno mentre l'altro è in ricarica. Se la ricarica deve essere dell'abilità e non dell'istanza, va detto.
9. **Il grado nella sfera ha due forme, non una base a sé** (scelta 1122): moltiplicatore e scala.
10. **`c` vale 1 anche per i miracoli che esistevano** (scelta 1128): al grado X la loro potenza è dieci volte quella di prima. Sui dati reali non c'era nessun miracolo.
11. **Un mese vale 30 giorni e un anno 365** (scelta 1135): il mondo non ha un calendario. Domanda in DOMANDE_IN_SOSPESO.
12. **A scontro aperto vale la ricarica dello stato del motore** (scelta 1136): se fai passare il tempo dalla plancia mentre lo scontro è aperto, alla prossima azione lo scontro riscrive ciò che aveva. Un'abilità usata dalla scheda («Usa abilità») mentre lo scontro è aperto va in ricarica sul personaggio, ma in quello scontro risulta ancora pronta.
13. **Il tempo passa al più 366 giorni per volta** (scelta 1140): una ricarica di anni si consuma in più volte.
14. **L'editor della meccanica ora ha la ricarica** (scelta 1139). Nei wizard della Forgia resta il campo «Ricarica» in turni: se la meccanica ne indica una, vince quella.
15. **Un'abilità vincolata a una fonte non si riapprende** (scelta 1104). Se accanto a lei c'è un'istanza personale (D81, passo successivo), per il grado contano insieme come ogni altra coppia di istanze (scelta 1143): con tutte e due a X il grado è 20. Se il livello concesso non deve sommarsi a quello personale, va detto.
16. **Le istanze di prima di D62 con più cicli chiusi non sono state toccate** (scelta 1107). Sui dati reali non ce ne sono.
17. **Tornando alla revisione di prima le istanze in più si uniscono** (scelta 1141) e le ricariche lunghe diventano turni.
18. **File condivisi con le parti A e C**: `app/titoli.py` (la ricarica di «All In» nel seed), `app/models.py`, `app/engine.py`, `app/routers/scontri.py`, `app/rules.py`, `app/serialize.py`, `docs/API.md`, `DECISIONI.md`, `SCHEMA.md`, `DOMANDE_IN_SOSPESO.md`, `tests/conftest.py`.
19. **La revisione `0022` segue la `0021`** della parte A.

## Dopo D61–D82 — D81: istanza personale e status come fonte

Riassunto in [D81.md](archivio/D81.md).

1. **Le schermate nuove non sono state aperte in un browser.** Passano il controllo dei tipi e i test.
2. **Livello concesso a X più istanza personale a X vale X, non 20** (scelta 1300). Corregge la scelta 1143 e il punto 15 della parte B.
3. **Se il personaggio è più in alto del livello concesso vale il suo** (scelta 1300). D81 alla lettera direbbe il livello concesso: domanda in DOMANDE_IN_SOSPESO.
4. **Chi conosce già l'abilità riceve anche il livello concesso** (scelta 1306): sulla scheda sono due righe, «Spada» e «Spada (personale)».
5. **Il grado di un'abilità concessa non si corregge più sulla scheda** (scelta 1307): `PATCH` risponde 422. Si cambia nella concessione, e vale per tutti quelli che hanno la fonte.
6. **Un livello concesso che il Master aveva alzato a mano torna al grado della concessione** la prima volta che le concessioni di quel personaggio si riallineano. Sui dati reali non c'è nessuna istanza.
7. **«Senza progresso» è sotto l'1%** (scelta 1304): lo 0,5% non basta a tenere l'istanza.
8. **L'istanza nata al primo uso non compare nel pannello d'azione** finché la concessione vale (scelta 1313). Un'istanza personale non provvisoria sì, come «Spada (personale)»: ha la sua ricarica, come ogni istanza (parte B, punto 8).
9. **Un'attiva o una passiva concessa non lascia nulla** (scelta 1310): domanda in DOMANDE_IN_SOSPESO.
10. **Varianti e specializzazioni sul livello concesso si perdono con lui** (scelta 1316): domanda in DOMANDE_IN_SOSPESO.
11. **Gli usi contati prima di D81 su un'istanza vincolata restano lì** (D59): non passano all'istanza personale. La revisione dice quanti sono.
12. **Lo status concede solo a PG e PNG** (scelta 1319), non agli esemplari di creatura.
13. **Uno status applicato a metà scontro concede**: l'abilità compare fra quelle del combattente alla sua azione successiva.
14. **Uno status avuto senza riga non consegna le sue non vincolate** (scelta 1321). Un titolo concede vincolato uno status che a sua volta dà «una volta» un'abilità: quell'abilità non arriva finché lo status non viene applicato.
15. **Tornando alla revisione 0022** le concessioni degli status si tolgono, e ciò che davano resta a chi lo aveva.
16. **La modalità dimostrativa del frontend** non conosce i campi nuovi.


## Dopo D83–D90 — D88, D89, D90: insight, prestito e blocco, consegne degli status

Riassunto in [D88_D90.md](archivio/D88_D90.md).

1. **Le schermate nuove non sono state aperte in un browser.** Passano il controllo dei tipi e i test.
2. **Specializzazioni e varianti agganciate a un livello concesso** (D89: da elencare, non da spostare): **nessuna**, né sul database di oggi né su quello di prima di ogni revisione. La revisione `0024` le elenca nel registro se ne trova.
3. **Il rapporto 1,6 è un seed** (scelta 1401). Si cambia da `PUT /api/regole/rapporto_gradi`: non c'è ancora una schermata.
4. **«Grado e %» scrive ancora uno a uno** (scelta 1402). Il cambio vale solo per «Avanzamento +%».
5. **Lo 0,5% ora tiene l'istanza nata dal prestito** (scelta 1414). Corregge il punto 7 di D81.
6. **Stesso grado → un grado intero**, a ogni ricezione. Uno status senza limite che consegna «Canto» al grado I porta chi è al grado I al II ogni volta che viene riapplicato. È ciò che D88 e D90 dicono; l'editor lo segnala.
7. **Un insight ricalcola il cambio a ogni grado** (scelta 1416): chi è al V, 30% e riceve il V arriva al VI, 18,75%.
8. **La barra nascosta è nascosta dalla schermata** (scelta 1413): la risposta del server porta ancora grado e percentuale.
9. **Qualsiasi status può fare da blocco** (scelta 1406). Non c'è uno status «Blocco» nel seed.
10. **Un blocco non tocca padronanza e grado complessivo** (scelta 1409): chi ha «Spada» X bloccata a III combina ancora i nodi, ma la somma usa III.
11. **Il moltiplicatore dei rami vale anche se l'abilità bloccata non è a X** (scelta 1410).
12. **Con i rami a 0 l'avviso è nella risposta**, non fra le richieste (scelta 1410): chi dà l'avanzamento sei tu, e lo leggi subito.
13. **Il limite di consegne è su ogni concessione**, anche di titoli, talenti, classi e razze (scelta 1424).
14. **Su una concessione vincolata il limite ferma solo l'insight** (scelta 1425).
15. **I punti di un insight si cambiano solo da `PATCH /api/insight/{id}`**: dalla scheda si annulla o si converte.
16. **Per un PNG non c'è «Riapprendi invece»** (scelta 1423).
17. **L'avviso «Insight» resta aperto** anche se l'insight viene annullato o convertito: lo chiudi tu.
18. **La modalità dimostrativa del frontend** non conosce i campi nuovi.
19. **File condivisi con D83, D84 e D86**: `app/models.py`, `app/main.py`, `app/seed.py`, `app/serialize.py`, `app/concessioni.py`, `app/pg_abilita.py`, `app/status_istanze.py`, `app/richieste_abilita.py`, `app/routers/status.py`, `app/routers/pg_abilita.py`, `frontend/src/api/types.ts`, `frontend/src/api/pgAbilita.ts`, `frontend/src/api/titoli.ts`, `frontend/src/lib/titoli.ts`, `frontend/src/lib/pgAbilita.ts`, `frontend/src/components/AbilitaPersonaggio.tsx`, `StatusAddosso.tsx`, `ConcessioniEditor.tsx`, `frontend/src/pages/Scheda.tsx`, `PlanciaGiocatore.tsx`, `catalogo/StatusCatalogo.tsx`, `frontend/src/api/status.ts`, `docs/API.md`, `DECISIONI.md`, `SCHEMA.md`, `DOMANDE_IN_SOSPESO.md`, `tests/test_d81.py`, `tests/test_d80_d82.py`.
20. **La revisione `0024` segue la `0023`.**

## Dopo D83–D90 — D84, D86: passive degli antenati e ricarica dell'abilità

Riassunto in [D84_D86.md](archivio/D84_D86.md).

1. **Le schermate nuove non sono state aperte in un browser.** Passano il controllo dei tipi e i test.
2. **Con più usi la ricarica parte dopo l'ultimo uso** (scelta 1513). È «due lanci, poi ricarica» alla lettera. Un uso fatto a metà non torna da solo. Domanda in DOMANDE_IN_SOSPESO.
3. **La ricarica resta al personaggio che perde l'abilità** (scelta 1518). Prima spariva togliendo l'istanza. Domanda in DOMANDE_IN_SOSPESO.
4. **Una specializzazione non cambia gli usi per ricarica** (scelta 1510). Domanda in DOMANDE_IN_SOSPESO.
5. **Gli usi per ricarica sono almeno 1 e indicano sempre un'abilità** (scelte 1511, 1512): non c'è «tutte le abilità» e non si porta un'abilità a zero usi.
6. **Eseguendo un ramo di una skill ora tace il ramo fratello** (scelta 1502). Prima la sua passiva valeva: è D84, ma cambia ciò che succedeva.
7. **Le passive fatte di modificatori restano sempre attive** (scelta 1503), anche quelle di un ramo fratello. Domanda in DOMANDE_IN_SOSPESO.
8. **Anche «usi per scontro», cariche e conto dei lanci sono dell'abilità** (scelta 1508): due istanze non hanno due serie di cariche.
9. **Chiude i punti 3 e 8 della parte B e il punto 8 di D81**: la passiva della madre vale, e la ricarica è una per abilità.
10. **A scontro aperto vale ancora lo stato del motore** (scelta 1136): un'abilità usata dalla scheda non risulta in ricarica in quello scontro.
11. **Gli usi contati di una ricarica a turni non escono dallo scontro** (scelta 1517): come la ricarica a turni.
12. **La spiegazione del calcolo degli usi non è sulla scheda** (scelta 1520): si leggono i due numeri.
13. **La revisione `0025` segue la `0023`**, per ora (scelta 1521): va agganciata sopra la `0024`.
14. **Tornando indietro** si perdono gli usi contati, i modificatori sugli usi e le ricariche di abilità non più possedute (scelta 1523).
15. **La modalità dimostrativa del frontend** non conosce i campi nuovi.
16. **File condivisi con le altre parti**: `app/models.py`, `app/engine.py`, `app/uso.py`, `app/modificatori.py`, `app/calcolo.py`, `app/serialize.py`, `app/tempo.py`, `app/routers/ability_use.py`, `app/routers/scontri.py`, `docs/API.md`, `DECISIONI.md`, `SCHEMA.md`, `DOMANDE_IN_SOSPESO.md`, `DA_RIVEDERE.md`, `tests/test_d61_d73.py`. `app/pg_abilita.py` e `app/concessioni.py` non sono stati toccati.

## Dopo D83–D90 — D83: le classi non hanno flag

Riassunto in [D83.md](archivio/D83.md).

1. **Le schermate cambiate non sono state aperte in un browser** (Catalogo → Classi, Mondo → Abilità, wizard dell'incantesimo). Passano il controllo dei tipi e i test.
2. **«Mago» concede «Incantatore» non vincolata** (scelta 1602). Chi è stato Mago resta incantatore anche da Guerriero, com'era. Se deve valere solo finché si è Mago, segna la concessione come vincolata dall'editor della classe.
3. **Chi prende solo una specializzazione di «Mago» non è più incantatore** (scelta 1602). Prima il flag si ereditava dalla madre. Due modi per riaverlo: segnare la concessione di «Mago» come vincolata (le specializzazioni la ereditano, ma si perde cambiando albero), oppure far concedere la passiva anche alla specializzazione. Chi **aveva già** una specializzazione al momento della migrazione ha ricevuto la passiva.
4. **Il nome e la descrizione della passiva sono proposti**: «Incantatore», «Chi la possiede è un incantatore.». Li cambi da Mondo → Abilità; il programma guarda il flag, non il nome.
5. **Se nel catalogo c'era già una passiva di nome «Incantatore»**, la revisione mette il flag su quella invece di crearne un'altra, e lo scrive nel registro. Sui dati reali non c'era.
6. **Il flag sta solo sulle passive** (scelta 1600). Su un incantesimo o una skill è rifiutato.
7. **Una passiva con il flag data a un PNG** lo rende incantatore per `ha_flag`, ma oggi nessuna schermata lo chiede per un PNG: il wizard dell'incantesimo guarda solo i PG.
8. **«Incantatore» oggi cambia una sola riga** del wizard dell'incantesimo. Nessuna regola ne dipende.
9. **Tornando alla revisione 0023** chi era incantatore per un titolo, una razza o un'abilità data a mano non lo è più; la passiva resta nel catalogo e sulle schede.
10. **La revisione 0026 segue per ora la 0023** (scelta 1613): va rimessa in catena dopo le 0024 e 0025.
11. **La modalità dimostrativa del frontend** non conosce i campi nuovi.


## Dopo D91–D100 — D99 (schema), D100: fusione dei nodi e più genitori

Riassunto in [D99_D100.md](archivio/D99_D100.md).

1. **Le schermate cambiate non sono state aperte in un browser** (abilità del personaggio). Passano il controllo dei tipi e i test.
2. **Tacciono anche le passive di un altro albero** (scelta 1716). Usando Arco non vale più una passiva di Spada; lanciando «Dardo Arcano» non vale più la passiva di un altro incantesimo. È D100 alla lettera, ma prima valevano. Nei dati reali non c'è nessuna istanza di abilità: nessun personaggio esistente cambia.
3. *Chiuso da D105*: quali bonus alla scheda sono legati al nodo. Gli altri non sono più di una specializzazione.
4. *Chiuso da D106*: chi non agisce ha solo le passive generali.
5. **Il critico sulla scheda non comprende i bonus delle specializzazioni** (scelta 1719). Confermato da D105 e D106: sulla scheda non c'è un'azione. Si leggono nella spiegazione, con il motivo; nell'anteprima e nello scontro valgono quando si usa il loro nodo. Un bonus al critico che deve vedersi sulla scheda è una passiva generale.
6. **Per un PNG un bonus legato al nodo non vale mai**: i PNG non agiscono con il paradigma negli scontri. La scheda del PNG mostra il valore di base.
7. *Chiuso da D106 (scelta 2123)*: un effetto che dura oltre l'azione tiene i valori e le specializzazioni dell'azione.
8. **`avanza` al grado X non è cambiata** (scelta 1714): i punti in più tornano nella risposta con l'avviso. D93 arriva con D91–D95, che usa `pg_abilita.istanza_in_apprendimento`.
9. **Le varianti di tutti i percorsi stanno nel nodo** (scelta 1709). Prima ogni istanza a X era una voce con le sue varianti; ora la voce è una e le ha tutte.
10. **Il nodo e un'istanza in apprendimento sono ancora due voci nel pannello** (scelta 1715), «(1ª)» e «(2ª)». Usare la seconda vale come usare il nodo; cambia solo dove si registra lo storico.
11. **Il nodo è la prima istanza arrivata a X, non la più vecchia** (scelta 1701). Nei dati migrati è la più vecchia, perché non si sa chi è arrivata prima.
12. **`PATCH` su un nodo fuso corregge la riga del nodo**, non la somma (scelta 1702). Per correggere un percorso si indica il suo id (`percorsi[].id`). La schermata oggi modifica solo la riga del nodo.
13. **Togliere un nodo fuso toglie tutti i suoi percorsi** (scelta 1712).
14. **D99: i genitori in più non si scrivono da nessuna schermata** (scelta 1731). L'istanza di una sintesi sta sotto il primo genitore; dove nasce e con che grado («la somma dei due rami») lo deciderà la richiesta di sintesi.
15. **`deriva_catena` contiene tutti gli antenati** (scelta 1728). Chi leggeva l'ultimo elemento come radice deve usare `radici`. Nel programma lo faceva solo `uso._esclusi`, riscritta.
16. **Tornando alla revisione 0026** si perdono i genitori in più; i percorsi fusi tornano istanze a X (scelta 1700).
17. **La modalità dimostrativa del frontend** non conosce i campi nuovi.
18. **File condivisi con le altre parti**: `app/models.py`, `app/pg_abilita.py`, `app/uso.py`, `app/engine.py`, `app/calcolo.py`, `app/modificatori.py`, `app/abilita.py`, `app/status.py`, `app/routers/scontri.py`, `app/routers/ability_use.py`, `docs/API.md`, `DECISIONI.md`, `SCHEMA.md`, `DOMANDE_IN_SOSPESO.md`, `DA_RIVEDERE.md`; test `test_d61_d73.py`, `test_d81.py`, `test_d84_d86.py`, `test_passo7b.py`, `test_passo7d.py`, `test_passo8.py`. Non toccati: `app/insight.py`, `app/progresso.py`, `app/concessioni.py`, `app/ricariche.py`.

## Dopo D91–D100 — D91–D95: insight in tutti i versi, progresso oltre X, insight una volta

Riassunto in [D91_D95.md](archivio/D91_D95.md).

1. **Le schermate non sono state aperte in un browser.** Passano il controllo dei tipi e i test.
2. **La percentuale già maturata conta nella salita** (scelta 1800): è l'ipotesi scritta in D91. Spada II 50% consegnata al V → V, 36,6%.
3. **Consegnato il grado X a chi era al IX, 100%**: va a X, 100% e il resto apre un nuovo percorso (D93).
4. **Dare punti a un'istanza a X, 100% amplifica** (scelta 1811). Vedi DOMANDE_IN_SOSPESO, domanda 1.
5. **Annullato un insight su un'istanza nata, l'istanza resta vuota** (scelta 1809). La togli tu se non serve.
6. **Per una salita non c'è «Riapprendi invece»** (scelta 1810).
7. **Cambiare i punti di un insight oltre X, 100% è rifiutato** (scelta 1813).
8. **Un insight che porta un'istanza a X non apre la richiesta di specializzazione.** Era già così per ogni insight. La apre un avanzamento o una correzione a mano.
9. **`limite_consegne` su una concessione vincolata non fa più nulla** (scelta 1817). Corregge il punto 14 di D88–D90. L'editor lo lascia ancora scrivere.
10. **Chi aveva già una fonte con una concessione vincolata, senza che il programma l'avesse contata, riceve l'insight al primo riallineamento** (scelta 1817): un cambio di classe, un titolo, uno status. Riguarda solo dati nati prima di questa versione.
11. **Una concessione vincolata di uno status dà l'insight una volta sola**, anche riapplicando lo status. Prima lo dava a ogni applicazione. L'avviso dell'editor (D90) riguarda solo le non vincolate, com'era.
12. **L'avviso «Insight non applicato» non esiste più.** Quelli già aperti restano fra le richieste: li chiudi tu.
13. **La modalità dimostrativa del frontend** non conosce i campi nuovi.
14. **File condivisi con D96–D100**: `app/models.py`, `app/pg_abilita.py` (`istanza_in_apprendimento`, `oltre_x`, `sale_a`, il ramo «oltre X» di `avanza`, due docstring), `app/concessioni.py`, `app/routers/pg_abilita.py`, `docs/API.md`, `DECISIONI.md`, `SCHEMA.md`, `DOMANDE_IN_SOSPESO.md`, `DA_RIVEDERE.md`, `frontend/src/api/pgAbilita.ts`, `frontend/src/lib/pgAbilita.ts`, `frontend/src/components/AbilitaPersonaggio.tsx`.
15. **Cambiare l'oggetto di una concessione esistente azzera il suo conto** (scelta 1818): chi la aveva già ricevuta la riceve di nuovo, perché è un'altra cosa.
16. **La revisione `0028` segue per ora la `0026`** (scelta 1819).

## Dopo D91–D100 — D96, D97, D98: ricarica dal primo uso, ricarica che resta, specializzazioni e usi

Riassunto in [D96_D98.md](archivio/D96_D98.md).

1. **Le schermate cambiate non sono state aperte in un browser** («Usa abilità», pannello d'azione dello scontro, scheda del combattente, editor dei modificatori di una specializzazione). Passano il controllo dei tipi e i test.
2. **Chiude i punti 2, 3 e 4 di «D84, D86»**: la ricarica parte dal primo uso (D96), resta al personaggio (D97), una specializzazione può cambiare gli usi (D98).
3. **Se gli usi per ricarica salgono mentre la ricarica scorre, l'uso in più c'è subito** (scelta 1904). Domanda in DOMANDE_IN_SOSPESO.
4. **Un uso contato prima di D96 e mai seguito da una ricarica è condonato** (scelta 1908). Sui dati reali non ce n'erano.
5. **Una ricarica in corso scritta prima di D96 vale come usi finiti** (scelta 1906): è ciò che era.
6. **Una specializzazione può cambiare gli usi di un'abilità che non è la sua** (scelta 1915), come una passiva del catalogo. Se deve valere solo per la sua, va detto.
7. **Anche il giocatore può proporlo in una richiesta di specializzazione** (scelta 1916): decide il Master.
8. **Con D100 una passiva vale solo sotto il suo nodo.** Qui il modificatore sugli usi di una specializzazione vale come valeva ogni specializzazione fatta di modificatori: sempre. Chi unisce D99–D100 deve far tacere anche questo.
9. **Il test di D98 costruisce due istanze a X della stessa abilità.** Con D100 si fondono in un nodo: il test va riletto all'unione.
10. **A scontro aperto vale ancora lo stato del motore** (scelta 1136): un uso fatto dalla scheda non si conta in quello scontro.
11. **Gli usi di una ricarica a turni non escono dallo scontro** (scelta 1911), come la ricarica a turni.
12. **L'elenco delle ricariche sulla plancia ha `usi`**, ma non lo mostra: gli usi che restano si leggono in «Usa abilità».
13. **La revisione `0029` segue la `0026`**, per ora (scelta 1917): va agganciata sopra le `0027` e `0028`.
14. **Tornando indietro** si perdono i modificatori sugli usi delle specializzazioni e gli usi ancora disponibili delle ricariche in corso (scelta 1917).
15. **La modalità dimostrativa del frontend** non conosce i campi nuovi.
16. **L'intestazione di DOMANDE_IN_SOSPESO dice ancora «Aperte: nessuna»**: non è stata toccata per non scontrarsi con le altre parti. Ora c'è una domanda aperta (parte D96–D98).
17. **File condivisi con le altre parti**: `app/models.py`, `app/engine.py`, `app/calcolo.py`, `app/modificatori.py`, `app/routers/ability_use.py`, `app/routers/scontri.py`, `tests/test_d84_d86.py`, `tests/test_d61_d73.py`, `tests/test_ability_use.py`, `frontend/src/api/scontri.ts`, `frontend/src/api/types.ts`, `frontend/src/lib/modificatori.ts`, `frontend/src/lib/richiesteAbilita.ts`, `docs/API.md`, `DECISIONI.md`, `SCHEMA.md`, `DOMANDE_IN_SOSPESO.md`, `DA_RIVEDERE.md`. `app/uso.py`, `app/pg_abilita.py`, `app/abilita.py`, `app/insight.py`, `app/progresso.py` e `app/concessioni.py` non sono stati toccati.

## Dopo D91–D100 — integrazione di D91–D98 con la fusione dei nodi

Scelte 1950–1958. Nessuna domanda nuova sulle regole.

1. **Le schermate non sono state aperte in un browser.** Passano il controllo dei tipi e i test.
2. **Un avanzamento dato a «Spada XX» già piena apre un nuovo percorso** (scelta 1953). Il percorso fuso che era arrivato a X al 68,75% resta al 68,75%: a X la percentuale non serve a nulla.
3. **Chi riceve un insight o un eccesso e arriva a X sparisce nel nodo** (scelta 1954). La scheda mostra «Spada XX»; l'avviso al Master dice ancora a quale istanza sono andati i punti.
4. *Chiuso da D105 (scelta 2103)*: una specializzazione che dà usi a un'abilità fuori dal suo nodo è rifiutata dall'editor, con la spiegazione.
5. **Una concessione vincolata al grado X a chi ha già il nodo apre un nuovo percorso** (D92 con D95): l'insight di grado X vale molto su un'istanza al grado I. È la domanda 1 della parte D91–D95.
6. **Chiusi all'unione**: il punto 16 di «D91–D95», i punti 8, 9, 13 e 16 di «D96, D97, D98», e la nota di D99–D100 su `avanza`.
7. **La modalità dimostrativa del frontend** non conosce i campi nuovi.

## Dopo D101–D106 — D101, D103: eccesso oltre X uno a uno, istanze tenute separate

Scelte 2000–2013. Riassunto in [D101_D103.md](archivio/D101_D103.md). Nessuna revisione dello schema.

1. **Le schermate non sono state aperte in un browser.** Passano il controllo dei tipi e i test.
2. **Un blocco sull'abilità padroneggiata non riduce più ciò che passa oltre X** (scelta 2002). Spada X 100% bloccata al III, +10 → nuova Spada al I, 10% (prima 0,37 punti di grado X). Il blocco pesa su chi riceve come se i punti fossero dati a lui: nulla sotto il grado usabile, il cambio di sempre sopra. È ciò che «all'una o all'altra, lo stesso risultato» chiede; se un blocco deve invece fermare anche l'eccesso, va detto.
3. **La scelta di D103 si fa dopo la consegna, non prima** (scelta 2007). La consegna applica la salita; il giocatore (o il Master) preme «Tieni separate» sull'insight, e la salita viene sostituita. Non c'è una finestra che ferma la consegna in attesa di risposta.
4. **La scelta scade quando l'istanza cambia** (scelta 2008): dopo un avanzamento del Master il pulsante è spento. Da lì si corregge a mano.
5. **Non c'è il verso contrario**: chi ha tenuto separate le istanze e ci ripensa non ha un pulsante «unisci». Il Master toglie l'istanza consegnata e porta l'altra al grado e alla percentuale della salita (li legge nell'insight, stato `riappreso`).
6. **«Tieni separate» c'è solo per i PG**, come «Riapprendi invece»: per un PNG il Master corregge a mano.
7. **Una salita che aveva superato X, 100%** (possibile solo con un percorso al 100% consegnato a X) ha già fatto passare l'eccesso a un altro percorso: separando, o annullando, quell'eccesso resta dov'è. Era già così per «Annulla».
8. **La modalità dimostrativa del frontend** non conosce la rotta nuova.
9. **Il comando dei test del frontend è `npm test`** (`node --test`): `npx vitest run` non trova test in nessun file, anche senza queste modifiche.

## Dopo D101–D106 — D105, D106: specializzazioni e passive generali

Riassunto in [D105_D106.md](archivio/D105_D106.md). Scelte 2100–2133.

1. **Le schermate cambiate non sono state aperte in un browser** (editor della specializzazione, decisione di una richiesta). Passano il controllo dei tipi e i test.
2. **Molte specializzazioni di prima smettono di agire.** Ogni effetto «sempre», «quando colpito», «a inizio turno» di una specializzazione ora tace, salvo finché dura uno status o un effetto mantenuto creato con il suo nodo. È D106 alla lettera. Sulla copia dei dati reali non c'è nessuna specializzazione.
3. **Un effetto «Sempre» nella meccanica di una specializzazione è rifiutato** (scelta 2106). D105 nomina solo i bonus a statistiche, massimi e difese; questo è il loro equivalente nella meccanica. Se preferisci che resti accettato (e taccia), va detto.
4. **Lo Scudo lanciato su un alleato non riflette** (scelta 2122). Il legame è scritto; manca la regola. Domanda in DOMANDE_IN_SOSPESO.
5. **Lo status porta tutte le specializzazioni in effetto nell'azione** (scelta 2120), anche quelle degli antenati del nodo. Con Scudo lanciato usando «Vis: Termodinamica», lo status tiene sveglie le passive di Scudo, di Termodinamica e di Vis.
6. **Finché lo status dura valgono anche «quando colpisce» e «quando uccide»** della specializzazione, con qualunque azione (scelta 2121). Non valgono rider e potenziamenti: sarebbero una postura.
7. **Fuori dagli scontri gli effetti a evento non scattano**: il tempo che passa fa scattare solo danni e cure a turno (D48), come prima.
8. **Un PNG e una creatura non hanno un paradigma negli scontri**: per un PNG con abilità del catalogo vale la sola specializzazione dell'istanza usata (scelta 2116).
9. **Un effetto mantenuto tiene i valori dell'azione com'erano al lancio** (scelta 2123). Se intanto la scheda cambia, l'effetto continua con quelli.
10. **La passiva generale si crea e si assegna a mano**, in due gesti (scelta 2133). Alla chiusura del ciclo non c'è un pulsante che la crei insieme alla specializzazione.
11. **Il nome proposto dagli elenchi** («Maestria di Spada») è un seed da rivedere (scelta 2129).
12. **La revisione è la `0030` e segue la `0029`**: nata come `0032` in parallelo, rinumerata all'unione (D102–D104 e D101–D103 non hanno creato revisioni).
13. **Due test falliscono nella copia di lavoro senza `frontend/dist`**, e non dipendono da questo lavoro: `test_api.py::test_old_effects_can_only_be_removed_and_reset_keeps_statuses` e `test_corner_cases.py::test_status_bounds` si aspettano 405, e senza il frontend compilato la rotta risponde 404. Con `frontend/dist` presente passano.
14. **La modalità dimostrativa del frontend** non conosce i campi nuovi.
15. **File condivisi con le altre parti**: `app/models.py`, `app/engine.py`, `app/calcolo.py`, `app/modificatori.py`, `app/pg_abilita.py`, `app/status_istanze.py`, `docs/API.md`, `DECISIONI.md`, `DOMANDE_IN_SOSPESO.md`, `DA_RIVEDERE.md`; test `test_passo7b.py`, `test_passo7c.py`, `test_passo7d.py`, `test_passo8.py`, `test_d84_d86.py`, `test_d96_d98.py`, `test_d99_d100.py`; frontend `src/lib/modificatori.ts`, `src/lib/pgAbilita.ts`, `src/lib/richiesteAbilita.ts`, `src/api/modificatori.ts`, `src/api/pgAbilita.ts`. Non toccati: `app/insight.py`, `app/consegne.py`, `app/progresso.py`, `app/ricariche.py`, `app/concessioni.py`, `app/uso.py`.

## D107 — Contrazione dei dati scritti prima del catalogo

Riassunto in [D107.md](archivio/D107.md). Scelte 2200–2224. Revisione `0031`.

1. **Dopo la migrazione le otto schede vere restano senza classe, razza, titoli, talenti e abilità.** In entrambe le copie del database nessun personaggio ha ancora nulla del catalogo. I dati di prima si leggono solo nella copia `…-pre-0031.db`, fatta da sola accanto al database: tienila finché non hai ricreato tutto.
2. *(Chiuso all'unione di D112: la colonna è stata tolta con la revisione `0035`. Vedi «D112», punto 1.)* **`pg_statistica.titoli` non è stata tolta** (scelta 2205). È il numero che la colonna «Titoli» aveva prima del passo 9; la scheda lo mostra ancora in grigio nell'editor delle statistiche («Titoli (prima)»). D107 non la nomina. Dimmi se va via anche lei.
3. **Un giocatore che invia un campo tolto riceve 422, non più 403** (scelta 2207). Il campo non esiste per nessuno.
4. **Le passive dei bonus dei titoli compaiono fra le abilità allegabili al diario** (scelta 2215), con il nome del titolo. Sono abilità che il personaggio possiede. Se danno fastidio si filtrano, ma è una regola da decidere.
5. **Un allegato salvato resta anche se il personaggio non possiede più la cosa** (scelta 2216). Prima, modificare una pagina con un talento tolto falliva. Vale solo per ciò che era già sulla pagina.
6. **I dati di esempio non hanno più abilità né talenti** (scelta 2218): chi prova il programma con il seed parte con titoli, classi e razze dei PNG, e il catalogo delle abilità da riempire.
7. **Test riscritti.** Quelli che scrivevano una skill vecchia sulla scheda per provare che «non conta» ora provano la stessa cosa senza scriverla, o provano il 422. I controlli sulle meccaniche (costo con una risorsa che non esiste, tipo di danno sconosciuto) si provano sulle rotte del catalogo delle abilità. Tolti: `test_revision_0019_does_not_touch_sheet_talents` e il test sui talenti scritti in sola lettura.
8. **La trasformazione delle revisioni `0005` e `0006` si riesegue, nei test, alla loro revisione** e non più all'ultima: dopo `0031` la colonna JSON che leggono non c'è.
9. **Le schermate cambiate non sono state aperte in un browser** (scheda, Titoli, Talenti, Classi e razza, elenco del Master, diario). Passano il controllo dei tipi e i test.
10. **Il mockup statico (`mockup/`) mostra ancora le liste vecchie.** Non è stato toccato.
11. **File condivisi con D108–D111**: `app/rules.py`, `app/schemas.py`, `app/models.py`, `app/serialize.py`, `docs/API.md`, `DECISIONI.md`, `DA_RIVEDERE.md`, `SCHEMA.md`. All'unione le scelte tecniche vanno in ordine di numero.

## D112 — Ogni variazione è un'abilità concessa da una fonte

Piano in [PIANO_D112.md](archivio/PIANO_D112.md); pacchetti in [D112_A.md](archivio/D112_A.md), [D112_B.md](archivio/D112_B.md), [D112_C.md](archivio/D112_C.md), [D112_D.md](archivio/D112_D.md), [D112_E.md](archivio/D112_E.md) (in scrittura). Scelte 2300–2419 e 2225–2228. Revisioni `0032`–`0035`. Le domande sulle regole sono in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md), «Dopo D107–D112».

**Da guardare per primi**

1. **Il numero «Titoli» scritto a mano è stato tolto, e nei dati veri non era vuoto** (scelte 2225–2228, revisione `0035`). Sulla copia del database vero 21 righe di statistica su 41, di 4 personaggi su 8, avevano un numero in quella colonna (somma 3223). Dal passo 9 non contava più nel totale: la scheda lo mostrava solo in grigio. È stato tolto per il principio di D107, su richiesta dell'unione. I numeri restano leggibili solo nella copia `…-pre-0035.db` (o in quelle precedenti): **tienila finché non hai ricreato i titoli nel catalogo**, perché sono l'unica traccia di quanto valevano i bonus dei titoli di quei quattro personaggi.
2. **Nessuna schermata è stata aperta in un browser.** Il pacchetto D è nato in parallelo a B e C, quando il loro server non c'era. Sono verdi i test, il controllo dei tipi e la build. Da provare a mano: il campo «Vale usando» in Mondo → Abilità; la chiusura di un ciclo («scegli o crea l'abilità»); la scheda con la provenienza «dalla specializzazione di…»; l'editor dei modificatori con «Costo dell'azione» e «Intensità di uno status applicato»; l'editor degli status con «Abilità concesse» e i due gesti rapidi; la richiesta di specializzazione.
3. **I campi che l'interfaccia si aspetta dal server sono stati scritti prima che il server ci fosse.** L'elenco è in fondo a [D112_D.md](archivio/D112_D.md) («Campi del server presunti»). All'unione corrispondono ai contratti di B e C sulla carta; la prova vera è il punto 2.
4. **Un effetto «al lancio» su una passiva senza condizione d'uso ora agisce a ogni azione** (scelta 2335), attacco base compreso. Prima non faceva nulla. «Al lancio» è l'innesco che l'editor propone per primo. Domanda 7.
5. **I nomi delle 30 abilità passive nuove sono proposte** (scelte 2363, 2364). Domanda 4.

**Che cosa è cambiato nei dati veri** (copia di sola lettura, dalla revisione 0029 alla 0035, `verifica` pulita)

6. **Status.** Le 13 righe di modificatore di tre status sono passate a tre passive; i 27 comportamenti a 27 passive; 36 concessioni vincolate nuove. Sugli status restano 11 flag su 8 status. I numeri non cambiano. Status, istanze di status e istanze di abilità: 39, 0, 0, come prima.
7. **Specializzazioni.** Nei dati veri non ce n'è nessuna: la conversione della revisione `0034` non ha toccato nulla. Nei database di prova ogni specializzazione di prima diventa una passiva «‹Abilità›: maestria del ciclo ‹n›» con la condizione «usando ‹l'abilità›»; quelle con bonus a statistiche, massimi o difese sono segnate «DA RIVEDERE» nel registro, perché con la condizione d'uso quei bonus non agiscono (scelta 2339).
8. **`status.mech` e la tabella `status_istanza_specializzazione` non ci sono più** (scelte 2383, 2340). Erano vuote.

**Scelte che potresti voler diverse**

9. **Due chiusure di ciclo che concedono la stessa abilità non sono rifiutate** (scelta 2322). Il personaggio ne ha una sola istanza: la seconda chiusura chiude il ciclo e non aggiunge nulla. È la regola di ogni coppia di fonti. L'interfaccia lo dice (`tiene_istanza`), ma è facile non accorgersene.
10. **Una specializzazione non si corregge** (scelte 2328, 2392). Si corregge l'abilità nel catalogo, e la correzione vale per chiunque la possieda. Per darne un'altra si toglie la specializzazione e si richiude il ciclo.
11. **Togliere una specializzazione toglie l'abilità che concedeva** (scelta 2324), salvo che un'altra fonte la conceda ancora o che il Master l'abbia data al personaggio come sua.
12. **Gli usi per ricarica «usando Vis» non contano per Dardo Arcano** (scelta 2331): i nodi di sfera scelti al lancio non entrano in questo conto. Per farli contare la condizione deve dire «usando Dardo Arcano».
13. **L'intensità di uno status cambia solo se lo applica un'azione** (scelta 2334). Uno status dato a mano dal Master, o nato da uno scatto, non riceve il potenziamento.
14. **La stessa passiva da uno status e posseduta di suo conta due volte** (scelta 2381). Domanda 5.
15. **Una passiva avuta per uno status nascosto non compare al giocatore; un'attiva o una skill sì**, senza il nome dello status (scelta 2380). È com'era prima per le attive. Se uno status nascosto concede un'attiva, il giocatore la vede comparire.
16. **Il gesto «aggiungi un comportamento» a uno status aggiunge e non toglie** (scelta 2377). Per togliere un comportamento si toglie la concessione dall'elenco «Abilità concesse».
17. **Una riga senza valore su una passiva concessa da un titolo o da una razza tace finché la concessione non ha un'«intensità»** (scelte 2374, 2375). La spiegazione dice «manca l'intensità». Riguarda le passive dei comportamenti con un numero («Danni subiti aumentati») date da una fonte che non è uno status.
18. **Gli avvisi dell'editor non bloccano** (scelta 2396): si può salvare una passiva con una condizione d'uso che cambia i PF massimi, e non avrà mai effetto.

**Limiti noti**

19. ~~I comportamenti concessi da una fonte che non è uno status non agiscono in scontro.~~ **Chiuso dal pacchetto E** ([D112_E.md](archivio/D112_E.md)): agiscono, da qualunque fonte, con la loro condizione d'uso. Restano i limiti scritti in D112_E.md: uno scudo o un salvavita da un titolo valgono una volta per scontro (2411); danno e cura a turno di una passiva scattano solo in scontro (2412); provocazione, legame e «Statistica modificata» da una fonte che non è uno status non fanno nulla (2413); il riflesso (Spine) ignora «Non subisce danni», come prima.
20. **Il Bonus Fortuna non entra in nessun tiro in scontro** (piano §10). Non è cambiato. Domanda 9.
21. **Le creature non hanno abilità del catalogo.** Le passive che uno status concede valgono anche per loro, perché si leggono dalla definizione (scelta 2369). Un'abilità attiva concessa da uno status a una creatura no, come prima.
22. **Tornando indietro dalla `0034` le specializzazioni restano convertite** e il programma di prima le vede senza effetti; dalla `0033` passive e concessioni restano nel catalogo; dalla `0032` si perdono le condizioni d'uso. In produzione non si torna indietro: c'è la copia fatta prima della migrazione.
23. **Uno scontro salvato prima di D112 si carica**, e i dati di prima (`esclusi`, voci `spec:`, `specializzazioni` su uno status) si ignorano (scelta 2337). Uno scontro lasciato a metà riparte con le regole nuove.

**Sul lavoro**

24. **Il test sulle parole c'è anche per il backend** (`tests/test_d112_parole.py`): nessun file di `backend/app` contiene «passiva generale», «passiva di nodo», «passiva di fine ciclo». Nei documenti di `docs/migrazione` quelle parole restano dove raccontano la storia delle decisioni superate.
25. **La modalità dimostrativa del frontend e il mockup statico** non conoscono nulla di D112.
26. **`docs/API.md`** ha una sezione «D112» con ciò che vale adesso; le sezioni più vecchie sono corrette dove dicevano il contrario, e la sezione di D105–D106 è segnata come superata. In più sono state scritte due rotte che mancavano: `GET /api/legami/gettoni` e il simulatore di danno.

## D113–D122

Dettagli in [PIANO_D113.md](archivio/PIANO_D113.md) e nei file dei pacchetti: [D113_A.md](archivio/D113_A.md), [D113_B.md](archivio/D113_B.md), [D113_C.md](archivio/D113_C.md), [D113_D.md](archivio/D113_D.md), [D120_D122.md](archivio/D120_D122.md). Le scelte sono in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md), blocco «D113–D122 (2500–2649)». Le domande «manca un pezzo?» sono in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md), «Dopo D113–D122».

**Da guardare prima di tutto**

1. **Le schermate nuove non sono mai state aperte in un browser.** Editor degli status («Alla scadenza applica», regola di ramo, più genitori), scheda della passiva («Quando applica uno status, aggiunge», il dato dei comportamenti, le eccezioni), lista delle statistiche di titoli, classi, razze e talenti. Le provano solo il controllo dei tipi e i test del frontend.
2. **Cambia il tavolo con D122: uno status e un suo derivato non convivono più**, e nemmeno due derivati dello stesso status, se il loro ramo non dichiara `unibile` = sì. Un capostipite che non dichiara nulla vale «no». Resta il derivato, poi la priorità più alta, poi il nuovo. Sui dati veri non c'è nessun derivato, quindi oggi non cambia nulla; ma ogni derivato che crei d'ora in poi segue questa regola. Se vuoi che convivano, dichiara `unibile` = sì sul capostipite del ramo.
3. **La categoria «forma» è diventata un albero.** «Forma» (id 71) è il capostipite e dichiara `unibile` = no; la colonna `categoria` non c'è più. Le trasformazioni del druido si scrivono come derivati di «Forma». Nessuna meccanica usava ancora `trasforma`.
4. **La nota sulla scheda di Dante**: l'«altro» +25 della Fortuna viene, dice la nota, «dal talento Re dei Giochi». Se il Master gli dà il titolo «Re dei Giochi», il +10 del titolo (riga di `fonte_statistica`, vincolata) si somma a quel +25. Toglierlo o no lo decidi tu sulla scheda.
5. **Il danno «puro» e le resistenze** (comportamento di oggi, non cambiato): nessuna resistenza lo riduce, nemmeno una resistenza «a ogni tipo di danno», né quelle fisse della scheda; ignora anche scudi, blocco e difesa. Le vulnerabilità invece valgono (senza tipo, a ogni tipo o al tipo «puro»), e anche il Marchio. La regola sta in una funzione sola (`tipi_danno.coperto`): se ne vuoi un'altra, si cambia lì.

**Cosa cambia al tavolo**

6. **Lo status agisce di nuovo in proprio** (D113, revisione `0036`): comportamenti e numeri sono scritti sullo status, non più su 30 passive concesse. Sui dati veri le 30 passive nate con la `0033` sono sparite; restano «Re dei Giochi» e «Incantatore». I numeri dei personaggi non cambiano.
7. **«Re dei Giochi»** dà Fortuna +10 e raddoppia il contributo della Fortuna in ogni formula che la legge (Bonus Fortuna ed Evasione), non solo nel Bonus Fortuna. Nessuno ha il titolo nei dati veri.
8. **«All In»** rende integrale il contributo della Fortuna per 60 secondi; alla scadenza arriva da sola la «Sfortuna» per 24 ore (contributo negativo, non dissolvibile). Il Master non riceve più l'avviso di scadenza di «All In».
9. **Il Bonus Fortuna entra nei tiri** (D117): chi ha la Fortuna colpisce di più e fa più critici (Dante: +13,33 sul tiro per colpire). Il critico non va oltre il 75%.
10. **Scudo e salvavita di una passiva** tornano interi quando finisce la sua ricarica; senza ricarica tornano interi dopo ogni uso (prima: una volta per scontro). L'editor avvisa.
11. **Una resistenza, una vulnerabilità o «Statistica modificata» su una passiva senza il loro dato non si salvano**, e se erano scritte prima non agiscono (D121). Nei dati veri non ce n'è nessuna.
12. **Il tetto del 75%** si può cambiare da qualunque fonte (D116); l'editor avvisa.

**Scelte che potresti voler diverse**

13. **«Alla scadenza applica» può indicare lo status stesso** (rivista all'unione, D119): uno status che si riapplica da solo alla scadenza gira finché il Master non lo toglie. Saltando molto tempo in una volta la catena si ferma dopo 100 passaggi (`MAX_SCADENZE`) e il resto non si applica.
14. **Un modificatore sul contributo vale in ogni formula** che legge la statistica (D113 §5). Non c'è un modo per dire «solo nell'Evasione»; se servisse, il pezzo sarebbe un contributo con la derivata indicata.
15. **Un effetto aggiunto (D120) nasce solo quando chi applica lo status sta agendo**, come l'intensità potenziata (D114). Uno status dato a mano dal Master non lo riceve.
16. **I bonus fissi di una fonte non vincolati sono un dono**: restano al personaggio anche se perde la fonte (D113 §3, D80). Quelli vincolati valgono finché ha la fonte.

**Limiti noti**

17. **Una creatura non ha abilità del catalogo**: ciò che uno status le *concede* non agisce su di lei; ciò che lo status *fa da sé* sì.
18. **Gli usi per ricarica di una passiva non si scrivono dall'editor** (scelta 2567): si leggono, ma per cambiarli serve un modificatore.
19. **Tornando indietro** dalla `0036` comportamenti e numeri ripassano su passive concesse (30 passive nuove); dalla `0042` la colonna `categoria` torna con «forma» per ogni capostipite che dichiara `unibile` = no, e si perdono le altre dichiarazioni del ramo e i genitori in più. In produzione non si torna indietro: c'è la copia fatta prima della migrazione.

**Sul lavoro**

20. **Le revisioni `0036`–`0042` non sono mai girate sul database vero** (che è alla `0035`). Provate su copie in sola lettura del database vero e della copia di prima della `0010`: avanti fino alla `0042`, `verifica` pulita, indietro a ogni revisione fino alla `0035` e di nuovo avanti, sempre pulita.
21. **Le descrizioni nel codice delle classi `Status`, `Titolo`, `Talento` e `Concessione`** (`app/models.py`) dicevano ancora com'era con D112: corrette all'unione (solo testo).

## D123–D132

Dettagli nei file dei pacchetti: [D124_D126.md](archivio/D124_D126.md), [D127_D130.md](archivio/D127_D130.md), [D131_D132.md](archivio/D131_D132.md). Le decisioni sono D123–D132 in [DECISIONI.md](DECISIONI.md).

**Da guardare prima di tutto**

1. **Schermate provate nel browser il 27/11** su una copia dei dati veri (porta 8051, account Master di prova solo sulla copia): Gruppi (apri, aggiungi un PNG, salva), «Alla scadenza applica» di All In, tipo di danno obbligatorio su Spine e sul danno a turno di una passiva, «Esce dallo scontro», chiusura dello scontro, riposo del gruppo con i PG proposti. Corretti tre difetti di impaginazione: la riga di «Alla scadenza applica» era illeggibile (menu schiacciati), i comportamenti lunghi nella pagina Abilità allargavano la pagina (scorrimento orizzontale), il nome della creatura in «Scontro al volo» era largo pochi pixel. Provati poi, con dati creati sulla copia: l'avviso di D132 (una passiva che aggiunge «Benedizione», che concede un'abilità) e «Smetti: Aura» in scontro (il paladino e il compagno perdono lo status, il registro lo dice). **Non provato nel browser**: l'editor delle meccaniche.
   - In campo, chi è uscito dallo scontro si vede ancora come gli altri (la scheda dice «uscito» e l'ordine dei turni lo toglie).
2. **«Invulnerabile» non ferma più l'esecuzione** (D130: l'esecuzione non è un danno). Oggi la fermava.
3. **«Spine» ha il tipo `fisico`** (confermato il 27/11): il danno riflesso ora è ridotto dalle resistenze al fisico di chi colpisce. Prima nessuna resistenza lo toccava.
4. **Danno riflesso e quota del legame contano nei totali di danno subìto dello scontro.** Prima no.
5. **Uno status con danno a turno e riflesso usa lo stesso tipo per entrambi** (ha un solo campo tipo di danno).
6. **La Sfortuna ricorda l'origine di All In** (l'abilità e chi l'ha usata), non più «sistema» più lo status All In. La traccia «nata dalla scadenza di All In» resta solo nel registro.

**Aura e gruppo (D124–D126)**

7. Fuori dagli scontri l'aura si riapplica solo quando qualcuno entra nel gruppo o il Master preme «Riapplica le aure»: non quando un PG impara «Aura», né quando il paladino si rialza. In scontro riparte all'inizio dello scontro dopo.
8. Smettere volontariamente una passiva «sempre» dura fino al prossimo inizio di scontro o riallineamento del gruppo. **Manca un pezzo «tienila spenta»?**
9. Se uno è nello scontro e l'altro no, decide il gruppo: l'aura resta su un compagno rimasto in città.
10. Un PG a 0 HP fuori dagli scontri non è «morto» per D124: conta solo la morte della scheda.
11. Chi viene rianimato in scontro non riprende gli status che manteneva. Non c'è un'azione «rientra nello scontro».
12. In un gruppo entrano solo esemplari di creatura già esistenti (nati in uno scontro); la scelta mostra i vivi, al massimo 100.
13. Chi entra in uno scontro dopo l'inizio riceve le passive «sempre» degli altri su ogni lato che quelle passive bersagliano, nemici compresi (è la passiva a dire il bersaglio).
14. Fuori dagli scontri il giocatore non ha un pulsante «smetti di mantenere» (c'è solo l'API); in scontro sì. Le carte dello scontro dicono chi mantiene uno status solo in un suggerimento generico.

**Alla scadenza applica (D131)**

15. «Finché l'origine lo mantiene» quando lo status scaduto non ha un'origine (messo a mano, dal sistema): arriva perenne.
16. Una durata vuota vale la durata suggerita dello status che arriva, letta alla scadenza: cambiare la suggerita cambia ciò che arriva.
17. Le meccaniche delle abilità (`Azione`: turni, stack, valore, `finche_origine`; probabilità sull'effetto) hanno ancora una forma loro. D4 ne vuole una sola per ogni veicolo: convertirle è un lavoro a parte. *Fatto nel pacchetto A del motore (scelte 3304–3307, revisione 0052).*
18. La richiesta vecchia `{status_id, secondi}` per «alla scadenza applica» ora risponde 422: il campo è `durata_s`.

**Sul lavoro**

19. **Le revisioni `0036`–`0045` non sono mai girate sul database vero** (alla `0035`). Provate su copie in sola lettura: avanti fino alla `0045` con «Tutto a posto», andata e ritorno di ogni revisione nuova.
20. **I test girano in parallelo** (`pytest -n auto`, circa 3 minuti e mezzo, prima 51): vedi [docs/TEST.md](../TEST.md). La revisione `0038` è stata resa più veloce: sulla copia dei dati veri dà lo stesso risultato di prima (stesse colonne, chiavi e righe; cambia solo l'ordine dei vincoli).
21. `test_concurrency.py::test_sqlite_concurrent_writes` è fallito una volta su tre in parallelo con un errore di sistema (`OSError`); da solo e nelle altre corse passa. Da tenere d'occhio.
22. `tests/test_migrazioni.py::testa` non è un test: è la funzione `migrations.runner.testa` importata, che pytest raccoglie per il nome.

## D135–D144

Dettagli in [archivio/D137.md](archivio/D137.md) e [archivio/D139_D143.md](archivio/D139_D143.md). Revisione `0046` (devozione).

1. **Un dio può concedere il miracolo di un altro dio.** Oggi è permesso (nessun limite a ciò che una fonte concede, D119). — Risposta: D145
2. **I giocatori possono chiedere una devozione?** Oggi la assegna solo il Master; non c'è un tipo di richiesta. — Risposta: D146
3. **Devozione e favore del dio** (la reputazione della scheda) restano separati. — Risposta: D147
4. **La devozione di un PNG** si gestisce solo dall'archivio PNG del Master, non da Mondo → PNG → Archivio. — Risposta: D148
5. **Una specializzazione rifiutata si riapre** alla scrittura successiva del grado di quell'istanza, da qualunque via (D139). — Risposta: D149
6. **Un insight annullato** che aveva portato un'istanza a X lascia aperta la sua richiesta di specializzazione. — Risposta: D150
7. **«Luce» si trova per nome** (un dominio non ha una chiave stabile); un «Luce» archiviato si dà ancora ai dei nuovi. — Risposta: D152
8. **La richiesta aperta da sola** (D139) è intestata al primo Master per id, non a chi ha agito. — Risposta: D151

## D145–D152

Dettagli in [archivio/D145_D151.md](archivio/D145_D151.md) e [archivio/D152.md](archivio/D152.md). Revisione `0047` (domini ad albero).

1. **La richiesta chiusa da un insight annullato risulta «ritirata»** (D150). D24 riserva «ritirata» alle richieste scritte da un giocatore; qui non decide nessuno, e «respinta» sarebbe sbagliato. — Risposta: D153
2. **Il Master che abbassa a mano un'istanza sotto X** non chiude la sua richiesta di specializzazione: D150 parla solo dell'insight annullato. — Risposta: D154
3. **Il flag «originario» di un dio** (Luxor, Umbranis) ha ancora un senso al tavolo, ora che la discendenza sta nell'albero dei domini? — Risposta: D155
4. **Archiviare un dio** non archivia il suo dominio, e viceversa. — Risposta: D156
5. **Un dio nuovo deriva dal dominio di Luxor** anche se Luxor è archiviato. — Risposta: D157
6. **Nome di partenza** del dominio di un dio nuovo senza nome: «Dominio di <nome del dio>». — Risposta: D158

## Oggetti (D159–D170)

Costruiti in tre pacchetti, revisioni `0049` e `0050`. Dettagli e scelte tecniche in [archivio/OGGETTI_A.md](archivio/OGGETTI_A.md), [archivio/OGGETTI_B.md](archivio/OGGETTI_B.md), [archivio/OGGETTI_C.md](archivio/OGGETTI_C.md). Al riavvio del server gli inventari e le colonne corone e scellini si azzerano (D161, D59).

**Domande per l'autore** — con risposta il 28/11: D171–D181 (lo Scellino a 1/20 resta il seed; gli oggetti di partenza senza difesa né attacco seguono D78). D171–D174, D177, D180 implementate con la revisione `0051` (scelte tecniche 3200–3205 in DECISIONI_TECNICHE); i test di D176 e D179 scritti.

**Domande nate implementando D171–D180** — con risposta il 28/11: D182–D188 (il miracolo come uso, con la Fede di chi lo usa, è implementato; le altre sei confermano il programma):

1. **Un miracolo come uso di un oggetto** non è ammesso: la sua potenza dipende dalla Fede di chi lo invoca, e per un oggetto non è detto di chi sia la Fede (di chi lo usa, o un numero scritto sull'oggetto). Oggi l'uso è un'attiva, una skill o un incantesimo.
2. **Il grado dell'uso vale per ogni abilità**, non solo per gli incantesimi (vuoto = 1, come prima). Un incantesimo lanciato da un oggetto non va mai in overcast: il grado è quello dell'oggetto anche se è sotto il livello di lancio.
3. **Una consegna sola (D173) con un limite scritto**: se il Master scrive sulla concessione di un oggetto un limite di consegne (per esempio 3), vale quello e non 1.
4. **D173 vale anche per le «Statistiche che dà» non vincolate** di un oggetto: una riga «VIT +2, una volta» si dona la prima volta e non a ogni indosso.
5. **I requisiti senza l'oggetto (D177)** tolgono solo ciò che vale finché lo ha (le righe vincolate). Ciò che l'oggetto ha già consegnato per sempre (non vincolato) è del personaggio e conta per i requisiti.
6. **Un bonus scritto nell'editor di un oggetto** nasce vincolato come le altre concessioni di abilità (D172): è una passiva che l'oggetto concede.
7. **A chi si passa (D180)**: a qualunque altro PG, non solo a quelli del gruppo.

1. **La difesa delle armature non cresce più con VIT** (né la difesa magica con INT, né il blocco dello scudo con STR). Le formule non hanno un parametro su cui una riga possa agire: un'armatura dà la sua difesa con un'abilità passiva concessa che somma al valore. Per tenere la crescita servirebbe un parametro nuovo, per esempio «difesa dell'armatura».
2. **Le concessioni di un oggetto sono non vincolate per difetto** (D80): un anello insegna la sua abilità per sempre la prima volta che si indossa. Per gli oggetti forse è meglio proporre «vincolata».
3. **Una concessione non vincolata si consegna di nuovo a ogni volta che si indossa** (come uno status riapplicato, D90), salvo un limite di consegne. Togliere e rimettere un oggetto può quindi ridare ciò che concede.
4. **L'uso di un oggetto è un riferimento a un'abilità attiva del catalogo**, non una meccanica copiata sulla definizione (scelta 3150): si riusano editor, ricariche e motore. Una pergamena per ora non può lanciare un incantesimo del catalogo.
5. **Con un'arma pronta l'attacco base sparisce.** D165 dice solo che senza armi resta l'attacco base.
6. **Due oggetti con lo stesso uso condividono la ricarica**, perché la ricarica è dell'abilità (D86).
7. **I requisiti contano anche il bonus dell'oggetto stesso.**
8. **Un oggetto può non avere categorie** (D6: bastano id e nome).
9. **Le copie si impilano solo con la stessa durabilità attuale.**
10. **Lo Scellino vale 1/20 di corona** (valore di partenza, preso dal vecchio tiro del bottino).
11. **I 12 oggetti dell'equipaggiamento iniziale delle classi** sono nel catalogo senza difesa né attacco finché il Master non scrive le loro abilità.

**Non fatto**

- Le cariche che si ricaricano sull'istanza (D166); lo storico d'uso degli oggetti; la modalità dimostrativa.
- Un'interfaccia per far indossare oggetti a PNG e creature (le rotte ci sono).
- Il wizard della Forgia dà l'oggetto solo a un PG; rimuovere un oggetto non chiede una seconda conferma.
- Le schermate degli oggetti sono state provate nel browser in parte: catalogo, dare, spostare, il wizard (C); dare a Kelvin, indossare un'arma a due mani (occupa le due mani) e toglierla (28/11, su una copia dei dati alla 0050). «Usa» non ancora: nessun oggetto del catalogo ha ancora un uso.

## Già deciso, pacchetto A (motore)

**Con risposta il 29/11: D201–D203. D202 e D203 fatte nel pacchetto D (scelte 3500–3511).**

Domande per l'autore nate implementando D69, D86, D4, D41 e D131. Il programma adotta l'ipotesi scritta.

1. **L'immunità a uno status è un comportamento di un'abilità passiva** (D4, D41, scelta 3303). Al tavolo: «immune al Veleno» si scrive come un'abilità passiva con l'elenco degli status; uno status che rende immuni («Antidoto») lo fa concedendo quella passiva, come ogni status che concede un'abilità (D113). Uno status non porta un'immunità sua. Ipotesi adottata: così, con i pezzi che esistono. Domanda: va bene, o uno status deve poter portare l'immunità da sé?
2. **Fuori da uno scontro agiscono solo le passive di immunità** (scelta 3303). Quando il Master applica uno status a mano o il tempo fa scattare un veleno, il programma guarda le passive del portatore solo per l'immunità; una resistenza data da una passiva, per esempio, non riduce il danno a turno fuori da uno scontro (come prima). Ipotesi adottata: non cambiare il resto. Domanda: fuori dagli scontri devono agire tutte le passive del portatore come in scontro?
3. **Chi è immune e riceve lo status mentre lo ha già addosso** (D4). Se un personaggio avvelenato diventa immune al Veleno, il Veleno che ha addosso resta (nessuno lo toglie) ma non gli fa più danno. Ipotesi adottata: resta, senza effetto sul danno. Domanda: l'immunità deve togliere anche lo status che c'è già?

## Già deciso, pacchetto B (flussi)

**Con risposta il 29/11: D204–D206. D204 fatta nel pacchetto D (revisione 0055, scelte 3520, 3521); D205 (massimi e rigenerazione dalla specie) è da progettare.**

Revisione `0053`. Scelte tecniche 3350–3392 in DECISIONI_TECNICHE; test in `test_pacchetto_b.py` e `test_incanti.py`. Domande per l'autore: **risposte il 01/12** (D229–D232).

1. **Le cariche di un oggetto impilabile** (D166). La carica sta sull'istanza, e copie dello stesso oggetto impilabile stanno in un'istanza sola: una pila di tre bacchette avrebbe un conto solo. Oggi una copia con cariche spese resta in un'istanza a sé, e una parte della pila che passa ad altri porta con sé le cariche spese della pila. Al tavolo: tre bacchette impilate si scaricano insieme. È così, o le cariche vanno contate copia per copia (ogni copia un'istanza)?
2. **Il massimo di una creatura fuori dagli scontri** (D15, D29). Un esemplare non ha statistiche: il programma usa il massimo che lo scontro gli ha scritto (la riga dell'incontro) e, per un esemplare nato prima, il valore attuale. Al tavolo: un lupo ferito che segue il gruppo recupera fino ai PV che aveva nell'incontro. Va bene, o la specie del bestiario dovrebbe avere i suoi massimi?
3. **Una voce del catalogo proposta senza personaggio** (D6). Una specie, una sfera, un contesto o una categoria non si danno a un personaggio: oggi il giocatore li propone «per il catalogo». Prima un giocatore proponeva solo per un suo PG. Al tavolo: un giocatore può proporre al Master una creatura nuova del bestiario. Va bene?
4. **La variante di un miracolo che usa la potenza o infligge danno** resta una meccanica scritta sull'istanza: diventa una fonte quando saranno implementate D199 (la passiva usa la potenza del miracolo in uso) e D200 (il tipo di danno si sceglie scrivendo la variante). Non è una domanda: è ciò che resta da fare, e la revisione che lo farà la convertirà. *Fatto nel pacchetto C (revisione 0054, scelta 3460).*

## Risposte del 29/11 ai punti non decisi (D189–D200)

- «D113–D122», punto 5 (danno puro): D191, come il programma.
- «D123–D132», punto 8 (smettere un'aura): D190, ciò che applica una passiva non si smette. Fatto (pacchetto C).
- «D123–D132», punto 9 (uno in scontro e l'altro no): D192, non sono insieme, più il pezzo «portata». Fatto (pacchetto C).
- «D112», punto 19 (effetto a turno di una passiva fuori scontro): D198, scatta come per gli status. Fatto (pacchetto C).
- Invulnerabile ed esecuzione D189, Fede nelle formule D193 (fatto, pacchetto C), unità di conto D194, richieste D195–D197.
- Domande del pacchetto B sulle varianti dei miracoli: D199 (potenza negli effetti aggiunti) e D200 (tipi di danno ammessi). Fatto (pacchetto C).

## Già deciso, pacchetto C

**Con risposta il 29/11: D207–D213. D208 fatta nel pacchetto D (scelta 3530); D209 è un contratto.**

Revisione `0054`. Scelte tecniche 3450–3481 in DECISIONI_TECNICHE; test in `test_pacchetto_c.py`. Domande per l'autore: **risposte il 01/12** (D229–D232).

1. **Come la formula legge una statistica di chi usa** (D193). Il programma la legge come un moltiplicatore: il valore dell'effetto × coefficiente × statistica («Smite»: 10 × 1 × Fede). Al tavolo: con Fede 0 Smite non fa danno. Non è la scala in percentuale («+N% per punto»), che resta per stack, grado e gli altri. Ipotesi adottata: il moltiplicatore, come dice D113 («moltiplica il danno fisico per il valore di Fede»). Domanda: va bene, o serve anche (o invece) la scala «+N% per punto della statistica»?
2. **Il moltiplicatore della statistica e le basi «arma» e «incantesimo»** (D193). Queste due basi hanno già il loro moltiplicatore (fisico, magico): il programma non permette di aggiungere anche la statistica. Al tavolo: «Smite» si scrive con un valore fisso, un intervallo o dei dadi × Fede, non con «arma × Fede». Domanda: deve poter moltiplicare anche il danno dell'arma?
3. **Il tipo di danno resta quello scritto anche se il dio cambia** (D200). Cambiare il dio di un miracolo il cui tipo di danno il nuovo dio non ammette è rifiutato: il Master cambia insieme il tipo. Prima di D200 il tipo seguiva il dio da solo. Spostare un dominio nell'albero (D152) non ricontrolla i miracoli già scritti. Ipotesi adottata: rifiutare il cambio del dio, lasciare com'è lo spostamento di un dominio. Domanda: va bene, o cambiando il dio il tipo che era il vecchio dominio deve diventare il nuovo?
4. **Quali effetti di una passiva hanno la potenza del miracolo** (D199). La hanno gli effetti che la passiva aggiunge all'azione del miracolo: «al lancio», i rider, gli effetti «dopo un'abilità». Un innesco («quando vieni colpito», «a inizio turno») non è un'aggiunta al miracolo: lì la passiva non ha una potenza e l'effetto vale 0. Ipotesi adottata: così. Domanda: va bene?
5. **Il controllo dei tipi ammessi nelle varianti** (D200) guarda ciò che la variante scrive come aggiunta. Una variante che concede un'abilità già del catalogo (o creata in quel gesto con «nuova») concede un'abilità come le altre e non si ricontrolla. Al tavolo: il Master può dare come variante di un miracolo di Luxor un'abilità che fa danno d'Ombra, se esiste già. Domanda: va bene, o anche quella va limitata ai tipi del dio?
6. **La portata e il bersaglio** (D192). Oggi chi usa un'abilità fuori dagli scontri può scegliere un bersaglio qualsiasi: «insieme» decide solo se ciò che l'abilità mantiene resta. La portata quindi tiene ciò che «Invoca» mantiene sul cavaliere lontano; non limita né apre i bersagli. Ipotesi adottata: così. Domanda: «insieme» deve anche limitare i bersagli (e la portata aprirli)?
7. **Una passiva con una condizione d'uso** (D112) non dà portata e non fa scattare un danno o una cura a turno fuori da un'azione, come non agisce ogni passiva con una condizione d'uso quando il personaggio non sta agendo. Ipotesi adottata: così. Domanda: va bene?

## Già deciso, pacchetto D

**Con risposta il 30/11: D214–D218. Fatte nel pacchetto E (revisione 0056, scelte 3550–3580).**

Revisione `0055`. Scelte tecniche 3500–3540 in DECISIONI_TECNICHE; test in `test_pacchetto_d.py`. Fatte D202, D203, D204, D208; D205 è da progettare, D209 è un contratto. Domande per l'autore: **risposte il 01/12** (D229–D232).

1. **Gli inneschi delle passive fuori dagli scontri** (D202, scelta 3502). Fuori da uno scontro agiscono i comportamenti di tutte le passive (resistenze, riduzioni, immunità, invulnerabilità, scudi, anti-cura, salvavita, «rivelato»), ma non gli effetti a innesco: una passiva «sotto il 30% di vita, cura» o «quando vieni colpito» non scatta per un veleno che morde mentre il tempo passa. Al tavolo: il veleno può portare un PG sotto soglia senza che la sua passiva risponda finché non c'è uno scontro. Ipotesi adottata: gli inneschi solo in scontro. Domanda: anche gli inneschi devono scattare fuori dagli scontri?
2. **Lo scudo di una passiva speso in parte fuori da uno scontro** (scelta 3501). Dentro un passaggio di tempo lo scudo cala scatto dopo scatto; al passaggio dopo è di nuovo intero, come all'inizio di ogni scontro. Il salvavita invece è un uso: salva e fa partire la sua ricarica, che resta. Al tavolo: uno scudo innato da 100 assorbe di nuovo 100 di veleno ogni volta che il Master fa passare il tempo. Ipotesi adottata: così. Domanda: lo scudo speso in parte deve restare speso fra un passaggio di tempo e l'altro?
3. **Un'immunità con una condizione d'uso** (D203, D213, scelta 3511). Vale solo usando l'abilità indicata: fuori da un'azione non toglie lo status che si ha già, e durante l'azione il motore rifiuta gli status nuovi ma non toglie quelli che ci sono. Al tavolo: «immune alla Paura mentre usa Carica» non toglie la Paura che il PG ha già quando carica. Ipotesi adottata: non toglie. Domanda: durante l'azione deve togliere anche lo status che c'è?
4. **Uno status posseduto come tratto** (D203, scelta 3511). Uno status che un titolo concede come tratto non ha un'istanza: diventando immuni non si toglie, resta finché si ha la fonte (il suo danno lo ferma comunque l'immunità, D41). Ipotesi adottata: resta. Domanda: va bene?
5. **Le cariche di una pila divisa** (D204, scelte 3520, 3521). Dare le cariche a un oggetto che si impilava divide la pila in copie da 1, e ogni copia parte con le cariche spese e la ricarica della pila (come faceva una parte della pila che passava ad altri). Al tavolo: tre fiale impilate con una carica spesa diventano tre fiale con una carica spesa ciascuna. Ipotesi adottata: così (nessuna carica regalata). Domanda: le copie devono invece partire piene?
6. **Lo status consegnato da una concessione si somma a quello che si ha** (D202, scelta 3503). Passando dalle regole di ogni applicazione, uno status che il portatore ha già si somma alla sua istanza (stack, durata più lunga) invece di nascere a parte, e uno status archiviato non si consegna più. Non è una domanda: è la conseguenza di D202, segnata perché al tavolo cambia («Morso del serpente» su un PG già avvelenato aggiunge uno stack al suo Veleno).

## Già deciso, pacchetto E

**Con risposta il 30/11: D219–D221. Fatte nel pacchetto F (revisione 0057, scelte 3600–3642), con il punto 4.**

Revisione `0056`. Scelte tecniche 3550–3580 in DECISIONI_TECNICHE; test in `test_pacchetto_e.py`. Fatte D214, D215, D216, D218; D217 è una conferma, provata da un test. Domande per l'autore: **risposte il 01/12** (D229–D232).

1. **Lo scudo speso fuori e gli scontri** (D215, scelta 3556). D215 parla di ciò che si consuma fuori dagli scontri. Uno scontro comincia ancora con lo scudo della passiva intero, e ciò che spende in parte non resta dopo; lo scudo speso fuori resta scritto e vale di nuovo appena lo scontro finisce. Al tavolo: un PG con lo scudo innato mezzo consumato dal veleno entra in uno scontro con lo scudo intero. Ipotesi adottata: gli scontri come prima. Domanda: uno scontro deve cominciare con lo scudo speso fuori, e ciò che spende in parte deve restare dopo?
2. **«Quando colpisci» e il proprio veleno fuori dagli scontri** (D214, scelta 3552). Chi ha causato uno status che scatta è «chi colpisce»; fuori dagli scontri non è lì (e in scontro può non esserci), e il motore conta il portatore stesso. Al tavolo: il «quando colpisci» di un PG scatta quando il veleno che ha addosso lo morde, e gli effetti di un innesco rivolti a «chi ti ha colpito» non hanno un nemico e non agiscono. Ipotesi adottata: come il motore in scontro. Domanda: senza chi lo ha causato, lo scatto di uno status deve far scattare solo «quando vieni colpito»?
3. **Gli inneschi «a inizio turno» e «a fine turno» fuori dagli scontri** (D214). Fuori dagli scontri il tempo scorre a turni di 6 secondi per i danni e le cure a turno (D48, D198), ma gli inneschi «a inizio turno» e «a fine turno» di una passiva (una cura, uno status che si applica) non scattano: sono il turno del combattente, che fuori dagli scontri non c'è. Al tavolo: «a inizio turno recupera 5 HP» cura solo in scontro; «rigenera 5 a turno» scritto come cura a turno cura anche fuori. Ipotesi adottata: così. Domanda: anche quegli inneschi devono scattare a ogni turno di tempo che passa fuori dagli scontri?
4. **Uno status che è un tratto fuori dagli scontri** (osservato implementando D217). Lo stato di lavoro fuori dagli scontri porta gli status che il portatore ha come istanze, non quelli che ha come tratto (sono calcolati dalle concessioni, scelta 3511): un tratto con un danno o una cura a turno non scatta fuori dagli scontri, e un suo comportamento (una resistenza data da uno status tratto) non agisce lì. In scontro sì. Non è una regola nuova: è ciò che il programma non fa ancora (D48, D202), segnato in REGOLE «tempo e durate», «Da fare nel programma». **Fatto nel pacchetto F** (scelte 3630, 3631).

## Già deciso, pacchetto F

**Con risposta il 30/11: D222 e D223, entrambe confermano il programma.**

Revisione `0057`. Scelte tecniche 3600–3642 in DECISIONI_TECNICHE; test in `test_pacchetto_f.py` e in `frontend/tests/riposo.test.ts`. Fatte D219, D220; D221 è una conferma, provata da un test; fatti i punti di REGOLE «tempo e durate», «Da fare nel programma» (un innesco fuori dagli scontri cambia ogni risorsa e legge le statistiche di combattimento; un tratto scatta e agisce fuori dagli scontri; le righe degli inneschi tornano con «Il tempo passa»). Domande per l'autore: **risposte il 01/12** (D229–D232).

1. **«Quando uccidi» e lo status senza autore** (D220, scelta 3611). D220 dice che senza un autore il portatore non conta come chi colpisce, e nomina «quando colpisci». Il programma tratta allo stesso modo «quando uccidi»: se il Veleno dato dal Master porta il PG a zero, il suo «quando uccidi» non scatta (scattano «quando muore» e gli inneschi degli alleati). Al tavolo: un PG con «quando uccidi: cura 20» non si cura morendo del proprio veleno. Ipotesi adottata: così. Domanda: va bene?
2. **Lo stesso status applicato a chi lo ha come tratto** (scelta 3631). Ora che i tratti valgono fuori dagli scontri, il Veleno che il Master dà a un PG che ha già il Veleno come tratto (da un titolo) nasce come istanza a parte, accanto al tratto: il PG ha due Veleni, e mordono tutti e due. Era già così fuori dagli scontri; in scontro invece lo status applicato si sommava al tratto e si perdeva (il tratto non ha una riga). Al tavolo: «Maledetto» (Veleno 10 come tratto) più un Veleno 5 a mano = 15 a turno, con la durata del secondo. Ipotesi adottata: due istanze. Domanda: va bene, o lo status applicato deve sommarsi al tratto (e allora con quale durata, visto che il tratto non ne ha)?

Da sapere, senza domanda:

- ~~**«Usa abilità» dalla plancia** (scelta 3601) non legge e non salva lo scudo che le passive hanno speso.~~ Chiuso dal nucleo del motore (scelta 3668).
- **In scontro l'autore di uno status letto dalle tabelle** (scelta 3610) ora si riconosce anche quando è nello scontro (un PG che ha avvelenato un altro PG prima dello scontro): il suo «quando colpisci» e il suo furto di vita scattano al morso, come per uno status applicato nello scontro.
- **Nessuna schermata è stata aperta in un browser.** La riga «inneschi» della finestra «Il tempo passa» (con il dettaglio nel tooltip) e le righe degli inneschi nel messaggio del riposo sono provate dal controllo dei tipi e dai test del frontend, non a mano.

## Nucleo del motore (D224–D232)

Il piano in [NUCLEO_MOTORE.md](NUCLEO_MOTORE.md). Revisione `0058`. Scelte tecniche 3650–3669 in DECISIONI_TECNICHE; test in `test_portatore_motore.py`, `test_gesto.py`, `test_d224_d228.py`, `test_rettifiche.py`, `test_simulatore.py` e `frontend/tests/gesto.test.ts`. Fatte D224 (il gesto unico, stima e applica, la lista delle entità; il Simulatore è la stima), D225 (la rettifica del Master; via «Danno», «Cura», «Spendi»), D226, D227, D228. Chiusa la scelta 3601 (lo scudo dalla plancia). Domande per l'autore: **risposte il 01/12** (D229–D232).

1. **Una ricarica a turni dura N turni anche in scontro, contando quello in cui si usa** (risposta tecnica 7, scelta 3652). Scritta dagli usi contati, una ricarica di 2 turni è 12 secondi e scala alla fine di ogni turno di chi l'ha usata: usata al turno 1, al turno 2 dello stesso PG è ancora in ricarica, al turno 3 è pronta. Prima, nello scontro, lo stato contava un turno in più (pronta al turno 4). Fuori dagli scontri era già così. Ipotesi adottata: così, la stessa regola dentro e fuori. Domanda: va bene, o «2 turni di ricarica» vuol dire «salta 2 turni»? **Risposta: così (D229).**
2. **Uno scontro strutturato nuovo comincia senza ricariche a turni** (scelta 3660). Con D226 lo scontro rilegge le ricariche della scheda; prima non entravano nello scontro. Al «Avvia scontro» il programma svuota le ricariche a turni di chi entra, come «Nuovo scontro» sulla plancia (le lunghe restano). Chi entra a scontro aperto le tiene. Al tavolo: una skill usata dalla plancia prima che il Master avvii lo scontro è pronta all'inizio dello scontro. Ipotesi adottata: così. Domanda: va bene, o lo scontro deve cominciare con le ricariche a turni che ci sono? **Risposta: le tiene (D230); fatto.**
3. **Che cosa vede un giocatore nella lista delle entità** (scelta 3655). D224: «un giocatore vede la lista del suo PG e agisce con lui». Il programma gli fa usare i suoi PG, e come bersagli i PG e gli esemplari di creature al tavolo, non i PNG. Al tavolo: un giocatore non può colpire un PNG da «Usa abilità» (lo fa il Master, facendo agire il PG). Ipotesi adottata: così. Domanda: i PNG vanno fra i bersagli del giocatore? **Risposta: sì, con il solo nome (D231); fatto.**
4. **«Annulla» toglie anche una ricarica nata fuori dopo l'azione** (scelta 3663). La foto delle tabelle è presa prima dell'azione: annullando, le ricariche tornano come allora, anche quella di un'abilità usata dalla plancia fra l'azione e l'«Annulla». Le copie di oggetti arrivate dopo invece restano. Ipotesi adottata: così (è raro). Domanda: va bene? **Risposta: così (D232).**

Da sapere, senza domanda:

- **La creatura dell'incontro della Forgia non è più un bersaglio di «Usa abilità»** (scelta 3659): i bersagli sono esemplari salvati. ~~**Non fatto:** creare gli esemplari quando il Master preme «Avvia» sulla Forgia.~~ **Fatto con D234** (vedi «Esemplari dell'incontro»).
- **I PNG entrano negli scontri** dal programma (`png` in avvio e in «aggiungi»), ma **l'interfaccia per sceglierli non è fatta**: oggi si aggiungono solo dalle rotte.
- **«Usa abilità» sulla plancia ora offre anche l'attacco base e gli usi degli oggetti** (prima solo le abilità del catalogo): sono abilità di chi agisce come le altre (D224). La rotta di prima (`/api/characters/{id}/abilita`) le esclude ancora. L'«Usa» dell'inventario resta com'era, sopra la stessa operazione.
- **Un PNG senza punti vita** è «a terra» nel motore (scelta 3669): per farlo agire o colpirlo il Master gli dà la risorsa.
- **Nessuna schermata è stata aperta in un browser.** La plancia del giocatore (senza ± e «Danno/Cura/Spendi», con la rettifica per il Master), la plancia del Master (rettifica e «Usa abilità» con chi agisce), il Simulatore e «Usa abilità» con più bersagli sono provati dal controllo dei tipi e dai test del frontend, non a mano.

## Missioni (D244–D255), passo 1

Revisione `0060`. Scelte tecniche 3850–3881 in DECISIONI_TECNICHE; codice in `app/missioni.py` e `routers/missioni.py`; regole in [REGOLE/missioni.md](REGOLE/missioni.md); test in `test_missioni.py`. Solo il programma: le schermate sono i passi 2 e 3.

Che cosa cambia al tavolo:

- **Le quest di prima spariscono** (D59): la tab «Quest» della scheda, la tabella «Quest aperte» dell'Area Master e il pannello «Quest aperte» della plancia non ci sono più, e i dati non si convertono (restano nella copia del database fatta dalla migrazione). Le missioni nuove esistono solo dalle rotte finché non arrivano le schermate.
- **Il tempo che passa fa scorrere le scadenze delle missioni** dei titolari per cui passa (una volta per passaggio, anche se passano in sei).
- **Il diario allega una missione per id**, fra quelle che il PG conosce; una quest allegata per nome prima resta com'era.
- **Il gruppo ha un capogruppo** (D251), scelto dal Master fra i membri.
- **Il giocatore propone una missione** con una richiesta (D254); il Master la accetta dalla finestra delle richieste come ogni decisione.

Domande per l'autore (con l'ipotesi adottata): **risposte il 01/12** (D256–D266; D267 è nuova). Vedi «Missioni, passo 1b».

1. **I limiti e il fallimento** (scelta 3856). Ipotesi adottata: «quante partecipazioni si possono chiudere» conta solo le chiusure con un finale che non è un fallimento (chi fugge dalla taglia la lascia agli altri); «quante volte lo stesso titolare» conta tutte le sue partecipazioni, anche fallite (la chiamata alle armi non si rifà). Domanda: va bene così, o il fallimento conta (o non conta) in tutti e due? **Risposta: così (D256).**
2. **Obiettivi e finali per partecipazione** (scelta 3854). Ipotesi adottata: quelli della definizione sono un modello che si copia all'apertura; poi ogni partecipazione ha i suoi, e ciò che il Master aggiunge in corso d'opera vale solo per quella. Domanda: un obiettivo aggiunto alla definizione dopo deve arrivare anche alle partecipazioni già aperte? **Risposta: no, solo alle nuove (D260).**
3. **Chiudere non è automatico** (scelta 3858). Ipotesi adottata: spuntare l'ultima condizione rende il finale «pronto», ma chiude il Master, perché alla chiusura sceglie le ricompense vere (D252). Domanda: va bene, o le condizioni spuntate devono chiudere da sole (e le ricompense si scelgono dopo)? **Risposta: così (D257).**
4. **Il conteggio non spunta** (scelta 3859). Ipotesi adottata: «3 di 3 pelli» non spunta l'obiettivo da solo; lo spunta il Master. Domanda: arrivare al totale deve spuntarlo? **Risposta: sì, e il Master può togliere la spunta (D258); fatto.**
5. **Quale tempo conta per una missione** (scelte 3864, 3865). Ipotesi adottata: non c'è un orologio di gioco unico; la scadenza scala quando il tempo passa per il titolare (il PG, o uno qualsiasi dei membri del gruppo), una volta per passaggio. I turni dello scontro strutturato non la scalano (il motore non passa da `avanza_tempo`); la fine turno sulla scheda sì, 6 secondi per ogni PG che la preme. Domanda: serve un orologio di gioco della campagna (un solo «adesso» per tutti), o va bene il tempo per portatore? **Risposta: un orologio unico della campagna; il calendario è un contratto (D261); fatto.**
6. **D253, le concessioni temporanee** (scelta 3875): **non fatto**. Le concessioni hanno per fonte una voce del catalogo, e una missione non lo è. Due strade: (a) la missione diventa anche una voce del catalogo (tipo `missione`): concessioni, editor delle fonti e «vincolata = finché la missione è aperta» vengono gratis, ma il titolo diventa unico nel catalogo e la missione compare nelle ricerche del catalogo (va nascosta ai giocatori, D250); (b) le concessioni accettano una fonte fuori dal catalogo (una colonna `missione_id` accanto a `fonte_id`): niente titolo unico, ma tocca il modulo delle concessioni in molti punti. Ipotesi: nessuna delle due finché non decidi; oggi il programma sa già chi detiene una missione aperta. Nel frattempo il Master dà uno status a mano ai partecipanti. Domanda: (a), (b) o un'altra? **Risposta: (b), una fonte fuori dal catalogo (D264); fatto, con D253.**
7. **Le ricompense vere non si danno da sole** (scelta 3874). Ipotesi adottata: il Master le registra alla chiusura (per la valutazione) e le dà con le rotte che ci sono (un oggetto, un titolo, un talento…). Domanda: alla chiusura il programma deve anche consegnarle (le voci del catalogo per ciascuno di chi incassa, quelle «una sola» al capogruppo)? **Risposta: sì (D262); fatto.**
8. **Il committente PG che «muore»** (scelta 3863). Ipotesi adottata: un PNG è morto quando la sua scheda lo dice; un PG nel programma non muore per sempre (la morte è un esito con i suoi status), quindi l'avviso nasce solo se il PG viene eliminato. Domanda: serve un «morto per sempre» per i PG? **Risposta: no, per ora; è un contratto (D265).**
9. **Eliminare il titolare o la missione** (scelte 3855, 3880). Ipotesi adottata: eliminato un PG o un gruppo, le sue partecipazioni (anche chiuse, con i resoconti) se ne vanno con lui; eliminata una missione, se ne vanno le sue partecipazioni. Domanda: le partecipazioni chiuse vanno tenute come storia (il titolare diventa «non c'è più»)? **Risposta: sì (D263); fatto.**
10. **La missione successiva si apre da sola** (scelta 3861). Ipotesi adottata: chiudendo con un finale che apre una missione, la successiva si apre per lo stesso titolare. Domanda: va bene, o il Master deve confermarla? **Risposta: la conferma il Master (D259); fatto.**
11. **Missione pubblica** (D250). Ipotesi adottata: un flag `pubblica` = la conoscono tutti i PG (una taglia affissa), con le eccezioni per singolo PG («tutti tranne lui»). Domanda: basta, o serve «la conoscono i membri di un gruppo / di una gilda»? **Risposta: anche a un gruppo; domani gilde e regni (D266); fatto.**

Da sapere, senza domanda:

- **Nessuna schermata nuova**: le missioni si provano dalle rotte e dai test (`test_missioni.py`). Il frontend compila e i suoi test passano; nessuna schermata è stata aperta in un browser.
- **Il capogruppo** è un segno sul membro, non una colonna del gruppo (scelta 3870): uno solo per gruppo, garantito dal database.
- **Gilde, regni e luoghi** non esistono ancora: titolare, committente e allegati hanno il loro posto pronto nei vincoli (una colonna in più quando arrivano).

## Missioni, passo 1b (D256–D267)

Revisione `0061`. Scelte tecniche 3882–3897 in DECISIONI_TECNICHE; codice in `app/missioni.py`, `app/concessioni.py` (le fonti fuori dal catalogo), `app/tempo.py` (l'orologio), `app/richieste_catalogo.py` (`dai_voce`); regole in [REGOLE/missioni.md](REGOLE/missioni.md), [REGOLE/fonti_e_concessioni.md](REGOLE/fonti_e_concessioni.md) e [REGOLE/tempo_e_durate.md](REGOLE/tempo_e_durate.md); test in `test_missioni_1b.py` (e `test_missioni.py`, con i test riscritti). Solo il programma: le schermate sono i passi 2 e 3.

Che cosa cambia al tavolo:

- **«3 di 3» spunta l'obiettivo** (D258); il Master toglie la spunta se serve.
- **La missione successiva non si apre più da sola** (D259): chiusa la missione, il Master trova l'avviso «è pronta la missione successiva» e la apre (anche dopo averla ritoccata) o la scarta.
- **C'è un orologio della campagna** (D261), che parte da 0. Avanza con «Il tempo passa» e il «Riposo del gruppo», con il «Turno successivo» di un incontro (6 secondi) e con ogni round dello scontro strutturato (6 secondi). La fine turno sulla plancia di un PG non lo muove. Le scadenze delle missioni sono ore di quell'orologio, uguali per tutti: prima scalavano solo con il tempo dei titolari.
- **Le ricompense arrivano davvero** (D262): chiudendo, l'oggetto, il titolo, il talento, lo status o l'abilità scelti vanno ai PG di chi incassa, o al capogruppo se sono «una sola». Un testo resta un testo.
- **Eliminare un PG, un gruppo o una missione non cancella più la storia** (D263): le partecipazioni chiuse restano con i nomi di allora.
- **Una missione aperta può dare passive e status** (D253, D264) ai suoi titolari, finché è aperta.
- **Una missione si fa conoscere a un gruppo** (D266).
- **Un giocatore può condividere una missione** (D267) con il PG di un altro giocatore, che la accetta o la rifiuta.

Scelte che cambiano qualcosa al tavolo (con l'ipotesi adottata): **risposte il 01/12** (D268–D274). Vedi «Missioni, passo 1c».

1. **Chi muove l'orologio** (scelta 3885). Ipotesi adottata: lo muove chi tiene il tempo del tavolo (il Master con «Il tempo passa» e il riposo, l'incontro, lo scontro a ogni round); la fine turno sulla plancia no, perché è il turno di un solo PG e sei giocatori che la premono farebbero passare 36 secondi al mondo invece di 6. «Il tempo passa» lo muove sempre, anche se il Master lo fa passare per un solo PG. Domanda: serve un «Il tempo passa» per qualcuno che non muove il mondo (un PG che resta indietro, un ricordo)? **Risposta: sì, il Master sceglie se il tempo passa per il mondo o solo per chi ha scelto (D268); fatto.**
2. **L'orologio parte da 0 e non si regola** (scelta 3885). Ipotesi adottata: nessuna rotta per metterlo a un'ora («la campagna comincia al giorno 120»); avanza e basta. Domanda: va bene finché non c'è il calendario? **Risposta: parte dall'apertura dell'MMO, oggi al giorno 100, e il Master lo regola con un avviso sulle scadenze (D269); fatto.**
3. **Lo scontro conta i round, non i turni** (scelta 3885). Ipotesi adottata: 6 secondi al mondo per ogni round passato; «Annulla» non riporta indietro l'orologio. Domanda: va bene? **Risposta: sì, e «Annulla» riporta indietro anche l'orologio (D270); fatto.**
4. **Le ricompense ai PG** (scelta 3889). Ipotesi adottata: le voci del catalogo si danno ai PG di chi incassa; un PNG o un esemplare del gruppo ha solo una nota. «Una sola» va al capogruppo solo se è un PG; un gruppo senza capogruppo PG non chiude con una ricompensa «una sola» con una voce (409). Domanda: un PNG del party deve ricevere le ricompense (un oggetto sì, un titolo no)? **Risposta: no, le missioni sono degli immortali (D271): un PNG del mondo non incassa; il PNG immortale è un contratto; fatto.**
5. **Che cosa arriva** (scelta 3889). Ipotesi adottata: la stessa strada di una richiesta di voce accettata: un'abilità al grado I, uno status senza durata (perenne), un oggetto con la quantità scritta, un titolo o un talento una volta. Ciò che non si può dare (il PG ha già quel titolo) resta registrato con il motivo, e la chiusura va avanti. Domanda: uno status dato come ricompensa deve avere una durata (quella suggerita dallo status)? **Risposta: sì, la durata suggerita dallo status o quella della ricompensa (D272); fatto.**
6. **Ciò che una missione concede è uguale per tutte le sue partecipazioni** (scelta 3892). Ipotesi adottata: le concessioni stanno sulla definizione; non si dà una passiva a una sola partecipazione. Domanda: serve per partecipazione? **Risposta: sulla missione o su una partecipazione sola (D273); fatto.**
7. **Condividere: che cosa si copia** (scelta 3895). Ipotesi adottata: la partecipazione nuova copia quella di chi condivide (non il modello), con tutti gli obiettivi e i finali; quelli che chi condivide non conosce arrivano come segreti non rivelati (il Master li vede e li rivela quando vuole), invece di mancare del tutto; il progresso si rifà (niente spunte, conteggi a zero); le scadenze sono le stesse ore dell'orologio. Domanda: il progresso va copiato (l'altro entra a metà dell'opera)? I segreti vanno tolti del tutto? **Risposta: chi condivide sceglie se copiare il progresso; un segreto è solo una questione di accesso (D274); fatto.**
8. **Condividere: con chi** (scelta 3895). Ipotesi adottata: solo con il PG di un altro giocatore, che riceve una sua partecipazione da PG (anche se chi condivide la tiene con il gruppo); chi la tiene già non la riceve. L'offerta mostra il titolo, la rarità e la descrizione (chi la offre le conosce); il resto lo vede solo accettando. Domanda: si condivide anche con un gruppo, o con un PG dello stesso giocatore? **Risposta: con il PG di un altro giocatore o con un gruppo, e condivide anche il committente; PNG immortale e regno sono contratti (D274); fatto.**
9. **La storia di una missione eliminata** (scelta 3890). Ipotesi adottata: le chiuse restano, ma le vede solo il Master (`storico`); il giocatore le ritroverà con il diario (passo 3). Domanda: va bene? **Risposta (dell'autore, senza decisione): il giocatore rilegge le sue chiuse, con ciò che conosceva (scelta 3906); fatto.**

Da sapere, senza domanda:

- **I test del passo 1 riscritti** (lo dicono nel loro testo): il conteggio pieno ora spunta (D258); la catena ora propone la successiva (D259); il tempo delle scadenze ora è l'orologio della campagna, uguale per tutti (D261: i due test di D248); il resoconto ora registra le consegne (D262).
- **D265 è un contratto**: i punti in cui la morte definitiva entrerà sono scritti nella scelta 3893; nessun codice.
- **I dati veri**: la migrazione porta le scadenze e il tempo impiegato sull'orologio fermo a 0, senza cambiarli.
- **Nessuna schermata nuova**: tutto si prova dalle rotte e dai test. Il frontend compila e i suoi test passano; nessuna schermata è stata aperta in un browser.

## Missioni, passo 1c (D268–D274)

Revisioni `0062` (solo dati: l'orologio al giorno 100) e `0063`. Scelte tecniche 3898–3909 in DECISIONI_TECNICHE; codice in `app/missioni.py`, `app/tempo.py`, `routers/tempo.py` (regolare l'orologio), `routers/scontri.py` («Annulla»), `routers/forge.py` (il riposo), `app/richieste_catalogo.py` (la durata di uno status dato); regole in [REGOLE/missioni.md](REGOLE/missioni.md), [REGOLE/tempo_e_durate.md](REGOLE/tempo_e_durate.md), [REGOLE/fonti_e_concessioni.md](REGOLE/fonti_e_concessioni.md) e [REGOLE/richieste.md](REGOLE/richieste.md); test in `test_missioni_1c.py` (e i test riscritti di `test_missioni.py`, `test_missioni_1b.py`, `test_d80_d82.py`). Solo il programma: le schermate sono i passi 2 e 3.

Che cosa cambia al tavolo:

- **Il tempo per qualcuno senza muovere il mondo** (D268): «Il tempo passa» e il «Riposo del gruppo» hanno la scelta «muove l'orologio» (di partenza sì, come prima). Il «Turno successivo» di un incontro e i round dello scontro muovono sempre il mondo.
- **L'orologio parte dall'apertura dell'MMO** (D269): la campagna è al giorno 100. Sui dati veri la revisione 0062 porta l'orologio fermo a 0 al giorno 100, e con lui le ore delle missioni (scadenze e tempo impiegato non cambiano).
- **Il Master regola l'orologio** (D269), avanti o indietro, con un'anteprima e un avviso: le scadenze che il cambio attraversa scadono (avanti) o si riaprono (indietro).
- **«Annulla» dello scontro riporta indietro l'orologio** (D270) del tempo che l'azione annullata aveva fatto passare, e il finale scaduto in quel round si riapre.
- **Le missioni sono degli immortali** (D271): un PNG membro del gruppo titolare non incassa più (non compare fra chi incassa) e **non riceve più ciò che la missione concede** (prima lo riceveva, scelta 3892).
- **Uno status dato dura quanto dice lo status** (D272): una ricompensa-status ha la durata suggerita dallo status del catalogo o quella scritta nella ricompensa. **Anche una richiesta accettata che dà uno status** (la richiesta di una voce del catalogo) ora dà la durata suggerita: prima era perenne.
- **Una concessione per una sola partecipazione** (D273): il Master dà una passiva o uno status solo a chi ha scoperto il segreto; vale finché quella partecipazione è aperta.
- **Condividere** (D274): condivide anche il committente PG; chi condivide sceglie se dare il suo progresso; si condivide anche con un gruppo. **Il committente PG vede la missione e la partecipazione che giudica** (ciò che non è segreto), come un titolare ma senza poterla toccare: prima non la vedeva.
- **Il giocatore rilegge le sue partecipazioni chiuse** di una missione eliminata (scelta 3906), con ciò che conosceva.

Scelte che cambiano qualcosa al tavolo, e domande nuove (con l'ipotesi adottata):

1. **Tornare indietro riapre** (scelta 3898). Ipotesi adottata: l'orologio che va indietro (il Master lo regola, «Annulla») riapre i finali scaduti la cui ora torna nel futuro, con l'avviso da rivedere; solo nelle partecipazioni aperte: un finale raggiunto o una partecipazione chiusa dal Master (anche con un fallimento dopo la scadenza) restano come sono. Domanda: va bene, o tornare indietro non deve riaprire nulla da solo (solo l'avviso, e il Master riapre a mano)? *Risposta: D276, va bene così: si riapre da solo (test `test_d276_…`).*
2. **Regolare l'orologio non è tempo vissuto** (scelta 3902). Ipotesi adottata: il Master che mette l'orologio a un'ora corregge l'ora del mondo; nessuno rigenera, nessuno status scala, nessuna ricarica torna. Per far vivere il tempo resta «Il tempo passa». Domanda: va bene? *Risposta: D276, l'ipotesi resta com'è.*
3. **«Annulla» toglie solo il tempo dello scontro** (scelta 3899). Ipotesi adottata: annullare un'azione toglie i secondi che quell'azione aveva fatto passare (6 per round), non riporta l'orologio a un'ora fissa: il tempo che il Master ha fatto passare fuori dallo scontro nel frattempo resta. La storia dello scontro tiene le ultime 10 azioni: il tempo delle azioni uscite dalla storia resta passato. Domanda: va bene? *Risposta: D277, va bene così (test `test_d277_…`).*
4. **Il committente vede ciò che giudica** (scelta 3903). Ipotesi adottata: il PG committente di un finale conosce la missione e, della partecipazione che giudica, ciò che non è segreto (spunte e conteggi compresi), come un titolare; non tocca nulla e non incassa. È l'accesso che gli serve per condividerla (D274). Domanda: va bene, o deve vedere solo la missione e non il progresso? *Risposta: D279, no: vede solo i report che il titolare gli manda (scelte 3939–3941).*
5. **Il committente condivide il progresso di chi giudica** (scelta 3903). Ipotesi adottata: il committente condivide una partecipazione che giudica; «con il progresso» copia le spunte di quella. Domanda: va bene? *Risposta: D279: condivide il progresso dell'ultimo report ricevuto; senza, da capo (scelta 3941).*
6. **Chi accetta per un gruppo** (scelta 3903). Ipotesi adottata: un'offerta a un gruppo la accetta o la rifiuta un qualsiasi giocatore che ha un PG nel gruppo (o il Master). Domanda: solo il capogruppo? *Risposta: D278, il capogruppo; senza capogruppo qualunque membro (scelta 3938).*
7. **Un segreto che chi condivide conosce** (scelta 3903). Ipotesi adottata: arriva segreto e rivelato (chi riceve lo conosce, e nel resoconto resta un segreto rivelato); uno che non conosce arriva segreto e non rivelato. Prima il primo arrivava come un obiettivo normale. Domanda: va bene? *Risposta: D276, l'ipotesi resta com'è.*
8. **«Finché l'origine lo mantiene» come ricompensa** (scelta 3905). Ipotesi adottata: uno status la cui durata suggerita è «finché l'origine lo mantiene», dato come ricompensa o da una richiesta, non ha chi lo mantenga: resta addosso finché il Master non lo toglie, con una nota. Domanda: va bene, o la ricompensa deve dire una durata (e senza è rifiutata)? *Risposta: D284: come ricompensa si chiede una durata, senza è rifiutata (scelta 3946); la richiesta di una voce resta com'era.*
9. **I PNG del gruppo e le concessioni** (scelta 3904). Ipotesi adottata: con D271 un PNG membro del gruppo titolare non riceve ciò che la missione (o la partecipazione) concede; resta nell'istantanea dei membri, come storia. Domanda: va bene anche per le concessioni, oltre che per le ricompense? *Risposta: D276, l'ipotesi resta com'è (D271).*

Da sapere, senza domanda:

- **I test riscritti** (lo dicono nel loro testo o nel commento): le ore delle scadenze e dell'orologio partono dal giorno 100 (`test_missioni.py`, test di D248; `test_missioni_1b.py`, test di D261 e D267: solo i numeri); un segreto condiviso che chi condivide conosce ora arriva segreto e rivelato (test di D267); le fonti registrate comprendono la partecipazione (`test_d80_d82.py`).
- **Contratti** (nessun codice, il posto è pronto): il PNG immortale (D271: `missioni.immortale`, e una colonna dell'offerta), il regno come destinatario di una condivisione (D274: `missioni.DESTINATARI`). Scelte 3903 e 3904.
- **I dati veri**: la 0062 sposta l'orologio e le ore delle missioni solo se l'orologio è ancora a 0; tornando indietro le rimette a 0 solo se nessuno ha toccato l'orologio. La 0063 non converte dati.
- **Nessuna schermata nuova**: tutto si prova dalle rotte e dai test. Il frontend compila e i suoi test passano; nessuna schermata è stata aperta in un browser.

## Missioni, passo 2 (schermate del Master)

Nessuna revisione; una rotta nuova, `GET /api/missioni/voci` (scelta 3910). Scelte tecniche 3910–3925 in DECISIONI_TECNICHE; codice in `frontend/src/api/missioni.ts`, `frontend/src/lib/missioni.ts`, `frontend/src/components/missioni/` (`Pezzi.tsx`, `Promemoria.tsx`), `frontend/src/pages/Missioni.tsx`, e ritocchi a `Plancia.tsx`, `TempoWin.tsx`, `catalogo/Gruppi.tsx`, `DecisioneBox.tsx`; test in `frontend/tests/missioni.test.ts` e `backend/tests/test_missioni_2.py`. Nessuna regola cambia.

Che cosa cambia al tavolo:

- **Il promemoria sulla plancia** (D255): una finestra «Missioni» in cima alla colonna di destra. Una riga per partecipazione aperta (titolo, titolare, rarità, obiettivi fatti, «pronto» se un finale si può chiudere); cliccata si apre sugli obiettivi (spunta, «−/+» del conteggio, «Rivela» per i segreti, «Aggiungi» per uno nuovo) e sui finali (aperto, pronto, scaduto, raggiunto; quanto manca alla scadenza; il dettaglio nel tooltip), con «Chiudi» sul finale pronto e «+ Finale». Sopra, gli avvisi: «nessun finale aperto» in rosso, la missione successiva con «Apri / Scarta / Ritocca», il finale scaduto con «Visto». Si aggiorna da solo ogni 15 secondi. Sul telefono sta nella sezione «Altro», che ha il pallino quando c'è un avviso evidente.
- **L'orologio della campagna** sta nell'intestazione del promemoria, «Giorno 100 · 08:00» (giorni dall'apertura dell'MMO). Cliccato si regola: giorno e ora, «Anteprima» dice le scadenze che il cambio attraversa («scade» / «si riapre»), «Conferma» lo cambia.
- **Nuova missione in tre secondi** (D244): «+ Nuova» chiede titolo, chi la prende (un PG o un gruppo) e da dove viene (il Mondo, un PNG, un PG); la apre subito. Il resto si dà dopo.
- **L'editor delle missioni** è in **Campagna → Missioni**: elenco a sinistra, scheda a destra con la definizione (titolo, rarità (da D275 necessaria: «da stimare» non c'è più), livello, descrizione, origine, i due limiti, pubblica, allegati per id), obiettivi e finali del modello (vanno alle partecipazioni nuove, D260), le partecipazioni (aprirne una, e per ognuna tutto quello del promemoria più modificare e togliere obiettivi e finali, cambiare committente o ridare tempo a un finale, chi incassa per un gruppo, ciò che concede solo lei, annullarla), ciò che la missione concede finché è aperta, chi la conosce (le eccezioni, per un PG o un gruppo, su missione, obiettivi e finali), eliminarla. Le partecipazioni chiuse di missioni eliminate sono in «Storia».
- **La chiusura** (D252, D257, D262): dal finale pronto, una finestra con le ricompense vere già scritte come le probabili (si cambiano, si tolgono, si aggiungono), «chi incassa» per un gruppo (obbligatorio se il party è cambiato) e l'avviso sul capogruppo per le «una sola». Chiusa, la stessa finestra dice che cosa è arrivato a chi («consegnata» / «non consegnabile» con il motivo) e il resoconto (obiettivi fatti, segreti rivelati, finali scaduti, tempo impiegato, chi incassa).
- **Il capogruppo** (D251) si sceglie in **Catalogo → Gruppi**, nella scheda di un gruppo già creato, fra i suoi membri; l'elenco lo mostra.
- **Il tempo che passa** (D268): «Il tempo passa» (Campagna) e il «Riposo del gruppo» (plancia) hanno la casella «muove anche l'orologio del mondo», spuntata di partenza; il messaggio dice dove è l'orologio, o che è rimasto dov'era.
- **La proposta di un giocatore** (D254) nelle Richieste non è più un contenuto JSON: si legge per chi, titolo, rarità, livello e descrizione, e «Accetta con modifiche» li fa ritoccare; accettata, un collegamento porta alla missione nell'editor.

Provato nel browser (backend sulla porta 8052, vite sulla 5176, una **copia** dei dati alla 0063 con una password di prova solo per il Master della copia): nuova missione per il gruppo dal promemoria, avviso «nessun finale aperto», obiettivo con conteggio 0 di 2 portato a 2 di 2 con «+» (si spunta da solo e il finale diventa pronto), finale con condizione, scadenza di 2 ore e uno status per ciascuno con durata 3 ore, anteprima dell'orologio alle 03:00 (il finale «scade»), chiusura (lo status arriva agli 8 membri, resoconto), editor (obiettivo del modello, apertura per Kelvin, «Eric non conosce», una concessione vincolata), capogruppo del gruppo, «Il tempo passa» senza muovere l'orologio (resta al giorno 100 · 00:00), proposta di missione accettata con il titolo cambiato. Difetti trovati e corretti: le ricompense proponevano ogni voce del catalogo (categorie, contesti…), ora solo quelle che si danno (scelta 3911); il tipo «Abilita» senza accento; un doppio «+ Concessione»; la richiesta accettata con modifiche mostrava ancora il titolo proposto.

Scelte che cambiano qualcosa al tavolo, e domande (con l'ipotesi adottata):

1. **Dove sta l'editor** (scelta 3915). Ipotesi adottata: in Campagna → Missioni, accanto a «Sessioni e regole» e al Diario: le missioni sono della campagna, non voci del catalogo del Mondo. Domanda: va bene, o le vuoi nel Mondo (accanto a Forgia e PNG)?
2. **Il promemoria sul telefono** (scelta 3912). Ipotesi adottata: nella sezione «Altro» (con i PNG e il registro), con il pallino sulla barra quando una missione non ha più finali aperti. Domanda: lo vuoi invece nella sezione «Gruppo», sempre sotto gli occhi?
3. **Le ricompense si scelgono fra le voci che si danno** (scelta 3911). Ipotesi adottata: il menu delle ricompense mostra solo le voci che si consegnano a un personaggio (oggetti, titoli, talenti, status, abilità, classi, razze…); per il resto c'è il testo. Domanda: va bene?
4. **«Nuova missione» con l'origine** (scelta 3914). Ipotesi adottata: titolo, titolare e origine (di partenza il Mondo); rarità, descrizione e il resto dopo nell'editor. Domanda: aggiungo anche la rarità nel modulo veloce? *Risposta: D275, la rarità è necessaria; il modulo veloce la chiede (passo 3).*
5. **L'orologio si legge come «Giorno N · hh:mm»** (scelta 3913). Ipotesi adottata: il giorno è contato dall'apertura dell'MMO (giorno 0), l'ora del giorno su 24 ore, finché il calendario (D261, contratto) non dirà mesi e stagioni. Domanda: va bene, o il primo giorno è il giorno 1?

Da sapere, senza domanda:

- **Il passo 3** (le schermate del giocatore): le sue missioni e i suoi obiettivi, proporre una missione, condividere e rispondere alle offerte (D267, D274), il diario legato alle missioni (D255). Le rotte ci sono tutte.
- **«Pronto» lo dice il server** (`pronto`); lo schermo lo mostra come quarto stato accanto ad aperto, scaduto e raggiunto (scelta 3917).

## Missioni, passo 3 (giocatore e diario)

D275 (la rarità è necessaria) e le schermate del giocatore. Revisione `0064` (solo dati e un vincolo); due rotte nuove, `GET /api/missioni?pg_id=` e `GET /api/missioni/destinatari`; `ora_gioco` anche al giocatore. Scelte tecniche 3926–3936 in DECISIONI_TECNICHE; codice in `backend/app/missioni.py`, `backend/app/routers/missioni.py`, `backend/migrations/versions/0064_rarita_della_missione.py`, `frontend/src/components/missioni/Giocatore.tsx` (nuovo), `frontend/src/lib/missioni.ts`, e ritocchi a `Scheda.tsx`, `PlanciaGiocatore.tsx`, `Richieste.tsx`, `Diario.tsx`, `lib/diario.ts`, `Tabs.tsx`, `DecisioneBox.tsx`, `Promemoria.tsx`, `Missioni.tsx`, `Pezzi.tsx`; test in `backend/tests/test_missioni_3.py` e `frontend/tests/missioni_giocatore.test.ts`.

Che cosa cambia al tavolo:

- **La rarità è necessaria** (D275): «+ Nuova» del promemoria e l'editor la chiedono («Scegli la rarità…», la voce vuota non si sceglie); non c'è più il «?» delle missioni da stimare. Il server rifiuta una missione senza rarità, anche toglierla dopo. La proposta del giocatore la porta; nelle Richieste una proposta di prima senza rarità si accetta solo con «Definisci e accetta», scegliendola.
- **La tab «Missioni» nella scheda del PG** (tra Inventario e Pet): in cima le offerte di condivisione da decidere («Accetta», «Rifiuta») e quelle fatte e ancora aperte («Ritira»); poi «In corso», «Da committente» (le partecipazioni di cui il PG giudica un finale, D274), «Conosciute» (una taglia affissa: le conosce senza farle), «Storia» (le chiuse, anche delle missioni eliminate). Ogni riga: titolo, rarità, chi la fa, obiettivi fatti («1 di 2», solo quelli che conosce), la scadenza più vicina («fra 2 g»); aperta mostra descrizione, livello, committente, obiettivi, finali (aperto, pronto, scaduto, raggiunto; quanto manca; le ricompense probabili), e i pulsanti «Condividi» e «Annota nel diario». Sulla tab il numero delle missioni in corso; le offerte da decidere sono un numero dorato accanto.
- **Condividere** (D267, D274): «Condividi» apre un menu con i gruppi e i PG degli altri giocatori (con il nome del giocatore) e la casella «con il mio progresso». Chi riceve la vede in cima alla sua tab e la accetta.
- **Proporre una missione** (D254): dalla tab («＋ Proponi una missione», per quel PG) e dalle Richieste (accanto a «Proponi una voce del catalogo», scegliendo il PG): titolo, rarità, livello, descrizione, motivazione.
- **Sulla plancia del PG** una finestra «Missioni» piccola, in sola lettura: le missioni in corso con gli obiettivi fatti e la scadenza; si apre sugli obiettivi e i finali. Con delle offerte, un richiamo dorato porta alla scheda. Senza missioni in corso né offerte non c'è.
- **Il diario** (D255): «Annota nel diario» da una missione apre una pagina nuova con la missione già allegata (per id, la fotografia la fa il server). Gli allegati di prima, anche le quest per nome, restano come sono.
- **Il Master** apre la scheda di un PG e vede la tab «Missioni» come la vede il giocatore, con «Apri nell'editor».

Provato nel browser (backend sulla porta 8053, vite sulla 5178, una **copia** dei dati alla 0063 migrata alla 0064 con «Tutto a posto»; tre utenti di prova solo sulla copia, e Kelvin ed Eric dati a due di loro): creata senza rarità → rifiutata con il messaggio; il giocatore di Kelvin vede «Il pozzo di Alba Chiara» (1 di 2: l'obiettivo segreto non c'è), la taglia pubblica fra le conosciute e «Le erbe di Marta» nella storia; condivide con Eric con il progresso; propone «Il lupo di Alba Chiara» (senza rarità il modulo lo ferma); annota il pozzo nel diario; la plancia mostra la finestra. Il giocatore di Eric vede l'offerta con il numero sulla tab, la accetta e parte da 1 di 2. Il Master accetta la proposta (la missione nasce non comune per Kelvin) e il promemoria chiede la rarità. Al telefono niente scorrimento orizzontale. Difetti trovati e corretti: un finale senza condizioni (il fallimento) appariva «pronto» in verde al giocatore, ora «aperto»; «In corso da 0 s di gioco»; aperta con `?tab=missioni`, la barra delle tab sul telefono non mostrava la tab scelta.

Domande (con l'ipotesi adottata):

1. **Le missioni rimaste senza rarità** (revisione 0064, scelta 3927). Ipotesi adottata: prendono «comune», la più bassa, con il registro che le nomina; nei dati di oggi non ce n'è nessuna e all'hosting si cancella tutto (D59). Domanda: va bene, o preferisci che la revisione si fermi e le faccia scegliere a te? *Risposta: D276, l'ipotesi resta com'è («comune», con il registro).*
2. **Il giocatore vede i nomi di tutti i PG degli altri e di tutti i gruppi** per condividere (scelta 3929), anche il PG di un Master (nella copia: Kyle). Ipotesi adottata: sì, solo i nomi; li conosce al tavolo. Domanda: va bene, o vuoi che veda solo i PG che il suo PG conosce (la mappa dei legami) e il suo gruppo? *Risposta: D281, va bene: è un MMO, i nomi sono pubblici.*
3. **L'ora del mondo al giocatore** (scelta 3930). Ipotesi adottata: il giocatore riceve l'ora della campagna («Giorno 100 · 08:00»), come già riceveva l'ora delle scadenze. Domanda: va bene, o il giorno e l'ora sono del Master? *Risposta: D276, l'ipotesi resta com'è.*
4. **Dove sta la tab «Missioni»** (scelta 3931). Ipotesi adottata: nella scheda, dopo l'Inventario, dove stava la tab «Quest» di prima; sulla plancia solo la finestra in sola lettura. Domanda: va bene, o la vuoi anche come sezione a sé sulla plancia del telefono? *Risposta: D283: resta nella scheda, con le sue sezioni (aperte, chiuse, offerte, ognuna con il suo numero; scelta 3943).*
5. **«Conosciute»** (scelta 3931). Ipotesi adottata: le missioni che il PG conosce senza vederne una partecipazione (una taglia pubblica, una che il Master gli ha fatto conoscere) si mostrano con obiettivi e finali del modello, senza un modo per «prenderle»: chi la vuole la propone o la chiede al Master. Domanda: serve un «Mi prendo questa missione» (una richiesta al Master per aprirla)? *Risposta: D280: il giocatore se la prende da sé, entro i limiti («Me la prendo»; scelte 3942, 3944).*
6. **«Pronto» al giocatore**. Ipotesi adottata: il giocatore vede «pronto» solo per un finale con condizioni che non è un fallimento (ha fatto ciò che serve); il Master vede «pronto» come prima. Domanda: va bene? *Risposta: D276, l'ipotesi resta com'è.*

Da sapere, senza domanda:

- **Il diario non cambia nel backend**: gli allegati di una missione per id fra quelle che il PG conosce c'erano dal passo 1 (scelta 3877); l'elenco degli allegabili dà già titolo e rarità.
- **Un'offerta a un gruppo** la vede e la decide ogni giocatore che vi ha un PG (scelta 3903): compare nella tab di ciascuno.

## Risposte del 02/12 (D276–D284)

Revisioni `0065` (il report al committente) e `0066` (titoli e classi dei PNG). Scelte tecniche 3937–3949 in DECISIONI_TECNICHE; codice in `backend/app/missioni.py`, `routers/missioni.py`, `accesso.py` (l'id assurdo), `richieste_catalogo.py` (D284), `titoli.py`, `classi.py`, `routers/titoli.py`, `routers/classi.py`, `rotte.py`, `serialize.py`; frontend `components/missioni/Giocatore.tsx`, `Pezzi.tsx`, `Promemoria.tsx`, `pages/Missioni.tsx`, `components/TitoliClassiPng.tsx` (nuovo), `pages/Master.tsx`; regole in [REGOLE/missioni.md](REGOLE/missioni.md) e [REGOLE/fonti_e_concessioni.md](REGOLE/fonti_e_concessioni.md); test in `test_missioni_4.py`, `test_d282.py`, `frontend/tests/missioni_d276_d284.test.ts`.

Che cosa cambia al tavolo:

- **Il committente non vede più le spunte dal vivo** (D279). Nella sua tab, sotto «Da committente», gli obiettivi si intitolano «come ti sono stati riferiti»: senza report nessuno è fatto; con un report, quelli del report, con la nota. Chi fa la missione ha «Manda un report» (a quale committente, se più di uno, e una nota) e vede i report mandati. Il Master li vede tutti nella partecipazione, dal promemoria e dall'editor.
- **Condividere da committente** (D279): «con il mio progresso» dà quello dell'ultimo report ricevuto; senza report, da capo.
- **Un'offerta al gruppo la decide il capogruppo** (D278): gli altri membri la vedono con «la decide il capogruppo, Eric». Senza capogruppo, come prima, chiunque del gruppo.
- **«Me la prendo»** (D280) su una missione «Conosciuta» (una taglia affissa): si apre la partecipazione del PG, o del gruppo con «per il mio gruppo» (la prende il capogruppo), entro i limiti della missione. Il Master la trova nel promemoria come ogni altra.
- **La tab «Missioni»** (D283): «Offerte», «Aperte», «Chiuse» sempre, ognuna con il suo numero (anche zero); «Da committente» e «Conosciute» quando ce ne sono.
- **Una ricompensa-status «finché l'origine lo mantiene»** (D284): il modulo delle ricompense ne chiede la durata («quanto?»), e senza il server la rifiuta, sia fra le probabili sia alla chiusura.
- **Chiusa una missione**, l'esito resta nel promemoria (e nell'editor) in un riquadro con ✕: «consegnata» / «non consegnabile» con il motivo, oppure «Nessuna voce del catalogo da consegnare» (prima, chiudendo dal promemoria, poteva sparire con la riga).
- **Titoli e classi dei PNG** (D282): nell'archivio dei PNG (Area Master) un riquadro «Titoli e classi» accanto alla devozione, con «+ Dai titolo», «+ Dai classe» e «Togli». Un PNG con un titolo o una classe ne ha le statistiche e le concessioni come un PG. Un titolo unico resta unico fra PG e PNG.
- **Un id assurdo** (oltre gli interi di SQLite) su una rotta di un PG, di un PNG o di una missione risponde 404 come un id che non c'è.

Provato nel browser (backend sulla porta 8054, vite sulla 5179, una **copia** dei dati alla 0064 migrata alla 0066 con «Tutto a posto»; password di prova solo sulla copia per il Master e tre giocatori; missioni create sulla copia): il giocatore di Eric (committente di «Il mandante sospettoso», capogruppo del gruppo) vede la partecipazione di Kelvin senza spunte e «Nessun report, per ora», e «Accetta» sull'offerta di Corax al gruppo; il giocatore di Kelvin vede la stessa offerta con «la decide il capogruppo, Eric», manda il report (la riga «Giorno 100 · 00:00 · Kelvin → Eric 1 di 2 «…»» compare sotto gli obiettivi) e con «Me la prendo» prende la «Taglia sul lupo nero», che passa fra le aperte; al telefono nessuno scorrimento orizzontale. Il Master chiude «Il mandante sospettoso» dal promemoria con un oggetto e un titolo del catalogo come ricompense: chiusa la finestra con «Fatto», la riga sparisce e l'esito resta («consegnata» per tutte e due). Non provati nel browser: il riquadro dei PNG (provato dalle rotte e dai test) e il modulo della durata (D284, test del frontend e del backend).

Test riscritti, e perché:

- `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso`: il committente non vede più le spunte (D279); ora Kelvin manda un report prima che Eric condivida, e il progresso viene da lì.
- `test_missioni_3.py::test_revisione_0064_avanti_e_indietro`: rieseguita, la migrazione parte dalla testa, che non è più la 0064.
- `test_corner_cases.py::test_wrong_types_and_nonexistent_ids`: l'id 2**70 di un PG e di un PNG ora è 404 (prima 422 dal gestore di `OverflowError`; la domanda del giro TRIZ diceva 500 per errore).
- `test_passo9.py::test_the_forge_title_wizard_creates_a_catalog_title`: i possessori di un titolo hanno `tipo` (D282).
- `test_passo9.py::test_revision_0018_on_an_empty_db` e `test_passo11.py::test_revision_0020_on_an_empty_db` (storici): controllano lo schema alla testa, che ora ha i vincoli dei PNG su `pg_titolo` e `pg_classe`.

Domande nuove (con l'ipotesi adottata):

1. **Chi prende la missione per il gruppo** (D280, scelta 3942). Ipotesi adottata: il giocatore sceglie se la prende per il suo PG o per il suo gruppo («per il mio gruppo»), e per il gruppo vale D278 (il capogruppo; senza, chiunque). Domanda: va bene, o «Me la prendo» è solo per il PG?
2. **Il capogruppo che è un PNG** (D278, scelta 3938). Ipotesi adottata: se il capogruppo è un PNG (non ha un giocatore) il gruppo decide come se non avesse capogruppo: qualunque membro. Domanda: va bene, o allora decide solo il Master?
3. **Che cosa contiene un report** (D279, scelta 3939). Ipotesi adottata: la fotografia di tutti gli obiettivi che chi manda conosce, compreso un segreto che gli è stato rivelato (il committente lo viene a sapere da lì); chi manda non sceglie quali. Domanda: va bene, o il titolare sceglie che cosa riferire (anche tacere o mentire)?
4. **Il report a una partecipazione chiusa** (scelta 3939). Ipotesi adottata: si manda solo finché è aperta; chiusa, il committente vede l'ultimo report e che è chiusa (con il finale raggiunto se lo conosce). Domanda: va bene?

## Regni, passo 1 (D289–D308)

Revisione `0067`. Scelte tecniche 4000–4081 in DECISIONI_TECNICHE; codice in `backend/app/regni.py` (nuovo), `app/inneschi.py` (nuovo, il nucleo comune), `routers/regni.py` (nuovo), `migrations/versions/0067_regni.py` (con il mondo di partenza), `models.py`, `routers/characters.py`, `schemas.py`, `serialize.py`, `seed.py`, `rules.py`, `routers/forge.py`, `catalogo.py` (i flag della legge di successione), `missioni.py` (usa il nucleo), il generatore dei PNG (`app/png/dati.py`, `controlla.py`, `routers/png.py`, `png/preset/luoghi/regni.yaml`); frontend `pages/Crea.tsx`, `pages/Scheda.tsx`, `components/edit/sections.tsx`, `api/types.ts`, `api/client.ts`, `api/mock.ts`; regole in [REGOLE/regni.md](REGOLE/regni.md); test in `test_regni.py`.

Che cosa cambia al tavolo:

- **Creando un PG** si sceglie il «Regno di partenza» fra i regni del mondo (dodici, non più quattro), e sotto compare il testo delle sue opportunità con «È un'indicazione: nessun bonus né malus».
- **Sulla scheda** al posto di «Regno» c'è «Cittadinanza» (la partenza nel suggerimento, passando sopra). Il Master la cambia da «Finestra di stato» (anche «— nessuna»). Sui dati di oggi tutti gli 8 PG (6 di Valeria, 2 di Qadesh) hanno partenza e cittadinanza uguali al regno che avevano scritto.
- **Nella Forgia** (wizard PG) le opzioni «Origine o regno» sono i nomi dei dodici regni del catalogo.
- **Nel generatore dei PNG** i regni e la loro identità (nome, capitale e abitanti, moneta, culto, popoli) vengono dal database: una razza «rara nel luogo» si giudica dai popoli del regno nel catalogo. Boudicca, Libertaria e Traysimos (nuovi, senza nomi né fasce nel file) si possono già scegliere. La moneta di un PNG ora è il nome dell'oggetto («Corona»), non più la chiave («corona»).
- **Per il resto il Master non vede ancora niente**: regni, possedimenti, seggi, vassalli, inneschi e avvisi si usano dalle rotte (`/api/regni`); le schermate sono il passo 2.

Il mondo di partenza (valori di seme, D26; li cambi tu dalle rotte o, dal passo 2, dalle schermate):

- Dodici regni con forma di governo, culto, moneta, popoli, mercato, cambi e seggi; i Liberi Confini come regione senza titolare; quattordici possedimenti (le capitali, Alba Chiara, Tilea, la regione); tre relazioni (Frostland–Valeria inimicizia, Frostland–Qadesh alleanza temporanea, Qadesh–Valeria occupazione di Tilea). Nessuna posizione sulla mappa (non invento la geografia) e nessuno siede nei seggi (i regnanti sono PNG che il programma non ha ancora: li insedi tu). **Confermato con D318.**
- Forme di governo e i loro modificatori (inventati da me, piccoli): Corte Regia +10% produzione; Corte Imperiale +15% forza militare; Consiglio +10% ricchezza; Tirannide +20% forza militare e −10% produzione; Confederazione +10% forza militare; Gilda mercantile +20% ricchezza; Federazione piratesca +10% forza e −10% produzione; Shogunato +15% forza; Accademia +5% ricchezza.
- Misure: Abitanti, Produzione, Ricchezza, Forza militare. Tipi di possedimento con la portata: Città 10, Villaggio 3, Castello 5, Miniera 2, Porto 4, Zona di interesse 2, Nave 1, Orda 5, Torre 1, Quartiere (nessuna), Provincia 50 (emerge da 5 città), Regione 100. Piani: Continente occidentale, Continente orientale, Profondità marine, Cieli.
- Monete nuove: Solare (1 corona), Aurum (1,1: «un po' di più» di D299; il file del generatore diceva 1 «deciso»; **confermato con D313**, e il file ora dice 1,1), Corona di Mysteria (2,3, dal Supplemento; **tolta con D312**), Perla di corrente e Tael (valore non definito). Un anno di gioco vale 365 giorni (il mandato di Valheim è 7 × 365 giorni; **360 giorni con D315**).

Test riscritti, e perché:

- La creazione del PG con `regno_id` per id (era la chiave «valeria»): `test_api.py::test_create_character`, `test_create_character_invalid` (il regno che non c'è è l'id 999999), e le creazioni in `test_api.py`, `test_corner_cases.py`, `test_d107.py`, `test_d83.py`, `test_hardening.py`, `test_ki.py`, `test_oggetti_a.py`, `test_oggetti_b.py`, `test_passo11.py`, `test_passo6c2.py`, `test_passo6c3.py`, `test_security.py`, `test_statistiche.py` (con `conftest.id_regno`). Cambia solo come si indica il regno.
- `test_api.py::test_create_character`: la scheda ha `regno_di_partenza` e `cittadinanza` per id, non più `regno`.
- `test_master_edit.py::test_master_edits_level_exp_header`: il Master cambia `cittadinanza_id`, non più `regno` (che ora è un 422).
- `test_migrazioni.py::test_foreign_keys_are_on_for_every_connection`: il PG di prova non ha più la colonna `regno`.
- `test_png.py::test_preset_senza_errori_e_prove_ok`, `test_razza_rara_avvisa`, `test_nuovo_bambino_e_elfo`: i popoli dei regni non sono più nel file del generatore; le prove che ne dipendono ricevono il catalogo con il mondo del database (fixture `mondo`).
- Le prove storiche che scendono sotto la 0067 e risalgono: i regni rinascono con id nuovi, quindi le schede si confrontano con partenza e cittadinanza per nome (`conftest.senza_id_regni`, dentro `senza_id_risorse`; `test_status_istanze.py` lo usa anche da sé), e i conteggi delle voci tolgono quelle dei regni (`test_d80_d82.py::test_revision_0021_back_and_forth_keeps_what_it_can`, `test_passo7a.py::test_revision_on_a_0012_db_and_back`, `test_d113_a.py::test_revision_0036_on_the_revisions_db_gives_the_counts_of_the_plan`). `test_d107.py::test_revision_0031_is_idempotent_on_an_empty_db`: `characters` ha anche la foreign key verso `regno`. `test_d224_d228.py::test_revision_0058_removes_the_old_board_duplicates_and_goes_back_and_forth`: alla 0057 legge `characters` senza il modello dell'app (che ha le colonne dei regni).

Scelte da guardare (ipotesi adottate):

1. **I Liberi Confini sono una regione, non un regno** (scelta 4003): un possedimento «Regione» senza titolare; non compaiono fra i regni di partenza. Se vuoi che un PG «parta dai Liberi Confini», serve un regno vero o una partenza che possa essere un possedimento.
2. **Il seme dell'app legge un file delle migrazioni** (scelta 4002): il mondo di partenza sta una volta sola, nella revisione 0067, e l'app lo carica da lì su un DB nuovo. Più semplice di due copie uguali, ma insolito (l'app dipende da `migrations/versions/0067_regni.py`). Se preferisci, lo sposto in un file di dati letto da tutti e due.
3. **La chiave del regno per il generatore** (`regno.chiave`, scelta 4060): i file YAML non possono conoscere gli id del database, quindi il legame è una chiave stabile (come `dio.chiave`). I PNG generati tengono il luogo come testo («valeria/villaggio»), come prima.
4. **Il modificatore di un dominio è una tabella sua** (`misura_modificatore`, scelta 4006), non una riga di `modificatore` (che cambia i numeri di un portatore, con un vocabolario chiuso dei bersagli). Unirli vorrebbe dire un bersaglio «misura» nel motore dei modificatori.
5. **Il contenitore è geografia** (scelta 4014): un quartiere senza titolare dentro la città del re è terra di nessuno e non conta nel dominio del re. L'alternativa: un possedimento senza titolare dentro uno con titolare è di quel titolare. **Risposta: D316** (confermato).
6. **Il dominio somma i numeri, poi applica i pezzi del titolare** (scelta 4013): i modificatori dei vassalli non salgono (la Tirannide di un vassallo non cambia il dominio del re). Le province emerse contano solo i possedimenti propri, non quelli dei vassalli.
7. **La capitale** è un segno sul possedimento (`capitale`); chi conquista una capitale non ne fa la sua da sé (scelta 4012).
8. **Un seggio mai occupato non è un avviso** (scelta 4042): i 31 seggi del seme sono vuoti e non danno avvisi finché non ci siede qualcuno; un seggio che ha avuto qualcuno e lo perde (un PG eliminato) sì.
9. **Nessun trasferimento** (scelta 4018): il contratto di vassallaggio propone il dovuto; «registra» scrive la storia e porta avanti la ricorrenza, ma non toglie né dà niente.
10. **L'orologio che torna indietro** non annulla le registrazioni già fatte; ciò che è calcolato (mandati, inneschi non registrati) torna come stava a quell'ora.

Domande (con l'ipotesi adottata):

1. **La torre di Valheim come entità** (D300, scelta 4033). Ipotesi: chi elegge può essere un gruppo (D125) finché non c'è la gilda; il seme non crea le sette torri come gruppi (i membri non li conosco). Domanda: una torre è una gilda, un gruppo, o un possedimento con i suoi membri? **Risposta: D309** (un possedimento e una gilda, con gli elementi prodotti al giorno).
2. **Il regno come titolare di una missione** (D274, scelta 4071). Non fatto: tocca il vincolo del titolare e 37 punti di `missioni.py`. Domanda: per una missione del regno, chi incassa e chi la conosce? I PG che siedono nei suoi seggi, i suoi cittadini, chi la riceve da un funzionario? **Risposta: D310** (la conoscono i cittadini, incassa chi la chiude).
3. **La moneta dei regni di cui i documenti tacciono**: Boudicca usa la corona (ipotesi: commercia sulla costa di Valeria); Libertaria, Eldermoor, Raijin, Traysimos non hanno moneta, il che nel programma vuol dire **baratto**. Domanda: va bene, o serve «moneta non definita» distinta dal baratto? **Risposta: D311** (il baratto è una scelta; non definita = la corona di Valeria).
4. **La moneta di Mysteria**: D289 dice «corone e ogni moneta»; il generatore aveva la corona di Mysteria (2,3 corone). Ipotesi: la Corona di Mysteria con il cambio 2,3. Domanda: è la corona di Valeria o una sua? **Risposta: D312** (la corona di Valeria).
5. **Il culto**: Qadesh ha Solaria (D289: «manifestazione di Solaria»; il generatore diceva «Luxor attraverso Solaria»), Abyssos Verdania (il generatore diceva «Verdania e Vahextrasza», che non è nel catalogo degli dei). Gli altri regni senza culto. Domanda: un regno può avere più culti maggioritari? **Risposta: D314** (più culti con la quota; il maggioritario ha la quota più alta).
6. **Le 12 famiglie di Mysteria** sono 12 seggi «Capofamiglia I…XII» con il titolo non unico «Capofamiglia di Mysteria» e la successione ereditaria; il casato è un contratto (D303). Domanda: i nomi delle famiglie? **Risposta: D317** (le casate draconiche; 4 su 12 senza nome).
7. **Un anno di gioco = 365 giorni** per il mandato di Valheim (D261: il calendario è un contratto). Domanda: quanti giorni ha l'anno? **Risposta: D315** (360 giorni, dodici mesi da 30).

Non fatto in questo passo (passo 2 e contratti): le schermate del Master per regni, pezzi, possedimenti, seggi, vassalli, inneschi e avvisi; le viste del giocatore (i regni pubblici, la cittadinanza); il regno come titolare e destinatario di una missione (D274); rivendicazioni (D305), casato e legami fra PNG (D303), mappa e confini, simulazione del mercato, percezione graduale (D308), calendario.

## Risposte del 02/12 sui regni (D309–D318)

Revisione `0068`. Scelte tecniche 4082–4093 in DECISIONI_TECNICHE; codice in `backend/app/regni.py`, `routers/regni.py`,
`missioni.py`, `routers/missioni.py` (solo il testo), `models.py`, `mech.py` e `rules.py` (l'anno), le revisioni
`0067_regni.py` (il seme nuovo) e `0068_regni_risposte.py` (nuova), il file del generatore `png/regole.yaml`; frontend
`lib/format.ts` (l'anno); regole in [REGOLE/regni.md](REGOLE/regni.md) e [REGOLE/missioni.md](REGOLE/missioni.md);
test in `test_regni.py`.

Che cosa cambia al tavolo (dalle rotte: le schermate dei regni sono il passo 2):

- **Le sette torri di Valheim** (D309) sono possedimenti del regno, dentro la città: «Torre I»…«Torre VII», ognuna
  amministrata dal seggio del suo arcialchimista, con la misura nuova «Produzione giornaliera» a 0. Nomi, immagini,
  storia e numeri li dai tu; la torre come gilda arriverà con le gilde (scelta 4085).
- **Una missione può essere di un regno** (D310): il Master la apre per un regno; la vedono i PG suoi cittadini; alla
  chiusura il Master indica il PG che la chiude, che riceve tutte le ricompense. Chi siede in un seggio del regno può
  offrirgli una sua missione (D274), e l'offerta la decide chi siede nei seggi del regno. Il frontend non ha ancora la
  scelta «regno» (passo 2 dei regni): il Master lo fa dalle rotte.
- **Moneta** (D311, D312, D313): le Frostland barattano; Boudicca, Libertaria, Eldermoor, Raijin, Traysimos e Mysteria
  usano la corona (le ultime cinque come «non definita»); la «Corona di Mysteria» non c'è più (archiviata sui DB che
  l'avevano); l'aurum vale 1,1 corone anche nel generatore dei PNG.
- **Culti** (D314): ogni regno ha i suoi culti con la quota (oggi uno, al 100); il culto mostrato è il maggioritario.
- **L'anno ha 360 giorni** (D315): anche le ricariche e le durate scritte in anni («2 anni» = 720 giorni) e il testo
  «tra N anni»; i mandati di Valheim sono 7 anni da 360 giorni.
- **Mysteria** (D317, D318): undici seggi vuoti, uno per casata (sette con il nome, quattro «Casata da nominare
  I–IV»), con una riga di descrizione; Aureus, in esilio, non ha seggio. Il dodicesimo seggio di prima si toglie.
- Sui dati di oggi (copia alla 0064 portata alla 0068) il mondo nasce già nuovo; su un DB seminato prima cambia solo
  ciò che è ancora uguale al seme di prima (scelta 4083).

Verifica: serie normale 1494 (1485 + 9 nuovi in `test_regni.py`), storiche 137, frontend 240 e `tsc -b` puliti; una
copia dei dati veri (alla 0064) migrata alla 0068 con «Tutto a posto»: dodici regni, solo le Frostland a baratto,
Mysteria con la corona e undici seggi delle casate, sette torri, mandati di Valheim da 7 × 360 giorni.

Test riscritti, e perché:

- `test_d61_d73.py::test_a_cooldown_can_last_days_months_or_years_of_game_time`, `test_d84_d86.py::test_d86_the_cooldown_service_is_keyed_by_bearer_and_ability_with_real_foreign_keys`, `frontend/tests/format.test.ts`: un anno di gioco ha 360 giorni (D315), non 365.
- `test_regni.py`: `ANNO` vale 360 giorni (D315); i test di D300, D302, D306 non cambiano altro.

Domande nuove (con l'ipotesi adottata):

1. **Due culti alla pari** (D314, scelta 4086). Ipotesi: con due culti alla pari in testa nessuno è maggioritario
   (`culto` vuoto). Domanda: va bene, o vince il primo scritto? *Risposta: D319, va bene (scelta 4094).*
2. **Ciò che concede una missione di un regno** (D310, scelta 4090). Ipotesi: come per un gruppo, le passive e gli
   status della missione valgono per tutti i suoi membri, cioè per tutti i PG cittadini, finché è aperta. Domanda: va
   bene, o una missione di un regno concede solo a chi la chiude (o a nessuno)? *Risposta: D320, a chi la sta
   facendo, non a tutti i cittadini (scelta 4095).*
3. **Chi chiude la missione di un regno** (D310). Ipotesi: un PG qualunque, scelto dal Master, anche non cittadino (un
   mercenario straniero). Domanda: va bene, o deve essere un cittadino? *Risposta: D321, chiunque, anche uno
   straniero (scelta 4096).*
4. **Chi estende una missione al regno** (D274, scelta 4091). Ipotesi: basta sedere in un seggio qualunque del regno
   (anche uno degli undici di Mysteria). Domanda: serve una facoltà precisa del titolo (il re sì, un consigliere no)?
   *Risposta: D322, serve un seggio che ha quella facoltà, un dato del seggio (scelta 4097).*
5. **La corona come voce di riferimento** (D311, scelta 4087). Ipotesi: la moneta non definita è la «Corona» del
   catalogo, trovata per il nome con cui la seminano gli oggetti (D161). Se la rinomini, la moneta non definita non si
   trova più. Domanda: va bene, o la «moneta di conto» diventa una scelta del Master (un segno su una moneta)?
   *Risposta: D323, la moneta di conto è una scelta della campagna, per id, e cambiarla riscala valori e cambi
   (scelta 4098).*

## D319–D323: culti alla pari, missioni di regno, facoltà del seggio, moneta di conto

Revisione `0069`. Scelte tecniche 4094–4099 in DECISIONI_TECNICHE; codice in `backend/app/regni.py`, `missioni.py`,
`oggetti.py`, `seed.py`, `models.py`, `routers/regni.py`, `routers/oggetti.py`, la revisione
`0069_facolta_e_moneta_di_conto.py` (nuova); regole in [REGOLE/regni.md](REGOLE/regni.md),
[REGOLE/missioni.md](REGOLE/missioni.md) e [REGOLE/oggetti.md](REGOLE/oggetti.md); test in `test_regni.py`. Frontend
non toccato: le schermate dei regni sono il passo 2.

Che cosa cambia al tavolo (dalle rotte):

- **Due culti alla pari** (D319): nessun maggioritario, come già era; il test lo nomina.
- **Ciò che concede la missione di un regno** (D320) va a chi la sta facendo: chi ne ha una partecipazione sua (un PG,
  un gruppo), anche straniero. I cittadini la conoscono e basta. Vale anche per ciò che il Master concede alla sola
  partecipazione del regno.
- **La chiude chiunque** (D321): anche un PG straniero, che incassa tutto; come già era.
- **La facoltà del seggio** (D322): estendere una missione al regno (offrirla al regno, e decidere le offerte al
  regno) vuole un seggio con la facoltà `estende_missioni`, un dato del seggio che il Master scrive con il seggio.
  Tutti i seggi del mondo di partenza la hanno; un seggio nuovo (un ciambellano, un funzionario) no, finché non
  gliela dai.
- **La moneta di conto** (D323): una scelta della campagna (`GET|PUT /api/catalogo/moneta-di-conto`), oggi la
  Corona; anche la categoria delle monete («Monete») è una scelta per id. Cambiarla riscala valori degli oggetti e
  cambi dei regni (l'aurum moneta di base: la corona vale 1/1,1 aurum, il solare anche). Una moneta non definita vale
  la moneta di conto: la ricerca della «Corona» per nome non c'è più.

Verifica: serie normale 1500 (1494 + 6 nuovi in `test_regni.py`), storiche 137; una copia dei dati veri (alla 0064) migrata alla 0069 con
«Tutto a posto»: la campagna con la Corona come moneta di conto e la categoria «Monete» (poi «Valori», D325), i 30 seggi del seme con la
facoltà, i cambi di Qadesh e Valheim in corone come prima.

Test riscritti, e perché:

- `test_regni.py::test_d297_sedere_in_un_seggio_e_possedere_il_suo_titolo`: `regni.autorita` dà anche le facoltà di
  ogni seggio (D322).

Domande nuove (con l'ipotesi adottata). **Risposte del 02/12 (D324–D326, scelte 4112–4114): le tre sono chiuse.**

1. **I consigli — RISPOSTA D324: sì, ogni seggio estende da solo.** (D322, scelta 4097). Ipotesi: anche ogni membro di un consiglio che governa da solo (una casata di
   Mysteria, un arcialchimista di Valheim, un arcimago di Traysimos) ha da solo la facoltà di estendere una missione
   al regno, come un re. Domanda: va bene, o in un consiglio la facoltà è solo dei Tre Supremi (Mysteria), o di
   nessuno da solo (servirebbe una decisione del consiglio, oggi un contratto)?
2. **La moneta di un regno — RISPOSTA D325: sì, ed è un oggetto di Valori (o sotto), non solo delle Monete.** (D323). Ipotesi: la moneta di un regno (`PATCH /api/regni/{id}` `moneta_id`) resta un
   oggetto qualunque, come prima; solo la moneta di conto deve stare nella categoria delle monete. Domanda: anche la
   moneta di un regno e quelle dei cambi devono essere monete della categoria?
3. **Il valore della moneta di conto — RISPOSTA D326: bloccato a 1.** (D323, scelta 4098). Ipotesi: il Master può ancora scrivere a mano il valore
   della moneta di conto (che dovrebbe valere 1); il riscalamento usa il valore della nuova moneta nella vecchia, e la
   nuova vale 1. Domanda: il valore della moneta di conto va bloccato a 1?

## Regni, passo 2 (schermate del Master)

Nessuna revisione, nessuna rotta nuova, backend non toccato. Codice in `frontend/src/api/regni.ts` (le rotte del Master
di `/api/regni` e la moneta di conto di `/api/catalogo/moneta-di-conto`), `frontend/src/lib/regni.ts`,
`frontend/src/components/regni/` (`Comuni`, `Regno`, `Seggi`, `Inneschi`, `Possedimenti`, `Vassallaggi`, `Catalogo`,
`Avvisi`), `frontend/src/pages/Regni.tsx`, `frontend/src/styles/regni.css`, e ritocchi a `App.tsx`, `layout/nav.ts`,
`Plancia.tsx`; test in `frontend/tests/regni.test.ts`. Le viste del giocatore (`/regni`, rotte `pubblici`) sono di un
altro passo e non sono toccate. Nessuna prova nel browser: la prova al tavolo la fa l'autore.

Che cosa cambia al tavolo:

- **Campagna → Regni** (`/master/regni`): in alto gli avvisi dei regni; sotto cinque viste. **Regni**: elenco a
  sinistra (governo, moneta, chi siede; il resto nel tooltip), scheda a destra con identità (archiviare, D304),
  governo e moneta (moneta, baratto o non definita = moneta di conto), popoli e culti con la quota, mercato e cambi,
  seggi e successione, relazioni (cominciare, pubblica/segreta, vista, fine, eliminare), i possedimenti e i vassalli
  del regno, gli inneschi, il dominio e la storia. **Possedimenti**: filtro per titolare (regno, PG, PNG) con il suo
  dominio; scheda con numeri, contenitore, amministratore, capitale, portata, passaggio di mano con il motivo,
  posizione (piano, x, y) con la sua storia, eliminare. **Vassallaggi**: stipulare, il contratto (che cosa, quanto,
  ogni quanto), rompere, eliminare. **Pezzi e moneta**: i pezzi del catalogo per tipo (forme di governo con i
  modificatori, tipi di possedimento con emergenza, soglia e portata, leggi con i flag, misure, piani, relazioni), la
  moneta di conto e il vocabolario delle facoltà. **Storia**: tutta, o di un regno.
- **Seggi**: ogni seggio si apre su «Proponi la successione» (il testo del server, i candidati cliccabili), «Insedia»
  (anche usurpando; con chi siede già diventa «Rinnova il mandato»), «Lascia vuoto», chi sceglie (seggi di
  qualunque regno e gruppi), modifica (titolo, legge, mandato in ore/giorni/anni da 360 giorni, ordine, la facoltà
  «Estende le missioni al regno»), la sua storia. Le note del server (titoli dati e tolti) arrivano nel messaggio.
- **Inneschi**: «Registra» (con una nota facoltativa) quando è scattato; dice il dovuto e ricorda che il dovuto lo dai
  tu (D306). Fermare, riattivare, modificare (giorno e ora, ricorrenza, missione da proporre), eliminare.
- **Sulla plancia** una finestra «Regni» sotto il promemoria delle missioni: una riga per avviso (successione,
  mandato, seggio vuoto, innesco, relazione), «Registra» e «Vista» sul posto, «Apri» porta al regno. Si aggiorna ogni
  30 secondi. Sul telefono sta nella sezione «Altro», come il promemoria.

Scelte che cambiano qualcosa al tavolo, e domande (con l'ipotesi adottata):

1. **La moneta di un regno e quelle dei cambi** (D325). Ipotesi adottata: il menu propone ogni oggetto del catalogo;
   il server rifiuta con un messaggio quello che non sta in Valori. Un menu con le sole valute vorrebbe dal server
   l'elenco delle valute (o la categoria di ogni voce), che oggi non c'è. Domanda: lo aggiungo (una rotta piccola)?
   **Risposta: solo le valute (D327); fatto, l'elenco arriva con la moneta di conto (scelta 4123).**
2. **I modificatori sul dominio si scrivono solo sulle forme di governo** (D290). Il server li accetta su ogni pezzo,
   ma oggi il dominio usa solo quelli della forma di governo; lo schermo li mostra anche su un altro pezzo che ne ha
   già. Domanda: va bene, o servono già su un tipo di possedimento?
3. **«Registra» chiede la nota con la finestra del browser** (come le conferme delle missioni). Domanda: va bene, o
   la vuoi scritta nella riga?
4. **La categoria delle valute** (D323, D325) non si cambia da qui: la moneta di conto sì (con la conferma che
   riscala valori e cambi). Ipotesi: la categoria resta quella del seme («Valori»). Domanda: serve sceglierla da qui?
5. **La posizione** si scrive a numeri (piano, x, y): la mappa è un contratto (D289, STUDIO_MAPPA).

Da sapere, senza domanda:

- Ogni scelta è per id (menu), mai testo libero; gli errori del server arrivano come messaggio.
- Un regno nuovo nasce senza pezzi; un possedimento nuovo chiede nome, tipo, titolare e contenitore, il resto nella
  scheda.

## Percezione dell'avversario (da progettare, D243)

**Ora un pezzo solo con tutti i contratti di segretezza: la visione (D354).**

L'autore (01/12): più avanti certe abilità danno una percezione graduale delle informazioni dell'avversario, fino a leggerne la scheda. Senza percezione il giocatore vede il nome e la fascia di livello (D243). Come pezzo concesso da una fonte (D112), non come caso del programma. Una scala proposta, da decidere:
1. nome e fascia di livello (senza abilità);
2. stato: barra della vita senza numeri, o «ferito / grave / quasi a terra», e gli status visibili;
3. numeri: vita e risorse esatte, livello vero;
4. difese: difesa, evasione, resistenze, immunità;
5. scheda: tutta, abilità comprese.

Da decidere con l'autore: i livelli; se la percezione si usa sul bersaglio (attiva, con durata e ricarica) o vale sempre (passiva); se un avversario può nasconderla (uno status «celato»).

Oggi il giocatore vede ancora la vita dei nemici in due posti, che la percezione dovrà filtrare: le righe del registro del gesto («Lupo grigio A subisce 486 danni. HP 32.994.») e la plancia dello scontro strutturato. La lista dei bersagli e la stima (niente «lanci per abbatterlo» su un PNG o un esemplare) seguono già D243.

## Prova al tavolo delle missioni (notte 01–02/12, copia dei dati alla 0064)

Provato nel browser sulla copia, con il Master e il giocatore di prova:
- Il Master apre «Lupi al guado» dal promemoria in pochi secondi (titolo, rarità Raro, Gruppo di Alba Chiara, origine Capitano Orsino); subito l'avviso «nessun finale aperto».
- Aggiunge «Abbatti i lupi» con conteggio 3 e il finale «Il guado è sicuro» (committente Capitano Orsino, scadenza 2 ore, condizione l'obiettivo, ricompensa probabile «Taglia della guardia», Raro): l'avviso sparisce, il finale mostra «scade fra 2 h».
- Con tre «+» il conteggio arriva a 3 di 3 e l'obiettivo si spunta da solo (D258); il finale diventa «pronto» ma resta aperto (D257); «Chiudi» apre la finestra con le ricompense vere e «chi incassa», e chiude.
- Il giocatore di Kelvin trova la missione chiusa nella «Storia» come «riuscita»; propone «Riportare il gatto di Marta»: senza rarità il modulo lo ferma con «una missione nasce con la sua (D275)», con la rarità la proposta arriva al Master come richiesta.

Difetto trovato e corretto:
- **La scheda del PG mostrava ancora i −/+ delle risorse** («spostano la risorsa del 10%») anche al giocatore, che il server rifiuta («Solo il Master può modificare: resources»), residuo di prima di D225. Ora la scheda mostra solo le barre; il Master ha la sua «Rettifica» (segnata nel registro), come sulla plancia.

Da guardare:
- Chiudendo una missione dal promemoria non ho visto un messaggio con l'esito delle consegne: la finestra si chiude e la missione sparisce dal promemoria (con una ricompensa solo testo non c'era niente da consegnare; da riprovare con una voce del catalogo). *Risposta: corretto (scelta 3945): l'esito resta in un riquadro del promemoria e dell'editor finché il Master non lo toglie, e dice anche quando non c'era nulla da consegnare.*
- La tab «Missioni» della scheda conta 0 quando ci sono solo missioni nella storia: conta le aperte. Va bene? *Risposta: D283: la tab ha le sue sezioni, ognuna con il suo numero (la «Chiuse» conta la storia); il numero sulla tab resta quello delle aperte.*

## Prova al tavolo degli esemplari (01/12, copia dei dati alla 0059)

Provato nel browser sulla copia, con il Master di prova (un incontro «Imboscata al guado», 3 Lupi grigi di livello 60, e «Goblin nel fienile»):
- «Avvia»: nascono Lupo grigio A, B, C, ognuno con la sua vita (33.480) e la sua «Rettifica» nel pannello.
- Kelvin colpisce Lupo grigio A da «Usa abilità» (critico, 486 danni): il pannello dell'incontro mostra 32.994 / 33.480.
- Un lupo agisce con i numeri della scala (D238): stima su Kelvin 64% di colpire, 7992–11.988 danni (non applicato).
- «Turno successivo»: un Veleno da 100 sul Lupo B toglie 100 HP e il messaggio lo dice; la durata scala di 6 secondi.
- «Sospendi»: i lupi escono dalla lista delle entità; «Avvia» li rimette, stessi id e stesse ferite.
- «Scontro» dall'incontro in corso: entrano gli stessi tre lupi con le loro ferite, nessun doppione (D236); «Turno successivo» a scontro aperto è rifiutato (D240).
- Chiuso l'incontro, i lupi non sono più al tavolo; il gesto su uno di loro risponde «Lupo grigio A non è al tavolo.».
- Rettifica del Goblin A dal pannello: HP 340 → 120, con il messaggio.

Difetti trovati e corretti:
- **Cambiando chi agisce, restavano i bersagli e il risultato di prima**: il Lupo B si trovava il Lupo A già scelto «nemico». Ora cambiare chi agisce svuota i bersagli e l'ultimo risultato.
- **Mancava «Scontro» a incontro in corso**: c'era solo per gli incontri non avviati, quindi D236 non si raggiungeva dalla plancia. Ora è fra i pulsanti dell'incontro in corso.

Domanda per l'autore:
- **Il giocatore vede la vita esatta delle creature al tavolo** (nella lista dei bersagli: «Goblin A 120 / 340»), mentre dei PNG vede solo il nome (D231). È così da prima per gli esemplari. Va bene, o deve vederne solo il nome (o una barra senza numeri)? **Risposta: il nome e la fascia di livello (D243); fatto nella lista e nella stima. Il resto è la percezione graduale, sotto.**

Visto, non toccato:
- Un incontro si può chiudere mentre uno scontro aperto da lui è ancora in corso: le sue creature restano nello scontro ma non sono più nella lista delle entità.

## Esemplari dell'incontro (D234–D242)

Revisione `0059`. Scelte tecniche 3750–3762 in DECISIONI_TECNICHE; codice in `app/incontri.py`; test in `test_d234_d237.py`, `test_forge.py::test_live_encounter_and_board` e `frontend/tests/d234_d237.test.ts`.

Che cosa cambia al tavolo:

- **«Avvia» fa nascere le creature**: un esemplare per creatura, con la sua barra di vita e la «Rettifica» nel pannello dell'incontro. Spariscono «− Vita» e «+ Vita» per riga: un colpo si dà con «Usa abilità», un numero con la rettifica. Gli esemplari sono nella lista delle entità finché l'incontro è in corso.
- **Sospendere toglie le creature dalla lista**, «Avvia» le rimette con le ferite di prima; **chiudere** le toglie per sempre (restano salvate). Un esemplare che non è al tavolo non si colpisce né si rettifica nemmeno indicandolo per id (404).
- **«Scontro» da un incontro usa le sue creature**, ferite comprese, e se l'incontro non era avviato lo avvia (scelta 3757). Ciò che succede nello scontro resta alle creature dell'incontro, anche dopo la chiusura dello scontro.
- **«Turno successivo»** (era «Prossimo turno») fa passare 6 secondi per i PG del gruppo dell'incontro e le sue creature vive: veleni e rigenerazioni agiscono, gli status scalano, le ricariche scorrono. Il messaggio dice che cosa è successo. Con uno scontro aperto da quell'incontro è rifiutato: i turni li conta lo scontro.
- Un incontro che era in corso con creature ferite (la vecchia Vita per riga) riparte a vita piena: la revisione non converte (D59).
- **Un esemplare che non è di nessun incontro e non è nello scontro in corso non è più al tavolo** (scelta 3753): prima lo era se non era in nessuno scontro. Nessuna strada del programma ne crea, quindi al tavolo non si vede differenza.

Domande per l'autore: **risposte l'01/12** (D238–D242).

1. **Uno scontro aperto da un incontro mai avviato lo avvia** (scelta 3757): l'incontro diventa quello in corso e le sue creature nascono come con «Avvia». Ipotesi adottata: così, una sola strada per far nascere le creature. Domanda: va bene, o lo scontro deve lasciare l'incontro com'era? **Risposta: così (D239).**
2. **«Turno successivo» con uno scontro aperto dallo stesso incontro è rifiutato** (scelta 3759), perché lo scontro fa già passare il tempo a ogni fine turno. Ipotesi adottata: così. Domanda: va bene, o il turno dell'incontro deve far passare il tempo solo a chi non è nello scontro? **Risposta: così (D240).**
3. **«Turno successivo» non fa scattare «inizio turno» e «fine turno»** (D221: solo in scontro): agiscono danni e cure a turno, durate, ricariche. Ipotesi adottata: così. Domanda: il turno dell'incontro conta come turno per quegli inneschi? **Risposta: no, solo in scontro (D241).**
4. **Gli esemplari fuori dallo scontro non hanno i numeri della loro riga** (scelta 3760): nel gesto un Goblin dell'incontro colpisce e schiva con i valori predefiniti del motore e l'attacco di base del suo livello, nello scontro strutturato con quelli della riga (precisione 75, evasione e attacco dalla scala, taglia). È così da prima (D205, i dati della specie sono da progettare). Ipotesi adottata: lasciato com'è. Domanda: vale per gli esemplari anche D233 («chi non ha statistiche ha i numeri di una creatura della scala del suo livello»)? **Risposta: sì (D238); fatto.**
5. **Anche la rettifica del Master rifiuta un esemplare che non è al tavolo** (scelta 3754): D235 dice «non sono più bersagli», e la rettifica passa dallo stesso punto del gesto. Ipotesi adottata: così (per correggere la vita di una creatura il Master riprende l'incontro). Domanda: va bene? **Risposta: così (D242).**

Da sapere, senza domanda:

- **Nessuna schermata è stata aperta in un browser.** Il pannello dell'incontro con gli esemplari e la rettifica, e il messaggio del «Turno successivo», sono provati dal controllo dei tipi e dai test, non a mano.

## Prova al tavolo dell'01/12 (copia dei dati alla 0058)

Provato nel browser sulla copia, con il Master e il giocatore di prova:
- «Usa abilità» del Master: si sceglie chi agisce (PG e PNG), l'abilità, i bersagli; la stima si aggiorna da sola («Deniel: 192 danno · 95% di colpire») e «Tira e applica» scrive sulla scheda (Deniel 7750 → 7558, carta della plancia aggiornata, righe nel registro di Kelvin).
- Rettifica del Master: Deniel HP 7558 → 7000, con «rettifica del Master» nel registro.
- Simulatore: un PG o una creatura inventata contro un bersaglio inventato (danno a colpo, atteso, colpire, critico, lanci per abbatterlo).
- Plancia del giocatore: niente −/+, Danno, Cura, Spendi né Rettifica; il suo «Usa abilità» ha i PNG fra i bersagli, con il solo nome (D231).

Difetti trovati e corretti:
- **Più bersagli su un'abilità a bersaglio singolo**: si potevano scegliere, ma il motore colpiva solo il primo (il registro diceva «su Corax, Deniel»). Ora la lista delle abilità dice quanti bersagli ognuna raggiunge (`max_bersagli`, dalla forma dei suoi effetti), l'interfaccia fa prendere al nuovo bersaglio il posto del più vecchio, e il gesto rifiuta i bersagli in più («Colpo secco raggiunge un solo bersaglio.»). — test: `test_gesto.py::test_a_single_target_ability_takes_one_target_and_the_list_says_how_many`, `frontend/tests/gesto.test.ts`
- **Un bersaglio a terra** dava «Scegli un bersaglio valido.»; ora dice chi e perché («… è a terra: non può essere scelto come bersaglio.»). — test: `test_gesto.py::test_a_downed_target_is_named_in_the_refusal`
- **La barra fissa della plancia del giocatore** tagliava i numeri di HP, MP e SP («HP :»): tolti i −/+, la riga aveva ancora tre colonne. Ora una sola.

Domanda per l'autore:
- **I PNG scritti a mano non hanno punti vita.** Sulla copia tutti e quattro i PNG (Marta, Orsino, Teodoro, Elena) sono di prima della sezione PNG: hanno livello ma nessuna statistica, quindi HP 0 su 0. Per il motore sono «a terra» (scelta 3669) e non si possono colpire né far agire; la rettifica del Master non basta, perché porta un valore fra 0 e il massimo, che è 0. Come devono avere i loro numeri? Per esempio dal livello come una creatura della scala, oppure solo quando il Master li ricompone dai preset della sezione PNG. **Risposta: dal livello, come una creatura (D233); fatto.**

Piccole cose viste, non toccate:
- Una cura su chi è già al massimo scrive «Kelvin recupera 0 HP. HP 2.815.» nel registro.
- Nessun PG della copia ha abilità attive del catalogo: «Usa abilità» si è provato con l'attacco base e con gli usi degli oggetti.

## Prova al tavolo del 30/11 (copia dei dati alla 0057)

Provato nel browser, con un Master e un giocatore di prova creati solo sulla copia:
- Una passiva con l'immunità al Veleno, creata da Mondo → Abilità e data a Kelvin già avvelenato: il Veleno si toglie (D203); un Veleno nuovo è rifiutato con «Kelvin è immune a Veleno».
- Il Veleno sulla plancia del PG morde a fine turno (−30).
- «Il tempo passa» dalla Campagna, 5 minuti: Eric perde 1000 PV di Veleno (50 turni × 20) e ne rigenera 61; nessun errore.
- Una bacchetta impilabile data in 3 copie; dandole 2 cariche che tornano in un'ora la pila si divide in 3 copie piene, con un messaggio che lo spiega (D204, D218). Usata due volte dall'inventario (uso: il miracolo Cura, D182): a zero cariche «Usa» è spento e il server rifiuta con «tornano fra 1 h»; dopo un'ora di gioco tornano tutte.
- Il giocatore passa una bacchetta a Eric (D180) e propone un oggetto nuovo per Kelvin; il Master lo accetta e Kelvin lo riceve (D6).
- Nessun errore del server.

**Difetti trovati e corretti**
- Dopo «Dai un'abilità» la plancia e la scheda non rileggevano il personaggio: lo status tolto dall'immunità restava sullo schermo fino al polling. Ora si rilegge la scheda intera.
- Il catalogo contava le pile, non le copie («1 copia nel mondo» per una pila di 3). Ora conta le quantità (test in `test_oggetti_a.py::test_master_gives_stackable_items_into_one_instance`).
- Il registro dell'uso mostrava le cariche di prima dell'uso («cariche 2/2» dopo averne spesa una). Ora una nota dice quelle rimaste (test in `test_pacchetto_b.py::test_an_item_charge_is_spent_and_comes_back_like_every_recharge`).
- Nell'editor dell'uso i campi grado, cariche e ore, una volta scritti, erano numeri senza nome. Ora hanno la parola accanto.

**Non provato**: lo scudo di una passiva in scontro (D219), il percorso guidato per proporre un incantesimo, «Usa abilità» dalla plancia, PNG e creature nel tempo che passa (il gruppo ha solo PG).

**Piccole cose viste, non corrette**
- La stima di un uso che cura chi è pieno dice «cura 0–0», senza la potenza.
- Uno status appena applicato sulla plancia mostra la durata in minuti («2 min»), dopo il primo turno in turni («19 turni»).
- Aperto il modulo «Nuova richiesta», non c'è un pulsante per chiuderlo.

## Ottimizzazione TRIZ, giro 2

Solo rifattorizzazioni e prestazioni, nessun cambiamento al tavolo (scelte tecniche 3950–3980 in DECISIONI_TECNICHE). La serie dei test è la stessa: 1447 prima, 1450 dopo (i 3 in più sono di `test_memo.py`), in ~10 min con `-n 2` sia prima sia dopo.

**Misure** (`GET /api/forge/board`, la plancia del Master che il frontend chiede ogni 5 s; DB del seed, 6 PG, client di test, media di 50 chiamate; la risposta è identica prima e dopo):

| | istruzioni SQL | ms per chiamata |
|---|---|---|
| seed, prima | 290 | 187 |
| seed, dopo | 136 | 116 |
| ogni PG con 2 status addosso, prima | 494 | 324 |
| ogni PG con 2 status addosso, dopo | 181 | 147 |

Da dove veniva il costo: le fonti vincolanti di un portatore (`concessioni.vincolanti`) calcolate tre volte per PG, ognuna rileggendo l'albero delle classi; il catalogo degli status (`status.definizioni`, ~17 ms) ricalcolato per ogni PG che ha uno status; due query per PG per il nome della classe. Ciò che resta è per PG e vero (statistiche, modificatori, status addosso, ~25 istruzioni a testa).

1. **Il passo dopo: dividere la plancia.** Il carico di `board` mescola ciò che cambia a ogni turno (party, incontro attivo, registro) con ciò che cambia di rado (biblioteca della Forgia, conteggi, PNG). Dividerlo in due chiamate, la seconda chiesta solo quando cambia qualcosa, toglierebbe gran parte del lavoro dei 5 s. Cambia ciò che il frontend chiede: non fatto in questo giro.
2. **La memoria per sessione non vede le scritture di un'altra richiesta nello stesso istante.** Dentro una stessa richiesta il catalogo degli status si legge una volta: se nel frattempo un'altra richiesta lo modifica, questa finisce con quello di prima (prima lo rileggeva a ogni chiamata). Una richiesta dura millisecondi e la risposta successiva è giusta; le definizioni delle risorse si comportavano già così. Te lo segnalo solo perché è una scelta.
3. **Un id assurdo (oltre gli interi di SQLite) nelle rotte di un PG** dà ancora un errore 500 dove lo dava prima; solo la mappa dei legami risponde 404. Estendere a tutte le rotte il 404 di `accesso.mio_pg` è una riga: lo faccio? *Risposta: sì, deciso: `accesso.per_id`, 404 su ogni rotta di un PG o di un PNG e sulle missioni (scelta 3947).*
4. **Un PNG può avere titoli e classi?** Oggi `titoli.dai` e `classi.dai` accettano solo un PG, mentre devozione e talenti accettano anche un PNG (D137, D143). Il nucleo comune (`app/possesso.py`) non lo decide: servirebbe la colonna del PNG sulle righe di titoli e classi (una revisione), come per i talenti. L'ho lasciato com'è. *Risposta: D282, sì, come devozioni e talenti (revisione 0066, scelte 3948–3949).*
5. **Non fatto: un aiuto unico per «ciò che il giocatore vede degli status»** (`visibili_a`). I filtri sono di due forme diverse: sulle righe (`visibile_al_giocatore`, in `status_istanze`) e sui dizionari del motore e dei registri (`nascosto`, in `engine.py`, `routers/combat.py`, `routers/forge.py`); il motore è senza dipendenze e non deve importare `status_istanze`. Un pezzo comune andrebbe pensato insieme alla forma dei dati, non solo spostato.

## Ottimizzazione, giro 3

Solo rifattorizzazioni, prestazioni e igiene dei test, nessun cambiamento al tavolo (scelte tecniche 4100–4111 in DECISIONI_TECNICHE). Serie normale: 1486 prima, 1485 dopo (+1 in `test_memo.py`, −2 passati fra le storiche); storiche 135 → 137; tutta la serie (`-m ""`) 1621 → 1622, tutti verdi (11 min con `-n 2`).

**Misure** (letture dei regni del Master; DB del seed più una catena di quattro vassallaggi con tre città ciascuno, un contratto per vassallaggio, una ricorrenza, una relazione, tre seggi occupati, l'orologio avanti di 8 anni; client di test, mediana di 7 chiamate; **le risposte sono identiche prima e dopo**, confrontate in JSON — la storia a meno di `creato_at`, che è l'ora vera della scrittura):

| | istruzioni SQL prima | dopo | ms prima | dopo |
|---|---|---|---|---|
| `GET /api/regni` (12 regni) | 302 | 128 | 93 | 46 |
| `GET /api/regni/{Valeria}` | 145 | 49 | 48 | 21 |
| `GET /api/regni/{Valheim}` | 114 | 43 | 40 | 18 |
| `GET /api/regni/avvisi` | 123 | 38 | 42 | 18 |
| `GET /api/regni/dominio` (Valeria, catena di 3) | 59 | 26 | 21 | 13 |
| `GET /api/regni/pubblici` | 81 | 43 | 29 | 18 |
| `GET /api/regni/possedimenti` (26) | 151 | 26 | 55 | 16 |
| `GET /api/regni/vassallaggi` | 136 | 36 | 48 | 19 |
| `GET /api/regni/pezzi` | 6 | 7 | 6 | 6 |

Da dove veniva il costo: la sessione dimentica le entità che nessuno tiene, quindi la stessa voce (un nome), lo stesso tipo di possedimento, lo stesso PG o PNG (tre istruzioni: con statistiche e risorse) si rileggevano a ogni riga; il dominio di un vassallo si ricalcolava per ogni contratto e per ogni livello sopra di lui; numeri e posizione si leggevano possedimento per possedimento. `pezzi` fa un'istruzione in più (i nomi di tutte le voci, letti una volta).

**Serie dei test** (`-n 2`, questa macchina, mentre nient'altro girava): serie normale prima 350 s (1486 test), dopo la parte A 346 s (1487), dopo le storiche alla 0064 342 s (1485). Le prove delle letture dei regni sono rapide (la catena era il costo, non il test): il guadagno della serie viene dalle due prove di revisione passate fra le storiche (~6 s di CPU, ~3 s con due processi). I tempi della serie qui oscillano di qualche secondo da una corsa all'altra.

Non fatto, da decidere:
1. **`GET /api/regni` legge ancora sette righe per regno** (capitale, altri nomi, popoli, mercato, cambi, relazioni, seggi: 84 delle 128 istruzioni con 12 regni). Leggerle una volta per tutti i regni è fattibile senza cambiare la risposta, ma allunga `regno_api` di un parametro per ogni tabella; con una dozzina di regni non vale ancora la pena. Lo faccio quando i regni diventano molti (le schermate del passo 2)?
2. **Un PG o un PNG letto per il solo nome** porta con sé statistiche e risorse (caricamento eager del modello: tre istruzioni). Regni (titolari, occupanti) e missioni (`_entita`) ne leggono solo il nome. Un caricamento leggero cambierebbe le opzioni del modello, che valgono per tutto il programma: non toccato.
3. **Il tipo di un'entità e il suo modello** («pg» → `Character`, «npc» → `Npc`, «creatura», «gruppo», «voce», «regno», «seggio») sono scritti in sette dizionari (`gesto.ENTITA`, `oggetti.TIPI_PORTATORE`, `pg_abilita.TIPI`, `status_istanze.TIPI`, tre in `missioni.py`, `regni.TITOLARI/AMMINISTRATORI/OCCUPANTI`). Un pezzo solo (un registro, e ognuno dice quali tipi ammette) è la mossa giusta, ma tocca sette moduli fuori dai regni: lo faccio in un giro a parte?
4. **Le rotte delle missioni traducono i rifiuti per tipo** (`MissioneNonTrovata` → 404, `MissioneInConflitto` → 409), le altre (catalogo, regni) per parole (`rotte.errore`: «… non trovato.» → 404, i `conflitti` → 409). Unirle cambierebbe alcuni codici delle missioni (non tutti i loro «non trovata» finiscono allo stesso modo): resta così.
5. **La memoria per sessione tiene ora anche entità e domini** (scelta 4104, 4105): vale la stessa avvertenza del giro 2 (punto 2): dentro una richiesta, una scrittura fatta nello stesso istante da un'altra richiesta non si vede fino alla risposta successiva. Prima un PG riletto a metà richiesta poteva già essere quello nuovo.
6. **`_ora()`** (l'ora vera della scrittura, ISO) è copiata in dieci moduli: è una riga, lasciata.

## Prove al tavolo del 02/12 (maledizioni, inserimento, famigli, memoria del catalogo)

Sul DB di prova (copia dei dati veri, salito dalla 0071 alla 0074 all'avvio), da Master e da giocatore.

- **Maledizioni**: la tab mostra «Braccio degli antichi»; il Master dà e toglie, anche nascoste; una nascosta il giocatore non la riceve nemmeno dall'API; il Maleficium sta fra i domini, senza dio. Corretti: la ✕ ora chiede conferma; nel pannello dei domini «altri nomi» e «deriva da» vanno a capo invece di schiacciarsi.
- **Inserimento**: «+ Crea» al volo di un oggetto da una concessione (nasce abbozzo, il contatore «1 da completare» lo filtra); «Duplica» → «(copia)»; «Crea e nuova»; obiettivi in blocco con «×4» = conteggio; a 375 px nessuno scroll orizzontale. Corretto: singolare nel contatore.
- **Famigli**: Celsius (Lv 56) e Fahrenheit (Lv 3) convertiti, «Controllo 2 / 1 · oltre il limite»; «Lega» resta spento oltre il limite finché il Master non spunta «oltre il limite»; Lupo grigio VIT 20 +4/livello → Zanna Lv 1 VIT 20, Lv 11 VIT 60, vita dalle formule (400 → 1000); il giocatore vede, un suo POST è 403. Corretto: niente «·» in fondo alla riga di un esemplare senza statistiche.
- **Memoria del catalogo (giro 5)**: dopo ogni scrittura la richiesta dopo vede il dato nuovo, per il Master e per il giocatore: crescita della specie 4 → 5 → 4 (VIT 60 → 70 → 60), rarità «raro» e il suo moltiplicatore 3 → 1,5 (VIT 140 → 80), un titolo con +50 STR e poi senza (170 → 220 → 170).
- **Da sistemare, solo schermate**: nel «+ Lega pet» la specie è ancora un menu senza ricerca (i due lavori sono andati in parallelo: si passa a `SceltaRicerca`); il bestiario non ha «Duplica».

## TRIZ, giro 4: le tensioni del 02/12

Le tensioni nate nella giornata (regni, organizzazioni, reputazione, maledizioni, famigli, test), con la mossa TRIZ. «Fatto» = deciso con l'autore o senza effetti al tavolo; «Domanda» = cambia il modello, si chiede.

| # | Tensione | Mossa | Esito |
|---|---|---|---|
| 1 | Regni, associazioni, casati e party: quattro sistemi simili | Unire (Agostino) | Fatto: D329–D332 |
| 2 | Segretezza in quattro forme (status nascosti, fascia dell'avversario, regni pubblici, `rivelato_a`/`visibile_a`) e altri «lo vede solo il Master» | Unire + due lati (lettura e furtività) | Fatto: D354, contratto |
| 3 | Limite dei pet: libertà del giocatore contro scontri affollati | Risorsa emergente al posto di una regola fissa | Fatto: D350 |
| 4 | Maledizione: un male, ma non la toglie un dissolvi qualsiasi | Proprietà del ramo, ereditata (non un'eccezione) | Fatto: D341–D342 |
| 5 | Una sola entità, due schermate: i seggi di una gilda (successione, elettori) si danno solo in Regni | Riusare: lo stesso pannello dei seggi nella scheda dell'organizzazione | Da fare (solo schermate, nessuna regola nuova) |
| 6 | Gli inneschi nascono per sistema: `innesco_regno`, `innesco_reputazione`; ne arriveranno per missioni segrete, maledizioni, pet | Unire: un innesco solo (quando, ogni quanto) con un effetto che è un'azione verso un'entità per id | Fatto: D358, revisione 0075 (sotto, «D358–D359») |
| 7 | Eliminare o archiviare: un party si elimina, le altre organizzazioni si archiviano | Omogeneità: tutto si archivia; sciogliere un party è archiviarlo (la storia resta) | Fatto: D359 (sotto, «D358–D359») |
| 8 | Bonus e malus scritti (maledizioni, passive dei pet, gilde segnaposto) contro effetti che il programma applica | Azione preliminare: l'abbozzo (D6) resta testo ma entra in un elenco «da completare» che il Master smaltisce | **Domanda 3** (lega con l'inserimento dei dati) |
| 9 | Conversione dei dati veri contro il loro azzeramento all'hosting (D59) | Spostare lo sforzo: meno conversioni rifinite, più cura dei processi di creazione | Fatto: è il lavoro sull'inserimento dei dati |
| 10 | Test lenti (85% del tempo in richieste vere, 100–200 istruzioni SQL l'una) contro prove vere | Azione preliminare: memoria per richiesta delle definizioni del catalogo, come i regni nel giro 3; risposte identiche | Fatto: giro 5, scelte 4450–4456 (memoria del catalogo che resiste alle scritture dello stato; risposte identiche, −12% di istruzioni SQL, fino a −43% nelle scritture a passi). Sotto, «Ottimizzazione, giro 5» |

Domande (da fare all'autore al ritorno):
1. **Un innesco solo** per tutti i sistemi (una tabella, con l'effetto che punta a un'azione: cambia reputazione, cambia una statistica di regno, applica uno status, apre una missione…) al posto di una tabella per sistema? Le due di oggi si convertirebbero.
2. **Sciogliere un party** lo archivia (come ogni organizzazione) invece di cancellarlo?
3. **Un elenco «da completare»** per il Master: gli abbozzi (specie, abilità, status creati al volo o dalle conversioni) e le descrizioni che aspettano i loro pezzi, da smaltire uno dopo l'altro?

## D358–D359: un innesco solo, il party sciolto si archivia

Revisione 0075; scelte 4550–4566; prove in `backend/tests/test_d358_d359.py`. Sulla copia dei dati veri gli inneschi erano zero: la conversione non ha righe da portare.

**Da provare al tavolo**
- Campagna → Regni, un regno: «+ Innesco» ogni 7 anni con una missione da proporre; «Il tempo passa» di 7 anni: il toast dice «Un innesco è scattato» e la riga «Inneschi» del pannello lo nomina; l'avviso è nei regni; «Registra» con una nota → la storia.
- Un vassallaggio: «+ Contratto» (10% della Ricchezza ogni anno); scattato, «Registra» propone il dovuto e non sposta niente; rotto il vassallaggio, il contratto si ferma.
- Mondo → Organizzazioni → Reputazione: «+ Innesco» (Kelvin −3 verso Luxor ogni anno); scattato, «Registra» cambia la reputazione una volta per scatto; «Ferma» e «Riattiva».
- Catalogo → Gruppi: «Sciogli» un party con due PG: sparisce dall'elenco, in Mondo → Organizzazioni c'è come archiviato con i due membri; i due non sono più «insieme» (un'aura «finché lo mantiene» del paladino cade); possono entrare in un altro party; riportarlo fra gli attivi con uno dei due in un altro party dà l'errore con il nome.

**Ipotesi prese senza chiedere (le più semplici)**
1. **Le missioni del party sciolto restano** com'erano (la chiusa come storia, l'aperta aperta: il Master la chiude o la annulla). Prima, eliminando il gruppo, l'aperta se ne andava. Se l'autore vuole che sciogliere annulli le aperte, è una riga in `gruppi.sciogli`.
2. **Archiviare vale per ogni organizzazione**, non solo per il party: i membri di un'organizzazione archiviata non contano più per l'esclusiva del tipo, non fanno «insieme», e nell'archiviata non entra nessuno. Un regno archiviato prima teneva l'esclusiva dei suoi membri; ora no.
3. **Un'organizzazione archiviata non dà avvisi dei suoi inneschi** (come i regni archiviati prima): gli inneschi restano, e tornano a scattare se torna fra gli attivi (con tutti gli scatti nel frattempo).
4. **«Non ancora scattato» è 409 per ogni innesco** (la reputazione dava 422).
5. **Un innesco «avviso» di un PG** si può creare dalla rotta (nessuna schermata lo offre oggi); registrato non scrive storia (la storia è dei regni).
6. **I tipi di azione** sono quelli di oggi (avviso, dovuto, reputazione). Quelli nominati da D358 per dopo (applica uno status, apre una missione) li aggiungeranno i loro sistemi, ognuno con la sua colonna per id se serve.

**Da sistemare, solo schermate**: le viste degli inneschi sono ancora due (regni e reputazione); una pagina unica «Inneschi» con il filtro per azione è a portata (la rotta c'è).

## Ottimizzazione, giro 5

Tensione 10 del giro 4. Solo prestazioni, nessun cambiamento al tavolo (scelte 4450–4456 in DECISIONI_TECNICHE). Codice in `backend/app/memo.py` (`di_catalogo`, `STATO`), e chi lo usa: `catalogo`, `classi`, `concessioni`, `modificatori`, `organizzazioni`, `pg_abilita`, `regni`, `reputazione`, `risorse`, `statistiche_fonte`, `status`, `status_istanze`; prove in `test_memo.py` (6 nuove).

**Misura** (uno script fuori dal repo, sul DB del seed con il client dei test: 310 richieste, cioè ogni `GET /api/…` senza parametri, la scheda, le abilità e gli oggetti di ogni PG, missioni, regni e status addosso, come Master e come i due giocatori, poi status dati, level up, tempo che passa, abilità date e create, ognuno seguito dalla rilettura della scheda; istruzioni contate con `before_cursor_execute`). **Le 310 risposte sono identiche** prima e dopo (codice e JSON con `sort_keys`, a meno degli orari veri). Istruzioni in tutto: 8975 → 7925 (−12%). Per richiesta (media):

| rotta | prima | dopo |
|---|---|---|
| `POST /api/tempo/avanza` (2 PG) | 268 | 152 |
| `GET /api/characters/{id}/abilita` (Master) | 218 | 186 |
| `GET /api/gesto/entita` (Master) | 187 | 164 |
| `POST /api/status/portatori/pg/{id}` | 161 | 111 |
| `GET /api/characters` (Master) | 156 | 130 |
| `GET /api/forge/board` | 156 | 133 |
| `POST /api/characters/{id}/level-up` | 119 | 98 |
| `GET /api/scontri/candidati` | 108 | 85 |
| `GET /api/characters/{id}` (Master, 18 letture) | 94 | 82 |
| `GET /api/characters/{id}` (giocatore) | 97 | 86 |
| `POST /api/abilita` | 78 | 74 |
| `GET /api/abilita` | 71 | 67 |
| `GET /api/regni`, `GET /api/missioni`, `GET /api/png/…` | uguali | |

Dove: le scritture a passi (il tempo, uno status, un level up) rileggevano le definizioni del catalogo dopo ogni flush; ora le rileggono solo se qualcuno scrive il catalogo. Nelle letture il guadagno è piccolo: la memoria per sessione c'era già, e ciò che resta della scheda sono istruzioni diverse l'una dall'altra (~30 delle ~82 sono definizioni del catalogo, lette una volta per richiesta).

**Serie dei test** (`-n 2`, questa macchina, mentre nient'altro girava): prima 374 s di pytest (6 min 19 s in tutto, 1534 test, misurata su `a92c9da`), dopo 353 s (5 min 56 s, 1541 test: +7 in `test_memo.py`), circa −6%. Le storiche (`-m storico`): 140 test verdi, 549 s (il loro tempo è la catena delle revisioni, non le richieste). Il guadagno della serie è più piccolo di quello delle istruzioni: la maggior parte dei test fa letture e scritture sul catalogo (che buttano la memoria, com'è giusto) e il resto del tempo di una richiesta è Python (serializzare, calcolare).

Non fatto, da decidere:
1. **Una memoria del catalogo fra richieste** (di processo): il contatore di processo di `memo` la renderebbe corretta per ogni scrittura che passa da SQLAlchemy, e toglierebbe ~30 istruzioni a ogni scheda. Ma ogni scrittura fuori da SQLAlchemy la ingannerebbe: i test copiano il DB modello sopra quello dell'app (API di backup di SQLite) e un ripristino a mano farebbe lo stesso; servirebbe un controllo per richiesta (`PRAGMA data_version` per connessione, un'istruzione) o un aggancio in quei punti. Lo faccio? **Risposta: sì (D367). Fatto: sotto, «Ottimizzazione, giro 6: D367».**
2. **I modificatori e le fonti di un portatore** (`concessioni.vincolanti`, `modificatori.del_portatore`) si buttano a ogni flush, anche quando la scrittura non li tocca (l'orologio, una risorsa): in `tempo/avanza` sono ancora ~60 delle 152 istruzioni. Farli dipendere dalle sole tabelle che leggono è possibile, ma leggono anche attributi del portatore già caricato (la razza, la classe), che il registro delle letture non vede: va dichiarato a mano per ogni fonte. Non toccato.
3. **`db.get` di voci, titoli, regni** già letti si ripete quando la sessione li ha dimenticati (mappa delle identità debole, scelta 4100): qualche istruzione per scheda. Non toccato.

## Ottimizzazione, giro 6: D367

La memoria del catalogo vale anche fra una richiesta e l'altra. Solo prestazioni, nessun cambiamento al tavolo (scelte 4750–4758 in DECISIONI_TECNICHE). Codice in `backend/app/memo.py` (in fondo, «fra le richieste») e `backend/app/db.py` (`data_version`); prove in `test_memo.py` (7 nuove).

**Misura** (lo script del giro 5, sul DB del seed con il client dei test: 313 richieste, ogni `GET /api/…` senza parametri, la scheda, le abilità e gli oggetti di ogni PG, missioni, regni, status addosso, come Master e come i due giocatori, poi status dati, level up, tempo che passa, abilità date e create). **Le 313 risposte sono identiche** prima e dopo (codice e JSON con `sort_keys`, a meno degli orari veri), in due giri di misura su tre. Nel terzo cambiava l'ordine dei modificatori dei titoli nella scheda di un PG: il seed scrive `acquisito_at` al secondo, e quando una sua esecuzione scavalca un secondo l'ordine «dal più vecchio» cambia; succede anche senza D367, non dipende dalla memoria. Istruzioni in tutto: 7985 → 6489 (−19%); lo script nel suo insieme da ~24 s a ~22,5 s. Per richiesta (media):

| rotta | prima | dopo |
|---|---|---|
| `GET /api/characters/{id}/abilita` (Master) | 186 | 146 |
| `GET /api/gesto/entita` (Master) | 164 | 128 |
| `POST /api/tempo/avanza` (2 PG) | 156 | 129 |
| `GET /api/forge/board` | 133 | 97 |
| `GET /api/tickets/incanti/meta` | 131 | 108 |
| `GET /api/characters` (Master) | 130 | 90 |
| `GET /api/forge/meta` | 128 | 107 |
| `GET /api/gesto/entita` (giocatore) | 120 | 84 |
| `POST /api/status/portatori/pg/{id}` | 111 | 88 |
| `POST /api/characters/{id}/level-up` | 98 | 72 |
| `GET /api/scontri/candidati` | 85 | 68 |
| `GET /api/characters/{id}` (Master, 18 letture) | 82 | 57 |
| `POST /api/abilita/portatori/pg/{id}` | 72 | 51 |
| `GET /api/abilita` | 67 | 60 |
| `GET /api/characters` (giocatore) | 42 | 22 |
| `GET /api/characters/{id}` (giocatore) | 23 | 17 |
| `GET /api/status` | 22 | 13 |
| `POST /api/abilita`, `GET /api/gruppi` | 74, 29 | 75, 30 (+1: il `PRAGMA`, e la richiesta scrive il catalogo) |
| `GET /api/regni`, `GET /api/missioni`, `GET /api/png/…`, `GET /api/catalogo/export` | uguali o −1 | |

**Serie dei test**: vedi TEST.md. Nei test il guadagno è piccolo per costruzione: ogni test chiude le connessioni e copia il DB modello (connessione nuova → la memoria si butta), e molti test scrivono il catalogo.

Da sapere (rischi residui):
1. **Una scrittura dello stato confermata da un'altra connessione del pool butta la memoria** (non si distingue da una scrittura da fuori, scelta 4752). Con richieste in parallelo (il browser ne manda diverse) il risparmio cala; le risposte restano giuste. Si potrebbe distinguere contando le conferme dell'app mentre tengono il lock di scrittura di SQLite (una connessione «sentinella» letta prima e dopo ogni conferma): non fatto, più codice per un guadagno che oggi non si misura.
2. **Il controllo è una volta per sessione**: una scrittura da fuori fatta mentre una richiesta è in corso si vede dalla richiesta dopo (come già per la memoria della sessione).
3. **I valori con `copia=False` sono condivisi fra richieste e thread**: chi li modificasse sporcherebbe le richieste dopo (scelta 4756). Nessuno lo fa oggi.
4. **Un calcolo del catalogo non deve leggere oggetti dello stato già caricati senza SQL** (limite già scritto nel giro 5): prima l'errore restava nella sessione, ora passerebbe alle richieste dopo. Le definizioni di oggi non ricevono portatori.
5. Cinque calcoli restituiscono oggetti ORM e restano della sessione (scelta 4755): le concessioni di un gruppo di fonti, le righe vincolate delle statistiche, i tipi di possedimento, la scala e le fasce della reputazione. Renderli valori semplici toglierebbe altre istruzioni; non toccati (cambierebbe chi li usa).

## Regni, passo 2: le viste del giocatore (scelte 4120–4122)

Nessuna revisione. Codice in `backend/app/regni.py` (`del_pg`), `routers/regni.py` (`GET /api/regni/pg/{char_id}`, router `pubblico`); frontend `api/regniPubblici.ts`, `lib/regni.ts`, `pages/Regni.tsx`, `styles/regni.css` (nuovi), `App.tsx` (la rotta `/regni`), `layout/nav.ts` (la sottoscheda «Regni» del Diario del giocatore), `pages/Scheda.tsx` e `styles/app.css` (la cittadinanza della finestra di stato porta a `/regni?pg=`); regole in [REGOLE/regni.md](REGOLE/regni.md); test in `test_regni.py` (3 nuovi) e `frontend/tests/regni_giocatore.test.ts` (7 nuovi).

Che cosa cambia al tavolo:

- **Diario → Regni** (giocatore): a sinistra il PG (si sceglie in alto se ne ha più d'uno): di che regno è cittadino (si apre con un clic), da dove è partito, di chi è vassallo; i suoi possedimenti con tipo e posizione (il resto nel tooltip: amministratore, contenitore, portata, numeri); il dominio (statistiche, province, vassalli lungo la catena); le missioni del suo regno che conosce. A destra i regni del mondo con la ricerca e ciò che si sa del regno scelto (governo, culto, moneta, popoli, opportunità, chi siede, relazioni pubbliche in corso).
- **Scheda**: «Cittadinanza» nella finestra di stato è un collegamento alla pagina dei regni per quel PG.

Ipotesi adottate (dimmi se vanno bene):

1. **Il giocatore vede le statistiche del dominio del suo PG** (scelta 4120). D308 dice che «le statistiche del dominio sono del Master», ma parla dei regni; per il proprio PG ho assunto che il giocatore sappia quanto tiene. Dei vassalli vede solo chi sono e quanti possedimenti hanno, non i loro numeri (che però entrano nella somma). **Risposta: sì per il proprio; i domini degli altri si leggeranno con abilità apposite, dentro la percezione graduale (D328, contratto).**
2. **Di un PNG il nome, non l'id** (amministratore, vassallo, signore), come per chi siede in un seggio. Di un PG di un altro giocatore che è vassallo del tuo si vedono nome e id (l'id dei PG è già noto, es. `/api/missioni/destinatari`).
3. **Il contenitore di un possedimento** (la città che contiene il tuo quartiere) si vede con nome e id anche se è di altri: è geografia.
4. **Le missioni del regno** si mostrano anche chiuse (con «chiusa»): il cittadino le conosce comunque (D310). Il dettaglio resta in Missioni.

Non fatto:

- Ciò che il PG **amministra** senza tenerlo (D307) e i **seggi in cui siede** (D297): non sono nella risposta; li aggiungo se servono.
- Il **contratto di vassallaggio** (che cosa il PG deve al signore, D306) non si mostra: gli inneschi hanno testi del Master.
- La **storia** dei possedimenti (passaggi di mano) non si mostra al giocatore: nomina altri titolari.
- **Plancia di gioco**: nessun collegamento ai regni (la plancia è già piena; c'è quello della scheda).
- **Modalità mock** (`npm run dev:mock`): `api/mock.ts` non risponde a `/regni/pubblici` né a `/regni/pg/…`, la pagina mostra l'errore. *Chiuso da D411: il mock non c'è più.*
- Percezione graduale (D308) e mappa: contratti, come prima.

## D329–D332: una sola entità (revisione 0070, scelte 4200–4217)

Revisione `0070_organizzazioni`; codice in `app/organizzazioni.py` (nuovo), `app/gruppi.py`, `app/regni.py`, `app/missioni.py`, `routers/organizzazioni.py` (nuovo); regole in [REGOLE/associazioni.md](REGOLE/associazioni.md); test in `test_d329_d332.py`. Sulla copia del DB vero (0064 → 0070): 1 gruppo diventato party, 8 membri, nessun capogruppo, nessun riferimento nelle missioni; `migrations verifica`: «Tutto a posto».

Che cosa cambia al tavolo: niente di visibile nelle schermate di oggi (nessuna schermata nuova). Il gruppo cambia id (ora è l'id della sua voce): le pagine lo rileggono dall'elenco.

Ipotesi adottate (dimmi se vanno bene):

1. **Seme dei tipi**: Regno (cittadinanza, incassa chi chiude), Party (esclusiva, viaggiano insieme), Associazione (nessun flag), Gilda di giocatori (esclusiva), Casato (nessun flag). Mancano dei pezzi? **Risposta (02/12): vanno bene.**
2. **Un'associazione titolare di una missione** si comporta come un gruppo (i membri incassano, all'apertura o alla chiusura; «una sola» al capo), non come un regno. Il regno resta l'unico con «incassa chi chiude» (è un flag: lo si può dare a un altro tipo). **Risposta: sì, come un party.**
3. **Chi decide per un'associazione senza capo**: chi siede in un suo seggio con la facoltà di estendere le missioni, se ne ha; altrimenti ogni giocatore con un PG membro (come un party senza capogruppo).
4. **Conoscenza**: con più organizzazioni, basta che una dica «conosce» (la riga del PG vince sempre). Prima c'era un gruppo solo.
5. **I destinatari «gruppi»** di una condivisione (`/api/missioni/destinatari`) sono ora tutte le organizzazioni non archiviate che non sono regni (party, associazioni, casati), non solo i party.
6. **Entrare e uscire non va nella storia** dell'organizzazione (`regno_evento`); il rango che è un seggio sì (è un insediamento).
7. **Il nome di un party è unico fra tutte le organizzazioni** (le voci): creare un party con il nome di un regno è un 422.
8. **Gli elettori «gruppo» di un seggio** sono chi fa parte dell'organizzazione: per un regno anche i PG cittadini.
9. **Un esemplare di creatura** non ha livello, razza, titoli né classe: un requisito di questi lo ferma (salvo forzare).
10. **Eliminare**: un party si elimina davvero (`DELETE /api/gruppi/{id}`, come prima); per le altre organizzazioni nessuna rotta di eliminazione, si archiviano (come i regni).

Non fatto:

- Schermate (Master e giocatore) per le organizzazioni: solo le rotte.
- La reputazione verso un'organizzazione: passo 1b (D333–D336).

## D333–D336: la reputazione per id (revisione 0071, scelte 4220–4235)

Revisione `0071_reputazione`; codice in `app/reputazione.py` e `routers/reputazione.py` (nuovi), `app/missioni.py`, `app/serialize.py`; regole in [REGOLE/reputazione.md](REGOLE/reputazione.md); test in `test_d333_d336.py`. Sulla copia dei dati veri: 3 reputazioni di Kelvin convertite (Valeria, Marta la Locandiera, Luxor), 1 da collegare («Gilda dei Conciatori», che non c'è fra le organizzazioni); 0 gilde convertite, 2 da collegare (Eric «Lanterne di Valeria», Corax «Eclipse»): restano scritte nelle alleanze del profilo.

Che cosa cambia al tavolo: la tab Reputazione si legge e non si modifica più dalla scheda; la gilda non si scrive più nell'intestazione. Le etichette scritte a mano («Benvoluto», «Fiducia») lasciano il posto alle fasce (Amico, Venerato…).

Ipotesi adottate (dimmi se vanno bene):

1. **Il seme delle scale**: PNG ±10, organizzazioni ±100, regni ±1000, dei ±100; fasce a −100%, −60%, −20%, +20%, +60% della portata. I nomi delle fasce dei dei (Blasfemo, Inviso, Ignoto, Gradito, Eletto) sono miei.
2. **I valori sono interi.** La scheda di prima aveva decimali: si arrotondano.
3. **La ricompensa di una missione va a ognuno dei PG che incassano**, non al titolare (un gruppo o un regno non hanno reputazione: la hanno i PG). **Risposta: sì, a ogni PG che incassa, per intero.**
4. **«Verso il committente» vale solo se il committente è un PNG**; un committente PG o il Mondo non sono un bersaglio: la reputazione non cambia e il resoconto lo dice. Un obiettivo «verso il committente» usa il committente del finale raggiunto.
5. **Le gilde e i bersagli che non si trovano non si creano** nei dati veri: restano annotati nelle alleanze, da collegare a mano (creando l'organizzazione e rettificando). Nei dati di esempio invece nascono. **Risposta: «Lanterne di Valeria», «Eclipse» e «Gilda dei Conciatori» sono segnaposto; restano annotate. Dopo le schermate (passo 2) rifare la domanda: l'autore spiegherà nel dettaglio cosa sono, per intabellarle bene.** **Eclissi (= «Eclipse» di Corax) definita il 02/12: [allegati/eclissi.md](allegati/eclissi.md). «Lanterne di Valeria» e «Gilda dei Conciatori» non sono più validi: tolti (D339, revisione 0072).**
6. **La «gilda» della scheda di sempre** è la prima organizzazione del PG che non è un party né un regno, con il rango.
7. **Il giocatore non vede la storia** (i motivi del Master) né gli inneschi.
8. **Togliere una riga** la riporta a «nessuna reputazione» (che vale zero), e la storia lo ricorda.

Non fatto:

- Schermate del Master per scale, rettifiche, storia e inneschi: solo le rotte. Fino ad allora la reputazione si cambia dalle rotte.
- La reputazione verso un PG (D333 parla di organizzazioni, PNG e dei).

## Passo 2 del giocatore: organizzazioni e reputazione (scelta 4260)

Che cosa cambia al tavolo:

- **Scheda → tab Reputazione**: legge `GET /api/reputazione/pg/{id}`. Righe compatte raggruppate in Organizzazioni, PNG, Dei (ognuno per nome): nome (per le organizzazioni anche il tipo), una barretta centrata sullo zero, la fascia e il valore esatto con il segno. Al passaggio del mouse: la portata della scala e la fascia successiva con quanto manca. Il conto sulla linguetta resta quello della scheda (`reputation`).
- **Scheda → finestra di stato**: dove c'era «Gilda» ora c'è «Organizzazioni»: le prime due con il rango (party prima, poi associazioni e casati, poi i regni), «+N altre», tutte nel tooltip; il nome porta a `/regni?pg=…`.
- **Regni (`/regni`)**: a sinistra, sotto la cittadinanza, la sezione «Le mie organizzazioni» (nome, tipo, rango; tooltip con tipo e rango; la lista scorre nel pannello). Compare solo se il PG è visibile: un PG non visibile dà già il messaggio della pagina.
- **Backend**: ogni riga di reputazione porta anche `prossima_fascia` (scelta 4260).
- La modalità demo (mock) risponde alle due rotte, ricavandole dalla gilda e dalla reputazione della scheda di esempio.

Ipotesi adottate (dimmi se vanno bene):

1. **L'ordine della reputazione**: per tipo di bersaglio (organizzazioni, PNG, dei) e poi per nome, non per valore. Così un bersaglio si ritrova sempre allo stesso posto.
2. **L'ordine delle organizzazioni**: il party prima (con chi viaggia), poi le altre per tipo e nome, i regni dopo, le archiviate in fondo (in grigio).
3. **Nella finestra di stato** compaiono anche i regni di cui il PG è membro (in coda), anche se la cittadinanza è già accanto.
4. **La fascia successiva** è quella sopra; quella sotto (quanto manca per scendere) non si mostra.
5. **Il giocatore non vede storia né inneschi** (ipotesi 7 del passo 1): né nella tab né nelle organizzazioni, dove si vedono solo nome, tipo e rango.

Domande:

1. La sezione «Le mie organizzazioni» sta bene nella pagina dei regni, o preferisci una pagina sua nel menu del giocatore?
2. Il giocatore deve vedere qualcosa di più di un'organizzazione (la descrizione, il capo, gli altri membri del party)? Oggi la rotta manda solo nome, tipo e rango (D330).
   **Risposta (02/12): sì.** Fatto (scelta 4280): la rotta porta anche descrizione, capo (con il rango) e gli altri membri con il rango; per i tipi con la cittadinanza solo descrizione e capo. In «Le mie organizzazioni» la riga resta compatta (tooltip con capo e numero dei membri) e al clic si apre il dettaglio, con i membri in una lista che scorre. Anche la demo.
3. Ripresa dalla risposta 5 del passo 1: ora che le schermate ci sono, cosa sono nel dettaglio «Lanterne di Valeria», «Eclipse» e «Gilda dei Conciatori», per intabellarle bene?

## Passo 2 del Master: organizzazioni e reputazione

Nessuna revisione, nessuna rotta nuova: le schermate usano le rotte del passo 1 (`/api/organizzazioni`, `/api/reputazione`) e, per i seggi di un'organizzazione, `GET /api/regni/{id}` e `POST /api/regni/{id}/seggi` (valgono per ogni organizzazione). Frontend: `api/organizzazioni.ts`, `api/reputazione.ts`, `lib/organizzazioniMaster.ts`, `pages/OrganizzazioniMaster.tsx`, `components/organizzazioni/` (Comuni, Organizzazione, Tipi, Reputazione, ReputazioneMissione), `styles/organizzazioniMaster.css` (nuovi); `App.tsx` (la rotta), `layout/nav.ts` (la voce), `api/missioni.ts` e `components/missioni/Pezzi.tsx` (la reputazione di obiettivi e finali); test in `frontend/tests/organizzazioni_master.test.ts` (7 nuovi).

Che cosa cambia al tavolo:

- **Campagna → Organizzazioni** (accanto a Regni), tre viste:
  - **Organizzazioni**: l'elenco ordinato per tipo, con il filtro per tipo e la ricerca; «Nuova» (nome, tipo, massimo dei membri, esclusiva, descrizione). La scheda: dati e limiti, «Archivia»/«Riattiva»; **membri** (PG, PNG, esemplari) per rango, con il rango che si cambia dal menu della riga, «Esce», e in fondo «Chi entra» con rango e «forza» (salta i requisiti, non l'esclusiva né i numeri); **ranghi** (nome, ordine, al più, capo, seggio) e «+ Seggio» per creare un seggio da legare a un rango; **requisiti d'ingresso** (cittadinanza, razza, livello minimo, titolo, classe), con quelli del tipo in lettura. I rifiuti del server (esclusiva, numeri, requisiti mancanti) arrivano come messaggio sotto il modulo e nel toast. Un regno ha «Apri in Regni».
  - **Tipi**: i tipi con flag, quante organizzazioni e requisiti; «Modifica» apre nome, descrizione, flag, archiviazione e requisiti del tipo; «Nuovo tipo».
  - **Reputazione**: a sinistra un PG (si sceglie in alto): le sue righe (bersaglio, valore su ±portata, fascia), «Rettifica» (verso un PNG, un dio o un'organizzazione per id; «di ±» o «diventa»; motivo), «✕» toglie con un motivo, e la storia dei cambi con l'origine (rettifica, missione, innesco). A destra gli inneschi (PG, bersaglio, di quanto, giorno e ora, ogni quanto, testo) con «Registra» quando sono scattati e «Ferma»/«Riattiva»; sotto le scale con portata e fasce (modifica con anteprima delle fasce, «+ Scala» per un bersaglio o un tipo di organizzazione).
- **Campagna → Missioni**: nel modulo di un finale la sezione «Reputazione» (verso il committente del finale o verso un'entità scelta, con il valore: negativo la toglie); in ogni obiettivo del modello (e di una partecipazione aperta) il pulsante «Rep.» apre lo stesso editor e salva. Il tooltip di obiettivi e finali dice la reputazione che danno.

Ipotesi adottate (dimmi se vanno bene):

1. **La reputazione sta in una vista della pagina delle organizzazioni**, non in una pagina sua (`/master/organizzazioni?vista=reputazione&pg=<id>`).
2. **I membri possono essere anche esemplari di creatura** (il server li ammette): stanno nel menu «Chi entra» sotto «Esemplari».
3. **Un seggio di un'organizzazione che non è un regno** si crea dalla scheda con il solo nome; legge di successione, mandato ed elettori si danno solo dalle schermate dei regni, quindi per una gilda il seggio resta «a nomina» del Master (lo si insedia dando il rango).
4. **«Apri in Regni»** compare solo per i tipi che danno la cittadinanza (gli altri non stanno nell'elenco dei regni).
5. **Gli inneschi di reputazione** si creano, si fermano e si registrano; non si modificano dopo (salvo fermarli e crearne uno nuovo) e non si eliminano (il server non ha la rotta).
6. **Una scala** cambia solo portata e fasce dopo la creazione (bersaglio e tipo di organizzazione no, come il server); non si archivia.
7. **Il requisito di cittadinanza** si sceglie fra i regni non archiviati.

Domande:

1. **«Lanterne di Valeria», «Eclipse», «Gilda dei Conciatori»** (passo 1, ipotesi 5 della reputazione): ora che le schermate ci sono, che cosa sono nel dettaglio (tipo, ranghi, chi ne fa parte, verso chi va la reputazione)? Le intabello e collego le annotazioni.
2. **La reputazione nel resoconto della chiusura**: il server la scrive nel resoconto (`reputazione`: a chi, quanto, fascia, note), ma il riquadro «Che cosa è arrivato» mostra solo le consegne. La aggiungo lì?
   **Risposta (02/12): sì.** Fatto (scelta 4281): la chiusura risponde anche con `reputazione`; il riquadro mostra sotto le consegne una riga per PG (verso chi, di quanto, il valore nuovo e la fascia) o «non cambiata» con il motivo, nella finestra della chiusura e negli esiti del promemoria e dell'editor; il tooltip di una partecipazione chiusa le elenca. Ritocco: «ha già 1 membro», al singolare (scelta 4282).
3. **Seggi delle associazioni**: servono legge di successione ed elettori anche per una gilda (es. il Gran Maestro eletto dai Maestri) da questa pagina, o basta Regni?

Non fatto:

- Le viste del giocatore (organizzazioni e reputazione del suo PG): le fa un altro passo.
- Modalità mock (`npm run dev:mock`): `api/mock.ts` non risponde a `/organizzazioni` né a `/reputazione`. *Chiuso da D411: il mock non c'è più.*

## D340–D343: maledizioni (revisione 0073)

Revisione `0073_maledizioni`; codice in `app/maledizioni.py` (nuovo), `app/dei.py`, `app/status.py`, `app/status_istanze.py`, `app/missioni.py`, `app/richieste_catalogo.py`, `app/serialize.py`, `routers/catalogo.py`; frontend `components/Maledizioni.tsx`, `lib/maledizioni.ts` (nuovi), `pages/Scheda.tsx`, `pages/catalogo/Magia.tsx`, `components/missioni/Pezzi.tsx`; regole in [REGOLE/maledizioni.md](REGOLE/maledizioni.md); scelte 4300–4310; test in `test_d340_d343.py` e `maledizioni.test.ts`. Sulla copia dei dati veri (dalla 0071): 1 maledizione convertita (Kelvin, «Braccio degli antichi»), 1 status nuovo nel ramo; «Tutto a posto».

Che cosa si prova al tavolo:

- **Scheda di Kelvin → tab Maledizioni**: «Braccio degli antichi» in una riga; passando il mouse, la descrizione con «Bonus:» e «Malus:». Il giocatore la legge e basta.
- **Da Master, la stessa tab**: «+ Dai maledizione» (sceglie fra le maledizioni del catalogo, visibile o nascosta) e ✕ per toglierla. Una nascosta il giocatore non la vede.
- **Mondo → Catalogo → Status**: «Maledizione» e, sotto, «Braccio degli antichi»; una maledizione nuova si crea derivandola da «Maledizione» (eredita i flag: non scade, resta alla morte e al riposo, non la toglie un «dissolvi»). Modificatori e abilità concesse si aggiungono lì.
- **Mondo → Magia → Domini divini**: «Maleficium», senza dio; «+ Dominio» ne crea un altro senza dio.
- **Morte, riposo, «dissolvi»**: la maledizione resta. Un'abilità con «rimuovi status: Maledizione» (la Purificazione) le toglie tutte.
- **Editor delle missioni**: una ricompensa che è uno status ha «dà / toglie»; con «toglie», alla chiusura la maledizione se ne va e il riquadro «Che cosa è arrivato» lo dice.

Ipotesi adottate (dimmi se vanno bene):

1. **Stesso nome = stesso status, con la descrizione della prima** trovata (per id del PG). Sui dati veri c'è una sola maledizione, quindi non succede; se capitasse il registro lo dice.
2. **Le maledizioni convertite sono visibili al giocatore** (le vedeva già sulla scheda) e **perenni**.
3. **«Maledizione» è unibile**: un PG può portare più maledizioni diverse insieme.
4. **Una maledizione nuova nasce cattiva** (la polarità è di ciascuno: il Master può farne una buona, che resta comunque nella tab Maledizioni e non dissolvibile).
5. **Il flag «non dissolvibile» vince sulla casella «dissolvibile»** di un derivato: una maledizione non si dissolve neanche se nel catalogo qualcuno ha acceso la casella. Per farne una che si dissolve bisogna non derivarla da «Maledizione».
6. **La ricompensa che toglie** toglie lo status indicato e tutti i suoi derivati (indicando «Maledizione» si tolgono tutte), a ognuno di quelli che incassano (o a quello di «una sola»). Non tocca gli status posseduti come tratto di una fonte.
7. **Un dominio senza dio non è mai il dominio di partenza di un dio nuovo** (D157).
8. **Niente «Purificazione» nei dati di esempio**: l'abilità che toglie il ramo la crea il Master (come i test).

Domande:

1. Un «dissolvi» **specifico per le maledizioni** (che toglie solo una maledizione a caso, o la più debole) serve, o basta «rimuovi status: Maledizione» che le toglie tutte?
2. I **PNG e le creature** possono avere maledizioni (come status sì); serve una vista come la tab della scheda?
3. Il **tipo di danno Maleficium** deve avere qualcosa di suo (resistenze, chi lo infligge), o per ora è solo l'origine delle maledizioni?

Non fatto:

- Nessuna abilità di esempio che usi il Maleficium o tolga le maledizioni.

## Inserimento dei dati: piano A–E (scelte 4400–4408)

Codice in `components/SceltaRicerca.tsx`, `components/RigheInBlocco.tsx`, `lib/scelta.ts`, `lib/righe.ts`, `lib/bozze.ts`, `components/catalogo/Comuni.tsx` e gli editor del catalogo; rotte `POST` di titoli, talenti e oggetti con `abbozzo`. Studio e piano in [STUDIO_INSERIMENTO.md](STUDIO_INSERIMENTO.md). Nessuna regola nuova, nessuna revisione.

Che cosa si prova al tavolo:

- **Mondo → Catalogo → Titoli** (e le altre tab): «Salva e nuova» salva e apre una voce vuota; «Duplica» apre una copia «… (copia)» da creare; modificare un campo e cambiare voce chiede conferma; ricaricare la pagina e riaprire la voce riprende la bozza.
- **Ogni elenco del catalogo**: con almeno un abbozzo compare «N da completare»; il clic mostra solo quelli.
- **Concessioni di un titolo o di una razza**: scrivere nel campo filtra abilità, status e oggetti; un nome che non c'è propone «+ Crea» (abilità o oggetto), che compare poi fra gli abbozzi.
- **Scheda di un PG → Titoli, Talenti, Devozioni**; **Archivio PNG → titoli e classi**: stesso menu, con «+ Crea» del titolo, talento, dio o classe nuova.
- **Missioni → un finale → Committente**: scrivere un nome nuovo crea il PNG.
- **Organizzazioni → Nuova**: il tipo si sceglie scrivendo, «+ Crea» lo aggiunge; nella stessa organizzazione, **Ranghi → «Più righe»**: «Gran Maestro ×1 / Maestro ×10 / Apprendista».
- **Regni → Possedimenti → Nuovo**: il tipo si crea dal menu.
- **Missioni → Obiettivi → «Più righe»**: un obiettivo per riga, «×3» = conteggio, «segreti» per tutti.
- A 375 px: il menu si apre sotto il campo e scorre dentro di sé.

Ipotesi adottate (dimmi se vanno bene):

1. **Nascono abbozzi solo titoli, talenti e oggetti creati al volo** (oltre a classi, razze e specie come prima). Le **abilità, i dei, i tipi di organizzazione, i tipi di possedimento e i PNG** creati al volo nascono come da sempre (definiti): non hanno un abbozzo nel loro elenco oppure la loro rotta non lo accetta, e non ho cambiato le rotte oltre il necessario. Se vanno contati fra i «da completare», è un parametro come quello dei titoli.
2. **«Duplica» non c'è per statistiche, gruppi e bestiario** (codici e flag esclusivi; il bestiario lo cura il lavoro sulle specie).
3. **Le bozze sono del browser**: su un altro computer non ci sono, e durano 30 giorni.
4. **Le righe in blocco si fermano alla prima rifiutata** (non tentano le successive), così l'ordine resta quello scritto.
5. **I ranghi in blocco vanno sotto quelli esistenti**, uno sotto l'altro (ordine decrescente da «il più basso − 1»).

Non fatto (manca una rotta minima o tocca altre parti):

- **Status al volo** dall'editor delle meccaniche (D4, domanda 2 dello studio).
- **Il tipo nella modifica di un'organizzazione** e **il possedimento dalla scheda** restano il menu di prima, senza ricerca né «+ Crea»; le **misure** e gli **allegati di una missione** restano i menu di prima.
- Nelle concessioni «+ Crea» non c'è per gli status (D4) e per le abilità di altri tipi oltre passive e attive.
- **Finali, seggi e compatibilità fra sfere in blocco** (lo studio li nomina fra gli attriti; il piano D chiedeva obiettivi e ranghi).
- Import ed export del catalogo (domanda 1 dello studio) e la Forgia (domanda 3).

## D344–D350: specie e famigli, passo 1 (revisione 0074)

Revisione `0074_specie_e_famigli`; codice in `app/famigli.py`, `routers/famigli.py` (nuovi), `app/regole.py`, `app/rules.py` (derivata `controllo`), `app/pg_abilita.py` (terzo portatore), `app/serialize.py`, `routers/catalogo.py` (bestiario); frontend `components/Famigli.tsx`, `lib/famigli.ts`, `api/famigli.ts` (nuovi), `pages/Scheda.tsx`, `pages/catalogo/Bestiario.tsx`; regole in [REGOLE/famigli.md](REGOLE/famigli.md); scelte 4320–4339; test in `test_d344_d350.py` e `famigli.test.ts`. Sulla copia dei dati veri (dalla 0071): 2 famigli convertiti (Celsius, Fahrenheit di Kelvin), 2 specie nuove come abbozzi (Topo dei Ghiacci, Wyrm del Fuoco), 3 abilità date, di cui 2 nuove come abbozzi di skill (Morso glaciale, Mimetismo nella neve; «Ignis» era già una skill del catalogo); «Tutto a posto».

Che cosa si prova al tavolo:

- **Scheda di Kelvin → tab Pet** (sui dati veri dopo la revisione; i dati di esempio di un DB nuovo non hanno pet, scelta 4336): Celsius (Lv 56) e Fahrenheit (Lv 3), una riga ciascuno; passando il mouse, specie, «Passiva: …», abilità con grado e percentuale. In cima «Controllo 2 / 1 · oltre il limite». Il giocatore legge e basta.
- **Da Master, la stessa tab**: «+ Lega pet» (specie del bestiario, nome, livello; oltre il controllo solo con «Oltre il limite»); ✎ apre il pet: correggi nome, livello, EXP; «Dai EXP» (ogni 100% un livello); dai e togli abilità sue; ✕ scioglie il legame.
- **Mondo → Catalogo → Bestiario**: Topo dei Ghiacci e Wyrm del Fuoco come abbozzi; aprendo una specie: «Cavalcabile», «Statistiche» (statistica, base, crescita per livello; passando il mouse il valore a +10 e +50 livelli), «Che cosa concede» (le abilità della specie). Sotto, «Crescita per rarità».
- **Le statistiche**: date a una specie (es. VIT 20, +4/livello), il pet mostra le statistiche al suo livello e vita/mana/stamina dalle formule di tutti.
- **Il controllo**: una passiva con un modificatore «derivata Controllo (pet) +1» fa legare un pet in più.

Ipotesi adottate (dimmi se vanno bene):

1. **Il livello di riferimento della specie è il suo livello di base**; vuoto = 1. Le statistiche scritte valgono a quel livello.
2. **La crescita è lineare** (`base + crescita × moltiplicatore × (livello − riferimento)`), mai sotto zero; il moltiplicatore è della **rarità della specie**, non dell'esemplare.
3. **I moltiplicatori di partenza**: Comune 1, poi +0,25 per gradino fino a Divino 2,75. Sono regole che il Master cambia dal bestiario.
4. **Lo status del legame si chiama «Legame permanente»**: «Legame» c'è già (lo status di scontro che divide il danno, id 66 sui dati veri).
5. **Il legame non scade, non lo toglie la morte né un «dissolvi»**; lo scioglie il Master. Sciolto, l'esemplare resta nel mondo (non legato a nessuno).
6. **Kelvin tiene i suoi 2 pet** anche se il controllo di partenza è 1: il limite vale solo quando se ne lega uno nuovo.
7. **Il controllo non dipende ancora da nessuna statistica** (base 1, formula «1»): cresce solo con i modificatori. Se deve crescere con AUT, con il livello o con la classe, è un numero da scrivere nella formula.
8. **Le abilità convertite**: «Ignis» del famiglio è la skill «Ignis» già nel catalogo (c'è anche una sfera con quel nome, non conta); le altre nascono come abbozzi di skill. Il grado resta quello di prima (entro la X), «MAX» = 100%.
9. **La passiva scritta a mano diventa descrizione** dell'esemplare («Passiva: Aura di gelo»), non un'abilità: il Master la trasforma in una passiva della specie quando la cura.
10. **Le concessioni della specie danno agli esemplari solo le abilità** (mostrate nella tab): un modificatore o uno status concesso dalla specie si salva, ma sull'esemplare non agisce ancora.
11. **Le statistiche dell'esemplare si calcolano in lettura** (nessuna riga per esemplare): una rettifica di una singola statistica di un pet non c'è; si rettificano livello ed esperienza.
12. **Un esemplare legato nasce vivo**; morte e resurrezione dei pet arrivano con il passo 2.
14. **I dati di esempio non hanno pet legati** (scelta 4336): su un DB nuovo il Master li lega dalla tab.
13. **Le evocazioni non cambiano**: nello scontro restano come oggi; il legame vale per famigli e cavalcature fuori dagli scontri.

Domande:

1. Il **controllo** deve crescere con qualcosa (una statistica, il livello, la classe «Domatore»)? Oggi è 1 per tutti.
2. **D348** (il controllo in combattimento, cosa fa il pet nel turno) è rimasto fuori: va con il passo 2 insieme a stalle e comandi?
3. Il giocatore deve poter **rinominare** il suo pet, o resta una rettifica del Master?

Non fatto (passo 2, dopo D354): stalle, comandi, visibilità del legame, morte del pet, pet nello scontro.

## D355: import ed export del catalogo (scelte 4500–4513)

Codice in `app/catalogo_json.py`, `routers/catalogo_json.py`, `pages/catalogo/ImportExport.tsx`, `lib/importExport.ts`; regole in [REGOLE/import_export.md](REGOLE/import_export.md). Nessuna revisione Alembic.

Che cosa si prova al tavolo:

- **Mondo → Catalogo → Import/Export → «Scarica il catalogo»**: arriva `catalogo-AAAA-MM-GG.json`. Aprendolo, ogni voce ne indica un'altra per tipo e nome.
- **Ricaricare lo stesso file**: la prova a secco parte da sola e dice «N uguali, 0 errori»; «Niente da applicare».
- **Correggere a mano il file** (una descrizione; un nome di status nuovo dentro le concessioni di una classe) e ricaricarlo: «1 cambiano», «1 abbozzi»; passando il mouse sulla riga, i campi che cambiano e chi indica l'abbozzo. «Applica» con conferma; poi lo status compare fra i «da completare» degli Status.
- **Un errore nel file** (un numero dove serve un testo): la riga rossa dice quale campo; «Applica» resta spento.
- **Il passaggio al server**: scaricare dal DB di sviluppo, caricare sul server appena installato (prima la prova, poi «Applica»).
- A 375 px: i contatori vanno a capo, l'elenco scorre dentro il riquadro, nessuno scorrimento orizzontale.

Sui dati veri (copia della 0071 migrata alla 0074): export di 284 voci e 260 righe (107 KB); prova a secco sul DB del seed: 4 nuove, 280 uguali, 0 abbozzi, 0 errori; applicato su un DB appena migrato senza seed e riesportato: uguale, salvo gli id.

Ipotesi adottate senza chiedere (dimmi se vanno bene):

1. **Che cosa è catalogo**: tutte le voci tranne le organizzazioni (i regni sono istanze, D329), con le righe che appartengono a una voce, le combinazioni fra status e le regole del Master. **Fuori**: missioni, organizzazioni con ranghi, seggi, popoli, culti, mercati, possedimenti e posizioni sulla mappa, la Forgia (libreria, bozze, incontri), i PNG. Se il passaggio al server deve portare anche il mondo (regni, missioni, PNG), serve un altro file.
2. **L'id del file non serve a trovare la voce**: solo tipo, nome e alias. Rinominare una voce in sviluppo e reimportare sul server crea una voce nuova (quella col nome vecchio resta). Usare l'id rischierebbe di aggiornare la voce sbagliata su un altro DB.
3. **Un campo assente non si tocca; un elenco di righe presente diventa quello del file.** Un file scritto da un agente con le sole concessioni di una classe toglie le altre concessioni di quella classe, ma non tocca descrizione, alias, flag.
4. **Con un errore non si applica nulla** (nemmeno le voci giuste): il file si corregge e si ricarica.
5. **L'import non tocca ciò che i personaggi hanno ricevuto**: una concessione già consegnata (o con istanze vincolate) non si cambia né si toglie dal file (errore: si fa dal suo editor). Una concessione **nuova** si aggiunge ma **non si consegna** a chi detiene già la fonte, e non si riallinea nessuno: vale per i prossimi che ricevono la fonte. Sul server appena installato non c'è nessuno a cui consegnare.
6. **Le voci nuove nascono «definite»** (salvo che il file dica lo stato); solo quelle indicate e mancanti nascono abbozzi.
7. **Gli abbozzi che chiedono un codice** (statistica, risorsa, sfera, dio) lo ricavano dal nome; un dio abbozzo prende un dominio abbozzo con il suo nome. Una scala di reputazione mancante è un errore (bersaglio e portata non si inventano).
8. **Le combinazioni fra status si aggiungono e non si tolgono**; le regole del Master si aggiornano (o si lasciano con «salta») con i limiti di sempre.
9. **Controlli**: quelli del database e del tipo di ogni campo, più flag, meccanica (`mech.parse`) e riferimenti. **Non** si ripetono i controlli degli editor che non sono vincoli del database: cicli fra genitori (status, abilità, classi, categorie, domini), parametri delle concessioni, coerenza fra comportamenti e tipo di abilità, Fede e Fortuna su una sola statistica. Un file scritto male può salvare dati che un editor avrebbe rifiutato; si possono aggiungere chiamando le validazioni dei servizi voce per voce.
10. **Il limite è 6 MB** (il file va in multipart): oggi il catalogo vero pesa 107 KB.
11. **Una tabella nuova del catalogo** (anche dei lavori in parallelo su inneschi, organizzazioni, maledizioni) fa fallire `test_ogni_tabella_e_catalogo_oppure_no` finché non si mette in `CATALOGO`/`SATELLITI` o in `FUORI` di `catalogo_json.py`.

Domande (non fatte: vale l'ipotesi):

1. Il passaggio al server deve portare **anche regni, missioni e PNG**, o basta il catalogo? (Ipotesi: basta il catalogo.)
2. Con un errore in una voce: **niente** oppure **tutto il resto**? (Ipotesi: niente.)

## D361–D364, D366: una maledizione sola, maledizioni di PNG ed esemplari, controllo con l'Autorità, nome del pet (revisione 0076, scelte 4600–4608)

Le risposte alle domande della sezione sopra (D364, D365, D366) e a quelle delle maledizioni (D361–D363). Nessuna domanda nuova: dove serviva una scelta ho preso l'ipotesi più semplice.

Ipotesi:

1. **Il controllo vale `1 + ⌊Autorità / 50⌋`** (+1 ogni 50 di Autorità, per difetto): valori di partenza provvisori (D26). Kelvin (62 di Autorità) passa da 1 a 2; chi non ha l'Autorità resta a 1. Si cambiano come ogni formula delle derivate: un modificatore sul valore o sui parametri `base` e `divisore` dato da una fonte (l'Allevatore «parte da 6» = una passiva della classe che imposta `base` a 6). **Non c'è una regola globale nella tabella `regola`**: come per le altre derivate, i numeri di partenza stanno nella formula; se il Master li vuole cambiare per tutti, serve un passo che porti i parametri delle derivate nella tabella delle regole.
2. **L'Autorità si riconosce dal flag `autorita`** (come Fede e Fortuna), dato dalla revisione 0076 alla statistica «AUT» e alle nuove con quel codice; si può spostare su un'altra statistica dal catalogo.
3. **Togliere una maledizione sola** (D361) è lo stesso «rimuovi status» con lo status preciso scelto nell'editor delle meccaniche: toglie lui e i suoi derivati. La meccanica salva lo status **per nome** (come ogni status nelle meccaniche, tradotto in id in un punto solo): rinominando la maledizione nel catalogo, la meccanica che la nomina non la trova più. È lo stesso limite di tutti gli status nelle meccaniche, non solo delle maledizioni: da portare agli id con la migrazione delle meccaniche. — *Visto con D356 (scelte 4650–4664): nel salvato lo status era già per id; il nome viaggiava solo fra server ed editor. Ora anche lì è per id.*
4. **Le maledizioni del PNG** stanno in una finestra «Maledizioni» dell'archivio (Mondo → PNG), solo per le schede (non per le comparse); quelle del **pet** nel pannello del Master del pet (✎ nella tab «Pet»), e la riga del pet dice quante ne ha (nomi nel tooltip; al giocatore solo le visibili).
5. **Il giocatore rinomina** dalla tab «Pet» (✎ sulla riga, poi «Rinomina»): solo il nome, solo dei pet del suo PG. Un PG di un altro giocatore risponde 404 come ogni rotta (per lui non esiste), un pet non suo dal suo PG e ogni altro campo rispondono 403. Svuotato, il pet torna a chiamarsi come la specie.
6. **Il Maleficium** non aveva nulla di speciale nel codice (verificato; un test lo tiene così). L'unica cosa che lo tocca è «un dio nuovo non deriva da un dominio senza dio» (D340), che vale per ogni dominio senza dio.

Da provare al tavolo: dare a un PNG una maledizione nascosta e toglierla; dare una maledizione a un pet e guardarla dalla scheda del giocatore (le nascoste non si vedono); un'abilità «Esorcismo» che toglie solo «Braccio degli antichi» e una «Purificazione» che toglie il ramo; il controllo di Kelvin (2) e una passiva che imposta `base` a 6; il giocatore che rinomina Celsius.

## D357, D360: la Forgia e «Da completare» (scelte 4700–4708)

Codice in `app/forge.py` (controlli e voci di Classe, Razza, Titolo), `app/classi.py`, `razze.py`, `titoli.py` (`da_forgia`), `app/da_completare.py`, `routers/catalogo.py` (`GET /api/catalogo/da-completare`), `forge/Concesse.tsx`, `forge/wizardsPg.tsx`, `lib/forgiaConcessioni.ts`, `lib/daCompletare.ts`, `pages/catalogo/DaCompletare.tsx`, `pages/catalogo/Bestiario.tsx`, `components/Famigli.tsx`. Nessuna revisione: tutto va su tabelle che ci sono.

Ipotesi (non ho fatto domande: vale la più semplice):

1. **Che cosa diventa un pezzo e che cosa resta testo.** Diventano concessioni, per id: l'abilità iniziale di una classe, il suo equipaggiamento (oggetti, con la quantità), i talenti razziali e le lingue di una razza, l'abilità di un titolo (che prende il posto di «Effetto speciale: passivo/attivo» con il suo testo). Il tipo «base» diventa «si sceglie alla creazione»; modificatori della razza e bonus del titolo erano già statistiche. **Restano nella descrizione** perché non c'è un pezzo: classe — tipo avanzata o di produzione, focus, come si sblocca, chi la insegna, livello minimo, **statistiche chiave**, percorso dei talenti suggerito; razza — origine o regno, come la ottiene un Immortale, durata della vita, rapporti con le altre razze; titolo — come si ottiene, **statistiche sbloccate** (testo: un pezzo «sblocca una statistica» non c'è), azione scatenante, contesto, testimoni, quando si rivela. Incompatibilità ed evoluzione di un titolo restano nella voce della libreria, per nome, come prima (non c'è un pezzo nel catalogo dei titoli).
2. **Un talento razziale è un'abilità** (di solito passiva) che la razza concede, non un talento del catalogo: un talento non si concede (oggi una fonte concede abilità, status e oggetti). Se il Master vuole che una razza conceda un **talento** del catalogo serve il pezzo «una fonte concede una fonte» (già fra i «Non deciso» di fonti e concessioni).
3. **Una lingua è una skill della categoria «Lingua»** (D60); «+ Crea» la fa nascere in quella categoria. Se la categoria è archiviata o non c'è, la lingua nasce come skill senza categoria e il wizard lo dice.
4. **«Vincolata» non si sceglie nella Forgia**: vale la proposta del tipo di fonte (D80). L'equipaggiamento è sempre consegnato una volta (D170). Si cambia dopo, dall'editor della classe o della razza.
5. *(Risolta il 03/12, scelta 4800: ora nasce abbozzo.)* **L'abilità creata al volo nella Forgia nasce «definita»**, non abbozzo: `POST /api/abilita` non ha il campo `abbozzo` (titoli, talenti e oggetti sì) e non l'ho aggiunto, perché l'editor delle abilità è in lavorazione in parallelo. Così un'abilità creata con il solo nome non compare in «Da completare». Proposta: aggiungere `abbozzo` a `POST /api/abilita` come per gli oggetti, e usarlo da `ConcessioniEditor` e dalla Forgia.
6. **«Da completare» sta in Mondo → Catalogo**, come prima voce del menu, accanto agli editor (la pagina iniziale del catalogo resta Statistiche).
7. **Il criterio delle descrizioni che aspettano**: una riga che comincia con «Bonus:» o «Malus:» (maledizione, D343) o «Passiva:» (esemplare, D349), **e** nessuno dei pezzi che la sostituiscono (per la maledizione nessun modificatore né concessione sua; per l'esemplare nessuna abilità passiva sua). Una maledizione con un modificatore messo ma un bonus ancora da mettere esce dall'elenco: il criterio non sa contare i bonus del testo.
8. **Dove si apre una riga**: l'editor del suo tipo con la voce aperta (`?voce=<id>`). Si apre senza la voce: i pezzi dei regni (Regni del Master) e i tipi di organizzazione. Una **scala di reputazione** non ha un editor che la apra: la riga si legge soltanto. Un esemplare apre la tab «Pet» della scheda del PG che lo ha legato; uno non legato non si apre (oggi solo i pet hanno «Passiva:»).
9. **«+ Lega pet»** parte senza specie scelta (prima c'era la prima dell'elenco): «Lega» resta spento finché non se ne sceglie una. Le archiviate non si propongono. Nessun «+ Crea»: la specie si crea dal Bestiario o da un incontro.
10. **«Duplica» nel Bestiario** copia descrizione, livello di base, rarità, cavalcabile, statistiche e concessioni; non copia gli altri nomi (unici nel catalogo).

Da provare al tavolo:

- **Mondo → Forgia → Classe**: scrivere solo il nome e salvare; poi una classe con «Abilità iniziale» scelta scrivendo (e una creata con «+ Crea»), due oggetti di equipaggiamento (uno creato al volo, quantità 2), tipo «Classe base». In Mondo → Catalogo → Classi la classe ha le concessioni e «si sceglie alla creazione»; l'oggetto creato al volo è fra gli abbozzi.
- **Forgia → Razza**: talenti razziali e lingue scelti o creati (chip con ✕); in Catalogo → Razze compaiono come concessioni, origine e vita nella descrizione.
- **Forgia → Titolo**: solo il nome; poi uno con rarità, bonus e abilità concessa.
- **Mondo → Catalogo → Da completare**: le righe, il filtro per tipo e la ricerca; il clic su una riga apre la voce nel suo editor (classe, oggetto, specie, status, abilità in Mondo → Abilità, pet nella scheda); salvato l'abbozzo dal suo editor, torna all'elenco e la riga non c'è più.
- **Scheda di un PG → Pet → «+ Lega pet»**: la specie si sceglie scrivendo (anche con un altro nome).
- **Catalogo → Bestiario**: «Duplica» su una specie con statistiche e concessioni, poi «Crea e nuova».

## D356: gli status nelle meccaniche per id, lo status abbozzo dall'editor delle meccaniche (revisione 0077, scelte 4650–4664)

Nessuna domanda fatta: dove serviva una scelta ho preso l'ipotesi più semplice.

Ipotesi:

1. **Nel salvato non c'era nulla da rifare.** Le meccaniche salvate indicavano già gli status per id (dal passo 7c e dalla 0052), e un nome cambiato resta fra gli altri nomi: rinominare uno status non rompeva nessuna abilità salvata. Il nome passava solo fra il server e l'editor (`mech_nomi`, il vocabolario per nome, i modelli). Ora è per id anche lì. La revisione 0077 c'è per ciò che fosse rimasto scritto per nome: sulla copia dei dati veri non ha trovato nulla (2 meccaniche, 0 convertiti, 0 non trovati).
2. **La forma per id è quella di sempre della meccanica** (`voce:<id>`, l'id nell'applicazione), non un campo `status_id` nuovo accanto a `status`: una forma sola, e l'import/export del catalogo resta com'è.
3. **Le API accettano ancora il nome** accanto all'id (tradotto al salvataggio). Toglierlo romperebbe le richieste scritte a mano, i modelli e centinaia di test, senza nulla in cambio: nel salvato va comunque l'id.
4. **La polarità si sceglie fra positivo e negativo**: «neutro» non esiste nel modello degli status. Se serve uno status né buono né cattivo (per esempio «Bagnato», oggi negativo), è un valore nuovo di `polarita` con il suo significato per «dissolvi» e «ruba effetti positivi»: da decidere.
5. **Solo il Master crea al volo.** Il giocatore che compone un incantesimo o una variante sceglie fra gli status che ci sono; se ne vuole uno nuovo lo scrive nella motivazione.
6. **Qualunque modifica del Master rende definito l'abbozzo** (anche solo cambiare le concessioni), come per titoli e specie.
7. **Le altre entità indicate per nome nell'editor** (tipo di danno, statistica, sfera, abilità citate, etichette, specie evocata) sono un lavoro diverso: nel salvato sono già riferimenti, nell'editor ognuna chiede il suo menu per id (scelta 4660). Sono testo anche nel salvato le condizioni «è del tipo» e «è della taglia».

Da provare al tavolo: nell'editor di un'abilità scrivere «Fuoco sacro» nel campo Status di «Applica status», scegliere «+ Crea lo status», poi «negativo»: lo status è scelto e ha l'etichetta «abbozzo»; salvare l'abilità; in Mondo → Catalogo → Status il contatore «da completare» lo conta; rinominarlo «Fiamma divina» e riaprire l'abilità: il campo mostra il nome nuovo e il riepilogo pure; completarlo (una descrizione) e vedere che esce dai «da completare». Da giocatore, nel wizard di un incantesimo: il menu degli status cerca ma non propone di crearne uno.

## Prove al tavolo e TRIZ, giro 6 (notte del 02–03/12, scelte 4800–4803)

Prove fatte su una copia dei dati veri (revisione 0077) con un Master e un giocatore di prova, nel browser e con le API.

**Passate:**

- **Maledizioni** (D361, D362): la maledizione nascosta non si vede dal giocatore, nemmeno con le API; quella di un PNG la vede solo il Master; ✕ chiede conferma e toglie la sola maledizione scelta.
- **Inserimento dei dati** (A–E): voce creata al volo che nasce abbozzo, «Duplica», «Crea e nuova», obiettivi in blocco con `×4`, nessuno scroll orizzontale a 375px.
- **Famigli** (D344–D350, D364, D366): conversione di Celsius e Fahrenheit; «Lega» spento oltre il limite senza la casella; Zanna ha VIT 20 al livello 1 e 60 all'11, risorse dalle formule. Il controllo di Kelvin vale 1 (AUT 12: 1 + ⌊12/50⌋). Il giocatore rinomina il suo pet e riceve 403 sugli altri campi e 404 sul pet di un altro PG. Nel modulo «+ Lega pet» la specie si cerca scrivendo: «lupo» trova «Lupo grigio».
- **Dati vecchi** (6/6, prima e dopo D367): crescita della specie, rarità, moltiplicatore; un titolo da +50 STR si vede subito sia dal Master sia dal giocatore. Dopo D367, una scrittura fatta da fuori nel DB (un nome cambiato con sqlite) si vede alla richiesta dopo, e anche il ripristino.
- **D355**: export e reimport a secco danno 292 invariate; dalla pagina «1 cambiano, 291 uguali»; a 375px va.
- **D358**: un innesco di −3 ogni ora, avanzando di 3 ore, scatta 3 volte (Valeria passa da 340 a 331); il secondo «registra» dà 409.
- **D357, D360**: la Forgia salva una classe con il solo nome («Domatore notturno» è in Catalogo → Classi, rarità non definita). «Da completare» elenca gli abbozzi e il clic apre l'editor.
- **D356**: nell'editor di una nuova abilità, sotto «Applica status», ho scritto «Gelo notturno», poi «+ Crea lo status» e «negativo». Il risultato:
  - lo status nasce abbozzo, «cattivo», ed è in «Da completare»;
  - la meccanica salvata ha `status_id: 338`;
  - rinominato «Brina notturna», il riepilogo dell'abilità dice «Applica Brina notturna a un nemico.».
  
  Il rinomina è una modifica del Master, quindi lo status esce dagli abbozzi (4657).

**Trovati e corretti stanotte:**

1. **Un buco nell'editor delle meccaniche** (4801): sopra «Effetto» compariva uno spazio vuoto grande quanto il campo Status, e il chip «abbozzo» era largo come la colonna. La causa è il campo con ricerca, che in un contenitore a colonna era alto 160px. Lo stesso accadeva in «+ Lega pet». Ora il campo è alto 40px in tutti e due.
2. **La formula «Arma» restava passando da «Danno» ad «Applica status»** (4802): sarebbe diventata l'intensità dello status senza che il Master la scegliesse. Ora si toglie. Le abilità già salvate così non le ho cercate: sui dati veri le meccaniche sono 2.
3. **Un'abilità creata al volo nasceva definita** (4800; era l'ipotesi 5 di D357): ora nasce abbozzo, eccetto una lingua.

**TRIZ, giro 6: le tensioni rimaste.**

| # | Tensione | Mossa | Stato |
|---|---|---|---|
| 1 | Un'abilità creata al volo deve comparire fra le cose da completare, ma una lingua non ha nulla da completare. | Omogeneità: D6 vale per ogni voce nata al volo. Eccezione: le voci complete col solo nome (statistica, lingua). | Fatto (4800). |
| 2 | Un componente pensato per le righe finisce anche nelle colonne. | Qualità locale: decide il contenitore (`.field > .sr`, `.mc-f > .sr`), non il componente. | Fatto (4801). Altri contenitori a colonna non li ho guardati uno per uno. |
| 3 | Un valore d'ufficio aiuta finché non passa in silenzio dove non serve. | Azione preliminare inversa: il valore d'ufficio vive solo dove l'ha messo l'effetto. | Fatto (4802). |
| 4 | **Una razza vuole concedere un talento**, ma una fonte concede solo abilità, status e oggetti. | Manca un pezzo, «una fonte concede una fonte» (D119). Oggi il talento razziale è un'abilità concessa. | **Da decidere**: è un pezzo nuovo del modello. |
| 5 | **I parametri del controllo dei pet** (base 1, un punto ogni 50 AUT) devono essere regole del Master, ma oggi stanno nel codice. | Separazione nel tempo: si spostano nella tabella `regola` quando il Master li vuole cambiare. | **Da decidere**: quando. |
| 6 | **Archiviare una voce fa perdere l'esclusiva di regno.** | — | **Da guardare**: se l'esclusiva deve restare con la voce archiviata. |
| 7 | **La memoria del catalogo fra le richieste (D367) è veloce, ma un valore condiviso non va toccato.** | Contromisura preliminare: nei test la memoria potrebbe restituire valori congelati, così chi li modifica fallisce subito. | Proposta, non fatta. Rischi noti: una scrittura sul pool svuota la memoria; un calcolo del catalogo che legga oggetti di stato caricati porterebbe valori vecchi; cinque funzioni che restituiscono oggetti ORM sono escluse. |
| 8 | **Nell'editor delle meccaniche restano voci scelte per nome:** tipo di danno, statistica, sfera, abilità del trigger e della fusione, etichette, specie evocata. | Universalità: lo stesso campo di `StatusSel` (ricerca, id, «+ Crea» come abbozzo), uno per tipo di voce. | *Fatto con D368 (scelte 4850–4867).* Era il prossimo passo (scelta 4660). «È del tipo» e «è della taglia» restano testo. |
| 9 | **Gli status hanno solo due polarità**; uno come «Bagnato» non è né buono né cattivo. | Manca il valore «neutro», con il suo significato per «dissolvi» e «ruba effetti positivi». | **Da decidere** (ipotesi 4 di D356). |
| 10 | **I lavori in parallelo litigano sui documenti.** Ogni unione dà conflitti in DECISIONI, DA_RIVEDERE e API, perché tutti aggiungono in fondo. | Segmentazione: ogni lavoro scrive in un file suo, unito alla fine. | Proposta: cambia come sono tenuti i documenti, quindi aspetta un sì. |
| 11 | **Alcuni test storici sono risultati instabili** negli alberi di lavoro degli agenti (un flag `autorita` dove non c'era, `KeyError 'pets'`, `'creatura'` con `-n 2`). | Mai riprodotti sul ramo. Causa più probabile: test lanciati dalla cartella sbagliata. | Da tenere d'occhio. Regola per gli agenti: lanciare i test da `backend/` del proprio albero, dopo aver stampato `git rev-parse HEAD`. |

## D368: le etichette sono voci del catalogo, l'editor delle meccaniche per id (revisione 0078, scelte 4850–4867)

Nessuna domanda fatta: dove serviva una scelta ho preso l'ipotesi più semplice.

Ipotesi:

1. **Nessuna etichetta seminata.** Il catalogo parte senza etichette. L'«Arma» dell'attacco base è scritta dal motore per nome: un rider «Arma» scelto per id la raggiunge solo se il Master ha creato l'etichetta «Arma» (o se l'editor l'ha fatta nascere abbozzo). Se serve, seminare «Arma» (e magari «Proiettile», «Incantesimo»): da decidere.
2. **Una sfera o un dio restano la loro voce** anche come etichetta (`#Vis` è la sfera Vis), come prima: un nome si cerca prima fra le sfere, poi fra gli dei, poi fra le etichette. Un'etichetta con lo stesso nome di una sfera non si raggiunge per nome (si sceglie per id).
3. **Anche il giocatore fa nascere etichette abbozzo, indirettamente**: se una sua richiesta (variante, incantesimo) porta un nome di etichetta che non c'è, all'approvazione `mech_da_nomi` la crea abbozzo, come già per le specie. Nell'editor il giocatore sceglie soltanto; «+ Crea» è del Master.
4. **«+ Crea» solo per etichetta e specie.** Sfere, tipi di danno, statistiche e risorse hanno regole che l'editor non sa scrivere: si creano nel loro catalogo.
5. **Le richieste aperte e gli scontri già salvati** possono avere etichette testo: la richiesta si rende canonica all'approvazione, lo scontro le confronta per nome (il motore guarda nome e id). Non li ho convertiti.
6. **I modelli della Forgia** restano scritti per nome; l'editor li riconosce per nome o altro nome e al salvataggio diventano id.
7. **Il riepilogo nella scheda di un giocatore** può mostrare `voce:<id>` di un'etichetta finché il vocabolario non è caricato, come per gli status (4661).
8. **Rinominare un'etichetta** tiene il nome di prima fra gli altri nomi, come per gli status.
9. **`mech_nomi` ora è per id per tutto**, non più solo per gli status: chi legge `mech_nomi` per mostrare nomi deve usare `mech_testo` o il vocabolario.

Da provare al tavolo: in Mondo → Catalogo → Etichette creare «Proiettile» e salvarla. Nell'editor di un'abilità, nel campo Etichette, scrivere «proiettile»: si sceglie quella del catalogo; scrivere «Fuoco vivo» e scegliere «+ Crea»: nasce abbozzo, ha il chip «abbozzo» e compare in «Da completare». Su una passiva, Rider con etichetta «Proiettile» e un danno; in scontro un'abilità con l'etichetta «Proiettile» fa scattare il rider. Rinominare «Proiettile» in «Dardo» e riaprire le due abilità: mostrano «Dardo» e il rider scatta ancora. Nel campo «dopo un'abilità» cercare «#Dardo» fra le abilità e le etichette. Il tipo di danno, la statistica di «Modifica statistica», la sfera e la risorsa della formula, la specie evocata: si cercano per nome e il riepilogo dice il nome. Da giocatore, nel wizard di un incantesimo: i campi cercano ma non propongono di creare.

### Prove al tavolo di D368 (03/12, API sulla copia dei dati veri migrata alla 0078)

Passate:
- **Etichette per nome:** un'abilità salvata con le etichette «Proiettile notturno» (nuova) e «Ignis» torna con `voce:341` e `voce:19`. La nuova è nata abbozzo ed è in «Da completare»; «Ignis» è la sfera.
- **Tipo di danno:** scritto per nome, torna come riferimento (`voce:19`). Il testo dice «Infligge 5 Ignis a un nemico. +5% precisione su di sé.».
- **Rinomina:** «Proiettile notturno» → «Dardo d'ombra». La meccanica tiene lo stesso id e il vocabolario dell'editor (`mech.voci.etichette`) mostra il nome nuovo.
- **Giocatore:** riceve 403 creando un'etichetta dal catalogo.

**Nel browser (03/12, dopo l'accesso del Master):**
- «Prova D368» si apre con «#Dardo d'ombra» e «#Ignis» per nome.
- «Lama rotante» scritta nel campo Etichette → «+ Crea l'etichetta» → nasce abbozzo.
- Il tipo di danno cerca fra i tipi senza «+ Crea»; scelto «Maleficium», salvato come `voce:327`, il testo dice «Infligge 5 Maleficium».
- Catalogo → Etichette mostra le due etichette, il nome vecchio fra gli altri nomi, «1 da completare».

Corretti durante la prova:
- un `.mc-f.mc-wide` annidato in un campo a colonna era alto 220px (lo stesso buco di 4801): regola `.mc-f > .mc-f.mc-wide`;
- i chip delle etichette stavano sopra il nome del campo: ora stanno sotto.

Non provati nel browser: statistica, risorsa, sfera, abilità citata e specie evocata (le API e i test li coprono). Da notare: il tipo di danno del motore si legge «fisico», in minuscolo, accanto ai nomi del catalogo.

## Giro a mano di tutta l'interfaccia, resa grafica (03/12, Master, copia dei dati, larghezza desktop, 375px e tema scuro)

Pagine viste: Tavolo, Richieste, Personaggi (scheda in tutte le sezioni, Level up, Plancia del PG), Mondo (Forgia, Abilità, tutte le sezioni del Catalogo, PNG, Legami, Simulatore), Campagna (Sessioni, Missioni con l'editor, Regni, Organizzazioni, Diario, Amministrazione). Per ogni pagina un controllo automatico di scroll orizzontale, elementi oltre la larghezza, testi «undefined/NaN/null/voce:N» e campi troppo alti: nessuno trovato.

Corretti:
- sottotitoli con «·» in testa o doppio quando la classe o il ruolo del PNG mancano (Tavolo, Level up, barra del PG, Master, PNG): ora le parti vuote si saltano, la classe mancante si legge «senza classe»;
- il registro dei tiri (30 righe) e il diario della sessione nella Plancia allungavano la pagina: ora scorrono nel loro pannello;
- Simulatore: le tre scelte di «Contro» andavano a capo («Inventato» su una riga sua); ora si leggono «Dalla lista · Creatura · Solo numeri», con il significato nel suggerimento;
- in un elenco che scorre, il tooltip nascosto di una riga allungava il contenuto e mostrava una barra di scorrimento anche con una riga sola (Legami): il tooltip nascosto non occupa più spazio; nell'elenco dei legami, corto, il tooltip si apre sotto la riga invece di essere tagliato.

Visti al primo giro e corretti subito dopo (su richiesta):
- le schede che scorrono di lato (Richieste, la barra delle sezioni su telefono) sfumano sul bordo da cui ce ne sono altre; senza scroll non sfuma nulla;
- nei Titoli e nei Talenti della scheda il nome nell'elenco del Master stava a destra, accanto a «Togli»: ora sta a sinistra;
- procedura guidata della Razza: «Talenti razziali» si leggeva due volte (titolo del gruppo e del campo); il campo lo tiene solo per lo screen reader;
- i codici interni («(D357)», «D360:», «(D6)», circa 215 punti fra titoli, suggerimenti, messaggi ed etichette in 53 file) sono tolti dai testi dell'interfaccia; restano nei commenti del codice. Dove il codice apriva la frase, la frase riparte con la maiuscola;
- «Da completare» scrive il tipo dell'abilità per nome («Abilità · Skill»); i tre tipi di danno di sistema nell'editor delle meccaniche si leggono «Fisico», «Magico», «Puro» (il codice resta minuscolo);
- editor della missione: il titolo «Pubblica» sta a sinistra come gli altri campi.
