# Scelte tecniche: Le risposte del 5 dicembre: D428–D445 (5420–5459)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le risposte del 5 dicembre: D428–D445 (5420–5459)

5420. **Il grado ereditato** (`app/pg_abilita.py`): `antenati_padroneggiati` risale la catena dei parent; `grado_ereditato` è il grado più alto fra gli antenati padroneggiati (i gradi fusi contano come la loro somma); `grado_agito_nodo` = il proprio grado se il nodo è padroneggiato e un antenato lo è (somma), altrimenti il massimo fra il proprio e l'ereditato. I fratelli non entrano.
5421. **Il paradigma** (`app/uso.py`, `_nodo`) porta `grado_agito`; il grado di un albero è il massimo dei `grado_agito`. Il frontend (`ParadigmNode.grado_agito`) lo legge allo stesso modo.
5422. *(→ game design, risposta: D521)* **D89 con il grado ereditato**: `stato_progresso` usa il grado agito nello scambio fra ramo e antenato. Domanda all'autore: se l'ereditarietà debba amplificare il progresso dei rami (oggi sì, come al grado che usa).
5423. **`nodo_della_specializzazione(db, part)`**: le istanze personali dell'abilità della particolarità il cui parent è l'istanza che si chiudeva o un suo percorso, solo se l'abilità matura progresso e nessuna concessione o particolarità le tiene. `rimuovi_particolarita` le raccoglie prima, toglie la particolarità, poi `rimuovi(con_rami=True)` e `_fonte_finita`.
5424. **La regola `exp_fuggiti_fattore`** (`app/regole.py`, sezione EXP): `rules.exp_gain(..., fuggito=True)` moltiplica per il fattore; `exp_for` scrive «(fuggito)».
5425. **Chi è fuggito** (`app/ricompense.py`, `_fuggito`): un combattente con `fuggito` nello stato dello scontro; il Master può passare `fuggito` nella richiesta. `_contati` conta i fuggiti con il fattore.
5426. **L'avanzo** (`rules.avanzo_al_livello`) = avanzo / f(L) × f(L+1), con f il fattore dello scalino (`rules.fattore_scalino`); `gain_exp` ripete finché l'EXP supera 100. Al level up (`ricompense.dai_exp`, `routers/characters.py`) `risorse.piene(c)` mette `attuale` a None = piena al massimo nuovo. I pet non passano di qui (domanda all'autore). *Rivista da D452: anche i famigli (5503).*
5427. **L'arma della regola** (`app/portatore_motore.py`): `creature_da_righe` segna `arma_regola` = {livello, rarita, taglia} quando la riga non scrive il danno; `_arma_su` (in `rileggi`) la ricalcola con le regole di adesso (`arma_della_regola`).
5428. **Il bersaglio `tempo_lancio`** del modificatore (`calcolo.TEMPO_LANCIO`, `modificatori.py`, `models.py`): nessuna colonna di bersaglio; i vincoli della tabella si riscrivono (revisione 0103).
5429. **La canalizzazione del lancio** (`app/engine.py`, `_cast`): se lo scontro è `strutturato` (lo mettono `start` e `pull`), il gesto non è una reazione e `tempo_di_lancio` > 1, il motore mette in attesa {tipo: canalizzazione, lancio: True, turni: tl−1, tempo_lancio} e scrive «comincia a lanciare». A ogni `start_turn` i turni scendono e l'azione principale è spesa; `end_turn_of` risolve a 0 (`completa_lancio`). `lanci_in_corso` li elenca.
5430. *(→ game design, da rivedere)* **Interrompere**: `POST /api/scontri/{sid}/combattenti/{cid}` con `interrompi: true` chiama `interrompi_lancio`; 409 se non c'è un lancio in corso. L'interruzione non applica «Concentrazione spezzata» (domanda all'autore). *Rivista da D454: nessuno status, il Mana speso è perso (5505).*
5431. *(→ game design, risposta: D521)* Le reazioni non canalizzano (domanda all'autore: tempo di lancio anche sulle reazioni).
5432. **I destinatari** (`ricompense.destinatari`) = presenti ∪ partecipanti allo scontro; `_bottino` accetta i partecipanti e rifiuta gli altri con «non è al tavolo in questa sessione né ha combattuto».
5433. **Il Mana della scala** (`risorse.massimo_della_scala`): le statistiche implicite (valore di creazione + (L−1) × aumento automatico), la formula della derivata, × il moltiplicatore della rarità. `della_scala` lo dà a PNG ed esemplari; `dell_esemplare` lo aggiunge quando la riga manca o non ha né massimo né attuale.
5434. *(→ game design, da rivedere)* **Il tetto sul danno fisso** (`engine.amount`, «fissa»): con un fattore di scarto < 1 il danno è `max(1, min × sf)`. `uso_di` tiene `scarto_fattore`.
5435. **Il flag `frazionamento`** (`USO.FLAG_FRAZIONAMENTO`, catalogo): una fonte lo concede come le altre capacità; `_capacita_su` lo mette sul combattente.
5436. **`grado_lancio`** su azione, anteprima, reazione e gesto: con il flag si lancia al grado scelto (fino al proprio; uno più alto si ignora); senza, un 422 dice «frazionarlo». Il frontend mostra la scelta del grado nel pannello dell'azione quando l'attore ha `frazionamento`.
5437. **`PATCH /api/abilita/usi/{uid}` con `livello_lancio`** (solo improvvisati): `uso.correggi_livello` riscrive livello e pezzi (scarto = livello − grado, peso dalla regola), overcast, poi `backlash_ricalcola`, `_allinea_fascia`, `_allinea_esito`. Il costo in Mana non si riaggiusta (domanda all'autore). *Rivista da D451: si ricalcola (5500–5502).*
5438. **Il flag `reazione_improvvisata`**: con il flag il motore propone «Improvvisa» fra le reazioni.
5439. **Il visto** (`app/improvvisati.py`): `_mech_vista` toglie i riferimenti alle sfere che l'osservatore non conosce (anche la chiave del tipo di danno); `registra_lancio` salta chi è a terra (non vivo o HP ≤ 0).
5440. **Il pet a terra** (`portatore_motore._e_pet`): `salva` non segna morto un pet che cade.
5441. **`bersagli_vita`**: `routers/scontri._registra` scrive nel registro del backlash, per ogni bersaglio, la vita prima del gesto e il delta ({portatore, nome, vita}).
5442. **`_allinea_bersagli`**: la correzione riscala il delta di ciascun bersaglio sul rapporto fra lancio corretto e lancio di prima, attraverso il nucleo (`carica`/`salva`), e riscrive `bersagli_vita`: una seconda correzione parte dai numeri nuovi. `correzione.bersagli` lo dice; `da_fare` resta per ciò che non si rifà da solo (gli status).
5443. **Il vissuto** (`uso.VISSUTO`, `passa_idee`): `tempo._ricariche` aggiunge a ogni improvvisato il tempo vissuto; `_passato` = max(orologio, vissuto) (domanda all'autore: somma o massimo). *Confermata da D454: il massimo.*
5444. **La regola `intensita_partenza`** (`modificatori._da_abilita`): una riga senza valore e senza intensità della concessione prende la regola e lo segna (`origine.intensita_dalla_regola`); con 0 resta muta. *Completata da D453: anche comportamenti e statistica modificata (5504).*
5445. **`sessione_tavolo.presenza_dichiarata`** (revisione 0103): `presenza` dà None se non dichiarata, altrimenti la lista (anche vuota). `PUT /api/calendario/sessioni/{numero}/presenti` con `pg_ids: null` torna a «tutti», con `[]` dice «nessuno».
5446. **`sessioni.entra`**: la creazione di un PG con una sessione aperta e la presenza dichiarata lo aggiunge.
5447. **La revisione 0103**: i vincoli di `modificatore`, la colonna e il suo seme, le due regole. Indietro: si perdono le righe `tempo_lancio` e la colonna.
5459. **I test** sono in `backend/tests/test_risposte_05_12.py` e `frontend/tests/d433.test.ts`.

