# Richieste

Le regole delle richieste così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/`.

Fuori da questo file: combinazioni fra status, regola di ramo, durata del risultato → status; specializzazioni, varianti, rami e sintesi come parti di un'abilità → abilità; che cosa concede una specializzazione o una variante → fonti e concessioni; potenza, dio e Fede di un miracolo → miracoli; insight, riapprendere, livello concesso → scambio di progresso; voci del catalogo e class up → fonti e concessioni; punti talento e mercato → talenti.

## Che cos'è una richiesta

- Ciò che attende una decisione è una richiesta con tre esiti, e non blocca mai il gioco (D13).
- Le richieste sono il canale unico per tutto ciò che attende una decisione: combinazioni fra status, rami e specializzazioni di fine ciclo, varianti, miracoli, incantesimi, voci del catalogo proposte dai giocatori. Niente meccanismi paralleli (D13). — test: `test_decisioni.py::test_only_registered_types_are_active`, `test_incanti.py::test_a_spell_proposal_is_a_decision_request_accepted_only_by_its_route`
- Le richieste di decisione stanno nella stessa tabella delle altre richieste, estesa (D13). — test: `test_decisioni.py::test_database_enforces_the_contract`
- Ogni richiesta ha un tipo, da un elenco chiuso: `combinazione_status`, `evoluzione`, `specializzazione`, `variante`, `miracolo`, `incantesimo`, `voce_catalogo`, `missione`, `class_up` (D6, D12, D13, D16, D18, D32, D254). — test: `test_decisioni.py::test_database_enforces_the_contract`, `test_decisioni.py::test_only_registered_types_are_active`
- La «passiva» di fine ciclo è la specializzazione: un tipo solo (D32). — test: `test_passo7d.py::test_four_types_are_registered_and_the_old_flow_is_gone`
- Il contenuto è strutturato e validato per tipo; ogni riferimento è un id, mai un nome (D1, D13). — test: `test_decisioni.py::test_proposal_is_validated`, `test_passo7d.py::test_variant_spell_by_player_miracle_only_master_skill_none`
- La richiesta porta tutto il contesto per decidere senza guardare lo schermo: chi, che cosa, su quale portatore, quali alternative (D13). — test: `test_passo7d.py::test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch`, `test_status.py::test_several_alternatives_are_all_proposed_and_one_is_chosen`
- Ogni proposta registra l'autore (`giocatore`, `master`, `sistema` per ciò che apre il programma, più avanti `modello`) e la motivazione (D2, D13). — test: `test_decisioni.py::test_proposal_is_validated`, `test_passo7d.py::test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch`
- Lo schema del contenuto di ogni tipo ha una versione, così può cambiare senza rompere le richieste già scritte (D2). — test: `test_decisioni.py::test_changed_schema_requires_modified_acceptance`

### Stati

- In attesa: `aperta` o `in_esame`. Accettata e accettata modificata: `risolta`, distinte dall'esito. Rifiutata: `respinta` (D24). — test: `test_decisioni.py::test_accept_runs_the_effect_once`, `test_decisioni.py::test_reject_changes_nothing_else`
- `ritirata` vale per una richiesta scritta da un giocatore, e la ritira lui (D24). — test: `test_decisioni.py::test_only_the_decision_route_closes_it`
- `ritirata` vale anche per una richiesta che si chiude da sola perché il suo motivo non c'è più, chiunque l'abbia aperta: senza esito e senza chi ha deciso, con la motivazione (D153). — test: `test_d145_d151.py::test_an_undone_insight_closes_its_request_and_reaching_x_again_opens_a_new_one`, `test_d153_d158.py::test_the_master_lowering_the_grade_below_x_withdraws_the_request`
- Una richiesta aperta dal programma non la ritira nessuno: si chiude da sola quando il suo motivo non c'è più, come l'istanza della sua specializzazione tornata sotto X (D150, D153, D154). Vedi «Specializzazione». — test: `test_d145_d151.py::test_an_undone_insight_closes_its_request_and_reaching_x_again_opens_a_new_one`, `test_d153_d158.py::test_the_master_lowering_the_grade_below_x_withdraws_the_request`
- Una richiesta ritirata non si decide più (D24). — test: `test_decisioni.py::test_only_the_decision_route_closes_it`

## I tre esiti

- Il decisore **accetta**, **accetta modificata** o **rifiuta**. Il terzo esito vale per ogni tipo di richiesta (D13, D16). — test: `test_decisioni.py::test_accept_runs_the_effect_once`, `test_decisioni.py::test_accept_modified_uses_the_final_content`, `test_decisioni.py::test_reject_changes_nothing_else`
- **Accetta**: si esegue la proposta così com'è (D13). — test: `test_decisioni.py::test_accept_runs_the_effect_once`
- **Accetta modificata**: si esegue il contenuto finale scritto dal decisore; la proposta originale resta com'era, e l'esito registra il contenuto eseguito (D13, D16). — test: `test_decisioni.py::test_accept_modified_uses_the_final_content`
- Una richiesta di una voce del catalogo accettata che dà uno status lo dà con la durata suggerita dallo status del catalogo, non perenne d'ufficio; è la stessa strada di una ricompensa di missione (D272). — test: `test_missioni_1c.py::test_d272_lo_status_ricompensa_dura_quanto_dice_lo_status`
- **Rifiuta**: la richiesta si chiude e non succede altro (D12, D13). — test: `test_decisioni.py::test_reject_changes_nothing_else`, `test_status.py::test_rejecting_changes_nothing`
- L'esito è strutturato: la decisione, chi l'ha presa, la motivazione (D13). — test: `test_decisioni.py::test_accept_runs_the_effect_once`
- Risolvere la richiesta è l'unica via per applicarne l'effetto: finché non è accettata, ciò che propone non esiste (D13, D16). — test: `test_decisioni.py::test_only_the_decision_route_closes_it`, `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`
- Una richiesta si decide una volta sola (D13, D24). — test: `test_decisioni.py::test_accept_runs_the_effect_once`

## Chi apre e chi decide

- Oggi decide il Master. In futuro il decisore potrebbe essere un modello, un programma separato con le sue rotte; il cambio non deve richiedere di riscrivere nulla. Ora non c'è nessuna rotta né autenticazione per un modello: basta il contratto (D13). — test: nessuno (solo contratto)
- Il giocatore non decide nessuna richiesta, nemmeno le proprie (D13). — test: `test_decisioni.py::test_only_the_decision_route_closes_it`, `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies`
- Nessuna logica di conferma nei componenti dell'interfaccia: la finestra del Master è un client delle rotte delle richieste, e una richiesta di decisione non si chiude con il «Risolvi» generico (D13). — test: `test_decisioni.py::test_only_the_decision_route_closes_it`, `test_decisioni.py::test_ordinary_requests_cannot_be_decided`
- Solo il Master crea; un giocatore sceglie o propone, e la proposta aspetta la decisione (D6). — test: `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies`
- Una richiesta che il programma apre da solo è intestata al Master che ha agito (la sua azione l'ha aperta); se non ha agito un Master (un giocatore, o il programma da sé), al primo Master (D151). — test: `test_d145_d151.py::test_a_request_opened_by_itself_goes_to_the_master_who_acted_or_to_the_first`
- Chi apre quale tipo (D1, D2, D6, D12, D16, D18, D32, D66):

| Tipo | Chi la apre |
|---|---|
| `combinazione_status` | il programma, quando arriva uno status che corrisponde a una regola |
| `evoluzione` | il giocatore, alla chiusura di un ciclo di una skill |
| `specializzazione` | il programma, quando un'istanza arriva al grado X, per qualunque via |
| `variante` | incantesimo: il giocatore; miracolo: solo il Master; skill: nessuno |
| `miracolo` | il giocatore |
| `incantesimo` | il giocatore |
| `voce_catalogo` | il giocatore, per il suo personaggio (o per il catalogo, una voce che non si dà a un personaggio) |
| `missione` | il giocatore, per il suo personaggio (D254, vedi missioni) |
| `pagamento` | il programma, quando un pagamento a scadenza non può avvenire (D624, vedi oggetti) |
| `lavoro` | il giocatore: il progetto che il suo personaggio vuole realizzare (D645, vedi crafting) |
| `ricetta` | il giocatore: una creazione del suo personaggio di cui vuole fare una ricetta (D644, vedi crafting) |
| `class_up` | il programma, alla soglia (solo contratto) |

- Se il sistema non sa valutare se una via narrativa è legittima non ci prova: giudica il decisore (D16). — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`
- La richiesta di specializzazione è indirizzata al giocatore del PG; chi ha scritto una richiesta la ritrova da leggere quando cambia; il Master vede tutte le richieste aperte. Nessun altro avviso (D196). — test: `test_passo7d.py::test_specialization_opens_itself_at_grade_x_and_the_master_defines_it`, `test_tickets.py::test_lifecycle_and_unread`
- Una combinazione identica ancora in attesa non si ripete; una sola proposta di evoluzione in attesa per abilità; una richiesta di specializzazione per istanza (D149); ogni giocatore ha un tetto di richieste aperte e giornaliere (D197). — test: `test_status.py::test_matching_rule_opens_a_request_without_blocking_the_fight`, `test_incanti.py::test_request_limits_shared_with_tickets`, `test_hardening.py::test_ticket_daily_cap`

