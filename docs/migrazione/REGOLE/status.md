# Status

Le regole degli status così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/`.

Fuori da questo file: durate e tempo (secondi, perenne, «finché l'origine lo mantiene», `avanza_tempo`, turno di 6 secondi, gruppo e «insieme») → tempo e durate; righe di modificatore e loro ordine → modificatori; concessioni → fonti e concessioni; abilità → abilità; richieste → richieste.

## Che cos'è uno status

> Uno status può stare anche sulla copia di un oggetto, con le stesse regole di questa pagina (D714, D716): vedi [oggetti](oggetti.md). L'usura è uno status così: tre flag, «in uso», «la soglia è la durabilità» e «rotto», agiscono sull'oggetto (D661, D716).

- Uno status è una voce del catalogo, con un id: niente status liberi. Lo crea il Master nel suo editor, con un atto deliberato (D4). — test: `test_editor_catalogo.py::test_status_editor_creates_derives_and_validates`
- Gli altri editor (incantesimi, oggetti, meccaniche) scelgono uno status del catalogo: niente testo libero. Non esiste un «veleno» dentro un incantesimo che non sia lo status Veleno del catalogo (D4). — test: `test_status.py::test_no_free_status_can_be_created_from_an_ability`
- Il Master crea uno status anche **dall'editor delle meccaniche**: scrive un nome che non c'è, sceglie la polarità, e lo status nasce **abbozzo** (nome e polarità), scelto per id; si completa poi nel catalogo, dove resta fra i «da completare» finché il Master non lo modifica. Il giocatore sceglie soltanto (D356, D6). — test: `test_d356.py::test_d356_lo_status_nasce_abbozzo_dall_editor_e_il_master_lo_completa`, `d356.test.ts`
- Una meccanica indica gli status per id, anche nell'editor; il nome serve solo a mostrarli e a cercarli. Rinominato lo status, la meccanica lo ritrova e lo mostra con il nome nuovo (D1, D4, D356). — test: `test_d356.py::test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato`, `test_d356.py::test_revisione_0077_converte_i_nomi_in_id_e_lascia_quelli_ignoti`
- I nomi si confrontano ignorando maiuscole, accenti e spazi doppi: «veleno» è il Veleno del catalogo (D44). — test: `test_status.py::test_names_become_ids_in_one_place`
- Nel motore circolano solo id; il nome serve solo a mostrare (D4). — test: `test_status.py::test_names_become_ids_in_one_place`
- Nessun comportamento dipende dal nome di uno status o di una famiglia: il motore legge flag e righe (D4, D119, D122). — test: `test_status.py::test_engine_reads_flags_and_category_never_names`
- Uno status non è un'etichetta come `#Vis` o `#Proiettile`: un'etichetta è una voce del catalogo (una sfera, un dio o un'etichetta, D368) che descrive un'abilità; uno status è una condizione su un portatore (D4). — test: `test_regole_status.py::test_a_status_is_not_a_label`
- Uno status è un effetto in corso, con una durata, che agisce finché dura (D113). Vedi tempo e durate.

### Definizione e istanza

- **Definizione** (catalogo): nome, descrizione, flag di comportamento, righe di modificatore, genitori, durata suggerita, ciò che concede (D4, D113, D122).
- **Istanza** (sul portatore): ha un id suo, punta alla definizione per id e al portatore. I suoi dati sono propri: durata, stack, intensità, origine (D4). — test: `test_status_istanze.py::test_three_operations_on_every_kind_of_bearer`
- Portatori sono PG, PNG e creature; un'istanza ha un portatore e uno solo (D4, D19). — test: `test_status_istanze.py::test_a_bearer_is_enforced_by_the_database`
- Modificare un'istanza non tocca mai la definizione né le altre istanze (D4). — test: `test_status_istanze.py::test_master_modifies_and_removes`
- Le istanze stanno sul portatore, non nello scontro: restano anche fuori dai combattimenti e valgono nello scontro successivo, se non sono scadute (D4, D52). — test: `test_status_istanze.py::test_statuses_stay_on_the_bearer_after_the_fight_closes`, `test_passo6c2.py::test_master_sees_statuses_already_on_before_a_fight_and_on_the_board`
- C'è un solo elenco di status: le abilità usate fuori dallo scontro applicano status sul portatore con la stessa operazione degli scontri (D52). — test: `test_passo6c2.py::test_ability_used_from_the_sheet_applies_statuses_on_the_bearer`
- All'avvio di uno scontro il Master vede gli status già presenti sui partecipanti, con la durata residua; nessuna rimozione automatica (D52). — test: `test_passo6c2.py::test_master_sees_statuses_already_on_before_a_fight_and_on_the_board`

## Applicazione e operazioni

