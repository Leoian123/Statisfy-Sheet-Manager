# Scelte tecniche: Le risposte del 5 dicembre, blocco 3 — il catalogo: D464–D467 (5570–5599)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le risposte del 5 dicembre, blocco 3 — il catalogo: D464–D467 (5570–5599)

5570. **Le nove colonne** `creatura.rarita`, `titolo.rarita`, `concessione.rarita`, `talento.rarita`,
  `pg_talento.rarita`, `classe.rarita`, `missione.rarita`, `missione_ricompensa.rarita`, `oggetto.rarita` diventano
  `rarita_id`, foreign key verso `rarita.id` (`fk_<tabella>_rarita_id_rarita`); `missione.rarita_id` resta
  obbligatoria. Rivede la scelta 5321.
5571. **Il modello** ha il mixin `ConRarita` con la proprietà di sola lettura `rarita` (la chiave, letta dalla sessione
  della riga o, senza sessione, dal quadro): chi leggeva `x.rarita` continua a leggere la chiave. Si scrive solo
  `rarita_id`: le query per colonna usano `X.rarita_id`.
5572. **La soglia** è `riferimenti.rarita(db, valore, campo)`: un intero è l'id; un testo è la chiave esatta, oppure il
  nome (forma di confronto di `catalogo.norm`, anche la chiave con «_» al posto degli spazi). Vuoto = nessuna rarità.
  Errore: «Nome (chiave, id N)» di ogni rarità. `riferimenti.risolvi_corpo` la applica ai campi `rarita` e
  `rarita_id` (`CAMPI_RARITA`), e `GET /api/catalogo/voci/tipi` li elenca fra quelli che accettano un nome. I corpi
  delle rotte (`rarita: int | str | None`) accettano l'id o il testo; ogni servizio (`classi`, `titoli`, `oggetti`,
  `creature`, `talenti`, `missioni`) passa da lì.
5573. **Le risposte** danno `rarita` (la chiave, come prima) e `rarita_id`. I tipi del frontend hanno `rarita_id?`.
5574. **Il file del catalogo** scrive la chiave nel campo `rarita_id` (l'export legge la chiave dall'id); l'import
  accetta la chiave, il nome o l'id, e un file di prima con il campo `rarita` (lo legge come `rarita_id`).
5575. **La revisione 0107** (dopo la 0106): per ogni tabella aggiunge `rarita_id`, la riempie dalle chiavi (una chiave
  fuori dal catalogo ferma la revisione: la foreign key di prima lo impediva), ricostruisce la tabella senza `rarita`
  tenendo il contatore AUTOINCREMENT. Indietro: l'id ridiventa la chiave, nessun dato si perde. Le revisioni di prima
  che il seed riusa (0018, 0019, 0020, 0021, 0067, 0074, 0100, 0101, 0104) non nominano più la colonna o guardano
  quella che trovano. Idempotente.
5576. **Un meccanismo solo** (D465): `abilita.regole_alla_nascita` (D427) la chiama `abilita.crea` su ogni
  incantesimo, prima di convertire la meccanica; così la usano l'editor (`POST /api/abilita`), la creazione unica, la
  Forgia e le richieste (che creano con `abilita.crea`), le varianti. La creazione unica non la chiama più a parte
  (`routers/voci._incantesimo_alla_nascita` tolta). La richiesta dal grimorio (D447) la chiama ancora prima di
  controllare la bozza: la seconda volta non aggiunge nulla.
5577. **La modifica** (`abilita.modifica`): se il Master riscrive la meccanica di un incantesimo, `regole_alla_nascita`
  gira sulla meccanica scritta con il livello e le sfere di dopo; ciò che ha tolto torna dalla regola, poi
  `alle_regole` (D418) mette i flag come prima. La meccanica che l'editor rimanda (con il costo letto) resta com'è.
5578. **L'import JSON**: dopo aver scritto un'abilità con `dati.mech`, `_Importa.incantesimo_alle_regole` fa lo stesso
  su un incantesimo con livello (le sfere contate dalle righe di `incantesimo_sfera` del file) e mette
  `costo_dalla_regola`/`ricarica_dalla_regola` sui valori presi. Il file del seme non cambia (i suoi incantesimi hanno
  costo e ricarica scritti).
5579. Le prove che lanciano più volte di fila un incantesimo creato senza ricarica la scrivono 0
  (`test_backlash`, `test_d401_d405`).
5580. **La specie** (`creature.rarita_della_specie(c, livello)`): la sua rarità, altrimenti `rules.rarity_for_level` del
  livello della riga (di un esemplare, di una riga di bottino) o del `livello_base`; vuota senza livello. La usano la
  scala della specie (`creature.scala`, `per_riga`) e il bottino (`ricompense._livello_rarita`).