## Non blocca mai il gioco

- Una richiesta non ferma niente: lo scontro prosegue, la scheda resta usabile, e ciò che è già successo resta (D12, D13). — test: `test_status.py::test_matching_rule_opens_a_request_without_blocking_the_fight`, `test_status_istanze.py::test_combination_request_when_the_master_applies_outside_a_fight`
- Nessuna soglia decide da sola: il sistema calcola e propone, giudica il decisore (D10, D13). — test: `test_status.py::test_several_alternatives_are_all_proposed_and_one_is_chosen`
- Se ciò su cui una richiesta agisce cambia o sparisce, la richiesta resta aperta e nulla cambia; il Master la rifiuta o l'accetta con modifiche. Le chiusure da sole sono quelle di D153 e D154 (D195). — test: `test_status.py::test_late_decisions_fail_cleanly_and_stay_open`, `test_status_istanze.py::test_fight_request_names_the_bearer_and_survives_the_fight`, `test_passo11.py::test_the_master_links_a_proposal_to_an_existing_entry_or_refuses`, `test_decisioni.py::test_failing_effect_leaves_the_request_open`

## I tipi

### Combinazione di status

- Nasce quando a un portatore arriva uno status che con uno già presente corrisponde a una regola di combinazione, chiunque l'abbia applicato, dentro e fuori dagli scontri. Lo status si applica subito (D12, D52). Vedi status. — test: `test_status.py::test_matching_rule_opens_a_request_without_blocking_the_fight`, `test_status_istanze.py::test_combination_request_when_the_master_applies_outside_a_fight`, `test_passo6c2.py::test_ability_used_from_the_sheet_applies_statuses_on_the_bearer`
- Il sistema riconosce e propone, non applica mai da solo. Con più combinazioni possibili il decisore le vede tutte e ne sceglie al massimo una (D12). — test: `test_status.py::test_several_alternatives_are_all_proposed_and_one_is_chosen`
- Accettata: si tolgono i due status e si applica il risultato, o niente se il risultato è vuoto. Rifiutata: non succede altro (D12, D122). — test: `test_status.py::test_accepting_removes_the_two_and_applies_the_result`, `test_status.py::test_rejecting_changes_nothing`, `test_d120_d122.py::test_a_combination_with_an_empty_result_removes_both`
- Accettandola con modifiche il Master cambia il risultato e la sua durata (D45). — test: `test_status.py::test_accepting_modified_applies_the_chosen_result`
- La soglia sullo stesso status («3 Gelo → Congelato») non passa da una richiesta (D12). Vedi status. — test: `test_status.py::test_threshold_transformation_is_still_automatic`

