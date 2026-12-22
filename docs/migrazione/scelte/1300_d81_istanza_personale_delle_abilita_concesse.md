# Scelte tecniche: D81: istanza personale delle abilità concesse e status come fonte (1300–1322)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D81: istanza personale delle abilità concesse e status come fonte (1300–1322)

Riassunto in [D81.md](../archivio/D81.md). Revisione `0023`.

**Livello concesso e progresso personale**

1300. **Il livello concesso non entra nella somma di D62.** Corregge la scelta 1143 («se entrambe sono a X si sommano»). Il grado con cui l'abilità si usa è il più alto fra il livello concesso e il grado delle istanze del personaggio (somma di quelle a X, altrimenti la più alta). D81 dice «finché la concessione vale, l'abilità si usa al livello concesso»; se il personaggio da sé è arrivato più in alto vale il suo, per non punirlo. Il calcolo sta in un punto solo (`pg_abilita._grado_gruppo`).
1301. **Due righe di `pg_abilita`, non due colonne.** Il livello concesso è l'istanza con `concessione_id` (c'era già, scelta 1002). Il progresso personale è un'istanza del personaggio della stessa abilità. Così storico, particolarità e rami hanno già la loro foreign key.
1302. **Una sola colonna nuova: `pg_abilita.provvisoria`.** Distingue l'istanza nata al primo uso da una che il personaggio aveva già o che il Master gli ha dato: solo la prima se ne va con la concessione quando è senza progresso.
1303. **L'istanza personale nasce al grado I e allo 0%.** Il grado iniziale di ogni istanza.
1304. **«Senza progresso»** = grado I, percentuale sotto 1, nessun ciclo chiuso. In più, per essere tolta, l'istanza non deve avere particolarità né rami sotto. La soglia è scritta in un punto solo (`pg_abilita.SOGLIA_PROGRESSO`).
1305. **Con un progresso l'istanza smette di essere provvisoria quando la concessione finisce.** Da lì è del personaggio per sempre: se riprende la fonte e la riperde, resta anche se il Master l'ha riportata a zero.
1306. **Il livello concesso nasce anche per chi conosce già l'abilità di suo.** Corregge la scelta 1002 («una che conosce già resta sua e non diventa vincolata»): senza, chi torna alla classe non riavrebbe l'accesso.
1307. **Il grado del livello concesso è quello della concessione**, e `allinea` lo tiene uguale. Il Master non lo corregge a mano (`PATCH` → 422): si cambia nella fonte.
1308. **Il Master apre l'istanza personale anche prima del primo uso** (`POST /api/abilita/istanze/{id}/personale`): nasce provvisoria, come al primo uso.
1309. **Dare l'abilità a chi ha solo l'istanza provvisoria la conferma**: non è più provvisoria, e sale al grado e alla percentuale indicati se sono più alti. Lo stesso per una consegna non vincolata.
1310. **Solo incantesimi, miracoli e skill hanno un'istanza personale** (`pg_abilita.matura_progresso`): i tipi con i cicli. Un'attiva o una passiva ha una sola istanza, concessa oppure sua. Darla a chi la ha per una concessione fa diventare sua quella che ha. Vedi DOMANDE_IN_SOSPESO.
1311. **L'uso si registra sull'istanza personale**: riga dello storico, nodi del paradigma, conto degli usi. Vale anche per un nodo concesso scelto come paradigma di un'altra abilità. La ricarica resta dell'istanza usata.
1312. **Lo storico chiesto dal livello concesso è quello dell'istanza personale.**
1313. **Nel motore l'istanza nata al primo uso non è una voce a sé** finché la concessione vale e non ha varianti: sarebbe la stessa abilità due volte. Un'istanza personale non provvisoria sì, e si chiama «Spada (personale)».
1314. **`istanze` e `istanza_n` contano solo le istanze del personaggio.** Il livello concesso porta 1 e 1.
1315. **Un ramo del personaggio sotto un livello concesso che finisce** passa sotto la sua istanza personale della skill madre, che nasce provvisoria se manca e resta perché regge il ramo.
1316. **Varianti e specializzazioni sul livello concesso restano possibili**, e se ne vanno con lui. Comportamento di prima. Vedi DOMANDE_IN_SOSPESO.

**Lo status come fonte**

1317. **Lo status si registra come fonte con le quattro funzioni di sempre** (`concessioni.registra_fonte`). Chi lo detiene: chi ne ha una riga in `status_istanza`. Lo dice `app/status_istanze.py`, il solo modulo che legge la tabella.
1318. **`applica` e `rimuovi` avvisano le concessioni.** Sono le sole due vie per cui uno status arriva o se ne va: così vale a mano, in scontro, per il tempo, alla morte, dopo il riposo. Se nessuno status del catalogo concede qualcosa costa una lettura.
1319. **Solo PG e PNG.** L'esemplare di una creatura non ha righe in `pg_abilita` (scelta 213): per lui uno status non concede nulla.
1320. **Non vincolata da uno status = consegnata una volta, quando lo status arriva** (scelta 1000). Un altro stack non consegna. Tolto e riapplicato, consegna di nuovo: un'abilità che ha già resta com'è, uno status concesso viene riapplicato.
1321. **Un derivato porta le concessioni dello status da cui deriva**, con `status.catena_di`. **Uno status avuto senza riga** per una concessione vincolata concede le sue vincolate; non consegna le sue non vincolate, che arrivano solo quando lo status viene applicato.
1322. **Uno status non ha `bonus`**: porta già i suoi modificatori (D82). **Il nome di uno status nascosto** non arriva al giocatore nemmeno come fonte: `concessa_da.fonte` = «un effetto nascosto», `fonte_id` vuoto.

