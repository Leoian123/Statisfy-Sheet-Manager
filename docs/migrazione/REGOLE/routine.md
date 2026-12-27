# Routine

Le regole delle routine così come valgono oggi (revisione 0179, passi da R-1 a R-6 dello [studio delle routine](../STUDIO_ROUTINE.md)). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 5100–5105, 5823–5829, 6013–6020, 6023–6025, 6030–6032, 6039–6041, 6042–6048, 6053–6060, 6066–6072 e 6097–6102 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_routine_modello.py`, `backend/tests/test_d541_recupero.py`, `backend/tests/test_routine_esiti.py`, `backend/tests/test_d699_manuale.py`, `backend/tests/test_d702_studio.py`, `backend/tests/test_d703_trappole.py`, `backend/tests/test_d706_prede.py` e `backend/tests/test_d710_branchi.py`; i moduli dello schermo in `frontend/tests/routine.test.ts` e `frontend/tests/terreni.test.ts`.

Fuori da questo file: il calendario e gli inneschi → [tempo e durate](tempo_e_durate.md); le richieste di decisione → [richieste](richieste.md).

## Il modello

- Una **routine** è un'abitudine di un PG: un ciclo di passi in un contesto (che cosa fa in quel tempo), con le condizioni di stop (D381). — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`
- Un **passo** è un gesto: l'abilità che usa, la preda (una specie in un terreno di caccia), la fonte (un oggetto, un manuale), quanto dura. Senza una preda serve quanto dura; con una preda, senza durata se ne affronta una sola (D381, D707). — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`
- Una **condizione di stop** ferma la routine quando una risorsa scende sotto una percentuale del massimo, una per risorsa (D381). — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`

## L'approvazione

- Il modello scritto dal giocatore va al Master con una richiesta: accettato (anche ritoccato) è approvato, poi le ripetizioni non chiedono più (D381). — test: `test_routine_modello.py::test_il_giocatore_propone_e_il_master_approva_una_volta`
- Il Master scrive modelli già approvati. — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`
- **Torna in approvazione solo ciò che rende**: contesto, passi, stop, pet e compagni. Il nome, l'orario, la ricorrenza e la durata del blocco sono liberi. Una modifica nuova ritira la richiesta di prima (D390, D711). — test: `test_routine_modello.py::test_cambiare_cio_che_rende_rimette_in_approvazione`
- Rifiutata, la routine resta ferma finché non la si cambia. — test: `test_routine_modello.py::test_cambiare_cio_che_rende_rimette_in_approvazione`
- Il giocatore vede e cambia solo le routine dei suoi PG. — test: `test_routine_modello.py::test_il_giocatore_propone_e_il_master_approva_una_volta`

## Quando si fa

- Una routine si fa in un **blocco** sull'orologio della campagna: una volta (una macro) o ricorrente, con la durata del blocco (D381). È un innesco del PG, che non avvisa il Master (D358). — test: `test_routine_modello.py::test_quando_si_fa_e_un_innesco_che_il_calendario_mostra`
- I blocchi sono nel calendario del PG; un altro PG non li sa, finché non li scopre (D381, D717). — test: `test_routine_modello.py::test_quando_si_fa_e_un_innesco_che_il_calendario_mostra`
- **Due blocchi dello stesso PG che si sovrappongono**: il giocatore è avvisato della routine già presente e sceglie quale prevale. Una una tantum che prevale vale solo in quel blocco; una ricorrente che prevale vale su ogni istanza che si sovrappone, e l'avviso lo dice. Il blocco che perde è «superato» nell'agenda e nel calendario (D390). — test: `test_routine_modello.py::test_i_blocchi_sovrapposti_si_risolvono_scegliendo_chi_prevale`
- I prossimi blocchi si leggono dal presente del PG, non dall'orologio del mondo (D472). — test: `test_routine_modello.py::test_l_agenda_parte_dal_presente_del_pg`

## Che cosa succede in un blocco (R-2)

