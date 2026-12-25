# Modificatori

Le regole dei modificatori così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/` salvo dove è scritto `frontend/tests/`.

Fuori da questo file: che cosa fa uno status, stack, intensità e durata dell'istanza → status; condizione d'uso, inneschi, costo e usi come proprietà dell'abilità → abilità; «Statistiche che dà», concessioni vincolate o no → fonti e concessioni; durate, ricariche e rigenerazione → tempo e durate; potenza dei miracoli → miracoli; richieste → richieste.

## Che cos'è un modificatore

- Un modificatore è una riga: un bersaglio, un'operazione (`imposta`, `somma`, `aumenta`) e un valore. Il bersaglio è uno solo e si indica per id (D9, D17, D25). — test: `test_passo8.py::test_status_editor_writes_rows_by_id`, `test_passo8.py::test_database_refuses_incoherent_rows`
- Portano righe solo ciò che agisce: le abilità passive e gli status (D82, D113). — test: `test_passo8.py::test_a_known_passive_carries_modifiers_and_a_source_never_does`, `test_d113_a.py::test_status_api_accepts_modifiers_and_rejects_the_removed_fields`
- Un'abilità attiva non porta righe: modifica i numeri con lo status che applica (D82, D113). — test: `test_passo8.py::test_only_a_passive_carries_modifiers_and_power_is_read_using_the_miracle`
- Classe, razza, titolo e talento non portano righe di modificatore. Danno soltanto la lista «Statistiche che dà»: ogni riga della lista è un bonus fisso (`somma`) alla statistica (D25, D82, D113). Vedi fonti e concessioni. — test: `test_d80_d82.py::test_one_module_writes_the_grants_and_no_source_carries_modifiers`, `test_d113_c.py::test_the_explanation_names_the_title_and_the_titles_column_counts_it`
- Specializzazione e variante non portano righe: le righe sono dell'abilità che concedono (D112, D113). Vedi abilità. — test: `test_passo8.py::test_only_a_passive_carries_modifiers_and_power_is_read_using_the_miracle`
- Operazione, valore e bersaglio sono dati della riga: nessun caso speciale per il nome di un'abilità o di uno status (D17, D119). — test: `test_d113_b.py::test_the_eight_d17_cases_live_with_a_title_and_a_status`
- La condizione d'uso di un'abilità passiva vale per ogni sua riga (D112). Vedi abilità. — test: `test_d112_a.py::test_the_condition_belongs_to_the_ability_and_covers_every_row`

## Le tre operazioni e il loro ordine

- **`imposta`** fissa un valore o un parametro della formula (per esempio il divisore) e sostituisce la base. **`somma`** aggiunge un bonus fisso. **`aumenta`** aggiunge un bonus percentuale (D17, D25). — test: `test_passo8.py::test_single_function_order_and_explain`
- Ordine di calcolo: valore base dalla formula → `imposta` → `+` la somma dei `somma` → `× (1 + Σ aumenta)` (D17, D25). — test: `test_passo8.py::test_single_function_order_and_explain`
- Tutte le percentuali `aumenta`, di ogni origine, si sommano e si applicano una volta sola: +20% e +30% danno +50% (D17). — test: `test_d113_b.py::test_the_eight_d17_cases_live_with_a_title_and_a_status`, `test_d113_b.py::test_the_eight_d17_cases_with_the_single_function`
- Un `imposta` non annulla `somma` e `aumenta`: è il punto di partenza su cui si applicano (D17, D25). — test: `test_passo8.py::test_single_function_order_and_explain`, `test_passo8.py::test_stat_total_keeps_item_and_title_bonuses_under_an_imposta`
- I bonus fissi sono un solo meccanismo per titoli, oggetti, abilità passive e status (D25). Un oggetto dà statistiche come ogni fonte, con «Statistiche che dà» (D113, D164): vedi [oggetti](oggetti.md). — test: `test_passo8.py::test_stat_total_keeps_item_and_title_bonuses_under_an_imposta`, `test_oggetti_b.py::test_stat_rows_and_armour_defence_through_existing_pieces`
- Il calcolo non ha tetto né minimo: un +5000% e un −150% si applicano come sono (D9, D17, D113). I limiti esistono solo dove una regola li scrive: il tetto di critico e blocco (vedi sotto), il costo dell'azione mai sotto zero (vedi sotto), una risorsa mai sotto zero (D43, vedi tempo e durate). — test: `test_passo8.py::test_single_function_order_and_explain`
- Il calcolo tiene i decimali (con il titolo «Re dei Giochi» il Bonus Fortuna è 30,2). Come si mostrano le risorse: vedi tempo e durate (D38, D54, D113). — test: `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`

### Stack e intensità

- Una riga di uno status conta per ogni stack dell'istanza: due «Debolezza post-mortem» da −10% fanno −20% (D57). Stack e intensità stanno sull'istanza: vedi status. — test: `test_passo8.py::test_status_rows_follow_stacks_and_instance_value`, `test_d113_a.py::test_two_death_weaknesses_lower_every_stat_by_twenty_percent_and_the_explanation_names_the_status`
- Lo status «Modifica» tiene sull'istanza che cosa modifica e di quanto: lo decide chi lo applica (D113). — test: `test_passo8.py::test_modifica_status_on_a_catalog_statistic_now_changes_the_sheet`

## Effetto in corso ed effetto permanente

- Una riga di uno status è un **effetto in corso**. Una riga di un'abilità passiva, o della lista «Statistiche che dà» di una fonte, è un **effetto permanente** (D17, D113). — test: `test_d113_b.py::test_every_collected_modifier_says_which_effect_it_is`, `test_d113_c.py::test_the_explanation_names_the_title_and_the_titles_column_counts_it`
- Lo decide ciò che porta la riga, non chi la concede: un'abilità passiva è un effetto permanente qualunque fonte la conceda, anche uno status (D113). — test: `test_d113_b.py::test_every_collected_modifier_says_which_effect_it_is`, `test_passo8.py::test_a_known_passive_carries_modifiers_and_a_source_never_does`
- Fra due `imposta` sullo stesso bersaglio, quello di un effetto in corso prevale su quello di un effetto permanente, in qualunque ordine siano arrivati (D113). — test: `test_d113_b.py::test_the_eight_d17_cases_with_the_single_function`, `test_d113_b.py::test_the_eight_d17_cases_live_with_a_title_and_a_status`
- Fra due `imposta` dello stesso tipo vince l'ultimo attivato; ogni modificatore ricorda il momento in cui si è attivato (D17, D113). — test: `test_d113_b.py::test_the_eight_d17_cases_with_the_single_function`, `test_passo8.py::test_single_function_order_and_explain`
- Esempi: lo status «All In» prevale sull'abilità passiva «Re dei Giochi»; «All In» usato di nuovo durante la «Sfortuna» prevale su di lei, perché è l'ultimo attivato (D113). — test: `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`, `test_d113_d.py::test_all_in_used_again_during_sfortuna_the_last_activated_wins`
- `somma` e `aumenta` contano tutti, in corso e permanenti: la precedenza vale solo fra due `imposta` (D17). — test: `test_d113_b.py::test_the_eight_d17_cases_with_the_single_function`

## Una sola funzione di calcolo

- Un'unica funzione calcola ogni bersaglio: statistiche, valori derivati, massimi, potenza, costo, usi per ricarica, intensità di uno status applicato, contributo di una statistica (D17, D25, D33, D86, D112). — test: `test_passo8.py::test_single_function_order_and_explain`, `test_passo8.py::test_miracle_power_goes_through_the_single_function`, `test_d84_d86.py::test_the_number_of_uses_per_cooldown_is_one_without_a_modifier_and_follows_d17`
- In scontro e sulla scheda il calcolo è lo stesso: le righe che arrivano dalla scheda e quelle degli status in scontro passano insieme, e le percentuali si sommano una volta sola (D17). — test: `test_passo8.py::test_engine_combines_sheet_modifiers_and_live_ones_in_one_pass`, `test_passo8.py::test_engine_power_uses_the_single_function`
- Le formule leggono le statistiche già modificate: una VIT più alta alza il massimo degli HP; «−10% a tutte le statistiche» abbassa anche ciò che dipende dalla Fede (D9, D72). — test: `test_passo8.py::test_status_changes_totals_maxima_and_derived_and_explains_it`

## La spiegazione di un numero

- La spiegazione di un numero elenca i modificatori applicati e, a parte, quelli scartati con il motivo («un effetto in corso prevale su uno permanente: All In») (D17, D113). — test: `test_passo8.py::test_single_function_order_and_explain`, `frontend/tests/modificatori.test.ts` («D113 §2: la spiegazione di un calcolo…»)
- Ogni bonus si legge con il suo nome e la fonte che lo dà: «Fortuna (titolo Re dei Giochi) +10» (D82). — test: `test_d113_c.py::test_the_explanation_names_the_title_and_the_titles_column_counts_it`
- Una riga che tace per la sua condizione d'uso sta fra gli scartati, con il motivo (D112). — test: `test_d112_a.py::test_the_condition_belongs_to_the_ability_and_covers_every_row`, `frontend/tests/d112.test.ts` («la spiegazione di un numero: una riga che tace…»)
- Uno status nascosto modifica comunque il numero; il giocatore legge «Effetto nascosto», senza nome (D53). — test: `test_passo8.py::test_a_hidden_status_acts_but_the_player_does_not_read_its_name`

## I bersagli

- **Statistica**, per id. «Tutte le statistiche» sono tutte quelle del catalogo, anche Fede, Fortuna, KI e quelle create dopo (D72). — test: `test_passo8.py::test_death_malus_lowers_every_stat_and_stacks`, `test_passo8.py::test_seed_of_death_modifiers_equals_the_revision_and_covers_new_statistics`
- **Valore derivato**, anche un parametro della sua formula, come il divisore (D9). — test: `test_passo8.py::test_derived_formulas_declare_their_parameters`
- Il «+50% EXP» di «Slancio di rinascita» aggiunge 50 punti al Bonus EXP, non lo moltiplica (D71). — test: `test_passo8.py::test_death_malus_lowers_every_stat_and_stacks`
- **Massimo di una risorsa** (D9, D33). Un massimo che scende: vedi «Massimi che scendono». — test: `test_passo8.py::test_status_changes_totals_maxima_and_derived_and_explains_it`
- **Potenza di un miracolo**, con `imposta`, `somma` e `aumenta` (D27, D67). Le righe agiscono dopo il fattore del grado: un «+50 potenza» vale +50 a ogni grado (D142). Vedi miracoli. — test: `test_passo8.py::test_miracle_power_goes_through_the_single_function`, `test_d61_d73.py::test_miracle_power_formula_with_the_grade`
- **Usi per ricarica** di un'abilità: base 1, e li modifica solo una riga dichiarata, su un'abilità passiva o su uno status (D86, D98). In scontro le righe di uno status addosso valgono anche per lo scudo e il salvavita di una passiva (D86). Come si contano: vedi abilità. — test: `test_d69_d86.py::test_d86_a_status_that_adds_a_use_to_a_passive_life_saver_saves_twice_in_a_fight`, `test_d69_d86.py::test_d86_a_status_that_adds_a_use_to_a_passive_shield_gives_it_back_whole_once_more`, `test_d84_d86.py::test_the_number_of_uses_per_cooldown_is_one_without_a_modifier_and_follows_d17`, `test_d84_d86.py::test_d86_the_passive_can_come_from_a_talent_and_a_status_follows_d17`, `test_d96_d98.py::test_d98_two_mastered_instances_give_one_use_and_a_specialization_can_declare_two`
- **Contributo di una statistica**: vedi la sezione sotto (D113).
- **Tetto** di critico e blocco: vedi la sezione sotto (D69, D116).
- **Il parametro dell'armatura** di Difesa e Difesa magica (`armatura`: difesa dell'armatura, difesa magica dell'armatura) e di Blocco (`scudo`: blocco dello scudo), 0 se nessuna fonte lo dà: le passive di un'armatura o di uno scudo fanno `somma` sul parametro, e la formula lo fa crescere con VIT/100, INT/100 o STR/40 (D171). Vedi [oggetti](oggetti.md), «Armatura e scudo». — test: `test_oggetti_d.py::test_armour_defence_is_a_formula_parameter_that_scales_with_the_stat`

### Costo dell'azione

- Il bersaglio «costo dell'azione» modifica quanto costa un'azione, con le tre operazioni (D110, D112). — test: `test_d112_b.py::test_dardo_arcano_costs_10_mp_less_and_a_cost_of_5_does_not_go_below_zero`, `test_d112_a.py::test_a_cost_row_and_a_status_intensity_row_are_saved_and_read_back_with_names`
- Su quali azioni vale lo dice la condizione d'uso dell'abilità che porta la riga: con «usando Dardo Arcano» vale per Dardo Arcano e i suoi discendenti; senza condizione d'uso vale per ogni azione (D110, D112). — test: `test_d112_b.py::test_dardo_arcano_costs_10_mp_less_and_a_cost_of_5_does_not_go_below_zero`, `test_d112_b.py::test_a_cost_row_without_a_resource_and_a_maintenance_cost`
- Un costo non scende mai sotto zero: un costo di 5 con «−10» vale 0, non un guadagno (D110). — test: `test_d112_b.py::test_dardo_arcano_costs_10_mp_less_and_a_cost_of_5_does_not_go_below_zero`

### Intensità di uno status applicato

- Il bersaglio «intensità di uno status applicato» modifica l'intensità dello status che un'azione applica, mentre nasce («il Veleno che applichi vale il 20% in più»), per id dello status (D108, D112). — test: `test_d112_b.py::test_dardo_velenoso_poisons_20_percent_harder_and_only_through_that_ability`, `test_d112_a.py::test_a_cost_row_and_a_status_intensity_row_are_saved_and_read_back_with_names`
- L'intensità si fissa alla nascita e resta sull'istanza, anche se chi l'ha applicato perde poi l'abilità (D114). Vedi status. — test: `test_d113_d.py::test_d114_a_strengthened_status_stays_as_it_was_born`

- La forza di uno status può venire da una **voce del guadagno** di chi possiede l'abilità: «1 ogni N», parti intere, con un minimo e un tetto facoltativi. Con forza 0 lo status non arriva. Per aggiornarlo l'abilità lo toglie e lo riapplica, senza copie (D611, D634). — test: `test_mercante.py::test_la_classe_mercante_si_scrive_con_i_soli_pezzi`, `test_mercante.py::test_con_forza_zero_lo_status_non_c_e`
- **Commercio non legge mai il guadagno**: una riga che cambia il Commercio e dipende da una voce del guadagno, anche per vie indirette, non vale; l'editor avvisa e la spiegazione del numero dice il motivo. Il resto dello status vale (D611, D635). — test: `test_mercante.py::test_uno_status_dal_guadagno_non_cambia_il_commercio`, `test_mercante.py::test_il_giro_piu_lungo_e_impedito_lo_stesso`, `test_mercante.py::test_le_altre_vie_indirette`, `test_mercante.py::test_senza_il_guadagno_il_commercio_cambia_come_sempre`

## Il contributo di una statistica

- Gli effetti su una statistica agiscono sul suo **contributo** in ogni formula che la legge, non su una formula in particolare: la riga punta alla statistica e vale per qualunque statistica e qualunque derivata (D113). — test: `test_d113_b.py::test_a_factor_on_vit_doubles_its_contribution_in_every_formula`
- In ogni formula il contributo è il valore della statistica diviso per il divisore di quella formula: 100 nel Bonus Fortuna, 20 nell'Evasione (D113). — test: `test_d113_b.py::test_evasion_has_two_terms_and_a_contribution_on_luck_changes_only_its_own`
- Il contributo ha due parametri: **fattore** (di base 1) e **divisore** (di base quello della formula). Contributo = valore × fattore / divisore (D113, D134). — test: `test_d113_b.py::test_evasion_has_two_terms_and_a_contribution_on_luck_changes_only_its_own`, `frontend/tests/modificatori.test.ts` («D113 §5: il contributo di una statistica è un bersaglio…»)
- Nell'Evasione Destrezza e Fortuna sono due termini separati, e uno si modifica senza toccare l'altro; senza la Fortuna l'Evasione legge solo la Destrezza (D9, D113). — test: `test_d113_b.py::test_evasion_has_two_terms_and_a_contribution_on_luck_changes_only_its_own`, `test_d113_b.py::test_without_luck_the_evasion_reads_only_dex`
- Nessun tetto e nessun minimo: i risultati negativi fuori scala sono voluti. Il sistema applica i numeri, non uccide il personaggio e non genera eventi; le conseguenze narrative restano al Master (D113). — test: `test_d113_b.py::test_evasion_has_two_terms_and_a_contribution_on_luck_changes_only_its_own`, `test_regole_modificatori.py::test_a_negative_contribution_goes_below_zero_and_kills_nobody`

### Re dei Giochi, All In, Sfortuna

- Abilità passiva «Re dei Giochi»: il contributo della Fortuna vale il doppio, ovunque (fattore 2, effetto permanente) (D113). — test: `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`
- Status «All In»: il contributo della Fortuna è integrale, il valore pieno senza divisore (fattore 1 e divisore 1, effetto in corso: prevale sul fattore 2) (D113). — test: `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`
- Status «Sfortuna»: il contributo è il valore pieno con il segno invertito (fattore −1, divisore 1) (D113). Come arriva alla scadenza di «All In»: vedi status. — test: `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`
- Con Fortuna 1500 più 10 dal titolo (D113):

  | Stato | Bonus Fortuna | Fortuna nell'Evasione |
  |---|---|---|
  | Senza titolo (1500) | 15 | 75 |
  | Con il titolo | 30,2 | 151 |
  | «All In» | 1510 | 1510 |
  | «Sfortuna» | −1510 | −1510 |
  | Dopo 24 ore | 30,2 | 151 |

  — test: `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`

## Il tetto di critico e blocco

- Anche gli «Attacchi per turno» hanno un tetto (D680): è la regola `scontro_attacchi_massimi`, 3 nel seme, e un'abilità lo può alzare come gli altri. — test: `test_d679.py`
- Critico e blocco hanno un tetto del 75%, applicato come ultimo passo del calcolo, dopo ogni modificatore: ciò che eccede si perde (D69). — test: `test_d80_d82.py::test_d69_crit_90_is_cut_to_75_and_a_cap_modifier_lifts_it`, `test_rules.py::test_cap_applies_to_bonus`
- Il tetto vale anche in scontro, sopra ciò che gli status aggiungono (D69). — test: `test_d80_d82.py::test_the_cap_is_the_last_step_in_a_fight_too`
- Ogni combattente ha il tetto per la stessa via: un PG dalla sua scheda, un PNG o una creatura dal valore dichiarato della derivata, cambiato dalle righe sul parametro che gli status addosso gli danno. Il critico di una creatura non supera il 75% (D69). — test: `test_d69_d86.py::test_d69_a_creature_gets_the_cap_by_the_same_path_as_a_character`, `test_d69_d86.py::test_d69_a_cap_row_of_a_status_on_a_creature_lifts_its_cap`, `test_d80_d82.py::test_the_cap_is_the_last_step_in_a_fight_too`, `test_d113_d.py::test_d117_the_crit_roll_gets_the_luck_bonus_and_stops_at_the_cap`
- Il tetto è un parametro delle due derivate (`tetto`, predefinito 75). Solo critico e blocco ne hanno uno; le altre derivate restano senza tetto, come il Bonus Fortuna (D69). — test: `test_d80_d82.py::test_the_cap_is_a_declared_parameter_of_three_derived_values_only`
- Lo modifica solo una riga che punta a quel parametro; può alzarlo o toglierlo. Al parametro valgono le regole dei modificatori (D69, D116). — test: `test_d80_d82.py::test_cap_modifiers_follow_d17_whoever_grants_them`
- Il tetto non guarda la fonte: una riga sul tetto vale allo stesso modo chiunque porti o conceda l'abilità (talento, titolo, classe, status, specializzazione…). Riservarlo ai talenti è un'indicazione di design del Master, non una regola (D116). — test: `test_d113_b.py::test_a_cap_raised_by_a_title_a_status_or_a_specialization_counts`
- Salvando un'abilità o uno status che modifica il tetto, l'editor avvisa «questa abilità supera un limite del gioco»; non blocca (D116). — test: `frontend/tests/modificatori.test.ts` («D116: il tetto di critico e blocco lo cambia chiunque…»)
- La spiegazione dice quando il tetto ha tagliato il valore e, se il tetto è modificato, chi l'ha modificato (D69). — test: `test_d80_d82.py::test_d69_crit_90_is_cut_to_75_and_a_cap_modifier_lifts_it`

## Il Bonus Fortuna

- Il Bonus Fortuna è il contributo della Fortuna con divisore 100 (D9, D113). — test: `test_d113_d.py::test_d117_a_character_brings_the_luck_bonus_of_the_sheet_into_combat`
- In scontro il Bonus Fortuna si somma al tiro per colpire e al tiro del critico di chi agisce (D117). — test: `test_d113_d.py::test_d117_the_luck_bonus_joins_the_actors_hit_roll`, `test_d113_d.py::test_d117_the_crit_roll_gets_the_luck_bonus_and_stops_at_the_cap`
- Sul critico resta l'ultimo passo del tetto; sul tiro per colpire non c'è tetto (D69, D117). — test: `test_d113_d.py::test_d117_the_crit_roll_gets_the_luck_bonus_and_stops_at_the_cap`, `test_d113_d.py::test_d117_with_the_title_all_in_and_sfortuna_in_the_rolls`
- Vale con il segno: durante la «Sfortuna» il bonus è negativo (D117). — test: `test_d113_d.py::test_d117_with_the_title_all_in_and_sfortuna_in_the_rolls`
- Chi non ha la Fortuna ha Bonus Fortuna 0 (D9, D117). — test: `test_d113_d.py::test_d117_a_creature_without_luck_does_not_change`

## Massimi che scendono

- Quando un massimo scende sotto il valore attuale, il valore scende al nuovo massimo. Vale per ogni causa: status, oggetti, qualsiasi modificatore (D70). — test: `test_passo8.py::test_a_value_is_never_read_above_a_lowered_maximum`, `test_passo8.py::test_death_malus_lowers_every_stat_and_stacks`
- Quando il massimo risale, il valore resta: i punti persi tornano solo con cure e rigenerazione. Il programma non tiene memoria dei punti persi (D70). — test: `test_passo8.py::test_a_value_is_never_read_above_a_lowered_maximum`
- Se uno status deve restituire qualcosa quando finisce, lo scrive la sua meccanica (D70). Vedi status.

## Tipi di danno, resistenze e vulnerabilità

- Ogni danno ha un tipo, e uno solo: un riferimento per id a una sfera, un dominio, uno status, oppure un tipo di sistema (fisico, magico, puro). Puro e magico sono scelte esplicite, mai il valore di un dato che manca (D41, D127). Vedi abilità e status. — test: `test_d127_d130.py::test_a_damage_effect_needs_its_type_and_magic_is_no_longer_the_default`
- Resistenze e vulnerabilità puntano al tipo di danno con lo stesso riferimento del danno. Vale la derivazione: resistere al Veleno copre il «Veleno forte», non il contrario; resistere alla Luce copre il Sole, dominio derivato da Luce (D41, D121, D152). — test: `test_passo6c1.py::test_resistances_point_to_the_same_reference_and_follow_derivation`, `test_d120_d122.py::test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage`, `test_d152.py::test_sun_damage_is_light_damage_and_a_shadow_resistance_does_not_cover_it`
- Una resistenza o una vulnerabilità è un comportamento di un'abilità o di uno status con il suo dato, una lista di tipi; non è una riga di modificatore. Senza dato non agisce (D121). Vedi abilità. — test: `test_passo8.py::test_pure_combat_effects_stay_in_the_engine`, `test_d120_d122.py::test_a_passive_resistance_reads_its_datum_and_without_it_does_nothing`
- Per la resistenza esiste in più «ogni tipo di danno», che copre anche i tipi creati dopo; si sceglie apposta e non è mai il predefinito (D121). — test: `test_d120_d122.py::test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage`
- Se una resistenza copre un tipo di danno lo decide un'unica funzione (D121). — test: `test_d120_d122.py::test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage`
- Le resistenze si applicano secondo il tipo dichiarato, anche al danno a turno (D127). — test: `test_d127_d130.py::test_a_burning_aura_is_reduced_by_fire_resistance_and_a_pure_one_is_not`
- Danno riflesso, quota del legame ed esecuzione: vedi status (D128, D129, D130).
- Il danno puro ignora ogni riduzione: nessuna resistenza lo riduce, nemmeno «ogni tipo di danno» né quelle fisse della scheda; ignora scudi, blocco e difesa. Ciò che lo aumenta vale: vulnerabilità e Marchio. La regola sta nell'unica funzione della copertura (D121, D191). — test: `test_d120_d122.py::test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage`, `test_engine.py::test_pure_ignores_shield_and_resistance`

## Non deciso

Nessuna voce.

## Da fare nel programma

- Niente, per ora.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.
