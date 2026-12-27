# Crafting

Le regole del lavoro d'artigiano così come valgono oggi (revisione 0173). Fra parentesi la decisione da cui vengono; le formule sono in [ALGORITMI](../ALGORITMI.md), le scelte tecniche sono 5969–5989, 6000–6004, 6010–6012, 6021–6022, 6026–6029, 6033–6038, 6049–6052 e 6061–6063.
I test sono in `backend/tests/test_lavoro.py`, `test_ricette.py`, `test_richieste_lavoro.py`, `test_maestria.py`, `test_bottega_e_materiali.py`, `test_ambizione.py`, `test_d724_materiali.py` e `test_contenuti_di_partenza.py`.

Fuori da questo file: che cos'è un'opera, le qualità, i requisiti per equipaggiare → [oggetti](oggetti.md); il quadro intero, con ciò che manca → [flusso del crafting](../FLUSSO_CRAFTING.md).

## Pezzi e progetti

- Una regola sola vale per ogni mestiere: cambia soltanto l'abilità con cui si fa (D643). — test: `test_lavoro.py::test_a_pass_rolls_against_the_ambition_and_takes_time_and_effort`
- Un **pezzo** è una promessa: con quale abilità e statistica si fa, che cosa consuma, che cosa cambia nell'oggetto. Può cambiare danno, durabilità, una statistica, un'abilità, un requisito o una sua parte, quanto fa l'oggetto quando lo si usa (D645, D684, D694, D700). — test: `test_lavoro.py::test_what_a_piece_cannot_be_is_refused`
- Un **progetto** mette insieme dei pezzi su un oggetto (D645). — test: `test_lavoro.py::test_a_piece_and_a_project_are_written_once_and_then_stay`
- Dal primo lavoro un pezzo e un progetto non cambiano più, nome e descrizione a parte: per cambiarli se ne fa uno che deriva da quello (D263, D671). — test: `test_lavoro.py::test_a_piece_and_a_project_are_written_once_and_then_stay`
- Due abilità possono essere **gemelle**, **compatibili** o **diverse**: chi è bravo in una parte avvantaggiato nell'altra, ma solo sulla parte fissa del tiro. Una coppia non scritta non aiuta (D643, D664). — test: `test_lavoro.py::test_a_close_craft_helps_only_the_fixed_part`

## Proporre un progetto

- Il giocatore **propone un progetto** per il suo personaggio: da che cosa parte, che cosa promette, per chi. Il Master accetta, accetta con modifiche o rifiuta (D13, D645). — test: `test_richieste_lavoro.py::test_an_accepted_project_is_born_and_its_author_works_on_it`
- Accettato, il progetto e i suoi pezzi nuovi nascono e il personaggio ne ha il **preset**: ci lavora quante volte vuole senza chiedere di nuovo (D645). Rifiutato, non resta niente. — test: `test_richieste_lavoro.py::test_a_rejected_project_leaves_nothing`
- Il giocatore indica ciò che il personaggio conosce o ha con sé, nomina ciò che è nuovo (D692) e lascia al Master ciò che non sa. Abilità e statistica di una promessa le propone lui e le conferma il Master (D664). — test: `test_richieste_lavoro.py::test_the_player_points_only_at_what_the_character_knows`, `test_richieste_lavoro.py::test_what_the_player_leaves_open_the_master_fills`
- Difficoltà, difetto e grado richiesto li scrive solo il Master (D645, D663). — test: `test_richieste_lavoro.py::test_the_player_points_only_at_what_the_character_knows`
- **Non c'è un elenco di mestieri**: chi propone può nominarne uno nuovo, e nasce quando il Master accetta. Vale anche per un materiale, un oggetto di base,
  un'abilità che il pezzo dà (D692). — test: `test_richieste_lavoro.py::test_a_new_craft_is_born_with_the_project_that_uses_it`, `test_richieste_lavoro.py::test_new_entries_leave_nothing_when_refused_or_failed`
