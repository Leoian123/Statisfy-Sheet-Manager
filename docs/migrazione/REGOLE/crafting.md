# Crafting

Le regole del lavoro d'artigiano così come valgono oggi (revisione 0164). Fra parentesi la decisione da cui vengono; le formule sono in [ALGORITMI](../ALGORITMI.md), le scelte tecniche sono 5969–5989, 6000–6004, 6010–6012 e 6021–6022.
I test sono in `backend/tests/test_lavoro.py`, `test_ricette.py` e `test_richieste_lavoro.py`.

Fuori da questo file: che cos'è un'opera, le qualità, i requisiti per equipaggiare → [oggetti](oggetti.md); il quadro intero, con ciò che manca → [flusso del crafting](../FLUSSO_CRAFTING.md).

## Pezzi e progetti

- Una regola sola vale per ogni mestiere: cambia soltanto l'abilità con cui si fa (D643). — test: `test_lavoro.py::test_a_pass_rolls_against_the_ambition_and_takes_time_and_effort`
- Un **pezzo** è una promessa: con quale abilità e statistica si fa, che cosa consuma, che cosa cambia nell'oggetto. Può cambiare danno, durabilità, una statistica, un'abilità, un requisito, quanto fa l'oggetto quando lo si usa (D645, D684, D694). — test: `test_lavoro.py::test_what_a_piece_cannot_be_is_refused`
- Un **progetto** mette insieme dei pezzi su un oggetto e sceglie l'**ambizione**, cioè la rarità a cui punta: decide la difficoltà e quanto possono pesare insieme le promesse (D645, D667). — test: `test_lavoro.py::test_promises_share_the_room_and_someone_has_to_give`
- Dal primo lavoro un pezzo e un progetto non cambiano più, nome e descrizione a parte: per cambiarli se ne fa uno che deriva da quello (D263, D671). — test: `test_lavoro.py::test_a_piece_and_a_project_are_written_once_and_then_stay`
- Due abilità possono essere **gemelle**, **compatibili** o **diverse**: chi è bravo in una parte avvantaggiato nell'altra, ma solo sulla parte fissa del tiro. Una coppia non scritta non aiuta (D643, D664). — test: `test_lavoro.py::test_a_close_craft_helps_only_the_fixed_part`

## Proporre un progetto

- Il giocatore **propone un progetto** per il suo personaggio: da che cosa parte, che cosa promette, per chi, con quale ambizione. Il Master accetta, accetta con modifiche o rifiuta (D13, D645). — test: `test_richieste_lavoro.py::test_an_accepted_project_is_born_and_its_author_works_on_it`
- Accettato, il progetto e i suoi pezzi nuovi nascono e il personaggio ne ha il **preset**: ci lavora quante volte vuole senza chiedere di nuovo (D645). Rifiutato, non resta niente. — test: `test_richieste_lavoro.py::test_a_rejected_project_leaves_nothing`
- Il giocatore indica ciò che il personaggio conosce o ha con sé, nomina ciò che è nuovo (D692) e lascia al Master ciò che non sa. Abilità e statistica di una promessa le propone lui e le conferma il Master (D664). — test: `test_richieste_lavoro.py::test_the_player_points_only_at_what_the_character_knows`, `test_richieste_lavoro.py::test_what_the_player_leaves_open_the_master_fills`
- Difficoltà, difetto e grado richiesto li scrive solo il Master (D645, D663). — test: `test_richieste_lavoro.py::test_the_player_points_only_at_what_the_character_knows`
- **Non c'è un elenco di mestieri**: chi propone può nominarne uno nuovo, e nasce quando il Master accetta. Vale anche per un materiale, un oggetto di base,
  un'abilità che il pezzo dà (D692). — test: `test_richieste_lavoro.py::test_a_new_craft_is_born_with_the_project_that_uses_it`, `test_richieste_lavoro.py::test_new_entries_leave_nothing_when_refused_or_failed`
- Se una voce con quel nome c'è già vale quella; al Master si mostrano anche i nomi vicini, al giocatore niente (D692). — test: `test_richieste_lavoro.py::test_a_craft_that_exists_is_used_and_not_doubled`, `test_richieste_lavoro.py::test_a_name_close_to_another_is_shown_to_the_master`
- Un pezzo che si sa già si rimette nel progetto nuovo com'è (D670). — test: `test_richieste_lavoro.py::test_a_known_piece_is_reused_and_a_taken_name_waits_for_the_master`