- Un blocco si vive **solo nel tempo non giocato**: nel salto a forfait di chi è indietro (D541). Il tempo giocato al tavolo prevale e non fa vivere le routine. — test: `test_d541_recupero.py::test_d541_il_tempo_giocato_non_vive_le_routine`
- Nel blocco i passi si ripetono in ciclo: a ogni passo il PG usa l'abilità e vive la durata del passo nel contesto della routine; ogni uso è all'ora del suo presente (D381, D540). — test: `test_d541_recupero.py::test_d541_nel_salto_si_vivono_le_routine_e_il_master_scrive_il_progresso`
- Una condizione di stop ferma la routine: il resto del blocco è riposo (D381). — test: `test_d541_recupero.py::test_d541_lo_stop_ferma_la_routine`
- Gli usi diventano una richiesta di progresso per il Master: elenca le volte di ogni abilità, il Master scrive quanto progresso danno e accetta tutto insieme (D541, D89). — test: `test_d541_recupero.py::test_d541_nel_salto_si_vivono_le_routine_e_il_master_scrive_il_progresso`
- **Un'abilità senza meccanica si conta**: l'uso si registra senza costi né effetti, e il progresso si propone come per le altre. Una passiva non si usa (D693). — test: `test_d541_recupero.py::test_d693_un_abilita_senza_meccanica_si_conta`

## L'esito (R-3)

- **Ogni blocco vissuto lascia un esito nel calendario**: i giri, le abilità usate e quante volte, le risorse spese, lo stop che l'ha fermato. Vale anche se il salto lo fa il Master (D695). — test: `test_routine_esiti.py::test_l_esito_resta_nel_calendario_anche_se_il_salto_lo_fa_il_master`, `::test_lo_stop_e_un_dato_dell_esito`
- **L'esito è storia**: rinominare, spostare o togliere la routine non lo tocca (D695). — test: `test_routine_esiti.py::test_l_esito_resta_nel_calendario_anche_se_il_salto_lo_fa_il_master`
- **Un altro PG vede ciò che sa della routine**: di partenza niente; se la conosce, che l'ha fatta e quando; solo con il grado più alto anche com'è andata. Gli avvisi e il progresso li vedono solo il suo giocatore e il Master (D695). — test: `test_routine_esiti.py::test_un_altro_pg_vede_solo_cio_che_sa_della_routine`
- Chi è indietro nel tempo non legge un blocco che per lui non è ancora successo (D472, D695). — test: `test_routine_esiti.py::test_chi_e_indietro_non_legge_un_blocco_che_per_lui_non_e_successo`

## Scoprire le routine degli altri

- **Chi percepisce le routine le nota solo di chi incontra**, in uno scontro o in una scena: com'erano allora, e ne resta un ricordo. Il calendario dell'altro resta chiuso (D717, D587). — test: `test_d717_scoprire_le_routine.py::test_chi_percepisce_nota_le_routine_solo_di_chi_incontra`
- Con la Lettura sotto la Furtività vede un grado in meno: sotto «esatto» sa solo che l'altro ha delle abitudini (D372, D717). — test: `test_d717_scoprire_le_routine.py::test_sotto_la_furtivita_sa_solo_che_ne_ha`
- **Uno status che mostra le routine le fa leggere nel calendario a chi l'ha messo**, finché dura; poi resta il ricordo (D717). — test: `test_d717_scoprire_le_routine.py::test_pedinare_mostra_le_routine_a_chi_pedina_finche_dura`, `::test_chi_pedina_senza_farcela_sa_solo_che_ha_un_abitudine`
- Con il grado «intero» sa anche com'è andata; chi è indietro nel tempo no, finché per lui non è successo (D695, D472, D717). — test: `test_d717_scoprire_le_routine.py::test_chi_segue_per_intero_ricorda_com_e_andata`, `::test_chi_e_indietro_non_ricorda_un_esito_che_per_lui_non_c_e_ancora`
- Il Master può rivelare tutte le routine di un PG insieme, o una sola (D695, D717). — test: `test_d717_scoprire_le_routine.py::test_il_master_rivela_le_routine_di_un_pg_tutte_insieme`
- Analisi non le mostra, e nemmeno avere avuto rivelato quel PG (D717). — test: `test_d717_scoprire_le_routine.py::test_analisi_e_il_pg_rivelato_non_dicono_le_routine`

## I terreni di caccia

