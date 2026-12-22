# Miracoli

Le regole dei miracoli, degli dei e della Fede così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/`.

Fuori da questo file: che cos'è un'abilità, istanza, gradi, cicli, specializzazioni e varianti → abilità; fonti e concessioni → fonti e concessioni; righe di modificatore, ordine, tetti, tipi di danno e resistenze → modificatori; progresso e riapprendere → scambio di progresso; proposte e decisioni → richieste.

## Che cos'è un miracolo

- Un miracolo è strutturalmente un incantesimo: definizione del catalogo, istanza del personaggio, cicli fino a X, specializzazioni, stessa meccanica. Le differenze sono due: lo concede il dio, e la sua potenza dipende dalla Fede di chi lo invoca e dal suo grado (D16, D67). Vedi abilità. — test: `test_passo7a.py::test_a_miracle_always_has_its_god_and_only_it_has_power`
- La definizione di un miracolo punta al suo dio per id. Un miracolo ha sempre il suo dio, e solo un miracolo ha un dio (D16). — test: `test_passo7a.py::test_a_miracle_always_has_its_god_and_only_it_has_power`
- Il nome è unico fra i miracoli, anche di dei diversi; un miracolo e un incantesimo possono chiamarsi uguale (D34). Vedi abilità. — test: `test_passo7a.py::test_names_are_unique_inside_the_same_kind`
- La Fede non è un costo e non è un requisito: nessuna Fede minima, nessun favore minimo, nessuna classe («chierico») serve per avere o invocare un miracolo (D16). — test: `test_forge.py::test_miracle_rules`, `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`

## Dei e domini

- Il dio è una voce del catalogo, con un id. Miracoli e favore lo raggiungono per id, mai per nome (D16). — test: `test_editor_catalogo.py::test_renaming_a_god_or_a_domain_keeps_what_was_saved`
- Il dominio divino è il contraltare divino della sfera: l'aspetto della realtà che appartiene a una divinità invece che alla magia. Luce e Ombra sono domini, non sfere (D41). — test: `test_editor_catalogo.py::test_domains_and_gods_editor`
- Il dominio è una voce del catalogo, e ogni dio punta al suo per id (D41). — test: `test_editor_catalogo.py::test_domains_and_gods_editor`
- I domini sono un albero, come le sfere: un dominio può derivare da un altro. Ogni dominio è di un dio solo e ogni dio ha il suo (D152). — test: `test_d152.py::test_the_database_enforces_one_domain_per_god_and_a_real_parent`, `test_d152.py::test_every_starting_god_has_its_own_domain_found_by_key`
- Seed: «Luce» è il dominio di Luxor, «Ombra» quello di Umbranis. Gli altri dei sono loro figli, con domini derivati: Solaria «Sole», Verdania «Natura», Ferrum «Forgia» (da Luce); Morteus «Morte», Tempestus «Tempesta», Venenum «Sussurro» (da Ombra). Sono valori di partenza: il Master li rinomina (D152). — test: `test_d152.py::test_every_starting_god_has_its_own_domain_found_by_key`, `test_d152.py::test_the_seed_and_the_revisions_give_the_same_tree`
- Vale la derivazione: il danno di un dominio derivato è anche danno del suo genitore. Il danno del Sole è anche Luce: una resistenza alla Luce lo riduce, una all'Ombra no (D41, D152). Vedi modificatori. — test: `test_d152.py::test_sun_damage_is_light_damage_and_a_shadow_resistance_does_not_cover_it`
- Un danno di un miracolo che non indica un tipo prende il dominio del suo dio, scritto quando si salva (D41, D200). Vale anche per il danno che una variante aggiunge. — test: `test_passo7d.py::test_miracle_damage_without_a_type_takes_the_god_domain`, `test_pacchetto_c.py::test_a_miracle_variant_is_a_source_and_its_damage_type_is_chosen_among_the_god_types`
- I miracoli sono esclusivi di un dio; dei diversi hanno miracoli simili, che fanno la stessa cosa per vie diverse (D209). **Contratto**: un legame fra miracoli analoghi di dei diversi, per cui cambiando il dio il miracolo diventerà il suo analogo dell'altro dio. Fino ad allora cambiare il dio di un miracolo con uno che non ammette il suo tipo di danno è rifiutato (scelta 3481). — test: nessuno
- Tutto punta per id: rinominare un dio o un dominio non cambia ciò che è stato salvato (D16, D41). — test: `test_editor_catalogo.py::test_renaming_a_god_or_a_domain_keeps_what_was_saved`
- Un dominio è un tipo di danno come una sfera o uno status: resistenze e vulnerabilità vi puntano con lo stesso riferimento (D41). Vedi modificatori. — test: `test_editor_catalogo.py::test_domains_and_gods_editor`
- È originario il dio il cui dominio non deriva da nessuno: lo dice l'albero dei domini, il dio non ha un campo per dirlo (D155). — test: `test_d153_d158.py::test_gods_have_no_original_flag_the_domain_tree_says_it`, `test_d153_d158.py::test_revision_0048_goes_back_and_forth`
- Un dio nuovo nasce con un dominio suo. Il nome del dominio è obbligatorio: senza, il dio non si salva; non c'è un nome di partenza (D152, D158). — test: `test_d153_d158.py::test_without_the_name_of_its_domain_a_god_is_not_saved`, `test_d152.py::test_a_new_god_is_born_with_its_own_domain_derived_from_light`
- Il dominio di un dio nuovo deriva da «Luce» se c'è e non è archiviata; altrimenti da un altro dominio radice (senza genitore) non archiviato. Il Master ne cambia il nome e da quale dominio deriva (D152, D157). — test: `test_d153_d158.py::test_a_new_god_derives_from_light_or_else_from_another_root`, `test_d152.py::test_the_master_changes_the_parent_and_the_name_of_a_domain`
- Il dominio di un dio non si toglie (D141, D152). — test: `test_d152.py::test_the_domain_of_a_god_cannot_be_removed_or_swapped`
- Dio e dominio si archiviano e si ripristinano separatamente. Archiviando o ripristinando l'uno, l'editor avvisa e propone di fare lo stesso con l'altro; decide il Master (D156). — test: `test_d153_d158.py::test_god_and_domain_are_archived_separately`, `frontend/tests/d155_d156.test.ts`
- Il dio è una fonte: concede miracoli, abilità e status a chi gli è devoto. La devozione la assegna il Master, a un PG o a un PNG, anche per più dei (D16, D137). Vedi fonti e concessioni, «Dei e devozione». — test: `test_d137.py::test_a_bound_grant_of_a_god_comes_with_devotion_and_goes_with_it`, `test_d137.py::test_two_gods_at_once_each_give_their_grants`, `test_d137.py::test_an_npc_can_be_devoted_and_receives_the_grants`
- Il rapporto con il dio è un contesto facoltativo che il Master può annotare quando concede qualcosa a un miracolo; non è una formula e non entra in nessun calcolo (D2, D16). — test: `test_passo7b.py::test_a_miracle_variant_is_granted_only_by_a_master`
- Il tipo di danno di un miracolo, e degli effetti che le sue varianti aggiungono, si sceglie quando lo si scrive e resta quello. Si sceglie solo fra i tipi di sistema, le sfere, il dominio del dio e tutto il ramo che ne deriva; non i domini fratelli né i loro rami (D41, D200). Cambiare il dio non cambia il tipo scritto; un dio che non lo ammette è rifiutato. — test: `test_pacchetto_c.py::test_a_miracle_damage_type_is_chosen_among_the_god_types_and_stays_written`, `test_pacchetto_c.py::test_a_miracle_variant_is_a_source_and_its_damage_type_is_chosen_among_the_god_types`

## La Fede

- La Fede è una statistica emergente del catalogo con il flag `fede`. Si possiede, non si spende (D9, D16). — test: `test_statistiche.py::test_new_luck_and_faith_stats_are_born_with_their_flag`
- La Fede la sblocca il dio, e la dà il Master. Un miracolo che dipende dalla Fede, con la Fede a 0, lo dice sulla scheda: la potenza resta quella di base, e la Fede la sblocca il dio (D557). — test: `pgAbilita.test.ts` («D557: con la Fede a 0 il miracolo dice chi la sblocca»)
- Il programma la riconosce dal flag, mai dal codice o dal nome: una statistica «Devozione» con il flag è la Fede, una «Fede» senza flag no (D9, D16). — test: `test_passo7d.py::test_power_formula`, `test_statistiche.py::test_one_lookup_for_emergent_stats`
- La Fede che conta è quella di chi invoca il miracolo. Chi non ha la Fede ha Fede 0 (D16). — test: `test_passo7d.py::test_power_formula`, `test_passo7c.py::test_miracle_power_reaches_the_engine_from_the_catalog`
- La Fede è un totale come le altre statistiche: i modificatori la cambiano, e con lei la potenza. «−10% a tutte le statistiche» e la debolezza della morte abbassano anche la Fede (D9, D72). Vedi modificatori. — test: `test_passo8.py::test_miracle_power_goes_through_the_single_function`
- Nella potenza di un miracolo la Fede conta tutta, compresa quella data dagli oggetti: è il totale della statistica, con la colonna «Oggetti», come per ogni altra (D140). Vedi [oggetti](oggetti.md). — test: `test_oggetti_b.py::test_an_item_with_faith_raises_the_miracle_power`
- La Fede determina la potenza dei miracoli. Le formule degli incantesimi non hanno la scala della Fede (D16, D27). — test: `test_passo7d.py::test_power_base_only_in_miracles_and_needs_both_numbers`
- Anche un'abilità che non è un miracolo può leggere la Fede di chi la usa nella formula di un effetto, come ogni altra statistica (D193). Vedi abilità. — test: `test_pacchetto_c.py::test_a_formula_reads_a_stat_of_the_user_by_id_with_a_coefficient`

## La potenza

### La formula

- `potenza = (1 + c × (grado − 1)) × (a + b × Fede)` (D16, D67). — test: `test_d61_d73.py::test_miracle_power_formula_with_the_grade`
- `a` è ciò che il miracolo fa senza Fede, `b` quanto aggiunge ogni punto di Fede, `c` quanto conta il grado (D16, D67). — test: `test_d61_d73.py::test_miracle_power_formula_with_the_grade`
- `a`, `b` e `c` appartengono alla definizione del miracolo, una terna per miracolo, e si decidono alla creazione (D16, D67). — test: `test_d61_d73.py::test_the_third_coefficient_lives_on_the_miracle_and_the_editor_previews_by_grade`
- `a` e `b` non hanno valori predefiniti né preset. «Standardizzato» (a alto, b basso) e «speciale» (a basso, b alto) sono conseguenze dei valori, non categorie (D16). — test: `test_passo7a.py::test_a_miracle_always_has_its_god_and_only_it_has_power`, `test_passo7d.py::test_power_formula`
- Per `c` l'editor propone 1: grado I → ×1, grado X → ×10. Con `c = 0` il grado non conta (D67). — test: `test_d61_d73.py::test_miracle_power_formula_with_the_grade`, `test_d61_d73.py::test_the_third_coefficient_lives_on_the_miracle_and_the_editor_previews_by_grade`
- Senza Fede la potenza è `a` al grado I. Nessun tetto (D16, D67). — test: `test_passo7d.py::test_power_formula`, `test_d61_d73.py::test_miracle_power_formula_with_the_grade`
- Valori di prova scritti nel test: grado I e Fede 0 → `a`; Fede 1.000 con `a = 50`, `b = 0,1` → 150 al grado I; grado X, Fede 1.000, `a = 50`, `b = 0,1`, `c = 1` → 1.500 (D16, D67). — test: `test_passo7d.py::test_power_formula`, `test_d61_d73.py::test_miracle_power_formula_with_the_grade`
- Il grado è quello con cui il miracolo viene usato: il grado del nodo padroneggiato, che dopo la fusione è la somma (X + X = XX); se non c'è, quello dell'istanza più alta (D67, D100). Vedi abilità. — test: `test_d61_d73.py::test_two_instances_of_a_spell_at_x_are_worth_twenty_and_a_miracle_too`, `test_d61_d73.py::test_engine_multiplies_the_power_by_the_grade_used`
- `a`, `b` e `c` sono valori provvisori da tarare giocando: il Master li cambia dall'editor del miracolo, con effetto immediato su chi lo possiede (D16, D67). — test: `test_passo7d.py::test_sheet_shows_the_power_with_the_bearer_faith`, `test_d61_d73.py::test_the_third_coefficient_lives_on_the_miracle_and_the_editor_previews_by_grade`
- L'editor mostra un'anteprima della potenza per alcuni valori di Fede (0, 100, 500, 1.000) e per grado (D16, D67). — test: `test_d61_d73.py::test_the_third_coefficient_lives_on_the_miracle_and_the_editor_previews_by_grade`, `test_passo7d.py::test_player_forge_wizard_sends_a_miracle_request`
- La scheda mostra la potenza di ogni miracolo con la Fede e il grado di chi lo possiede (D16, D67). — test: `test_passo7d.py::test_sheet_shows_the_power_with_the_bearer_faith`

### La base `potenza` nella meccanica

- Ogni effetto numerico di un miracolo può usare la base `potenza` con una percentuale; gli effetti che non la usano hanno un valore fisso. In un miracolo con più effetti, ognuno sceglie quanta parte della potenza usa (D27). — test: `test_passo7d.py::test_engine_uses_power_and_nothing_else`
- La base `potenza` è ammessa solo nei miracoli. Non la usa nemmeno l'abilità passiva concessa dalla specializzazione di un miracolo: quella agisce sulla potenza con i modificatori (D27, D112). — test: `test_passo7d.py::test_power_base_only_in_miracles_and_needs_both_numbers`
- Un miracolo che usa la base `potenza` non si salva senza `a` e `b`: nessun numero si inventa (D16). — test: `test_passo7d.py::test_power_base_only_in_miracles_and_needs_both_numbers`, `test_passo7d.py::test_forge_miracle_has_no_requirements_and_saves_a_and_b`
- Nessun moltiplicatore generico di chi invoca: un miracolo non usa il moltiplicatore magico o fisico né le basi «incantesimo» e «arma» (D27). — test: `test_passo7d.py::test_power_base_only_in_miracles_and_needs_both_numbers`, `test_passo7d.py::test_engine_uses_power_and_nothing_else`, `test_forge.py::test_spell_and_miracle_assignment`
- La Fede scala solo ciò che usa la base `potenza`: durate e conteggi («Azione extra» +1) restano numeri fissi (D27). — test: `test_passo7d.py::test_counts_do_not_scale_and_the_old_multiplier_is_gone`
- I modificatori del bersaglio (resistenze, difese) si applicano come per ogni altro effetto (D27). Vedi modificatori. — test: `test_regole_miracoli.py::test_target_resistances_apply_to_a_miracle_as_to_any_other_effect`
- Un modello della Forgia convertito in miracolo non cambia effetto: il valore principale `V` diventa `a = V`, `b = V / 100`, effetto al 100%; ogni altro valore `Vi` diventa la percentuale `Vi / V`; durate e conteggi restano fissi (D27). — test: `test_passo7d.py::test_template_conversion_keeps_the_effect`

### Modificatori e favore del dio

- Abilità passive (anche concesse da specializzazioni e titoli) e status agiscono sulla potenza con `imposta`, `somma` e `aumenta`, dalla stessa funzione unica di ogni modificatore (D17, D27, D33). Righe e ordine: vedi modificatori. — test: `test_passo8.py::test_miracle_power_goes_through_the_single_function`, `test_passo8.py::test_engine_power_uses_the_single_function`
- I modificatori della potenza agiscono dopo il fattore del grado, sul risultato di `(1 + c × (grado − 1)) × (a + b × Fede)`: un «+50 potenza» vale +50 a ogni grado (D27, D67, D142). — test: `test_d61_d73.py::test_miracle_power_formula_with_the_grade`
- La riga sulla potenza di una passiva vale quando la sua condizione è vera: la passiva concessa dalla specializzazione di un miracolo vale «usando quel miracolo» e tace per gli altri (D112). Vedi abilità. — test: `test_passo8.py::test_miracle_power_goes_through_the_single_function`, `test_passo8.py::test_only_a_passive_carries_modifiers_and_power_is_read_using_the_miracle`
- Il favore del dio non entra nella formula e non si calcola: il dio non «nega» un miracolo da solo. Il decisore può esprimerlo soltanto come modificatore `aumenta` sulla potenza, anche negativo, per esempio con uno status (D16, D27). — test: `test_passo7d.py::test_master_can_raise_or_lower_the_power_with_a_status`, `test_passo7d.py::test_counts_do_not_scale_and_the_old_multiplier_is_gone`
- Il favore è separato dalla devozione: un devoto può avere il dio contro, e un dio concede anche a chi non lo favorisce (D147). Vedi fonti e concessioni. — test: `test_d145_d151.py::test_devotion_and_the_favour_of_the_god_stay_separate`

## Costo

- Il costo di un miracolo si imposta alla creazione: una risorsa qualsiasi del catalogo, o nessuna (D16). — test: `test_passo7d.py::test_forge_miracle_has_no_requirements_and_saves_a_and_b`
- La Fede non è fra le risorse né fra i costi: un costo in Fede viene rifiutato (D16). — test: `test_risorse.py::test_mech_costs_refer_to_catalog_resources_and_fede_is_not_a_cost`
- I modelli dei miracoli della Forgia non hanno un costo predefinito (D16). — test: `test_risorse.py::test_mech_costs_refer_to_catalog_resources_and_fede_is_not_a_cost`
- Costo, ricarica e usi sono proprietà dell'abilità, come per ogni abilità (D16, D73, D86). Vedi abilità. — test: `test_regole_miracoli.py::test_cost_cooldown_and_uses_are_properties_of_a_miracle_too`

## Come un personaggio riceve un miracolo

- Una definizione di miracolo, o una sua variante, entra nel catalogo solo per decisione del Master (D16). — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`, `test_passo7b.py::test_a_miracle_variant_is_granted_only_by_a_master`
- Un giocatore propone un miracolo (preghiera, studio teologico, qualunque via il narrato permetta) con una richiesta di tipo `miracolo`: contiene la bozza, il dio per id, il personaggio e la motivazione narrativa (D16). Vedi richieste. — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`, `test_incanti.py::test_miracle_request`
- Il wizard dei miracoli della Forgia resta aperto ai giocatori, ma produce una richiesta, non una definizione (D16). — test: `test_passo7d.py::test_player_forge_wizard_sends_a_miracle_request`
- Finché la richiesta non è accettata il miracolo non esiste: né nel catalogo né sul personaggio (D16). — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`
- Il decisore accetta, rifiuta o accetta modificato: è il dio a confezionare il miracolo, e può cambiarne dio, nome e numeri (D16). Il terzo esito vale per ogni richiesta: vedi richieste. — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`
- Il sistema non valuta se una via narrativa è legittima: giudica il decisore (D16). — test: nessuno (regola di lavoro)
- Un miracolo arriva anche come ogni abilità: il Master lo dà a mano, o una fonte lo concede a un grado (D80, D81, D137). Vedi fonti e concessioni. — test: `test_passo7d.py::test_sheet_shows_the_power_with_the_bearer_faith`, `test_d137.py::test_a_bound_grant_of_a_god_comes_with_devotion_and_goes_with_it` (il dio concede «Cura» al grado 2)
- Un dio può concedere il miracolo di un altro dio: il miracolo resta del suo dio, e da lui viene il suo tipo di danno (D16, D145). Vedi fonti e concessioni, «Dei e devozione». — test: `test_d145_d151.py::test_a_god_can_grant_the_miracle_of_another_god`

## Varianti e specializzazioni

- Una variante di miracolo la concede solo il Master: è il dio a donarla. Il giocatore non la propone (D1, D16, D32). Che cos'è una variante: vedi abilità. — test: `test_passo7d.py::test_variant_spell_by_player_miracle_only_master_skill_none`, `test_passo7b.py::test_a_miracle_variant_is_granted_only_by_a_master`
- Specializzazione, ciclo, riapprendere e fusione valgono come per ogni abilità che cresce (D16, D62, D100). Vedi abilità e scambio di progresso. — test: `test_d61_d73.py::test_two_instances_of_a_spell_at_x_are_worth_twenty_and_a_miracle_too`
- Un effetto che una variante (o un'altra passiva) aggiunge a un miracolo in uso può avere come base la potenza di quel miracolo: la Fede di chi lo invoca, il grado e i modificatori del miracolo (D199). Solo gli effetti aggiunti all'azione; in un innesco della passiva l'effetto con base potenza vale 0 (D210). — test: `test_pacchetto_c.py::test_an_effect_added_to_a_miracle_in_use_uses_the_power_of_that_miracle`, `test_pacchetto_d.py::test_a_trigger_of_a_passive_has_no_miracle_power`
- La variante di un miracolo è una fonte come ogni variante, anche quando usa la potenza o infligge danno (D113, D199, D200). — test: `test_pacchetto_b.py::test_a_miracle_variant_using_its_power_is_a_source_too`
- Il controllo dei tipi di danno del dio vale per ciò che la variante scrive. Se il Master le fa concedere un'abilità già nel catalogo, è una sua scelta e non si ricontrolla (D211). — test: `test_pacchetto_d.py::test_a_variant_granting_a_catalog_ability_is_not_checked_against_the_god`

## Dati di partenza

- «Focus divino»: il Simbolo Sacro indossato (in mano secondaria) dà +10% alla potenza di ogni miracolo di chi lo tiene, con una riga sulla potenza della passiva «Simbolo Sacro»; il numero è un seme provvisorio che il Master cambia (D26, D521). — test: `test_risposte_10_12.py::test_d521_il_simbolo_sacro_da_potenza_ai_miracoli_di_chi_lo_tiene`

- «Cura» è il miracolo di partenza: lo concede Luxor, e dal suo dominio viene il tipo di danno. Una cura pari al 100% della potenza, con `a = 50`, `b = 0,1`, `c = 1`, valori provvisori (D16, D26, D61, D67). — test: `test_d61_d73.py::test_cura_is_a_miracle_of_luxor`, `test_passo7d.py::test_cura_seed_is_created_the_moment_its_god_is_chosen`

## Non deciso

- **Miracoli analoghi** (D209): il legame fra miracoli analoghi di dei diversi è un contratto; chi assegna i legami (il Master o un assistente) si decide dopo. Nel programma non c'è.

## Da fare nel programma

- Niente, per ora.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Regola di lavoro

- Il sistema non valuta se una via narrativa per un miracolo è legittima: giudica il decisore (D16).
