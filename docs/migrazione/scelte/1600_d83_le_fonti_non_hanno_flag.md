# Scelte tecniche: D83: le fonti non hanno flag, «Incantatore» è una passiva (1600–1613)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D83: le fonti non hanno flag, «Incantatore» è una passiva (1600–1613)

Riassunto in [D83.md](../archivio/D83.md). Revisione `0026_flag_classi.py`.

1600. **Un'abilità può portare un flag di comportamento, e lo porta solo una passiva.** Il vocabolario dei flag delle abilità è `catalogo.FLAG_PER_TIPO["abilita"]`, oggi il solo `incantatore`. Un flag dice che cosa è chi **possiede** l'abilità: una passiva vale sempre, quindi possederla basta. Su ogni altro tipo di abilità è rifiutato (422). Gli status tengono i loro flag, com'erano; `incantatore` non è fra quelli: «incantatore finché dura uno status» si ottiene facendo concedere la passiva allo status (D81).
1601. **La domanda del motore è `pg_abilita.ha_flag(db, portatore, flag)`**: il portatore ha adesso un'istanza di un'abilità che porta quel flag? Conta ogni istanza, sua o concessa; la provenienza non si guarda. Un'abilità vincolata a una fonte persa non ha più la sua istanza (scelta 1002), quindi smette di contare da sé. Un'abilità archiviata conta, come per tutto ciò che si possiede. Non risale le derivazioni: i flag stanno sulle passive, che non hanno rami. `classi.ha_flag` e `classi.pg_ha_flag` non esistono più.
1602. **«Mago» concede «Incantatore» non vincolata**, nel seed e nella revisione. È il predefinito di D80, e D80 dice che le concessioni che esistono diventano non vincolate; è anche ciò che ha fatto la 0021 con i bonus (scelta 1008). Rispetto a prima:
   - chi cambia classe **resta** incantatore, com'era (il flag valeva per ogni classe acquisita);
   - chi acquisisce **solo una specializzazione** di «Mago» non lo è più, mentre prima il flag si ereditava dalla madre. È la regola di D80: una specializzazione eredita le vincolate, non ciò che la madre consegna. Vedi DA_RIVEDERE.
1603. **La revisione consegna la passiva a chi era incantatore**: chi ha acquisito una classe con il flag, o una sua specializzazione. Nessuno perde nulla migrando. Chi la ha già non la riceve due volte.
1604. **Una sola passiva per tutto il catalogo.** La revisione usa, nell'ordine: un'abilità che ha già il flag; una passiva che si chiama «Incantatore» o ha quell'altro nome, a cui mette il flag (lo scrive nel registro); una passiva nuova. Il seed dell'app fa lo stesso con la prima e la terza via. Nome e descrizione sono valori di seed (D26).
1605. **`scelta_creazione` è la colonna `classe.scelta_creazione`**: vero o falso, non nulla, predefinito falso. Non si eredita dalla madre, come già il flag. Nelle API è il campo `scelta_creazione` della classe; `null` in una modifica è rifiutato (422).
1606. **Dove si rifiutano i flag sulle fonti.** Tre punti: il corpo di una classe (`flags` non vuoto → 422 con la spiegazione; vuoto è accettato, come `modificatori`); razze, titoli e talenti non hanno il campo (422); il servizio dei flag (`catalogo.imposta_flag`, `imposta_flags`) rifiuta ogni flag su una voce di tipo `classe`, `razza`, `titolo`, `talento` (`catalogo.TIPI_SENZA_FLAG`), da qualunque parte arrivi.
1607. **Nelle risposte**: una classe ha `scelta_creazione` e non ha più `flags`; `ereditati` è `{concessioni}`; il catalogo delle classi non ha più `flag`; `Character.classi[]` non ha più `flags`. Ogni abilità ha `flags`; il catalogo delle abilità ha `flag: [{v, nome}]`. `POST` e `PATCH /api/abilita` accettano `flags`.
1608. **Il vocabolario dei flag**: `scelta_creazione` non è più un flag. `incantatore` resta, con il testo «Chi la possiede è un incantatore». La revisione toglie anche ogni altro flag rimasto su una fonte (oggi nessuno).
1609. **Tornando alla revisione di prima**: le classi che concedono un'abilità con il flag riprendono il flag; il flag si toglie dalle abilità; `scelta_creazione` torna un flag e la colonna sparisce. La passiva, le concessioni e le istanze restano. Si perde chi era incantatore per una fonte che non è una classe.
1610. **Il wizard dell'incantesimo scrive «✓ Incantatore»**, dove scriveva «✓ Mago», accanto alla classe. Resta un'informazione: non blocca l'assegnazione.
1611. **`classi.SEED`** ha `scelta_creazione` e `concede_incantatore` al posto di `flags`. Un test prova che le revisioni 0020 e 0026 insieme scrivono gli stessi valori, e che un database nato dalle revisioni ha lo stesso catalogo di uno nato dal seed.
1612. **La passiva «Incantatore» compare fra le abilità del catalogo** in ogni database, anche in quelli di test. Nessun PG di esempio è «Mago», quindi nessuno la possiede in partenza.
1613. **La revisione è la 0026 e per ora segue la 0023.** Le 0024 e 0025 nascono in parallelo: la catena va ricucita. La 0026 inserisce righe in `abilita` e `pg_abilita` indicando solo le colonne che conosce.