### Evoluzione (un ramo nuovo)

- Solo per le skill (D2). — test: `test_passo7d.py::test_evolution_is_only_for_skills_and_rejection_changes_nothing`
- Alla chiusura di un ciclo il giocatore propone la skill successiva («Spada → Spada: Iaido»): una skill nuova oppure un ramo che il catalogo ha già, indicato per id (D2). Prima del grado X non si propone (D2). — test: `test_passo7d.py::test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch`, `test_passo7d.py::test_second_branch_needs_the_mother_cycle_again`
- Un ramo per ciclo. Per un altro ramo il personaggio torna ai fondamentali con una nuova istanza, che chiude il suo ciclo (D2, D62, D100). Vedi scambio di progresso. — test: `test_passo7d.py::test_second_branch_needs_the_mother_cycle_again`, `test_d61_d73.py::test_a_new_branch_is_born_under_the_instance_that_closes_its_cycle`
- Alla stessa chiusura di ciclo possono nascere il ramo e la specializzazione (D2). — test: `test_passo7d.py::test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch`
- Accettata: la skill nuova entra nel catalogo come figlia della madre e il personaggio riceve il ramo, sotto l'istanza che ha chiuso il ciclo. Finché non è accettata non esistono né la definizione né il ramo (D2, D13, D100). — test: `test_passo7d.py::test_evolution_is_proposed_at_a_cycle_close_and_creates_the_branch`
- Accettandola con modifiche il Master cambia nome e scrive la meccanica (D2, D16). — test: `test_passo7d.py::test_second_branch_needs_the_mother_cycle_again`
- Rifiutata, non nasce nulla e si può proporre un altro ramo per lo stesso ciclo (D13). — test: `test_passo7d.py::test_evolution_is_only_for_skills_and_rejection_changes_nothing`
- Sul livello concesso non si chiudono cicli: niente evoluzione (D89). Vedi scambio di progresso. — test: `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance`

