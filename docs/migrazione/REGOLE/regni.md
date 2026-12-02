# Regni

Le regole dei regni così come valgono oggi (passo 1: il programma, senza le schermate). Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md), le scelte tecniche sono 4000–4081.
I test sono in `backend/tests/test_regni.py`.

Fuori da questo file: i titoli e ciò che concedono → fonti e concessioni; l'orologio della campagna → tempo e durate; le missioni → missioni.

## Il regno

- Un regno è una composizione di pezzi, ognuno un'entità per id: forma di governo, culto maggioritario (un dio), moneta (un oggetto; nessuna = baratto), popoli (una razza e la sua quota su cento), mercato, relazioni, seggi, possedimenti. Cambiare un regno è cambiare un pezzo (D289). — test: `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`
- Il mondo parte con dodici regni: Valeria, Frostland, Qadesh, Mysteria, Boudicca, Libertaria, Eldermoor, Valheim, Abyssos, Raijin, l'Impero Celeste, l'Accademia di Traysimos. I Liberi Confini non sono un regno: sono una regione senza governo, terra di nessuno, e Valheim vi sta dentro (D289, D304). — test: `test_regni.py::test_d289_i_regni_del_mondo_sono_una_composizione_di_pezzi`
- Un regno può non avere geografia: un khanato mobile tiene un'orda (D289). — test: `test_regni.py::test_d289_un_regno_nuovo_senza_geografia`
- Un regno che sparisce non si cancella: si archivia, e la sua storia resta (D304). — test: `test_regni.py::test_d296_d304_un_regno_archiviato_lascia_terra_di_nessuno_che_si_conquista`
- La forma di governo dà bonus e malus al regno (ai numeri del suo dominio), non ai PG (D290). — test: `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`
- Un regno elenca che cosa produce e che cosa cerca (oggetti o categorie) e i cambi fra le monete: il solare 1:1 con la corona, l'aurum un po' di più, il baratto delle Frostland. La simulazione dei prezzi non c'è ancora (D299). — test: `test_regni.py::test_d299_mercato_e_cambi_sono_dati`

## Possedimenti e dominio

- Un possedimento lo tiene chiunque: un PG, un PNG o un regno; un tipo del catalogo, i suoi numeri (misure del catalogo: abitanti, produzione, ricchezza…), un contenitore (il quartiere nella città) (D293, D295). — test: `test_regni.py::test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli`, `test_regni.py::test_d295_contenitore_e_posizione_con_la_storia`
- Un possedimento ha una posizione (un piano, x, y) che cambia nel tempo: ogni spostamento resta nella storia, dall'ora a cui comincia all'ora a cui finisce. Ha una portata, quella del suo tipo o la sua (D295). — test: `test_regni.py::test_d295_contenitore_e_posizione_con_la_storia`
- Un possedimento può avere un amministratore (un PG, un PNG o un seggio): il re tiene la città, il governatore la amministra (D307). — test: `test_regni.py::test_d307_il_re_tiene_la_citta_il_governatore_la_amministra`
- Le statistiche di un dominio emergono dai suoi possedimenti, più i modificatori dei pezzi di chi li tiene: lo stesso calcolo per un barone e per un impero (D292, D293). — test: `test_regni.py::test_d290_d292_la_forma_di_governo_agisce_sul_dominio_del_regno`, `test_regni.py::test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli`
- Un titolare può essere vassallo di un altro; i possedimenti del vassallo contano anche per chi sta sopra, lungo la catena. Si ha un signore alla volta, e la catena non torna su se stessa (D293). — test: `test_regni.py::test_d293_il_dominio_sale_lungo_la_catena_dei_vassalli`
- Chi tiene cinque città ha una provincia; la soglia è un dato del catalogo. Una provincia può anche avere un nome (Tilea, tenuta da Qadesh) (D294). — test: `test_regni.py::test_d294_cinque_citta_fanno_una_provincia_e_la_soglia_e_un_dato`
- Un possedimento senza governo (nessun titolare, o un regno sparito) è terra di nessuno e si conquista con un passaggio di mano; ogni passaggio resta nella storia, con il motivo (D296, D304). — test: `test_regni.py::test_d296_d304_un_regno_archiviato_lascia_terra_di_nessuno_che_si_conquista`

