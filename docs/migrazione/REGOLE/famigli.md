# Specie e famigli

Le regole delle specie e dei famigli così come valgono oggi (revisione 0074, passo 1 di D344–D353; revisione 0076 per D364). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 4320–4339 e 4600–4608 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_d344_d350.py` e `backend/tests/test_d361_d366.py` (backend), `frontend/tests/famigli.test.ts` (frontend).

Fuori da questo file: come si dà e finisce uno status → [status](status.md); come cresce un'abilità → [abilità](abilita.md); che cosa concede una fonte → [fonti e concessioni](fonti_e_concessioni.md). Stalle, comandi e visibilità del legame sono il passo 2 (dopo D354): non ci sono ancora.

## La specie

- Una specie è una voce del bestiario. Ha **statistiche** (quelle del catalogo che il Master sceglie), ciascuna con il valore al **livello di riferimento** (il livello di base della specie; vuoto = 1) e quanto **cresce per livello** (D345). — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`
- La crescita per livello è moltiplicata dalla **rarità della specie**: un numero per rarità che il Master cambia dal bestiario («Crescita per rarità») e vale subito per ogni esemplare (D345). Valori di partenza: Comune 1, Non comune 1,25, Raro 1,5, Epico 1,75, Unico 2, Leggendario 2,25, Mitico 2,5, Divino 2,75. Senza rarità vale 1. — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`, `test_d345_la_crescita_seminata_e_quella_delle_regole`, `test_d345_ogni_rarita_ha_la_sua_crescita`
- Il valore di una statistica al livello L è `base + crescita × moltiplicatore × (L − riferimento)`, mai sotto zero (D345). — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`, `famigli.test.ts`
- Le **risorse** (vita, mana, stamina, …) dell'esemplare vengono dalle formule di tutti, applicate alle sue statistiche: nessun numero scritto per la specie (D345). Una specie senza statistiche resta com'era: i numeri della scala del suo livello. — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`
- La specie dice se è **cavalcabile** (D344): è un pezzo della specie, nessun tipo di pet a parte. — test: `test_d344_d350.py::test_d344_un_famiglio_e_un_esemplare_legato_al_pg`
- La specie **concede abilità** ai suoi esemplari, come ogni fonte (D346): le concessioni si scrivono nel bestiario; tolte dalla specie, gli esemplari non le hanno più. — test: `test_d344_d350.py::test_d346_abilita_della_specie_e_abilita_sue`

## L'esemplare e il legame

- Un famiglio, una cavalcatura o un'evocazione è un **esemplare** di una specie, **legato** al PG dallo status «Legame permanente»: addosso all'esemplare, con il PG come chi lo ha applicato. Non scade, non lo toglie la morte né un «dissolvi» (D344). — test: `test_d344_d350.py::test_d344_un_famiglio_e_un_esemplare_legato_al_pg`
- Il Master lega un esemplare nuovo di una specie (nome, livello: vuoti = quelli della specie, livello 1 se la specie non lo dice) e scioglie il legame: l'esemplare resta nel mondo, ma non è più del PG (D344). Il giocatore non lega né scioglie. — test: `test_d344_d350.py::test_d344_un_famiglio_e_un_esemplare_legato_al_pg`
- Il giocatore vede i pet del suo PG nella tab «Pet» della scheda: righe compatte (nome, livello, statistiche), il resto al passaggio del mouse (D344). — test: `test_d344_d350.py::test_d344_il_giocatore_vede_i_pet_del_suo_pg`, `famigli.test.ts`
- L'esemplare ha **abilità sue**, che crescono come quelle di un PG (grado, percentuale), oltre a quelle della specie (D346). Il Master le dà, le corregge e le toglie. — test: `test_d344_d350.py::test_d346_abilita_della_specie_e_abilita_sue`
- L'esemplare ha la sua **esperienza** (in %, ogni 100% un livello); il Master la dà e corregge livello, esperienza e nome (D347). — test: `test_d344_d350.py::test_d347_esperienza_e_rettifica_del_master`
- Il **giocatore cambia solo il nome** dei pet del suo PG (✎ sulla riga; vuoto = il nome della specie); livello, esperienza, descrizione e abilità restano al Master. Un altro campo o un pet che non è del suo PG si rifiuta (D366). — test: `test_d361_d366.py::test_d366_il_giocatore_rinomina_solo_il_suo_pet`, `famigli.test.ts`
- L'esemplare può avere **maledizioni**, come un PG (D362): vedi [maledizioni](maledizioni.md). — test: `test_d361_d366.py::test_d362_le_maledizioni_di_png_ed_esemplari`

## Il controllo

- Il **controllo** è una derivata della scheda del PG: quanti pet può avere legati (D350). La sua formula cresce con l'**Autorità**: `1 + ⌊Autorità / 50⌋` (+1 ogni 50; valori di partenza provvisori), senza termini sul livello; chi non ha l'Autorità ha 1 (D364). — test: `test_d361_d366.py::test_d364_il_controllo_cresce_con_l_autorita`
- La cambiano i modificatori come ogni derivata (un'abilità, un titolo, uno status), sul valore o sui parametri della formula (`base`, `divisore`): l'Allevatore «parte da 6» è una passiva della classe che imposta `base` a 6 (D350, D364). L'Autorità è la statistica con il flag `autorita` (D6), che la revisione 0076 dà alla statistica «AUT». — test: `test_d344_d350.py::test_d350_il_controllo_e_una_derivata_che_limita_i_legami`, `test_d361_d366.py::test_d364_il_controllo_cresce_con_l_autorita`, `test_d361_d366.py::test_revisione_0076_da_il_flag_all_autorita_e_torna_indietro`
- Legare un pet oltre il controllo si rifiuta, salvo che il Master scelga «oltre il limite» (D350, D30). Chi ne ha già più del controllo li tiene. — test: `test_d344_d350.py::test_d350_il_controllo_e_una_derivata_che_limita_i_legami`, `test_d350_chi_ne_ha_gia_di_piu_li_tiene`

## Dalla scheda di prima

- Ogni famiglio scritto sulla scheda è diventato un esemplare legato al PG: la specie per nome (o alias) del bestiario, altrimenti un abbozzo; le abilità per nome fra quelle del catalogo, altrimenti abbozzi di skill, con il grado (entro la X) e la percentuale di prima («MAX» = 100); la passiva scritta va nella descrizione dell'esemplare («Passiva: …»). Un famiglio senza nome né specie si salta (D349). — test: `test_d344_d350.py::test_revisione_0074_converte_i_famigli_e_torna_indietro`
- Tornando indietro i famigli ritornano sulla scheda dagli esemplari legati (D349). — test: `test_d344_d350.py::test_revisione_0074_converte_i_famigli_e_torna_indietro`
