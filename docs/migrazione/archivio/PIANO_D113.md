# Piano di D113–D119 — lo status agisce in proprio, effetti in corso e permanenti, anatomia di una fonte, Re dei Giochi

## Com'è andata

Fatto, sul ramo `migrazione/entita`, con D120–D122 (decise a metà strada). Catena delle revisioni `0035 → 0036 → … → 0042`; il database vero è ancora alla `0035`: le sette revisioni non ci sono mai girate. Provate su copie in sola lettura (del database vero e della copia di prima della `0010`): avanti fino alla `0042`, `verifica` pulita, indietro a ogni revisione e di nuovo avanti.

| Pezzo | Commit | Revisione |
|---|---|---|
| Piano | `d81f93a` | |
| A — lo status agisce in proprio | `858253b`, unione `56cb95b` | `0036` |
| B — effetti in corso e permanenti, contributo, tetto | `a4a4088`, unione `7e5ce76` | `0037` |
| C — anatomia di una fonte | `afd67b4`, unione `4cf0193` | `0038` |
| D fase 1 — Fortuna nei tiri, ricariche delle passive | `1ee6dce`, unione `1910fc0`; correzioni fra i pacchetti `fcc2ff0`, `e942399` | |
| D fase 2 — Re dei Giochi, All In, Sfortuna, alla scadenza applica | `3f34184`, unione `5b21704` | `0039` |
| Decisioni D120–D122, conversione delle categorie | `832b625`, `4de902a` | |
| D120, D121, D122 | `b3a11db`, unione `e56d6da` | `0040`–`0042` |
| Correzione D119 («alla scadenza applica» può indicare lo status stesso) e documenti | ultimo commit dell'unione finale | `0039` corretta |

Diverso dal piano: §8.1 diceva che uno status può indicare sé stesso; la fase 2 lo aveva vietato, l'unione finale lo permette di nuovo (D119; scelta 2575 rivista). Le scelte sono in [DECISIONI.md](../DECISIONI.md), blocco «D113–D122 (2500–2649)»; le domande nuove in [DOMANDE_IN_SOSPESO.md](../DOMANDE_IN_SOSPESO.md), «Dopo D113–D122»; i punti da guardare in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), «D113–D122».

Piano di lavoro, non codice. Parte dal ramo `migrazione/entita` al commit `10d84cf`. Le decisioni sono in [DECISIONI.md](../DECISIONI.md), D113–D119: se questo piano e le decisioni dicono cose diverse, valgono le decisioni.

