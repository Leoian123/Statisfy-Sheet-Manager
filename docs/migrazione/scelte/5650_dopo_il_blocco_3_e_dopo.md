# Scelte tecniche: Dopo il blocco 3 e dopo il blocco 4: D475–D485 (5650–5699)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Dopo il blocco 3 e dopo il blocco 4: D475–D485 (5650–5699)

5650. **`dio.dominio_id` torna obbligatorio** (revisione 0109): l'avanti usa la stessa funzione dell'indietro della
  0107 (un dio senza dominio ne riceve uno con il suo nome, o «Dominio di …» se il nome è preso). L'indietro lo rende
  di nuovo facoltativo, senza togliere nulla.
5651. **A chi risponde un dominio**: `dei.risponde_a(genitori, padroni)`, una funzione pura che risale l'albero dei
  domini (con un argine ai cicli), e `dei.dio_del_dominio(db, dominio_id)`. Le sezioni dei domini (`domini`,
  `domini_editor`) danno `dio_id` e `risponde_a` {id, nome}.
5652. La regola dei miracoli che ammettono un dominio e i suoi discendenti (D200) non cambia: chi decide quale dio
  concede che cosa resta la concessione del dio (D137). `risponde_a` è il pezzo che la devozione e i miracoli
  leggeranno; oggi lo mostra l'editor.
5653. `POST /api/voci` per un dio chiede di nuovo `dominio` (`obbligatori`: nome, dominio); `PATCH` di un dio rifiuta
  `dominio` (il dominio si rinomina con i domini).
5654. **`rigenerazione` è un tipo di bersaglio** (`calcolo.RIGENERAZIONE`), con `risorsa_id` obbligatorio (il vincolo
  `ck_modificatore_bersaglio`). Vale per ogni regola di rigenerazione di quella risorsa, in ogni contesto:
  `rules.regen_per_tick(c, g, res_max, risorsa_id)` passa la formula della regola dalla funzione unica con le righe
  `calcolo.per_rigenerazione`.
5655. Lo stesso valore va nella scheda (`risorse.pubbliche`, il «turno»), nello scontro (`risorse.per_scontro`, la
  `regen` del combattente) e nel tempo che passa (`rules.regenerate`).