- L'**applicazione** è un unico oggetto valore: status, durata, stack, intensità, probabilità. Ha la stessa forma in ogni veicolo: incantesimi, skill, armi, rivestimenti, passive, «alla scadenza applica», l'applicazione a mano (D4, D131). — test: `test_d131_d132.py::test_stack_perennial_and_the_shape_is_the_one_of_every_application`, `test_d4_d41_d131.py::test_the_application_of_an_ability_is_the_shape_of_every_application`
- Nella meccanica di un'abilità l'effetto «applica status» porta l'applicazione intera: lo status per id, la durata dei tre tipi (in secondi, perenne, finché l'origine lo mantiene), gli stack, l'intensità e la probabilità, che si tira dove si tirava quella dell'effetto. La durata vuota è quella suggerita dallo status, poi perenne, come per il Master (D4, D131). — test: `test_d4_d41_d131.py::test_an_empty_duration_is_the_suggested_one_and_the_probability_is_rolled_like_the_effects`
- La forma di prima (status, turni, stack e intensità sull'azione, probabilità sull'effetto) si legge ancora e diventa quella comune in un punto solo: turni N → N × 6 secondi, turni 0 → perenne. Le meccaniche salvate le ha convertite la revisione 0052 (D131). — test: `test_d4_d41_d131.py::test_the_old_form_of_an_ability_application_becomes_the_common_one`, `test_d4_d41_d131.py::test_revision_0052_converts_there_and_back_and_keeps_the_behaviour`
- Uno status arriva da un veicolo oppure dal Master direttamente, in qualunque momento, dentro o fuori da uno scontro; anche il Master lo sceglie dal catalogo (D4, D52). — test: `test_status_istanze.py::test_master_applies_from_the_catalog_outside_a_fight`
- Le vie di scrittura sono tre: **applica**, **rimuovi**, **modifica** (allunga, accorcia, rendi perenne, cambia gli stack). Tutto il resto (scadenze, cure, trasformazioni, morte, riposo) è costruito sopra queste tre (D4). — test: `test_status_istanze.py::test_three_operations_on_every_kind_of_bearer`
- La durata la decide chi applica; la definizione la suggerisce soltanto. Gli status di partenza hanno una durata suggerita, modificabile dall'editor (D4, D47). Vedi tempo e durate. — test: `test_passo6c2.py::test_seed_statuses_have_a_suggested_duration_and_the_master_gets_it_by_default`
- L'istanza registra l'origine: l'abilità usata e chi l'ha usata; per il Master, l'applicazione a mano. Nessun controllo richiede che un'istanza abbia un'origine (D4, D55). — test: `test_passo6c3.py::test_every_instance_records_where_it_comes_from`
- Il Master applica a mano scegliendo dal catalogo, con intensità e durata (un'emorragia è Sanguinamento con valore 3, un assorbimento è Scudo) (D52). — test: `test_status_istanze.py::test_master_applies_from_the_catalog_outside_a_fight`
- Fuori da uno scontro, quando uno status si applica (a mano, da una concessione, alla scadenza), agiscono tutte le passive del portatore, come in scontro: l'immunità, «rivelato» che ferma l'invisibilità e ogni altro comportamento (D202). Lo status che una concessione consegna passa dalle stesse regole: si somma a quello che il portatore ha già. — test: `test_pacchetto_d.py::test_a_status_given_by_a_grant_takes_the_same_path_as_a_fight`
- Il Master che applica a mano segue le stesse regole di uno scontro: regola di ramo, combinazioni, stack (D52, D122). — test: `test_status_istanze.py::test_same_rules_as_in_a_fight_when_the_master_applies`, `test_d120_d122.py::test_the_master_applying_by_hand_follows_the_branch_rule`

- «A terra» è uno status del catalogo e non tocca la vita: nel seme chi lo porta non si muove e non schiva, finisce appena agisce o dopo un turno. Arrivare a 0 HP è un'altra cosa, e si dice «inerme» (D560): si cade solo con la vita a 0, e una cura rialza (D559, D399). — test: `test_d559.py::test_d559_lo_status_a_terra_non_tocca_la_vita_e_finisce_quando_agisce`, `test_d559.py::test_d559_si_cade_solo_con_la_vita_a_zero`
- Una correzione del Master in uno scontro (vita, risorse, rimesso in piedi, uno status tolto) può portare un motivo facoltativo, che il registro dello scontro mostra in coda alla riga, al Master e ai giocatori (D550). — test: `test_d550.py::test_d550_il_motivo_della_correzione_sta_nel_registro`

### Chi tocca gli status

- `applica`, `rimuovi` e `modifica` a mano, senza un veicolo, sono solo del Master, su qualsiasi portatore (D4, D55). — test: `test_status_istanze.py::test_master_modifies_and_removes`
- Il giocatore vede gli status del proprio PG ma dalla plancia non li aggiunge, non li toglie e non li cambia. Il permesso si verifica nelle rotte del server (D55). — test: `test_passo6c3.py::test_player_calling_the_status_operations_directly_is_refused`
- Il giocatore agisce sugli status solo con le abilità del proprio PG, su sé o su altri portatori, dentro e fuori dagli scontri. Fa solo ciò che la meccanica prevede: status, durata e status rimossi sono quelli scritti, non scelti al momento (D55). — test: `test_passo6c3.py::test_an_ability_changes_statuses_only_as_its_mechanics_say`, `test_passo6c3.py::test_a_player_uses_only_the_abilities_of_his_own_pg`

### Status nascosti

- Quando il Master applica uno status sceglie se il giocatore lo vede. Uno status nascosto agisce comunque (D53). — test: `test_passo6c2.py::test_hidden_status_acts_but_never_reaches_the_player_on_the_sheet`, `test_passo6c2.py::test_hidden_status_in_a_fight_is_not_in_the_state_nor_in_the_log_of_a_player`
- **Uno status può arrivare nascosto da sé** («arriva nascosto»): messo da un'abilità, chi lo riceve non sa di averlo; lo vedono il Master e chi l'ha messo. Fuori da uno scontro non si accorge nemmeno del gesto, se gli è arrivato solo quello (D717). — test: `test_d717_scoprire_le_routine.py::test_chi_e_pedinato_non_lo_sa_e_chi_pedina_si`

## Proprietà della definizione

- **Mostra a chi l'ha messo**: uno status può far vedere qualcosa di chi lo porta (la vita, le routine, tutto…) a chi glielo ha applicato e a nessun altro, finché dura, con il grado che dice la definizione. Con la Lettura sotto la Furtività di chi lo porta, un grado in meno. Si eredita intero dal genitore (D717). — test: `test_d717_scoprire_le_routine.py::test_lo_status_mostra_qualunque_campo_anche_in_uno_scontro`, `::test_la_definizione_si_eredita_e_si_controlla`
- **Polarità**: uno status è positivo o negativo («Bagnato» è negativo) (D42). — test: `test_passo6c2.py::test_bagnato_is_a_catalog_status_and_the_example_rule_works`
- **Dissolvere**: un «Dissolvi» toglie uno status prima della scadenza, se lo status si può dissolvere (D74). — test: `test_d113_d.py::test_in_combat_all_in_removed_early_gives_nothing`, `test_d120_d122.py::test_a_reflective_shield_on_an_ally_reflects_and_goes_away_with_the_shield`
- **Stack**: l'applicazione porta gli stack; le righe di uno status contano per stack e per intensità dell'istanza (D4, D57). Vedi modificatori. — test: `test_passo8.py::test_status_rows_follow_stacks_and_instance_value`, `test_engine.py::test_frost_stacks_freeze_and_skip_turn`
- **Soglia**: raggiunti gli stack di soglia sullo stesso status, lo status diventa un altro da solo, senza richiesta («3 Gelo → Congelato») (D12). — test: `test_status.py::test_threshold_transformation_is_still_automatic`
- **Intensità**: la decide chi applica e resta sull'istanza (D52, D114). Vedi «L'abilità che cambia lo status».
- Il tipo di danno di uno status che infligge danno è un riferimento per id (sfera, dominio, status, tipo di sistema). Il danno di Veleno è danno da Veleno, e il danno di «Veleno forte» è anche danno da Veleno (D41). — test: `test_passo6c1.py::test_resistances_point_to_the_same_reference_and_follow_derivation`, `test_status.py::test_derived_status_inherits_through_the_whole_chain`
- La **categoria** non esiste: la famiglia di uno status è il suo albero di derivazione (D122). — test: `test_d120_d122.py::test_category_is_gone_for_everyone_and_forma_declares_no`

## Lo status agisce in proprio

- Agiscono abilità passive, abilità attive e status; classe, razza, titolo, talento, specializzazione e variante concedono soltanto (D113).
- Ciò che accade da solo a chi porta lo status (comportamenti, righe di modificatore, danno a turno) sta sullo status (D113). — test: `test_d113_a.py::test_stun_poison_and_a_thirty_percent_mark_act_from_the_status`, `test_d113_a.py::test_status_api_accepts_modifiers_and_rejects_the_removed_fields`
- I flag di comportamento stanno su abilità e status, mai sulle fonti (D83). — test: `test_d83.py::test_only_a_passive_carries_a_flag_and_only_a_known_one`
- Le righe di uno status sono **effetti in corso**; quelle di un'abilità passiva effetti permanenti. Fra due `imposta` prevale l'effetto in corso (D113). Vedi modificatori. — test: `test_d113_b.py::test_every_collected_modifier_says_which_effect_it_is`
- Un comportamento di uno status che infligge danno (danno a turno, danno riflesso) richiede il tipo di danno, uno solo: senza, lo status non si salva (D127, D128). — test: `test_d127_d130.py::test_a_status_that_inflicts_damage_is_saved_only_with_a_type`
- Il dato che un comportamento richiede, su un'abilità, sta sull'abilità ed è obbligatorio (D121). Vedi abilità.

### Status come fonte

- Uno status può anche concedere abilità, una o più («Campione degli Dei» concede «Smite»), per la sua durata, con le regole di ogni concessione: vincolata o no, limite di consegne, progresso maturato (D81, D113). Vedi fonti e concessioni. — test: `test_d81.py::test_a_status_grants_an_ability_for_its_duration`, `test_d113_a.py::test_a_status_grants_an_active_and_a_passive_with_the_rules_of_every_grant`
- Criterio: ciò che accade da solo a chi porta lo status è un effetto dello status; ciò che il personaggio possiede o usa è un'abilità concessa (D113). — test: nessuno (criterio)
- Ogni volta che uno status arriva su un portatore che non lo aveva consegna di nuovo ciò che concede «una volta», salvo un limite di consegne dichiarato sulla singola concessione; l'editor avvisa per uno status senza limite (D90). — test: `test_d88_d90.py::test_snake_bite_delivers_poison_again_at_every_new_application`, `test_d88_d90.py::test_trance_delivers_once_and_then_neither_delivery_nor_insight`, `test_d88_d90.py::test_the_limit_is_a_field_of_every_grant_and_the_warning_is_only_for_statuses`
- Il **blocco** è uno status applicato dal Master che limita un'abilità a un grado più basso, con un moltiplicatore per il progresso dei rami (D89). Vedi scambio di progresso. — test: `test_d88_d90.py::test_block_sword_viii_at_iii_and_sword_v_20_at_iii`, `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped`

### L'abilità che cambia lo status

- Lo status agisce per chi lo porta, chiunque sia: chi l'ha lanciato, un alleato, un nemico (D108, D112). — test: `test_d120_d122.py::test_a_reflective_shield_on_an_ally_reflects_and_goes_away_with_the_shield`
- Un'abilità cambia uno status mentre nasce: con un effetto «al lancio» che ne aggiunge un altro, o con il modificatore «intensità di uno status applicato» (D108, D112). — test: `test_d112_b.py::test_dardo_velenoso_poisons_20_percent_harder_and_only_through_that_ability`
- Uno status potenziato resta com'è nato: l'intensità si fissa alla nascita e resta sull'istanza, anche se chi l'ha lanciato perde l'abilità (D114). — test: `test_d113_d.py::test_d114_a_strengthened_status_stays_as_it_was_born`
- **Effetto aggiunto**: un'abilità passiva può dire «quando applico lo status X, l'istanza porta anche ciò che fa lo status Y, con questa intensità», per id (D120). — test: `test_d120_d122.py::test_modifier_collection_reads_the_added_definitions`
- L'effetto aggiunto si scrive sull'istanza una volta, alla nascita, con la condizione d'uso della passiva; vale per chi porta l'istanza e finisce con lei (scade, si dissolve, si toglie) (D120). — test: `test_d120_d122.py::test_the_addition_is_written_once_at_birth_and_only_with_the_use_condition`, `test_d120_d122.py::test_a_reflective_shield_on_an_ally_reflects_and_goes_away_with_the_shield`
- Un effetto aggiunto porta solo ciò che lo status aggiunto fa da sé (comportamenti e righe), mai ciò che concede. Chi vuole le concessioni applica lo status vero e proprio. Aggiungendo uno status che concede qualcosa, l'editor avvisa: «le abilità concesse da questo status non verranno trasmesse» (D132). — test: `test_d131_d132.py::test_an_added_effect_brings_what_the_status_does_but_not_what_it_grants`, `test_d131_d132.py::test_the_editor_is_told_which_statuses_grant_something`

## Derivazione e genitori

- «Veleno forte» deriva da «Veleno». Eredita flag, righe e concessioni del genitore e i campi lasciati vuoti; può aggiungere o rafforzare, e salva solo le differenze (D4). — test: `test_status.py::test_derived_status_inherits_through_the_whole_chain`, `test_passo8.py::test_a_derived_status_inherits_the_modifiers_of_its_parent`, `test_d81.py::test_status_grants_follow_the_definition_the_parent_and_the_chain`
- Per il motore un derivato è anche il suo genitore; la catena si risale in un'unica funzione. Cure, rimozioni e immunità seguono la derivazione, senza eccezioni (D4). — test: `test_status.py::test_derived_status_inherits_through_the_whole_chain`, `test_d4_d41_d131.py::test_immunity_to_the_derivative_does_not_cover_the_parent`
- Creare un derivato è l'unico modo di avere una variante di uno status: non si altera l'applicazione dentro l'incantesimo (D4). — test: `test_regole_status.py::test_a_variant_of_a_status_is_only_a_derivative`
- Uno status può avere più genitori, e li eredita tutti senza contare due volte un antenato comune (D122). — test: `test_d120_d122.py::test_multiple_parents_inherit_flags_and_rows_and_never_loop`

## Immunità

- L'immunità a uno status è un comportamento di un'abilità passiva, «immune agli status indicati», con il suo dato: una lista di status del catalogo, per id, obbligatoria (D4, D41, D121, D201). — test: `test_d4_d41_d131.py::test_immunity_is_a_passive_behaviour_with_a_list_of_statuses_as_its_datum`
- Chi è immune a uno status non lo riceve, né i suoi derivati: immune al Veleno è immune al «Veleno forte», non il contrario (D4). — test: `test_d4_d41_d131.py::test_whoever_is_immune_to_poison_does_not_receive_it_nor_its_derivatives_in_a_fight`, `test_d4_d41_d131.py::test_immunity_to_the_derivative_does_not_cover_the_parent`
- Chi è immune allo status Veleno è immune al suo danno, anche a quello di «Veleno forte» e al danno a turno; lo decide l'unica funzione della copertura, e il danno puro resta fuori (D41, D121). — test: `test_d4_d41_d131.py::test_whoever_is_immune_to_poison_takes_no_poison_damage_and_follows_derivation`, `test_d4_d41_d131.py::test_a_poison_already_on_does_not_hurt_an_immune_bearer_at_the_start_of_the_turn`
- Vale da qualunque fonte venga la passiva, con la sua condizione d'uso; uno status rende immuni concedendo la passiva, e non porta un'immunità sua (D113, D121, D201). — test: `test_d4_d41_d131.py::test_a_status_gives_immunity_by_granting_the_passive`
- Vale anche fuori da uno scontro, chiunque applichi lo status: il Master a mano, una concessione che lo consegna, il blocco, «alla scadenza applica» (D4, D52, D202). — test: `test_d4_d41_d131.py::test_out_of_a_fight_the_master_and_the_grants_respect_immunity`
- **Diventare immuni toglie lo status che si ha già**, con i suoi derivati, appena l'immunità comincia a valere, qualunque sia la sua fonte: una passiva nuova, uno status che la concede, un oggetto indossato, il Master che aggiunge l'immunità a una passiva che il personaggio ha già (D203). Una passiva con una condizione d'uso vale solo usando: fuori da un'azione non toglie nulla (D112, D213). — test: `test_pacchetto_d.py::test_becoming_immune_through_a_title_removes_the_status_and_its_derivatives`, `test_pacchetto_d.py::test_a_status_that_grants_immunity_removes_what_is_already_on`, `test_pacchetto_d.py::test_a_worn_item_that_grants_immunity_removes_the_status`, `test_pacchetto_d.py::test_a_passive_that_gains_the_immunity_in_the_catalog_removes_the_status`, `test_pacchetto_d.py::test_an_immunity_with_a_usage_condition_does_not_remove_the_status`
- **Un'immunità con una condizione d'uso toglie lo status mentre vale**: durante l'azione con l'abilità indicata toglie lo status già addosso e i suoi derivati, come ogni immunità; tolto, non torna dopo l'azione (D216, D203). — test: `test_pacchetto_e.py::test_an_immunity_with_a_usage_condition_removes_the_status_while_it_holds`
- **Uno status che è un tratto resta, anche diventando immuni**: lo status legato a una fonte resta finché si ha la fonte; l'immunità ne ferma gli effetti, compreso il danno (D217). — test: `test_pacchetto_e.py::test_a_status_held_as_a_trait_stays_when_immune_and_does_no_damage`
- **Uno status applicato a chi lo ha come tratto vive a parte**: nasce come istanza sua, il tratto resta com'è, e agiscono tutti e due finché l'altro non scade (D223). — test: `test_pacchetto_f.py::test_the_same_status_applied_to_who_has_it_as_a_trait_is_an_instance_of_its_own`

## Status che stanno insieme: la regola di ramo

- Ogni status ha `unibile` (sì/no): dice se gli status che discendono da lui possono stare insieme sullo stesso portatore. Se non dichiarato si eredita; un capostipite che non dichiara nulla vale «no» (D122). — test: `test_d120_d122.py::test_the_eighteen_cases_of_the_authors_simulation`
- Per due status si risale al primo antenato in comune e vale il suo `unibile`; uno status e un suo discendente hanno per antenato comune lo status stesso. Due status senza antenati in comune convivono sempre (D122). — test: `test_d120_d122.py::test_the_eighteen_cases_of_the_authors_simulation`
- Con più antenati comuni alla stessa distanza vale «no» se anche uno solo lo dice (D122). — test: `test_d120_d122.py::test_the_eighteen_cases_of_the_authors_simulation`
- Quando non possono convivere resta: 1) il derivato, se uno discende dall'altro; 2) altrimenti quello con la priorità più alta; 3) a parità, il nuovo arrivato. L'altro si toglie con `rimuovi` (D122). — test: `test_d120_d122.py::test_the_eighteen_cases_of_the_authors_simulation`
- Ogni status ha una priorità (intero, predefinito 1; numero più basso, precedenza più alta), ereditata come `unibile`. La regola di ramo ha priorità 1 (D122). — test: `test_d120_d122.py::test_branch_rule_table_of_d122`
- Uno status può dichiarare l'eccezione «si unisce comunque» con una priorità propria: se è più alta di quella della regola convive anche dove il ramo dice «no»; a parità vince «no». L'eccezione opposta («non si unisce mai») non esiste (D122). — test: `test_d120_d122.py::test_the_eighteen_cases_of_the_authors_simulation`
- Un'abilità passiva può dare la stessa eccezione agli status applicati da chi la possiede; il valore sta sull'istanza (D122). — test: `test_d120_d122.py::test_a_passive_gives_the_exception_to_the_statuses_its_owner_applies`
- «Forma» dichiara `unibile` = no: una trasformazione è l'applicazione di uno status derivato da «Forma», e si ha una sola forma per volta (D122). — test: `test_d120_d122.py::test_category_is_gone_for_everyone_and_forma_declares_no`
- **Lo stesso status riapplicato** non passa dalla regola di ramo: segue la logica degli stack (D122). — test: `test_d120_d122.py::test_the_eighteen_cases_of_the_authors_simulation`
- La regola vale anche dove uno status si applica senza il motore (consegna di una concessione, blocco) (D122). — test: `test_d120_d122.py::test_the_branch_rule_also_where_a_status_is_applied_without_the_engine`