- Se una voce con quel nome c'è già vale quella; al Master si mostrano anche i nomi vicini, al giocatore niente (D692). — test: `test_richieste_lavoro.py::test_a_craft_that_exists_is_used_and_not_doubled`, `test_richieste_lavoro.py::test_a_name_close_to_another_is_shown_to_the_master`
- Mestieri, pezzi e progetti che un gioco nuovo ha già sono **solo esempi**: si cambiano, si archiviano, se ne fanno altri (D692). — test: `test_contenuti_di_partenza.py::test_every_example_can_be_made_and_has_a_cost`
- Un gioco che c'è già li riceve da Catalogo → Import/Export, solo quelli che mancano: ciò che c'è non si tocca (scelte 6036–6038). — test: `test_esempi_lavoro.py::test_what_is_there_is_not_touched`
- Un pezzo che si sa già si rimette nel progetto nuovo com'è (D670). — test: `test_richieste_lavoro.py::test_a_known_piece_is_reused_and_a_taken_name_waits_for_the_master`

## L'ambizione

- L'**ambizione** è una stima, non una scelta: a che rarità arriverebbero le promesse con chi lavora, a qualità di base, e quante volte ci si riesce. Il programma la mostra per ogni progetto che si conosce (D708). — test: `test_ambizione.py::test_whoever_works_changes_the_estimate_of_the_same_project`
- **La difficoltà la segue da sola**: ogni promessa in più alza la stima e il rischio di tutta l'opera. Nessun tetto alla forza delle promesse (D708). — test: `test_ambizione.py::test_every_promise_added_raises_the_estimate_and_the_risk`
- Si legge anche **mentre si compone una proposta**; una promessa di cui non si sa ancora come si fa non è contata (D708). — test: `test_ambizione.py::test_a_draft_can_be_estimated_before_sending_it`
- Prima del primo pezzo chi lavora può dare **meno forza a una promessa**: più facile, meno faticoso, meno frutto (D708). — test: `test_ambizione.py::test_holding_back_makes_it_easier_and_weaker`, `test_ambizione.py::test_an_easy_piece_does_not_hide_a_strong_one`
- Una promessa con i numeri già scritti non si può frenare (D708-T). — test: `test_ambizione.py::test_what_cannot_be_held_back`
- I materiali che chi lavora conosce compaiono con ciò che portano; di tutti gli altri si dice solo che non si sa, che portino qualcosa o no (D705, D708). — test: `test_ambizione.py::test_an_unknown_material_is_only_a_question_mark`

## Al banco

- Si lavora un pezzo alla volta, a **passaggi**. Ogni passaggio è un tiro contro la difficoltà: dà punti, o ne toglie (D646). — test: `test_lavoro.py::test_a_pass_rolls_against_the_ambition_and_takes_time_and_effort`
- Più l'oggetto finito chiede poco a chi lo userà, rispetto alla forza delle promesse, più il lavoro è difficile (D658, D708). — test: `test_lavoro.py::test_a_requirement_raises_the_level_of_who_will_use_it`
- Un pezzo può **togliere una parte di un requisito**, «un quinto in meno»: la difficoltà guarda a ciò che resta. Non pesa; ciò che l'oggetto non chiede non si abbassa (D658, D700). — test: `test_lavoro.py::test_a_piece_takes_a_part_off_a_requirement`, `test_lavoro.py::test_a_requirement_that_is_not_there_does_not_drop_and_never_reaches_zero`
- Chi lavora fa un passaggio, oppure una serie fino ai punti che dice. Sotto zero ci si ferma **sempre**: c'è l'avviso che può restare un difetto, senza dire quale, e chi lavora sceglie se insistere (D646, D663). — test: `test_lavoro.py::test_a_run_stops_at_its_stop_and_always_below_zero`
- Sotto la qualità più bassa (da −3 punti), o con un passaggio disastroso, il pezzo **si rompe** con i suoi materiali; gli altri pezzi restano. Il tentativo dopo è un po' più facile (D669, D670, D687). — test: `test_lavoro.py::test_a_lost_piece_costs_its_materials_and_teaches_a_little`
- Un passaggio costa **tempo e fatica**, solo a chi lo fa, secondo la forza di ciò che mette (D697, D708). Oltre ciò che si regge in un giorno ci si ferma, si dorme e si riprende, o si insiste con un malus (D646, D668). — test: `test_lavoro.py::test_tired_you_stop_push_on_or_sleep`
- Il malus di stanchezza e la possibilità di un difetto li cambiano un talento o una statistica (D412, D647, D668). — test: `test_lavoro.py::test_a_talent_softens_tiredness_and_flaws`
- Un pezzo lo può fare un altro artigiano, con la sua bravura e la sua fatica (D656, D669). — test: `test_lavoro.py::test_another_craftsman_makes_a_piece_with_his_own_hands`
- I materiali della base escono quando il lavoro si apre, quelli di un pezzo quando lo si comincia. Prima del primo passaggio si può annullare, e tornano (D656). Un'opera vale come la sua base solo se chi lavora la sceglie (D683). — test: `test_lavoro.py::test_cancelling_before_the_first_pass_gives_everything_back`
- Il giocatore lavora solo con i suoi personaggi, e non vede la proposta né i tiri del difetto (D663). — test: `test_lavoro.py::test_the_player_works_only_on_their_own`

