# Rapporto della notte fra il 4 e il 5 dicembre

Questo rapporto si legge anche senza sapere niente del progetto. Racconta che cosa è stato fatto, che cosa è emerso giocando e che cosa resta da decidere a te.

## Prima di tutto: un incidente al database vero

**Che cosa è successo.**
- Alle 23:59 del 4 dicembre un agente ha lanciato il comando che ricrea i dati di esempio senza dirgli su quale file lavorare.
- Il comando ha usato il file di default, cioè `backend/statisfy.db`, il database vero. L'ha svuotato e riempito con i dati di esempio.
- Prima di farlo non ha fatto nessuna copia.

**Che cosa si perde.** Tutto ciò che è stato scritto nel database vero dopo le 17:08 del 4 dicembre, l'ora dell'ultima copia di sicurezza. Le prove al tavolo di ieri e di stanotte giravano tutte su database a parte, quindi probabilmente si perde poco o niente: lo sai tu se ieri sera hai usato l'app.

**Che cosa ho fatto.**
1. Ho cercato copie di Windows. Le copie shadow non si leggono senza i permessi di amministratore, la Cronologia file non è attiva e il progetto non è sotto OneDrive.
2. Ho creato un file nuovo, `backend/statisfy-ripristino-0094.db`: è la copia delle 17:08 portata alla revisione 0094, quella in cui era il database prima dell'incidente. Contiene 8 PG e 9 utenti.
3. Non ho toccato `statisfy.db`: la scelta di come rimetterlo a posto è tua.
4. Ho aggiunto nel codice una protezione (scelta tecnica 5350). Il seed e i comandi che svuotano un database rifiutano di partire se non indichi un file di prova, a meno di aggiungere a mano `--anche-il-db-vero`.
5. Dopo la protezione, tutti gli agenti hanno lavorato solo su file di prova. Ho controllato che `statisfy.db` non sia più stato modificato: l'ultima modifica resta quella delle 23:59 del 4 dicembre.

**Che cosa devi fare tu.** Non avviare il server prima di aver deciso. Il file azzerato è alla revisione 0101, quella del lavoro di stanotte, e il server lo migrerebbe come se fosse buono. Se vuoi tenere la copia ripristinata:

```powershell
Rename-Item "C:\Project\Statisfy Sheet Manager\backend\statisfy.db" "statisfy-azzerato-2026-12-04.db"; Copy-Item "C:\Project\Statisfy Sheet Manager\backend\statisfy-ripristino-0094.db" "C:\Project\Statisfy Sheet Manager\backend\statisfy.db"
```

Al primo avvio il server farà la copia di sicurezza e porterà il database dalla 0094 alla 0102.

## Che cos'è STATISFY, in due righe

STATISFY è il gioco di ruolo da tavolo fatto in casa ambientato ad Aethermoor, e l'app che tiene le schede, gli scontri, la magia e il tempo di gioco. L'idea guida è che **i dati cambiano le regole**: il Master, un giorno anche un'intelligenza artificiale, cambia il gioco solo scrivendo dati, cioè voci del catalogo, concessioni e valori delle regole. Il programma applica quei dati sempre allo stesso modo. Non esistono limiti di sistema: esistono solo capacità di partenza, che una concessione può superare.

## Che cosa è stato fatto, in ordine

Tutto è sul branch `Post_Migrazione_1`, in 10 commit locali, senza nessun push. In tutto 179 file sono cambiati, con circa 22.700 righe aggiunte.

### 1. La magia come l'hai decisa ieri sera (D395–D405)

- **Il Mana si paga sul grado,** cioè sull'energia che il mago muove davvero, non sull'ambizione dell'incantesimo. La «bomba termobarica» di un Grado I ora costa 30 Mana invece di 840.
- **Il backlash** è il contraccolpo di un incantesimo oltre le proprie forze. Ha cinque fasce, dalla minore alla catastrofica, e ognuna è uno status con effetti scritti come dati:
  - con il Minore l'incantesimo parte, con il Moderato parte dimezzato, dal Maggiore in su fallisce;
  - il mago subisce un danno che cresce con la fascia;
  - con il Catastrofico il mago finisce a terra.