## Combinazioni

- Una regola di combinazione è un dato del catalogo creato dal Master: due status e un risultato. L'ordine non conta; vale anche per i derivati; l'elenco parte vuoto (D12). — test: `test_status.py::test_combination_rule_routes`, `test_status.py::test_rules_hold_for_derived_statuses`
- Il risultato può essere vuoto: accettata la combinazione, i due status si tolgono e non nasce nulla («Assiderato» + «Scottato» → niente, o → «Ustione da freddo») (D122). — test: `test_d120_d122.py::test_a_combination_with_an_empty_result_removes_both`
- Quando a un portatore arriva uno status che con uno presente corrisponde a una regola, nasce una richiesta `combinazione_status`, chiunque abbia applicato lo status, dentro e fuori dagli scontri. Lo status si applica subito: la combinazione non blocca mai lo scontro (D12, D52). Vedi richieste. — test: `test_status.py::test_matching_rule_opens_a_request_without_blocking_the_fight`, `test_status_istanze.py::test_combination_request_when_the_master_applies_outside_a_fight`
- Le combinazioni sono proposte: il sistema le riconosce e non le applica mai da solo. Con più combinazioni possibili il Master le vede tutte e ne sceglie al massimo una (D12, D122). — test: `test_status.py::test_several_alternatives_are_all_proposed_and_one_is_chosen`
- Accettare rimuove i due status e applica il risultato; rifiutare chiude la richiesta e non succede altro (D12). — test: `test_status.py::test_accepting_removes_the_two_and_applies_the_result`, `test_status.py::test_rejecting_changes_nothing`
- Il risultato dura quanto suggerisce la sua definizione, altrimenti un turno; il Master lo cambia accettando con modifiche (D45). — test: `test_passo6c2.py::test_bagnato_is_a_catalog_status_and_the_example_rule_works`, `test_status.py::test_accepting_modified_applies_the_chosen_result`
- Regola di ramo e combinazioni sono indipendenti: nessuna incompatibilità automatica fra status «opposti» (D122). — test: `test_d120_d122.py::test_assiderato_and_scottato_live_together_and_propose_the_combination`