## Tempo, fatica e maestria

- **Ogni promessa ha il suo grado**, personaggio per personaggio: è una skill come le altre, si riceve al I riuscendo nel pezzo e la alza il Master (D66, D696). — test: `test_maestria.py::test_every_promise_has_its_own_grade`
- **Il grado divide tempo e fatica**: al X un decimo. Non rende il lavoro più facile (D659, D696). — test: `test_maestria.py::test_grade_x_takes_a_tenth_of_the_time`
- **Il grado rende anche la promessa più forte**: +5% per ogni grado sopra il I, senza alzare difficoltà e fatica (D712). — test: `test_maestria.py::test_a_master_of_the_promise_gets_more_out_of_it`
- Li scontano anche abilità, talenti, status ed equipaggiamento, con **Velocità nel lavoro** e **Tenuta nel lavoro**; la statistica del pezzo dà velocità (D696). — test: `test_maestria.py::test_tools_save_time_and_tiredness_apart`
- Chi è più veloce che resistente finisce prima la giornata, e il mattino arriva lo stesso (D696). — test: `test_maestria.py::test_a_fast_worker_still_waits_for_the_morning`

## Attrezzi, tecniche e bottega

- Un attrezzo, una tecnica o uno status aiuta **mentre si usa l'abilità che nomina**: un martello da forgia non aiuta a cucire (D704). — test: `test_bottega_e_materiali.py::test_a_tool_helps_only_the_craft_it_is_for`, `test_bottega_e_materiali.py::test_the_flaw_too_is_read_while_using_the_craft`
- Una tecnica può abbassare il **Sovrappiù nel lavoro**, cioè quanto pesa fare un oggetto sopra la portata di chi lo userà. La base la affronta solo la maestria (D659, D704). — test: `test_bottega_e_materiali.py::test_a_technique_lowers_only_what_is_beyond_the_wearer`
- Chi comincia **dice dove lavora**, se vuole: finché è lì gli vale ciò che quel luogo, o il suo tipo, dà a chi ci si trova. Non lo riceve (D704). — test: `test_bottega_e_materiali.py::test_the_workshop_counts_while_you_work_there_and_gives_nothing`, `test_bottega_e_materiali.py::test_the_kind_of_place_counts_too_and_who_lives_there_does_not`
- Il giocatore sceglie fra i luoghi che il suo personaggio conosce; solo il Master cambia il luogo a lavoro cominciato (D704). — test: `test_bottega_e_materiali.py::test_the_player_picks_only_a_place_they_know`
- La bottega vale anche per il bottone della ricetta (D704). — test: `test_bottega_e_materiali.py::test_a_recipe_is_faster_in_a_workshop`

## Che cosa portano i materiali

