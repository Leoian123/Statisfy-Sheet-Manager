# Scelte tecniche: Parte B: istanze multiple, grado nella sfera, potenza dei miracoli, ricariche lunghe (D61–D64, D67, D73)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Parte B: istanze multiple, grado nella sfera, potenza dei miracoli, ricariche lunghe (D61–D64, D67, D73)

Riassunto in [D61_D73.md](../archivio/D61_D73.md). Revisione `0022`.

**Più istanze della stessa abilità (D62)**

1100. **L'unicità su portatore e abilità sparisce dal database.** `dai` continua a rifiutare un'abilità che il personaggio conosce già: una seconda istanza nasce solo con `riapprendi`.
1101. **«Torna ai fondamentali» è un'azione diretta, non una richiesta.** D62 dice che lo sceglie il giocatore, senza limiti: nessuna approvazione. Il giocatore lo fa per il suo PG (`POST /api/characters/{id}/abilita/{istanza_id}/riapprendi`), il Master per chiunque (`POST /api/abilita/istanze/{id}/riapprendi`).
1102. *(→ game design, da rivedere)* **Nessuna condizione sul grado.** La tabella di D62 ha «Spada IV, Spada III»: si riapprende anche un'abilità che non è a X.
1103. **La nuova istanza nasce accanto a quella indicata**: stesso portatore, stessa abilità, stessa madre se è un ramo.
1104. **Un'istanza vincolata a una fonte non si riapprende** (`concessione_id`, D80): non è un ciclo del personaggio. Un'abilità ricevuta in modo non vincolato è sua e si riapprende. L'istanza personale di D81 (al primo uso di un'abilità concessa) è del passo successivo.
1105. **Solo incantesimi, miracoli e skill si riapprendono**: gli altri tipi non hanno cicli.
1106. **Un'istanza chiude un ciclo solo.** «Ciclo chiuso» = al grado X con almeno un ciclo chiuso. A ciclo chiuso una seconda specializzazione è rifiutata e la richiesta al Master non si riapre.
1107. **`cicli_chiusi` resta com'è.** Per le istanze nuove vale 0 o 1. Un'istanza di prima di D62 con più cicli chiusi e il grado sotto X può chiuderne ancora uno: la revisione non la tocca (D59).
1108. **Un ramo per istanza**: `max(cicli chiusi, 1 se è a X) − rami`. Prima era «cicli chiusi + 1 se è a X».
1109. **Il ramo nasce sotto l'istanza che chiude il ciclo.** L'evoluzione la indica (`madre_id`). Quando il Master dà un ramo a mano e la madre ha più istanze: la più vecchia che ha ancora un ramo da aprire, altrimenti l'ultima.
1110. **Le istanze della stessa abilità** sono quelle dello stesso portatore con la stessa definizione, qualunque madre abbiano.
1111. **Padroneggiata = almeno un'istanza a X.** È la condizione per combinare nodi. `grado_nodo` resta il grado di una sola istanza: lo usa `specializza`.
1112. **Il grado complessivo** è il grado dell'abilità di base più il grado di ogni ramo, ognuno contato come abilità con le sue istanze. *Precisata dalla scelta 1730 (D99): per definizione, ognuna una volta.*
1113. **Nel motore ogni istanza è una voce distinta**, con il suo id per ricariche e storico. Il nome dice quale: «Dardo Arcano (2ª istanza)». Il grado è quello dell'abilità. *Corretta dalla scelta 1507 (D86): la ricarica è dell'abilità; e dalla 1705 (D100): le istanze a X sono un nodo solo.*
1114. **Tutte le passive restano attive.** Sulla potenza di un miracolo valgono le specializzazioni di tutte le sue istanze. *Con D100 sono le passive dei percorsi del nodo.*
1115. **Nodo predefinito di un incantesimo quando la conoscenza ha più istanze**: la più recente. È quella che raccoglie lo storico per la passiva che deve ancora nascere.
1116. **Due istanze della stessa abilità scelte insieme non sono una combinazione**: il grado si conta una volta. Lo stesso per i nodi allegati a un tiro.

**Sostituibilità (D64)**

1117. **I nodi validi di una skill sono lei e i suoi discendenti.** Prima era tutto l'albero. `abilita.catena` risale i genitori con `status.catena_di`, la funzione degli status derivati.
1118. **Le passive applicate**: l'azione porta l'elenco dei nodi validi non scelti (`esclusi`). Le loro specializzazioni tacciono per quell'azione: rider, potenziamenti del grado, «dopo un'abilità», eventi scatenati dall'azione. *Sostituita dalle scelte 1500–1502 (D84): valgono anche le passive degli antenati.*
1119. **Restano sempre attive**: la specializzazione dell'incantesimo lanciato, e le specializzazioni fatte di modificatori (D33), che cambiano i numeri della scheda e non un'azione. *Corretta dalle scelte 1718–1722 (D100): un bonus alla scheda vale sotto il suo nodo.* *Superata da D112: una specializzazione non ha effetti né modificatori suoi; quando vale l'abilità che concede lo dice la sua condizione d'uso (scelte 2305, 2330).*
1120. **Dove l'uso si registra**: contano un uso i nodi scelti. Un incantesimo o un miracolo conta anche sé stesso. Una skill eseguita con una sua specializzazione conta sulla specializzazione e non su di sé. `uso_abilita.istanza_id` resta l'abilità usata; lo storico di un'istanza elenca gli usi registrati su di lei.
1121. **Chi cita un'abilità trova i suoi discendenti**: ogni abilità porta nel motore le definizioni da cui deriva (`antenati`). Vale per «dopo un'abilità», combo e fusione.

