# Scelte tecniche: Il regno nascosto nella visione: D489, risposte del 7 dicembre (5760–5779)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Il regno nascosto nella visione: D489, risposte del 7 dicembre (5760–5779)

5760. **Il regno è un dato della visione** (revisione 0114): `visione.di_regno_id` (FK CASCADE verso `regno.voce_id`,
  con il suo indice), il CHECK `dato` ne conta diciassette; il tipo di dato delle rotte è `regno`. È narrativo
  (`visione.NARRATIVO`): sì/no, campo vuoto, grado 0 o 3, nessun percepire né celare. La revisione ricostruisce
  `visione` tenendo il contatore degli id (`_Ricostruita` della 0107); l'indietro toglie le righe sui regni (con un
  avviso nel log), la colonna e torna al CHECK della 0087.
5761. **La partenza** (`visione._narrativo`): un regno aperto, consigliato o chiuso è esatto per chiunque («lo sanno
  tutti»); uno nascosto è nulla. Una riga del Master a nulla su un regno non nascosto resta scritta ma non cambia
  nessuna uscita (si maschera solo ciò che è nascosto): conta se il regno diventa nascosto.
5762. **Esserne parte** (`regni.parte_del_regno`, esatto): cittadino (D298); membro dell'organizzazione (D329: i
  partecipanti di `organizzazioni.partecipanti` sono membri e cittadini); un suo possedimento sta dentro (lungo i
  contenitori) un possedimento del regno; ne è vassallo, anche lungo la catena (i suoi possedimenti sono nel dominio
  del regno, D292: il «possedimento» della risposta letto come dominio); siede in un suo seggio. Un'organizzazione
  che guarda sé stessa ne è parte. Il regno di partenza **non** fa parte dell'elenco dell'autore e non basta: è un
  punto aperto (5772).
5763. **Le fonti come gli altri narrativi**: la riga del Master vince su tutto (anche nulla su chi ne è parte); la riga
  del PG vince su quelle delle sue organizzazioni, fra queste la più alta (D371); `altri` (saperlo da un altro, con
  chi l'ha detto) alza soltanto.
5764. **Chi non conosce che cosa** è una lettura sola: `visione.Lettore.regni_ignoti()` ({id: nome} dei regni nascosti
  che chi guarda non conosce; il Master nessuno; senza osservatore tutti). `regni.ignoti_a(db, pgs, master=)` la
  chiede per uno o più PG (con più PG, i regni che nessuno di loro conosce) e risponde subito `{}` se nessun regno è
  nascosto.
5765. **La maschera** (`regni.maschera(risposta, ignoti)`) percorre una risposta già fatta: un oggetto con l'id **e** il
  nome di un regno ignoto (`regno_breve`, `entita_api`, il bersaglio di una reputazione, un'entità del calendario)
  diventa `{…, id: null, nome: "????", nascosto: true}`; in ogni testo il nome intero (non dentro un'altra parola)
  diventa «????» (anche il nome di una città che si chiama come il regno: lo direbbe). Con `ignoti` vuoto restituisce
  la risposta stessa. Un solo punto per tutte le uscite, invece di un filtro in ogni modulo.
5766. **Le uscite** mascherate per il giocatore (e per il Master che guarda con un PG): `GET /api/regni/pubblici`
  (i nascosti ignoti sono posti «????» in fondo, `regni.PUBBLICO_IGNOTO`, come alla creazione), `…/pubblici/{id}`
  (404 come un regno che non c'è, e niente lettura nel registro dei tocchi, D481), `GET /api/regni/pg/{id}`, la
  scheda e l'elenco dei PG (`serialize.character_out`, `summary_out`, con `master`), `GET /api/reputazione/pg/{id}`,
  `GET /api/organizzazioni/pg/{id}`, `GET /api/calendario` (in `calendario.leggi`, prima del filtro per entità: le
  porzioni ne passano), `GET /api/missioni` e `GET /api/missioni/{id}` (la maschera del PG con cui si guarda). Il
  Master senza PG riceve tutto.
5767. **Il segnaposto nelle uscite nuove ha `nome: "????"`**, non `null`: ogni schermata che scrive il nome mostra
  «????» senza codice in più. `GET /api/regni/partenza` resta com'era nella 0113 (5744, `nome: null`): il suo
  frontend lo gestisce già. Il dettaglio del Master (`GET /api/regni/{id}`) e le altre rotte del Master non cambiano.
5768. **Fuori dalla maschera**: le rotte del Master (Forgia, presenti, inneschi, plancia), la creazione (`/partenza`,
  `sceglibile_alla_creazione`, gli avvisi delle combinazioni: già senza nome, 5745, 5755), i destinatari delle
  missioni (i regni in un cui seggio siede un PG del giocatore: ne è parte). Il racconto della serata e il diario sono
  testi scritti dalle persone: non si toccano.
5769. **La scelta 5746 è superata**: `GET /api/regni/pubblici` ora nasconde i regni nascosti a chi non li conosce.
5770. **Le rotte** sono quelle della visione che esistono (`PUT|DELETE /api/visione`, `POST /api/visione/spiega`,
  `GET /api/visione/scelte`), con il tipo `regno`: il contratto per il modello linguistico (D490). In `scelte` ci sono
  solo i regni nascosti (degli altri una riga non cambierebbe nulla di ciò che si vede).
5771. **Il frontend**: il Master rivela o nega un regno nascosto dal pulsante «Rivela a…» nel riquadro «Alla
  creazione» della scheda del regno (`components/regni/Regno.tsx`), accanto all'accesso che lo nasconde, e dalla
  pagina «Visione» (dato «Regno nascosto»). Il giocatore (`pages/Regni.tsx`) vede i posti «????» nell'elenco, non
  cliccabili, e i «????» nelle relazioni e nella cittadinanza, senza link (`lib/regni.regnoIgnoto`, `idApribile`,
  `chiaveRegno`; test in `frontend/tests/regno_nascosto.test.ts`). I test del backend sono in
  `backend/tests/test_d489_regno_nascosto.py` (con la revisione 0114 avanti e indietro); `SCHEMA_TABELLE.md` è
  rigenerato.
5772. *(→ game design, risposta: D521)* **Punti aperti** (da chiedere all'autore, non inventati): (a) il PG il cui **regno di partenza** è nascosto (il
  Master l'ha cambiato dopo, 5745) e che non ne è parte non lo conosce: la sua scheda dice «Partito da ????»; (b) una
  **reputazione** verso un regno nascosto non dà la conoscenza: il bersaglio è «????»; (c) un **titolo** o un testo
  che contengono il nome lo perdono («Re di ????») per chi non lo conosce; (d) una riga del Master che nega un regno
  **non nascosto** non ha effetto (5761); (e) `/partenza` non mostra a chi ha già un PG che lo conosce il nome di un
  regno nascosto (non si sceglie comunque).
5773. *(→ game design, da rivedere)* **(a) di 5772 ha risposta** (l'autore, 07/12: «Sì, basta»): **partire da un regno nascosto basta a conoscerlo**.
  `regni.parte_del_regno` dà «Ne è partito» per il PG il cui `regno_di_partenza_id` è il regno, subito dopo la
  cittadinanza; supera la frase di 5762 sul regno di partenza. Senza revisione. Test:
  `test_d489_regno_nascosto.py::test_chi_ne_e_partito_lo_conosce`. Restano aperti (b)–(e).

