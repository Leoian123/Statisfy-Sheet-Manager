# Regni

Le regole dei regni così come valgono oggi (passo 1: il programma, senza le schermate; le risposte del 02/12). Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md), le scelte tecniche sono 4000–4093.
I test sono in `backend/tests/test_regni.py`.

Fuori da questo file: i titoli e ciò che concedono → fonti e concessioni; l'orologio della campagna → tempo e durate; le missioni → missioni.

## Il regno

- Un regno è una composizione di pezzi, ognuno un'entità per id: forma di governo, culti, moneta, popoli (una razza e la sua quota su cento), mercato, relazioni, seggi, possedimenti. Cambiare un regno è cambiare un pezzo (D289). — test: `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`
- Il mondo parte con dodici regni: Valeria, Frostland, Qadesh, Mysteria, Boudicca, Libertaria, Eldermoor, Valheim, Abyssos, Raijin, l'Impero Celeste, l'Accademia di Traysimos. I Liberi Confini non sono un regno: sono una regione senza governo, terra di nessuno, e Valheim vi sta dentro (D289, D304). — test: `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`
- Un regno può non avere geografia: un khanato mobile tiene un'orda (D289). — test: `test_regni.py::test_d289_un_regno_nuovo_senza_geografia`
- Un regno che sparisce non si cancella: si archivia, e la sua storia resta (D304). — test: `test_regni.py::test_d296_d304_un_regno_archiviato_lascia_terra_di_nessuno_che_si_conquista`
- La forma di governo dà bonus e malus al regno (ai numeri del suo dominio), non ai PG (D290). — test: `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`
- Un regno elenca che cosa produce e che cosa cerca (oggetti o categorie) e i cambi fra le monete: il solare 1:1 con la corona, l'aurum 1,1 corone, il baratto delle Frostland. La simulazione dei prezzi non c'è ancora (D299, D313). — test: `test_regni.py::test_d299_mercato_e_cambi_sono_dati`, `test_regni.py::test_d311_d312_d313_baratto_moneta_non_definita_e_la_corona`
- Un regno ha una moneta, oppure sceglie il baratto (le Frostland); l'una esclude l'altro. Se non ha né l'una né l'altro la moneta non è definita, e vale la moneta di conto della campagna (oggi la corona di Valeria): Boudicca, Libertaria, Eldermoor, Raijin e Traysimos usano la corona (D311, D323). — test: `test_regni.py::test_d311_d312_d313_baratto_moneta_non_definita_e_la_corona`
- La moneta di un regno e le due monete di un cambio sono **valute**: oggetti della categoria Valori o di una sua sotto categoria (non solo le Monete: anche un prezioso può essere valuta); altrimenti 422 (D325). — test: `test_regni.py::test_d325_una_valuta_e_un_oggetto_della_categoria_valori_o_di_una_sua_sotto_categoria`
- I menu della moneta di un regno, dei cambi e della moneta di conto propongono solo le valute (Valori e sotto); il server dà l'elenco insieme alla moneta di conto (D327). — test: `test_regni.py::test_d325_una_valuta_e_un_oggetto_della_categoria_valori_o_di_una_sua_sotto_categoria`
- Mysteria usa la corona di Valeria e commercia in ogni moneta: la «Corona di Mysteria» non esiste (D312). — test: `test_regni.py::test_d311_d312_d313_baratto_moneta_non_definita_e_la_corona`
- Un regno ha più culti, ognuno con la sua quota su cento, come i popoli; il maggioritario è quello con la quota più alta; con due culti alla pari in testa non c'è un maggioritario (D314, D319). — test: `test_regni.py::test_d314_un_regno_ha_piu_culti_e_il_maggioritario_ha_la_quota_piu_alta`, `test_regni.py::test_d319_due_culti_alla_pari_nessun_maggioritario`

## Possedimenti e dominio