- Un materiale può **portare** danno, durabilità, requisiti, valore e statistiche, in più o in meno: lo scrive il Master nella scheda dell'oggetto (D705). — test: `test_bottega_e_materiali.py::test_what_a_material_can_bring_is_checked`
- **Se il pezzo riesce si sommano**, una volta per ogni unità usata, dopo i numeri dei pezzi e fuori dalla rarità (D677, D705). — test: `test_bottega_e_materiali.py::test_the_rows_add_up_once_per_unit`, `test_bottega_e_materiali.py::test_a_recipe_carries_the_rows_even_with_plain_pieces`
- Un oggetto senza danno o senza durabilità non li riceve da un materiale (D6, D705). — test: `test_bottega_e_materiali.py::test_what_is_not_there_does_not_appear`
- Se dal lavoro escono più copie, il materiale si divide fra loro (D705-T). — test: `test_bottega_e_materiali.py::test_many_copies_share_the_material`
- **Il programma le applica sempre; il giocatore le legge solo dopo esserci riuscito.** Prima, nemmeno la difficoltà le lascia capire (D705). — test: `test_bottega_e_materiali.py::test_the_system_uses_the_rows_and_the_player_reads_them_only_after_succeeding`, `test_bottega_e_materiali.py::test_who_fails_learns_nothing`
- Il Master può dire a un personaggio che cosa porta un materiale, e toglierglielo (D705). — test: `test_bottega_e_materiali.py::test_the_master_can_tell_and_take_back`
- Una riga può valere **solo se** nello stesso pezzo c'è un altro materiale, o da un certo grado di chi lo fa. Conta una volta per pezzo (D724). — test: `test_d724_materiali.py::test_con_un_altro_materiale_conta_una_volta_per_pezzo`, `::test_dal_grado_di_chi_fa_il_pezzo`, `::test_il_solo_se_si_controlla`
- Con la ricetta vale il grado che la ricetta chiede, così ogni copia è uguale (D724-T). — test: `test_d724_materiali.py::test_dalla_ricetta_conta_il_grado_che_la_ricetta_chiede`
- **Una riga con un «solo se» si legge solo dopo che è scattata**, e niente dice che c'era altro da scoprire (D724). — test: `test_d724_materiali.py::test_si_legge_solo_cio_che_e_scattato_e_nessuno_dice_che_c_era_altro`
- Un materiale può **passare un effetto** a chi usa l'oggetto; su un'arma, a chi viene colpito (D724). — test: `test_d724_materiali.py::test_chi_mangia_la_zuppa_si_avvelena_e_prima_nessuno_glielo_dice`, `::test_su_un_arma_agisce_su_chi_viene_colpito_e_non_su_chi_la_impugna`, `::test_un_effetto_deve_poter_fare_qualcosa`
- L'effetto lo vede solo il Master, che può toglierlo dall'opera. Il giocatore non ne è avvisato e non lo scopre lavorando: glielo dice il Master, o chi lo sa (D674, D724). — test: `test_d724_materiali.py::test_il_master_lo_toglie_dall_opera`, `::test_il_master_puo_dire_anche_cio_che_non_si_scopre`
- Lo stesso effetto da due materiali resta uno, al grado più alto (D724-T). — test: `test_d724_materiali.py::test_lo_stesso_effetto_due_volte_resta_al_grado_piu_alto_e_si_porta_dietro`
- **Ciò che si sa di un materiale si vende o si regala con un'offerta**: chi accetta legge ciò che legge chi offre, che lo sa ancora (D724). — test: `test_d724_materiali.py::test_chi_compra_legge_cio_che_legge_chi_vende`

## Che cosa ne esce