### Specializzazione

- La richiesta si apre da sola quando un'istanza del personaggio arriva al grado X, qualunque sia la via: il Master la porta a X o la dà già a X, un insight, una salita o il progresso oltre X la portano a X. Un livello concesso non la apre (D89). L'uso non fa crescere un'abilità (D66, D139). — test: `test_passo7d.py::test_specialization_opens_itself_at_grade_x_and_the_master_defines_it`, `test_passo7d.py::test_ability_given_at_grade_x_asks_for_its_specialization`, `test_d139_d143.py::test_an_insight_that_brings_an_instance_to_x_opens_the_request`, `test_d139_d143.py::test_a_climb_that_brings_an_instance_to_x_opens_the_request`, `test_d139_d143.py::test_the_master_bringing_an_instance_to_x_still_opens_it`, `test_d139_d143.py::test_a_granted_level_reaching_x_does_not_open_it`
- Un'istanza personale a X ha diritto alla specializzazione. Per ogni istanza c'è al massimo una richiesta di specializzazione in attesa: arrivarci di nuovo, o una nuova scrittura del grado, non la raddoppia, e il Master non ne apre una seconda. Un altro percorso della stessa abilità che arriva a X ha la sua (D62, D139, D149). — test: `test_d139_d143.py::test_one_pending_request_per_instance_and_each_instance_its_own`, `test_d145_d151.py::test_no_second_pending_request_for_the_same_instance`
- Dopo un rifiuto l'istanza, ancora a X, ne ha di nuovo diritto: alla scrittura successiva del suo grado la richiesta si riapre (D149). — test: `test_d145_d151.py::test_after_a_rejection_the_next_grade_write_reopens_the_request`
- Quando l'istanza torna sotto X, per qualunque via (un insight annullato o cambiato, il Master che abbassa il grado a mano), la richiesta in attesa per lei si chiude da sola (`ritirata`, D153). Se l'istanza tornerà a X se ne aprirà una nuova. Finché resta a X la richiesta resta (D150, D154). Vedi scambio di progresso. — test: `test_d145_d151.py::test_an_undone_insight_closes_its_request_and_reaching_x_again_opens_a_new_one`, `test_d145_d151.py::test_changing_an_insight_keeps_the_request_at_x_and_closes_it_below`, `test_d153_d158.py::test_the_master_lowering_the_grade_below_x_withdraws_the_request`, `test_d153_d158.py::test_staying_at_x_keeps_the_request_open`
- La definisce il Master in base a come il giocatore ha usato l'abilità durante il ciclo; non la sceglie il giocatore e non è calcolata. Il giocatore non la propone (D2). — test: `test_passo7d.py::test_specialization_opens_itself_at_grade_x_and_the_master_defines_it`, `test_d112_b.py::test_the_specialization_request_carries_the_ability`
- Il materiale su cui il Master la costruisce è lo storico d'uso di quell'istanza (D2, D22, D62). — test: `test_regole_richieste.py::test_the_specialization_request_points_to_the_instance_whose_use_history_is_its_material`
- Nasce senza contenuto: ciò che concede lo scrive il Master, accettandola con modifiche (D2). — test: `test_d112_b.py::test_the_specialization_request_carries_the_ability`, `test_passo8.py::test_specialization_request_carries_the_ability_with_its_modifiers`
- Il contenuto è l'abilità passiva o attiva che concede: una del catalogo, per id, o una da creare. Altro non si accetta (D112). Vedi fonti e concessioni. — test: `test_d112_b.py::test_the_specialization_request_carries_the_ability`
- Accettata: la specializzazione nasce sull'istanza, il ciclo si chiude e l'abilità resta al grado X (D2, D62). — test: `test_passo7d.py::test_specialization_opens_itself_at_grade_x_and_the_master_defines_it`
- Ogni istanza ha la sua specializzazione: a ciclo chiuso la richiesta per quell'istanza non si riapre (D62). — test: `test_passo7d.py::test_second_branch_needs_the_mother_cycle_again`
- Sul livello concesso non nasce: niente richiesta (D89). — test: `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance`