- Un possedimento lo tiene chiunque: un PG, un PNG o un regno; un tipo del catalogo, i suoi numeri (misure del catalogo: abitanti, produzione, ricchezza…), un contenitore (il quartiere nella città) (D293, D295). — test: `test_regni.py::test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli`, `test_regni.py::test_d295_contenitore_e_posizione_con_la_storia`
- Un possedimento ha una posizione (un piano, x, y) che cambia nel tempo: ogni spostamento resta nella storia, dall'ora a cui comincia all'ora a cui finisce. Ha una portata, quella del suo tipo o la sua (D295). — test: `test_regni.py::test_d295_contenitore_e_posizione_con_la_storia`
- Un possedimento può avere un amministratore (un PG, un PNG o un seggio): il re tiene la città, il governatore la amministra (D307). — test: `test_regni.py::test_d307_il_re_tiene_la_citta_il_governatore_la_amministra`
- Le statistiche di un dominio emergono dai suoi possedimenti, più i modificatori dei pezzi di chi li tiene: lo stesso calcolo per un barone e per un impero (D292, D293). — test: `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`, `test_regni.py::test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli`
- Un titolare può essere vassallo di un altro; i possedimenti del vassallo contano anche per chi sta sopra, lungo la catena. Si ha un signore alla volta, e la catena non torna su se stessa (D293). — test: `test_regni.py::test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli`
- Chi tiene cinque città ha una provincia; la soglia è un dato del catalogo. Una provincia può anche avere un nome (Tilea, tenuta da Qadesh) (D294). — test: `test_regni.py::test_d294_cinque_citta_fanno_una_provincia_e_la_soglia_e_un_dato`
- Un possedimento senza governo (nessun titolare, o un regno sparito) è terra di nessuno e si conquista con un passaggio di mano; ogni passaggio resta nella storia, con il motivo (D296, D304). — test: `test_regni.py::test_d296_d304_un_regno_archiviato_lascia_terra_di_nessuno_che_si_conquista`
- Un possedimento senza titolare resta terra di nessuno anche se sta dentro un possedimento che ha un titolare, e non conta nel suo dominio (D316). — test: `test_regni.py::test_d316_senza_titolare_e_terra_di_nessuno_anche_dentro_un_possedimento_tenuto`
- Ogni torre di Valheim è un possedimento del regno, dentro la città, con gli elementi che produce al giorno per Valheim (una misura: oggi 0); la amministra il seggio del suo arcialchimista, che la torre elegge. La torre è anche una comunità, come una gilda: oggi chi elegge è un gruppo (D309). — test: `test_regni.py::test_d309_le_torri_di_valheim_sono_possedimenti_con_la_produzione_al_giorno`

## Relazioni

- Ogni relazione fra regni (alleanza, guerra, occupazione… un catalogo) ha un inizio e, quando finisce, una fine sull'orologio della campagna; quella finita resta come storia (D296). — test: `test_regni.py::test_d296_relazioni_con_inizio_e_fine_sull_orologio`

## Chi governa

