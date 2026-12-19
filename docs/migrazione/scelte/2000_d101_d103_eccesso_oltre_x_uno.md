# Scelte tecniche: D101, D103: eccesso oltre X uno a uno, istanze tenute separate (2000–2013)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D101, D103: eccesso oltre X uno a uno, istanze tenute separate (2000–2013)

Riassunto in [D101_D103.md](../archivio/D101_D103.md). Nessuna revisione dello schema.

**Il progresso assegnato oltre X (D101)**

2000. **Una sola funzione fa passare il progresso oltre X, e distingue i due casi dal grado**: `pg_abilita.oltre_x`. Senza `grado` è progresso assegnato dal Master, e passa uno a uno; con `grado` è un insight (D92), e resta il cambio dei pesi. Chi chiama non sceglie una formula: dice che cosa sta passando.
2001. **«Uno a uno» vuol dire «come dato a chi lo riceve»**: l'istanza che riceve l'eccesso avanza con il suo `stato_progresso`, lo stesso che userebbe se il Master le desse i punti direttamente. È ciò che rende vero «all'una o all'altra, lo stesso risultato» in ogni caso, non solo senza blocchi.
2002. **Un blocco (D89) vale su chi riceve, non due volte.** Prima l'eccesso di un'istanza a X bloccata al III veniva ridotto dal cambio del blocco e poi riconvertito. Ora i punti che l'istanza a X non usa passano com'erano, e il blocco pesa su chi li riceve come peserebbe dandoglieli: sotto il grado usabile nulla, sopra sì. Il blocco continua a rallentare il riempimento dell'istanza a X.
2003. **Il moltiplicatore dei rami di un'abilità bloccata si applica una volta sola**, all'ingresso, come prima: nodo e istanza in apprendimento sono la stessa abilità.
2004. **`flusso[].punti` sono i punti assegnati che sono passati**, non più punti di grado X. La somma di `flusso[].punti` più i punti usati dall'istanza indicata è l'avanzamento dato (per il moltiplicatore dei rami).
2005. **900 punti da I a X**: nove gradi interi. La nuova istanza arriva a X, 0% e lì si fonde con il nodo (D100). Lo verifica il test dando i punti al nodo, alla nuova istanza, e un po' all'uno e un po' all'altra.
2006. **Test di D93 riscritti con i numeri di D101** (`test_d91_d95.py`): X 90% + 30 → nuova al I, 20% (prima V, 68,5%); IX 50% + 100 → X, 50% (prima X, 68,75%); il test del blocco dice ora che pesa su chi riceve. I test dell'insight a X non sono cambiati.

**Tenere separate le istanze (D103)**

2007. **La scelta si fa sull'insight della salita, come «Riapprendi invece» di D88**: `insight.separa`, `POST /api/characters/{id}/insight/{insight_id}/separa`. La consegna arriva da sola (un titolo dato, una classe acquisita) e non può fermarsi ad aspettare una risposta: applica il predefinito, e la scelta lo sostituisce. «Se non viene fatta vale il predefinito» è vero senza un secondo meccanismo.
2008. **La scelta vale finché l'istanza è rimasta come la salita l'ha lasciata**, come ogni azione su un insight. Dopo un avanzamento o una correzione non si sa più che cosa separare: 409, e lo corregge il Master a mano.
2009. **Separare è due scritture già esistenti**: l'istanza torna al grado e alla percentuale di prima (`riporta`), e accanto nasce un'istanza al grado consegnato, 0% (`pg_abilita.ricevi_separata`, che usa `riapprendi` e scrive il grado). Stessa madre se è un ramo; non vincolata; non provvisoria.
2010. **Nessuno stato nuovo su `insight`**: fatta la scelta l'insight è `riappreso` e `nuova_istanza_id` è l'istanza consegnata. `verso` dice quale delle due scelte è stata (`ricevuto` = ha riappreso da zero, D88; `percorso` = le ha tenute separate, D103). Uno stato `separato` avrebbe chiesto di ricostruire la tabella per il CHECK: non serviva a nessuna lettura.
2011. **«Riapprendi invece» su una salita resta rifiutato** (409): un'istanza dal grado I al posto di una consegna al V non è ciò che D103 offre. Il messaggio ora dice che cosa si può scegliere. Chiude la scelta 1810.
2012. **Il Master ne ha notizia**: l'avviso della salita dice che il giocatore può tenerle separate, e la separazione apre un avviso suo («Istanze separate»). Il Master può fare la scelta al posto del giocatore (stessa rotta), e dopo corregge a mano: toglie un'istanza, ne cambia grado e percentuale.
2013. **Consegnata a X e tenuta separata, l'istanza consegnata è il nodo padroneggiato** (o si fonde con quello che c'è): è `riallinea` a deciderlo, come per ogni scrittura di un grado.

