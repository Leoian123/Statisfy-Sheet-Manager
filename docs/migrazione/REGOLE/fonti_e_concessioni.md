# Fonti e concessioni

Le regole delle fonti e delle concessioni così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/`.

Fuori da questo file: che cosa fa un'abilità, specializzazioni e varianti come nascono → abilità; che cosa fa uno status, consegne alla riapplicazione → status; righe di modificatore, ordine, tetti → modificatori; progresso, insight, prestito, blocco, istanze separate → scambio di progresso; potenza dei miracoli e dei → miracoli; che cosa fa un oggetto, quando vale ciò che concede, oggetti concessi → [oggetti](oggetti.md); punti talento, mercato, evoluzione → talenti; proposte e decisioni → richieste; durate → tempo e durate.

## Che cos'è una fonte

- Una fonte è ciò che dà qualcosa al personaggio: classe, razza, titolo, talento, specializzazione, variante, status, dio, oggetto, dotazione, e fuori dal catalogo una missione aperta o una sola sua partecipazione (D112, D113, D137, D164, D264, D273, D527). — test: `test_d80_d82.py::test_one_module_writes_the_grants_and_no_source_carries_modifiers`
- Agiscono abilità passive, abilità attive e status; classe, razza, titolo, talento, specializzazione, variante, dio e oggetto concedono soltanto (D113, D137, D164). Lo status fa le due cose: vedi status. — test: `test_d80_d82.py::test_one_module_writes_the_grants_and_no_source_carries_modifiers`, `test_d137.py::test_a_god_is_a_source_like_the_others_and_carries_no_direct_modifiers`
- Ogni variazione che un personaggio riceve ha una fonte e un'abilità del catalogo di riferimento: la fonte **concede** quell'abilità (D112). — test: `test_d112_b.py::test_a_specialization_grants_a_catalog_ability_and_closes_the_cycle`
- Una fonte dà solo ciò che concede. Nessuna regola deduce abilità, sfere o gradi da una classe, da un titolo o da un nome: chi diventa «Discendente di Brombran, arcimago» non sa per questo la magia (D80). — test: `test_d83.py::test_the_question_is_about_abilities_never_classes_or_names`, `test_passo10.py::test_no_talent_is_recognised_by_name`
- Classi, razze, titoli e talenti sono voci di un catalogo aperto, con un id. Bastano id e nome: un campo vuoto vuol dire «non ancora definito», e la voce abbozzata funziona (D6). — test: `test_passo10.py::test_talent_catalog_crud_by_id`, `test_passo11.py::test_class_catalog_crud_tree_and_rarity`
- Il Master crea una voce nel punto in cui gli serve: il campo cerca fra nomi e altri nomi, e se non la trova nasce un abbozzo (D6). — test: `test_passo11.py::test_creating_on_the_fly_searches_first_then_makes_a_draft`
- Solo il Master crea; un giocatore sceglie o propone, e la proposta aspetta la decisione (D6). Si propone ogni voce del catalogo con la stessa richiesta. Vedi richieste. — test: `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies`, `test_pacchetto_b.py::test_every_catalog_entry_type_is_proposed_with_the_same_request`
- **La Forgia** chiede solo il nome, come il Catalogo: i wizard Classe, Razza e Titolo obbligano solo il nome (D6, D357). — test: `test_d357_d360.py::test_d357_la_forgia_chiede_solo_il_nome`
- Nella Forgia ciò che ha un pezzo vero ci va, per id: l'abilità iniziale e l'equipaggiamento di una classe, i talenti razziali e le lingue di una razza, l'abilità di un titolo sono **concessioni** della voce che nasce; il tipo «base» la rende sceglibile alla creazione. Ciò che non ha un pezzo resta nella descrizione (D357). — test: `test_d357_d360.py::test_d357_l_abilita_iniziale_di_una_classe_e_una_concessione`, `test_d357_d360.py::test_d357_talenti_razziali_lingue_e_abilita_di_un_titolo_sono_concessioni`, `test_d357_d360.py::test_d357_una_bozza_di_prima_con_il_testo_si_salva_ancora`
- **Da completare**: il Master ha un elenco solo di ciò che aspetta, di ogni tipo: gli abbozzi, le maledizioni con bonus e malus ancora scritti nella descrizione e senza i loro pezzi (D343), gli esemplari con le passive ancora scritte e senza una passiva loro (D349). Ogni riga apre la voce nel suo editor; è un promemoria, non un blocco (D6, D360). — test: `test_d357_d360.py::test_d360_da_completare_raccoglie_gli_abbozzi_di_ogni_tipo`, `test_d357_d360.py::test_d360_maledizioni_ed_esemplari_che_aspettano_i_pezzi`, `test_d357_d360.py::test_d360_solo_il_master`, `forgia_d357.test.ts`
- Completare una definizione vale subito per chi la possiede: tutto punta per id (D6). — test: `test_passo9.py::test_changing_trait_grants_realigns_every_holder`, `test_passo7c.py::test_ability_changes_in_the_catalog_reach_an_open_battle`
- Cambiare una fonte vale per tutti: una concessione aggiunta a una fonte vale per chiunque abbia quella fonte, anche per chi la aveva già. Una vincolata vale subito; una non vincolata si consegna subito a chi ha già la fonte (D6, D80, D135). — test: `test_passo9.py::test_an_endowment_comes_once_and_stays`, `test_d137.py::test_a_grant_added_later_to_a_god_reaches_existing_devotees`, `test_d113_c.py::test_an_unbound_row_added_to_a_held_source_is_delivered_at_once_and_a_bound_one_follows_the_source`, `test_passo9.py::test_changing_trait_grants_realigns_every_holder`
- Un premio per un solo personaggio non si scrive sulla fonte: il Master lo dà a quel personaggio direttamente (D135). — test: nessuno (regola di lavoro)
- Un oggetto concede come ogni fonte, e ogni sua concessione dichiara se vale mentre è indossato o mentre è posseduto (D164). Vedi [oggetti](oggetti.md). — test: `test_oggetti_b.py::test_a_bound_grant_while_worn_comes_and_goes_with_wearing`, `test_oggetti_b.py::test_a_grant_while_possessed_holds_from_the_bag_with_a_warning`
- Una fonte può concedere oggetti: una concessione non vincolata, consegnata una volta quando si riceve la fonte, con la quantità. L'equipaggiamento iniziale di una classe è una concessione di oggetti (D80, D170). Vedi [oggetti](oggetti.md). — test: `test_oggetti_b.py::test_a_source_grants_items_once_with_quantity_never_bound`, `test_oggetti_b.py::test_creation_delivers_the_class_starting_equipment`

## Anatomia di una fonte

- Titolo, classe, razza, talento, dio e oggetto hanno: nome e descrizione; **«Statistiche che dà»**; abilità passive concesse (zero o più); abilità attive concesse (zero o più) (D113, D137, D164). — test: `test_d113_c.py::test_the_four_sources_write_and_read_their_stat_list`, `test_d137.py::test_a_bound_grant_of_a_god_comes_with_devotion_and_goes_with_it`, `test_oggetti_b.py::test_stat_rows_and_armour_defence_through_existing_pieces`
- «Statistiche che dà» è una lista di righe: statistica del catalogo per id, valore. Sono solo bonus fissi, senza condizioni (D113). Ogni riga è un bonus fisso alla statistica: vedi modificatori (D25). — test: `test_d113_c.py::test_the_four_sources_write_and_read_their_stat_list`
- Una riga della lista non è un'abilità: scriverla non crea nessuna passiva (D113). — test: `test_d113_c.py::test_the_four_sources_write_and_read_their_stat_list`
- Tutto ciò che ha una condizione, un innesco o modifica qualcosa che non è una statistica è un'abilità passiva concessa, con un id e un nome come ogni abilità (D82, D113). — test: `test_passo9.py::test_trait_grants_exist_while_the_title_is_held`
- Una fonte non porta nessun altro modificatore diretto (D82, D113). — test: `test_d113_c.py::test_a_status_has_no_stat_list_and_modifiers_on_a_source_point_to_it`, `test_d80_d82.py::test_one_module_writes_the_grants_and_no_source_carries_modifiers`
- Le fonti non hanno flag di comportamento. «Incantatore» è un'abilità passiva con il flag `incantatore` che la classe Mago concede, vincolata: le sue specializzazioni la ereditano e cambiando classe si perde, mentre ciò che si è imparato resta (D83, D527). La domanda del motore è sulle abilità possedute. Vedi abilità. — test: `test_d83.py::test_sources_refuse_behaviour_flags`, `test_d83.py::test_mage_grants_the_caster_passive_and_it_is_a_catalog_ability`, `test_d527_b.py::test_incantatore_si_eredita_e_si_perde_cambiando_classe`
- Un dato che dice come la voce si mostra o si propone nel catalogo resta sulla voce (rarità, «si sceglie alla creazione»); un dato che dice che cosa succede a chi la possiede è una concessione (D83). — test: `test_d83.py::test_creation_choice_is_a_property_of_the_class`
- Ogni bonus è tracciabile: sta sotto la fonte che lo dà e la spiegazione di un numero lo nomina con la sua fonte (D82). — test: `test_d113_c.py::test_the_explanation_names_the_title_and_the_titles_column_counts_it`, `test_passo11.py::test_what_a_class_gives_bound_and_unbound`
- Nell'editor di una fonte, scrivere un bonus può creare la passiva e la concessione in un solo gesto; nel modello esiste solo la passiva (D82). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`
- Ciò che una fonte dà si scrive anche dove il Master la incontra (la scheda, per talenti e razza; l'editor dell'oggetto) e si salva sulla definizione, vincolato: vale subito per tutti quelli che la hanno, PG e PNG (D548, D549). — test: `test_d548.py::test_d548_cambiare_il_talento_vale_per_chi_lo_ha_gia_pg_e_png`
- Una resistenza è un effetto come un altro: dall'editor nasce la passiva con il comportamento «resistenza» e il tipo di danno come dato, e la percentuale è l'intensità della concessione (D549, D112, D121). Vale per una razza come per un oggetto. — test: `test_d549.py::test_d549_una_razza_da_una_resistenza_e_vale_per_chi_e_di_quella_razza`, `test_d549.py::test_d549_un_oggetto_indossato_da_una_resistenza`
- Uno status non ha la lista «Statistiche che dà»: agisce in proprio con le sue righe, e può concedere abilità (D113). Vedi status. — test: `test_d113_c.py::test_a_status_has_no_stat_list_and_modifiers_on_a_source_point_to_it`
- Specializzazione e variante non hanno effetti propri: fanno riferimento a un'abilità del catalogo e la concedono (D112, D113). Vedi abilità. — test: `test_d112_b.py::test_a_specialization_grants_a_catalog_ability_and_closes_the_cycle`, `test_pacchetto_b.py::test_a_variant_grants_a_catalog_ability_that_another_character_can_receive`

