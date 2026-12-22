# Scelte tecniche: D84, D86: passive degli antenati e ricarica dell'abilità (1500–1523)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D84, D86: passive degli antenati e ricarica dell'abilità (1500–1523)

Riassunto in [D84_D86.md](../archivio/D84_D86.md). Revisione `0025`.

**Le passive degli antenati (D84)**

1500. **Tacciono i nodi dello stesso albero che non sono né scelti né antenati di uno scelto**: rami fratelli e discendenti. Sostituisce la scelta 1118 («tacciono i nodi validi non scelti»). L'azione porta ancora l'elenco (`esclusi`); lo calcola `uso._esclusi`. *Estesa dalla scelta 1716 (D100): tacciono anche gli altri alberi.*
1501. **Si ragiona per definizione, non per istanza.** Del nodo scelto e di ogni disciplina da cui deriva valgono tutte le istanze che il personaggio ha: più istanze a X, il livello concesso e l'istanza personale (D81). La catena è `abilita.catena`, la stessa di D64. *Con D100 le istanze a X sono un nodo solo, con le passive di tutti i suoi percorsi.*
1502. **L'albero è quello intero della radice, non solo i nodi validi.** Eseguendo «Spada: Iaido» tace «Spada: Kendo». Prima non taceva: non era fra i nodi validi di Iaido, e la 1118 guardava solo quelli.
1503. **Che cosa tace non cambia**: rider, potenziamenti del grado, «dopo un'abilità», eventi scatenati dall'azione. **Resta la scelta 1119**: sono sempre attive la specializzazione dell'incantesimo lanciato e le specializzazioni fatte di modificatori (D33), che cambiano i numeri della scheda e non un'azione. Fra queste ultime i conflitti li risolve la funzione unica (D17). Vedi DOMANDE_IN_SOSPESO. *Corretta dalle scelte 1718–1722 (D100) e 2100–2112 (D105, D106).* *Superata da D112 (scelte 2305, 2330).*
1504. **Resta la scelta 1120**: l'uso conta sui nodi scelti e, se non è una skill, sull'abilità usata. Gli antenati non ricevono né il conto né lo storico.
1505. **Nodi combinati**: valgono le passive di ognuno e dei loro antenati; il grado è la somma, come prima.

**La ricarica dell'abilità (D86)**

1506. **`ricarica`: una riga per portatore e abilità.** `pg_id` oppure `npc_id`, più `abilita_id`, con foreign key vere e unicità su portatore e abilità. Sostituisce la scelta 1133 («una riga per istanza»). Solo `app/ricariche.py` la legge e la scrive.
1507. **Nel motore la chiave d'uso è il riferimento alla definizione** (`voce:<id>`, `engine.chiave_uso`). Corregge la scelta 1113: ogni istanza resta una voce distinta, con il suo `id` (`ist:<id>`) per indicarla nell'azione, nello storico, in ciò che mantiene; ricarica e contatori non sono più suoi. Una specializzazione e ciò che non viene dal catalogo tengono la chiave di prima.
1508. **«Ogni contatore legato all'uso»** sono cinque: ricarica a turni, ricarica lunga, usi per scontro o per turno della meccanica, cariche, e il conto dei lanci che leggono «dal N-esimo lancio» e «per ogni lancio».
1509. **Gli usi per ricarica sono un bersaglio nuovo dei modificatori**, `usi_ricarica`, con l'abilità indicata per id. La base, 1, è scritta in un punto solo (`calcolo.USI_PER_RICARICA`).
1510. **Lo porta una passiva o uno status. Una specializzazione no.** D86 nomina quei due; una specializzazione nasce chiudendo un ciclo, e «riapprendere non aumenta mai quante volte si può usare». La rifiutano il servizio e un vincolo del database. Vedi DOMANDE_IN_SOSPESO. *Superata da D112: gli usi per ricarica li porta l'abilità passiva che la specializzazione concede (scelta 2331); il vincolo del database è stato tolto dalla revisione 0034 (scelta 2340).*
1511. *(→ game design, da rivedere)* **Il valore è intero, per difetto, e mai meno di 1.** Un `imposta` sotto 1 è rifiutato. Per impedire l'uso di un'abilità ci sono gli status, non gli usi a zero.
1512. **L'abilità è obbligatoria**: non esiste «tutte le abilità». Non può essere una passiva.
1513. **La ricarica parte quando gli usi sono finiti**, e lì il conto torna a zero. È il test di D86 alla lettera: «due lanci, poi ricarica». Un uso fatto a metà non scade con il tempo. Vedi DOMANDE_IN_SOSPESO.
1514. **Se gli usi scendono a conto iniziato** (lo status finisce), il lancio successivo fa partire la ricarica. Nessuno resta bloccato con un conto che non si chiude.
1515. **Un'abilità senza ricarica non conta usi.**
1516. **Un calcolo solo** (`calcolo.usi_per_ricarica`). Come per la potenza: i modificatori delle passive arrivano al motore con l'abilità, quelli degli status li legge dallo stato, dal vivo.
1517. *(Superata da 3661, D226.)* **Nello scontro vale la scelta 1136, per abilità.** In più: gli usi già fatti di una ricarica lunga entrano nello scontro e chi lo salva li riporta sul personaggio. Quelli di una ricarica a turni restano nello scontro. «Nuovo scontro» e la morte svuotano le ricariche a turni con i loro usi contati (scelta 1137).
1518. **La riga resta al personaggio anche se perde l'abilità.** Prima spariva con l'istanza. Ora togliere un'istanza non può toglierla (ne restano altre), e togliere l'ultima non la toglie: altrimenti perdere e riprendere una fonte azzererebbe la ricarica. Non si mostra finché l'abilità manca; il tempo la consuma. Vedi DOMANDE_IN_SOSPESO.
1519. **Sulla plancia la ricarica porta `abilita_id`**, non più `istanza_id`. Nel pannello due istanze restano due voci, con la stessa ricarica. Ogni abilità dello scontro porta `uso`, la chiave con cui si leggono ricarica e usi.
1520. **Il pannello mostra due numeri**: `usi_per_ricarica` e `usi_fatti`. La spiegazione completa del calcolo non c'è ancora.

**La revisione**

1521. **`0025` segue `0023`**, per ora: la `0024` nasce in parallelo. Non tocca nulla di ciò che non le serve.
1522. **In avanti, fra più ricariche della stessa abilità resta la più lunga.** Negli scontri salvati le chiavi si riscrivono: la ricarica più lunga, la somma di usi e contatori, le cariche più basse.
1523. **Tornando indietro** la ricarica va sull'istanza più vecchia di quell'abilità; quella di un'abilità che il personaggio non ha più si perde, con gli usi contati e i modificatori sugli usi.

