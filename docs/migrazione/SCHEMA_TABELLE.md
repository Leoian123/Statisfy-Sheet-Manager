# Tabelle dello schema (generato)

Generato da `backend/scripts/schema_md.py` a partire da `app/models.py`. **Non modificarlo a mano**: dopo una
revisione che cambia lo schema si rigenera (`.venv\Scripts\python -m scripts.schema_md` da `backend/`).
Le spiegazioni sono in [SCHEMA.md](SCHEMA.md).

Tabelle: `abilita`, `abilita_compatibilita`, `abilita_dato`, `abilita_genitore`, `admin_log`, `aggiunta_status`, `ambiente`, `appartenenza`, `avviso_combinazione`, `calendario`, `calendario_era`, `calendario_giorno`, `calendario_luna`, `calendario_mese`, `campaigns`, `categoria_bottino`, `categoria_oggetto`, `categoria_oggetto_genitore`, `categoria_skill`, `characters`, `classe`, `concessione`, `conoscenza`, `conoscenza_riga`, `consegna`, `contatto_tempo`, `contesto`, `costo_medio`, `creatura`, `creatura_istanza`, `derivata`, `devozione`, `dio`, `distanza`, `dominio`, `dono_statistica`, `eccezione_status`, `esemplare_mossa`, `evento_partecipante`, `fascia_reputazione`, `fascia_vita`, `fonte_statistica`, `forge_entries`, `formula`, `formula_termine`, `incantesimo_sfera`, `incantesimo_visto`, `incontro_bottino`, `innesco`, `innesco_mercato`, `innesco_misura`, `insight`, `invito`, `issues`, `istantanea`, `journal_entries`, `lavoro`, `lavoro_forza`, `lavoro_influsso`, `lavoro_pezzo`, `legami`, `libro_aperto`, `libro_aperto_colpo`, `mappa_disposizioni`, `mappa_persone`, `mappa_posizione`, `materiale_richiesto`, `materiale_riga`, `mezzo_viaggio`, `missione`, `missione_allegato`, `missione_condizione`, `missione_finale`, `missione_membro`, `missione_obiettivo`, `missione_offerta`, `missione_offerta_png`, `missione_partecipazione`, `missione_report`, `missione_reputazione`, `missione_ricompensa`, `misura_modificatore`, `modificatore`, `modo_acquisizione`, `movimento`, `novita`, `novita_vista`, `npc_preset`, `npc_spunto`, `npcs`, `offerta`, `offerta_dono`, `offerta_voce`, `oggetto`, `oggetto_categoria`, `oggetto_insegna`, `oggetto_istanza`, `oggetto_parte`, `oggetto_requisito`, `oggetto_slot`, `opera`, `opera_passa`, `opera_pezzo`, `particolarita`, `passaggio`, `passiva_spesa`, `pezzo`, `pezzo_ausiliaria`, `pezzo_effetto`, `pg_abilita`, `pg_classe`, `pg_risorsa`, `pg_statistica`, `pg_talento`, `pg_titolo`, `png_alias`, `png_incontrato`, `portatore`, `porzione`, `possedimento`, `possedimento_mercato`, `possedimento_misura`, `possedimento_posizione`, `preset`, `preset_ambito`, `preset_pezzo`, `pressione`, `pressione_ritocco`, `progetto`, `progetto_pezzo`, `progetto_requisito`, `progetto_versione`, `qualita`, `rango`, `rapporto_razze`, `rarita`, `razza`, `razza_evento`, `regno`, `regno_cambio`, `regno_culto`, `regno_evento`, `regno_mercato`, `regno_popolo`, `regno_relazione`, `regola`, `regola_cambio`, `reputazione`, `reputazione_evento`, `requisito_ingresso`, `revoked_tokens`, `ricarica`, `ricompensa`, `ricordo`, `rientro`, `risorsa`, `risorsa_rigenerazione`, `roll_nodo`, `roll_oggetto`, `roll_requests`, `roll_rettifica`, `roll_talento`, `roll_titolo`, `rolls`, `routine`, `routine_compagno`, `routine_esito`, `routine_esito_bottino`, `routine_esito_preda`, `routine_esito_risorsa`, `routine_esito_uso`, `routine_passo`, `routine_passo_pet`, `scala_reputazione`, `scambio`, `scambio_riga`, `scontri`, `seggio`, `seggio_elettore`, `segreti_legami`, `sessione_presenza`, `sessione_tavolo`, `sfera`, `sfera_compatibilita`, `slot`, `slot_grimorio`, `specie_mossa`, `specie_statistica`, `statistica`, `status`, `status_alla_scadenza`, `status_combinazione`, `status_genitore`, `status_istanza`, `status_istanza_aggiunta`, `status_mostra`, `tabella_nomi`, `talento`, `talento_livello`, `tempo_vissuto`, `terreno_branco`, `terreno_caccia`, `terreno_specie`, `terreno_vinte`, `tickets`, `tipo_legame`, `tipo_possedimento`, `titolo`, `tocco_tempo`, `tratto_scatto`, `users`, `uso_abilita`, `uso_nodo`, `vassallaggio`, `visione`, `voce`, `voce_alias`, `voce_etichetta`, `voce_flag`, `voce_guadagno`.

## `abilita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `sottotipo` | VARCHAR(20) | no |  | → `voce.sottotipo` |
| `dio_id` | INTEGER | sì |  | → `dio.voce_id` |
| `potenza_a` | FLOAT | sì |  |  |
| `potenza_b` | FLOAT | sì |  |  |
| `potenza_c` | FLOAT | sì |  |  |
| `mech` | JSON | sì |  |  |
| `mech_versione` | INTEGER | no | 1 |  |
| `sfera_id` | INTEGER | sì |  | → `sfera.voce_id` |
| `deriva_da_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `categoria_id` | INTEGER | sì |  | → `categoria_skill.voce_id` |
| `livello_lancio` | INTEGER | sì |  |  |
| `efficacia` | INTEGER | sì |  |  |
| `vale_usando_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `variante_di_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `dona_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `dono_possibilita` | FLOAT | sì |  |  |
| `dono_volte` | INTEGER | sì |  |  |
| `dono_statistica_id` | INTEGER | sì |  | → `statistica.voce_id` |
| `dono_minimo` | FLOAT | sì |  |  |
| `costo_dalla_regola` | BOOLEAN | no | 0 |  |
| `ricarica_dalla_regola` | BOOLEAN | no | 0 |  |

- CHECK `ck_abilita_deriva`: `deriva_da_id IS NULL OR deriva_da_id <> voce_id`
- CHECK `ck_abilita_dio`: `(sottotipo = 'miracolo') = (dio_id IS NOT NULL)`
- CHECK `ck_abilita_dona`: `dona_id IS NULL OR (sottotipo = 'passiva' AND dona_id <> voce_id)`
- CHECK `ck_abilita_dono_possibilita`: `dono_possibilita IS NULL OR (dono_possibilita > 0 AND dono_possibilita <= 100)`
- CHECK `ck_abilita_dono_statistica`: `(dono_statistica_id IS NULL) = (dono_minimo IS NULL)`
- CHECK `ck_abilita_dono_volte`: `dono_volte IS NULL OR (dono_volte >= 1 AND vale_usando_id IS NOT NULL)`
- CHECK `ck_abilita_efficacia`: `efficacia IS NULL OR efficacia >= 1`
- CHECK `ck_abilita_influsso`: `dona_id IS NOT NULL OR (dono_possibilita IS NULL AND dono_volte IS NULL AND dono_statistica_id IS NULL)`
- CHECK `ck_abilita_livello_lancio`: `livello_lancio IS NULL OR livello_lancio >= 1`
- CHECK `ck_abilita_mech_versione`: `mech_versione >= 1`
- CHECK `ck_abilita_potenza_c`: `potenza_c IS NULL OR potenza_c >= 0`
- CHECK `ck_abilita_solo_skill`: `sottotipo = 'skill' OR deriva_da_id IS NULL`
- CHECK `ck_abilita_sottotipo`: `sottotipo IN ('incantesimo', 'miracolo', 'skill', 'passiva', 'attiva')`
- CHECK `ck_abilita_vale_usando`: `vale_usando_id IS NULL OR vale_usando_id <> voce_id`
- CHECK `ck_abilita_variante_di`: `variante_di_id IS NULL OR (sottotipo = 'incantesimo' AND variante_di_id <> voce_id)`
- UNIQUE `uq_abilita_sfera_id`: `sfera_id`
- INDEX `ix_abilita_categoria_id`: `categoria_id`
- INDEX `ix_abilita_deriva_da_id`: `deriva_da_id`
- INDEX `ix_abilita_dio_id`: `dio_id`
- INDEX `ix_abilita_dona_id`: `dona_id`
- INDEX `ix_abilita_dono_statistica_id`: `dono_statistica_id`
- INDEX `ix_abilita_rarita_id`: `rarita_id`
- INDEX `ix_abilita_vale_usando_id`: `vale_usando_id`
- INDEX `ix_abilita_variante_di_id`: `variante_di_id`

## `abilita_compatibilita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `altra_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `legame` | VARCHAR(12) | no |  |  |

- CHECK `ck_abilita_compatibilita_due_abilita`: `abilita_id <> altra_id`
- CHECK `ck_abilita_compatibilita_legame`: `legame IN ('gemelle', 'compatibili', 'diverse')`
- INDEX `ix_abilita_compatibilita_altra_id`: `altra_id`

