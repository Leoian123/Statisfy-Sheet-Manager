# Piano di D112 — ogni variazione è un'abilità concessa da una fonte

Piano di lavoro, non codice. Parte dal ramo `migrazione/entita` al commit `89ea549`. La decisione è in [DECISIONI.md](DECISIONI.md), D112; se questo piano e D112 dicono cose diverse, vale D112.

Dati letti per scriverlo: la copia di sola lettura `statisfy-backup-2026-11-26-manuale-pre-0031.db` (revisione 0029) e il codice del ramo (revisione 0030).

---

## Com'è andata

Scritto all'unione. Il piano qui sotto resta com'era: dove il lavoro se ne è allontanato lo dicono i file dei pacchetti («Deviazioni dal piano»).

| Pacchetto | Commit su `migrazione/entita` | Revisione | Scelte | File |
|---|---|---|---|---|
| A — Fondamenta | `8f2c6d1` | `0032` | 2300–2319 | [D112_A.md](D112_A.md) |
| D — Interfaccia e parole | `589314c` | — | 2390–2399 | [D112_D.md](D112_D.md) |
| C — Status | unione `48dc73f` | `0033` | 2360–2386 | [D112_C.md](D112_C.md) |
| B — Specializzazione e motore | unione `6bb0196` | `0034` | 2320–2343 | [D112_B.md](D112_B.md) |
| E — Comportamenti da ogni fonte | **in corso** | — | 2400–2419 | [D112_E.md](D112_E.md), in scrittura |

- **Ordine.** A da solo; poi B, C e D in parallelo dal commit di A; uniti nell'ordine D, C, B. E è nato dopo (§10): parte da B e C.
- **Catena delle revisioni:** `0031` (D107) → `0032` → `0033` → `0034` → `0035`. La `0034` era nata dopo la `0032` ed è stata ricucita dopo la `0033` all'unione.
- **Documenti.** Le scelte dei pacchetti sono in [DECISIONI.md](DECISIONI.md), «Scelte tecniche», blocco D112, con le scelte superate segnate una per una. Aggiornati [SCHEMA.md](SCHEMA.md) (§3.4, §3.6, §3.7b, §3.8, §4.3, §4.4, §4.6a, §4.10) e `docs/API.md`.
- **Domande.** La 3 di §11 è stata tolta. Le altre quattro, più quelle nate nei pacchetti, sono in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md), «Dopo D107–D112»: dieci, aperte. I punti da rileggere sono in [DA_RIVEDERE.md](DA_RIVEDERE.md), «D112».
- **In più, all'unione.** Il test sulle parole per il backend (`tests/test_d112_parole.py`). La revisione `0035`, che toglie `pg_statistica.titoli` per il principio di D107 (scelte 2225–2228).
- **Non fatto.** Le schermate non sono state aperte in un browser. Il pacchetto E non è ancora unito: fino ad allora un comportamento concesso da una fonte che non è uno status non agisce in scontro.

---

## 1. In breve

- Una **specializzazione** non contiene più effetti né modificatori. Indica un'abilità del catalogo e la concede al personaggio.
- Uno **status** non porta più modificatori né comportamenti propri. Concede una o più abilità passive a chi lo porta, finché dura.
- **Quando un'abilità passiva agisce** lo dice la sua condizione. Nasce una condizione nuova, valida per ogni abilità passiva: «usando l'abilità X o un suo discendente».
- Spariscono tutte le regole scritte «per le specializzazioni»: i rifiuti di D105, il «tace fuori dalle azioni» di D106, il legame fra status e specializzazioni della revisione 0030.
- Tre revisioni nuove (0032, 0033, 0034). Nessuna revisione già unita viene riscritta.
- Quattro pacchetti di lavoro: A da solo per primo, poi B, C e D in parallelo.

---

## 2. Che cosa cambia nello schema

### 2.1 Colonne e tabelle