- **Il «tetto» dei modificatori** è un'operazione nuova che vince sulle somme. Con l'Apoteosi il backlash è impossibile in ogni caso, senza casi speciali nel codice.
- **La teoria magica:** arrivato al Grado X di una sfera, il mago apre un nodo con i suoi gradi (per esempio Aqua: Flusso). Chi lancia dalla teoria vale il grado della sfera madre più quello della teoria.
- **La classe Mago** parte con Vis al Grado I, il **Dardo arcano** (il nome è cambiato ovunque) e il Grimorio Basilare. Il **nucleo magico** è diventato un'abilità con i suoi gradi.
- **La riduzione del danno per più sfere** è stata tolta. La **risonanza** è il carattere della sfera, non la personalità del progenitore.
- **Una cura rialza un alleato a terra.** Gli **esemplari** di una specie usano in scontro le abilità della specie, con le loro ricariche.
- **Improvvisare** ha quattro pezzi:
  - lanciare senza un incantesimo definito;
  - fondere due incantesimi noti;
  - ricordare un incantesimo «visto» per imitarlo;
  - consolidare con la pratica o con uno slot del grimorio.

  Una proposta con lo stesso nome di un incantesimo esistente diventa una variante collegata, e il Master vede il confronto.

### 2. La serata al tavolo (D406–D409)

- **Chi è presente:** il Master segna quali PG sono al tavolo. Il riposo «del gruppo» e gli scontri «di tutti» toccano solo loro. Prima, un riposo aveva fatto riposare anche 6 PG assenti.
- **Contenuto di partenza:** Guerriero, Ladro e Chierico ricevono la loro abilità iniziale (Attacco Possente, Colpo Furtivo, Cura Minore). C'è un piccolo bestiario della Valle: Topo gigante, Lupo di prateria, Lupo capobranco, Cinghiale, Goblin esploratore, Custode d'ossa.
- **Fine dello scontro:** EXP e bottino si assegnano come dati. L'EXP segue le regole del canone e il bottino viene dalle borse dei nemici caduti. Il bottino va solo ai presenti.
- **Il racconto della sessione** riporta presenti, tempo passato, gesti, scontri con l'esito, diario e ricompense. Ogni giocatore vede solo quello che il suo PG può sapere.

### 3. Le ottimizzazioni TRIZ (D410–D415)

TRIZ è un metodo per risolvere le contraddizioni di un progetto senza compromessi. Le ottimizzazioni che hai approvato:
- **47 numeri del gioco** che erano scritti nel codice ora sono regole che il Master può cambiare: costi della magia, morte, creazione, livelli, creature, tiri del bottino, critico. Ho confrontato il calcolo vecchio e quello nuovo su più di 1300 casi: risultati identici.
- **Le statistiche derivate** (punti vita, mana e così via) sono voci di catalogo con la loro formula salvata come dato.
- **Le rarità** sono voci di catalogo.
- **Il seme** ha un file unico, `backend/app/seme/catalogo.json`. Per regole, rarità e derivate è la fonte; per il resto del catalogo è per ora uno specchio, controllato da una prova.
- **Via `mock.ts`** e lo script `dev:mock`.
- **La revisione unica e la tabella `portatore` unica:** solo il piano, in `docs/migrazione/PIANO_PRIMA_DELL_HOSTING.md`. Va fatto al momento dell'hosting, perché il tuo database deve ancora poter migrare dalla storia attuale.

### 4. Prove al tavolo approfondite e correzioni (D416–D425)

Due agenti hanno giocato sull'API vera, ognuno con un database nuovo:
- **Prova delle regole:** 507 chiamate. Ha toccato tutta la magia nuova, le quattro classi, gli scontri e il Master che cambia i dati senza riavviare. Il rapporto è [Regole 5 dicembre](Prove%20al%20tavolo/Regole%205%20dicembre.md).
- **Prova della serata:** due serate complete, con presenze diverse e un giocatore che gioca da solo fra le due, in 560 chiamate. Il rapporto è [Serata 5 dicembre](Prove%20al%20tavolo/Serata%205%20dicembre.md).

**Che cosa ha tenuto:** quasi tutto. Le cinque fasce del backlash danno i numeri del canone. Le quattro classi agiscono al primo turno. Due concessioni battono un comportamento predefinito senza toccare il codice, come vuole il principio «se do a qualcuno la passiva Volo, vola»: la passiva «Furia» dà due azioni principali.

**Gli 11 bug trovati, tutti corretti.** I più importanti:
- un PG morto e poi rinato restava «morto» negli scontri strutturati;
- un giocatore poteva alzare di livello il proprio PG senza EXP: ora serve il 100%, il Master può sempre;
- le creature entravano in scontro con numeri scritti nel codice invece che con le regole;
- l'attacco base e l'uso degli oggetti non lasciavano traccia, quindi mancavano dal racconto;
- chi era a terra poteva «uscire» dallo scontro e non contava come sconfitto;
- il livello massimo degli incantesimi era fisso a 10 invece di seguire la regola.