## Alla scadenza applica

- Uno status può avere «alla scadenza applica»: un'applicazione di status completa (status, durata, stack, intensità, probabilità), nella stessa forma di ogni veicolo (D113, D131). — test: `test_d131_d132.py::test_stack_perennial_and_the_shape_is_the_one_of_every_application`, `test_d131_d132.py::test_probability_is_a_roll_and_a_failed_roll_gives_nothing`
- Quando un'istanza scade per durata, lo stesso portatore riceve lo status indicato. Rimossa prima del tempo (a mano, dissolta) non applica nulla (D113, D134). — test: `test_d113_d.py::test_in_combat_all_in_expires_and_sfortuna_arrives_by_itself`, `test_d113_d.py::test_in_combat_all_in_removed_early_gives_nothing`, `test_d113_d.py::test_out_of_combat_all_in_removed_by_hand_gives_nothing`
- I campi vuoti valgono uno stack e intensità 0 (D131). — test: `test_d131_d132.py::test_empty_fields_are_one_stack_intensity_zero_and_the_suggested_duration`
- La durata può essere di tutti e tre i tipi: secondi, perenne, finché l'origine lo mantiene (D131). Vedi tempo e durate. — test: `test_d131_d132.py::test_stack_perennial_and_the_shape_is_the_one_of_every_application`, `test_d131_d132.py::test_while_the_origin_maintains_it_in_a_fight_and_it_ends_when_the_origin_falls`
- L'origine dello status che arriva è quella dello status scaduto (D131). — test: `test_d131_d132.py::test_the_poison_applied_by_an_ability_gives_its_origin_to_the_weakness`, `test_d131_d132.py::test_the_origin_carries_over_and_the_chain_keeps_it`
- Esempi: «Veleno» che alla scadenza applica «Debolezza» al 20% per un'ora; «All In» (60 secondi) che alla scadenza applica «Sfortuna» per 24 ore (D113, D131). — test: `test_d131_d132.py::test_poison_then_weakness_at_20_percent_for_an_hour_in_a_fight`, `test_d131_d132.py::test_poison_then_weakness_out_of_a_fight_while_time_passes`, `test_d113_d.py::test_out_of_combat_all_in_expires_and_the_debt_arrives`

