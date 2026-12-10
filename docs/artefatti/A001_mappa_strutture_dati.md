<!-- ARTEFATTO
id: A001
tipo: stato
stato: attuale
data: 2026-12-09
ramo: Post_Migrazione_1
revisione_schema: 0116
coppia: —
decisioni: [D1, D6, D26, D59, D112, D119, D224, D263, D354, D412, D414, D467]
lato: tecnica
-->
# Mappa delle strutture dati

**Censimento del 9/12/2026** (ramo `Post_Migrazione_1`, schema alla revisione `0116`). È uno studio in sola lettura: nessun codice è stato cambiato.

Lo scopo è contare le **ridondanze**, cioè lo stesso fatto scritto in più posti, e le **conversioni con perdita**, cioè un valore salvato o trasmesso con meno informazione di quella che ha. I principi usati per giudicare sono [«Entità, non stringhe»](migrazione/DECISIONI.md) e «niente design per eccezioni» (D112, D119).

Sigle usate nel documento:
- **R** = ridondanza, **L** = conversione con perdita, **S** = altro difetto strutturale.
- Gravità: **alta**, **media**, **bassa**.
- ✔ = verificato a mano nel codice durante la stesura; le altre voci vengono dalle ricognizioni, con il riferimento al file.

---

## 1. La mappa per strati

```
 seme/catalogo.json ─┐   png/*.yaml   tabelle_nomi.py   costanti Python (SEED_*, rules.py)
                     ▼        │              │                    │
 ┌──────────────── DB SQLite (142 tabelle) ───────────────────────┴──┐
 │ catalogo (voce + sottotipi)  │ stato di gioco  │ legami/ponti │ log │
 │ colonne JSON: mech, scontri.state, npcs.scheda, tickets.*, …      │
 └───────────────────────────────┬────────────────────────────────────┘
                                 ▼
 backend: 266 Pydantic in INGRESSO · 0 response_model · dict scritti a mano (serialize.py e 48 *_out)
          vocabolari in costanti di modulo · cache (memo, quadro, lru dei preset PNG)
                                 ▼  JSON HTTP
 frontend: 646 tipi esportati (api/*.ts, lib/*.ts, forge/) · vocabolari ricopiati
           localStorage / sessionStorage (14 chiavi) · polling (usePolling, useCharacter)
```

### 1.1 DB: le 142 tabelle per famiglia

| Famiglia | Tabelle | A che cosa servono |
|---|---|---|
| **Radice del catalogo** | `voce`, `voce_alias`, `voce_flag`, `voce_etichetta` | Ogni contenuto del mondo è una voce con id. Alias per la ricerca, flag come vocabolario del motore. |
| **Sottotipi di voce** | `statistica`, `risorsa`, `contesto`, `sfera`, `dio`, `dominio`, `abilita`, `categoria_skill`, `categoria_oggetto`, `status`, `talento`, `titolo`, `classe`, `razza`, `creatura`, `oggetto`, `regno`, `tipo_possedimento`, `calendario` | La tabella del tipo, con PK = `voce.id`. |
| **Figlie del catalogo** | `abilita_dato`, `abilita_genitore`, `aggiunta_status`, `eccezione_status`, `incantesimo_sfera`, `sfera_compatibilita`, `status_genitore`, `status_alla_scadenza`, `status_combinazione`, `categoria_oggetto_genitore`, `oggetto_categoria`, `oggetto_requisito`, `oggetto_slot`, `specie_statistica`, `calendario_era/giorno/mese`, `fascia_reputazione`, `scala_reputazione`, `rango`, `seggio`, `seggio_elettore`, `requisito_ingresso`, `regno_cambio/culto/popolo/mercato`, `avviso_combinazione` | I pezzi di una voce. |
| **Regole come dati** | `regola`, `regola_cambio`, `rarita`, `formula`, `formula_termine`, `derivata`, `risorsa_rigenerazione`, `modificatore`, `misura_modificatore`, `fonte_statistica`, `concessione`, `tabella_nomi` | I numeri e le relazioni che il Master può cambiare. |
| **Portatori** | `characters` (PG), `npcs` (PNG), `creatura_istanza` (esemplare) | Le tre entità che possiedono cose. |
| **Stato del portatore** | `pg_abilita`, `pg_classe`, `pg_risorsa`, `pg_statistica`, `pg_talento`, `pg_titolo`, `particolarita`, `oggetto_istanza`, `slot_grimorio`, `status_istanza`, `status_istanza_aggiunta`, `ricarica`, `passiva_spesa`, `tratto_scatto`, `consegna`, `dono_statistica`, `devozione`, `appartenenza`, `reputazione`, `vassallaggio`, `visione` | Che cosa ha e sa adesso un portatore. |
| **Mondo** | `possedimento`, `possedimento_misura`, `possedimento_posizione`, `regno_relazione`, `campaigns` | Luoghi, organizzazioni nel tempo, la campagna. |
| **Missioni** | `missione`, `missione_allegato/condizione/finale/membro/obiettivo/offerta/partecipazione/report/reputazione/ricompensa` | Modello e partecipazioni. |
| **Tempo** | `tempo_vissuto`, `tocco_tempo`, `contatto_tempo`, `sessione_tavolo`, `sessione_presenza`, `innesco`, `evento_partecipante`, `routine`, `routine_passo`, `porzione` | Il presente di ognuno, gli inneschi, le sessioni. |
| **Gioco al tavolo** | `scontri`, `rolls`, `roll_requests`, `roll_nodo/talento/titolo`, `uso_abilita`, `uso_nodo`, `incantesimo_visto`, `insight`, `ricompensa` | Combattimento, tiri, uso delle abilità. |
| **Log e storia** | `regno_evento`, `reputazione_evento`, `admin_log`, `novita`, `novita_vista` | Che cosa è successo. |
| **Mappa e diario** | `legami`, `legami_impostazioni`, `segreti_legami`, `mappa_persone`, `mappa_disposizioni`, `journal_entries` | Strumenti dei giocatori. |
| **Richieste e Forgia** | `tickets`, `issues`, `forge_entries` | Canale unico delle richieste (D13), questioni di regole, libreria della Forgia. |
| **Tecniche** | `users`, `invito`, `revoked_tokens` | Account e accesso. |

