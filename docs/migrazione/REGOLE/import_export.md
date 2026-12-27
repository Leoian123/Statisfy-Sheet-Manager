# Import ed export del catalogo

Le regole dell'import e dell'export JSON del catalogo così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia è in [DECISIONI.md](../DECISIONI.md) (D355 e le scelte tecniche 4500–4513). I test sono in `backend/tests/test_d355.py` e `frontend/tests/import_export.test.ts`.

Fuori da questo file: che cos'è un abbozzo e come si completa → D6 e la vista «Da completare»; il catalogo di ogni tipo → il file di REGOLE/ del tipo.

## Che cosa viaggia

- Il catalogo intero si scarica in un file JSON con una versione di formato: le voci di ogni tipo (statistiche, risorse con le loro formule, contesti, sfere, dei e domini, status, titoli, talenti, classi, razze, oggetti e categorie, specie con le loro statistiche, abilità con la meccanica, tipi di organizzazione e di possedimento, i pezzi dei regni) con alias, flag, modificatori, concessioni e le altre righe che appartengono a una voce, le combinazioni fra status e le regole del Master (D355). — test: `test_d355.py::test_andata_e_ritorno_su_un_db_senza_quel_catalogo`
- Il file porta anche la scala delle rarità e le derivate, per chiave come le regole: l'import le crea o le aggiorna (le rarità prima delle voci), mai le toglie; una formula fuori dalla grammatica è un errore (D412, D413). Una rarità porta anche `valore_oggetto` (D457, revisione 0105), facoltativo; gli oggetti `danno_base` (D456) e le concessioni di oggetti `quantita_max` e `probabilita` (D458) passano con il resto. — test: `test_d410_d415.py::test_una_derivata_cambiata_dal_catalogo_cambia_la_scheda`, `test_d410_d415.py::test_le_rarita_sono_un_catalogo_e_le_colonne_lo_indicano`
- Il file porta anche le tabelle di nomi (gradi di potere, profili del bottino, zone magiche, linee di potere, metamagie), per chiave: l'import le crea o le aggiorna e valgono subito; una tabella sconosciuta, un campo fuori schema o mancante, un elenco vuoto sono errori e non scrivono nulla (D462). — test: `test_blocco3_costanti.py::test_una_tabella_cambiata_dall_import_cambia_il_gioco`, `test_blocco3_costanti.py::test_una_tabella_sbagliata_non_si_scrive`
- Rarità, derivate e tabelle di nomi che il DB ha e il file no restano (l'import non le toglie): la prova a secco e il rapporto le elencano come «Solo nel DB», solo per le sezioni che il file porta, e il Master le toglie a mano se non servono più (D518). — test: `test_b5_import_export.py::test_b5_il_rapporto_dice_cio_che_c_e_solo_nel_db`, `frontend/tests/import_export.test.ts`
- Una derivata che indica una statistica per id (`{"stat": 12}`) la scrive nel file per tipo e nome, e l'import la riporta all'id di quel database (D518). — test: `test_b5_import_export.py::test_b5_la_statistica_di_una_derivata_viaggia_per_nome`
- Il catalogo di partenza di un DB nuovo è un file in questo formato, `backend/app/seme/catalogo.json`; il seed di un DB nuovo coincide con il file, e il file si importa su un DB seminato senza cambiare nulla (D414). — test: `test_d410_d415.py::test_il_seed_di_un_db_nuovo_coincide_con_il_file_del_seme`, `test_d410_d415.py::test_il_file_del_seme_si_importa_su_se_stesso_senza_cambiare_nulla`
- Il seed di un DB nuovo legge il catalogo dal file, e le voci prendono l'id che hanno nel file; i passi del codice danno lo stesso DB (D467). — test: `test_blocco3_catalogo.py::test_il_seed_dal_file_e_quello_del_codice_danno_lo_stesso_db`
- Una rarità scritta su una voce viaggia per chiave (`rarita_id: "epico"`); l'import accetta anche il nome, l'id, e il campo `rarita` dei file di prima (D464). — test: `test_blocco3_catalogo.py::test_il_file_del_catalogo_scrive_la_chiave_e_la_legge`
- Un incantesimo del file con un livello di lancio e senza costo in Mana o ricarica li prende dalla regola, come dall'editor; scritti, anche 0, restano quelli del file (D465). — test: `test_blocco3_catalogo.py::test_l_import_json_prende_dalla_regola`
- Una riga di una voce che l'import ritrova aggiorna la sua formula al suo posto (nessuna formula orfana); una voce che nasce nell'import resta alla versione 1 (D467). — test: `test_blocco3_catalogo.py::test_il_seed_dal_file_e_quello_del_codice_danno_lo_stesso_db`
- PG, PNG, istanze, scontri, missioni e organizzazioni (i regni con membri, ranghi, seggi) non sono catalogo: non si esportano e l'import non li tocca. Ogni tabella è o catalogo o no: una tabella nuova obbliga a scegliere (D355, D59). — test: `test_d355.py::test_ogni_tabella_e_catalogo_oppure_no`, `test_d355.py::test_un_errore_resta_nella_sua_voce_e_blocca_l_applicazione`
- Una voce ne indica un'altra per **tipo e nome** (più il sottotipo delle abilità), così il file vale su un altro database; l'id accanto è solo un aiuto per chi legge (D1, D355). — test: `test_d355.py::test_andata_e_ritorno_su_un_db_senza_quel_catalogo`
- Esportato e reimportato su un database che non ha quel catalogo, il file ridà lo stesso catalogo, salvo gli id (D355). — test: `test_d355.py::test_andata_e_ritorno_su_un_db_senza_quel_catalogo`

## La prova a secco

- L'import fa prima una prova a secco: dice che cosa nasce, che cosa cambia (e quali campi), che cosa resta uguale, che cosa non c'è, e gli errori voce per voce. La prova non scrive nulla (D355). — test: `test_d355.py::test_prova_a_secco_dice_cosa_fa_e_non_scrive`
- Poi il Master conferma e l'import si applica in una transazione sola. Se anche una sola voce ha un errore non si scrive nulla: si corregge il file e si riprova (D355). — test: `test_d355.py::test_un_errore_resta_nella_sua_voce_e_blocca_l_applicazione`
- Un errore resta nella sua voce: le altre si provano lo stesso e il rapporto le dice tutte (D355). — test: `test_d355.py::test_un_errore_resta_nella_sua_voce_e_blocca_l_applicazione`

## Gli esempi del crafting

- Un pulsante carica in un gioco che c'è già i mestieri, i materiali, i pezzi e i progetti d'esempio che gli mancano, con la stessa prova a secco (scelte 6036–6038). — test: `test_esempi_lavoro.py::test_the_dry_run_writes_nothing_and_the_loading_gives_everything_back`
- Se al gioco manca una statistica, una rarità, una categoria o uno slot che gli esempi usano, non si scrive nulla: il Master aggiunge quel nome fra gli altri nomi della sua voce (scelta 6038). — test: `test_esempi_lavoro.py::test_a_statistic_with_another_name_is_not_born_again`

## Nomi, alias e abbozzi

- Un nome si cerca fra i nomi e gli alias delle voci di quel tipo, senza maiuscole né accenti (D6). — test: `test_d355.py::test_un_alias_vale_come_il_nome`
- Una voce indicata che non c'è nasce **abbozzo** con il solo nome, e la prova a secco dice chi la indica (D6, D355). Un'organizzazione non nasce come abbozzo: è un errore. — test: `test_d355.py::test_le_voci_che_mancano_nascono_abbozzi`
- Una voce del file che c'è già (stesso tipo e nome, o un alias) si **aggiorna** con il file; a scelta si **salta** e resta com'è (D355). — test: `test_d355.py::test_prova_a_secco_dice_cosa_fa_e_non_scrive`, `test_d355.py::test_modo_salta_lascia_le_voci_che_ci_sono`
- Un campo che il file non dice non si tocca; un elenco di righe che il file dice (le concessioni, i modificatori…) diventa quello del file. Reimportare lo stesso file non cambia nulla: le righe restano con il loro id, e ciò che i personaggi hanno ricevuto continua a puntarci (D355). — test: `test_d355.py::test_reimportare_lascia_le_righe_con_il_loro_id`
- Una voce nuova del file nasce «definita», salvo che il file dica il suo stato (D6). — test: `test_d355.py::test_prova_a_secco_dice_cosa_fa_e_non_scrive`

## Chi lo fa

- Solo il Master esporta e importa (D6, D355). — test: `test_d355.py::test_solo_il_master`
- Un file che non è un export del catalogo, o di un'altra versione del formato, si rifiuta prima di guardarne le voci. — test: `test_d355.py::test_file_non_valido`

## Non deciso

- Niente: le ipotesi prese senza chiedere sono in [DA_RIVEDERE_2026-12-11.md](../archivio/DA_RIVEDERE_2026-12-11.md) («D355: import ed export del catalogo»).

## Da fare nel programma

- Niente.

## Regole senza test

- Nessuna.