## Le concessioni

- Una concessione lega una fonte a una voce del catalogo, per id, con i suoi parametri (D18). — test: `test_passo9.py::test_an_endowment_comes_once_and_stays`
- Una fonte concede abilità, status e oggetti (D18, D90, D113, D170). — test: `test_passo9.py::test_trait_grants_exist_while_the_title_is_held`, `test_oggetti_b.py::test_a_source_grants_items_once_with_quantity_never_bound`
- Ciò che decide **che cosa fa** sta sull'abilità; ciò che decide **come arriva** al personaggio (grado di partenza, vincolo, limite di consegne) sta sulla concessione (D121). — test: `test_passo9.py::test_an_endowment_comes_once_and_stays`, `test_d88_d90.py::test_the_limit_is_a_field_of_every_grant_and_the_warning_is_only_for_statuses`
- Un'abilità si comporta allo stesso modo qualunque fonte la conceda; quando agisce lo dice la sua condizione, non chi la concede (D112, D121). — test: `test_d112_e.py::test_a_counterattack_granted_by_a_talent_fires_when_hit`, `test_d112_e.py::test_a_title_granting_no_damage_makes_the_holder_take_no_damage`
- Una concessione è un riferimento: cambiare i numeri dell'abilità concessa vale subito per tutti, vincolata o no (D1, D6). — test: `test_passo7c.py::test_ability_changes_in_the_catalog_reach_an_open_battle`
- Il tetto di critico e blocco non guarda la fonte (D116). Vedi modificatori. — test: `test_d80_d82.py::test_cap_modifiers_follow_d17_whoever_grants_them`