### 1.2 Colonne JSON (44)

| Con un modello che le valida | Senza un modello: forma nota solo dal codice o da una docstring |
|---|---|
| `abilita.mech`, `particolarita.mech`, `incantesimo_visto.mech` (`mech.Mech` v1), `tabella_nomi.righe` (`tabelle_nomi.SCHEMI`), `tickets.contenuto` (schemi per `decisione_tipo`), `derivata.formula/parametri` | `scontri.state/history` (stato del motore), `npcs.scheda` (output del generatore), `characters.combat/death/profile`, `npcs.history`, `forge_entries.data/closed`, `tickets.messages/meta/esito`, `rolls.mods`, `journal_entries.tags/attachments`, `uso_abilita.definizione/bersagli/insieme_a/backlash`, `concessione.parametri`, `voce_flag.valore`, `dio.voti/affini`, `missione_partecipazione.resoconto`, `missione_report.obiettivi`, `seggio.facolta`, `regno_evento.dati`, `porzione.generi/entita`, `routine.stop`, `novita_vista.istantanea`, `mappa_disposizioni.pos`, `legami_impostazioni.tipi`, `incantesimo_visto.chi/sfere` |

### 1.3 Backend fuori dal DB

| Struttura | Dove | A che cosa serve |
|---|---|---|
| Corpi delle richieste (266 `BaseModel`) | `schemas.py`, `routers/*.py`, moduli | Validano ciò che entra. |
| Risposte | `serialize.py` (`character_out`, `summary_out`, `npc_out`, `scheda_di`…), 48 funzioni `*_out`/`di`/`breve` | dict scritti a mano; **nessun `response_model`** ✔. |
| Vocabolari del motore | `mech.py:31-144`, `models._TIPI_*`, `catalogo.FLAGS/COMPORTAMENTI`, `rules.py`, `regole.REGOLE`, `engine.py`, `visione.GRADI` | Insiemi chiusi del motore. |
| Dataclass e registri | `portatore_motore.Pezzi/Caricato`, `concessioni._Fonte`, `decisioni.TipoDecisione`, `gesto.Gesto`, `calendario.Finestra`, `novita.Sezione`, `progresso.Avanzamento`, `richieste_catalogo.TipoVoce`, `png/dati.File/Catalogo` | Strutture di lavoro e registri dei tipi. |
| Cache | `memo.py`, `quadro.py`, `png/dati._carica` | Memoria per sessione o richiesta, preset PNG. |
| Seme | `seme/catalogo.json` (formato `statisfy-catalogo` v1, importato con gli id), costanti `SEED_*`, revisioni Alembic | Il catalogo di un DB nuovo. |
| Import/export | `catalogo_json.py` | Riferimenti per `{tipo, nome}` e `$voce`. |
| Preset PNG | `backend/png/*.yaml`, schema in `png/dati.SCHEMA` | Età, razze, ruoli, luoghi del generatore. |