## Al banco

- Si lavora un pezzo alla volta, a **passaggi**. Ogni passaggio è un tiro contro la difficoltà: dà punti, o ne toglie (D646). — test: `test_lavoro.py::test_a_pass_rolls_against_the_ambition_and_takes_time_and_effort`
- Più l'oggetto finito chiede poco a chi lo userà, rispetto alla sua ambizione, più il lavoro è difficile (D658). — test: `test_lavoro.py::test_a_requirement_raises_the_level_of_who_will_use_it`
- Chi lavora fa un passaggio, oppure una serie fino ai punti che dice. Sotto zero ci si ferma **sempre**: c'è l'avviso che può restare un difetto, senza dire quale, e chi lavora sceglie se insistere (D646, D663). — test: `test_lavoro.py::test_a_run_stops_at_its_stop_and_always_below_zero`
- Sotto la qualità più bassa (da −3 punti), o con un passaggio disastroso, il pezzo **si rompe** con i suoi materiali; gli altri pezzi restano. Il tentativo dopo è un po' più facile (D669, D670, D687). — test: `test_lavoro.py::test_a_lost_piece_costs_its_materials_and_teaches_a_little`
- Un passaggio costa **tempo e fatica**, solo a chi lo fa. Oltre ciò che si regge in un giorno ci si ferma, si dorme e si riprende, o si insiste con un malus (D646, D668). — test: `test_lavoro.py::test_tired_you_stop_push_on_or_sleep`
- Il malus di stanchezza e la possibilità di un difetto li cambiano un talento o una statistica (D412, D647, D668). — test: `test_lavoro.py::test_a_talent_softens_tiredness_and_flaws`
- Un pezzo lo può fare un altro artigiano, con la sua bravura e la sua fatica (D656, D669). — test: `test_lavoro.py::test_another_craftsman_makes_a_piece_with_his_own_hands`
- I materiali della base escono quando il lavoro si apre, quelli di un pezzo quando lo si comincia. Prima del primo passaggio si può annullare, e tornano (D656). Un'opera vale come la sua base solo se chi lavora la sceglie (D683). — test: `test_lavoro.py::test_cancelling_before_the_first_pass_gives_everything_back`
- Il giocatore lavora solo con i suoi personaggi, e non vede la proposta né i tiri del difetto (D663). — test: `test_lavoro.py::test_the_player_works_only_on_their_own`

## Che cosa ne esce

- Il programma propone com'è riuscita ogni promessa e il **Master conferma**, cambiando ciò che vuole: solo allora l'opera nasce (D13, D664). — test: `test_lavoro.py::test_the_master_confirms_and_the_work_is_born_with_its_cost`
- Più è bravo chi lo fa, più un cibo o una pozione **fa quando lo si usa** (D694). Che cosa fa lo dice l'oggetto di base: se non si usa ancora, il Master lo scrive prima di confermare. — test: `test_lavoro.py::test_a_better_cook_makes_a_stew_that_does_more`, `test_lavoro.py::test_a_written_use_number_weighs_what_it_is_worth_and_never_lowers_the_base`
- Il menu dice al Master quanti lavori finiti lo aspettano (scelta 6005). — test: `test_lavoro.py::test_the_menu_tells_the_master_how_many_jobs_wait_for_him`
- Le promesse insieme hanno un limite, quello dell'ambizione. Se lo superano, chi crea dice a quali togliere (D667). — test: `test_lavoro.py::test_promises_share_the_room_and_someone_has_to_give`
- Un pezzo sceso sotto zero può lasciare un **difetto**: si tira a fine lavoro e lo sceglie il Master da un elenco (D647). — test: `test_lavoro.py::test_going_below_zero_can_leave_a_flaw_the_master_picks`
- Un difetto toglie un gradino di qualità alla sua promessa e uno di rarità all'oggetto (D687). — test: `test_lavoro.py::test_a_flaw_takes_a_step_of_rarity`
- Chi si ferma sotto zero ha un pezzo Scadente: se prende il difetto si rompe, se non lo prende resta (D687). Un pezzo mai lavorato non dà niente. — test: `test_lavoro.py::test_below_the_lowest_step_the_piece_breaks`
- **Il costo di un'opera** è quello dei materiali usciti, anche persi, più il lavoro pagato ad altri (D656). — test: `test_lavoro.py::test_the_master_confirms_and_the_work_is_born_with_its_cost`
- **Rielaborare** è un lavoro su una copia: le promesse che aveva restano e occupano il loro posto nel limite (D651, D667). — test: `test_lavoro.py::test_reworking_adds_to_one_copy_and_to_its_cost`
- Mentre si rielabora, un pezzo che si rompe porta via l'oggetto per sempre: per un passaggio disastroso, per i punti o per il difetto (D651, D687). — test: `test_lavoro.py::test_below_the_lowest_step_what_you_rework_breaks`

