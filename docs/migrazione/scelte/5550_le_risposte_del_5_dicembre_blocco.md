# Scelte tecniche: Le risposte del 5 dicembre, blocco 3 — le costanti come dati: D461–D463 (5550–5569)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le risposte del 5 dicembre, blocco 3 — le costanti come dati: D461–D463 (5550–5569)

5550. **Le regole nuove** stanno in `regole.COSTANTI_COME_DATI` (chiave → seme, minimo, massimo, nome, descrizione),
  unito a `REGOLE` dopo quelle di D410: `turno_secondi` (1–86.400), `motore_precisione`, `motore_evasione`,
  `motore_critico` (0–100), `motore_blocco` (0–100), `motore_difesa`, `motore_difesa_magica`, `motore_molt_fisico`,
  `motore_molt_magico`, `motore_iniziativa`, `motore_arma_min`, `motore_arma_max`, `abilita_x_predefinito` (1–1000),
  `abilita_usi_per_ricarica` (1–1000). Sono numeri, quindi regole (D26), non catalogo.
5551. **La durata del turno** si legge con `rules.turno_secondi()` (e `mech.turno_secondi()`, la stessa regola letta dal
  quadro: mech non importa rules). Tolti `rules.TURNO_SECONDI`, `mech.TURNO_SECONDI` e `ricariche.TURNO`. In
  `mech.CD_SECONDI` l'unità «turni» vale `None` e `mech.secondi_di(unita)` la legge dalla regola; le altre unità restano
  il calendario fisso di D315 (un minuto, un'ora… non sono regole: sono l'unità del tempo di gioco). I parametri che
  avevano il turno come valore predefinito (`risorse.imposta_rigenerazione(ogni_secondi=…)`, `engine.combina(durata_s=…)`)
  hanno `None` e leggono la regola alla chiamata.
5552. **I dati del seme scritti in secondi** (le durate suggerite degli status, `status.SEED_DURATE`; «All In» di
  `titoli.SEED`) restano numeri scritti: sono dati, non la regola. Li calcola `rules.TURNO_SECONDI_SEME` (6), il valore
  di partenza della regola, che serve solo a loro e ai test delle revisioni vecchie che lo confrontano.
5553. **I valori del motore**: `engine.default_stats()` (al posto di `DEFAULT_STATS`) e `engine.arma_predefinita()` (al
  posto di `[10, 10]` in `combatant`, `basic_attack`, la formula «arma»). Le chiavi sono il vocabolario del motore
  (`mech.STAT_COMBATTIMENTO`), i numeri le regole `motore_*`. L'evocazione prende i valori della regola salvo
  precisione e iniziativa, che sono quelle di chi la evoca (come prima).