- **Un terreno di caccia è il punto da cui nascono i mostri di una zona.** Non è un luogo: può stare nella stessa casella di una miniera o di un villaggio, e chi lo apre legge quali (D707). — test: `test_d706_prede.py::test_un_terreno_sta_nella_casella_di_un_luogo_e_non_e_un_luogo`
- **Dice quali specie ci nascono, fra che livelli e ogni quanto se ne trova una**; lo scrive il Master. La routine sceglie il terreno e la specie, il livello di ogni esemplare è a caso fra i due (D707). — test: `test_d706_prede.py::test_chi_vince_prende_exp_e_bottino_e_il_tempo_passa`
- **Un giocatore manda a caccia il suo personaggio solo dove il personaggio sa che si caccia**: lo rivela il Master, o glielo racconta qualcuno (D354, D707). — test: `test_d706_prede.py::test_il_giocatore_caccia_solo_dove_conosce`
- **Una specie può presentarsi con un branco**: il terreno dice con quali altre specie che nascono lì, e quante. Ognuno ha il suo livello, le sue mosse e la sua fuga (D710). — test: `test_d710_branchi.py::test_una_preda_si_presenta_con_il_suo_branco`, `::test_il_branco_si_vince_tutto_e_ognuno_ha_la_sua_riga`, `::test_ognuno_del_branco_scappa_per_conto_suo`
- Un terreno in cui una routine caccia non si elimina. — test: `test_d706_prede.py::test_il_giocatore_caccia_solo_dove_conosce`

## Raccogliere

- Un passo può **raccogliere** con una ricetta in un luogo, invece di studiare o cacciare. Si raccoglie finché il personaggio regge la giornata; il resto del passo è tempo che passa (D716). — test: `test_d716_raccolta.py::test_la_routine_raccoglie_finche_regge`
- Se non ha più la ricetta, o lì non si trova più, **la routine si ferma e dice perché** (D716). — test: `test_d716_raccolta.py::test_la_routine_raccoglie_finche_regge`

## Le prede (R-4)

- **Una preda alla volta, con il suo branco se ne ha uno**: esemplari veri della loro specie, con i dadi del server: il personaggio la cerca per il tempo che dice il terreno, poi si combatte a turni come al tavolo (D381, D706). — test: `test_d706_prede.py::test_chi_vince_prende_exp_e_bottino_e_il_tempo_passa`
- **Con una durata, il passo ne caccia quante ce ne stanno.** Uno scontro cominciato si finisce (D706). — test: `test_d706_prede.py::test_con_una_durata_ne_caccia_quante_ce_ne_stanno`
- **Il personaggio usa l'abilità del passo**; se non è pronta o non può pagarla, l'attacco base (D706). — test: `test_d706_prede.py::test_il_pg_usa_l_abilita_del_passo_o_l_attacco_base`
- **La preda usa la mossa con la priorità più alta** fra quelle pronte che può pagare; a parità, quella che ferirebbe di più; se non ne ha, l'attacco base (D706). — test: `test_d706_prede.py::test_la_preda_sceglie_per_priorita_poi_per_danno_poi_attacca`
- **Una specie può fuggire sotto una percentuale della sua vita**: niente EXP né bottino. Se non è scritto, combatte fino alla fine (D506, D706). — test: `test_d706_prede.py::test_la_preda_scappa_sotto_la_sua_soglia`
- **Chi vince prende subito EXP e bottino.** L'EXP dipende dalla differenza di livello, non da quante prede ha già vinto: una preda troppo debole non ne dà (D408, D706). — test: `test_d706_prede.py::test_chi_vince_prende_exp_e_bottino_e_il_tempo_passa`, `::test_una_preda_troppo_debole_non_da_piu_niente`
- **Chi perde resta a terra**, come per ogni caduta (D703). — test: `test_d706_prede.py::test_chi_cade_resta_a_terra_e_il_salto_si_ferma`
- **Se «Fermati se…» scatta mentre si combatte, lo scontro continua al tavolo com'era**: vita, status e ricariche di tutti e due. Il tempo del personaggio si ferma lì, e non salta altro finché lo scontro non è chiuso (D706, D707). — test: `test_d706_prede.py::test_lo_stop_a_meta_apre_lo_scontro_al_tavolo_com_era`
- **Se al tavolo si gioca già un altro scontro, questo aspetta**: il Master lo apre dalla pagina Scontro (D707). — test: `test_d706_prede.py::test_se_al_tavolo_si_gioca_gia_lo_scontro_aspetta`
- **A forza di vincere può comparire una preda migliore**: stessa specie, stesso livello, una rarità in più. Ogni vittoria in quel terreno la rende più probabile, e quando compare si riparte da zero; lo scontro si gioca al tavolo (D706, D707). — test: `test_d706_prede.py::test_la_preda_migliore_si_avvicina_con_le_vittorie_e_si_gioca_al_tavolo`, `::test_un_esemplare_di_rarita_piu_alta_ha_statistiche_piu_alte`

