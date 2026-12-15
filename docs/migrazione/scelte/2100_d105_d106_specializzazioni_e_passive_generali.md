# Scelte tecniche: D105, D106: specializzazioni e passive generali (2100–2149)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D105, D106: specializzazioni e passive generali (2100–2149)

Riassunto in [D105_D106.md](../archivio/D105_D106.md). Revisione `0030_status_specializzazioni.py`. I numeri 2134–2149 sono liberi.

> **Tutto il blocco è superato da D112** (scelte 2100–2133). Restano scritte come storia. In breve:
> - i rifiuti di D105 (2100–2106, 2131, 2132) non ci sono più: una specializzazione concede un'abilità, e l'abilità
>   porta qualsiasi cosa (scelte 2320, 2321);
> - le righe e gli effetti «di prima» che **tacevano** (2107–2112) non esistono più come caso: la revisione 0034
>   converte ogni specializzazione di prima in un'abilità passiva con la condizione «usando l'abilità del ciclo»
>   (scelta 2339);
> - `Ctx.agisce`, `engine.tace`, `ascolta`, `portata` (2113–2118, 2121) sono sostituiti da `engine.vale` e da
>   `attivi` (scelta 2330);
> - la tabella `status_istanza_specializzazione` e il legame fra status e specializzazioni (2119, 2120, 2122, 2125,
>   2126, 2127) sono tolti dalla revisione 0034 (scelta 2340). L'effetto è scritto nello status quando nasce;
> - resta vera la 2123 (ciò che un'azione crea riapre la stessa azione), detta di nuovo nella 2336; resta vera la
>   2124 (i valori dell'azione non escono verso un client);
> - lo script degli elenchi e i nomi proposti (2128–2130) sono tolti: li sostituisce il registro della revisione 0034;
> - la 2133 è capovolta: alla chiusura di un ciclo c'è il gesto «crea e concedi» (scelta 2326).

**Che cosa può modificare una specializzazione (D105)**

2100. **L'insieme ammesso è scritto in un punto solo**: `calcolo.ammesso_su_specializzazione`. Una riga di modificatore su una specializzazione è ammessa se il bersaglio è: *Superata da D112.*
   - un valore derivato che il motore legge per chi agisce, al valore o a un parametro: `precisione`, `critico`, `moltFis`, `moltMag` (`calcolo.DERIVATE_DI_AZIONE`, invariato dalla scelta 1718);
   - la potenza del miracolo dell'istanza (`potenza`);
   - gli usi per ricarica di un'abilità (`usi_ricarica`), se l'abilità è il nodo o un suo ramo.
2101. **Tutto il resto è della scheda, ed è rifiutato**: ogni statistica, il massimo di ogni risorsa, e ogni altro valore derivato (difesa, difesa magica, blocco, iniziativa, attacchi per turno, velocità, resistenze, Bonus Fortuna, carico, Bonus EXP…). Il criterio è il codice, non un elenco di nomi: è ammesso solo ciò che `engine.stat` legge per `src` con i valori dell'azione. Vedi DOMANDE_IN_SOSPESO per i valori di confine. *Superata da D112.*
2102. **«Costi» non sono un bersaglio dei modificatori.** D105 li nomina fra ciò che un'azione legge. Oggi il costo di un'abilità sta nella sua meccanica e nessun modificatore lo cambia: non è stato aggiunto un bersaglio nuovo. Vedi DOMANDE_IN_SOSPESO. *Superata da D112.*
2103. **Gli usi per ricarica di un'abilità fuori dal nodo sono rifiutati** (la madre, un ramo fratello, un altro albero). Corregge la scelta 1957: prima erano accettati e tacevano. *Superata da D112.*
2104. **Il rifiuto è nel servizio** (`modificatori._riga`, con `nodo` = la definizione dell'istanza): vale per l'editor, per `PATCH` e per le richieste di specializzazione. Risposta 422 con il nome del bersaglio e l'alternativa (la passiva generale). Viene dopo i controlli sul bersaglio: una derivata inventata dà ancora «si sceglie dall'elenco». *Superata da D112.*
2105. **Nessun vincolo nuovo nel database.** Un CHECK avrebbe fatto fallire la revisione sui database che hanno righe di prima. Lo garantisce il servizio, che è il solo a scrivere `modificatore`. *Superata da D112.*
2106. **Un effetto «Sempre (passivo)» nella meccanica di una specializzazione è rifiutato** (`pg_abilita.aggiunta_valida`). Un effetto sempre attivo non è di nessuna azione: con D106 non scatterebbe mai. È lo stesso caso degli usi fuori dal nodo. Una variante lo può ancora avere: è l'abilità stessa. *Superata da D112.*

**Le righe di prima (D105)**

2107. **Restano nel database e tacciono sempre.** Una riga non ammessa su una specializzazione esistente non si toglie e non si converte: `modificatori._da_specializzazioni` la raccoglie con `tace` (il motivo) e `non_ammesso`, e la funzione unica la scarta. Nessun errore al caricamento. *Superata da D112.*
2108. **Si vede dove serve**: nella spiegazione del numero fra gli scartati, con il motivo; sulla specializzazione, riga per riga (`non_ammesso` = il motivo, vuoto se ammessa); nell'elenco di migrazione. *Superata da D112.*
2109. **Un solo punto dice perché una riga salvata non vale**: `modificatori.non_ammesso`. Due motivi: `calcolo.MOTIVO_NON_AMMESSO` e `calcolo.MOTIVO_FUORI_DAL_NODO`. *Superata da D112.*
2110. **Chi corregge una specializzazione di prima deve togliere le righe non ammesse**: `PATCH` valida tutte le righe mandate. Senza toccare i modificatori la specializzazione si salva com'è. *Superata da D112.*
2111. **Gli effetti «sempre» di prima tacciono**: la specializzazione li conserva e dice quanti sono (`fuori_dalle_azioni`). *Superata da D112.*
2112. **Tolto il ramo «bonus sempre attivi di una specializzazione»** (scelta 1722). Una riga di specializzazione ora è una di tre cose: legata al nodo, della potenza del suo miracolo, degli usi del suo nodo. Oppure tace. *Superata da D112.*

**Fuori dalle proprie azioni (D106)**

2113. **Chi sta agendo lo dice `Ctx.agisce`**, un blocco che si apre e si chiude. Dentro: l'azione di quel combattente (`{esclusi, istanza}`) e i suoi valori per l'azione. Fuori: nulla. Sostituisce `Ctx.esclusi`, che restava scritto fino alla fine della chiamata. *Superata da D112.*
2114. **`engine.tace` è il solo punto che decide.** Una specializzazione tace se chi la possiede non sta agendo, se agisce senza un nodo, o se il suo nodo è fra gli esclusi del paradigma. Una passiva generale (senza `particolarita_id`) non tace mai. *Superata da D112.*
2115. **Sono azioni del personaggio**: lanciare un'abilità (`cast`) e reagire con un'abilità (`react`). L'attacco base è un'azione senza nodo: nessuna specializzazione vale. *Superata da D112.*
2116. **Un'azione senza paradigma** (un'abilità del catalogo usata senza `uso`): vale solo la specializzazione dell'istanza usata. Non si sa quali altri nodi sono in uso, quindi non se ne assume nessuno. *Superata da D112.*
2117. **Un evento si serve con l'azione che era in corso quando è nato** (`Ctx.accoda`). Chi colpisce sta agendo: le passive dei suoi nodi in uso rispondono a «quando colpisce» e «quando uccide». Chi viene colpito no: rispondono le sue passive generali. *Superata da D112.*
2118. **Tacciono ora anche**: gli effetti «sempre» all'inizio dello scontro e all'ingresso di un combattente; «inizio turno» e «fine turno»; la soglia di vita. Prima valevano per ogni specializzazione. *Superata da D112.*

**Ciò che un'azione crea (D106)**

2119. **Uno status ricorda le specializzazioni dell'azione che lo ha creato**, per id: tabella `status_istanza_specializzazione` (`status_istanza_id`, `particolarita_id`), due foreign key vere, CASCADE da entrambe. Nello stato di uno scontro è `status.specializzazioni`. Solo `app/status_istanze.py` la legge e la scrive. *Superata da D112.*
2120. **Porta tutte le specializzazioni in effetto in quell'azione**: quelle del nodo scelto e dei suoi antenati, non quelle escluse. Riapplicato da un'altra azione, lo status porta anche le sue (unione). *Superata da D112.*
2121. **Finché lo status è addosso a chi possiede la specializzazione, i suoi effetti a evento valgono** (`engine.portata`, `engine.ascolta`): quando è colpito, a inizio e fine turno, sotto una soglia di vita, quando colpisce o uccide, alla morte. Non valgono ciò che modifica un'altra azione: rider, potenziamenti del grado, «dopo un'abilità», bonus alla scheda. Quelli restano legati al nodo in uso. *Superata da D112.*
2122. **Su un altro portatore il legame si scrive, ma non agisce.** Uno Scudo lanciato su un alleato ricorda la specializzazione; l'alleato colpito non riflette. Che cosa debba succedere è una regola: vedi DOMANDE_IN_SOSPESO. *Superata da D112.*
2123. **Anche ciò che non è uno status è «ciò che l'azione crea»**: un effetto mantenuto, una canalizzazione, una bomba, una trappola. Tengono l'uso dell'azione (`uso_di`: esclusi e valori) e quando scattano riaprono `Ctx.agisce`. Un effetto mantenuto tiene sveglia la specializzazione finché dura. Corregge la scelta 1721. *Resta vera con D112, detta di nuovo nella scelta 2336; non c'è più `Ctx.agisce`, l'uso tiene `attivi`.*
2124. **I valori dell'azione non escono mai verso un client**: `engine.senza_valori` li toglie dalle finestre in attesa e dagli effetti mantenuti. *Resta vera con D112.*
2125. **Uno status rubato non porta le specializzazioni** di chi lo aveva lanciato. Uno status che nasce per soglia da un altro (tre Gelo → Congelato) porta quelle dell'azione che ha fatto scattare la soglia. *Superata da D112.*

**La revisione 0030 e gli elenchi**

2126. **`0030` segue `0029`** (nata come `0032` in parallelo, rinumerata all'unione). Crea solo la tabella, vuota. Tornando indietro la tabella sparisce e i legami si perdono; gli status restano. *Superata da D112.*
2127. **Nulla da trasformare.** Gli status esistenti ricordano l'istanza dell'abilità (`origine_pg_abilita_id`), non le specializzazioni: non si ricostruisce. *Superata da D112.*
2128. **Gli elenchi di migrazione sono uno script di sola lettura**: `python -m scripts.d105_d106 --db <copia>`. `--db` è obbligatorio e un file SQLite si apre in sola lettura (`mode=ro`). Usa le stesse funzioni dell'app per dire che cosa non è ammesso. *Superata da D112.*
2129. **Il nome proposto per la passiva generale** è «Maestria di ‹abilità›», con il numero del ciclo dal secondo in poi e il nome del personaggio se il nome c'è già. È un valore di seed (D26): l'autore lo rivede. *Superata da D112.*
2130. **La forma proposta per un effetto fuori dalle azioni**: «passiva generale» se è «sempre» o sull'attacco base; «effetto dello status creato dall'abilità» se l'abilità del nodo lascia qualcosa che dura (uno status, un effetto mantenuto); altrimenti «passiva generale», perché così com'è non scatterebbe mai. *Superata da D112.*

**L'editor**

2131. **Il server dice all'editor che cosa proporre**: `GET /api/catalogo/modificatori` ha `specializzazione` (`bersagli`, `derivate`) e, per ogni abilità, `antenati`. Il frontend non ripete la regola: filtra. *Superata da D112.*
2132. **L'editor di una specializzazione non propone** statistiche, massimi, le derivate della scheda, le abilità fuori dal nodo, l'evento «Sempre». Una riga di prima resta visibile con la sua scelta, e l'errore sotto l'editor dice di toglierla. *Superata da D112.*
2133. **La passiva generale non ha una schermata nuova.** È un'abilità passiva del catalogo: si crea in Mondo → Abilità e si dà al personaggio come ogni altra, o la concede una fonte (D82). Non è stato aggiunto il gesto «crea la passiva e assegnala» dalla chiusura del ciclo. *Superata da D112.*

