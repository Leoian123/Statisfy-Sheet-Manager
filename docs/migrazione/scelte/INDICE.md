# Scelte tecniche: indice

Le scelte di costruzione prese da chi implementa (D31): nessuna cambia ciò che succede al tavolo. Fino al 15/12/2026
stavano tutte in fondo a [DECISIONI_TECNICHE.md](../DECISIONI_TECNICHE.md); il giro /rime del 15/12 le ha divise in
un file per blocco, senza cambiare una parola (D568). I numeri non cambiano: codice e documenti li
citano.

## Come si scrive una scelta nuova (D568)

- **Un lavoro, un blocco, un file.** Prendi il primo blocco libero dopo l'ultimo di questa tabella (oggi dopo
  6156: il prossimo comincia da 6157), crea `NNNN_tema.md` con l'intestazione dei file accanto, e aggiungi
  la sua riga qui sotto. Lavori in parallelo prendono blocchi diversi.
- **Una scelta, una riga** (CLAUDE.md §3): che cosa si è scelto e perché, in parole non tecniche. Il dettaglio sta nel
  commit e nel codice, non qui.
- **Non si cancella.** Una scelta superata resta nel suo file con il rimando a ciò che la supera.
- **Si controlla.** `python -m scripts.coerenza_base` (da `backend/`) trova numeri doppi e rimandi rotti.

**Numerazione storica.** Fino a 272 i numeri sono consecutivi. Dai lavori fatti in parallelo in poi ogni lavoro ha il
suo blocco: 300 editor del catalogo, 400 passo 7d, 500 correzioni dell'audit, 600 passo 8, 700 passo 9, 800 passo 10,
900 passo 11. I numeri dentro un blocco possono lasciare buchi e non si rinumerano.

## I blocchi

L'intervallo è quello dei numeri scritti davvero; l'intestazione di un file può dire un intervallo diverso (per
esempio il file 5820 contiene anche le scelte di D541 e D542, 5823–5832).