### 1.4 Frontend

| Struttura | Dove | A che cosa serve |
|---|---|---|
| Contratto della scheda | `api/types.ts` (`Character`, `CharacterSummary`, `Npc`, `Campaign`, `Issue`, `RulesConfig`…) | Rispecchia `serialize.py`, controllato campo per campo: corrisponde. |
| Tipi per dominio | `api/<dominio>.ts`, uno per router | La risposta di ogni rotta, più `xxxApi`. |
| Vocabolari ed etichette | `lib/*.ts`, `api/*.ts`, alcuni componenti | Nomi mostrati e insiemi chiusi (vedi §3, T2). |
| Forgia | `forge/engine.tsx` (`WizardDef`, `DraftState`), `ForgeMeta` | I wizard e il vocabolario mandato dal server. |
| Persistenza del client | 14 chiavi: `statisfy-token`, `statisfy:bozza:*` (30 giorni), `forgia-bozze`, `png-*`, `statisfy-guarda-come`, `statisfy-last-char`, tema, dadi, filtri, `statisfy-rq-seen`… | Sessione, bozze, preferenze. |
| Polling | `usePolling` (14 usi, da 3 a 30 s), `useCharacter` (8 s), `PlanciaGiocatore.refresh` (5 s) | Rilettura dello stato. |

---

## 2. Che cosa perde dati oggi

Queste voci non sono un problema di forma: fanno già sparire informazione.

| # | Dove | Che cosa succede | Gravità |
|---|---|---|---|
| **B1** ✔ | `engine.py:110` contro `rules.py:184` | Il motore conosce 3 posizioni, la scheda ne accetta 5. Un PG «Elevato» o «Coperto» spinto o attirato viene trattato come «Mischia» (`engine.py:2348`): la posizione vera si perde. | alta |
| **B2** ✔ | `routers/master.py:88` contro `png/archivio.py:50-51` | `PATCH /npcs` scrive `role` e `place` senza toccare `npcs.scheda`. Al prossimo salvataggio della scheda, `archivio.salva` le riscrive dal JSON e la modifica del Master sparisce. Lo stesso PATCH scarta i `null` espliciti, quindi un campo non si può svuotare. | alta |
| **B3** | `mech.py:181/273` (`max_length=20`) contro `voce.nome` fino a 120 | `abilita.descrivi` converte gli id in nomi e poi ri-valida. Se un tipo di danno o uno status ha un nome lungo, il parse fallisce e `mech_testo` esce vuoto senza avviso. Va confermato con un test. | media |
| **B4** | `png/archivio.py:50`, `png/genera.py:348` | Nome troncato a 100 caratteri e ruolo/luogo a 200 senza avviso. Una corporatura sconosciuta diventa «Normale»; nel YAML è in minuscolo, nel DB (`_TAGLIE`) con la maiuscola. | bassa |
| **B5** | `catalogo_json.py:33, 292-298` | L'import crea e aggiorna, ma non toglie mai rarità, derivate e tabelle. Dentro i JSON diventano `$voce` solo `voce:<id>` e `status_id`: un id sotto un'altra chiave passa crudo, con l'id del DB di partenza. | bassa |
| **B6** | `api/scontri.ts:99` | `PCT_A_PAROLE` ritraduce «Gravemente ferito» in 25. La soglia vera è la regola `stato_grave_sotto` (seed 50), che il Master può cambiare. | media |

---

## 3. I temi trasversali

Le circa 120 voci delle quattro ricognizioni si riducono a otto cause. Ognuna attraversa più strati, e ognuna è **un pezzo che manca** (D119), non un elenco di casi da correggere uno per uno.

### T1. Il portatore polimorfo è fatto di colonne — alta

Lo stesso concetto, «un PG, un PNG o un esemplare», è scritto in tre strati.

