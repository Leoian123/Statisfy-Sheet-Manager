# Specie e famigli

Le regole delle specie e dei famigli così come valgono oggi (revisione 0074, passo 1 di D344–D353; revisione 0076 per D364). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 4320–4339 e 4600–4608 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_d344_d350.py` e `backend/tests/test_d361_d366.py` (backend), `frontend/tests/famigli.test.ts` (frontend).

Fuori da questo file: come si dà e finisce uno status → [status](status.md); come cresce un'abilità → [abilità](abilita.md); che cosa concede una fonte → [fonti e concessioni](fonti_e_concessioni.md). Il passo 2 (D375, D376) si fa in tre passi: il pet in campo e la morte (fatto), le stalle, il legame (da fare).

## La specie

- Una specie è una voce del bestiario. Ha **statistiche** (quelle del catalogo che il Master sceglie), ciascuna con il valore al **livello di riferimento** (il livello di base della specie; vuoto = 1) e quanto **cresce per livello** (D345). — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`
- La crescita per livello è moltiplicata dalla **rarità della specie**: un numero per rarità che il Master cambia dal bestiario («Crescita per rarità») e vale subito per ogni esemplare (D345). Valori di partenza: Comune 1, Non comune 1,25, Raro 1,5, Epico 1,75, Unico 2, Leggendario 2,25, Mitico 2,5, Divino 2,75. Senza rarità vale 1. — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`, `test_d345_la_crescita_seminata_e_quella_delle_regole`, `test_d345_ogni_rarita_ha_la_sua_crescita`
- Il valore di una statistica al livello L è `base + crescita × moltiplicatore × (L − riferimento)`, mai sotto zero (D345). — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`, `famigli.test.ts`
- Le **risorse** (vita, mana, stamina, …) dell'esemplare vengono dalle formule di tutti, applicate alle sue statistiche: nessun numero scritto per la specie (D345). Una specie senza statistiche resta com'era: i numeri della scala del suo livello. — test: `test_d344_d350.py::test_d345_statistiche_al_livello_con_la_crescita_della_rarita`
- La specie dice se è **cavalcabile** (D344): è un pezzo della specie, nessun tipo di pet a parte. — test: `test_d344_d350.py::test_d344_un_famiglio_e_un_esemplare_legato_al_pg`
- La specie **concede abilità** ai suoi esemplari, come ogni fonte (D346): le concessioni si scrivono nel bestiario; tolte dalla specie, gli esemplari non le hanno più. — test: `test_d344_d350.py::test_d346_abilita_della_specie_e_abilita_sue`
- La specie dice **quale mossa preferisce** e **sotto quanta vita fugge**: valgono quando una routine la caccia (D706). Vedi [routine](routine.md). — test: `test_d706_prede.py::test_la_preda_sceglie_per_priorita_poi_per_danno_poi_attacca`, `::test_la_preda_scappa_sotto_la_sua_soglia`
- Ciò che la specie concede, **abilità e status**, vale per ogni suo esemplare, anche per un mostro nemico in uno scontro: il Master lo scrive una volta sulla specie e lo vede nella riga dell'incontro della Forgia (D546). — test: `test_d546.py::test_d546_il_nemico_entra_in_scontro_con_abilita_e_status_della_specie`, `test_d546_la_forgia_mostra_che_cosa_concede_la_specie`, `bestiario.test.ts`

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

## In campo (D348, D375)

- Il pet entra in uno scontro solo se lo **chiama il giocatore** del padrone: nel turno del suo PG, con **l'azione
  bonus**. Entra nell'ordine subito dopo il padrone, dalla sua parte, e agisce dal suo turno; lo comanda il giocatore
  del padrone. Ritirarlo costa ancora l'azione bonus: esce dal campo con ciò che ha e si può richiamare. — test:
  `test_famigli_campo.py::test_chiamare_un_pet_costa_l_azione_bonus`, `test_solo_i_suoi_pet_e_solo_nel_suo_turno`
- **Uno alla volta**: quanti pet un PG può avere in campo insieme è la derivata **«Pet in campo»** della sua scheda, di
  base 1; la alzano le abilità (es. «Comando Incrociato») con un modificatore, come ogni derivata. Contano i pet vivi.
  Il controllo resta il limite dei legami. — test: `test_famigli_campo.py::test_in_campo_e_una_derivata_che_le_abilita_alzano`
- Il **Master può sempre**: chiama e ritira fuori dal turno del padrone senza costo, e fa entrare un pet oltre il
  limite. — test: `test_famigli_campo.py::test_chiamare_un_pet_costa_l_azione_bonus`
- **Il giocatore scrive sulla scheda del pet quale mossa preferisce**, da 0 a 100: il pet la segue quando va a caccia in una
  routine. Vedi [routine](routine.md) (D711). — test:
  `test_d710_branchi.py::test_il_padrone_decide_che_cosa_preferisce_usare_il_pet`
- Annullare la chiamata («Annulla») toglie il pet dallo scontro, non dal mondo. — test:
  `test_famigli_campo.py::test_annullare_la_chiamata_non_toglie_il_pet`
- Un pet di una specie **senza statistiche proprie** entra con la vita della scala del suo livello. — test:
  `test_famigli_campo.py::test_un_pet_senza_statistiche_entra_con_la_vita_della_scala`

## La morte (D375)