- Il governo di un regno ha dei seggi; sedere in un seggio è possedere il suo titolo, che dà l'autorità sul regno. Cambiare re è cambiare chi siede (D297). — test: `test_regni.py::test_d297_sedere_in_un_seggio_e_possedere_il_suo_titolo`
- Ogni seggio ha un mandato sull'orologio (7 anni per gli arcialchimisti di Valheim, e un anno di gioco ha 360 giorni, D315; senza mandato, a vita) e una legge di successione: chi può succedere e chi sceglie. Chi sceglie può essere chi siede in altri seggi o chi fa parte di un'entità: ogni torre di Valheim elegge il suo arcialchimista (D300). — test: `test_regni.py::test_d300_il_mandato_scade_e_la_torre_elegge_il_suo_arcialchimista`, `test_regni.py::test_d315_l_anno_di_gioco_ha_360_giorni`
- I seggi del consiglio di Mysteria sono delle casate draconiche: Nocturn, Argentum, Carmesinus (i Tre Supremi), Viridian, Nix, Electrum, Obsidian, e quattro casate ancora da nominare. La casata Aureus è in esilio e non ha seggio (D317). — test: `test_regni.py::test_d317_d318_i_seggi_di_mysteria_sono_delle_casate_e_restano_vuoti`
- I regnanti li crea e li insedia il Master: il mondo di partenza lascia vuoti tutti i seggi (D318). — test: `test_regni.py::test_d317_d318_i_seggi_di_mysteria_sono_delle_casate_e_restano_vuoti`
- Allo scadere del mandato, alla morte di chi siede o al seggio rimasto vuoto il programma propone (elettori e candidati secondo la legge) e il Master decide chi siede, anche usurpando; la storia lo registra (D301). — test: `test_regni.py::test_d301_il_master_decide_anche_usurpando_e_la_storia_lo_registra`, `test_regni.py::test_d300_il_mandato_scade_e_la_torre_elegge_il_suo_arcialchimista`

## Inneschi e vassallaggio

- Regni e missioni hanno inneschi a un'ora, a ricorrenza («ogni 7 anni») e a evento (una guerra che comincia): propongono al Master, che decide. Il modo di contare il tempo è comune (D302). — test: `test_regni.py::test_d302_un_innesco_a_ricorrenza_e_un_avviso_dei_regni_non_delle_missioni`, `test_regni.py::test_d296_relazioni_con_inizio_e_fine_sull_orologio`
- **Un innesco solo per tutti i sistemi**: quando scatta, ogni quanto, di chi è (per id) e un effetto che è un'azione verso un'entità per id. L'innesco di un regno è un avviso, il contratto di un vassallaggio è l'azione «dovuto», quello di reputazione l'azione «reputazione»; un sistema nuovo aggiunge un'azione, non una sua tabella. Le viste dei regni e della reputazione mostrano la stessa tabella, filtrata (D358). — test: `test_d358_d359.py::test_d358_un_innesco_solo_per_regni_e_reputazione`, `test_d358_d359.py::test_d358_ogni_azione_ha_i_suoi_dati_e_i_suoi_proprietari`, `test_d358_d359.py::test_d358_un_sistema_nuovo_aggiunge_un_azione_non_una_tabella`
- Facendo passare il tempo il Master vede quali inneschi sono scattati in quel passo; un'organizzazione archiviata non dà avvisi (D358, D304). — test: `test_d358_d359.py::test_d358_il_tempo_che_passa_dice_gli_inneschi_scattati`, `test_d358_d359.py::test_d358_un_organizzazione_archiviata_non_da_avvisi`
- Gli inneschi dei regni e della reputazione di prima sono nella tabella unica, con la storia che li indica come prima (revisione 0075). — test: `test_d358_d359.py::test_revisione_0075_converte_gli_inneschi_e_torna_indietro`
- Il contratto di vassallaggio dice che cosa il vassallo deve, quanto e ogni quanto; quanto si deve si calcola sul dominio del vassallo. Il programma propone il dovuto, nessuno sposta niente da sé; rotto il vassallaggio, il contratto si ferma (D306). — test: `test_regni.py::test_d306_il_contratto_di_vassallaggio_propone_il_dovuto_sul_dominio_del_vassallo`

## Le missioni di un regno