| Strato | Come appare |
|---|---|
| DB | Colonne nullable `pg_id`/`npc_id`/`creatura_id` con CHECK «una sola», ripetute in oltre 20 tabelle. `visione` ha 4 osservatori e 17 colonne `di_*`; `tocco_tempo` e `contatto_tempo` hanno 6 `su_*` (contatto_tempo le copia); `vassallaggio` 3+3; `innesco` 3+3. |
| Backend | 14 moduli hanno la loro mappa `COLONNA`/`TIPI` tipo→colonna. |
| Frontend | `TipoPortatore` è dichiarato 6 volte, con etichette diverse («Creature», «Esemplare», «Esemplari»). |

L'insieme non è uniforme:
- `appartenenza`, `consegna`, `insight` e `oggetto_istanza` accettano l'esemplare;
- `devozione`, `dono_statistica`, `pg_classe`, `pg_statistica`, `pg_talento`, `pg_titolo` e `tratto_scatto` no, e nessuno l'ha deciso esplicitamente;
- `pgAbilita.ts:104` dichiara solo `"pg"|"npc"`.

**Pezzo mancante:** un'entità `portatore` (supertipo con id, come `voce` per il catalogo) a cui puntano tutte le tabelle di stato. Una nuova entità diventerebbe allora una riga, non una colonna in venti tabelle.

### T2. Vocabolari in N copie — alta

Lo stesso insieme chiuso vive nel CHECK del DB, in una o più costanti Python e in una o più costanti TypeScript.

| Vocabolario | Copie |
|---|---|
| Posizioni | `rules.POSITIONS` (5), `engine.POSITIONS` (3), `FALLBACK_POSITIONS` (FE). Causa di B1. |
| Gradi e campi della visione | `visione.py:66`, `dati_comportamento.py:57`, `regole.py:63` (maiuscolo), `engine.py:3450` (interi), `models._CAMPI_VISIONE`, `engine.CAMPI_VISTA`, `RivelaA.tsx:16` |
| Statistiche di combattimento | `mech.STAT_COMBATTIMENTO`, `rules.STAT_SCONTRO`, `engine._REGOLA_STAT`, `engine.STAT_DIFESE`, `calcolo.DERIVATE_DI_AZIONE` |
| Fiducia del PNG | `schemas.Trust`, `in_blocco.FIDUCIA`, `rules.TRUST_LEVELS`, `lib/png.ts ATTEGGIAMENTI`; nessun CHECK su `npcs.trust` |
| Numeri romani | `rules.ROMAN` (già mandato come `meta.roman`), `lib/format.ts:63`, `ActionPanel.tsx:14`, `lib/pgAbilita.ts:9` (algoritmo a sé) |
| Nomi dei tipi di voce | `da_completare.NOMI_TIPO` (`regno:"Regno"`), `lib/importExport.ts TIPI` (`regno:"Organizzazione"`, senza `calendario`); nomi dei sottotipi d'abilità in 4 file FE e in `abilita.NOMI_TIPI` |
| Unità di tempo | 7 copie nel FE; `GIORNO = 86400` in 3 file; turno = 6 s fisso (`StatusAddosso.tsx:23`) mentre `turno_secondi` è una regola; anno = 360 giorni fisso (`regniMaster.ts:7`) mentre il calendario è un dato |
| Vocabolari del DB copiati a mano in Python | `insight.py:52`, `presenti.py:45`, `reputazione.py:33`, `calcolo.py:54/73`, `rules.TAGLIE`. `tipi_danno.py:27` è l'unico che importa. |
| Copiati nel FE | `FLAG_TIPO`, `GENERI_REQUISITO`, `DATI_RICHIESTI/UN_SOLO/CON_OGNI_TIPO`, `FLAG_DANNO`, `COMPORTAMENTI_CHE_SI_CONSUMANO`, `TIPI_RICHIESTA_ABILITA` = `TIPI_ABILITA` (due copie nel FE), `SlotKey`, `SOURCE_KEYS`/`FALLBACK_LABELS`, `GRADE_RARITY` |
| Doppioni letterali | `forge.CATALOGO_TIPO` = `abilita.TIPO_FORGIA`; `mech.OP_DANNO` = `abilita._OP_DANNO`; `concessioni.NOMI_STATO` = `statistiche_fonte.NOMI_STATO`; l'elenco delle fonti senza modificatori in 4 punti; etichette degli eventi riscritte in `mech.describe_effect` |
| Ancora vivi di prima del catalogo | `rules.SKILL_TYPES` (valida ancora la Forgia), `RACES_KNOWN`, `RACE_TEMPLATES`, `mech_templates.CLASS_MECH` (solo nei test) |