Dati letti per scriverlo: una copia di sola lettura del database vero, già alla revisione `0035` (il server l'ha portato lì il 26/11 mattina). Il database vero non si tocca. Le revisioni `0031`–`0035` sono già applicate al database vero: non si riscrivono. Tutto parte dalla **0036**.

---

## 1. In breve

- **Lo status torna ad agire in proprio.** La revisione `0036` rimette su ogni status i modificatori e i comportamenti che la `0033` aveva spostato su abilità passive, e toglie quelle passive e quelle concessioni. Uno status può ancora *anche* concedere abilità, con le regole di ogni concessione.
- **«Effetto in corso» ed «effetto permanente»** sostituiscono «attiva» e «passiva» come fonte di un modificatore. Lo decide ciò che porta la riga: uno status è in corso, un'abilità passiva è permanente. La colonna `modificatore.fonte` sparisce (`0037`).
- **Bersaglio nuovo: il contributo di una statistica** (`statistica_id`, parametri `fattore` e `divisore`). Vale in ogni formula che legge quella statistica, per ogni statistica e ogni valore derivato (`0037`).
- **Una fonte ha la sua lista di statistiche** (titolo, classe, razza, talento): tabella nuova `fonte_statistica`, più `dono_statistica` per i bonus non vincolati consegnati (`0038`).
- **Re dei Giochi, All In, Sfortuna** diventano come li descrive D113 §4, e nasce la proprietà «Alla scadenza applica» degli status (`0039`).
- **Il Bonus Fortuna entra nei tiri** per colpire e del critico di chi agisce, con il suo segno (D117).
- **Il tetto del 75%** non guarda più chi concede l'abilità (D116): l'editor avvisa, non blocca.
- **Scudo e salvavita di una passiva** si ricaricano come dice la meccanica dell'abilità, non «una volta per scontro» (D119, scelta 2411).
- Un pezzo nuovo è **proposto, da confermare**: l'effetto in più sull'istanza di uno status (§4.6). Finché non lo confermi, si fa come oggi con un secondo status.
- Quattro pacchetti (A, B, C, D), circa **35 ore di lavoro**, 12–14 di orologio.

---

## 2. Che cosa cambia nello schema

| Revisione | Pacchetto | Che cosa fa allo schema | Che cosa fa ai dati |
|---|---|---|---|
| `0036` | A | `voce` ricostruita con `AUTOINCREMENT` (gli id non si riusano, regola 2316) | righe e comportamenti tornano sugli status; via le passive e le concessioni create dalla `0033` |
| `0037` | B | `modificatore`: tolta la colonna `fonte` e il suo CHECK; bersaglio nuovo `contributo` nei due CHECK | nessuno |
| `0038` | C | tabelle nuove `fonte_statistica` e `dono_statistica` | le passive fatte solo di bonus fissi a statistiche diventano righe della fonte (sui dati veri: nessuna) |
| `0039` | D | `status`: colonne `alla_scadenza_status_id` (FK a `status`) e `alla_scadenza_secondi` | Re dei Giochi, All In, Sfortuna come in D113 §4 |
| `0040` | — | **riservata** all'effetto in più sull'istanza (§4.6), solo se lo confermi | — |

Nessuna colonna cambia nome. Nessuna revisione già applicata si riscrive.

---

## 3. Che cosa cambia al tavolo

**Cambia:**
- **Il Bonus Fortuna conta in scontro** (D117). Sul tiro per colpire e sul tiro del critico di chi agisce, con il segno. Sul critico resta il tetto del 75% come ultimo passo. Vedi §12 per i personaggi veri.
- **Re dei Giochi raddoppia il contributo della Fortuna ovunque**, non solo nel Bonus Fortuna: anche nell'Evasione. Chi ha il titolo e molta Fortuna diventa difficilissimo da colpire (§12).
- **Il titolo dà +10 Fortuna** (D113 §4).
- **Alla fine di «All In» arriva da sola la «Sfortuna»** per 24 ore. Il Master non riceve più l'avviso «decidi tu la conseguenza».
- **Il tetto di critico e blocco lo può cambiare un'abilità concessa da chiunque**, non solo da un talento (D116). L'editor avvisa.
- **Il bonus al critico scritto in un effetto** («+10% critico» di un'abilità) ora sta dentro il tetto del 75%. Prima si aggiungeva dopo il tetto e poteva superarlo: D69 dice che il tetto è l'ultimo passo, e D117 chiede che il critico con «All In» si fermi al 75%.
- **Scudo e salvavita dati da una passiva** non tornano più interi a ogni scontro: tornano quando finisce la ricarica scritta nella meccanica della passiva. Senza ricarica scritta, tornano interi subito dopo l'uso (§13.1).

**Non cambia:**
- Stordito, Veleno, Marchio, Scudo, Debolezza post-mortem e gli altri status fanno gli stessi numeri di oggi.
- Sulla scheda del giocatore non compaiono più abilità come «Turno saltato, da Stordito»: il comportamento è dello status.
- Le spiegazioni dei numeri dicono «un effetto in corso prevale su uno permanente» invece di «un effetto attivo prevale su uno passivo».
- I numeri dei personaggi senza Fortuna non cambiano in nulla.

---

## 4. D113 §1 — Lo status agisce in proprio

### 4.1 La revisione 0036

**Che cosa riconosce come «creato dalla 0033».** La `0033` ha fatto due cose, e la `0036` le riconosce dalla forma, mai dal solo nome.

*Passiva di un comportamento.* Un'abilità passiva P è «della 0033» se tutte queste cose sono vere:
- ha **un solo flag**, ed è un comportamento di `catalogo.COMPORTAMENTI`;
- il nome è quello che la `0033` dà a quel flag (`COMPORTAMENTI[flag][0]` della `0033`), anche con « (passiva)» o « (passiva N)» in coda;
- la descrizione è quella che la `0033` scrive: il testo del flag con il punto finale;
- nessuna riga di `modificatore`, `abilita.mech` vuota, `vale_usando_id` vuoto, nessun alias.

*Passiva dei modificatori.* P è «della 0033» se:
- il nome è «Corpo provato dalla morte», «Esperienza della rinascita», «Tutto sul piatto», oppure «Effetto di ‹nome dello status che la concede›» (con il suffisso eventuale);
- la descrizione è quella che la `0033` scrive per quel nome (`PASSIVE_PER_FLAG`, `PASSIVA_ALL_IN`, oppure «Ciò che «‹status›» fa ai numeri di chi lo porta.»);
- nessun flag, `abilita.mech` vuota, `vale_usando_id` vuoto, nessun alias.

*Concessione della 0033.* Una concessione K è «della 0033» se la fonte è uno status, l'oggetto è una P come sopra, `vincolata` = vero, `parametri`, `rarita` e `limite_consegne` vuoti.

**Come riconosce «modificata dopo».** La voce di P non è mai stata aggiornata: `voce.version = 1`, `updated_at = created_at`, `stato = 'definita'`. `Voce` ha il blocco ottimistico (`version_id_col`): ogni modifica dalle API (nome, descrizione, flag, archiviazione) alza `version`. Le righe di `modificatore` non toccano la voce: una riga *aggiunta* a una passiva di un comportamento la fa uscire dalla forma (vedi sopra); una riga *corretta* su una passiva dei modificatori torna sullo status così com'è, con la correzione.

**Che cosa fa, coppia per coppia** (status S, concessione K, passiva P):

| Caso | Che cosa fa |
|---|---|
| K e P della 0033, P non modificata | **comportamento**: il flag torna su S. **modificatori**: le righe di P tornano su S (stesso id, `voce_id = S`, `fonte = 'attiva'`), solo se K è l'unica concessione di P; altrimenti restano su P (registro). K si cancella. |
| P modificata dopo la 0033, oppure K non è della 0033 | non tocca nulla: S continua a concedere P. Registro: «‹S› continua a concedere ‹P›, modificata dopo la 0033: controlla». |

**Poi, passiva per passiva.** P si cancella (voce, abilità, flag) solo se:
- è della 0033 e non modificata;
- non ha più concessioni, da nessuna fonte;
- nessuna riga di nessuna tabella la indica. La revisione elenca le foreign key verso `voce.id` e `abilita.voce_id` con l'ispettore di SQLAlchemy e conta le righe (istanze `pg_abilita`, `particolarita.abilita_id`, `abilita.vale_usando_id`, `abilita.deriva_da_id`, `abilita_genitore`, `modificatore.abilita_id`, `ricarica`, `uso_abilita` tramite le istanze, `status_istanza.origine_voce_id`, `insight`, …), tranne le sue righe di `voce_flag`.

Se una passiva non si può cancellare resta nel catalogo, com'è, e il registro dice perché. **Nel dubbio si tiene.**

**Gli id.** `voce` non ha `AUTOINCREMENT`: cancellando le voci più alte, la prossima voce riprenderebbe il loro id. La `0036` ricostruisce `voce` con `sqlite_autoincrement=True` (lo stesso `_Ricostruita` della `0032`) e scrive in `sqlite_sequence` l'id più alto che c'era prima di cancellare. `Voce.__table_args__` in `models.py` prende `{"sqlite_autoincrement": True}`.

**Tornando indietro.** La discesa riesegue la trasformazione della `0033` (codice copiato nella revisione, D5: niente import dall'app né da altre revisioni). Le passive rinascono con id nuovi. `voce` resta con `AUTOINCREMENT`: non serve toglierlo.

**Idempotente.** Rieseguita non trova più nulla da fare.

### 4.2 Sulla copia dei dati veri

Nessuna passiva e nessuna concessione della `0033` è stata modificata: tutte hanno `version = 1` e `created_at = updated_at`. Nessuna è indicata da istanze, specializzazioni, condizioni d'uso o testi JSON (`voce:118`–`voce:147` non compare in nessuna colonna). Quindi la `0036`:

| | Prima (0035) | Dopo (0036) |
|---|---|---|
| Flag sugli status | 11, su 8 status | **44, su 36 status** (come prima della 0033) |
| Righe di `modificatore` sugli status | 0 | **13**: 11 su «Debolezza post-mortem» (−10% a ogni statistica), 1 su «Slancio di rinascita» (+50 Bonus EXP), 1 su «All In» (divisore del Bonus Fortuna = 1) |
| Righe su abilità passive | 14 | **1** («Re dei Giochi», divisore 50) |
| Concessioni | 39 | **3**: titolo Re dei Giochi → «Re dei Giochi» e «All In»; classe Mago → «Incantatore» |
| Abilità passive | 32 | **2** («Re dei Giochi», «Incantatore»), più l'attiva «All In» |
| Contatore di `voce` | — | 147: la prossima voce è la 148 |

**I 33 comportamenti che tornano sugli status:** Veleno, Bruciatura, Sanguinamento → `tick_danno`; Rigenerazione → `tick_cura`; Congelato, Stordito, Sonno → `salta_turno`; Immobilizzato → `immobilizzato`; Silenzio → `silenzio`; Disarmato → `disarmo`; Provocato → `provocazione`; Charme → `charme`; Confuso → `confuso`; Invisibile, Inafferrabile → `non_bersagliabile`; Rivelato → `rivelato`; Invulnerabile → `invulnerabile`; Neutrale → `non_ostile`; Marchio → `marchio`; Vulnerabile → `vulnerabilita`; Resistente → `resistenza`; Ferita grave → `anti_cura`; Potenziato, Indebolito → `danno_bonus`; Furto di vita → `furto_vita`; Spine → `riflesso`; Scudo → `scudo`; Salvavita → `salvavita`; Legame → `legame`; Azione extra → `azioni_extra`; Reazione extra → `reazioni_extra`; Lancio doppio → `lanci_doppi`; Modifica → `stat_mod`.

**Le 30 passive cancellate** (id 118–147): Corpo provato dalla morte, Esperienza della rinascita, Tutto sul piatto, Danno a ogni turno, Cura a ogni turno, Turno saltato, Movimento bloccato, Voce spezzata, Mani vuote, Bersaglio obbligato, Volontà piegata, Bersagli a caso, Non bersagliabile, Sempre visibile, Nessun danno, Non attacca per primo, Danni subiti aumentati, Debolezza a un tipo di danno, Resistenza a un tipo di danno, Cure ridotte, Danni inflitti modificati, Furto di vita (passiva), Danno riflesso, Assorbimento dei danni, Ultimo respiro, Danno condiviso, Azione principale in più, Reazione in più, Due incantesimi con un'azione, Statistica modificata. Con loro vanno 27 righe di `voce_flag` e le 36 concessioni 4–39.

**Restano come sono:** «Re dei Giochi» (99), «All In» (100), «Incantatore» (117). Nessuno status addosso a nessuno, nessuno scontro aperto.

### 4.3 Il codice: che cosa resta e che cosa si toglie

Criterio: resta ciò che vale per ogni abilità passiva, qualunque fonte la conceda; si toglie ciò che esisteva solo perché uno status era una fonte pura.

| Dove | Destino |
|---|---|
| `status.definizioni` | Non ricompone più nulla. `flags` = flag propri ed ereditati (tutti quelli di `FLAG_STATUS`); `modificatori` = righe proprie; `modificatori_ereditati` = righe degli antenati. Via `comportamenti` in lettura. |
| `status.FLAG_PROPRI`, `COMPORTAMENTO_IN_FLAG`, `SENZA_MODIFICATORI` | Tolti. L'editor dello status mette e toglie ogni flag di `FLAG_STATUS`. |
| `status.SEED_PASSIVE`, `passive_dei_comportamenti`, `passiva_del_comportamento`, `concedi_comportamenti`, `aggiungi_bonus`, `nome_passiva_libero` | Tolti. |
| `status.condizioni_di`, la forma a elenco di `mod_di` | Tolte: un comportamento proprio di uno status non ha una condizione d'uso. `mod_di` scrive solo `{flag: True}`. In `tabella` via `condizioni` e via `condizione` sulle righe. |
| `app/passive.py` | **Tolto.** L'unico che lo usava era `status.definizioni`. Ciò che una passiva dà lo leggono già, per ogni fonte, `modificatori._da_abilita` (scheda) e `uso.per_motore` (motore). |
| `catalogo.COMPORTAMENTI`, `FLAG_PER_TIPO["abilita"]` | **Restano.** Un'abilità passiva di qualunque fonte può portare comportamenti (D119: il sistema non limita i pezzi). |
| `engine.come_status`, `statuses`, `has`, `spendi` | **Restano**: leggono i comportamenti delle passive possedute, da ogni fonte. `porta` torna a leggere solo vero/falso (pacchetto D, dopo A). |
| `uso._per_uno_status` (2403) | Tolta. Una passiva concessa da uno status porta i suoi comportamenti come ogni altra: lo status non li porta più al posto suo. |
| `modificatori._da_abilita`: il salto delle istanze avute da uno status (2369) | Tolto, per la stessa ragione. |
| `modificatori._da_status` | Torna a valutare le righe proprie ed ereditate dello status con `calcolo.da_status` (intensità e stack dell'istanza). Via `_dalle_passive` e `_sotto_lo_status`. Lo status «Modifica» si riconosce dal flag `stat_mod` della definizione. |
| `modificatori.SENZA_MODIFICATORI` | Senza `"status"`: `imposta_di_voce` accetta le righe di uno status. |
| `modificatori.SEED_PASSIVE_MORTE`, `assicura_seed` | `assicura_seed` scrive le righe sui due status della morte, come prima della 0033. |
| `concessioni.BONUS_VINCOLATO` (2379) | Tolto: una concessione nasce non vincolata per ogni fonte (D82), anche da uno status. |
| `concessioni.intensita_di` | Resta, ed è generale: una riga senza valore vale `parametri.valore` della concessione; se la concessione non lo indica e la fonte detenuta ha un'intensità sua (un'istanza di status: `valore`), vale quella. |
| `pg_abilita.di`, scelta 2380 | Una regola per ogni tipo: un'abilità avuta da uno status nascosto si vede, passiva o attiva, senza il nome dello status (com'era prima di D112 per tutte). |
| `status.assicura_seed`, `titoli.SEED["status"]` | Il seed scrive comportamenti e righe sullo status, come la `0036`. Un test confronta i due cataloghi. |

### 4.4 Lo status che concede abilità

Resta valido tutto ciò che vale per ogni concessione:
- **vincolata**: l'abilità c'è finché lo status è addosso (D80, D81);
- **non vincolata**: consegnata a ogni applicazione, salvo il limite di consegne (D90), con il suo avviso nell'editor;
- **progresso maturato al grado a cui si agisce** (D89), insight (D88, D91).

Esempio di D113: «Campione degli Dei» concede l'attiva «Smite». La concessione si scrive nell'editor dello status, come oggi.

Un'abilità passiva concessa da uno status è un'abilità permanente del personaggio (§5): conta come permanente, non scala con gli stack. **Limite noto:** una creatura non ha abilità del catalogo (scelta 1319), quindi ciò che uno status le *concede* non agisce su di lei; ciò che lo status *fa da sé* sì.

### 4.5 API e editor degli status

- `POST`/`PATCH /api/status`: `flags` accetta ogni flag di `FLAG_STATUS`; `modificatori` scrive le righe dello status; `concessioni` come oggi.
- `comportamenti` e `bonus` in scrittura: **422 per tutti** (D118), con il messaggio «Lo status agisce in proprio (D113): scrivi il comportamento in `flags` e il numero in `modificatori`».
- In lettura spariscono `comportamenti` e `flags_propri`. `flags[].modificatore` in testa resta: vero = comportamento (serve all'editor per raggrupparli).
- `frontend/src/pages/catalogo/StatusCatalogo.tsx`: i comportamenti tornano caselle modificabili; le righe si scrivono con `ModificatoriEditor` (con quelle ereditate in sola lettura); l'editor delle concessioni resta, per ciò che lo status concede.
- `ConcessioniEditor.tsx`: via la proprietà `status`; il campo «intensità» c'è per ogni fonte. Aiuto: «vuota: una riga senza valore prende l'intensità della fonte, se ne ha una (l'istanza di uno status), altrimenti non dà nulla».

### 4.6 L'effetto in più sull'istanza di uno status — **proposta da confermare**

**Oggi.** Un'abilità che crea uno status ne cambia l'intensità sull'istanza (bersaglio `intensita_status`, D114). Un effetto in più («Scudo che riflette anche il danno») si fa applicando un secondo status: una passiva «usando Scudo» con l'effetto «al lancio: applica Spine 10%» (test del pacchetto B di D112).

**Che cosa manca (D119, tipo 2).** D113 dice che l'effetto in più sta *sull'istanza* dello status e vale per chi lo porta. Con due status separati le durate, la dissoluzione e i nomi sono due: dissolto lo Scudo, le Spine restano. Non c'è un pezzo per dire «questa istanza di Scudo porta anche ciò che fa Spine».

**Il pezzo proposto: «effetto aggiunto».**
- Sulla passiva di chi lancia, tabella `aggiunta_status`: `id`, `abilita_id` (FK a `abilita`, la passiva), `status_id` (FK a `status`: lo status a cui si aggiunge; vale anche per i suoi derivati), `aggiunge_status_id` (FK a `status`: lo status di cui si aggiunge ciò che fa da sé, cioè flag e righe), `valore` (facoltativo: l'intensità dell'aggiunta; vuoto = quella dell'istanza). CHECK: `status_id <> aggiunge_status_id`.
- Sull'istanza, tabella `status_istanza_aggiunta`: `status_istanza_id` (FK, CASCADE), `status_id` (FK a `status`), `valore`. Nello stato di uno scontro: `aggiunte: [{status_id, valore}]` sull'istanza.
- Quando un'azione applica lo status, le aggiunte delle passive di chi agisce che valgono in quell'azione (con la loro condizione d'uso, come `intensita_status`) si scrivono sull'istanza, **una volta, alla nascita** (come D114).
- `engine.porta` e `modificatori._da_status` leggono la definizione dell'istanza più le definizioni aggiunte. Finisce con l'istanza: scade, si dissolve, si toglie insieme.
- Editor della passiva: una sezione «Quando applica uno status, aggiunge» (status, status aggiunto, intensità).
- Revisione riservata: `0040`. Non entra nei pacchetti di questo piano finché non la confermi.

**Intanto:** come oggi. L'effetto in più è un secondo status applicato dalla passiva.

---

## 5. D113 §2 — Effetti in corso ed effetti permanenti (D17 riscritta)

### 5.1 Le parole e la regola

- **Effetto in corso**: una riga che viene da uno status (un'istanza addosso, uno status avuto come tratto, lo status «Modifica»).
- **Effetto permanente**: una riga che viene da un'abilità passiva (di qualunque fonte), dalla lista di statistiche di una fonte (§6), dagli oggetti.
- Fra due `imposta`: l'effetto in corso prevale sul permanente. Fra due dello stesso tipo vince l'ultimo attivato: per uno status quando è stato applicato, per una passiva quando il personaggio l'ha avuta (`acquisita_at`).
- Somme e percentuali come in D17, invariate.

### 5.2 I dati: la colonna `fonte` sparisce

**Scelta.** Il tipo di effetto è deciso interamente da ciò che porta la riga: uno status è in corso, un'abilità passiva è permanente. Tenerlo scritto in una colonna permette dati contraddittori (la scelta 2365 doveva già ignorarla). Quindi:

- **Revisione `0037`**: ricostruisce `modificatore` (`_Ricostruita`, con il suo contatore) senza `fonte` e senza `ck_modificatore_fonte`. Nello stesso passaggio aggiunge il bersaglio `contributo` (§7.1) ai due CHECK.
- **Tornando indietro**: `fonte` torna, calcolata da chi porta la riga (`status` → `attiva`, ogni altra voce → `passiva`); le righe `contributo` si perdono, e il registro dice quante.
- Sui dati veri: 14 righe, nessuna perdita. Le 13 sugli status diventano in corso, quella su «Re dei Giochi» permanente.

### 5.3 Il codice

| Dove | Che cosa cambia |
|---|---|
| `models.py`, `Modificatore` | via `fonte` e `_FONTI_MODIFICATORE`; `contributo` in `_BERSAGLI` e nel CHECK del bersaglio |
| `calcolo.py` | `FONTI` → `EFFETTI = ("permanente", "in_corso")`. Ogni modificatore raccolto porta `effetto` al posto di `fonte`. `calcola` sceglie l'`imposta` con `(effetto == "in_corso", ordine)`. `MOTIVO_ATTIVO` → `MOTIVO_IN_CORSO = "un effetto in corso prevale su uno permanente"`. `da_status`, `da_modifica` → `in_corso`; `implicito` → `permanente`. `spiega` restituisce `effetto`. |
| `modificatori.py` | `FONTE_PER_TIPO` tolto; `_riga`, `_COLONNE`, `_out`, `_riga_calcolo` senza `fonte`; `_da_abilita` scrive `effetto: "permanente"`; docstring del modulo con le parole nuove |
| `rules.py` | `stat_esito` e `implicito` con `effetto` |
| `engine.py` | nessuna logica: le righe vive vengono da `calcolo.da_status` |
| `frontend/src/api/modificatori.ts` | `fonte: "passiva" \| "attiva"` → `effetto: "permanente" \| "in_corso"` |
| `frontend/src/components/ModificatoriEditor.tsx` | aiuto di «imposta»: «Se più effetti impostano lo stesso valore, uno **in corso** (uno status) prevale su uno **permanente** (un'abilità passiva); fra pari vince l'ultimo attivato.» |
| `frontend/src/lib/modificatori.ts`, `DerivedRow.tsx`, `StatRow.tsx` | i motivi arrivano dal server; dove l'interfaccia scrive «attivo/passivo» per un modificatore, scrive «in corso/permanente» |

**Test sulle parole.** `tests/test_d112_parole.py` e `frontend/tests/d112.test.ts` cercano anche «effetto attivo», «effetto passivo», «fonte attiva», «fonte passiva» (singolare e plurale). Le abilità «attive» e «passive» restano parole valide.

### 5.4 I casi di D17, con le parole nuove

Fortuna 1500, Bonus Fortuna = Fortuna / divisore (parametro della formula, 100). Si provano con `calcolo.calcola` e, dal vivo, con un titolo che concede la passiva e uno status addosso.

| # | Situazione | Risultato |
|---|---|---|
| 1 | nessun modificatore | 15 |
| 2 | effetto permanente «imposta divisore 50» | 30 |
| 3 | il 2 più un effetto in corso «imposta divisore 1» | 1500; il permanente è scartato: «un effetto in corso prevale su uno permanente» |
| 4 | l'effetto in corso del 3 finisce | 30 |
| 5 | il 2 più due effetti in corso +20% e +30% | 45 |
| 6 | effetto in corso «imposta divisore 1» più +50% | 2250 |
| 7 | due effetti in corso, «imposta 1» e poi «imposta 10» | 150: vince l'ultimo attivato |
| 8 (nuovo) | due effetti permanenti, «imposta 50» avuto prima e «imposta 25» avuto dopo | 60: vince l'ultimo avuto |

---

## 6. D113 §3 — Anatomia di una fonte

### 6.1 La scelta: una tabella nuova

Le statistiche che una fonte dà stanno in una **tabella nuova**, non in righe di `modificatore` limitate a `statistica` e `somma`.

Perché:
- `modificatore` resta di ciò che **agisce** (abilità passive e status, D113 §1). Il divieto di modificatori diretti su una fonte (D82, `SENZA_MODIFICATORI`) resta un controllo semplice, senza eccezioni per bersaglio e tipo.
- La riga ha già la sua forma, senza colonne vuote: statistica, valore, vincolata. Un CHECK su `modificatore` non può dire «solo `somma` se la voce è un titolo» (dovrebbe leggere `voce.tipo`).
- La regola vincolata/non vincolata è della riga, come per le concessioni. In `modificatore` servirebbe una colonna che non vale per nessun'altra riga.

### 6.2 Le tabelle (revisione `0038`)

**`fonte_statistica`** — le statistiche che una fonte dà.

| Colonna | |
|---|---|
| `id` | chiave, `AUTOINCREMENT` |
| `fonte_id` | FK a `voce`: titolo, classe, razza o talento (lo controlla il servizio) |
| `statistica_id` | FK a `statistica` |
| `valore` | numero, CHECK `valore <> 0` |
| `vincolata` | vero/falso, predefinito falso (D82) |

Unicità `(fonte_id, statistica_id)`: una riga per statistica per fonte.

**`dono_statistica`** — un bonus non vincolato consegnato a un portatore: resta suo anche se perde la fonte.

| Colonna | |
|---|---|
| `id` | chiave, `AUTOINCREMENT` |
| `pg_id` / `npc_id` | esattamente uno (CHECK), CASCADE |
| `statistica_id` | FK a `statistica` |
| `valore` | numero |
| `fonte_statistica_id` | FK, `SET NULL`: la riga da cui viene |
| `fonte_id` | FK a `voce`: la fonte, per la spiegazione anche se la riga sparisce |
| `at` | quando |

**Come vale.**
- Riga vincolata: vale finché il portatore detiene la fonte (le stesse funzioni che decidono quali fonti detiene: `concessioni.detenute`).
- Riga non vincolata: quando il portatore acquisisce la fonte (`concessioni.acquisita`), nasce un `dono_statistica`. Aggiungere una riga non vincolata a una fonte già detenuta la consegna subito ai detentori, come `_propaga` per le concessioni. Riacquisire la fonte consegna di nuovo (come D90 senza limite).
- Nel calcolo sono modificatori `somma` sulla statistica, **effetti permanenti**, con `origine.fonte_id`, `fonte_nome`, `fonte_tipo`, `vincolata`: la spiegazione li mostra sotto la fonte, e la colonna «Titoli» della scheda (D21, `rules.titoli_di`) li conta senza modifiche.

Un solo modulo legge e scrive le due tabelle: `app/statistiche_fonte.py` (`righe_di`, `imposta`, `consegna`, `del_portatore`). `modificatori.del_portatore` aggiunge una riga: `*statistiche_fonte.del_portatore(db, p)`.

### 6.3 API ed editor

- `POST`/`PATCH` di `/api/titoli`, `/api/talenti`, `/api/classi`, `/api/razze`: campo nuovo `statistiche: [{statistica_id, valore, vincolata}]` (sostituisce l'elenco intero). 422 per una statistica che non c'è, un valore 0 o non finito, una statistica ripetuta.
- In lettura: `statistiche: [{id, statistica_id, nome, codice, valore, vincolata}]`.
- `bonus` resta: è il gesto che crea un'abilità passiva e la concede (D82), per tutto ciò che non è un bonus fisso a una statistica. Non si rifiuta nulla: una passiva con «+5 Forza» resta valida (D119).
- Editor (`pages/catalogo/Titoli.tsx`, `Talenti.tsx`, `Classi.tsx`, `Razze.tsx`), nell'ordine di D113 §3: nome e descrizione; **«Statistiche che dà»** (componente nuovo `components/StatisticheFonte.tsx`: statistica dal catalogo per id, valore, casella «vincolata»); **«Abilità passive concesse»**; **«Abilità attive concesse»**; poi «Altro che concede» (status, skill, incantesimi…). Le tre ultime sono `ConcessioniEditor` raggruppato per tipo. Accanto al gesto `bonus`, un aiuto: «Per un bonus fisso a una statistica usa "Statistiche che dà"».
- Forgia: `razze.da_forgia` (e le funzioni gemelle di titoli e classi, se scrivono bonus) mettono i `{codice: valore}` nella lista della fonte, vincolati come oggi, invece di creare una passiva.
- `concessioni.bonus_fissi` (la riga «bonus del titolo» della Forgia) legge anche la lista.

### 6.4 La conversione (scelta di costruzione)

La `0038` converte una passiva P in righe della lista delle fonti che la concedono se:
- ogni riga di P è `statistica` + `somma`, con un valore;
- P non ha flag, meccanica, condizione d'uso, alias;
- P è concessa solo da titoli, classi, razze o talenti (nessuno status, nessuna specializzazione), e ogni concessione ha `parametri` vuoti;
- nessuna istanza di P è stata consegnata in modo non vincolato (una consegna fatta non si può ricostruire come dono senza indovinare: nel dubbio P resta).

Per ogni concessione K di P: una riga in `fonte_statistica` per ogni riga di P, con `vincolata` = quella di K (righe della stessa statistica si sommano). Poi K si cancella e P si cancella (stesse verifiche della `0036`, §4.1) o, se qualcosa la indica, resta e il registro lo dice. Tutto il resto resta un'abilità.

**Sui dati veri:** nessuna conversione. Le passive concesse da una fonte sono «Re dei Giochi» (una riga sul Bonus Fortuna, non una statistica) e «Incantatore» (un flag). La `0038` crea solo le due tabelle, vuote. La riga +10 Fortuna del titolo la scrive la `0039` (§7.5).

---

## 7. D113 §4–§5 — Contributo di una statistica, Re dei Giochi, All In, Sfortuna

### 7.1 Il bersaglio «contributo»

Proposta chiesta dall'autore in D113, adottata.
- `bersaglio_tipo = 'contributo'`, con `statistica_id` (obbligatorio) e `parametro` ∈ {`fattore`, `divisore`}. Nessuna colonna nuova: le due ci sono già. CHECK nella `0037`.
- **Contributo = valore della statistica × moltiplicatore del termine × fattore / divisore.**
  - `fattore` parte da 1; le righe `fattore` lo cambiano con la funzione unica (D17 come in §5).
  - `divisore` parte dal divisore che la formula dà a quel termine; le righe `divisore` lo cambiano allo stesso modo. Un `imposta divisore 0` è rifiutato (422), come per il divisore di una derivata. Un divisore che arriva a 0 per somme o percentuali dà contributo 0, non un errore (`rules._div`).
- Nessun tetto e nessun minimo (D113 §5).
- Vale anche fuori dalle azioni. In `calcolo.BERSAGLI_LETTI_IN_AZIONE` entra `contributo`, e in `DERIVATE_DI_AZIONE` entra `bonusFortuna` (D117): l'avviso «non avrebbe mai effetto» non scatta più su queste righe con una condizione d'uso.
- Non è un modificatore «vivo»: come i parametri delle derivate, lo calcola la scheda, e il motore rilegge la scheda a ogni azione (`scontri._aggiorna_valori`). Uno status che cambia il contributo vale dall'azione dopo, come oggi ogni status sui parametri.

### 7.2 Come le formule mostrano i termini

Oggi le derivate di `rules.DERIVED` sono funzioni che leggono i totali (`t["DEX"] / 10`). Diventano funzioni che leggono **contributi**:

- In `rules.py` nasce `Contributi(c)`: un oggetto che si chiama come `k(rif, divisore=1, molt=1)`. `rif` è come oggi un codice di sistema («DEX») o un flag di statistica emergente («fortuna»); diventa l'id della statistica con la riga della scheda (`emergent`). `k` restituisce il contributo e **registra il termine**: `{statistica_id, codice, valore, molt, divisore_formula, fattore, divisore, contributo, esiti}` (esiti = applicati e scartati dei due parametri).
- Ogni `calc` riceve `k` al posto di `t`. Esempi: precisione `70 + k("DEX", 10)`; critico `5 + k("DEX", 40)`; carico `50 + k("STR", molt=2)`; difesa `k("VIT", 10) + equip × (1 + k("VIT", 100))`; Bonus Fortuna `k("fortuna", p["divisore"])`.
- `derivata_esito` restituisce anche `contributi` (l'elenco registrato). L'API della scheda li porta in ogni riga di `derived`, e `DerivedRow.tsx` li mostra al passaggio del mouse.
- Le formule-dato delle risorse (`formula_termine`: massimi e rigenerazioni) passano dallo stesso `k`, con `divisore` e `moltiplicatore` del termine: `rules.formula_value`. Così il contributo vale per qualunque statistica e qualunque formula, scritta in codice o come dato.
- I parametri delle derivate (`divisore` del Bonus Fortuna, `tetto`) restano bersagli validi: il divisore della formula è il punto di partenza del divisore del contributo.

### 7.3 L'Evasione con la Fortuna separata

`evasione`: `k("DEX", p["divisore"]) + k("fortuna", p["divisore"])`. Stesso numero di oggi: per Dante (DEX 139, Fortuna 1333) 6,95 + 66,65 = 73,6. Il termine della Fortuna si modifica da solo. Testo della formula: «DEX / 20 + LCK / 20 %»; senza Fortuna «DEX / 20 %».

### 7.4 Precedenza

Quella di §5: un `imposta` in corso («All In», «Sfortuna») prevale su uno permanente («Re dei Giochi»); fra due in corso vince l'ultimo applicato.

### 7.5 La revisione 0039 sui dati

**Come trova le voci.** Per struttura, mai per nome:
- la passiva R = l'abilità passiva con una riga `derivata bonusFortuna, parametro divisore, imposta 50`;
- lo status A = lo status con una riga `derivata bonusFortuna, parametro divisore, imposta 1` (c'è dopo la `0036`);
- il titolo T = la fonte che concede R in modo vincolato;
- l'attiva = l'attiva che T concede e la cui meccanica applica A.

Se un pezzo manca o ce n'è più d'uno, quel pezzo non si tocca e il registro lo dice. Righe `bonusFortuna/divisore` con altri valori non si toccano (registro).

**Che cosa fa** (sui dati veri: R = 99, A = 98, T = 101, attiva = 100):

| Voce | Cambio |
|---|---|
| titolo «Re dei Giochi» (101) | una riga in `fonte_statistica`: Fortuna +10, **vincolata** (come le sue concessioni). Descrizione invariata. |
| passiva «Re dei Giochi» (99) | la riga 14 diventa `contributo` Fortuna, `fattore`, `imposta 2` (stesso id). Descrizione: «Il contributo della Fortuna vale il doppio, in ogni formula che la legge.» |
| attiva «All In» (100) | meccanica invariata: ricarica 1 giorno (24 ore), applica «All In» per 10 turni (60 secondi). Descrizione: «Per 60 secondi il contributo della Fortuna è integrale: il valore pieno, senza divisore. Ricarica: 24 ore.» |
| status «All In» (98) | la riga 13 diventa `contributo` Fortuna, `divisore`, `imposta 1`; nasce la riga `fattore`, `imposta 1`. Via il flag `avvisa_scadenza`: la conseguenza ora è la Sfortuna. Alla scadenza applica «Sfortuna» per 86400 secondi. Descrizione: «Il contributo della Fortuna è integrale. Alla scadenza arriva la Sfortuna.» Durata suggerita 60 (c'è già). |
| status nuovo «Sfortuna» (148) | polarità cattivo, stack massimi 1, durata suggerita 86400, **non dissolvibile** (restituisce l'intero prestito: valore di partenza, si cambia dall'editor). Righe: `contributo` Fortuna `divisore imposta 1` e `fattore imposta −1`. Descrizione: «Il contributo della Fortuna è il valore pieno con il segno invertito: si restituisce il prestito di All In.» |

Le descrizioni si cambiano solo se sono ancora il testo del seed di prima; altrimenti restano e il registro lo dice. Nessuno ha il titolo: nessun personaggio cambia numeri per la `0039`.

Il seed (`titoli.SEED`, `assicura_seed`) scrive lo stesso catalogo. Un test confronta seed e revisioni.

### 7.6 I test di D113 §7, calcolati

Fortuna 1500 più 10 dal titolo = 1510. Bonus Fortuna: divisore 100. Termine della Fortuna nell'Evasione: divisore 20.

| Stato | Contributo nel Bonus Fortuna | Contributo nell'Evasione | Calcolo |
|---|---|---|---|
| Senza titolo (1500) | **15** | **75** | 1500 × 1 / 100; 1500 × 1 / 20 |
| Con il titolo | **30,2** | **151** | 1510 × 2 / 100; 1510 × 2 / 20 |
| «All In» attivo | **1510** | **1510** | fattore 1 (in corso, prevale su 2), divisore 1 |
| «Sfortuna» | **−1510** | **−1510** | fattore −1, divisore 1 |
| Dopo 24 ore | **30,2** | **151** | torna il fattore 2 permanente |

Più:
- alla scadenza di «All In» la «Sfortuna» arriva da sola (§8);
- «All In» usato di nuovo durante la «Sfortuna»: vince l'ultimo status attivato (1510), poi parte una nuova «Sfortuna» (§8.4).

---

## 8. D113 §6 — «Alla scadenza applica»

### 8.1 Lo schema

Proposta chiesta dall'autore, adottata. Revisione `0039`, tabella `status`:
- `alla_scadenza_status_id`: FK a `status.voce_id`;
- `alla_scadenza_secondi`: intero;
- CHECK: tutti e due vuoti, oppure tutti e due pieni con `alla_scadenza_secondi >= 1`.

Uno status può indicare sé stesso o formare una catena (A → B → A): è un contenuto, il sistema non lo vieta. Un derivato eredita la coppia se la lascia vuota, come gli altri campi propri (categoria, durata suggerita, soglia).

### 8.2 Quando scatta

Solo quando un'istanza **scade per durata**, cioè esce da `status.passa`. Mai quando si toglie a mano, si dissolve, si rompe (`si_rompe_*`), finisce con lo scontro (`termina_con_scontro`), si toglie col riposo o alla morte, si combina, diventa un altro alla soglia.

Lo stesso portatore riceve il nuovo status con quella durata, applicato come ogni status (stack massimi, durata più lunga fra due, regole di combinazione). Chi lo applica: nessun utente (`veicolo = 'sistema'`), origine = lo status scaduto.

**Il tempo che avanza oltre la scadenza.** `status.passa` restituisce per ogni istanza scaduta anche `oltre` = i secondi passati dopo la scadenza. Il nuovo status nasce e perde subito quei secondi, nello stesso giro: due giorni di tempo saltati con «All In» addosso danno All In → Sfortuna → fine della Sfortuna. Un tetto di 100 passaggi per chiamata evita un ciclo senza fine con durate minuscole; se si raggiunge, il registro lo dice.

### 8.3 Dove

| Contesto | Punto | Come |
|---|---|---|
| Fuori dagli scontri | `status_istanze.passa_tempo` e `Scorrere.salta` / `Scorrere.passa` (chiamati da `tempo.avanza_tempo`) | dopo `ST.passa`, per ogni scaduta con `alla_scadenza`: `applica` (o, in `Scorrere`, `engine.add_status` sullo stato di lavoro, poi `sincronizza`) |
| In scontro | `engine.scadenze` (in `REAZIONI_TURNO`, a fine turno) | `add_status(ctx, c, c, id, durata_s=…)` per ogni scaduta; la tabella del motore porta `alla_scadenza: {status_id, secondi}` in ogni definizione (`status.tabella`) |
| Un solo calcolo | `status.alla_scadenza(tab, scadute)` | restituisce `[(status_id, secondi da dare)]`: lo usano tutti e due |

Editor (`StatusCatalogo.tsx`): campo «Alla scadenza applica»: uno status del catalogo (per id) e una durata (secondi, con la stessa scelta di unità della durata suggerita). API: `alla_scadenza: {status_id, secondi} | null` in scrittura; `{status_id, nome, secondi}` in lettura.

### 8.4 Test

- «All In» sul personaggio, il tempo avanza di 60 secondi fuori dagli scontri: «All In» scade, c'è «Sfortuna» con 86400 secondi; Bonus Fortuna −1510.
- Lo stesso in scontro: dopo 10 fine turno di chi lo porta, «Sfortuna» è addosso.
- «All In» tolto a mano, o dissolto: nessuna «Sfortuna».
- Due giorni saltati in una volta: alla fine nessuno dei due è addosso, Bonus Fortuna 30,2.
- **«All In» usato di nuovo durante la «Sfortuna», caso naturale.** Uso a t = 0; «All In» scade a 60; «Sfortuna» fino a 86460; la ricarica finisce a 86400. A 86400 si usa «All In»: Bonus Fortuna 1510 (in corso, l'ultimo attivato). A 86460 scadono insieme la vecchia «Sfortuna» e «All In»: c'è una «Sfortuna» sola, con 86400 secondi; −1510. A 172860: 30,2.
- **Stesso caso con la ricarica tolta dal Master** a t = 3600: «All In» → 1510; a 3660 «All In» scade, la «Sfortuna» già addosso (82800 secondi rimasti) prende la durata più lunga, 86400; −1510 fino a 90060.

---

## 9. D114 — Uno status potenziato resta com'è nato

**Verifica nel codice.** È già così:
- `engine.add_status` calcola l'intensità con i modificatori `intensita_status` di chi agisce, una volta, e la scrive su `valore` dell'istanza;
- `status_istanze.carica_su` e `modificatori._da_status` leggono `valore` dall'istanza salvata, mai da chi l'ha lanciato;
- riapplicato, lo status prende il valore più alto fra i due (`max`), lo scudo li somma: regole di sempre.

**Solo test** (pacchetto D): chi lancia ha una passiva «Veleno +20%», applica il Veleno a un nemico (intensità 10 → 12), poi perde la passiva (togliendo il titolo che la concede). Sulla scheda del bersaglio, in scontro dopo `pull`, e a ogni scatto il Veleno resta 12. Riapplicato senza passiva (10): resta 12.

---

## 10. D115 — «Al lancio» su una passiva senza condizione

- **Avviso nuovo** (pacchetto D), in `lib/abilita.ts` (`avvisoAlLancio(mech, valeUsando)`) mostrato da `AvvisiCondizione` in `components/AbilitaPassiva.tsx`: se l'abilità è passiva, non ha «Vale usando» e la sua meccanica ha un effetto con `trigger.evento = "al_lancio"`, al salvataggio compare: **«questo effetto si aggiungerà a ogni azione del personaggio»**. Avviso, non blocco: si salva lo stesso.
- **Pre-selezione alla chiusura del ciclo: verificata, c'è già.** `lib/abilita.ts::moduloDaChiusura(abilitaDelCiclo)` mette «Vale usando» sull'abilità del ciclo; la usano `AbilitaPersonaggio.tsx` (chiusura di un ciclo dalla scheda) e `lib/richiesteAbilita.ts` (richiesta di specializzazione). Il test c'è (`frontend/tests/d112.test.ts`, «creando un'abilità dalla chiusura del ciclo…»).
- Test nuovo: l'avviso compare con un effetto «al lancio» e senza condizione; non compare con una condizione o senza effetti «al lancio».

---

## 11. D116 — Il tetto non guarda la fonte

**Si toglie ogni controllo sul tipo di fonte** (pacchetto B):

| Dove | Che cosa si toglie |
|---|---|
| `rules.FONTE_DEL_TETTO`, `MOTIVO_TETTO` | tolti |
| `rules.tetto_esito` | applica tutti i modificatori sul parametro `tetto`, da qualunque origine; `cambiato_da` elenca le passive (o gli status) che lo hanno cambiato, con la loro fonte |
| `modificatori._riga` (parametro `tetto`), `_tetto_di_voce`, `tocca_tetto` | via il rifiuto; resta solo «un tetto è un numero maggiore di 0» |
| `modificatori.imposta_di_voce`, `valide_per_nuova` | via `fonte_tetto` e il messaggio sulla specializzazione |
| `concessioni._tetto_ammesso`, `fonti_non_talento` | tolti |
| `pg_abilita.concedibile` | via il controllo sul tetto |
| frontend | nessun controllo da togliere: c'è solo il testo «lo cambia il talento ‹nome›» in `lib/modificatori.ts::rigaTetto`, che diventa «lo cambia ‹abilità› (da ‹fonte›)» |

**Avviso nuovo** in `lib/modificatori.ts::avvisiCondizione` (o una funzione sorella), mostrato da `ModificatoriEditor.tsx` dovunque si scrivano righe: se una riga è `derivata` `critico` o `blocco` con `parametro = tetto`, compare **«questa abilità supera un limite del gioco»** (su uno status: «questo status supera un limite del gioco»). Avviso, non blocco.

**Test che si tolgono o cambiano** (`tests/test_d80_d82.py`):
- `test_d69_crit_90_is_cut_to_75_and_a_talent_lifts_the_cap`: via la parte «uno status che prova a cambiare il tetto → rifiutato» e quella su titolo, classe, razza, specializzazione; via «una passiva che cambia il tetto non la concede nessun'altra fonte».
- `test_cap_modifiers_follow_d17_and_only_talents_count`: «una passiva con il tetto data a mano: ignorata» diventa «vale»; «talento non vincolato perso: il tetto torna 75» diventa «la passiva resta, il tetto resta».
- `test_one_module_writes_the_grants_and_no_source_carries_modifiers`: aggiornato per A (lo status porta righe) e C (la lista delle fonti).

**Test nuovi:** un titolo che concede «tetto del critico = 100» porta un critico grezzo di 90 a 90; lo stesso con uno status addosso; con una specializzazione. L'avviso nell'editor (test del frontend).

---

## 12. D117 — Il Bonus Fortuna entra nei tiri di chi agisce

### 12.1 Il motore (pacchetto D)

- `routers/scontri.STAT_SCONTRO` e `engine.DEFAULT_STATS` prendono `bonusFortuna` (0 per chi non ha la Fortuna: creature e PNG senza scheda). `valori_scheda` e `uso_azione` lo calcolano come gli altri valori: entra anche nei valori dell'azione.
- **Tiro per colpire** (`engine._run_effects`): soglia = `max(5, min(95, precisione − evasione))` **+ Bonus Fortuna** di chi agisce. Nessun tetto dopo la somma (D117). `Ctx.check` porta già la soglia fra 0 e 100: con +1510 colpisce sempre, con −1510 non colpisce mai. Il passo si legge nel registro («Bonus Fortuna +30,2»).
- **Tiro del critico** (`engine.deal`): `engine.stat` prende un argomento `in_piu` che si somma **prima** del tetto. Critico = `min(tetto, critico senza tetto + Bonus Fortuna + bonus al critico dell'effetto)`. Il bonus al critico dell'effetto entra anche lui sotto il tetto (§3).
- Con il segno: durante la «Sfortuna» il bonus è negativo.

### 12.2 Test

Fortuna 1510 con il titolo (Bonus Fortuna 30,2), tiri fissati con `tiri`:
- soglia di base 50: con 80 colpisce, con 81 manca (+30,2);
- con «All In»: colpisce con 100 (+1510);
- con «Sfortuna»: manca con 1 (−1510);
- critico di base 8,475 con «All In»: soglia del critico 75, non 1518,475;
- critico con un effetto «+10% critico» e senza Fortuna, critico di base 70: 75, non 80;
- una creatura: nessun cambiamento.

### 12.3 Cosa cambia al tavolo

Nei dati veri **solo Dante** ha la Fortuna: 1333 (5 iniziale + 1190 investiti + 113 level up + 25 «altro»). Nessuno ha il titolo «Re dei Giochi».

| Dante | Oggi | Dopo D113–D117, senza titolo | Con il titolo (se il Master glielo dà) |
|---|---|---|---|
| Fortuna | 1333 | 1333 | 1343 |
| Bonus Fortuna | 13,33 (solo sulla scheda) | 13,33, **anche nei tiri** | 26,86 |
| Tiro per colpire | precisione 83,9 − evasione del bersaglio | **+13,33 punti** | +26,86 |
| Critico | 8,475% | **21,805%** | 35,335% |
| Evasione | 73,6% | 73,6% (6,95 + 66,65) | **141,25%** (6,95 + 134,3): chi lo attacca colpisce al 5% |
| Con «All In» | — | — | Bonus Fortuna 1343: colpisce sempre, critico 75%; Evasione 1349,95 |
| Con «Sfortuna» | — | — | Bonus Fortuna −1343: non colpisce mai; Evasione −1336,05: chi lo attacca colpisce al 95% |

Esempio: contro una creatura di livello 100 (evasione 15) oggi Dante colpisce al 68,9%; dopo, all'82,23%.

**Da guardare (non è una domanda):** la nota sulla scheda di Dante dice che l'«altro» +25 viene «dal talento Re dei Giochi». Se il Master gli dà il titolo, il +10 del titolo si somma a quel +25. Toglierlo o no lo decide il Master sulla scheda.

---

## 13. D119 — Correzioni

### 13.1 La scelta 2411 (scudo e salvavita di una passiva)

**Prima:** lo scudo di una passiva assorbe fino alla sua intensità *in tutto lo scontro*, il salvavita salva *una volta per scontro*. È una regola imposta dal sistema.

**Dopo** (pacchetto D): consumare lo scudo o il salvavita di una passiva è **un uso di quella passiva**, e la fa ricaricare come dice la sua meccanica, con i pezzi che esistono già per ogni abilità:
- **usi per ricarica** (D86: 1, o quanti ne dice un modificatore `usi_ricarica`) e **ricarica** (`mech.cooldown`: in turni, o lunga in tempo di gioco, D73);
- lo scudo è «usato» quando è esaurito (ha assorbito tutta la sua intensità); il salvavita quando salva;
- in ricarica, con zero usi disponibili, `come_status` non dà quel comportamento;
- quando la ricarica finisce, lo scudo torna intero (`passive_spese` di quella passiva si azzera in `_ricarica_finita`);
- in codice: la parte di `pay` che conta l'uso e fa partire la ricarica diventa una funzione, `segna_uso(ctx, c, ab, m)`, che `spendi` chiama;
- tra uno scontro e l'altro valgono le regole di sempre: una ricarica in turni si svuota con «Nuovo scontro» (`ricariche.azzera_turni`), una lunga resta.

**Quando la meccanica non dice nulla** (nessuna ricarica): come un'abilità attiva senza ricarica, l'uso non fa partire nulla. Lo scudo torna intero subito dopo essersi esaurito (in pratica assorbe fino alla sua intensità a ogni colpo); il salvavita salva ogni volta. L'editor avvisa (frontend, pacchetto D): «senza una ricarica questo comportamento torna intero subito dopo ogni uso». Avviso, non blocco.

**Limite noto:** la parte assorbita di uno scudo non esaurito non esce dallo scontro.

Test: scudo 150 con ricarica 3 turni assorbe 100 e 50, poi niente per 3 turni, poi di nuovo 150; con ricarica di 1 giorno resta esaurito nello scontro dopo; senza ricarica è intero al colpo dopo; salvavita con 2 usi per ricarica salva due volte.

### 13.2 Le altre scelte dei pacchetti D112 che guardano nome, tipo o categoria

| Scelta | Che cosa guarda | Correzione | Pacchetto |
|---|---|---|---|
| 2321 (e D69) | il tipo della fonte: il tetto solo da un talento | tolto (D116, §11) | B |
| 2364 | il nome: la 0033 riconosce lo status «All In» dal nome | la 0036 annulla ciò che ha fatto; la 0039 riconosce per struttura (§7.5) | A, D |
| 2365, 2370 | il tipo della fonte: una riga conta come attiva se la passiva viene da uno status | lo decide ciò che porta la riga (§5) | B |
| 2369 | il tipo della fonte: `_da_abilita` salta le istanze avute da uno status | tolta (§4.3) | A |
| 2379 | il tipo della fonte: il bonus di uno status nasce vincolato | tolto il gesto sugli status; ogni concessione nasce non vincolata (D82) | A |
| 2380 | il tipo dell'abilità: da uno status nascosto la passiva non si vede, l'attiva sì | una regola per ogni tipo: si vede, senza il nome dello status | A |
| 2394 (`ConcessioniEditor`, proprietà `status`) | il tipo della fonte: il campo intensità manca per uno status | il campo c'è per ogni fonte (§4.5) | A |
| 2403 | il tipo della fonte: `uso._per_uno_status` | tolta (§4.3) | A |
| 2405, 2408, 2410 | condizioni d'uso dei comportamenti e delle righe di uno status | esistevano solo per lo status-fonte: tolte (status: A; motore: D) | A, D |
| 2411 | regola imposta: una volta per scontro | §13.1 | D |
| 2413 | non guarda il tipo: manca un dato (tipo di danno, bersaglio, statistica) | domanda 2 (§15) | — |

**Fuori dai pacchetti D112, segnalati** (non si correggono in questo piano):
- `engine` riconosce le trasformazioni dalla categoria `forma` (`status.CATEGORIA_FORMA`): un comportamento che dipende da una categoria. Domanda 3.
- 2412 (limite): un danno o una cura a turno di una passiva non scattano fuori dagli scontri, solo in scontro. Non guarda il tipo, è un limite del codice. Correzione proposta per dopo: `Scorrere` legge anche le passive possedute.

---

## 14. I pacchetti

### 14.1 Ordine

1. **A, B, C** partono insieme dal commit `10d84cf`. **D fase 1** parte insieme a loro.
2. Si uniscono nell'ordine **A, B, C**: le revisioni diventano `0036` (A) → `0037` (B) → `0038` (C). Ogni pacchetto scrive il suo numero e, mentre lavora da solo, `down_revision = '0035'` con il commento `# all'unione: '00xx'`; chi unisce ricuce la catena.
3. **D fase 2** parte dopo l'unione di A, B e C: la `0039` ha bisogno delle righe tornate sullo status (A), del bersaglio `contributo` (B) e di `fonte_statistica` (C).
4. Unione finale.

Ogni pacchetto scrive le sue scelte tecniche in un file suo (`docs/migrazione/archivio/D113_A.md` … `D113_D.md`) con i numeri qui sotto. Nessuno tocca `DECISIONI.md` e `SCHEMA.md` prima dell'unione.

Regole per tutti: nessun push; il database vero non si tocca (per vedere i dati: una copia con `sqlite3 … ?mode=ro` e `backup`); ogni riferimento è per id; nessuna domanda all'autore su scelte di costruzione; tipi del frontend con `npx tsc -b`.

### 14.2 Pacchetto A — Lo status agisce in proprio

Scelte **2500–2519**. Revisione **0036**. Stima **8 ore**.

- **File suoi:** `migrations/versions/0036_*.py`, `app/status.py`, `app/passive.py` (si toglie), `app/uso.py`, `app/catalogo.py` (commenti e `FLAG_PER_TIPO` se serve), `app/routers/status.py`, `app/seed.py`; frontend `pages/catalogo/StatusCatalogo.tsx`, `components/ConcessioniEditor.tsx`, `api/status.ts` (o dove stanno i tipi degli status).
- **File condivisi, solo queste parti:** `modificatori.py` (`_da_abilita` solo il salto 2369; `_da_status`, `_dalle_passive`, `_sotto_lo_status`, `per_status`, `assicura_seed`, `SEED_PASSIVE_MORTE`, `SENZA_MODIFICATORI`); `concessioni.py` (`BONUS_VINCOLATO`, `aggiungi_bonus`, `intensita_di`); `pg_abilita.py` (solo la scelta 2380); `models.py` (solo `Voce.__table_args__`); `titoli.py` (solo `SEED["status"]`).
- **Non tocca** `engine.py`: la tabella del motore resta con `flags` e `modificatori`; le liste in `mod` smettono di nascere da sole.
- **Fa:** §4 tutto.
- **Test** (`tests/test_d113_a.py`; riscrive `test_d112_c.py`; aggiorna `test_d112_e.py` nei tre test sugli status che concedono passive, `test_status.py`, `test_passo8.py`, `test_passo9.py`, `conftest.py::PASSIVE_D112`):
  - la 0036 su un database nato dalle revisioni fino alla 0035 con il seed: flag e righe sugli status, nessuna passiva e concessione della 0033, i conti di §4.2;
  - una passiva della 0033 rinominata resta, con la sua concessione; il registro lo dice;
  - una passiva di comportamento concessa anche da un titolo resta; lo status riprende il flag e perde la concessione;
  - una passiva indicata da una condizione d'uso di un'altra abilità resta;
  - avanti e indietro, idempotente; schema uguale fra revisioni e modelli; dopo la 0036 la prossima voce ha id 148 (non riusa);
  - Stordito salta il turno; Veleno fa danno a ogni turno, anche su una creatura; Marchio al 30% dà 130; due «Debolezza post-mortem» → −20% con la spiegazione che nomina lo status;
  - `POST /api/status` con `modificatori` → accettato; con `comportamenti` o `bonus` → 422 con il messaggio;
  - uno status che concede un'attiva e una passiva con un comportamento: il personaggio le ha finché lo status è addosso; il comportamento agisce in scontro; una riga senza valore prende l'intensità dell'istanza; non vincolata → consegnata a ogni applicazione, con limite → una volta;
  - uno status nascosto che concede una passiva e un'attiva: il giocatore le vede tutte e due, senza il nome dello status;
  - seed e revisioni danno lo stesso catalogo.

### 14.3 Pacchetto B — Effetti in corso e permanenti, contributo, tetto

Scelte **2520–2539**. Revisione **0037**. Stima **8 ore**.

- **File suoi:** `migrations/versions/0037_*.py`, `app/calcolo.py`, `app/rules.py`; frontend `components/ModificatoriEditor.tsx`, `lib/modificatori.ts`, `api/modificatori.ts`, `components/DerivedRow.tsx`, `components/StatRow.tsx`, `frontend/tests/modificatori.test.ts`, `frontend/tests/d112.test.ts` (parole e avviso del Bonus Fortuna).
- **File condivisi, solo queste parti:** `models.py` (solo `Modificatore`); `modificatori.py` (`RigaIn`, `vocabolario`, `per_editor`, `_riga`, `_COLONNE`, `_out`, `_riga_calcolo`, `testo`, `FONTE_PER_TIPO`, le funzioni del tetto, e in `_da_abilita` solo la chiave `effetto`); `concessioni.py` (solo `_tetto_ammesso` e `fonti_non_talento`); `pg_abilita.py` (solo il controllo del tetto in `concedibile`); `tests/test_d112_parole.py`.
- **Fa:** §5, §7.1–§7.4, §11.
- **Contratto per gli altri:** ogni modificatore raccolto porta `effetto` (`"permanente"` o `"in_corso"`); `rules.derivata_esito(...)["contributi"]`; `rules.Contributi`; il bersaglio `contributo` nel vocabolario dell'editor.
- **Test** (`tests/test_d113_b.py`; aggiorna `test_d80_d82.py` come in §11, `test_passo8.py` e `test_d84_d86.py` dove scrivono `fonte`):
  - gli otto casi di §5.4, con `calcolo.calcola` e dal vivo;
  - la spiegazione dice «un effetto in corso prevale su uno permanente»; nessuna parola vietata nei sorgenti;
  - la 0037 avanti e indietro; senza `fonte`; `contributo` accettato dal CHECK; schema uguale;
  - una passiva «fattore 2 sulla VIT» raddoppia il contributo della VIT nella difesa (tutti e due i termini), in un massimo di risorsa scritto come dato e nella resistenza ai veleni: qualunque statistica, qualunque formula;
  - Evasione: due termini; un contributo sulla Fortuna cambia solo il suo;
  - `imposta divisore 0` → 422; un divisore portato a 0 da una percentuale → contributo 0;
  - D116: tetto cambiato da un titolo, da uno status, da una specializzazione: vale; l'avviso nell'editor.

### 14.4 Pacchetto C — Anatomia di una fonte

Scelte **2540–2559**. Revisione **0038**. Stima **7 ore**.

- **File suoi:** `migrations/versions/0038_*.py`, `app/statistiche_fonte.py` (nuovo), `app/talenti.py`, `app/classi.py`, `app/razze.py`, i router di titoli, talenti, classi, razze; frontend `components/StatisticheFonte.tsx` (nuovo), `pages/catalogo/Titoli.tsx`, `Talenti.tsx`, `Classi.tsx`, `Razze.tsx`, `api/titoli.ts`, `api/talenti.ts` e i tipi di classi e razze, `frontend/tests/titoli.test.ts`, `talenti.test.ts`, `classi.test.ts`.
- **File condivisi, solo queste parti:** `models.py` (solo le due classi nuove); `titoli.py` (solo API e `da_forgia`, non `SEED`); `concessioni.py` (solo una chiamata in `acquisita` e in `_propaga`, e `bonus_fissi`); `modificatori.py` (solo una riga in `del_portatore`).
- **Fa:** §6.
- **Contratto con B:** le righe che produce portano `effetto: "permanente"`. Finché B non è unito il calcolo le tratta già come permanenti (non sono `"attiva"`).
- **Test** (`tests/test_d113_c.py`):
  - la 0038 su un database di prova: un titolo con una passiva «+5 STR» (somma, senza condizione) → una riga del titolo, passiva e concessione via; una passiva con una percentuale resta; una con una condizione d'uso resta; una concessa anche da uno status resta; una già consegnata non vincolata resta; avanti e indietro; schema uguale;
  - API delle quattro fonti: righe scritte e rilette; 422 per statistica che non c'è, valore 0, statistica ripetuta;
  - riga vincolata: +10 finché ha il titolo, 0 dopo; non vincolata: resta dopo averlo perso; riacquisito, +20;
  - la spiegazione: «Fortuna +10 (titolo Re dei Giochi)»; la colonna «Titoli» della scheda la conta;
  - una razza dalla Forgia con `{STR: 2}` → riga della razza, nessuna passiva;
  - un PNG con una razza che dà statistiche.

### 14.5 Pacchetto D — Re dei Giochi, alla scadenza, Fortuna nei tiri, ricariche delle passive

Scelte **2560–2579**. Revisione **0039**. Stima **9 ore** (6 nella fase 1, 3 nella fase 2).

- **Fase 1, in parallelo con A, B, C.** File suoi: `app/engine.py`, `app/routers/scontri.py`, `app/ricariche.py` (solo se serve a `segna_uso`), `app/status_istanze.py` (scadenze e `Scorrere`), `app/tempo.py`; frontend `components/AbilitaPassiva.tsx`, `lib/abilita.ts`, `frontend/tests/abilita.test.ts`.
  - Fa: D117 (§12); la correzione 2411 (§13.1); il motore di «alla scadenza» (§8.2, §8.3) e `status.alla_scadenza` scritti sul contratto `def["alla_scadenza"] = {status_id, secondi}`; `porta` senza la forma a elenco (dopo che A ha tolto chi la produceva); i test di D114 (§9); l'avviso di D115 (§10) e quello di §13.1.
- **Fase 2, dopo l'unione di A, B, C.** File condivisi: `models.py` (solo `Status`), `app/status.py` (`definizioni`, `tabella`, `crea`, `modifica`: la coppia «alla scadenza»), `routers/status.py`, `StatusCatalogo.tsx` (il campo), `titoli.py` (`SEED` e `assicura_seed`: Re dei Giochi, All In, Sfortuna), `migrations/versions/0039_*.py`.
  - Fa: le colonne e i dati di §7.5 e §8.1; il seed uguale; i test di §7.6 e §8.4.
- **Test** (`tests/test_d113_d.py`; aggiorna `test_d112_e.py::test_what_a_behaviour_consumes_does_not_come_back_at_every_reading`):
  - la tabella di §7.6, leggendo `contributi` del Bonus Fortuna e dell'Evasione;
  - §8.4 tutti; §12.2 tutti; §9; §13.1;
  - la 0039 su un database di prova e sulla forma dei dati veri: le cinque voci di §7.5; con un pezzo mancante non fa nulla e lo dice; avanti e indietro; schema uguale; seed e revisioni danno lo stesso catalogo.

### 14.6 Unione

Stima **3 ore**. Chi unisce: ricuce la catena `0035 → 0036 → 0037 → 0038 → 0039`; esegue tutti i test del backend e del frontend (`npx tsc -b`); prova le revisioni su una **copia** del database vero e confronta con §4.2, §5.2, §6.4, §7.5; porta le scelte dei quattro file in `DECISIONI.md` («Scelte tecniche», blocco D113, 2500–2599), segna superate le scelte 2361–2386 e 2400–2414 dove questo piano le cambia (§13.2), aggiorna `SCHEMA.md` (§3.6, §3.8, la tabella nuova) e `docs/API.md`.

### 14.7 Riepilogo

| Pacchetto | Quando | Revisione | Scelte | Stima |
|---|---|---|---|---|
| A — Lo status agisce in proprio | subito | 0036 | 2500–2519 | 8 ore |
| B — In corso e permanente, contributo, tetto | subito | 0037 | 2520–2539 | 8 ore |
| C — Anatomia di una fonte | subito | 0038 | 2540–2559 | 7 ore |
| D — Re dei Giochi, scadenza, Fortuna nei tiri | fase 1 subito, fase 2 dopo A+B+C | 0039 | 2560–2579 | 9 ore |
| Unione | alla fine | — | 2580–2599 | 3 ore |
| **Totale** | | | | **35 ore di lavoro**, circa 12–14 di orologio |

**File condivisi e chi tocca che cosa:**

| File | A | B | C | D |
|---|---|---|---|---|
| `models.py` | `Voce` (autoincrement) | `Modificatore` | due classi nuove | `Status` (fase 2) |
| `modificatori.py` | raccolta dagli status, salto 2369, seed | scrittura, vocabolario, testo, tetto, chiave `effetto` | una riga in `del_portatore` | — |
| `concessioni.py` | `BONUS_VINCOLATO`, `aggiungi_bonus`, `intensita_di` | `_tetto_ammesso`, `fonti_non_talento` | `acquisita`, `_propaga`, `bonus_fissi` | — |
| `pg_abilita.py` | scelta 2380 | controllo del tetto | — | — |
| `titoli.py` | `SEED["status"]` | — | API, `da_forgia` | `SEED`, seed (fase 2) |
| `status.py` | tutto | — | — | «alla scadenza» (fase 2) |
| `StatusCatalogo.tsx` | tutto | — | — | il campo (fase 2) |
| `engine.py`, `status_istanze.py` | — | — | — | tutto |

---

## 15. Domande per l'autore

Solo domande del tipo 2 di D119: manca un pezzo? Finché non rispondi vale l'«intanto».

1. **L'effetto in più sull'istanza di uno status.** Non si può dire «questa istanza di Scudo riflette anche il danno». *Proposta:* il pezzo «effetto aggiunto» di §4.6 (una passiva dice: quando applico lo status X, l'istanza porta anche ciò che fa lo status Y, con un'intensità). *Intanto:* un secondo status, applicato dalla passiva.
2. **Un comportamento che chiede un dato, dato da una passiva.** Una passiva da un titolo non può dire a quale tipo di danno vale «Resistenza» o «Vulnerabilità», né quale statistica cambia «Statistica modificata», né chi ha provocato o legato. *Proposta:* il dato sulla concessione, per id (`parametri.tipo_danno_id`, `parametri.statistica_id`). *Intanto:* resistenza e vulnerabilità valgono per ogni tipo; le altre tre non fanno nulla (scelta 2413).
3. **Status che si escludono fra loro.** Il motore toglie una trasformazione quando ne arriva un'altra perché la categoria si chiama «forma»: dipende dal nome di una categoria. *Proposta:* una proprietà dello status, «toglie gli altri della stessa categoria» (vero per «Forma» nei dati di partenza). *Intanto:* come oggi.