## A caccia con i pet

- **Il giocatore sceglie per ogni caccia quali pet porta, quanti vuole e in che ordine.** Il personaggio li chiama come al tavolo; se uno va giù entra il successivo (D375, D711). — test: `test_d710_branchi.py::test_quando_un_pet_va_giu_entra_il_successivo`, `::test_il_giocatore_porta_solo_i_suoi_pet_e_solo_a_caccia`
- **Il pet usa la mossa che il padrone gli ha detto di preferire**, scritta sulla sua scheda; se non è scritta vale quella della specie (D711). — test: `test_d710_branchi.py::test_il_padrone_decide_che_cosa_preferisce_usare_il_pet`
- **La routine può fermarsi quando vanno giù uno o più pet, o quando la vita di uno scende sotto una percentuale**: lo scontro continua al tavolo (D706, D711). — test: `test_d710_branchi.py::test_la_routine_si_ferma_quando_va_giu_un_pet_e_si_continua_al_tavolo`, `::test_la_routine_si_ferma_sotto_una_vita_dei_pet`
- Il tempo della caccia passa anche per i pet (D711). — test: `test_d710_branchi.py::test_il_pet_vive_il_tempo_accanto_al_padrone`

## A caccia con i compagni

- **Un compagno è un membro del party**: un PNG, oppure un altro PG se il suo giocatore accetta. Se la routine cambia, glielo si chiede di nuovo (D711). — test: `test_d710_branchi.py::test_un_png_del_gruppo_viene_senza_chiedere_e_non_prende_exp`, `::test_chi_non_ha_accettato_non_c_e`, `::test_se_la_routine_cambia_si_richiede_ai_compagni`
- **Due PG cacciano insieme solo se sono alla stessa ora**, e il tempo passa per tutti e due; altrimenti chi ha la routine caccia da solo, e l'esito dice perché (D711). — test: `test_d710_branchi.py::test_un_compagno_a_un_altro_punto_del_tempo_non_viene`, `::test_il_compagno_vive_il_suo_tempo_fino_al_blocco_e_torna_a_quello_dopo`
- **Ognuno combatte con la mossa che ha scelto**, e i suoi usi contano per il suo progresso (D711). — test: `test_d710_branchi.py::test_ognuno_combatte_con_la_sua_mossa_e_ha_il_suo_progresso`
- **L'EXP è intera o divisa come dice il party**, fra i PG che hanno partecipato; pet e PNG non ne prendono. Il bottino va a chi ha la routine (D347, D711). — test: `test_d710_branchi.py::test_due_pg_cacciano_insieme_e_l_exp_segue_il_party`, `::test_divisa_fra_due_e_la_meta`
- **Se cade il personaggio, chi è con lui finisce lo scontro**, e lui resta a terra. Un compagno a terra ferma la routine (D703, D711). — test: `test_d710_branchi.py::test_se_cade_il_pg_gli_altri_finiscono_e_lui_resta_a_terra`, `::test_un_compagno_a_terra_ferma_la_routine`
- **Chi colpiscono**: una preda va su chi perderebbe la parte più grande della vita che gli resta; gli altri sul nemico con meno vita. Una cura va a chi sta peggio (D711). — test: `test_d710_branchi.py::test_una_preda_va_su_chi_perde_di_piu_e_i_pg_su_chi_ha_meno_vita`, `::test_chi_cura_non_spreca_la_cura_e_la_da_a_chi_sta_peggio`

## Il manuale che finisce (R-5)