- Il programma propone com'è riuscita ogni promessa e il **Master conferma**, cambiando ciò che vuole: solo allora l'opera nasce (D13, D664). — test: `test_lavoro.py::test_the_master_confirms_and_the_work_is_born_with_its_cost`
- Più è bravo chi lo fa, più un cibo o una pozione **fa quando lo si usa** (D694). Che cosa fa lo dice l'oggetto di base: se non si usa ancora, il Master lo scrive prima di confermare. — test: `test_lavoro.py::test_a_better_cook_makes_a_stew_that_does_more`, `test_lavoro.py::test_a_written_use_number_weighs_what_it_is_worth_and_never_lowers_the_base`
- Il menu dice al Master quanti lavori finiti lo aspettano (scelta 6005). — test: `test_lavoro.py::test_the_menu_tells_the_master_how_many_jobs_wait_for_him`
- Il Master può cambiare quanto pesa ogni promessa, o segnarla non riuscita; la rarità viene da ciò che resta (D664, D708). — test: `test_lavoro.py::test_the_master_can_change_how_much_a_promise_weighs`
- **Due promesse sullo stesso numero sommano la forza**, e danno, durabilità o quanto fa a usarlo si calcolano da lì: due da 81 danni ne danno 109 (D701). — test: `test_lavoro.py::test_two_pieces_on_the_same_number_add_their_strength`, `test_lavoro.py::test_strengths_add_for_durability_and_use_too`
- **Un'abilità pesa sempre uguale**: quanto la rarità a cui vale, che dice il Master. Se non l'ha detto pesa quanto chi la mette (D697). — test: `test_maestria.py::test_an_ability_weighs_the_same_whoever_makes_it`
- In un pezzo che dà un numero e un'abilità, l'abilità non alza il numero (D697). — test: `test_maestria.py::test_the_weight_of_an_ability_does_not_raise_the_damage`
- **Una passiva può dare un'abilità agli oggetti che crea chi la possiede**: a tutti, o solo a quelli in cui usa un certo mestiere o una certa maestria. Non rende il lavoro più difficile (D648, D698). — test: `test_maestria.py::test_a_gift_without_a_condition_is_on_everything`
- **La firma**: al X di una maestria il giocatore propone un'abilità, il Master la approva, e da lì la hanno gli oggetti in cui mette quella promessa. Quelli già fatti no (D448, D698). — test: `test_maestria.py::test_at_x_only_my_objects_have_it`
- Un pezzo sceso sotto zero può lasciare un **difetto**: si tira a fine lavoro e lo sceglie il Master da un elenco (D647). — test: `test_lavoro.py::test_going_below_zero_can_leave_a_flaw_the_master_picks`
- Un difetto toglie un gradino di qualità alla sua promessa e uno di rarità all'oggetto (D687). — test: `test_lavoro.py::test_a_flaw_takes_a_step_of_rarity`
- Chi si ferma sotto zero ha un pezzo Scadente: se prende il difetto si rompe, se non lo prende resta (D687). Un pezzo mai lavorato non dà niente. — test: `test_lavoro.py::test_below_the_lowest_step_the_piece_breaks`
- **Il costo di un'opera** è quello dei materiali usciti, anche persi, più il lavoro pagato ad altri (D656). — test: `test_lavoro.py::test_the_master_confirms_and_the_work_is_born_with_its_cost`
- **Chi ha aperto il lavoro paga chi lo ha aiutato**, o qualcuno fuori dal gioco: le monete passano subito ed entrano nel costo (D720). — test: `test_d720_paga.py::test_the_coins_really_move_and_enter_the_cost`, `test_d720_paga.py::test_someone_outside_the_game_is_paid_too_and_the_coins_are_not_materials`
- Si paga finché il Master non ha confermato, solo chi ha messo mano a un pezzo, e solo con le monete che si hanno. Se il lavoro va male la paga resta a chi l'ha avuta (D720). — test: `test_d720_paga.py::test_only_who_helped_is_paid_and_only_with_enough_coins`, `test_d720_paga.py::test_the_work_is_born_with_the_wage_in_its_cost_and_the_wage_stays_if_it_fails`
- Una paga si annulla come ogni scambio, finché il lavoro è aperto, e allora non conta più nel costo (D720-T). — test: `test_d720_paga.py::test_an_undone_payment_does_not_count`
- **Rielaborare** è un lavoro su una copia: le promesse che aveva restano, e pesano nella stima e nella difficoltà (D651, D708). — test: `test_lavoro.py::test_reworking_adds_to_one_copy_and_to_its_cost`
- Mentre si rielabora, un pezzo che si rompe porta via l'oggetto per sempre: per un passaggio disastroso, per i punti o per il difetto (D651, D687). — test: `test_lavoro.py::test_below_the_lowest_step_what_you_rework_breaks`

## Ricette e ciò che si sa fare