5554. **`abilita.x_predefinito()`** (al posto di `X_PREDEFINITO`) e **`calcolo.usi_per_ricarica_base()`** (al posto di
  `USI_PER_RICARICA`; il calcolo resta puro e legge solo il quadro). Il controllo di un modificatore «imposta» sugli
  usi per ricarica resta «almeno 1» (un'abilità che esiste si usa almeno una volta): è un tetto tecnico, non la regola.
5555. Le revisioni vecchie che hanno le loro copie dei numeri (0018, 0022, 0027) restano come sono: i test le
  confrontano con il valore di partenza.
5556. **La tabella `tabella_nomi`** (`app/models.py` `TabellaNomi`): id, `chiave` unica (40), `nome` (120), `righe`
  (JSON, l'elenco in ordine). Una riga per elenco, non una riga per voce: gli elenchi si leggono interi e in ordine, e
  le bozze della Forgia salvano la chiave di una riga (la zona «vulcano», la metamagia «empower»), non un id. È la forma
  più leggera che tiene il comportamento identico, come le rarità e le derivate (D412, D413): per chiave, nel quadro,
  nell'import e nell'export.
5557. **Lo schema di ogni elenco** (`app/tabelle_nomi.py`, `SCHEMI`): i campi che il programma legge, con il tipo e se
  sono obbligatori. `gradi_di_potere` [{min, name}] (in ordine di `min`, perché `power_rank` li scorre dall'ultimo);
  `profili_bottino` [{name, text, up, same, down}] (up + same + down al più 100: un d100); `zone_magiche` [{key, name,
  plus?, minus?}]; `linee_di_potere` [{v, name, surge}]; `metamagie` [{key, name, en, lv, text}]; `scala_del_favore`
  [{v, name}]. Il campo che identifica una riga (`min`, `name`, `key`, `v`) è unico. Un campo sconosciuto, una chiave
  che il programma non conosce o un elenco vuoto sono errori: l'import li dice e non scrive nulla di quell'elenco.
5558. **Le letture**: `quadro.tabella(chiave)` (il quadro porta `tabelle`: {chiave: righe}; una tabella che manca nel DB
  vale il seme) e, in `rules`, `power_ranks()`, `drop_kinds()`, `metamagic()`, `magic_zones()`, `ley_lines()`,
  `favor_scale()` al posto delle sei costanti. Le risposte di `GET /api/rules` e `GET /api/forge/meta` sono le stesse.
5559. **L'import e l'export JSON** (D355) portano la sezione `tabelle` ([{chiave, nome, righe}], per chiave come le
  rarità: `_per_chiave`), dopo le derivate; il rapporto ha `tabelle` e il contatore `tabelle`. Il formato resta alla
  versione 1 (la sezione è facoltativa). `catalogo_json.uguali` confronta anche `tabelle`. `tabella_nomi` è catalogo
  (`ALTRE`).
5560. **Il seme**: la sezione `tabelle` di `app/seme/catalogo.json` è la fonte (come `regole`, `rarita` e `derivate`):
  la leggono `tabelle_nomi.semina` (il seed di un DB nuovo, dopo le derivate) e la revisione 0106;
  `python -m scripts.seme_json` la tiene com'è e controlla che il DB seminato la dia uguale.
5561. **`MIRACLE_NATURES`, `MIRACLE_AGAINST`, `POSITIONS`, `ENVIRONMENTS`, `DROP_CATEGORIES`** e gli altri vocabolari di
  `rules.forge_config` non erano nell'elenco di 5304 e restano nel codice. Domanda all'autore: se anche loro vanno nel
  catalogo (la stessa tabella li porterebbe senza codice nuovo oltre allo schema).
5562. Restano nel codice, come telaio (D463): `NOME_MIN`/`NOME_MAX` e i tetti tecnici (`VOCI_MAX`, `RIGHE_MAX`…), i
  campi delle meccaniche, `creature.NOME_PREDEFINITO` (un testo di ripiego, non un numero), `abilita.MECH_VERSIONE`.
5563. **I testi d'aiuto della Forgia della magia** (`frontend/src/forge/wizardsMagic.tsx`, `R(meta)`): tempo di lancio,
  ricarica (anche il suggerimento «⌈L / divisore⌉»), metamagia di sfera e sintonia della zona leggono i numeri da
  `forge_config.magia_regole` (`lancio_divisore`, `combinazione_tempo`, `ricarica_divisore`, `ricarica_minima`,
  `zona_sintonia`) e `sphere_meta_lv`; il livello di lancio è rosso sopra `spell_max_level` (D417), non sopra 10. Il
  testo del costo («10 × L × (L+1)…») e quello dei miracoli restano scritti (domanda: se servono anche loro).
5564. **L'editor delle meccaniche** (`MechEditor.tsx`) legge la durata del turno dal vocabolario (`mech.vocabulary`
  porta `turno_secondi`) per scrivere in secondi la durata in turni di un'applicazione; senza, 6.
5565. **La revisione 0106** (sul ramo del blocco 3 si aggancia alla 0104; all'unione con gli altri lavori del blocco 3
  va dopo la 0105): crea `tabella_nomi`, la semina dal file del seme, scrive le regole nuove che mancano. Idempotente.
  Indietro: toglie la tabella (un elenco cambiato dal Master si perde) e le regole nuove.
5569. I test sono in `backend/tests/test_blocco3_costanti.py`. Aggiornati per i nomi nuovi: `test_d61_d73`, `test_d88_d90` (l'elenco delle regole cresce),
  `test_d84_d86`, `test_d96_d98`, `test_d99_d100`, `test_passo6c1`, `test_passo7b`, `test_passo7c`, `test_passo9`,
  `test_risorse`, `test_risposte_05_12`, `test_rules`.

