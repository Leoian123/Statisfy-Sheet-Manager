# Esiti del giro dell'11/12/2026 su DA_RIVEDERE

Una riga per ogni voce di [DA_RIVEDERE_2026-12-11.md](DA_RIVEDERE_2026-12-11.md) (spostato com'era: i suoi link relativi
valgono dalla cartella sopra). Le voci puntate di una sezione sono numerate `·1`, `·2`…; `b` le domande in fondo, `t` le
righe di una tabella. `P`, `Q`, `V` sono le voci di [DA_RIVEDERE.md](../DA_RIVEDERE.md) dell'11/12.

- **superata, fatta o risposta**: una decisione, il codice o una correzione l'ha chiusa; le note di lavoro sono «storia».
- **vale: test**: c'è e la guarda il test citato, eseguito nel giro. **provata l'11/12**: non aveva un test, ora sì (salvo dove è detto).
- **da correggere**, **domanda**, **a schermo**: aperte.

| Esito | Voci |
|---|---|
| superata, fatta o risposta | 657 |
| vale: test | 339 |
| provata l'11/12 | 7 |
| da correggere | 19 |
| domanda | 4 |
| a schermo | 90 |
| **Totale** | **1116** |

## 1. Passo 3 — Statistiche

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Flag di nascita (scelta tecnica 33). Una statistica nuova con codice… | vale: test | `test_statistiche.py::test_new_luck_and_faith_stats_are_born_with_their_flag` |
| 2 | Il nome di una statistica è del catalogo (scelta tecnica 34).… | vale: test | `test_statistiche.py::test_stat_name_belongs_to_the_catalog` |
| 3 | Manca l'editor del catalogo delle statistiche: cambiare codice, nome… | superata, fatta o risposta | fatto: `test_editor_catalogo.py::test_statistics_editor` |