- Un personaggio conosce dei **progetti**, come preset o come ricetta, e dei **pezzi**. Il giocatore vede solo quelli; il Master glieli insegna o li toglie (D644, D666). — test: `test_ricette.py::test_knowledge_is_one_row_and_only_the_master_gives_it`
- Con la **ricetta** si preme un bottone: escono i materiali, passa il tempo che ci si metterebbe a mano, e l'oggetto nasce a qualità base, sempre (D644, D668). — test: `test_ricette.py::test_the_button_always_works_and_every_copy_is_the_same_object`
- La firma non passa con la ricetta: le copie sono uguali per tutti, tranne quelle di chi ha un dono, che lo hanno in più (D698). — test: `test_maestria.py::test_a_recipe_carries_the_gift_only_for_its_maker`
- Riesce sempre solo per chi è **del mestiere**, cioè ha l'abilità di ogni pezzo sopra il grado III. Gli altri con la ricetta lavorano a mano, e possono fallire (D663, D688). — test: `test_ricette.py::test_who_is_not_of_the_trade_works_by_hand`
- Una ricetta o un preset possono chiedere un **grado** e una **classe**: chi non li ha li possiede e non li usa ancora. Il Master può fare un'eccezione (D644, D666). — test: `test_ricette.py::test_grade_and_class_can_be_asked_and_a_preset_has_no_button`
- Col **preset** si lavora solo a mano (D666). — test: `test_ricette.py::test_grade_and_class_can_be_asked_and_a_preset_has_no_button`
- Chi riesce in un pezzo ne ha la ricetta, e lo rimette in **ogni** altra opera senza tirare, con i suoi materiali, il suo tempo e il suo peso (D670, D688). — test: `test_ricette.py::test_a_solved_piece_goes_anywhere_without_rolling`
- Chi ne ha solo ricevuto la ricetta lo mette senza tirare se è del mestiere (D688). — test: `test_ricette.py::test_a_taught_piece_is_ready_only_for_who_is_of_the_trade`
- Chi riesce in un pezzo con un'abilità che non ha **la impara** al grado I, quando il Master conferma. Se va male non impara niente (D688). — test: `test_ricette.py::test_an_ability_is_learned_only_by_succeeding`
- Col bottone ogni promessa ha tutta la forza che chi lavora sa dare (D708). — test: `test_ricette.py::test_the_button_gives_every_promise_its_whole_strength`

- **Farne una ricetta** è una richiesta: la fa chi ha già concluso quel progetto a mano. Il Master dice grado, classe e qualità; il programma propone il grado, mai sopra quello di chi la inventa (D644). — test: `test_richieste_lavoro.py::test_a_creation_becomes_a_recipe_when_the_master_agrees`, `test_richieste_lavoro.py::test_the_starting_grade_never_shuts_out_who_made_it`
- Una ricetta **si vende e si insegna con un'offerta**, a un PG o a un PNG, senza il Master: chi la dà la sa ancora, chi la riceve la può insegnare a sua volta (D691). — test: `test_richieste_lavoro.py::test_a_recipe_is_sold_with_an_offer_and_can_be_passed_on`, `test_richieste_lavoro.py::test_who_no_longer_knows_a_recipe_cannot_deliver_it`

## Riparare

- **Riparare è un progetto con pezzi che tolgono uno status** dall'oggetto («Usura», «Rotta») e nient'altro. L'oggetto resta quello: nessuna opera nuova, nessuna firma, nessun materiale che gli porta qualcosa (D716). — test: `test_d716_usura.py::test_con_la_ricetta_l_usura_se_ne_va_e_l_oggetto_resta_quello`, `::test_un_pezzo_che_toglie_non_serve_a_creare`
- Un progetto che rielabora può valere per una **categoria** sola di oggetti (D716). — test: `test_d716_usura.py::test_con_la_ricetta_l_usura_se_ne_va_e_l_oggetto_resta_quello`
- Chi ha la ricetta ripara senza tirare. **Un oggetto già rotto si aggiusta a mano, tirando**, anche per chi sa farlo; se va male rischia come ogni rielaborazione (D644, D716). — test: `test_d716_usura.py::test_un_oggetto_rotto_si_aggiusta_a_mano_e_si_rischia`, `::test_il_bottone_non_aggiusta_un_oggetto_rotto`

## Raccogliere

- **Raccogliere è un progetto in cui non entra niente**: nessun materiale, e pezzi che non promettono niente. Esce l'oggetto del catalogo com'è, senza qualità né difetti (D660, D716). — test: `test_d716_raccolta.py::test_a_mano_quanto_si_trova_lo_dicono_i_punti`, `::test_l_esempio_si_cava_e_diventa_una_barra`
- **Quanto se ne trova lo dicono i punti** (A23): sopra zero sempre qualcosa, sotto zero niente. Col bottone si trova quanto dà la qualità di base (D716). — test: `test_d716_raccolta.py::test_a_mano_quanto_si_trova_lo_dicono_i_punti`
- **Si raccoglie solo dove c'è**: in un luogo che produce quell'oggetto o la sua categoria, o che non ha niente di scritto e sta in un regno che lo produce (D299, D716, D724). — test: `test_d716_raccolta.py::test_si_raccoglie_solo_dove_c_e`, `test_d724_materiali.py::test_le_righe_di_un_luogo_valgono_al_posto_di_quelle_del_regno`
- **Nei tempi morti è un passo di una routine**, con la ricetta e il luogo: si raccoglie finché si regge la giornata (D716). — test: `test_d716_raccolta.py::test_la_routine_raccoglie_finche_regge`, `::test_chi_gioca_mette_solo_cio_che_sa_e_conosce`

