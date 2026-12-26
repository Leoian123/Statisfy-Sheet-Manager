# Routine

Le regole delle routine così come valgono oggi (revisione 0137, passi R-1, R-2 e R-6 dello [studio delle routine](../STUDIO_ROUTINE.md)). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 5100–5105, 5823–5829 e 6013–6018 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_routine_modello.py` e `backend/tests/test_d541_recupero.py`; il modulo dello schermo in `frontend/tests/routine.test.ts`.

Fuori da questo file: il calendario e gli inneschi → [tempo e durate](tempo_e_durate.md); le richieste di decisione → [richieste](richieste.md). Da fare: i blocchi con una preda (R-4), l'esito (R-3), il rendimento che cala sulla fonte e la fonte con un tetto (R-5).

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

## Da fare nel programma

- **Un'abilità senza meccanica non si conta**: un passo che usa, per esempio, «Conoscenza di Vis» fa passare il tempo, ma l'uso non si registra e il progresso non si propone. D381 vuole gli usi contati, e studiare un manuale è l'esempio da cui nascono le routine.