**Le tensioni risolte con il TRIZ**, cioè due esigenze che tiravano in direzioni opposte:

| Tensione | Soluzione |
|---|---|
| Un incantesimo improvvisato non aveva ricarica, quindi conveniva più di uno consolidato | L'improvvisato ha la stessa ricarica di un incantesimo del catalogo dello stesso livello |
| Costo e ricarica degli incantesimi restavano congelati: la scheda mostrava 180 Mana e se ne pagavano 30 | Seguono le regole finché il Master non scrive un valore suo, e la scheda mostra quanto si paga davvero |
| Il Master correggeva lo status del backlash ma non il danno | La correzione rifà anche l'esito e il danno al mago |
| La stima rifiutava un incantesimo che il mago non può pagare | La stima informa, con un avviso, e mostra anche il backlash |
| Un cambio di regola non lasciava traccia | Ogni cambio registra chi, quando, da quale valore a quale e in che sessione |
| Una rarità nuova non poteva avere la sua regola di crescita | Ce l'ha, con valore di partenza 1 |
| Un giocatore al tavolo non leggeva nel racconto la cura data da un altro | Legge ciò che è successo dove il suo PG era presente, filtrato dalla visione |
| Il Master portava un combattente a 0 punti vita ma lui restava in piedi | Cade come per un colpo |

### 5. La creazione delle voci di catalogo, semplificata (D426–D427)

- **Una sola via** crea qualunque voce, con il suo tipo, il nome e le poche scelte che la definiscono: `POST /api/catalogo/voci`. Vale per 20 tipi di voci.
- **Le scelte disponibili:** `GET /api/catalogo/voci/tipi` dice per ogni tipo che cosa è obbligatorio, che cosa è facoltativo e dove si può scrivere un nome. Serve anche a un Master artificiale.
- **I nomi:** al posto di un id si può scrivere un nome, ma si salva sempre l'id. Un nome ambiguo o sconosciuto dà un errore chiaro con le voci possibili.
- **Ciò che una regola sa calcolare non si scrive.** Costo e ricarica di un incantesimo vengono dalle regole; una specie mostra i numeri con cui i suoi esemplari entrano in scontro.

| Voce pronta all'uso | Chiamate prima → dopo | Id da cercare prima → dopo |
|---|---|---|
| Incantesimo che un PG lancia | 4 → 2 | almeno 1 → 0 |
| Classe con il kit di partenza | 2 → 1 | N → 0 |
| Talento, titolo, razza o status con concessioni | 2 → 1 | N → 0 |
| Oggetto con uso e statistiche | 3 → 1 | 2 → 0 |
| Rarità o derivata | import del catalogo intero → 1 | 0 |

### 6. Lo studio del tempo asincrono

È uno studio senza codice, in `docs/STUDIO_TEMPO_ASINCRONO.md`. Il problema: se un giocatore va avanti da solo nel tempo di gioco e agisce su un PNG, quel PNG resta nel futuro anche per gli altri. La proposta:
- ogni PG ha un suo presente;
- la «frontiera» è il presente più indietro;
- quando due presenti si toccano, il Master riceve un avviso.

Lo studio termina con 17 domande per te. La prova della serata ha confermato il problema: un PG assente ha colpito un PNG del mondo condiviso, senza avvisi al Master.

## Le verifiche finali

| Verifica | Risultato |
|---|---|
| Test del backend | **1802 passati**, 0 falliti (3 minuti e 9 secondi) |
| Controllo dei tipi del frontend (`npx tsc -b`) | pulito |
| Test del frontend | **317 passati**, 0 falliti |
| Database vero | non più toccato dopo le 23:59 del 4 dicembre |

Non le ho verificate a vista nel browser: le schermate nuove (presenti, fine dello scontro, racconto, costo dalla regola) sono controllate solo dai test e dal controllo dei tipi.

## Le domande per te

Sono raggruppate per argomento. Le più urgenti sono in cima.

### Subito
1. **Quale database tenere come vero:** la copia ripristinata delle 17:08 o un'altra strada?

