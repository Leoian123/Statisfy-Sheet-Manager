# Scambio di progresso

Le regole del progresso delle abilità così come valgono oggi: chi lo dà, come si converte fra gradi, insight, prestito, blocco, progresso oltre X. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/`.

Fuori da questo file: struttura di un'abilità, gradi, cicli, padronanza, fusione dei nodi, istanze tenute separate → abilità; concessioni vincolate o no, livello concesso, occasione e limite di consegne → fonti e concessioni; che cosa fa uno status → status; proposte e decisioni → richieste.

## Chi dà il progresso

- Crescono per gradi e percentuale solo skill (comprese le conoscenze di sfera), incantesimi e miracoli. Abilità passive e attive non hanno progresso: niente insight, prestito né blocco per loro (D2, D87, D89). — test: `test_d88_d90.py::test_a_block_is_validated_never_raises_and_hides_a_hidden_status`, `test_d99_d100.py::test_d100_where_progress_goes_when_the_ability_is_mastered`
- Usare un'abilità ne conta le volte e basta: il progresso lo dà il Master (D66). Vedi abilità. — test: `test_d81.py::test_first_use_of_a_granted_ability_creates_the_personal_instance_at_zero`, `test_passo7b.py::test_grade_pct_and_cycles_are_set_by_the_master`
- Solo il Master dà progresso (D66). — test: `test_passo7b.py::test_routes_are_master_only`
- L'unica eccezione è l'insight, che si applica da solo quando la concessione viene ricevuta (D88). Vedi «Insight». — test: `test_d88_d90.py::test_insight_is_applied_alone_notified_and_survives_the_source`
- Arrivare a X apre la richiesta di specializzazione, qualunque sia la via: portata dal Master, con un insight, con la salita o con il progresso oltre X. Un livello concesso che arriva a X non la apre: non chiude cicli (D66, D89, D139). Vedi richieste. — test: `test_passo7d.py::test_specialization_opens_itself_at_grade_x_and_the_master_defines_it`, `test_d139_d143.py::test_an_insight_that_brings_an_instance_to_x_opens_the_request`, `test_d139_d143.py::test_a_climb_that_brings_an_instance_to_x_opens_the_request`, `test_d139_d143.py::test_the_master_bringing_an_instance_to_x_still_opens_it`, `test_d139_d143.py::test_a_granted_level_reaching_x_does_not_open_it`
- Il progresso dato dal Master si scrive sempre sull'istanza personale del personaggio, mai sul livello concesso: l'istanza personale è l'unico dato di progresso (D81, D89). — test: `test_d81.py::test_the_master_raises_the_personal_instance_not_the_granted_level`, `test_d88_d90.py::test_loan_sword_ii_granted_at_x_plus_5_then_plus_1`

## I pesi dei gradi e la funzione di cambio

- Ogni grado ha un peso: `peso(g) = 1,6 ^ (g − 1)`. Il peso del grado X è 68,72 (D88). — test: `test_d88_d90.py::test_the_weight_of_a_grade_and_the_exchange_are_one_function`
- Il rapporto 1,6 è un seed: un dato modificabile dal Master, non una costante del programma (D26, D88). — test: `test_d88_d90.py::test_the_ratio_is_a_datum_the_master_changes`
- **Funzione di cambio**: un avanzamento maturato a un grado si scrive sull'istanza personale moltiplicato per `peso(grado a cui si agisce) / peso(grado personale)`. Sopra il proprio grado il progresso è amplificato, sotto è ridotto (D89). — test: `test_d88_d90.py::test_the_weight_of_a_grade_and_the_exchange_are_one_function`
- Il cambio si ricalcola a ogni grado raggiunto: superato un grado, la parte che resta vale secondo il peso del grado dopo (D89). — test: `test_d88_d90.py::test_the_weight_of_a_grade_and_the_exchange_are_one_function`, `test_d88_d90.py::test_loan_sword_ii_granted_at_x_plus_5_then_plus_1`
- Insight, prestito e blocco usano la stessa funzione, senza casi distinti: l'unico dato diverso è il grado a cui si agisce (D88, D89). — test: `test_d88_d90.py::test_the_weight_of_a_grade_and_the_exchange_are_one_function`
- Il cambio si applica solo a ciò che arriva da fuori: un prestito, un blocco, una concessione ricevuta. Mai al progresso che il personaggio matura sulle proprie istanze (D94, D101). — test: `test_d91_d95.py::test_relearning_matures_one_to_one`, `test_d101_d103.py::test_d101_overflow_function_one_to_one_without_a_grade_and_converted_with_it`
- Valore di 1% maturato, secondo il grado personale (D89). — test: `test_d88_d90.py::test_the_weight_of_a_grade_and_the_exchange_are_one_function`

| Grado personale | I | II | III | IV | V | VI | VII | VIII | IX | X |
|---|---|---|---|---|---|---|---|---|---|---|
| Agendo al grado X | 69% | 43% | 27% | 17% | 10% | 7% | 4% | 3% | 2% | 1% |
| Agendo al grado III | — | — | 1% | 0,63% | 0,39% | 0,24% | 0,15% | 0,10% | 0,06% | 0,04% |

## Prestito

- Il prestito è agire a un grado più alto del proprio perché una fonte concede l'abilità più in alto: finché la concessione vale il personaggio la usa al grado concesso (D81, D89). Vedi fonti e concessioni. — test: `test_d88_d90.py::test_loan_sword_ii_granted_at_x_plus_5_then_plus_1`
- Il progresso si matura al grado a cui il personaggio agisce: chi agisce da maestro apprende da maestro (D89). Esempio: Spada II 0%, concessa a X; dato 5% → III, 72%; poi dato 1% → III, 99%. — test: `test_d88_d90.py::test_loan_sword_ii_granted_at_x_plus_5_then_plus_1`
- Il grado a cui si agisce è il più alto fra il livello concesso e il proprio: quando l'istanza personale raggiunge il livello concesso il prestito smette di amplificare (D88, D89). — test: `test_d88_d90.py::test_a_loan_stops_amplifying_when_the_character_catches_up_and_x_is_just_x`
- Durante il prestito la scheda mostra il grado a cui il personaggio agisce; la barra personale esiste e avanza, ma non si vede. Finito il prestito torna visibile com'è: nessuna conversione finale (D89). — test: `test_d88_d90.py::test_loan_sword_ii_granted_at_x_plus_5_then_plus_1`
- Se durante il prestito l'istanza personale arriva a X resta a X: finita la concessione il personaggio ha la maestria per conto suo e chiude il ciclo come chiunque (D89). — test: `test_d88_d90.py::test_a_loan_stops_amplifying_when_the_character_catches_up_and_x_is_just_x`
- **Un ramo matura al suo grado**: agisce al grado che eredita dalla skill madre padroneggiata (D428), ma l'ereditarietà non è un prestito per il progresso, che si calcola sul grado del ramo (D89, D521). — test: `test_risposte_10_12.py::test_d521_il_ramo_agisce_al_grado_ereditato_ma_matura_al_suo`
- Una concessione vincolata più alta del proprio grado è un prestito, non un insight né una salita (D89, D91, D102). — test: `test_d91_d95.py::test_progress_matured_in_a_loan_is_a_path_too`
- Ciò che il personaggio matura durante un prestito è suo: ricevendo di nuovo l'abilità conta come il suo percorso (D89, D91). — test: `test_d91_d95.py::test_progress_matured_in_a_loan_is_a_path_too`, `test_d88_d90.py::test_progress_matured_in_a_loan_counts_as_having_the_ability`
- Che cosa resta dell'istanza nata dal prestito quando la concessione finisce, e l'occasione che il prestito consuma: vedi fonti e concessioni (D89, D102).

## Blocco

- Il blocco è agire a un grado più basso del proprio: è uno status applicato dal Master, con la sua durata, che imposta il grado usabile di un'abilità. Non è una concessione: una concessione non abbassa mai un'abilità (D88, D89). Vedi status. — test: `test_d88_d90.py::test_block_sword_viii_at_iii_and_sword_v_20_at_iii`
- Finché il blocco vale il personaggio usa l'abilità a quel grado; la scheda mostra quel grado e la barra personale non si vede. Finito il blocco l'abilità torna al suo grado (D89). — test: `test_d88_d90.py::test_block_sword_viii_at_iii_and_sword_v_20_at_iii`
- L'istanza personale non si tocca: tiene grado, percentuale e cicli (D89). — test: `test_d88_d90.py::test_block_sword_viii_at_iii_and_sword_v_20_at_iii`
- Le specializzazioni dell'abilità bloccata restano, con ciò che concedono (D89, D112). — test: `test_regole_scambio.py::test_the_specializations_of_a_blocked_ability_stay_with_what_they_grant`
- Il progresso dato durante il blocco si matura al grado bloccato: chi è costretto ad agire da novizio apprende da novizio (D89). Esempi: Spada VIII 0% bloccata al III, dato 10% → VIII, 0,95%; Spada V 20% bloccata al III, dato 50% → V, 39,5%; per 1% reale al grado VIII agendo al III servono 10,5 punti. — test: `test_d88_d90.py::test_block_sword_viii_at_iii_and_sword_v_20_at_iii`, `test_d88_d90.py::test_the_weight_of_a_grade_and_the_exchange_are_one_function`
- **Blocco di un'abilità a X.** Sull'abilità stessa non c'è progresso da ridurre; l'effetto può estendersi ai rami che ne discendono, a qualsiasi profondità. Lo decide il Master quando applica il blocco, con un moltiplicatore del progresso dei rami salvato sull'istanza dello status: 1 = nessun effetto, 0 = rami bloccati. Nessuna formula automatica (D89). — test: `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped`
- Esempio: Spada X bloccata al III, rami a 0,5; su «Spada: Iaido» al grado IV, dato 10% → vale 5%. Con i rami a 0 l'avanzamento non produce nulla e il Master viene avvisato (D89). — test: `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped`

## Insight: ricevere un'abilità che si ha già

### Più in basso del proprio grado

- Ricevere un'abilità che si ha già a un grado superiore è un insight: non aggiunge un grado, fa avanzare l'istanza personale (D88). — test: `test_d88_d90.py::test_insight_values`
- L'insight vale 100 punti (la regola `insight_punti`, D528) maturati al grado ricevuto, scritti con la funzione di cambio: `peso(grado ricevuto) / peso(grado personale)` (D88, D89). — test: `test_d88_d90.py::test_insight_values`, `test_d88_d90.py::test_the_weight_of_a_grade_and_the_exchange_are_one_function`
- Valori: grado I ricevuto al grado V → +15%; al grado IX → +2%; IV ricevuto al VI → +39%; stesso grado → +100%, cioè un grado. Un grado più basso dà sempre meno di un grado (D88). — test: `test_d88_d90.py::test_insight_values`
- Una concessione non abbassa mai: chi ha l'abilità più alta usa il proprio grado e riceve l'insight (D88). — test: `test_d88_d90.py::test_a_grant_never_lowers_and_a_bound_grant_gives_insight_when_the_source_arrives`
- L'insight è avanzamento del personaggio: resta anche se la fonte della concessione si perde (D88). — test: `test_d88_d90.py::test_insight_is_applied_alone_notified_and_survives_the_source`
- Il Master ne riceve notizia e può modificarlo o annullarlo (D88). — test: `test_d88_d90.py::test_insight_is_applied_alone_notified_and_survives_the_source`
- Se l'istanza torna sotto X, per qualunque via (l'insight che l'aveva portata a X annullato o cambiato, il Master che abbassa il grado a mano), la richiesta di specializzazione aperta per lei si chiude da sola, `ritirata`; tornata a X se ne apre una nuova (D150, D153, D154). Vedi richieste. — test: `test_d145_d151.py::test_an_undone_insight_closes_its_request_and_reaching_x_again_opens_a_new_one`, `test_d145_d151.py::test_changing_an_insight_keeps_the_request_at_x_and_closes_it_below`, `test_d153_d158.py::test_the_master_lowering_the_grade_below_x_withdraws_the_request`, `test_d153_d158.py::test_staying_at_x_keeps_the_request_open`
- Al posto dell'insight il giocatore può scegliere di usare ciò che riceve per riapprendere l'abilità da zero, come nuova istanza: in quel caso non c'è insight (D62, D88). — test: `test_d88_d90.py::test_the_player_may_relearn_instead_of_the_insight`
- Una concessione vincolata dà l'insight una volta sola, la prima volta che vale; uno status riapplicato consegna di nuovo, e l'insight non ha un limite suo: lo governa il limite di consegne (D90, D95, D102). Vedi fonti e concessioni. — test: `test_d88_d90.py::test_trance_delivers_once_and_then_neither_delivery_nor_insight`, `test_d91_d95.py::test_a_bound_grant_gives_insight_at_the_first_arrival_whatever_the_source`

### Più in alto del proprio grado: la salita

- Chi riceve con una concessione non vincolata un'abilità che ha già più in basso sale al grado consegnato, e il grado che aveva diventa insight su quel grado, con la funzione di cambio (D91). — test: `test_d91_d95.py::test_delivered_higher_the_character_climbs_and_its_path_becomes_insight`
- Il valore del proprio percorso è il grado intero più la percentuale già maturata in quel grado: `peso(g) × (1 + pct)`, convertito sul grado consegnato (D91, D103). — test: `test_d91_d95.py::test_the_value_of_ones_own_path_is_one_isolated_function`
- Valori: Spada II 0%, consegnata al V → V, 24,4%; Spada II 50%, consegnata al V → V, 36,6%; nessuna Spada, consegnata al V → V, 0%; gradi uguali → +100%, un grado (D88, D91, D103). — test: `test_d91_d95.py::test_delivered_higher_the_character_climbs_and_its_path_becomes_insight`, `test_d101_d103.py::test_d103_default_climbs_and_separation_keeps_both`
- Chi aveva già l'abilità non finisce mai più in basso, né alla pari, di chi non l'aveva (D91). — test: `test_d91_d95.py::test_whoever_had_the_ability_never_ends_below_or_level_with_who_did_not`
- La salita è il predefinito. In alternativa il giocatore può tenere separate le due istanze, senza insight (D103). Vedi abilità, «Istanze tenute separate». — test: `test_d101_d103.py::test_d103_default_climbs_and_separation_keeps_both`
- Come ogni insight, la salita è notificata al Master, che può modificarla o annullarla (D88, D91). — test: `test_d91_d95.py::test_the_climb_is_registered_notified_changed_and_undone`

### A chi ha l'abilità a X

- Un insight ricevuto da chi ha l'abilità a X diventa avanzamento verso un nuovo percorso (D92). — test: `test_d91_d95.py::test_insight_at_x_opens_a_new_path`
- Va all'istanza della stessa abilità sotto X, la più alta se ce n'è più d'una; se non ce n'è nessuna nasce una nuova istanza (D62), senza destinazione decisa (D92). — test: `test_d91_d95.py::test_insight_at_x_goes_to_the_highest_instance_below_x`, `test_d91_d95.py::test_insight_at_x_opens_a_new_path`
- Il valore si calcola con la funzione di cambio rispetto al grado dell'istanza che lo riceve; per un'istanza appena nata, il grado I. L'insight non è progresso assegnato: è il valore di una concessione ricevuta, e resta convertito con i pesi anche oltre X (D92, D101). — test: `test_d101_d103.py::test_d101_an_insight_at_x_is_still_converted_with_the_weights`
- Valori: Spada X, insight di grado I → nuova Spada al II, 0%; Spada X e Spada IV al 10%, insight di grado I → la IV sale di circa 24 punti; Spada X, ricevuta al V → nuova istanza al IV, 34% (D92, D101). — test: `test_d91_d95.py::test_insight_at_x_opens_a_new_path`, `test_d91_d95.py::test_insight_at_x_goes_to_the_highest_instance_below_x`, `test_d101_d103.py::test_d101_an_insight_at_x_is_still_converted_with_the_weights`
- Nessun avviso «insight non applicato»: resta la normale notizia al Master, che può correggere (D92). — test: `test_d91_d95.py::test_insight_at_x_opens_a_new_path`
- Un'istanza in apprendimento che arriva a X con un insight si fonde con il nodo padroneggiato (D92, D100). Vedi abilità. — test: `test_d91_d95.py::test_an_insight_that_overflows_x_merges_and_flows_on`

## Progresso oltre X

- Il progresso assegnato dal Master oltre il 100% del grado X non si perde: passa all'istanza più alta della stessa abilità sotto X, o a una nuova istanza se non c'è (D93, D101). — test: `test_d91_d95.py::test_progress_beyond_x_flows_to_a_new_instance`, `test_d91_d95.py::test_progress_beyond_x_goes_to_the_instance_being_relearned_and_keeps_flowing`
- Passa uno a uno, senza cambio dei pesi: vale sia per l'avanzamento che porta l'istanza a X sia per i punti dati a un'istanza già piena (D101). — test: `test_d101_d103.py::test_d101_sword_x_full_plus_ten_opens_a_new_sword_at_i_ten`, `test_d101_d103.py::test_d101_the_advance_that_reaches_x_passes_its_excess_one_to_one`
- L'istanza a X resta a X, 100% (D93). — test: `test_d101_d103.py::test_d101_sword_x_full_plus_ten_opens_a_new_sword_at_i_ten`
- Dare i punti all'abilità padroneggiata o direttamente alla nuova istanza produce lo stesso risultato; portare la nuova istanza da I a X richiede 900 punti, dati all'una o all'altra (D101). — test: `test_d101_d103.py::test_d101_given_to_the_mastered_node_or_to_the_new_instance_is_the_same`, `test_d101_d103.py::test_d101_from_i_to_x_takes_nine_hundred_points_given_to_either`
- Esempi: Spada X 100%, nessun'altra istanza, assegnato 10% → nuova Spada al I, 10%; Spada IX 50%, assegnato 175 → X 100%, e 25 punti aprono una nuova Spada al I, 25% (D101). — test: `test_d101_d103.py::test_d101_sword_x_full_plus_ten_opens_a_new_sword_at_i_ten`, `test_d101_d103.py::test_d101_the_advance_that_reaches_x_passes_its_excess_one_to_one`
- Un'istanza in apprendimento che arriva a X così si fonde con il nodo padroneggiato, e ciò che resta apre il percorso successivo (D100, D101). Vedi abilità. — test: `test_d91_d95.py::test_overflow_that_brings_the_learning_instance_to_x_merges_it`
- Il Master riceve notizia di dove è finito l'eccesso e può correggere (D93). — test: `test_d101_d103.py::test_d101_sword_x_full_plus_ten_opens_a_new_sword_at_i_ten`
- Il blocco non riduce ciò che passa oltre X: con l'abilità padroneggiata bloccata, i punti che passano pesano su chi li riceve come se fossero dati a lui. Spada X bloccata al III, +10 → nuova Spada al I, 10% (D89, D101, D138). — test: `test_d101_d103.py::test_d101_a_block_weighs_the_same_whichever_instance_receives_the_points`, `test_d91_d95.py::test_a_block_weighs_on_whoever_receives_as_if_given_directly`

## Riapprendere

- Il progresso dato a un'istanza in riapprendimento vale uno a uno, come per il primo percorso: avere già la stessa abilità a X non lo amplifica (D94). Esempio: Spada X e nuova Spada al grado I, 0%; dato 10% → grado I, 10%. — test: `test_d91_d95.py::test_relearning_matures_one_to_one`
- Le altre istanze proprie della stessa abilità non contano come grado a cui si agisce. All'uso la Spada vale X: riguarda la potenza dell'azione, non la velocità con cui cresce la nuova istanza (D62, D94, D100). — test: `test_d91_d95.py::test_relearning_matures_one_to_one`
- Le istanze tenute separate avanzano anch'esse uno a uno, ognuna per conto suo (D103). — test: `test_d101_d103.py::test_d103_separated_instances_follow_the_ordinary_rules`
- Come nasce la nuova istanza e quando si fonde: vedi abilità (D62, D100).

## Nessuna ricompensa va sprecata

- Un giocatore non è mai penalizzato, né perde qualcosa, perché il programma non sa come applicare ciò che ha ricevuto: quando una concessione non può valere alla lettera se ne converte il valore in qualcosa di utile (insight, salita, nuovo percorso, eccesso che passa) (D88, D91, D92, D93). — test: `test_d91_d95.py::test_whoever_had_the_ability_never_ends_below_or_level_with_who_did_not`, `test_d91_d95.py::test_progress_beyond_x_flows_to_a_new_instance`
- Se emerge un altro caso in cui una ricompensa andrebbe persa o peggiorerebbe il personaggio, non si scarta e non si applica comunque: si segnala all'autore (D88). — test: nessuno (regola di lavoro)

## Notizie al Master

- Il Master riceve notizia di: ogni insight, compresa la salita e l'insight su un nuovo percorso (D88, D91, D92); dove è finito un progresso oltre X (D93); un avanzamento dato a un ramo bloccato che non produce nulla (D89). Può correggere a mano. — test: `test_d88_d90.py::test_insight_is_applied_alone_notified_and_survives_the_source`, `test_d91_d95.py::test_the_climb_is_registered_notified_changed_and_undone`, `test_d91_d95.py::test_insight_at_x_opens_a_new_path`, `test_d101_d103.py::test_d101_sword_x_full_plus_ten_opens_a_new_sword_at_i_ten`, `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped`

## Non deciso

Nessuna voce.

## Da fare nel programma

Nessuna voce.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Regola di lavoro

- Un nuovo caso in cui una ricompensa andrebbe persa si segnala all'autore (D88).
