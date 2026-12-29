# Missioni

Le regole delle missioni così come valgono oggi (passi 1, 1b, 1c: il programma; passi 2 e 3: le schermate del Master e del giocatore). Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md), le scelte tecniche sono 3850–3881 (passo 1), 3882–3897 (passo 1b), 3898–3909 (passo 1c), 3910–3925 (passo 2), 3926–3936 (passo 3) e 3937–3949 (le risposte del 02/12, D276–D284).
I test sono in `backend/tests/` (`test_missioni.py`, `test_missioni_1b.py`, `test_missioni_1c.py`, `test_missioni_2.py`, `test_missioni_3.py`, `test_missioni_4.py`).

Fuori da questo file: il gruppo e «insieme» → status (D125, D126); il tempo che passa → tempo e durate; le richieste di decisione → richieste; concessioni e fonti → fonti e concessioni.

## Definizione e partecipazione

- Una missione è una definizione: titolo, difficoltà sulle 8 rarità, livello consigliato, descrizione, allegati, obiettivi e finali (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- Una missione nasce con la sua rarità: crearla o lasciarla senza è rifiutato; non esiste una missione «da stimare» (D275). — test: `test_missioni_3.py::test_d275_la_rarita_e_necessaria`, `test_missioni_3.py::test_revisione_0064_avanti_e_indietro`
- Gli allegati sono entità per id: PG, PNG, esemplari di creature, voci del catalogo (una specie, un oggetto, un titolo…), una volta ciascuno (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- L'origine di una missione è un PG, un PNG o il Mondo (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`, `test_missioni.py::test_d254_il_giocatore_propone_il_master_accetta`
- Ogni titolare che prende la missione ha la sua partecipazione; il titolare è un PG, un gruppo o un regno (D310). Le gilde arrivano con la loro entità (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- All'apertura gli obiettivi e i finali della definizione si copiano nella partecipazione; da lì ogni partecipazione ha i suoi, e spuntarne uno non tocca la definizione né le altre (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- Una missione dice quante partecipazioni si possono chiudere con un finale che non è un fallimento (la taglia: una) e quante volte lo stesso titolare la può prendere (la chiamata alle armi: una). Vuoto = senza limite. Raggiunto un limite, aprirne o chiuderne un'altra con successo è rifiutato (D244). — test: `test_missioni.py::test_d244_i_due_limiti`
- Il fallimento non consuma la missione: il limite delle chiusure conta solo i finali riusciti (chi fallisce la taglia la lascia agli altri); il limite per lo stesso titolare conta tutte le sue partecipazioni, anche fallite (D256). — test: `test_missioni_1b.py::test_d256_il_fallimento_non_consuma_la_missione`
- Un obiettivo aggiunto alla definizione dopo va solo alle partecipazioni che si aprono dopo; per darlo a chi la ha già, il Master lo aggiunge alla sua partecipazione (D260). — test: `test_missioni_1b.py::test_d260_l_obiettivo_nuovo_del_modello_va_solo_alle_nuove`
- Le quest scritte sulle schede e quelle della campagna non ci sono più e non si convertono (D59). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`, `test_missioni.py::test_revisione_0060_avanti_e_indietro`

## Obiettivi

- Il Master aggiunge obiettivi in corso d'opera, alla definizione o a una sola partecipazione (D245). — test: `test_missioni.py::test_d245_obiettivi_in_corso_d_opera_conteggio_e_segreto`
- Un obiettivo può avere un conteggio («2 di 3»); arrivato al numero («3 di 3») l'obiettivo è spuntato, anche quando nasce già pieno; il Master può sempre togliere la spunta (D245, D258). — test: `test_missioni.py::test_d245_obiettivi_in_corso_d_opera_conteggio_e_segreto`, `test_missioni_1b.py::test_d258_il_conteggio_pieno_spunta_e_il_master_toglie`
- Un obiettivo segreto è nascosto ai titolari finché il Master non lo rivela (D245). — test: `test_missioni.py::test_d245_obiettivi_in_corso_d_opera_conteggio_e_segreto`

## Il Master e il committente

- Solo il Master apre, aggiunge, rivela, spunta e chiude; il giocatore legge ciò che conosce e propone (D246). Il giocatore che fa la missione dice fatto un passo con una richiesta; se il Master accetta, il passo si spunta (D558). — test: `test_missioni.py::test_d246_scrive_il_master_il_committente_giudica`, `test_security.py::test_master_only_endpoints`, `test_d558.py::test_d558_il_giocatore_dice_fatto_un_passo_e_il_master_lo_spunta`
- Il committente di un finale è un PG, un PNG, il Mondo o nessuno (D246). — test: `test_missioni.py::test_d246_scrive_il_master_il_committente_giudica`

## Finali

- Una missione può avere più finali, alternativi, ognuno con le sue condizioni (obiettivi da spuntare), il suo committente e le sue ricompense probabili, visibile o segreto (D247). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`
- Una partecipazione si chiude con un finale solo quando le sue condizioni sono tutte spuntate: il finale è «pronto», e la chiude il Master, che alla chiusura sceglie le ricompense vere (D247, D252, D257). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`, `test_missioni_1b.py::test_d257_pronto_e_chiude_il_master`
- Quando le condizioni di un finale sono tutte fatte, il programma propone al Master di chiudere, con un avviso; non chiude da solo (D558). — test: `test_d558.py::test_d558_le_condizioni_fatte_propongono_la_chiusura`
- Chiudere una partecipazione ritira le offerte rimaste aperte: le sue condivisioni e le offerte della stessa missione da parte di un PNG ai PG che l'hanno chiusa (D558). — test: `test_d558.py::test_d558_chiudere_ritira_le_offerte_aperte`, `test_d558.py::test_d558_chiudere_ritira_anche_l_offerta_che_porta_la_missione`
- Anche il fallimento è un finale (D247). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`
- Un finale può proporre la missione successiva (D247). Chiusa la partecipazione con quel finale, la successiva non si apre da sola: è un avviso per il Master («è pronta la missione successiva»), che la apre per lo stesso titolare, anche dopo averla ritoccata, o la scarta (D259). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`, `test_missioni_1b.py::test_d259_la_successiva_la_conferma_il_master`
- Una partecipazione chiusa non cambia più (D252). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`

## Il tempo

- La campagna ha un solo orologio di gioco, l'ora del mondo (D261); ogni PG ha in più il suo presente (D468, vedi [tempo e durate](tempo_e_durate.md)). Lo fanno avanzare il Master quando fa passare il tempo («Il tempo passa», il «Riposo del gruppo»), il «Turno successivo» di un incontro (6 secondi) e ogni round dello scontro strutturato (6 secondi a round, non a turno). La fine turno sulla plancia di un PG no: è il turno di un solo personaggio. — test: `test_missioni_1b.py::test_d261_l_orologio_della_campagna_e_chi_lo_muove`
- Quando fa passare il tempo il Master sceglie se si muove anche il mondo o solo il tempo dei portatori scelti (uno che dorme mentre gli altri combattono): di partenza si muove il mondo. Il «Turno successivo» e i round dello scontro muovono sempre il mondo (D268). — test: `test_missioni_1c.py::test_d268_il_tempo_per_qualcuno_senza_muovere_il_mondo`
- Lo zero dell'orologio è l'apertura dell'MMO nella finzione; la campagna vera comincia dal giorno 0, quella di esempio dal giorno 100 (D726). Il Master può regolarlo, avanti o indietro, con un avviso sulle scadenze che il cambio attraversa: andando avanti scadono, andando indietro si riaprono; un finale raggiunto o di una partecipazione chiusa resta com'è. Regolarlo non è tempo vissuto: nessuno rigenera (D269). — test: `test_missioni_1c.py::test_d269_l_orologio_dall_apertura_e_il_master_lo_regola`
- «Annulla» di uno scontro riporta indietro l'orologio, e i presenti di chi era nello scontro (D469), del tempo che l'azione annullata aveva fatto passare, e riapre un finale scaduto in quel round; premuto più volte non va oltre ciò che la storia dello scontro tiene (D270, D228). — test: `test_missioni_1c.py::test_d270_annulla_riporta_l_orologio_e_riapre_il_finale`, `test_missioni_1c.py::test_d270_annulla_non_va_oltre_la_storia_dello_scontro`
- L'orologio che torna indietro riapre da solo un finale scaduto la cui scadenza torna nel futuro, nelle partecipazioni ancora aperte (D276). — test: `test_missioni_1c.py::test_d269_l_orologio_dall_apertura_e_il_master_lo_regola`
- «Annulla» toglie solo il tempo dello scontro: il tempo fatto passare fuori dallo scontro nel frattempo resta (D277). — test: `test_missioni_4.py::test_d277_annulla_toglie_solo_il_tempo_dello_scontro`
- Un finale può avere una scadenza in tempo di gioco: all'apertura diventa un'ora dell'orologio (adesso più la durata), la stessa per chiunque faccia passare il tempo (D248, D261). — test: `test_missioni.py::test_d248_il_tempo_e_di_un_finale_sull_orologio_della_campagna`, `test_missioni.py::test_d248_d261_la_scadenza_e_la_stessa_per_chiunque_faccia_passare_il_tempo`
- La scadenza di una missione presa da un PG parte invece dal suo presente e scade quando il suo presente ci arriva; quella di un gruppo o di un regno resta sull'orologio (D482). — test: `test_dopo_blocchi_3_4.py::test_d482_la_scadenza_di_un_pg_si_legge_al_suo_presente`
- Alla scadenza si chiude solo quel finale, «scaduto»; niente fallisce da solo. Si controlla ogni volta che l'orologio si muove (D248, D261). — test: `test_missioni.py::test_d248_il_tempo_e_di_un_finale_sull_orologio_della_campagna`
- Il Master è avvisato di un finale scaduto; se non resta nessun finale aperto l'avviso è più evidente. Il Master aggiunge un finale, ridà tempo (da adesso) o fa fallire la missione (D248). — test: `test_missioni.py::test_d248_il_tempo_e_di_un_finale_sull_orologio_della_campagna`, `test_missioni_1b.py::test_d261_l_orologio_della_campagna_e_chi_lo_muove`
- **Contratto**: un calendario unico (giorni, mesi, stagioni) sopra l'orologio (D261). — test: `test_missioni_1b.py::test_d261_l_orologio_della_campagna_e_chi_lo_muove` (solo il punto in cui entrerà)

## Il committente che muore

- Se il committente di un finale aperto muore o non c'è più, il Master è avvisato e sceglie se lo eredita qualcuno o se il finale fallisce (D249). — test: `test_missioni.py::test_d249_il_committente_che_muore`, `test_missioni_1b.py::test_d265_il_committente_pg_eliminato_e_l_avviso_di_oggi`
- Un PG non muore per sempre: è un gioco in stile MMORPG. **Contratto**: la morte definitiva di un PG entrerà dove oggi entra la sua eliminazione: l'avviso del committente sparito, le sue partecipazioni, i suoi legami (D265). — test: `test_missioni_1b.py::test_d265_il_committente_pg_eliminato_e_l_avviso_di_oggi` (il punto di oggi)

## Chi conosce

- Le missioni sono un meta-gioco degli **immortali**, i giocatori dell'MMO: le vede, le incassa e riceve ciò che concedono solo un PG. Per un PNG del mondo, anche nel gruppo titolare, sono incarichi con un mandato e nulla più. **Contratto**: il PNG immortale (un PNG che è un giocatore) (D271). — test: `test_missioni_1c.py::test_d271_le_missioni_sono_degli_immortali`
- Il PG committente di un finale conosce la missione e, della partecipazione che giudica, gli obiettivi e i finali che ne conosce un titolare; non la tocca (D274). — test: `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso`
- Il committente sa solo ciò che gli viene riferito: non vede le spunte dal vivo della partecipazione che giudica, ma ciò che i report del titolare gli hanno riferito, per ogni obiettivo l'ultimo report che ne parla (senza report, nessuna); anche «pronto» lo legge da lì. Il Master vede tutto, report compresi (D279). — test: `test_missioni_4.py::test_d279_il_committente_vede_solo_i_report`
- Il report lo manda chi fa la missione (il PG titolare o un membro del gruppo titolare), solo finché è aperta, al PG committente di un finale che conosce: gli obiettivi che sceglie di riferire fra quelli che conosce (di partenza tutti), com'erano in quel momento, e una nota. Può tacere, non mentire (D279, D285, D288). — test: `test_missioni_4.py::test_d279_chi_manda_il_report_e_a_chi`, `test_missioni_4.py::test_d285_il_titolare_sceglie_che_cosa_riferire`
- Una missione la conoscono i suoi titolari, chi l'ha aperta e, se è pubblica, tutti; un obiettivo o un finale chi conosce la missione e ne è titolare, salvo i segreti (D250). — test: `test_missioni.py::test_d250_chi_conosce`
- Il Master dice per un PG che conosce o non conosce una missione, un obiettivo o un finale: la taglia la conoscono tutti tranne lui (D250). — test: `test_missioni.py::test_d250_chi_conosce`
- Lo stesso per i membri di un gruppo: una missione, un obiettivo o un finale si fanno conoscere a tutto un gruppo; quello che il Master dice per un PG vale più di quello che dice per il suo gruppo. Domani anche una gilda o un regno (D266). — test: `test_missioni_1b.py::test_d266_una_missione_si_fa_conoscere_a_un_gruppo`
- Una missione offerta da un PNG la conosce chi la riceve finché l'offerta è aperta; chi la **rifiuta** la conosce ancora, ma ferma per intero a com'era al rifiuto, titolo, descrizione, obiettivi e finali compresi: non ne vede i progressi successivi (obiettivi nati dopo, segreti rivelati dopo, chiusure di chi la porta avanti). Se la conosce anche per un'altra via la vede com'è adesso. Per prenderla di nuovo serve un'offerta nuova del Master (D509, D525, D527). — test: `test_d527_b.py::test_la_missione_rifiutata_si_ferma_per_intero`, `test_d525.py::test_la_missione_rifiutata_resta_conosciuta_ma_ferma`, `test_d525.py::test_la_missione_conosciuta_anche_per_altra_via_non_e_ferma`
- Al giocatore non arriva nulla di ciò che i suoi PG non conoscono, nemmeno che esiste (D250). — test: `test_missioni.py::test_d250_chi_conosce`, `test_hardening.py::test_campaign_quests_not_leaked`

## Chi incassa

- Una missione di un regno la conoscono i suoi cittadini; ciò che concede non va a loro ma a chi la sta facendo (chi ne ha una partecipazione sua, anche uno straniero), finché è aperta (D320). La può chiudere e incassare chiunque, anche un PG straniero: il Master indica il PG, che riceve ogni ricompensa, «per ciascuno» e «una sola» (D310, D321). — test: `test_regni.py::test_d310_la_missione_di_un_regno_la_conoscono_i_cittadini_e_la_incassa_chi_la_chiude`, `test_regni.py::test_d320_cio_che_concede_la_missione_di_un_regno_va_a_chi_la_fa_non_ai_cittadini`, `test_regni.py::test_d321_la_missione_di_un_regno_la_chiude_e_la_incassa_anche_uno_straniero`
- Incassa il titolare: il PG per sé, tutto il gruppo; solo gli immortali, un PNG del gruppo no (D251, D271). — test: `test_missioni.py::test_d251_capogruppo_e_chi_incassa`, `test_missioni.py::test_d252_ricompense_vere_e_resoconto`
- Se il party è cambiato durante la missione, il Master sceglie se incassano i membri all'apertura o quelli alla chiusura (D251). — test: `test_missioni.py::test_d251_capogruppo_e_chi_incassa`
- Ogni ricompensa è per ciascuno o una sola; una sola va al capogruppo, che il Master sceglie fra i membri del gruppo (D251). — test: `test_missioni.py::test_d251_capogruppo_e_chi_incassa`

## Ricompense e valutazione

- Le ricompense di un finale sono probabili: un indizio, con la rarità e che cosa (un testo o una voce del catalogo) (D252). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- Alla chiusura il Master registra le ricompense vere; il programma registra obiettivi fatti, segreti rivelati, finali scaduti, tempo impiegato e chi incassa (D252). — test: `test_missioni.py::test_d252_ricompense_vere_e_resoconto`
- Le ricompense vere che sono una voce del catalogo (un oggetto, un titolo, un talento, uno status, un'abilità…) arrivano davvero alla chiusura: «per ciascuno» a ogni PG di chi incassa, «una sola» al capogruppo (un PG) o al PG titolare; un testo resta un testo. Ciò che non si può dare (lo ha già, non si dà a un personaggio) resta registrato con il motivo (D262). — test: `test_missioni.py::test_d252_ricompense_vere_e_resoconto`, `test_missioni_1b.py::test_d262_le_ricompense_si_consegnano`
- Uno status dato come ricompensa dura quanto suggerisce lo status del catalogo, o quanto dice la ricompensa; non è perenne d'ufficio (D272). — test: `test_missioni_1c.py::test_d272_lo_status_ricompensa_dura_quanto_dice_lo_status`
- Uno status la cui durata suggerita è «finché l'origine lo mantiene» non si dà come ricompensa così com'è: una ricompensa non ha chi lo mantenga, e al Master si chiede una durata (definirla o chiudere senza è rifiutato) (D284). — test: `test_missioni_4.py::test_d284_lo_status_finche_l_origine_lo_mantiene_chiede_una_durata`
- **Contratto**: la valutazione degli sforzi (Master, poi un modello) e una base suggerita di rarità ed esperienza (D252). — test: nessuno

## Concessioni temporanee

- Finché una sua partecipazione è aperta, una missione concede passive e status a chi la detiene (il PG titolare, i membri del gruppo titolare), con la durata «finché l'origine lo mantiene»: chiusa o tolta la partecipazione, o uscito dal gruppo il membro, smettono di valere; chi entra nel gruppo li riceve (D253, D124). — test: `test_missioni.py::test_d253_chi_detiene_una_missione_aperta`, `test_missioni_1b.py::test_d264_d253_la_missione_concede_finche_e_aperta`
- La missione è una fonte di concessioni che non è una voce del catalogo; ciò che concede vale solo finché la mantiene, non si consegna (D264). — test: `test_missioni_1b.py::test_d264_d253_la_missione_concede_finche_e_aperta`
- Ciò che si concede sta sulla missione (vale per tutte le sue partecipazioni) oppure su una partecipazione sola (chi ha scoperto il segreto): allora vale solo per i suoi titolari e smette quando si chiude (D273). Ricevono solo gli immortali (D271). — test: `test_missioni_1c.py::test_d273_una_concessione_per_una_sola_partecipazione`

## La storia

- Eliminati un PG, un gruppo o una missione, le partecipazioni chiuse e i loro resoconti restano, con i nomi di allora; quelle aperte se ne vanno con loro (D263). — test: `test_missioni_1b.py::test_d263_le_partecipazioni_chiuse_restano_come_storia`
- Il giocatore rilegge le sue partecipazioni chiuse di una missione eliminata, con ciò che conosceva (scelta 3906). — test: `test_missioni_1c.py::test_3906_il_giocatore_rilegge_la_sua_storia`

## Condividere

- Può condividere chi ha accesso alla missione: il titolare, ma anche il committente PG (un mandante sospettoso ingaggia un secondo). Si condivide con il PG di un altro giocatore o con un gruppo (la partecipazione nata è del gruppo); il destinatario la accetta o la rifiuta, ed è la sua partecipazione, entro i limiti della missione, con le stesse scadenze (D267, D274). — test: `test_missioni_1b.py::test_d267_condividere_solo_cio_che_si_conosce`, `test_missioni_1c.py::test_d274_condividere_con_un_gruppo`
- Chi condivide sceglie se dare il suo progresso: chi riceve parte dagli obiettivi spuntati di adesso (poi ognuno va per conto suo), oppure da capo (D274). Il committente, che non vede le spunte, dà il progresso che i report gli hanno riferito; senza report, da capo (D279, D285). — test: `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso`, `test_missioni_4.py::test_d279_il_committente_condivide_il_progresso_dell_ultimo_report`
- Un'offerta a un gruppo la accetta o la rifiuta il capogruppo; un gruppo senza capogruppo (o con un capogruppo che non è un PG) la decide qualunque membro (D278). — test: `test_missioni_4.py::test_d278_l_offerta_a_un_gruppo_la_decide_il_capogruppo`, `test_missioni_1c.py::test_d274_condividere_con_un_gruppo`
- È un MMO: per condividere il giocatore vede i nomi di tutti i PG degli altri giocatori e di tutti i gruppi (D281). — test: `test_missioni_4.py::test_d281_per_condividere_si_vedono_tutti_i_giocatori`
- Un segreto è solo una questione di accesso: si copia come gli altri e resta nascosto a chi non lo conosce; chi riceve conosce ciò che conosce chi condivide (il Master vede tutto) (D267, D274). — test: `test_missioni_1b.py::test_d267_condividere_solo_cio_che_si_conosce`, `test_missioni_1c.py::test_d274_condivide_anche_il_committente_con_il_progresso`
- Chi siede in un seggio di un regno che ne ha la facoltà (un dato del seggio: un re sì, un funzionario forse no) estende al regno il mandato di una missione: la offre al regno, e l'offerta la decide chi siede nei suoi seggi con la facoltà; accettata, la missione è del regno (D274, D310, D322). — test: `test_regni.py::test_d274_d310_chi_siede_in_un_seggio_estende_la_missione_al_regno`, `test_regni.py::test_d322_estendere_una_missione_al_regno_e_una_facolta_del_seggio`
- **Contratto**: condividere con un PNG immortale (D271). — test: nessuno

## Chi propone

- Il giocatore che si prende un incarico lo propone con una richiesta per un suo PG; il Master la accetta, anche modificata, e la missione nasce con una partecipazione per quel PG (D254). — test: `test_missioni.py::test_d254_il_giocatore_propone_il_master_accetta`
- La proposta porta la sua rarità; il Master la può cambiare, non toglierla: senza rarità non si accetta (D275). — test: `test_missioni_3.py::test_d275_la_proposta_porta_la_rarita`
- Una missione che il PG conosce (una taglia affissa) il giocatore la prende da sé: si apre la partecipazione del suo PG, o del suo gruppo, entro i limiti della missione; non se il titolare ne ha già una aperta. Per il gruppo la prende chi decide per lui: il capogruppo, o qualunque membro se non ne ha uno (D280, D278). — test: `test_missioni_4.py::test_d280_il_giocatore_prende_una_missione_che_conosce`, `test_missioni_4.py::test_d280_per_il_gruppo_la_prende_il_capogruppo`
- **Contratto**: l'innesco unico di una missione segreta (D254). — test: nessuno

## Promemoria e diario

- Nel diario una missione si allega per id, fra quelle che il PG conosce; l'allegato è una fotografia e resta anche se la missione cambia o sparisce (D255). — test: `test_missioni.py::test_d255_il_diario_allega_una_missione_per_id`, `test_journal.py::test_create_with_attachments_snapshot`
- Sulla plancia del Master un promemoria discreto delle missioni aperte, con gli obiettivi da spuntare (D255). — test: nessuno (è una schermata: passo 2, scelta 3912)
- Sulla scheda di ogni PG le missioni che quel PG conosce, e niente di più. La tab «Missioni» ha una sezione per le offerte, una per le aperte e una per le chiuse, ognuna con il suo numero, e quando ce ne sono quelle giudicate da committente e quelle conosciute (D283); proporre, condividere, mandare un report, prendersi una missione conosciuta. Sulla sua plancia, in sola lettura, quelle in corso con gli obiettivi fatti (D250, D255, D263, D274, D279, D280). — test: `test_missioni_3.py::test_3927_le_missioni_di_un_pg` (la rotta; le schermate: passo 3, scelte 3931–3934, e scelte 3943–3946)
- Chiusa una missione, dal promemoria o dall'editor, il Master vede che cosa è arrivato a chi («consegnata», «non consegnabile» con il motivo) o che non c'era nulla da consegnare; l'esito resta finché non lo toglie (D262). — test: nessuno (è una schermata: scelta 3947)
