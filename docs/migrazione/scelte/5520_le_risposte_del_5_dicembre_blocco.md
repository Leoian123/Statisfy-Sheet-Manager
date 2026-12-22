# Scelte tecniche: Le risposte del 5 dicembre, blocco 3 — gli oggetti: D455–D460 (5520–5549)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le risposte del 5 dicembre, blocco 3 — gli oggetti: D455–D460 (5520–5549)

5520. **I bonus della dotazione** (revisione 0105, `BONUS`): una passiva con il nome dell'oggetto (descrizione «Bonus
  di «X».») con i suoi modificatori, e una concessione dell'oggetto, vincolata, `vale_se` «indossato» — la forma che
  `concessioni.aggiungi_bonus` scrive (D82, D172). Una passiva con quel nome che c'è già non si riscrive.
5521. **I bersagli**: Difesa +5 e Difesa Magica +5 sono `somma` sul parametro `armatura` delle derivate `difesa` e
  `difesaMag`; Blocco +20% è `somma` sul parametro `scudo` di `blocco` (D412); Evasione +10% e Critico +5% sono
  `somma` sulle derivate `evasione` e `critico` (punti percentuali); +10% Mana è `aumenta` 10 sul massimo della risorsa
  MP (`risorsa_max`).
5522. **Non espressi**: il recupero di una risorsa non è un bersaglio dei modificatori («+3 Regen Mana»); un
  modificatore non ha una condizione sul bersaglio («+10% vs non-morti»); «Focus divino» non dice un numero.
5523. La passiva vale solo mentre l'oggetto è indossato: nella borsa (dove nasce la dotazione, D170) non dà nulla.
5524. I test di D455 sono in `backend/tests/test_blocco3_oggetti.py`.
5525. **Il danno base** (`oggetto.danno_base`, FLOAT, vuoto o ≥ 0, `ck_oggetto_danno_base`): `POST/PATCH
  /api/oggetti` lo accettano (`danno_base`, null = dalla rarità). **«Colpo d'arma»**: attiva, meccanica `attacco` con
  un effetto di danno fisico, formula «arma», molt. fisico, portata mischia, colpire con il tiro, nessun costo. È l'uso
  (`uso_vale_se` «indossato») delle quattro armi delle classi; un uso già scritto non si tocca.
5526. **Il motore** (`engine.amount`, formula «arma»): legge `ab["arma"]` prima dell'arma della fonte. `oggetti.
  usi_per_motore` mette `arma` [min, max] sull'uso che è un attacco (`_arma_dell_uso`: il tipo della meccanica è
  `attacco`); `oggetti.arma_pronta(usi)` è l'arma del primo uso che ne ha una, e `portatore_motore` (carica, e
  `_arma_su` per la scheda) la usa al posto dell'arma della regola.
5527. **Scritto, oppure dalla rarità** (`oggetti.derivati`, `derivabili.completa`): `valore` = `oggetto.valore` o
  `rules.valore_della_rarita`; `arma` = [danno_base, danno_base] o `rules.arma_della_rarita` ([arma_base_min,
  arma_base_max], max vuoto = min). La definizione dice `danno_base`, `effettivi` {valore, arma} e `dalla_regola` (i
  campi che vengono dalla rarità e che la rarità dice).
5528. **Il valore della rarità** (`rarita.valore_oggetto`, FLOAT, vuoto o ≥ 0, `ck_rarita_valore_oggetto`): una colonna
  della rarità, facoltativa in `PUT /api/voci/rarita` e nel quadro; vuota nel seme.
5529. **Il frontend** (`pages/catalogo/Oggetti.tsx`): il campo «Danno base (arma)» e il valore con il segnaposto «dalla
  rarità: …» (`lib/oggetti.ts`, `dallaRarita`); il valore non è più «non ancora usato». Test: `frontend/tests/d456.test.ts`.
5530. **I parametri della concessione di oggetti**: `quantita` (vuota = 1), `quantita_max` (≥ `quantita`: un numero a
  caso fra i due), `probabilita` (0 < p ≤ 100, vuota = sempre). `concessioni.quantita_della_consegna`; il caso è
  `concessioni.CASO` (un `random.Random` del modulo, che i test fissano). Il testo della concessione dice «× a–b» e
  «probabilità N%».
5531. **Il kit comune** (revisione 0105, `KIT`): concessioni di oggetti di Guerriero, Mago, Ladro e Chierico: Corona 20,
  Borsa da cintura, Borraccia, Razione 2, Vestiti di Valeria, Frecce 20. Nascono gli oggetti che mancano (Borsa da
  cintura, Borraccia, Vestiti di Valeria in «Equipaggiamento»; Razione in «Cibo e bevande» e Frecce in «Munizioni»,
  impilabili). **Le 20 frecce sono provvisorie.** Una concessione dello stesso oggetto che la classe ha già non si
  aggiunge.
5532. **I drop** (`DROP`): Goblin esploratore Corona 2–6 e Frecce 1–5; Topo gigante «Dente di topo» (nuovo, in
  «Componenti di creature», impilabile) al 10%. **Frecce e 10% sono provvisori.**
5533. *(→ game design, da rivedere)* Un drop non uscito segna la concessione come consegnata (`consegne`) senza oggetti: il tiro non si ripete.
5534. I test di D458 e D459 sono in `backend/tests/test_blocco3_oggetti.py` (il caso fissato con `monkeypatch`).
5535. **La revisione 0105**: le colonne `oggetto.danno_base` e `rarita.valore_oggetto`; il seme (`semina`) è anche il
  seme dei DB nuovi (`classi.assicura_dotazione`, l'ultimo passo di `seed`), idempotente. Indietro: si perdono le due
  colonne (il registro dice quanti danni base); il seme resta. `app/seme/catalogo.json` (con `valore_oggetto` nelle
  rarità) e `SCHEMA_TABELLE.md` rigenerati.
5536. Il seme dei DB nuovi è lo stesso della migrazione: sui DB vuoti la revisione semina prima di `seed`, quindi gli id
  delle voci nate dopo slittano; i test che contano le voci (abilità, concessioni, oggetti della nascita) lo dicono
  (`conftest.ABILITA_OGGETTI`, `conftest.KIT_COMUNE`).
5540. *(→ game design, risposta: D521)* **Domande all'autore** (D460): dove nasce la dotazione (punto 9, invariato); il valore di un oggetto per rarità;
  quante frecce nel kit e nei drop del goblin, quanto è raro il dente; le «3 notti alla locanda»; chi concede il kit
  (ora le quattro classi: o una fonte comune?); «+3 Regen Mana» (e Vesti di Stoffa contro «Difesa magica 2» delle
  regole di partenza), «+10% vs non-morti», «Focus divino».