**Pezzo mancante:** una sola fonte per ogni vocabolario. Quelli del motore stanno in Python, sono mandati al client in un endpoint di vocabolario (come già succede in parte con `RulesConfig` e `ForgeMeta`) e generano i CHECK. Quelli del mondo sono voci o regole. Il frontend non ne tiene copie.

### T3. Riferimenti per stringa o senza FK — alta

| Dove | Come |
|---|---|
| `legami.da/a` | Stringhe `"pg:3"`, `"png:"`, `"org:"`, `"pos:"`, pulite a mano. Stessa codifica in `mappa_disposizioni.chiave/pos`. |
| `journal_entries.author_id/char_id` ✔, `legami.char_id/autore_id` | Interi senza FK; il codice si difende dal riuso degli id (`characters.py:243`). |
| `rolls.char_id/author_id/request_id`, `roll_requests.char_id/roll_id`, `segreti_legami.legame_id`, `mappa_persone.*`, `mappa_disposizioni.user_id`, `scontri.encounter_id` | Senza FK. |
| `abilita_dato.derivata`, `modificatore.derivata` | La chiave VARCHAR invece di `derivata.id`, anche se `derivata` ha un id dal D412. Lo stesso vale per `regola_cambio.chiave`. |
| `legami.tipo`, `segreti_legami.tipo` | Chiave dentro il JSON di `legami_impostazioni.tipi`. |
| FK generiche a `voce.id` dove il tipo conta | `regno.tipo_id/forma_governo_id`, `seggio.legge_id`, `regno_relazione.tipo_id`, `possedimento_posizione.piano_id`, `possedimento_misura.misura_id`, `scala_reputazione.tipo_organizzazione_id`, `requisito_ingresso.tipo_id`, `abilita_dato.tipo_danno_voce_id` |
| Coppie stringa + id | `tipo_danno_sistema` + `tipo_danno_voce_id` (in `abilita_dato` e `status`); `status_istanza.chiave` libera accanto a `statistica_id` |
| Nomi al posto degli id | `campaigns.master_name`, `admin_log.actor/target` |
| Statistiche per codice | `stats_out` toglie `stat_id`; `StatRow` non ha id; `CreateCharacterRequest.stats` è `{STR,DEX,VIT,INT}`; le righe tornano riassociate per codice. |
| Forgia per nome | `ForgeMeta.classes/races/kingdoms: string[]`, `known_titles {name,rarity}`; classe, origine e titoli scelti o confrontati per nome (`wizardsPg.tsx:143,230,336`). |
| Generatore PNG per nome | `Catalogo.razze/regni/zone` sono solo `{nome}`; default testuali `"umano"`, `"valeria"`; provenienza ricavata con `luogo.split("/")`; `scheda["razza"]` (chiave del preset) accanto a `razza_id`. |
| Riferimenti dentro i JSON | `incantesimo_visto.chi` e `sfere`, `uso_abilita.bersagli` (con `{nome}` come ripiego), `porzione.entita`, `routine.stop`, `forge_entries.data` (oggetto, dio e sfera; abilita, titolo, classe e razza hanno invece colonne FK) |
| Ramo su un'etichetta | `DaCompletare.tsx:43` confronta `tipo_nome === "Maledizione"`. |
| Rarità per nome | `rules._NOMI_DI_PRIMA` («Non Comune» contro «Non comune»), `TITLE_ACQ.get(rarity)`, rarità del PNG «Comune» |

Sono invece **intenzionali**, e vanno lasciati: i nomi salvati per la storia (D263: `missione_*_nome`, `reputazione_evento.bersaglio_nome`, `regno_evento.da_nome/a_nome`, `novita.testo`) e l'export del catalogo per nome (`catalogo_json.py:8-11`).

### T4. Forme senza contratto — alta

