# Routine

Le regole delle routine così come valgono oggi (revisione 0170, passi R-1, R-2, R-3, R-5 e R-6 dello [studio delle routine](../STUDIO_ROUTINE.md)). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 5100–5105, 5823–5829, 6013–6020, 6023–6025, 6030–6032, 6039–6041 e 6042–6048 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_routine_modello.py`, `backend/tests/test_d541_recupero.py`, `backend/tests/test_routine_esiti.py`, `backend/tests/test_d699_manuale.py`, `backend/tests/test_d702_studio.py` e `backend/tests/test_d703_trappole.py`; il modulo dello schermo in `frontend/tests/routine.test.ts`.

Fuori da questo file: il calendario e gli inneschi → [tempo e durate](tempo_e_durate.md); le richieste di decisione → [richieste](richieste.md). Da fare: i blocchi con una preda (R-4).

## Il modello

- Una **routine** è un'abitudine di un PG: un ciclo di passi in un contesto (che cosa fa in quel tempo), con le condizioni di stop (D381). — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`
- Un **passo** è un gesto: l'abilità che usa, la preda (una specie e il suo livello), la fonte (un oggetto, un manuale), quanto dura. Senza una preda serve quanto dura; una preda ha sempre il suo livello, che finché non c'è la mappa scrive la routine (D390). — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`
- Una **condizione di stop** ferma la routine quando una risorsa scende sotto una percentuale del massimo, una per risorsa (D381). — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`

## L'approvazione

- Il modello scritto dal giocatore va al Master con una richiesta: accettato (anche ritoccato) è approvato, poi le ripetizioni non chiedono più (D381). — test: `test_routine_modello.py::test_il_giocatore_propone_e_il_master_approva_una_volta`
- Il Master scrive modelli già approvati. — test: `test_routine_modello.py::test_il_master_scrive_modelli_approvati_e_i_passi_sono_per_id`
- **Torna in approvazione solo ciò che rende**: contesto, passi e stop. Il nome, l'orario, la ricorrenza e la durata del blocco sono liberi. Una modifica nuova ritira la richiesta di prima (D390). — test: `test_routine_modello.py::test_cambiare_cio_che_rende_rimette_in_approvazione`
- Rifiutata, la routine resta ferma finché non la si cambia. — test: `test_routine_modello.py::test_cambiare_cio_che_rende_rimette_in_approvazione`
- Il giocatore vede e cambia solo le routine dei suoi PG. — test: `test_routine_modello.py::test_il_giocatore_propone_e_il_master_approva_una_volta`

## Quando si fa

- Una routine si fa in un **blocco** sull'orologio della campagna: una volta (una macro) o ricorrente, con la durata del blocco (D381). È un innesco del PG, che non avvisa il Master (D358). — test: `test_routine_modello.py::test_quando_si_fa_e_un_innesco_che_il_calendario_mostra`
- I blocchi sono nel calendario del PG; un altro PG non li sa, finché la visione non glieli dà (D381). — test: `test_routine_modello.py::test_quando_si_fa_e_un_innesco_che_il_calendario_mostra`
- **Due blocchi dello stesso PG che si sovrappongono**: il giocatore è avvisato della routine già presente e sceglie quale prevale. Una una tantum che prevale vale solo in quel blocco; una ricorrente che prevale vale su ogni istanza che si sovrappone, e l'avviso lo dice. Il blocco che perde è «superato» nell'agenda e nel calendario (D390). — test: `test_routine_modello.py::test_i_blocchi_sovrapposti_si_risolvono_scegliendo_chi_prevale`
- I prossimi blocchi si leggono dal presente del PG, non dall'orologio del mondo (D472). — test: `test_routine_modello.py::test_l_agenda_parte_dal_presente_del_pg`

## Che cosa succede in un blocco (R-2)