- A 0 HP il pet **muore** (come ogni creatura nello scontro) e **resta legato** finché il Master non scioglie il
  legame. Un pet morto non si chiama in campo; in scontro lo riporta in vita un effetto di resurrezione, fuori il
  Master («Riporta in vita», con 1 HP se ne aveva 0). — test:
  `test_famigli_campo.py::test_un_pet_morto_resta_legato_e_non_entra`

## Le stalle (D375, D376)

- Una **stalla** è un possedimento con la misura **«Posti per pet»** maggiore di 0: tanti posti quanto il valore. —
  test: `test_famigli_stalle.py::test_la_misura_dei_posti_nasce_con_il_suo_flag`
- Il giocatore **affida** un pet del suo PG a una stalla qualunque con un posto libero e lo **reclama** quando vuole,
  senza costo (per ora). L'affidato **resta legato**, ma **non conta nel controllo** e **non entra in campo**; si
  reclama solo se il controllo ha posto (il Master anche oltre). — test:
  `test_famigli_stalle.py::test_il_giocatore_affida_e_reclama_il_suo_pet`, `test_solo_i_pet_del_suo_pg`
- Un pet **in campo** non si affida: prima si ritira. — test:
  `test_famigli_stalle.py::test_l_affidato_non_entra_in_campo_e_chi_e_in_campo_non_si_affida`

## Le abilità di comando (D351, D378)

- Un'abilità può avere per bersaglio **i propri pet** (es. «Comando: Attacca»): in scontro i pet in campo, fuori
  quelli che sono con il padrone (non quelli in una stalla). Con più pet si sceglie quale, o li prende tutti se
  l'abilità è «a tutti». — test: `test_comandi_pet.py::test_il_comando_va_al_proprio_pet_in_campo`,
  `test_due_pet_si_sceglie_quale_o_tutti`, `test_fuori_scontro_raggiunge_i_pet_con_il_padrone`
- **Senza pet da comandare** l'abilità si rifiuta e non costa nulla. — test:
  `test_comandi_pet.py::test_senza_pet_si_rifiuta_e_non_costa`
- Le **evocazioni** non sono pet; un talento con il comportamento «comanda le evocazioni» le aggiunge. — test:
  `test_comandi_pet.py::test_le_evocazioni_non_sono_pet`, `test_un_talento_estende_il_comando_alle_evocazioni`

## Gli eventi concedono anche ai pet (D385, D386)

- Ciò che un **evento del mondo** concede mentre dura vale per tutti gli esemplari **vivi**, pet o no, anche in una
  stalla; un esemplare morto non lo riceve, e lo riceve di nuovo se torna in vita. — test:
  `test_eventi_esemplari.py::test_un_evento_del_mondo_concede_agli_esemplari_vivi`
- Una **passiva concessa** a un esemplare conta sulle sue statistiche, e se ne va quando l'evento finisce. Contano
  anche le passive che il pet ha di suo. — test:
  `test_eventi_esemplari.py::test_una_passiva_concessa_conta_sulle_statistiche_dell_esemplare`
- Ciò che concede un evento **del PG o della sua organizzazione** arriva ai suoi pet solo se lui ha una passiva con il
  comportamento «estende ai pet», e solo ai pet che sono con lui (non affidati). — test:
  `test_eventi_esemplari.py::test_ciò_che_concede_un_evento_del_pg_arriva_al_pet_con_la_passiva`
- La prima volta che una concessione vale per un pet che ha già l'abilità a un grado non inferiore, il pet riceve un
  **insight** come un PG, una volta sola. — test: `test_eventi_esemplari.py::test_l_esemplare_riceve_l_insight_come_un_pg`

## Il legame (D375, D376, D377)

- Ogni pet legato ha un **legame** con il padrone, da 0 a 100: una risorsa come HP e MP. Nasce al **valore di
  partenza** (regola del Master, 50), lo cambiano il Master, le abilità e gli status; sciolto il legame, sparisce. —
  test: `test_famigli_legame.py::test_il_pet_nasce_con_il_legame_e_il_padrone_non_lo_vede`,
  `test_sciolto_il_legame_la_riga_si_toglie`
- Un pet con il legame **sopra la soglia** (regola del Master, 80) **non conta nel controllo**. — test:
  `test_famigli_legame.py::test_sopra_la_soglia_non_conta_nel_controllo`
- **Nemmeno il padrone lo vede**: lo mostrano solo un'abilità che percepisce il legame, il Master che lo rivela, o
  qualcuno che l'ha detto; non l'essere padrone, non i compagni, non Analisi. Anche in scontro. — test:
  `test_famigli_legame.py::test_lo_mostrano_il_master_e_percepire_non_l_essere_padrone`,
  `test_in_scontro_il_padrone_non_vede_il_legame_del_pet`

## Dalla scheda di prima

- Ogni famiglio scritto sulla scheda è diventato un esemplare legato al PG: la specie per nome (o alias) del bestiario, altrimenti un abbozzo; le abilità per nome fra quelle del catalogo, altrimenti abbozzi di skill, con il grado (entro la X) e la percentuale di prima («MAX» = 100); la passiva scritta va nella descrizione dell'esemplare («Passiva: …»). Un famiglio senza nome né specie si salta (D349). — test: `test_d344_d350.py::test_revisione_0074_converte_i_famigli_e_torna_indietro`
- Tornando indietro i famigli ritornano sulla scheda dagli esemplari legati (D349). — test: `test_d344_d350.py::test_revisione_0074_converte_i_famigli_e_torna_indietro`