**Il grado nella sfera (D63)**

1122. **Due forme, nessuna base nuova**: moltiplicatore `grado_sfera` e scala `grado_sfera`, con il campo `sfera` sulla formula e sulla scala. «10 × grado nella sfera» e «+10% per grado» coprono ciò che D63 chiede.
1123. **La sfera è un riferimento** (`voce:<id>`). In ingresso vale anche il codice o il nome, tradotti nel punto unico (`abilita.mech_da_nomi`).
1124. **Sfera vuota = l'unica dell'incantesimo.** Con più sfere è obbligatoria; una sfera che l'incantesimo non ha è rifiutata, anche quando si cambiano le sfere.
1125. **Solo gli incantesimi.** Una variante sì (si valida con la base); una specializzazione no, perché è una passiva a sé.
1126. *(→ game design, da rivedere)* **Sfera non studiata = grado 0**: una formula che la moltiplica vale 0. È la scelta di chi scrive l'incantesimo.
1127. **Il motore riceve il grado di ogni sfera con l'azione** (`uso.sfere`). Senza una scelta vale il paradigma predefinito, preparato con l'abilità.

**Potenza dei miracoli (D67) e «Cura» (D61)**

1128. **`potenza_c` vuoto vale 1.** La revisione scrive 1 sui miracoli che hanno già la potenza. `c` non è mai negativo (CHECK).
1129. **I modificatori di D27 si applicano dopo il fattore del grado.**
1130. **Chi non indica il grado calcola al grado I**: le anteprime della Forgia e delle richieste, dove il miracolo non esiste ancora.
1131. **L'anteprima per grado** usa i gradi I, V e X e le Fedi 0, 100, 500, 1000. Sono costanti in un punto solo (`forge.GRADI_ANTEPRIMA`, `FEDE_ANTEPRIMA`).
1132. **«Cura»** nasce nella revisione (il dio si trova dalla chiave stabile `luxor`) e nel seed del programma. Un miracolo «Cura» che esiste già non si tocca.

**Ricariche lunghe (D73)**

1133. *Sostituita dalla scelta 1506 (D86): una riga per portatore e abilità.* **Tabella `ricarica`**: una riga per istanza, i secondi di tempo di gioco che mancano, `lunga`. Sostituisce le voci con `istanza_id` di `combat.cooldowns` e le ricariche «reali» di `combat.ricariche`, che erano per nome e sull'ora del mondo reale. Solo `app/ricariche.py` la scrive.
1134. **I promemoria scritti a mano** sulla plancia restano nel JSON: non indicano nessuna entità.
1135. *(→ game design, da rivedere)* **Unità**: turni, minuti, ore, giorni, settimane, mesi, anni. Un mese vale 30 giorni e un anno 365, scritti in un punto solo (`mech.CD_SECONDI`). *D315: un anno vale 360 giorni (scelta 4089).* Il valore arriva a 9.999.
1136. *(Superata da 3661: lo scontro rilegge le ricariche a ogni azione, D226.)* **Nello scontro** la ricarica lunga sta nello stato del motore (`ricarica_lunga`, in secondi), perde 6 secondi a ogni fine turno e chi salva lo scontro la riporta sul personaggio. A scontro aperto, per le ricariche che lo scontro conosce vale lo stato; una ricarica partita dalla scheda mentre lo scontro è aperto resta sul personaggio, ma lo scontro non la vede.
1137. *(→ game design, da rivedere)* **«Nuovo scontro» e la morte** svuotano le ricariche a turni, non quelle lunghe.
1138. **«All In»**: la ricarica di un giorno è nel seed (`titoli.SEED_RICARICA_ALL_IN`) e nella revisione, che la scrive solo se la ricarica è ancora zero.
1139. **L'editor della meccanica ha la ricarica.** Prima non c'era: la ricarica si scriveva solo nei wizard della Forgia, in turni. Nella Forgia vince quella della meccanica, se indicata.
1140. **Far passare il tempo** resta limitato a 366 giorni per volta: una ricarica di anni si consuma in più volte.

**La revisione**

1141. **Tornando indietro le istanze in più si uniscono alla più vecchia**: cicli chiusi e usi si sommano, grado e percentuale sono quelli della più recente, particolarità, rami, storico e nodi dei tiri passano a lei. Fra le loro ricariche resta la più lunga.
1142. **Tornando indietro** le ricariche dei PG tornano sulla plancia in turni; quelle dei PNG si perdono. La ricarica di «All In» torna a zero solo se è ancora quella della revisione.
1143. **Un'istanza vincolata e una personale della stessa abilità possono stare insieme** (D80, D81), ora che l'unicità non c'è più. Per il grado contano allo stesso modo: somma di quelle a X, altrimenti la più alta. Finché l'istanza personale è sotto il livello concesso, l'abilità si usa al livello concesso, come chiede D81; se entrambe sono a X si sommano. Perdendo la fonte sparisce solo quella vincolata. Oggi nessuna via del programma le crea insieme: `dai` e l'allineamento delle concessioni si fermano a «la conosce già»; lo farà l'istanza personale di D81.

