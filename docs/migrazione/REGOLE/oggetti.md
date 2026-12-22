# Oggetti

Le regole degli oggetti così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/` salvo dove è scritto `frontend/tests/`.

Fuori da questo file: vincolata o no, consegne, limite di consegne, perdere e riprendere una fonte → fonti e concessioni; righe di modificatore, ordine, tetto di critico e blocco → modificatori; che cosa fa un'abilità, ricarica e usi, attacco base → abilità; potenza dei miracoli → miracoli; durate e ricariche → tempo e durate.

## Le categorie

- Le categorie degli oggetti sono voci del catalogo, in un albero aperto curato dal Master: macro categoria → sotto categoria → definizione → istanza (D1, D6, D159). — test: `test_oggetti_a.py::test_seed_taxonomy_is_the_authors_tree`
- Le categorie classificano, raggruppano e filtrano soltanto. Nessun comportamento dipende dalla categoria: slot, consumo, denaro, arma li dicono pezzi dell'oggetto, mai il nome della categoria (D112, D119, D159). — test: `test_oggetti_a.py::test_categories_carry_no_behaviour`, `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks`
- Filtrare per una categoria comprende le sue sotto categorie (D159). — test: `frontend/tests/oggetti.test.ts` («filtrare per categoria comprende le sotto categorie, per ogni via»)
- Una categoria o un oggetto può avere più genitori, alla pari, come abilità e status; niente cicli. Una spada magica a una mano sta sia in «Armi a una mano» sia in «Armi magiche» (D160). — test: `test_oggetti_a.py::test_a_category_can_have_more_parents_and_no_cycles`, `frontend/tests/oggetti.test.ts` («l'albero mette una categoria con più genitori sotto ciascuno, alla pari (D160)»)
- La tassonomia di partenza è quella dell'autore, come seed: Equipaggiamento (con Munizioni), Consumabili, Materiali, Reagenti, Strumenti, Reliquie, Valori, Arredi, Pet Items, Libri (libri abilità, grimori, tomi, diari). Il Master la cambia (D159, D169). — test: `test_oggetti_a.py::test_seed_taxonomy_is_the_authors_tree`
- Tutte le famiglie entrano nel catalogo e i loro oggetti si possiedono; il loro uso arriva con i loro sistemi: crafting e professioni, portatori che non sono personaggi, famigli e cavalcature (D162). — test: `test_oggetti_a.py::test_seed_taxonomy_is_the_authors_tree` (solo le famiglie)
- I libri abilità restano il contratto dei talenti (D18, D169). Vedi talenti. — test: nessuno
- La categoria è facoltativa: un oggetto si salva anche senza categorie (D6, D178). — test: `test_oggetti_c.py::test_a_name_is_enough_and_empty_fields_stay_undefined`

## Definizione e istanza

- La **definizione** è uguale per tutte le copie: nome, descrizione, categorie, slot che occupa, ciò che concede, requisiti, valore, peso, durabilità massima, se si impila (D163). — test: `test_oggetti_a.py::test_definition_holds_slots_requirements_and_numbers`
- La definizione è una voce del catalogo con un id; bastano id e nome, un campo vuoto vuol dire «non ancora definito» (D6). — test: `test_oggetti_c.py::test_a_name_is_enough_and_empty_fields_stay_undefined`, `test_oggetti_a.py::test_an_item_definition_is_a_catalog_entry_that_can_be_a_source`
- Solo il Master crea e cambia le definizioni (D6). — test: `test_oggetti_a.py::test_player_cannot_touch_the_item_catalog`, `test_oggetti_c.py::test_a_player_cannot_use_the_item_wizard`
- L'**istanza** è la copia di un portatore: chi la porta, quantità, durabilità attuale, se è indossata e dove (D163). — test: `test_oggetti_a.py::test_master_gives_stackable_items_into_one_instance`, `test_oggetti_b.py::test_wearing_takes_the_whole_alternative_and_sends_the_occupant_to_the_bag`
- Un'istanza ha un portatore solo: un PG, un PNG o un esemplare di creatura (D163). — test: `test_oggetti_a.py::test_database_wants_a_holder`, `test_oggetti_a.py::test_items_move_to_an_npc_and_to_a_creature`
- Copie di un oggetto impilabile si uniscono in una pila solo se hanno la stessa durabilità attuale (D179). — test: `test_oggetti_d.py::test_copies_with_different_durability_stay_in_separate_stacks`
- Indossata, un'istanza occupa gli slot che la definizione dichiara; ciò che occupava quegli slot torna nella borsa. Gli slot sono voci del catalogo, che il Master aggiunge (D6, D163, D523). — test: `test_oggetti_b.py::test_wearing_takes_the_whole_alternative_and_sends_the_occupant_to_the_bag`, `test_oggetti_a.py::test_slot_keys_match_the_database_vocabulary`
- Completare o cambiare una definizione vale subito per tutte le copie: tutto punta per id (D1, D6). — test: `test_oggetti_a.py::test_changing_slots_takes_a_worn_copy_off`
- Un oggetto si allega al diario per id dell'istanza, mai per nome (D1, D107). — test: `test_journal.py::test_create_with_attachments_snapshot`
- **Contratto, da costruire con l'incantamento**: una copia può avere un nome dato dal giocatore, una rarità propria e potenziamenti propri. Si incanta l'istanza, non la definizione (D163). — test: nessuno

## Denaro e valore

- Le monete sono oggetti del catalogo (Valori → Monete) con una quantità: si portano, si scambiano, si perdono e si consumano come ogni oggetto. Seed: Corona e Scellino (D161). — test: `test_oggetti_a.py::test_coins_are_stackable_items_under_values_coins`
- La scheda non ha colonne di monete né inventario scritto; chi le manda riceve un errore che dice dove si fa adesso (D59, D118, D161). — test: `test_oggetti_a.py::test_removed_sheet_fields_answer_422`, `test_oggetti_a.py::test_sheet_has_no_written_inventory_or_coins`
- Un oggetto non è denaro perché sta nella categoria Monete (D119, D159, D161): la categoria delle monete dice solo fra quali oggetti si sceglie la moneta di conto (D323). — test: `test_oggetti_a.py::test_categories_carry_no_behaviour`
- Il **valore** è una proprietà della definizione, per qualsiasi oggetto: un numero nella moneta di conto (oggi la corona). Una Corona vale 1; uno Scellino vale la frazione che il Master gli scrive (D161, D323). — test: `test_oggetti_a.py::test_coins_are_stackable_items_under_values_coins`, `test_oggetti_a.py::test_definition_holds_slots_requirements_and_numbers`
- Il valore si legge: il registro lo scrive su ogni movimento, i pagamenti lo usano per contare le monete, e la ricchezza di un portatore è il valore di ciò che ha (D609, D605, D610). Vedi «Pagare» qui sotto. — test: `test_valute.py::test_la_ricchezza_di_una_borsa_e_gli_oggetti_senza_valore`
- Lo Scellino vale 1/20 di corona: è il seed, il Master lo cambia (D26, D161). — test: nessuno
- Un oggetto che non scrive il suo valore vale quello della sua rarità (`valore_oggetto`, «dalla rarità»). Seme provvisorio: 10 corone una Comune, × 5 a ogni gradino (Non comune 50, Raro 250, Epico 1.250, Unico 6.250, Leggendario 31.250, Mitico 156.250, Divino 781.250); il Master lo cambia nella scala delle rarità (D26, D457, D521). — test: `test_risposte_10_12.py::test_d521_il_valore_di_un_oggetto_per_rarita_ha_un_seme`, `test_blocco3_oggetti.py::test_d456_d457_danno_e_valore_dalla_rarita_salvo_scritti`
- Una copia vale quanto la sua definizione; se una copia incantata o rovinata vale diversamente si decide con l'incantamento (D181, solo contratto). — test: nessuno
- La **moneta di conto** è una scelta della campagna, per id, fra le valute (gli oggetti della categoria delle monete, di partenza **Valori**, o di una sua sotto categoria, D325; anche la categoria delle monete è un dato della campagna): oggi la corona. I valori degli oggetti e i cambi dei regni sono espressi in essa, e una moneta non definita di un regno vale lei (D161, D194, D311, D323). — test: `test_oggetti_a.py::test_coins_are_stackable_items_under_values_coins`, `test_regni.py::test_d323_la_moneta_di_conto_e_una_scelta_della_campagna_e_cambiarla_riscala`
- La moneta di conto è l'unità: **vale sempre 1** e il suo valore non si scrive a mano (422); le altre valute tengono il loro valore come tasso verso di lei. Per cambiare unità si cambia la moneta di conto (D326). — test: `test_regni.py::test_d326_la_moneta_di_conto_vale_sempre_uno_e_non_si_scrive_a_mano`
- Il Master cambia la moneta di conto (Valheim conquista il continente: l'aurum diventa la moneta di base) e tutto si **riscala** con lo stesso valore relativo: se la nuova valeva 1,1 corone, ogni valore si divide per 1,1 (la corona vale 1/1,1 aurum) e i cambi dei regni espressi in corone si esprimono in aurum. Una moneta senza valore non si sceglie: non si saprebbe come riscalare (D323). — test: `test_regni.py::test_d323_la_moneta_di_conto_e_una_scelta_della_campagna_e_cambiarla_riscala`

## Quando vale ciò che un oggetto concede

- Un oggetto è una fonte come le altre: ha «Statistiche che dà» e concessioni, vincolate o no, e nessun modificatore diretto (D113, D164). Vedi fonti e concessioni. — test: `test_oggetti_b.py::test_stat_rows_and_armour_defence_through_existing_pieces`, `test_d80_d82.py::test_one_module_writes_the_grants_and_no_source_carries_modifiers`
- Ogni concessione e ogni riga di statistica di un oggetto dichiara quando vale: **mentre è indossato** oppure **mentre è posseduto**. Il dato c'è solo per gli oggetti (D164). — test: `test_oggetti_b.py::test_a_bound_grant_while_worn_comes_and_goes_with_wearing`, `test_oggetti_b.py::test_vale_se_is_only_for_items`
- L'editor propone «indossato»; «posseduto» è una scelta esplicita, e l'editor avvisa che vale anche dalla borsa (D164). — test: `test_oggetti_b.py::test_a_grant_while_possessed_holds_from_the_bag_with_a_warning`, `frontend/tests/oggetti_b.test.ts` («D164: una fonte con stati propone «indossato»…»)
- La condizione decide quando l'istanza dell'abilità esiste, come per le altre concessioni; il motore non chiede da dove viene (D164). — test: `test_oggetti_b.py::test_a_bound_grant_while_worn_comes_and_goes_with_wearing`
- Per le concessioni di abilità e status di un oggetto l'editor propone «vincolata»; il Master può scegliere «non vincolata» (D172). — test: `test_oggetti_d.py::test_an_item_proposes_bound_grants_of_abilities_and_status_but_never_of_items`, `frontend/tests/oggetti_d.test.ts` («D172: per un oggetto una concessione nuova parte vincolata…»)
- Una non vincolata di un oggetto si consegna una volta sola per definizione: la prima volta che il personaggio entra nello stato dichiarato con una copia di quell'oggetto. Togliere e rimettere, o indossare un'altra copia uguale, non consegna di nuovo (D173). — test: `test_oggetti_d.py::test_an_unbound_item_grant_is_delivered_once_per_definition`
- La consegna unica vale anche per le «Statistiche che dà» non vincolate (D185). — test: `test_oggetti_d.py::test_an_unbound_item_grant_is_delivered_once_per_definition`
- Un limite di consegne scritto dal Master sulla concessione sostituisce la consegna unica (D184). — test: `test_oggetti_d.py::test_a_delivery_limit_written_on_an_item_grant_wins_over_once`
- Un bonus scritto nell'editor di un oggetto nasce vincolato (D187). — test: `test_oggetti_d.py::test_an_item_proposes_bound_grants_of_abilities_and_status_but_never_of_items`
- Una vincolata vale finché l'oggetto è nello stato dichiarato; una non vincolata si consegna e resta al personaggio anche tolto l'oggetto (D80, D164). — test: `test_oggetti_b.py::test_a_bound_grant_while_worn_comes_and_goes_with_wearing`, `test_oggetti_b.py::test_an_unbound_grant_is_delivered_when_first_worn_and_stays`
- La stessa abilità concessa da più oggetti è una sola istanza: nessun accumulo dalle copie. Abilità diverse da oggetti diversi si sommano, sotto il tetto (D116, D164). — test: `test_oggetti_b.py::test_the_same_ability_from_two_items_is_one_instance`
- Le «Statistiche che dà» di un oggetto entrano nel totale della statistica e nella colonna «Oggetti» (D25, D113). — test: `test_oggetti_b.py::test_stat_rows_and_armour_defence_through_existing_pieces`
- Ciò che si usa e si consuma (una pozione) non è una concessione: è l'uso dell'oggetto, scritto sulla definizione (D164, D166). — test: `test_oggetti_b.py::test_using_a_consumable_removes_a_copy_and_at_zero_the_instance`

## Armatura e scudo

- Difesa, Difesa magica e Blocco hanno un parametro «dell'armatura» (difesa dell'armatura, difesa magica dell'armatura, blocco dello scudo), 0 se nessuna fonte lo dà. Le passive di un'armatura o di uno scudo fanno `somma` sul parametro, non sul valore finale (D171). — test: `test_oggetti_d.py::test_armour_defence_is_a_formula_parameter_that_scales_with_the_stat`, `test_oggetti_b.py::test_stat_rows_and_armour_defence_through_existing_pieces`
- Le formule fanno crescere il parametro: Difesa = VIT/10 + difesa dell'armatura × (1 + VIT/100); Difesa magica = INT/10 + difesa magica dell'armatura × (1 + INT/100); Blocco = blocco dello scudo + STR/40, solo se il blocco dello scudo è più di 0. Restano tetto e ordine dei modificatori (D171). — test: `test_oggetti_d.py::test_armour_defence_is_a_formula_parameter_that_scales_with_the_stat`, `test_rules.py::test_kelvin_combat_values`

## L'arma

- L'attacco con un'arma è l'uso dell'arma, scritto sulla sua definizione, con formula e tipo di danno; il tipo è obbligatorio (D127, D165). — test: `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks`, `test_d127_d130.py::test_a_damage_effect_needs_its_type_and_magic_is_no_longer_the_default`
- È un'arma ciò il cui uso è un attacco: lo dice l'uso, mai la categoria (D159, D165). — test: `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks`
- Chi impugna due armi ha due attacchi da scegliere, uno per arma (D165). — test: `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks`
- Quanto vale la seconda mano lo dice un'abilità (per esempio un talento «Doppia impugnatura»), non una regola (D165). — test: nessuno
- Senza armi resta l'attacco base; con un'arma pronta l'attacco base sparisce. Un altro attacco (un pugno) lo dà un'abilità (D165, D175). Vedi abilità. — test: `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks`

## Uso e consumo

- L'uso di un oggetto (bere una pozione, leggere una pergamena, colpire con un'arma) è scritto sulla definizione e segue le regole di ogni azione: tipo di azione, ricarica, bersagli (D166). — test: `test_oggetti_b.py::test_using_a_consumable_removes_a_copy_and_at_zero_the_instance`, `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks`
- L'uso è un riferimento a un'abilità del catalogo che si usa, incantesimi e miracoli compresi (D166, D174, D182). — test: `test_oggetti_d.py::test_an_item_use_can_be_a_miracle_with_the_faith_of_who_uses_it`, `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks`, `test_oggetti_d.py::test_an_item_use_can_be_a_spell_at_the_grade_written_on_the_item`
- Se l'uso è un incantesimo, la definizione dice a che grado lo lancia; il grado di chi lo usa non conta, e lo può usare anche chi non ha la sfera (D174). — test: `test_oggetti_d.py::test_an_item_use_can_be_a_spell_at_the_grade_written_on_the_item`, `frontend/tests/oggetti_d.test.ts` («D174: il grado dell'uso…»)
- Il grado scritto sull'oggetto vale per ogni uso, non solo per gli incantesimi; vuoto vale 1. Un incantesimo lanciato da un oggetto non va mai in overcast (D183). — test: `test_oggetti_d.py::test_an_item_use_can_be_a_spell_at_the_grade_written_on_the_item` (solo il grado)
- Se l'uso è un miracolo, la potenza viene dalla Fede di chi usa l'oggetto, con i suoi modificatori sulla potenza; non serve conoscerlo né essere devoto (D182). — test: `test_oggetti_d.py::test_an_item_use_can_be_a_miracle_with_the_faith_of_who_uses_it`
- Due oggetti con lo stesso uso condividono la ricarica, perché la ricarica è dell'abilità; ricariche separate vogliono due abilità (D86, D176). — test: `test_oggetti_d.py::test_two_items_with_the_same_use_share_the_cooldown`
- Gli usi per ricarica dell'uso di un oggetto si contano come per l'abilità conosciuta: le righe delle passive di chi usa l'oggetto arrivano al motore per la stessa via, e l'uso è anche le abilità da cui la sua deriva (D64, D86). — test: `test_d69_d86.py::test_d86_a_passive_that_adds_uses_reaches_the_engine_when_the_ability_is_an_items_use`
- L'uso di un oggetto è il gesto unico con l'abilità dell'uso (D224): si stima e si applica come ogni abilità, su uno o più bersagli. «Annulla» di uno scontro restituisce la copia consumata e le cariche spese (D228). — test: `test_gesto.py::test_an_item_use_is_the_same_gesture`, `test_d224_d228.py::test_d228_undo_gives_back_the_long_recharge_and_the_consumed_item`
- L'uso dichiara quanto consuma: «consuma 1» oppure niente. Arrivata a zero la quantità, l'istanza sparisce (D166). — test: `test_oggetti_b.py::test_using_a_consumable_removes_a_copy_and_at_zero_the_instance`
- Un buono è un oggetto il cui uso è di solo testo e consuma la copia: «Buono per una notte alla locanda» si usa da posseduto con «Notte alla locanda», e il Master racconta la notte (D521). — test: `test_risposte_10_12.py::test_d521_tre_buoni_della_locanda_che_si_consumano_usandoli`
- Le cariche (una bacchetta da 5 usi) sono la quantità dell'istanza, oppure una carica sull'istanza che si ricarica come ogni ricarica (D73, D166): la ricarica parte al primo uso fatto con tutte le cariche, le altre restano usabili e alla fine tornano tutte; senza cariche l'oggetto non si usa finché non tornano; il tempo la fa scalare dentro e fuori dagli scontri. — test: `test_oggetti_b.py::test_using_a_consumable_removes_a_copy_and_at_zero_the_instance`, `test_pacchetto_b.py::test_an_item_charge_is_spent_and_comes_back_like_every_recharge`, `test_pacchetto_b.py::test_in_a_fight_the_charge_recharges_six_seconds_at_each_turn_end_of_its_bearer`
- **Le cariche si contano copia per copia**: un oggetto con le cariche sull'istanza non si impila, ogni copia è un'istanza con le sue cariche (D204). Si dà in copie da 1, e ogni copia passa ad altri con le sue; non si può rendere impilabile. Dare le cariche a un oggetto che si impilava lo rende non impilabile e divide le sue pile in copie da 1, e ogni copia parte con tutte le sue cariche (D218). — test: `test_pacchetto_d.py::test_an_item_with_charges_does_not_stack_and_each_copy_has_its_own`, `test_pacchetto_d.py::test_giving_charges_to_a_stackable_item_splits_its_stacks`, `test_pacchetto_e.py::test_the_copies_of_a_split_stack_start_with_all_their_charges`

## Durabilità e peso

- La durabilità è un dato mostrato: massima sulla definizione, attuale sull'istanza; una copia nuova nasce con la massima (D163, D167). — test: `test_oggetti_a.py::test_non_stackable_items_give_one_instance_per_copy_with_full_durability`
- Quando la durabilità scende e che cosa succede a zero si decide con riparazione e crafting (D167, solo contratto). — test: nessuno
- Il peso è un dato della definizione; la regola del carico si decide in seguito (D167, solo contratto). — test: `test_oggetti_a.py::test_definition_holds_slots_requirements_and_numbers` (solo il dato)

## Dare e spostare

- Il Master dà un oggetto del catalogo a un portatore, con la quantità (D168). — test: `test_oggetti_a.py::test_master_gives_stackable_items_into_one_instance`, `test_oggetti_a.py::test_non_stackable_items_give_one_instance_per_copy_with_full_durability`, `test_corner_cases.py::test_item_instance_edge_cases`
- Un'istanza, o una parte della pila, passa da un portatore a un altro: scambio, furto, bottino raccolto (D168). — test: `test_oggetti_a.py::test_move_part_of_a_stack_and_merge_at_destination`, `test_oggetti_a.py::test_items_move_to_an_npc_and_to_a_creature`
- Indossano e tolgono il giocatore del personaggio o il Master (D180). — test: `test_oggetti_b.py::test_the_owner_wears_and_another_player_cannot`
- Il giocatore passa un oggetto del suo personaggio, o una parte della pila, a qualunque altro PG, anche fuori dal gruppo, e lo butta. Dare dal catalogo e spostare o togliere oggetti di altri portatori resta del Master (D180, D188). — test: `test_oggetti_d.py::test_the_player_passes_and_throws_away_the_items_of_their_own_pg`, `test_oggetti_a.py::test_player_cannot_give_from_the_catalog_or_use_the_master_routes`
- Il Master toglie un'istanza o una parte della pila: a zero l'istanza sparisce (D166, D168). — test: `test_oggetti_a.py::test_remove_part_of_a_stack_or_the_whole_instance`
- Ogni gesto che cambia chi ha l'oggetto o se è indossato cambia subito ciò che l'oggetto concede (D164). — test: `test_oggetti_b.py::test_a_grant_while_possessed_holds_from_the_bag_with_a_warning`
- Il bottino di un incontro è un elenco di oggetti del catalogo con la quantità; il testo libero del bottino resta accanto e il programma non lo legge (D553). — test: `test_d553.py::test_d553_il_bottino_dell_incontro_e_fatto_di_oggetti_e_tiene_il_testo`, `test_d553.py::test_d553_un_oggetto_che_non_e_nel_catalogo_non_entra`
- Alla vittoria (un nemico abbattuto, catturato o arreso) la chiusura dello scontro propone il bottino dell'incontro già dato a un PG; il Master lo distribuisce o lo lascia (D553). — test: `test_d553.py::test_d553_alla_vittoria_la_chiusura_propone_il_bottino_dell_incontro`, `d553.test.ts`
- Un nemico chiude lo scontro abbattuto, catturato, arreso, fuggito o in allenamento; arreso, fuggito e allenamento valgono la parte dell'EXP di una regola del Master (seme 1, 0 e 0,5) (D506, D553). — test: `test_d553.py::test_d553_arreso_e_allenamento_valgono_la_parte_della_loro_regola`
- **Contratto, dopo**: il bottino tirato che produce oggetti veri, e i negozi (D168). — test: nessuno

## Il registro dei movimenti

- Niente nasce o sparisce senza una riga che lo dice: ogni volta che le copie di un portatore cambiano, il registro scrive che cosa, quanto, da chi, a chi, quando, per quale causa e a quale valore (D609). «Nessuno» è il mondo: ciò che arriva da nessuno nasce, ciò che va a nessuno sparisce (D605). — test: `test_registro.py::test_dare_spostare_e_togliere_a_mano`, `test_registro.py::test_il_seme_torna_e_le_tabelle_sono_stato`
- Ciò che è scritto non si corregge e non si toglie; l'ordine dei fatti è quello di scrittura, non l'ora di gioco (D609, D263, D269). — test: `test_registro.py::test_l_uso_consuma_e_l_annullamento_rettifica`, `test_registro.py::test_dare_spostare_e_togliere_a_mano`
- Ogni movimento dice la sua causa: la mano del Master, il gesto del giocatore, un'offerta accettata, il bottino di uno scontro, la ricompensa di una missione, una concessione, l'uso che consuma, una richiesta accettata, la Forgia, uno scambio, una rettifica; e, quando c'è, indica per id ciò che l'ha causato (D609, D614). Senza una causa non si dà, non si sposta e non si toglie. — test: `test_registro.py::test_il_giocatore_passa_e_butta`, `test_registro.py::test_la_ricompensa_di_uno_scontro`, `test_registro.py::test_la_causa_di_chi_da_per_una_via_generica`, `test_registro.py::test_senza_causa_non_si_muove_nulla`
- Un'offerta accettata è uno scambio avvenuto: i suoi movimenti lo indicano. Il luogo dello scambio può non essere detto (D605, D609). — test: `test_registro.py::test_l_offerta_accettata_e_uno_scambio`
- Quattro vie non conoscono una causa e scrivono una rettifica, per differenza: l'annullamento di un'azione, l'eliminazione di un portatore, l'esemplare che diventa un PNG (le sue copie passano al PNG), la copia rimessa per leggere il passato (D609, D605-T). — test: `test_registro.py::test_l_uso_consuma_e_l_annullamento_rettifica`, `test_registro.py::test_l_esemplare_che_diventa_png_passa_le_sue_copie`, `test_registro.py::test_la_rettifica_riallinea_cio_che_e_scritto_a_mano`
- Eliminato un portatore, i suoi movimenti restano con il suo lato vuoto (D609). — test: `test_registro.py::test_un_portatore_eliminato_lascia_i_movimenti_con_il_lato_vuoto`
- Il valore scritto su un movimento è quello di una copia in quel momento (scritto sulla definizione, o dalla rarità); senza un valore resta vuoto, mai zero (D609, D6, D457). — test: `test_registro.py::test_un_oggetto_senza_valore_lascia_il_valore_vuoto`
- La conservazione: per ogni portatore e oggetto, ciò che il registro dice che ha coincide con le copie nelle sue borse (D609). — test: `conftest.py` (`_le_copie_tornano`, dopo ogni test), `test_registro.py::test_la_rettifica_riallinea_cio_che_e_scritto_a_mano`

## Il prezzo e lo scambio

- Non esiste un listino: il prezzo si calcola quando serve, e ogni passo è una riga che si legge (D605). Il **valore di mercato** parte dal valore dell'oggetto, scritto o della sua rarità, e riceve una riga per ogni dato che c'è: il regno del luogo produce o cerca l'oggetto o una sua categoria, il livello dei prezzi del luogo, il ritocco del Master con il suo motivo. Il regno del luogo si trova risalendo ciò che lo contiene. — test: `test_prezzi.py::test_il_valore_di_mercato_ha_una_riga_per_ogni_dato_e_il_regno_si_trova_risalendo`, `test_prezzi.py::test_il_regno_che_cerca_alza_il_valore_e_l_oggetto_nominato_vale_come_la_categoria`
- Un dato che manca è una riga che non c'è (D6). Un oggetto senza valore non ha un prezzo stimato: lo scambio va al prezzo scritto dalle parti. — test: `test_prezzi.py::test_se_manca_un_dato_la_riga_non_c_e`, `test_scambi.py::test_senza_valore_non_c_e_un_prezzo_stimato`
- Il livello dei prezzi di un luogo è una sua misura: il valore è una percentuale che si somma. Vale quella del luogo dello scambio, non di ciò che lo contiene (D618). — test: `test_scambi.py::test_il_livello_dei_prezzi_e_una_riga_solo_se_il_luogo_lo_ha`
- Il prezzo non scende mai sotto il pavimento, una regola del Master (D605). — test: `test_prezzi.py::test_il_prezzo_non_scende_mai_sotto_il_pavimento`
- Le monete usate per pagare non hanno scarto (D605). Nel luogo dello scambio una moneta vale il cambio scritto dal regno del luogo, altrimenti quanto dice la sua definizione; pagamento, resto e arrotondamento la contano a quel valore (D605). — test: `test_prezzi.py::test_una_moneta_non_passa_dal_valore_di_mercato`, `test_economia.py::test_le_monete_con_cui_si_paga_valgono_il_cambio_del_luogo_e_non_hanno_scarto`
- **Cambiare valuta è uno scambio** con il suo scarto: una moneta data o chiesta come merce si vende o si compra al cambio del luogo, meno o più lo scarto. Due regni con cambi diversi non danno un guadagno senza cambiare luogo, e cambiare e ricambiare nello stesso luogo perde (D605, D606). — test: `test_economia.py::test_cambiare_valuta_e_uno_scambio_con_il_suo_scarto`, `test_economia.py::test_chi_non_ha_il_commercio_cambia_al_margine_di_base`, `test_economia.py::test_due_regni_con_cambi_diversi_non_danno_guadagno_senza_cambiare_luogo`
- Lo **scarto** è il Commercio della controparte meno quello di chi agisce, mai sotto il minimo; una controparte senza Commercio ha il margine di base. Chi compra paga il valore più lo scarto, chi vende incassa il valore meno lo scarto. Il Commercio è una statistica come le altre, con i suoi modificatori (D606). — test: `test_prezzi.py::test_lo_scarto_e_il_commercio_dell_una_meno_quello_dell_altro_mai_sotto_il_minimo`, `test_prezzi.py::test_il_commercio_lo_cambiano_i_modificatori_come_ogni_statistica`
- Comprare e rivendere nello stesso luogo perde sempre, anche per il mercante più bravo (D606). — test: `test_scambi.py::test_comprare_e_rivendere_nello_stesso_luogo_perde_sempre`
- Il luogo dello scambio è quello della controparte, o quello scritto dal Master. Chi propone non lo sceglie, e non scrive il ritocco (D605). — test: `test_scambi.py::test_il_luogo_non_lo_sceglie_chi_propone`
- Un'offerta può essere **al prezzo**: dice che cosa chi offre dà e che cosa riceve, e le monete le calcola il programma. Chi agisce è chi offre. Accettarla è eseguire lo scambio: oggetti e monete passano insieme, tutto o niente, e lo scambio scritto nel registro porta il luogo e le righe del prezzo (D619, D609). — test: `test_scambi.py::test_comprare_l_anteprima_non_scrive_e_l_esecuzione_muove_tutto`, `test_scambi.py::test_un_errore_a_meta_non_lascia_nulla_di_mosso`
- L'anteprima non scrive nulla: mostra le righe del prezzo, il pagamento e ciò che impedisce (D605, D619). Di due esecuzioni della stessa offerta ne passa una. — test: `test_scambi.py::test_comprare_l_anteprima_non_scrive_e_l_esecuzione_muove_tutto`
- Se fra l'anteprima e l'esecuzione il prezzo cambia oltre la tolleranza (una regola del Master), lo scambio non avviene: chi ha offerto rivede il prezzo, e chi accetta guarda l'anteprima nuova (D619). — test: `test_scambi.py::test_il_prezzo_cambiato_chiede_un_anteprima_nuova`
- Il resto che manca lo conferma chi decide per chi paga: il giocatore per il suo PG, il Master per un PNG; il Master può sempre (D615, D616). — test: `test_scambi.py::test_il_resto_che_manca_lo_conferma_chi_decide_per_chi_paga`
- **Si annulla solo l'ultimo scambio** di quel luogo e di quegli oggetti: ciò che era passato torna indietro, tutto o niente, e il registro tiene lo scambio e il suo annullamento (D609, D263). Uno scambio annullato e il suo annullamento non contano per dire qual è l'ultimo. — test: `test_economia.py::test_annullare_l_ultimo_scambio_rimette_le_borse_e_il_registro_resta`, `test_economia.py::test_non_si_annulla_se_un_oggetto_dello_scambio_e_stato_mosso_altrove`, `test_economia.py::test_ci_torna_cio_che_era_nato_dal_catalogo`
- Per uno scambio più vecchio si propone lo scambio contrario, al prezzo di oggi (D609). — test: `test_economia.py::test_non_si_annulla_se_dopo_c_e_stato_altro_e_si_propone_il_contrario`
- Lo annulla chi decide per tutte le parti: per un PG il suo giocatore, per un PNG e per il mondo il Master. Il Master annulla sempre da solo (D620). — test: `test_economia.py::test_il_consenso_e_di_chi_decide_per_tutte_le_parti`
- Un'offerta accettata che dava anche una missione o dei doni non si annulla: la disfa il Master, a mano (D621). — test: `test_economia.py::test_un_offerta_con_un_dono_o_una_missione_non_si_annulla`
- Il Master vede tutto il registro; ciascuno vede i suoi scambi (D609). — test: `test_economia.py::test_il_master_vede_tutto_il_registro_e_ciascuno_i_suoi_scambi`
- Per proporre uno scambio il giocatore vede ciò che un PNG conosciuto dal suo PG ha nella borsa, non ciò che indossa; di un PNG che non conosce non vede nulla (D622). La ricchezza di una borsa dice anche quante cose non hanno un valore (D610). — test: `test_economia.py::test_la_ricchezza_e_la_merce`, `test_economia.py::test_un_png_a_cui_si_chiede_puo_dare_dal_catalogo_se_lo_scrive_il_master`
- L'ora di uno scambio è il presente del PG che agisce; se chi agisce non è un PG, quello del PG controparte; senza PG, l'ora del mondo. Vale per ogni offerta accettata (D617). — test: `test_scambi.py::test_l_ora_dello_scambio_e_il_presente_di_chi_agisce`

## Il mercato che si muove

- Ogni luogo scambia da solo, ogni giorno, una certa quantità di ogni categoria di merce: il **giro d'affari**. Viene dalla taglia del luogo (la somma delle misure che il Master ha detto che contano, ciascuna per il suo peso) e da quanto gira la categoria; la proporzione è una regola del Master. La **scorta** è il giro di un certo numero di giorni, un'altra regola (D607, D630). — test: `test_mercato.py::test_villaggio_contro_citta`, `test_mercato.py::test_il_master_scrive_la_pressione_con_un_motivo_e_cambia_pesi_e_giri`, `test_mercato.py::test_il_seme_ha_un_villaggio_e_una_capitale_con_il_loro_mercato`
- Un luogo senza una misura che conta non ha un mercato suo, e una categoria senza un giro non ha mercato: la riga del mercato allora non c'è (D6, D607). — test: `test_mercato.py::test_un_luogo_senza_misure_non_ha_mercato_e_la_riga_non_c_e`
- Un oggetto legge e muove un mercato solo: quello della sua categoria più vicina fra quelle che hanno un giro (D628). — test: `test_mercato.py::test_la_categoria_di_mercato_e_la_piu_vicina_e_a_pari_distanza_la_piu_stretta`
- La **pressione** si conta in copie, per categoria, nel luogo: sale di uno per ogni copia comprata lì e scende di uno per ogni copia venduta. Sposta il prezzo di pressione ÷ scorta: lo stesso ordine scuote un villaggio e non si nota in una capitale (D607). — test: `test_mercato.py::test_comprare_alza_e_vendere_abbassa`, `test_mercato.py::test_villaggio_contro_citta`
- Lo spostamento non supera il tetto, in su e in giù, una regola del Master; e il prezzo non scende sotto il pavimento, che vince anche sul mercato (D607, D605). — test: `test_mercato.py::test_il_tetto`, `test_mercato.py::test_il_pavimento_vince`
- Il mercato è un fattore a parte, dopo il valore: ciò che il regno produce o cerca dice il valore a cui il prezzo torna, la pressione gli si muove attorno (D607, D299). Nell'anteprima è una riga «Mercato di…» con la sua percentuale. — test: `test_mercato.py::test_comprare_alza_e_vendere_abbassa`
- Un ordine paga la media dei prezzi che attraversa: intero o a pezzi vale lo stesso, anche al tetto e al pavimento; l'arrotondamento di ogni scambio non favorisce mai chi spezza (D607). — test: `test_mercato.py::test_la_media_lungo_la_pendenza_e_la_somma_dei_pezzi_anche_al_tetto_e_al_pavimento`, `test_mercato.py::test_spezzare_un_ordine_non_conviene_anche_oltre_il_tetto`
- Comprare e rivendere subito nello stesso luogo perde sempre, anche con il mercato mosso in un verso o nell'altro (D606, D607). — test: `test_mercato.py::test_comprare_e_rivendere_subito_perde_sempre_anche_con_la_pressione`
- Il luogo riassorbe la pressione al ritmo del suo giro, in linea retta, fino a zero. Il conto si fa quando si guarda, dal tempo passato sull'orologio del mondo, a tratti: oggi uno solo (D607, D630). — test: `test_mercato.py::test_il_riassorbimento_dopo_un_avanzamento_del_tempo`, `test_mercato.py::test_il_riassorbimento_e_una_lista_di_tratti`
- La pressione è quella del mondo, non del presente di chi compra: i mercati si sommano qualunque sia l'ordine in cui arrivano i fatti (D607, D566). — test: `test_mercato.py::test_la_pressione_sta_sull_orologio_del_mondo_non_sul_presente_di_chi_agisce`
- Contano solo gli scambi con un prezzo, fatti in un luogo. Un dono, un'offerta con il prezzo scritto dalle parti, un bottino e ciò che il Master dà non muovono il mercato; le monete non hanno un mercato (D607). — test: `test_mercato.py::test_doni_offerte_a_mano_e_bottini_non_muovono_il_mercato`
- Annullare uno scambio toglie la pressione che aveva messo (D609, D607). — test: `test_mercato.py::test_annullare_rimette_la_pressione`
- La pressione è una memoria: si rifà dal registro, dagli scambi e dalle correzioni del Master nell'ordine in cui sono stati scritti (D607, D609). — test: `test_mercato.py::test_la_pressione_si_ricostruisce_dal_registro`
- Il Master vede i mercati del mondo (giro, scorta, pressione, spostamento, fra quanto si riassorbe) e può scrivere o azzerare una pressione, con il suo motivo. Il giocatore vede solo la riga del mercato nell'anteprima del suo scambio: luogo, categoria, percentuale (D607, D629). — test: `test_mercato.py::test_la_vista_mondo_e_del_master_e_il_giocatore_vede_solo_la_riga`, `test_mercato.py::test_il_master_scrive_la_pressione_con_un_motivo_e_cambia_pesi_e_giri`

## Fonti che concedono oggetti

- Una fonte (classe, razza, titolo, talento, dio…) può concedere oggetti: una concessione non vincolata, con la quantità, consegnata una volta quando si riceve la fonte. Una concessione di oggetti vincolata non si salva (D80, D170). — test: `test_oggetti_b.py::test_a_source_grants_items_once_with_quantity_never_bound`, `frontend/tests/oggetti_b.test.ts` («D170: un oggetto concesso, con la quantità, mai vincolato»)
- Gli oggetti consegnati restano al personaggio anche se perde la fonte (D80, D170). — test: `test_oggetti_b.py::test_a_source_grants_items_once_with_quantity_never_bound`
- L'equipaggiamento iniziale di una classe è una concessione di oggetti, scritta nello stesso editor delle altre concessioni; alla creazione il personaggio lo riceve con la classe, **già indossato** negli slot giusti: i suoi bonus valgono da subito. Ciò che non si indossa (il kit comune, le monete) resta in borsa (D80, D170, D485, D521). — test: `test_risposte_10_12.py::test_d521_la_dotazione_di_partenza_nasce_indossata`, `test_oggetti_b.py::test_creation_delivers_the_class_starting_equipment`, `test_passo11.py::test_starting_catalog_is_the_seed_and_nothing_else`, `test_api.py::test_create_character`
- Il denaro è un oggetto che il Master dà o che una fonte concede (D161, D170). — test: `test_api.py::test_create_character`
- **Il kit comune**: alla nascita ogni PG riceve, oltre alla dotazione della classe, 20 corone, una borsa da cintura, una borraccia, 2 razioni, i vestiti di Valeria, 20 frecce e 3 «Buono per una notte alla locanda». Sono concessioni della «Dotazione comune», la dotazione che ogni PG ha dalla nascita qualunque sia la sua classe (D459, D521, D527; vedi [fonti e concessioni](fonti_e_concessioni.md)). Le 20 frecce sono un seme provvisorio (D26). — test: `test_blocco3_oggetti.py::test_d459_il_kit_comune_arriva_alla_creazione`, `test_d527_b.py::test_ogni_pg_nasce_con_le_dotazioni_anche_con_una_classe_nuova`, `test_risposte_10_12.py::test_d521_tre_buoni_della_locanda_che_si_consumano_usandoli`
- **Ciò che la dotazione promette vale mentre è indossata**, come una passiva con il nome dell'oggetto concessa finché lo si indossa (il «bonus» di D82): le Vesti di Stoffa danno +3 alla rigenerazione del Mana e +2 alla Difesa magica dell'armatura; il Simbolo Sacro («Focus divino», in mano secondaria) dà +10% alla potenza dei miracoli di chi lo tiene, seme provvisorio (D455, D476, D521). — test: `test_risposte_10_12.py::test_d521_le_vesti_di_stoffa_danno_difesa_magica_mentre_indossate`, `test_risposte_10_12.py::test_d521_il_simbolo_sacro_da_potenza_ai_miracoli_di_chi_lo_tiene`, `test_dopo_blocchi_3_4.py::test_d476_le_vesti_di_stoffa_danno_piu_3_regen_mana`
- I drop della Valle: il Goblin esploratore lascia 2–6 corone e 1–5 frecce, il Topo gigante un dente al 10%; frecce e probabilità sono semi provvisori (D26, D458, D521). — test: `test_blocco3_oggetti.py::test_d458_monete_a_caso_e_drop_raro`

## Requisiti

- I requisiti di un oggetto (statistiche per id e livello) si calcolano sul personaggio e si mostrano; non vietano nulla, nemmeno indossare (D10, D30). — test: `test_oggetti_b.py::test_requirements_are_shown_and_never_block_wearing`, `frontend/tests/oggetti_b.test.ts` («D10, D30: i requisiti non raggiunti si leggono…»)

- I requisiti si confrontano con i valori del personaggio senza ciò che l'oggetto stesso dà: un guanto +5 STR che chiede STR 30 non è raggiunto con STR 25 (D177). — test: `test_oggetti_d.py::test_requirements_are_checked_without_what_the_item_itself_gives`
- Si toglie solo ciò che vale finché si ha l'oggetto: ciò che l'oggetto ha già consegnato per sempre è del personaggio e conta (D186). — test: `test_oggetti_d.py::test_what_an_item_already_delivered_for_good_counts_for_its_requirements`

## La Fede degli oggetti

- La Fede data da un oggetto conta tutta nella potenza di un miracolo, per la stessa via di ogni fonte (D140). Vedi miracoli. — test: `test_oggetti_b.py::test_an_item_with_faith_raises_the_miracle_power`

## Non deciso

- **Che cosa cambia il giro per un periodo** (una stagione del raccolto, chi amministra bene): rimandato dall'autore (D630). Oggi il giro dipende solo dalle misure del luogo e dai numeri del Master.
- **Un fatto del mondo che muove un prezzo per una durata** (una carestia, una fiera: D607): manca il pezzo che dà a un luogo, per una durata, un effetto su una sua misura o sul giro. Oggi il Master scrive la pressione a mano, o ritocca il prezzo di uno scambio. La domanda è in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md).
- **La forma della formula del giro** e sette letture di chi ha costruito (12–18) aspettano la conferma dell'autore: «Da confermare» in D631.

## Da fare nel programma

- **Il motore economico** (D605–D613, D605-T; schema [A011](../../artefatti/A011_economia_schema.html)): il nucleo di D613 è costruito. Ci sono: il registro dei movimenti (D614), pagare (D615), il prezzo e lo scambio (D616–D619, D619-T), annullare, il cambio di valuta e la sezione Economia, con le viste Scambio e Registro (D620–D623), il mercato che si muove e la vista Mondo (D607, D628–D631). Mancano: i luoghi collegati (D608), aprire dalla riga di un mercato gli scambi che l'hanno mosso, il guadagno come lettura (D610), le passive del mercante (D611), paghe, debiti, tributi e cassa (D612); un PNG senza monete non paga dal mondo; fra due giocatori l'annullamento passa dal Master. Undici letture di chi ha costruito aspettano la conferma dell'autore («Da confermare» in D619-T, le prime cinque, e in D623, dalla 6 alla 11).

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Solo contratto, nessun test possibile

- I libri abilità restano il contratto dei talenti (D18, D169).
- L'incantamento dell'istanza: nome, rarità e potenziamenti propri (D163).
- Il valore non si legge: niente totali, resto o pagamenti (D161).
- Durabilità che scende e regola del carico (D167).
- Bottino tirato e negozi (D168).

### Criterio, nessun test diretto

- La seconda mano la dice un'abilità (D165): non c'è nessuna regola da provare.
