# I ricordi e il passato

Che cosa un PG o un PNG ha visto, e come si rilegge il passato, così come vale oggi (revisione 0145). Fra parentesi la
decisione da cui viene. Le scelte di D588-T sono da confermare dall'autore.

Fuori da questo file: che cosa si vede adesso → [STUDIO_VISIONE.md](../STUDIO_VISIONE.md); gli incontri → [legami](legami.md).

## I ricordi

- **Ciò che passa dalla visione in un fatto di gioco diventa un ricordo**: il valore visto, il grado, il nome, l'ora e da dove viene (D587). Nasce a qualunque grado (D593). — test: `test_d587_ricordi.py::test_d587_lo_scontro_lascia_i_ricordi_alla_fine_al_grado_di_ognuno`
- **Non si aggiorna da solo, e resta la storia.** Rivedere la stessa cosa uguale sposta solo la data (D587, D588-T). — test: `test_d587_ricordi.py::test_d587_il_ricordo_non_si_aggiorna_e_rivisto_uguale_resta_una_riga`
- I ricordi di uno scontro nascono alla chiusura; chi esce prima ricorda com'era quando è uscito (D588-T). — test: `test_d587_ricordi.py::test_d587_chi_esce_si_ricorda_com_era_all_uscita`
- Fuori da uno scontro ricordano chi agisce, i bersagli e i PG al tavolo; una stima non conta (D593, D588-T). — test: `test_d587_ricordi.py::test_d593_nel_gesto_ricordano_chi_agisce_i_bersagli_e_chi_e_al_tavolo`
- Ciò che il Master rivela a un PG o a un PNG lascia un ricordo, che resta anche se poi lo nasconde di nuovo (D588-T). — test: `test_d587_ricordi.py::test_d588_un_segreto_rivelato_lascia_un_ricordo_solo_a_chi_lo_riceve`, `::test_d588_una_missione_fatta_conoscere_lascia_un_ricordo`
- Un ricordo resta anche se la cosa sparisce dal programma. Lo toglie solo il Master (D587, D588-T). — test: `test_d587_ricordi.py::test_d587_un_ricordo_resta_quando_la_cosa_sparisce_e_lo_toglie_il_master`
- Un giocatore legge i ricordi dei suoi PG; il Master tutti, anche quelli dei PNG (D587). — test: `test_d587_ricordi.py::test_d587_ognuno_legge_i_ricordi_dei_suoi`

## Il passato

- **Una capacità o una rivelazione vale da allora in poi**: le righe già scritte del registro restano com'erano (D588). — test: `test_visione_scontro.py::test_d588_il_master_rivela_e_le_righe_di_prima_restano_com_erano`
- **Anche il nome**: chi era «????» lo resta nelle righe di allora (D588). — test: `test_d587_ricordi.py::test_d588_il_nome_rivelato_dopo_non_cambia_le_righe_di_prima`
- La cronaca usa il nome di allora (D588). — test: `test_d587_ricordi.py::test_d588_la_cronaca_tiene_il_nome_di_allora`
- «Annulla» porta via anche ciò che si era visto nell'azione annullata (D588-T). — test: `test_d587_ricordi.py::test_d588_annulla_porta_via_anche_la_vista_e_i_ricordi_di_chi_era_uscito`
- Gli scontri chiusi prima della 0145 si leggono al grado di partenza (D588-T). — test: `test_d587_ricordi.py::test_d588_uno_scontro_di_prima_si_legge_al_grado_di_partenza`
- Il ricordo di una personalità resta con il suo nome anche dopo la rivelazione; la memoria di un PNG è una sola per tutte (D590) → [legami](legami.md).
- Il programma non dice mai che un ricordo è superato o falso: interpretare spetta al giocatore (D588).

## Da fare nel programma

- Raccontare un ricordo, anche falso, e dare un permesso o una notizia (D591, D592).
- L'archivio delle organizzazioni (D593).
- I luoghi a gradi e «esiste» (D595, D596).