## Comportamenti

- **Danno e cura a turno** (Veleno, Bruciatura, Sanguinamento, Rigenerazione) agiscono per il tempo trascorso, anche fuori dagli scontri, fino alla scadenza: 3 turni rimasti = 3 scatti. Il risultato non dipende da come si divide il tempo (D39, D48). — test: `test_passo6c2.py::test_poison_acts_once_for_every_turn_that_passes_until_it_expires`, `test_passo6c2.py::test_result_does_not_depend_on_how_time_is_split`
- Il danno a turno ha il suo tipo e le resistenze vi si applicano; il danno puro è una scelta esplicita, mai il valore predefinito. Un danno a turno senza tipo non agisce (D127). — test: `test_d127_d130.py::test_a_burning_aura_is_reduced_by_fire_resistance_and_a_pure_one_is_not`, `test_d127_d130.py::test_a_tick_without_type_does_not_act_and_the_master_reads_why`
- **Un danno o una cura a turno può essere una percentuale della vita massima** di chi lo porta, invece di un numero di punti vita: lo dice lo status, o l'abilità passiva (D703). — test: `test_d703_trappole.py::test_la_percentuale_vale_per_le_cure_e_per_ogni_vita`
- Il danno inflitto da uno status è danno vero: togliere lo status non lo restituisce. Se uno status deve restituire qualcosa quando finisce, lo scrive la sua meccanica (D70). — test: `test_regole_status.py::test_the_damage_of_a_status_is_not_given_back_when_it_is_removed`
- Uno status che abbassa un massimo porta giù il valore; quando il massimo risale, il valore resta (D70). Vedi modificatori. — test: `test_passo8.py::test_a_value_is_never_read_above_a_lowered_maximum`
- **Riflesso**: chi crea lo status sceglie il tipo del danno riflesso, obbligatorio; le resistenze di chi colpisce si applicano a quel tipo («Spine» è fisico) (D128). — test: `test_d127_d130.py::test_reflected_damage_has_its_type_and_the_attackers_resistances_apply`, `test_d127_d130.py::test_the_seed_spine_is_physical_and_shields_absorb_reflected_damage`
- **Legame** e **Provocazione** descrivono una relazione nel tempo fra due creature: sono status, e il «chi» sta sull'istanza (chi l'ha applicato). Un'abilità passiva può applicarli, non contenerli: l'editor rifiuta una passiva con quel comportamento (D123). — test: `test_d123.py::test_a_passive_with_provocation_or_bond_behaviour_is_refused_and_points_to_the_status`
- «Guardiano» è una passiva con l'innesco «quando vieni colpito» che applica «Provocazione» a chi ha colpito: il provocato deve bersagliare il guardiano (D123). — test: `test_d123.py::test_guardian_provokes_who_hit_him_and_the_provoked_must_hit_the_guardian`, `test_engine.py::test_taunt_forces_target`
- Un legame permanente (famiglio ed evocatore) è uno status applicato quando la relazione nasce (D123). — test: `test_d344_d350.py::test_d344_un_famiglio_e_un_esemplare_legato_al_pg`, `test_regole_status.py::test_the_permanent_bond_of_a_familiar_is_a_status_applied_when_the_relation_is_born`
- La quota di danno che passa al legato conserva il tipo del colpo e le sue resistenze vi si applicano; si calcola dopo le resistenze del bersaglio; un colpo puro dà una quota pura (D129). — test: `test_d127_d130.py::test_the_bond_share_keeps_the_fire_type_and_the_linked_resistance_applies`, `test_d127_d130.py::test_a_linked_creature_immune_to_fire_takes_nothing`, `test_d127_d130.py::test_a_pure_hit_gives_a_pure_share`
- Il danno arrivato tramite un legame non passa di nuovo per un altro legame; la quota è danno subìto, non un colpo, e non fa scattare «quando vieni colpito» (D129). — test: `test_d127_d130.py::test_mutual_bonds_pass_the_damage_once_and_terminate`, `test_d127_d130.py::test_the_bond_share_keeps_the_fire_type_and_the_linked_resistance_applies`
- **Scudo**: assorbe danni fino al suo valore, poi il danno passa ai PV (D52). — test: `test_engine.py::test_shield_absorbs_then_hp`, `test_passo6c2.py::test_a_hit_goes_through_shield_statuses_and_a_correction_does_not`
- **Aura**: è un'abilità passiva di chi la possiede; agli altri arriva uno status che porta i bonus e ricorda la sua origine. I compagni portano lo status, non la passiva (D123). Vedi tempo e durate per «finché l'origine lo mantiene». — test: `test_d124_d126.py::test_the_aura_reaches_the_paladin_and_two_companions_and_remembers_its_origin`
- **Esecuzione**: sotto la soglia porta la vita del bersaglio a zero; non è un danno e non ha tipo. Le resistenze non contano, nessuna quota passa per un legame, non scattano gli inneschi del danno subìto; scattano gli inneschi della morte (D130). — test: `test_d127_d130.py::test_an_execution_kills_a_target_resistant_to_every_damage_type`, `test_d127_d130.py::test_an_execution_fires_the_death_triggers`
- **Salvavita**: ferma la morte, anche per esecuzione: il bersaglio resta a 1 PV e lo status si consuma (D130). — test: `test_engine.py::test_cheat_death_once`, `test_d127_d130.py::test_an_execution_is_not_damage_invulnerable_and_bond_do_not_matter_but_the_lifesaver_does`
- Se e quando uno scudo o un salvavita dati da un'abilità tornano interi lo dice la meccanica di quell'abilità: durata, ricarica, usi (D119). Vedi abilità.
- Lo scudo di una passiva speso fuori dagli scontri resta speso fra un passaggio di tempo e l'altro, e torna solo con la sua ricarica (D215). Lo scudo è uno solo: uno scontro comincia con quello che resta e ciò che spende resta speso dopo (D219). Vedi tempo e durate. — test: `test_pacchetto_e.py::test_a_passive_shield_spent_out_of_fights_stays_spent_until_its_recharge`, `test_pacchetto_f.py::test_a_fight_starts_with_the_shield_left_and_saves_what_it_spends`
- «Invulnerabile» vuol dire «non subisce danni»: ferma i danni, non l'esecuzione, che non è un danno; l'esecuzione la ferma il Salvavita (D130, D189). — test: `test_d127_d130.py::test_an_execution_is_not_damage_invulnerable_and_bond_do_not_matter_but_the_lifesaver_does`
- Il danno puro ignora ogni riduzione: vedi modificatori (D191).

