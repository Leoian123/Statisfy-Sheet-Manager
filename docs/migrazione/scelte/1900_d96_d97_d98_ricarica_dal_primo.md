# Scelte tecniche: D96, D97, D98: ricarica dal primo uso, ricarica che resta, specializzazioni e usi (1900–1917)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D96, D97, D98: ricarica dal primo uso, ricarica che resta, specializzazioni e usi (1900–1917)

Riassunto in [D96_D98.md](../archivio/D96_D98.md). Revisione `0029`.

**La ricarica parte dal primo uso (D96)**

1900. **«Gli usi sono tutti disponibili» vuol dire «la ricarica non sta scorrendo».** Il primo uso fatto così la fa partire, intera; ogni altro uso si conta e basta. Una funzione sola (`calcolo.conta_uso`), per la scheda e per il motore. Sostituisce la scelta 1513.
1901. **`ricarica.usi` conta gli usi fatti da quando la ricarica è partita.** Stessa colonna, significato nuovo. Una riga esiste solo finché la ricarica scorre, e alla fine sparisce con il conto: gli usi tornano tutti. Il vincolo `secondi > 0 OR usi > 0` resta com'è, per non ricreare la tabella.
1902. **Un uso fatto mentre la ricarica scorre non la tocca.** Non riparte e non si allunga, nemmeno se nel frattempo la meccanica dell'abilità è cambiata.
1903. **Nessun limite alla concatenazione.** Fino a 2N − 1 usi di seguito, come dice D96. Con un uso la regola è quella di sempre.
1904. **Se gli usi per ricarica cambiano mentre scorre**, valgono quelli di adesso meno quelli già fatti. Se scendono, l'abilità resta ferma fino alla fine della ricarica e non oltre. Se salgono, l'uso in più c'è subito. Sostituisce la scelta 1514. Vedi DOMANDE_IN_SOSPESO.
1905. **Nel motore il conto vive con la ricarica.** `usi_ricarica{chiave}` si scrive a ogni uso di un'abilità che ha una ricarica, anche con un solo uso. Si toglie quando la ricarica finisce: a fine turno, o per un effetto che la accorcia.
1906. **Una ricarica in corso senza un conto vale come usi finiti; un conto senza ricarica non vale nulla.** È ciò che resta scritto da prima di D96, nel database e negli scontri salvati. Il primo uso riscrive il conto.
1907. **Gli scontri salvati non si riscrivono.** Si leggono con la regola 1906.
1908. *(→ game design, da rivedere)* **La revisione toglie i conti rimasti senza ricarica.** Quell'uso, fatto prima di D96, è condonato: non si sa quando è stato fatto, quindi non si può dire quanta ricarica resterebbe.
1909. **Il conto lo fa il server.** Ogni abilità con una ricarica porta `usi_per_ricarica` e `usi_disponibili`, nello scontro e nel pannello della scheda. Si calcolano sullo stato intero, status nascosti compresi. Il client li legge e non rifà il conto. `usi_fatti` resta, nel pannello.
1910. **Il registro parla degli usi solo se sono più di uno**: «uso 1 di 2, la ricarica parte», «uso 2 di 2 in questa ricarica».
1911. *(Superata da 3661, D226.)* **Nello scontro resta la scelta 1517**, con la regola nuova: la ricarica lunga entra con gli usi già fatti e chi salva lo scontro la riporta con il conto. Le ricariche a turni della scheda non entrano (scelta 1136).

**La ricarica resta al personaggio (D97)**

1912. **Resta la scelta 1518.** In `app/ricariche.py` nessuna funzione guarda se il portatore possiede l'abilità, tranne `di`, che decide solo che cosa mostrare. «Nuovo scontro» e la morte svuotano ancora le ricariche a turni (scelta 1137), anche di un'abilità persa.
1913. **Nello scontro gli usi di una ricarica lunga si leggono dalle ricariche, non dall'elenco delle abilità** (`engine.usi_lunghi`). Prima, persa l'abilità durante lo scontro, la ricarica tornava al personaggio senza i suoi usi.
1914. **La scheda del combattente non mostra la ricarica di un'abilità che non ha più.** Prima ne mostrava la chiave.

**Una specializzazione e gli usi per ricarica (D98)**

1915. **Tolti il rifiuto del servizio e il vincolo del database.** Sostituisce la scelta 1510. Una specializzazione può indicare qualunque abilità che si usa, non solo la sua: è una passiva come le altre. Restano le scelte 1511 e 1512. *Precisata dalla scelta 1957: fuori dal suo nodo tace.*
1916. **Anche una richiesta di specializzazione può portarlo.** La propone il giocatore, la decide il Master: è il «lo decide il Master» di D98. Nel contenuto della richiesta l'abilità scelta resta scritta (`modificatori.valide_per_istanza`); per la potenza no, è sempre il miracolo dell'istanza.
1917. **La revisione `0029` segue la `0026`, per ora**: le `0027` e `0028` nascono in parallelo. Ricrea `modificatore` solo se il vincolo è ancora quello di prima. Tornando indietro toglie i modificatori sugli usi delle specializzazioni e azzera il conto delle ricariche in corso, che per il programma di prima bloccano l'abilità. *Ricucita: scelta 1950.*

---