| Numeri | Scelte | Tema | File |
|---|---|---|---|
| 1–426 | 320 | le prime scelte (1–499) | [0001_le_prime_scelte.md](0001_le_prime_scelte.md) |
| 500–926 | 113 | Correzioni dopo l'audit «entità, non stringhe» dei passi 7a–7d (500–516) | [0500_correzioni_dopo_l_audit_entita_non.md](0500_correzioni_dopo_l_audit_entita_non.md) |
| 1000–1015 | 16 | Risposte del 25/11 (D61–D82) | [1000_risposte_del_25_11.md](1000_risposte_del_25_11.md) |
| 1100–1143 | 44 | Parte B: istanze multiple, grado nella sfera, potenza dei miracoli, ricariche lunghe (D61–D64, D67, D73) | [1100_parte_b_istanze_multiple_grado_nella.md](1100_parte_b_istanze_multiple_grado_nella.md) |
| 1200–1207 | 8 | D68 — Il Bestiario propone livello e rarità all'incontro (1200–1207) | [1200_d68_il_bestiario_propone_livello_e.md](1200_d68_il_bestiario_propone_livello_e.md) |
| 1300–1322 | 23 | D81: istanza personale delle abilità concesse e status come fonte (1300–1322) | [1300_d81_istanza_personale_delle_abilita_concesse.md](1300_d81_istanza_personale_delle_abilita_concesse.md) |
| 1400–1426 | 27 | D88, D89, D90: insight, prestito e blocco, consegne degli status (1400–1426) | [1400_d88_d89_d90_insight_prestito_e.md](1400_d88_d89_d90_insight_prestito_e.md) |
| 1500–1523 | 24 | D84, D86: passive degli antenati e ricarica dell'abilità (1500–1523) | [1500_d84_d86_passive_degli_antenati_e.md](1500_d84_d86_passive_degli_antenati_e.md) |
| 1600–1613 | 14 | D83: le fonti non hanno flag, «Incantatore» è una passiva (1600–1613) | [1600_d83_le_fonti_non_hanno_flag.md](1600_d83_le_fonti_non_hanno_flag.md) |
| 1700–1731 | 32 | D99 (schema) e D100: più genitori, fusione dei nodi, passive sotto il loro nodo (1700–1731) | [1700_d99_e_d100_piu_genitori_fusione.md](1700_d99_e_d100_piu_genitori_fusione.md) |
| 1800–1819 | 20 | D91–D95: insight in tutti i versi, progresso oltre X, riapprendere, insight una volta (1800–1819) | [1800_d91_d95_insight_in_tutti_i.md](1800_d91_d95_insight_in_tutti_i.md) |
| 1900–1917 | 18 | D96, D97, D98: ricarica dal primo uso, ricarica che resta, specializzazioni e usi (1900–1917) | [1900_d96_d97_d98_ricarica_dal_primo.md](1900_d96_d97_d98_ricarica_dal_primo.md) |
| 1950–1958 | 9 | Integrazione di D91–D98 con la fusione dei nodi (1950–1958) | [1950_integrazione_di_d91_d98_con_la.md](1950_integrazione_di_d91_d98_con_la.md) |
| 2000–2013 | 14 | D101, D103: eccesso oltre X uno a uno, istanze tenute separate (2000–2013) | [2000_d101_d103_eccesso_oltre_x_uno.md](2000_d101_d103_eccesso_oltre_x_uno.md) |
| 2050–2057 | 8 | D102, D104: occasione di una vincolata, usi calcolati sul momento (2050–2057) | [2050_d102_d104_occasione_di_una_vincolata.md](2050_d102_d104_occasione_di_una_vincolata.md) |
| 2100–2133 | 34 | D105, D106: specializzazioni e passive generali (2100–2149) | [2100_d105_d106_specializzazioni_e_passive_generali.md](2100_d105_d106_specializzazioni_e_passive_generali.md) |
| 2200–2228 | 29 | D107: contrazione dei dati scritti prima del catalogo (2200–2249) | [2200_d107_contrazione_dei_dati_scritti_prima.md](2200_d107_contrazione_dei_dati_scritti_prima.md) |
| 2300–2414 | 96 | D112: ogni variazione è un'abilità concessa da una fonte (2300–2419) | [2300_d112_ogni_variazione_e_un_abilita.md](2300_d112_ogni_variazione_e_un_abilita.md) |
| 2500–2634 | 112 | D113–D122 (2500–2649) | [2500_d113_d122.md](2500_d113_d122.md) |
| 2700– (in archivio) | 0 | D123–D132 (2700–2849) | [2700_d123_d132.md](2700_d123_d132.md) |
| 3200–3205 | 6 | D171–D180: le risposte sugli oggetti (3200–3219) | [3200_d171_d180_le_risposte_sugli_oggetti.md](3200_d171_d180_le_risposte_sugli_oggetti.md) |
| 3300–3307 | 8 | Pacchetto A del motore: D69, D86, D4, D41, D131 (3300–3349) | [3300_pacchetto_a_del_motore_d69_d86.md](3300_pacchetto_a_del_motore_d69_d86.md) |
| 3350–3392 | 13 | Pacchetto B (flussi): tempo per ogni portatore, incantesimo fra le richieste, ogni voce del catalogo, varianti come fonti, carica sull'istanza (3350–3449) | [3350_pacchetto_b_tempo_per_ogni_portatore.md](3350_pacchetto_b_tempo_per_ogni_portatore.md) |
| 3450–3481 | 13 | Pacchetto C: smettere, insieme e portata, statistica nella formula, scatti delle passive, varianti dei miracoli (3450–3499) | [3450_pacchetto_c_smettere_insieme_e_portata.md](3450_pacchetto_c_smettere_insieme_e_portata.md) |
| 3500–3642 | 32 | Pacchetto D: tutte le passive fuori dagli scontri, l'immunità che toglie, le cariche copia per copia, la statistica sopra «arma» e «incantesimo» (3500–3549) | [3500_pacchetto_d_tutte_le_passive_fuori.md](3500_pacchetto_d_tutte_le_passive_fuori.md) |
| 3650–3669 | 20 | D224–D228: il nucleo del motore, il gesto unico, le rettifiche (3650–3749) | [3650_d224_d228_il_nucleo_del_motore.md](3650_d224_d228_il_nucleo_del_motore.md) |
| 3750–3762 | 13 | D234–D237: gli esemplari dell'incontro (3750–3849) | [3750_d234_d237_gli_esemplari_dell_incontro.md](3750_d234_d237_gli_esemplari_dell_incontro.md) |
| 3850–3949 | 100 | D244–D284: le missioni (3850–3949) | [3850_d244_d284_le_missioni.md](3850_d244_d284_le_missioni.md) |
| 3950–3980 | 12 | Ottimizzazione TRIZ, giro 2 (3950–3999) | [3950_ottimizzazione_triz_giro_2.md](3950_ottimizzazione_triz_giro_2.md) |
| 4000–4099 | 59 | D289–D328: i regni (4000–4099) | [4000_d289_d328_i_regni.md](4000_d289_d328_i_regni.md) |
| 4100–4123 | 17 | Ottimizzazione, giro 3 (4100–4149) | [4100_ottimizzazione_giro_3.md](4100_ottimizzazione_giro_3.md) |
| 4200–4310 | 51 | D329–D336: una sola entità per le organizzazioni, la reputazione per id (4200–4249) | [4200_d329_d336_una_sola_entita_per.md](4200_d329_d336_una_sola_entita_per.md) |
| 4320–4339 | 20 | D344–D350: specie e famigli, passo 1 (4320–4339) | [4320_d344_d350_specie_e_famigli_passo.md](4320_d344_d350_specie_e_famigli_passo.md) |
| 4400–4408 | 9 | Inserimento dei dati: piano A–E dello studio (4400–4449) | [4400_inserimento_dei_dati_piano_ae_dello.md](4400_inserimento_dei_dati_piano_ae_dello.md) |
| 4450–4456 | 7 | Ottimizzazione, giro 5: la memoria del catalogo (4450–4459) | [4450_ottimizzazione_giro_5_la_memoria_del.md](4450_ottimizzazione_giro_5_la_memoria_del.md) |
| 4500–4513 | 14 | D355: import ed export JSON del catalogo (4500–4513) | [4500_d355_import_ed_export_json_del.md](4500_d355_import_ed_export_json_del.md) |
| 4550–4566 | 17 | D358–D359: un innesco solo, il party sciolto si archivia (4550–4569) | [4550_d358_d359_un_innesco_solo_il.md](4550_d358_d359_un_innesco_solo_il.md) |
| 4600–4608 | 9 | D361–D364, D366: una maledizione sola, maledizioni di PNG ed esemplari, il controllo con l'Autorità, il nome del pet (4600–4619) | [4600_d361_d364_d366_una_maledizione_sola.md](4600_d361_d364_d366_una_maledizione_sola.md) |
| 4650–4664 | 15 | D356: gli status nelle meccaniche per id, lo status abbozzo creato dall'editor delle meccaniche (4650–4669) | [4650_d356_gli_status_nelle_meccaniche_per.md](4650_d356_gli_status_nelle_meccaniche_per.md) |
| 4700–4708 | 9 | D357, D360: la Forgia chiede solo il nome, l'elenco «Da completare» (4700–4709) | [4700_d357_d360_la_forgia_chiede_solo.md](4700_d357_d360_la_forgia_chiede_solo.md) |
| 4750–4758 | 9 | D367: la memoria del catalogo fra le richieste (4750–4759) | [4750_d367_la_memoria_del_catalogo_fra.md](4750_d367_la_memoria_del_catalogo_fra.md) |
| 4800–4803 | 4 | Giro 6 di TRIZ e prove al tavolo della notte del 02–03/12 (scelte 4800–4803) | [4800_giro_6_di_triz_e_prove.md](4800_giro_6_di_triz_e_prove.md) |
| 4850–4867 | 18 | D368: le etichette sono voci del catalogo, l'editor delle meccaniche sceglie ogni voce per id (4850–4899) | [4850_d368_le_etichette_sono_voci_del.md](4850_d368_le_etichette_sono_voci_del.md) |
| 4900–4905 | 6 | D369: i dadi del tavolo dei giocatori (4900–4909) | [4900_d369_i_dadi_del_tavolo_dei.md](4900_d369_i_dadi_del_tavolo_dei.md) |
| 4910–4913 | 4 | D370: un legame è di chi lo prova (4910–4914) | [4910_d370_un_legame_e_di_chi.md](4910_d370_un_legame_e_di_chi.md) |
| 4920–4927 | 8 | D354, D371: la visione, passo 1 — il pezzo (4920–4927) | [4920_d354_d371_la_visione_passo_1.md](4920_d354_d371_la_visione_passo_1.md) |
| 4930–4939 | 10 | D354, D371: la visione, passo 2 — scontro e gesto (4930–4939) | [4930_d354_d371_la_visione_passo_2.md](4930_d354_d371_la_visione_passo_2.md) |
| 4940–4947 | 8 | D354, D372: la visione, passo 3 — percepire, celare, Analisi (4940–4949) | [4940_d354_d372_la_visione_passo_3.md](4940_d354_d372_la_visione_passo_3.md) |
| 4950–4957 | 8 | D354, D373: la visione, passo 4 — legami, missioni, regni (4950–4959) | [4950_d354_d373_la_visione_passo_4.md](4950_d354_d373_la_visione_passo_4.md) |
| 4960–4964 | 5 | D354, D374: la visione, passo 5 — l'interfaccia del Master (4960–4969) | [4960_d354_d374_la_visione_passo_5.md](4960_d354_d374_la_visione_passo_5.md) |
| 4970–4977 | 8 | D375, D376: i famigli, passo 2 — il pet in campo e la morte (4970–4979) | [4970_d375_d376_i_famigli_passo_2.md](4970_d375_d376_i_famigli_passo_2.md) |
| 4980–4986 | 7 | D375, D376: i famigli, passo 2 — le stalle (4980–4989) | [4980_d375_d376_i_famigli_passo_2.md](4980_d375_d376_i_famigli_passo_2.md) |
| 4990–4997 | 8 | D375, D377: i famigli, passo 2 — il legame (4990–4999) | [4990_d375_d377_i_famigli_passo_2.md](4990_d375_d377_i_famigli_passo_2.md) |
| 5000–5006 | 7 | D351, D378: le abilità di comando (5000–5009) | [5000_d351_d378_le_abilita_di_comando.md](5000_d351_d378_le_abilita_di_comando.md) |
| 5010–5019 | 10 | D380: il calendario, passo 1 — i calendari come dato (5010–5019) | [5010_d380_il_calendario_passo_1_i.md](5010_d380_il_calendario_passo_1_i.md) |
| 5020–5096 | 64 | D382: il calendario, passo 2 — la lettura unica e la visione dei fatti nel tempo (5020–5029) | [5020_d382_il_calendario_passo_2_la.md](5020_d382_il_calendario_passo_2_la.md) |
| 5100–5105 | 6 | D381, D390: le routine, passo R-1 — il modello, l'approvazione, quando si fa (5100–5109) | [5100_d381_d390_le_routine_passo_r.md](5100_d381_d390_le_routine_passo_r.md) |
| 5110–5121 | 12 | D391: il backlash dai dati (5110–5121) | [5110_d391_il_backlash_dai_dati.md](5110_d391_il_backlash_dai_dati.md) |
| 5130–5146 | 17 | D395: il Mana sul grado, le fasce e il tetto (5130–5146) | [5130_d395_il_mana_sul_grado_le.md](5130_d395_il_mana_sul_grado_le.md) |
| 5150–5174 | 25 | D396–D400: la teoria come nodo, il Mago, il nucleo magico, la cura che rialza, le abilità degli esemplari (5150–5179) | [5150_d396_d400_la_teoria_come_nodo.md](5150_d396_d400_la_teoria_come_nodo.md) |
| 5200–5228 | 29 | D401–D405: improvvisare, fondere, vedere, consolidare, la variante (5200–5249) | [5200_d401_d405_improvvisare_fondere_vedere_consolidare.md](5200_d401_d405_improvvisare_fondere_vedere_consolidare.md) |
| 5250–5271 | 22 | D406–D409: la serata al tavolo — presenti, contenuto di partenza, chiusura dello scontro, racconto (5250–5279) | [5250_d406_d409_la_serata_al_tavolo.md](5250_d406_d409_la_serata_al_tavolo.md) |
| 5300–5351 | 27 | D410–D415: le ottimizzazioni TRIZ — regole, derivate e rarità come dati, il seme JSON, il piano per l'hosting (5300–5359) | [5300_d410_d415_le_ottimizzazioni_triz_regole.md](5300_d410_d415_le_ottimizzazioni_triz_regole.md) |
| 5360–5390 | 22 | Le prove al tavolo del 5 dicembre: le correzioni e D416–D425 (5360–5399) | [5360_le_prove_al_tavolo_del_5.md](5360_le_prove_al_tavolo_del_5.md) |
| 5400–5419 | 13 | La creazione semplice delle voci del catalogo: D426–D427 (5400–5419) | [5400_la_creazione_semplice_delle_voci_del.md](5400_la_creazione_semplice_delle_voci_del.md) |
| 5420–5459 | 29 | Le risposte del 5 dicembre: D428–D445 (5420–5459) | [5420_le_risposte_del_5_dicembre_d428.md](5420_le_risposte_del_5_dicembre_d428.md) |
| 5460–5499 | 32 | Le risposte del 5 dicembre, blocco 2: D446–D450 (5460–5499) | [5460_le_risposte_del_5_dicembre_blocco.md](5460_le_risposte_del_5_dicembre_blocco.md) |
| 5500–5519 | 7 | Le risposte del 5 dicembre, blocco 3 — il motore: D451–D454 (5500–5519) | [5500_le_risposte_del_5_dicembre_blocco.md](5500_le_risposte_del_5_dicembre_blocco.md) |
| 5520–5540 | 18 | Le risposte del 5 dicembre, blocco 3 — gli oggetti: D455–D460 (5520–5549) | [5520_le_risposte_del_5_dicembre_blocco.md](5520_le_risposte_del_5_dicembre_blocco.md) |
| 5550–5569 | 17 | Le risposte del 5 dicembre, blocco 3 — le costanti come dati: D461–D463 (5550–5569) | [5550_le_risposte_del_5_dicembre_blocco.md](5550_le_risposte_del_5_dicembre_blocco.md) |
| 5570–5593 | 24 | Le risposte del 5 dicembre, blocco 3 — il catalogo: D464–D467 (5570–5599) | [5570_le_risposte_del_5_dicembre_blocco.md](5570_le_risposte_del_5_dicembre_blocco.md) |
| 5600–5640 | 41 | Il tempo asincrono, il primo passo: D468–D474 (5600–5649) | [5600_il_tempo_asincrono_il_primo_passo.md](5600_il_tempo_asincrono_il_primo_passo.md) |
| 5650–5681 | 35 | Dopo il blocco 3 e dopo il blocco 4: D475–D485 (5650–5699) | [5650_dopo_il_blocco_3_e_dopo.md](5650_dopo_il_blocco_3_e_dopo.md) |
| 5700–5706 | 7 | La scelta della classe e l'anteprima della creazione: D486 (5700–5719) | [5700_la_scelta_della_classe_e_l.md](5700_la_scelta_della_classe_e_l.md) |
| 5720–5732 | 13 | Si entra con un link d'invito: D487 (5720–5739) | [5720_si_entra_con_un_link_d.md](5720_si_entra_con_un_link_d.md) |
| 5740–5758 | 19 | L'accesso ai regni, la carta del regno e gli avvisi per le combinazioni: D489, D490 (5740–5759) | [5740_l_accesso_ai_regni_la_carta.md](5740_l_accesso_ai_regni_la_carta.md) |
| 5760–5773 | 14 | Il regno nascosto nella visione: D489, risposte del 7 dicembre (5760–5779) | [5760_il_regno_nascosto_nella_visione_d489.md](5760_il_regno_nascosto_nella_visione_d489.md) |
| 5780–5792 | 13 | Le risposte del 10 dicembre: D521 (5780–5799) | [5780_le_risposte_del_10_dicembre_d521.md](5780_le_risposte_del_10_dicembre_d521.md) |
| 5800–5802 | 3 | Il nucleo non importa il dominio (ramo maintenance, 12/12) (5800–5819) | [5800_il_nucleo_non_importa_il_dominio.md](5800_il_nucleo_non_importa_il_dominio.md) |
| 5820–5832 | 13 | I fatti di un PG al suo presente (D540, 13/12) (5820–5829) | [5820_i_fatti_di_un_pg_al.md](5820_i_fatti_di_un_pg_al.md) |
| 5833–5835 | 3 | La pagina dello scontro, i bersagli dal nucleo e il riconoscimento del combattente (17–18/12) (5833–5835) | [5833_la_pagina_dello_scontro_i_bersagli.md](5833_la_pagina_dello_scontro_i_bersagli.md) |
| 5840–5846 | 7 | Il seme delle istantanee (D561, 14/12) (5840–5846) | [5840_il_seme_delle_istantanee.md](5840_il_seme_delle_istantanee.md) |
| 5847–5850 | 4 | Gli incontri fra PG e PNG (D586, 20/12) (5847–5850) | [5847_gli_incontri_fra_pg_e_png.md](5847_gli_incontri_fra_pg_e_png.md) |
| 5851–5854 | 4 | I ricordi e il passato che resta com'era (D587, D588, 20/12) (5851–5854) | [5851_i_ricordi.md](5851_i_ricordi.md) |
| 5855–5858 | 4 | Le personalità di un PNG (D589, D590, 20/12) (5855–5858) | [5855_le_personalita.md](5855_le_personalita.md) |
| 5859–5862 | 4 | Raccontare, permessi e archivi (D591–D593, 20/12) (5859–5862) | [5859_i_racconti.md](5859_i_racconti.md) |
| 5863–5866 | 4 | I luoghi e il sapere che qualcosa c'è (D595, D596, 20/12) (5863–5866) | [5863_i_luoghi.md](5863_i_luoghi.md) |
| 5867–5878 | 12 | Il registro dei movimenti (D609, D614, 21/12) (5867–5878) | [5867_il_registro_dei_movimenti.md](5867_il_registro_dei_movimenti.md) |
| 5879–5888 | 10 | Pagare in monete (D615, 21/12) (5879–5888) | [5879_pagare_in_monete.md](5879_pagare_in_monete.md) |
| 5889–5900 | 12 | Il prezzo e lo scambio (D616–D619, 22/12) (5889–5900) | [5889_il_prezzo_e_lo_scambio.md](5889_il_prezzo_e_lo_scambio.md) |
| 5901–5910 | 10 | Annullare, il cambio di valuta e la sezione Economia (D620–D623, 22/12) (5901–5910) | [5901_annullare_e_cambiare_valuta.md](5901_annullare_e_cambiare_valuta.md) |
| 5911–5918 | 8 | I pagamenti a scadenza e la cassa (D624–D627, 22/12) (5911–5918) | [5911_i_pagamenti_a_scadenza.md](5911_i_pagamenti_a_scadenza.md) |
| 5919–5928 | 10 | Il mercato che si muove (D628–D631, 22/12) (5919–5928) | [5919_il_mercato_che_si_muove.md](5919_il_mercato_che_si_muove.md) |
| 5929–5940 | 12 | Il guadagno e le passive del mercante (D632–D636, 22/12) (5929–5940) | [5929_il_guadagno.md](5929_il_guadagno.md) |
| 5941–5943 | 3 | La pressione in valore e gli arretrati (D637–D638, 22/12) (5941–5943) | [5941_la_pressione_in_valore.md](5941_la_pressione_in_valore.md) |
| 5944–5945 | 2 | I luoghi collegati (D639, 22/12) (5944–5945) | [5944_i_luoghi_collegati.md](5944_i_luoghi_collegati.md) |
| 5946 | 1 | La conservazione in «verifica» (D609, 22/12) (5946) | [5946_la_conservazione_in_verifica.md](5946_la_conservazione_in_verifica.md) |
| 5947–5950 | 4 | Gli eventi e i luoghi (D641, 22/12) (5947–5950) | [5947_gli_eventi_e_i_luoghi.md](5947_gli_eventi_e_i_luoghi.md) |
| 5951–5954 | 4 | Le mancanze dell'interfaccia dell'economia (A011, 22/12) (5951–5954) | [5951_le_mancanze_dell_interfaccia_dell_economia.md](5951_le_mancanze_dell_interfaccia_dell_economia.md) |
| 5955 | 1 | La vista Mondo più veloce (22/12) (5955) | [5955_la_vista_mondo_piu_veloce.md](5955_la_vista_mondo_piu_veloce.md) |
| 5956 | 1 | L'elenco degli eventi più veloce (22/12) (5956) | [5956_l_elenco_degli_eventi_piu_veloce.md](5956_l_elenco_degli_eventi_piu_veloce.md) |
| 5957 | 1 | La stima con critici e blocchi (25/12) (5957) | [5957_la_stima_con_critici_e_blocchi.md](5957_la_stima_con_critici_e_blocchi.md) |
| 5958–5960 | 3 | Gli attacchi per turno (25/12) (5958–5960) | [5958_gli_attacchi_per_turno.md](5958_gli_attacchi_per_turno.md) |
| 5961 | 1 | Il bersaglio che cade a metà di un'abilità (26/12) (5961) | [5961_il_bersaglio_che_cade_a_meta.md](5961_il_bersaglio_che_cade_a_meta.md) |
| 5962–5968 | 7 | Le opere e i requisiti che vietano (D682, D649) (5962–5968) | [5962_le_opere.md](5962_le_opere.md) |
| 5969–5980 | 12 | Il lavoro dell'artigiano (D686-T) (5969–5980) | [5969_il_lavoro_dell_artigiano.md](5969_il_lavoro_dell_artigiano.md) |
| 5981–5983 | 3 | La scala delle qualità (D687) (5981–5983) | [5981_la_scala_delle_qualita.md](5981_la_scala_delle_qualita.md) |
| 5984–5989 | 6 | Ricette e ciò che si sa fare (D688) (5984–5989) | [5984_ricette_e_conoscenza.md](5984_ricette_e_conoscenza.md) |
| 5990–5994 | 5 | Le esenzioni dai requisiti (D649) (5990–5994) | [5990_esenzioni_dai_requisiti.md](5990_esenzioni_dai_requisiti.md) |
| 5995–5999 | 5 | Un'opera al posto della sua base (D683) (5995–5999) | [5995_opere_al_posto_della_base.md](5995_opere_al_posto_della_base.md) |
| 6000–6004 | 5 | Le richieste dell'artigiano e le ricette nelle offerte (D691) (6000–6004) | [6000_richieste_dell_artigiano.md](6000_richieste_dell_artigiano.md) |
| 6005–6009 | 5 | Le schermate del crafting (6005–6009) | [6005_le_schermate_del_crafting.md](6005_le_schermate_del_crafting.md) |
| 6010–6012 | 3 | Le voci nuove nella proposta di un artigiano (D692) (6010–6012) | [6010_voci_nuove_nella_proposta.md](6010_voci_nuove_nella_proposta.md) |
| 6013–6018 | 6 | Le schermate delle routine (6013–6018) | [6013_le_schermate_delle_routine.md](6013_le_schermate_delle_routine.md) |
| 6019–6020 | 2 | Le abilità senza meccanica nelle routine (D693) (6019–6020) | [6019_abilita_senza_meccanica_nelle_routine.md](6019_abilita_senza_meccanica_nelle_routine.md) |
| 6021–6022 | 2 | Quanto fa un oggetto quando lo si usa (D694) (6021–6022) | [6021_quanto_fa_quando_si_usa.md](6021_quanto_fa_quando_si_usa.md) |
| 6023–6025 | 3 | L'esito delle routine nel calendario (D695) (6023–6025) | [6023_esito_delle_routine.md](6023_esito_delle_routine.md) |
| 6026–6029 | 4 | La maestria in una promessa (6026–6029) | [6026_la_maestria_in_una_promessa.md](6026_la_maestria_in_una_promessa.md) |
| 6030–6032 | 3 | Il manuale che finisce (D699) (6030–6032) | [6030_il_manuale_che_finisce.md](6030_il_manuale_che_finisce.md) |
| 6033–6035 | 3 | I contenuti di partenza del crafting (6033–6035) | [6033_i_contenuti_di_partenza.md](6033_i_contenuti_di_partenza.md) |
| 6036–6038 | 3 | Gli esempi del crafting in un gioco che c'è già (6036–6038) | [6036_gli_esempi_in_un_gioco_che_c_e_gia.md](6036_gli_esempi_in_un_gioco_che_c_e_gia.md) |
| 6039–6041 | 3 | Quanto si capisce di un libro (D702) (6039–6041) | [6039_quanto_si_capisce_di_un_libro.md](6039_quanto_si_capisce_di_un_libro.md) |
| 6042–6048 | 7 | Le trappole nei libri, e chi cade (D703) (6042–6048) | [6042_le_trappole_nei_libri.md](6042_le_trappole_nei_libri.md) |
| 6049–6052 | 4 | Attrezzi, bottega e materiali (D704, D705) (6049–6052) | [6049_attrezzi_bottega_e_materiali.md](6049_attrezzi_bottega_e_materiali.md) |
| 6053–6060 | 8 | Le prede nelle routine (D706, D707) (6053–6060) | [6053_le_prede_nelle_routine.md](6053_le_prede_nelle_routine.md) |
| 6061–6063 | 3 | L'ambizione è una stima (D708) (6061–6063) | [6061_l_ambizione_e_una_stima.md](6061_l_ambizione_e_una_stima.md) |
| 6064–6065 | 2 | La crescita lavorando (D712) (6064–6065) | [6064_la_crescita_lavorando.md](6064_la_crescita_lavorando.md) |
| 6066–6072 | 7 | Branchi, pet e compagni a caccia (D710, D711) (6066–6072) | [6066_branchi_pet_e_compagni.md](6066_branchi_pet_e_compagni.md) |
| 6073–6078 | 6 | Gli status su una copia (D714) (6073–6078) | [6073_status_su_una_copia.md](6073_status_su_una_copia.md) |
| 6079–6085 | 7 | La copia porta status (D715) (6079–6085) | [6079_la_copia_porta_status.md](6079_la_copia_porta_status.md) |
| 6086–6096 | 11 | Usura, riparazione e raccolta (D716) (6086–6096) | [6086_usura_riparazione_e_raccolta.md](6086_usura_riparazione_e_raccolta.md) |
| 6097–6102 | 6 | Scoprire le routine (D717) (6097–6102) | [6097_scoprire_le_routine.md](6097_scoprire_le_routine.md) |
| 6103–6111 | 9 | Smontare e le versioni di una ricetta (D718) (6103–6111) | [6103_smontare_e_versioni.md](6103_smontare_e_versioni.md) |
| 6112–6117 | 6 | Studiare al tavolo (D719) (6112–6117) | [6112_studiare_al_tavolo.md](6112_studiare_al_tavolo.md) |
| 6118–6120 | 3 | La paga di un lavoro (D720) (6118–6120) | [6118_la_paga_di_un_lavoro.md](6118_la_paga_di_un_lavoro.md) |
| 6121–6123 | 3 | Si dona, non si vende (D721) (6121–6123) | [6121_si_dona_non_si_vende.md](6121_si_dona_non_si_vende.md) |
| 6124–6126 | 3 | Un oggetto lega chi lo ha (D722) (6124–6126) | [6124_lega_chi_lo_ha.md](6124_lega_chi_lo_ha.md) |
| 6127–6130 | 4 | Gli influssi (D723) (6127–6130) | [6127_gli_influssi.md](6127_gli_influssi.md) |
| 6131–6132 | 2 | Le etichette di chi entra in scontro (D477) (6131–6132) | [6131_etichette_in_scontro.md](6131_etichette_in_scontro.md) |
| 6133–6139 | 7 | I materiali che reagiscono (D724) (6133–6139) | [6133_materiali_che_reagiscono.md](6133_materiali_che_reagiscono.md) |
| 6140–6141 | 2 | La portata in scontro (D725) (6140–6141) | [6140_portata_in_scontro.md](6140_portata_in_scontro.md) |
| 6142–6145 | 4 | Il limite d'uso degli inneschi (D642) (6142–6145) | [6142_il_limite_d_uso_degli_inneschi.md](6142_il_limite_d_uso_degli_inneschi.md) |
| 6146–6147 | 2 | La soglia di vita attraversata (6146–6147) | [6146_la_soglia_di_vita_attraversata.md](6146_la_soglia_di_vita_attraversata.md) |
| 6148–6153 | 6 | La partenza del server (D726) (6148–6153) | [6148_la_partenza_del_server.md](6148_la_partenza_del_server.md) |
| 6154–6156 | 3 | L'app sul telefono (D727) (6154–6156) | [6154_app_sul_telefono.md](6154_app_sul_telefono.md) |