## Ricette e ciò che si sa fare

- Un personaggio conosce dei **progetti**, come preset o come ricetta, e dei **pezzi**. Il giocatore vede solo quelli; il Master glieli insegna o li toglie (D644, D666). — test: `test_ricette.py::test_knowledge_is_one_row_and_only_the_master_gives_it`
- Con la **ricetta** si preme un bottone: escono i materiali, passa il tempo che ci si metterebbe a mano, e l'oggetto nasce a qualità base, sempre (D644, D668). — test: `test_ricette.py::test_the_button_always_works_and_every_copy_is_the_same_object`
- Riesce sempre solo per chi è **del mestiere**, cioè ha l'abilità di ogni pezzo sopra il grado III. Gli altri con la ricetta lavorano a mano, e possono fallire (D663, D688). — test: `test_ricette.py::test_who_is_not_of_the_trade_works_by_hand`
- Una ricetta o un preset possono chiedere un **grado** e una **classe**: chi non li ha li possiede e non li usa ancora. Il Master può fare un'eccezione (D644, D666). — test: `test_ricette.py::test_grade_and_class_can_be_asked_and_a_preset_has_no_button`
- Col **preset** si lavora solo a mano (D666). — test: `test_ricette.py::test_grade_and_class_can_be_asked_and_a_preset_has_no_button`
- Chi riesce in un pezzo ne ha la ricetta, e lo rimette in **ogni** altra opera senza tirare, con i suoi materiali, tempo e posto (D670, D688). — test: `test_ricette.py::test_a_solved_piece_goes_anywhere_without_rolling`
- Chi ne ha solo ricevuto la ricetta lo mette senza tirare se è del mestiere (D688). — test: `test_ricette.py::test_a_taught_piece_is_ready_only_for_who_is_of_the_trade`
- Chi riesce in un pezzo con un'abilità che non ha **la impara** al grado I, quando il Master conferma. Se va male non impara niente (D688). — test: `test_ricette.py::test_an_ability_is_learned_only_by_succeeding`
- Anche col bottone le promesse stanno nel limite dell'ambizione: se lo superano scendono tutte insieme (D667). — test: `test_ricette.py::test_the_button_never_goes_over_the_room_of_the_work`

- **Farne una ricetta** è una richiesta: la fa chi ha già concluso quel progetto a mano. Il Master dice grado, classe e qualità; il programma propone il grado, mai sopra quello di chi la inventa (D644). — test: `test_richieste_lavoro.py::test_a_creation_becomes_a_recipe_when_the_master_agrees`, `test_richieste_lavoro.py::test_the_starting_grade_never_shuts_out_who_made_it`
- Una ricetta **si vende e si insegna con un'offerta**, a un PG o a un PNG, senza il Master: chi la dà la sa ancora, chi la riceve la può insegnare a sua volta (D691). — test: `test_richieste_lavoro.py::test_a_recipe_is_sold_with_an_offer_and_can_be_passed_on`, `test_richieste_lavoro.py::test_who_no_longer_knows_a_recipe_cannot_deliver_it`

## Non deciso

- **Se si può insegnare un pezzo solo**, senza la ricetta intera. Oggi con un'offerta passa solo la ricetta di un progetto (D691-T).
- **Chi fissa i numeri di una ricetta scritta dal Master.** Oggi il primo che preme il bottone; poi ogni copia è uguale (D688-T).

## Da fare nel programma

- **Le versioni** di una ricetta (D671) e lo scomporre (D665).
- **Mezzi migliori**: bottega, tecniche e materiali che scontano la difficoltà o alzano la potenza (D659, A7, A21); le passive dei materiali (D672–D678).
- **Quanto insegna un lavoro** (D670, A17), i **doni** e gli **influssi** (D648, D650), usura e raccolta (D660, D661), «si dona, non si vende» (D653).
- **Il denaro del lavoro pagato** entra nel costo ma non passa di mano: lo si paga a parte (D656).

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.