### Variante

- Incantesimo: la propone il giocatore; miracolo: solo il Master, perché la dona il dio; skill: nessuna variante (D1, D16, D32). — test: `test_passo7d.py::test_variant_spell_by_player_miracle_only_master_skill_none`, `test_passo7b.py::test_a_miracle_variant_is_granted_only_by_a_master`
- Nasce prima della chiusura del ciclo e cambia come il personaggio usa la sua versione dell'abilità (D32). — test: `test_regole_richieste.py::test_a_variant_is_born_before_the_cycle_closes`
- Aggiunge alla base, non la toglie né la riscrive: una proposta che riscrive la base è rifiutata (D1). — test: `test_passo7d.py::test_variant_spell_by_player_miracle_only_master_skill_none`, `test_passo7b.py::test_a_particolarita_only_adds_to_the_base`
- È una fonte (D113): accettata, concede un'abilità del catalogo, quella indicata, una da creare, oppure l'abilità passiva con un nome suo che ha ciò che la variante aggiunge e vale usando l'abilità della variante. Vedi abilità. — test: `test_passo7d.py::test_variant_spell_by_player_miracle_only_master_skill_none`, `test_pacchetto_b.py::test_a_variant_grants_a_catalog_ability_that_another_character_can_receive`
- Sul livello concesso non nasce (D89). — test: `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance`

### Specializzazione e variante: l'origine