### Magia
2. I rami delle skill non magiche (Spada X → Iaido I) sommano anche loro il grado della madre? Oggi lo fanno solo le sfere.
3. Due teorie al Grado X sotto una sfera al Grado X danno grado 30. Va bene?
4. Un nodo concesso dalla specializzazione resta al PG anche se la specializzazione si toglie?
5. Una «Protezione dal backlash» data senza intensità vale 0: serve un'intensità di partenza?
6. Le fasce del backlash non hanno un editor nell'interfaccia: serve?
7. Un incantesimo improvvisato lo applica sempre il Master, o anche il giocatore?
8. Scrivere un incantesimo nel grimorio dà il Grado I all'1%, come la pratica, o qualcosa in più?
9. Il Master può correggere il livello di un improvvisato dopo il lancio?
10. Regole della fusione: livello e rischio sono i più alti fra le fonti, il resto viene dalla prima. Vanno bene?
11. Il tetto dello scarto deve valere anche sui danni fissi? Oggi la bomba fissa a 100 fa 100 anche al Grado I.
12. Il «visto» rivela una sfera attraverso il tipo di danno, anche se il PG non la conosce: va bene?
13. Manca un pezzo per il **frazionamento del grado**, che il canone dà come concessione?
14. Si può improvvisare una reazione?
15. Le sfere non riconosciute vanno tolte dal visto o entrano al grado 0? Un PG a terra deve ricevere i visti?
16. **Il tempo di lancio** non si applica mai: chi lo applica, e quando?
17. Dopo una correzione del backlash, gli effetti sui bersagli restano da correggere a mano?
18. Il Dardo arcano segue la regola del costo: va bene?
19. I PNG senza scheda hanno 0 Mana e non possono lanciare: che Mana di partenza devono avere?

### Tavolo, EXP e livelli
20. «Cura Minore» è di Luxor?
21. Un PG creato a sessione iniziata entra da solo fra i presenti?
22. Serve uno stato «nessuno al tavolo», distinto da «tutti»?
23. Il kit comune del canone (20 corone), i drop rari, le monete casuali e il numero di frecce vanno aggiunti come concessioni?
24. Un nemico fuggito dà EXP, e quanta? Oggi no: i lupi del canone fuggono al 30%, quindi una serata dà quasi zero EXP.
25. Un PG assente fatto entrare in uno scontro prende l'EXP ma non il bottino. Va bene così?
26. Una regola cambiata a metà scontro deve valere anche per chi è già in campo? Oggi vale solo per chi entra dopo.
27. Salire di livello azzera l'EXP in più o la tiene? Riempie le risorse (punti vita, mana)?
28. L'equipaggiamento di partenza deve dare qualcosa? Oggi armatura e scudo non cambiano la difesa.
29. Che cosa entra nel racconto oltre a ciò che c'è già: cadute e rialzi, regole cambiate, PNG, riposi? Il diario va nella sessione in cui si scrive o in quella della sua data?
30. La ricarica di un improvvisato deve scorrere anche quando il tempo passa senza muovere l'orologio?
31. Un pet a 0 punti vita è morto e una cura non lo rialza: va bene?

### Catalogo e dati
32. Le rarità si indicano per chiave o per id? Oggi per chiave, che è stabile.
33. Il seme va letto dal file JSON? Serve un import che conservi gli id.
34. La durata del turno, le tabelle di nomi e i valori predefiniti del motore devono diventare dati anche loro?
35. Il «costo dalla regola» deve valere anche nell'editor delle abilità, nella Forgia e nelle richieste? Oggi lì un costo non scritto vuol dire gratis.
36. Una specie con un livello ma senza rarità: prima rarità della scala, o quella tipica del suo livello?
37. Gli oggetti devono avere una rarità, da cui calcolare valore e danno?
38. Che numeri di partenza deve avere una rarità nuova?
39. La polarità di uno status e il dominio di un dio devono avere un valore di partenza?

### Prima dell'hosting
40. Il piano in `docs/migrazione/PIANO_PRIMA_DELL_HOSTING.md`:
    - quali tipi di entità sono portatori;
    - se cancellare un PG cancella il suo portatore;
    - se il presente del tempo asincrono vive sul portatore;
    - se archiviare le revisioni vecchie.

### Tempo asincrono
41. Le 17 domande del §7 di `docs/STUDIO_TEMPO_ASINCRONO.md`. La prima da decidere è l'ultima: va bene partire dal primo passo minimo del §5? È fatto di quattro pezzi: un presente per ogni PG, la frontiera calcolata, il contatto come semplice avviso, nessuna istantanea.

## Dove trovare tutto
- Decisioni: `docs/migrazione/DECISIONI.md`, da D395 a D427.
- Stato del prodotto: `docs/STATO_PRODOTTO.md`.
- Rotte: `docs/API.md`.
- Rapporti delle prove: `reports/Prove al tavolo/`.
- Migrazioni nuove: dalla 0097 alla 0102, in `backend/migrations/versions/`.
