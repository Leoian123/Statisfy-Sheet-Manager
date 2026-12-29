# Tempo e durate

Le regole del tempo di gioco e delle durate così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/`.

Fuori da questo file: che cosa fa uno status, alla scadenza applica, morte e regole del riposo sugli status → status; usi, costo e regole della ricarica di un'abilità → abilità; righe di modificatore → modificatori; concessioni → fonti e concessioni; progresso → scambio di progresso; richieste → richieste.

## Il tempo del gioco

- Il tempo è una grandezza del gioco, misurata in secondi di tempo di gioco (D15). — test: `test_status_istanze.py::test_time_out_of_combat_wears_statuses_and_never_the_perennial_ones`
- Un turno di scontro dura 6 secondi (D15). — test: `test_risorse.py::test_regen_is_computed_on_elapsed_time_exact_and_capped`, `test_d61_d73.py::test_a_cooldown_can_last_days_months_or_years_of_game_time`
- Il tempo non passa da solo: niente timer, niente processi in background, nessun uso dell'ora reale (D15). — test: `test_regole_tempo.py::test_time_does_not_pass_by_itself`
- Una sola operazione fa passare il tempo, `avanza_tempo`: un insieme di portatori, una durata in secondi, un contesto. Vale per i portatori scelti, non per il mondo: due personaggi possono passare lo stesso tempo in contesti diversi (D15). — test: `test_risorse.py::test_master_advances_time_out_of_combat`, `test_risorse.py::test_time_endpoint_permissions_and_validation`
- Tutto ciò che dipende dal tempo reagisce a quell'operazione. Ogni reazione è una funzione a sé, e se ne aggiungono altre senza toccare l'operazione (D15). — test: `test_risorse.py::test_reaction_registry_accepts_new_reactions`
- Accanto al tempo dei portatori la campagna ha **un orologio unico**, l'«ora del mondo», che il Master muove per gli eventi del mondo (D261, D468). Ogni PG ha in più il suo presente: vedi «Il presente di ciascuno». L'orologio avanza con il tempo del tavolo: «Il tempo passa» e il «Riposo del gruppo» del Master, il «Turno successivo» di un incontro, ogni round dello scontro strutturato; la fine turno sulla plancia di un PG no. Ci leggono le scadenze delle missioni. Vedi [missioni](missioni.md). — test: `test_missioni_1b.py::test_d261_l_orologio_della_campagna_e_chi_lo_muove`
- **I calendari leggono l'orologio** (D380): l'orologio resta in secondi di gioco dall'apertura dell'MMO; un calendario dice che data è a quell'ora. Ognuno ha un rapporto con il tempo di gioco (Aethermoor 1/1; il mondo reale 1/3: un'ora vera ogni tre di gioco), la data all'apertura, i mesi, la settimana se c'è e le ere. Il Master li cambia dal Catalogo (Calendari): cambiare un calendario non sposta nessuna scadenza, cambia come si legge. Il principale è quello con cui lo schermo scrive le date; gli altri si leggono al passaggio. Le date dei moduli si scrivono nel principale. — test: `test_calendari.py`
- Quando fa passare il tempo («Il tempo passa», il «Riposo del gruppo») il Master sceglie se si muove anche l'orologio o solo il tempo dei portatori scelti; di partenza si muove (D268). — test: `test_missioni_1c.py::test_d268_il_tempo_per_qualcuno_senza_muovere_il_mondo`
- Lo zero dell'orologio è l'apertura dell'MMO nella finzione; la campagna vera comincia dal giorno 0, quella di esempio dal giorno 100 (D726). Il Master lo regola avanti o indietro, con l'avviso delle scadenze che il cambio attraversa; è una correzione dell'ora, non tempo vissuto (D269). — test: `test_missioni_1c.py::test_d269_l_orologio_dall_apertura_e_il_master_lo_regola`, `test_d726_partenza.py::test_d726_un_server_nuovo_ha_mondo_e_campagna_ma_nessuna_persona`
- «Annulla» di uno scontro riporta indietro anche l'orologio, del tempo che l'azione annullata aveva fatto passare, e i presenti di chi era nello scontro, non quelli degli altri; non oltre ciò che la storia dello scontro tiene (D270, D228, D469). — test: `test_missioni_1c.py::test_d270_annulla_riporta_l_orologio_e_riapre_il_finale`, `test_missioni_1c.py::test_d270_annulla_non_va_oltre_la_storia_dello_scontro`, `test_presenti.py::test_d469_d270_annulla_riporta_indietro_solo_chi_era_nello_scontro`

### Chi fa passare il tempo

- In scontro il tempo passa a fine turno: 6 secondi, nel contesto del turno di scontro (D15). — test: `test_status_istanze.py::test_duration_drops_six_seconds_at_each_turn_end_in_a_fight`
- Fuori dagli scontri lo fa passare il Master con «Il tempo passa», scegliendo portatori, durata e contesto (D15). — test: `test_risorse.py::test_master_advances_time_out_of_combat`, `test_risorse.py::test_time_endpoint_permissions_and_validation`
- Il riposo del gruppo è tempo che passa nel contesto del riposo (D56). Vedi «Il riposo del gruppo».
- «Turno successivo» di un incontro della Forgia fa passare 6 secondi, nel contesto del turno di scontro, per tutti quelli al tavolo dell'incontro: i PG del gruppo e gli esemplari vivi. Status a turni, danni e cure a turno, ricariche: è il tempo che passa, nessun conto a parte (D237). Non è uno scontro: «inizio turno» e «fine turno» non scattano (D221). — test: `test_d234_d237.py::test_d237_turno_successivo_fa_passare_6_secondi`
- La scelta dei portatori per «Il tempo passa» e per il riposo propone i membri del gruppo, PG, PNG e creature, e il Master la cambia (D125). — test: `test_d124_d126.py::test_rest_and_time_propose_the_group_members`, `test_pacchetto_b.py::test_time_passes_out_of_fights_for_the_npcs_and_creatures_of_the_group`

### Contesti

- Il contesto dice che cosa fanno i portatori in quel tempo (combattimento, riposo, studio, meditazione, caccia…). I contesti sono voci di dati aperte, che il Master può creare (D15, D26). — test: `test_risorse.py::test_context_is_found_by_flag_never_by_name`
- Nessun contesto ha un trattamento speciale per il nome: «combattimento» è solo il contesto che passa a fine turno, e il riposo è il contesto che usa il riposo del gruppo (D15, D56). — test: `test_risorse.py::test_context_is_found_by_flag_never_by_name`, `test_passo6c3.py::test_rest_is_time_passing_in_the_rest_context`
- Il contesto decide solo la rigenerazione delle risorse. Durate degli status e ricariche scorrono in qualsiasi contesto (D15, D39). — test: `test_status_istanze.py::test_time_out_of_combat_wears_statuses_and_never_the_perennial_ones`, `test_passo6c1.py::test_time_advanced_by_the_master_wears_cooldowns`

## Il presente di ciascuno

Il tempo asincrono fra i giocatori, primo passo ([studio](../../STUDIO_TEMPO_ASINCRONO.md) §5). Se tutti i presenti coincidono, il programma si comporta come con l'orologio solo.

- **Ogni PG ha un presente**: fino a che ora del mondo ha vissuto. Nasce all'ora dell'orologio, o alla frontiera se è più avanti (D573), quindi finché nessuno diverge ogni presente è l'orologio. Un gruppo che gioca insieme condivide il presente dei suoi membri; se i membri divergono il gruppo non ne ha uno (D468). — test: `test_presenti.py::test_d468_finche_nessuno_diverge_ogni_presente_e_l_orologio`, `test_presenti.py::test_d468_un_pg_nuovo_nasce_all_ora_della_campagna`
- **PNG ed esemplari restano pigri** e vivono fino al presente del PG che li tocca (D468, D388). — test: `test_presenti.py::test_d473_il_contatto_e_solo_un_avviso_per_il_master`
- **Vivere il tempo muove solo il presente di chi lo vive**: «Il tempo passa» per alcuni, il riposo, il turno di un incontro, i round dello scontro (solo chi partecipa). Con «muove anche il mondo» si muove anche l'orologio. La fine turno sulla plancia di un PG non muove il suo presente (D469). — test: `test_presenti.py::test_d469_il_tempo_di_qualcuno_muove_solo_il_suo_presente`, `test_presenti.py::test_d469_il_riposo_del_gruppo_muove_i_presenti_di_chi_riposa`, `test_presenti.py::test_d469_il_turno_della_plancia_non_muove_il_presente`, `test_d406_d409.py::test_il_riposo_e_lo_scontro_di_tutti_toccano_solo_i_presenti`
- **Correggere l'orologio** (D269) porta con sé solo i presenti che erano all'ora dell'orologio; chi era già altrove resta dov'era (D469, D484). — test: `test_presenti.py::test_d469_regolare_l_orologio_porta_con_se_chi_era_all_ora_del_mondo`, `test_dopo_blocchi_3_4.py::test_d484_la_correzione_muove_solo_chi_era_all_orologio_e_lo_scarto_resta_0`
- **Un PG che entra in un gruppo** indietro rispetto al suo presente lo raggiunge; uno che entra avanti resta dov'è, e il Master riceve un avviso (D480). — test: `test_dopo_blocchi_3_4.py::test_d480_chi_entra_indietro_raggiunge_il_gruppo_chi_e_avanti_resta`

### La frontiera e la conta

- **La frontiera è il presente più indietro fra i PG che contano**: sotto, la storia è fissata; sopra, è ancora in movimento (D470). — test: `test_presenti.py::test_d470_il_master_toglie_e_rimette_un_pg_dalla_conta`
- **Nessuna regola da sé per chi è assente a lungo**: il Master toglie un PG dalla conta e lo rimette (D470). — test: `test_presenti.py::test_d470_il_master_toglie_e_rimette_un_pg_dalla_conta`
- **Chi rientra nella conta ed è indietro riparte dalla frontiera**: vive riposando il tempo che gli manca, solo sulla sua scheda, e quei giorni non li può più giocare. Vale solo per chi era fuori dalla conta (D569). — test: `test_d569.py::test_d569_chi_rientra_riparte_dalla_frontiera_e_il_mondo_resta`, `test_d569.py::test_d569_chi_e_avanti_o_conta_gia_resta_al_suo_presente`
- **La frontiera torna indietro solo in due casi**: «Annulla», con i presenti di chi era nello scontro (D270, D469, D569), e la fine di un evento (D573, sotto). Un PG nuovo non la abbassa (D573). — test: `test_presenti.py` (D469), `test_d569.py::test_d573_un_pg_nuovo_nasce_alla_frontiera_se_e_avanti_all_orologio`, `test_d569.py::test_d573_con_la_frontiera_indietro_un_pg_nuovo_nasce_all_ora_del_mondo`
- La plancia del Master mostra orologio, frontiera e presenti sullo stesso asse del calendario (D470). — test: `test_presenti.py::test_d468_finche_nessuno_diverge_ogni_presente_e_l_orologio`

### Il fermo nel tempo

- **Il fermo è uno status concesso**, «Fermo nel tempo» (flag `fermo_nel_tempo`): chi lo porta non vive tempo. Lo dà e lo toglie il Master (D471, D112, D113). — test: `test_presenti.py::test_d471_chi_e_fermo_non_vive_tempo`
- Arriva da sé a chi supera lo scarto massimo dalla frontiera, la regola `tempo_scarto_massimo_giorni`; di partenza è 0, cioè mai: decide il Master (D471, D484). — test: `test_presenti.py::test_d471_oltre_lo_scarto_massimo_il_fermo_arriva_da_se`, `test_dopo_blocchi_3_4.py::test_d484_la_correzione_muove_solo_chi_era_all_orologio_e_lo_scarto_resta_0`
- Chi riceve il fermo durante uno scontro lo finisce: i round muovono ancora il suo presente (D483). — test: `test_dopo_blocchi_3_4.py::test_d483_il_fermo_non_ferma_uno_scontro_aperto`

### Che cosa legge il presente

- **Gli inneschi, il calendario, i conti alla rovescia e il diario di un PG leggono il suo presente**: il suo innesco scatta nel suo giorno, il suo calendario dice «adesso» al suo presente, la sua pagina del diario prende la sua data. Il Master legge l'orologio (D472). — test: `test_presenti.py::test_d472_l_innesco_il_calendario_e_il_diario_di_un_pg_leggono_il_suo_presente`
- La scadenza di una missione presa da un PG si conta sul suo presente; quella di un gruppo o di un regno resta sull'orologio (D482). Vedi [missioni](missioni.md). — test: `test_dopo_blocchi_3_4.py::test_d482_la_scadenza_di_un_pg_si_legge_al_suo_presente`
- Un tiro di un PG prende come ora di gioco il suo presente (D504).
- **Ogni fatto di un PG è datato al suo presente**: l'uso di un'abilità, una ricompensa, un cambio di reputazione, un report di missione. I fatti dei PNG, degli esemplari, del Master e del mondo restano all'ora del mondo (D540). — test: `test_d540.py::test_d540_l_uso_di_un_pg_porta_il_suo_presente_quello_di_un_png_l_ora_del_mondo`, `test_d540.py::test_d540_ricompense_e_reputazione_di_un_pg_al_suo_presente`, `test_d540.py::test_d540_il_report_di_missione_al_presente_di_chi_lo_manda`
- La ricarica di un'idea improvvisata di un PG scorre con il tempo che vive lui, non con l'orologio del mondo che passa senza di lui (D442, D540). — test: `test_prove_05_12.py::test_d416_l_improvvisato_ha_la_ricarica_del_suo_livello` — test: `test_d504_difetti.py::test_il_tiro_ricorda_l_ora_del_mondo`

### Il recupero di chi è indietro

- Chi è indietro recupera **giocando o a forfait**, a scelta. Il salto lo chiede il giocatore per il suo PG e lo approva il Master, anche cambiando fin dove; il Master lo fa anche da sé. Una richiesta nuova ritira quella di prima (D541). — test: `test_d541_recupero.py::test_d541_il_giocatore_chiede_il_salto_e_il_master_lo_approva`
- Il salto muove il presente del PG, non l'orologio; va oltre il presente, e chi è fermo nel tempo non salta (D541, D471). — test: `test_d541_recupero.py::test_d541_il_giocatore_chiede_il_salto_e_il_master_lo_approva`, `test_d541_recupero.py::test_d541_chi_e_fermo_non_salta`
- Nel salto il PG vive i blocchi delle sue routine approvate (vedi [routine](routine.md)) e riposa nel resto: il tempo fra un blocco e l'altro si vive come un riposo (D541). — test: `test_d541_recupero.py::test_d541_nel_salto_si_vivono_le_routine_e_il_master_scrive_il_progresso`
- Il giocatore vede da dove parte e fin dove può arrivare: l'ora del mondo e il presente del suo gruppo (D541, D470). — test: `test_d541_recupero.py::test_d541_il_giocatore_chiede_il_salto_e_il_master_lo_approva`

### Il contatto

- **Un contatto** è un PG al presente T che agisce su un'entità condivisa (un PG, un PNG, un esemplare, un oggetto, un regno, un luogo) che un altro PG ha già vissuto più avanti di T. Senza la mappa ogni entità condivisa toccata conta (D473). — test: `test_presenti.py::test_d473_il_contatto_e_solo_un_avviso_per_il_master`, `test_presenti.py::test_d473_nello_scontro_un_contatto_e_un_avviso`
- Nasce anche dai luoghi e dai regni toccati, dal passaggio di un oggetto e dalle letture: chi guarda al suo presente ciò che un altro ha già cambiato più avanti lascia lo stesso segno di chi lo tocca. Il Master che guarda non lascia segni (D481). — test: `test_dopo_blocchi_3_4.py::test_d481_il_luogo_e_il_regno_che_passano_di_mano`, `test_dopo_blocchi_3_4.py::test_d481_l_oggetto_passato_di_mano`, `test_dopo_blocchi_3_4.py::test_d481_la_lettura_lascia_il_segno`
- **Le letture che osservano** sono quelle che mostrano lo stato di un'entità: la scheda di un regno o di un luogo, e ciò che il Master rivela a un PG con la visione (lo status mostra il suo portatore, un altro nome il PNG). Negare (grado «nulla») non osserva; chi guarda e non è un PG non ha un presente. Elenchi e mappe che mostrano solo nomi e presenza non osservano (D542). — test: `test_d542_osservazioni.py::test_d542_cio_che_il_master_mostra_a_un_pg_e_un_osservazione`, `test_d542_osservazioni.py::test_d542_negare_non_osserva_e_chi_non_e_un_pg_non_ha_presente`, `test_d542_osservazioni.py::test_d542_l_entita_di_un_dato`
- **Mai vietare l'azione di un giocatore**: l'azione passa e il Master riceve un avviso con i due presenti; il giocatore non lo vede. Lo stesso contatto ripetuto aggiorna l'avviso (D473). — test: `test_presenti.py::test_d473_il_contatto_e_solo_un_avviso_per_il_master`
- Il Master decide una volta: accettare nel canone, creare un paradosso, o un backlash di Tempus di cui sceglie la fascia, con il suo status addosso a chi ha agito (D473). — test: `test_presenti.py::test_d473_le_decisioni_del_master`

### Il mondo a un'ora

- **Chi è indietro trova un PNG o un esemplare com'era al suo presente**: prima che un PNG viva oltre la frontiera, il programma ne ricorda lo stato; chi legge a un'ora precedente parte da lì e il tempo passa come sempre fino alla sua ora (D561). Con tutti i presenti uguali non ricorda nulla. — test: `test_d561_istantanee.py::test_chi_e_indietro_legge_il_png_com_era`, `test_d561_istantanee.py::test_con_i_presenti_uguali_non_nasce_nessuna_copia`
- Leggere a un'ora non cambia nulla, né lo stato né il ricordo; una lettura che non salva non lascia ricordi; oltre la marca del PNG si legge il PNG vero (D561). — test: `test_d561_istantanee.py::test_leggere_a_un_ora_non_cambia_nulla`, `test_d561_istantanee.py::test_una_lettura_che_non_salva_non_lascia_copie`, `test_d561_istantanee.py::test_oltre_la_marca_si_legge_il_png_vero`, `test_d561_istantanee.py::test_due_copie_uguali_consecutive_sono_una`
- **Nessuno cambia il passato**: chi è indietro agisce sul PNG vero, ed è un contatto (D473); la sua azione e le correzioni del Master all'ora del mondo non entrano in ciò che vede chi sta fra il suo presente e la marca del PNG. Gli scenari lo misurano (`scripts/istantanee_scenari.py`).

### Gli eventi del mondo reale

- Un evento dichiara chi partecipa. Quando il presente di un partecipante arriva all'inizio dell'evento e un altro è ancora indietro, il Master riceve un avviso che lo invita a fermare chi è avanti e a mettere in pari chi è indietro (D474). — test: `test_presenti.py::test_d474_l_evento_avvisa_e_chi_non_partecipa_non_conta`
- Chi non partecipa non conta per la frontiera durante l'evento; se è ancora indietro rispetto al suo inizio conta finché non lo raggiunge (D474, D484). — test: `test_presenti.py::test_d474_l_evento_avvisa_e_chi_non_partecipa_non_conta`, `test_dopo_blocchi_3_4.py::test_d484_chi_non_partecipa_ed_e_indietro_conta`
- Finito l'evento, chi non partecipava torna a contare dal suo presente, anche se è più indietro: i giorni che gli mancano li gioca (D573). — test: `test_d569.py::test_d573_finito_l_evento_chi_non_partecipava_conta_dal_suo_presente`

## Che cosa succede quando il tempo passa

- Quando il tempo passa per un portatore: le risorse si rigenerano, le durate degli status scalano e a zero lo status scade, danni e cure a turno agiscono, le ricariche scalano (D15, D39, D48). — test: `test_risorse.py::test_master_advances_time_out_of_combat`, `test_passo6c2.py::test_poison_acts_once_for_every_turn_that_passes_until_it_expires`
- Il risultato non dipende da come si divide il tempo: un'ora in una volta vale quanto sessanta minuti uno alla volta, anche per risorse, scatti e ricariche insieme (D38, D48). — test: `test_passo6c1.py::test_regeneration_does_not_depend_on_how_time_is_split`, `test_passo6c2.py::test_result_does_not_depend_on_how_time_is_split`, `test_passo6c1.py::test_cooldowns_do_not_depend_on_how_time_is_split_and_end_turn_counts_once`
- In scontro e fuori il calcolo è lo stesso: la fine turno di uno scontro fa ciò che fanno 6 secondi fatti passare dal Master (D38). — test: `test_passo6c1.py::test_end_of_turn_is_the_same_computation_on_the_sheet_and_in_a_fight`
- Il tempo passa per ogni portatore: PG, PNG e creature, dentro e fuori dagli scontri. Un PNG o una creatura del gruppo rigenera, vede scadere i suoi status e subisce danni e cure a turno come un PG (D15, D29, D125). — test: `test_passo6c2.py::test_time_ticks_for_any_bearer_and_end_turn_on_the_sheet_is_time`, `test_risorse.py::test_every_bearer_with_the_resource_regenerates`, `test_pacchetto_b.py::test_time_passes_out_of_fights_for_the_npcs_and_creatures_of_the_group`
- Che cosa succede quando uno status scade (alla scadenza applica, la sua origine): vedi status.

### Danni e cure a turno

- Danno e cura a turno di uno status (Veleno, Bruciatura, Sanguinamento, Rigenerazione) agiscono per il tempo trascorso, dentro e fuori dagli scontri, una volta per ogni turno di 6 secondi, fino alla scadenza: 3 turni rimasti = 3 scatti (D39, D48). Che cosa fa ogni scatto: vedi status. — test: `test_passo6c2.py::test_poison_acts_once_for_every_turn_that_passes_until_it_expires`, `test_passo6c2.py::test_tick_maths_is_the_one_of_a_fight`
- Fuori da uno scontro ogni scatto passa da tutte le passive del portatore, come in scontro: resistenze, riduzioni, immunità, invulnerabilità, scudi, anti-cura, salvavita (D202). Il salvavita di una passiva che salva è un uso, e fa partire la ricarica scritta nella sua meccanica (§13.1 di D113). — test: `test_pacchetto_d.py::test_out_of_fights_a_passive_resistance_reduces_the_poison_tick`, `test_pacchetto_d.py::test_out_of_fights_an_invulnerable_passive_stops_the_tick`, `test_pacchetto_d.py::test_out_of_fights_a_passive_lifesaver_is_a_use_that_starts_its_recharge`
- **Fuori dagli scontri scattano anche gli inneschi delle passive del portatore**, come in scontro: lo scatto di un danno a turno è un colpo e fa scattare «quando vieni colpito», la soglia di vita e gli altri; vale anche per uno status applicato a mano o da una concessione e per «alla scadenza applica» (D214). Un innesco che non trova un bersaglio valido (fuori dagli scontri non c'è un nemico) non agisce, e il registro lo dice. — test: `test_pacchetto_e.py::test_out_of_fights_a_when_hit_trigger_fires_on_the_poison_tick`, `test_pacchetto_e.py::test_out_of_fights_a_life_threshold_trigger_fires`, `test_pacchetto_e.py::test_out_of_fights_a_trigger_without_a_valid_target_does_not_act`
- **Anche fuori dagli scontri lo scatto di un innesco è un uso**: fa partire la ricarica della passiva, o quella di un giorno di «N usi al giorno» (D642, D532). Gli usi «per scontro» lì non limitano gli inneschi, perché non c'è uno scontro. — test: `test_pacchetto_e.py::test_out_of_fights_a_trigger_spends_the_use_and_starts_its_recharge`, `test_pacchetto_e.py::test_out_of_fights_uses_per_fight_do_not_count`
- **Ciò che una passiva consuma fuori dagli scontri si salva come in scontro, e torna solo con la sua ricarica** (D215): lo scudo assorbito in parte resta speso fra un passaggio di tempo e l'altro; esaurito è un uso e fa partire la sua ricarica; quando la ricarica finisce torna intero. — test: `test_pacchetto_e.py::test_a_passive_shield_spent_out_of_fights_stays_spent_until_its_recharge`, `test_pacchetto_e.py::test_what_a_passive_spent_comes_back_when_its_recharge_ends`
- **Lo scudo di una passiva è uno solo, in scontro e fuori** (D219): uno scontro comincia con lo scudo che resta, speso fuori compreso, e ciò che spende resta speso anche dopo; torna solo con la sua ricarica. — test: `test_pacchetto_f.py::test_a_fight_starts_with_the_shield_left_and_saves_what_it_spends`, `test_pacchetto_f.py::test_a_shield_exhausted_in_a_fight_comes_back_only_with_its_recharge`, `test_pacchetto_f.py::test_undoing_a_fight_action_gives_back_the_shield_it_spent`
- **Il danno di uno status senza autore fa scattare solo gli inneschi di chi lo subisce** («quando vieni colpito», la soglia di vita): quando non si sa chi ha messo lo status, il portatore non conta come chi colpisce, e il suo «quando colpisci» non scatta. Vale in scontro e fuori (D220). Chi ha messo lo status si sa se è lì: in scontro un combattente, fuori dagli scontri il portatore stesso; il danno o la cura a turno di una passiva sono del portatore. Il programma tratta come «quando colpisci» anche «quando uccidi» ([DA_RIVEDERE_2026-12-11.md](../archivio/DA_RIVEDERE_2026-12-11.md), «Già deciso, pacchetto F»). — test: `test_pacchetto_f.py::test_out_of_fights_a_status_without_author_does_not_fire_when_you_hit`, `test_pacchetto_f.py::test_in_a_fight_a_status_whose_author_is_not_there_does_not_make_the_bearer_hit`, `test_pacchetto_f.py::test_the_author_of_a_status_is_found_by_who_caused_it`
- **Senza autore nessuno uccide**: se uno status di cui non si sa chi l'ha messo uccide il portatore, «quando uccidi» non scatta per nessuno (D222). — test: `test_pacchetto_f.py::test_without_author_nobody_kills`
- **Gli inneschi «a inizio turno» e «a fine turno» scattano solo in scontro**, dove ci sono turni: il tempo che passa fuori dagli scontri non li fa scattare, anche se scorre a turni di 6 secondi per i danni e le cure a turno (D221). — test: `test_pacchetto_f.py::test_turn_start_and_turn_end_triggers_do_not_fire_when_time_passes_out_of_fights`
- **Fuori dagli scontri un innesco cambia tutte le risorse del portatore** (HP, MP, SP, KI e le altre), e una sua formula legge le statistiche di combattimento e i massimi della sua scheda, come in scontro (D202, D214). Un esemplare di creatura non ha statistiche (D205): le legge come un combattente senza scheda. — test: `test_pacchetto_f.py::test_out_of_fights_a_trigger_changes_every_resource_and_reads_the_combat_stats`, `test_pacchetto_f.py::test_out_of_fights_a_trigger_reads_the_bearer_max_life`
- **Uno status che il portatore ha come tratto scatta e agisce anche fuori dagli scontri**, come in scontro: il suo danno o la sua cura a turno ogni 6 secondi finché si ha la fonte, con i secondi dall'ultimo scatto contati fra un passaggio di tempo e l'altro; i suoi comportamenti valgono (D48, D202, D217). Lo stesso status applicato a chi lo ha come tratto nasce accanto al tratto ([DA_RIVEDERE_2026-12-11.md](../archivio/DA_RIVEDERE_2026-12-11.md), «Già deciso, pacchetto F»). — test: `test_pacchetto_f.py::test_a_status_held_as_a_trait_ticks_out_of_fights_however_time_is_split`, `test_pacchetto_f.py::test_a_status_held_as_a_trait_acts_out_of_fights`, `test_pacchetto_f.py::test_the_same_status_applied_to_who_has_it_as_a_trait_is_an_instance_of_its_own`
- **Ciò che gli inneschi fanno fuori dagli scontri torna a chi fa passare il tempo** (D214): le righe del registro sono nella risposta di «Il tempo passa» e del riposo del gruppo (per il Master), e nel registro della plancia con la fine turno sulla scheda (nella forma per il giocatore, D53). — test: `test_pacchetto_f.py::test_the_trigger_lines_come_back_with_time_passing`, `frontend/tests/riposo.test.ts` («il messaggio del riposo riporta ciò che hanno fatto gli inneschi delle passive»)
- Uno status perenne con danno o cura a turno scatta ogni 6 secondi senza fine; i secondi dall'ultimo scatto si contano anche fra un passaggio di tempo e l'altro (D48). — test: `test_passo6c2.py::test_perennial_tick_counts_seconds_since_its_last_tick`, `test_passo6c2.py::test_a_long_time_with_a_tick_status_is_handled`
- Anche l'effetto a turno di una passiva (danno o cura) scatta per il tempo trascorso fuori dagli scontri, un turno alla volta, come per gli status; una passiva non scade. Non dipende da come si divide il tempo. Una passiva con una condizione d'uso non scatta fuori da un'azione (D48, D112, D198, D213). — test: `test_pacchetto_c.py::test_a_passive_tick_acts_out_of_fights_one_turn_at_a_time`, `test_pacchetto_c.py::test_a_passive_tick_with_a_usage_condition_does_not_act_out_of_an_action`

## Le durate

- Ogni durata si salva in secondi; in scontro si mostra in turni (secondi / 6) (D15). — test: `test_status_istanze.py::test_time_out_of_combat_wears_statuses_and_never_the_perennial_ones`
- Le durate sono di tre tipi (D4, D15, D124):
  - **secondi**: scala ogni volta che per il portatore passa del tempo, in qualsiasi contesto, e a zero lo status scade (D15);
  - **perenne**: il tempo non lo fa mai scadere; resta finché qualcuno non lo toglie (D4);
  - **finché l'origine lo mantiene**: vedi sotto (D124).
  — test: `test_status_istanze.py::test_time_out_of_combat_wears_statuses_and_never_the_perennial_ones`, `test_d124_d126.py::test_time_never_expires_it_and_the_master_can_change_its_duration`
- La durata la decide chi applica, la definizione la suggerisce soltanto (D4). Il Master cambia la durata di un'istanza a mano (allunga, accorcia, rende perenne), anche da e verso «finché l'origine lo mantiene» (D4, D124). Vedi status. — test: `test_d124_d126.py::test_time_never_expires_it_and_the_master_can_change_its_duration`
- Uno status dura uguale dentro e fuori dagli scontri: la stessa istanza, la stessa durata in secondi (D15, D52). — test: `test_status_istanze.py::test_statuses_stay_on_the_bearer_after_the_fight_closes`

### Durate suggerite

- Uno status del catalogo può avere una durata suggerita; il Master che applica senza indicare la durata riceve quella (D4, D47). — test: `test_passo6c2.py::test_seed_statuses_have_a_suggested_duration_and_the_master_gets_it_by_default`
- Gli status di partenza hanno durate suggerite proposte da chi implementa: sono un seed provvisorio, che il Master cambia dall'editor (D26, D47). — test: `test_passo6c2.py::test_seed_statuses_have_a_suggested_duration_and_the_master_gets_it_by_default`
- Cambiare la durata suggerita non tocca le istanze già addosso (D4). — test: `test_passo6c2.py::test_seed_statuses_have_a_suggested_duration_and_the_master_gets_it_by_default`
- La definizione può suggerire anche la durata «finché l'origine lo mantiene» (D124). — test: `test_regole_tempo.py::test_a_definition_can_suggest_while_the_origin_maintains_it`
- Durata del risultato di una combinazione e della morte: vedi status (D45, D50).

### «Finché l'origine lo mantiene»

- È il terzo tipo di durata. Si sceglie quando lo status viene applicato (dalla meccanica dell'abilità, o dal Master a mano indicando chi lo mantiene), non sul catalogo (D124). — test: `test_d124_d126.py::test_the_master_applies_it_by_hand_naming_who_maintains_it`, `test_d124_d126.py::test_the_aura_reaches_the_paladin_and_two_companions_and_remembers_its_origin`
- L'istanza ricorda la sua origine: chi lo mantiene e con quale abilità (D55, D124). — test: `test_d124_d126.py::test_the_aura_reaches_the_paladin_and_two_companions_and_remembers_its_origin`
- Il tempo che passa non lo fa scadere (D124). — test: `test_d124_d126.py::test_time_never_expires_it_and_the_master_can_change_its_duration`
- Si toglie da solo, con `rimuovi`, quando l'origine (D124):
  - muore — test: `test_d124_d126.py::test_the_paladin_falls_and_the_aura_leaves_the_companions`, `test_d124_d126.py::test_a_real_fall_in_the_engine_ends_what_the_fallen_maintained`;
  - perde l'abilità che lo mantiene — test: `test_d124_d126.py::test_the_paladin_loses_the_ability_and_the_aura_leaves_everyone`;
  - smette volontariamente di mantenerlo, dentro o fuori da uno scontro — test: `test_d124_d126.py::test_the_origin_stops_maintaining_voluntarily_out_of_a_fight`;
  - non è più insieme al portatore (D126) — test: `test_d124_d126.py::test_a_companion_removed_from_the_group_loses_the_status`, `test_d124_d126.py::test_a_combatant_leaves_the_fight_and_what_it_maintained_on_others_goes`.
- La fine di uno scontro non lo toglie di per sé: se origine e portatore restano insieme, continua (D124, D126). — test: `test_d124_d126.py::test_the_fight_ends_and_the_aura_stays_on_the_three`
- Morte e riposo del portatore valgono come per ogni altro status (D124). Vedi status.
- «Alla scadenza applica» può dare uno status con questa durata (D131). Vedi status.
- L'aura che arriva ai compagni con questa durata: vedi status e abilità (D123, D124).

## Il gruppo e «insieme»

- Il gruppo è l'elenco di chi viaggia insieme. Lo compone e lo modifica il Master (D125). — test: `test_d124_d126.py::test_only_the_master_composes_groups_and_a_missing_member_is_refused`
- Ne fanno parte PG, PNG e creature (un famiglio, un alleato di passaggio) (D125). — test: `test_pacchetto_b.py::test_time_passes_out_of_fights_for_the_npcs_and_creatures_of_the_group`
- Un portatore sta in un solo gruppo alla volta, oppure in nessuno (D125). — test: `test_d124_d126.py::test_aura_with_two_companions_in_the_same_group_out_of_a_fight`
- Il gruppo non ha altre proprietà: niente inventario comune, gerarchie o regole proprie (D125). — test: nessuno (criterio; vedi «Regole senza test»)
- Fuori dagli scontri «alleati» sono i membri del proprio gruppo; in scontro resta il lato alleato (D125). — test: `test_d124_d126.py::test_aura_with_two_companions_in_the_same_group_out_of_a_fight`
- Il gruppo iniziale è «Gruppo di Alba Chiara», con gli 8 PG e nessun PNG, modificabile (D125). — test: `test_d124_d126.py::test_the_initial_group_has_all_the_characters`
- Chi esce dal gruppo smette di mantenere gli status che vi aveva portato e perde quelli mantenuti dagli altri (D125). — test: `test_d124_d126.py::test_a_companion_removed_from_the_group_loses_the_status`
- In scontro una passiva senza innesco raggiunge anche chi entra dopo l'inizio (D125). Vedi abilità.

### Che cosa vuol dire «insieme»

- Fuori dagli scontri due portatori sono insieme se sono nello stesso gruppo. Ognuno è insieme a sé stesso (D126). — test: `test_d124_d126.py::test_together_out_of_fights_is_the_same_group_and_everyone_is_with_themselves`
- In scontro sono insieme finché nessuno dei due esce (D126). — test: `test_d124_d126.py::test_together_out_of_fights_is_the_same_group_and_everyone_is_with_themselves`
- **Esce dallo scontro** è un'azione del Master (fuga o uscita). Chi esce smette di mantenere gli status che manteneva sugli altri e perde quelli che gli altri mantenevano su di lui; tiene quelli che mantiene su sé stesso (D126). — test: `test_d124_d126.py::test_a_combatant_leaves_the_fight_and_what_it_maintained_on_others_goes`
- Se uno dei due è in uno scontro e l'altro no, non sono insieme, anche nello stesso gruppo: uno status «finché l'origine lo mantiene» si toglie. Chi è uscito dallo scontro torna a contare il gruppo (D124, D126, D192). — test: `test_pacchetto_c.py::test_one_in_a_fight_and_the_other_out_is_not_together`
- **La portata** (D192): una passiva del portatore indica per id le abilità che lo raggiungono ovunque si trovi, anche quando non è insieme a chi le usa. Esempio: il re ha «Invoca», che una volta a settimana porta a sé i suoi cavalieri; i cavalieri hanno, dal titolo, «Convocabile», che indica «Invoca». La portata la porta il bersaglio e viene da una fonte (D112). È un comportamento di un'abilità passiva con il suo dato, le abilità per id (D121); vale la loro derivazione (D64). Conta dove uno status mantenuto finirebbe perché i due non sono più insieme: uscendo dallo scontro, alla chiusura, fuori dagli scontri. — test: `test_pacchetto_c.py::test_the_reach_keeps_what_an_ability_maintains_wherever_the_bearer_is`, `test_pacchetto_c.py::test_the_reach_needs_its_datum`
- «Insieme» e la portata decidono solo se ciò che un'abilità mantiene resta: non limitano né aprono i bersagli. Fuori dagli scontri un'abilità si usa su un bersaglio di un altro gruppo (D192, D212). — test: `test_pacchetto_d.py::test_together_does_not_limit_the_targets`
- Una passiva con una condizione d'uso non dà portata: vale solo usando (D112, D213). — test: `test_pacchetto_d.py::test_a_reach_with_a_usage_condition_gives_no_reach`

## Durate e scontri

- Gli status stanno sul portatore, non nello scontro: dopo lo scontro continuano a scorrere con il tempo, e valgono nello scontro successivo se non sono scaduti (D4, D52). Vedi status. — test: `test_status_istanze.py::test_statuses_stay_on_the_bearer_after_the_fight_closes`
- Fuori dagli scontri le durate scalano solo quando il tempo passa (D52). — test: `test_status_istanze.py::test_time_out_of_combat_wears_statuses_and_never_the_perennial_ones`
- «Nuovo scontro» non tocca gli status: vivono sul portatore e scadono con il tempo (D50). — test: `test_api.py::test_old_effects_are_gone_and_reset_keeps_statuses`
- **Chiusura di uno scontro.** Per la durata tocca solo gli status «finché l'origine lo mantiene»: restano quelli la cui origine è nello stesso gruppo del portatore, gli altri si tolgono (D126). — test: `test_d124_d126.py::test_fight_close_keeps_the_group_aura_and_removes_the_enemy_one_but_not_a_timed_poison`
- Gli status in secondi o perenni non si tolgono alla chiusura per la loro durata né per chi li ha applicati (D126). Uno status con il comportamento «finisce con lo scontro» si toglie comunque: vedi status (D51, D133). — test: `test_d124_d126.py::test_fight_close_keeps_the_group_aura_and_removes_the_enemy_one_but_not_a_timed_poison`
- Gli status di controllo restano dopo lo scontro: vedi status (D49).
- **La posizione è del personaggio** (D227): la sceglie la plancia e la cambia anche un'abilità, in scontro e fuori; ciò che il motore cambia torna sulla plancia. — test: `test_d224_d228.py::test_d227_a_position_changed_by_an_ability_goes_back_to_the_board`, `test_portatore_motore.py::test_a_position_changed_in_the_state_goes_back_to_the_board`
- **«Annulla» nello scontro riporta tutto com'era** (D228): anche le ricariche lunghe partite con l'azione, gli oggetti consumati e le cariche spese. — test: `test_d224_d228.py::test_d228_undo_gives_back_the_long_recharge_and_the_consumed_item`

## Ricariche nel tempo

Usi, ricarica dell'abilità e non dell'istanza, partenza dal primo uso, ricarica che resta al personaggio: vedi abilità (D86, D96, D97, D104).

- Una ricarica può durare turni di scontro o tempo di gioco, anche giorni, mesi o anni, e si conta sul tempo di gioco (D15, D73). — test: `test_d61_d73.py::test_a_cooldown_can_last_days_months_or_years_of_game_time`
- Un mese di gioco vale 30 giorni, un anno 365 (D85). — test: `test_d61_d73.py::test_a_cooldown_can_last_days_months_or_years_of_game_time`
- Le ricariche scalano ogni volta che per il portatore passa del tempo, in qualsiasi contesto; a zero l'abilità è di nuovo pronta (D39). — test: `test_passo6c1.py::test_time_advanced_by_the_master_wears_cooldowns`, `test_d84_d86.py::test_d86_the_cooldown_service_is_keyed_by_bearer_and_ability_with_real_foreign_keys`
- Una ricarica lunga scorre anche dentro uno scontro, a 6 secondi per turno, e alla fine dello scontro resta al personaggio con il tempo che manca (D73). Lo scontro la rilegge a ogni azione: il tempo fatto passare fuori a scontro aperto vale anche dentro (D226). — test: `test_d61_d73.py::test_engine_counts_a_long_cooldown_in_game_seconds`, `test_d61_d73.py::test_a_long_cooldown_goes_through_a_fight_and_stays_on_the_character`
- La ricarica scorre anche mentre il personaggio non ha l'abilità (D97). Vedi abilità.
- **Una sola ricarica, dentro e fuori dallo scontro** (D226): partita dalla plancia a scontro aperto vale nello scontro, partita nello scontro è subito sulla scheda; una ricarica a turni scala di 6 secondi alla fine di ogni turno di chi l'ha usata. Una ricarica di N turni conta il turno in cui si usa: è pronta al turno N+1 di chi l'ha usata (D229). «Nuovo scontro» e la morte azzerano ancora le ricariche a turni; avviare uno scontro strutturato no: chi entra porta quelle che ha (D230). — test: `test_engine.py::test_cooldown_and_action_economy`, `test_d102_d104.py::test_d104_in_a_fight_the_engine_counts_on_the_spot`, `test_d224_d228.py::test_d226_a_recharge_started_on_the_board_blocks_the_open_fight`, `test_d224_d228.py::test_d226_a_fight_recharge_is_on_the_table_and_time_outside_counts`, `test_d224_d228.py::test_d226_a_turn_recharge_scales_with_the_end_of_ones_turn_and_a_new_fight_keeps_it`
- La carica sull'istanza di un oggetto si ricarica come ogni ricarica, dentro e fuori dagli scontri (D73, D166). Vedi oggetti. — test: `test_pacchetto_b.py::test_an_item_charge_is_spent_and_comes_back_like_every_recharge`
- «All In» si ricarica in un giorno di tempo di gioco (D73, D113). — test: `test_d61_d73.py::test_all_in_recharges_in_one_day_of_game_time_and_costs_nothing`

## Rigenerazione delle risorse

- La rigenerazione sta nella definizione della risorsa: una regola per contesto, «formula ogni N secondi» (D15). — test: `test_risorse.py::test_master_advances_time_out_of_combat`
- Senza una regola per il contesto in corso la risorsa non si rigenera. «Niente rigenerazione in combattimento» è l'assenza di una regola, non una regola (D15, D26). — test: `test_risorse.py::test_rule_removed_means_no_regen_and_rule_changed_applies_at_once`
- La regola è un ritmo, calcolato sul tempo trascorso e non a scatti: in 90 secondi una regola «ogni 60 secondi» rende una volta e mezza (D38). — test: `test_risorse.py::test_regen_is_computed_on_elapsed_time_exact_and_capped`, `test_passo6c1.py::test_vit_4_recovers_24_hp_in_an_hour_however_time_is_split`
- Il valore si conserva esatto, con i decimali; a schermo si mostra per difetto (99,6 si legge 99) e il costo si confronta con il valore esatto (D38, D54). — test: `test_passo6c2.py::test_resource_values_are_written_rounded_down_and_kept_exact`
- La rigenerazione non supera mai il massimo (D15). — test: `test_risorse.py::test_regen_is_computed_on_elapsed_time_exact_and_capped`
- Una rigenerazione può essere negativa (cariche che si disperdono); una risorsa non scende mai sotto zero (D43). — test: `test_passo6c1.py::test_negative_regeneration_in_the_engine_never_goes_below_zero`, `test_passo6c1.py::test_charges_are_a_catalog_resource_with_fixed_max_pips_and_decay`
- Si rigenera ogni portatore che possiede la risorsa: PG, PNG e creature (D29). — test: `test_risorse.py::test_every_bearer_with_the_resource_regenerates`, `test_risorse.py::test_engine_regenerates_every_combatant_that_owns_the_resource`
- Una creatura guarisce da sola: ogni esemplare vivo vive il tempo che passa e rigenera da sé, anche fuori dal gruppo dei PG e senza che il Master lo scelga; massimi e rigenerazione vengono dai dati della sua specie nel bestiario (D205). **Da progettare**: vedi «Non deciso». — test: nessuno
- Fino ad allora una creatura non ha statistiche: fuori dagli scontri il massimo delle sue risorse è quello che lo scontro le ha scritto; senza, il suo valore attuale, che il tempo non taglia mai (D205, scelte 3352, 3353). — test: `test_pacchetto_b.py::test_the_group_rest_regenerates_a_creature_up_to_the_max_of_its_fight`, `test_pacchetto_b.py::test_a_creature_without_a_written_max_is_never_cut_by_time`
- Valori di partenza, seed provvisori modificabili dall'editor: KI `VIT / 30` ogni 6 secondi in combattimento, `VIT / 15` ogni 60 secondi fuori, `VIT / 5` ogni 60 secondi in meditazione; HP `VIT / 10` ogni 60 secondi fuori combattimento (D15, D26). — test: `test_risorse.py::test_master_advances_time_out_of_combat`

## Il riposo del gruppo

- Il riposo del gruppo fa passare il tempo, con `avanza_tempo`, per i membri del gruppo (PG, PNG e creature), nel contesto del riposo, per la durata del riposo. Ne vengono la rigenerazione con le regole di quel contesto e lo scorrere di durate e ricariche (D56, D125). — test: `test_passo6c3.py::test_rest_is_time_passing_in_the_rest_context`, `test_pacchetto_b.py::test_the_group_rest_regenerates_a_creature_up_to_the_max_of_its_fight`
- Il riposo non porta le risorse al massimo per conto suo: recupera ciò che le regole del contesto danno in quel tempo (D56). — test: `test_passo6c3.py::test_rest_is_time_passing_in_the_rest_context`
- La durata del riposo la indica il Master; quella proposta è un seed provvisorio (D56). — test: `test_passo6c3.py::test_rest_is_time_passing_in_the_rest_context`
- Dopo il tempo, il riposo toglie gli status con il flag `rimosso_dal_riposo`: vedi status (D56).

## Non deciso

- **I dati della specie** (D205, da progettare): oggi la specie del bestiario ha solo livello e rarità (D68). Quali dati ha (statistiche o massimi) e come crescono con livello e rarità si decide in un passo suo. Fino ad allora vale la scelta 3352 (il massimo dell'ultimo scontro), e il tempo passa solo per gli esemplari che il Master fa scorrere (il gruppo, `portatori`).

## Da fare nel programma

- Ogni viaggio nel tempo è un ramo, con la frontiera che va solo avanti, la portata come dato della passiva e la fusione al ritorno (D567): deciso, non ancora costruito. Il pezzo nuovo più grande è lo stato del ramo che dura più sessioni.
- La crescita datata dei PNG (D564) comprende la razza, dalla storia che c'è già (D554, D572); riguarda ciò che il PNG ha, non le definizioni, che valgono sempre (D571). Da costruire.
- Il paradosso di un fatto visto e poi impedito lo paga chi lo impedisce (D576); se chi lo impedisce non sapeva, lo paga chi ha viaggiato (D577). Averlo visto vuol dire averne visione, a qualunque grado; un racconto non basta (D578). È visto solo il fatto osservato, e impedirlo per via indiretta costa uguale (D579): deciso, non ancora costruito.
- Il viaggio nel futuro: fin dove si arriva (D580), come si conferma un fatto futuro (D581), il socket di un viaggio (D582, D582-T), che cosa porta chi torna (D583), quanto pesa un paradosso (D584), quando una correzione si annuncia (D585): decisi, non ancora costruiti.
- Nodi e legami della storia (D575, D575-T) e le relazioni fra personaggi, con un tipo, un inizio e una fine (D574): decisi, non ancora costruiti.
- Tempus e lo scrivere nel passato, deciso e non ancora costruito: il merge a tre vie (D562, D562-T), il tempo proprio di chi viaggia, il paradosso nel backlash e la fatica temporale (D563), il registro della crescita dei PNG e le date di regni e luoghi (D564, D564-T), la condizione «vede chi attacca» per le reazioni (D565), le conseguenze differite, le somme senza conflitto e gli annunci al presente di ciascuno (D566). Finché non c'è, vale «nessuno cambia il passato» qui sopra.
- Il mondo a un'ora (D561-T, scelta 5845): le letture del giocatore (gesto, visione, vista dello scontro) dalla copia; «Annulla» che toglie le copie del round; la vista del Master «il mondo a un'ora».
- Quando i dati della specie saranno progettati (D205): il tempo che passa per ogni esemplare vivo, anche fuori dal gruppo, con massimi e rigenerazione della specie.

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Criterio, nessun test diretto

- Chi è fermo nel tempo scrive il diario e il forum e imposta le routine (D471): nessun controllo glielo vieta.
- Il gruppo non ha altre proprietà (D125). Da rivedere con l'autore: dal D332 il gruppo è un'organizzazione di tipo party, e il capogruppo è un rango (D251, D332, vedi associazioni).