- **Un'abilità attiva concessa da un oggetto, o da uno status messo su un oggetto, si usa anche in uno scontro** come ogni altra (D121, D715). — test: `test_d715_la_copia_porta_status.py::test_una_spada_che_concede_terremoto_lo_da_in_combattimento`
- **Ciò che uno status concede può andare a chi ha, indossa o studia l'oggetto su cui lo status è messo**, invece che a chi lo ha addosso (D714). Vedi [oggetti](oggetti.md). — test: `test_d714_status_su_una_copia.py::test_lo_stesso_status_addosso_e_su_una_copia_sono_due_cose`, `::test_una_catena_da_una_copia_arriva_fino_in_fondo`

### Il grado di chi riceve

- **Ogni concessione può valere solo per chi ha un certo grado** in un'abilità: sotto un grado, da un grado in su, o tutti e due. Una sfera si guarda con la skill che è la sua conoscenza (D3, D703). — test: `test_d703_trappole.py::test_la_condizione_sul_grado_vale_per_ogni_fonte_e_segue_il_grado`
- Conta il grado che il personaggio ha di suo, non quello che una fonte gli presta; chi non ha l'abilità è a 0 (D703). — test: `test_d703_trappole.py::test_conta_il_grado_suo_e_chi_non_ha_l_abilita_e_a_zero`
- Una vincolata segue il grado: comincia o smette di valere quando cambia. Una non vincolata si guarda quando si consegna (D703). — test: `test_d703_trappole.py::test_la_condizione_sul_grado_vale_per_ogni_fonte_e_segue_il_grado`

### Vincolata o no