5581. **La rarità nuova** (`rarita.crea`): `precedente(db, ordine)` è quella subito prima nell'ordine; i numeri di
  `NUMERI_COPIATI` (`arma_base_min`, `arma_base_max`, `molt_creatura`, `valore_oggetto`) non scritti si copiano con
  `derivabili.completa`, e la risposta li dice in `dalla_regola` con `copiata_da`. `arma_base_max` non si copia se il
  minimo è scritto. Senza rarità precedente, i numeri restano quelli del modello. La crescita non si copia (resta la
  regola di D420). `GET /voci/tipi`: la rarità chiede solo il nome.
5582. **La polarità «neutro»**: `_POLARITA_STATUS` = buono, cattivo, neutro; il predefinito della colonna è «neutro».
  `status.crea` la usa senza polarità né genitore; il corpo `StatusIn` la accetta; la creazione unica non la chiede
  più. Il motore non cambia: dissolvi, ruba e le cure guardano «buono» o «cattivo», e uno status neutro non è nessuno
  dei due. `mech.Azione.polarita` (le etichette scritte prima degli editor) resta com'era.
5583. **I vincoli** `ck_status_polarita` e `ck_status_istanza_polarita` della 0107 accettano «neutro». Indietro: le
  righe neutre tornano «cattivo», con un avviso nel log.
5584. **Il frontend**: la polarità «Neutro» nell'editor degli status (il predefinito di uno status nuovo senza genitore)
  e nel filtro.
5585. **Il dio senza dominio**: `dio.dominio_id` può essere vuoto (0107). `dei.crea` senza nome di dominio non ne crea
  nessuno; `dei.modifica` (e `PATCH /dei/{id}`, campi nuovi `dominio` e `dominio_genitore_id`) dà un dominio al dio
  che non lo ha, per nome (`_suo_dominio`, la stessa via della creazione) o con `dominio_id` di un dominio di nessuno;
  a un dio che lo ha già, `dominio` è rifiutato (si rinomina con i domini). I miracoli di un dio senza dominio
  ammettono i tipi di danno di sistema e le sfere (`tipi_danno.ammessi_miracolo` con dominio vuoto). Indietro: un dio
  senza dominio ne riceve uno radice con il suo nome (o «Dominio di <nome>»), con un avviso nel log. L'editor (Magia)
  non chiede più il nome del dominio.
5586. I test sono in `backend/tests/test_blocco3_catalogo.py`. Aggiornati: `test_creazione_semplice`, `test_editor_catalogo`,
  `test_status`, `test_status_istanze`, `test_d152`, `test_d153_d158`, `test_sfere_dei`, `test_d355`, `test_d80_d82`,
  `test_d410_d415`, `test_missioni_3`, `test_passo9`, `test_passo10`, `test_passo11`.
5587. *Superata da D529.* **Il seed** (`app.seed.seed`): dopo utenti e sezioni del file (regole, rarità, derivate, tabelle di nomi, che i
  passi di prima leggono già da lì), `catalogo_json.importa(…, con_id=True)` porta voci e combinazioni del file. Poi i
  passi di sempre: ogni `assicura_*` trova il catalogo e aggiunge solo ciò che non è catalogo. Rivede la scelta 5332.
5588. **`con_id`**: le voci che nascono prendono l'id del file (`_Importa.nasce(vid=…)`); solo per il seed. Le voci che le
  revisioni hanno già seminato si abbinano per nome, come sempre, e hanno lo stesso id.
5589. *Superata da D529: non c'è più.* **`seed(db, dal_codice=True)`**: il catalogo lo scrivono i passi del codice, come prima. Lo usano
  `scripts/seme_json` (che rigenera il file) e il test che confronta le due vie.
5590. *Superata da D529.* **Il confronto** (`test_il_seed_dal_file_e_quello_del_codice_danno_lo_stesso_db`): stesso catalogo esportato,
  stessi id delle voci, stesse righe in ogni tabella (senza gli id surrogati e gli istanti). Cambiano solo gli id dei
  regni (nascono dopo il catalogo, non sono nel file) e ciò che li indica, la versione delle schede di esempio e il
  sale delle password.
5591. **L'import, più idempotente**: una riga satellite abbinata aggiorna la sua formula al suo posto (prima ne creava
  una nuova a ogni import e la vecchia restava orfana); una voce nata nello stesso import non sale di versione
  quando se ne scrivono i campi; un miracolo nasce con il suo dio se il dio c'è già (`ck_abilita_dio`, su un DB
  creato dai modelli); gli dei nascono prima delle altre voci.
5592. **I passi di prima, rifatti idempotenti sul catalogo che trovano**: la 0067 (`semina_mondo`: i modificatori delle
  forme di governo, i tipi di possedimento, i flag delle leggi di successione non si scrivono due volte) e i titoli di
  esempio (`_titoli_di_esempio`: il titolo «Nome (PG)» si cerca prima di crearlo).
5593. Riviste: le scelte 5321, 5332, 5404, 5411.