- **Un oggetto dice quali abilità insegna e fino a che grado**; chi ha già l'abilità a quel grado l'ha finito, e la routine che lo studia si ferma. L'esito e la pagina della routine dicono perché (D699). — test: `test_d699_manuale.py::test_chi_arriva_al_grado_ha_finito_il_manuale_e_la_routine_si_ferma`
- **I punti li decide il Master**, che nella richiesta legge con che cosa il PG ha studiato e fino a che grado porta; il limite non li taglia (D66, D699). — test: `test_d699_manuale.py::test_chi_arriva_al_grado_ha_finito_il_manuale_e_la_routine_si_ferma`
- Un oggetto che non dice niente di quell'abilità non finisce (D699). — test: `test_d699_manuale.py::test_un_oggetto_che_non_dice_niente_non_finisce`
- Si insegna solo un'abilità che sale di grado, fino al suo X (D699). — test: `test_d699_manuale.py::test_che_cosa_si_puo_insegnare`

## Quanto si capisce di un libro (R-5)

- **Un oggetto può dire quanto è difficile**, per ogni abilità che insegna. Chi lo studia ne capisce una parte, secondo la sua Comprensione: Intelligenza, grado che ha già, e ciò che abilità, talenti e status le aggiungono (D702; formula A35 di [ALGORITMI](../ALGORITMI.md)). — test: `test_d702_studio.py::test_la_comprensione_viene_da_intelligenza_grado_e_passive`
- **Alla fine del salto il programma propone i punti** di ciò che si è studiato, e il Master li accetta o li cambia (D66, D702). — test: `test_d702_studio.py::test_un_libro_ermetico_insegna_meno_e_i_punti_sono_una_proposta`
- **Più ci si avvicina al limite del libro, meno si impara**; un libro più avanzato riapre la crescita (D381, D702). — test: `test_d702_studio.py::test_vicino_al_limite_del_libro_c_e_poco_di_nuovo`
- Un oggetto che non dice quanto è difficile non propone punti (D702). — test: `test_d702_studio.py::test_senza_difficolta_non_si_propone_niente`

## Le trappole nei libri

- **Una trappola è uno status che l'oggetto concede mentre lo si studia**, di solito solo a chi ha un grado troppo basso in un'abilità o in una sfera (vedi [fonti e concessioni](fonti_e_concessioni.md)), con un danno a turno in percentuale della vita (vedi [status](status.md)). È scritta sull'oggetto del catalogo, quindi vale per ogni copia (D703). — test: `test_d703_trappole.py::test_la_trappola_uccide_chi_non_ha_il_grado_e_il_salto_si_ferma_li`, `::test_chi_ha_il_grado_legge_senza_danni`
- **«Fermati se…» si guarda a ogni turno** in cui uno status toglie o dà vita, e salva chi l'ha impostato: chiude il libro e riposa (D703). — test: `test_d703_trappole.py::test_lo_stop_si_guarda_a_ogni_turno_e_salva_chi_l_ha_impostato`
- **Una trappola può trattenere chi legge**, se chi la scrive lo dice: allora «Fermati se…» non vale (D703). — test: `test_d703_trappole.py::test_una_trappola_che_trattiene_non_lascia_chiudere_il_libro`
- **Ciò che un oggetto fa a chi lo studia non è scritto sulla scheda** di chi lo possiede: si scopre studiandolo (D354, D703). — test: `test_d703_trappole.py::test_la_trappola_si_legge_nel_catalogo_ma_non_sulla_scheda`

- **Una trappola può stare su una copia sola**: è uno status messo su quella copia (vedi [oggetti](oggetti.md)), e colpisce solo chi studia quella (D714). — test: `test_d714_status_su_una_copia.py::test_la_trappola_su_una_copia_colpisce_solo_chi_studia_quella`
- **Il passo dice quale copia si studia**, fra quelle che il personaggio ha. Se non ce l'ha più la routine si ferma e dice perché. Un libro non suo si studia lo stesso, senza le trappole messe da qualcuno (D714). — test: `test_d714_status_su_una_copia.py::test_la_routine_si_ferma_se_la_copia_non_c_e_piu`, `::test_scegliere_un_altra_copia_rimette_la_routine_in_approvazione`