## Smontare

- **Smontare è un progetto con un pezzo che «smonta»**, per una categoria di oggetti, e non fa altro (D660, D718). — test: `test_d718_smontare.py::test_a_piece_that_dismantles_does_only_that`
- **L'oggetto si perde sempre e la base si impara sempre**, anche se il tiro va male. I punti dicono solo quanti materiali tornano: niente se va male, al massimo metà (A23). Con la ricetta non si tira (D718). — test: `test_d718_smontare.py::test_by_hand_the_roll_decides_the_materials_and_the_base_is_learned_anyway`, `::test_with_the_recipe_half_the_materials_come_back_and_the_object_is_gone`
- Se nessuno sa di che cosa è fatto un oggetto, non torna niente (D6). — test: `test_d718_smontare.py::test_the_base_is_one_rarity_below_without_the_merits`
- **La base è quella di una rarità sotto, senza abilità né statistiche** (D665, A25). Un oggetto Comune e semplice è già la sua base. — test: `test_d718_smontare.py::test_the_base_is_one_rarity_below_without_the_merits`, `::test_a_learned_base_starts_a_project_once_the_grade_is_there`
- Da una base si fa partire un progetto quando si ha il grado che chiede; prima la si possiede e basta (D666). — test: `test_d718_smontare.py::test_the_base_is_one_rarity_below_without_the_merits`, `::test_a_learned_base_starts_a_project_once_the_grade_is_there`
- Solo una **base nuova, o più pregevole** di quella che si sa, insegna tanto; altrimenti quanto un passaggio (D666, D718, A17). Di ciò che insegna, il 10% va al mestiere, come in ogni lavoro. — test: `test_d718_smontare.py::test_only_a_new_base_teaches_a_lot`

## Le versioni di una ricetta

- Chi ha una ricetta ne cerca una **versione**: sceglie una voce da migliorare e un'altra da peggiorare fra tempo, materiali, grado, requisiti e qualità (D671, A29). — test: `test_d718_smontare.py::test_what_can_move_and_why_not`, `::test_only_who_has_the_recipe_looks_for_a_version`
- **La si fa a mano, tirando ogni pezzo.** Se ognuno esce almeno alla qualità che la versione darà, la ricetta nuova è sua, senza chiedere al Master, e tiene anche quella di prima (D671, D718). — test: `test_d718_smontare.py::test_a_version_that_works_is_a_recipe_without_asking_the_master`, `::test_nobody_skips_the_roll_while_looking_for_a_version`
- Se va male perde i materiali, e la ricetta di prima resta (D718). — test: `test_d718_smontare.py::test_a_version_that_fails_costs_the_materials_and_leaves_the_recipe`
- Una voce si sposta **al massimo di due passi** dall'originale. Gli stessi passi danno la stessa versione a chiunque (D718). — test: `test_d718_smontare.py::test_same_steps_same_version_and_two_steps_at_most`

## Gli influssi

- **Un influsso è un dono che non arriva sempre**: ha una possibilità, un numero di usi di un'abilità, una statistica minima di chi lavora, o più d'una di queste cose (D650, D723). — test: `test_d723_influssi.py::test_the_roll_decides_and_the_master_sees_it`, `::test_the_statistic_of_who_works`, `::test_what_does_not_hold_together_is_refused`
- **Contano gli usi di chi lavora da quando apre il lavoro a quando lo finisce**, al banco e altrove (D723). — test: `test_d723_influssi.py::test_uses_count_from_opening_to_finishing`, `::test_the_strokes_at_the_bench_are_uses_too`
- Lo può portare anche **il luogo** in cui si lavora (D704, D723). — test: `test_d723_influssi.py::test_the_workplace_can_carry_one`
- **Si tira a mano, una volta per lavoro**; col bottone non ce ne sono, e rimandando il lavoro al banco si ritira (D723). — test: `test_d723_influssi.py::test_the_button_has_none`, `::test_back_to_the_bench_the_roll_is_forgotten`
- **Il Master ha l'ultima parola** quando conferma (D723). — test: `test_d723_influssi.py::test_the_master_has_the_last_word`
- **Il giocatore non ne sa niente**: i punti si sommano agli altri numeri, un'abilità si legge sull'oggetto senza la sua origine (D650, D723). — test: `test_d723_influssi.py::test_the_player_reads_nothing`, `::test_points_hide_among_the_other_numbers`

