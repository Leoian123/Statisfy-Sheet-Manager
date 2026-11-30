# Abilità

Le regole delle abilità così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/` salvo dove è scritto `frontend/tests/`.

## Che cos'è un'abilità

- Un'abilità è una voce del catalogo, con un id: una sola definizione per tutti. Se il Master la modifica, la modifica vale per chiunque la possieda (D1). — test: `test_passo7c.py::test_ability_changes_in_the_catalog_reach_an_open_battle`
- Ogni riferimento a un'abilità (rami, ricariche, inneschi, richieste, diario) usa l'id, mai il nome. Il nome serve solo a mostrare (D1). — test: `test_passo7c.py::test_engine_keys_abilities_by_id_not_by_name`
- Un'abilità che non è nel catalogo non esiste per il gioco: non si usa né in scontro né da «Usa abilità» (D59, D107). — test: `test_passo7c.py::test_battle_uses_only_catalog_instances`, `test_d107.py`
- I tipi di abilità sono: skill, incantesimo, miracolo, abilità passiva, abilità attiva (D1, D112). — test: `test_passo7a.py::test_database_enforces_the_rules_of_each_kind`
- Il nome è unico dentro lo stesso tipo: un miracolo e un incantesimo possono chiamarsi uguale, due miracoli no, anche di dei diversi (D34). — test: `test_passo7a.py::test_names_are_unique_inside_the_same_kind`
- Ogni definizione ha il suo grado X, che chiude un ciclo; il valore predefinito è 10 (D8, D11). — test: `test_passo7a.py::test_skill_category_sphere_and_branches`, `test_passo7b.py::test_a_specialization_is_born_only_when_a_cycle_closes`

### Vocabolario

- **Abilità passiva**: voce del catalogo, posseduta dal personaggio, sempre attiva secondo la sua condizione e i suoi inneschi. Può portare bonus a statistiche, massimi e difese, effetti, modifiche a numeri, costo e usi (D112, D113). — test: `test_d112_b.py::test_a_specialization_granting_plus_20_max_hp_is_accepted_and_the_max_rises`
- **Abilità attiva**: voce del catalogo che il personaggio sceglie di usare, con costo e ricarica propri; può applicare uno status (D112, D113). — test: `test_d112_b.py::test_a_specialization_granting_an_active_ability_that_is_used_with_its_cooldown`
- **Specializzazione**: particolarità di un'istanza, nata alla chiusura di un ciclo (D32, D112). Vedi «Specializzazioni».
- Un'abilità passiva non ha nomi diversi secondo da dove viene o quando vale: è sempre e solo «abilità passiva» (D112). — test: `test_d112_parole.py`, `frontend/tests/d112.test.ts`
- Agiscono abilità passive, abilità attive e status; classe, razza, titolo, talento, specializzazione e variante concedono soltanto (D113). Vedi fonti e concessioni, status.
- Un bonus dato da una fonte, se ha una condizione, un innesco o tocca qualcosa che non è una statistica, è un'abilità passiva concessa (D82, D113). Vedi fonti e concessioni.
- I flag di comportamento stanno sulle abilità e sugli status, mai sulle fonti: «Incantatore» è un'abilità passiva con il flag `incantatore`, e il motore chiede se il personaggio possiede un'abilità con quel flag (D83). — test: `test_d83.py::test_only_a_passive_carries_a_flag_and_only_a_known_one`, `test_d83.py::test_the_question_is_about_abilities_never_classes_or_names`

### Skill, conoscenze di sfera, incantesimi, miracoli

- La categoria di una skill («Generale», «Lingua», «Craft»…) è una voce del catalogo, in un elenco curato dal Master. Serve a raggruppare e filtrare e non ha effetti sulle regole (D60). — test: `test_passo7a.py::test_categories_are_a_list_curated_by_the_master`
- La conoscenza di una sfera è una skill collegata alla sfera per id; ce n'è una per sfera (D3). — test: `test_passo7a.py::test_skill_category_sphere_and_branches`
- Il grado di un personaggio in una sfera è il grado della sua istanza di quella skill, cercata per sfera, mai per nome (D3). — test: `test_passo7c.py::test_sphere_grade_comes_from_the_knowledge_instance_never_from_names`
- Un ramo di una conoscenza di sfera eredita la sfera della radice (D3). — test: `test_passo7a.py::test_skill_category_sphere_and_branches`
- Conoscere una sfera non è saper lanciare: si può avere un incantesimo senza conoscerne la sfera, e chi conosce una sfera senza incantesimi la usa per le prove di conoscenza e analisi (D3, D30). — test: `test_passo7c.py::test_forge_no_longer_blocks_or_forces_on_missing_spheres`
- Un incantesimo appartiene a una o più sfere, per id; etichette e tipi di danno si derivano dalle sfere. Il grado richiesto in una sfera resta vuoto («non stimato») e «può comprendere questo incantesimo?» risponde sempre sì (D3, D10). — test: `test_passo7a.py::test_spell_mechanics_are_saved_by_reference`, `test_passo7c.py::test_forge_no_longer_blocks_or_forces_on_missing_spheres`
- Un miracolo è strutturalmente un incantesimo: punta al suo dio per id, e lo concede il dio. Solo il miracolo ha la potenza, che dipende da Fede e grado (D16, D67). Vedi miracoli. — test: `test_passo7a.py::test_a_miracle_always_has_its_god_and_only_it_has_power`
- La Fede non è un costo né un requisito; il costo di un miracolo si imposta alla creazione (una risorsa qualsiasi o nessuna) (D16). — test: `test_passo7d.py::test_forge_miracle_has_no_requirements_and_saves_a_and_b`
- Crescono per gradi e cicli solo skill (comprese le conoscenze di sfera), incantesimi e miracoli; abilità passive e attive non hanno grado né percentuale (D2, D87). — test: nessuno

### Albero e genitori

- Un ramo («Spada: Iaido») è una voce del catalogo che deriva dalla sua madre («Spada»). L'albero di un personaggio è personale tramite le sue istanze (D20). — test: `test_passo7b.py::test_branches_follow_the_derivation_of_the_catalog`
- Un ramo nasce alla chiusura di un ciclo della madre: il giocatore propone la skill successiva e il Master approva. Un ramo per ciclo; per un secondo ramo la madre ricomincia il ciclo (D2). — test: `test_passo7d.py::test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch`, `test_passo7d.py::test_second_branch_needs_the_mother_cycle_again`
- L'evoluzione in rami è solo delle skill (D2). — test: `test_passo7d.py::test_evolution_is_only_for_skills_and_rejection_changes_nothing`
- Una definizione può avere più genitori. Le funzioni che risalgono gli antenati contano una volta sola l'antenato comune (D99). — test: `test_d99_d100.py::test_d99_a_definition_can_have_more_than_one_parent`, `test_d99_d100.py::test_d99_the_ancestor_walk_handles_several_parents_and_counts_a_common_ancestor_once`
- Sintesi (solo contratto): chi ha due rami diversi entrambi a X può proporne la sintesi, una nuova voce del catalogo con due genitori. La decide il Master, mai in automatico; vale dove è richiesto l'uno o l'altro genitore; parte dalla somma dei gradi dei due rami; altri personaggi possono impararla (D99). — test: `test_d99_d100.py::test_d99_a_two_parent_definition_is_valid_where_either_parent_is_required_and_inherits_both_lines_once` (solo la validità dove è richiesto un genitore)
- Una specializzazione dell'albero vale anche come la disciplina da cui deriva: dove serve un nodo valgono quel nodo e ogni suo discendente, mai il contrario («Vis: Fisica quantica» è Vis; ciò che richiede la specializzazione non si fa con la sola Vis) (D64). — test: `test_d61_d73.py::test_a_specialization_is_also_the_discipline_it_derives_from_and_not_the_reverse`

## L'istanza sul personaggio

- L'istanza dice «questo personaggio conosce quella definizione»: punta alla definizione per id e contiene solo i dati suoi (grado, percentuale, cicli chiusi, usi). Non copia mai nome né meccanica (D1). — test: `test_passo7b.py::test_instance_points_to_the_definition_and_copies_nothing`
- L'abilità effettiva di un personaggio si calcola in lettura (base più particolarità) e non si salva mai come copia. Una particolarità aggiunge alla base, non la toglie né la riscrive (D1). — test: `test_passo7b.py::test_effective_mechanics_is_pure_and_tolerant`, `test_passo7b.py::test_a_particolarita_only_adds_to_the_base`
- Il grado va da I a X; oltre X si sale solo per fusione (XX, XXX…). La percentuale è l'avanzamento dentro il grado (D1, D2, D100). — test: `frontend/tests/pgAbilita.test.ts` («i gradi si scrivono in numeri romani, anche oltre il dieci»)
- Usare un'abilità ne conta le volte e basta: grado e percentuale li modifica il Master (D66). Eccezioni e conversioni: vedi scambio di progresso. — test: `test_passo7b.py::test_grade_pct_and_cycles_are_set_by_the_master`
- Ogni uso si registra sul nodo scelto, per id; gli antenati non ricevono storico (D2, D64, D84). — test: `test_passo7c.py::test_every_use_is_recorded_with_its_nodes_and_undo_removes_it`, `test_d61_d73.py::test_the_chosen_node_decides_grade_passives_and_where_the_use_is_recorded`

### Ciclo e padronanza

- Un'istanza sale fino a X; arrivare a X chiude un ciclo. I cicli si ripetono senza numero massimo (D2). — test: nessuno per l'assenza di un massimo
- Un nodo è padroneggiato quando è a grado X. È l'unica condizione che le regole usano per combinare nodi e chiudere un ciclo (D10). — test: `test_passo7c.py::test_mastery_is_literal_current_grade_at_x`
- Chiuso il ciclo, il nodo resta a X, padroneggiato per sempre: un ciclo non riporta mai indietro il grado (D62). — test: `test_d61_d73.py::test_closing_a_cycle_keeps_the_instance_at_x_and_each_instance_has_its_own_passive`
- Un livello concesso da una fonte non chiude cicli e non porta specializzazioni né varianti: nascono solo sull'istanza personale (D89). Vedi scambio di progresso. — test: `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance`

### Riapprendere e fusione

- Per aprire un nuovo ciclo il giocatore torna ai fondamentali: nasce una nuova istanza della stessa abilità al grado iniziale, senza limiti né penalità. L'istanza a X resta com'è (D62). — test: `test_d61_d73.py::test_the_player_goes_back_to_the_fundamentals_for_his_own_character_only`
- La nuova istanza non ha una destinazione decisa in anticipo: ramo e specializzazione nascono alla sua chiusura, dallo storico d'uso di quel percorso (D62). — test: `test_d61_d73.py::test_a_new_branch_is_born_under_the_instance_that_closes_its_cycle`
- Per la stessa abilità un personaggio ha al massimo un nodo padroneggiato, più le istanze in apprendimento (D100). — test: `test_d99_d100.py::test_d100_a_mastered_instance_and_one_at_five_stay_two`
- Quando un'istanza in apprendimento arriva a X si fonde con il nodo padroneggiato: X + X = XX, e il grado del nodo è la somma (D100). — test: `test_d99_d100.py::test_d100_two_mastered_instances_are_one_node_with_both_passives_and_both_branches`, `test_d99_d100.py::test_d100_an_instance_that_reaches_x_by_progress_fuses_and_one_that_goes_back_leaves`
- Il nodo fuso tiene le specializzazioni di tutti i percorsi che lo compongono e ha per figli tutti i rami nati da quei percorsi; ogni specializzazione ricorda il ciclo da cui è nata, e lo storico d'uso dei percorsi si conserva (D100, D112). — test: `test_d99_d100.py::test_d100_the_use_history_of_fused_paths_is_kept`, `test_d112_b.py::test_d100_two_paths_of_one_node_each_grant_their_passive`
- Un livello concesso non si fonde mai (D89, D100). — test: `test_d99_d100.py::test_d100_a_granted_level_never_fuses`
- Il progresso dato a chi riapprende vale uno a uno, e la nuova istanza non dà nulla finché non arriva a X (D94, D101). Vedi scambio di progresso. — test: `test_d91_d95.py::test_relearning_matures_one_to_one`

### Istanze tenute separate

- Chi riceve un'abilità che ha già più in basso può scegliere, al momento in cui la riceve, di tenere separate le due istanze: tiene la propria com'era e riceve l'altra al grado consegnato, 0%, senza insight. Senza scelta vale il predefinito (vedi scambio di progresso); il Master può correggere dopo (D103). — test: `test_d101_d103.py::test_d103_default_climbs_and_separation_keeps_both`
- Le istanze separate seguono le regole normali: all'uso vale la più alta, avanzano uno a uno, si fondono quando sono entrambe a X (D100, D103). — test: `test_d101_d103.py::test_d103_separated_instances_follow_the_ordinary_rules`

### Quale grado conta

- Il grado di base di un'abilità è il grado del nodo padroneggiato; se non c'è, quello dell'istanza più alta (D100). — test: `test_d99_d100.py::test_d100_the_base_grade_is_the_node_else_the_highest_instance`
- Esistono due letture distinte e chi chiama dice quale gli serve (D10):
  - **grado complessivo**: grado di base più i gradi di tutti i rami, a ogni profondità; può superare X e non dà accesso a nulla (D10, D100);
  - **grado del nodo scelto all'uso**: il giocatore sceglie con quale nodo dell'albero esegue l'azione, e conta il grado di quel nodo (D10, D64).
  — test: `test_passo7c.py::test_the_three_grade_readings_are_three_functions`
- Due nodi dello stesso albero si combinano solo se ciascuno è padroneggiato; allora i gradi si sommano (D10, D63, D65). — test: `test_passo7c.py::test_paradigm_of_a_skill_default_and_combination`, `frontend/tests/paradigma.test.ts`
- A un tiro si allegano abilità di alberi diversi senza vincoli («Atletica» e «Spada»); due nodi dello stesso albero solo se ciascuno è padroneggiato (D65). — test: `test_passo7c.py::test_rolls_attach_instances_as_nodes`
- Il nodo scelto decide il grado usato e il nodo su cui si registra l'uso. Il nodo proposto all'apertura della scelta è il ramo usato, o la radice della sfera per un incantesimo; il giocatore può sceglierne un altro fra i nodi validi (D64). — test: `test_d61_d73.py::test_the_chosen_node_decides_grade_passives_and_where_the_use_is_recorded`
- Per un incantesimo il grado del nodo scelto nella sfera è una base che le formule possono citare, per id della sfera; se la formula non la cita, il nodo non tocca la potenza (D63). — test: `test_d61_d73.py::test_sphere_grade_is_a_quantity_formulas_may_cite_and_nothing_implicit`, `test_d61_d73.py::test_engine_reads_the_sphere_grade_only_where_a_formula_cites_it`
- L'overcast è automatico: si calcola al lancio sul grado del nodo scelto nella sfera, non blocca mai, e il Master può toglierlo o modificarlo dopo. Un incantesimo combinato non richiede il grado VII: sotto conta come overcast (D30). — test: `test_passo7c.py::test_overcast_at_cast_is_automatic_never_blocks_and_the_master_can_remove_it`, `test_passo7c.py::test_combined_spell_needs_no_grade_seven`
- Nessuna soglia di grado decide da sola: il sistema calcola e mostra, giudica il Master (D10). — test: `test_passo7c.py::test_the_three_grade_readings_are_three_functions`

## Specializzazioni e varianti

- Una specializzazione nasce alla chiusura di un ciclo e richiede il grado X (D1, D2). — test: `test_passo7b.py::test_a_specialization_is_born_only_when_a_cycle_closes`
- La richiesta di specializzazione si apre quando un'istanza del personaggio arriva al grado X, qualunque sia la via: il Master la porta a X, un insight, una salita o il progresso oltre X; un livello concesso no (D89). La definisce il Master in base a come il giocatore ha usato l'abilità nel ciclo, non la sceglie il giocatore (D2, D66, D139). Una richiesta alla volta per istanza, che dopo un rifiuto si riapre alla scrittura successiva del grado (D149); un insight tolto che riporta l'istanza sotto X la chiude (D150). Vedi richieste. — test: `test_d145_d151.py::test_after_a_rejection_the_next_grade_write_reopens_the_request`, `test_d145_d151.py::test_an_undone_insight_closes_its_request_and_reaching_x_again_opens_a_new_one`, `test_passo7d.py::test_specialization_opens_itself_at_grade_x_and_the_master_defines_it`, `test_d139_d143.py::test_an_insight_that_brings_an_instance_to_x_opens_the_request`, `test_d139_d143.py::test_a_climb_that_brings_an_instance_to_x_opens_the_request`, `test_d139_d143.py::test_the_master_bringing_an_instance_to_x_still_opens_it`, `test_d139_d143.py::test_a_granted_level_reaching_x_does_not_open_it`
- La richiesta è la via normale perché nascano un ramo, una specializzazione o una variante; il Master può anche scriverli direttamente, senza richiesta (D2, D144). Vedi richieste. — test: `test_passo7b.py::test_branches_follow_the_derivation_of_the_catalog`, `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance`
- Alla stessa chiusura di ciclo possono nascere il ramo e la specializzazione (D2). — test: `test_passo7d.py::test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch`
- Una specializzazione è una fonte: non contiene effetti né modificatori propri, fa riferimento a un'abilità passiva o attiva del catalogo e la concede (D112, D113). — test: `test_d112_b.py::test_a_specialization_grants_a_catalog_ability_and_closes_the_cycle`, `test_d112_b.py::test_the_specialization_request_carries_the_ability`
- Una specializzazione può ciò che può l'abilità che concede: non esiste un elenco di cose che «una specializzazione può fare», e l'editor non rifiuta nulla perché viene da una specializzazione (D112). — test: `test_d112_b.py::test_what_a_specialization_can_grant`, `test_d112_b.py::test_a_specialization_granting_plus_20_max_hp_is_accepted_and_the_max_rises`
- Ogni percorso ha la sua specializzazione (D62, D100, D112). — test: `test_d112_b.py::test_d100_two_paths_of_one_node_each_grant_their_passive`
- Una skill sotto il grado X non ha particolarità (D1). — test: `test_passo7b.py::test_a_skill_has_no_variants`
- Variante: incantesimo, la propone il giocatore; miracolo, solo il Master; skill, nessuna (D1, D16, D32). — test: `test_passo7d.py::test_variant_spell_by_player_miracle_only_master_skill_none`, `test_passo7b.py::test_a_miracle_variant_is_granted_only_by_a_master`
- Una variante è una fonte, come la specializzazione: concede un'abilità del catalogo, con un nome suo («Dardo che insegue il bersaglio»), che si può dare anche ad altri personaggi. Non scrive nulla sull'istanza: ciò che aggiunge diventa un'abilità passiva che vale usando l'abilità della variante (D113). — test: `test_passo7b.py::test_a_particolarita_only_adds_to_the_base`, `test_pacchetto_b.py::test_a_variant_grants_a_catalog_ability_that_another_character_can_receive`
- Anche la variante di un miracolo che usa la potenza o infligge danno è una fonte: l'effetto che aggiunge usa la potenza del miracolo in uso (D199) e il suo tipo di danno si sceglie scrivendo la variante, fra quelli ammessi dal dio (D113, D199, D200). Vedi miracoli. — test: `test_pacchetto_b.py::test_a_miracle_variant_using_its_power_is_a_source_too`, `test_pacchetto_c.py::test_a_miracle_variant_is_a_source_and_its_damage_type_is_chosen_among_the_god_types`

## Quando un'abilità vale

- Quando un'abilità agisce lo dice la sua condizione, non chi la concede: due abilità passive che differiscono solo per la condizione sono due abilità diverse (D112). — test: `test_d112_a.py::test_the_condition_belongs_to_the_ability_and_covers_every_row`
- Un'abilità si comporta allo stesso modo qualunque fonte la conceda (D121). — test: `test_d112_e.py::test_a_counterattack_granted_by_a_talent_fires_when_hit`
- **Condizione d'uso** («vale usando X»): è di un'abilità passiva. È vera durante l'azione compiuta con X o con un suo discendente; vale per tutta l'abilità, ogni effetto e ogni riga (D112, D119). — test: `test_d112_a.py::test_vale_usando_is_read_and_written_on_a_passive`, `test_d112_a.py::test_a_passive_with_usando_spada_is_silent_on_the_sheet_and_holds_using_spada_or_a_descendant`
- Con una condizione d'uso l'abilità tace usando un ramo fratello o la madre, e tace sulla scheda, dove non c'è un'azione (D100, D112). — test: `test_d112_a.py::test_a_passive_with_usando_iaido_is_silent_using_the_sibling_branch_and_the_parent`, `test_d99_d100.py::test_d100_a_sheet_bonus_of_a_sibling_branch_is_silent`
- Senza condizione d'uso un'abilità passiva vale sempre: sulla scheda, con qualunque abilità in uso, con l'attacco base, e quando il personaggio non sta agendo (D112). — test: `test_d112_a.py::test_a_passive_without_a_condition_holds_on_the_sheet_and_with_any_ability_in_use`, `test_d105_d106.py::test_an_always_effect_holds_only_without_a_usage_condition`
- L'attacco base non usa nessuna abilità: con lui valgono solo le abilità passive senza condizione d'uso (D112, D115). — test: `test_d105_d106.py::test_the_basic_attack_gets_only_the_passives_without_a_usage_condition`
- **Inneschi** («quando vieni colpito», «a inizio turno», «quando muore»…): un contrattacco è un'abilità passiva con l'innesco «quando vieni colpito», qualunque fonte la conceda; senza condizione d'uso scatta sempre, con «usando Scherma» solo mentre il personaggio agisce con Scherma (D112). — test: `test_d105_d106.py::test_a_when_hit_passive_using_scherma_does_not_fire_when_hit_on_someone_elses_turn`, `test_d105_d106.py::test_a_when_hit_passive_without_a_condition_always_fires`, `test_d112_b.py::test_a_counterattack_granted_by_a_specialization_of_scherma`
- L'editor avvisa, senza rifiutare, quando l'innesco «quando vieni colpito» è unito a una condizione d'uso, perché scatterebbe di rado (D112). — test: `frontend/tests/d112.test.ts` («l'avviso per un modificatore con condizione d'uso…»)
- L'editor avvisa, senza rifiutare, quando un'abilità con una condizione d'uso modifica un valore che nessuna azione legge (iniziativa, PF massimi…) (D112). — test: `frontend/tests/d112.test.ts` («l'avviso per un modificatore con condizione d'uso su un valore non letto in azione»)
- **«Al lancio»**: un effetto «al lancio» su un'abilità passiva senza condizione d'uso si aggiunge a ogni azione di chi la possiede, attacco base compreso. Salvandola, l'editor avvisa: «questo effetto si aggiungerà a ogni azione del personaggio» (avviso, non blocco) (D115). — test: `test_d105_d106.py::test_the_basic_attack_gets_only_the_passives_without_a_usage_condition`, `frontend/tests/abilita.test.ts` («D115: l'avviso…»)
- Creando l'abilità come ricompensa di un ciclo, l'editor propone già la condizione «usando questa abilità o un suo discendente», modificabile e rimovibile (D115). — test: `frontend/tests/d112.test.ts` («creando un'abilità dalla chiusura del ciclo…»)
- In scontro un'abilità passiva senza innesco («sempre») raggiunge anche gli alleati che entrano dopo l'inizio (D125). Vedi status. — test: `test_d124_d126.py::test_an_ally_entering_on_the_third_turn_receives_the_status`
- Una passiva non si spegne: una passiva che si può spegnere è un'attiva prolungata. Ciò che una passiva applica non si smette volontariamente (D190). Vedi status. — test: `test_pacchetto_c.py::test_what_a_passive_applies_is_not_stopped_voluntarily_in_or_out_of_a_fight`

## Che cosa descrive la meccanica

- **Descrivere, non enumerare.** I pezzi sono: abilità passiva, abilità attiva, status, condizione, innesco, modificatore, durata, concessione, formula. Ogni contenuto è una loro combinazione; nessun comportamento dipende dal nome, dal tipo o dalla categoria di un'abilità (D119). — test: `test_d83.py::test_the_question_is_about_abilities_never_classes_or_names`, `test_passo7c.py::test_engine_keys_abilities_by_id_not_by_name`
- Se e quanto a lungo un'abilità continua ad agire dopo l'uso lo scrive la sua meccanica: durata, ricarica, usi. Lo decide chi la crea (D119). — test: `test_d113_d.py::test_a_shield_with_a_3_turn_cooldown_comes_back_after_its_cooldown`, `test_d113_d.py::test_a_shield_without_a_cooldown_is_whole_again_at_the_next_hit`
- Lo stesso concetto si può descrivere in più modi validi (uno status di un turno, uno status con la sua durata e una passiva, una skill il cui grado alza il blocco); il sistema non sceglie (D119). — test: nessuno
- Uno status che la meccanica applica è un'applicazione nella forma comune di ogni veicolo: status per id, durata, stack, intensità, probabilità (D4, D131). Vedi status. — test: `test_d4_d41_d131.py::test_the_application_of_an_ability_is_the_shape_of_every_application`
- Un'abilità passiva può rendere immuni a degli status, indicati per id nel suo dato (D4, D41, D121). Vedi status. — test: `test_d4_d41_d131.py::test_immunity_is_a_passive_behaviour_with_a_list_of_statuses_as_its_datum`
- La meccanica fa riferimento a sfere, status, abilità e statistiche per id (D1, D2). — test: `test_passo7c.py::test_stored_mechanics_hold_only_references`, `test_passo7c.py::test_summon_and_stat_change_reach_the_engine_by_id`
- Il dato che un comportamento richiede (tipo di danno, statistica) sta sull'abilità, per id: «Resistenza al Fuoco» e «Resistenza al Gelo» sono due abilità. Ciò che decide **cosa fa** sta sull'abilità; ciò che decide **come arriva** al personaggio sta sulla concessione (D121). — test: `test_d120_d122.py::test_a_passive_resistance_reads_its_datum_and_without_it_does_nothing`
- Il dato è una lista di almeno un elemento; vale la derivazione (resistere a «Veleno» copre «Veleno forte»). Per la resistenza esiste in più «ogni tipo di danno», scelto apposta e mai predefinito (D121). — test: `test_d120_d122.py::test_a_stat_modified_passive_acts_on_the_statistics_of_its_datum`, `test_d120_d122.py::test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage`
- Un comportamento che richiede un dato non si salva senza; resta lecita l'abilità abbozzata, con il solo nome e nessun comportamento (D121). — test: `test_d120_d122.py::test_a_behaviour_is_saved_only_with_its_datum_and_a_sketch_stays_allowed`
- Ogni danno ha un tipo, e uno solo: anche danno a turno e danno riflesso di un'abilità lo dichiarano (D127, D128). Vedi modificatori. — test: `test_d127_d130.py::test_a_damage_effect_needs_its_type_and_magic_is_no_longer_the_default`, `test_d127_d130.py::test_a_passive_tick_or_reflection_is_saved_only_with_one_damage_type`
- Una relazione fra due creature nel tempo (Provocazione, Legame) è uno status: un'abilità passiva può applicarlo, non contenerlo, e l'editor rifiuta una passiva con quel comportamento. «Guardiano» = passiva con innesco «quando vieni colpito» che applica «Provocazione» a chi ha colpito (D123). — test: `test_d123.py`
- Un'aura è un'abilità passiva di chi la possiede; agli altri arriva uno status che porta i bonus e ricorda la sua origine (D123, D124). Vedi status. — test: `test_d124_d126.py::test_the_aura_reaches_the_paladin_and_two_companions_and_remembers_its_origin`
- Un'abilità può cambiare uno status mentre nasce dalla sua azione: con un effetto «al lancio», con il modificatore «intensità di uno status applicato», o dicendo «quando applico lo status X, l'istanza porta anche ciò che fa Y» (effetto aggiunto) (D108, D112, D120). Vedi status. — test: `test_d112_b.py::test_dardo_velenoso_poisons_20_percent_harder_and_only_through_that_ability`, `test_d120_d122.py::test_the_addition_is_written_once_at_birth_and_only_with_the_use_condition`
- La formula di un effetto di qualunque abilità può leggere una statistica di chi la usa, indicata per id, con un coefficiente: «Smite» è un'attiva il cui danno fisico cresce con la Fede (D113, D193). Il valore dell'effetto si moltiplica per coefficiente × statistica: è un moltiplicatore, e con la statistica a 0 l'effetto vale 0; chi non la ha la ha a 0 (D207). — test: `test_pacchetto_c.py::test_a_formula_reads_a_stat_of_the_user_by_id_with_a_coefficient`
- Il moltiplicatore della statistica si aggiunge anche alle basi «arma» e «incantesimo», sopra il loro moltiplicatore fisico o magico: «arma × Fede» vale base dell'arma × molt. fisico × coefficiente × Fede (D208). Gli altri moltiplicatori con quelle due basi non contano. — test: `test_pacchetto_d.py::test_the_stat_multiplies_the_weapon_base_on_top_of_the_physical_multiplier`, `test_pacchetto_d.py::test_the_spell_base_accepts_the_stat_and_the_text_says_it`
- Un effetto che una passiva aggiunge a un miracolo in uso (una variante o un'altra passiva) può avere come base la potenza di quel miracolo (D199). La hanno solo gli effetti che la passiva aggiunge alla sua azione («al lancio», rider, «dopo un'abilità»); un innesco («quando vieni colpito», «a inizio turno») no. Fuori da un miracolo, e in un innesco, l'effetto vale 0 (D210). Vedi miracoli. — test: `test_pacchetto_c.py::test_an_effect_added_to_a_miracle_in_use_uses_the_power_of_that_miracle`, `test_pacchetto_d.py::test_a_trigger_of_a_passive_has_no_miracle_power`

## Costi, usi e ricariche

- Costo e ricarica sono proprietà dell'abilità (D16, D73, D112). — test: `test_d112_b.py::test_a_specialization_granting_an_active_ability_that_is_used_with_its_cooldown`
- Il costo di un'azione si può modificare con il bersaglio «costo dell'azione»; su quali azioni vale lo dice la condizione d'uso dell'abilità che porta la riga; un costo non scende mai sotto zero (D110, D112). Vedi modificatori. — test: `test_d112_b.py::test_dardo_arcano_costs_10_mp_less_and_a_cost_of_5_does_not_go_below_zero`
- Una ricarica può durare turni, giorni, mesi o anni di tempo di gioco (D73). Vedi tempo e durate. — test: `test_d61_d73.py::test_a_cooldown_can_last_days_months_or_years_of_game_time`
- La ricarica è dell'abilità, non dell'istanza: tutte le istanze della stessa abilità di un personaggio condividono una ricarica, e lo stesso vale per usi e cariche (D86, D100). — test: `test_d84_d86.py::test_d86_two_instances_of_dardo_arcano_share_one_cooldown`, `test_d84_d86.py::test_d86_in_the_engine_every_use_counter_belongs_to_the_ability`
- Gli usi per ricarica sono un parametro dell'abilità, predefinito 1. Li modifica solo un modificatore dichiarato, da un'abilità passiva o da uno status, con le regole dei modificatori (D86). — test: `test_d84_d86.py::test_the_number_of_uses_per_cooldown_is_one_without_a_modifier_and_follows_d17`, `test_d84_d86.py::test_d86_a_passive_that_brings_the_uses_to_two_gives_two_casts_then_the_cooldown`
- Riapprendere, avere una seconda istanza o chiudere un ciclo non aumenta gli usi; una specializzazione li aumenta solo se l'abilità che concede porta il modificatore, e lo decide il Master (D86, D98, D112). — test: `test_d96_d98.py::test_d98_two_mastered_instances_give_one_use_and_a_specialization_can_declare_two`, `test_d112_b.py::test_d98_uses_per_recharge_come_from_the_granted_passive`
- La ricarica parte al primo uso fatto con tutti gli usi disponibili; gli altri restano disponibili mentre scorre e alla fine tornano tutti. Chi tiene un uso fino alla fine può concatenare fino a 2N − 1 usi: è voluto. Con un solo uso non si concatena mai (D96). — test: `test_d96_d98.py::test_d96_two_uses_one_day_cast_at_midnight_and_at_2359_then_two_uses_at_midnight`, `test_d96_d98.py::test_d96_with_one_use_nothing_chains`
- Gli usi disponibili si calcolano sul momento: usi per ricarica attuali meno quelli spesi in questa ricarica, mai sotto zero. Se aumentano durante la ricarica l'uso in più c'è subito, e la ricarica non riparte né si allunga; se diminuiscono non si restituisce nulla. Alla fine tornano gli usi che il personaggio ha in quel momento (D104). — test: `test_d102_d104.py::test_d104_the_count_is_current_uses_minus_spent_never_below_zero`, `test_d102_d104.py::test_d104_dardo_arcano_one_use_one_day_a_status_raises_the_uses_to_two_and_then_ends`
- Lo scudo di una passiva consumato fuori dagli scontri resta consumato e torna solo con la ricarica dell'abilità, come in scontro (D215). È uno solo, in scontro e fuori: uno scontro comincia con quello che resta (D219). Vedi tempo e durate. — test: `test_pacchetto_e.py::test_what_a_passive_spent_comes_back_when_its_recharge_ends`, `test_pacchetto_f.py::test_a_shield_exhausted_in_a_fight_comes_back_only_with_its_recharge`
- La ricarica e gli usi spesi sono del personaggio: non si azzerano se l'abilità si perde e si riprende, e la ricarica scorre anche mentre non la ha. Togliere e riapplicare la fonte non accorcia mai una ricarica (D97). — test: `test_d96_d98.py::test_d97_a_cooldown_survives_losing_the_status_that_grants_the_ability`, `test_d96_d98.py::test_d97_the_spent_uses_stay_too`

## Non deciso

- **Sintesi di due rami** (D99): la regola è decisa come contratto; nel programma ci sono i più genitori, non la richiesta di sintesi.

## Da fare nel programma

- Niente, per ora.

## Regole senza test

- Abilità passive e attive non hanno grado né percentuale; crescono solo skill, incantesimi e miracoli (D2, D87).
- I cicli si ripetono senza numero massimo (D2).
- Lo stesso concetto si descrive in più modi, e il sistema non ne impone uno (D119).
- Sintesi di due rami: proposta solo con due rami a X, decisa dal Master, grado di partenza uguale alla somma dei due rami (D99) — solo lo schema dei più genitori è provato.