- Un blocco si vive **solo nel tempo non giocato**: nel salto a forfait di chi è indietro (D541). Il tempo giocato al tavolo prevale e non fa vivere le routine. — test: `test_d541_recupero.py::test_d541_il_tempo_giocato_non_vive_le_routine`
- Nel blocco i passi si ripetono in ciclo: a ogni passo il PG usa l'abilità e vive la durata del passo nel contesto della routine; ogni uso è all'ora del suo presente (D381, D540). — test: `test_d541_recupero.py::test_d541_nel_salto_si_vivono_le_routine_e_il_master_scrive_il_progresso`
- Un passo con una preda salta, con un avviso, finché non c'è il combattimento delle routine (R-4) (D541). — test: `test_d541_recupero.py::test_d541_la_preda_aspetta_r4_e_lo_stop_ferma_la_routine`
- Una condizione di stop ferma la routine: il resto del blocco è riposo (D381). — test: `test_d541_recupero.py::test_d541_la_preda_aspetta_r4_e_lo_stop_ferma_la_routine`
- Gli usi diventano una richiesta di progresso per il Master: elenca le volte di ogni abilità, il Master scrive quanto progresso danno e accetta tutto insieme (D541, D89). — test: `test_d541_recupero.py::test_d541_nel_salto_si_vivono_le_routine_e_il_master_scrive_il_progresso`
- **Un'abilità senza meccanica si conta**: l'uso si registra senza costi né effetti, e il progresso si propone come per le altre. Una passiva non si usa (D693). — test: `test_d541_recupero.py::test_d693_un_abilita_senza_meccanica_si_conta`

## L'esito (R-3)

- **Ogni blocco vissuto lascia un esito nel calendario**: i giri, le abilità usate e quante volte, le risorse spese, lo stop che l'ha fermato. Vale anche se il salto lo fa il Master (D695). — test: `test_routine_esiti.py::test_l_esito_resta_nel_calendario_anche_se_il_salto_lo_fa_il_master`, `::test_lo_stop_e_un_dato_dell_esito`
- **L'esito è storia**: rinominare, spostare o togliere la routine non lo tocca (D695). — test: `test_routine_esiti.py::test_l_esito_resta_nel_calendario_anche_se_il_salto_lo_fa_il_master`
- **Un altro PG vede ciò che sa della routine**: di partenza niente; se la conosce, che l'ha fatta e quando; solo con il grado più alto anche com'è andata. Gli avvisi e il progresso li vedono solo il suo giocatore e il Master (D695). — test: `test_routine_esiti.py::test_un_altro_pg_vede_solo_cio_che_sa_della_routine`
- Chi è indietro nel tempo non legge un blocco che per lui non è ancora successo (D472, D695). — test: `test_routine_esiti.py::test_chi_e_indietro_non_legge_un_blocco_che_per_lui_non_e_successo`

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

## Chi cade durante una routine

- **Chi arriva a zero punti vita resta a terra a quell'ora**, qualunque cosa l'abbia fatto cadere: il salto si ferma lì, e i giorni dopo non si vivono (D703). — test: `test_d703_trappole.py::test_la_trappola_uccide_chi_non_ha_il_grado_e_il_salto_si_ferma_li`, `::test_cade_anche_per_un_veleno_e_uno_status_nascosto_lo_legge_solo_il_master`
- **Il Master riceve subito un avviso e decide**: la morte la segna sulla scheda, oppure gli rimette dei punti vita (D531, D703). — test: `test_d703_trappole.py::test_la_trappola_uccide_chi_non_ha_il_grado_e_il_salto_si_ferma_li`
- **L'esito nel calendario dice che è caduto e perché**; gli altri lo sanno per quanto sanno della routine (D695, D703). Uno status nascosto lo nomina solo l'avviso al Master (D53). — test: `test_d703_trappole.py::test_cade_anche_per_un_veleno_e_uno_status_nascosto_lo_legge_solo_il_master`

## Non deciso

- **Come è fatto un terreno di caccia**, che dice quanto passa fra una preda e l'altra (D706, R-4).
- **Come si riprende uno scontro lasciato a metà** da «Fermati se…» (D706, R-4).
- **Che cosa succede quando compare una preda migliore**, e ogni quanto (D706, R-4).

## Da fare nel programma

- **I combattimenti con le prede** (D706, R-4): le mosse con la priorità, l'attacco base di riserva, la specie che fugge. Oggi il passo salta con un avviso.
- **Le trappole messe da qualcuno su una copia sola** (D703): aspettano gli status sugli oggetti (D661).
- **Studiare al tavolo**: ciò che un oggetto fa a chi lo studia vale solo dentro una routine. In una scena giocata lo applica il Master.
- Scoprire una routine con un'abilità che percepisce (D381): oggi la rivela solo il Master.