- La particolarità nata da una richiesta registra il tipo, chi l'ha concessa (chi ha deciso), il grado a cui è nata e la richiesta da cui viene (D1). — test: `test_passo7d.py::test_variant_spell_by_player_miracle_only_master_skill_none`, `test_passo7d.py::test_specialization_opens_itself_at_grade_x_and_the_master_defines_it`

### Miracolo

- Un giocatore propone un miracolo con una richiesta `miracolo`: la bozza, il dio per id, il personaggio, la motivazione narrativa (D16). Vedi miracoli. — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`, `test_incanti.py::test_miracle_request`
- Il wizard dei miracoli della Forgia, usato da un giocatore, produce una richiesta, non una definizione (D16). — test: `test_passo7d.py::test_player_forge_wizard_sends_a_miracle_request`
- Finché non è accettata il miracolo non esiste: né nel catalogo né sul personaggio (D16). — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`
- Accettandolo modificato il decisore cambia dio, nome e numeri: è il dio a confezionare il miracolo (D16). — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`
- Accettato, il miracolo entra nel catalogo e il personaggio lo riceve (D16). — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`, `test_incanti.py::test_miracle_request`
- Due miracoli non hanno lo stesso nome: un nome già usato non si propone (D34). — test: `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified`

### Incantesimo

- Un giocatore propone un incantesimo con una richiesta `incantesimo`: la bozza del wizard, le sfere per id, il personaggio, la motivazione (D6, D13). — test: `test_incanti.py::test_a_spell_proposal_is_a_decision_request_accepted_only_by_its_route`
- Finché non è accettata l'incantesimo non esiste; si decide solo con la decisione, con i tre esiti e l'esito strutturato (D13). — test: `test_incanti.py::test_a_spell_proposal_is_a_decision_request_accepted_only_by_its_route`, `test_incanti.py::test_the_master_accepts_a_spell_modified_or_rejects_it`
- Accettato, entra nel catalogo e il personaggio lo impara; se il catalogo ha già un incantesimo con quel nome vale quello (D1). — test: `test_passo7a.py::test_an_approved_spell_request_enters_the_catalog_once`, `test_incanti.py::test_the_master_accepts_a_spell_modified_or_rejects_it`

### Voce del catalogo

- Vale per ogni voce del catalogo, con lo stesso flusso: classe, titolo, talento, statistica, risorsa, status, oggetto, creatura, sfera, contesto, categorie. Ciò che serve (una madre, un codice, un livello, un personaggio) lo dicono i pezzi del tipo, mai il suo nome (D6, D112). Le abilità hanno le loro richieste; il dio non nasce senza il suo dominio (D158).
- Una voce che non si dà a un personaggio (una specie, una sfera, un contesto, una categoria) il giocatore la propone per il catalogo, senza indicare un suo PG; quella che si dà la propone per un suo PG (D206). — test: `test_pacchetto_b.py::test_every_catalog_entry_type_is_proposed_with_the_same_request` — test: `test_pacchetto_b.py::test_every_catalog_entry_type_is_proposed_with_the_same_request`, `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies`

- Una razza il giocatore non la chiede: si cambia solo in gioco (D538). — test: `test_0136_razza_di_partenza.py::test_il_giocatore_non_chiede_una_razza`
- Una proposta di un giocatore resta in attesa finché il Master la approva, la collega a una voce esistente o la rifiuta (D6). — test: `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies`, `test_passo11.py::test_the_master_links_a_proposal_to_an_existing_entry_or_refuses`
- Collegarla a una voce esistente è accettarla con modifiche (D6, D16). — test: `test_passo11.py::test_the_master_links_a_proposal_to_an_existing_entry_or_refuses`
- Accettata: la voce nasce, e il personaggio per cui era proposta la riceve. Finché non è decisa non esiste nulla; rifiutata, nulla cambia (D6, D13). — test: `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies`, `test_passo11.py::test_the_master_links_a_proposal_to_an_existing_entry_or_refuses`
- Prima di creare si cerca fra nomi e altri nomi: un nome che è già nel catalogo si sceglie, non si propone (D6). — test: `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies`