## I blocchi scritti solo nei file di passo

Questi blocchi hanno la versione lunga in un documento di passo in [archivio/](../archivio/), con il formato
«**N — titolo**». Il registro qui sopra, quando li ripete, è un riassunto.

| Numeri | Scelte | File |
|---|---|---|
| 2300–2319 | 20 | [D112_A.md](../archivio/D112_A.md) |
| 2320–2343 | 24 | [D112_B.md](../archivio/D112_B.md) |
| 2360–2386 | 27 | [D112_C.md](../archivio/D112_C.md) |
| 2390–2399 | 10 | [D112_D.md](../archivio/D112_D.md) |
| 2400–2414 | 15 | [D112_E.md](../archivio/D112_E.md) |
| 2500–2519 | 20 | [D113_A.md](../archivio/D113_A.md) |
| 2520–2539 | 20 | [D113_B.md](../archivio/D113_B.md) |
| 2540–2559 | 20 | [D113_C.md](../archivio/D113_C.md) |
| 2560–2579 | 20 | [D113_D.md](../archivio/D113_D.md) |
| 2600–2634 | 32 | [D120_D122.md](../archivio/D120_D122.md) |
| 2700–2733 | 27 | [D124_D126.md](../archivio/D124_D126.md) |
| 2750–2791 | 20 | [D127_D130.md](../archivio/D127_D130.md) |
| 2800–2830 | 15 | [D131_D132.md](../archivio/D131_D132.md) |
| 2900–2910 | 11 | [D137.md](../archivio/D137.md) |
| 2950–2972 | 14 | [D139_D143.md](../archivio/D139_D143.md) |
| 3000–3006 | 7 | [D145_D151.md](../archivio/D145_D151.md) |
| 3000–3050 | 30 | [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3030–3044 | 15 | [D152.md](../archivio/D152.md) |
| 3060–3073 | 14 | [D153_D158.md](../archivio/D153_D158.md) |
| 3100–3182 | 23 | [OGGETTI_B.md](../archivio/OGGETTI_B.md) |
| 3200–3252 | 19 | [OGGETTI_C.md](../archivio/OGGETTI_C.md) |

## Numeri riusati

Due lavori paralleli hanno usato lo stesso numero per due scelte diverse. I numeri non cambiano: un rimando a uno di
questi numeri dice di quale blocco parla (per esempio «scelta 3001 degli oggetti»).

| Numero | Usato in |
|---|---|
| 3000 | [D145_D151.md](../archivio/D145_D151.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3001 | [D145_D151.md](../archivio/D145_D151.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3002 | [D145_D151.md](../archivio/D145_D151.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3003 | [D145_D151.md](../archivio/D145_D151.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3040 | [D152.md](../archivio/D152.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3041 | [D152.md](../archivio/D152.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3042 | [D152.md](../archivio/D152.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3043 | [D152.md](../archivio/D152.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
| 3044 | [D152.md](../archivio/D152.md), [OGGETTI_A.md](../archivio/OGGETTI_A.md) |
