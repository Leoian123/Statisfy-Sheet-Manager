# Legami

Le regole della mappa dei legami e degli incontri così come valgono oggi (revisione 0144). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 5847–5850 in [scelte](../scelte/5847_gli_incontri_fra_pg_e_png.md).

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

## Da sapere

- Gli incontri si contano da quando il programma li registra: quelli delle sessioni passate li aggiunge il Master con «Presenta».
- «Annulla» di uno scontro non toglie gli incontri nati nell'azione annullata: li toglie il Master (scelta 5849).

## Da fare nel programma

- **Il nome di allora** (D588): oggi un PNG incontrato come «????» prende il nome vero nella mappa appena il PG lo conosce. Anche i registri degli scontri e la cronaca si rileggono con la visione di adesso.
- **Le personalità di un PNG** (D589): oggi un PNG è un nodo solo, e i suoi altri nomi (D508) si leggono insieme.

## Non deciso

- Che cosa appartiene alla personalità e che cosa al PNG (D589).