- Una missione può essere di un regno: la conoscono i suoi cittadini, e la incassa chi la chiude (il Master indica il PG, che riceve ogni ricompensa) (D310). — test: `test_regni.py::test_d310_la_missione_di_un_regno_la_conoscono_i_cittadini_e_la_incassa_chi_la_chiude`
- Ciò che la missione di un regno concede va a chi la sta facendo (chi ne ha una partecipazione sua, anche straniero), non a tutti i cittadini (D320). — test: `test_regni.py::test_d320_cio_che_concede_la_missione_di_un_regno_va_a_chi_la_fa_non_ai_cittadini`
- La missione di un regno la può chiudere chiunque, anche un PG straniero: una taglia la incassa chi porta la testa (D321). — test: `test_regni.py::test_d321_la_missione_di_un_regno_la_chiude_e_la_incassa_anche_uno_straniero`
- Chi siede in un seggio di un regno **che ne ha la facoltà** estende al regno il mandato di una missione: la offre al regno, e l'offerta la decide chi siede nei suoi seggi con quella facoltà (D274, D310, D322). La facoltà è un dato del seggio, che sceglie il Master: i seggi del mondo di partenza (i regnanti e i consigli che governano) la hanno, un seggio nuovo (un funzionario) no finché il Master non gliela dà. — test: `test_regni.py::test_d274_d310_chi_siede_in_un_seggio_estende_la_missione_al_regno`, `test_regni.py::test_d322_estendere_una_missione_al_regno_e_una_facolta_del_seggio`

## Il PG e i regni

- Alla creazione il giocatore sceglie il regno da cui parte, leggendone le opportunità: nessun bonus né malus (D291). — test: `test_regni.py::test_d291_si_sceglie_il_regno_di_partenza_per_le_sue_opportunita`
- Un PG ha una cittadinanza: un regno, o nessuno, che il Master può cambiare; un regno archiviato non si sceglie (D298). — test: `test_regni.py::test_d298_la_cittadinanza_cambia_e_un_regno_archiviato_non_si_sceglie`
- Il regno scritto sulle schede di prima diventa il regno per id quando si riconosce senza ambiguità; altrimenti resta vuoto (D59). — test: `test_regni.py::test_revisione_0067_avanti_e_indietro_con_i_regni_scritti`
- Un mondo seminato prima delle risposte del 02/12 diventa quello nuovo dove il Master non l'ha cambiato (Mysteria con la corona e i seggi delle casate, gli anni da 360 giorni, le torri di Valheim, i culti con la quota) (D309–D318); i seggi del mondo di partenza ricevono la facoltà di estendere le missioni e la campagna la corona come moneta di conto, con «Valori» come categoria delle valute (D322, D323, D325; test: `test_regni.py::test_revisione_0069_avanti_e_indietro`). — test: `test_regni.py::test_revisione_0068_converte_il_seme_di_prima_e_torna_indietro`
- Di un regno il giocatore sa l'identità, il governo, chi siede e le relazioni pubbliche; le statistiche del dominio sono del Master (D308). — test: `test_regni.py::test_d308_il_giocatore_vede_identita_governo_seggi_e_relazioni_pubbliche`
- Il giocatore vede, per ogni suo PG, la cittadinanza e il regno di partenza, i possedimenti del PG con la posizione, il suo dominio (le statistiche dei suoi possedimenti e di quelli dei suoi vassalli, le province; dei vassalli solo chi sono e quanti possedimenti tengono) e il suo signore se è vassallo; di un PNG il nome soltanto. Il PG di un altro giocatore per lui non esiste; il Master li vede tutti (D292, D293, D295, D298; scelta 4120). — test: `test_regni.py::test_passo2_il_giocatore_vede_cittadinanza_possedimenti_e_dominio_del_suo_pg`, `test_regni.py::test_passo2_il_pg_di_un_altro_non_esiste_il_master_li_vede_tutti`
- Accanto al suo PG il giocatore vede le missioni del regno di cui il PG è cittadino che il PG conosce, aperte o chiuse (D310; scelta 4121). — test: `test_regni.py::test_passo2_d310_le_missioni_del_regno_note_al_cittadino`

## Contratti

- Le rivendicazioni (D305), il casato e i legami fra PNG (D303), la mappa emergente (D289), la simulazione del mercato (D299), la percezione graduale dei regni (D308) e il calendario (D261) non sono ancora nel programma: le scelte tecniche 4070–4075 dicono dove entreranno. La gilda della torre di Valheim (D309): la scelta 4085.