## `abilita_dato`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` ON DELETE CASCADE |
| `comportamento` | VARCHAR(40) | no |  |  |
| `ogni_tipo` | BOOLEAN | no | 0 |  |
| `tipo_danno_sistema` | VARCHAR(8) | sì |  |  |
| `tipo_danno_voce_id` | INTEGER | sì |  | → `voce.id` |
| `statistica_id` | INTEGER | sì |  | → `statistica.voce_id` |
| `status_id` | INTEGER | sì |  | → `status.voce_id` |
| `abilita_indicata_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `campo_visione` | VARCHAR(20) | sì |  |  |
| `grado_visione` | INTEGER | sì |  |  |
| `derivata_id` | INTEGER | sì |  | → `derivata.id` |

- CHECK `ck_abilita_dato_campo_visione`: `campo_visione IS NULL OR campo_visione IN ('', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame', 'routine')`
- CHECK `ck_abilita_dato_grado_visione`: `grado_visione IS NULL OR grado_visione BETWEEN 0 AND 4`
- CHECK `ck_abilita_dato_ogni_tipo`: `ogni_tipo = 0 OR comportamento = 'resistenza'`
- CHECK `ck_abilita_dato_tipo_danno_sistema`: `tipo_danno_sistema IS NULL OR tipo_danno_sistema IN ('fisico', 'magico', 'puro')`
- CHECK `ck_abilita_dato_un_dato`: `(ogni_tipo = 1) + (tipo_danno_sistema IS NOT NULL) + (tipo_danno_voce_id IS NOT NULL) + (statistica_id IS NOT NULL) + (derivata_id IS NOT NULL) + (status_id IS NOT NULL) + (abilita_indicata_id IS NOT NULL) + (campo_visione IS NOT NULL) = 1`
- CHECK `ck_abilita_dato_visione_con_grado`: `(campo_visione IS NULL) = (grado_visione IS NULL)`
- INDEX `ix_abilita_dato_abilita_id`: `abilita_id`

## `abilita_genitore`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` ON DELETE CASCADE |
| `genitore_id` | INTEGER | no |  | PK → `abilita.voce_id` ON DELETE CASCADE |

- CHECK `ck_abilita_genitore_distinti`: `abilita_id <> genitore_id`
- INDEX `ix_abilita_genitore_genitore_id`: `genitore_id`

## `admin_log`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `at` | DATETIME | sì | '' |  |
| `actor` | VARCHAR(100) | no |  |  |
| `action` | VARCHAR(40) | no |  |  |
| `target` | VARCHAR(100) | no |  |  |
| `detail` | VARCHAR(300) | no | '' |  |

## `aggiunta_status`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` ON DELETE CASCADE |
| `status_id` | INTEGER | no |  | → `status.voce_id` ON DELETE CASCADE |
| `aggiunge_status_id` | INTEGER | no |  | → `status.voce_id` ON DELETE CASCADE |
| `valore` | FLOAT | sì |  |  |

- CHECK `ck_aggiunta_status_distinti`: `status_id <> aggiunge_status_id`
- UNIQUE `uq_aggiunta_status_abilita_id_status_id_aggiunge_status_id`: `abilita_id`, `status_id`, `aggiunge_status_id`
- INDEX `ix_aggiunta_status_abilita_id`: `abilita_id`
- INDEX `ix_aggiunta_status_aggiunge_status_id`: `aggiunge_status_id`
- INDEX `ix_aggiunta_status_status_id`: `status_id`

## `ambiente`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `ordine` | INTEGER | no | 0 |  |
| `voce_id` | INTEGER | no |  | PK → `voce.id` |

## `appartenenza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `rango_id` | INTEGER | sì |  | → `rango.id` ON DELETE SET NULL |
| `esclusiva_tipo_id` | INTEGER | sì |  | → `voce.id` |
| `entrato_at` | DATETIME | sì | '' |  |

- UNIQUE `uq_appartenenza_portatore_id_esclusiva_tipo_id`: `portatore_id`, `esclusiva_tipo_id`
- UNIQUE `uq_appartenenza_regno_id_portatore_id`: `regno_id`, `portatore_id`
- INDEX `ix_appartenenza_portatore_id`: `portatore_id`
- INDEX `ix_appartenenza_rango_id`: `rango_id`
- INDEX `ix_appartenenza_regno_id`: `regno_id`

## `avviso_combinazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `voce_id` | INTEGER | no |  | → `voce.id` ON DELETE CASCADE |
| `altra_id` | INTEGER | sì |  | → `voce.id` ON DELETE CASCADE |
| `testo` | TEXT | no |  |  |

- CHECK `ck_avviso_combinazione_combinazione`: `altra_id IS NULL OR altra_id <> voce_id`
- INDEX `ix_avviso_combinazione_altra_id`: `altra_id`
- INDEX `ix_avviso_combinazione_voce_id`: `voce_id`

## `calendario`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `principale` | BOOLEAN | no | 0 |  |
| `rapporto_num` | INTEGER | no | 1 |  |
| `rapporto_den` | INTEGER | no | 1 |  |
| `inizio_anno` | INTEGER | no | 0 |  |
| `inizio_giorno` | INTEGER | no | 0 |  |
| `inizio_secondi` | INTEGER | no | 0 |  |
| `settimana_scarto` | INTEGER | no | 0 |  |

- CHECK `ck_calendario_inizio`: `inizio_anno >= 0 AND inizio_giorno >= 0 AND inizio_secondi >= 0 AND inizio_secondi < 86400`
- CHECK `ck_calendario_rapporto`: `rapporto_num >= 1 AND rapporto_den >= 1`
- CHECK `ck_calendario_settimana_scarto`: `settimana_scarto >= 0`

## `calendario_era`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `calendario_id` | INTEGER | no |  | → `calendario.voce_id` ON DELETE CASCADE |
| `nome` | VARCHAR(80) | no |  |  |
| `dall_anno` | INTEGER | no |  |  |
| `all_anno` | INTEGER | sì |  |  |

- CHECK `ck_calendario_era_anni`: `dall_anno >= 0 AND (all_anno IS NULL OR all_anno > dall_anno)`
- UNIQUE `uq_calendario_era_calendario_id_dall_anno`: `calendario_id`, `dall_anno`
- UNIQUE `uq_calendario_era_calendario_id_nome`: `calendario_id`, `nome`
- INDEX `ix_calendario_era_calendario_id`: `calendario_id`

## `calendario_giorno`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `calendario_id` | INTEGER | no |  | → `calendario.voce_id` ON DELETE CASCADE |
| `ordine` | INTEGER | no |  |  |
| `nome` | VARCHAR(40) | no |  |  |

- CHECK `ck_calendario_giorno_ordine`: `ordine >= 0`
- UNIQUE `uq_calendario_giorno_calendario_id_nome`: `calendario_id`, `nome`
- UNIQUE `uq_calendario_giorno_calendario_id_ordine`: `calendario_id`, `ordine`
- INDEX `ix_calendario_giorno_calendario_id`: `calendario_id`

## `calendario_luna`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `calendario_id` | INTEGER | no |  | → `calendario.voce_id` ON DELETE CASCADE |
| `nome` | VARCHAR(40) | no |  |  |
| `ciclo_giorni` | FLOAT | no |  |  |
| `fase_zero` | FLOAT | no | 0 |  |
| `fasi` | JSON | sì |  |  |

- CHECK `ck_calendario_luna_ciclo`: `ciclo_giorni > 0`
- CHECK `ck_calendario_luna_fase_zero`: `fase_zero >= 0 AND fase_zero < 1`
- UNIQUE `uq_calendario_luna_calendario_id_nome`: `calendario_id`, `nome`
- INDEX `ix_calendario_luna_calendario_id`: `calendario_id`

## `calendario_mese`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `calendario_id` | INTEGER | no |  | → `calendario.voce_id` ON DELETE CASCADE |
| `ordine` | INTEGER | no |  |  |
| `nome` | VARCHAR(40) | no |  |  |
| `giorni` | INTEGER | no |  |  |

- CHECK `ck_calendario_mese_giorni`: `giorni >= 1 AND giorni <= 1000`
- CHECK `ck_calendario_mese_ordine`: `ordine >= 0`
- UNIQUE `uq_calendario_mese_calendario_id_nome`: `calendario_id`, `nome`
- UNIQUE `uq_calendario_mese_calendario_id_ordine`: `calendario_id`, `ordine`
- INDEX `ix_calendario_mese_calendario_id`: `calendario_id`

## `campaigns`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `name` | VARCHAR(200) | no |  |  |
| `mondo` | VARCHAR(120) | sì |  |  |
| `session` | INTEGER | no | 1 |  |
| `master_name` | VARCHAR(100) | no |  |  |
| `ora_gioco` | INTEGER | no | 0 |  |
| `moneta_conto_id` | INTEGER | sì |  | → `oggetto.voce_id` ON DELETE SET NULL |
| `categoria_monete_id` | INTEGER | sì |  | → `categoria_oggetto.voce_id` ON DELETE SET NULL |

## `categoria_bottino`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `ordine` | INTEGER | no | 0 |  |
| `voce_id` | INTEGER | no |  | PK → `voce.id` |

## `categoria_oggetto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |

## `categoria_oggetto_genitore`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `categoria_id` | INTEGER | no |  | PK → `categoria_oggetto.voce_id` ON DELETE CASCADE |
| `genitore_id` | INTEGER | no |  | PK → `categoria_oggetto.voce_id` ON DELETE CASCADE |

- CHECK `ck_categoria_oggetto_genitore_distinti`: `categoria_id <> genitore_id`
- INDEX `ix_categoria_oggetto_genitore_genitore_id`: `genitore_id`

## `categoria_skill`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `primo_grado` | TEXT | sì |  |  |

## `characters`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` |
| `owner_id` | INTEGER | no |  | → `users.id` |
| `name` | VARCHAR(50) | no |  |  |
| `name_key` | VARCHAR(50) | no |  |  |
| `level` | INTEGER | no | 1 |  |
| `exp_pct` | FLOAT | no | 0 |  |
| `regno_di_partenza_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `cittadinanza_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `luogo_di_partenza_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `pvp` | VARCHAR(10) | no | 'Bianco' |  |
| `profile` | JSON | sì |  |  |
| `razza_id` | INTEGER | sì |  | → `razza.voce_id` |
| `combat` | JSON | no |  |  |
| `death` | JSON | sì |  |  |
| `version` | INTEGER | no | 1 |  |

- UNIQUE `uq_characters_portatore_id`: `portatore_id`
- INDEX `ix_characters_cittadinanza_id`: `cittadinanza_id`
- INDEX `ix_characters_luogo_di_partenza_id`: `luogo_di_partenza_id`
- UNIQUE INDEX `ix_characters_name_key`: `name_key`
- INDEX `ix_characters_razza_id`: `razza_id`
- INDEX `ix_characters_regno_di_partenza_id`: `regno_di_partenza_id`

## `classe`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `parent_id` | INTEGER | sì |  | → `classe.voce_id` |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `scelta_creazione` | BOOLEAN | no | 0 |  |
| `ruolo` | VARCHAR(40) | no |  |  |
| `atmosfera` | VARCHAR(200) | no |  |  |
| `adatto_a` | VARCHAR(200) | no |  |  |
| `colore` | VARCHAR(7) | no |  |  |
| `icona` | VARCHAR(20) | no |  |  |

- CHECK `ck_classe_non_se_stessa`: `parent_id IS NULL OR parent_id <> voce_id`
- INDEX `ix_classe_parent_id`: `parent_id`

## `concessione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `fonte_id` | INTEGER | sì |  | → `voce.id` |
| `missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE CASCADE |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE CASCADE |
| `innesco_id` | INTEGER | sì |  | → `innesco.id` ON DELETE CASCADE |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `rango_id` | INTEGER | sì |  | → `rango.id` ON DELETE CASCADE |
| `oggetto_id` | INTEGER | no |  | → `voce.id` |
| `vincolata` | BOOLEAN | no | 0 |  |
| `parametri` | JSON | sì |  |  |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `limite_consegne` | INTEGER | sì |  |  |
| `vale_se` | VARCHAR(20) | sì |  |  |
| `se_abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `se_grado_da` | INTEGER | sì |  |  |
| `se_grado_sotto` | INTEGER | sì |  |  |

- CHECK `ck_concessione_fonte`: `(fonte_id IS NOT NULL) + (missione_id IS NOT NULL) + (partecipazione_id IS NOT NULL) + (innesco_id IS NOT NULL) + (possedimento_id IS NOT NULL) + (rango_id IS NOT NULL) = 1`
- CHECK `ck_concessione_limite_consegne`: `limite_consegne IS NULL OR limite_consegne >= 1`
- CHECK `ck_concessione_non_se_stessa`: `fonte_id <> oggetto_id`
- CHECK `ck_concessione_se_grado`: `(se_abilita_id IS NULL) = (se_grado_da IS NULL AND se_grado_sotto IS NULL)`
- CHECK `ck_concessione_se_grado_valori`: `(se_grado_da IS NULL OR se_grado_da >= 1) AND (se_grado_sotto IS NULL OR se_grado_sotto >= 1) AND (se_grado_da IS NULL OR se_grado_sotto IS NULL OR se_grado_da < se_grado_sotto)`
- CHECK `ck_concessione_vale_se`: `vale_se IS NULL OR vale_se IN ('indossato', 'posseduto', 'vive', 'si_trova', 'studiato')`
- INDEX `ix_concessione_fonte_id`: `fonte_id`
- INDEX `ix_concessione_innesco_id`: `innesco_id`
- INDEX `ix_concessione_missione_id`: `missione_id`
- INDEX `ix_concessione_oggetto_id`: `oggetto_id`
- INDEX `ix_concessione_partecipazione_id`: `partecipazione_id`
- INDEX `ix_concessione_possedimento_id`: `possedimento_id`
- INDEX `ix_concessione_rango_id`: `rango_id`
- INDEX `ix_concessione_se_abilita_id`: `se_abilita_id`

## `conoscenza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `progetto_id` | INTEGER | sì |  | → `progetto.voce_id` |
| `pezzo_id` | INTEGER | sì |  | → `pezzo.voce_id` |
| `materiale_id` | INTEGER | sì |  | → `oggetto.voce_id` ON DELETE CASCADE |
| `base_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `come` | VARCHAR(10) | sì |  |  |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `lavoro_id` | INTEGER | sì |  | → `lavoro.id` ON DELETE SET NULL |
| `da_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `created_at` | DATETIME | sì | '' |  |

- CHECK `ck_conoscenza_come`: `come IN ('preset', 'ricetta')`
- CHECK `ck_conoscenza_come_del_progetto`: `(progetto_id IS NULL) = (come IS NULL)`
- CHECK `ck_conoscenza_di_che`: `(progetto_id IS NOT NULL) + (pezzo_id IS NOT NULL) + (materiale_id IS NOT NULL) + (base_id IS NOT NULL) = 1`
- CHECK `ck_conoscenza_rarita`: `rarita_id IS NULL OR pezzo_id IS NOT NULL`
- UNIQUE `uq_conoscenza_portatore_id_base_id`: `portatore_id`, `base_id`
- UNIQUE `uq_conoscenza_portatore_id_materiale_id`: `portatore_id`, `materiale_id`
- UNIQUE `uq_conoscenza_portatore_id_pezzo_id`: `portatore_id`, `pezzo_id`
- UNIQUE `uq_conoscenza_portatore_id_progetto_id`: `portatore_id`, `progetto_id`
- INDEX `ix_conoscenza_base_id`: `base_id`
- INDEX `ix_conoscenza_da_id`: `da_id`
- INDEX `ix_conoscenza_lavoro_id`: `lavoro_id`
- INDEX `ix_conoscenza_materiale_id`: `materiale_id`
- INDEX `ix_conoscenza_pezzo_id`: `pezzo_id`
- INDEX `ix_conoscenza_portatore_id`: `portatore_id`
- INDEX `ix_conoscenza_progetto_id`: `progetto_id`
- INDEX `ix_conoscenza_rarita_id`: `rarita_id`

## `conoscenza_riga`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `conoscenza_id` | INTEGER | no |  | PK → `conoscenza.id` ON DELETE CASCADE |
| `riga_id` | INTEGER | no |  | PK → `materiale_riga.id` ON DELETE CASCADE |

- INDEX `ix_conoscenza_riga_riga_id`: `riga_id`

## `consegna`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `concessione_id` | INTEGER | no |  | → `concessione.id` ON DELETE CASCADE |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `quante` | INTEGER | no | 1 |  |
| `ultima_at` | DATETIME | sì | '' |  |

- CHECK `ck_consegna_quante`: `quante >= 1`
- UNIQUE `uq_consegna_concessione_id_portatore_id`: `concessione_id`, `portatore_id`
- INDEX `ix_consegna_concessione_id`: `concessione_id`
- INDEX `ix_consegna_portatore_id`: `portatore_id`

## `contatto_tempo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `presente` | INTEGER | no |  |  |
| `altro_pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `presente_altro` | INTEGER | no |  |  |
| `su_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `su_oggetto_id` | INTEGER | sì |  | → `oggetto_istanza.id` ON DELETE CASCADE |
| `su_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `su_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `modo` | VARCHAR(10) | no | tocco |  |
| `scelta` | VARCHAR(10) | sì |  |  |
| `fascia` | VARCHAR(20) | sì |  |  |
| `status_istanza_id` | INTEGER | sì |  | → `status_istanza.id` ON DELETE SET NULL |
| `nota` | VARCHAR(500) | no |  |  |
| `decisa_at` | DATETIME | sì |  |  |
| `decisa_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- CHECK `ck_contatto_tempo_entita`: `(su_portatore_id IS NOT NULL) + (su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) + (su_possedimento_id IS NOT NULL) = 1`
- CHECK `ck_contatto_tempo_fascia`: `(scelta = 'backlash') = (fascia IS NOT NULL)`
- CHECK `ck_contatto_tempo_modo`: `modo IN ('tocco', 'lettura')`
- CHECK `ck_contatto_tempo_presenti`: `presente >= 0 AND presente_altro >= 0`
- CHECK `ck_contatto_tempo_scelta`: `scelta IS NULL OR scelta IN ('canone', 'paradosso', 'backlash')`
- INDEX `ix_contatto_tempo_altro_pg_id`: `altro_pg_id`
- INDEX `ix_contatto_tempo_pg_id`: `pg_id`
- INDEX `ix_contatto_tempo_sessione_id`: `sessione_id`

## `contesto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |

## `costo_medio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `portatore_id` | INTEGER | no |  | PK → `portatore.id` ON DELETE CASCADE |
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` ON DELETE CASCADE |
| `copie` | INTEGER | no | 0 |  |
| `costo` | FLOAT | no | 0 |  |
| `ignote` | INTEGER | no | 0 |  |

- CHECK `ck_costo_medio_copie`: `copie >= 0 AND ignote >= 0 AND copie + ignote >= 1`
- CHECK `ck_costo_medio_costo`: `costo >= 0`
- INDEX `ix_costo_medio_oggetto_id`: `oggetto_id`

## `creatura`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `livello_base` | INTEGER | sì |  |  |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `taglia` | VARCHAR(20) | sì |  |  |
| `fugge_sotto_pct` | INTEGER | sì |  |  |

- CHECK `ck_creatura_fugge_sotto_pct`: `fugge_sotto_pct IS NULL OR (fugge_sotto_pct >= 1 AND fugge_sotto_pct <= 99)`
- CHECK `ck_creatura_livello_base`: `livello_base IS NULL OR livello_base >= 0`
- CHECK `ck_creatura_taglia`: `taglia IS NULL OR taglia IN ('Fragile', 'Normale', 'Robusta')`

## `creatura_istanza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` |
| `creatura_id` | INTEGER | no |  | → `creatura.voce_id` |
| `nome` | VARCHAR(80) | sì |  |  |
| `livello` | INTEGER | no | 0 |  |
| `scontro_id` | INTEGER | sì |  | → `scontri.id` |
| `incontro_id` | INTEGER | sì |  | → `forge_entries.id` ON DELETE SET NULL |
| `viva` | BOOLEAN | no | 1 |  |
| `created_at` | DATETIME | sì | '' |  |
| `exp_pct` | FLOAT | no | 0 |  |
| `descrizione` | TEXT | sì |  |  |
| `stalla_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |

- CHECK `ck_creatura_istanza_exp_pct`: `exp_pct >= 0 AND exp_pct < 100`
- CHECK `ck_creatura_istanza_livello`: `livello >= 0`
- UNIQUE `uq_creatura_istanza_portatore_id`: `portatore_id`
- INDEX `ix_creatura_istanza_creatura_id`: `creatura_id`
- INDEX `ix_creatura_istanza_incontro_id`: `incontro_id`
- INDEX `ix_creatura_istanza_scontro_id`: `scontro_id`
- INDEX `ix_creatura_istanza_stalla_id`: `stalla_id`

## `derivata`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `chiave` | VARCHAR(40) | no |  |  |
| `nome` | VARCHAR(120) | no |  |  |
| `formato` | VARCHAR(10) | no |  |  |
| `fonte` | VARCHAR(200) | no | Regole |  |
| `ordine` | INTEGER | no | 0 |  |
| `prima_delle_rigenerazioni` | BOOLEAN | no | 0 |  |
| `solo_flag` | VARCHAR(40) | sì |  |  |
| `parametri` | JSON | no |  |  |
| `tetto` | FLOAT | sì |  |  |
| `formula` | JSON | no |  |  |
| `testo` | TEXT | sì |  |  |
| `coda_formula` | VARCHAR(60) | no |  |  |
| `coda_spiegazione` | VARCHAR(60) | no |  |  |
| `nota` | TEXT | sì |  |  |

- CHECK `ck_derivata_formato`: `formato IN ('kg', 'pct', 'mult', 'int', 'int1', 'dec', 'permin')`
- CHECK `ck_derivata_tetto`: `tetto IS NULL OR tetto >= 0`
- UNIQUE `uq_derivata_chiave`: `chiave`

## `devozione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `dio_id` | INTEGER | no |  | → `dio.voce_id` |
| `acquisito_at` | DATETIME | sì | '' |  |

- UNIQUE `uq_devozione_portatore_id_dio_id`: `portatore_id`, `dio_id`
- INDEX `ix_devozione_dio_id`: `dio_id`
- INDEX `ix_devozione_portatore_id`: `portatore_id`

## `dio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `chiave` | VARCHAR(40) | no |  |  |
| `dominio_id` | INTEGER | no |  | → `dominio.voce_id` |
| `epiteto` | VARCHAR(120) | no |  |  |
| `tono` | TEXT | no |  |  |
| `voti` | JSON | no |  |  |
| `affini` | JSON | no |  |  |

- UNIQUE `uq_dio_chiave`: `chiave`
- UNIQUE INDEX `ix_dio_dominio_id`: `dominio_id`

## `distanza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `da_id` | INTEGER | no |  | → `possedimento.id` ON DELETE CASCADE |
| `a_id` | INTEGER | no |  | → `possedimento.id` ON DELETE CASCADE |
| `mezzo_id` | INTEGER | no |  | → `mezzo_viaggio.id` ON DELETE CASCADE |
| `ore` | FLOAT | no |  |  |
| `nota` | VARCHAR(200) | no |  |  |

- CHECK `ck_distanza_luoghi`: `da_id <> a_id`
- CHECK `ck_distanza_ore`: `ore > 0`
- UNIQUE `uq_distanza_da_id_a_id_mezzo_id`: `da_id`, `a_id`, `mezzo_id`
- INDEX `ix_distanza_a_id`: `a_id`
- INDEX `ix_distanza_da_id`: `da_id`
- INDEX `ix_distanza_mezzo_id`: `mezzo_id`

## `dominio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `genitore_id` | INTEGER | sì |  | → `dominio.voce_id` |

- INDEX `ix_dominio_genitore_id`: `genitore_id`

## `dono_statistica`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `statistica_id` | INTEGER | no |  | → `statistica.voce_id` |
| `valore` | FLOAT | no |  |  |
| `fonte_statistica_id` | INTEGER | sì |  | → `fonte_statistica.id` ON DELETE SET NULL |
| `fonte_id` | INTEGER | no |  | → `voce.id` |
| `at` | DATETIME | sì | '' |  |

- INDEX `ix_dono_statistica_fonte_id`: `fonte_id`
- INDEX `ix_dono_statistica_fonte_statistica_id`: `fonte_statistica_id`
- INDEX `ix_dono_statistica_portatore_id`: `portatore_id`
- INDEX `ix_dono_statistica_statistica_id`: `statistica_id`

## `eccezione_status`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` ON DELETE CASCADE |
| `status_id` | INTEGER | no |  | → `status.voce_id` ON DELETE CASCADE |
| `priorita` | INTEGER | no |  |  |

- UNIQUE `uq_eccezione_status_abilita_id_status_id`: `abilita_id`, `status_id`
- INDEX `ix_eccezione_status_abilita_id`: `abilita_id`
- INDEX `ix_eccezione_status_status_id`: `status_id`

## `esemplare_mossa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `esemplare_id` | INTEGER | no |  | PK → `creatura_istanza.id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `priorita` | INTEGER | no |  |  |

- CHECK `ck_esemplare_mossa_priorita`: `priorita >= 0`
- INDEX `ix_esemplare_mossa_abilita_id`: `abilita_id`

## `evento_partecipante`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `innesco_id` | INTEGER | no |  | → `innesco.id` ON DELETE CASCADE |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |

- UNIQUE `uq_evento_partecipante_innesco_id_pg_id`: `innesco_id`, `pg_id`
- INDEX `ix_evento_partecipante_innesco_id`: `innesco_id`
- INDEX `ix_evento_partecipante_pg_id`: `pg_id`

## `fascia_reputazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `scala_id` | INTEGER | no |  | → `scala_reputazione.voce_id` ON DELETE CASCADE |
| `nome` | VARCHAR(40) | no |  |  |
| `da` | INTEGER | no |  |  |

- UNIQUE `uq_fascia_reputazione_scala_id_da`: `scala_id`, `da`
- UNIQUE `uq_fascia_reputazione_scala_id_nome`: `scala_id`, `nome`
- INDEX `ix_fascia_reputazione_scala_id`: `scala_id`

## `fascia_vita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `nome` | VARCHAR(60) | no |  |  |
| `soglia` | FLOAT | no |  |  |

- CHECK `ck_fascia_vita_soglia`: `soglia >= 0 AND soglia <= 100`
- UNIQUE `uq_fascia_vita_soglia`: `soglia`

## `fonte_statistica`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `fonte_id` | INTEGER | no |  | → `voce.id` |
| `statistica_id` | INTEGER | no |  | → `statistica.voce_id` |
| `valore` | FLOAT | no |  |  |
| `vincolata` | BOOLEAN | no | 0 |  |
| `vale_se` | VARCHAR(20) | sì |  |  |

- CHECK `ck_fonte_statistica_vale_se`: `vale_se IS NULL OR vale_se IN ('indossato', 'posseduto')`
- CHECK `ck_fonte_statistica_valore`: `valore <> 0`
- UNIQUE `uq_fonte_statistica_fonte_id_statistica_id`: `fonte_id`, `statistica_id`
- INDEX `ix_fonte_statistica_fonte_id`: `fonte_id`
- INDEX `ix_fonte_statistica_statistica_id`: `statistica_id`

## `forge_entries`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `kind` | VARCHAR(20) | no |  |  |
| `name` | VARCHAR(100) | no |  |  |
| `summary` | TEXT | no | '' |  |
| `data` | JSON | no |  |  |
| `assigned_to` | INTEGER | sì |  | → `characters.id` ON DELETE SET NULL |
| `npc_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `titolo_id` | INTEGER | sì |  | → `titolo.voce_id` |
| `classe_id` | INTEGER | sì |  | → `classe.voce_id` |
| `razza_id` | INTEGER | sì |  | → `razza.voce_id` |
| `closed` | JSON | sì |  |  |
| `created_at` | DATETIME | sì | '' |  |
| `version` | INTEGER | no | 1 |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_forge_entries_abilita_id`: `abilita_id`
- INDEX `ix_forge_entries_assigned_to`: `assigned_to`
- INDEX `ix_forge_entries_classe_id`: `classe_id`
- INDEX `ix_forge_entries_kind`: `kind`
- INDEX `ix_forge_entries_npc_id`: `npc_id`
- INDEX `ix_forge_entries_razza_id`: `razza_id`
- INDEX `ix_forge_entries_sessione_id`: `sessione_id`
- INDEX `ix_forge_entries_titolo_id`: `titolo_id`

## `formula`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `base` | FLOAT | no | 0 |  |
| `fonte` | VARCHAR(80) | no | Regole |  |

## `formula_termine`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `formula_id` | INTEGER | no |  | → `formula.id` ON DELETE CASCADE |
| `statistica_id` | INTEGER | sì |  | → `statistica.voce_id` |
| `risorsa_max_id` | INTEGER | sì |  | → `risorsa.voce_id` |
| `moltiplicatore` | FLOAT | no | 1 |  |
| `divisore` | FLOAT | no | 1 |  |

- CHECK `ck_formula_termine_divisore`: `divisore <> 0`
- CHECK `ck_formula_termine_riferimento`: `(statistica_id IS NULL) <> (risorsa_max_id IS NULL)`
- INDEX `ix_formula_termine_formula_id`: `formula_id`

## `incantesimo_sfera`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `sfera_id` | INTEGER | no |  | PK → `sfera.voce_id` |
| `grado_richiesto` | INTEGER | sì |  |  |

- CHECK `ck_incantesimo_sfera_grado`: `grado_richiesto IS NULL OR grado_richiesto >= 1`
- INDEX `ix_incantesimo_sfera_sfera_id`: `sfera_id`

## `incantesimo_visto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `at` | DATETIME | sì | '' |  |
| `scontro_id` | INTEGER | sì |  | → `scontri.id` ON DELETE SET NULL |
| `uso_id` | INTEGER | sì |  | → `uso_abilita.id` ON DELETE SET NULL |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` ON DELETE SET NULL |
| `chi` | JSON | no |  |  |
| `nome` | VARCHAR(120) | no |  |  |
| `descrizione` | TEXT | sì |  |  |
| `mech` | JSON | sì |  |  |
| `sfere` | JSON | no |  |  |

- INDEX `ix_incantesimo_visto_abilita_id`: `abilita_id`
- INDEX `ix_incantesimo_visto_pg_id`: `pg_id`

## `incontro_bottino`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `incontro_id` | INTEGER | no |  | → `forge_entries.id` ON DELETE CASCADE |
| `ordine` | INTEGER | no | 0 |  |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `quantita` | INTEGER | no | 1 |  |

- CHECK `ck_incontro_bottino_quantita`: `quantita >= 1`
- INDEX `ix_incontro_bottino_incontro_id`: `incontro_id`
- INDEX `ix_incontro_bottino_oggetto_id`: `oggetto_id`

## `innesco`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `azione` | VARCHAR(30) | no |  |  |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `vassallaggio_id` | INTEGER | sì |  | → `vassallaggio.id` ON DELETE CASCADE |
| `pg_id` | INTEGER | sì |  | → `characters.id` ON DELETE CASCADE |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `testo` | VARCHAR(500) | no |  |  |
| `prossima_ora` | INTEGER | no |  |  |
| `ogni_s` | INTEGER | sì |  |  |
| `attivo` | BOOLEAN | no | 1 |  |
| `missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE SET NULL |
| `bersaglio_npc_id` | INTEGER | sì |  | → `npcs.id` ON DELETE CASCADE |
| `bersaglio_dio_id` | INTEGER | sì |  | → `dio.voce_id` ON DELETE CASCADE |
| `bersaglio_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `delta` | INTEGER | sì |  |  |
| `misura_id` | INTEGER | sì |  | → `voce.id` |
| `percentuale` | FLOAT | sì |  |  |
| `quantita` | FLOAT | sì |  |  |
| `durata_s` | INTEGER | sì |  |  |
| `pubblico` | BOOLEAN | no | 0 |  |
| `avvisa` | BOOLEAN | no | 1 |  |
| `da_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `a_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `da_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `a_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `residuo` | FLOAT | sì |  |  |

- CHECK `ck_innesco_a`: `(a_portatore_id IS NOT NULL) + (a_possedimento_id IS NOT NULL) <= 1`
- CHECK `ck_innesco_bersaglio`: `(bersaglio_npc_id IS NOT NULL) + (bersaglio_dio_id IS NOT NULL) + (bersaglio_regno_id IS NOT NULL) <= 1`
- CHECK `ck_innesco_da`: `(da_portatore_id IS NOT NULL) + (da_possedimento_id IS NOT NULL) <= 1`
- CHECK `ck_innesco_delta`: `delta IS NULL OR delta <> 0`
- CHECK `ck_innesco_dovuto`: `(percentuale IS NULL) OR (quantita IS NULL)`
- CHECK `ck_innesco_durata_s`: `durata_s IS NULL OR durata_s > 0`
- CHECK `ck_innesco_ogni_s`: `ogni_s IS NULL OR ogni_s > 0`
- CHECK `ck_innesco_proprietario`: `(regno_id IS NOT NULL) + (vassallaggio_id IS NOT NULL) + (pg_id IS NOT NULL) + (possedimento_id IS NOT NULL) <= 1`
- CHECK `ck_innesco_residuo`: `residuo IS NULL OR residuo >= 0`
- INDEX `ix_innesco_a_portatore_id`: `a_portatore_id`
- INDEX `ix_innesco_a_possedimento_id`: `a_possedimento_id`
- INDEX `ix_innesco_da_portatore_id`: `da_portatore_id`
- INDEX `ix_innesco_da_possedimento_id`: `da_possedimento_id`
- INDEX `ix_innesco_pg_id`: `pg_id`
- INDEX `ix_innesco_possedimento_id`: `possedimento_id`
- INDEX `ix_innesco_regno_id`: `regno_id`
- INDEX `ix_innesco_vassallaggio_id`: `vassallaggio_id`

## `innesco_mercato`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `innesco_id` | INTEGER | no |  | → `innesco.id` ON DELETE CASCADE |
| `verso` | VARCHAR(10) | no |  |  |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `categoria_id` | INTEGER | sì |  | → `categoria_oggetto.voce_id` |
| `percentuale` | FLOAT | sì |  |  |

- CHECK `ck_innesco_mercato_percentuale`: `percentuale IS NULL OR percentuale > 0`
- CHECK `ck_innesco_mercato_verso`: `verso IN ('produce', 'cerca')`
- CHECK `ck_innesco_mercato_voce`: `(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1`
- UNIQUE `uq_innesco_mercato_innesco_id_verso_categoria_id`: `innesco_id`, `verso`, `categoria_id`
- UNIQUE `uq_innesco_mercato_innesco_id_verso_oggetto_id`: `innesco_id`, `verso`, `oggetto_id`
- INDEX `ix_innesco_mercato_innesco_id`: `innesco_id`

## `innesco_misura`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `innesco_id` | INTEGER | no |  | → `innesco.id` ON DELETE CASCADE |
| `misura_id` | INTEGER | no |  | → `voce.id` |
| `tipo` | VARCHAR(10) | no |  |  |
| `valore` | FLOAT | no |  |  |

- CHECK `ck_innesco_misura_tipo`: `tipo IN ('somma', 'aumenta')`
- UNIQUE `uq_innesco_misura_innesco_id_misura_id_tipo`: `innesco_id`, `misura_id`, `tipo`
- INDEX `ix_innesco_misura_innesco_id`: `innesco_id`
- INDEX `ix_innesco_misura_misura_id`: `misura_id`

## `insight`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `istanza_id` | INTEGER | no |  | → `pg_abilita.id` ON DELETE CASCADE |
| `concessione_id` | INTEGER | sì |  | → `concessione.id` ON DELETE SET NULL |
| `grado_concesso` | INTEGER | no |  |  |
| `punti` | FLOAT | no | 100 |  |
| `grado_prima` | INTEGER | no |  |  |
| `pct_prima` | FLOAT | no |  |  |
| `grado_dopo` | INTEGER | no |  |  |
| `pct_dopo` | FLOAT | no |  |  |
| `stato` | VARCHAR(10) | no | applicato |  |
| `nuova_istanza_id` | INTEGER | sì |  | → `pg_abilita.id` ON DELETE SET NULL |
| `verso` | VARCHAR(10) | no | ricevuto |  |
| `istanza_nata` | BOOLEAN | no | 0 |  |
| `ticket_id` | INTEGER | sì |  | → `tickets.id` ON DELETE SET NULL |
| `creato_at` | DATETIME | sì | '' |  |

- CHECK `ck_insight_grado_concesso`: `grado_concesso >= 1`
- CHECK `ck_insight_stato`: `stato IN ('applicato', 'annullato', 'riappreso')`
- CHECK `ck_insight_verso`: `verso IN ('ricevuto', 'percorso')`
- INDEX `ix_insight_concessione_id`: `concessione_id`
- INDEX `ix_insight_istanza_id`: `istanza_id`

## `invito`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `segreto_hash` | VARCHAR(64) | no |  |  |
| `nome_suggerito` | VARCHAR(100) | no |  |  |
| `creato_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `creato_at` | DATETIME | sì | '' |  |
| `scade_at` | DATETIME | no |  |  |
| `usato_at` | DATETIME | sì |  |  |
| `account_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `ritirato_at` | DATETIME | sì |  |  |

- CHECK `ck_invito_stato`: `usato_at IS NULL OR ritirato_at IS NULL`
- INDEX `ix_invito_account_id`: `account_id`
- UNIQUE INDEX `ix_invito_segreto_hash`: `segreto_hash`

## `issues`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `title` | VARCHAR(200) | no |  |  |
| `text` | TEXT | no |  |  |
| `sev` | VARCHAR(10) | no |  |  |
| `resolved` | BOOLEAN | no | False |  |
| `decision` | TEXT | sì |  |  |

## `istantanea`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `da` | INTEGER | no |  |  |
| `a` | INTEGER | no |  |  |
| `stato` | JSON | no |  |  |

- CHECK `ck_istantanea_intervallo`: `da <= a`
- INDEX `ix_istantanea_portatore_a`: `portatore_id`, `a`

## `journal_entries`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `author_id` | INTEGER | sì |  | → `users.id` |
| `char_id` | INTEGER | sì |  | → `characters.id` ON DELETE SET NULL |
| `title` | VARCHAR(120) | no |  |  |
| `body` | TEXT | no | '' |  |
| `tags` | JSON | no |  |  |
| `attachments` | JSON | no |  |  |
| `visibility` | VARCHAR(10) | no | 'privato' |  |
| `pinned` | BOOLEAN | no | False |  |
| `updated_at` | DATETIME | sì | '' |  |
| `version` | INTEGER | no | 1 |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_journal_entries_author_id`: `author_id`
- INDEX `ix_journal_entries_char_id`: `char_id`
- INDEX `ix_journal_entries_sessione_id`: `sessione_id`

## `lavoro`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `progetto_id` | INTEGER | no |  | → `progetto.voce_id` |
| `istanza_id` | INTEGER | sì |  | → `oggetto_istanza.id` ON DELETE SET NULL |
| `rielabora` | BOOLEAN | no | 0 |  |
| `bottone` | BOOLEAN | no | 0 |  |
| `stato` | VARCHAR(14) | no | in_corso |  |
| `inizio_ora` | INTEGER | sì |  |  |
| `fine_ora` | INTEGER | sì |  |  |
| `pagato` | FLOAT | no | 0 |  |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `creato_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `created_at` | DATETIME | sì | '' |  |

- CHECK `ck_lavoro_pagato`: `pagato >= 0`
- CHECK `ck_lavoro_stato`: `stato IN ('in_corso', 'da_confermare', 'concluso', 'perso', 'annullato')`
- INDEX `ix_lavoro_istanza_id`: `istanza_id`
- INDEX `ix_lavoro_portatore_id`: `portatore_id`
- INDEX `ix_lavoro_possedimento_id`: `possedimento_id`
- INDEX `ix_lavoro_progetto_id`: `progetto_id`

## `lavoro_forza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `lavoro_id` | INTEGER | no |  | PK → `lavoro.id` ON DELETE CASCADE |
| `pezzo_id` | INTEGER | no |  | PK → `pezzo.voce_id` |
| `forza` | FLOAT | no |  |  |

- CHECK `ck_lavoro_forza_forza`: `forza > 0`
- INDEX `ix_lavoro_forza_pezzo_id`: `pezzo_id`

## `lavoro_influsso`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `lavoro_id` | INTEGER | no |  | PK → `lavoro.id` ON DELETE CASCADE |
| `passiva_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `dona_id` | INTEGER | no |  | → `abilita.voce_id` |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `possibilita` | FLOAT | no |  |  |
| `tiro` | FLOAT | no |  |  |
| `vale` | BOOLEAN | no |  |  |

- INDEX `ix_lavoro_influsso_dona_id`: `dona_id`
- INDEX `ix_lavoro_influsso_passiva_id`: `passiva_id`
- INDEX `ix_lavoro_influsso_portatore_id`: `portatore_id`

## `lavoro_pezzo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `lavoro_id` | INTEGER | no |  | → `lavoro.id` ON DELETE CASCADE |
| `pezzo_id` | INTEGER | no |  | → `pezzo.voce_id` |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `tentativo` | INTEGER | no | 1 |  |
| `punti` | INTEGER | no | 0 |  |
| `sotto_zero` | BOOLEAN | no | 0 |  |
| `stop` | INTEGER | sì |  |  |
| `stato` | VARCHAR(10) | no | in_corso |  |
| `rischio_difetto` | FLOAT | sì |  |  |
| `tiro_difetto` | FLOAT | sì |  |  |

- CHECK `ck_lavoro_pezzo_stato`: `stato IN ('in_corso', 'perso')`
- CHECK `ck_lavoro_pezzo_tentativo`: `tentativo >= 1`
- UNIQUE `uq_lavoro_pezzo_lavoro_id_pezzo_id_tentativo`: `lavoro_id`, `pezzo_id`, `tentativo`
- INDEX `ix_lavoro_pezzo_lavoro_id`: `lavoro_id`
- INDEX `ix_lavoro_pezzo_pezzo_id`: `pezzo_id`
- INDEX `ix_lavoro_pezzo_portatore_id`: `portatore_id`

## `legami`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `char_id` | INTEGER | sì |  | → `characters.id` ON DELETE CASCADE |
| `autore_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `da_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `da_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `da_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `da_persona_id` | INTEGER | sì |  | → `mappa_persone.id` ON DELETE CASCADE |
| `a_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `a_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `a_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `a_persona_id` | INTEGER | sì |  | → `mappa_persone.id` ON DELETE CASCADE |
| `tipo_id` | INTEGER | no |  | → `tipo_legame.voce_id` |
| `nota` | TEXT | no | '' |  |
| `reciproco` | BOOLEAN | no | False |  |
| `created_at` | DATETIME | sì | '' |  |
| `updated_at` | DATETIME | sì | '' |  |
| `version` | INTEGER | no | 1 |  |

- CHECK `ck_legami_a`: `(a_portatore_id IS NOT NULL) + (a_regno_id IS NOT NULL) + (a_possedimento_id IS NOT NULL) + (a_persona_id IS NOT NULL) = 1`
- CHECK `ck_legami_da`: `(da_portatore_id IS NOT NULL) + (da_regno_id IS NOT NULL) + (da_possedimento_id IS NOT NULL) + (da_persona_id IS NOT NULL) = 1`
- INDEX `ix_legami_a_persona_id`: `a_persona_id`
- INDEX `ix_legami_a_portatore_id`: `a_portatore_id`
- INDEX `ix_legami_a_possedimento_id`: `a_possedimento_id`
- INDEX `ix_legami_a_regno_id`: `a_regno_id`
- INDEX `ix_legami_char_id`: `char_id`
- INDEX `ix_legami_da_persona_id`: `da_persona_id`
- INDEX `ix_legami_da_portatore_id`: `da_portatore_id`
- INDEX `ix_legami_da_possedimento_id`: `da_possedimento_id`
- INDEX `ix_legami_da_regno_id`: `da_regno_id`
- INDEX `ix_legami_tipo_id`: `tipo_id`

## `libro_aperto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `portatore_id` | INTEGER | no |  | PK → `portatore.id` ON DELETE CASCADE |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `copia_id` | INTEGER | sì |  | → `oggetto_istanza.id` ON DELETE SET NULL |
| `sua_copia` | BOOLEAN | no | 0 |  |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `letto_s` | INTEGER | no | 0 |  |
| `da_ora` | INTEGER | no | 0 |  |

- CHECK `ck_libro_aperto_da_ora`: `da_ora >= 0`
- CHECK `ck_libro_aperto_letto_s`: `letto_s >= 0`
- CHECK `ck_libro_aperto_sua_copia`: `sua_copia OR copia_id IS NULL`
- INDEX `ix_libro_aperto_abilita_id`: `abilita_id`
- INDEX `ix_libro_aperto_copia_id`: `copia_id`
- INDEX `ix_libro_aperto_oggetto_id`: `oggetto_id`

## `libro_aperto_colpo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `portatore_id` | INTEGER | no |  | PK → `libro_aperto.portatore_id` ON DELETE CASCADE |
| `status_id` | INTEGER | no |  | PK → `status.voce_id` |

- INDEX `ix_libro_aperto_colpo_status_id`: `status_id`

## `mappa_disposizioni`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `user_id` | INTEGER | no |  | → `users.id` ON DELETE CASCADE |
| `char_id` | INTEGER | sì |  | → `characters.id` ON DELETE CASCADE |
| `updated_at` | DATETIME | sì | '' |  |

- INDEX `ix_mappa_disposizioni_char_id`: `char_id`
- INDEX `ix_mappa_disposizioni_user_id`: `user_id`

## `mappa_persone`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `char_id` | INTEGER | sì |  | → `characters.id` ON DELETE CASCADE |
| `nome` | VARCHAR(80) | no |  |  |
| `nota` | TEXT | no | '' |  |
| `npc_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `created_at` | DATETIME | sì | '' |  |
| `version` | INTEGER | no | 1 |  |

- INDEX `ix_mappa_persone_char_id`: `char_id`
- INDEX `ix_mappa_persone_npc_id`: `npc_id`

## `mappa_posizione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `disposizione_id` | INTEGER | no |  | → `mappa_disposizioni.id` ON DELETE CASCADE |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `persona_id` | INTEGER | sì |  | → `mappa_persone.id` ON DELETE CASCADE |
| `x` | FLOAT | no |  |  |
| `y` | FLOAT | no |  |  |

- CHECK `ck_mappa_posizione_nodo`: `(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) + (possedimento_id IS NOT NULL) + (persona_id IS NOT NULL) = 1`
- INDEX `ix_mappa_posizione_disposizione_id`: `disposizione_id`
- INDEX `ix_mappa_posizione_persona_id`: `persona_id`
- INDEX `ix_mappa_posizione_portatore_id`: `portatore_id`
- INDEX `ix_mappa_posizione_possedimento_id`: `possedimento_id`
- INDEX `ix_mappa_posizione_regno_id`: `regno_id`

## `materiale_richiesto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pezzo_id` | INTEGER | sì |  | → `pezzo.voce_id` ON DELETE CASCADE |
| `progetto_id` | INTEGER | sì |  | → `progetto.voce_id` ON DELETE CASCADE |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `quantita` | INTEGER | no | 1 |  |

- CHECK `ck_materiale_richiesto_di_chi`: `(pezzo_id IS NULL) <> (progetto_id IS NULL)`
- CHECK `ck_materiale_richiesto_quantita`: `quantita >= 1`
- INDEX `ix_materiale_richiesto_oggetto_id`: `oggetto_id`
- INDEX `ix_materiale_richiesto_pezzo_id`: `pezzo_id`
- INDEX `ix_materiale_richiesto_progetto_id`: `progetto_id`

## `materiale_riga`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` ON DELETE CASCADE |
| `cosa` | VARCHAR(16) | no |  |  |
| `statistica_id` | INTEGER | sì |  | → `statistica.voce_id` |
| `valore` | FLOAT | no |  |  |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `con_materiale_id` | INTEGER | sì |  | → `oggetto.voce_id` ON DELETE CASCADE |
| `abilita_minimo` | INTEGER | sì |  |  |

- CHECK `ck_materiale_riga_abilita`: `(cosa = 'effetto') = (abilita_id IS NOT NULL)`
- CHECK `ck_materiale_riga_abilita_minimo`: `abilita_minimo IS NULL OR abilita_minimo >= 1`
- CHECK `ck_materiale_riga_con_materiale`: `con_materiale_id IS NULL OR con_materiale_id <> oggetto_id`
- CHECK `ck_materiale_riga_cosa`: `cosa IN ('danno', 'durabilita', 'requisito', 'statistica', 'valore', 'valore_percento', 'effetto')`
- CHECK `ck_materiale_riga_grado`: `cosa <> 'effetto' OR valore >= 1`
- CHECK `ck_materiale_riga_statistica`: `(cosa IN ('requisito', 'statistica')) = (statistica_id IS NOT NULL)`
- CHECK `ck_materiale_riga_valore`: `valore <> 0`
- INDEX `ix_materiale_riga_abilita_id`: `abilita_id`
- INDEX `ix_materiale_riga_con_materiale_id`: `con_materiale_id`
- INDEX `ix_materiale_riga_oggetto_id`: `oggetto_id`
- INDEX `ix_materiale_riga_statistica_id`: `statistica_id`

## `mezzo_viaggio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `nome` | VARCHAR(60) | no |  |  |

- UNIQUE `uq_mezzo_viaggio_nome`: `nome`

## `missione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `titolo` | VARCHAR(120) | no |  |  |
| `rarita_id` | INTEGER | no |  | → `rarita.voce_id` |
| `livello_consigliato` | INTEGER | sì |  |  |
| `descrizione` | TEXT | sì |  |  |
| `origine_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `origine_nome` | VARCHAR(120) | no |  |  |
| `max_chiusure` | INTEGER | sì |  |  |
| `max_per_titolare` | INTEGER | sì |  |  |
| `pubblica` | BOOLEAN | no | 0 |  |
| `creata_at` | DATETIME | sì | '' |  |

- CHECK `ck_missione_livello_consigliato`: `livello_consigliato IS NULL OR livello_consigliato >= 1`
- CHECK `ck_missione_max_chiusure`: `max_chiusure IS NULL OR max_chiusure >= 1`
- CHECK `ck_missione_max_per_titolare`: `max_per_titolare IS NULL OR max_per_titolare >= 1`
- INDEX `ix_missione_origine_portatore_id`: `origine_portatore_id`

## `missione_allegato`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `missione_id` | INTEGER | no |  | → `missione.id` ON DELETE CASCADE |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `voce_id` | INTEGER | sì |  | → `voce.id` |
| `ordine` | INTEGER | no | 0 |  |
| `nota` | VARCHAR(200) | no |  |  |

- CHECK `ck_missione_allegato_entita`: `(portatore_id IS NOT NULL) + (voce_id IS NOT NULL) = 1`
- UNIQUE `uq_missione_allegato_missione_id_portatore_id`: `missione_id`, `portatore_id`
- UNIQUE `uq_missione_allegato_missione_id_voce_id`: `missione_id`, `voce_id`
- INDEX `ix_missione_allegato_missione_id`: `missione_id`

## `missione_condizione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `finale_id` | INTEGER | no |  | → `missione_finale.id` ON DELETE CASCADE |
| `obiettivo_id` | INTEGER | no |  | → `missione_obiettivo.id` ON DELETE CASCADE |

- UNIQUE `uq_missione_condizione_finale_id_obiettivo_id`: `finale_id`, `obiettivo_id`
- INDEX `ix_missione_condizione_finale_id`: `finale_id`
- INDEX `ix_missione_condizione_obiettivo_id`: `obiettivo_id`

## `missione_finale`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE CASCADE |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE CASCADE |
| `ordine` | INTEGER | no | 0 |  |
| `titolo` | VARCHAR(120) | no |  |  |
| `descrizione` | TEXT | sì |  |  |
| `fallimento` | BOOLEAN | no | 0 |  |
| `committente_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `committente_mondo` | BOOLEAN | no | 0 |  |
| `committente_nome` | VARCHAR(120) | no |  |  |
| `segreto` | BOOLEAN | no | 0 |  |
| `rivelato_at` | DATETIME | sì |  |  |
| `scadenza_s` | INTEGER | sì |  |  |
| `scade_a` | INTEGER | sì |  |  |
| `scaduto_at` | DATETIME | sì |  |  |
| `scadenza_vista` | BOOLEAN | no | 0 |  |
| `raggiunto_at` | DATETIME | sì |  |  |
| `apre_missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE SET NULL |
| `exp_pct` | FLOAT | sì |  |  |

- CHECK `ck_missione_finale_committente`: `(committente_portatore_id IS NOT NULL) + committente_mondo <= 1`
- CHECK `ck_missione_finale_exp_pct`: `exp_pct IS NULL OR exp_pct >= 0`
- CHECK `ck_missione_finale_proprietario`: `(missione_id IS NULL) <> (partecipazione_id IS NULL)`
- CHECK `ck_missione_finale_scadenza_s`: `scadenza_s IS NULL OR scadenza_s >= 1`
- INDEX `ix_missione_finale_apre_missione_id`: `apre_missione_id`
- INDEX `ix_missione_finale_committente_portatore_id`: `committente_portatore_id`
- INDEX `ix_missione_finale_missione_id`: `missione_id`
- INDEX `ix_missione_finale_partecipazione_id`: `partecipazione_id`

## `missione_membro`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `partecipazione_id` | INTEGER | no |  | → `missione_partecipazione.id` ON DELETE CASCADE |
| `momento` | VARCHAR(10) | no |  |  |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `nome` | VARCHAR(120) | no |  |  |

- CHECK `ck_missione_membro_momento`: `momento IN ('apertura', 'chiusura')`
- INDEX `ix_missione_membro_partecipazione_id`: `partecipazione_id`

## `missione_obiettivo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE CASCADE |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE CASCADE |
| `ordine` | INTEGER | no | 0 |  |
| `testo` | VARCHAR(300) | no |  |  |
| `conteggio_totale` | INTEGER | sì |  |  |
| `conteggio` | INTEGER | no | 0 |  |
| `segreto` | BOOLEAN | no | 0 |  |
| `rivelato_at` | DATETIME | sì |  |  |
| `spuntato_at` | DATETIME | sì |  |  |
| `spuntato_ora` | INTEGER | sì |  |  |
| `creato_at` | DATETIME | sì | '' |  |

- CHECK `ck_missione_obiettivo_conteggio`: `conteggio >= 0`
- CHECK `ck_missione_obiettivo_conteggio_totale`: `conteggio_totale IS NULL OR conteggio_totale >= 1`
- CHECK `ck_missione_obiettivo_proprietario`: `(missione_id IS NULL) <> (partecipazione_id IS NULL)`
- INDEX `ix_missione_obiettivo_missione_id`: `missione_id`
- INDEX `ix_missione_obiettivo_partecipazione_id`: `partecipazione_id`

## `missione_offerta`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `partecipazione_id` | INTEGER | no |  | → `missione_partecipazione.id` ON DELETE CASCADE |
| `da_pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `a_pg_id` | INTEGER | sì |  | → `characters.id` ON DELETE CASCADE |
| `a_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `con_progresso` | BOOLEAN | no | 0 |  |
| `stato` | VARCHAR(10) | no | aperta |  |
| `creata_at` | DATETIME | sì | '' |  |
| `decisa_at` | DATETIME | sì |  |  |
| `nata_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE SET NULL |

- CHECK `ck_missione_offerta_altro_pg`: `a_pg_id IS NULL OR da_pg_id <> a_pg_id`
- CHECK `ck_missione_offerta_destinatario`: `(a_pg_id IS NOT NULL) + (a_regno_id IS NOT NULL) = 1`
- CHECK `ck_missione_offerta_stato`: `stato IN ('aperta', 'accettata', 'rifiutata', 'ritirata')`
- INDEX `ix_missione_offerta_a_pg_id`: `a_pg_id`
- INDEX `ix_missione_offerta_a_regno_id`: `a_regno_id`
- INDEX `ix_missione_offerta_da_pg_id`: `da_pg_id`
- INDEX `ix_missione_offerta_nata_id`: `nata_id`
- INDEX `ix_missione_offerta_partecipazione_id`: `partecipazione_id`

## `missione_offerta_png`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `missione_id` | INTEGER | no |  | → `missione.id` ON DELETE CASCADE |
| `a_pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `da_npc_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `da_nome` | VARCHAR(120) | no |  |  |
| `nota` | VARCHAR(300) | no |  |  |
| `stato` | VARCHAR(10) | no | aperta |  |
| `creata_at` | DATETIME | sì | '' |  |
| `ora` | INTEGER | sì |  |  |
| `decisa_at` | DATETIME | sì |  |  |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE SET NULL |
| `istantanea` | JSON | sì |  |  |

- CHECK `ck_missione_offerta_png_stato`: `stato IN ('aperta', 'accettata', 'rifiutata', 'ritirata')`
- INDEX `ix_missione_offerta_png_a_pg_id`: `a_pg_id`
- INDEX `ix_missione_offerta_png_da_npc_id`: `da_npc_id`
- INDEX `ix_missione_offerta_png_missione_id`: `missione_id`

## `missione_partecipazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE SET NULL |
| `pg_id` | INTEGER | sì |  | → `characters.id` ON DELETE SET NULL |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `stato` | VARCHAR(10) | no | aperta |  |
| `incassano` | VARCHAR(10) | sì |  |  |
| `aperta_at` | DATETIME | sì | '' |  |
| `chiusa_at` | DATETIME | sì |  |  |
| `aperta_ora` | INTEGER | no | 0 |  |
| `chiusa_ora` | INTEGER | sì |  |  |
| `missione_titolo` | VARCHAR(120) | no |  |  |
| `titolare_nome` | VARCHAR(120) | no |  |  |
| `successiva` | VARCHAR(10) | sì |  |  |
| `resoconto` | JSON | sì |  |  |

- CHECK `ck_missione_partecipazione_incassano`: `incassano IS NULL OR incassano IN ('apertura', 'chiusura')`
- CHECK `ck_missione_partecipazione_missione`: `missione_id IS NOT NULL OR stato = 'chiusa'`
- CHECK `ck_missione_partecipazione_stato`: `stato IN ('aperta', 'chiusa')`
- CHECK `ck_missione_partecipazione_successiva`: `successiva IS NULL OR successiva IN ('aperta', 'scartata')`
- CHECK `ck_missione_partecipazione_titolare`: `(pg_id IS NOT NULL) + (regno_id IS NOT NULL) = 1 OR (stato = 'chiusa' AND pg_id IS NULL AND regno_id IS NULL)`
- INDEX `ix_missione_partecipazione_missione_id`: `missione_id`
- INDEX `ix_missione_partecipazione_pg_id`: `pg_id`
- INDEX `ix_missione_partecipazione_regno_id`: `regno_id`
- INDEX `ix_missione_partecipazione_stato`: `stato`

## `missione_report`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `partecipazione_id` | INTEGER | no |  | → `missione_partecipazione.id` ON DELETE CASCADE |
| `da_pg_id` | INTEGER | sì |  | → `characters.id` ON DELETE SET NULL |
| `da_nome` | VARCHAR(120) | no |  |  |
| `a_pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `obiettivi` | JSON | no |  |  |
| `nota` | VARCHAR(2000) | no |  |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_missione_report_a_pg_id`: `a_pg_id`
- INDEX `ix_missione_report_da_pg_id`: `da_pg_id`
- INDEX `ix_missione_report_partecipazione_id`: `partecipazione_id`
- INDEX `ix_missione_report_sessione_id`: `sessione_id`

## `missione_reputazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `finale_id` | INTEGER | sì |  | → `missione_finale.id` ON DELETE CASCADE |
| `obiettivo_id` | INTEGER | sì |  | → `missione_obiettivo.id` ON DELETE CASCADE |
| `verso_committente` | BOOLEAN | no | 0 |  |
| `npc_id` | INTEGER | sì |  | → `npcs.id` ON DELETE CASCADE |
| `dio_id` | INTEGER | sì |  | → `dio.voce_id` ON DELETE CASCADE |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `valore` | INTEGER | no |  |  |

- CHECK `ck_missione_reputazione_elemento`: `(finale_id IS NOT NULL) + (obiettivo_id IS NOT NULL) = 1`
- CHECK `ck_missione_reputazione_valore`: `valore <> 0`
- CHECK `ck_missione_reputazione_verso`: `verso_committente + (npc_id IS NOT NULL) + (dio_id IS NOT NULL) + (regno_id IS NOT NULL) = 1`
- INDEX `ix_missione_reputazione_finale_id`: `finale_id`
- INDEX `ix_missione_reputazione_obiettivo_id`: `obiettivo_id`

## `missione_ricompensa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `finale_id` | INTEGER | sì |  | → `missione_finale.id` ON DELETE CASCADE |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE CASCADE |
| `ordine` | INTEGER | no | 0 |  |
| `testo` | VARCHAR(200) | no |  |  |
| `voce_id` | INTEGER | sì |  | → `voce.id` |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `quantita` | INTEGER | sì |  |  |
| `per_ciascuno` | BOOLEAN | no | 1 |  |
| `durata_s` | INTEGER | sì |  |  |
| `toglie` | BOOLEAN | no | 0 |  |

- CHECK `ck_missione_ricompensa_che_cosa`: `testo <> '' OR voce_id IS NOT NULL`
- CHECK `ck_missione_ricompensa_durata_s`: `durata_s IS NULL OR durata_s >= 1`
- CHECK `ck_missione_ricompensa_proprietario`: `(finale_id IS NULL) <> (partecipazione_id IS NULL)`
- CHECK `ck_missione_ricompensa_quantita`: `quantita IS NULL OR quantita >= 1`
- INDEX `ix_missione_ricompensa_finale_id`: `finale_id`
- INDEX `ix_missione_ricompensa_partecipazione_id`: `partecipazione_id`
- INDEX `ix_missione_ricompensa_voce_id`: `voce_id`

## `misura_modificatore`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `fonte_id` | INTEGER | no |  | → `voce.id` |
| `misura_id` | INTEGER | no |  | → `voce.id` |
| `tipo` | VARCHAR(10) | no |  |  |
| `valore` | FLOAT | no |  |  |

- CHECK `ck_misura_modificatore_tipo`: `tipo IN ('somma', 'aumenta')`
- UNIQUE `uq_misura_modificatore_fonte_id_misura_id_tipo`: `fonte_id`, `misura_id`, `tipo`
- INDEX `ix_misura_modificatore_fonte_id`: `fonte_id`
- INDEX `ix_misura_modificatore_misura_id`: `misura_id`

## `modificatore`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `voce_id` | INTEGER | no |  | → `voce.id` |
| `bersaglio_tipo` | VARCHAR(20) | no |  |  |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `statistica_id` | INTEGER | sì |  | → `statistica.voce_id` |
| `risorsa_id` | INTEGER | sì |  | → `risorsa.voce_id` |
| `status_id` | INTEGER | sì |  | → `status.voce_id` |
| `parametro` | VARCHAR(40) | sì |  |  |
| `tipo` | VARCHAR(10) | no |  |  |
| `valore` | FLOAT | sì |  |  |
| `fattore_intensita` | FLOAT | sì |  |  |
| `contro_etichetta_id` | INTEGER | sì |  | → `voce.id` |
| `derivata_id` | INTEGER | sì |  | → `derivata.id` |

- CHECK `ck_modificatore_bersaglio`: `(bersaglio_tipo = 'statistica' AND statistica_id IS NOT NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'risorsa_max' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'derivata' AND derivata_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'potenza' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL) OR (bersaglio_tipo = 'usi_ricarica' AND abilita_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL) OR (bersaglio_tipo = 'costo' AND statistica_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'intensita_status' AND status_id IS NOT NULL AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'contributo' AND statistica_id IS NOT NULL AND parametro IS NOT NULL AND parametro IN ('fattore', 'divisore') AND risorsa_id IS NULL AND derivata_id IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'rischio_backlash' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'tempo_lancio' AND statistica_id IS NULL AND risorsa_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL) OR (bersaglio_tipo = 'rigenerazione' AND risorsa_id IS NOT NULL AND statistica_id IS NULL AND derivata_id IS NULL AND parametro IS NULL AND abilita_id IS NULL)`
- CHECK `ck_modificatore_bersaglio_tipo`: `bersaglio_tipo IN ('statistica', 'derivata', 'risorsa_max', 'potenza', 'usi_ricarica', 'costo', 'intensita_status', 'contributo', 'rischio_backlash', 'tempo_lancio', 'rigenerazione')`
- CHECK `ck_modificatore_fattore_intensita`: `fattore_intensita IS NULL OR valore IS NULL`
- CHECK `ck_modificatore_status_id`: `status_id IS NULL OR bersaglio_tipo = 'intensita_status'`
- CHECK `ck_modificatore_tipo`: `tipo IN ('imposta', 'somma', 'aumenta', 'tetto')`
- INDEX `ix_modificatore_voce_id`: `voce_id`

## `modo_acquisizione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `ordine` | INTEGER | no | 0 |  |
| `voce_id` | INTEGER | no |  | PK → `voce.id` |

## `movimento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `quantita` | INTEGER | no |  |  |
| `da_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `a_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `causa` | VARCHAR(12) | no |  |  |
| `valore` | FLOAT | sì |  |  |
| `valore_mercato` | FLOAT | sì |  |  |
| `scambio_id` | INTEGER | sì |  | → `scambio.id` ON DELETE SET NULL |
| `offerta_id` | INTEGER | sì |  | → `offerta.id` ON DELETE SET NULL |
| `scontro_id` | INTEGER | sì |  | → `scontri.id` ON DELETE SET NULL |
| `incontro_id` | INTEGER | sì |  | → `forge_entries.id` ON DELETE SET NULL |
| `ticket_id` | INTEGER | sì |  | → `tickets.id` ON DELETE SET NULL |
| `missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE SET NULL |
| `voce_id` | INTEGER | sì |  | → `voce.id` ON DELETE SET NULL |
| `autore_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `lavoro_id` | INTEGER | sì |  | → `lavoro.id` ON DELETE SET NULL |
| `costo` | FLOAT | sì |  |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- CHECK `ck_movimento_altro`: `da_portatore_id IS NULL OR a_portatore_id IS NULL OR da_portatore_id <> a_portatore_id`
- CHECK `ck_movimento_causa`: `causa IN ('master', 'giocatore', 'offerta', 'ricompensa', 'missione', 'concessione', 'uso', 'richiesta', 'forgia', 'scambio', 'rettifica', 'lavoro')`
- CHECK `ck_movimento_costo`: `costo IS NULL OR costo >= 0`
- CHECK `ck_movimento_quantita`: `quantita >= 1`
- CHECK `ck_movimento_valore`: `valore IS NULL OR valore >= 0`
- CHECK `ck_movimento_valore_mercato`: `valore_mercato IS NULL OR valore_mercato >= 0`
- INDEX `ix_movimento_a_portatore_id`: `a_portatore_id`
- INDEX `ix_movimento_da_portatore_id`: `da_portatore_id`
- INDEX `ix_movimento_incontro_id`: `incontro_id`
- INDEX `ix_movimento_lavoro_id`: `lavoro_id`
- INDEX `ix_movimento_missione_id`: `missione_id`
- INDEX `ix_movimento_offerta_id`: `offerta_id`
- INDEX `ix_movimento_oggetto_id`: `oggetto_id`
- INDEX `ix_movimento_scambio_id`: `scambio_id`
- INDEX `ix_movimento_scontro_id`: `scontro_id`
- INDEX `ix_movimento_sessione_id`: `sessione_id`
- INDEX `ix_movimento_ticket_id`: `ticket_id`
- INDEX `ix_movimento_voce_id`: `voce_id`

## `novita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `user_id` | INTEGER | no |  | → `users.id` ON DELETE CASCADE |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `sezione` | VARCHAR(20) | no |  |  |
| `ref` | VARCHAR(40) | no |  |  |
| `testo` | VARCHAR(300) | no |  |  |
| `letta` | BOOLEAN | no | 0 |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_novita_pg_id`: `pg_id`
- INDEX `ix_novita_sessione_id`: `sessione_id`
- INDEX `ix_novita_user_id`: `user_id`

## `novita_vista`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `user_id` | INTEGER | no |  | → `users.id` ON DELETE CASCADE |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `istantanea` | JSON | no |  |  |
| `at` | DATETIME | sì | '' |  |

- UNIQUE `uq_novita_vista_user_id_pg_id`: `user_id`, `pg_id`
- INDEX `ix_novita_vista_pg_id`: `pg_id`
- INDEX `ix_novita_vista_user_id`: `user_id`

## `npc_preset`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `npc_id` | INTEGER | no |  | PK → `npcs.id` ON DELETE CASCADE |
| `preset_id` | INTEGER | no |  | PK → `preset.voce_id` ON DELETE CASCADE |
| `ordine` | INTEGER | no | 0 |  |

- INDEX `ix_npc_preset_preset_id`: `preset_id`

## `npc_spunto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `npc_id` | INTEGER | no |  | PK → `npcs.id` ON DELETE CASCADE |
| `elenco` | VARCHAR(20) | no |  | PK |
| `spunto_id` | INTEGER | no |  | PK → `voce.id` |

- INDEX `ix_npc_spunto_spunto_id`: `spunto_id`

## `npcs`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` |
| `name` | VARCHAR(100) | no |  |  |
| `level` | INTEGER | no | 1 |  |
| `razza_id` | INTEGER | sì |  | → `razza.voce_id` |
| `place` | VARCHAR(200) | no | '' |  |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `si_trova_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `specie_id` | INTEGER | sì |  | → `creatura.voce_id` |
| `corpo_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `in_scena_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `role` | VARCHAR(200) | no | '' |  |
| `note` | TEXT | no |  |  |
| `last` | TEXT | no | '' |  |
| `secret` | TEXT | no | '' |  |
| `history` | JSON | no |  |  |
| `dettaglio` | VARCHAR(20) | no | completa |  |
| `scheda` | JSON | sì |  |  |
| `version` | INTEGER | no | 1 |  |

- UNIQUE `uq_npcs_portatore_id`: `portatore_id`
- INDEX `ix_npcs_corpo_id`: `corpo_id`
- INDEX `ix_npcs_in_scena_id`: `in_scena_id`
- INDEX `ix_npcs_possedimento_id`: `possedimento_id`
- INDEX `ix_npcs_razza_id`: `razza_id`
- INDEX `ix_npcs_si_trova_id`: `si_trova_id`
- INDEX `ix_npcs_specie_id`: `specie_id`

## `offerta`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `da_portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `a_portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE CASCADE |
| `nota` | VARCHAR(300) | no |  |  |
| `stato` | VARCHAR(10) | no | aperta |  |
| `autore_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `creata_at` | DATETIME | sì | '' |  |
| `decisa_at` | DATETIME | sì |  |  |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE SET NULL |
| `rimandata_at` | DATETIME | sì |  |  |
| `al_prezzo` | BOOLEAN | no | 0 |  |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `ritocco_tipo` | VARCHAR(8) | sì |  |  |
| `ritocco_valore` | FLOAT | sì |  |  |
| `ritocco_motivo` | VARCHAR(200) | sì |  |  |
| `prezzo_visto` | FLOAT | sì |  |  |
| `resto_mancante_accettato` | BOOLEAN | no | 0 |  |

- CHECK `ck_offerta_altro`: `da_portatore_id <> a_portatore_id`
- CHECK `ck_offerta_ritocco`: `(ritocco_tipo IS NULL) = (ritocco_valore IS NULL) AND (ritocco_tipo IS NULL) = (ritocco_motivo IS NULL)`
- CHECK `ck_offerta_ritocco_tipo`: `ritocco_tipo IS NULL OR ritocco_tipo IN ('imposta', 'somma', 'aumenta', 'tetto')`
- CHECK `ck_offerta_stato`: `stato IN ('aperta', 'accettata', 'rifiutata', 'ritirata')`
- INDEX `ix_offerta_a_portatore_id`: `a_portatore_id`
- INDEX `ix_offerta_da_portatore_id`: `da_portatore_id`
- INDEX `ix_offerta_missione_id`: `missione_id`
- INDEX `ix_offerta_possedimento_id`: `possedimento_id`

## `offerta_dono`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `offerta_id` | INTEGER | no |  | → `offerta.id` ON DELETE CASCADE |
| `voce_id` | INTEGER | no |  | → `voce.id` |
| `durata_s` | INTEGER | sì |  |  |
| `sapere` | BOOLEAN | no | 0 |  |

- CHECK `ck_offerta_dono_durata_s`: `durata_s IS NULL OR durata_s >= 1`
- INDEX `ix_offerta_dono_offerta_id`: `offerta_id`
- INDEX `ix_offerta_dono_voce_id`: `voce_id`

## `offerta_voce`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `offerta_id` | INTEGER | no |  | → `offerta.id` ON DELETE CASCADE |
| `lato` | VARCHAR(6) | no |  |  |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `quantita` | INTEGER | no | 1 |  |
| `dal_catalogo` | BOOLEAN | no | 0 |  |

- CHECK `ck_offerta_voce_lato`: `lato IN ('dai', 'chiedi')`
- CHECK `ck_offerta_voce_quantita`: `quantita >= 1`
- INDEX `ix_offerta_voce_offerta_id`: `offerta_id`
- INDEX `ix_offerta_voce_oggetto_id`: `oggetto_id`

## `oggetto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `valore` | FLOAT | sì |  |  |
| `peso` | FLOAT | sì |  |  |
| `durabilita_max` | INTEGER | sì |  |  |
| `impilabile` | BOOLEAN | no | 0 |  |
| `livello_richiesto` | INTEGER | sì |  |  |
| `uso_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `uso_consuma` | BOOLEAN | no | 0 |  |
| `uso_vale_se` | VARCHAR(20) | sì |  |  |
| `uso_grado` | INTEGER | sì |  |  |
| `uso_cariche` | INTEGER | sì |  |  |
| `uso_ricarica_s` | FLOAT | sì |  |  |
| `slot_incantesimi` | INTEGER | sì |  |  |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `danno_base` | FLOAT | sì |  |  |
| `uso_valore` | FLOAT | sì |  |  |
| `uso_costo` | BOOLEAN | no | 0 |  |

- CHECK `ck_oggetto_danno_base`: `danno_base IS NULL OR danno_base >= 0`
- CHECK `ck_oggetto_durabilita_max`: `durabilita_max IS NULL OR durabilita_max >= 1`
- CHECK `ck_oggetto_impilabile_cariche`: `impilabile = 0 OR uso_cariche IS NULL`
- CHECK `ck_oggetto_livello_richiesto`: `livello_richiesto IS NULL OR livello_richiesto >= 1`
- CHECK `ck_oggetto_peso`: `peso IS NULL OR peso >= 0`
- CHECK `ck_oggetto_slot_incantesimi`: `slot_incantesimi IS NULL OR slot_incantesimi >= 1`
- CHECK `ck_oggetto_uso_cariche`: `uso_cariche IS NULL OR (uso_id IS NOT NULL AND uso_cariche >= 1)`
- CHECK `ck_oggetto_uso_grado`: `uso_grado IS NULL OR (uso_id IS NOT NULL AND uso_grado >= 1)`
- CHECK `ck_oggetto_uso_ricarica_s`: `uso_ricarica_s IS NULL OR (uso_cariche IS NOT NULL AND uso_ricarica_s >= 1)`
- CHECK `ck_oggetto_uso_vale_se`: `(uso_id IS NULL) = (uso_vale_se IS NULL)`
- CHECK `ck_oggetto_uso_vale_se_valori`: `uso_vale_se IS NULL OR uso_vale_se IN ('indossato', 'posseduto')`
- CHECK `ck_oggetto_uso_valore`: `uso_valore IS NULL OR (uso_id IS NOT NULL AND uso_valore >= 0)`
- CHECK `ck_oggetto_valore`: `valore IS NULL OR valore >= 0`
- INDEX `ix_oggetto_uso_id`: `uso_id`

## `oggetto_categoria`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` ON DELETE CASCADE |
| `categoria_id` | INTEGER | no |  | PK → `categoria_oggetto.voce_id` ON DELETE CASCADE |

- INDEX `ix_oggetto_categoria_categoria_id`: `categoria_id`

## `oggetto_insegna`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `grado_max` | INTEGER | no |  |  |
| `difficolta` | FLOAT | sì |  |  |

- CHECK `ck_oggetto_insegna_difficolta`: `difficolta IS NULL OR difficolta > 0`
- CHECK `ck_oggetto_insegna_grado_max`: `grado_max >= 1`
- INDEX `ix_oggetto_insegna_abilita_id`: `abilita_id`

## `oggetto_istanza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `quantita` | INTEGER | no | 1 |  |
| `alternativa` | INTEGER | sì |  |  |
| `cariche_spese` | INTEGER | no | 0 |  |
| `ricarica_s` | FLOAT | sì |  |  |
| `created_at` | DATETIME | sì | '' |  |
| `suo_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |

- CHECK `ck_oggetto_istanza_alternativa`: `alternativa IS NULL OR alternativa >= 1`
- CHECK `ck_oggetto_istanza_cariche_spese`: `cariche_spese >= 0`
- CHECK `ck_oggetto_istanza_quantita`: `quantita >= 1`
- CHECK `ck_oggetto_istanza_ricarica_s`: `ricarica_s IS NULL OR ricarica_s > 0`
- UNIQUE `uq_oggetto_istanza_suo_portatore_id`: `suo_portatore_id`
- INDEX `ix_oggetto_istanza_oggetto_id`: `oggetto_id`
- INDEX `ix_oggetto_istanza_portatore_id`: `portatore_id`

## `oggetto_parte`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` ON DELETE CASCADE |
| `ordine` | INTEGER | no | 1 |  |
| `testo` | TEXT | no |  |  |
| `modo` | VARCHAR(12) | no | aggiunge |  |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `grado_min` | INTEGER | sì |  |  |

- CHECK `ck_oggetto_parte_grado_min`: `grado_min IS NULL OR (abilita_id IS NOT NULL AND grado_min >= 1)`
- CHECK `ck_oggetto_parte_modo`: `modo IN ('aggiunge', 'sostituisce')`
- CHECK `ck_oggetto_parte_ordine`: `ordine >= 1`
- INDEX `ix_oggetto_parte_abilita_id`: `abilita_id`
- INDEX `ix_oggetto_parte_oggetto_id`: `oggetto_id`

## `oggetto_requisito`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` ON DELETE CASCADE |
| `statistica_id` | INTEGER | no |  | PK → `statistica.voce_id` |
| `valore` | FLOAT | no |  |  |

- CHECK `ck_oggetto_requisito_valore`: `valore > 0`
- INDEX `ix_oggetto_requisito_statistica_id`: `statistica_id`

## `oggetto_slot`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` ON DELETE CASCADE |
| `alternativa` | INTEGER | no |  | PK |
| `slot_id` | INTEGER | no |  | PK → `slot.voce_id` |

- CHECK `ck_oggetto_slot_alternativa`: `alternativa >= 1`

## `opera`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` |
| `base_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `fatta_da_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `progetto_id` | INTEGER | sì |  | → `progetto.voce_id` |
| `lavoro_id` | INTEGER | sì |  | → `lavoro.id` ON DELETE SET NULL |
| `created_at` | DATETIME | sì | '' |  |

- CHECK `ck_opera_base`: `base_id IS NULL OR base_id <> oggetto_id`
- INDEX `ix_opera_base_id`: `base_id`
- INDEX `ix_opera_fatta_da_id`: `fatta_da_id`
- INDEX `ix_opera_lavoro_id`: `lavoro_id`
- INDEX `ix_opera_progetto_id`: `progetto_id`

## `opera_passa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `grado` | INTEGER | no |  |  |

- CHECK `ck_opera_passa_grado`: `grado >= 1`
- INDEX `ix_opera_passa_abilita_id`: `abilita_id`

## `opera_pezzo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `opera_id` | INTEGER | no |  | → `opera.oggetto_id` ON DELETE CASCADE |
| `ordine` | INTEGER | no | 0 |  |
| `promessa` | TEXT | no |  |  |
| `qualita_id` | INTEGER | no |  | → `qualita.voce_id` |
| `potenza` | FLOAT | sì |  |  |
| `difetto_id` | INTEGER | sì |  | → `abilita.voce_id` |

- CHECK `ck_opera_pezzo_ordine`: `ordine >= 0`
- CHECK `ck_opera_pezzo_potenza`: `potenza IS NULL OR potenza >= 0`
- UNIQUE `uq_opera_pezzo_opera_id_ordine`: `opera_id`, `ordine`
- INDEX `ix_opera_pezzo_difetto_id`: `difetto_id`
- INDEX `ix_opera_pezzo_opera_id`: `opera_id`
- INDEX `ix_opera_pezzo_qualita_id`: `qualita_id`

## `particolarita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `istanza_id` | INTEGER | no |  | → `pg_abilita.id` ON DELETE CASCADE |
| `tipo` | VARCHAR(20) | no |  |  |
| `mech` | JSON | no |  |  |
| `mech_versione` | INTEGER | no | 1 |  |
| `concessa_da` | INTEGER | no |  | → `users.id` |
| `grado_nascita` | INTEGER | no |  |  |
| `ciclo` | INTEGER | no |  |  |
| `contesto_dio` | TEXT | sì |  |  |
| `ticket_id` | INTEGER | sì |  | → `tickets.id` ON DELETE SET NULL |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |

- CHECK `ck_particolarita_abilita`: `tipo <> 'specializzazione' OR abilita_id IS NOT NULL`
- CHECK `ck_particolarita_ciclo`: `ciclo >= 1`
- CHECK `ck_particolarita_grado_nascita`: `grado_nascita >= 1`
- CHECK `ck_particolarita_mech_versione`: `mech_versione >= 1`
- CHECK `ck_particolarita_tipo`: `tipo IN ('variante', 'specializzazione')`
- INDEX `ix_particolarita_abilita_id`: `abilita_id`
- INDEX `ix_particolarita_concessa_da`: `concessa_da`
- INDEX `ix_particolarita_istanza_id`: `istanza_id`

## `passaggio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `lavoro_pezzo_id` | INTEGER | no |  | → `lavoro_pezzo.id` ON DELETE CASCADE |
| `maestria` | FLOAT | no |  |  |
| `dado` | FLOAT | no |  |  |
| `malus` | FLOAT | no | 0 |  |
| `risultato` | FLOAT | no |  |  |
| `difficolta` | FLOAT | no |  |  |
| `punti` | INTEGER | no |  |  |
| `critico` | BOOLEAN | no | 0 |  |
| `secondi` | INTEGER | no |  |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `fatica` | FLOAT | sì |  |  |

- INDEX `ix_passaggio_lavoro_pezzo_id`: `lavoro_pezzo_id`

## `passiva_spesa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` ON DELETE CASCADE |
| `scudo` | FLOAT | no |  |  |

- CHECK `ck_passiva_spesa_scudo`: `scudo > 0`
- UNIQUE `uq_passiva_spesa_portatore_id_abilita_id`: `portatore_id`, `abilita_id`
- INDEX `ix_passiva_spesa_abilita_id`: `abilita_id`
- INDEX `ix_passiva_spesa_portatore_id`: `portatore_id`

## `pezzo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` |
| `statistica_id` | INTEGER | no |  | → `statistica.voce_id` |
| `difficolta` | FLOAT | sì |  |  |
| `difetto_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `deriva_da_id` | INTEGER | sì |  | → `pezzo.voce_id` |
| `maestria_id` | INTEGER | sì |  | → `abilita.voce_id` |

- CHECK `ck_pezzo_deriva`: `deriva_da_id IS NULL OR deriva_da_id <> voce_id`
- CHECK `ck_pezzo_difficolta`: `difficolta IS NULL OR difficolta >= 0`
- UNIQUE `uq_pezzo_maestria_id`: `maestria_id`
- INDEX `ix_pezzo_abilita_id`: `abilita_id`
- INDEX `ix_pezzo_deriva_da_id`: `deriva_da_id`
- INDEX `ix_pezzo_difetto_id`: `difetto_id`
- INDEX `ix_pezzo_statistica_id`: `statistica_id`

## `pezzo_ausiliaria`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `pezzo_id` | INTEGER | no |  | PK → `pezzo.voce_id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `ordine` | INTEGER | no | 0 |  |

- CHECK `ck_pezzo_ausiliaria_ordine`: `ordine >= 0`
- INDEX `ix_pezzo_ausiliaria_abilita_id`: `abilita_id`

## `pezzo_effetto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pezzo_id` | INTEGER | no |  | → `pezzo.voce_id` ON DELETE CASCADE |
| `cosa` | VARCHAR(12) | no |  |  |
| `statistica_id` | INTEGER | sì |  | → `statistica.voce_id` |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `status_id` | INTEGER | sì |  | → `status.voce_id` |
| `valore` | FLOAT | sì |  |  |

- CHECK `ck_pezzo_effetto_abilita`: `(cosa = 'abilita') = (abilita_id IS NOT NULL)`
- CHECK `ck_pezzo_effetto_alleggerisce`: `cosa <> 'alleggerisce' OR (valore IS NOT NULL AND valore < 100)`
- CHECK `ck_pezzo_effetto_cosa`: `cosa IN ('danno', 'durabilita', 'statistica', 'abilita', 'requisito', 'uso', 'alleggerisce', 'toglie', 'smonta')`
- CHECK `ck_pezzo_effetto_requisito`: `cosa <> 'requisito' OR valore IS NOT NULL`
- CHECK `ck_pezzo_effetto_statistica`: `(cosa IN ('statistica', 'requisito', 'alleggerisce')) = (statistica_id IS NOT NULL)`
- CHECK `ck_pezzo_effetto_toglie`: `(cosa = 'toglie') = (status_id IS NOT NULL)`
- CHECK `ck_pezzo_effetto_valore`: `valore IS NULL OR valore > 0`
- INDEX `ix_pezzo_effetto_abilita_id`: `abilita_id`
- INDEX `ix_pezzo_effetto_pezzo_id`: `pezzo_id`
- INDEX `ix_pezzo_effetto_statistica_id`: `statistica_id`
- INDEX `ix_pezzo_effetto_status_id`: `status_id`

## `pg_abilita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `pg_abilita.portatore_id` ON DELETE CASCADE; → `portatore.id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` |
| `parent_id` | INTEGER | sì |  | → `pg_abilita.id` ON DELETE CASCADE |
| `grado` | INTEGER | no | 1 |  |
| `pct` | FLOAT | no | 0 |  |
| `cicli_chiusi` | INTEGER | no | 0 |  |
| `usi` | INTEGER | no | 0 |  |
| `acquisita_at` | DATETIME | sì | '' |  |
| `concessione_id` | INTEGER | sì |  | → `concessione.id` ON DELETE CASCADE |
| `provvisoria` | BOOLEAN | no | 0 |  |
| `fuso_in_id` | INTEGER | sì |  | → `pg_abilita.id` ON DELETE CASCADE |
| `particolarita_id` | INTEGER | sì |  | → `particolarita.id` ON DELETE CASCADE |
| `scatto_s` | INTEGER | no | 0 |  |

- CHECK `ck_pg_abilita_cicli_chiusi`: `cicli_chiusi >= 0`
- CHECK `ck_pg_abilita_fuso_in`: `fuso_in_id IS NULL OR (fuso_in_id <> id AND concessione_id IS NULL)`
- CHECK `ck_pg_abilita_grado`: `grado >= 1`
- CHECK `ck_pg_abilita_parent`: `parent_id IS NULL OR parent_id <> id`
- CHECK `ck_pg_abilita_pct`: `pct >= 0 AND pct <= 100`
- CHECK `ck_pg_abilita_una_fonte`: `concessione_id IS NULL OR particolarita_id IS NULL`
- CHECK `ck_pg_abilita_usi`: `usi >= 0`
- UNIQUE `uq_pg_abilita_id_portatore_id`: `id`, `portatore_id`
- INDEX `ix_pg_abilita_abilita_id`: `abilita_id`
- INDEX `ix_pg_abilita_concessione_id`: `concessione_id`
- INDEX `ix_pg_abilita_fuso_in_id`: `fuso_in_id`
- INDEX `ix_pg_abilita_parent_id`: `parent_id`
- INDEX `ix_pg_abilita_particolarita_id`: `particolarita_id`
- INDEX `ix_pg_abilita_portatore_id`: `portatore_id`

## `pg_classe`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `classe_id` | INTEGER | no |  | → `classe.voce_id` |
| `livello_ottenuta` | INTEGER | no | 1 |  |
| `acquisita_at` | DATETIME | sì | '' |  |

- CHECK `ck_pg_classe_livello_ottenuta`: `livello_ottenuta >= 1`
- UNIQUE `uq_pg_classe_portatore_id_classe_id`: `portatore_id`, `classe_id`
- INDEX `ix_pg_classe_classe_id`: `classe_id`
- INDEX `ix_pg_classe_portatore_id`: `portatore_id`

## `pg_risorsa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `risorsa_id` | INTEGER | no |  | → `risorsa.voce_id` |
| `attuale` | FLOAT | sì |  |  |
| `massimo` | FLOAT | sì |  |  |

- CHECK `ck_pg_risorsa_massimo`: `massimo IS NULL OR massimo >= 0`
- UNIQUE `uq_pg_risorsa_portatore_id_risorsa_id`: `portatore_id`, `risorsa_id`
- INDEX `ix_pg_risorsa_portatore_id`: `portatore_id`
- INDEX `ix_pg_risorsa_risorsa_id`: `risorsa_id`

## `pg_statistica`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `statistica_id` | INTEGER | no |  | → `statistica.voce_id` |
| `ordine` | INTEGER | no | 0 |  |
| `iniziale` | FLOAT | no | 0 |  |
| `creazione` | FLOAT | no | 0 |  |
| `investiti` | FLOAT | no | 0 |  |
| `levelup` | FLOAT | no | 0 |  |
| `altro` | FLOAT | no | 0 |  |
| `note` | TEXT | sì |  |  |

- UNIQUE `uq_pg_statistica_portatore_id_statistica_id`: `portatore_id`, `statistica_id`
- INDEX `ix_pg_statistica_portatore_id`: `portatore_id`
- INDEX `ix_pg_statistica_statistica_id`: `statistica_id`

## `pg_talento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `talento_id` | INTEGER | no |  | → `talento.voce_id` |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `acquisito_at` | DATETIME | sì | '' |  |

- UNIQUE `uq_pg_talento_portatore_id_talento_id`: `portatore_id`, `talento_id`
- INDEX `ix_pg_talento_portatore_id`: `portatore_id`
- INDEX `ix_pg_talento_talento_id`: `talento_id`

## `pg_titolo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `titolo_id` | INTEGER | no |  | → `titolo.voce_id` |
| `acquisito_at` | DATETIME | sì | '' |  |
| `unico_blocco` | INTEGER | sì |  |  |

- CHECK `ck_pg_titolo_unico_blocco`: `unico_blocco IS NULL OR unico_blocco = titolo_id`
- UNIQUE `uq_pg_titolo_portatore_id_titolo_id`: `portatore_id`, `titolo_id`
- UNIQUE `uq_pg_titolo_unico_blocco`: `unico_blocco`
- INDEX `ix_pg_titolo_portatore_id`: `portatore_id`
- INDEX `ix_pg_titolo_titolo_id`: `titolo_id`

## `png_alias`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `npc_id` | INTEGER | no |  | → `npcs.id` ON DELETE CASCADE |
| `nome` | VARCHAR(100) | no |  |  |
| `created_at` | DATETIME | sì | '' |  |

- UNIQUE `uq_png_alias_npc_id_nome`: `npc_id`, `nome`
- INDEX `ix_png_alias_npc_id`: `npc_id`

## `png_incontrato`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `npc_id` | INTEGER | no |  | → `npcs.id` ON DELETE CASCADE |
| `ora` | INTEGER | no |  |  |
| `modo` | VARCHAR(10) | no |  |  |
| `created_at` | DATETIME | sì | '' |  |

- CHECK `ck_png_incontrato_modo`: `modo IN ('scontro', 'gesto', 'presentato')`
- CHECK `ck_png_incontrato_ora`: `ora >= 0`
- UNIQUE `uq_png_incontrato_pg_id_npc_id`: `pg_id`, `npc_id`
- INDEX `ix_png_incontrato_npc_id`: `npc_id`
- INDEX `ix_png_incontrato_pg_id`: `pg_id`

## `portatore`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `tipo` | VARCHAR(10) | no |  |  |

- CHECK `ck_portatore_tipo`: `tipo IN ('pg', 'npc', 'creatura', 'copia')`

## `porzione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `nome` | VARCHAR(80) | no |  |  |
| `da_ora` | INTEGER | sì |  |  |
| `a_ora` | INTEGER | sì |  |  |
| `prima_s` | INTEGER | sì |  |  |
| `dopo_s` | INTEGER | sì |  |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` |
| `sessione_ultima` | BOOLEAN | no | 0 |  |
| `generi` | JSON | no |  |  |
| `entita` | JSON | no |  |  |
| `pg_id` | INTEGER | sì |  | → `characters.id` ON DELETE SET NULL |
| `creato_at` | DATETIME | sì | '' |  |

- CHECK `ck_porzione_finestra`: `(da_ora IS NOT NULL AND a_ora IS NOT NULL AND prima_s IS NULL AND dopo_s IS NULL AND a_ora >= da_ora AND sessione_id IS NULL AND sessione_ultima = 0) OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NOT NULL AND dopo_s IS NOT NULL AND prima_s >= 0 AND dopo_s >= 0 AND sessione_id IS NULL AND sessione_ultima = 0) OR (da_ora IS NULL AND a_ora IS NULL AND prima_s IS NULL AND dopo_s IS NULL AND ((sessione_id IS NOT NULL AND sessione_ultima = 0) OR (sessione_id IS NULL AND sessione_ultima = 1)))`
- UNIQUE `uq_porzione_nome`: `nome`
- INDEX `ix_porzione_pg_id`: `pg_id`

## `possedimento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `nome` | VARCHAR(120) | no |  |  |
| `descrizione` | TEXT | no |  |  |
| `tipo_id` | INTEGER | no |  | → `tipo_possedimento.voce_id` |
| `contenitore_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `amm_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `amm_seggio_id` | INTEGER | sì |  | → `seggio.id` ON DELETE SET NULL |
| `capitale` | BOOLEAN | no | 0 |  |
| `partenza` | BOOLEAN | no | 0 |  |
| `portata` | FLOAT | sì |  |  |
| `creato_at` | DATETIME | sì | '' |  |

- CHECK `ck_possedimento_amministratore`: `(amm_portatore_id IS NOT NULL) + (amm_seggio_id IS NOT NULL) <= 1`
- CHECK `ck_possedimento_contenitore`: `contenitore_id IS NULL OR contenitore_id <> id`
- CHECK `ck_possedimento_portata`: `portata IS NULL OR portata >= 0`
- CHECK `ck_possedimento_titolare`: `(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) <= 1`
- INDEX `ix_possedimento_contenitore_id`: `contenitore_id`
- INDEX `ix_possedimento_portatore_id`: `portatore_id`
- INDEX `ix_possedimento_regno_id`: `regno_id`
- INDEX `ix_possedimento_tipo_id`: `tipo_id`

## `possedimento_mercato`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `possedimento_id` | INTEGER | no |  | → `possedimento.id` ON DELETE CASCADE |
| `verso` | VARCHAR(10) | no |  |  |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `categoria_id` | INTEGER | sì |  | → `categoria_oggetto.voce_id` |
| `nota` | VARCHAR(300) | no |  |  |

- CHECK `ck_possedimento_mercato_verso`: `verso IN ('produce', 'cerca')`
- CHECK `ck_possedimento_mercato_voce`: `(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1`
- UNIQUE `uq_possedimento_mercato_possedimento_id_verso_categoria_id`: `possedimento_id`, `verso`, `categoria_id`
- UNIQUE `uq_possedimento_mercato_possedimento_id_verso_oggetto_id`: `possedimento_id`, `verso`, `oggetto_id`
- INDEX `ix_possedimento_mercato_possedimento_id`: `possedimento_id`

## `possedimento_misura`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `possedimento_id` | INTEGER | no |  | PK → `possedimento.id` ON DELETE CASCADE |
| `misura_id` | INTEGER | no |  | PK → `voce.id` |
| `valore` | FLOAT | no |  |  |

## `possedimento_posizione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `possedimento_id` | INTEGER | no |  | → `possedimento.id` ON DELETE CASCADE |
| `piano_id` | INTEGER | no |  | → `voce.id` |
| `x` | FLOAT | no |  |  |
| `y` | FLOAT | no |  |  |
| `da_ora` | INTEGER | no |  |  |
| `a_ora` | INTEGER | sì |  |  |

- CHECK `ck_possedimento_posizione_fine`: `a_ora IS NULL OR a_ora >= da_ora`
- INDEX `ix_possedimento_posizione_piano_id`: `piano_id`
- INDEX `ix_possedimento_posizione_possedimento_id`: `possedimento_id`

## `preset`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `eredita_id` | INTEGER | sì |  | → `preset.voce_id` ON DELETE SET NULL |
| `aspetto_id` | INTEGER | sì |  | → `voce.id` |
| `dati` | JSON | no |  |  |
| `fonti` | JSON | no |  |  |

- INDEX `ix_preset_aspetto_id`: `aspetto_id`
- INDEX `ix_preset_eredita_id`: `eredita_id`

## `preset_ambito`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `preset_id` | INTEGER | no |  | → `preset.voce_id` ON DELETE CASCADE |
| `voce_id` | INTEGER | sì |  | → `voce.id` |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |

- CHECK `ck_preset_ambito_ambito`: `(voce_id IS NOT NULL) + (regno_id IS NOT NULL) + (possedimento_id IS NOT NULL) = 1`
- UNIQUE `uq_preset_ambito_preset_id_possedimento_id`: `preset_id`, `possedimento_id`
- UNIQUE `uq_preset_ambito_preset_id_regno_id`: `preset_id`, `regno_id`
- UNIQUE `uq_preset_ambito_preset_id_voce_id`: `preset_id`, `voce_id`
- INDEX `ix_preset_ambito_possedimento_id`: `possedimento_id`
- INDEX `ix_preset_ambito_preset_id`: `preset_id`
- INDEX `ix_preset_ambito_regno_id`: `regno_id`
- INDEX `ix_preset_ambito_voce_id`: `voce_id`

## `preset_pezzo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `preset_id` | INTEGER | no |  | → `preset.voce_id` ON DELETE CASCADE |
| `voce_id` | INTEGER | no |  | → `voce.id` |
| `elenco` | VARCHAR(20) | sì |  |  |
| `modo` | VARCHAR(10) | no | aggiungi |  |
| `ordine` | INTEGER | no | 0 |  |
| `gruppo` | VARCHAR(40) | sì |  |  |
| `peso` | FLOAT | sì |  |  |
| `probabilita` | INTEGER | sì |  |  |
| `grado_min` | INTEGER | sì |  |  |
| `grado_max` | INTEGER | sì |  |  |
| `quantita_min` | INTEGER | sì |  |  |
| `quantita_max` | INTEGER | sì |  |  |

- CHECK `ck_preset_pezzo_grado`: `(grado_min IS NULL OR (grado_min >= 1 AND grado_min <= 10)) AND (grado_max IS NULL OR (grado_max >= 1 AND grado_max <= 10))`
- CHECK `ck_preset_pezzo_modo`: `modo IN ('aggiungi', 'solo', 'togli')`
- CHECK `ck_preset_pezzo_peso`: `peso IS NULL OR peso >= 0`
- CHECK `ck_preset_pezzo_probabilita`: `probabilita IS NULL OR (probabilita >= 0 AND probabilita <= 100)`
- CHECK `ck_preset_pezzo_quantita`: `(quantita_min IS NULL OR quantita_min >= 0) AND (quantita_max IS NULL OR quantita_max >= 0)`
- UNIQUE `uq_preset_pezzo_preset_id_elenco_gruppo_modo_voce_id`: `preset_id`, `elenco`, `gruppo`, `modo`, `voce_id`
- INDEX `ix_preset_pezzo_preset_id`: `preset_id`
- INDEX `ix_preset_pezzo_voce_id`: `voce_id`

## `pressione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `possedimento_id` | INTEGER | no |  | PK → `possedimento.id` ON DELETE CASCADE |
| `categoria_id` | INTEGER | no |  | PK → `categoria_oggetto.voce_id` ON DELETE CASCADE |
| `valore` | FLOAT | no |  |  |
| `ora` | INTEGER | no |  |  |

- INDEX `ix_pressione_categoria_id`: `categoria_id`

## `pressione_ritocco`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `possedimento_id` | INTEGER | no |  | → `possedimento.id` ON DELETE CASCADE |
| `categoria_id` | INTEGER | no |  | → `categoria_oggetto.voce_id` ON DELETE CASCADE |
| `valore` | FLOAT | no |  |  |
| `motivo` | VARCHAR(200) | no |  |  |
| `autore_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `dopo_scambio_id` | INTEGER | sì |  | → `scambio.id` ON DELETE SET NULL |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_pressione_ritocco_categoria_id`: `categoria_id`
- INDEX `ix_pressione_ritocco_possedimento_id`: `possedimento_id`
- INDEX `ix_pressione_ritocco_sessione_id`: `sessione_id`

## `progetto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `categoria_id` | INTEGER | sì |  | → `categoria_oggetto.voce_id` |
| `livello_richiesto` | INTEGER | sì |  |  |
| `quanti` | INTEGER | no | 1 |  |
| `deriva_da_id` | INTEGER | sì |  | → `progetto.voce_id` |
| `qualita_id` | INTEGER | sì |  | → `qualita.voce_id` |
| `opera_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `grado_richiesto` | INTEGER | sì |  |  |
| `classe_id` | INTEGER | sì |  | → `classe.voce_id` |

- CHECK `ck_progetto_categoria`: `categoria_id IS NULL OR oggetto_id IS NULL`
- CHECK `ck_progetto_deriva`: `deriva_da_id IS NULL OR deriva_da_id <> voce_id`
- CHECK `ck_progetto_grado_richiesto`: `grado_richiesto IS NULL OR grado_richiesto >= 1`
- CHECK `ck_progetto_livello_richiesto`: `livello_richiesto IS NULL OR livello_richiesto >= 1`
- CHECK `ck_progetto_quanti`: `quanti >= 1`
- INDEX `ix_progetto_categoria_id`: `categoria_id`
- INDEX `ix_progetto_classe_id`: `classe_id`
- INDEX `ix_progetto_deriva_da_id`: `deriva_da_id`
- INDEX `ix_progetto_oggetto_id`: `oggetto_id`
- INDEX `ix_progetto_opera_id`: `opera_id`
- INDEX `ix_progetto_qualita_id`: `qualita_id`

## `progetto_pezzo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `progetto_id` | INTEGER | no |  | PK → `progetto.voce_id` ON DELETE CASCADE |
| `pezzo_id` | INTEGER | no |  | PK → `pezzo.voce_id` |
| `ordine` | INTEGER | no | 0 |  |

- CHECK `ck_progetto_pezzo_ordine`: `ordine >= 0`
- INDEX `ix_progetto_pezzo_pezzo_id`: `pezzo_id`

## `progetto_requisito`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `progetto_id` | INTEGER | no |  | PK → `progetto.voce_id` ON DELETE CASCADE |
| `statistica_id` | INTEGER | no |  | PK → `statistica.voce_id` |
| `valore` | FLOAT | no |  |  |

- CHECK `ck_progetto_requisito_valore`: `valore > 0`
- INDEX `ix_progetto_requisito_statistica_id`: `statistica_id`

## `progetto_versione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `progetto_id` | INTEGER | no |  | PK → `progetto.voce_id` ON DELETE CASCADE |
| `voce` | VARCHAR(10) | no |  | PK |
| `passi` | INTEGER | no |  |  |

- CHECK `ck_progetto_versione_passi`: `passi <> 0`
- CHECK `ck_progetto_versione_voce`: `voce IN ('tempo', 'materiali', 'grado', 'requisiti', 'qualita')`

## `qualita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `ordine` | INTEGER | no | 0 |  |
| `punti_minimi` | FLOAT | sì |  |  |
| `moltiplicatore` | FLOAT | no | 1 |  |

- CHECK `ck_qualita_moltiplicatore`: `moltiplicatore >= 0`
- CHECK `ck_qualita_ordine`: `ordine >= 0`

## `rango`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `nome` | VARCHAR(80) | no |  |  |
| `ordine` | INTEGER | no | 0 |  |
| `max_membri` | INTEGER | sì |  |  |
| `capo` | BOOLEAN | sì |  |  |
| `seggio_id` | INTEGER | sì |  | → `seggio.id` ON DELETE SET NULL |
| `guida` | BOOLEAN | no | 0 |  |

- CHECK `ck_rango_capo`: `capo IS NULL OR capo = 1`
- CHECK `ck_rango_capo_uno`: `capo IS NULL OR max_membri = 1`
- CHECK `ck_rango_max_membri`: `max_membri IS NULL OR max_membri >= 1`
- UNIQUE `uq_rango_regno_id_capo`: `regno_id`, `capo`
- UNIQUE `uq_rango_regno_id_nome`: `regno_id`, `nome`
- INDEX `ix_rango_regno_id`: `regno_id`
- INDEX `ix_rango_seggio_id`: `seggio_id`

## `rapporto_razze`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `ordine` | INTEGER | no | 0 |  |
| `voce_id` | INTEGER | no |  | PK → `voce.id` |

## `rarita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `chiave` | VARCHAR(20) | no |  |  |
| `ordine` | INTEGER | no |  |  |
| `arma_base_min` | FLOAT | no | 0 |  |
| `arma_base_max` | FLOAT | sì |  |  |
| `molt_creatura` | FLOAT | no | 1 |  |
| `fino_al_livello` | INTEGER | sì |  |  |
| `valore_oggetto` | FLOAT | sì |  |  |

- CHECK `ck_rarita_arma_base_max`: `arma_base_max IS NULL OR arma_base_max >= arma_base_min`
- CHECK `ck_rarita_arma_base_min`: `arma_base_min >= 0`
- CHECK `ck_rarita_fino_al_livello`: `fino_al_livello IS NULL OR fino_al_livello >= 0`
- CHECK `ck_rarita_molt_creatura`: `molt_creatura >= 0`
- CHECK `ck_rarita_ordine`: `ordine >= 1`
- CHECK `ck_rarita_valore_oggetto`: `valore_oggetto IS NULL OR valore_oggetto >= 0`
- UNIQUE `uq_rarita_chiave`: `chiave`

## `razza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `di_partenza` | BOOLEAN | no | 0 |  |

- UNIQUE INDEX `uq_razza_di_partenza`: `di_partenza`

## `razza_evento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `prima_id` | INTEGER | sì |  | → `razza.voce_id` |
| `dopo_id` | INTEGER | sì |  | → `razza.voce_id` |
| `prima_nome` | VARCHAR(120) | no |  |  |
| `dopo_nome` | VARCHAR(120) | no |  |  |
| `utente_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_razza_evento_dopo_id`: `dopo_id`
- INDEX `ix_razza_evento_portatore_id`: `portatore_id`
- INDEX `ix_razza_evento_prima_id`: `prima_id`
- INDEX `ix_razza_evento_sessione_id`: `sessione_id`

## `regno`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `tipo_id` | INTEGER | no |  | → `voce.id` |
| `max_membri` | INTEGER | sì |  |  |
| `esclusiva` | BOOLEAN | no | 0 |  |
| `chiave` | VARCHAR(40) | sì |  |  |
| `opportunita` | TEXT | no |  |  |
| `forma_governo_id` | INTEGER | sì |  | → `voce.id` |
| `moneta_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `baratto` | BOOLEAN | no | 0 |  |
| `accesso` | VARCHAR(12) | no | aperto |  |
| `motivo` | VARCHAR(200) | no |  |  |
| `stile` | VARCHAR(40) | no |  |  |
| `atmosfera` | VARCHAR(200) | no |  |  |
| `adatto_a` | VARCHAR(200) | no |  |  |
| `colore` | VARCHAR(7) | no |  |  |
| `icona` | VARCHAR(20) | no |  |  |
| `exp_modo` | VARCHAR(8) | no | divisa |  |
| `sede_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `nel_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |

- CHECK `ck_regno_accesso`: `accesso IN ('aperto', 'consigliato', 'chiuso', 'nascosto')`
- CHECK `ck_regno_exp_modo`: `exp_modo IN ('intera', 'divisa')`
- UNIQUE `uq_regno_chiave`: `chiave`
- INDEX `ix_regno_forma_governo_id`: `forma_governo_id`
- INDEX `ix_regno_moneta_id`: `moneta_id`
- INDEX `ix_regno_nel_regno_id`: `nel_regno_id`
- INDEX `ix_regno_sede_id`: `sede_id`
- INDEX `ix_regno_tipo_id`: `tipo_id`

## `regno_cambio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `moneta_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `in_moneta_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `tasso` | FLOAT | no |  |  |

- CHECK `ck_regno_cambio_monete`: `moneta_id <> in_moneta_id`
- CHECK `ck_regno_cambio_tasso`: `tasso > 0`
- UNIQUE `uq_regno_cambio_regno_id_moneta_id_in_moneta_id`: `regno_id`, `moneta_id`, `in_moneta_id`
- INDEX `ix_regno_cambio_regno_id`: `regno_id`

## `regno_culto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `dio_id` | INTEGER | no |  | → `dio.voce_id` ON DELETE CASCADE |
| `quota` | INTEGER | no |  |  |

- CHECK `ck_regno_culto_quota`: `quota >= 1 AND quota <= 100`
- UNIQUE `uq_regno_culto_regno_id_dio_id`: `regno_id`, `dio_id`
- INDEX `ix_regno_culto_dio_id`: `dio_id`
- INDEX `ix_regno_culto_regno_id`: `regno_id`

## `regno_evento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `genere` | VARCHAR(20) | no |  |  |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `seggio_id` | INTEGER | sì |  | → `seggio.id` ON DELETE SET NULL |
| `innesco_id` | INTEGER | sì |  | → `innesco.id` ON DELETE SET NULL |
| `da_nome` | VARCHAR(160) | no |  |  |
| `a_nome` | VARCHAR(160) | no |  |  |
| `dati` | JSON | sì |  |  |
| `nota` | VARCHAR(500) | no |  |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- CHECK `ck_regno_evento_genere`: `genere IN ('passaggio', 'insediamento', 'registrazione')`
- INDEX `ix_regno_evento_innesco_id`: `innesco_id`
- INDEX `ix_regno_evento_possedimento_id`: `possedimento_id`
- INDEX `ix_regno_evento_regno_id`: `regno_id`
- INDEX `ix_regno_evento_seggio_id`: `seggio_id`
- INDEX `ix_regno_evento_sessione_id`: `sessione_id`

## `regno_mercato`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `verso` | VARCHAR(10) | no |  |  |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `categoria_id` | INTEGER | sì |  | → `categoria_oggetto.voce_id` |
| `nota` | VARCHAR(300) | no |  |  |

- CHECK `ck_regno_mercato_verso`: `verso IN ('produce', 'cerca')`
- CHECK `ck_regno_mercato_voce`: `(oggetto_id IS NOT NULL) + (categoria_id IS NOT NULL) = 1`
- UNIQUE `uq_regno_mercato_regno_id_verso_categoria_id`: `regno_id`, `verso`, `categoria_id`
- UNIQUE `uq_regno_mercato_regno_id_verso_oggetto_id`: `regno_id`, `verso`, `oggetto_id`
- INDEX `ix_regno_mercato_regno_id`: `regno_id`

## `regno_popolo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `razza_id` | INTEGER | no |  | → `razza.voce_id` |
| `quota` | INTEGER | no |  |  |

- CHECK `ck_regno_popolo_quota`: `quota >= 1 AND quota <= 100`
- UNIQUE `uq_regno_popolo_regno_id_razza_id`: `regno_id`, `razza_id`
- INDEX `ix_regno_popolo_razza_id`: `razza_id`
- INDEX `ix_regno_popolo_regno_id`: `regno_id`

## `regno_relazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `altro_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `tipo_id` | INTEGER | no |  | → `voce.id` |
| `dall_ora` | INTEGER | no |  |  |
| `all_ora` | INTEGER | sì |  |  |
| `pubblica` | BOOLEAN | no | 1 |  |
| `vista` | BOOLEAN | no | 0 |  |
| `nota` | VARCHAR(500) | no |  |  |

- CHECK `ck_regno_relazione_due_regni`: `regno_id <> altro_id`
- CHECK `ck_regno_relazione_fine`: `all_ora IS NULL OR all_ora >= dall_ora`
- INDEX `ix_regno_relazione_altro_id`: `altro_id`
- INDEX `ix_regno_relazione_regno_id`: `regno_id`
- INDEX `ix_regno_relazione_tipo_id`: `tipo_id`

## `regola`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `chiave` | VARCHAR(40) | no |  | PK |
| `valore` | FLOAT | no |  |  |

- CHECK `ck_regola_valore`: `valore >= 0`

## `regola_cambio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `chiave` | VARCHAR(40) | no |  |  |
| `prima` | FLOAT | sì |  |  |
| `dopo` | FLOAT | no |  |  |
| `utente_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_regola_cambio_chiave`: `chiave`
- INDEX `ix_regola_cambio_sessione_id`: `sessione_id`
- INDEX `ix_regola_cambio_utente_id`: `utente_id`

## `reputazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `npc_id` | INTEGER | sì |  | → `npcs.id` ON DELETE CASCADE |
| `dio_id` | INTEGER | sì |  | → `dio.voce_id` ON DELETE CASCADE |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `valore` | INTEGER | no | 0 |  |

- CHECK `ck_reputazione_bersaglio`: `(npc_id IS NOT NULL) + (dio_id IS NOT NULL) + (regno_id IS NOT NULL) = 1`
- UNIQUE `uq_reputazione_portatore_id_dio_id`: `portatore_id`, `dio_id`
- UNIQUE `uq_reputazione_portatore_id_npc_id`: `portatore_id`, `npc_id`
- UNIQUE `uq_reputazione_portatore_id_regno_id`: `portatore_id`, `regno_id`
- INDEX `ix_reputazione_dio_id`: `dio_id`
- INDEX `ix_reputazione_npc_id`: `npc_id`
- INDEX `ix_reputazione_portatore_id`: `portatore_id`
- INDEX `ix_reputazione_regno_id`: `regno_id`

## `reputazione_evento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `npc_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `dio_id` | INTEGER | sì |  | → `dio.voce_id` ON DELETE SET NULL |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `bersaglio_nome` | VARCHAR(120) | no |  |  |
| `delta` | INTEGER | no |  |  |
| `valore_dopo` | INTEGER | no |  |  |
| `motivo` | VARCHAR(500) | no |  |  |
| `origine` | VARCHAR(20) | no |  |  |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE SET NULL |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- CHECK `ck_reputazione_evento_origine`: `origine IN ('master', 'missione', 'innesco', 'conversione')`
- INDEX `ix_reputazione_evento_dio_id`: `dio_id`
- INDEX `ix_reputazione_evento_npc_id`: `npc_id`
- INDEX `ix_reputazione_evento_partecipazione_id`: `partecipazione_id`
- INDEX `ix_reputazione_evento_portatore_id`: `portatore_id`
- INDEX `ix_reputazione_evento_regno_id`: `regno_id`
- INDEX `ix_reputazione_evento_sessione_id`: `sessione_id`

## `requisito_ingresso`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `tipo_id` | INTEGER | sì |  | → `voce.id` ON DELETE CASCADE |
| `genere` | VARCHAR(20) | no |  |  |
| `voce_id` | INTEGER | sì |  | → `voce.id` ON DELETE CASCADE |
| `livello` | INTEGER | sì |  |  |

- CHECK `ck_requisito_ingresso_genere`: `genere IN ('cittadinanza', 'razza', 'livello', 'titolo', 'classe')`
- CHECK `ck_requisito_ingresso_livello`: `(genere = 'livello') = (livello IS NOT NULL)`
- CHECK `ck_requisito_ingresso_livello_min`: `livello IS NULL OR livello >= 1`
- CHECK `ck_requisito_ingresso_proprietario`: `(regno_id IS NOT NULL) + (tipo_id IS NOT NULL) = 1`
- CHECK `ck_requisito_ingresso_voce`: `(genere = 'livello') = (voce_id IS NULL)`
- INDEX `ix_requisito_ingresso_regno_id`: `regno_id`
- INDEX `ix_requisito_ingresso_tipo_id`: `tipo_id`

## `revoked_tokens`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `jti` | VARCHAR(64) | no |  | PK |
| `exp` | INTEGER | no |  |  |

- INDEX `ix_revoked_tokens_exp`: `exp`

## `ricarica`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` ON DELETE CASCADE |
| `secondi` | FLOAT | no | 0 |  |
| `lunga` | BOOLEAN | no | 0 |  |
| `usi` | INTEGER | no | 0 |  |

- CHECK `ck_ricarica_in_corso`: `secondi > 0 OR usi > 0`
- CHECK `ck_ricarica_secondi`: `secondi >= 0`
- CHECK `ck_ricarica_usi`: `usi >= 0`
- UNIQUE `uq_ricarica_portatore_id_abilita_id`: `portatore_id`, `abilita_id`
- INDEX `ix_ricarica_abilita_id`: `abilita_id`
- INDEX `ix_ricarica_portatore_id`: `portatore_id`

## `ricompensa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `scontro_id` | INTEGER | sì |  | → `scontri.id` ON DELETE SET NULL |
| `incontro_id` | INTEGER | sì |  | → `forge_entries.id` ON DELETE SET NULL |
| `partecipazione_id` | INTEGER | sì |  | → `missione_partecipazione.id` ON DELETE SET NULL |
| `exp_pct` | FLOAT | sì |  |  |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `quantita` | INTEGER | sì |  |  |
| `da_creatura_id` | INTEGER | sì |  | → `creatura_istanza.id` ON DELETE SET NULL |
| `assegnata_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- CHECK `ck_ricompensa_cosa`: `(exp_pct IS NULL) <> (oggetto_id IS NULL)`
- CHECK `ck_ricompensa_exp_pct`: `exp_pct IS NULL OR exp_pct >= 0`
- CHECK `ck_ricompensa_quantita`: `(oggetto_id IS NULL) = (quantita IS NULL)`
- CHECK `ck_ricompensa_quantita_positiva`: `quantita IS NULL OR quantita >= 1`
- INDEX `ix_ricompensa_incontro_id`: `incontro_id`
- INDEX `ix_ricompensa_oggetto_id`: `oggetto_id`
- INDEX `ix_ricompensa_partecipazione_id`: `partecipazione_id`
- INDEX `ix_ricompensa_pg_id`: `pg_id`
- INDEX `ix_ricompensa_scontro_id`: `scontro_id`
- INDEX `ix_ricompensa_sessione_id`: `sessione_id`

## `ricordo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `di_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `di_legame_id` | INTEGER | sì |  | → `legami.id` ON DELETE SET NULL |
| `di_segreto_id` | INTEGER | sì |  | → `segreti_legami.id` ON DELETE SET NULL |
| `di_missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE SET NULL |
| `di_obiettivo_id` | INTEGER | sì |  | → `missione_obiettivo.id` ON DELETE SET NULL |
| `di_finale_id` | INTEGER | sì |  | → `missione_finale.id` ON DELETE SET NULL |
| `di_relazione_id` | INTEGER | sì |  | → `regno_relazione.id` ON DELETE SET NULL |
| `di_innesco_id` | INTEGER | sì |  | → `innesco.id` ON DELETE SET NULL |
| `di_seggio_id` | INTEGER | sì |  | → `seggio.id` ON DELETE SET NULL |
| `di_vassallaggio_id` | INTEGER | sì |  | → `vassallaggio.id` ON DELETE SET NULL |
| `di_evento_id` | INTEGER | sì |  | → `regno_evento.id` ON DELETE SET NULL |
| `di_reputazione_evento_id` | INTEGER | sì |  | → `reputazione_evento.id` ON DELETE SET NULL |
| `di_posizione_id` | INTEGER | sì |  | → `possedimento_posizione.id` ON DELETE SET NULL |
| `di_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `di_parte_id` | INTEGER | sì |  | → `oggetto_parte.id` ON DELETE SET NULL |
| `di_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `di_terreno_id` | INTEGER | sì |  | → `terreno_caccia.id` ON DELETE SET NULL |
| `campo` | VARCHAR(20) | no |  |  |
| `grado` | INTEGER | no |  |  |
| `nome` | VARCHAR(250) | no |  |  |
| `valore` | JSON | no |  |  |
| `ora` | INTEGER | no |  |  |
| `vista_fino` | INTEGER | no |  |  |
| `fonte` | VARCHAR(10) | no |  |  |
| `da_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `scontro_id` | INTEGER | sì |  | → `scontri.id` ON DELETE SET NULL |
| `saputo` | INTEGER | sì |  |  |
| `da_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE SET NULL |
| `origine_id` | INTEGER | sì |  | → `ricordo.id` ON DELETE SET NULL |
| `created_at` | DATETIME | sì | '' |  |

- CHECK `ck_ricordo_campo`: `campo IN ('', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame', 'routine', 'dove', 'governo', 'numeri')`
- CHECK `ck_ricordo_chi`: `(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) = 1`
- CHECK `ck_ricordo_dato`: `(di_portatore_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) + (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) + (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) + (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) + (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) + (di_regno_id IS NOT NULL) + (di_parte_id IS NOT NULL) + (di_possedimento_id IS NOT NULL) + (di_terreno_id IS NOT NULL) <= 1`
- CHECK `ck_ricordo_fonte`: `fonte IN ('scontro', 'gesto', 'master', 'altri', 'archivio', 'status')`
- CHECK `ck_ricordo_grado`: `grado >= 1 AND grado <= 4`
- CHECK `ck_ricordo_ora`: `ora >= 0 AND vista_fino >= ora`
- CHECK `ck_ricordo_saputo`: `fonte NOT IN ('altri', 'archivio') OR saputo IS NOT NULL`
- INDEX `ix_ricordo_da_portatore_id`: `da_portatore_id`
- INDEX `ix_ricordo_da_regno_id`: `da_regno_id`
- INDEX `ix_ricordo_di_evento_id`: `di_evento_id`
- INDEX `ix_ricordo_di_finale_id`: `di_finale_id`
- INDEX `ix_ricordo_di_innesco_id`: `di_innesco_id`
- INDEX `ix_ricordo_di_legame_id`: `di_legame_id`
- INDEX `ix_ricordo_di_missione_id`: `di_missione_id`
- INDEX `ix_ricordo_di_obiettivo_id`: `di_obiettivo_id`
- INDEX `ix_ricordo_di_parte_id`: `di_parte_id`
- INDEX `ix_ricordo_di_portatore_id`: `di_portatore_id`
- INDEX `ix_ricordo_di_posizione_id`: `di_posizione_id`
- INDEX `ix_ricordo_di_possedimento_id`: `di_possedimento_id`
- INDEX `ix_ricordo_di_regno_id`: `di_regno_id`
- INDEX `ix_ricordo_di_relazione_id`: `di_relazione_id`
- INDEX `ix_ricordo_di_reputazione_evento_id`: `di_reputazione_evento_id`
- INDEX `ix_ricordo_di_seggio_id`: `di_seggio_id`
- INDEX `ix_ricordo_di_segreto_id`: `di_segreto_id`
- INDEX `ix_ricordo_di_terreno_id`: `di_terreno_id`
- INDEX `ix_ricordo_di_vassallaggio_id`: `di_vassallaggio_id`
- INDEX `ix_ricordo_origine_id`: `origine_id`
- INDEX `ix_ricordo_portatore_id`: `portatore_id`
- INDEX `ix_ricordo_regno_id`: `regno_id`
- INDEX `ix_ricordo_scontro_id`: `scontro_id`

## `rientro`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `segreto_hash` | VARCHAR(64) | no |  |  |
| `account_id` | INTEGER | no |  | → `users.id` ON DELETE CASCADE |
| `creato_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `creato_at` | DATETIME | sì | '' |  |
| `scade_at` | DATETIME | no |  |  |
| `usato_at` | DATETIME | sì |  |  |
| `ritirato_at` | DATETIME | sì |  |  |

- CHECK `ck_rientro_stato`: `usato_at IS NULL OR ritirato_at IS NULL`
- INDEX `ix_rientro_account_id`: `account_id`
- UNIQUE INDEX `ix_rientro_segreto_hash`: `segreto_hash`

## `risorsa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `codice` | VARCHAR(10) | no |  |  |
| `colore` | VARCHAR(20) | no |  |  |
| `formula_max_id` | INTEGER | no |  | → `formula.id` |
| `aspetto` | VARCHAR(8) | no | barra |  |

- CHECK `ck_risorsa_aspetto`: `aspetto IN ('barra', 'tacche')`
- UNIQUE `uq_risorsa_codice`: `codice`

## `risorsa_rigenerazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `risorsa_id` | INTEGER | no |  | → `risorsa.voce_id` |
| `contesto_id` | INTEGER | no |  | → `contesto.voce_id` |
| `formula_id` | INTEGER | no |  | → `formula.id` |
| `ogni_secondi` | INTEGER | no |  |  |
| `chiave` | VARCHAR(40) | sì |  |  |
| `etichetta` | VARCHAR(120) | sì |  |  |
| `unita` | VARCHAR(40) | no |  |  |

- CHECK `ck_risorsa_rigenerazione_ogni_secondi`: `ogni_secondi > 0`
- UNIQUE `uq_risorsa_rigenerazione_chiave`: `chiave`
- UNIQUE `uq_risorsa_rigenerazione_risorsa_id_contesto_id`: `risorsa_id`, `contesto_id`
- INDEX `ix_risorsa_rigenerazione_contesto_id`: `contesto_id`
- INDEX `ix_risorsa_rigenerazione_risorsa_id`: `risorsa_id`

## `roll_nodo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `roll_id` | INTEGER | no |  | PK → `rolls.id` ON DELETE CASCADE |
| `istanza_id` | INTEGER | no |  | PK → `pg_abilita.id` ON DELETE CASCADE |
| `mod` | INTEGER | no | 0 |  |
| `testo` | VARCHAR(200) | no |  |  |

- INDEX `ix_roll_nodo_istanza_id`: `istanza_id`

## `roll_oggetto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `roll_id` | INTEGER | no |  | PK → `rolls.id` ON DELETE CASCADE |
| `istanza_id` | INTEGER | no |  | PK |
| `oggetto_id` | INTEGER | no |  | → `oggetto.voce_id` |
| `mod` | INTEGER | no | 0 |  |
| `testo` | VARCHAR(200) | no |  |  |

- INDEX `ix_roll_oggetto_oggetto_id`: `oggetto_id`

## `roll_requests`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `char_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `what` | VARCHAR(80) | no |  |  |
| `note` | VARCHAR(200) | no | '' |  |
| `status` | VARCHAR(10) | no | 'aperta' |  |
| `roll_id` | INTEGER | sì |  | → `rolls.id` ON DELETE SET NULL |
| `created_at` | DATETIME | sì | '' |  |
| `soglia` | INTEGER | sì |  |  |
| `call` | VARCHAR(10) | sì |  |  |

- INDEX `ix_roll_requests_char_id`: `char_id`

## `roll_rettifica`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `roll_id` | INTEGER | no |  | → `rolls.id` ON DELETE CASCADE |
| `autore_id` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `mod` | INTEGER | no | 0 |  |
| `soglia` | INTEGER | sì |  |  |
| `motivo` | VARCHAR(200) | no |  |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_roll_rettifica_roll_id`: `roll_id`
- INDEX `ix_roll_rettifica_sessione_id`: `sessione_id`

## `roll_talento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `roll_id` | INTEGER | no |  | PK → `rolls.id` ON DELETE CASCADE |
| `talento_id` | INTEGER | no |  | PK → `talento.voce_id` |
| `mod` | INTEGER | no | 0 |  |
| `testo` | VARCHAR(200) | no |  |  |

- INDEX `ix_roll_talento_talento_id`: `talento_id`

## `roll_titolo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `roll_id` | INTEGER | no |  | PK → `rolls.id` ON DELETE CASCADE |
| `titolo_id` | INTEGER | no |  | PK → `titolo.voce_id` |
| `mod` | INTEGER | no | 0 |  |
| `testo` | VARCHAR(200) | no |  |  |

- INDEX `ix_roll_titolo_titolo_id`: `titolo_id`

## `rolls`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `char_id` | INTEGER | sì |  | → `characters.id` ON DELETE CASCADE |
| `author_id` | INTEGER | sì |  | → `users.id` |
| `reason` | VARCHAR(120) | no | '' |  |
| `tens` | INTEGER | no |  |  |
| `units` | INTEGER | no |  |  |
| `natural` | INTEGER | no |  |  |
| `mods` | JSON | no |  |  |
| `total` | INTEGER | no |  |  |
| `call` | VARCHAR(10) | sì |  |  |
| `crit` | VARCHAR(15) | sì |  |  |
| `secret` | BOOLEAN | no | False |  |
| `request_id` | INTEGER | sì |  | → `roll_requests.id` ON DELETE SET NULL |
| `soglia` | INTEGER | sì |  |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_rolls_char_id`: `char_id`
- INDEX `ix_rolls_sessione_id`: `sessione_id`

## `routine`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `nome` | VARCHAR(120) | no |  |  |
| `contesto_id` | INTEGER | no |  | → `contesto.voce_id` |
| `stato` | VARCHAR(12) | no | proposta |  |
| `priorita` | INTEGER | no | 0 |  |
| `stop` | JSON | sì |  |  |
| `pet_giu` | INTEGER | sì |  |  |
| `pet_sotto_pct` | INTEGER | sì |  |  |
| `innesco_id` | INTEGER | sì |  | → `innesco.id` ON DELETE SET NULL |
| `ticket_id` | INTEGER | sì |  | → `tickets.id` ON DELETE SET NULL |
| `creato_at` | DATETIME | sì | '' |  |

- CHECK `ck_routine_pet_giu`: `pet_giu IS NULL OR pet_giu >= 1`
- CHECK `ck_routine_pet_sotto_pct`: `pet_sotto_pct IS NULL OR (pet_sotto_pct >= 1 AND pet_sotto_pct <= 99)`
- CHECK `ck_routine_stato`: `stato IN ('proposta', 'approvata', 'rifiutata')`
- UNIQUE `uq_routine_innesco_id`: `innesco_id`
- INDEX `ix_routine_contesto_id`: `contesto_id`
- INDEX `ix_routine_pg_id`: `pg_id`
- INDEX `ix_routine_ticket_id`: `ticket_id`

## `routine_compagno`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `routine_id` | INTEGER | no |  | PK → `routine.id` ON DELETE CASCADE |
| `portatore_id` | INTEGER | no |  | PK → `portatore.id` ON DELETE CASCADE |
| `risposta` | VARCHAR(12) | no | invitato |  |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |

- CHECK `ck_routine_compagno_risposta`: `risposta IN ('invitato', 'accettato', 'rifiutato')`
- INDEX `ix_routine_compagno_abilita_id`: `abilita_id`
- INDEX `ix_routine_compagno_portatore_id`: `portatore_id`

## `routine_esito`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `routine_id` | INTEGER | sì |  | → `routine.id` ON DELETE SET NULL |
| `innesco_id` | INTEGER | sì |  | → `innesco.id` ON DELETE SET NULL |
| `richiesta_id` | INTEGER | sì |  | → `tickets.id` ON DELETE SET NULL |
| `nome` | VARCHAR(120) | no |  |  |
| `contesto_id` | INTEGER | no |  | → `contesto.voce_id` |
| `inizio` | INTEGER | no |  |  |
| `fine` | INTEGER | no |  |  |
| `giri` | INTEGER | no | 0 |  |
| `vissuto_s` | INTEGER | no | 0 |  |
| `stop_risorsa_id` | INTEGER | sì |  | → `risorsa.voce_id` |
| `stop_pct` | INTEGER | sì |  |  |
| `stop_oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `stop_grado` | INTEGER | sì |  |  |
| `caduto` | BOOLEAN | no | 0 |  |
| `caduto_status_id` | INTEGER | sì |  | → `status.voce_id` |
| `caduto_oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `scontro_id` | INTEGER | sì |  | → `scontri.id` ON DELETE SET NULL |
| `avvisi` | JSON | no |  |  |

- CHECK `ck_routine_esito_caduto`: `caduto OR (caduto_status_id IS NULL AND caduto_oggetto_id IS NULL)`
- CHECK `ck_routine_esito_periodo`: `inizio >= 0 AND fine > inizio`
- CHECK `ck_routine_esito_quanto`: `giri >= 0 AND vissuto_s >= 0`
- CHECK `ck_routine_esito_stop`: `(stop_risorsa_id IS NULL) = (stop_pct IS NULL)`
- CHECK `ck_routine_esito_stop_oggetto`: `(stop_oggetto_id IS NULL) = (stop_grado IS NULL)`
- INDEX `ix_routine_esito_caduto_oggetto_id`: `caduto_oggetto_id`
- INDEX `ix_routine_esito_caduto_status_id`: `caduto_status_id`
- INDEX `ix_routine_esito_contesto_id`: `contesto_id`
- INDEX `ix_routine_esito_innesco_id`: `innesco_id`
- INDEX `ix_routine_esito_pg_id_inizio`: `pg_id`, `inizio`
- INDEX `ix_routine_esito_richiesta_id`: `richiesta_id`
- INDEX `ix_routine_esito_routine_id`: `routine_id`
- INDEX `ix_routine_esito_scontro_id`: `scontro_id`
- INDEX `ix_routine_esito_stop_oggetto_id`: `stop_oggetto_id`
- INDEX `ix_routine_esito_stop_risorsa_id`: `stop_risorsa_id`

## `routine_esito_bottino`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `esito_id` | INTEGER | no |  | PK → `routine_esito.id` ON DELETE CASCADE |
| `oggetto_id` | INTEGER | no |  | PK → `oggetto.voce_id` |
| `quantita` | INTEGER | no |  |  |

- CHECK `ck_routine_esito_bottino_quantita`: `quantita >= 1`
- INDEX `ix_routine_esito_bottino_oggetto_id`: `oggetto_id`

## `routine_esito_preda`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `esito_id` | INTEGER | no |  | → `routine_esito.id` ON DELETE CASCADE |
| `specie_id` | INTEGER | no |  | → `creatura.voce_id` |
| `livello` | INTEGER | no |  |  |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `finale` | VARCHAR(12) | no |  |  |
| `quante` | INTEGER | no |  |  |
| `exp_pct` | FLOAT | no | 0 |  |

- CHECK `ck_routine_esito_preda_finale`: `finale IN ('vinta', 'fuggita', 'persa', 'al_tavolo')`
- CHECK `ck_routine_esito_preda_quante`: `quante >= 1 AND exp_pct >= 0`
- INDEX `ix_routine_esito_preda_esito_id`: `esito_id`
- INDEX `ix_routine_esito_preda_specie_id`: `specie_id`

## `routine_esito_risorsa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `esito_id` | INTEGER | no |  | PK → `routine_esito.id` ON DELETE CASCADE |
| `risorsa_id` | INTEGER | no |  | PK → `risorsa.voce_id` |
| `spesa` | FLOAT | no | 0 |  |
| `prima` | FLOAT | no |  |  |
| `dopo` | FLOAT | no |  |  |

- CHECK `ck_routine_esito_risorsa_spesa`: `spesa >= 0`
- INDEX `ix_routine_esito_risorsa_risorsa_id`: `risorsa_id`

## `routine_esito_uso`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `esito_id` | INTEGER | no |  | PK → `routine_esito.id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `volte` | INTEGER | no |  |  |

- CHECK `ck_routine_esito_uso_volte`: `volte >= 1`
- INDEX `ix_routine_esito_uso_abilita_id`: `abilita_id`

## `routine_passo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `routine_id` | INTEGER | no |  | → `routine.id` ON DELETE CASCADE |
| `ordine` | INTEGER | no |  |  |
| `abilita_id` | INTEGER | sì |  | → `abilita.voce_id` |
| `specie_id` | INTEGER | sì |  | → `creatura.voce_id` |
| `terreno_id` | INTEGER | sì |  | → `terreno_caccia.id` |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` |
| `durata_s` | INTEGER | sì |  |  |
| `copia_id` | INTEGER | sì |  | → `oggetto_istanza.id` ON DELETE SET NULL |
| `sua_copia` | BOOLEAN | no | 0 |  |
| `progetto_id` | INTEGER | sì |  | → `progetto.voce_id` |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |

- CHECK `ck_routine_passo_dove`: `progetto_id IS NOT NULL OR possedimento_id IS NULL`
- CHECK `ck_routine_passo_durata_s`: `durata_s IS NULL OR durata_s > 0`
- CHECK `ck_routine_passo_ordine`: `ordine >= 0`
- CHECK `ck_routine_passo_preda`: `(specie_id IS NULL) = (terreno_id IS NULL)`
- CHECK `ck_routine_passo_quanto_dura`: `durata_s IS NOT NULL OR specie_id IS NOT NULL`
- CHECK `ck_routine_passo_raccolta`: `progetto_id IS NULL OR (abilita_id IS NULL AND specie_id IS NULL AND oggetto_id IS NULL)`
- CHECK `ck_routine_passo_sua_copia`: `sua_copia OR copia_id IS NULL`
- UNIQUE `uq_routine_passo_routine_id_ordine`: `routine_id`, `ordine`
- INDEX `ix_routine_passo_abilita_id`: `abilita_id`
- INDEX `ix_routine_passo_copia_id`: `copia_id`
- INDEX `ix_routine_passo_oggetto_id`: `oggetto_id`
- INDEX `ix_routine_passo_possedimento_id`: `possedimento_id`
- INDEX `ix_routine_passo_progetto_id`: `progetto_id`
- INDEX `ix_routine_passo_routine_id`: `routine_id`
- INDEX `ix_routine_passo_specie_id`: `specie_id`
- INDEX `ix_routine_passo_terreno_id`: `terreno_id`

## `routine_passo_pet`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `passo_id` | INTEGER | no |  | PK → `routine_passo.id` ON DELETE CASCADE |
| `esemplare_id` | INTEGER | no |  | PK → `creatura_istanza.id` ON DELETE CASCADE |
| `ordine` | INTEGER | no |  |  |

- CHECK `ck_routine_passo_pet_ordine`: `ordine >= 0`
- UNIQUE `uq_routine_passo_pet_passo_id_ordine`: `passo_id`, `ordine`
- INDEX `ix_routine_passo_pet_esemplare_id`: `esemplare_id`

## `scala_reputazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `bersaglio` | VARCHAR(20) | no |  |  |
| `tipo_organizzazione_id` | INTEGER | sì |  | → `voce.id` ON DELETE CASCADE |
| `portata` | INTEGER | no |  |  |

- CHECK `ck_scala_reputazione_bersaglio`: `bersaglio IN ('png', 'dio', 'organizzazione', 'affinita')`
- CHECK `ck_scala_reputazione_portata`: `portata >= 1`
- CHECK `ck_scala_reputazione_tipo`: `tipo_organizzazione_id IS NULL OR bersaglio = 'organizzazione'`
- UNIQUE `uq_scala_reputazione_bersaglio_tipo_organizzazione_id`: `bersaglio`, `tipo_organizzazione_id`
- INDEX `ix_scala_reputazione_tipo_organizzazione_id`: `tipo_organizzazione_id`

## `scambio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE SET NULL |
| `eseguito_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `offerta_id` | INTEGER | sì |  | → `offerta.id` ON DELETE SET NULL |
| `agisce_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `controparte_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `prezzo` | FLOAT | sì |  |  |
| `scarto` | FLOAT | sì |  |  |
| `annulla_scambio_id` | INTEGER | sì |  | → `scambio.id` ON DELETE SET NULL |
| `innesco_id` | INTEGER | sì |  | → `innesco.id` ON DELETE SET NULL |
| `ora_mondo` | INTEGER | sì |  |  |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- UNIQUE `uq_scambio_annulla_scambio_id`: `annulla_scambio_id`
- INDEX `ix_scambio_agisce_portatore_id`: `agisce_portatore_id`
- INDEX `ix_scambio_controparte_portatore_id`: `controparte_portatore_id`
- INDEX `ix_scambio_innesco_id`: `innesco_id`
- INDEX `ix_scambio_offerta_id`: `offerta_id`
- INDEX `ix_scambio_possedimento_id`: `possedimento_id`
- INDEX `ix_scambio_sessione_id`: `sessione_id`

## `scambio_riga`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `scambio_id` | INTEGER | no |  | → `scambio.id` ON DELETE CASCADE |
| `ordine` | INTEGER | no |  |  |
| `oggetto_id` | INTEGER | sì |  | → `oggetto.voce_id` ON DELETE SET NULL |
| `passo` | VARCHAR(10) | no |  |  |
| `testo` | VARCHAR(300) | no |  |  |
| `effetto` | VARCHAR(60) | no |  |  |
| `totale` | FLOAT | sì |  |  |

- CHECK `ck_scambio_riga_passo`: `passo IN ('valore', 'mercato', 'scarto', 'pagamento')`
- INDEX `ix_scambio_riga_oggetto_id`: `oggetto_id`
- INDEX `ix_scambio_riga_scambio_id`: `scambio_id`

## `scontri`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `name` | VARCHAR(120) | no | '' |  |
| `encounter_id` | INTEGER | sì |  | → `forge_entries.id` ON DELETE SET NULL |
| `state` | JSON | no |  |  |
| `history` | JSON | no |  |  |
| `active` | BOOLEAN | no | True |  |
| `created_at` | DATETIME | sì | '' |  |
| `closed_at` | DATETIME | sì |  |  |
| `version` | INTEGER | no | 1 |  |
| `ora_inizio` | INTEGER | sì |  |  |
| `ora_fine` | INTEGER | sì |  |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- INDEX `ix_scontri_active`: `active`
- INDEX `ix_scontri_encounter_id`: `encounter_id`
- INDEX `ix_scontri_sessione_id`: `sessione_id`

## `seggio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `regno_id` | INTEGER | no |  | → `regno.voce_id` ON DELETE CASCADE |
| `nome` | VARCHAR(120) | no |  |  |
| `descrizione` | TEXT | no |  |  |
| `titolo_id` | INTEGER | sì |  | → `titolo.voce_id` |
| `legge_id` | INTEGER | sì |  | → `voce.id` |
| `mandato_s` | INTEGER | sì |  |  |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `insediato_ora` | INTEGER | sì |  |  |
| `ordine` | INTEGER | no | 0 |  |
| `facolta` | JSON | no | [] |  |

- CHECK `ck_seggio_mandato_s`: `mandato_s IS NULL OR mandato_s > 0`
- INDEX `ix_seggio_legge_id`: `legge_id`
- INDEX `ix_seggio_portatore_id`: `portatore_id`
- INDEX `ix_seggio_regno_id`: `regno_id`
- INDEX `ix_seggio_titolo_id`: `titolo_id`

## `seggio_elettore`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `seggio_id` | INTEGER | no |  | → `seggio.id` ON DELETE CASCADE |
| `elettore_seggio_id` | INTEGER | sì |  | → `seggio.id` ON DELETE CASCADE |
| `elettore_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |

- CHECK `ck_seggio_elettore_elettore`: `(elettore_seggio_id IS NOT NULL) + (elettore_regno_id IS NOT NULL) = 1`
- CHECK `ck_seggio_elettore_non_se_stesso`: `elettore_seggio_id IS NULL OR elettore_seggio_id <> seggio_id`
- UNIQUE `uq_seggio_elettore_seggio_id_elettore_regno_id`: `seggio_id`, `elettore_regno_id`
- UNIQUE `uq_seggio_elettore_seggio_id_elettore_seggio_id`: `seggio_id`, `elettore_seggio_id`
- INDEX `ix_seggio_elettore_elettore_regno_id`: `elettore_regno_id`
- INDEX `ix_seggio_elettore_elettore_seggio_id`: `elettore_seggio_id`
- INDEX `ix_seggio_elettore_seggio_id`: `seggio_id`

## `segreti_legami`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `legame_id` | INTEGER | no |  | → `legami.id` ON DELETE CASCADE |
| `tipo_id` | INTEGER | sì |  | → `tipo_legame.voce_id` |
| `nota` | TEXT | no | '' |  |
| `created_at` | DATETIME | sì | '' |  |
| `updated_at` | DATETIME | sì | '' |  |
| `version` | INTEGER | no | 1 |  |

- UNIQUE INDEX `ix_segreti_legami_legame_id`: `legame_id`
- INDEX `ix_segreti_legami_tipo_id`: `tipo_id`

## `sessione_presenza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `sessione_id` | INTEGER | no |  | → `sessione_tavolo.id` ON DELETE CASCADE |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |

- UNIQUE `uq_sessione_presenza_sessione_id_pg_id`: `sessione_id`, `pg_id`
- INDEX `ix_sessione_presenza_pg_id`: `pg_id`
- INDEX `ix_sessione_presenza_sessione_id`: `sessione_id`

## `sessione_tavolo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `numero` | INTEGER | no |  |  |
| `ora_inizio` | INTEGER | sì |  |  |
| `presenza_dichiarata` | BOOLEAN | no | 0 |  |

- CHECK `ck_sessione_tavolo_numero`: `numero >= 1`
- CHECK `ck_sessione_tavolo_ora_inizio`: `ora_inizio IS NULL OR ora_inizio >= 0`
- UNIQUE `uq_sessione_tavolo_numero`: `numero`

## `sfera`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `codice` | VARCHAR(40) | no |  |  |
| `elemento` | VARCHAR(40) | no |  |  |
| `note_gradi` | TEXT | sì |  |  |
| `compat_predefinita` | VARCHAR(1) | no | N |  |
| `nota_compat` | TEXT | sì |  |  |
| `metamagia_nome` | VARCHAR(80) | sì |  |  |
| `metamagia_testo` | TEXT | sì |  |  |

- CHECK `ck_sfera_compat_predefinita`: `compat_predefinita IN ('S', 'N', 'W', 'D')`
- UNIQUE `uq_sfera_codice`: `codice`

## `sfera_compatibilita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `sfera_id` | INTEGER | no |  | PK → `sfera.voce_id` |
| `altra_id` | INTEGER | no |  | PK → `sfera.voce_id` |
| `giudizio` | VARCHAR(1) | no |  |  |

- CHECK `ck_sfera_compatibilita_due_sfere`: `sfera_id <> altra_id`
- CHECK `ck_sfera_compatibilita_giudizio`: `giudizio IN ('S', 'N', 'W', 'D')`
- INDEX `ix_sfera_compatibilita_altra_id`: `altra_id`

## `slot`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `chiave` | VARCHAR(20) | no |  |  |
| `lato` | VARCHAR(10) | no | bottom |  |
| `ordine` | INTEGER | no | 0 |  |

- CHECK `ck_slot_lato`: `lato IN ('left', 'right', 'bottom')`
- UNIQUE `uq_slot_chiave`: `chiave`

## `slot_grimorio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `oggetto_istanza_id` | INTEGER | no |  | → `oggetto_istanza.id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | → `abilita.voce_id` |
| `uso_id` | INTEGER | sì |  | → `uso_abilita.id` ON DELETE SET NULL |
| `scritto_at` | DATETIME | sì | '' |  |

- UNIQUE `uq_slot_grimorio_oggetto_istanza_id_abilita_id`: `oggetto_istanza_id`, `abilita_id`
- INDEX `ix_slot_grimorio_abilita_id`: `abilita_id`
- INDEX `ix_slot_grimorio_oggetto_istanza_id`: `oggetto_istanza_id`

## `specie_mossa`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `creatura_id` | INTEGER | no |  | PK → `creatura.voce_id` ON DELETE CASCADE |
| `abilita_id` | INTEGER | no |  | PK → `abilita.voce_id` |
| `priorita` | INTEGER | no |  |  |

- CHECK `ck_specie_mossa_priorita`: `priorita > 0`
- INDEX `ix_specie_mossa_abilita_id`: `abilita_id`

## `specie_statistica`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `creatura_id` | INTEGER | no |  | → `creatura.voce_id` ON DELETE CASCADE |
| `statistica_id` | INTEGER | no |  | → `statistica.voce_id` |
| `base` | FLOAT | no | 0 |  |
| `crescita` | FLOAT | no | 0 |  |

- UNIQUE `uq_specie_statistica_creatura_id_statistica_id`: `creatura_id`, `statistica_id`
- INDEX `ix_specie_statistica_creatura_id`: `creatura_id`
- INDEX `ix_specie_statistica_statistica_id`: `statistica_id`

## `statistica`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `codice` | VARCHAR(10) | no |  |  |

- UNIQUE `uq_statistica_codice`: `codice`

## `status`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `parent_id` | INTEGER | sì |  | → `status.voce_id` |
| `unibile` | BOOLEAN | sì |  |  |
| `priorita` | INTEGER | sì |  |  |
| `eccezione_priorita` | INTEGER | sì |  |  |
| `polarita` | VARCHAR(8) | no | neutro |  |
| `durata_suggerita_s` | INTEGER | sì |  |  |
| `durata_suggerita_origine` | BOOLEAN | sì |  |  |
| `stack_max` | INTEGER | sì |  |  |
| `soglia` | INTEGER | sì |  |  |
| `diventa_id` | INTEGER | sì |  | → `status.voce_id` |
| `dispellabile` | BOOLEAN | no | 1 |  |
| `tipo_danno_sistema` | VARCHAR(8) | sì |  |  |
| `tipo_danno_voce_id` | INTEGER | sì |  | → `voce.id` |

- CHECK `ck_status_diventa`: `diventa_id IS NULL OR diventa_id <> voce_id`
- CHECK `ck_status_diventa_soglia`: `diventa_id IS NULL OR soglia IS NOT NULL`
- CHECK `ck_status_durata`: `durata_suggerita_s IS NULL OR durata_suggerita_s >= 1`
- CHECK `ck_status_genitore`: `parent_id IS NULL OR parent_id <> voce_id`
- CHECK `ck_status_polarita`: `polarita IN ('buono', 'cattivo', 'neutro')`
- CHECK `ck_status_soglia`: `soglia IS NULL OR soglia >= 1`
- CHECK `ck_status_stack_max`: `stack_max IS NULL OR stack_max >= 1`
- CHECK `ck_status_tipo_danno`: `tipo_danno_sistema IS NULL OR tipo_danno_voce_id IS NULL`
- CHECK `ck_status_tipo_danno_sistema`: `tipo_danno_sistema IS NULL OR tipo_danno_sistema IN ('fisico', 'magico', 'puro')`
- INDEX `ix_status_parent_id`: `parent_id`

## `status_alla_scadenza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `status_id` | INTEGER | no |  | PK → `status.voce_id` ON DELETE CASCADE |
| `applica_status_id` | INTEGER | no |  | → `status.voce_id` |
| `durata_s` | INTEGER | sì |  |  |
| `perenne` | BOOLEAN | no | 0 |  |
| `finche_origine` | BOOLEAN | no | 0 |  |
| `stack` | INTEGER | no | 1 |  |
| `valore` | FLOAT | no | 0 |  |
| `probabilita` | FLOAT | no | 100 |  |

- CHECK `ck_status_alla_scadenza_durata`: `durata_s IS NULL OR durata_s >= 1`
- CHECK `ck_status_alla_scadenza_probabilita`: `probabilita > 0 AND probabilita <= 100`
- CHECK `ck_status_alla_scadenza_stack`: `stack >= 1`
- CHECK `ck_status_alla_scadenza_una_durata`: `(durata_s IS NOT NULL) + perenne + finche_origine <= 1`
- INDEX `ix_status_alla_scadenza_applica_status_id`: `applica_status_id`

## `status_combinazione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `status_a_id` | INTEGER | no |  | → `status.voce_id` |
| `status_b_id` | INTEGER | no |  | → `status.voce_id` |
| `risultato_id` | INTEGER | sì |  | → `status.voce_id` |
| `creata_da` | INTEGER | sì |  | → `users.id` |

- CHECK `ck_status_combinazione_ordine`: `status_a_id < status_b_id`
- UNIQUE `uq_status_combinazione_status_a_id_status_b_id_risultato_id`: `status_a_id`, `status_b_id`, `risultato_id`
- INDEX `ix_status_combinazione_status_a_id`: `status_a_id`
- INDEX `ix_status_combinazione_status_b_id`: `status_b_id`

## `status_genitore`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `status_id` | INTEGER | no |  | PK → `status.voce_id` ON DELETE CASCADE |
| `genitore_id` | INTEGER | no |  | PK → `status.voce_id` ON DELETE CASCADE |

- CHECK `ck_status_genitore_distinti`: `status_id <> genitore_id`
- INDEX `ix_status_genitore_genitore_id`: `genitore_id`

## `status_istanza`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `status_id` | INTEGER | no |  | → `status.voce_id` |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `durata_s` | INTEGER | sì |  |  |
| `stack` | INTEGER | no | 1 |  |
| `valore` | FLOAT | no | 0 |  |
| `statistica_id` | INTEGER | sì |  | → `statistica.voce_id` |
| `origine_voce_id` | INTEGER | sì |  | → `voce.id` |
| `applicata_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `applicata_at` | DATETIME | sì | '' |  |
| `etichetta` | VARCHAR(120) | sì |  |  |
| `chiave` | VARCHAR(40) | sì |  |  |
| `polarita` | VARCHAR(8) | sì |  |  |
| `tipo_danno_voce_id` | INTEGER | sì |  | → `voce.id` |
| `visibile_al_giocatore` | BOOLEAN | no | 1 |  |
| `occulta` | INTEGER | sì |  |  |
| `scatto_s` | INTEGER | no | 0 |  |
| `veicolo` | VARCHAR(8) | sì |  |  |
| `usata_da_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE SET NULL |
| `volto_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `origine_pg_abilita_id` | INTEGER | sì |  | → `pg_abilita.id` ON DELETE SET NULL |
| `finche_origine` | BOOLEAN | no | 0 |  |
| `blocco_abilita_id` | INTEGER | sì |  | → `abilita.voce_id` ON DELETE CASCADE |
| `blocco_grado` | INTEGER | sì |  |  |
| `blocco_rami` | FLOAT | sì |  |  |
| `eccezione_priorita` | INTEGER | sì |  |  |

- CHECK `ck_status_istanza_blocco`: `(blocco_abilita_id IS NULL) = (blocco_grado IS NULL)`
- CHECK `ck_status_istanza_blocco_grado`: `blocco_grado IS NULL OR blocco_grado >= 1`
- CHECK `ck_status_istanza_blocco_rami`: `blocco_rami IS NULL OR (blocco_abilita_id IS NOT NULL AND blocco_rami >= 0 AND blocco_rami <= 1)`
- CHECK `ck_status_istanza_durata`: `durata_s IS NULL OR durata_s >= 1`
- CHECK `ck_status_istanza_finche_origine`: `finche_origine = 0 OR durata_s IS NULL`
- CHECK `ck_status_istanza_occulta`: `occulta IS NULL OR occulta >= 1`
- CHECK `ck_status_istanza_polarita`: `polarita IS NULL OR polarita IN ('buono', 'cattivo', 'neutro')`
- CHECK `ck_status_istanza_stack`: `stack >= 1`
- CHECK `ck_status_istanza_veicolo`: `veicolo IS NULL OR veicolo IN ('mano', 'abilita', 'sistema')`
- INDEX `ix_status_istanza_blocco_abilita_id`: `blocco_abilita_id`
- INDEX `ix_status_istanza_origine_pg_abilita_id`: `origine_pg_abilita_id`
- INDEX `ix_status_istanza_portatore_id`: `portatore_id`
- INDEX `ix_status_istanza_status_id`: `status_id`
- INDEX `ix_status_istanza_volto_id`: `volto_id`

## `status_istanza_aggiunta`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `status_istanza_id` | INTEGER | no |  | → `status_istanza.id` ON DELETE CASCADE |
| `status_id` | INTEGER | no |  | → `status.voce_id` |
| `valore` | FLOAT | no | 0 |  |

- INDEX `ix_status_istanza_aggiunta_status_id`: `status_id`
- INDEX `ix_status_istanza_aggiunta_status_istanza_id`: `status_istanza_id`

## `status_mostra`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `status_id` | INTEGER | no |  | PK → `status.voce_id` ON DELETE CASCADE |
| `campo` | VARCHAR(16) | no |  | PK |
| `grado` | INTEGER | no |  |  |

- CHECK `ck_status_mostra_campo`: `campo IN ('', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame', 'routine')`
- CHECK `ck_status_mostra_grado`: `grado >= 1 AND grado <= 4`

## `tabella_nomi`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `chiave` | VARCHAR(40) | no |  |  |
| `nome` | VARCHAR(120) | no |  |  |
| `righe` | JSON | no |  |  |

- UNIQUE `uq_tabella_nomi_chiave`: `chiave`

## `talento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |

## `talento_livello`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `livello` | INTEGER | no |  | PK |
| `rarita_id` | INTEGER | no |  | → `rarita.voce_id` |

- CHECK `ck_talento_livello_livello`: `livello >= 1`
- INDEX `ix_talento_livello_rarita_id`: `rarita_id`

## `tempo_vissuto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `ora` | INTEGER | no |  |  |
| `in_conta` | BOOLEAN | no | 1 |  |

- CHECK `ck_tempo_vissuto_ora`: `ora >= 0`
- UNIQUE `uq_tempo_vissuto_portatore_id`: `portatore_id`

## `terreno_branco`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `terreno_id` | INTEGER | no |  | PK → `terreno_specie.terreno_id` ON DELETE CASCADE |
| `creatura_id` | INTEGER | no |  | PK → `terreno_specie.creatura_id` ON DELETE CASCADE |
| `con_id` | INTEGER | no |  | PK → `terreno_specie.creatura_id` ON DELETE CASCADE |
| `da` | INTEGER | no |  |  |
| `a` | INTEGER | no |  |  |

- CHECK `ck_terreno_branco_quanti`: `da >= 0 AND a >= 1 AND a >= da`

## `terreno_caccia`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `nome` | VARCHAR(120) | no |  |  |
| `descrizione` | TEXT | no |  |  |
| `piano_id` | INTEGER | sì |  | → `voce.id` |
| `x` | FLOAT | sì |  |  |
| `y` | FLOAT | sì |  |  |
| `creato_at` | DATETIME | sì | '' |  |

- CHECK `ck_terreno_caccia_posizione`: `(piano_id IS NULL) = (x IS NULL) AND (x IS NULL) = (y IS NULL)`
- INDEX `ix_terreno_caccia_piano_id`: `piano_id`

## `terreno_specie`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `terreno_id` | INTEGER | no |  | PK → `terreno_caccia.id` ON DELETE CASCADE |
| `creatura_id` | INTEGER | no |  | PK → `creatura.voce_id` |
| `livello_da` | INTEGER | no |  |  |
| `livello_a` | INTEGER | no |  |  |
| `ogni_s` | INTEGER | no |  |  |

- CHECK `ck_terreno_specie_livelli`: `livello_da >= 1 AND livello_a >= livello_da`
- CHECK `ck_terreno_specie_ogni_s`: `ogni_s >= 1`
- INDEX `ix_terreno_specie_creatura_id`: `creatura_id`

## `terreno_vinte`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `pg_id` | INTEGER | no |  | PK → `characters.id` ON DELETE CASCADE |
| `terreno_id` | INTEGER | no |  | PK → `terreno_caccia.id` ON DELETE CASCADE |
| `creatura_id` | INTEGER | no |  | PK → `creatura.voce_id` |
| `quante` | INTEGER | no | 0 |  |

- CHECK `ck_terreno_vinte_quante`: `quante >= 0`
- INDEX `ix_terreno_vinte_creatura_id`: `creatura_id`
- INDEX `ix_terreno_vinte_terreno_id`: `terreno_id`

## `tickets`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `author_id` | INTEGER | no |  | → `users.id` |
| `char_id` | INTEGER | sì |  | → `characters.id` |
| `kind` | VARCHAR(12) | no |  |  |
| `title` | VARCHAR(120) | no |  |  |
| `body` | TEXT | no | '' |  |
| `status` | VARCHAR(12) | no | 'aperta' |  |
| `answer` | TEXT | no | '' |  |
| `messages` | JSON | no |  |  |
| `issue_id` | INTEGER | sì |  | → `issues.id` |
| `recipient_id` | INTEGER | sì |  | → `users.id` |
| `seen_by_recipient` | BOOLEAN | no | 1 |  |
| `meta` | JSON | sì |  |  |
| `seen_by_author` | BOOLEAN | no | True |  |
| `created_at` | DATETIME | sì | '' |  |
| `updated_at` | DATETIME | sì | '' |  |
| `closed_at` | DATETIME | sì |  |  |
| `archived_at` | DATETIME | sì |  |  |
| `decisione_tipo` | VARCHAR(30) | sì |  |  |
| `autore_tipo` | VARCHAR(12) | sì |  |  |
| `contenuto` | JSON | sì |  |  |
| `contenuto_versione` | INTEGER | sì |  |  |
| `esito` | JSON | sì |  |  |
| `deciso_da` | INTEGER | sì |  | → `users.id` |
| `deciso_da_tipo` | VARCHAR(12) | sì |  |  |
| `deciso_at` | DATETIME | sì |  |  |
| `version` | INTEGER | no | 1 |  |

- CHECK `ck_tickets_autore_tipo`: `autore_tipo IS NULL OR autore_tipo IN ('giocatore', 'master', 'sistema', 'modello')`
- CHECK `ck_tickets_decisione_kind`: `(decisione_tipo IS NULL) = (kind <> 'decisione')`
- CHECK `ck_tickets_decisione_tipo`: `decisione_tipo IS NULL OR decisione_tipo IN ('combinazione_status', 'evoluzione', 'variante', 'specializzazione', 'voce_catalogo', 'miracolo', 'class_up', 'incantesimo', 'missione', 'evento', 'routine', 'ramo', 'recupero', 'progresso_routine', 'improvvisato', 'passo_missione', 'pagamento', 'lavoro', 'ricetta')`
- INDEX `ix_tickets_archived_at`: `archived_at`
- INDEX `ix_tickets_author_id`: `author_id`
- INDEX `ix_tickets_decisione_tipo`: `decisione_tipo`
- INDEX `ix_tickets_recipient_id`: `recipient_id`
- INDEX `ix_tickets_status`: `status`

## `tipo_legame`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `tono` | VARCHAR(10) | no | neutro |  |
| `ordine` | INTEGER | no | 0 |  |

- CHECK `ck_tipo_legame_tono`: `tono IN ('positivo', 'neutro', 'teso', 'negativo')`

## `tipo_possedimento`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `emerge_da_id` | INTEGER | sì |  | → `tipo_possedimento.voce_id` |
| `emerge_soglia` | INTEGER | sì |  |  |
| `portata` | FLOAT | sì |  |  |

- CHECK `ck_tipo_possedimento_emerge`: `(emerge_da_id IS NULL) = (emerge_soglia IS NULL)`
- CHECK `ck_tipo_possedimento_emerge_soglia`: `emerge_soglia IS NULL OR emerge_soglia >= 1`
- CHECK `ck_tipo_possedimento_portata`: `portata IS NULL OR portata >= 0`

## `titolo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `rarita_id` | INTEGER | sì |  | → `rarita.voce_id` |
| `unico` | BOOLEAN | no | 0 |  |

## `tocco_tempo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `pg_id` | INTEGER | no |  | → `characters.id` ON DELETE CASCADE |
| `su_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `su_oggetto_id` | INTEGER | sì |  | → `oggetto_istanza.id` ON DELETE CASCADE |
| `su_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `su_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `ora` | INTEGER | no |  |  |
| `modo` | VARCHAR(10) | no | tocco |  |

- CHECK `ck_tocco_tempo_entita`: `(su_portatore_id IS NOT NULL) + (su_oggetto_id IS NOT NULL) + (su_regno_id IS NOT NULL) + (su_possedimento_id IS NOT NULL) = 1`
- CHECK `ck_tocco_tempo_modo`: `modo IN ('tocco', 'lettura')`
- CHECK `ck_tocco_tempo_ora`: `ora >= 0`
- INDEX `ix_tocco_tempo_pg_id`: `pg_id`
- INDEX `ix_tocco_tempo_su_oggetto_id`: `su_oggetto_id`
- INDEX `ix_tocco_tempo_su_portatore_id`: `su_portatore_id`
- INDEX `ix_tocco_tempo_su_possedimento_id`: `su_possedimento_id`
- INDEX `ix_tocco_tempo_su_regno_id`: `su_regno_id`

## `tratto_scatto`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `portatore_id` | INTEGER | no |  | → `portatore.id` ON DELETE CASCADE |
| `status_id` | INTEGER | no |  | → `status.voce_id` ON DELETE CASCADE |
| `scatto_s` | INTEGER | no |  |  |

- CHECK `ck_tratto_scatto_scatto_s`: `scatto_s > 0`
- UNIQUE `uq_tratto_scatto_portatore_id_status_id`: `portatore_id`, `status_id`
- INDEX `ix_tratto_scatto_portatore_id`: `portatore_id`
- INDEX `ix_tratto_scatto_status_id`: `status_id`

## `users`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `username` | VARCHAR(50) | no |  |  |
| `password_hash` | VARCHAR(100) | no |  |  |
| `display_name` | VARCHAR(100) | no |  |  |
| `role` | VARCHAR(10) | no |  |  |
| `token_version` | INTEGER | no | 0 |  |
| `active` | BOOLEAN | no | 1 |  |
| `must_change_password` | BOOLEAN | no | 0 |  |
| `created_at` | DATETIME | sì | '' |  |
| `last_login_at` | DATETIME | sì | '' |  |

- UNIQUE INDEX `ix_users_username`: `username`

## `uso_abilita`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `istanza_id` | INTEGER | sì |  | → `pg_abilita.id` ON DELETE CASCADE |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `definizione` | JSON | sì |  |  |
| `scontro_id` | INTEGER | sì |  | → `scontri.id` ON DELETE SET NULL |
| `turno` | INTEGER | sì |  |  |
| `bersagli` | JSON | no |  |  |
| `insieme_a` | JSON | no |  |  |
| `esito` | TEXT | sì |  |  |
| `grado` | INTEGER | no | 1 |  |
| `livello_lancio` | INTEGER | sì |  |  |
| `overcast` | BOOLEAN | no | 0 |  |
| `overcast_calcolato` | BOOLEAN | no | 0 |  |
| `usata_da` | INTEGER | sì |  | → `users.id` ON DELETE SET NULL |
| `backlash` | JSON | sì |  |  |
| `volto_id` | INTEGER | sì |  | → `npcs.id` ON DELETE SET NULL |
| `ora_gioco` | INTEGER | sì |  |  |
| `at` | DATETIME | sì | '' |  |
| `sessione_id` | INTEGER | sì |  | → `sessione_tavolo.id` ON DELETE SET NULL |

- CHECK `ck_uso_abilita_grado`: `grado >= 0`
- CHECK `ck_uso_abilita_improvvisato`: `(istanza_id IS NULL) = (definizione IS NOT NULL)`
- CHECK `ck_uso_abilita_portatore`: `istanza_id IS NOT NULL OR portatore_id IS NOT NULL`
- CHECK `ck_uso_abilita_turno`: `turno IS NULL OR turno >= 0`
- INDEX `ix_uso_abilita_istanza_id`: `istanza_id`
- INDEX `ix_uso_abilita_portatore_id`: `portatore_id`
- INDEX `ix_uso_abilita_scontro_id`: `scontro_id`
- INDEX `ix_uso_abilita_sessione_id`: `sessione_id`
- INDEX `ix_uso_abilita_volto_id`: `volto_id`

## `uso_nodo`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `uso_id` | INTEGER | no |  | PK → `uso_abilita.id` ON DELETE CASCADE |
| `istanza_id` | INTEGER | no |  | PK → `pg_abilita.id` ON DELETE CASCADE |

- INDEX `ix_uso_nodo_istanza_id`: `istanza_id`

## `vassallaggio`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `vassallo_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `vassallo_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `signore_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `signore_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `dall_ora` | INTEGER | no |  |  |
| `all_ora` | INTEGER | sì |  |  |
| `nota` | VARCHAR(500) | no |  |  |

- CHECK `ck_vassallaggio_fine`: `all_ora IS NULL OR all_ora >= dall_ora`
- CHECK `ck_vassallaggio_signore`: `(signore_portatore_id IS NOT NULL) + (signore_regno_id IS NOT NULL) = 1`
- CHECK `ck_vassallaggio_vassallo`: `(vassallo_portatore_id IS NOT NULL) + (vassallo_regno_id IS NOT NULL) = 1`
- INDEX `ix_vassallaggio_signore_portatore_id`: `signore_portatore_id`
- INDEX `ix_vassallaggio_signore_regno_id`: `signore_regno_id`
- INDEX `ix_vassallaggio_vassallo_portatore_id`: `vassallo_portatore_id`
- INDEX `ix_vassallaggio_vassallo_regno_id`: `vassallo_regno_id`

## `visione`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `chiave` | VARCHAR(120) | no |  |  |
| `portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `di_portatore_id` | INTEGER | sì |  | → `portatore.id` ON DELETE CASCADE |
| `di_status_id` | INTEGER | sì |  | → `status_istanza.id` ON DELETE CASCADE |
| `di_legame_id` | INTEGER | sì |  | → `legami.id` ON DELETE CASCADE |
| `di_segreto_id` | INTEGER | sì |  | → `segreti_legami.id` ON DELETE CASCADE |
| `di_missione_id` | INTEGER | sì |  | → `missione.id` ON DELETE CASCADE |
| `di_obiettivo_id` | INTEGER | sì |  | → `missione_obiettivo.id` ON DELETE CASCADE |
| `di_finale_id` | INTEGER | sì |  | → `missione_finale.id` ON DELETE CASCADE |
| `di_relazione_id` | INTEGER | sì |  | → `regno_relazione.id` ON DELETE CASCADE |
| `di_innesco_id` | INTEGER | sì |  | → `innesco.id` ON DELETE CASCADE |
| `di_seggio_id` | INTEGER | sì |  | → `seggio.id` ON DELETE CASCADE |
| `di_vassallaggio_id` | INTEGER | sì |  | → `vassallaggio.id` ON DELETE CASCADE |
| `di_evento_id` | INTEGER | sì |  | → `regno_evento.id` ON DELETE CASCADE |
| `di_reputazione_evento_id` | INTEGER | sì |  | → `reputazione_evento.id` ON DELETE CASCADE |
| `di_posizione_id` | INTEGER | sì |  | → `possedimento_posizione.id` ON DELETE CASCADE |
| `di_regno_id` | INTEGER | sì |  | → `regno.voce_id` ON DELETE CASCADE |
| `di_parte_id` | INTEGER | sì |  | → `oggetto_parte.id` ON DELETE CASCADE |
| `di_alias_id` | INTEGER | sì |  | → `png_alias.id` ON DELETE CASCADE |
| `di_identita_id` | INTEGER | sì |  | → `npcs.id` ON DELETE CASCADE |
| `di_possedimento_id` | INTEGER | sì |  | → `possedimento.id` ON DELETE CASCADE |
| `di_terreno_id` | INTEGER | sì |  | → `terreno_caccia.id` ON DELETE CASCADE |
| `campo` | VARCHAR(20) | no |  |  |
| `grado` | INTEGER | no |  |  |
| `dal` | INTEGER | no | 0 |  |
| `al` | INTEGER | sì |  |  |
| `nota` | VARCHAR(500) | no |  |  |
| `at` | DATETIME | sì | '' |  |

- CHECK `ck_visione_campo`: `campo IN ('', 'vita', 'risorse', 'statistiche', 'livello', 'difese', 'status', 'abilita', 'legame', 'routine', 'dove', 'governo', 'numeri')`
- CHECK `ck_visione_dato`: `(di_portatore_id IS NOT NULL) + (di_status_id IS NOT NULL) + (di_legame_id IS NOT NULL) + (di_segreto_id IS NOT NULL) + (di_missione_id IS NOT NULL) + (di_obiettivo_id IS NOT NULL) + (di_finale_id IS NOT NULL) + (di_relazione_id IS NOT NULL) + (di_innesco_id IS NOT NULL) + (di_seggio_id IS NOT NULL) + (di_vassallaggio_id IS NOT NULL) + (di_evento_id IS NOT NULL) + (di_reputazione_evento_id IS NOT NULL) + (di_posizione_id IS NOT NULL) + (di_regno_id IS NOT NULL) + (di_parte_id IS NOT NULL) + (di_alias_id IS NOT NULL) + (di_identita_id IS NOT NULL) + (di_possedimento_id IS NOT NULL) + (di_terreno_id IS NOT NULL) = 1`
- CHECK `ck_visione_grado`: `grado >= 0 AND grado <= 4`
- CHECK `ck_visione_osservatore`: `(portatore_id IS NOT NULL) + (regno_id IS NOT NULL) = 1`
- CHECK `ck_visione_periodo`: `dal >= 0 AND (al IS NULL OR al > dal)`
- UNIQUE `uq_visione_chiave_dal`: `chiave`, `dal`
- INDEX `ix_visione_di_alias_id`: `di_alias_id`
- INDEX `ix_visione_di_evento_id`: `di_evento_id`
- INDEX `ix_visione_di_finale_id`: `di_finale_id`
- INDEX `ix_visione_di_identita_id`: `di_identita_id`
- INDEX `ix_visione_di_innesco_id`: `di_innesco_id`
- INDEX `ix_visione_di_legame_id`: `di_legame_id`
- INDEX `ix_visione_di_missione_id`: `di_missione_id`
- INDEX `ix_visione_di_obiettivo_id`: `di_obiettivo_id`
- INDEX `ix_visione_di_parte_id`: `di_parte_id`
- INDEX `ix_visione_di_portatore_id`: `di_portatore_id`
- INDEX `ix_visione_di_posizione_id`: `di_posizione_id`
- INDEX `ix_visione_di_possedimento_id`: `di_possedimento_id`
- INDEX `ix_visione_di_regno_id`: `di_regno_id`
- INDEX `ix_visione_di_relazione_id`: `di_relazione_id`
- INDEX `ix_visione_di_reputazione_evento_id`: `di_reputazione_evento_id`
- INDEX `ix_visione_di_seggio_id`: `di_seggio_id`
- INDEX `ix_visione_di_segreto_id`: `di_segreto_id`
- INDEX `ix_visione_di_status_id`: `di_status_id`
- INDEX `ix_visione_di_terreno_id`: `di_terreno_id`
- INDEX `ix_visione_di_vassallaggio_id`: `di_vassallaggio_id`
- INDEX `ix_visione_portatore_id`: `portatore_id`
- INDEX `ix_visione_regno_id`: `regno_id`

## `voce`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `tipo` | VARCHAR(20) | no |  |  |
| `sottotipo` | VARCHAR(20) | no |  |  |
| `nome` | VARCHAR(120) | no |  |  |
| `nome_norm` | VARCHAR(120) | no |  |  |
| `descrizione` | TEXT | sì |  |  |
| `stato` | VARCHAR(12) | no | abbozzo |  |
| `creata_da` | INTEGER | sì |  | → `users.id` |
| `x_ciclo` | INTEGER | sì |  |  |
| `created_at` | DATETIME | sì | '' |  |
| `updated_at` | DATETIME | sì | '' |  |
| `version` | INTEGER | no | 1 |  |

- CHECK `ck_voce_stato`: `stato IN ('abbozzo', 'definita', 'archiviata')`
- CHECK `ck_voce_tipo`: `tipo IN ('statistica', 'risorsa', 'contesto', 'sfera', 'dio', 'abilita', 'status', 'talento', 'classe', 'razza', 'titolo', 'creatura', 'dominio', 'categoria_skill', 'categoria_oggetto', 'oggetto', 'regno', 'forma_governo', 'tipo_possedimento', 'tipo_relazione', 'legge_successione', 'misura', 'piano', 'tipo_organizzazione', 'scala_reputazione', 'etichetta', 'calendario', 'preset', 'spunto', 'tipo_legame', 'dotazione', 'rarita', 'slot', 'ambiente', 'categoria_bottino', 'modo_acquisizione', 'rapporto_razze', 'voce_guadagno', 'qualita', 'pezzo', 'progetto')`
- UNIQUE `uq_voce_id_sottotipo`: `id`, `sottotipo`
- UNIQUE `uq_voce_tipo_sottotipo_nome_norm`: `tipo`, `sottotipo`, `nome_norm`

## `voce_alias`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `id` | INTEGER | no |  | PK |
| `voce_id` | INTEGER | no |  | → `voce.id` |
| `testo` | VARCHAR(120) | no |  |  |
| `testo_norm` | VARCHAR(120) | no |  |  |

- UNIQUE `uq_voce_alias_testo_norm_voce_id`: `testo_norm`, `voce_id`
- INDEX `ix_voce_alias_testo_norm`: `testo_norm`
- INDEX `ix_voce_alias_voce_id`: `voce_id`

## `voce_etichetta`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` ON DELETE CASCADE |
| `etichetta_id` | INTEGER | no |  | PK → `voce.id` ON DELETE CASCADE |

- INDEX `ix_voce_etichetta_etichetta_id`: `etichetta_id`

## `voce_flag`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `flag` | VARCHAR(40) | no |  | PK |
| `valore` | JSON | sì |  |  |

## `voce_guadagno`

| Colonna | Tipo | Vuota | Predefinito | Chiave |
|---|---|---|---|---|
| `voce_id` | INTEGER | no |  | PK → `voce.id` |
| `formula` | JSON | sì |  |  |
| `periodo_s` | INTEGER | sì |  |  |
| `ordine` | INTEGER | no | 0 |  |

- CHECK `ck_voce_guadagno_periodo_s`: `periodo_s IS NULL OR periodo_s >= 1`