- Ogni concessione e ogni riga di «Statistiche che dà» è vincolata alla fonte oppure no. Lo decide chi crea o modifica la fonte, per ognuna: non è una regola del motore (D80, D82, D113). — test: `test_passo9.py::test_a_grant_changes_between_bound_and_unbound`, `test_d113_c.py::test_a_bound_row_lasts_while_the_title_is_held_and_an_unbound_one_stays`
- Il predefinito è **non vincolata**: è vincolata solo se lo si dichiara (D80, D82). Per le abilità e gli status di un oggetto il predefinito è «vincolata» (D172). — test: `test_passo9.py::test_an_endowment_comes_once_and_stays`
- **Vincolata**: vale solo finché il personaggio ha la fonte. Si calcola in lettura e segue la definizione della fonte: ciò che si aggiunge arriva, ciò che si toglie sparisce (D6, D80). Esempio: i doni di un demone al suo vicario. — test: `test_passo9.py::test_changing_trait_grants_realigns_every_holder`, `test_passo10.py::test_trait_grants_follow_the_talent_and_an_endowment_stays`
- **Non vincolata**: si consegna una volta, quando il personaggio riceve la fonte, e da lì è sua; resta anche se la fonte se ne va. Esempio: ciò che un guerriero ha imparato (D6, D80). — test: `test_passo9.py::test_an_endowment_comes_once_and_stays`, `test_d113_c.py::test_a_bound_row_lasts_while_the_title_is_held_and_an_unbound_one_stays`
- Non ci sono categorie di concessioni con regole diverse: «tratto» e «dotazione» dicono solo se la cosa è legata alla fonte o consegnata una volta (D80, D82). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`
- Il Master può dare o togliere a mano qualsiasi cosa che non sia vincolata (D80, D136). — test: `test_d81.py::test_giving_a_granted_skill_makes_it_personal_beside_the_grant`, `test_regole_fonti.py::test_the_master_removes_by_hand_whatever_is_not_bound`
- Un'abilità vincolata va e viene con la sua fonte: il Master non la toglie a mano lasciando la fonte. Per toglierla toglie la fonte o cambia la concessione sulla fonte (D135, D136). — test: `test_passo9.py::test_trait_grants_exist_while_the_title_is_held`, `test_d137.py::test_a_bound_ability_from_a_god_cannot_be_removed_by_hand_while_devoted`

### Quando la fonte si perde o si riprende

- Persa la fonte, le sue concessioni vincolate smettono di valere. Non si cancellano: si calcolano in lettura, e tornano se il personaggio riprende la fonte (D80, D81). — test: `test_passo9.py::test_a_grant_changes_between_bound_and_unbound`, `test_d81.py::test_class_change_ends_bound_grants_and_coming_back_restores_them`
- Ciò che il personaggio ha sviluppato (abilità, gradi, cicli, specializzazioni) e ciò che gli è già stato consegnato resta. Nessuna rimozione automatica: il Master toglie a mano ciò che non ha più senso (D80, D81). — test: `test_d81.py::test_unbound_grants_are_untouched_and_a_passive_is_never_doubled`
- Un'abilità attiva o passiva vincolata se ne va con la fonte, senza residui di progresso: non ha grado né percentuale (D87). La sua ricarica e gli usi spesi restano al personaggio (D97): vedi abilità. — test: `test_passo9.py::test_trait_grants_exist_while_the_title_is_held`, `test_d96_d98.py::test_d97_a_cooldown_survives_losing_the_status_that_grants_the_ability`
- Una skill, un incantesimo o un miracolo vincolato lascia al personaggio il progresso maturato da sé, sulla sua istanza personale (D81, D89). Vedi «Livello concesso e istanza personale». — test: `test_d81.py::test_source_lost_with_any_progress_keeps_the_personal_instance_and_its_history`
- Un bonus non vincolato consegnato da un titolo resta nel totale della statistica, ma non conta più fra i titoli: il contributo dei titoli è quello dei titoli posseduti (D21, D80). — test: `test_d113_c.py::test_a_bound_row_lasts_while_the_title_is_held_and_an_unbound_one_stays`

### Livello concesso e istanza personale

Qui solo il lato della concessione; come matura il progresso: vedi scambio di progresso.

- Una skill, un incantesimo o un miracolo si concede a un grado, scritto sulla concessione (D81, D121). — test: `test_passo9.py::test_an_endowment_comes_once_and_stays`
- Livello concesso e progresso personale sono due dati distinti: il livello concesso è della fonte, l'istanza personale è del personaggio (D81). — test: `test_d81.py::test_first_use_of_a_granted_ability_creates_the_personal_instance_at_zero`
- Finché la concessione vale l'abilità si usa al livello concesso; se il personaggio l'ha già più alta per conto suo usa il proprio grado. Una concessione non abbassa mai un'abilità (D81, D88). — test: `test_passo9.py::test_changing_trait_grants_realigns_every_holder`, `test_d88_d90.py::test_a_grant_never_lowers_and_a_bound_grant_gives_insight_when_the_source_arrives`
- Al primo uso di un'abilità concessa nasce l'istanza personale del personaggio, che raccoglie lo storico d'uso (D81). — test: `test_d81.py::test_first_use_of_a_granted_ability_creates_the_personal_instance_at_zero`
- Il progresso dato dal Master va sull'istanza personale, mai sul livello concesso (D89). Vedi scambio di progresso. — test: `test_d81.py::test_the_master_raises_the_personal_instance_not_the_granted_level`
- Finita la concessione, l'istanza personale nata durante il prestito si toglie con il suo storico se è ancora al grado I, 0%; resta se contiene un qualsiasi progresso dato dal Master. Un'abilità che il personaggio aveva già non si toglie mai (D89). — test: `test_d88_d90.py::test_the_loan_born_instance_goes_only_if_still_at_grade_i_zero`, `test_d81.py::test_source_lost_with_no_progress_removes_the_personal_instance_and_its_history`
- Un livello concesso non chiude cicli e non porta specializzazioni né varianti (D89). Vedi abilità. — test: `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance`
- Ricevere un'abilità che si ha già, più in alto o più in basso, dà un insight o una salita, e si può scegliere di tenere separate le istanze (D88, D91, D103). Vedi scambio di progresso.

### Occasione e consegne

- Una concessione vincolata consuma la sua occasione la prima volta che vale per il personaggio, qualunque beneficio dia: insight se l'abilità era più alta, prestito se era più bassa o assente (D95, D102). — test: `test_d91_d95.py::test_a_bound_grant_gives_insight_at_the_first_arrival_whatever_the_source`, `test_d102_d104.py::test_d102_a_loan_spends_the_occasion_no_insight_when_the_class_is_taken_again`
- Di norma la prima volta è l'arrivo della fonte. Se il Master aggiunge una concessione vincolata a una fonte che il personaggio ha già, la prima volta è quel momento (D95). — test: `test_d91_d95.py::test_a_bound_grant_added_later_gives_insight_once_and_never_again`
- Lasciare e riprendere la fonte non riapre l'occasione, anche se nel frattempo il personaggio ha superato il grado concesso o ha imparato l'abilità: è la stessa relazione che continua (D95, D102). — test: `test_d102_d104.py::test_d102_an_insight_spends_the_occasion_and_taking_the_class_again_gives_nothing`, `test_d102_d104.py::test_d102_the_occasion_is_spent_even_if_the_ability_is_learned_while_the_source_is_away`
- Il programma ricorda, per personaggio e per concessione, che l'occasione è stata usata (D95). — test: `test_d91_d95.py::test_a_bound_grant_added_later_gives_insight_once_and_never_again`
- Ogni concessione può dichiarare un limite di consegne per personaggio; raggiunto il limite, la fonte non consegna più quella cosa. Vuoto vuol dire «senza limite», non zero (D90, D121). — test: `test_d88_d90.py::test_the_limit_is_a_field_of_every_grant_and_the_warning_is_only_for_statuses`, `test_d88_d90.py::test_trance_delivers_once_and_then_neither_delivery_nor_insight`
- Il programma conta le consegne ricevute da ciascun personaggio per ciascuna concessione (D90). — test: `test_d88_d90.py::test_trance_delivers_once_and_then_neither_delivery_nor_insight`
- Uno status riapplicato consegna di nuovo, salvo il limite; l'editor avvisa per uno status senza limite (D90). Vedi status.
- Lo status che una concessione non vincolata consegna arriva come ogni applicazione, a mano o in scontro: agiscono le passive del portatore (l'immunità, «rivelato»…) e valgono le regole degli status (si somma a quello che ha già, regola di ramo, soglia, combinazioni) (D202). — test: `test_pacchetto_d.py::test_a_status_given_by_a_grant_takes_the_same_path_as_a_fight`
- Un oggetto invece consegna una non vincolata una volta sola per definizione, e l'editor propone «vincolata» per le sue concessioni (D172, D173). Il limite di consegne che la concessione dichiara resta quello; senza, per un oggetto vale 1. Vedi [oggetti](oggetti.md). — test: `test_oggetti_d.py::test_an_unbound_item_grant_is_delivered_once_per_definition`, `test_oggetti_d.py::test_an_item_proposes_bound_grants_of_abilities_and_status_but_never_of_items`

## Le fonti una per una

### Classi

- Una classe è una voce del catalogo con una madre facoltativa e una rarità facoltativa: lo stesso albero di skill e status (D18). — test: `test_passo11.py::test_class_catalog_crud_tree_and_rarity`
- Il personaggio ha un elenco di classi acquisite, ognuna per id con il livello a cui l'ha ottenuta; la classe attuale è l'ultima (D18). — test: `test_passo11.py::test_a_character_has_a_list_of_classes_and_the_last_is_current`
- Anche un PNG ha classi, con le stesse regole di un PG (l'elenco, l'attuale, ciò che dà ai numeri e concede, le vincolate della madre); il Master le dà, ne corregge il livello e le toglie dall'archivio dei PNG (D282). Lo stesso per un esemplare di creatura (D522). — test: `test_d522_portatore.py::test_un_esemplare_ha_classe_titolo_talento_devozione_e_statistiche`, `test_d282.py::test_d282_un_png_riceve_una_classe_come_un_pg`, `test_d282.py::test_revisione_0066_avanti_e_indietro`
- Acquisendo una classe si riceve solo ciò che quella classe concede: niente dotazioni della madre, niente di ciò che «un membro tipico» avrebbe. L'assenza dei fondamentali per chi salta la madre è voluta (D80). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`
- Contano le concessioni non vincolate di tutte le classi acquisite, ognuna una volta (D79, D80). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`
- Una concessione vincolata di una classe vale finché la classe attuale è quella classe o una sua specializzazione: un Berserker è ancora un Guerriero (D80). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`, `test_d113_c.py::test_a_class_row_follows_the_current_class_and_its_mothers`
- Una specializzazione di una classe eredita le concessioni vincolate della madre, perché fanno parte di ciò che è; le non vincolate della madre no (D80). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`
- Passando a una classe di un altro albero, le vincolate della classe lasciata smettono di valere; tornano se il personaggio torna a quella classe (D80). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`, `test_d83.py::test_after_a_class_change_the_grant_decides`
- L'equipaggiamento iniziale di una classe è una concessione di oggetti della classe; alla creazione il personaggio lo riceve nella borsa (D170). Vedi [oggetti](oggetti.md). — test: `test_oggetti_b.py::test_creation_delivers_the_class_starting_equipment`, `test_passo11.py::test_starting_catalog_is_the_seed_and_nothing_else`
- Le classi acquisite restano nell'elenco: dicono che cosa il personaggio è stato (D80). — test: `test_passo11.py::test_what_a_class_gives_bound_and_unbound`
- Le abilità iniziali di una classe le crea il Master e le aggiunge a ciò che la classe concede; finché non lo fa la classe non concede nulla (D78). — test: `test_passo11.py::test_starting_catalog_is_the_seed_and_nothing_else`
- Alla creazione si sceglie una classe del catalogo fra quelle segnate «si sceglie alla creazione», e il personaggio nasce con ciò che la classe concede (D80, D83). — test: `test_passo11.py::test_creation_takes_a_catalog_class_by_id`
- Class up (solo contratto): ogni 100 livelli il personaggio sceglie una specializzazione della propria classe, una classe figlia di rarità superiore; non è automatico, alla soglia si apre una richiesta `class_up` (D18). — test: nessuno

