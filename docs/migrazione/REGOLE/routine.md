# Routine

Le regole delle routine così come valgono oggi (revisione 0094, passo R-1 dello [studio delle routine](../STUDIO_ROUTINE.md)). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 5100–5105 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_routine_modello.py`.

Fuori da questo file: il calendario e gli inneschi → [tempo e durate](tempo_e_durate.md); le richieste di decisione → [richieste](richieste.md). Da fare: risolvere i blocchi (R-2, R-4), l'esito (R-3), l'abitudine e la fonte con un tetto (R-5), l'interfaccia (R-6).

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