- Nessuna risposta ha un `response_model` ✔: la forma la conoscono le docstring e il frontend. Nella stessa risposta convivono chiavi inglesi e italiane (`resources`/`risorse`, `race`/`razza`, `reputation`/`gilda`).
- 12 PATCH prendono `dict = Body(...)` validato a mano; `voci.crea` prende `dict[str, Any]`; `mech` entra come dict libero.
- Lo stato del motore (`scontri.state`) è un dict descritto solo in `engine.py:3-43`. Sono senza modello anche `npcs.scheda`, `forge_entries.data`, `tickets.esito/meta` e `uso_abilita.definizione`.
- Nel frontend: `Draft`/`Computed = Record<string, any>`, 11 `as unknown as`, 43 `Record<string, unknown>`, 46 `Number(x) || 0` che fondono null e NaN in 0.
- Tipi che non dicono ciò che arriva: `Reputation` omette `id`, `bersaglio`, `valore`, `portata`, `fascia` e `prossima_fascia`. Campi dichiarati e mai letti: `ForgeMeta.races_known`, `stat_codes`, `library_skills`, `creature_mult`.
- Nomi uguali per forme diverse: `StatusDef`, `CategoriaCorpo`, `Misura`, `Membro`, `TipoDato`, `Bozza`.

**Pezzo mancante:** modelli di risposta Pydantic, da cui generare i tipi TypeScript. Così R1–R3 del frontend spariscono da sole.

### T5. Lo stesso fatto scritto due volte — media

| Fatto | Le due copie |
|---|---|
| Ruolo, luogo e razza del PNG | colonne `npcs.role/place/razza_id` e JSON `npcs.scheda`; `place` testo accanto a `possedimento_id`. Causa di B2. |
| Combattenti in scontro | `scontri.state` e `pg_risorsa` + `status_istanza`, «sincronizzati» |
| Collegamento tiro ↔ richiesta | `rolls.request_id` e `roll_requests.roll_id`; `roll_requests.status='risolta'` ricavabile; `rolls.total` è una somma |
| Nome della voce in Forgia | `forge_entries.name/summary` copiati dal catalogo e sovrascritti alla lettura; anche `data.assignments[].name` |
| Numero di sessione | `campaigns.session` e `max(sessione_tavolo.numero)` |
| Proprietario di un insight | `insight.pg_id/npc_id/creatura_id/abilita_id` ripetono `pg_abilita` via `istanza_id`, senza FK composta che li tenga uguali |
| Valori in cache | `reputazione.valore` (ultimo evento), `pg_titolo.unico_blocco`, `visione.chiave`, `appartenenza.esclusiva_tipo_id` (copia di `regno.tipo_id`), `missione_partecipazione.stato` contro `chiusa_at`, `characters.name_key`, `abilita.sottotipo` = `voce.sottotipo` |
| Chi siede in un seggio | `seggio.pg_id/npc_id` e `rango.seggio_id` + `appartenenza` |
| Risorse nella scheda | `resources {code: valore}` e `risorse[]` (con `code` **e** `codice`); il motore ne usa una terza forma |
| Classe nella scheda | `Character.classe` = nome dell'ultima di `classi[]` |
| Meccanica | `mech` e `mech_nomi` (con `per_id=True` sono la stessa cosa) |
| Rarità | tre identificatori: `name`, `key`, `chiave` |
| Colonna morta ✔ | `dio.dominio` (VARCHAR), «non più letta né aggiornata» (`models.py:773`): si può togliere |

### T6. Due modelli per lo stesso concetto — media

| Concetto | Modello A | Modello B |
|---|---|---|
| Formula | `formula` + `formula_termine` (relazionale, «mai una stringa da interpretare») | `derivata.formula` (albero JSON); in più `png/genera.py:366` scrive fisso «100 + VIT × 15» |
| Genitori multipli | `categoria_oggetto_genitore`: tutti in tabella | `abilita.deriva_da_id` e `status.parent_id` («primo genitore») + ponte per gli altri |
| Ricarica | `ricarica` (abilità per portatore) | `oggetto_istanza.cariche_spese/ricarica_s` + `oggetto.uso_*` (stessa regola D96) |
| Atteggiamento verso il PG | `reputazione` + `scala_reputazione` | `npcs.trust` (testo); `tabella_nomi.scala_del_favore` accanto alla scala con bersaglio dio |
| Ricompensa | `ricompensa` (scontro) | `missione_ricompensa` |
| Bonus da una fonte | `concessione` | `fonte_statistica` (stessi `fonte_id`, `vincolata`, `vale_se`, stesso CHECK) |
| Tipi di relazione | voce `tipo_relazione` (regni) | JSON `legami_impostazioni.tipi` + `TIPI_BASE` (legami) |
| Metamagie | `sfera.metamagia_nome/testo` | `tabella_nomi.metamagie` |
| «Carta» di presentazione | colonne di `classe` | colonne gemelle di `regno` |
| «Il Mondo» come committente | `missione`: nessuna origine | `missione_finale.committente_mondo` |
| Richieste | `tickets` (tre usi in una tabella) | `issues` (legacy, ancora referenziata) |
| PNG | colonne nuove (`razza_id`, `possedimento_id`, righe `pg_*`) | colonne testuali legacy (`knows`, `debts`, `secret`, `history`, `trust`, `place`) |
| Rarità | `rarita` non è una voce | tutto il resto del catalogo lo è |