## Relazioni

- Ogni relazione fra regni (alleanza, guerra, occupazione… un catalogo) ha un inizio e, quando finisce, una fine sull'orologio della campagna; quella finita resta come storia (D296). — test: `test_regni.py::test_d296_relazioni_con_inizio_e_fine_sull_orologio`

## Chi governa

- Il governo di un regno ha dei seggi; sedere in un seggio è possedere il suo titolo, che dà l'autorità sul regno. Cambiare re è cambiare chi siede (D297). — test: `test_regni.py::test_d297_sedere_in_un_seggio_e_possedere_il_suo_titolo`
- Ogni seggio ha un mandato sull'orologio (7 anni per gli arcialchimisti di Valheim; senza mandato, a vita) e una legge di successione: chi può succedere e chi sceglie. Chi sceglie può essere chi siede in altri seggi o chi fa parte di un'entità: ogni torre di Valheim elegge il suo arcialchimista (D300). — test: `test_regni.py::test_d300_il_mandato_scade_e_la_torre_elegge_il_suo_arcialchimista`
- Allo scadere del mandato, alla morte di chi siede o al seggio rimasto vuoto il programma propone (elettori e candidati secondo la legge) e il Master decide chi siede, anche usurpando; la storia lo registra (D301). — test: `test_regni.py::test_d301_il_master_decide_anche_usurpando_e_la_storia_lo_registra`, `test_regni.py::test_d300_il_mandato_scade_e_la_torre_elegge_il_suo_arcialchimista`

## Inneschi e vassallaggio

- Regni e missioni hanno inneschi a un'ora, a ricorrenza («ogni 7 anni») e a evento (una guerra che comincia): propongono al Master, che decide. Il modo di contare il tempo è comune, gli avvisi e le rotte sono separati (D302). — test: `test_regni.py::test_d302_un_innesco_a_ricorrenza_e_un_avviso_dei_regni_non_delle_missioni`, `test_regni.py::test_d296_relazioni_con_inizio_e_fine_sull_orologio`
- Il contratto di vassallaggio dice che cosa il vassallo deve, quanto e ogni quanto; quanto si deve si calcola sul dominio del vassallo. Il programma propone il dovuto, nessuno sposta niente da sé; rotto il vassallaggio, il contratto si ferma (D306). — test: `test_regni.py::test_d306_il_contratto_di_vassallaggio_propone_il_dovuto_sul_dominio_del_vassallo`

## Il PG e i regni

- Alla creazione il giocatore sceglie il regno da cui parte, leggendone le opportunità: nessun bonus né malus (D291). — test: `test_regni.py::test_d291_si_sceglie_il_regno_di_partenza_per_le_sue_opportunita`
- Un PG ha una cittadinanza: un regno, o nessuno, che il Master può cambiare; un regno archiviato non si sceglie (D298). — test: `test_regni.py::test_d298_la_cittadinanza_cambia_e_un_regno_archiviato_non_si_sceglie`
- Il regno scritto sulle schede di prima diventa il regno per id quando si riconosce senza ambiguità; altrimenti resta vuoto (D59). — test: `test_regni.py::test_revisione_0067_avanti_e_indietro_con_i_regni_scritti`
- Di un regno il giocatore sa l'identità, il governo, chi siede e le relazioni pubbliche; le statistiche del dominio sono del Master (D308). — test: `test_regni.py::test_d308_il_giocatore_vede_identita_governo_seggi_e_relazioni_pubbliche`

## Contratti

- Le rivendicazioni (D305), il casato e i legami fra PNG (D303), la mappa emergente (D289), la simulazione del mercato (D299), la percezione graduale dei regni (D308) e il calendario (D261) non sono ancora nel programma: le scelte tecniche 4070–4075 dicono dove entreranno.
