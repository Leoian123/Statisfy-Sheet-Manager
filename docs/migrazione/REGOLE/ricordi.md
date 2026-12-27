# I ricordi e il passato

Che cosa un PG o un PNG ha visto, e come si rilegge il passato, così come vale oggi (revisione 0179). Fra parentesi la
decisione da cui viene. Le scelte di D588-T, D591-T e D595-T sono confermate dall'autore (21/12).

Fuori da questo file: che cosa si vede adesso → [STUDIO_VISIONE.md](../STUDIO_VISIONE.md); gli incontri → [legami](legami.md).

## I ricordi

- **Ciò che passa dalla visione in un fatto di gioco diventa un ricordo**: il valore visto, il grado, il nome, l'ora e da dove viene (D587). Nasce a qualunque grado (D593). — test: `test_d587_ricordi.py::test_d587_lo_scontro_lascia_i_ricordi_alla_fine_al_grado_di_ognuno`
- **Non si aggiorna da solo, e resta la storia.** Rivedere la stessa cosa uguale sposta solo la data (D587, D588-T). — test: `test_d587_ricordi.py::test_d587_il_ricordo_non_si_aggiorna_e_rivisto_uguale_resta_una_riga`
- I ricordi di uno scontro nascono alla chiusura; chi esce prima ricorda com'era quando è uscito (D588-T). — test: `test_d587_ricordi.py::test_d587_chi_esce_si_ricorda_com_era_all_uscita`
- Fuori da uno scontro ricordano chi agisce, i bersagli e i PG al tavolo; una stima non conta (D593, D588-T). — test: `test_d587_ricordi.py::test_d593_nel_gesto_ricordano_chi_agisce_i_bersagli_e_chi_e_al_tavolo`
- Ciò che il Master rivela a un PG o a un PNG lascia un ricordo, che resta anche se poi lo nasconde di nuovo (D588-T). — test: `test_d587_ricordi.py::test_d588_un_segreto_rivelato_lascia_un_ricordo_solo_a_chi_lo_riceve`, `::test_d588_una_missione_fatta_conoscere_lascia_un_ricordo`
- **Chi ha messo addosso a qualcuno uno status che lo mostra lo ricorda** ogni volta che quello vive del tempo, finché lo status dura (D717). — test: `test_d717_scoprire_le_routine.py::test_pedinare_mostra_le_routine_a_chi_pedina_finche_dura`
- Un ricordo resta anche se la cosa sparisce dal programma. Lo toglie solo il Master (D587, D588-T). — test: `test_d587_ricordi.py::test_d587_un_ricordo_resta_quando_la_cosa_sparisce_e_lo_toglie_il_master`
- Un giocatore legge i ricordi dei suoi PG; il Master tutti, anche quelli dei PNG (D587). — test: `test_d587_ricordi.py::test_d587_ognuno_legge_i_ricordi_dei_suoi`

## Raccontare

- **Chi gioca racconta un ricordo del suo PG a chi il PG conosce**: diventa un ricordo di chi ascolta, con la sua data, e non si aggiorna (D591). — test: `test_d591_passaparola.py::test_d591_un_racconto_e_un_ricordo_di_chi_ascolta`, `::test_d591_si_racconta_solo_un_ricordo_proprio_a_chi_si_conosce`
- **Si può mentire** su nome, contenuto e giorno. Chi ascolta vede chi gliel'ha detto, quando e il giorno dichiarato; nessun avviso (D591). — test: `test_d591_passaparola.py::test_d591_mentire_non_lascia_segni_a_chi_ascolta`
- Chi ascolta riceve il nome che gli è stato detto, non di chi si parlava davvero (D591-T). — test: `test_d591_passaparola.py::test_d591_il_racconto_non_svela_di_chi_si_parla`
- Averlo sentito dire non è averlo visto: un racconto non si fonde con i ricordi propri (D591-T). — test: `test_d591_passaparola.py::test_d591_un_racconto_non_si_confonde_con_cio_che_si_vede`
- **Il Master vede tutta la catena**: da quale ricordo viene un racconto, e quello da quale (D591). — test: `test_d591_passaparola.py::test_d591_il_master_vede_tutta_la_catena`
- Le missioni non si raccontano: si condividono (D267, D591). — test: `test_d591_passaparola.py::test_d591_un_racconto_a_vuoto_o_una_missione_non_passano`
- Raccontare a chi vive più avanti avvisa il Master (D473, D591-T). — test: `test_d591_passaparola.py::test_d591_raccontare_a_chi_vive_piu_avanti_avvisa_il_master`
- Chi riceve un racconto o una notizia lo trova fra le novità (D591-T). — test: `test_d591_passaparola.py::test_d591_chi_ascolta_lo_trova_fra_le_novita`