### T7. Il tempo non ha un tipo — media

- Tutti i timestamp sono `VARCHAR(40)`, molti con default `''`.
- La sessione è un intero senza FK verso `sessione_tavolo` in `scontri`, `uso_abilita`, `ricompensa`, `regola_cambio`, `porzione`, `contatto_tempo`, `forge_entries` e `journal_entries`.
- Ogni log ha la sua forma del tempo: `ora`, `at`, `sessione` + `ora_gioco`.
- Si collega al punto aperto sul tempo asincrono dei giocatori: lì serve un «quando» unico (sessione + ora di gioco + ora reale), e oggi ognuno lo scrive a modo suo.

### T8. Il seme in tre posti — media

Il catalogo di un DB nuovo nasce da tre fonti:
1. `seme/catalogo.json`;
2. gli `assicura_seed` che rileggono le costanti Python (`SEED_SFERE`, `SEED_STATUS`, `SEED_RISORSE`, `SEED_DEI`, `SEED_MIRACOLI`, `SEED_CATEGORIE`, `classi.SEED`, `razze.SEED`, `titoli.SEED`, `CRESCITA_SEED`);
3. le revisioni Alembic, che scrivono gli stessi valori (i commenti lo ammettono).

La coerenza la tengono solo i test. Dato che i dati verranno azzerati all'hosting (D59), il JSON può diventare l'unica fonte.

### Difetti di design per eccezioni (contro D112)

Restano nello schema casi speciali che dovrebbero essere dati:
- `abilita`: colonne valide per un solo sottotipo, garantite da CHECK (potenza solo per i miracoli, sfera e categoria solo per le skill, livello di lancio solo per gli incantesimi, `vale_usando` solo per le passive).
- `oggetto_slot`: 16 slot fissi nel CHECK.
- `modificatore.bersaglio_tipo`: 11 casi in un CHECK.
- `statistica.di_sistema` e `risorsa.di_sistema`.
- `creatura.cavalcabile`: una colonna invece di un flag.
- `avviso_combinazione`: solo classe × regno.
- `concessione` con 4 colonne di fonte («domani un dungeon avrà la sua colonna»).
- `innesco`: colonne che valgono solo per una data azione.

---

## 4. Priorità suggerita

| Ordine | Cosa | Perché |
|---|---|---|
| 1 | **B1, B2** | Perdono dati già oggi; correzioni piccole (un solo elenco di posizioni; il PATCH del PNG scrive anche la scheda, o la scheda smette di tenere ruolo e luogo). |
| 2 | **B3** | Un test con un nome lungo dice se è reale. |
| 3 | **T3**: `legami`, `journal_entries`, `rolls`, `derivata` per chiave | Sono le violazioni più nette di «entità, non stringhe». Con il wipe all'hosting (D59) non serve convertire dati. |
| 4 | **T1**: l'entità `portatore` | È il pezzo che toglie più colonne e più mappe in tutti gli strati. È una scelta di modello, quindi è da decidere insieme. |
| 5 | **T4 + T2**: modelli di risposta e un endpoint di vocabolario, con i tipi del frontend generati | Toglie le copie del frontend e il problema dei tipi che mentono. |
| 6 | **T5–T8** e le eccezioni | Pulizia, da fare quando si tocca la zona. |

Voci rapide e sicure, a costo quasi nullo: togliere `dio.dominio`, `schemas._Item` e `concessione.rarita_id` (se confermata inutilizzata); usare `meta.roman` invece delle 3 copie del frontend; unificare `TIPI_RICHIESTA_ABILITA`/`TIPI_ABILITA` e `JOURNAL_LIMITS`/`LIMITS`.