### Pagamento non avvenuto

- Quando il Master registra un pagamento a scadenza e chi paga non può (non ha abbastanza, il luogo non ha una cassa, manca il resto), nasce una richiesta `pagamento` con chi, a chi, quanto e perché: è l'arretrato. Accettata: il pagamento avviene adesso; con modifiche: per un altro importo; rifiutata: condonato (D624, D13). Vedi oggetti, «Paghe, debiti, tributi e cassa». — test: `test_scadenze.py::test_chi_non_ha_abbastanza_paga_le_rate_che_puo_e_il_resto_e_una_richiesta`, `test_scadenze.py::test_un_arretrato_rifiutato_e_condonato`
- Saldato il debito, le richieste ancora aperte di quel pagamento si ritirano da sole (D625, D153). — test: `test_scadenze.py::test_il_debito_saldato_chiude_da_solo_i_suoi_arretrati`

### Progetto e ricetta dell'artigiano

- `lavoro`: accettata, nascono il progetto e i suoi pezzi, e il personaggio ne ha il preset. Ciò che il giocatore ha lasciato vuoto lo scrive il Master accettando con modifiche (D645, D664). Vedi crafting. — test: `test_richieste_lavoro.py::test_an_accepted_project_is_born_and_its_author_works_on_it`, `test_richieste_lavoro.py::test_what_the_player_leaves_open_the_master_fills`
- `ricetta`: accettata, il personaggio sa la ricetta di ciò che ha già fatto a mano (D644). Una richiesta alla volta per progetto. Vedi crafting. — test: `test_richieste_lavoro.py::test_a_creation_becomes_a_recipe_when_the_master_agrees`

### Solo contratto

- **Class up**: alla soglia dei 100 livelli si apre una richiesta `class_up`, risolta dal decisore; non è automatico (D18). Vedi fonti e concessioni. — test: nessuno (provato solo che il tipo esiste e non è attivo: `test_decisioni.py::test_only_registered_types_are_active`)
- **Sintesi di due rami**: è una richiesta di evoluzione, proposta da chi ha due rami a X e decisa dal Master, mai automatica (D99). Vedi abilità. — test: nessuno

## Il Master scrive direttamente

- La richiesta è la via normale perché nascano un ramo, una specializzazione o una variante; il Master può anche scriverli direttamente, senza richiesta (D2, D144). Aprire un ramo fuori dalla chiusura di un ciclo dà un avviso. — test: `test_passo7b.py::test_branches_follow_the_derivation_of_the_catalog`, `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance`

## Ciò che non è una richiesta

- Tornare ai fondamentali (una nuova istanza della stessa abilità) lo sceglie il giocatore, senza approvazione (D62). Vedi scambio di progresso. — test: `test_passo7d.py::test_second_branch_needs_the_mother_cycle_again`
- Il Master ottiene a mano lo stesso effetto di una combinazione, con le operazioni sugli status (D12). — test: `test_status_istanze.py::test_master_modifies_and_removes`
- Alla scadenza di uno status con il flag «avvisa alla scadenza» il Master riceve un avviso (D74): è una notizia, senza esiti né effetto da eseguire. — test: `test_passo9.py::test_a_status_with_the_warning_flag_warns_the_master_when_it_expires`, `test_passo9.py::test_a_status_with_the_warning_flag_expiring_in_a_fight_warns_the_master`

## Non deciso

- **Mercato dei talenti.** Le condizioni le valuta il decisore (D18); se passino da una richiesta non è deciso. Vedi talenti.

## Da fare nel programma

- Niente, per ora.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Solo contratto, nessun test possibile

- Il decisore futuro (un modello) e il contratto che non deve cambiare (D13).
- Class up con la richiesta `class_up` (D18).
- Sintesi di due rami come richiesta di evoluzione (D99).
