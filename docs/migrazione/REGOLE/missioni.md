# Missioni

Le regole delle missioni così come valgono oggi (passo 1: il programma, senza le schermate). Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md), le scelte tecniche sono 3850–3881.
I test sono in `backend/tests/`.

Fuori da questo file: il gruppo e «insieme» → status (D125, D126); il tempo che passa → tempo e durate; le richieste di decisione → richieste; concessioni e fonti → fonti e concessioni.

## Definizione e partecipazione

- Una missione è una definizione: titolo, difficoltà sulle 8 rarità (vuota = da stimare), livello consigliato, descrizione, allegati, obiettivi e finali (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- Gli allegati sono entità per id: PG, PNG, esemplari di creature, voci del catalogo (una specie, un oggetto, un titolo…), una volta ciascuno (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- L'origine di una missione è un PG, un PNG o il Mondo (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`, `test_missioni.py::test_d254_il_giocatore_propone_il_master_accetta`
- Ogni titolare che prende la missione ha la sua partecipazione; il titolare è un PG o un gruppo. Gilde e regni arrivano con le loro entità (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- All'apertura gli obiettivi e i finali della definizione si copiano nella partecipazione; da lì ogni partecipazione ha i suoi, e spuntarne uno non tocca la definizione né le altre (D244). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- Una missione dice quante partecipazioni si possono chiudere con un finale che non è un fallimento (la taglia: una) e quante volte lo stesso titolare la può prendere (la chiamata alle armi: una). Vuoto = senza limite. Raggiunto un limite, aprirne o chiuderne un'altra con successo è rifiutato (D244). — test: `test_missioni.py::test_d244_i_due_limiti`
- Le quest scritte sulle schede e quelle della campagna non ci sono più e non si convertono (D59). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`, `test_missioni.py::test_revisione_0060_avanti_e_indietro`

## Obiettivi

- Il Master aggiunge obiettivi in corso d'opera, alla definizione o a una sola partecipazione (D245). — test: `test_missioni.py::test_d245_obiettivi_in_corso_d_opera_conteggio_e_segreto`
- Un obiettivo può avere un conteggio («2 di 3»); il conteggio non lo spunta: spunta il Master (D245, D246). — test: `test_missioni.py::test_d245_obiettivi_in_corso_d_opera_conteggio_e_segreto`
- Un obiettivo segreto è nascosto ai titolari finché il Master non lo rivela (D245). — test: `test_missioni.py::test_d245_obiettivi_in_corso_d_opera_conteggio_e_segreto`

## Il Master e il committente

- Solo il Master apre, aggiunge, rivela, spunta e chiude; il giocatore legge ciò che conosce e propone (D246). — test: `test_missioni.py::test_d246_scrive_il_master_il_committente_giudica`, `test_security.py::test_master_only_endpoints`
- Il committente di un finale è un PG, un PNG, il Mondo o nessuno (D246). — test: `test_missioni.py::test_d246_scrive_il_master_il_committente_giudica`

## Finali

- Una missione può avere più finali, alternativi, ognuno con le sue condizioni (obiettivi da spuntare), il suo committente e le sue ricompense probabili, visibile o segreto (D247). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`
- Una partecipazione si chiude con un finale solo quando le sue condizioni sono tutte spuntate; la chiude il Master (D247, D252). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`
- Anche il fallimento è un finale (D247). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`
- Un finale può aprire la missione successiva per lo stesso titolare (D247). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`
- Una partecipazione chiusa non cambia più (D252). — test: `test_missioni.py::test_d247_finali_condizioni_fallimento_e_catena`

## Il tempo

- Un finale può avere una scadenza in tempo di gioco, che scala con il tempo che passa per il titolare: una volta per ogni passaggio, anche se il tempo passa per più membri del party (D248). — test: `test_missioni.py::test_d248_il_tempo_e_di_un_finale_una_volta_per_passaggio`
- Il tempo che passa per chi non è titolare non scala la missione (D248). — test: `test_missioni.py::test_d248_solo_i_titolari`
- Alla scadenza si chiude solo quel finale, «scaduto»; niente fallisce da solo (D248). — test: `test_missioni.py::test_d248_il_tempo_e_di_un_finale_una_volta_per_passaggio`
- Il Master è avvisato di un finale scaduto; se non resta nessun finale aperto l'avviso è più evidente. Il Master aggiunge un finale, ridà tempo o fa fallire la missione (D248). — test: `test_missioni.py::test_d248_il_tempo_e_di_un_finale_una_volta_per_passaggio`

## Il committente che muore

- Se il committente di un finale aperto muore o non c'è più, il Master è avvisato e sceglie se lo eredita qualcuno o se il finale fallisce (D249). — test: `test_missioni.py::test_d249_il_committente_che_muore`

## Chi conosce

- Una missione la conoscono i suoi titolari, chi l'ha aperta e, se è pubblica, tutti; un obiettivo o un finale chi conosce la missione e ne è titolare, salvo i segreti (D250). — test: `test_missioni.py::test_d250_chi_conosce`
- Il Master dice per un PG che conosce o non conosce una missione, un obiettivo o un finale: la taglia la conoscono tutti tranne lui (D250). — test: `test_missioni.py::test_d250_chi_conosce`
- Al giocatore non arriva nulla di ciò che i suoi PG non conoscono, nemmeno che esiste (D250). — test: `test_missioni.py::test_d250_chi_conosce`, `test_hardening.py::test_campaign_quests_not_leaked`

## Chi incassa

- Incassa il titolare: il PG per sé, tutto il gruppo (D251). — test: `test_missioni.py::test_d251_capogruppo_e_chi_incassa`, `test_missioni.py::test_d252_ricompense_vere_e_resoconto`
- Se il party è cambiato durante la missione, il Master sceglie se incassano i membri all'apertura o quelli alla chiusura (D251). — test: `test_missioni.py::test_d251_capogruppo_e_chi_incassa`
- Ogni ricompensa è per ciascuno o una sola; una sola va al capogruppo, che il Master sceglie fra i membri del gruppo (D251). — test: `test_missioni.py::test_d251_capogruppo_e_chi_incassa`

## Ricompense e valutazione

- Le ricompense di un finale sono probabili: un indizio, con la rarità e che cosa (un testo o una voce del catalogo) (D252). — test: `test_missioni.py::test_d244_definizione_e_partecipazione_copia_del_modello`
- Alla chiusura il Master registra le ricompense vere; il programma registra obiettivi fatti, segreti rivelati, finali scaduti, tempo impiegato e chi incassa (D252). — test: `test_missioni.py::test_d252_ricompense_vere_e_resoconto`
- Il programma non dà le ricompense da sé: le dà il Master (D252). — test: `test_missioni.py::test_d252_ricompense_vere_e_resoconto`
- **Contratto**: la valutazione degli sforzi (Master, poi un modello) e una base suggerita di rarità ed esperienza (D252). — test: nessuno

## Concessioni temporanee

- **Da fare**: finché è aperta, una missione concede passive o condizioni a chi vi partecipa, con la durata «finché l'origine lo mantiene» (D253). Oggi il programma sa chi detiene una missione aperta. — test: `test_missioni.py::test_d253_chi_detiene_una_missione_aperta` (solo chi la detiene)

## Chi propone

- Il giocatore che si prende un incarico lo propone con una richiesta per un suo PG; il Master la accetta, anche modificata, e la missione nasce con una partecipazione per quel PG (D254). — test: `test_missioni.py::test_d254_il_giocatore_propone_il_master_accetta`
- **Contratto**: l'innesco unico di una missione segreta (D254). — test: nessuno

## Promemoria e diario

- Nel diario una missione si allega per id, fra quelle che il PG conosce; l'allegato è una fotografia e resta anche se la missione cambia o sparisce (D255). — test: `test_missioni.py::test_d255_il_diario_allega_una_missione_per_id`, `test_journal.py::test_create_with_attachments_snapshot`
- **Da fare (passo 3)**: sulla plancia del Master un promemoria discreto delle missioni aperte, con gli obiettivi da spuntare (D255). — test: nessuno
