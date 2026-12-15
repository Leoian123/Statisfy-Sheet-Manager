# Scelte tecniche: D91–D95: insight in tutti i versi, progresso oltre X, riapprendere, insight una volta (1800–1819)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D91–D95: insight in tutti i versi, progresso oltre X, riapprendere, insight una volta (1800–1819)

Riassunto in [D91_D95.md](../archivio/D91_D95.md). Revisione `0028_insight_d91_d95.py`.

**Consegnata più in alto (D91)**

1800. **Il valore del proprio percorso sta in una funzione sola**: `progresso.punti_del_percorso(pct)` = 100 + la percentuale, in punti maturati al grado di prima. È l'ipotesi di D91 (`peso(g) × (1 + pct)`): si corregge lì e basta.
1801. **Salire è scrivere il grado consegnato allo 0% e poi avanzare** con quei punti, con la funzione unica (`pg_abilita.sale_a`). Nessuna formula nuova.
1802. **Sale l'istanza in apprendimento** (la più alta sotto X). Le altre istanze della stessa abilità non si toccano.
1803. **Il verso lo decide `pg_abilita.grado_proprio`**: sotto il grado consegnato si sale, altrimenti è l'insight di D88. Chi ha «Spada» X e «Spada» II e riceve la V ha già la X: è un insight, e va sulla II (D92).
1804. **Due colonne su `insight`**: `verso` (`ricevuto` | `percorso`) e `istanza_nata`. Senza `verso` non si può cambiare un insight con il conto giusto: i punti di una salita sono maturati al grado di prima, quelli di un insight al grado ricevuto.
1805. **Ciò che è maturato sull'istanza nata dal prestito è un percorso**: la consegna conferma l'istanza e poi vale la stessa regola. Prima la portava al grado consegnato allo 0%, e il percorso si perdeva.
1806. **Una concessione vincolata più alta non è un insight**: è un prestito (D89). D91 parla solo delle non vincolate.

**Un insight a chi ha l'abilità a X (D92)**

1807. **Una sola funzione decide dove va**: `pg_abilita.istanza_in_apprendimento(db, portatore, abilita_id, crea=True)`. Fra le istanze del personaggio, la più alta sotto X; a parità la più avanti, poi la più recente. Sostituisce le scelte 1419 e 1420. Stesso nome e stessa firma usati da D100.
1808. **La nuova istanza nasce con `riapprendi`**, accanto alla più recente: stessa madre, se è un ramo. Nessuna destinazione.
1809. **Annullato un insight scritto su un'istanza nata, l'istanza resta** al grado I e allo 0%. Non si cancella da sola: il registro degli insight sparirebbe con lei, e un percorso aperto è legittimo. «Riapprendi invece» su quell'insight lo toglie e lascia la stessa istanza.
1810. **«Riapprendi invece» è rifiutato per una salita** (409). Vedi DOMANDE_IN_SOSPESO. *Con D103 al suo posto c'è «Tieni separate» (scelte 2007–2011).*

**Il progresso oltre X (D93)**

1811. **I punti in eccesso diventano punti di grado X** (`avanzo × cambio(grado agito, X)`), poi si scrivono su chi li riceve con X come grado a cui si agisce (`pg_abilita.oltre_x`). Un blocco sull'istanza a X riduce anche l'eccesso.
1812. **`avanzo` resta nella risposta e vale sempre 0.** Dove sono finiti i punti lo dice `flusso`. Un tetto di 200 passaggi evita un ciclo senza fine; con il massimo di 10.000 punti non si raggiunge.
1813. **Cambiare i punti di un insight oltre X, 100% è rifiutato** (409 con il massimo ammesso). È un valore scelto dal Master, non una ricompensa: il resto lo dà come avanzamento.
1814. **La richiesta di specializzazione di chi riceve l'eccesso** nasce dalla rotta `avanza`, come per l'istanza indicata.

**Riapprendere (D94)**

1815. **Nessun cambiamento nel codice**: la scelta 1403 è confermata. Un test fissa il caso della decisione.

**L'insight di una vincolata, una volta sola (D95)**

1816. **Il momento è `concessioni.allinea`**, il solo punto che sa quando una concessione vincolata comincia a valere. Vale così per ogni fonte, anche per le vincolate della madre di una specializzazione acquisita da sola.
1817. **«Già dato» è la riga di `consegna`** di quel personaggio per quella concessione. Nessuna colonna nuova. Conseguenze:
   - la riga nasce la prima volta che la concessione vale, anche se non c'era un insight da dare. Vedi DOMANDE_IN_SOSPESO;
   - una non vincolata già consegnata che diventa vincolata non dà un insight: è la stessa relazione;
   - `limite_consegne` su una vincolata non ha più effetto;
   - chi aveva già la fonte prima di questa versione, senza riga, riceve l'insight al primo riallineamento: per lui la concessione vale per la prima volta.
1818. **Una riga di concessione che passa a concedere un'altra cosa riparte da zero**: il suo conto in `consegna` si cancella per tutti (`consegne.dimentica`). Vale per il limite di D90 e per «già valsa» di D95.
1819. **La revisione è la 0028 e per ora segue la 0026.** La 0027 nasce in parallelo: la catena va ricucita. *Ricucita: scelta 1950.*