### Razze

- Una razza è una voce del catalogo; PG e PNG hanno una razza del catalogo, per id (D6). — test: `test_passo11.py::test_race_is_one_per_bearer_and_its_traits_count`, `test_passo11.py::test_npc_race_is_a_catalog_entry`, `test_d113_c.py::test_an_npc_with_a_race_that_gives_stats`
- Ogni PG nasce umano: ha la razza che il Master segna come razza di partenza, una sola, con ciò che concede. La razza cambia solo in gioco, con la ricompensa di una missione o per mano del Master (D538). — test: `test_0136_razza_di_partenza.py::test_un_pg_nasce_con_la_razza_di_partenza_e_con_cio_che_concede`, `test_0136_razza_di_partenza.py::test_una_missione_cambia_la_razza`
- Un'offerta del Master può dare a un PG una razza, un titolo, un talento, uno status o un'altra voce del catalogo che non è un oggetto; accettando, il PG la riceve come da una ricompensa di missione, tutto o niente (D554). — test: `test_d554.py::test_d554_un_offerta_da_una_razza_e_il_cambio_lascia_storia`, `test_d554.py::test_d554_tutto_o_niente_se_il_dono_non_si_da`, `test_d554.py::test_d554_i_doni_li_offre_il_master_a_un_pg_e_non_sono_oggetti`
- Il destinatario di un'offerta può rimandarla: resta aperta (D554). — test: `test_d554.py::test_d554_rimanda_lascia_l_offerta_aperta`
- Ogni cambio di razza lascia una riga di storia con i nomi di allora; la prima razza di chi non ne ha mai avuta non è un cambio (D554). — test: `test_d554.py::test_d554_il_pg_nuovo_nasce_della_sua_razza_senza_storia`, `test_d554.py::test_d554_togliere_e_ridare_la_razza_sono_cambi`, `d554.test.ts`
- Cambiare razza non toglie ciò che è stato consegnato; le concessioni vincolate della razza lasciata smettono di valere (D81). — test: `test_passo11.py::test_race_is_one_per_bearer_and_its_traits_count`
- Per chi crea una razza: ciò che è natura della razza (caratteristiche fisiche, immunità di stirpe) va dichiarato vincolato; ciò che è bagaglio di chi vi è cresciuto (una lingua, un'abilità appresa) non vincolato. Il predefinito resta «non vincolata» (D81). — test: `test_passo11.py::test_race_is_one_per_bearer_and_its_traits_count`

### Titoli

- Un titolo è una voce del catalogo; concede abilità passive e attive e può dare «Statistiche che dà» (D9, D113). — test: `test_passo9.py::test_title_catalog_crud_by_id`, `test_d113_c.py::test_the_four_sources_write_and_read_their_stat_list`
- Un titolo segnato «unico» ha un solo possessore. Il vincolo vale solo per i titoli (D9, D77). — test: `test_passo9.py::test_a_unique_title_has_one_holder_and_the_database_says_so`
- Anche un PNG, o un esemplare (D522), ha titoli, con le stesse regole di un PG: il Master li dà e li toglie dall'archivio dei PNG, e il motore ne legge le statistiche e le concessioni come per un PG. Un titolo unico resta unico fra PG e PNG insieme (D282). — test: `test_d282.py::test_d282_un_png_riceve_un_titolo_e_ne_ha_le_statistiche`, `test_d282.py::test_d282_un_titolo_unico_resta_unico_fra_pg_e_png`
- Il contributo dei titoli a una statistica si calcola dai titoli posseduti: non si copia mai nelle statistiche (D21). — test: `test_passo9.py::test_the_titles_column_is_computed_from_held_titles`
- Esempio, «Re dei Giochi»: titolo unico, +10 Fortuna, la passiva «Re dei Giochi» e l'attiva «All In», vincolate al titolo: chi perde il titolo le perde (D87, D113). — test: `test_d113_d.py::test_the_seed_catalog_of_re_dei_giochi`, `test_regole_fonti.py::test_the_abilities_of_re_dei_giochi_are_bound_to_the_title`

### Talenti

- Un talento concede come ogni altra fonte, con le stesse regole (D80, D82, D113). — test: `test_passo10.py::test_trait_grants_follow_the_talent_and_an_endowment_stays`, `test_passo10.py::test_a_catalog_talent_brings_what_it_grants_into_a_fight`
- Che cos'è un talento, catalogo, rarità e «Unico», punti talento, mercato ed evoluzione: vedi talenti.

### Specializzazioni, varianti, status

- Una specializzazione concede un'abilità del catalogo; tolta la specializzazione, se ne va ciò che concedeva (D112). Vedi abilità. — test: `test_d112_b.py::test_removing_the_specialization_removes_the_granted_instance`
- Una variante concede un'abilità del catalogo, con un nome suo, che si può dare anche ad altri personaggi; tolta la variante, se ne va ciò che concedeva (D113). Vedi abilità. — test: `test_pacchetto_b.py::test_a_variant_grants_a_catalog_ability_that_another_character_can_receive`, `test_passo7b.py::test_a_particolarita_only_adds_to_the_base`
- Uno status concede abilità per la sua durata, con le regole di ogni concessione (D81, D113). Vedi status. — test: `test_d81.py::test_a_status_grants_an_ability_for_its_duration`, `test_d113_a.py::test_a_status_grants_an_active_and_a_passive_with_the_rules_of_every_grant`

### Oggetti

- Un oggetto concede come ogni fonte; in più ogni concessione e ogni riga di statistica dice se vale mentre l'oggetto è indossato o mentre è posseduto (D164). La stessa abilità da più oggetti è una sola istanza. Vedi [oggetti](oggetti.md). — test: `test_oggetti_b.py::test_the_same_ability_from_two_items_is_one_instance`, `test_oggetti_b.py::test_vale_se_is_only_for_items`

### Dei e devozione

- Il dio è una fonte, come una classe: ha le sue «Statistiche che dà» e le sue concessioni (miracoli, abilità, status), vincolate o no, e nessun modificatore diretto. Si scrivono nella scheda del dio, come per ogni fonte (D16, D82, D113, D137). Vedi miracoli. — test: `test_d137.py::test_a_god_is_a_source_like_the_others_and_carries_no_direct_modifiers`, `test_d137.py::test_a_bound_grant_of_a_god_comes_with_devotion_and_goes_with_it`
- **Devozione**: il Master rende un PG, un PNG o un esemplare (D522) devoto di un dio, come assegna un titolo, e gliela toglie. Solo lui: un giocatore no, e non c'è una richiesta di devozione (D137, D146). — test: `test_d137.py::test_only_the_master_makes_a_character_devoted_and_takes_it_away`, `test_d137.py::test_an_npc_can_be_devoted_and_receives_the_grants`, `test_d145_d151.py::test_only_the_master_manages_gods_and_devotions_and_the_player_only_sees_them`
- Dei e devozioni, anche dei PNG, li gestisce solo il Master. Il giocatore vede a chi è devoto il suo PG, senza poterlo cambiare (D148). — test: `test_d145_d151.py::test_only_the_master_manages_gods_and_devotions_and_the_player_only_sees_them`
- La devozione (ciò che il dio concede) e il favore (la reputazione con il dio) sono due cose distinte: un personaggio può servire un dio con cui ha un rapporto conflittuale, e cambiare l'una non cambia l'altro (D147). — test: `test_d145_d151.py::test_devotion_and_the_favour_of_the_god_stay_separate`
- Un personaggio può essere devoto di più dei, di ognuno una volta; ogni dio dà le sue concessioni (D137). — test: `test_d137.py::test_two_gods_at_once_each_give_their_grants`, `test_d137.py::test_only_the_master_makes_a_character_devoted_and_takes_it_away`
- Finché è devoto il personaggio riceve le concessioni del dio, con le regole di ogni concessione: le vincolate vanno e vengono con la devozione, le non vincolate si consegnano una volta e restano (D80, D137). — test: `test_d137.py::test_a_bound_grant_of_a_god_comes_with_devotion_and_goes_with_it`, `test_d137.py::test_an_unbound_grant_of_a_god_is_delivered_once_and_stays`
- Una concessione aggiunta dopo al dio vale per tutti i devoti; un'abilità vincolata del dio non si toglie a mano finché si è devoti (D135, D136, D137). — test: `test_d137.py::test_a_grant_added_later_to_a_god_reaches_existing_devotees`, `test_d137.py::test_a_bound_ability_from_a_god_cannot_be_removed_by_hand_while_devoted`
- Ciò che un dio concede non ha limiti: anche il miracolo di un altro dio, che resta del suo dio (D119, D145). Vedi miracoli. — test: `test_d145_d151.py::test_a_god_can_grant_the_miracle_of_another_god`

### Fonti fuori dal catalogo: la missione e la partecipazione

- Una concessione può venire da una fonte che non è una voce del catalogo: oggi una missione, domani un dungeon o un evento, ognuno con il suo posto accanto alla voce (D264). Il resto è lo stesso di ogni fonte: le concessioni, i bonus da cui nascono le passive, la provenienza «da dove viene» sulla scheda. — test: `test_missioni_1b.py::test_d264_d253_la_missione_concede_finche_e_aperta`, `test_d80_d82.py::test_revision_0021_on_an_empty_db`
- Una missione concede solo finché una sua partecipazione è aperta, a chi la detiene (il PG titolare, i membri del gruppo titolare): sono concessioni vincolate, con la durata «finché l'origine lo mantiene»; una concessione che si consegna (non vincolata) è rifiutata. Vedi [missioni](missioni.md) (D253, D124). — test: `test_missioni_1b.py::test_d264_d253_la_missione_concede_finche_e_aperta`
- Una concessione può stare anche su una sola partecipazione di una missione (una fonte per riga): vale solo per i titolari di quella partecipazione finché è aperta, e se ne va con lei (D273). Le missioni concedono solo agli immortali: un PNG del gruppo titolare non riceve (D271). — test: `test_missioni_1c.py::test_d273_una_concessione_per_una_sola_partecipazione`, `test_missioni_1c.py::test_d271_le_missioni_sono_degli_immortali`

### Fonti del mondo: il luogo

- Un possedimento e il suo tipo concedono a chi ci vive o a chi ci si trova, come lo dice ogni concessione (D515). **Chi vive in un luogo vive anche in ogni luogo che lo contiene** (il quartiere e la città) e ne riceve le concessioni; chi si trova in un luogo si trova solo lì. Quando un luogo cambia contenitore, chi ci vive si riallinea (D525). — test: `test_d515_fonti.py::test_il_luogo_concede_a_chi_ci_vive_o_a_chi_ci_si_trova`, `test_d525.py::test_chi_vive_nel_quartiere_vive_anche_nella_citta`

### La dotazione: ciò che ogni PG ha dalla nascita

- Una dotazione è una fonte che ogni PG ha dalla nascita, qualunque sia la sua classe: il kit comune. Concede come ogni fonte, una volta per personaggio: cambiare classe non la consegna di nuovo, e ciò che le si aggiunge arriva anche a chi c'è già. Archiviata, chi nasce non la riceve (D527). — test: `test_d527_b.py::test_ogni_pg_nasce_con_le_dotazioni_anche_con_una_classe_nuova`, `test_d527_b.py::test_cambiare_classe_o_archiviare_la_dotazione_non_consegna_di_nuovo_il_kit`, `test_d527_b.py::test_il_master_crea_rinomina_e_riempie_una_dotazione`

## Non deciso

- **Una fonte che concede un'altra fonte** (un titolo, una classe, una razza): D18 lo prevede per i talenti, come contratto. Gli oggetti invece una fonte li concede (D170): vedi [oggetti](oggetti.md).
- **Class up** (D18): deciso come contratto; nel programma non c'è.

## Da fare nel programma

- Niente, per ora.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Solo contratto, nessun test possibile

- Class up: specializzazione della classe ogni 100 livelli, con una richiesta `class_up` (D18).

### Regola di lavoro

- Un premio per un solo personaggio si dà a lui, non si scrive sulla fonte (D135).