## Il permesso e la notizia del Master

- **«Può vederlo»**: un permesso con un giorno d'inizio e uno di fine. Chi è indietro nel tempo non vede ciò che sarà rivelato dopo (D592). — test: `test_d591_passaparola.py::test_d592_chi_e_indietro_non_vede_cio_che_sara_rivelato_dopo`
- Tolto il permesso, non si vede più; i ricordi restano (D588, D592). — test: `test_d591_passaparola.py::test_d592_togliere_un_permesso_lo_chiude_e_i_ricordi_restano`
- Un grado nuovo apre un permesso nuovo e chiude quello di prima (D591-T). — test: `test_d591_passaparola.py::test_d592_un_permesso_nuovo_tiene_la_storia_di_quello_di_prima`
- «Annulla» non toglie ciò che il Master ha rivelato nel frattempo (D591-T). — test: `test_d591_passaparola.py::test_d592_annulla_non_toglie_cio_che_il_master_ha_rivelato`
- **«Glielo dici»**: una notizia, vera o falsa, che lascia solo un ricordo (D592). — test: `test_d591_passaparola.py::test_d592_una_notizia_lascia_solo_un_ricordo`, `::test_d592_una_notizia_ha_il_grado_che_sceglie_il_master`

## L'archivio di un'organizzazione

- **I membri vi depositano un ricordo, anche falso**, e solo loro lo leggono (D593). — test: `test_d591_passaparola.py::test_d593_deposita_e_legge_solo_chi_ne_fa_parte`
- Si scorre l'indice; leggere una voce ne lascia un ricordo (D591-T). — test: `test_d591_passaparola.py::test_d593_si_scorre_l_indice_e_leggere_lascia_un_ricordo`
- **Chi esce tiene ciò che ha già letto** (D593). — test: `test_d591_passaparola.py::test_d593_chi_esce_tiene_cio_che_ha_letto`
- Chi è indietro nel tempo non trova ciò che vi sarà depositato dopo (D591-T). — test: `test_d591_passaparola.py::test_d593_chi_e_indietro_non_trova_cio_che_vi_sara_depositato_dopo`
- Una notizia del Master a un'organizzazione va nel suo archivio (D591-T). — test: `test_d591_passaparola.py::test_d593_una_notizia_a_un_organizzazione_va_nel_suo_archivio`

## I luoghi