## Che cosa insegna un lavoro

- Si impara secondo la **fatica** che ci si mette: quasi tutto va alla promessa, un poco al mestiere (D712, A17). — test: `test_crescita_lavoro.py::test_a_promise_gives_most_to_itself_and_less_and_less`
- Il programma propone i punti e il Master li dà. Per ogni personaggio c'è **una sola richiesta aperta**, a cui si aggiungono i lavori finiti (D66, D712). — test: `test_crescita_lavoro.py::test_a_work_proposes_what_it_taught_and_the_master_gives_it`, `test_crescita_lavoro.py::test_works_gather_in_one_request_until_the_master_decides`
- Una promessa **si esaurisce**: più la si padroneggia meno insegna, e al X niente, nemmeno al mestiere. Una promessa diversa insegna di nuovo tutto (D666, D712). — test: `test_crescita_lavoro.py::test_a_promise_runs_dry_and_a_new_one_teaches_again`
- Conta la fatica **pagata a ogni passaggio**, con gli attrezzi e il grado di allora: posarli prima di finire non insegna di più (D713). — test: `test_crescita_lavoro.py::test_what_was_spent_counts_whatever_changes_later`
- Ciò che attende il Master conta come già imparato (D712-T). — test: `test_crescita_lavoro.py::test_waiting_for_the_master_does_not_teach_more`
- La prima volta che una promessa riesce a mano, il **mestiere** impara di più (D712). — test: `test_crescita_lavoro.py::test_works_gather_in_one_request_until_the_master_decides`
- Anche un pezzo che si rompe insegna; se quella promessa non è mai riuscita, impara solo il mestiere (D712, D712-T). — test: `test_crescita_lavoro.py::test_a_piece_that_breaks_teaches_the_trade_but_no_promise_never_mastered`
- Il **bottone** insegna quanto un passaggio solo (D644, D652). — test: `test_crescita_lavoro.py::test_the_button_teaches_like_a_single_pass`
- Un mestiere al X vuole **almeno un anno e mezzo** di gioco, lavorando ogni giorno (D712). — test: `test_crescita_lavoro.py::test_a_trade_takes_at_least_a_year_and_a_half_even_for_who_tires_least`

## Non deciso

- **Se tentare basta** per avere un grado in una promessa. Oggi bisogna riuscirci (D712-T).
- **Se si può insegnare un pezzo solo**, senza la ricetta intera. Oggi con un'offerta passa solo la ricetta di un progetto (D691-T).
- **Chi fissa i numeri di una ricetta scritta dal Master.** Oggi il primo che preme il bottone; poi ogni copia è uguale (D688-T).
- **Se la forza si somma anche a quella che l'oggetto ha già**, quando lo si rielabora, e fra due pezzi sulla stessa statistica. Oggi con l'oggetto di prima
  vale il più alto, e i punti alle statistiche si sommano come sono (D701-T).
- **Se il dono conta nella rarità dell'oggetto.** Oggi no (D698-T).
- **Se ciò che portano i materiali conta nella rarità finale.** Oggi no; nella difficoltà mai, perché svelerebbe quelli che non si conoscono (D705-T, D708).
- **Se il freno su una promessa si scrive nel progetto** invece che nel lavoro. Oggi nel lavoro (D708-T).
- **Se durante la prova di una versione si può dare meno forza a una promessa**, che la rende più facile. Oggi sì (D718-T).
- **Con la ricetta, se il «solo se» sul grado guarda chi preme il bottone.** Oggi guarda il grado che la ricetta chiede (D724-T).
- **Se il materiale si divide fra le copie** di uno stesso lavoro. Oggi sì (D705-T).

## Da fare nel programma

- Nessuna, per ciò che è deciso.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.