## Studiare al tavolo

- **Un oggetto si apre e resta aperto** finché non lo si chiude: uno alla volta, fra le proprie cose, scegliendo se si vuole che cosa ci si studia. Un oggetto non suo glielo apre il Master (D719). — test: `test_d719_studiare_al_tavolo.py::test_il_giocatore_apre_il_suo_libro_e_chiudendolo_propone_i_punti`, `::test_solo_il_master_apre_cio_che_non_e_suo`
- **Finché è aperto vale ciò che fa a chi lo studia**, comprese le trappole messe su quella copia, anche mentre la si sta leggendo (D714, D719). — test: `test_d719_studiare_al_tavolo.py::test_la_trappola_su_una_copia_vale_per_chi_apre_quella_e_finisce_se_la_perde`, `::test_messo_mentre_legge_vale_da_subito`
- **Al primo danno il tempo si ferma per tutti**, una volta sola per ogni trappola (D719). — test: `test_d719_studiare_al_tavolo.py::test_al_primo_danno_il_tempo_si_ferma_per_tutti_una_volta_sola`, `::test_anche_il_riposo_del_gruppo_si_ferma`
- **Se la trappola trattiene, lo chiude solo il Master** (D703, D719). Dare via il libro libera chi legge, a meno che l'oggetto non leghi chi lo ha (D722). — test: `test_d719_studiare_al_tavolo.py::test_se_trattiene_lo_chiude_solo_il_master`
- **Chiudendolo, il programma propone i punti al Master** dal tempo letto; chi arriva a zero punti vita cade, e il libro si chiude lì (D702, D719). — test: `test_d719_studiare_al_tavolo.py::test_chi_cade_ha_finito_di_leggere`
- **In uno scontro aprire costa l'azione e chiudere è gratis**; la trappola agisce nei turni (D719). — test: `test_d719_studiare_al_tavolo.py::test_in_uno_scontro_aprire_costa_l_azione_e_la_trappola_agisce_nei_turni`, `::test_in_uno_scontro_senza_azione_non_si_apre_e_chi_cade_smette`
- **Con un oggetto aperto non si salta avanti nel tempo e non si lavora**: prima lo si chiude (D719). — test: `test_d719_studiare_al_tavolo.py::test_con_un_libro_aperto_non_si_salta_nel_tempo`, `::test_con_un_libro_aperto_non_si_lavora`

## Chi cade durante una routine

- **Chi arriva a zero punti vita resta a terra a quell'ora**, qualunque cosa l'abbia fatto cadere: il salto si ferma lì, e i giorni dopo non si vivono (D703). — test: `test_d703_trappole.py::test_la_trappola_uccide_chi_non_ha_il_grado_e_il_salto_si_ferma_li`, `::test_cade_anche_per_un_veleno_e_uno_status_nascosto_lo_legge_solo_il_master`
- **Il Master riceve subito un avviso e decide**: la morte la segna sulla scheda, oppure gli rimette dei punti vita (D531, D703). — test: `test_d703_trappole.py::test_la_trappola_uccide_chi_non_ha_il_grado_e_il_salto_si_ferma_li`
- **L'esito nel calendario dice che è caduto e perché**; gli altri lo sanno per quanto sanno della routine (D695, D703). Uno status nascosto lo nomina solo l'avviso al Master (D53). — test: `test_d703_trappole.py::test_cade_anche_per_un_veleno_e_uno_status_nascosto_lo_legge_solo_il_master`

## Non deciso

- **Con che mezzo viaggia chi va a caccia**, e quanto dista un terreno senza luoghi nella sua casella (D709): si decide con la mappa.

## Da fare nel programma

- **Il viaggio di andata e di ritorno verso il terreno** (D709): oggi non costa niente, perché il programma non sa dove si trova un personaggio. Il calcolo dalle distanze fra i luoghi c'è già e aspetta la mappa. — test: `test_d706_prede.py::test_il_viaggio_verso_il_terreno_viene_dalle_distanze_dei_luoghi`
- **L'ecosistema dei terreni di caccia** (D710): i terreni che si influenzano fra loro e cambiano il territorio. Arriva con la mappa; fino ad allora chi compone un branco lo scrive il Master.