| Dove | Che cosa | Revisione | A che cosa serve |
|---|---|---|---|
| `abilita` | nuova colonna `vale_usando_id` (riferimento a un'altra abilità, facoltativo) | 0032 | La condizione «usando l'abilità X o un suo discendente». Vuota = nessuna condizione d'uso. Solo su un'abilità passiva, mai verso sé stessa. |
| `particolarita` | nuova colonna `abilita_id` (riferimento a un'abilità) | 0032 | L'abilità che la specializzazione concede. |
| `pg_abilita` | nuova colonna `particolarita_id` (riferimento alla specializzazione, si cancella con lei) | 0032 | L'istanza che il personaggio ha **perché** quella specializzazione gliela concede. Come `concessione_id` per le altre fonti. Mai tutte e due insieme. |
| `modificatore` | nuova colonna `status_id` (riferimento a uno status, facoltativo) | 0032 | Serve al bersaglio nuovo «intensità di uno status applicato». |
| `modificatore` | due bersagli nuovi: `costo` e `intensita_status` | 0032 | «Dardo Arcano costa 10 MP in meno»; «il Veleno che applichi vale il 20% in più». |
| `status` → abilità | i modificatori e i comportamenti degli status diventano abilità passive concesse (solo dati) | 0033 | Vedi §4. |
| `status` | sparisce la colonna `mech` | 0033 | Era prevista per gli effetti propri dello status. È vuota per tutti e con D112 non ha più senso. |
| `particolarita` | vincolo: una specializzazione ha sempre `abilita_id`, una variante mai | 0034 | Garantito dal database, dopo la conversione. |
| `modificatore` | sparisce la colonna `particolarita_id`; ogni riga appartiene a una voce del catalogo | 0034 | Una specializzazione non porta più modificatori. |
| `status_istanza_specializzazione` | la tabella sparisce | 0034 | Non serve più (vedi §5.3). |

### 2.2 I due bersagli nuovi dei modificatori

- **`costo`**: cambia il costo dell'azione in corso. `risorsa_id` dice quale risorsa; vuoto = ogni costo dell'azione. Regole di D17 (`imposta`, `somma`, `aumenta`). Il risultato non scende mai sotto zero. Su quali azioni vale lo dice la condizione dell'abilità che lo porta: con «usando Dardo Arcano» vale per Dardo Arcano e i suoi discendenti; senza condizione vale per ogni azione.
- **`intensita_status`**: cambia l'intensità di uno status nel momento in cui un'azione di chi possiede l'abilità lo applica. `status_id` dice quale status; vale anche per i suoi derivati. Il numero cambiato resta scritto sull'istanza dello status.

Nessun altro bersaglio nuovo. Usi per ricarica e potenza esistono già.

### 2.3 Le revisioni già unite (0027–0030)

Regola seguita: una revisione unita non si riscrive. C'è almeno un database (quello vero) che le ha già eseguite: riscriverle lo lascerebbe diverso da uno nuovo. Si va avanti con revisioni nuove.

| Revisione | Che cosa ha fatto | Che cosa succede con D112 | Lavoro sulla revisione |
|---|---|---|---|
| 0027 fusione dei nodi, più genitori | `pg_abilita.fuso_in_id`, tabella `abilita_genitore` | **Resta com'è.** La fusione e i più genitori servono ancora (§6.4). Cambia solo il codice che decide quali passive valgono. | 0 ore |
| 0028 insight | due colonne su `insight` | **Resta com'è.** D112 non la tocca. | 0 ore |
| 0029 ricariche | conto degli usi dalla partenza della ricarica; vincolo allentato perché una specializzazione porti `usi_ricarica` | La parte sulle ricariche **resta**. La parte sul vincolo è **superata**: la 0032 riscrive il vincolo, la 0034 toglie la colonna. Non si riscrive la 0029. | 0 ore (il lavoro è nella 0032 e nella 0034) |
| 0030 status e specializzazioni | tabella `status_istanza_specializzazione` | **Superata.** La 0034 toglie la tabella. Non si riscrive la 0030. | 0 ore (il lavoro è nella 0034) |

Revisioni nuove:

| Revisione | Pacchetto | Contenuto | Stima |
|---|---|---|---|
| 0032 | A | Solo aggiunte: le quattro colonne e i due bersagli di §2.1. Nessun dato cambia. | 1,5 ore |
| 0033 | C | Solo dati, più una colonna tolta: status → abilità concesse (§4.4). | 2,5 ore |
| 0034 | B | Conversione delle specializzazioni esistenti (§5.2), poi i vincoli e le rimozioni. | 2 ore |
| | | **Totale revisioni** | **6 ore** |

La 0031 è di D107 e nasce in parallelo. La 0032 la segue. Se la 0031 non è ancora sul ramo quando A parte, A mette la 0032 dopo la 0030 e chi unisce ricuce la catena (come già fatto per la 0030, scelta 2126).

Tornando indietro:
- dalla 0034: le colonne e la tabella tornano, vuote. Le specializzazioni convertite restano convertite: il programma di prima le vede senza effetti.
- dalla 0033: gli status non riprendono modificatori e comportamenti. Le abilità create restano nel catalogo. Si fa la copia del database prima, come per D107.
- dalla 0032: le colonne spariscono; si perdono le condizioni d'uso e i modificatori con i bersagli nuovi.

---

## 3. Che cosa cambia al tavolo

Ciò che giocatori e Master vedono di diverso.

**Chiudendo un ciclo.**
- Il Master non «scrive una specializzazione». Sceglie un'abilità del catalogo, oppure ne crea una nuova con un nome, e la specializzazione la concede.
- L'abilità compare sulla scheda fra le abilità del personaggio, con il suo nome, e sotto dice da dove viene: «dalla specializzazione di Dardo Arcano, ciclo 1».
- Può essere una passiva o un'attiva. Può portare qualsiasi cosa: bonus a statistiche, PF massimi, difese, effetti, costo, usi, inneschi. L'editor non rifiuta più nulla «perché è una specializzazione».

**Quando vale un bonus.**
- Una passiva senza condizione d'uso vale sempre: sulla scheda, quando si attacca, quando si viene colpiti.
- Una passiva con «usando Spada o un suo discendente» vale solo durante un'azione compiuta con Spada o con un suo ramo. Sulla scheda il numero resta quello di base e la spiegazione mostra il bonus con il motivo: «vale solo usando «Spada» o un suo discendente».
- Un contrattacco («quando vieni colpito») scatta sempre, se la passiva non ha una condizione d'uso. Non serve aver agito prima.

**Status.**
- Uno status mostra le abilità che concede. Il bonus nella spiegazione di un numero porta il nome dell'abilità e sotto lo status da cui viene: «Corpo provato dalla morte (da Debolezza post-mortem ×2)».
- Un effetto messo in uno status vale per chiunque lo porti: chi l'ha lanciato, un alleato, un nemico.
- I numeri non cambiano: stessi valori, stesse regole di D17.

**Cose che prima non si potevano fare e ora sì.**
- Far costare meno un'abilità.
- Dare con una chiusura di ciclo un bonus generale (PF massimi, una difesa) o un'abilità attiva.
- Potenziare lo status che un'abilità applica, per chiunque lo riceva.

**Cose che spariscono.**
- I messaggi «una specializzazione non porta…», «crea una passiva generale…».
- Le parole «passiva generale», «passiva di nodo», «passiva di fine ciclo». Restano solo «abilità passiva», «abilità attiva», «specializzazione».

---

## 4. Status: che cosa resta e che cosa passa a un'abilità

### 4.1 Il criterio

- **Resta sullo status** ciò che descrive lo status in sé: che cos'è, quanto dura, come si accumula, quando finisce.
- **Passa a un'abilità concessa** ciò che cambia qualcosa per chi lo porta: numeri, danni a ogni turno, comportamenti.

Lo status concede queste abilità in modo vincolato: valgono finché lo status è addosso (D81).

### 4.2 Voce per voce

**Campi della definizione (`status`)**

| Campo | Destino | Nota |
|---|---|---|
| nome, descrizione, altri nomi | resta | |
| `parent_id` (deriva da) | resta | Un derivato eredita anche ciò che il genitore concede (già così, scelta 1321). |
| `categoria` (forma) | resta | Dice che una forma toglie la precedente. |
| `polarita` | resta | |
| `durata_suggerita_s` | resta | |
| `stack_max` | resta | |
| `soglia`, `diventa_id` | resta | |
| `dispellabile` | resta | |
| `mech` | **si toglie** | Vuoto per tutti; con D112 lo status non ha effetti propri. |
| tipo di danno (`tipo_danno_sistema`, `tipo_danno_voce_id`) | resta, **caso da vedere** | §4.3, punto 3. |
| righe di `modificatore` | **passano a un'abilità** | §4.4. |
| concessioni | resta | È il meccanismo stesso. |
| regole di combinazione | resta | |

**Flag «quando finisce e altre regole»**

| Flag | Destino |
|---|---|
| `persiste_alla_morte`, `rimosso_dal_riposo`, `termina_con_scontro`, `avvisa_scadenza` | resta |
| `si_rompe_colpito`, `si_rompe_agisce` | resta (dicono quando lo status finisce) — caso da vedere, §4.3 punto 6 |
| `malus_morte`, `bonus_morte` | resta (dicono quale status applica la morte) |
| `invisibilita` | resta (dice che lo status non si applica a chi è rivelato) |
| `valore_negativo` | resta — caso da vedere, §4.3 punto 7 |

**Flag di comportamento: passano tutti a un'abilità passiva**

Ogni comportamento diventa un'abilità passiva del catalogo che porta quel comportamento, come «Incantatore» (D83). Lo status la concede. I nomi sono proposte (D26): l'autore li rivede.

| Comportamento (flag) | Abilità passiva proposta | La concedono oggi |
|---|---|---|
| `salta_turno` | «Turno saltato» | Congelato, Stordito, Sonno |
| `immobilizzato` | «Movimento bloccato» | Immobilizzato |
| `silenzio` | «Voce spezzata» | Silenzio |
| `disarmo` | «Mani vuote» | Disarmato |
| `provocazione` | «Bersaglio obbligato» | Provocato |
| `charme` | «Volontà piegata» | Charme |
| `confuso` | «Bersagli a caso» | Confuso |
| `non_bersagliabile` | «Non bersagliabile» | Invisibile, Inafferrabile |
| `invulnerabile` | «Nessun danno» | Invulnerabile |
| `non_ostile` | «Non attacca per primo» | Neutrale |
| `rivelato` | «Sempre visibile» | Rivelato |
| `marchio` | «Danni subiti aumentati» | Marchio |
| `vulnerabilita` | «Debolezza a un tipo di danno» | Vulnerabile |
| `resistenza` | «Resistenza a un tipo di danno» | Resistente |
| `anti_cura` | «Cure ridotte» | Ferita grave |
| `danno_bonus` | «Danni inflitti modificati» | Potenziato, Indebolito |
| `furto_vita` | «Furto di vita» (passiva) | Furto di vita |
| `riflesso` | «Danno riflesso» | Spine |
| `scudo` | «Assorbimento dei danni» | Scudo |
| `salvavita` | «Ultimo respiro» | Salvavita |
| `legame` | «Danno condiviso» | Legame |
| `azioni_extra` | «Azione principale in più» | Azione extra |
| `reazioni_extra` | «Reazione in più» | Reazione extra |
| `lanci_doppi` | «Due incantesimi con un'azione» | Lancio doppio |
| `tick_danno` | «Danno a ogni turno» | Veleno, Bruciatura, Sanguinamento |
| `tick_cura` | «Cura a ogni turno» | Rigenerazione |
| `stat_mod` | «Statistica modificata» | Modifica |

Dove il nome proposto coincide con quello di uno status o di un'abilità che c'è già, la revisione aggiunge « (passiva)».

**Campi dell'istanza (`status_istanza`)**

| Campo | Destino |
|---|---|
| durata, stack, intensità (`valore`), etichetta, polarità scelta, visibile al giocatore, scatto, origine, chi l'ha applicato | resta: sono dati dell'istanza |
| `statistica_id`, `chiave` (il bersaglio di «Modifica») | resta, **caso da vedere** (§4.3 punto 4) |
| `tipo_danno_voce_id` | resta, **caso da vedere** (§4.3 punto 3) |
| `blocco_abilita_id`, `blocco_grado`, `blocco_rami` (D89) | resta, **caso da vedere** (§4.3 punto 5) |

**Come l'intensità e gli stack arrivano all'abilità concessa.**
- L'abilità concessa da uno status legge due numeri dall'istanza che la concede: l'intensità e gli stack.
- Una riga di modificatore senza valore scritto vale l'intensità dell'istanza. Una riga con il valore scritto vale per ogni stack se è `somma` o `aumenta`; un `imposta` non si moltiplica mai. È la regola di oggi (`calcolo.da_status`), spostata sull'abilità.
- Un comportamento con un numero («+valore% danni subiti») legge l'intensità allo stesso modo.
- Quando la stessa abilità è concessa da una fonte che non è uno status (un titolo, una razza), l'intensità sta nei `parametri` della concessione: nuova chiave `valore`, accanto a `grado`. Senza un'intensità la riga non dà nulla e la spiegazione lo dice.
- Lo status «Modifica»: l'istanza dice quale statistica e di quanto, come oggi. La passiva «Statistica modificata» legge tutti e due dall'istanza.

**Fonte attiva o passiva (D17).** Un'abilità avuta per uno status conta come effetto **attivo**, attivato quando lo status è stato applicato. Così il test di D17 resta vero: «All In» scarta la passiva «Re dei Giochi». Vedi «Domande per l'autore», 1.

**L'intento di D108 detto con D112.** «Gli effetti che un'azione dà allo status che crea agiscono per chi lo porta» si ottiene con due cose già dette:
1. l'abilità che potenzia l'azione cambia lo status **mentre nasce**: ne aggiunge uno (effetto «al lancio») oppure ne alza l'intensità (bersaglio `intensita_status`);
2. lo status, una volta addosso, agisce per chi lo porta tramite le abilità che concede.

Nessun legame fra status e specializzazione da ricordare. L'istanza conserva l'origine (abilità e chi l'ha usata), come oggi.

### 4.3 Casi che non rientrano bene nel criterio

Per ognuno: che cosa fa l'implementazione stanotte.

1. **Scudo e Salvavita hanno uno stato che si consuma.** Lo Scudo è una riserva di punti che scende; il Salvavita si usa una volta. Il comportamento passa all'abilità, ma la riserva resta sull'istanza dello status (la sua intensità). Stanotte: così.
2. **Legame, Provocato e Charme indicano un altro combattente** (chi ha creato lo status). Il comportamento passa all'abilità; «chi» resta sull'istanza (l'origine). Stanotte: così.
3. **Il tipo di danno dello status.** «Veleno» è anche un tipo di danno, e il tipo serve al danno a turno, alla resistenza e alla vulnerabilità. Descrive lo status, ma decide che cosa subisce chi lo porta. Stanotte: resta sullo status e sull'istanza; l'abilità concessa lo legge da lì.
4. **«Modifica» sceglie il bersaglio per istanza.** Un'abilità del catalogo ha righe con un bersaglio fisso; qui il bersaglio lo decide chi applica. Stanotte: resta sull'istanza, la passiva lo legge.
5. **Il blocco di D89** (lo status limita il grado usabile di un'abilità) cambia qualcosa per chi lo porta, ma lo decide il Master istanza per istanza. Stanotte: resta com'è, non si tocca.
6. **«Si rompe se colpito» e «si rompe agendo».** Dicono quando lo status finisce, quindi restano. Ma si possono leggere anche come un comportamento di chi lo porta. Stanotte: restano sullo status.
7. **«Il valore conta con il segno meno»** (Indebolito). Dice come leggere l'intensità. Stanotte: resta sullo status. L'alternativa pulita sono due passive distinte, «Danni inflitti aumentati» e «Danni inflitti ridotti».
8. **Un comportamento concesso da una fonte che non è uno status** (un titolo che concede «Nessun danno»). Il modello lo permette. Stanotte il motore legge i comportamenti solo attraverso gli status: l'abilità compare sulla scheda ma in scontro non agisce. L'editor avvisa. Completarlo è lavoro del motore, stimato 3 ore, da fare dopo.
9. **Le creature non hanno abilità del catalogo** (scelta 1319). Le passive concesse da uno status si leggono dalla definizione, quindi per una creatura valgono. Un'abilità **attiva** concessa da uno status a una creatura no, come oggi.

### 4.4 I tre status con modificatori diretti

Nei dati veri ci sono 14 righe di modificatore: 13 su tre status, 1 sulla passiva «Re dei Giochi» (già a posto). Il codice di partenza (`modificatori.assicura_seed`, `titoli.SEED`) scrive gli stessi tre status.

| Status | Che cosa porta oggi | Abilità passiva proposta | Come la concede |
|---|---|---|---|
| Debolezza post-mortem | −10% a ognuna delle 11 statistiche, per ogni stack | «Corpo provato dalla morte» | vincolata; le 11 righe passano all'abilità con il loro valore |
| Slancio di rinascita | +50 al Bonus EXP | «Esperienza della rinascita» | vincolata; 1 riga |
| All In (status) | il Bonus Fortuna si calcola come Fortuna / 1 | «Tutto sul piatto» | vincolata; 1 riga |

La revisione 0033, per ogni status che ha righe proprie:
1. crea l'abilità passiva con il nome proposto e una descrizione;
2. sposta le righe dallo status all'abilità (le righe restano le stesse, con il loro id);
3. crea la concessione vincolata status → abilità;
4. scrive tutto nel registro della revisione.

Per uno status non previsto (creato a mano in un altro database) il nome è «Effetto di ‹nome dello status›». Poi, per i comportamenti, crea le passive della tabella di §4.2 (una per comportamento, non una per status), sposta il flag sull'abilità e crea le concessioni. È idempotente: rieseguita non crea doppioni.

Il seed dell'app (`status.SEED_STATUS`, `titoli.SEED`, `modificatori.assicura_seed`) scrive gli stessi valori. Un test prova che un database nato dalle revisioni e uno nato dal seed hanno lo stesso catalogo.

---

## 5. Specializzazioni

### 5.1 Com'è fatta dopo D112

- Una specializzazione è una riga di `particolarita` con: l'istanza di cui è la particolarità, il ciclo, chi l'ha concessa, la richiesta da cui nasce, e **l'abilità che concede**.
- Nascendo chiude il ciclo, come oggi. In più dà al personaggio l'istanza dell'abilità concessa (`pg_abilita.particolarita_id`).
- Togliere la specializzazione toglie quell'istanza.
- L'abilità concessa è una passiva o un'attiva del catalogo (D112: «un'abilità passiva o attiva di riferimento»).
- La meccanica della specializzazione resta vuota; le **varianti** non cambiano (D112 non le nomina).

### 5.2 Le specializzazioni che esistono

Nei dati veri: **nessuna** (0 righe in `particolarita`, nessuna abilità con un genitore, 0 istanze). Non c'è nulla da proporre all'autore per nome.

La revisione 0034 converte comunque ciò che trova, per i database di sviluppo e di test. Per ogni specializzazione:
1. crea un'abilità passiva chiamata «‹Abilità›: maestria del ciclo ‹n›», con il nome del personaggio in coda se il nome c'è già;
2. le dà la meccanica e le righe di modificatore che la specializzazione aveva;
3. le mette la condizione «usando ‹l'abilità del nodo› o un suo discendente», così si comporta come prima;
4. la collega alla specializzazione e dà l'istanza al personaggio;
5. la scrive nel registro, segnando quelle che portano bonus a statistiche, massimi o difese: con la condizione d'uso quei bonus non agiscono, e l'autore può togliere la condizione.

### 5.3 Fusione dei nodi ed eredità dagli antenati

- **D100, nodo fuso.** Un nodo fuso ha più percorsi; ogni percorso ha la sua specializzazione; ogni specializzazione concede la sua abilità. Il personaggio le possiede tutte. Non serve altro.
- **D84, eredità.** «Usando un nodo valgono le passive degli antenati» è la condizione stessa: «usando Spada **o un suo discendente**» è vera anche usando Iaido. Non è vera usando Scherma se la condizione dice Iaido.
- **D99, sintesi.** Una sintesi discende da due genitori: soddisfa le condizioni di entrambi i rami. La funzione che risale gli antenati è quella di oggi.
- **D106.** Non c'è più una regola a parte. Una passiva con condizione d'uso vale solo durante quell'uso; una senza vale sempre.

---

## 6. La condizione di un'abilità

### 6.1 Che cos'è

Un'abilità passiva agisce secondo due cose, che insieme sono la sua condizione:
1. **gli inneschi dei suoi effetti**, che esistono già: sempre, al lancio, a inizio turno, quando vieni colpito, quando colpisci, quando uccidi, sotto una soglia di vita, dopo un'abilità;
2. **la condizione d'uso**, nuova: «usando l'abilità X o un suo discendente». È un campo dell'abilità (`vale_usando_id`), per id.

La condizione d'uso vale per **tutta** l'abilità: per ogni suo effetto e per ogni sua riga di modificatore. Un'abilità ne ha al massimo una.

### 6.2 Quando è vera

È vera mentre chi possiede l'abilità sta compiendo un'azione e X è fra le abilità **in uso**. In uso sono: l'abilità usata, i nodi scelti nel paradigma, e tutti i loro antenati (ciò che `uso.paradigma` chiama già `attivi`).

- Attacco base: nessuna abilità in uso. Valgono solo le passive senza condizione d'uso.
- Fuori dalle proprie azioni (colpito da un altro, inizio turno): la condizione d'uso è falsa.
- L'azione comprende ciò che crea: un effetto mantenuto, una canalizzazione, una bomba, una trappola riaprono la stessa azione (come oggi, scelta 2123).

### 6.3 Come si combina

| L'abilità ha | Condizione d'uso | Risultato |
|---|---|---|
| un modificatore | nessuna | vale sempre, sulla scheda e in azione |
| un modificatore | «usando X» | vale solo nei valori calcolati per un'azione con X; sulla scheda tace, con il motivo |
| un effetto «al lancio» | «usando X» | si aggiunge all'azione compiuta con X, sugli stessi bersagli |
| un effetto «quando colpisci» | nessuna | scatta con ogni azione |
| un effetto «quando colpisci» | «usando X» | scatta solo colpendo con X o un suo discendente |
| un effetto «quando vieni colpito» | nessuna | scatta sempre: è il contrattacco |
| un effetto «quando vieni colpito» | «usando X» | scatta solo se si viene colpiti durante una propria azione con X. L'editor avvisa che è raro. |
| un modificatore sul `costo` | «usando X» | l'azione con X costa meno |
| un modificatore `usi_ricarica` dell'abilità Y | qualsiasi | si legge usando Y: vale se la condizione è vera in quell'azione |

Gli esempi di D112: «+5 danni da fuoco al bersaglio colpito da Dardo Arcano» = effetto «quando colpisci» + «usando Dardo Arcano». «+5 danni da fuoco quando colpisci con qualunque azione» = lo stesso effetto, senza condizione d'uso.

Un modificatore con condizione d'uso su un valore che nessuna azione legge (PF massimi, iniziativa, Bonus Fortuna) non avrebbe mai effetto. Non è vietato: l'editor avvisa. L'elenco dei valori letti in azione lo dà il server.

### 6.4 Nel programma

- Ogni riga di modificatore che viaggia verso il calcolo porta `condizione` (`{abilita_id, nome}` oppure nulla). Sostituisce `nodo`.
- Un solo punto decide se vale: `calcolo.nel_contesto(mods, in_uso)`, come oggi.
- Nel motore ogni abilità del combattente porta `vale_usando`. L'azione porta `attivi` (le definizioni in uso) al posto di `esclusi`. Una sola funzione, `engine.vale(ctx, chi, abilita)`, sostituisce `tace`, `ascolta`, `portata`, `specializzazioni_attive`.

---

## 7. Editor

- **Abilità passiva (Mondo → Abilità).** Campo nuovo «Vale usando»: un'abilità scelta dall'elenco, oppure vuoto («sempre»). Sotto, una riga che spiega: «e ogni suo discendente».
- **Chiusura di un ciclo.** Due vie: scegliere un'abilità del catalogo, oppure crearne una nuova lì (nome, tipo passiva o attiva, effetti, modificatori). Creandola lì, «Vale usando» è **già impostato** sull'abilità del ciclo che si chiude. Si può cambiare e si può togliere. È un aiuto dell'interfaccia: il server accetta qualsiasi valore, anche vuoto.
- **Editor dei modificatori.** Un solo comportamento per tutti. Spariscono il filtro e i messaggi per le specializzazioni. Compaiono i bersagli «Costo dell'azione» e «Intensità di uno status applicato».
- **Status.** Al posto dei riquadri «comportamenti» e «modificatori» c'è l'elenco «Abilità concesse». Due gesti rapidi, come per i titoli (D82): «aggiungi un bonus» (crea la passiva e la concessione) e «aggiungi un comportamento» (concede la passiva di quel comportamento). Restano i flag «quando finisce e altre regole».
- **Richieste.** La richiesta di specializzazione mostra l'abilità proposta, con il suo testo.
- **Parole.** Ovunque solo «abilità passiva», «abilità attiva», «specializzazione». Vale per etichette, suggerimenti, messaggi d'errore e documenti.

---

## 8. Che cosa si toglie dal codice

| Si toglie | Dove | Che cosa lo sostituisce |
|---|---|---|
| Le specializzazioni come finte abilità (`spec:<id>`, `PREFISSO_SPEC`, `come_passiva`) | `uso.per_motore`, `pg_abilita` | L'abilità concessa è un'abilità vera, con la sua istanza: arriva al motore come ogni altra. |
| `engine.tace`, `ascolta`, `portata`, `specializzazioni_attive`, `_vale_con`; `esclusi` nell'azione | `engine.py`, `uso._esclusi`, `pg_abilita.nodi_con_passive` | `engine.vale` e `attivi` (§6.4). |
| `status.specializzazioni` nello stato; `specializzazioni_di`, `_lega_specializzazioni`, `_specializzazioni_vere` | `engine.add_status`, `status_istanze.py` | Nulla: l'effetto è scritto nello status quando nasce (§4.2). |
| Tabella `status_istanza_specializzazione` e il suo modello | `models.py`, revisione 0034 | Nulla. |
| I rifiuti di D105: `ammesso_su_specializzazione`, `legato_al_nodo`, `DERIVATE_DI_AZIONE` come regola, `MOTIVO_NON_AMMESSO`, `MOTIVO_FUORI_DAL_NODO`, `non_ammesso`, `_rifiuto_d105`, `_rifiuto_usi`, `fuori_dal_nodo`, `PASSIVA_GENERALE`, `TETTO_SPECIALIZZAZIONE` | `calcolo.py`, `modificatori.py` | Nessun rifiuto. L'elenco dei valori letti in azione resta solo come informazione per l'avviso dell'editor. |
| `imposta_di_particolarita`, `valide_per_istanza`, `di_particolarita`, `_da_specializzazioni` | `modificatori.py` | Le righe stanno sull'abilità concessa: le raccoglie `_da_abilita`. |
| Il rifiuto dell'effetto «Sempre» su una specializzazione; `effetti_sempre`, `fuori_dalle_azioni`; la meccanica nella specializzazione | `pg_abilita.aggiunta_valida`, `specializza`, `modifica_particolarita` | `specializza(istanza, abilita_id)`. `aggiunta_valida` resta per le varianti. |
| `modificatori` e `mech` nella richiesta di specializzazione | `richieste_abilita.py` | `abilita_id`, oppure i dati dell'abilità nuova. |
| Il blocco `specializzazione` di `GET /api/catalogo/modificatori`; `sotto_il_nodo` | `modificatori.per_editor`, frontend | Nulla. |
| Lo script `scripts/d105_d106.py` e i suoi test | `backend/scripts` | Il registro della revisione 0034 (§5.2). |
| I modificatori diretti degli status: `FONTE_PER_TIPO["status"]`, `CON_VALORE_ISTANZA`, `per_status` sulle righe dello status | `modificatori.py`, `status.py` | Le righe delle passive che lo status concede. Lo status entra in `SENZA_MODIFICATORI`. |
| I flag di comportamento sugli status (`status.MODIFICATORI` come flag dello status) | `status.py`, `catalogo.py` | Flag delle abilità passive; la tabella degli status per il motore li ricompone da ciò che lo status concede. |

Scelte tecniche che diventano superate: 1119, 1503, 1510, 1716–1724, 1957, e tutto il blocco 2100–2133. In DECISIONI si segnano «superata da D112», senza cancellarle. I test di `test_d105_d106.py` e la parte D100 di `test_d99_d100.py` sulle passive sotto il nodo si riscrivono in termini di D112 (§9).

Documenti da aggiornare: SCHEMA §3.6, §3.7b, §3.8, §4.4, §4.6, §4.6a (si toglie), §4.7b; `D105_D106.md` e `D99_D100.md` con una riga in testa che rimanda a D112.

---

## 9. Il lavoro di stanotte

### 9.1 Ordine

1. **A** parte da solo. Finisce con i test verdi e viene unito.
2. **B**, **C** e **D** partono dal commit di A, in parallelo.
3. Alla fine un passaggio di **unione**: catena delle revisioni, test completi, scelte tecniche in DECISIONI.

Ogni pacchetto scrive le sue scelte tecniche in un file suo (`docs/migrazione/D112_A.md`, `_B`, `_C`, `_D`) con i numeri assegnati qui sotto. Nessuno tocca `DECISIONI.md` e `SCHEMA.md` prima dell'unione: così non ci sono conflitti.

### 9.2 I pacchetti

**Pacchetto A — Fondamenta: schema e condizione dell'abilità.** Stima 3 ore. Scelte 2300–2319.

- File suoi: `backend/app/models.py`, `backend/migrations/versions/0032_*.py`, `backend/app/abilita.py`, `backend/app/routers/abilita.py`, `backend/app/calcolo.py`.
- In `backend/app/modificatori.py` tocca solo: `_riga` (i due bersagli nuovi), `_da_abilita` (la riga porta `condizione`), `vocabolario`, `testo`.
- Fa: le colonne di §2.1 (solo aggiunte); `vale_usando_id` in lettura e scrittura dell'abilità, con i controlli (solo passiva, non sé stessa, l'abilità esiste); `calcolo.nel_contesto` che legge `condizione` e continua a leggere `nodo` finché B non lo toglie; i selettori `calcolo.per_costo` e `calcolo.per_intensita_status`.
- **Non toglie nulla**: i test di oggi restano verdi.
- Contratto per gli altri: `Abilita.vale_usando_id`; nelle risposte dell'abilità `vale_usando_id` e `vale_usando: {id, nome}`; ogni riga per il calcolo con `condizione: {abilita_id, nome} | null`.
- Test nuovi (`tests/test_d112_a.py`):
  - la 0032 va avanti e indietro; un database nato dalle revisioni ha lo stesso schema di uno nato dai modelli;
  - «Vale usando» su un'attiva o verso sé stessa → 422;
  - passiva «+5% critico» con «usando Spada»: sulla scheda il critico è quello di base e la spiegazione dice il motivo; con Iaido in uso vale; con Scherma (ramo fratello) in uso tace;
  - passiva «+5% blocco» senza condizione: vale sulla scheda;
  - una riga `costo` e una `intensita_status` si salvano e si rileggono con i nomi.

**Pacchetto B — La specializzazione come fonte, e il motore.** Stima 7 ore. Scelte 2320–2359. Revisione **0034**.

- File suoi: `backend/app/pg_abilita.py`, `uso.py`, `engine.py`, `richieste_abilita.py`, `routers/pg_abilita.py`, `routers/richieste_abilita.py`, `routers/combat.py` e `scontri.py` se serve, `backend/scripts/d105_d106.py` (si toglie), `migrations/versions/0034_*.py`.
- In `modificatori.py` tocca solo le funzioni delle specializzazioni elencate in §8, e `per_editor`. In `calcolo.py` toglie solo le costanti di D105 e il ramo `nodo`. In `status_istanze.py` tocca solo le funzioni delle specializzazioni. In `concessioni.py` solo `provenienza` (la fonte «specializzazione»). In `models.py` solo ciò che la 0034 toglie.
- Fa:
  - `specializza(istanza, abilita_id)`: controlla passiva o attiva, chiude il ciclo, dà l'istanza con `particolarita_id`. Se il personaggio possiede già quell'abilità passiva: 422 con il motivo (vedi domanda 3);
  - la via «crea e concedi» in un gesto: crea l'abilità nel catalogo e poi la concede, in una sola richiesta;
  - `per_motore`: niente più voci `spec:`; ogni abilità porta `vale_usando`; ogni passiva porta le sue righe `costo` e `intensita_status`;
  - `paradigma` e `per_azione`: `attivi` al posto di `esclusi`;
  - motore: `engine.vale`; gli effetti «al lancio» di una passiva con condizione vera si aggiungono all'azione; `costo_di` usato in `can_use` e `pay`; `intensita_status` letta in `add_status`; gli scontri salvati con `esclusi`, `spec:` o `status.specializzazioni` si caricano senza errori e quei dati si ignorano;
  - la 0034: conversione di §5.2, poi vincoli e rimozioni.
- Test nuovi (`tests/test_d112_b.py`; riscrive `test_d105_d106.py` e la parte passive di `test_d99_d100.py`):
  - chiudendo un ciclo di Dardo Arcano con la passiva «Dardo Arcano costa 10 MP in meno» (condizione: usando Dardo Arcano): il lancio costa 10 in meno; un altro incantesimo costa il suo; un costo di 5 non scende sotto 0;
  - «Dardo Velenoso»: passiva con `intensita_status` Veleno +20%, condizione «usando Dardo Velenoso». Su un **nemico** il veleno fa il 20% in più a ogni turno, anche nei turni altrui; lo stesso veleno applicato da un'altra abilità no;
  - «Scudo riflettente»: passiva con effetto «al lancio: applica Spine 10%» e condizione «usando Scudo». Lanciato su un **alleato**: l'alleato colpito riflette il 10%;
  - contrattacco: passiva senza condizione d'uso con «quando vieni colpito» concessa da una specializzazione di Scherma. Il personaggio viene colpito senza aver agito → scatta. (Con D111 non scattava.);
  - la stessa passiva con «usando Scherma»: colpito nel turno altrui → non scatta;
  - una specializzazione che concede «+20 PF massimi» è accettata e i PF massimi salgono sulla scheda;
  - una specializzazione che concede un'attiva: l'attiva si usa, con la sua ricarica;
  - attacco base: valgono solo le passive senza condizione d'uso;
  - D100: Spada X (passiva A, ramo Iaido) e Spada X (passiva B, ramo Scherma), A e B con «usando Spada» → un nodo Spada XX; usando Iaido valgono A e B; se A dice «usando Iaido», usando Scherma A tace;
  - D84: «Vis» a X con una passiva «usando Vis», «Vis: Fisica quantica» al grado II → lanciando con il ramo la passiva vale e il grado usato è II;
  - D98: due istanze di Dardo Arcano a X senza modificatori → 1 uso; una specializzazione che concede «usi per ricarica di Dardo Arcano = 2» → 2 usi;
  - togliere la specializzazione toglie l'istanza dell'abilità concessa;
  - la 0034 converte una specializzazione di prima e il comportamento in scontro è lo stesso.

**Pacchetto C — Lo status come fonte.** Stima 6 ore. Scelte 2360–2389. Revisione **0033**.

- File suoi: `backend/app/status.py`, `catalogo.py`, `routers/status.py`, `titoli.py` (solo `SEED` e il seed), `seed.py`, `migrations/versions/0033_*.py`.
- In `modificatori.py` tocca solo: `_da_status`, `per_status`, `assicura_seed`, `imposta_di_voce`, e in `_da_abilita` la sola riga che salta le istanze avute da uno status (le conta `_da_status`, con intensità e stack). In `concessioni.py` tocca: `_parametri` (chiave `valore` per un'abilità), `aggiungi_bonus` per gli status, `status_vincolati`. In `status_istanze.py` nulla che riguardi le specializzazioni.
- **Non tocca `engine.py`.** Il motore continua a ricevere la tabella degli status con `flags` e `modificatori`: `status.definizioni` li ricompone dalle passive che lo status concede in modo vincolato, proprie ed ereditate.
- Fa: la 0033 (§4.4); il seed uguale; `imposta_di_voce` rifiuta le righe su uno status con il messaggio di D82; i comportamenti come flag delle passive (`catalogo.FLAG_PER_TIPO["abilita"]`); l'editor dello status riceve `concessioni`, e in sola lettura `comportamenti` e `modificatori` ricomposti; i due gesti rapidi; un'abilità avuta per uno status conta come effetto attivo.
- Test nuovi (`tests/test_d112_c.py`; aggiorna `test_status.py`, `test_passo8.py`, `test_passo9.py` dove leggono righe sullo status):
  - i sette casi di D17 su «Re dei Giochi» e «All In» danno gli stessi numeri (15, 30, 1500, 30, 45, 2250, 150);
  - due «Debolezza post-mortem» → −20% a ogni statistica; la spiegazione nomina «Corpo provato dalla morte» e lo status;
  - «Slancio di rinascita» → +50 Bonus EXP;
  - nessuna riga di `modificatore` appartiene più a uno status; nessun flag di comportamento sta più su uno status;
  - Stordito in scontro fa ancora saltare il turno; Veleno fa ancora danno a ogni turno; Spine riflette ancora; Marchio al 30% vale ancora 30%;
  - un Veleno su una creatura (che non ha abilità del catalogo) agisce;
  - uno status derivato eredita ciò che il genitore concede;
  - `POST` di uno status con `modificatori` non vuoti → 422 con la spiegazione; il gesto «aggiungi un bonus» crea passiva e concessione;
  - una passiva con riga senza valore concessa da un titolo con `parametri.valore = 20` vale 20; senza `valore` non dà nulla e la spiegazione lo dice;
  - database dalle revisioni e database dal seed: stesso catalogo;
  - uno status nascosto (D53) non mostra al giocatore né il suo nome né quello dell'abilità che concede.

**Pacchetto D — Interfaccia e parole.** Stima 5 ore. Scelte 2390–2399.

- File suoi: tutto `frontend/`. In particolare `components/ModificatoriEditor.tsx`, `AbilitaPersonaggio.tsx`, `DecisioneBox.tsx`, `ConcessioniEditor.tsx`, `StatRow.tsx`, `DerivedRow.tsx`, `combat/ParadigmPicker.tsx`, `pages/Abilita.tsx`, `pages/catalogo/StatusCatalogo.tsx`, `lib/modificatori.ts`, `lib/pgAbilita.ts`, `lib/richiesteAbilita.ts`, `api/*.ts`, `frontend/tests/`.
- Lavora sui contratti scritti in questo piano (§6.4, §7 e i contratti di A, B, C). Dove un campo del server non c'è ancora, lo tratta come facoltativo.
- Fa: §7 per intero; toglie ogni «passiva generale», «passiva di nodo», «passiva di fine ciclo»; la scheda mostra l'abilità concessa da una specializzazione con la sua provenienza.
- Controllo dei tipi con `npx tsc -b` (non `tsc --noEmit`).
- Test nuovi (`frontend/tests/d112.test.ts`):
  - creando un'abilità dalla chiusura del ciclo di «Dardo Arcano», la bozza ha «Vale usando = Dardo Arcano»; si può cambiare; si può togliere e la bozza salvata lo manda vuoto;
  - creando un'abilità da Mondo → Abilità, «Vale usando» parte vuoto;
  - il testo di una riga `costo` e di una `intensita_status`;
  - l'avviso per un modificatore con condizione d'uso su un valore non letto in azione;
  - nessuna stringa dell'interfaccia contiene «passiva generale», «passiva di nodo», «passiva di fine ciclo» (un test cerca nei sorgenti).

**Unione.** Stima 2 ore. Chi unisce: ordina 0031 → 0032 → 0033 → 0034; esegue tutti i test del backend e del frontend; prova le revisioni su una **copia** del database vero (mai sull'originale); porta le scelte dei quattro file in DECISIONI («Scelte tecniche», blocco D112) e aggiorna SCHEMA; segna le scelte superate; aggiunge il test sulle parole vietate anche per il backend (`app/`, messaggi e documentazione nel codice).

### 9.3 Riepilogo

| Pacchetto | Quando | Revisione | Stima |
|---|---|---|---|
| A — Fondamenta | per primo, da solo | 0032 | 3 ore |
| B — Specializzazione e motore | dopo A, in parallelo | 0034 | 7 ore |
| C — Status | dopo A, in parallelo | 0033 | 6 ore |
| D — Interfaccia e parole | dopo A, in parallelo | — | 5 ore |
| Unione | alla fine | — | 2 ore |
| **Totale** | | | **23 ore di lavoro**, circa 12 di orologio |

File condivisi, con chi tocca che cosa: `modificatori.py` (A: righe e raccolta dalle abilità; B: funzioni delle specializzazioni; C: funzioni degli status), `calcolo.py` (A aggiunge, B toglie), `concessioni.py` (B: `provenienza`; C: parametri e bonus), `status_istanze.py` (solo B, e solo le specializzazioni), `models.py` (A aggiunge; B toglie con la 0034; C toglie `Status.mech`). Tutto il resto è di un pacchetto solo.

Regole per tutti: nessun push; il database vero non si tocca; ogni riferimento è per id; nessuna domanda all'autore su scelte di costruzione (si decidono e si scrivono nel file delle scelte).

---

## 10. Punti da decidere, non toccati da questo piano

- **Bonus Fortuna.** Oggi il motore di combattimento non lo legge: in scontro non entra in nessun tiro. Questo piano **non lo cambia**. Resta com'è sulla scheda, con «Re dei Giochi» e «All In». Un modificatore al Bonus Fortuna con una condizione d'uso non avrebbe quindi nessun effetto: l'editor avvisa. Da decidere: dove deve contare in scontro.
- ~~**Comportamenti concessi da una fonte che non è uno status** (§4.3 punto 8): il motore li leggerà in un secondo momento.~~ **Si fa stanotte** come pacchetto **E**, dopo B e C: sarebbe un'eccezione (D112). Il motore legge i comportamenti da ogni abilità passiva posseduta, qualunque sia la fonte.
- **Posture** («vale il nodo usato per ultimo»): non si fa e non si predispone, come già detto in D106.

---

## 11. Domande per l'autore

Finché non rispondi vale il comportamento indicato.

1. **Un'abilità concessa da uno status conta come effetto attivo o passivo (D17)?** Conta per sapere chi vince fra due «imposta». *Intanto:* attivo, attivato quando lo status è stato applicato. È ciò che tiene vero il test di D17 («All In» scarta «Re dei Giochi»).
2. **Uno status potenziato resta tale se chi l'ha lanciato perde l'abilità?** Esempio: Veleno +20% già addosso al nemico, poi il lanciatore perde la passiva. *Intanto:* resta +20%. Il numero si fissa quando lo status nasce.
3. ~~**Due specializzazioni possono concedere la stessa abilità passiva?**~~ **Tolta all'unione** (per D112 non è una domanda: una specializzazione è una fonte come le altre). Due specializzazioni che concedono la stessa abilità seguono la stessa regola di due fonti qualsiasi che concedono la stessa abilità; nessun rifiuto apposito.
4. **Le varianti restano come sono?** D112 parla di specializzazioni, non di varianti (ciò che un personaggio aggiunge alla sua versione di un incantesimo prima di chiudere il ciclo). *Intanto:* non cambiano.
5. **I nomi proposti** per le tre passive degli status (§4.4) e per le passive dei comportamenti (§4.2). *Intanto:* si usano quelli scritti qui; si cambiano dall'editor in qualsiasi momento.
