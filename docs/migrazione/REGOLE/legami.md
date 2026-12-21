# Legami

Le regole della mappa dei legami e degli incontri così come valgono oggi (revisione 0146). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 5847–5850 in [scelte](../scelte/5847_gli_incontri_fra_pg_e_png.md).

Fuori da questo file: che cosa un PG sa di un PNG (vita, livello, nomi) → la visione, [STUDIO_VISIONE.md](../STUDIO_VISIONE.md); la reputazione → [reputazione](reputazione.md).

## I legami

- **Un legame è di chi lo prova**: lo vedono chi l'ha scritto e il Master, che lo può rivelare a dei PG scelti (D370). — test: `test_legami.py::test_master_vede_tutto_giocatore_solo_il_visibile`
- Il giocatore scrive legami verso ogni PG, i PNG che il suo PG conosce e le persone che ha scritto lui. Conosce un PNG se compare in un legame che vede o se l'ha incontrato (D586). — test: `test_d586.py::test_d586_chi_l_ha_incontrato_puo_scrivere_il_legame`

## Gli incontri

- **Un PNG incontrato compare da solo nei Legami del PG**, senza frecce: il legame lo scrive il giocatore, se vuole (D556, D586). — test: `test_d586.py::test_d586_lo_stesso_scontro_e_un_incontro_per_chi_c_e`
- È un incontro essere nello stesso scontro, anche entrandoci dopo (D586). — test: `test_d586.py::test_d586_chi_entra_dopo_incontra_anche_lui`
- È un incontro aver usato qualcosa l'uno sull'altro, anche fuori da uno scontro, nei due versi. Una stima non conta (D586). — test: `test_d586.py::test_d586_un_gesto_fuori_dallo_scontro_nei_due_versi`
- È un incontro la presentazione del Master, «Presenta». Il Master toglie anche un incontro segnato per sbaglio; i legami già scritti restano (D586). — test: `test_d586.py::test_d586_il_master_presenta_e_toglie`
- **Un PNG nascosto non è incontrato** finché il PG non lo scopre (D586). Se lo scopre durante lo scontro, l'incontro si segna all'azione dopo. — test: `test_d586.py::test_d586_un_png_nascosto_si_incontra_quando_lo_si_scopre`
- **Incontrare non è sapere**: l'incontro non rivela nulla del PNG. Se il PG non ne conosce il nome, nella mappa è «????» (D586, D508). — test: `test_d586.py::test_d586_incontrare_non_rivela_nulla`
- Chi ha incontrato chi lo vede e lo cambia solo il Master (D586). — test: `test_d586.py::test_d586_gli_incontri_sono_solo_del_master`

## Le personalità di un PNG

Le scelte di D589-T sono confermate dall'autore (21/12).

- **Un PNG può avere più personalità, e sulla mappa sono persone diverse** anche per chi le ha incontrate tutte: il programma non suggerisce nulla (D589). — test: `test_d589_personalita.py::test_d590_due_persone_finche_non_lo_si_sa_e_poi_una_sola`
- **Della personalità**: nome, aspetto, legami, incontri, organizzazione, rango, reputazione. **In comune**: corpo, statistiche, livello, abilità, oggetti, memoria (D590). — test: `test_d589_personalita.py::test_d590_il_corpo_e_uno_e_l_identita_no`
- Ciò che un'organizzazione concede a una personalità lo riceve il corpo (D589-T). — test: `test_d589_personalita.py::test_d590_l_organizzazione_e_della_personalita_e_ciò_che_concede_del_corpo`
- **In scena ce n'è una alla volta**, scelta dal Master: si incontra quella (D590). — test: `test_d589_personalita.py::test_d590_nello_scontro_si_incontra_la_personalita_in_scena`
- Farla entrare in uno scontro o farla agire la mette in scena (D589-T). — test: `test_d589_personalita.py::test_d590_il_gesto_del_master_mette_in_scena`
- Chi gioca può agire solo su chi è in scena (D589-T). — test: `test_d589_personalita.py::test_d590_il_giocatore_ha_davanti_solo_chi_e_in_scena`
- Se cambia a metà scontro, chi guardava tiene il ricordo di quella di prima (D590, D589-T). — test: `test_d589_personalita.py::test_d590_cambiare_personalita_a_meta_scontro`
- Ciò che si sa di una non si sa dell'altra (D590, D589-T). — test: `test_d589_personalita.py::test_d590_ciò_che_si_sa_di_una_non_si_sa_dell_altra`
- **La rivelazione vale per ogni PG separatamente**: sulla sua mappa le due si uniscono, con i legami di tutte e due (D590). — test: `test_d589_personalita.py::test_d590_due_persone_finche_non_lo_si_sa_e_poi_una_sola`
- Un PNG che c'è già può diventare la personalità di un altro, e tornare a sé com'era; non durante uno scontro in corso (D589-T). — test: `test_d589_personalita.py::test_d589_unire_e_separare_ridanno_a_ognuno_il_suo`
- Vale solo per i PNG (D590).

## Da sapere

- La mappa mostra il presente: il nome che il PG conosce adesso. Quello di allora resta in «Che cosa ricordi» → [ricordi](ricordi.md) (D588, D588-T).
- Gli incontri si contano da quando il programma li registra: quelli delle sessioni passate li aggiunge il Master con «Presenta».
- «Annulla» di uno scontro non toglie gli incontri nati nell'azione annullata: li toglie il Master (scelta 5849).