- **Un luogo ha quattro parti, ognuna con il suo grado**: che esiste, dove si trova, chi lo governa, i suoi numeri (D595). — test: `test_d595_luoghi.py::test_d595_ogni_grado_dice_di_piu`, `::test_d595_sapere_chi_governa_un_luogo_senza_saperne_il_nome`
- Di partenza non si conosce nessun luogo: sono quattro regole del Master (D595-T). — test: `test_d595_luoghi.py::test_d595_di_partenza_un_luogo_non_si_conosce`
- Chi lo tiene o lo amministra ne vede tutto; i membri di un'organizzazione ne conoscono la sede, numeri esclusi (D595-T). — test: `test_d595_luoghi.py::test_d595_chi_lo_tiene_lo_vede_tutto_e_il_grado_di_partenza_e_una_regola`, `::test_d595_la_sede_di_una_organizzazione_la_conoscono_i_membri`
- **Se un luogo cambia padrone, chi non lo viene a sapere ricorda quello vecchio** (D595). — test: `test_d595_luoghi.py::test_d595_chi_ci_e_passato_ricorda_il_padrone_vecchio`
- Chi lo vede in quel momento viene a saperlo; chi smette di vederlo ricorda com'era (D595-T). — test: `test_d595_luoghi.py::test_d595_chi_lo_vede_viene_a_sapere_che_cambia`, `::test_d595_togliere_o_abbassare_un_permesso_lascia_cio_che_vedeva`
- «Ci è passato»: il Master dice chi l'ha visto e che cosa ne ha colto; resta un ricordo, non un permesso (D595-T). — test: `test_d595_luoghi.py::test_d595_un_luogo_rinominato_resta_con_il_nome_che_sapeva`
- Ciò che si è visto meglio una volta resta accanto a ciò che si sa dopo (D595-T). — test: `test_d595_luoghi.py::test_d595_cio_che_ha_visto_meglio_una_volta_resta`
- Di un luogo di cui si è solo sentito dire non si sa quale sia davvero (D591, D595-T). — test: `test_d595_luoghi.py::test_d595_di_un_luogo_sentito_dire_non_si_sa_quale_sia`, `::test_d595_un_racconto_sta_con_il_luogo_che_conosce_per_nome`
- Chi è indietro nel tempo vede il padrone di allora (D592, D595-T). — test: `test_d595_luoghi.py::test_d595_chi_e_indietro_nel_tempo_vede_il_padrone_di_allora`

## Sapere che qualcosa c'è

- **Di ciò che si sa o non si sa si può sapere solo che esiste**: di chi o di che cosa si tratta, mai il contenuto (D596). — test: `test_d596_esiste.py::test_d596_so_che_eric_ha_un_segreto_non_quale`, `::test_d596_ogni_tipo_del_narrativo_ha_le_sue_parole`
- Vale anche attraverso un'organizzazione, e come notizia del Master (D595-T). — test: `test_d596_esiste.py::test_d596_attraverso_un_organizzazione`, `::test_d596_glielo_dici`
- Compare fra le novità (D595-T). — test: `test_d596_esiste.py::test_d596_e_una_novita`

## Il passato

- **Una capacità o una rivelazione vale da allora in poi**: le righe già scritte del registro restano com'erano (D588). — test: `test_visione_scontro.py::test_d588_il_master_rivela_e_le_righe_di_prima_restano_com_erano`
- **Anche il nome**: chi era «????» lo resta nelle righe di allora (D588). — test: `test_d587_ricordi.py::test_d588_il_nome_rivelato_dopo_non_cambia_le_righe_di_prima`
- La cronaca usa il nome di allora (D588). — test: `test_d587_ricordi.py::test_d588_la_cronaca_tiene_il_nome_di_allora`
- «Annulla» porta via anche ciò che si era visto nell'azione annullata (D588-T). — test: `test_d587_ricordi.py::test_d588_annulla_porta_via_anche_la_vista_e_i_ricordi_di_chi_era_uscito`
- Gli scontri chiusi prima della 0145 si leggono al grado di partenza (D588-T). — test: `test_d587_ricordi.py::test_d588_uno_scontro_di_prima_si_legge_al_grado_di_partenza`
- Il ricordo di una personalità resta con il suo nome anche dopo la rivelazione; la memoria di un PNG è una sola per tutte (D590) → [legami](legami.md).
- Il programma non dice mai che un ricordo è superato o falso: interpretare spetta al giocatore (D588).

## Non deciso

- Chi c'è in un luogo aspetta la mappa (D595).

## Da fare nel programma

- I numeri di un luogo non hanno una storia: chi è indietro nel tempo, se li vede, li legge come sono adesso (D595-T).
