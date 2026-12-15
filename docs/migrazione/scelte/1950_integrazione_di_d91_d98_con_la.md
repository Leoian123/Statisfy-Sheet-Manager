# Scelte tecniche: Integrazione di D91–D98 con la fusione dei nodi (1950–1958)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Integrazione di D91–D98 con la fusione dei nodi (1950–1958)

Unione di D91–D95 e di D96–D98 sopra D99–D100. Riassunti in [D91_D95.md](../archivio/D91_D95.md), [D96_D98.md](../archivio/D96_D98.md) e [D99_D100.md](../archivio/D99_D100.md).

1950. **La catena delle revisioni è 0026 → 0027 → 0028 → 0029.** Chiude le scelte 1819 e 1917. I test di ogni revisione verificano il proprio id; l'ultima è la `0029`.
1951. **`pg_abilita.istanza_in_apprendimento` è una sola: quella di D100.** La usano l'insight (D92), l'avanzamento oltre X (D93) e `oltre_x`. Rispetto a quella scritta con D91–D95:
  - la nuova istanza nasce accanto al nodo padroneggiato, non accanto all'istanza più recente;
  - chi non ha nessuna istanza sua riceve la sua istanza personale provvisoria (D81); `oltre_x` la conferma quando ci scrive un progresso;
  - per un'abilità che non matura progresso torna vuota, senza errore.
1952. **`sale_a` e `oltre_x` riallineano il nodo padroneggiato** (`riallinea`), come ogni funzione che scrive un grado. `avanza` riallinea l'istanza prima di passare l'eccesso. Completa l'elenco della scelta di D100: `dai`, `imposta`, `avanza`, `insight_su`, `sale_a`, `oltre_x`, `riporta`, `lega_concessione`, `rimuovi`.
1953. **«Oltre X» (D93) è oltre il 100% della riga indicata.** Il grado di un nodo fuso è la somma, ma ogni sua riga va da I a X. Un avanzamento dato al nodo riempie la riga del nodo; l'eccesso va all'istanza in apprendimento, o a una nuova accanto al nodo.
  - Un percorso fuso rimasto sotto il 100% non riceve l'eccesso del nodo: resta com'è. A X la percentuale non produce nulla.
  - Indicando un percorso fuso l'avanzamento si scrive sulla sua riga; oltre il suo 100% passa allo stesso modo.
1954. **Un avanzamento che attraversa più percorsi li fonde uno a uno.** Ogni istanza che arriva a X si fonde subito con il nodo; ciò che resta apre il percorso successivo accanto al nodo. I numeri di D93 non cambiano.
1955. **L'insight resta scritto sulla riga che l'ha ricevuto**, anche se quella riga si fonde. Annullato o cambiato, la riga torna al grado di prima: se scende sotto X torna in apprendimento.
1956. **Una salita (D91) incontra un nodo padroneggiato solo quando il Master cambia i punti dell'insight** dopo che un altro percorso è arrivato a X. Alla consegna non può succedere: chi ha già il nodo non è «più in basso». Il caso è coperto lo stesso.
1957. **Gli usi per ricarica dati da una specializzazione (D98) valgono solo sotto il suo nodo (D100).** È la scelta 1723, ora attiva. Precisa la scelta 1915: *Superata da D112: vale la condizione d'uso dell'abilità passiva che porta la riga (scelta 2331).*
  - valgono se l'abilità indicata è il nodo della specializzazione o un suo discendente;
  - una riga che indica un'altra abilità (la madre, un ramo fratello, un altro albero) è accettata, ma tace sempre (*corretta dalla scelta 2103: l'editor la rifiuta*);
  - la scheda lo dice: la riga porta `sotto_il_nodo`, come gli altri bonus legati al nodo.
1958. **Test adattati alla fusione, senza cambiare i numeri di una decisione**:
  - `test_d91_d95.py`: `stato` elenca le righe (i percorsi di un nodo fuso compresi); `voci` elenca le voci della scheda;
  - `test_d96_d98.py`: le due istanze a X di Dardo Arcano sono un nodo XX con due percorsi. Una terza, in apprendimento, prova che gli usi sono «per tutte le istanze»;
  - `test_d96_d98.py`: una specializzazione che indica un'abilità di un altro albero lascia quell'abilità a 1 uso (prima 3: valeva la scelta 1915 senza D100);
  - `test_d99_d100.py`: una concessione vincolata al grado X a chi ha già il nodo apre un nuovo percorso con il suo insight (D92, D95). Il livello concesso resta una riga a sé, e non si fonde.