## 2. Passo 4 — Risorse e tempo

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il KI segue ancora la statistica KI (scelta tecnica 49). Chi ha la… | superata, fatta o risposta | D37; `test_passo6c1.py::test_stat_and_resource_that_follows_it_are_assigned_and_removed_together` |
| 2 | Quattro campi in più rispetto allo schema approvato (scelta tecnica… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Arrotondamento e secondi avanzati (scelta tecnica 53). Ogni scatto è… | superata, fatta o risposta | superata da D38 (valori esatti); `test_passo6c1.py::test_regeneration_does_not_depend_on_how_time_is_split` |
| 4 | Il KI negli scontri ora sale di un intero (scelta tecnica 54): +17… | superata, fatta o risposta | superata da D38 (valori esatti); `test_passo6c1.py::test_regeneration_does_not_depend_on_how_time_is_split` |
| 5 | Gli HP si rigenerano davvero quando il Master fa passare il tempo… | vale: test | `test_risorse.py::test_master_advances_time_out_of_combat` |
| 6 | Mancano gli editor: creare una risorsa o un contesto, cambiare una… | superata, fatta o risposta | fatto: `test_editor_catalogo.py::test_resources_editor_creates_edits_and_validates` |
| 7 | Far passare il tempo non tocca effetti e ricariche della scheda, che… | superata, fatta o risposta | superata da D39; `test_passo6c1.py::test_time_advanced_by_the_master_wears_cooldowns` |
| 8 | La rigenerazione nello scontro è calcolata all'inizio dello scontro… | superata, fatta o risposta | superata: il motore rilegge la rigenerazione a ogni azione (backend/app/portatore_motore.py:408) |
| 9 | Gli scontri vanno chiusi prima di applicare la revisione (D4): nello… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 10 | La modalità dimostrativa del frontend (senza server) tiene una sua… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 11 | Sezione PNG, modello «personaggio»: è un'opzione dei preset oggi non… | superata, fatta o risposta | resta un'opzione dei preset non usata (backend/app/png/dati.py:66) |
| 12 | Nello scontro il Master corregge a mano solo Vita, Mana e Stamina di… | provata l'11/12 | le altre risorse si correggono con la rettifica (D225): `test_da_rivedere.py::test_lo_scontro_vede_la_rettifica_fatta_a_scontro_aperto` |

## 3. Passo 5 — Sfere e dei

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Campi in più rispetto allo schema approvato (scelta tecnica 69) e una… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Analoga, opposta e note sui gradi sono vuote (scelta tecnica 72).… | superata, fatta o risposta | campi descrittivi, nessuna regola li legge (D31) |
| 3 | I tipi di danno delle meccaniche non vengono ancora dalle sfere… | superata, fatta o risposta | D41; `test_passo6c1.py::test_one_catalog_source_for_damage_types` |
| 4 | Riferimenti per nome che restano fino al passo 7, tutti dentro dati… | superata, fatta o risposta | i riferimenti sono per id: `test_passo7c.py::test_stored_mechanics_hold_only_references` |
| 5 | Rinominare una sfera non cambia il suo codice. Il nome è della voce;… | vale: test | `test_editor_catalogo.py::test_spheres_editor_and_compatibility`, `test_sfere_dei.py::test_pure_sphere_is_a_flag_never_a_name` |
| 6 | Mancano gli editor: creare o modificare una sfera, i giudizi di… | superata, fatta o risposta | fatto: `test_editor_catalogo.py::test_spheres_editor_and_compatibility`, `test_editor_catalogo.py::test_domains_and_gods_editor` |
| 7 | Il testo «sfera pura» dentro il campo di Spatium e Tempus («… · sfera… | vale: test | `test_editor_catalogo.py::test_spheres_editor_and_compatibility`, `test_sfere_dei.py::test_pure_sphere_is_a_flag_never_a_name` |
| 8 | «Umbris» è un alias di Umbranis (scelta tecnica 75): vale per la… | vale: test | `test_editor_catalogo.py::test_spheres_editor_and_compatibility`, `test_sfere_dei.py::test_pure_sphere_is_a_flag_never_a_name` |
| 9 | La modalità dimostrativa del frontend (senza server) non ha la… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |

## 4. Passo 6a — Catalogo degli status

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il passo 6 è diviso in due. 6a (questo): catalogo degli status,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Un campo in più rispetto allo schema approvato (scelta tecnica 89):… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Due differenze di comportamento, tutte e due volute da D4 (domande 1… | vale: test | `test_status.py::test_threshold_transformation_is_still_automatic`, `test_status.py::test_derived_status_inherits_through_the_whole_chain` |
| 4 | Una differenza nelle risposte (scelta tecnica 92): nell'elenco degli… | vale: test | `test_status.py::test_public_state_hides_the_catalog_and_instances_carry_the_id` |
| 5 | L'editor delle meccaniche lascia ancora scrivere un nome di status… | superata, fatta o risposta | D356; `test_d356.py::test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato` |
| 6 | Le meccaniche salvate tengono il nome dello status, non l'id (scelta… | superata, fatta o risposta | D356; `test_d356.py::test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato` |
| 7 | Status di base di un'etichetta (scelta tecnica 84). Se un giorno il… | vale: test | `test_editor_catalogo.py::test_a_flag_set_in_the_editor_is_what_the_engine_reads` |
| 8 | Il portatore di una richiesta di combinazione è «il combattente n1… | superata, fatta o risposta | `test_status_istanze.py::test_fight_request_names_the_bearer_and_survives_the_fight`, `test_status_istanze.py::test_combination_request_when_the_master_applies_outside_a_fight` |
| 9 | Nessuna richiesta di combinazione fuori dagli scontri (scelta tecnica… | superata, fatta o risposta | `test_status_istanze.py::test_fight_request_names_the_bearer_and_survives_the_fight`, `test_status_istanze.py::test_combination_request_when_the_master_applies_outside_a_fight` |
| 10 | Il Master toglie ancora uno status da un combattente indicandolo con… | superata, fatta o risposta | anche per istanza: `test_status_istanze.py::test_fight_sees_what_the_master_does_outside_and_removes_by_instance` |
| 11 | Mancano editor e schermate: creare o modificare uno status, crearne… | superata, fatta o risposta | fatto: `test_editor_catalogo.py::test_status_editor_creates_derives_and_validates`, `test_editor_catalogo.py::test_combinations_by_id` |
| 12 | Annullare un'azione dello scontro non ritira le richieste di… | vale: test | `test_status.py::test_late_decisions_fail_cleanly_and_stay_open` |
| 13 | Il DB reale non è ancora stato migrato da nessun passo (è senza… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 5. Passo 6b — Status addosso, durate, creature

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Differenze visibili, tutte decise (SCHEMA §12, punti 4–6). L'elenco… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Differenze nelle risposte del programma, tutte in aggiunta: | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Lo scontro tiene una copia degli status, non solo gli id (scelta… | vale: test | `test_status_istanze.py::test_a_stale_fight_version_writes_nothing_on_the_bearers` |
| 4 | Tre campi in più rispetto allo schema approvato (scelta tecnica 103)… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 5 | Chi ha causato uno status non si salva (scelta tecnica 104). Dentro… | superata, fatta o risposta | `test_passo6c3.py::test_every_instance_records_where_it_comes_from`, `test_pacchetto_f.py::test_the_author_of_a_status_is_found_by_who_caused_it` |
| 6 | Gli esemplari delle creature restano salvati dopo lo scontro, con PV… | superata, fatta o risposta | D234–D235; `test_d234_d237.py::test_d235_sospeso_lascia_il_tavolo_chiuso_per_sempre` |
| 7 | La voce del bestiario nasce dal nome, all'avvio dello scontro (scelta… | superata, fatta o risposta | D68; `test_d68.py::test_a_known_name_proposes_like_the_id` |
| 8 | «Usa abilità» dalla scheda non è cambiato: gli status diventano… | superata, fatta o risposta | D52; `test_passo6c2.py::test_ability_used_from_the_sheet_applies_statuses_on_the_bearer` |
| 9 | La «Fine turno» della plancia a scontro aperto fa scalare gli status… | domanda | Q1; oggi: `test_da_rivedere.py::test_la_fine_turno_della_plancia_a_scontro_aperto_fa_passare_un_turno_in_piu` |
| 10 | Solo i PG nella schermata. Le rotte valgono anche per PNG ed… | superata, fatta o risposta | D502, D508; `test_d502_status_scontro.py::test_status_a_una_creatura` |
| 11 | «Il tempo passa» vale solo per i PG, come al passo 4. Per le creature… | superata, fatta o risposta | `test_pacchetto_b.py::test_time_passes_out_of_fights_for_the_npcs_and_creatures_of_the_group` |
| 12 | Durata predefinita (scelta tecnica 108). Senza una durata vale quella… | vale: test | `test_d4_d41_d131.py::test_an_empty_duration_is_the_suggested_one_and_the_probability_is_rolled_like_the_effects` |
| 13 | Gli scontri vanno chiusi prima di applicare la revisione (D4). Uno… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | «Mantenuto: stop» ora rilegge risorse e status prima di agire, come… | vale: test | `test_portatore_motore.py::test_rileggi_brings_in_what_changed_outside` |
| 15 | Il DB reale non è ancora stato migrato da nessun passo: al primo… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 6. Passo 6c-1 — D37, D38, D39 (ricariche), D40, D41, D43

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il passo 6c è diviso in due. 6c-1 (questo): rigenerazione esatta,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Lo schema approvato è cambiato in quattro punti, tutti decisi… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | dio.dominio (testo) è rimasto nel database, non più letto né… | superata, fatta o risposta | superata da D152; `test_d152.py::test_every_starting_god_has_its_own_domain_found_by_key` |
| 4 | Cambi nelle risposte del programma: | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 5 | Una barra può mostrare un numero che non basta a pagare (99,6 si… | superata, fatta o risposta | D54; `test_passo6c2.py::test_resource_values_are_written_rounded_down_and_kept_exact` |
| 6 | Gli errori di arrotondamento sono trascurabili ma esistono. I valori… | vale: test | `test_passo6c1.py::test_vit_4_recovers_24_hp_in_an_hour_however_time_is_split` |
| 7 | Ricariche: quelle «in tempo reale» degli scontri non scalano. Una… | superata, fatta o risposta | D73; `test_d61_d73.py::test_engine_counts_a_long_cooldown_in_game_seconds` |
| 8 | Ricariche: la «Fine turno» della plancia a scontro aperto le fa… | domanda | Q1 (la stessa domanda di 5.9) |
| 9 | «Chi è immune allo status Veleno è immune al suo danno» (D41) non è… | superata, fatta o risposta | `test_d4_d41_d131.py::test_whoever_is_immune_to_poison_takes_no_poison_damage_and_follows_derivation` |
| 10 | Il tipo di danno di un miracolo non deriva ancora dal dominio del suo… | superata, fatta o risposta | `test_passo7d.py::test_miracle_damage_without_a_type_takes_the_god_domain` |
| 11 | Le meccaniche salvate tengono il nome del tipo di danno (scelta… | superata, fatta o risposta | `test_passo6c1.py::test_mech_damage_types_are_checked_where_the_catalog_is`, `test_passo7c.py::test_stored_mechanics_hold_only_references` |
| 12 | Un tipo di danno sconosciuto non viene più rifiutato dove non c'è il… | vale: test | `test_passo6c1.py::test_engine_without_a_catalog_knows_only_the_system_types` |
| 13 | Non esiste ancora una schermata per le risorse del catalogo. Creare… | superata, fatta o risposta | fatto: `test_editor_catalogo.py::test_resources_editor_creates_edits_and_validates` |
| 14 | Modello 47 della Forgia (scelta tecnica 142): parte da «30 MP» per… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 15 | I test che usavano «Carica» come etichetta ora usano una risorsa di… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 16 | Il DB reale non è ancora stato migrato da nessun passo: al primo… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 7. Passo 6c-2 — D42, D47–D54: un solo elenco di status

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Revisione 0011. Aggiunge due colonne a status_istanza e scrive nel… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Due campi in più rispetto allo schema su ogni status addosso:… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Le durate suggerite sono una proposta (D47): la tabella è in… | vale: test | `test_passo6c2.py::test_seed_statuses_have_a_suggested_duration_and_the_master_gets_it_by_default` |
| 4 | I due status della morte non cambiano i numeri (scelta 159): −10% e… | superata, fatta o risposta | passo 8; `test_passo8.py::test_death_malus_lowers_every_stat_and_stacks` |
| 5 | Fuori dagli scontri uno status a turno non ha un autore (scelta 155).… | superata, fatta o risposta | D220; `test_pacchetto_f.py::test_out_of_fights_a_status_without_author_does_not_fire_when_you_hit` |
| 6 | Il limite di 20.000 scatti per volta (scelta 154) si incontra solo… | vale: test | `test_passo6c2.py::test_a_long_time_with_a_tick_status_is_handled` |
| 7 | Ciò che uno status nascosto non può nascondere (scelta 170): | vale: test | `test_passo6c2.py::test_hidden_status_acts_but_never_reaches_the_player_on_the_sheet` |
| 8 | Il registro della plancia di un PG è uno solo, letto dal Master e dal… | vale: test | `test_passo6c2.py::test_hidden_status_in_a_fight_is_not_in_the_state_nor_in_the_log_of_a_player` |
| 9 | Non c'è una schermata per dare uno status nascosto a una creatura o a… | da correggere | P4 |
| 10 | «Usa abilità» dalla scheda ora tiene conto degli status (scelta 161).… | vale: test | `test_passo6c2.py::test_ability_used_from_the_sheet_applies_statuses_on_the_bearer` |
| 11 | Gli effetti scritti a mano rimasti nei dati (scelta 164): nei dati… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 12 | Il database di sviluppo non ha più i tre effetti d'esempio di Kelvin… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 13 | Cambi nelle risposte del programma: | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | Il valore di una risorsa per difetto vale anche nei registri degli… | vale: test | `test_passo6c2.py::test_resource_values_are_written_rounded_down_and_kept_exact` |
| 15 | La finta API del frontend (npm run dev:mock) non ha status addosso:… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 16 | D39 per gli status («il tempo consuma gli effetti, e gli effetti… | vale: test | `test_passo6c2.py::test_result_does_not_depend_on_how_time_is_split` |
| 17 | La «Fine turno» della plancia senza un contesto del turno di scontro… | provata l'11/12 | `test_da_rivedere.py::test_senza_il_contesto_del_turno_la_fine_turno_non_tocca_gli_status` |
| 18 | Il database reale è alla revisione 0010 (dal 24/11/2026, con la copia… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 8. Passo 6c-3 — D55, D56, D57: chi tocca gli status, riposo, morire di nuovo

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il database reale è stato migrato mentre questo passo era in corso, e… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Revisione 0012. Aggiunge tre colonne a status_istanza (l'origine),… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Tre campi in più su ogni status addosso rispetto allo schema (scelte… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 4 | Ciò che un giocatore fa ancora agli status senza usare un'abilità… | domanda | Q1 |
| 5 | Il tiro lo può dire il giocatore, come prima: i dadi sono sul tavolo.… | superata, fatta o risposta | D369; `test_dadi_del_tavolo.py::test_player_rolls_when_allowed_and_they_are_marked` |
| 6 | «Usa abilità» dalla scheda non controlla il turno né le azioni… | vale: test | `test_ability_use.py::test_list_and_preview_and_use_on_spoken_target` |
| 7 | I valori di partenza del riposo sono miei (scelte 182–183): 8 ore… | superata, fatta o risposta | sono dati del catalogo (D26); `test_passo6c3.py::test_rest_is_time_passing_in_the_rest_context` |
| 8 | Una risorsa creata dopo questa revisione non si rigenera nel riposo… | provata l'11/12 | `test_da_rivedere.py::test_una_risorsa_nuova_si_rigenera_nel_riposo_solo_con_una_sua_regola` |
| 9 | Un riposo breve non è più un «tutto pieno». Dieci minuti di riposo… | vale: test | `test_passo6c3.py::test_rest_is_time_passing_in_the_rest_context` |
| 10 | Riposo con un veleno perenne addosso. Il veleno agisce a ogni turno… | vale: test | `test_passo6c2.py::test_perennial_tick_counts_seconds_since_its_last_tick` |
| 11 | Chi è morto e non è rinato riposa come gli altri: gli HP si… | superata, fatta o risposta | D527; `test_d527.py::test_un_morto_non_rigenera` |
| 12 | Il malus della morte non ha un tetto (scelta 189): dieci morti… | superata, fatta o risposta | D527; `test_passo6c3.py::test_dying_again_stacks_the_malus_and_only_renews_the_bonus` |
| 13 | Una sola durata per tutti gli stack del malus (scelta 190): l'ora… | superata, fatta o risposta | D527; `test_passo6c3.py::test_dying_again_stacks_the_malus_and_only_renews_the_bonus` |
| 14 | Cambi nelle risposte del programma: | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 15 | La schermata del riposo è una riga sola sulla plancia del Master:… | a schermo | V8 |

## 9. Passo 7a — Il catalogo delle abilità

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Questo passo è stato scritto in una copia di lavoro separata, non… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Revisione 0013. Crea abilita, incantesimo_sfera e categoria_skill,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Due campi e una tabella in più rispetto allo schema (scelte 195 e… | superata, fatta o risposta | nello schema di oggi; `test_passo7a.py::test_categories_are_a_list_curated_by_the_master` |
| 4 | L'elenco di partenza delle categorie (scelta 197) è una proposta:… | superata, fatta o risposta | nello schema di oggi; `test_passo7a.py::test_categories_are_a_list_curated_by_the_master` |
| 5 | Le conoscenze delle sfere si chiamano come la sfera («Vis», «Aqua»),… | vale: test | `test_passo7a.py::test_seed_categories_and_one_knowledge_per_sphere` |
| 6 | «Assegna a un PG» scrive ancora la copia sulla scheda (scelta 207).… | superata, fatta o risposta | `test_passo7b.py::test_forge_assigns_old_library_entries_through_the_catalog` |
| 7 | Un nome doppio ora ferma il wizard di incantesimi e miracoli (scelta… | vale: test | `test_passo7a.py::test_names_are_unique_inside_the_same_kind` |
| 8 | Dentro la meccanica non tutto è ancora un riferimento (scelta 201).… | superata, fatta o risposta | `test_passo7c.py::test_stored_mechanics_hold_only_references`, `test_passo7c.py::test_engine_matches_cited_abilities_by_id_and_logs_names` |
| 9 | Le etichette di un incantesimo non sono ancora derivate dalle sue… | superata, fatta o risposta | D368: le etichette sono voci; `test_d368.py::test_il_motore_confronta_le_etichette_per_id` |
| 10 | Il motore con i riferimenti agli status (scelta 202): funziona, ma… | superata, fatta o risposta | `test_passo7c.py::test_stored_mechanics_hold_only_references`, `test_passo7c.py::test_engine_matches_cited_abilities_by_id_and_logs_names` |
| 11 | Una richiesta di incantesimo approvata con un nome già nel catalogo… | vale: test | `test_passo7a.py::test_an_approved_spell_request_enters_the_catalog_once` |
| 12 | Una sfera creata in futuro deve ricevere la sua conoscenza. La… | vale: test | `test_passo7a.py::test_seed_categories_and_one_knowledge_per_sphere` |
| 13 | La modalità di prova del frontend (senza server) mostra il catalogo… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 14 | I test del server vogliono il frontend compilato. Un test… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 10. Passo 7b — Le abilità dei personaggi

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Questo passo è stato scritto in una copia di lavoro separata, non… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Revisione 0014. Crea pg_abilita e particolarita, vuote. Nessun dato… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Da questo passo ciò che assegni dalla Forgia non si usa in scontro… | superata, fatta o risposta | passo 7c e D112; `test_passo7c.py::test_battle_uses_only_catalog_instances`, `test_passo8.py::test_a_specialization_acts_through_modifiers` |
| 4 | Tre differenze rispetto allo schema, già riportate in SCHEMA §4.3 e… | vale: test | `test_passo7b.py::test_database_keeps_a_branch_on_the_same_bearer`, `test_passo7b.py::test_branches_follow_the_derivation_of_the_catalog` |
| 5 | Che la definizione di un ramo derivi da quella della madre non lo… | vale: test | `test_passo7b.py::test_database_keeps_a_branch_on_the_same_bearer`, `test_passo7b.py::test_branches_follow_the_derivation_of_the_catalog` |
| 6 | Le abilità vecchie dalla scheda non si modificano più (scelta 229):… | superata, fatta o risposta | D59, D107; `test_d107.py::test_the_sheet_has_none_of_the_removed_keys`, `test_passo7c.py::test_forge_no_longer_blocks_or_forces_on_missing_spheres` |
| 7 | Un PG appena creato nasce ancora con l'abilità di classe scritta… | superata, fatta o risposta | D59, D107; `test_d107.py::test_the_sheet_has_none_of_the_removed_keys`, `test_passo7c.py::test_forge_no_longer_blocks_or_forces_on_missing_spheres` |
| 8 | «Definisci evoluzione» lavora ancora sulle abilità vecchie: scrive la… | superata, fatta o risposta | D59, D107; `test_d107.py::test_the_sheet_has_none_of_the_removed_keys`, `test_passo7c.py::test_forge_no_longer_blocks_or_forces_on_missing_spheres` |
| 9 | La Forgia controlla ancora le sfere sulle skill vecchie. «Non… | superata, fatta o risposta | D59, D107; `test_d107.py::test_the_sheet_has_none_of_the_removed_keys`, `test_passo7c.py::test_forge_no_longer_blocks_or_forces_on_missing_spheres` |
| 10 | Aprire un ramo a mano non richiede il grado X (scelta 217): è nelle… | vale: test | `test_passo7b.py::test_a_second_branch_on_one_cycle_warns_and_one_after_relearning_does_not` |
| 11 | Non c'è un limite al numero di varianti di un incantesimo o di un… | superata, fatta o risposta | D112: nessun limite di sistema |
| 12 | Le specializzazioni non agiscono ancora. Si salvano e si leggono; sui… | superata, fatta o risposta | passo 7c e D112; `test_passo7c.py::test_battle_uses_only_catalog_instances`, `test_passo8.py::test_a_specialization_acts_through_modifiers` |
| 13 | I PNG scritti a mano non hanno una schermata per le abilità. Il… | a schermo | V1 |
| 14 | L'editor di una particolarità scrive solo effetti ed etichette… | vale: test | `test_passo7b.py::test_a_particolarita_only_adds_to_the_base` |
| 15 | Due Master che modificano insieme la stessa istanza: vince l'ultimo.… | superata, fatta o risposta | scelta tecnica (D31): vince l'ultimo, nessuna perdita per il tavolo con un Master |
| 16 | Durante la prova nel browser il server di sviluppo del frontend ha… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 17 | Provato nel browser: dare un'abilità, aprire un ramo, assegnare una… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 11. Passo 7c — L'uso delle abilità

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Questo passo è stato scritto in una copia di lavoro separata: la… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Dopo questo passo i cinque PG in scontro hanno solo l'attacco base,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Revisione 0015. Crea uso_abilita, uso_nodo, roll_nodo. Su… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 4 | Campi in più rispetto allo schema, già riportati in SCHEMA §3.4, §4.6… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 5 | Con quale grado agisce un incantesimo (scelta 249) e da quale nodo si… | superata, fatta o risposta | D62–D64; `test_passo7c.py::test_paradigm_of_a_spell_is_the_sphere_tree_and_overcast_is_computed_at_cast` |
| 6 | L'overcast non cambia nessun numero (scelta 252). Oggi è… | superata, fatta o risposta | superata: `test_backlash.py::test_il_lancio_registra_il_backlash_e_la_regola_lo_cambia` |
| 7 | Il contraccolpo resta com'era: la percentuale è nella meccanica, e… | superata, fatta o risposta | superata: il d100 decide (`test_backlash.py::test_il_d100_applica_lo_status_della_fascia`) |
| 8 | I miracoli sulle schede non si usano più, come ogni abilità vecchia.… | superata, fatta o risposta | D59, D107; `test_d107.py::test_no_code_reads_the_removed_columns`, `test_passo7c.py::test_battle_uses_only_catalog_instances` |
| 9 | Un talento o un titolo con una meccanica che si lancia non entra più… | superata, fatta o risposta | D59, D107; `test_d107.py::test_no_code_reads_the_removed_columns`, `test_passo7c.py::test_battle_uses_only_catalog_instances` |
| 10 | L'abilità di classe di un PG appena creato è ancora scritta sulla… | superata, fatta o risposta | D59, D107; `test_d107.py::test_no_code_reads_the_removed_columns`, `test_passo7c.py::test_battle_uses_only_catalog_instances` |
| 11 | Uno scontro aperto prima dell'aggiornamento prosegue: alla prima… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 12 | I tiri fatti prima con una skill allegata si leggono com'erano: il… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 13 | «Ripeti ultimo» sui tiri salta le skill di prima e lo dice. | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | L'opzione «forza» resta nelle rotte della Forgia e delle richieste di… | vale: test | `test_passo7c.py::test_forge_no_longer_blocks_or_forces_on_missing_spheres` |
| 15 | Un'evocazione con un nome nuovo crea una voce nel bestiario, come… | vale: test | `test_passo7c.py::test_summon_and_stat_change_reach_the_engine_by_id` |
| 16 | Uno status che modifica una statistica del catalogo si salva con il… | superata, fatta o risposta | passo 8; `test_passo8.py::test_modifica_status_on_a_catalog_statistic_now_changes_the_sheet` |
| 17 | I PNG non entrano negli scontri (scelta 271). Le loro abilità si… | superata, fatta o risposta | D224; `test_d224_d228.py::test_d224_a_png_enters_the_fight_and_is_hit` |
| 18 | Il giocatore non vede lo storico d'uso delle sue abilità: lo vede il… | da correggere | P5 |
| 19 | Il simulatore indica le abilità con la loro chiave. Le sezioni… | vale: test | `test_passo7c.py::test_engine_keys_abilities_by_id_not_by_name` |
| 20 | La modalità di prova del frontend (senza server) non ha abilità del… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 21 | Il confronto prima/dopo ha usato 30 abilità di prova date dal… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 22 | Durante le prove il controllo dei tipi del frontend ha scritto il suo… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 23 | Provato nel browser: dare un'abilità, la scelta del nodo e l'overcast… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 12. Editor del catalogo

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | È stato scritto in una copia di lavoro separata, sul ramo… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Nessuna revisione nuova. Le tabelle c'erano tutte. Non ho trovato… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Uno status che non è nel catalogo ora è rifiutato dagli editor… | superata, fatta o risposta | D356: si crea abbozzo; `test_d356.py::test_d356_lo_status_nasce_abbozzo_dall_editor_e_il_master_lo_completa` |
| 4 | Cambiare il codice di una statistica emergente è permesso, ma lascia… | superata, fatta o risposta | superata dal punto 14.3 (scelta 505) |
| 5 | Il codice di una risorsa e di una sfera, e la chiave di un dio, non… | vale: test | `test_editor_catalogo.py::test_resources_editor_creates_edits_and_validates` |
| 6 | Fede e Fortuna: una statistica sola per flag (scelta 302). L'editor… | vale: test | `test_editor_catalogo.py::test_statistics_editor` |
| 7 | Le quattro statistiche di sistema non ricevono Fede né Fortuna… | vale: test | `test_editor_catalogo.py::test_statistics_editor` |
| 8 | Archiviare il contesto del riposo ferma il «Riposo del gruppo» finché… | provata l'11/12 | `test_da_rivedere.py::test_senza_il_contesto_del_riposo_il_riposo_si_ferma_e_lo_dice` |
| 9 | Assegnare una risorsa dall'editor vale solo per i PG. Il programma sa… | vale: test | `test_risorse.py::test_every_bearer_with_the_resource_regenerates` |
| 10 | Togliere «mostra sulla scheda» a una rigenerazione le toglie la… | vale: test | `test_editor_catalogo.py::test_regeneration_rules_per_context_negative_included` |
| 11 | Il colore di una risorsa è uno dei colori del tema oppure un colore… | a schermo | V1 |
| 12 | Rinominare un dio: il miracolo del catalogo lo segue (lo indica per… | superata, fatta o risposta | D333; `test_editor_catalogo.py::test_renaming_a_god_or_a_domain_keeps_what_was_saved` |
| 13 | Togliere «è un tipo di danno» a uno status è rifiutato se un altro… | vale: test | `test_editor_catalogo.py::test_a_status_as_its_own_damage_type` |
| 14 | La categoria di uno status è un elenco chiuso, oggi solo «forma»… | superata, fatta o risposta | D122: la categoria non c'è più; `test_d120_d122.py::test_category_is_gone_for_everyone_and_forma_declares_no` |
| 15 | Il bestiario non entra ancora negli incontri. La riga di un incontro… | superata, fatta o risposta | D68; `test_d68.py::test_added_to_a_running_battle` |
| 16 | Una specie archiviata si riusa se riscrivi il suo nome in un… | vale: test | `test_editor_catalogo.py::test_a_species_born_in_an_encounter_and_its_exemplars` |
| 17 | La rarità di una creatura è il nome di oggi («Non Comune»), non la… | superata, fatta o risposta | `test_blocco3_catalogo.py::test_la_rarita_si_indica_per_id_chiave_o_nome` |
| 18 | Gli editor sono una scheda sola, «Catalogo», con cinque sezioni… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 19 | La modalità di prova del frontend (senza server) mostra le cinque… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 20 | Il pannello del browser non ha risposto bene durante la prova: alcune… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 13. Passo 7d — Richieste sulle abilità e potenza dei miracoli

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Un miracolo del catalogo non si usa ancora in scontro: lo fa il passo… | superata, fatta o risposta | passo 7c; `test_passo7c.py::test_miracle_power_reaches_the_engine_from_the_catalog` |
| 2 | Il Master può ancora aprire un ramo a mano fuori dalla chiusura di un… | vale: test | `test_passo7b.py::test_a_second_branch_on_one_cycle_warns_and_one_after_relearning_does_not` |
| 3 | Un intervallo o dei dadi, in un modello convertito, diventano la… | vale: test | `test_passo7d.py::test_template_conversion_keeps_the_effect` |
| 4 | Il modello «incantesimo» convertito vale 22,5 e non cresce con il… | vale: test | `test_passo7d.py::test_template_conversion_keeps_the_effect` |
| 5 | Un miracolo non può più usare «15–30 × efficacia» né il… | vale: test | `test_passo7d.py::test_counts_do_not_scale_and_the_old_multiplier_is_gone`, `test_passo7d.py::test_power_base_only_in_miracles_and_needs_both_numbers` |
| 6 | Il favore non fa più nulla da solo. La reputazione verso un dio resta… | superata, fatta o risposta | D147, D333; `test_d145_d151.py::test_devotion_and_the_favour_of_the_god_stay_separate` |
| 7 | «Fuori dominio» nel wizard è solo un'etichetta: non alza più il… | vale: test | `test_passo7d.py::test_forge_miracle_has_no_requirements_and_saves_a_and_b` |
| 8 | Voti, tabù e «contro la volontà del dio» restano testi nella libreria… | vale: test | `test_passo7d.py::test_forge_miracle_has_no_requirements_and_saves_a_and_b` |
| 9 | La specializzazione di un miracolo non può usare la potenza (scelta… | superata, fatta o risposta | D112; `test_pacchetto_b.py::test_a_miracle_variant_using_its_power_is_a_source_too` |
| 10 | Chi ha proposto una skill nuova ne risulta il creatore nel catalogo,… | vale: test | `test_passo7d.py::test_miracle_request_exists_only_when_accepted_even_modified` |
| 11 | Un miracolo richiesto non si modifica dopo l'invio: il giocatore lo… | vale: test | `test_hardening.py::test_withdraw_cannot_rewrite` |
| 12 | La richiesta di specializzazione resta aperta se il Master abbassa il… | superata, fatta o risposta | D154; `test_d153_d158.py::test_the_master_lowering_the_grade_below_x_withdraws_the_request` |
| 13 | Il punto 12 dell'editor del catalogo si chiude qui: il confronto… | superata, fatta o risposta | D147, D333; `test_d145_d151.py::test_devotion_and_the_favour_of_the_god_stay_separate` |
| 14 | La schermata delle decisioni per la combinazione di status è quella… | da correggere | P3 |
| 15 | La scala del favore resta fra i dati della Forgia (favor), ma il… | superata, fatta o risposta | D147, D333; `test_d145_d151.py::test_devotion_and_the_favour_of_the_god_stay_separate` |
| 16 | Nella prova del browser il pannello non dava immagini: ho letto testi… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 14. Correzioni dopo l'audit dei passi 7a–7d

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Non l'ho aperto nel browser. Le modifiche all'interfaccia sono… | a schermo | V1 |
| 2 | La parte facoltativa B non è fatta (scelta 514): l'editor delle… | superata, fatta o risposta | D356; `test_d356.py::test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato` |
| 3 | Il codice di una statistica emergente non si cambia più (scelta 505).… | superata, fatta o risposta | scelta 505, mai contestata |
| 4 | Il riepilogo di un miracolo nato da una richiesta è cambiato: ora… | vale: test | `test_audit7.py::test_miracle_carries_its_god_as_a_derived_label` |
| 5 | forge_entries.name e data.name di una voce con definizione: il nome… | vale: test | `test_audit7.py::test_library_entries_store_ids_and_no_copies`, `test_audit7.py::test_forge_entries_foreign_keys` |
| 6 | data.assignedTo: il PG scelto nel wizard, doppione di assigned_to.… | vale: test | `test_audit7.py::test_library_entries_store_ids_and_no_copies`, `test_audit7.py::test_forge_entries_foreign_keys` |
| 7 | Id di PG dentro il JSON, senza foreign key: party ed expByPc di un… | vale: test | `test_audit7.py::test_library_entries_store_ids_and_no_copies`, `test_audit7.py::test_forge_entries_foreign_keys` |
| 8 | La voce di un PNG tiene una copia della scheda del PNG com'era alla… | vale: test | `test_audit7.py::test_library_entries_store_ids_and_no_copies`, `test_audit7.py::test_forge_entries_foreign_keys` |
| 9 | Classi, razze, titoli, oggetti non sono ancora entità. Nelle loro… | superata, fatta o risposta | D357; `test_d357_d360.py::test_d357_l_abilita_iniziale_di_una_classe_e_una_concessione` |
| 10 | Le richieste di incantesimo (tickets.meta): la bozza del giocatore… | vale: test | `test_audit7.py::test_library_entries_store_ids_and_no_copies`, `test_audit7.py::test_forge_entries_foreign_keys` |
| 11 | Le abilità scritte sulle schede prima del catalogo (skills,… | superata, fatta o risposta | D107; `test_d107.py::test_the_old_columns_are_gone_from_models_and_database` |
| 12 | scontri.encounter_id indica una voce della libreria senza foreign… | vale: test | `test_scontri.py::test_start_from_forge_encounter` |
| 13 | status_istanze.py legge la tabella status direttamente, mentre… | vale: test | `test_audit7.py::test_services_do_not_import_routers_and_only_one_module_touches_forge_entries` |
| 14 | Le rotte della Forgia leggono campaigns, characters e npcs… | vale: test | `test_audit7.py::test_services_do_not_import_routers_and_only_one_module_touches_forge_entries` |

## 15. Passo 8 — I modificatori

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il valore di una riga può essere vuoto (scelta 604): SCHEMA §3.8 dice… | vale: test | `test_backlash_fasce.py::test_una_riga_senza_valore_prende_l_intensita_per_il_suo_fattore` |
| 2 | «Tutte le statistiche» sono undici righe, una per statistica (scelta… | vale: test | `test_passo8.py::test_seed_of_death_modifiers_equals_the_revision_and_covers_new_statistics` |
| 3 | Il malus della morte non ha ancora un tetto (punto 12 del passo… | superata, fatta o risposta | D527 |
| 4 | La fonte non si sceglie nell'editor (scelta 601). D17 dice che è un… | superata, fatta o risposta | lo dice chi concede (D17, D25); `test_d113_b.py::test_every_collected_modifier_says_which_effect_it_is` |
| 5 | Parametri delle formule: ne hanno uno solo cinque derivate (scelta… | superata, fatta o risposta | D412: le derivate sono voci; `test_d410_d415.py::test_una_derivata_cambiata_dal_catalogo_cambia_la_scheda` |
| 6 | Il Bonus EXP non viene applicato da nessun calcolo. Lo «Slancio di… | superata, fatta o risposta | D527; `test_d527.py::test_il_bonus_exp_moltiplica_l_exp` |
| 7 | A scontro aperto la scheda si rilegge a ogni azione (scelta 615).… | vale: test | `test_passo8.py::test_an_open_fight_follows_the_sheet_at_the_next_action` |
| 8 | Uno status che cambia una statistica (non una derivata) a scontro… | vale: test | `test_passo8.py::test_an_open_fight_follows_the_sheet_at_the_next_action` |
| 9 | Il simulatore non carica gli status, come prima; però le statistiche… | vale: test | `test_passo8.py::test_status_changes_totals_maxima_and_derived_and_explains_it` |
| 10 | L'anteprima della creazione e del level up non conta gli status… | superata, fatta o risposta | D504: l'anteprima parte dalla scheda; `test_d504_difetti.py::test_l_anteprima_del_level_up_conta_gli_oggetti` |
| 11 | La scheda di combattimento di un PNG (sezione PNG) conta gli status… | vale: test | `test_passo6c1.py::test_the_pair_holds_for_an_npc_and_for_any_resource_that_follows_a_stat` |
| 12 | Gli oggetti che danno Fede non entrano nella potenza: era già così.… | superata, fatta o risposta | `test_oggetti_b.py::test_an_item_with_faith_raises_the_miracle_power` |
| 13 | status.mech resta una colonna vuota (scelta 621). Proposta: toglierla… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | Le immunità non sono state fatte (punto 9 del passo 6c-1): non sono… | superata, fatta o risposta | `test_d4_d41_d131.py::test_immunity_is_a_passive_behaviour_with_a_list_of_statuses_as_its_datum` |
| 15 | Nello stato salvato di uno scontro c'è un campo in più, calcolo, solo… | vale: test | `test_passo8.py::test_public_fight_state_does_not_carry_the_calculation` |
| 16 | Durante il lavoro tsc -b ha riscritto due file di cache nella… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 17 | Nella prova del browser il pannello non era a schermo: ho letto testi… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 16. Passo 9 — Titoli e concessioni

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Sui dati reali i titoli di oggi smettono di contare (scelte 711–712,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Un'abilità concessa ha un'istanza (scelta 703), mentre SCHEMA §3.7b… | vale: test | `test_passo7b.py::test_instance_points_to_the_definition_and_copies_nothing` |
| 3 | Una passiva del catalogo cambia i numeri di chiunque la conosca… | vale: test | `test_passo8.py::test_a_known_passive_carries_modifiers_and_a_source_never_does` |
| 4 | «Re dei Giochi» ha rarità vuota e l'attiva non ha costo né ricarica:… | superata, fatta o risposta | `test_d113_d.py::test_the_seed_catalog_of_re_dei_giochi` |
| 5 | L'avviso alla scadenza è un tipo di richiesta nuovo (avviso), non una… | vale: test | `test_passo9.py::test_a_status_with_the_warning_flag_warns_the_master_when_it_expires` |
| 6 | Il motore scrive nello stato di uno scontro gli status scaduti a fine… | vale: test | `test_passo9.py::test_a_status_with_the_warning_flag_expiring_in_a_fight_warns_the_master` |
| 7 | I dati di esempio (sviluppo e test) hanno ora i titoli delle schede… | vale: test | `test_passo9.py::test_the_titles_column_is_computed_from_held_titles` |
| 8 | Il diario allega ancora i titoli scritti sulla scheda (scelta 723): è… | superata, fatta o risposta | D107; `test_d107.py::test_the_journal_attaches_a_held_catalog_title_by_id` |
| 9 | La Forgia del titolo sceglie ancora per nome il titolo da cui evolve… | vale: test | `test_passo9.py::test_the_forge_title_wizard_creates_a_catalog_title` |
| 10 | Il suggerimento «Talento» del tiro riconosce ancora per nome il… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 11 | La Forgia di uno scontro (/api/forge/board) mostra anche gli status… | vale: test | `test_forge.py::test_live_encounter_and_board` |
| 12 | Tornando alla 0017 le abilità concesse restano ai personaggi come… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 17. Passo 10 — Talenti

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Un talento può cambiare i numeri e concedere abilità (scelta 802),… | vale: test | `test_passo10.py::test_talent_modifiers_enter_the_single_calculation_as_passive`, `test_passo10.py::test_trait_grants_follow_the_talent_and_an_endowment_stays` |
| 2 | Il catalogo è vuoto e nessun talento è stato convertito (scelta 800).… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Il talento «Re dei Giochi» di Dante resta scritto sulla scheda. Per… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 4 | Il Bonus Fortuna sulla plancia è sempre una voce a parte (scelta… | vale: test | `test_table.py::test_fortuna_for_dante` |
| 5 | I PNG possono possedere talenti nello schema e nel servizio, ma non… | superata, fatta o risposta | D143; `test_d139_d143.py::test_the_master_manages_npc_talents_with_the_same_routes` |
| 6 | Un talento scritto sulla scheda con una meccanica passiva non entra… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 7 | Una pagina di diario con un talento allegato prima del passo 10 viene… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 8 | I tiri fatti prima con un talento allegato per nome restano com'erano… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 9 | L'anteprima del level up non vede i bonus dei talenti. POST… | superata, fatta o risposta | D504; `test_d504_difetti.py::test_l_anteprima_del_level_up_conta_gli_oggetti` |
| 10 | Tornando alla 0018 le definizioni dei talenti restano nel database… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 11 | I dati di esempio non hanno talenti nel catalogo (scelta 814): in… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 12 | Restano nel programma, senza più un uso, i pezzi dei talenti scritti… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 13 | La Forgia di classi e razze scrive ancora testo libero per il… | superata, fatta o risposta | D357; `test_d357_d360.py::test_d357_talenti_razziali_lingue_e_abilita_di_un_titolo_sono_concessioni` |
| 14 | magia.talenti è un numero della scheda (i gradi di talento magico),… | superata, fatta o risposta | D398; `test_d396_d400.py::test_d398_il_campo_scritto_a_mano_non_c_e_piu` |
| 15 | Chiude il punto 10 del passo 9: il suggerimento «Talento» del tiro… | vale: test | `test_passo10.py::test_no_talent_is_recognised_by_name` |
| 16 | L'editor delle concessioni è un pezzo solo, usato da titoli e talenti… | a schermo | V2 |
| 17 | Nel diario, il dettaglio di un tiro allegato ora somma tutti i bonus… | a schermo | V15 |
| 18 | Non ho provato le schermate nel browser. Vedi PASSO10.md. | a schermo | V2 |

## 18. Passo 11 — Classi e razze

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate nuove non sono state aperte in un browser. Passano il… | a schermo | V2 |
| 2 | Sui dati reali la classe negli elenchi è vuota finché non la assegni… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Un personaggio nuovo non ha più l'abilità iniziale (scelta 912). È la… | superata, fatta o risposta | D406; `test_d406_d409.py::test_le_classi_concedono_la_loro_abilita_di_partenza` |
| 4 | classe.equip_iniziale non era nello schema (scelta 907), e l'editor… | superata, fatta o risposta | D170, D527; `test_d527_b.py::test_il_kit_sta_nella_dotazione_comune_e_non_nelle_classi` |
| 5 | Contano tutte le classi acquisite (scelta 902): è una lettura di… | vale: test | `test_passo11.py::test_a_character_has_a_list_of_classes_and_the_last_is_current`, `test_passo11.py::test_what_a_class_gives_bound_and_unbound` |
| 6 | classe non è più un campo bloccato ma un campo del Master rifiutato… | vale: test | `test_passo11.py::test_a_player_proposes_and_only_the_outcome_applies` |
| 7 | I preset dei PNG non sono stati toccati (scelta 918). Compongono… | superata, fatta o risposta | D515; `test_d515_preset.py::test_il_png_nato_riceve_per_id` |
| 8 | I rapporti fra razze della Forgia restano testo («Umani: Alleati»):… | superata, fatta o risposta | testi descrittivi senza effetti (D6) |
| 9 | Abilità iniziale, equipaggiamento e talenti di una classe della… | superata, fatta o risposta | D357; `test_d357_d360.py::test_d357_l_abilita_iniziale_di_una_classe_e_una_concessione` |
| 10 | I modelli di razza della Forgia non sono nel catalogo (scelta 910):… | superata, fatta o risposta | testi descrittivi senza effetti (D6) |
| 11 | Il diario e gli altri testi liberi che nominano una classe o una… | superata, fatta o risposta | testi descrittivi senza effetti (D6) |
| 12 | La modalità dimostrativa del frontend (npm run dev:mock) non ha i… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 13 | La richiesta voce_catalogo copre solo classi e razze (scelta 919).… | superata, fatta o risposta | D6; `test_pacchetto_b.py::test_every_catalog_entry_type_is_proposed_with_the_same_request` |
| 14 | Tornando alla revisione di prima le voci restano nel catalogo senza… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 15 | Unione con il passo 10: vedi PASSO11.md, «Rimane da fare». | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 19. D68 — Il Bestiario propone livello e rarità all'incontro

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate non sono state aperte in un browser. Passano il… | a schermo | V7 |
| 2 | Un nome già nel Bestiario propone anche senza scegliere la specie… | vale: test | `test_d68.py::test_a_known_name_proposes_like_the_id` |
| 3 | Dare un nome proprio scioglie il legame, nelle schermate (scelta… | da correggere | P6 |
| 4 | Il livello di base di una specie va da 0 a 9.999, quello di una riga… | da correggere | P6 |
| 5 | L'esemplare non salva la rarità (scelta 1205): dopo la nascita si… | vale: test | `test_d68.py::test_explicit_values_win_and_belong_to_the_exemplar` |
| 6 | Le righe degli incontri salvati prima hanno la rarità con il nome e… | vale: test | `test_d68.py::test_forge_encounter_rows`, `test_d68.py::test_rarity_keys_read_like_names_in_the_encounter_numbers` |
| 7 | Una bozza di incontro lasciata aperta prima di D68 ha la rarità con… | vale: test | `test_d68.py::test_forge_encounter_rows`, `test_d68.py::test_rarity_keys_read_like_names_in_the_encounter_numbers` |
| 8 | Il Bestiario della Forgia si legge quando apri la pagina: una specie… | a schermo | V8 |
| 9 | Ho toccato due righe di rules.py (testo dell'EXP e materiali del… | vale: test | `test_d68.py::test_forge_encounter_rows`, `test_d68.py::test_rarity_keys_read_like_names_in_the_encounter_numbers` |

## 20. Dopo D61–D82 — parte A: concessioni vincolate e bonus come passive (D69, D76, D80, D82)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Un bonus non vincolato resta quando togli la fonte (D80 alla… | vale: test | `test_d113_c.py::test_an_unbound_row_added_to_a_held_source_is_delivered_at_once_and_a_bound_one_follows_the_source` |
| 2 | La revisione, invece, converte non vincolato (scelta 1008), come dice… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Nell'editor il bonus nuovo nasce non vincolato (il predefinito). Per… | superata, fatta o risposta | D80, D172; `test_passo9.py::test_a_grant_changes_between_bound_and_unbound` |
| 4 | Le passive dei bonus compaiono fra le abilità del personaggio, una… | vale: test | `test_d81.py::test_unbound_grants_are_untouched_and_a_passive_is_never_doubled` |
| 5 | ~~Finché D81 non è fatto, un'abilità vincolata che smette di valere… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 6 | I flag di classe non seguono la classe attuale (scelta 1004): vedi… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 7 | Un talento non vincolato che cambia il tetto: perso il talento, la… | vale: test | `test_d113_b.py::test_a_cap_raised_by_a_title_a_status_or_a_specialization_counts` |
| 8 | Sul tetto vale anche somma (scelta 1012); D69 nomina imposta e… | vale: test | `test_d80_d82.py::test_d69_crit_90_is_cut_to_75_and_a_cap_modifier_lifts_it`, `test_d80_d82.py::test_cap_modifiers_follow_d17_whoever_grants_them` |
| 9 | «Togliere» il tetto non ha un valore speciale: lo porti a 100 o più… | vale: test | `test_d80_d82.py::test_d69_crit_90_is_cut_to_75_and_a_cap_modifier_lifts_it`, `test_d80_d82.py::test_cap_modifiers_follow_d17_whoever_grants_them` |
| 10 | In scontro il tetto ora taglia anche ciò che uno status aggiunge dal… | vale: test | `test_d80_d82.py::test_the_cap_is_the_last_step_in_a_fight_too` |
| 11 | Se alzi la rarità di una definizione, i possessori sotto salgono… | vale: test | `test_passo10.py::test_give_change_rarity_and_remove` |
| 12 | Uno status che era concesso «finché si possiede la fonte» e diventa… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 13 | Lo status vincolato si chiama ancora tratto nelle risposte e nello… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | La modalità dimostrativa del frontend calcola ancora il tetto come un… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 15 | Tornando alla revisione 0020 si perde quali concessioni erano tratto,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 21. Dopo D61–D82, parte B — Istanze multiple, grado nella sfera, potenza dei miracoli, ricariche lunghe

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate nuove non sono state aperte in un browser. Passano il… | a schermo | V3 |
| 2 | «Torna ai fondamentali» non passa da te (scelta 1101). D62 dice che… | vale: test | `test_d61_d73.py::test_the_player_goes_back_to_the_fundamentals_for_his_own_character_only` |
| 3 | Con una specializzazione valgono solo le sue passive, non quelle… | superata, fatta o risposta | superate da D84; `test_d84_d86.py::test_d84_the_whole_chain_of_ancestors_applies_but_not_siblings_nor_descendants` |
| 4 | Tacciono solo le passive che agiscono in un'azione (scelta 1119): un… | superata, fatta o risposta | superate da D84; `test_d84_d86.py::test_d84_the_whole_chain_of_ancestors_applies_but_not_siblings_nor_descendants` |
| 5 | Una skill eseguita con una sua specializzazione non conta un uso su… | vale: test | `test_d61_d73.py::test_a_specialization_is_also_the_discipline_it_derives_from_and_not_the_reverse` |
| 6 | Un ramo non si esegue più con la skill madre (scelta 1117). Prima si… | vale: test | `test_d61_d73.py::test_a_specialization_is_also_the_discipline_it_derives_from_and_not_the_reverse` |
| 7 | Nel pannello d'azione due istanze della stessa abilità sono due voci… | vale: test | `test_d61_d73.py::test_the_chosen_node_decides_grade_passives_and_where_the_use_is_recorded` |
| 8 | Ogni istanza ha la sua ricarica (scelta 1133): con due «Dardo Arcano»… | superata, fatta o risposta | superata da D86; `test_d84_d86.py::test_d86_two_instances_of_dardo_arcano_share_one_cooldown` |
| 9 | Il grado nella sfera ha due forme, non una base a sé (scelta 1122):… | vale: test | `test_d61_d73.py::test_sphere_grade_is_a_quantity_formulas_may_cite_and_nothing_implicit` |
| 10 | c vale 1 anche per i miracoli che esistevano (scelta 1128): al grado… | vale: test | `test_d61_d73.py::test_the_third_coefficient_lives_on_the_miracle_and_the_editor_previews_by_grade` |
| 11 | Un mese vale 30 giorni e un anno 365 (scelta 1135): il mondo non ha… | superata, fatta o risposta | D315; `test_regni.py::test_d315_l_anno_di_gioco_ha_360_giorni` |
| 12 | A scontro aperto vale la ricarica dello stato del motore (scelta… | superata, fatta o risposta | D226; `test_d224_d228.py::test_d226_a_recharge_started_on_the_board_blocks_the_open_fight` |
| 13 | Il tempo passa al più 366 giorni per volta (scelta 1140): una… | provata l'11/12 | provata l'11/12 dalla rotta: un secondo oltre i 366 giorni è rifiutato («deve essere al massimo 31622400»); il tetto è un limite tecnico e non segue l'anno di 360 giorni |
| 14 | L'editor della meccanica ora ha la ricarica (scelta 1139). Nei wizard… | vale: test | `test_d61_d73.py::test_a_cooldown_can_last_days_months_or_years_of_game_time` |
| 15 | Un'abilità vincolata a una fonte non si riapprende (scelta 1104). Se… | vale: test | `test_d81.py::test_giving_a_granted_skill_makes_it_personal_beside_the_grant` |
| 16 | Le istanze di prima di D62 con più cicli chiusi non sono state… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 17 | Tornando alla revisione di prima le istanze in più si uniscono… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 18 | File condivisi con le parti A e C: app/titoli.py (la ricarica di «All… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 19 | La revisione 0022 segue la 0021 della parte A. | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 22. Dopo D61–D82 — D81: istanza personale e status come fonte

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate nuove non sono state aperte in un browser. Passano il… | a schermo | V3 |
| 2 | Livello concesso a X più istanza personale a X vale X, non 20 (scelta… | superata, fatta o risposta | D89, D91; `test_d88_d90.py::test_loan_sword_ii_granted_at_x_plus_5_then_plus_1` |
| 3 | Se il personaggio è più in alto del livello concesso vale il suo… | superata, fatta o risposta | D89, D91; `test_d88_d90.py::test_loan_sword_ii_granted_at_x_plus_5_then_plus_1` |
| 4 | Chi conosce già l'abilità riceve anche il livello concesso (scelta… | vale: test | `test_d81.py::test_giving_a_granted_skill_makes_it_personal_beside_the_grant` |
| 5 | Il grado di un'abilità concessa non si corregge più sulla scheda… | vale: test | `test_d81.py::test_the_master_raises_the_personal_instance_not_the_granted_level` |
| 6 | Un livello concesso che il Master aveva alzato a mano torna al grado… | vale: test | `test_d81.py::test_the_master_raises_the_personal_instance_not_the_granted_level` |
| 7 | «Senza progresso» è sotto l'1% (scelta 1304): lo 0,5% non basta a… | superata, fatta o risposta | superata dal punto 23.5; `test_d81.py::test_source_lost_with_any_progress_keeps_the_personal_instance_and_its_history` |
| 8 | L'istanza nata al primo uso non compare nel pannello d'azione finché… | vale: test | `test_d81.py::test_first_use_of_a_granted_ability_creates_the_personal_instance_at_zero` |
| 9 | Un'attiva o una passiva concessa non lascia nulla (scelta 1310):… | vale: test | `test_d81.py::test_class_change_ends_bound_grants_and_coming_back_restores_them` |
| 10 | Varianti e specializzazioni sul livello concesso si perdono con lui… | vale: test | `test_d88_d90.py::test_specialisations_and_variants_only_on_the_personal_instance` |
| 11 | Gli usi contati prima di D81 su un'istanza vincolata restano lì… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 12 | Lo status concede solo a PG e PNG (scelta 1319), non agli esemplari… | superata, fatta o risposta | D386, D400; `test_eventi_esemplari.py::test_una_passiva_concessa_conta_sulle_statistiche_dell_esemplare` |
| 13 | Uno status applicato a metà scontro concede: l'abilità compare fra… | vale: test | `test_d81.py::test_a_status_grants_an_ability_for_its_duration` |
| 14 | Uno status avuto senza riga non consegna le sue non vincolate (scelta… | vale: test | `test_d81.py::test_status_grants_follow_the_definition_the_parent_and_the_chain` |
| 15 | Tornando alla revisione 0022 le concessioni degli status si tolgono,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 16 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |

## 23. Dopo D83–D90 — D88, D89, D90: insight, prestito e blocco, consegne degli status

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate nuove non sono state aperte in un browser. Passano il… | a schermo | V3 |
| 2 | Specializzazioni e varianti agganciate a un livello concesso (D89: da… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Il rapporto 1,6 è un seed (scelta 1401). Si cambia da PUT… | da correggere | P7 |
| 4 | «Grado e %» scrive ancora uno a uno (scelta 1402). Il cambio vale… | vale: test | `test_passo7b.py::test_grade_pct_and_cycles_are_set_by_the_master` |
| 5 | Lo 0,5% ora tiene l'istanza nata dal prestito (scelta 1414). Corregge… | vale: test | `test_d88_d90.py::test_the_loan_born_instance_goes_only_if_still_at_grade_i_zero` |
| 6 | Stesso grado → un grado intero, a ogni ricezione. Uno status senza… | vale: test | `test_d88_d90.py::test_snake_bite_delivers_poison_again_at_every_new_application` |
| 7 | Un insight ricalcola il cambio a ogni grado (scelta 1416): chi è al… | vale: test | `test_d88_d90.py::test_insight_values` |
| 8 | La barra nascosta è nascosta dalla schermata (scelta 1413): la… | vale: test | `test_d88_d90.py::test_block_sword_viii_at_iii_and_sword_v_20_at_iii` |
| 9 | Qualsiasi status può fare da blocco (scelta 1406). Non c'è uno status… | vale: test | `test_d88_d90.py::test_a_block_is_validated_never_raises_and_hides_a_hidden_status`, `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped` |
| 10 | Un blocco non tocca padronanza e grado complessivo (scelta 1409): chi… | vale: test | `test_d88_d90.py::test_a_block_is_validated_never_raises_and_hides_a_hidden_status`, `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped` |
| 11 | Il moltiplicatore dei rami vale anche se l'abilità bloccata non è a X… | vale: test | `test_d88_d90.py::test_a_block_is_validated_never_raises_and_hides_a_hidden_status`, `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped` |
| 12 | Con i rami a 0 l'avviso è nella risposta, non fra le richieste… | vale: test | `test_d88_d90.py::test_a_block_is_validated_never_raises_and_hides_a_hidden_status`, `test_d88_d90.py::test_branches_of_a_blocked_mastered_skill_are_slowed_or_stopped` |
| 13 | Il limite di consegne è su ogni concessione, anche di titoli,… | vale: test | `test_d88_d90.py::test_the_limit_is_a_field_of_every_grant_and_the_warning_is_only_for_statuses` |
| 14 | Su una concessione vincolata il limite ferma solo l'insight (scelta… | superata, fatta o risposta | D95; `test_d91_d95.py::test_a_bound_grant_added_later_gives_insight_once_and_never_again` |
| 15 | I punti di un insight si cambiano solo da PATCH /api/insight/{id}:… | da correggere | P8 |
| 16 | Per un PNG non c'è «Riapprendi invece» (scelta 1423). | vale: test | `test_d88_d90.py::test_the_player_may_relearn_instead_of_the_insight` |
| 17 | L'avviso «Insight» resta aperto anche se l'insight viene annullato o… | vale: test | `test_d88_d90.py::test_insight_is_applied_alone_notified_and_survives_the_source` |
| 18 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 19 | File condivisi con D83, D84 e D86: app/models.py, app/main.py,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 20 | La revisione 0024 segue la 0023. | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 24. Dopo D83–D90 — D84, D86: passive degli antenati e ricarica dell'abilità

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate nuove non sono state aperte in un browser. Passano il… | a schermo | V3 |
| 2 | Con più usi la ricarica parte dopo l'ultimo uso (scelta 1513). È «due… | superata, fatta o risposta | D96; `test_d96_d98.py::test_d96_two_uses_one_day_cast_at_midnight_and_at_2359_then_two_uses_at_midnight` |
| 3 | La ricarica resta al personaggio che perde l'abilità (scelta 1518).… | superata, fatta o risposta | D97; `test_d96_d98.py::test_d97_a_cooldown_survives_losing_the_status_that_grants_the_ability` |
| 4 | Una specializzazione non cambia gli usi per ricarica (scelta 1510).… | superata, fatta o risposta | D98; `test_d96_d98.py::test_d98_two_mastered_instances_give_one_use_and_a_specialization_can_declare_two` |
| 5 | Gli usi per ricarica sono almeno 1 e indicano sempre un'abilità… | vale: test | `test_d84_d86.py::test_d86_what_declares_the_uses_names_an_ability_and_gives_at_least_one` |
| 6 | Eseguendo un ramo di una skill ora tace il ramo fratello (scelta… | vale: test | `test_d84_d86.py::test_d84_holds_for_a_skill_too_and_silences_the_sibling_branch` |
| 7 | Le passive fatte di modificatori restano sempre attive (scelta 1503),… | superata, fatta o risposta | D100, D105; `test_d99_d100.py::test_d100_a_sheet_bonus_of_a_sibling_branch_is_silent` |
| 8 | Anche «usi per scontro», cariche e conto dei lanci sono dell'abilità… | vale: test | `test_d84_d86.py::test_d86_in_the_engine_every_use_counter_belongs_to_the_ability` |
| 9 | Chiude i punti 3 e 8 della parte B e il punto 8 di D81: la passiva… | vale: test | `test_d84_d86.py::test_d84_holds_for_a_skill_too_and_silences_the_sibling_branch` |
| 10 | A scontro aperto vale ancora lo stato del motore (scelta 1136):… | superata, fatta o risposta | D226; `test_d224_d228.py::test_d226_a_fight_recharge_is_on_the_table_and_time_outside_counts` |
| 11 | Gli usi contati di una ricarica a turni non escono dallo scontro… | superata, fatta o risposta | D226; `test_d224_d228.py::test_d226_a_fight_recharge_is_on_the_table_and_time_outside_counts` |
| 12 | La spiegazione del calcolo degli usi non è sulla scheda (scelta… | vale: test | `test_d84_d86.py::test_the_number_of_uses_per_cooldown_is_one_without_a_modifier_and_follows_d17` |
| 13 | La revisione 0025 segue la 0023, per ora (scelta 1521): va agganciata… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | Tornando indietro si perdono gli usi contati, i modificatori sugli… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 15 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 16 | File condivisi con le altre parti: app/models.py, app/engine.py,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 25. Dopo D83–D90 — D83: le classi non hanno flag

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate cambiate non sono state aperte in un browser (Catalogo →… | a schermo | V1 |
| 2 | «Mago» concede «Incantatore» non vincolata (scelta 1602). Chi è stato… | superata, fatta o risposta | D527; `test_d527_b.py::test_incantatore_si_eredita_e_si_perde_cambiando_classe` |
| 3 | Chi prende solo una specializzazione di «Mago» non è più incantatore… | superata, fatta o risposta | D527; `test_d527_b.py::test_incantatore_si_eredita_e_si_perde_cambiando_classe` |
| 4 | Il nome e la descrizione della passiva sono proposti: «Incantatore»,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 5 | Se nel catalogo c'era già una passiva di nome «Incantatore», la… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 6 | Il flag sta solo sulle passive (scelta 1600). Su un incantesimo o una… | vale: test | `test_d83.py::test_only_a_passive_carries_a_flag_and_only_a_known_one` |
| 7 | Una passiva con il flag data a un PNG lo rende incantatore per… | vale: test | `test_d83.py::test_the_question_is_about_abilities_never_classes_or_names` |
| 8 | «Incantatore» oggi cambia una sola riga del wizard dell'incantesimo.… | vale: test | `test_d83.py::test_the_question_is_about_abilities_never_classes_or_names` |
| 9 | Tornando alla revisione 0023 chi era incantatore per un titolo, una… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 10 | La revisione 0026 segue per ora la 0023 (scelta 1613): va rimessa in… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 11 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |

## 26. Dopo D91–D100 — D99 (schema), D100: fusione dei nodi e più genitori

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate cambiate non sono state aperte in un browser (abilità… | a schermo | V3 |
| 2 | Tacciono anche le passive di un altro albero (scelta 1716). Usando… | superata, fatta o risposta | D105, D106, D112; `test_d112_a.py::test_a_passive_with_usando_iaido_is_silent_using_the_sibling_branch_and_the_parent` |
| 3 | Chiuso da D105: quali bonus alla scheda sono legati al nodo. Gli… | superata, fatta o risposta | D105, D106, D112; `test_d112_a.py::test_a_passive_with_usando_iaido_is_silent_using_the_sibling_branch_and_the_parent` |
| 4 | Chiuso da D106: chi non agisce ha solo le passive generali. | superata, fatta o risposta | D105, D106, D112; `test_d112_a.py::test_a_passive_with_usando_iaido_is_silent_using_the_sibling_branch_and_the_parent` |
| 5 | Il critico sulla scheda non comprende i bonus delle specializzazioni… | superata, fatta o risposta | D105, D106, D112; `test_d112_a.py::test_a_passive_with_usando_iaido_is_silent_using_the_sibling_branch_and_the_parent` |
| 6 | Per un PNG un bonus legato al nodo non vale mai: i PNG non agiscono… | superata, fatta o risposta | D112, D224; `test_gesto.py::test_a_png_acts_and_a_png_is_a_target` |
| 7 | Chiuso da D106 (scelta 2123): un effetto che dura oltre l'azione… | superata, fatta o risposta | D112; `test_d105_d106.py::test_vale_is_the_only_decision_and_the_action_includes_what_it_creates` |
| 8 | avanza al grado X non è cambiata (scelta 1714): i punti in più… | superata, fatta o risposta | D93; `test_d91_d95.py::test_progress_beyond_x_flows_to_a_new_instance` |
| 9 | Le varianti di tutti i percorsi stanno nel nodo (scelta 1709). Prima… | vale: test | `test_d99_d100.py::test_d100_two_mastered_instances_are_one_node_with_both_passives_and_both_branches` |
| 10 | Il nodo e un'istanza in apprendimento sono ancora due voci nel… | vale: test | `test_d99_d100.py::test_d100_a_mastered_instance_and_one_at_five_stay_two` |
| 11 | Il nodo è la prima istanza arrivata a X, non la più vecchia (scelta… | vale: test | `test_d99_d100.py::test_d100_an_instance_that_reaches_x_by_progress_fuses_and_one_that_goes_back_leaves` |
| 12 | PATCH su un nodo fuso corregge la riga del nodo, non la somma (scelta… | vale: test | `test_d99_d100.py::test_d100_the_use_history_of_fused_paths_is_kept` |
| 13 | Togliere un nodo fuso toglie tutti i suoi percorsi (scelta 1712). | vale: test | `test_d99_d100.py::test_d100_removing_the_node_removes_its_paths_and_a_learning_instance_stays` |
| 14 | D99: i genitori in più non si scrivono da nessuna schermata (scelta… | da correggere | P8 |
| 15 | deriva_catena contiene tutti gli antenati (scelta 1728). Chi leggeva… | vale: test | `test_d99_d100.py::test_d99_the_ancestor_walk_handles_several_parents_and_counts_a_common_ancestor_once` |
| 16 | Tornando alla revisione 0026 si perdono i genitori in più; i percorsi… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 17 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 18 | File condivisi con le altre parti: app/models.py, app/pg_abilita.py,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 27. Dopo D91–D100 — D91–D95: insight in tutti i versi, progresso oltre X, insight una volta

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate non sono state aperte in un browser. Passano il… | a schermo | V3 |
| 2 | La percentuale già maturata conta nella salita (scelta 1800): è… | vale: test | `test_d91_d95.py::test_delivered_higher_the_character_climbs_and_its_path_becomes_insight`, `test_d91_d95.py::test_a_climb_that_reaches_x_merges_with_the_mastered_node` |
| 3 | Consegnato il grado X a chi era al IX, 100%: va a X, 100% e il resto… | vale: test | `test_d91_d95.py::test_delivered_higher_the_character_climbs_and_its_path_becomes_insight`, `test_d91_d95.py::test_a_climb_that_reaches_x_merges_with_the_mastered_node` |
| 4 | Dare punti a un'istanza a X, 100% amplifica (scelta 1811). Vedi… | superata, fatta o risposta | D101; `test_d101_d103.py::test_d101_the_advance_that_reaches_x_passes_its_excess_one_to_one` |
| 5 | Annullato un insight su un'istanza nata, l'istanza resta vuota… | vale: test | `test_d91_d95.py::test_the_climb_is_registered_notified_changed_and_undone` |
| 6 | Per una salita non c'è «Riapprendi invece» (scelta 1810). | vale: test | `test_d91_d95.py::test_the_climb_is_registered_notified_changed_and_undone` |
| 7 | Cambiare i punti di un insight oltre X, 100% è rifiutato (scelta… | vale: test | `test_d91_d95.py::test_the_climb_is_registered_notified_changed_and_undone` |
| 8 | Un insight che porta un'istanza a X non apre la richiesta di… | superata, fatta o risposta | D139; `test_d139_d143.py::test_an_insight_that_brings_an_instance_to_x_opens_the_request` |
| 9 | limite_consegne su una concessione vincolata non fa più nulla (scelta… | da correggere | P8 |
| 10 | Chi aveva già una fonte con una concessione vincolata, senza che il… | vale: test | `test_d91_d95.py::test_a_bound_grant_added_later_gives_insight_once_and_never_again`, `test_d91_d95.py::test_a_bound_grant_gives_insight_at_the_first_arrival_whatever_the_source` |
| 11 | Una concessione vincolata di uno status dà l'insight una volta sola,… | vale: test | `test_d91_d95.py::test_a_bound_grant_added_later_gives_insight_once_and_never_again`, `test_d91_d95.py::test_a_bound_grant_gives_insight_at_the_first_arrival_whatever_the_source` |
| 12 | L'avviso «Insight non applicato» non esiste più. Quelli già aperti… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 13 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 14 | File condivisi con D96–D100: app/models.py, app/pg_abilita.py… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 15 | Cambiare l'oggetto di una concessione esistente azzera il suo conto… | vale: test | `test_d91_d95.py::test_a_grant_row_that_changes_object_is_a_new_grant` |
| 16 | La revisione 0028 segue per ora la 0026 (scelta 1819). | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 28. Dopo D91–D100 — D96, D97, D98: ricarica dal primo uso, ricarica che resta, specializzazioni e usi

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate cambiate non sono state aperte in un browser («Usa… | a schermo | V5 |
| 2 | Chiude i punti 2, 3 e 4 di «D84, D86»: la ricarica parte dal primo… | superata, fatta o risposta | D96–D98; `test_d96_d98.py::test_d96_the_count_starts_the_cooldown_at_the_first_use_with_all_uses_available` |
| 3 | Se gli usi per ricarica salgono mentre la ricarica scorre, l'uso in… | superata, fatta o risposta | D104; `test_d102_d104.py::test_d104_the_count_is_current_uses_minus_spent_never_below_zero` |
| 4 | Un uso contato prima di D96 e mai seguito da una ricarica è condonato… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 5 | Una ricarica in corso scritta prima di D96 vale come usi finiti… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 6 | Una specializzazione può cambiare gli usi di un'abilità che non è la… | superata, fatta o risposta | D100, D105; `test_d96_d98.py::test_d98_d100_the_uses_of_a_specialization_count_only_under_its_node` |
| 7 | Anche il giocatore può proporlo in una richiesta di specializzazione… | vale: test | `test_d112_b.py::test_the_specialization_request_carries_the_ability` |
| 8 | Con D100 una passiva vale solo sotto il suo nodo. Qui il modificatore… | superata, fatta o risposta | D100, D105; `test_d96_d98.py::test_d98_d100_the_uses_of_a_specialization_count_only_under_its_node` |
| 9 | Il test di D98 costruisce due istanze a X della stessa abilità. Con… | superata, fatta o risposta | D100, D105; `test_d96_d98.py::test_d98_d100_the_uses_of_a_specialization_count_only_under_its_node` |
| 10 | A scontro aperto vale ancora lo stato del motore (scelta 1136): un… | superata, fatta o risposta | D226; `test_d224_d228.py::test_d226_a_fight_recharge_is_on_the_table_and_time_outside_counts` |
| 11 | Gli usi di una ricarica a turni non escono dallo scontro (scelta… | superata, fatta o risposta | D226; `test_d224_d228.py::test_d226_a_fight_recharge_is_on_the_table_and_time_outside_counts` |
| 12 | L'elenco delle ricariche sulla plancia ha usi, ma non lo mostra: gli… | vale: test | `test_ability_use.py::test_list_and_preview_and_use_on_spoken_target` |
| 13 | La revisione 0029 segue la 0026, per ora (scelta 1917): va agganciata… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | Tornando indietro si perdono i modificatori sugli usi delle… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 15 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 16 | L'intestazione di DOMANDE_IN_SOSPESO dice ancora «Aperte: nessuna»:… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 17 | File condivisi con le altre parti: app/models.py, app/engine.py,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 29. Dopo D91–D100 — integrazione di D91–D98 con la fusione dei nodi

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate non sono state aperte in un browser. Passano il… | a schermo | V3 |
| 2 | Un avanzamento dato a «Spada XX» già piena apre un nuovo percorso… | vale: test | `test_d99_d100.py::test_d100_where_progress_goes_when_the_ability_is_mastered`, `test_d101_d103.py::test_d101_given_to_the_mastered_node_or_to_the_new_instance_is_the_same` |
| 3 | Chi riceve un insight o un eccesso e arriva a X sparisce nel nodo… | vale: test | `test_d99_d100.py::test_d100_where_progress_goes_when_the_ability_is_mastered`, `test_d101_d103.py::test_d101_given_to_the_mastered_node_or_to_the_new_instance_is_the_same` |
| 4 | Chiuso da D105 (scelta 2103): una specializzazione che dà usi a… | superata, fatta o risposta | D105, D112; `test_d96_d98.py::test_d98_d100_the_uses_of_a_specialization_count_only_under_its_node` |
| 5 | Una concessione vincolata al grado X a chi ha già il nodo apre un… | vale: test | `test_d91_d95.py::test_insight_at_x_opens_a_new_path` |
| 6 | Chiusi all'unione: il punto 16 di «D91–D95», i punti 8, 9, 13 e 16 di… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 7 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |

## 30. Dopo D101–D106 — D101, D103: eccesso oltre X uno a uno, istanze tenute separate

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate non sono state aperte in un browser. Passano il… | a schermo | V3 |
| 2 | Un blocco sull'abilità padroneggiata non riduce più ciò che passa… | vale: test | `test_d101_d103.py::test_d101_a_block_weighs_the_same_whichever_instance_receives_the_points` |
| 3 | La scelta di D103 si fa dopo la consegna, non prima (scelta 2007). La… | vale: test | `test_d101_d103.py::test_d103_only_for_a_climb_only_while_untouched_only_for_ones_own_character` |
| 4 | La scelta scade quando l'istanza cambia (scelta 2008): dopo un… | vale: test | `test_d101_d103.py::test_d103_only_for_a_climb_only_while_untouched_only_for_ones_own_character` |
| 5 | Non c'è il verso contrario: chi ha tenuto separate le istanze e ci… | vale: test | `test_d101_d103.py::test_d103_only_for_a_climb_only_while_untouched_only_for_ones_own_character` |
| 6 | «Tieni separate» c'è solo per i PG, come «Riapprendi invece»: per un… | vale: test | `test_d101_d103.py::test_d103_only_for_a_climb_only_while_untouched_only_for_ones_own_character` |
| 7 | Una salita che aveva superato X, 100% (possibile solo con un percorso… | vale: test | `test_d101_d103.py::test_d103_delivered_at_x_the_separated_instance_is_the_mastered_node` |
| 8 | La modalità dimostrativa del frontend non conosce la rotta nuova. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 9 | Il comando dei test del frontend è npm test (node --test): npx vitest… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 31. Dopo D101–D106 — D105, D106: specializzazioni e passive generali

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate cambiate non sono state aperte in un browser (editor… | a schermo | V6 |
| 2 | Molte specializzazioni di prima smettono di agire. Ogni effetto… | superata, fatta o risposta | D112; `test_d112_b.py::test_a_specialization_grants_a_catalog_ability_and_closes_the_cycle` |
| 3 | Un effetto «Sempre» nella meccanica di una specializzazione è… | superata, fatta o risposta | D112; `test_d112_b.py::test_a_specialization_grants_a_catalog_ability_and_closes_the_cycle` |
| 4 | Lo Scudo lanciato su un alleato non riflette (scelta 2122). Il legame… | superata, fatta o risposta | D112, D120; `test_d112_b.py::test_scudo_riflettente_cast_on_an_ally_makes_the_ally_reflect` |
| 5 | Lo status porta tutte le specializzazioni in effetto nell'azione… | superata, fatta o risposta | D112, D120; `test_d120_d122.py::test_the_addition_is_written_once_at_birth_and_only_with_the_use_condition` |
| 6 | Finché lo status dura valgono anche «quando colpisce» e «quando… | superata, fatta o risposta | D112, D120; `test_d120_d122.py::test_the_addition_is_written_once_at_birth_and_only_with_the_use_condition` |
| 7 | Fuori dagli scontri gli effetti a evento non scattano: il tempo che… | superata, fatta o risposta | D202; `test_pacchetto_e.py::test_out_of_fights_a_when_hit_trigger_fires_on_the_poison_tick` |
| 8 | Un PNG e una creatura non hanno un paradigma negli scontri: per un… | superata, fatta o risposta | D112, D224; `test_gesto.py::test_a_png_acts_and_a_png_is_a_target` |
| 9 | Un effetto mantenuto tiene i valori dell'azione com'erano al lancio… | vale: test | `test_d113_d.py::test_d114_a_strengthened_status_stays_as_it_was_born` |
| 10 | La passiva generale si crea e si assegna a mano, in due gesti (scelta… | superata, fatta o risposta | D112; `test_d112_b.py::test_create_and_grant_in_one_gesture` |
| 11 | Il nome proposto dagli elenchi («Maestria di Spada») è un seed da… | superata, fatta o risposta | D112; `test_d112_b.py::test_create_and_grant_in_one_gesture` |
| 12 | La revisione è la 0030 e segue la 0029: nata come 0032 in parallelo,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 13 | Due test falliscono nella copia di lavoro senza frontend/dist, e non… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 14 | La modalità dimostrativa del frontend non conosce i campi nuovi. | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 15 | File condivisi con le altre parti: app/models.py, app/engine.py,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 32. D107 — Contrazione dei dati scritti prima del catalogo

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Dopo la migrazione le otto schede vere restano senza classe, razza,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | (Chiuso all'unione di D112: la colonna è stata tolta con la revisione… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | Un giocatore che invia un campo tolto riceve 422, non più 403 (scelta… | vale: test | `test_d107.py::test_patching_a_removed_field_is_a_clear_422` |
| 4 | Le passive dei bonus dei titoli compaiono fra le abilità allegabili… | vale: test | `test_d107.py::test_the_journal_attaches_a_known_catalog_ability_by_instance_id`, `test_d107.py::test_saved_attachments_are_snapshots_and_stay` |
| 5 | Un allegato salvato resta anche se il personaggio non possiede più la… | vale: test | `test_d107.py::test_the_journal_attaches_a_known_catalog_ability_by_instance_id`, `test_d107.py::test_saved_attachments_are_snapshots_and_stay` |
| 6 | I dati di esempio non hanno più abilità né talenti (scelta 2218): chi… | superata, fatta o risposta | superata da D414, D467; `test_d410_d415.py::test_il_seed_di_un_db_nuovo_coincide_con_il_file_del_seme` |
| 7 | Test riscritti. Quelli che scrivevano una skill vecchia sulla scheda… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 8 | La trasformazione delle revisioni 0005 e 0006 si riesegue, nei test,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 9 | Le schermate cambiate non sono state aperte in un browser (scheda,… | a schermo | V2 |
| 10 | Il mockup statico (mockup/) mostra ancora le liste vecchie. Non è… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 11 | File condivisi con D108–D111: app/rules.py, app/schemas.py,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 33. D112 — Ogni variazione è un'abilità concessa da una fonte

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il numero «Titoli» scritto a mano è stato tolto, e nei dati veri non… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Nessuna schermata è stata aperta in un browser. Il pacchetto D è nato… | a schermo | V1 |
| 3 | I campi che l'interfaccia si aspetta dal server sono stati scritti… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 4 | Un effetto «al lancio» su una passiva senza condizione d'uso ora… | superata, fatta o risposta | D115; `test_d112_a.py::test_a_passive_without_a_condition_holds_on_the_sheet_and_with_any_ability_in_use` |
| 5 | I nomi delle 30 abilità passive nuove sono proposte (scelte 2363,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 6 | Status. Le 13 righe di modificatore di tre status sono passate a tre… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 7 | Specializzazioni. Nei dati veri non ce n'è nessuna: la conversione… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 8 | status.mech e la tabella status_istanza_specializzazione non ci sono… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 9 | Due chiusure di ciclo che concedono la stessa abilità non sono… | superata, fatta o risposta | D527; `test_d527.py::test_la_seconda_chiusura_con_la_stessa_abilita_da_un_insight` |
| 10 | Una specializzazione non si corregge (scelte 2328, 2392). Si corregge… | vale: test | `test_d112_b.py::test_a_specialization_is_removed_not_corrected`, `test_d112_b.py::test_removing_the_specialization_removes_the_granted_instance` |
| 11 | Togliere una specializzazione toglie l'abilità che concedeva (scelta… | vale: test | `test_d112_b.py::test_a_specialization_is_removed_not_corrected`, `test_d112_b.py::test_removing_the_specialization_removes_the_granted_instance` |
| 12 | Gli usi per ricarica «usando Vis» non contano per Dardo Arcano… | superata, fatta o risposta | D527; `test_d527.py::test_usando_una_sfera_vale_per_chi_lancia_con_un_suo_nodo` |
| 13 | L'intensità di uno status cambia solo se lo applica un'azione (scelta… | vale: test | `test_d112_b.py::test_dardo_velenoso_poisons_20_percent_harder_and_only_through_that_ability` |
| 14 | La stessa passiva da uno status e posseduta di suo conta due volte… | superata, fatta o risposta | D113; `test_d112_e.py::test_a_status_acts_on_its_own_and_is_not_counted_twice` |
| 15 | Una passiva avuta per uno status nascosto non compare al giocatore;… | vale: test | `test_d113_a.py::test_a_hidden_status_shows_what_it_grants_without_its_name` |
| 16 | Il gesto «aggiungi un comportamento» a uno status aggiunge e non… | vale: test | `test_d112_c.py::test_a_status_writes_its_behaviours_in_flags` |
| 17 | Una riga senza valore su una passiva concessa da un titolo o da una… | superata, fatta o risposta | D443, D453; `test_risposte_05_12.py::test_d443_una_protezione_senza_intensita_vale_uno`, `test_blocco3_motore.py::test_d453_un_comportamento_concesso_senza_intensita_vale_la_regola` |
| 18 | Gli avvisi dell'editor non bloccano (scelta 2396): si può salvare una… | a schermo | V1 |
| 19 | ~~I comportamenti concessi da una fonte che non è uno status non… | superata, fatta o risposta | `test_d112_e.py::test_a_counterattack_granted_by_a_talent_fires_when_hit` |
| 20 | Il Bonus Fortuna non entra in nessun tiro in scontro (piano §10). Non… | superata, fatta o risposta | D117; `test_d113_d.py::test_d117_the_luck_bonus_joins_the_actors_hit_roll` |
| 21 | Le creature non hanno abilità del catalogo. Le passive che uno status… | superata, fatta o risposta | D400; `test_d396_d400.py::test_d400_l_esemplare_carica_le_abilita_della_specie_e_la_ricarica_e_sua` |
| 22 | Tornando indietro dalla 0034 le specializzazioni restano convertite e… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 23 | Uno scontro salvato prima di D112 si carica, e i dati di prima… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 24 | Il test sulle parole c'è anche per il backend… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 25 | La modalità dimostrativa del frontend e il mockup statico non… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 26 | docs/API.md ha una sezione «D112» con ciò che vale adesso; le sezioni… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 34. D113–D122

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le schermate nuove non sono mai state aperte in un browser. Editor… | a schermo | V1 |
| 2 | Cambia il tavolo con D122: uno status e un suo derivato non convivono… | vale: test | `test_d120_d122.py::test_branch_rule_table_of_d122`, `test_d120_d122.py::test_category_is_gone_for_everyone_and_forma_declares_no` |
| 3 | La categoria «forma» è diventata un albero. «Forma» (id 71) è il… | vale: test | `test_d120_d122.py::test_branch_rule_table_of_d122`, `test_d120_d122.py::test_category_is_gone_for_everyone_and_forma_declares_no` |
| 4 | La nota sulla scheda di Dante: l'«altro» +25 della Fortuna viene,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 5 | Il danno «puro» e le resistenze (comportamento di oggi, non… | superata, fatta o risposta | D191; `test_d120_d122.py::test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage` |
| 6 | Lo status agisce di nuovo in proprio (D113, revisione 0036):… | vale: test | `test_d113_a.py::test_stun_poison_and_a_thirty_percent_mark_act_from_the_status` |
| 7 | «Re dei Giochi» dà Fortuna +10 e raddoppia il contributo della… | vale: test | `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`, `test_d113_d.py::test_in_combat_the_real_all_in_brings_sfortuna_after_ten_end_turns` |
| 8 | «All In» rende integrale il contributo della Fortuna per 60 secondi;… | vale: test | `test_d113_d.py::test_d113_table_the_luck_contribution_with_the_seed_catalog`, `test_d113_d.py::test_in_combat_the_real_all_in_brings_sfortuna_after_ten_end_turns` |
| 9 | Il Bonus Fortuna entra nei tiri (D117): chi ha la Fortuna colpisce di… | vale: test | `test_d113_d.py::test_d117_with_the_title_all_in_and_sfortuna_in_the_rolls` |
| 10 | Scudo e salvavita di una passiva tornano interi quando finisce la sua… | superata, fatta o risposta | D215, D219; `test_pacchetto_f.py::test_a_shield_exhausted_in_a_fight_comes_back_only_with_its_recharge` |
| 11 | Una resistenza, una vulnerabilità o «Statistica modificata» su una… | vale: test | `test_d120_d122.py::test_a_behaviour_is_saved_only_with_its_datum_and_a_sketch_stays_allowed` |
| 12 | Il tetto del 75% si può cambiare da qualunque fonte (D116); l'editor… | vale: test | `test_d113_b.py::test_a_cap_raised_by_a_title_a_status_or_a_specialization_counts` |
| 13 | «Alla scadenza applica» può indicare lo status stesso (rivista… | vale: test | `test_d113_d.py::test_a_status_that_applies_itself_on_expiry` |
| 14 | Un modificatore sul contributo vale in ogni formula che legge la… | vale: test | `test_d113_b.py::test_a_factor_on_vit_doubles_its_contribution_in_every_formula` |
| 15 | Un effetto aggiunto (D120) nasce solo quando chi applica lo status… | vale: test | `test_d120_d122.py::test_the_addition_is_written_once_at_birth_and_only_with_the_use_condition` |
| 16 | I bonus fissi di una fonte non vincolati sono un dono: restano al… | vale: test | `test_d113_c.py::test_a_bound_row_lasts_while_the_title_is_held_and_an_unbound_one_stays` |
| 17 | Una creatura non ha abilità del catalogo: ciò che uno status le… | superata, fatta o risposta | D400; `test_d396_d400.py::test_d400_una_concessione_nuova_della_specie_arriva_agli_esemplari` |
| 18 | Gli usi per ricarica di una passiva non si scrivono dall'editor… | vale: test | `test_d84_d86.py::test_the_number_of_uses_per_cooldown_is_one_without_a_modifier_and_follows_d17` |
| 19 | Tornando indietro dalla 0036 comportamenti e numeri ripassano su… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 20 | Le revisioni 0036–0042 non sono mai girate sul database vero (che è… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 21 | Le descrizioni nel codice delle classi Status, Titolo, Talento e… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 35. D123–D132

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Schermate provate nel browser il 27/11 su una copia dei dati veri… | a schermo | V1 |
| 2 | «Invulnerabile» non ferma più l'esecuzione (D130: l'esecuzione non è… | superata, fatta o risposta | D130, D189; `test_d127_d130.py::test_an_execution_is_not_damage_invulnerable_and_bond_do_not_matter_but_the_lifesaver_does` |
| 3 | «Spine» ha il tipo fisico (confermato il 27/11): il danno riflesso… | vale: test | `test_d127_d130.py::test_the_seed_spine_is_physical_and_shields_absorb_reflected_damage` |
| 4 | Danno riflesso e quota del legame contano nei totali di danno subìto… | provata l'11/12 | `test_da_rivedere.py::test_il_danno_riflesso_conta_nei_totali` |
| 5 | Uno status con danno a turno e riflesso usa lo stesso tipo per… | vale: test | `test_d127_d130.py::test_a_status_that_inflicts_damage_is_saved_only_with_a_type` |
| 6 | La Sfortuna ricorda l'origine di All In (l'abilità e chi l'ha usata),… | vale: test | `test_d131_d132.py::test_the_origin_carries_over_and_the_chain_keeps_it` |
| 7 | Fuori dagli scontri l'aura si riapplica solo quando qualcuno entra… | superata, fatta o risposta | D527 |
| 8 | Smettere volontariamente una passiva «sempre» dura fino al prossimo… | superata, fatta o risposta | D190; `test_pacchetto_c.py::test_what_a_passive_applies_is_not_stopped_voluntarily_in_or_out_of_a_fight` |
| 9 | Se uno è nello scontro e l'altro no, decide il gruppo: l'aura resta… | superata, fatta o risposta | D192; `test_pacchetto_c.py::test_one_in_a_fight_and_the_other_out_is_not_together` |
| 10 | Un PG a 0 HP fuori dagli scontri non è «morto» per D124: conta solo… | superata, fatta o risposta | D527 |
| 11 | Chi viene rianimato in scontro non riprende gli status che manteneva.… | superata, fatta o risposta | D527 |
| 12 | In un gruppo entrano solo esemplari di creatura già esistenti (nati… | vale: test | `test_d124_d126.py::test_only_the_master_composes_groups_and_a_missing_member_is_refused` |
| 13 | Chi entra in uno scontro dopo l'inizio riceve le passive «sempre»… | superata, fatta o risposta | D527 |
| 14 | Fuori dagli scontri il giocatore non ha un pulsante «smetti di… | da correggere | P4 |
| 15 | «Finché l'origine lo mantiene» quando lo status scaduto non ha… | superata, fatta o risposta | D527; `test_d527.py::test_mantenuto_senza_origine_prende_la_durata_suggerita` |
| 16 | Una durata vuota vale la durata suggerita dello status che arriva,… | vale: test | `test_d131_d132.py::test_empty_fields_are_one_stack_intensity_zero_and_the_suggested_duration` |
| 17 | Le meccaniche delle abilità (Azione: turni, stack, valore,… | superata, fatta o risposta | `test_d4_d41_d131.py::test_the_application_of_an_ability_is_the_shape_of_every_application` |
| 18 | La richiesta vecchia {status_id, secondi} per «alla scadenza applica»… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 19 | Le revisioni 0036–0045 non sono mai girate sul database vero (alla… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 20 | I test girano in parallelo (pytest -n auto, circa 3 minuti e mezzo,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 21 | test_concurrency.py::test_sqlite_concurrent_writes è fallito una… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 22 | tests/test_migrazioni.py::testa non è un test: è la funzione… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |

## 36. D135–D144

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Un dio può concedere il miracolo di un altro dio. Oggi è permesso… | superata, fatta o risposta | D145; `test_d145_d151.py::test_a_god_can_grant_the_miracle_of_another_god` |
| 2 | I giocatori possono chiedere una devozione? Oggi la assegna solo il… | superata, fatta o risposta | D146; `test_d145_d151.py::test_only_the_master_manages_gods_and_devotions_and_the_player_only_sees_them` |
| 3 | Devozione e favore del dio (la reputazione della scheda) restano… | superata, fatta o risposta | D147; `test_d145_d151.py::test_devotion_and_the_favour_of_the_god_stay_separate` |
| 4 | La devozione di un PNG si gestisce solo dall'archivio PNG del Master,… | superata, fatta o risposta | D148; `test_d137.py::test_an_npc_can_be_devoted_and_receives_the_grants` |
| 5 | Una specializzazione rifiutata si riapre alla scrittura successiva… | superata, fatta o risposta | D149; `test_d145_d151.py::test_after_a_rejection_the_next_grade_write_reopens_the_request` |
| 6 | Un insight annullato che aveva portato un'istanza a X lascia aperta… | superata, fatta o risposta | D150; `test_d145_d151.py::test_an_undone_insight_closes_its_request_and_reaching_x_again_opens_a_new_one` |
| 7 | «Luce» si trova per nome (un dominio non ha una chiave stabile); un… | superata, fatta o risposta | D152; `test_d152.py::test_a_new_god_is_born_with_its_own_domain_derived_from_light` |
| 8 | La richiesta aperta da sola (D139) è intestata al primo Master per… | superata, fatta o risposta | D151; `test_d145_d151.py::test_a_request_opened_by_itself_goes_to_the_master_who_acted_or_to_the_first` |

## 37. D145–D152

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | La richiesta chiusa da un insight annullato risulta «ritirata»… | superata, fatta o risposta | D153, D154; `test_d153_d158.py::test_the_master_lowering_the_grade_below_x_withdraws_the_request` |
| 2 | Il Master che abbassa a mano un'istanza sotto X non chiude la sua… | superata, fatta o risposta | D153, D154; `test_d153_d158.py::test_the_master_lowering_the_grade_below_x_withdraws_the_request` |
| 3 | Il flag «originario» di un dio (Luxor, Umbranis) ha ancora un senso… | superata, fatta o risposta | D155; `test_d153_d158.py::test_gods_have_no_original_flag_the_domain_tree_says_it` |
| 4 | Archiviare un dio non archivia il suo dominio, e viceversa. —… | superata, fatta o risposta | D156; `test_d153_d158.py::test_god_and_domain_are_archived_separately` |
| 5 | Un dio nuovo deriva dal dominio di Luxor anche se Luxor è archiviato.… | superata, fatta o risposta | D157; `test_d153_d158.py::test_a_new_god_derives_from_light_or_else_from_another_root` |
| 6 | Nome di partenza del dominio di un dio nuovo senza nome: «Dominio di… | superata, fatta o risposta | D158; `test_d153_d158.py::test_without_the_name_of_its_domain_a_god_is_not_saved` |

## 38. Oggetti (D159–D170)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Un miracolo come uso di un oggetto non è ammesso: la sua potenza… | superata, fatta o risposta | D182; `test_oggetti_d.py::test_an_item_use_can_be_a_miracle_with_the_faith_of_who_uses_it` |
| 2 | Il grado dell'uso vale per ogni abilità, non solo per gli incantesimi… | superata, fatta o risposta | `test_oggetti_d.py::test_an_item_use_can_be_a_spell_at_the_grade_written_on_the_item` |
| 3 | Una consegna sola (D173) con un limite scritto: se il Master scrive… | superata, fatta o risposta | `test_oggetti_d.py::test_a_delivery_limit_written_on_an_item_grant_wins_over_once` |
| 4 | D173 vale anche per le «Statistiche che dà» non vincolate di un… | superata, fatta o risposta | D173; `test_oggetti_d.py::test_an_unbound_item_grant_is_delivered_once_per_definition` |
| 5 | I requisiti senza l'oggetto (D177) tolgono solo ciò che vale finché… | superata, fatta o risposta | `test_oggetti_d.py::test_what_an_item_already_delivered_for_good_counts_for_its_requirements` |
| 6 | Un bonus scritto nell'editor di un oggetto nasce vincolato come le… | superata, fatta o risposta | D172; `test_oggetti_d.py::test_an_item_proposes_bound_grants_of_abilities_and_status_but_never_of_items` |
| 7 | A chi si passa (D180): a qualunque altro PG, non solo a quelli del… | superata, fatta o risposta | D180; `test_oggetti_d.py::test_the_player_passes_and_throws_away_the_items_of_their_own_pg` |
| b1 | La difesa delle armature non cresce più con VIT (né la difesa magica… | superata, fatta o risposta | `test_oggetti_d.py::test_armour_defence_is_a_formula_parameter_that_scales_with_the_stat` |
| b2 | Le concessioni di un oggetto sono non vincolate per difetto (D80): un… | superata, fatta o risposta | D172; `test_oggetti_d.py::test_an_item_proposes_bound_grants_of_abilities_and_status_but_never_of_items` |
| b3 | Una concessione non vincolata si consegna di nuovo a ogni volta che… | superata, fatta o risposta | D173; `test_oggetti_d.py::test_an_unbound_item_grant_is_delivered_once_per_definition` |
| b4 | L'uso di un oggetto è un riferimento a un'abilità attiva del… | superata, fatta o risposta | `test_oggetti_d.py::test_an_item_use_can_be_a_spell_at_the_grade_written_on_the_item` |
| b5 | Con un'arma pronta l'attacco base sparisce. D165 dice solo che senza… | superata, fatta o risposta | D165; `test_oggetti_b.py::test_a_weapon_attacks_with_its_use_two_weapons_two_attacks` |
| b6 | Due oggetti con lo stesso uso condividono la ricarica, perché la… | superata, fatta o risposta | D86; `test_oggetti_d.py::test_two_items_with_the_same_use_share_the_cooldown` |
| b7 | I requisiti contano anche il bonus dell'oggetto stesso. | superata, fatta o risposta | D177; `test_oggetti_d.py::test_requirements_are_checked_without_what_the_item_itself_gives` |
| b8 | Un oggetto può non avere categorie (D6: bastano id e nome). | superata, fatta o risposta | D6; `test_oggetti_c.py::test_a_name_is_enough_and_empty_fields_stay_undefined` |
| b9 | Le copie si impilano solo con la stessa durabilità attuale. | superata, fatta o risposta | `test_oggetti_d.py::test_copies_with_different_durability_stay_in_separate_stacks` |
| b10 | Lo Scellino vale 1/20 di corona (valore di partenza, preso dal… | superata, fatta o risposta | valore del catalogo che il Master cambia (D26-P) |
| b11 | I 12 oggetti dell'equipaggiamento iniziale delle classi sono nel… | superata, fatta o risposta | D456, D521; `test_risposte_10_12.py::test_d521_le_vesti_di_stoffa_danno_difesa_magica_mentre_indossate` |
| ·1 | Le cariche che si ricaricano sull'istanza (D166); lo storico d'uso… | superata, fatta o risposta | `test_pacchetto_b.py::test_an_item_charge_is_spent_and_comes_back_like_every_recharge` |
| ·2 | Un'interfaccia per far indossare oggetti a PNG e creature (le rotte… | da correggere | P4 |
| ·3 | Il wizard della Forgia dà l'oggetto solo a un PG; rimuovere un… | superata, fatta o risposta | scelta di interfaccia (D31); `test_oggetti_c.py::test_giving_at_the_end_puts_copies_in_the_pg_bag` |
| ·4 | Le schermate degli oggetti sono state provate nel browser in parte:… | a schermo | V14 |

## 39. Già deciso, pacchetto A (motore)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | L'immunità a uno status è un comportamento di un'abilità passiva (D4,… | superata, fatta o risposta | D203; `test_d4_d41_d131.py::test_immunity_is_a_passive_behaviour_with_a_list_of_statuses_as_its_datum`, `test_d4_d41_d131.py::test_out_of_a_fight_the_master_and_the_grants_respect_immunity` |
| 2 | Fuori da uno scontro agiscono solo le passive di immunità (scelta… | superata, fatta o risposta | D203; `test_d4_d41_d131.py::test_immunity_is_a_passive_behaviour_with_a_list_of_statuses_as_its_datum`, `test_d4_d41_d131.py::test_out_of_a_fight_the_master_and_the_grants_respect_immunity` |
| 3 | Chi è immune e riceve lo status mentre lo ha già addosso (D4). Se un… | superata, fatta o risposta | D203; `test_pacchetto_d.py::test_becoming_immune_through_a_title_removes_the_status_and_its_derivatives` |

## 40. Già deciso, pacchetto B (flussi)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Le cariche di un oggetto impilabile (D166). La carica sta… | superata, fatta o risposta | D204; `test_pacchetto_d.py::test_giving_charges_to_a_stackable_item_splits_its_stacks` |
| 2 | Il massimo di una creatura fuori dagli scontri (D15, D29). Un… | superata, fatta o risposta | `test_pacchetto_b.py::test_a_creature_without_a_written_max_is_never_cut_by_time`, `test_d234_d237.py::test_d238_a_specimen_out_of_a_fight_has_the_numbers_of_its_level` |
| 3 | Una voce del catalogo proposta senza personaggio (D6). Una specie,… | superata, fatta o risposta | D6; `test_pacchetto_b.py::test_every_catalog_entry_type_is_proposed_with_the_same_request` |
| 4 | La variante di un miracolo che usa la potenza o infligge danno resta… | superata, fatta o risposta | D199; `test_pacchetto_c.py::test_a_miracle_variant_is_a_source_and_its_damage_type_is_chosen_among_the_god_types` |

## 41. Risposte del 29/11 ai punti non decisi (D189–D200)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | «D113–D122», punto 5 (danno puro): D191, come il programma. | superata, fatta o risposta | D191; `test_d120_d122.py::test_covered_or_not_is_one_function_with_derivation_everything_and_pure_damage` |
| ·2 | «D123–D132», punto 8 (smettere un'aura): D190, ciò che applica una… | superata, fatta o risposta | D190; `test_pacchetto_c.py::test_what_a_passive_applies_is_not_stopped_voluntarily_in_or_out_of_a_fight` |
| ·3 | «D123–D132», punto 9 (uno in scontro e l'altro no): D192, non sono… | superata, fatta o risposta | D192; `test_pacchetto_c.py::test_the_reach_keeps_what_an_ability_maintains_wherever_the_bearer_is` |
| ·4 | «D112», punto 19 (effetto a turno di una passiva fuori scontro):… | superata, fatta o risposta | D198; `test_pacchetto_c.py::test_a_passive_tick_acts_out_of_fights_one_turn_at_a_time` |
| ·5 | Invulnerabile ed esecuzione D189, Fede nelle formule D193 (fatto,… | superata, fatta o risposta | D189, D193–D197; `test_pacchetto_c.py::test_a_formula_reads_a_stat_of_the_user_by_id_with_a_coefficient` |
| ·6 | Domande del pacchetto B sulle varianti dei miracoli: D199 (potenza… | superata, fatta o risposta | D199, D200; `test_pacchetto_c.py::test_a_miracle_damage_type_is_chosen_among_the_god_types_and_stays_written` |

## 42. Già deciso, pacchetto C

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Come la formula legge una statistica di chi usa (D193). Il programma… | superata, fatta o risposta | `test_pacchetto_d.py::test_the_stat_multiplies_the_weapon_base_on_top_of_the_physical_multiplier` |
| 2 | Il moltiplicatore della statistica e le basi «arma» e «incantesimo»… | superata, fatta o risposta | `test_pacchetto_d.py::test_the_stat_multiplies_the_weapon_base_on_top_of_the_physical_multiplier` |
| 3 | Il tipo di danno resta quello scritto anche se il dio cambia (D200).… | superata, fatta o risposta | D200; `test_pacchetto_c.py::test_a_miracle_damage_type_is_chosen_among_the_god_types_and_stays_written`, `test_pacchetto_d.py::test_a_variant_granting_a_catalog_ability_is_not_checked_against_the_god` |
| 4 | Quali effetti di una passiva hanno la potenza del miracolo (D199). La… | superata, fatta o risposta | D199; `test_pacchetto_d.py::test_a_trigger_of_a_passive_has_no_miracle_power` |
| 5 | Il controllo dei tipi ammessi nelle varianti (D200) guarda ciò che la… | superata, fatta o risposta | D200; `test_pacchetto_c.py::test_a_miracle_damage_type_is_chosen_among_the_god_types_and_stays_written`, `test_pacchetto_d.py::test_a_variant_granting_a_catalog_ability_is_not_checked_against_the_god` |
| 6 | La portata e il bersaglio (D192). Oggi chi usa un'abilità fuori dagli… | superata, fatta o risposta | `test_pacchetto_d.py::test_together_does_not_limit_the_targets` |
| 7 | Una passiva con una condizione d'uso (D112) non dà portata e non fa… | superata, fatta o risposta | `test_pacchetto_d.py::test_a_reach_with_a_usage_condition_gives_no_reach` |

## 43. Già deciso, pacchetto D

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Gli inneschi delle passive fuori dagli scontri (D202, scelta 3502).… | superata, fatta o risposta | D214; `test_pacchetto_e.py::test_out_of_fights_a_life_threshold_trigger_fires` |
| 2 | Lo scudo di una passiva speso in parte fuori da uno scontro (scelta… | superata, fatta o risposta | D215; `test_pacchetto_e.py::test_a_passive_shield_spent_out_of_fights_stays_spent_until_its_recharge` |
| 3 | Un'immunità con una condizione d'uso (D203, D213, scelta 3511). Vale… | superata, fatta o risposta | D213; `test_pacchetto_e.py::test_an_immunity_with_a_usage_condition_removes_the_status_while_it_holds` |
| 4 | Uno status posseduto come tratto (D203, scelta 3511). Uno status che… | superata, fatta o risposta | D217; `test_pacchetto_e.py::test_a_status_held_as_a_trait_stays_when_immune_and_does_no_damage` |
| 5 | Le cariche di una pila divisa (D204, scelte 3520, 3521). Dare le… | superata, fatta o risposta | D218; `test_pacchetto_e.py::test_the_copies_of_a_split_stack_start_with_all_their_charges` |
| 6 | Lo status consegnato da una concessione si somma a quello che si ha… | superata, fatta o risposta | `test_pacchetto_d.py::test_a_status_given_by_a_grant_takes_the_same_path_as_a_fight` |

## 44. Già deciso, pacchetto E

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Lo scudo speso fuori e gli scontri (D215, scelta 3556). D215 parla di… | superata, fatta o risposta | D219; `test_pacchetto_f.py::test_a_fight_starts_with_the_shield_left_and_saves_what_it_spends` |
| 2 | «Quando colpisci» e il proprio veleno fuori dagli scontri (D214,… | superata, fatta o risposta | D220; `test_pacchetto_f.py::test_out_of_fights_a_status_without_author_does_not_fire_when_you_hit` |
| 3 | Gli inneschi «a inizio turno» e «a fine turno» fuori dagli scontri… | superata, fatta o risposta | D221; `test_pacchetto_f.py::test_turn_start_and_turn_end_triggers_do_not_fire_when_time_passes_out_of_fights` |
| 4 | Uno status che è un tratto fuori dagli scontri (osservato… | superata, fatta o risposta | D222; `test_pacchetto_f.py::test_a_status_held_as_a_trait_acts_out_of_fights` |

## 45. Già deciso, pacchetto F

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | «Quando uccidi» e lo status senza autore (D220, scelta 3611). D220… | superata, fatta o risposta | D220; `test_pacchetto_f.py::test_without_author_nobody_kills` |
| 2 | Lo stesso status applicato a chi lo ha come tratto (scelta 3631). Ora… | superata, fatta o risposta | `test_pacchetto_f.py::test_the_same_status_applied_to_who_has_it_as_a_trait_is_an_instance_of_its_own` |
| ·1 | ~~«Usa abilità» dalla plancia (scelta 3601) non legge e non salva lo… | superata, fatta o risposta | D224; `test_portatore_motore.py::test_the_spent_shield_is_read_and_written` |
| ·2 | In scontro l'autore di uno status letto dalle tabelle (scelta 3610)… | vale: test | `test_pacchetto_f.py::test_the_author_of_a_status_is_found_by_who_caused_it` |
| ·3 | Nessuna schermata è stata aperta in un browser. La riga «inneschi»… | a schermo | V8 |

## 46. Nucleo del motore (D224–D232)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Una ricarica a turni dura N turni anche in scontro, contando quello… | superata, fatta o risposta | D229, D230; `test_d224_d228.py::test_d226_a_turn_recharge_scales_with_the_end_of_ones_turn_and_a_new_fight_keeps_it` |
| 2 | Uno scontro strutturato nuovo comincia senza ricariche a turni… | superata, fatta o risposta | D229, D230; `test_d224_d228.py::test_d226_a_turn_recharge_scales_with_the_end_of_ones_turn_and_a_new_fight_keeps_it` |
| 3 | Che cosa vede un giocatore nella lista delle entità (scelta 3655).… | superata, fatta o risposta | D231; `test_gesto.py::test_d243_a_player_sees_name_and_level_band_of_an_adversary` |
| 4 | «Annulla» toglie anche una ricarica nata fuori dopo l'azione (scelta… | superata, fatta o risposta | D232; `test_d224_d228.py::test_d228_undo_gives_back_the_long_recharge_and_the_consumed_item` |
| ·1 | La creatura dell'incontro della Forgia non è più un bersaglio di «Usa… | superata, fatta o risposta | D234; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura` |
| ·2 | I PNG entrano negli scontri dal programma (png in avvio e in… | superata, fatta o risposta | fatta: frontend/src/components/combat/BattleParts.tsx:206 (a schermo: V7) |
| ·3 | «Usa abilità» sulla plancia ora offre anche l'attacco base e gli usi… | vale: test | `test_gesto.py::test_an_item_use_is_the_same_gesture` |
| ·4 | Un PNG senza punti vita è «a terra» nel motore (scelta 3669): per… | superata, fatta o risposta | D233; `test_gesto.py::test_d233_a_png_without_statistics_has_the_numbers_of_its_level` |
| ·5 | Nessuna schermata è stata aperta in un browser. La plancia del… | a schermo | V5 |

## 47. Missioni (D244–D255), passo 1

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Le quest di prima spariscono (D59): la tab «Quest» della scheda, la… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·2 | Il tempo che passa fa scorrere le scadenze delle missioni dei… | vale: test | `test_missioni.py::test_d248_d261_la_scadenza_e_la_stessa_per_chiunque_faccia_passare_il_tempo` |
| ·3 | Il diario allega una missione per id, fra quelle che il PG conosce;… | vale: test | `test_missioni.py::test_d255_il_diario_allega_una_missione_per_id` |
| ·4 | Il gruppo ha un capogruppo (D251), scelto dal Master fra i membri. | vale: test | `test_missioni.py::test_d251_capogruppo_e_chi_incassa` |
| ·5 | Il giocatore propone una missione con una richiesta (D254); il Master… | vale: test | `test_missioni.py::test_d254_il_giocatore_propone_il_master_accetta` |
| 1 | I limiti e il fallimento (scelta 3856). Ipotesi adottata: «quante… | superata, fatta o risposta | D256; `test_missioni_1b.py::test_d256_il_fallimento_non_consuma_la_missione` |
| 2 | Obiettivi e finali per partecipazione (scelta 3854). Ipotesi… | superata, fatta o risposta | D260; `test_missioni_1b.py::test_d260_l_obiettivo_nuovo_del_modello_va_solo_alle_nuove` |
| 3 | Chiudere non è automatico (scelta 3858). Ipotesi adottata: spuntare… | superata, fatta o risposta | D257; `test_missioni_1b.py::test_d257_pronto_e_chiude_il_master` |
| 4 | Il conteggio non spunta (scelta 3859). Ipotesi adottata: «3 di 3… | superata, fatta o risposta | D258; `test_missioni_1b.py::test_d258_il_conteggio_pieno_spunta_e_il_master_toglie` |
| 5 | Quale tempo conta per una missione (scelte 3864, 3865). Ipotesi… | superata, fatta o risposta | D261; `test_missioni_1b.py::test_d261_l_orologio_della_campagna_e_chi_lo_muove` |
| 6 | D253, le concessioni temporanee (scelta 3875): non fatto. Le… | superata, fatta o risposta | D264; `test_missioni_1b.py::test_d264_d253_la_missione_concede_finche_e_aperta` |
| 7 | Le ricompense vere non si danno da sole (scelta 3874). Ipotesi… | superata, fatta o risposta | D262; `test_missioni_1b.py::test_d262_le_ricompense_si_consegnano` |
| 8 | Il committente PG che «muore» (scelta 3863). Ipotesi adottata: un PNG… | superata, fatta o risposta | D265; `test_missioni_1b.py::test_d265_il_committente_pg_eliminato_e_l_avviso_di_oggi` |
| 9 | Eliminare il titolare o la missione (scelte 3855, 3880). Ipotesi… | superata, fatta o risposta | D263; `test_missioni_1b.py::test_d263_le_partecipazioni_chiuse_restano_come_storia` |
| 10 | La missione successiva si apre da sola (scelta 3861). Ipotesi… | superata, fatta o risposta | D259; `test_missioni_1b.py::test_d259_la_successiva_la_conferma_il_master` |
| 11 | Missione pubblica (D250). Ipotesi adottata: un flag pubblica = la… | superata, fatta o risposta | D266; `test_missioni.py::test_d250_chi_conosce` |
| ·6 | Nessuna schermata nuova: le missioni si provano dalle rotte e dai… | superata, fatta o risposta | fatte al passo 2 (sezione 50) |
| ·7 | Il capogruppo è un segno sul membro, non una colonna del gruppo… | vale: test | `test_missioni.py::test_d251_capogruppo_e_chi_incassa` |
| ·8 | Gilde, regni e luoghi non esistono ancora: titolare, committente e… | superata, fatta o risposta | D310, D329; `test_regni.py::test_d310_la_missione_di_un_regno_la_conoscono_i_cittadini_e_la_incassa_chi_la_chiude` |

## 48. Missioni, passo 1b (D256–D267)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | «3 di 3» spunta l'obiettivo (D258); il Master toglie la spunta se… | vale: test | `test_missioni_1b.py::test_d258_il_conteggio_pieno_spunta_e_il_master_toglie` |
| ·2 | La missione successiva non si apre più da sola (D259): chiusa la… | vale: test | `test_missioni_1b.py::test_d259_la_successiva_la_conferma_il_master` |
| ·3 | C'è un orologio della campagna (D261), che parte da 0. Avanza con «Il… | vale: test | `test_missioni_1b.py::test_d261_l_orologio_della_campagna_e_chi_lo_muove` |
| ·4 | Le ricompense arrivano davvero (D262): chiudendo, l'oggetto, il… | vale: test | `test_missioni_1b.py::test_d262_le_ricompense_si_consegnano` |
| ·5 | Eliminare un PG, un gruppo o una missione non cancella più la storia… | vale: test | `test_missioni_1b.py::test_d263_le_partecipazioni_chiuse_restano_come_storia` |
| ·6 | Una missione aperta può dare passive e status (D253, D264) ai suoi… | vale: test | `test_missioni_1b.py::test_d264_d253_la_missione_concede_finche_e_aperta` |
| ·7 | Una missione si fa conoscere a un gruppo (D266). | vale: test | `test_missioni_1b.py::test_d266_una_missione_si_fa_conoscere_a_un_gruppo` |
| ·8 | Un giocatore può condividere una missione (D267) con il PG di un… | vale: test | `test_missioni_1b.py::test_d267_condividere_solo_cio_che_si_conosce` |
| 1 | Chi muove l'orologio (scelta 3885). Ipotesi adottata: lo muove chi… | superata, fatta o risposta | D268; `test_missioni_1c.py::test_d268_il_tempo_per_qualcuno_senza_muovere_il_mondo` |
| 2 | L'orologio parte da 0 e non si regola (scelta 3885). Ipotesi… | superata, fatta o risposta | D269; `test_missioni_1c.py::test_d269_l_orologio_dall_apertura_e_il_master_lo_regola` |
| 3 | Lo scontro conta i round, non i turni (scelta 3885). Ipotesi… | superata, fatta o risposta | D270; `test_missioni_1c.py::test_d270_annulla_riporta_l_orologio_e_riapre_il_finale` |
| 4 | Le ricompense ai PG (scelta 3889). Ipotesi adottata: le voci del… | superata, fatta o risposta | D271; `test_missioni_1c.py::test_d271_le_missioni_sono_degli_immortali` |
| 5 | Che cosa arriva (scelta 3889). Ipotesi adottata: la stessa strada di… | superata, fatta o risposta | D272; `test_missioni_1c.py::test_d272_lo_status_ricompensa_dura_quanto_dice_lo_status` |
| 6 | Ciò che una missione concede è uguale per tutte le sue partecipazioni… | superata, fatta o risposta | D273; `test_missioni_1c.py::test_d273_una_concessione_per_una_sola_partecipazione` |
| 7 | Condividere: che cosa si copia (scelta 3895). Ipotesi adottata: la… | superata, fatta o risposta | D274; `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso`, `test_missioni_1c.py::test_d274_condividere_con_un_gruppo` |
| 8 | Condividere: con chi (scelta 3895). Ipotesi adottata: solo con il PG… | superata, fatta o risposta | D274; `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso`, `test_missioni_1c.py::test_d274_condividere_con_un_gruppo` |
| 9 | La storia di una missione eliminata (scelta 3890). Ipotesi adottata:… | superata, fatta o risposta | `test_missioni_1c.py::test_3906_il_giocatore_rilegge_la_sua_storia` |
| ·9 | I test del passo 1 riscritti (lo dicono nel loro testo): il conteggio… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·10 | D265 è un contratto: i punti in cui la morte definitiva entrerà sono… | superata, fatta o risposta | contratto (D265) |
| ·11 | I dati veri: la migrazione porta le scadenze e il tempo impiegato… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·12 | Nessuna schermata nuova: tutto si prova dalle rotte e dai test. Il… | superata, fatta o risposta | fatte al passo 2 (sezione 50) |

## 49. Missioni, passo 1c (D268–D274)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Il tempo per qualcuno senza muovere il mondo (D268): «Il tempo passa»… | vale: test | `test_missioni_1c.py::test_d268_il_tempo_per_qualcuno_senza_muovere_il_mondo` |
| ·2 | L'orologio parte dall'apertura dell'MMO (D269): la campagna è al… | vale: test | `test_missioni_1c.py::test_d269_l_orologio_dall_apertura_e_il_master_lo_regola` |
| ·3 | Il Master regola l'orologio (D269), avanti o indietro, con… | vale: test | `test_missioni_1c.py::test_d269_l_orologio_dall_apertura_e_il_master_lo_regola` |
| ·4 | «Annulla» dello scontro riporta indietro l'orologio (D270) del tempo… | vale: test | `test_missioni_1c.py::test_d270_annulla_riporta_l_orologio_e_riapre_il_finale` |
| ·5 | Le missioni sono degli immortali (D271): un PNG membro del gruppo… | vale: test | `test_missioni_1c.py::test_d271_le_missioni_sono_degli_immortali` |
| ·6 | Uno status dato dura quanto dice lo status (D272): una… | vale: test | `test_missioni_1c.py::test_d272_lo_status_ricompensa_dura_quanto_dice_lo_status` |
| ·7 | Una concessione per una sola partecipazione (D273): il Master dà una… | vale: test | `test_missioni_1c.py::test_d273_una_concessione_per_una_sola_partecipazione` |
| ·8 | Condividere (D274): condivide anche il committente PG; chi condivide… | vale: test | `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso` |
| ·9 | Il giocatore rilegge le sue partecipazioni chiuse di una missione… | vale: test | `test_missioni_1c.py::test_3906_il_giocatore_rilegge_la_sua_storia` |
| 1 | Tornare indietro riapre (scelta 3898). Ipotesi adottata: l'orologio… | superata, fatta o risposta | D276; `test_missioni_1c.py::test_d270_annulla_riporta_l_orologio_e_riapre_il_finale` |
| 2 | Regolare l'orologio non è tempo vissuto (scelta 3902). Ipotesi… | superata, fatta o risposta | D276; `test_missioni_1c.py::test_d270_annulla_riporta_l_orologio_e_riapre_il_finale` |
| 3 | «Annulla» toglie solo il tempo dello scontro (scelta 3899). Ipotesi… | superata, fatta o risposta | D277; `test_missioni_4.py::test_d277_annulla_toglie_solo_il_tempo_dello_scontro` |
| 4 | Il committente vede ciò che giudica (scelta 3903). Ipotesi adottata:… | superata, fatta o risposta | D279; `test_missioni_4.py::test_d279_il_committente_vede_solo_i_report` |
| 5 | Il committente condivide il progresso di chi giudica (scelta 3903).… | superata, fatta o risposta | D279; `test_missioni_4.py::test_d279_il_committente_condivide_il_progresso_dell_ultimo_report` |
| 6 | Chi accetta per un gruppo (scelta 3903). Ipotesi adottata: un'offerta… | superata, fatta o risposta | D278; `test_missioni_4.py::test_d278_l_offerta_a_un_gruppo_la_decide_il_capogruppo` |
| 7 | Un segreto che chi condivide conosce (scelta 3903). Ipotesi adottata:… | superata, fatta o risposta | D276; `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso` |
| 8 | «Finché l'origine lo mantiene» come ricompensa (scelta 3905). Ipotesi… | superata, fatta o risposta | D284; `test_missioni_4.py::test_d284_lo_status_finche_l_origine_lo_mantiene_chiede_una_durata` |
| 9 | I PNG del gruppo e le concessioni (scelta 3904). Ipotesi adottata:… | superata, fatta o risposta | D276; `test_missioni_1c.py::test_d271_le_missioni_sono_degli_immortali` |
| ·10 | I test riscritti (lo dicono nel loro testo o nel commento): le ore… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·11 | Contratti (nessun codice, il posto è pronto): il PNG immortale (D271:… | superata, fatta o risposta | contratti |
| ·12 | I dati veri: la 0062 sposta l'orologio e le ore delle missioni solo… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·13 | Nessuna schermata nuova: tutto si prova dalle rotte e dai test. Il… | superata, fatta o risposta | fatte ai passi 2 e 3 (sezioni 50 e 51) |

## 50. Missioni, passo 2 (schermate del Master)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Il promemoria sulla plancia (D255): una finestra «Missioni» in cima… | a schermo | V9 |
| ·2 | L'orologio della campagna sta nell'intestazione del promemoria,… | a schermo | V9 |
| ·3 | Nuova missione in tre secondi (D244): «+ Nuova» chiede titolo, chi la… | a schermo | V9 |
| ·4 | L'editor delle missioni è in Campagna → Missioni: elenco a sinistra,… | a schermo | V9 |
| ·5 | La chiusura (D252, D257, D262): dal finale pronto, una finestra con… | a schermo | V9 |
| ·6 | Il capogruppo (D251) si sceglie in Catalogo → Gruppi, nella scheda di… | a schermo | V13 |
| ·7 | Il tempo che passa (D268): «Il tempo passa» (Campagna) e il «Riposo… | a schermo | V8 |
| ·8 | La proposta di un giocatore (D254) nelle Richieste non è più un… | a schermo | V9 |
| 1 | Dove sta l'editor (scelta 3915). Ipotesi adottata: in Campagna →… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V9 |
| 2 | Il promemoria sul telefono (scelta 3912). Ipotesi adottata: nella… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V9 |
| 3 | Le ricompense si scelgono fra le voci che si danno (scelta 3911).… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V9 |
| 4 | «Nuova missione» con l'origine (scelta 3914). Ipotesi adottata:… | superata, fatta o risposta | D275; `test_missioni_3.py::test_d275_la_rarita_e_necessaria` |
| 5 | L'orologio si legge come «Giorno N · hh:mm» (scelta 3913). Ipotesi… | superata, fatta o risposta | D379–D380, il calendario; `test_calendari.py::test_i_calendari_di_partenza_e_l_orologio` |
| ·9 | Il passo 3 (le schermate del giocatore): le sue missioni e i suoi… | superata, fatta o risposta | fatto (sezione 51) |
| ·10 | «Pronto» lo dice il server (pronto); lo schermo lo mostra come quarto… | vale: test | `test_missioni_1b.py::test_d257_pronto_e_chiude_il_master` |

## 51. Missioni, passo 3 (giocatore e diario)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | La rarità è necessaria (D275): «+ Nuova» del promemoria e l'editor la… | vale: test | `test_missioni_3.py::test_d275_la_rarita_e_necessaria` |
| ·2 | La tab «Missioni» nella scheda del PG (tra Inventario e Pet): in cima… | a schermo | V10 |
| ·3 | Condividere (D267, D274): «Condividi» apre un menu con i gruppi e i… | a schermo | V10 |
| ·4 | Proporre una missione (D254): dalla tab («＋ Proponi una missione»,… | a schermo | V10 |
| ·5 | Sulla plancia del PG una finestra «Missioni» piccola, in sola… | a schermo | V10 |
| ·6 | Il diario (D255): «Annota nel diario» da una missione apre una pagina… | a schermo | V10 |
| ·7 | Il Master apre la scheda di un PG e vede la tab «Missioni» come la… | a schermo | V10 |
| 1 | Le missioni rimaste senza rarità (revisione 0064, scelta 3927).… | superata, fatta o risposta | D276 (a schermo: V10) |
| 2 | Il giocatore vede i nomi di tutti i PG degli altri e di tutti i… | superata, fatta o risposta | D281; `test_missioni_4.py::test_d281_per_condividere_si_vedono_tutti_i_giocatori` |
| 3 | L'ora del mondo al giocatore (scelta 3930). Ipotesi adottata: il… | superata, fatta o risposta | D276 (a schermo: V10) |
| 4 | Dove sta la tab «Missioni» (scelta 3931). Ipotesi adottata: nella… | superata, fatta o risposta | D276 (a schermo: V10) |
| 5 | «Conosciute» (scelta 3931). Ipotesi adottata: le missioni che il PG… | superata, fatta o risposta | D280, D283; `test_missioni_4.py::test_d280_il_giocatore_prende_una_missione_che_conosce` |
| 6 | «Pronto» al giocatore. Ipotesi adottata: il giocatore vede «pronto»… | superata, fatta o risposta | D276 (a schermo: V10) |
| ·8 | Il diario non cambia nel backend: gli allegati di una missione per id… | vale: test | `test_missioni.py::test_d255_il_diario_allega_una_missione_per_id` |
| ·9 | Un'offerta a un gruppo la vede e la decide ogni giocatore che vi ha… | superata, fatta o risposta | D278; `test_missioni_4.py::test_d278_l_offerta_a_un_gruppo_la_decide_il_capogruppo` |

## 52. Risposte del 02/12 (D276–D284)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Il committente non vede più le spunte dal vivo (D279). Nella sua tab,… | vale: test | `test_missioni_4.py::test_d279_il_committente_vede_solo_i_report` |
| ·2 | Condividere da committente (D279): «con il mio progresso» dà quello… | vale: test | `test_missioni_4.py::test_d279_il_committente_condivide_il_progresso_dell_ultimo_report` |
| ·3 | Un'offerta al gruppo la decide il capogruppo (D278): gli altri membri… | vale: test | `test_missioni_4.py::test_d278_l_offerta_a_un_gruppo_la_decide_il_capogruppo` |
| ·4 | «Me la prendo» (D280) su una missione «Conosciuta» (una taglia… | vale: test | `test_missioni_4.py::test_d280_il_giocatore_prende_una_missione_che_conosce` |
| ·5 | La tab «Missioni» (D283): «Offerte», «Aperte», «Chiuse» sempre,… | a schermo | V10 |
| ·6 | Una ricompensa-status «finché l'origine lo mantiene» (D284): il… | vale: test | `test_missioni_4.py::test_d284_lo_status_finche_l_origine_lo_mantiene_chiede_una_durata` |
| ·7 | Chiusa una missione, l'esito resta nel promemoria (e nell'editor) in… | a schermo | V10 |
| ·8 | Titoli e classi dei PNG (D282): nell'archivio dei PNG (Area Master)… | vale: test | `test_d282.py::test_d282_un_png_riceve_una_classe_come_un_pg` |
| ·9 | Un id assurdo (oltre gli interi di SQLite) su una rotta di un PG, di… | vale: test | `test_missioni_4.py::test_un_id_fuori_dagli_interi_di_sqlite_e_un_404` |
| ·10 | test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_p… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·11 | test_missioni_3.py::test_revisione_0064_avanti_e_indietro:… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·12 | test_corner_cases.py::test_wrong_types_and_nonexistent_ids: l'id 270… | vale: test | `test_missioni_4.py::test_un_id_fuori_dagli_interi_di_sqlite_e_un_404` |
| ·13 | test_passo9.py::test_the_forge_title_wizard_creates_a_catalog_title:… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·14 | test_passo9.py::test_revision_0018_on_an_empty_db e… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 1 | Chi prende la missione per il gruppo (D280, scelta 3942). Ipotesi… | superata, fatta o risposta | D286; `test_missioni_4.py::test_d280_per_il_gruppo_la_prende_il_capogruppo` |
| 2 | Il capogruppo che è un PNG (D278, scelta 3938). Ipotesi adottata: se… | superata, fatta o risposta | D287; `test_missioni_4.py::test_d278_l_offerta_a_un_gruppo_la_decide_il_capogruppo` |
| 3 | Che cosa contiene un report (D279, scelta 3939). Ipotesi adottata: la… | superata, fatta o risposta | D285; `test_missioni_4.py::test_d285_il_titolare_sceglie_che_cosa_riferire` |
| 4 | Il report a una partecipazione chiusa (scelta 3939). Ipotesi… | superata, fatta o risposta | D288; `test_missioni_4.py::test_d279_chi_manda_il_report_e_a_chi` |

## 53. Regni, passo 1 (D289–D308)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Creando un PG si sceglie il «Regno di partenza» fra i regni del mondo… | vale: test | `test_regni.py::test_d291_si_sceglie_il_regno_di_partenza_per_le_sue_opportunita`, `test_d527_b.py::test_si_parte_da_un_luogo_senza_cittadinanza` |
| ·2 | Sulla scheda al posto di «Regno» c'è «Cittadinanza» (la partenza nel… | vale: test | `test_regni.py::test_d298_la_cittadinanza_cambia_e_un_regno_archiviato_non_si_sceglie` |
| ·3 | Nella Forgia (wizard PG) le opzioni «Origine o regno» sono i nomi dei… | a schermo | V12 |
| ·4 | Nel generatore dei PNG i regni e la loro identità (nome, capitale e… | vale: test | `test_png.py::test_preset_senza_errori_e_prove_ok` |
| ·5 | Per il resto il Master non vede ancora niente: regni, possedimenti,… | superata, fatta o risposta | fatte al passo 2 (sezione 56) |
| ·6 | Dodici regni con forma di governo, culto, moneta, popoli, mercato,… | vale: test | `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`, `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`, `test_regni.py::test_d299_mercato_e_cambi_sono_dati` |
| ·7 | Forme di governo e i loro modificatori (inventati da me, piccoli):… | vale: test | `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`, `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`, `test_regni.py::test_d299_mercato_e_cambi_sono_dati` |
| ·8 | Misure: Abitanti, Produzione, Ricchezza, Forza militare. Tipi di… | vale: test | `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`, `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`, `test_regni.py::test_d299_mercato_e_cambi_sono_dati` |
| ·9 | Monete nuove: Solare (1 corona), Aurum (1,1: «un po' di più» di D299;… | vale: test | `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`, `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`, `test_regni.py::test_d299_mercato_e_cambi_sono_dati` |
| ·10 | La creazione del PG con regno_id per id (era la chiave «valeria»):… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·11 | test_api.py::test_create_character: la scheda ha regno_di_partenza e… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·12 | test_master_edit.py::test_master_edits_level_exp_header: il Master… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·13 | test_migrazioni.py::test_foreign_keys_are_on_for_every_connection: il… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·14 | test_png.py::test_preset_senza_errori_e_prove_ok,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·15 | Le prove storiche che scendono sotto la 0067 e risalgono: i regni… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 1 | I Liberi Confini sono una regione, non un regno (scelta 4003): un… | superata, fatta o risposta | D527; `test_d527_b.py::test_si_parte_da_un_luogo_senza_cittadinanza` |
| 2 | Il seme dell'app legge un file delle migrazioni (scelta 4002): il… | superata, fatta o risposta | scelte tecniche (D31); `test_d410_d415.py::test_il_seed_di_un_db_nuovo_coincide_con_il_file_del_seme` |
| 3 | La chiave del regno per il generatore (regno.chiave, scelta 4060): i… | superata, fatta o risposta | scelte tecniche (D31); `test_d410_d415.py::test_il_seed_di_un_db_nuovo_coincide_con_il_file_del_seme` |
| 4 | Il modificatore di un dominio è una tabella sua (misura_modificatore,… | vale: test | `test_d527.py::test_un_tipo_di_possedimento_modifica_il_dominio` |
| 5 | Il contenitore è geografia (scelta 4014): un quartiere senza titolare… | superata, fatta o risposta | D316; `test_regni.py::test_d316_senza_titolare_e_terra_di_nessuno_anche_dentro_un_possedimento_tenuto` |
| 6 | Il dominio somma i numeri, poi applica i pezzi del titolare (scelta… | superata, fatta o risposta | D527; `test_regni.py::test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli` |
| 7 | La capitale è un segno sul possedimento (capitale); chi conquista una… | vale: test | `test_regni.py::test_d296_d304_un_regno_archiviato_lascia_terra_di_nessuno_che_si_conquista` |
| 8 | Un seggio mai occupato non è un avviso (scelta 4042): i 31 seggi del… | vale: test | `test_regni.py::test_d317_d318_i_seggi_di_mysteria_sono_delle_casate_e_restano_vuoti` |
| 9 | Nessun trasferimento (scelta 4018): il contratto di vassallaggio… | vale: test | `test_regni.py::test_d306_il_contratto_di_vassallaggio_propone_il_dovuto_sul_dominio_del_vassallo` |
| 10 | L'orologio che torna indietro non annulla le registrazioni già fatte;… | vale: test | `test_regni.py::test_d300_il_mandato_scade_e_la_torre_elegge_il_suo_arcialchimista` |
| b1 | La torre di Valheim come entità (D300, scelta 4033). Ipotesi: chi… | superata, fatta o risposta | D309; `test_regni.py::test_d309_le_torri_di_valheim_sono_possedimenti_con_la_produzione_al_giorno` |
| b2 | Il regno come titolare di una missione (D274, scelta 4071). Non… | superata, fatta o risposta | D310; `test_regni.py::test_d310_la_missione_di_un_regno_la_conoscono_i_cittadini_e_la_incassa_chi_la_chiude` |
| b3 | La moneta dei regni di cui i documenti tacciono: Boudicca usa la… | superata, fatta o risposta | D311–D313; `test_regni.py::test_d311_d312_d313_baratto_moneta_non_definita_e_la_corona` |
| b4 | La moneta di Mysteria: D289 dice «corone e ogni moneta»; il… | superata, fatta o risposta | D311–D313; `test_regni.py::test_d311_d312_d313_baratto_moneta_non_definita_e_la_corona` |
| b5 | Il culto: Qadesh ha Solaria (D289: «manifestazione di Solaria»; il… | superata, fatta o risposta | D314; `test_regni.py::test_d314_un_regno_ha_piu_culti_e_il_maggioritario_ha_la_quota_piu_alta` |
| b6 | Le 12 famiglie di Mysteria sono 12 seggi «Capofamiglia I…XII» con il… | superata, fatta o risposta | D317, D318; `test_regni.py::test_d317_d318_i_seggi_di_mysteria_sono_delle_casate_e_restano_vuoti` |
| b7 | Un anno di gioco = 365 giorni per il mandato di Valheim (D261: il… | superata, fatta o risposta | D315; `test_regni.py::test_d315_l_anno_di_gioco_ha_360_giorni` |

## 54. Risposte del 02/12 sui regni (D309–D318)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Le sette torri di Valheim (D309) sono possedimenti del regno, dentro… | vale: test | `test_regni.py::test_d309_le_torri_di_valheim_sono_possedimenti_con_la_produzione_al_giorno` |
| ·2 | Una missione può essere di un regno (D310): il Master la apre per un… | vale: test | `test_regni.py::test_d310_la_missione_di_un_regno_la_conoscono_i_cittadini_e_la_incassa_chi_la_chiude` |
| ·3 | Moneta (D311, D312, D313): le Frostland barattano; Boudicca,… | vale: test | `test_regni.py::test_d311_d312_d313_baratto_moneta_non_definita_e_la_corona` |
| ·4 | Culti (D314): ogni regno ha i suoi culti con la quota (oggi uno, al… | vale: test | `test_regni.py::test_d314_un_regno_ha_piu_culti_e_il_maggioritario_ha_la_quota_piu_alta` |
| ·5 | L'anno ha 360 giorni (D315): anche le ricariche e le durate scritte… | vale: test | `test_regni.py::test_d315_l_anno_di_gioco_ha_360_giorni` |
| ·6 | Mysteria (D317, D318): undici seggi vuoti, uno per casata (sette con… | vale: test | `test_regni.py::test_d317_d318_i_seggi_di_mysteria_sono_delle_casate_e_restano_vuoti` |
| ·7 | Sui dati di oggi (copia alla 0064 portata alla 0068) il mondo nasce… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·8 | test_d61_d73.py::test_a_cooldown_can_last_days_months_or_years_of_game… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·9 | test_regni.py: ANNO vale 360 giorni (D315); i test di D300, D302,… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 1 | Due culti alla pari (D314, scelta 4086). Ipotesi: con due culti alla… | superata, fatta o risposta | D319; `test_regni.py::test_d319_due_culti_alla_pari_nessun_maggioritario` |
| 2 | Ciò che concede una missione di un regno (D310, scelta 4090).… | superata, fatta o risposta | D320; `test_regni.py::test_d320_cio_che_concede_la_missione_di_un_regno_va_a_chi_la_fa_non_ai_cittadini` |
| 3 | Chi chiude la missione di un regno (D310). Ipotesi: un PG qualunque,… | superata, fatta o risposta | D321; `test_regni.py::test_d321_la_missione_di_un_regno_la_chiude_e_la_incassa_anche_uno_straniero` |
| 4 | Chi estende una missione al regno (D274, scelta 4091). Ipotesi: basta… | superata, fatta o risposta | D322; `test_regni.py::test_d322_estendere_una_missione_al_regno_e_una_facolta_del_seggio` |
| 5 | La corona come voce di riferimento (D311, scelta 4087). Ipotesi: la… | superata, fatta o risposta | D323; `test_regni.py::test_d323_la_moneta_di_conto_e_una_scelta_della_campagna_e_cambiarla_riscala` |

## 55. D319–D323: culti alla pari, missioni di regno, facoltà del seggio, moneta di conto

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Due culti alla pari (D319): nessun maggioritario, come già era; il… | vale: test | `test_regni.py::test_d319_due_culti_alla_pari_nessun_maggioritario` |
| ·2 | Ciò che concede la missione di un regno (D320) va a chi la sta… | vale: test | `test_regni.py::test_d320_cio_che_concede_la_missione_di_un_regno_va_a_chi_la_fa_non_ai_cittadini` |
| ·3 | La chiude chiunque (D321): anche un PG straniero, che incassa tutto;… | vale: test | `test_regni.py::test_d321_la_missione_di_un_regno_la_chiude_e_la_incassa_anche_uno_straniero` |
| ·4 | La facoltà del seggio (D322): estendere una missione al regno… | vale: test | `test_regni.py::test_d322_estendere_una_missione_al_regno_e_una_facolta_del_seggio` |
| ·5 | La moneta di conto (D323): una scelta della campagna (GET/PUT… | vale: test | `test_regni.py::test_d323_la_moneta_di_conto_e_una_scelta_della_campagna_e_cambiarla_riscala` |
| ·6 | test_regni.py::test_d297_sedere_in_un_seggio_e_possedere_il_suo_titolo… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 1 | I consigli — RISPOSTA D324: sì, ogni seggio estende da solo. (D322,… | superata, fatta o risposta | D324; `test_regni.py::test_d324_in_un_consiglio_ogni_seggio_estende_da_solo` |
| 2 | La moneta di un regno — RISPOSTA D325: sì, ed è un oggetto di Valori… | superata, fatta o risposta | D325; `test_regni.py::test_d325_una_valuta_e_un_oggetto_della_categoria_valori_o_di_una_sua_sotto_categoria` |
| 3 | Il valore della moneta di conto — RISPOSTA D326: bloccato a 1. (D323,… | superata, fatta o risposta | D326; `test_regni.py::test_d326_la_moneta_di_conto_vale_sempre_uno_e_non_si_scrive_a_mano` |

## 56. Regni, passo 2 (schermate del Master)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Campagna → Regni (/master/regni): in alto gli avvisi dei regni; sotto… | a schermo | V11 |
| ·2 | Seggi: ogni seggio si apre su «Proponi la successione» (il testo del… | a schermo | V11 |
| ·3 | Inneschi: «Registra» (con una nota facoltativa) quando è scattato;… | a schermo | V11 |
| ·4 | Sulla plancia una finestra «Regni» sotto il promemoria delle… | a schermo | V11 |
| 1 | La moneta di un regno e quelle dei cambi (D325). Ipotesi adottata: il… | superata, fatta o risposta | D325; `test_regni.py::test_d325_una_valuta_e_un_oggetto_della_categoria_valori_o_di_una_sua_sotto_categoria` |
| 2 | I modificatori sul dominio si scrivono solo sulle forme di governo… | superata, fatta o risposta | D527; `test_d527.py::test_un_tipo_di_possedimento_modifica_il_dominio` |
| 3 | «Registra» chiede la nota con la finestra del browser (come le… | da correggere | P9 |
| 4 | La categoria delle valute (D323, D325) non si cambia da qui: la… | superata, fatta o risposta | dato della campagna (D323); `test_regni.py::test_d323_la_moneta_di_conto_e_una_scelta_della_campagna_e_cambiarla_riscala` |
| 5 | La posizione si scrive a numeri (piano, x, y): la mappa è un… | superata, fatta o risposta | contratto (STUDIO_MAPPA) |
| ·5 | Ogni scelta è per id (menu), mai testo libero; gli errori del server… | a schermo | V11 |
| ·6 | Un regno nuovo nasce senza pezzi; un possedimento nuovo chiede nome,… | a schermo | V11 |

## 57. Percezione dell'avversario (da progettare, D243)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | nome e fascia di livello (senza abilità); | vale: test | `test_gesto.py::test_d243_a_player_sees_name_and_level_band_of_an_adversary` |
| 2 | stato: barra della vita senza numeri, o «ferito / grave / quasi a… | vale: test | `test_d506_scontro.py::test_il_giocatore_vede_barra_e_parola_non_le_cifre`, `test_visione_scontro.py::test_un_combattente_ridotto` |
| 3 | numeri: vita e risorse esatte, livello vero; | vale: test | `test_d506_scontro.py::test_il_giocatore_vede_barra_e_parola_non_le_cifre`, `test_visione_scontro.py::test_un_combattente_ridotto` |
| 4 | difese: difesa, evasione, resistenze, immunità; | vale: test | `test_visione_scontro.py::test_righe_passi_e_soglie_secondo_la_vista` |
| 5 | scheda: tutta, abilità comprese. | vale: test | `test_visione_scontro.py::test_le_righe_del_paradigma_seguono_la_visione_delle_abilita` |

## 58. Prova al tavolo delle missioni (notte 01–02/12, copia dei dati alla 0064)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Il Master apre «Lupi al guado» dal promemoria in pochi secondi… | superata, fatta o risposta | provate al tavolo quella notte; `test_missioni_1b.py::test_d258_il_conteggio_pieno_spunta_e_il_master_toglie` |
| ·2 | Aggiunge «Abbatti i lupi» con conteggio 3 e il finale «Il guado è… | superata, fatta o risposta | provate al tavolo quella notte; `test_missioni_1b.py::test_d258_il_conteggio_pieno_spunta_e_il_master_toglie` |
| ·3 | Con tre «+» il conteggio arriva a 3 di 3 e l'obiettivo si spunta da… | superata, fatta o risposta | provate al tavolo quella notte; `test_missioni_1b.py::test_d258_il_conteggio_pieno_spunta_e_il_master_toglie` |
| ·4 | Il giocatore di Kelvin trova la missione chiusa nella «Storia» come… | superata, fatta o risposta | provate al tavolo quella notte; `test_missioni_1b.py::test_d258_il_conteggio_pieno_spunta_e_il_master_toglie` |
| ·5 | La scheda del PG mostrava ancora i −/+ delle risorse («spostano la… | superata, fatta o risposta | corretta; `test_rettifiche.py::test_the_player_cannot_change_his_resources_by_hand` |
| ·6 | Chiudendo una missione dal promemoria non ho visto un messaggio con… | superata, fatta o risposta | fatto (sezione 52, punto 7) |
| ·7 | La tab «Missioni» della scheda conta 0 quando ci sono solo missioni… | superata, fatta o risposta | D283 |

## 59. Prova al tavolo degli esemplari (01/12, copia dei dati alla 0059)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | «Avvia»: nascono Lupo grigio A, B, C, ognuno con la sua vita (33.480)… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·2 | Kelvin colpisce Lupo grigio A da «Usa abilità» (critico, 486 danni):… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·3 | Un lupo agisce con i numeri della scala (D238): stima su Kelvin 64%… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·4 | «Turno successivo»: un Veleno da 100 sul Lupo B toglie 100 HP e il… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·5 | «Sospendi»: i lupi escono dalla lista delle entità; «Avvia» li… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·6 | «Scontro» dall'incontro in corso: entrano gli stessi tre lupi con le… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·7 | Chiuso l'incontro, i lupi non sono più al tavolo; il gesto su uno di… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·8 | Rettifica del Goblin A dal pannello: HP 340 → 120, con il messaggio. | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·9 | Cambiando chi agisce, restavano i bersagli e il risultato di prima:… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·10 | Mancava «Scontro» a incontro in corso: c'era solo per gli incontri… | superata, fatta o risposta | provate al tavolo l'01/12; `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura`, `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·11 | Il giocatore vede la vita esatta delle creature al tavolo (nella… | superata, fatta o risposta | D243; `test_gesto.py::test_d243_a_player_sees_name_and_level_band_of_an_adversary` |
| ·12 | Un incontro si può chiudere mentre uno scontro aperto da lui è ancora… | provata l'11/12 | `test_da_rivedere.py::test_l_incontro_chiuso_a_scontro_aperto_non_da_l_exp_due_volte` |

## 60. Esemplari dell'incontro (D234–D242)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | «Avvia» fa nascere le creature: un esemplare per creatura, con la sua… | vale: test | `test_d234_d237.py::test_d234_avvia_fa_nascere_un_esemplare_per_creatura` |
| ·2 | Sospendere toglie le creature dalla lista, «Avvia» le rimette con le… | vale: test | `test_d234_d237.py::test_d235_sospeso_lascia_il_tavolo_chiuso_per_sempre` |
| ·3 | «Scontro» da un incontro usa le sue creature, ferite comprese, e se… | vale: test | `test_d234_d237.py::test_d236_lo_scontro_usa_gli_esemplari_dell_incontro` |
| ·4 | «Turno successivo» (era «Prossimo turno») fa passare 6 secondi per i… | vale: test | `test_d234_d237.py::test_d237_turno_successivo_fa_passare_6_secondi` |
| ·5 | Un incontro che era in corso con creature ferite (la vecchia Vita per… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| ·6 | Un esemplare che non è di nessun incontro e non è nello scontro in… | vale: test | `test_d234_d237.py::test_d235_sospeso_lascia_il_tavolo_chiuso_per_sempre` |
| 1 | Uno scontro aperto da un incontro mai avviato lo avvia (scelta 3757):… | superata, fatta o risposta | D239; `test_d234_d237.py::test_d236_uno_scontro_da_un_incontro_non_avviato_lo_avvia` |
| 2 | «Turno successivo» con uno scontro aperto dallo stesso incontro è… | superata, fatta o risposta | D240; `test_d234_d237.py::test_d237_turno_successivo_fa_passare_6_secondi` |
| 3 | «Turno successivo» non fa scattare «inizio turno» e «fine turno»… | superata, fatta o risposta | D221, D241; `test_pacchetto_f.py::test_turn_start_and_turn_end_triggers_do_not_fire_when_time_passes_out_of_fights` |
| 4 | Gli esemplari fuori dallo scontro non hanno i numeri della loro riga… | superata, fatta o risposta | D238; `test_d234_d237.py::test_d238_a_specimen_out_of_a_fight_has_the_numbers_of_its_level` |
| 5 | Anche la rettifica del Master rifiuta un esemplare che non è al… | superata, fatta o risposta | D242; `test_d234_d237.py::test_d235_sospeso_lascia_il_tavolo_chiuso_per_sempre` |
| ·7 | Nessuna schermata è stata aperta in un browser. Il pannello… | superata, fatta o risposta | provate al tavolo l'01/12 (sezione 59) |

## 61. Prova al tavolo dell'01/12 (copia dei dati alla 0058)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | «Usa abilità» del Master: si sceglie chi agisce (PG e PNG),… | superata, fatta o risposta | provate al tavolo l'01/12 |
| ·2 | Rettifica del Master: Deniel HP 7558 → 7000, con «rettifica del… | superata, fatta o risposta | provate al tavolo l'01/12 |
| ·3 | Simulatore: un PG o una creatura inventata contro un bersaglio… | superata, fatta o risposta | provate al tavolo l'01/12 |
| ·4 | Plancia del giocatore: niente −/+, Danno, Cura, Spendi né Rettifica;… | superata, fatta o risposta | provate al tavolo l'01/12 |
| ·5 | Più bersagli su un'abilità a bersaglio singolo: si potevano… | superata, fatta o risposta | `test_gesto.py::test_a_single_target_ability_takes_one_target_and_the_list_says_how_many` |
| ·6 | Un bersaglio a terra dava «Scegli un bersaglio valido.»; ora dice chi… | superata, fatta o risposta | `test_gesto.py::test_a_downed_target_is_named_in_the_refusal` |
| ·7 | La barra fissa della plancia del giocatore tagliava i numeri di HP,… | superata, fatta o risposta | provate al tavolo l'01/12 |
| ·8 | I PNG scritti a mano non hanno punti vita. Sulla copia tutti e… | superata, fatta o risposta | D233; `test_gesto.py::test_d233_a_png_without_statistics_has_the_numbers_of_its_level` |
| ·9 | Una cura su chi è già al massimo scrive «Kelvin recupera 0 HP. HP… | da correggere | P2 |
| ·10 | Nessun PG della copia ha abilità attive del catalogo: «Usa abilità»… | superata, fatta o risposta | provate al tavolo l'01/12 |

## 62. Prova al tavolo del 30/11 (copia dei dati alla 0057)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Una passiva con l'immunità al Veleno, creata da Mondo → Abilità e… | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·2 | Il Veleno sulla plancia del PG morde a fine turno (−30). | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·3 | «Il tempo passa» dalla Campagna, 5 minuti: Eric perde 1000 PV di… | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·4 | Una bacchetta impilabile data in 3 copie; dandole 2 cariche che… | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·5 | Il giocatore passa una bacchetta a Eric (D180) e propone un oggetto… | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·6 | Nessun errore del server. | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·7 | Dopo «Dai un'abilità» la plancia e la scheda non rileggevano il… | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·8 | Il catalogo contava le pile, non le copie («1 copia nel mondo» per… | superata, fatta o risposta | `test_oggetti_a.py::test_master_gives_stackable_items_into_one_instance` |
| ·9 | Il registro dell'uso mostrava le cariche di prima dell'uso («cariche… | superata, fatta o risposta | `test_pacchetto_b.py::test_an_item_charge_is_spent_and_comes_back_like_every_recharge` |
| ·10 | Nell'editor dell'uso i campi grado, cariche e ore, una volta scritti,… | superata, fatta o risposta | provate al tavolo il 30/11 |
| ·11 | La stima di un uso che cura chi è pieno dice «cura 0–0», senza la… | da correggere | P2 |
| ·12 | Uno status appena applicato sulla plancia mostra la durata in minuti… | superata, fatta o risposta | D503; `test_d503_scontro.py::test_la_durata_si_legge_con_l_unita_della_plancia` |
| ·13 | Aperto il modulo «Nuova richiesta», non c'è un pulsante per chiuderlo. | superata, fatta o risposta | fatto: frontend/src/pages/Richieste.tsx:382 («Chiudi») |

## 63. Ottimizzazione TRIZ, giro 2

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il passo dopo: dividere la plancia. Il carico di board mescola ciò… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto |
| 2 | La memoria per sessione non vede le scritture di un'altra richiesta… | superata, fatta o risposta | `test_memo.py::test_una_scrittura_da_fuori_dall_app_si_vede_alla_richiesta_dopo` |
| 3 | Un id assurdo (oltre gli interi di SQLite) nelle rotte di un PG dà… | superata, fatta o risposta | `test_missioni_4.py::test_un_id_fuori_dagli_interi_di_sqlite_e_un_404` |
| 4 | Un PNG può avere titoli e classi? Oggi titoli.dai e classi.dai… | superata, fatta o risposta | D282; `test_d282.py::test_d282_un_png_riceve_un_titolo_e_ne_ha_le_statistiche` |
| 5 | Non fatto: un aiuto unico per «ciò che il giocatore vede degli… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto |

## 64. Ottimizzazione, giro 3

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | GET /api/regni legge ancora sette righe per regno (capitale, altri… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto (il punto 3 è il portatore unico, D415 e D523) |
| 2 | Un PG o un PNG letto per il solo nome porta con sé statistiche e… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto (il punto 3 è il portatore unico, D415 e D523) |
| 3 | Il tipo di un'entità e il suo modello («pg» → Character, «npc» → Npc,… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto (il punto 3 è il portatore unico, D415 e D523) |
| 4 | Le rotte delle missioni traducono i rifiuti per tipo… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto (il punto 3 è il portatore unico, D415 e D523) |
| 5 | La memoria per sessione tiene ora anche entità e domini (scelta 4104,… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto (il punto 3 è il portatore unico, D415 e D523) |
| 6 | _ora() (l'ora vera della scrittura, ISO) è copiata in dieci moduli: è… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto (il punto 3 è il portatore unico, D415 e D523) |

## 65. Prove al tavolo del 02/12 (maledizioni, inserimento, famigli, memoria del catalogo)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Maledizioni: la tab mostra «Braccio degli antichi»; il Master dà e… | superata, fatta o risposta | provate al tavolo il 02/12 |
| ·2 | Inserimento: «+ Crea» al volo di un oggetto da una concessione (nasce… | superata, fatta o risposta | provate al tavolo il 02/12 |
| ·3 | Famigli: Celsius (Lv 56) e Fahrenheit (Lv 3) convertiti, «Controllo 2… | superata, fatta o risposta | provate al tavolo il 02/12 |
| ·4 | Memoria del catalogo (giro 5): dopo ogni scrittura la richiesta dopo… | superata, fatta o risposta | provate al tavolo il 02/12 |
| ·5 | Da sistemare, solo schermate: nel «+ Lega pet» la specie è ancora un… | superata, fatta o risposta | fatto: frontend/src/components/Famigli.tsx:160 (SceltaRicerca) |

## 66. TRIZ, giro 4: le tensioni del 02/12

| N. | Voce | Esito | Prova |
|---|---|---|---|
| t1 | Regni, associazioni, casati e party: quattro sistemi simili / Unire… | superata, fatta o risposta | D329; `test_d329_d332.py::test_d329_un_tipo_e_un_pezzo_e_i_pezzi_del_regno_valgono_per_tutti` |
| t2 | Segretezza in quattro forme (status nascosti, fascia dell'avversario,… | superata, fatta o risposta | D354; `test_visione.py::test_il_master_rivela_e_vince_su_tutto` |
| t3 | Limite dei pet: libertà del giocatore contro scontri affollati /… | superata, fatta o risposta | D350; `test_d344_d350.py::test_d350_il_controllo_e_una_derivata_che_limita_i_legami` |
| t4 | Maledizione: un male, ma non la toglie un dissolvi qualsiasi /… | superata, fatta o risposta | D341; `test_d340_d343.py::test_d342_resta_alla_morte_al_riposo_e_al_dissolvi` |
| t5 | Una sola entità, due schermate: i seggi di una gilda (successione,… | superata, fatta o risposta | `test_tavolo_seggi_organizzazioni.py::test_i_seggi_di_ogni_organizzazione_e_il_consiglio_che_amministra_il_villaggio` |
| t6 | Gli inneschi nascono per sistema: innesco_regno, innesco_reputazione;… | superata, fatta o risposta | D358; `test_d358_d359.py::test_d358_un_innesco_solo_per_regni_e_reputazione` |
| t7 | Eliminare o archiviare: un party si elimina, le altre organizzazioni… | superata, fatta o risposta | D359; `test_d358_d359.py::test_d359_sciogliere_un_party_lo_archivia` |
| t8 | Bonus e malus scritti (maledizioni, passive dei pet, gilde… | superata, fatta o risposta | D360; `test_d357_d360.py::test_d360_da_completare_raccoglie_gli_abbozzi_di_ogni_tipo` |
| t9 | Conversione dei dati veri contro il loro azzeramento all'hosting… | superata, fatta o risposta | D59, D107 |
| t10 | Test lenti (85% del tempo in richieste vere, 100–200 istruzioni SQL… | superata, fatta o risposta | D367; `test_memo.py::test_si_calcola_una_volta_e_si_copia` |
| 1 | Un innesco solo per tutti i sistemi (una tabella, con l'effetto che… | superata, fatta o risposta | D358; `test_d358_d359.py::test_d358_un_innesco_solo_per_regni_e_reputazione` |
| 2 | Sciogliere un party lo archivia (come ogni organizzazione) invece di… | superata, fatta o risposta | D359; `test_d358_d359.py::test_d359_sciogliere_un_party_lo_archivia` |
| 3 | Un elenco «da completare» per il Master: gli abbozzi (specie,… | superata, fatta o risposta | D360; `test_d357_d360.py::test_d360_da_completare_raccoglie_gli_abbozzi_di_ogni_tipo` |

## 67. D358–D359: un innesco solo, il party sciolto si archivia

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Campagna → Regni, un regno: «+ Innesco» ogni 7 anni con una missione… | vale: test | `test_d358_d359.py::test_d358_il_tempo_che_passa_dice_gli_inneschi_scattati`, `test_d358_d359.py::test_d358_ogni_azione_ha_i_suoi_dati_e_i_suoi_proprietari` |
| ·2 | Un vassallaggio: «+ Contratto» (10% della Ricchezza ogni anno);… | vale: test | `test_d358_d359.py::test_d358_il_tempo_che_passa_dice_gli_inneschi_scattati`, `test_d358_d359.py::test_d358_ogni_azione_ha_i_suoi_dati_e_i_suoi_proprietari` |
| ·3 | Mondo → Organizzazioni → Reputazione: «+ Innesco» (Kelvin −3 verso… | vale: test | `test_d358_d359.py::test_d358_il_tempo_che_passa_dice_gli_inneschi_scattati`, `test_d358_d359.py::test_d358_ogni_azione_ha_i_suoi_dati_e_i_suoi_proprietari` |
| ·4 | Catalogo → Gruppi: «Sciogli» un party con due PG: sparisce… | vale: test | `test_d358_d359.py::test_d359_sciogliere_un_party_lo_archivia` |
| 1 | Le missioni del party sciolto restano com'erano (la chiusa come… | superata, fatta o risposta | D527; `test_d358_d359.py::test_d359_sciogliere_un_party_lo_archivia` |
| 2 | Archiviare vale per ogni organizzazione, non solo per il party: i… | superata, fatta o risposta | D527; `test_d358_d359.py::test_d359_sciogliere_un_party_lo_archivia` |
| 3 | Un'organizzazione archiviata non dà avvisi dei suoi inneschi (come i… | vale: test | `test_d358_d359.py::test_d358_un_organizzazione_archiviata_non_da_avvisi` |
| 4 | «Non ancora scattato» è 409 per ogni innesco (la reputazione dava… | vale: test | `test_d358_d359.py::test_d358_un_innesco_solo_per_regni_e_reputazione` |
| 5 | Un innesco «avviso» di un PG si può creare dalla rotta (nessuna… | superata, fatta o risposta | gli inneschi di un PG sono nel calendario; `test_calendario_eventi.py::test_gli_eventi_personali_del_giocatore`, `test_d358_d359.py::test_d358_un_sistema_nuovo_aggiunge_un_azione_non_una_tabella` |
| 6 | I tipi di azione sono quelli di oggi (avviso, dovuto, reputazione).… | superata, fatta o risposta | gli inneschi di un PG sono nel calendario; `test_calendario_eventi.py::test_gli_eventi_personali_del_giocatore`, `test_d358_d359.py::test_d358_un_sistema_nuovo_aggiunge_un_azione_non_una_tabella` |

## 68. Ottimizzazione, giro 5

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Una memoria del catalogo fra richieste (di processo): il contatore di… | superata, fatta o risposta | D367; `test_memo.py::test_il_catalogo_resta_fra_le_sessioni` |
| 2 | I modificatori e le fonti di un portatore (concessioni.vincolanti,… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto |
| 3 | db.get di voci, titoli, regni già letti si ripete quando la sessione… | superata, fatta o risposta | proposte di ottimizzazione, nessun difetto |

## 69. Ottimizzazione, giro 6: D367

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Una scrittura dello stato confermata da un'altra connessione del pool… | vale: test | `test_memo.py::test_una_scrittura_da_fuori_dall_app_si_vede_alla_richiesta_dopo` |
| 2 | Il controllo è una volta per sessione: una scrittura da fuori fatta… | vale: test | `test_memo.py::test_una_scrittura_da_fuori_dall_app_si_vede_alla_richiesta_dopo` |
| 3 | I valori con copia=False sono condivisi fra richieste e thread: chi… | vale: test | `test_memo.py::test_gli_oggetti_orm_restano_della_loro_sessione`, `test_memo.py::test_due_thread` |
| 4 | Un calcolo del catalogo non deve leggere oggetti dello stato già… | vale: test | `test_memo.py::test_un_calcolo_che_legge_lo_stato_non_resiste` |
| 5 | Cinque calcoli restituiscono oggetti ORM e restano della sessione… | vale: test | `test_memo.py::test_gli_oggetti_orm_restano_della_loro_sessione`, `test_memo.py::test_due_thread` |

## 70. Regni, passo 2: le viste del giocatore (scelte 4120–4122)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Diario → Regni (giocatore): a sinistra il PG (si sceglie in alto se… | a schermo | V13 |
| ·2 | Scheda: «Cittadinanza» nella finestra di stato è un collegamento alla… | a schermo | V13 |
| 1 | Il giocatore vede le statistiche del dominio del suo PG (scelta… | vale: test | `test_regni.py::test_passo2_il_giocatore_vede_cittadinanza_possedimenti_e_dominio_del_suo_pg`, `test_regni.py::test_passo2_il_pg_di_un_altro_non_esiste_il_master_li_vede_tutti` |
| 2 | Di un PNG il nome, non l'id (amministratore, vassallo, signore), come… | vale: test | `test_regni.py::test_passo2_il_giocatore_vede_cittadinanza_possedimenti_e_dominio_del_suo_pg`, `test_regni.py::test_passo2_il_pg_di_un_altro_non_esiste_il_master_li_vede_tutti` |
| 3 | Il contenitore di un possedimento (la città che contiene il tuo… | vale: test | `test_regni.py::test_d308_il_giocatore_vede_identita_governo_seggi_e_relazioni_pubbliche` |
| 4 | Le missioni del regno si mostrano anche chiuse (con «chiusa»): il… | vale: test | `test_regni.py::test_passo2_d310_le_missioni_del_regno_note_al_cittadino` |
| ·3 | Ciò che il PG amministra senza tenerlo (D307) e i seggi in cui siede… | superata, fatta o risposta | D489; `test_d489_regno_nascosto.py::test_parte_per_seggio_possedimento_vassallaggio_e_membro` |
| ·4 | Il contratto di vassallaggio (che cosa il PG deve al signore, D306)… | superata, fatta o risposta | `test_calendario_lettura.py::test_vassallaggi_mandati_e_storia_di_cui_e_parte` |
| ·5 | La storia dei possedimenti (passaggi di mano) non si mostra al… | superata, fatta o risposta | `test_calendario_lettura.py::test_vassallaggi_mandati_e_storia_di_cui_e_parte` |
| ·6 | Plancia di gioco: nessun collegamento ai regni (la plancia è già… | a schermo | V13 |
| ·7 | Modalità mock (npm run dev:mock): api/mock.ts non risponde a… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| ·8 | Percezione graduale (D308) e mappa: contratti, come prima. | superata, fatta o risposta | la percezione è fatta (D354); la mappa è un contratto (STUDIO_MAPPA) |

## 71. D329–D332: una sola entità (revisione 0070, scelte 4200–4217)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Seme dei tipi: Regno (cittadinanza, incassa chi chiude), Party… | vale: test | `test_d329_d332.py::test_d329_un_tipo_e_un_pezzo_e_i_pezzi_del_regno_valgono_per_tutti`, `test_d329_d332.py::test_d332_un_associazione_titolare_che_conosce_elegge_e_non_viaggia_insieme` |
| 2 | Un'associazione titolare di una missione si comporta come un gruppo… | vale: test | `test_d329_d332.py::test_d329_un_tipo_e_un_pezzo_e_i_pezzi_del_regno_valgono_per_tutti`, `test_d329_d332.py::test_d332_un_associazione_titolare_che_conosce_elegge_e_non_viaggia_insieme` |
| 3 | Chi decide per un'associazione senza capo: chi siede in un suo seggio… | superata, fatta o risposta | D527 |
| 4 | Conoscenza: con più organizzazioni, basta che una dica «conosce» (la… | vale: test | `test_missioni.py::test_d250_chi_conosce` |
| 5 | I destinatari «gruppi» di una condivisione… | vale: test | `test_missioni_3.py::test_3928_a_chi_si_offre` |
| 6 | Entrare e uscire non va nella storia dell'organizzazione… | vale: test | `test_d329_d332.py::test_d330_membri_ranghi_e_seggi` |
| 7 | Il nome di un party è unico fra tutte le organizzazioni (le voci):… | superata, fatta o risposta | i nomi delle voci sono unici per tipo (D6): scelta tecnica |
| 8 | Gli elettori «gruppo» di un seggio sono chi fa parte… | vale: test | `test_d329_d332.py::test_d332_un_associazione_titolare_che_conosce_elegge_e_non_viaggia_insieme` |
| 9 | Un esemplare di creatura non ha livello, razza, titoli né classe: un… | vale: test | `test_d329_d332.py::test_d331_esclusiva_requisiti_e_numeri` |
| 10 | Eliminare: un party si elimina davvero (DELETE /api/gruppi/{id}, come… | superata, fatta o risposta | D359; `test_d358_d359.py::test_d359_sciogliere_un_party_lo_archivia` |
| ·1 | Schermate (Master e giocatore) per le organizzazioni: solo le rotte. | superata, fatta o risposta | fatte (sezioni 73 e 74, D333–D336) |
| ·2 | La reputazione verso un'organizzazione: passo 1b (D333–D336). | superata, fatta o risposta | fatte (sezioni 73 e 74, D333–D336) |

## 72. D333–D336: la reputazione per id (revisione 0071, scelte 4220–4235)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il seme delle scale: PNG ±10, organizzazioni ±100, regni ±1000, dei… | vale: test | `test_d333_d336.py::test_d334_scala_e_fasce_per_tipo_di_bersaglio` |
| 2 | I valori sono interi. La scheda di prima aveva decimali: si… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | La ricompensa di una missione va a ognuno dei PG che incassano, non… | vale: test | `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi` |
| 4 | «Verso il committente» vale solo se il committente è un PNG; un… | vale: test | `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi` |
| 5 | Le gilde e i bersagli che non si trovano non si creano nei dati veri:… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 6 | La «gilda» della scheda di sempre è la prima organizzazione del PG… | vale: test | `test_d329_d332.py::test_d330_il_giocatore_vede_descrizione_capo_e_membri` |
| 7 | Il giocatore non vede la storia (i motivi del Master) né gli inneschi. | vale: test | `test_d333_d336.py::test_d336_il_giocatore_vede_fascia_e_numero` |
| 8 | Togliere una riga la riporta a «nessuna reputazione» (che vale zero),… | vale: test | `test_d333_d336.py::test_d333_la_reputazione_e_verso_un_entita_per_id` |
| ·1 | Schermate del Master per scale, rettifiche, storia e inneschi: solo… | superata, fatta o risposta | fatte (sezione 74) |
| ·2 | La reputazione verso un PG (D333 parla di organizzazioni, PNG e dei). | superata, fatta o risposta | fuori da D333: i bersagli sono organizzazioni, PNG e dei |

## 73. Passo 2 del giocatore: organizzazioni e reputazione (scelta 4260)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Scheda → tab Reputazione: legge GET /api/reputazione/pg/{id}. Righe… | a schermo | V13 |
| ·2 | Scheda → finestra di stato: dove c'era «Gilda» ora c'è… | a schermo | V13 |
| ·3 | Regni (/regni): a sinistra, sotto la cittadinanza, la sezione «Le mie… | a schermo | V13 |
| ·4 | Backend: ogni riga di reputazione porta anche prossima_fascia (scelta… | vale: test | `test_d333_d336.py::test_d336_il_giocatore_vede_fascia_e_numero` |
| ·5 | La modalità demo (mock) risponde alle due rotte, ricavandole dalla… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |
| 1 | L'ordine della reputazione: per tipo di bersaglio (organizzazioni,… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V13 |
| 2 | L'ordine delle organizzazioni: il party prima (con chi viaggia), poi… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V13 |
| 3 | Nella finestra di stato compaiono anche i regni di cui il PG è membro… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V13 |
| 4 | La fascia successiva è quella sopra; quella sotto (quanto manca per… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V13 |
| 5 | Il giocatore non vede storia né inneschi (ipotesi 7 del passo 1): né… | vale: test | `test_d333_d336.py::test_d336_il_giocatore_vede_fascia_e_numero` |
| b1 | La sezione «Le mie organizzazioni» sta bene nella pagina dei regni, o… | domanda | Q2 |
| b2 | Il giocatore deve vedere qualcosa di più di un'organizzazione (la… | superata, fatta o risposta | risposta dell'autore; `test_d329_d332.py::test_d330_il_giocatore_vede_descrizione_capo_e_membri` |
| b3 | Ripresa dalla risposta 5 del passo 1: ora che le schermate ci sono,… | superata, fatta o risposta | D339 |

## 74. Passo 2 del Master: organizzazioni e reputazione

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Campagna → Organizzazioni (accanto a Regni), tre viste: | a schermo | V13 |
| ·2 | Campagna → Missioni: nel modulo di un finale la sezione «Reputazione»… | a schermo | V13 |
| 1 | La reputazione sta in una vista della pagina delle organizzazioni,… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V13 |
| 2 | I membri possono essere anche esemplari di creatura (il server li… | vale: test | `test_d329_d332.py::test_d330_membri_ranghi_e_seggi` |
| 3 | Un seggio di un'organizzazione che non è un regno si crea dalla… | superata, fatta o risposta | `test_tavolo_seggi_organizzazioni.py::test_i_seggi_di_ogni_organizzazione_e_il_consiglio_che_amministra_il_villaggio` |
| 4 | «Apri in Regni» compare solo per i tipi che danno la cittadinanza… | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V13 |
| 5 | Gli inneschi di reputazione si creano, si fermano e si registrano;… | da correggere | P9 |
| 6 | Una scala cambia solo portata e fasce dopo la creazione (bersaglio e… | vale: test | `test_d333_d336.py::test_d334_scala_e_fasce_per_tipo_di_bersaglio` |
| 7 | Il requisito di cittadinanza si sceglie fra i regni non archiviati. | superata, fatta o risposta | scelte di interfaccia (D31); a schermo: V13 |
| b1 | «Lanterne di Valeria», «Eclipse», «Gilda dei Conciatori» (passo 1,… | superata, fatta o risposta | D339 |
| b2 | La reputazione nel resoconto della chiusura: il server la scrive nel… | superata, fatta o risposta | `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi` |
| b3 | Seggi delle associazioni: servono legge di successione ed elettori… | superata, fatta o risposta | `test_tavolo_seggi_organizzazioni.py::test_i_seggi_di_ogni_organizzazione_e_il_consiglio_che_amministra_il_villaggio` |
| ·3 | Le viste del giocatore (organizzazioni e reputazione del suo PG): le… | superata, fatta o risposta | fatte (sezione 73) |
| ·4 | Modalità mock (npm run dev:mock): api/mock.ts non risponde a… | superata, fatta o risposta | superata: la modalità dimostrativa non c'è più (D411) |

## 75. D340–D343: maledizioni (revisione 0073)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Scheda di Kelvin → tab Maledizioni: «Braccio degli antichi» in una… | vale: test | `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`, `test_d340_d343.py::test_d340_il_maleficium_e_un_dominio_senza_dio` |
| ·2 | Da Master, la stessa tab: «+ Dai maledizione» (sceglie fra le… | vale: test | `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`, `test_d340_d343.py::test_d340_il_maleficium_e_un_dominio_senza_dio` |
| ·3 | Mondo → Catalogo → Status: «Maledizione» e, sotto, «Braccio degli… | vale: test | `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`, `test_d340_d343.py::test_d340_il_maleficium_e_un_dominio_senza_dio` |
| ·4 | Mondo → Magia → Domini divini: «Maleficium», senza dio; «+ Dominio»… | vale: test | `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`, `test_d340_d343.py::test_d340_il_maleficium_e_un_dominio_senza_dio` |
| ·5 | Morte, riposo, «dissolvi»: la maledizione resta. Un'abilità con… | vale: test | `test_d340_d343.py::test_d342_resta_alla_morte_al_riposo_e_al_dissolvi` |
| ·6 | Editor delle missioni: una ricompensa che è uno status ha «dà /… | vale: test | `test_d340_d343.py::test_d342_una_missione_toglie_la_maledizione` |
| 1 | Stesso nome = stesso status, con la descrizione della prima trovata… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 2 | Le maledizioni convertite sono visibili al giocatore (le vedeva già… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 3 | «Maledizione» è unibile: un PG può portare più maledizioni diverse… | vale: test | `test_d361_d366.py::test_d361_si_toglie_il_ramo_oppure_una_maledizione_sola` |
| 4 | Una maledizione nuova nasce cattiva (la polarità è di ciascuno: il… | superata, fatta o risposta | D479: ciò che nasce al volo è neutro; `test_dopo_blocchi_3_4.py::test_d479_lo_status_nato_al_volo_e_neutro` |
| 5 | Il flag «non dissolvibile» vince sulla casella «dissolvibile» di un… | vale: test | `test_d340_d343.py::test_d342_resta_alla_morte_al_riposo_e_al_dissolvi` |
| 6 | La ricompensa che toglie toglie lo status indicato e tutti i suoi… | vale: test | `test_d340_d343.py::test_d342_una_missione_toglie_la_maledizione` |
| 7 | Un dominio senza dio non è mai il dominio di partenza di un dio nuovo… | vale: test | `test_dopo_blocchi_3_4.py::test_d475_ogni_dio_ha_il_suo_dominio` |
| 8 | Niente «Purificazione» nei dati di esempio: l'abilità che toglie il… | superata, fatta o risposta | contenuto che scrive il Master (D6) |
| b1 | Un «dissolvi» specifico per le maledizioni (che toglie solo una… | superata, fatta o risposta | D361; `test_d361_d366.py::test_d361_si_toglie_il_ramo_oppure_una_maledizione_sola` |
| b2 | I PNG e le creature possono avere maledizioni (come status sì); serve… | superata, fatta o risposta | D362; `test_d361_d366.py::test_d362_le_maledizioni_di_png_ed_esemplari` |
| b3 | Il tipo di danno Maleficium deve avere qualcosa di suo (resistenze,… | superata, fatta o risposta | D363; `test_d361_d366.py::test_d363_il_maleficium_e_un_dominio_come_gli_altri` |
| ·7 | Nessuna abilità di esempio che usi il Maleficium o tolga le… | superata, fatta o risposta | D363; `test_d361_d366.py::test_d363_il_maleficium_e_un_dominio_come_gli_altri` |

## 76. Inserimento dei dati: piano A–E (scelte 4400–4408)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Mondo → Catalogo → Titoli (e le altre tab): «Salva e nuova» salva e… | a schermo | V16 |
| ·2 | Ogni elenco del catalogo: con almeno un abbozzo compare «N da… | a schermo | V16 |
| ·3 | Concessioni di un titolo o di una razza: scrivere nel campo filtra… | a schermo | V16 |
| ·4 | Scheda di un PG → Titoli, Talenti, Devozioni; Archivio PNG → titoli e… | a schermo | V16 |
| ·5 | Missioni → un finale → Committente: scrivere un nome nuovo crea il… | a schermo | V16 |
| ·6 | Organizzazioni → Nuova: il tipo si sceglie scrivendo, «+ Crea» lo… | a schermo | V16 |
| ·7 | Regni → Possedimenti → Nuovo: il tipo si crea dal menu. | a schermo | V16 |
| ·8 | Missioni → Obiettivi → «Più righe»: un obiettivo per riga, «×3» =… | a schermo | V16 |
| ·9 | A 375 px: il menu si apre sotto il campo e scorre dentro di sé. | a schermo | V16 |
| 1 | Nascono abbozzi solo titoli, talenti e oggetti creati al volo (oltre… | superata, fatta o risposta | `test_inserimento.py::test_titolo_creato_al_volo_e_abbozzo_finche_non_lo_salvi`, `test_abilita_abbozzo.py::test_abilita_al_volo_nasce_abbozzo_e_il_master_la_completa` |
| 2 | «Duplica» non c'è per statistiche, gruppi e bestiario (codici e flag… | superata, fatta o risposta | fatto per il bestiario (80.10) |
| 3 | Le bozze sono del browser: su un altro computer non ci sono, e durano… | a schermo | V16 |
| 4 | Le righe in blocco si fermano alla prima rifiutata (non tentano le… | a schermo | V16 |
| 5 | I ranghi in blocco vanno sotto quelli esistenti, uno sotto l'altro… | a schermo | V16 |
| ·10 | Status al volo dall'editor delle meccaniche (D4, domanda 2 dello… | superata, fatta o risposta | D356; `test_d356.py::test_d356_lo_status_nasce_abbozzo_dall_editor_e_il_master_lo_completa` |
| ·11 | Il tipo nella modifica di un'organizzazione e il possedimento dalla… | da correggere | P10 |
| ·12 | Nelle concessioni «+ Crea» non c'è per gli status (D4) e per le… | da correggere | P10 |
| ·13 | Finali, seggi e compatibilità fra sfere in blocco (lo studio li… | da correggere | P10 |
| ·14 | Import ed export del catalogo (domanda 1 dello studio) e la Forgia… | superata, fatta o risposta | D355, D357; `test_d355.py::test_andata_e_ritorno_su_un_db_senza_quel_catalogo` |

## 77. D344–D350: specie e famigli, passo 1 (revisione 0074)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Scheda di Kelvin → tab Pet (sui dati veri dopo la revisione; i dati… | a schermo | V14 |
| ·2 | Da Master, la stessa tab: «+ Lega pet» (specie del bestiario, nome,… | a schermo | V14 |
| ·3 | Mondo → Catalogo → Bestiario: Topo dei Ghiacci e Wyrm del Fuoco come… | a schermo | V14 |
| ·4 | Le statistiche: date a una specie (es. VIT 20, +4/livello), il pet… | a schermo | V14 |
| ·5 | Il controllo: una passiva con un modificatore «derivata Controllo… | vale: test | `test_d344_d350.py::test_d350_il_controllo_e_una_derivata_che_limita_i_legami` |
| 1 | Il livello di riferimento della specie è il suo livello di base;… | vale: test | `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`, `test_d344_d350.py::test_d345_ogni_rarita_ha_la_sua_crescita` |
| 2 | La crescita è lineare (base + crescita × moltiplicatore × (livello −… | vale: test | `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`, `test_d344_d350.py::test_d345_ogni_rarita_ha_la_sua_crescita` |
| 3 | I moltiplicatori di partenza: Comune 1, poi +0,25 per gradino fino a… | vale: test | `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`, `test_d344_d350.py::test_d345_ogni_rarita_ha_la_sua_crescita` |
| 4 | Lo status del legame si chiama «Legame permanente»: «Legame» c'è già… | vale: test | `test_d344_d350.py::test_d344_un_famiglio_e_un_esemplare_legato_al_pg`, `test_regole_status.py::test_the_permanent_bond_of_a_familiar_is_a_status_applied_when_the_relation_is_born` |
| 5 | Il legame non scade, non lo toglie la morte né un «dissolvi»; lo… | vale: test | `test_d344_d350.py::test_d344_un_famiglio_e_un_esemplare_legato_al_pg`, `test_regole_status.py::test_the_permanent_bond_of_a_familiar_is_a_status_applied_when_the_relation_is_born` |
| 6 | Kelvin tiene i suoi 2 pet anche se il controllo di partenza è 1: il… | vale: test | `test_d344_d350.py::test_d350_chi_ne_ha_gia_di_piu_li_tiene` |
| 7 | Il controllo non dipende ancora da nessuna statistica (base 1,… | superata, fatta o risposta | D364; `test_d361_d366.py::test_d364_il_controllo_cresce_con_l_autorita` |
| 8 | Le abilità convertite: «Ignis» del famiglio è la skill «Ignis» già… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 9 | La passiva scritta a mano diventa descrizione dell'esemplare… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 10 | Le concessioni della specie danno agli esemplari solo le abilità… | superata, fatta o risposta | D386; `test_eventi_esemplari.py::test_una_passiva_concessa_conta_sulle_statistiche_dell_esemplare` |
| 11 | Le statistiche dell'esemplare si calcolano in lettura (nessuna riga… | vale: test | `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita` |
| 12 | Un esemplare legato nasce vivo; morte e resurrezione dei pet arrivano… | superata, fatta o risposta | D375, D441; `test_famigli_campo.py::test_un_pet_morto_resta_legato_e_non_entra` |
| 14 | I dati di esempio non hanno pet legati (scelta 4336): su un DB nuovo… | superata, fatta o risposta | storia: nota di lavoro o di migrazione, nulla da provare (D520) |
| 13 | Le evocazioni non cambiano: nello scontro restano come oggi; il… | vale: test | `test_comandi_pet.py::test_le_evocazioni_non_sono_pet` |
| b1 | Il controllo deve crescere con qualcosa (una statistica, il livello,… | superata, fatta o risposta | D364; `test_d361_d366.py::test_d364_il_controllo_cresce_con_l_autorita` |
| b2 | D348 (il controllo in combattimento, cosa fa il pet nel turno) è… | superata, fatta o risposta | D365, D375; `test_famigli_campo.py::test_chiamare_un_pet_costa_l_azione_bonus` |
| b3 | Il giocatore deve poter rinominare il suo pet, o resta una rettifica… | superata, fatta o risposta | D366; `test_d361_d366.py::test_d366_il_giocatore_rinomina_solo_il_suo_pet` |

## 78. D355: import ed export del catalogo (scelte 4500–4513)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Mondo → Catalogo → Import/Export → «Scarica il catalogo»: arriva… | a schermo | V16 |
| ·2 | Ricaricare lo stesso file: la prova a secco parte da sola e dice «N… | vale: test | `test_d355.py::test_andata_e_ritorno_su_un_db_senza_quel_catalogo` |
| ·3 | Correggere a mano il file (una descrizione; un nome di status nuovo… | a schermo | V16 |
| ·4 | Un errore nel file (un numero dove serve un testo): la riga rossa… | vale: test | `test_d355.py::test_un_errore_resta_nella_sua_voce_e_blocca_l_applicazione` |
| ·5 | Il passaggio al server: scaricare dal DB di sviluppo, caricare sul… | superata, fatta o risposta | contratto: si fa all'hosting (docs/migrazione/PIANO_PRIMA_DELL_HOSTING.md:89) |
| ·6 | A 375 px: i contatori vanno a capo, l'elenco scorre dentro il… | a schermo | V16 |
| 1 | Che cosa è catalogo: tutte le voci tranne le organizzazioni (i regni… | vale: test | `test_d355.py::test_ogni_tabella_e_catalogo_oppure_no` |
| 2 | L'id del file non serve a trovare la voce: solo tipo, nome e alias.… | vale: test | `test_d355.py::test_un_alias_vale_come_il_nome` |
| 3 | Un campo assente non si tocca; un elenco di righe presente diventa… | vale: test | `test_d355.py::test_reimportare_lascia_le_righe_con_il_loro_id` |
| 4 | Con un errore non si applica nulla (nemmeno le voci giuste): il file… | vale: test | `test_d355.py::test_un_errore_resta_nella_sua_voce_e_blocca_l_applicazione` |
| 5 | L'import non tocca ciò che i personaggi hanno ricevuto: una… | vale: test | `test_d355.py::test_l_import_non_tocca_cio_che_i_personaggi_hanno_ricevuto` |
| 6 | Le voci nuove nascono «definite» (salvo che il file dica lo stato);… | vale: test | `test_d355.py::test_le_voci_che_mancano_nascono_abbozzi` |
| 7 | Gli abbozzi che chiedono un codice (statistica, risorsa, sfera, dio)… | vale: test | `test_d355.py::test_le_voci_che_mancano_nascono_abbozzi` |
| 8 | Le combinazioni fra status si aggiungono e non si tolgono; le regole… | vale: test | `test_d355.py::test_modo_salta_lascia_le_voci_che_ci_sono` |
| 9 | Controlli: quelli del database e del tipo di ogni campo, più flag,… | da correggere | P1 (provato l'11/12: due status genitori l'uno dell'altro si importano senza errore) |
| 10 | Il limite è 6 MB (il file va in multipart): oggi il catalogo vero… | vale: test | `test_d355.py::test_file_non_valido` |
| 11 | Una tabella nuova del catalogo (anche dei lavori in parallelo su… | vale: test | `test_d355.py::test_ogni_tabella_e_catalogo_oppure_no` |
| b1 | Il passaggio al server deve portare anche regni, missioni e PNG, o… | superata, fatta o risposta | basta il catalogo (docs/migrazione/PIANO_PRIMA_DELL_HOSTING.md:89, D415) |
| b2 | Con un errore in una voce: niente oppure tutto il resto? (Ipotesi:… | superata, fatta o risposta | niente; `test_d355.py::test_un_errore_resta_nella_sua_voce_e_blocca_l_applicazione` |

## 79. D361–D364, D366: una maledizione sola, maledizioni di PNG ed esemplari, controllo con l'Autorità, nome del pet (revisione 0076, scelte 4600–4608)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Il controllo vale 1 + ⌊Autorità / 50⌋ (+1 ogni 50 di Autorità, per… | superata, fatta o risposta | D412, D364; `test_d361_d366.py::test_d364_il_controllo_cresce_con_l_autorita` |
| 2 | L'Autorità si riconosce dal flag autorita (come Fede e Fortuna), dato… | superata, fatta o risposta | D412, D364; `test_d361_d366.py::test_d364_il_controllo_cresce_con_l_autorita` |
| 3 | Togliere una maledizione sola (D361) è lo stesso «rimuovi status» con… | vale: test | `test_d361_d366.py::test_d361_si_toglie_il_ramo_oppure_una_maledizione_sola` |
| 4 | Le maledizioni del PNG stanno in una finestra «Maledizioni»… | vale: test | `test_d361_d366.py::test_d362_le_maledizioni_di_png_ed_esemplari` |
| 5 | Il giocatore rinomina dalla tab «Pet» (✎ sulla riga, poi «Rinomina»):… | vale: test | `test_d361_d366.py::test_d366_il_giocatore_rinomina_solo_il_suo_pet` |
| 6 | Il Maleficium non aveva nulla di speciale nel codice (verificato; un… | vale: test | `test_d361_d366.py::test_d363_il_maleficium_e_un_dominio_come_gli_altri` |

## 80. D357, D360: la Forgia e «Da completare» (scelte 4700–4708)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Che cosa diventa un pezzo e che cosa resta testo. Diventano… | vale: test | `test_d357_d360.py::test_d357_l_abilita_iniziale_di_una_classe_e_una_concessione` |
| 2 | Un talento razziale è un'abilità (di solito passiva) che la razza… | vale: test | `test_d357_d360.py::test_d357_talenti_razziali_lingue_e_abilita_di_un_titolo_sono_concessioni` |
| 3 | Una lingua è una skill della categoria «Lingua» (D60); «+ Crea» la fa… | vale: test | `test_d357_d360.py::test_d357_talenti_razziali_lingue_e_abilita_di_un_titolo_sono_concessioni` |
| 4 | «Vincolata» non si sceglie nella Forgia: vale la proposta del tipo di… | vale: test | `test_oggetti_b.py::test_creation_delivers_the_class_starting_equipment` |
| 5 | (Risolta il 03/12, scelta 4800: ora nasce abbozzo.) L'abilità creata… | superata, fatta o risposta | `test_abilita_abbozzo.py::test_abilita_al_volo_nasce_abbozzo_e_il_master_la_completa` |
| 6 | «Da completare» sta in Mondo → Catalogo, come prima voce del menu,… | a schermo | V16 |
| 7 | Il criterio delle descrizioni che aspettano: una riga che comincia… | vale: test | `test_d357_d360.py::test_d360_maledizioni_ed_esemplari_che_aspettano_i_pezzi` |
| 8 | Dove si apre una riga: l'editor del suo tipo con la voce aperta… | a schermo | V16 |
| 9 | «+ Lega pet» parte senza specie scelta (prima c'era la prima… | a schermo | V14 |
| 10 | «Duplica» nel Bestiario copia descrizione, livello di base, rarità,… | a schermo | V14 |
| ·1 | Mondo → Forgia → Classe: scrivere solo il nome e salvare; poi una… | a schermo | V12 |
| ·2 | Forgia → Razza: talenti razziali e lingue scelti o creati (chip con… | a schermo | V12 |
| ·3 | Forgia → Titolo: solo il nome; poi uno con rarità, bonus e abilità… | a schermo | V12 |
| ·4 | Mondo → Catalogo → Da completare: le righe, il filtro per tipo e la… | a schermo | V16 |
| ·5 | Scheda di un PG → Pet → «+ Lega pet»: la specie si sceglie scrivendo… | a schermo | V14 |
| ·6 | Catalogo → Bestiario: «Duplica» su una specie con statistiche e… | a schermo | V14 |

## 81. D356: gli status nelle meccaniche per id, lo status abbozzo dall'editor delle meccaniche (revisione 0077, scelte 4650–4664)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Nel salvato non c'era nulla da rifare. Le meccaniche salvate… | vale: test | `test_d356.py::test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato` |
| 2 | La forma per id è quella di sempre della meccanica (voce:<id>, l'id… | vale: test | `test_d356.py::test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato` |
| 3 | Le API accettano ancora il nome accanto all'id (tradotto al… | vale: test | `test_d356.py::test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato` |
| 4 | La polarità si sceglie fra positivo e negativo: «neutro» non esiste… | superata, fatta o risposta | D466, D479; `test_blocco3_catalogo.py::test_uno_status_senza_polarita_e_neutro` |
| 5 | Solo il Master crea al volo. Il giocatore che compone un incantesimo… | vale: test | `test_d356.py::test_d356_lo_status_nasce_abbozzo_dall_editor_e_il_master_lo_completa` |
| 6 | Qualunque modifica del Master rende definito l'abbozzo (anche solo… | vale: test | `test_d356.py::test_d356_lo_status_nasce_abbozzo_dall_editor_e_il_master_lo_completa` |
| 7 | Le altre entità indicate per nome nell'editor (tipo di danno,… | superata, fatta o risposta | D368; `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo` |

## 82. Prove al tavolo e TRIZ, giro 6 (notte del 02–03/12, scelte 4800–4803)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | Maledizioni (D361, D362): la maledizione nascosta non si vede dal… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| ·2 | Inserimento dei dati (A–E): voce creata al volo che nasce abbozzo,… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| ·3 | Famigli (D344–D350, D364, D366): conversione di Celsius e Fahrenheit;… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| ·4 | Dati vecchi (6/6, prima e dopo D367): crescita della specie, rarità,… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| ·5 | D355: export e reimport a secco danno 292 invariate; dalla pagina «1… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| ·6 | D358: un innesco di −3 ogni ora, avanzando di 3 ore, scatta 3 volte… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| ·7 | D357, D360: la Forgia salva una classe con il solo nome («Domatore… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| ·8 | D356: nell'editor di una nuova abilità, sotto «Applica status», ho… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| 1 | Un buco nell'editor delle meccaniche (4801): sopra «Effetto»… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| 2 | La formula «Arma» restava passando da «Danno» ad «Applica status»… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| 3 | Un'abilità creata al volo nasceva definita (4800; era l'ipotesi 5 di… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| t1 | Un'abilità creata al volo deve comparire fra le cose da completare,… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| t2 | Un componente pensato per le righe finisce anche nelle colonne. /… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| t3 | Un valore d'ufficio aiuta finché non passa in silenzio dove non… | superata, fatta o risposta | provate o corrette al tavolo quella notte |
| t4 | Una razza vuole concedere un talento, ma una fonte concede solo… | superata, fatta o risposta | contratto: «Non deciso» di docs/migrazione/REGOLE/fonti_e_concessioni.md (D523 lo lascia fuori) |
| t5 | I parametri del controllo dei pet (base 1, un punto ogni 50 AUT)… | superata, fatta o risposta | D412; `test_d410_d415.py::test_le_derivate_sono_righe_del_catalogo_con_la_formula_come_albero` |
| t6 | Archiviare una voce fa perdere l'esclusiva di regno. / — / Da… | superata, fatta o risposta | D527 |
| t7 | La memoria del catalogo fra le richieste (D367) è veloce, ma un… | superata, fatta o risposta | `test_memo.py::test_gli_oggetti_orm_restano_della_loro_sessione` |
| t8 | Nell'editor delle meccaniche restano voci scelte per nome: tipo di… | superata, fatta o risposta | D368; `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo` |
| t9 | Gli status hanno solo due polarità; uno come «Bagnato» non è né buono… | superata, fatta o risposta | D466; `test_blocco3_catalogo.py::test_uno_status_senza_polarita_e_neutro` |
| t10 | I lavori in parallelo litigano sui documenti. Ogni unione dà… | superata, fatta o risposta | proposta sul modo di lavorare |
| t11 | Alcuni test storici sono risultati instabili negli alberi di lavoro… | superata, fatta o risposta | D520, prove storiche ritirate |

## 83. D368: le etichette sono voci del catalogo, l'editor delle meccaniche per id (revisione 0078, scelte 4850–4867)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| 1 | Nessuna etichetta seminata. Il catalogo parte senza etichette.… | superata, fatta o risposta | D477; `test_dopo_blocchi_3_4.py::test_d477_la_mazza_benedetta_contro_i_non_morti_nel_seme` |
| 2 | Una sfera o un dio restano la loro voce anche come etichetta (#Vis è… | vale: test | `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo` |
| 3 | Anche il giocatore fa nascere etichette abbozzo, indirettamente: se… | vale: test | `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo` |
| 4 | «+ Crea» solo per etichetta e specie. Sfere, tipi di danno,… | vale: test | `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo` |
| 5 | Le richieste aperte e gli scontri già salvati possono avere etichette… | vale: test | `test_d368.py::test_il_motore_confronta_le_etichette_per_id` |
| 6 | I modelli della Forgia restano scritti per nome; l'editor li… | vale: test | `test_editor_catalogo.py::test_every_forge_template_uses_catalog_statuses` |
| 7 | Il riepilogo nella scheda di un giocatore può mostrare voce:<id> di… | a schermo | V4 |
| 8 | Rinominare un'etichetta tiene il nome di prima fra gli altri nomi,… | vale: test | `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| 9 | mech_nomi ora è per id per tutto, non più solo per gli status: chi… | vale: test | `test_d368.py::test_il_motore_confronta_le_etichette_per_id` |
| ·1 | Etichette per nome: un'abilità salvata con le etichette «Proiettile… | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·2 | Tipo di danno: scritto per nome, torna come riferimento (voce:19). Il… | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·3 | Rinomina: «Proiettile notturno» → «Dardo d'ombra». La meccanica tiene… | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·4 | Giocatore: riceve 403 creando un'etichetta dal catalogo. | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·5 | «Prova D368» si apre con «#Dardo d'ombra» e «#Ignis» per nome. | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·6 | «Lama rotante» scritta nel campo Etichette → «+ Crea l'etichetta» →… | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·7 | Il tipo di danno cerca fra i tipi senza «+ Crea»; scelto… | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·8 | Catalogo → Etichette mostra le due etichette, il nome vecchio fra gli… | vale: test | `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`, `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla` |
| ·9 | un .mc-f.mc-wide annidato in un campo a colonna era alto 220px (lo… | superata, fatta o risposta | corretti e guardati il 03/12 |
| ·10 | i chip delle etichette stavano sopra il nome del campo: ora stanno… | superata, fatta o risposta | corretti e guardati il 03/12 |

## 84. Giro a mano di tutta l'interfaccia, resa grafica (03/12, Master, copia dei dati, larghezza desktop, 375px e tema scuro)

| N. | Voce | Esito | Prova |
|---|---|---|---|
| ·1 | sottotitoli con «·» in testa o doppio quando la classe o il ruolo del… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·2 | il registro dei tiri (30 righe) e il diario della sessione nella… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·3 | Simulatore: le tre scelte di «Contro» andavano a capo («Inventato» su… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·4 | in un elenco che scorre, il tooltip nascosto di una riga allungava il… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·5 | le schede che scorrono di lato (Richieste, la barra delle sezioni su… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·6 | nei Titoli e nei Talenti della scheda il nome nell'elenco del Master… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·7 | procedura guidata della Razza: «Talenti razziali» si leggeva due… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·8 | i codici interni («(D357)», «D360:», «(D6)», circa 215 punti fra… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·9 | «Da completare» scrive il tipo dell'abilità per nome («Abilità ·… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
| ·10 | editor della missione: il titolo «Pubblica» sta a sinistra come gli… | superata, fatta o risposta | corretti e guardati nel giro a mano del 03/12 |
