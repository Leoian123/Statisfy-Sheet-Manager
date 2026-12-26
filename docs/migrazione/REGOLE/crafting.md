# Crafting

Le regole del lavoro d'artigiano così come valgono oggi (revisione 0160). Fra parentesi la decisione da cui vengono; le formule sono in [ALGORITMI](../ALGORITMI.md), le scelte tecniche sono 5969–5983.
I test sono in `backend/tests/test_lavoro.py`.

Fuori da questo file: che cos'è un'opera, le qualità, i requisiti per equipaggiare → [oggetti](oggetti.md); il quadro intero, con ciò che manca → [flusso del crafting](../FLUSSO_CRAFTING.md).

## Pezzi e progetti

- Una regola sola vale per ogni mestiere: cambia soltanto l'abilità con cui si fa (D643). — test: `test_lavoro.py::test_a_pass_rolls_against_the_ambition_and_takes_time_and_effort`
- Un **pezzo** è una promessa: con quale abilità e statistica si fa, che cosa consuma, che cosa cambia nell'oggetto. Può cambiare danno, durabilità, una statistica, un'abilità, un requisito (D645, D684). — test: `test_lavoro.py::test_what_a_piece_cannot_be_is_refused`
- Un **progetto** mette insieme dei pezzi su un oggetto e sceglie l'**ambizione**, cioè la rarità a cui punta: decide la difficoltà e quanto possono pesare insieme le promesse (D645, D667). — test: `test_lavoro.py::test_promises_share_the_room_and_someone_has_to_give`
- Dal primo lavoro un pezzo e un progetto non cambiano più, nome e descrizione a parte: per cambiarli se ne fa uno che deriva da quello (D263, D671). — test: `test_lavoro.py::test_a_piece_and_a_project_are_written_once_and_then_stay`
- Due abilità possono essere **gemelle**, **compatibili** o **diverse**: chi è bravo in una parte avvantaggiato nell'altra, ma solo sulla parte fissa del tiro. Una coppia non scritta non aiuta (D643, D664). — test: `test_lavoro.py::test_a_close_craft_helps_only_the_fixed_part`

## Al banco

- Si lavora un pezzo alla volta, a **passaggi**. Ogni passaggio è un tiro contro la difficoltà: dà punti, o ne toglie (D646). — test: `test_lavoro.py::test_a_pass_rolls_against_the_ambition_and_takes_time_and_effort`
- Più l'oggetto finito chiede poco a chi lo userà, rispetto alla sua ambizione, più il lavoro è difficile (D658). — test: `test_lavoro.py::test_a_requirement_raises_the_level_of_who_will_use_it`
- Chi lavora fa un passaggio, oppure una serie fino ai punti che dice. Sotto zero ci si ferma **sempre**: c'è l'avviso che può restare un difetto, senza dire quale, e chi lavora sceglie se insistere (D646, D663). — test: `test_lavoro.py::test_a_run_stops_at_its_stop_and_always_below_zero`
- Sotto la qualità più bassa (da −3 punti), o con un passaggio disastroso, il pezzo **si rompe** con i suoi materiali; gli altri pezzi restano. Il tentativo dopo è un po' più facile (D669, D670, D687). — test: `test_lavoro.py::test_a_lost_piece_costs_its_materials_and_teaches_a_little`
- Un passaggio costa **tempo e fatica**, solo a chi lo fa. Oltre ciò che si regge in un giorno ci si ferma, si dorme e si riprende, o si insiste con un malus (D646, D668). — test: `test_lavoro.py::test_tired_you_stop_push_on_or_sleep`
- Il malus di stanchezza e la possibilità di un difetto li cambiano un talento o una statistica (D412, D647, D668). — test: `test_lavoro.py::test_a_talent_softens_tiredness_and_flaws`
- Un pezzo lo può fare un altro artigiano, con la sua bravura e la sua fatica (D656, D669). — test: `test_lavoro.py::test_another_craftsman_makes_a_piece_with_his_own_hands`
- I materiali della base escono quando il lavoro si apre, quelli di un pezzo quando lo si comincia. Prima del primo passaggio si può annullare, e tornano (D656). — test: `test_lavoro.py::test_cancelling_before_the_first_pass_gives_everything_back`
- Il giocatore lavora solo con i suoi personaggi, e non vede la proposta né i tiri del difetto (D663). — test: `test_lavoro.py::test_the_player_works_only_on_their_own`

## Che cosa ne esce

- Il programma propone com'è riuscita ogni promessa e il **Master conferma**, cambiando ciò che vuole: solo allora l'opera nasce (D13, D664). — test: `test_lavoro.py::test_the_master_confirms_and_the_work_is_born_with_its_cost`
- Le promesse insieme hanno un limite, quello dell'ambizione. Se lo superano, chi crea dice a quali togliere (D667). — test: `test_lavoro.py::test_promises_share_the_room_and_someone_has_to_give`
- Un pezzo sceso sotto zero può lasciare un **difetto**: si tira a fine lavoro e lo sceglie il Master da un elenco (D647). — test: `test_lavoro.py::test_going_below_zero_can_leave_a_flaw_the_master_picks`
- Un difetto toglie un gradino di qualità alla sua promessa e uno di rarità all'oggetto (D687). — test: `test_lavoro.py::test_a_flaw_takes_a_step_of_rarity`
- Chi si ferma sotto zero ha un pezzo Scadente: se prende il difetto si rompe, se non lo prende resta (D687). Un pezzo mai lavorato non dà niente. — test: `test_lavoro.py::test_below_the_lowest_step_the_piece_breaks`
- **Il costo di un'opera** è quello dei materiali usciti, anche persi, più il lavoro pagato ad altri (D656). — test: `test_lavoro.py::test_the_master_confirms_and_the_work_is_born_with_its_cost`
- **Rielaborare** è un lavoro su una copia: le promesse che aveva restano e occupano il loro posto nel limite (D651, D667). — test: `test_lavoro.py::test_reworking_adds_to_one_copy_and_to_its_cost`
- Mentre si rielabora, un pezzo che si rompe porta via l'oggetto per sempre: per un passaggio disastroso, per i punti o per il difetto (D651, D687). — test: `test_lavoro.py::test_below_the_lowest_step_what_you_rework_breaks`

## Non deciso

- **Fino a dove vale un pezzo già pronto** in un'opera nuova (proposta in A28). Oggi ogni pezzo si lavora ogni volta.
- **Come nasce un'abilità che non si ha.** Oggi chi non ha l'abilità lavora come un grado I (regola `lavoro_grado_minimo`) e non la impara.

## Da fare nel programma

- **Chi conosce che cosa**: ricette e preset, il bottone che riesce sempre, comprare e vendere una ricetta (D644, D671).
- **La richiesta del giocatore**: proporre un progetto e farselo approvare (D645). Oggi pezzi e progetti li scrive il Master, che apre anche il lavoro.
- **Mezzi migliori**: bottega, tecniche e materiali che scontano la difficoltà o alzano la potenza (D659, A7, A21); le passive dei materiali (D672–D678).
- **Quanto insegna un lavoro** (D670, A17), i **doni** e gli **influssi** (D648, D650), usura e raccolta (D660, D661), «si dona, non si vende» (D653).
- **Il denaro del lavoro pagato** entra nel costo ma non passa di mano: lo si paga a parte (D656).

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.