## Morte, riposo, fine scontro

- Alla morte il portatore perde gli status che ha addosso, buoni e cattivi, tranne quelli con il flag `persiste_alla_morte`, che si eredita per derivazione. Il Master può correggere a mano (D50). — test: `test_passo6c2.py::test_death_clears_statuses_except_the_persistent_ones_and_applies_its_two`
- Dopo la pulizia la morte applica due status del catalogo, «Debolezza post-mortem» (−10% a tutte le statistiche, 1 ora) e «Slancio di rinascita» (+50% EXP, 30 minuti), trovati dal flag e non dal nome (D50, D71, D72). — test: `test_passo6c2.py::test_death_statuses_are_found_by_flag_not_by_name`, `test_passo8.py::test_death_malus_lowers_every_stat_and_stacks`
- Morire di nuovo con il malus addosso lo somma (due morti in un'ora: −20%); il bonus non si somma: resta uno e torna alla durata piena (D57, D58). — test: `test_passo6c3.py::test_dying_again_stacks_the_malus_and_only_renews_the_bonus`
- Il riposo del gruppo fa passare il tempo nel contesto «riposo»: le durate scorrono e gli status scadono se arrivano a zero; poi si tolgono gli status con il flag `rimosso_dal_riposo`, ereditato per derivazione. Gli altri restano (D56). — test: `test_passo6c3.py::test_rest_lets_statuses_run_and_removes_only_the_flagged_ones`
- Gli status di controllo (Stordito, Sonno, Congelato, Silenzio…) restano dopo lo scontro; il Master fa passare il tempo o li toglie a mano (D49). — test: `test_passo6c2.py::test_control_statuses_stay_and_bond_and_taunt_end_with_the_fight`
- La chiusura di uno scontro non fa passare tempo: ogni altro status resta addosso con la durata che gli resta, anche un turno solo (6 secondi), ed entra così nello scontro seguente se nessun tempo passa in mezzo; lo consuma il tempo che passa (D15, D545). — test: `test_passo6c2.py::test_d545_a_short_status_outlives_the_fight_until_time_passes`
- Che cosa fa la chiusura di uno scontro alle durate (status «finché l'origine lo mantiene», gruppo): vedi tempo e durate (D126).
- Uno status con il comportamento «finisce con lo scontro» (Legame, Provocato e ciò che ne deriva) si toglie alla chiusura dello scontro, qualunque sia la sua durata (D51, D133). — test: `test_passo6c2.py::test_control_statuses_stay_and_bond_and_taunt_end_with_the_fight`
- Morte e riposo del portatore valgono anche per gli status «finché l'origine lo mantiene» (D124). — test: `test_d124_d126.py::test_the_bearer_dies_and_loses_it_like_any_other_status`
- Ciò che applica una passiva (un'aura) non si smette volontariamente: smettere vale per ciò che mantiene un'attiva prolungata. Si toglie negli altri casi di D124 o a mano dal Master (D190). — test: `test_pacchetto_c.py::test_what_a_passive_applies_is_not_stopped_voluntarily_in_or_out_of_a_fight`, `test_pacchetto_c.py::test_what_an_active_ability_maintains_is_stopped_voluntarily`

## Non deciso

Nessuna voce.

## Da fare nel programma

- Niente, per ora.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Criterio, nessun test diretto

- Ciò che accade da solo è effetto dello status, ciò che si possiede o si usa è un'abilità concessa (D113).