5656. Il testo di una riga: «Regen MP +3».
5657. Il seme: la passiva «Vesti di Stoffa» (il nome dell'oggetto, come le altre della dotazione, D455) con la riga
  `rigenerazione MP somma 3`, concessa dall'oggetto mentre è indossato. La scrive `semina` della revisione 0109, che il
  seed dei DB nuovi chiama (`etichette.assicura_seed`); il file del seme è rigenerato.
5658. **Il «contro»**: la colonna `modificatore.contro_etichetta_id` (un'etichetta del catalogo, facoltativa). La
  riga per il calcolo porta `contro` {etichetta_id, nome}; `calcolo.contro_vera` dice se vale contro un bersaglio.
5659. **Chi porta un'etichetta**: la tabella `voce_etichetta` (voce, etichetta), per una specie, una razza, uno
  status (o ogni altra voce). Le rotte `GET/PUT /api/catalogo/etichette/portate/{voce_id}`. Le etichette di uno status
  valgono anche per i suoi derivati (D122).
5660. **Dove vale oggi**: sul danno nel motore, sopra il moltiplicatore di chi colpisce (`moltMag`, `moltFis` o la
  statistica della formula), quando il bersaglio porta l'etichetta (`engine.contro_di`). Sulla scheda, dove non c'è un
  bersaglio, la riga tace (`calcolo.nel_contesto`).
5661. Il combattente porta `etichette` (della specie per un esemplare, della razza per un PG o un PNG,
  `etichette.del_portatore`); il catalogo dello scontro porta `etichette_status` (con le ereditate).
5662. Le righe «contro» delle passive arrivano al motore come `contro` dell'abilità (`uso.per_scontro`); quelle degli
  status dal vivo (`modificatori_vivi`). Una passiva fatta solo di righe «contro» entra con la meccanica vuota.
5663. Il testo della riga aggiunge « contro «Non-morto»» (per esempio «… +10% contro «Non-morto»»).
5664. Il seme: l'etichetta «Non-morto», portata dal Custode d'ossa, e la passiva «Mazza Benedetta» con `derivata moltFis
  aumenta 10 contro Non-morto`, concessa mentre la mazza è indossata.
5665. `rarita.crea` scrive la regola `crescita_<chiave>` con la crescita della precedente (`regole.crescita`), se il
  corpo non dà `crescita`; `dalla_regola` lo dice («crescita»). Senza precedente resta il neutro di D420.
5666. L'editor delle meccaniche crea lo status al volo senza chiedere la polarità («+ Crea lo status «X» (neutro)»);
  i menu degli status hanno il gruppo «Neutri».
5667. **Il presente del gruppo** per chi entra è quello comune dei PG che ne erano già membri
  (`presenti.allinea_al_gruppo`, chiamata da `gruppi.imposta_membri`). Se i membri di prima divergono, o non ci sono
  PG, nessun presente comune: chi entra resta al suo, con un avviso se differisce.
5668. **Chi è indietro raggiunge il gruppo vivendo il tempo che manca nel contesto del riposo** (come il tempo pigro,
  D388): `tempo.avanza_tempo` per lui solo, l'orologio non si muove. Un PG fermo, o senza contesto del riposo, resta
  dov'è con un avviso.
5669. Gli avvisi tornano nella risposta di `PATCH /api/gruppi/{id}` come `tempo` [{pg, presente, presente_gruppo,
  testo}]; la pagina dei gruppi li mostra nel messaggio.
5670. **Il luogo è un possedimento**: `tocco_tempo.su_possedimento_id` e `contatto_tempo.su_possedimento_id`;
  nell'API il tipo dell'entità è «luogo».
5671. **Il modo**: `tocco_tempo.modo` e `contatto_tempo.modo`, «tocco» o «lettura». È il registro minimo delle
  osservazioni: una riga per PG ed entità, all'ultimo presente a cui l'ha guardata o toccata; una lettura diventa
  tocco quando il PG poi la tocca. Un contatto nasce anche dalle letture degli altri più avanti.
5672. `presenti.osserva(db, pg, entita)` = `tocca` in modo «lettura». Oggi la chiama la scheda pubblica di un regno
  guardata da un giocatore con il suo PG (`GET /api/regni/pubblici/{id}`); il Master che guarda non lascia segni.
5673. Il passaggio di mano di un possedimento (`regni.passa_di_mano`): il PG che lo lascia e quello che lo prende
  toccano il luogo (e il regno che entra o esce). L'insediamento in un seggio (`regni.insedia`): chi lascia il seggio e
  chi lo prende toccano il regno.
5674. L'oggetto passato (`POST /api/characters/{id}/oggetti/{iid}/passa`): chi dà tocca chi riceve e la copia che
  arriva, al suo presente; chi riceve tocca la copia al suo. Un contatto aggiunge una nota per chi passa.
5675. `presenti.tocca` indica il regno per la sua voce (`_id_entita`): il regno non ha una colonna `id`.
5676. **L'ora di una partecipazione** (`missioni._ora_della`): il presente del PG che la tiene; per un'organizzazione
  l'orologio. La usano l'apertura (le scadenze dei finali), un finale aggiunto o cambiato, i secondi che restano e la
  lettura delle scadenze nei due versi (`_scadenze`, `_riaperti`).
5677. Quando il presente di un PG si muove (`presenti.avanza`, `indietro`) le scadenze delle sue partecipazioni si
  rileggono (`missioni.presenti_mossi`). L'orologio che si muove le rilegge come prima.
5678. L'avviso del Master che regola l'orologio (D269) dice le scadenze di un PG solo se il suo presente era
  all'orologio (lo segue, D484).
5679. `tempo.ha_vissuto` (i round di uno scontro) muove i presenti di chi combatte anche se è fermo
  (`presenti.avanza(…, anche_fermi=True)`); «Il tempo passa» e il riposo continuano a saltare i fermi.
5680. D484 conferma ciò che c'era: `segui_orologio` muove solo i presenti all'ora di prima; `presenti()` esclude un
  non partecipante solo dentro il periodo dell'evento; la regola `tempo_scarto_massimo_giorni` vale 0. I test lo
  fissano.
5682. **D485**: `classi.indossa_la_dotazione(db, pg, classe_id)`, chiamata dalla creazione del PG
  (`POST /api/characters`) dopo la consegna della classe e prima delle risorse al massimo (così il Mana del Bastone
  conta). Indossa le copie degli oggetti che la classe concede non vincolati (`concessioni.di_fonti`).
5683. Ogni copia va nella prima alternativa di slot tutta libera (`oggetti.indossa_se_libero`): nulla si toglie di
  dosso; una copia senza alternativa libera, o senza slot, resta in borsa. Vale solo alla creazione: una classe data
  dopo consegna in borsa come prima.
5684. L'anteprima della creazione (`POST /api/rules/preview`) non porta oggetti dalla revisione 0049 (`classe_id` →
  422): i numeri della dotazione indossata compaiono sulla scheda del PG appena creato. Allinearla chiede un campo
  nuovo nell'anteprima e un cambio della pagina di creazione (domanda aperta).
5681. I test sono in `backend/tests/test_dopo_blocchi_3_4.py`; quelli che creavano un dio senza dominio (D466) sono
  tornati come prima di D466; quello del riposo di Kelvin (D268) ora vede la scadenza della sua missione al suo
  presente.

