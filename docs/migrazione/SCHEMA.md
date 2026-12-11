# Schema delle tabelle

**Stato: approvato dall'autore il 24/11/2026 e realizzato.** Lo schema in vigore è quello della revisione `0051` (D1–D181; degli oggetti i pacchetti A e B e le risposte D171–D180). Le decisioni sono in [DECISIONI.md](DECISIONI.md), le regole di oggi in `REGOLE/`. Questo documento descrive le tabelle e, al §12, che cosa è cambiato al tavolo rispetto a prima della migrazione.

Applica [DECISIONI.md](DECISIONI.md) D1–D132 e le sue "Scelte tecniche", e [INVENTARI.md](INVENTARI.md). I nomi delle tabelle nuove sono in italiano, come i campi già decisi (`grado_richiesto`). Le tabelle esistenti non si rinominano.

Convenzioni valide per tutte le tabelle:
- `id INTEGER PK`; ogni riferimento è una FK vera con `PRAGMA foreign_keys=ON`;
- vincoli con nomi secondo la convenzione della `MetaData` (D5);
- `created_at` e `updated_at` in testo ISO, come oggi;
- `version` per il blocco ottimistico sulle tabelle che si modificano dalle API, come oggi su `characters`.

---

## 1. Fatti verificati nel codice e nel DB

Sono i dati da cui parte la proposta. Il DB è quello reale del 24/11/2026.

| Fatto | Conseguenza |
|---|---|
| Nessuno scontro è aperto. | La condizione di D4 "scontri chiusi prima della migrazione" oggi è soddisfatta. |
| Nessun costo in FEDE esiste nei dati: 0 in `characters`, `forge_entries`, `npcs` e `scontri`. | Basta togliere FEDE dal modello dei miracoli (D16). |
| `active_skills` non ha meccanica salvata: le righe sono `{name, effect, lvl, pct, cost, cd}`. Una sola skill ha `costi`. | Quasi tutte le definizioni nascono con la meccanica vuota, cioè "non ancora definita" (D6). |
| I bonus dei titoli sono **copiati** nella colonna `titoli` di ogni statistica (`rules.assign_title`). La STR di Eric ha `titoli: 213`. | Contraddice D9, perché i bonus dei titoli sono tratti. Non si riconcilia: la verità sta nelle entità e il contributo dei titoli si calcola dai titoli posseduti (D21). |
| Statistiche presenti: le 4 di sistema su tutti; FIN e AUT su Kelvin; CHA su Eric, Corax e Connor; WIS su Eric; SHA e KI su Corax; LCK su Dante. | Sono le statistiche emergenti da creare nel catalogo. La Fede oggi non ce l'ha nessuno. |
| "Re dei Giochi" è un talento di Dante. | Si migra a titolo unico assegnato a Dante (D9). |
| Gelo ha `soglia: 3` e `diventa: "Congelato"`: al terzo stack Gelo sparisce e diventa Congelato per 1 turno (`engine.add_status`). Non esiste nessuna regola "Bagnato + Gelo". La combinazione fra due status oggi si fa solo con un'abilità che consuma uno status (`status_consuma`). "Bagnato" non è nel catalogo. | La soglia resta automatica; le combinazioni diventano regole di catalogo che generano una richiesta (D12, §3.6). |
| Le formule attuali dei massimi: HP `100 + VIT×15`, MP `50 + INT×10`, SP `50 + (STR+DEX)×5`, KI `100 + KI×8`. Rigenerazioni: HP `VIT / 10` al minuto (solo mostrata, nessun punto la applica); KI `VIT / 30` a turno, `VIT / 15` al minuto, `VIT / 5` al minuto in meditazione; **MP +15% e SP +25% del proprio massimo a fine turno**, solo per i PG (`rules.REGEN`, ripetuto a mano in `engine.py:1305-1309`). | Sono i valori di seed della §3.2 (INVENTARI §4, punto 4). |
| `moltMag` dipende da `magia.nucleo` e `magia.talenti`, due numeri liberi sulla scheda. | Restano come sono: non sono riferimenti a entità. **Superato da D398 (revisione `0098`)**: il nucleo magico è una skill del catalogo con il flag `nucleo_magico`; i due numeri diventano il suo grado e la colonna `characters.magia` si toglie. |

---

## 2. Infrastruttura comune del catalogo

Ogni contenuto del mondo (statistica, risorsa, sfera, abilità, status, classe, razza, titolo) è una **voce**. La tabella `voce` contiene ciò che hanno tutte; ogni tipo ha la sua tabella con chiave primaria uguale a `voce.id`. Così alias, flag, abbozzi, proposte e ricerca funzionano allo stesso modo per tutti, con FK vere.

### `voce`
| Colonna | Tipo | Note |
|---|---|---|
| id | INTEGER PK | |
| tipo | TEXT NOT NULL | `statistica`, `risorsa`, `contesto`, `sfera`, `dio`, `dominio` (D41), `abilita`, `categoria_skill` (D60), `status`, `talento`, `classe`, `razza`, `titolo`, `creatura`. È vocabolario del motore, chiuso. |
| nome | TEXT NOT NULL | Solo per mostrare. |
| sottotipo | TEXT NOT NULL DEFAULT '' | Per le abilità: `incantesimo`, `miracolo`, `skill`, `passiva`, `attiva` (è il vecchio `abilita.tipo`, spostato qui). Vuoto per gli altri tipi. |
| nome_norm | TEXT NOT NULL | Minuscolo, senza spazi in eccesso. `UNIQUE(tipo, sottotipo, nome_norm)`: un miracolo "Cura" e un incantesimo "Cura" coesistono; due incantesimi "Cura" no, e nemmeno due miracoli "Cura" di dei diversi (D34). |
| descrizione | TEXT NULL | NULL = non ancora definita. |
| stato | TEXT NOT NULL | `abbozzo`, `definita`, `archiviata`. |
| creata_da | INTEGER FK users NULL | |
| x_ciclo | INTEGER NULL | Grado X della voce (D8). NULL = 10, il valore predefinito (D11). Ha senso per le abilità. |

Dal passo 7a c'è anche `UNIQUE(id, sottotipo)`: serve solo alla foreign key di `abilita` (§3.4).

Dalla revisione `0036` (D113) `voce.id` è `AUTOINCREMENT`: l'id di una voce cancellata non viene mai dato a un'altra (regola 2316). Lo stesso vale per `modificatore` (ricostruita dalla `0037`) e per ogni tabella nuova con un `id` delle revisioni `0038`–`0042`.

**Le voci non si cancellano: si archiviano.** Gli id dentro le `Mech` (D4, "Transizione") non hanno una FK; l'archiviazione garantisce che non restino mai orfani. Una voce archiviata non si propone più nelle ricerche, ma chi la possiede la conserva.

### `voce_alias`
`(id, voce_id FK, testo, testo_norm)`, con `UNIQUE(testo_norm, voce_id)`. Serve solo alla ricerca (D6). Il seed contiene le varianti di razza del file di mappatura.

### `voce_flag`
`(voce_id FK, flag TEXT, valore JSON NULL)`, PK `(voce_id, flag)`.
- I nomi dei flag sono vocabolario chiuso del motore, validato in un solo punto: per esempio `fede`, `fortuna`, `si_rompe_colpito`, `non_bersagliabile`, `incantatore`.
- **Chi porta un flag** (D83): statistiche, contesti, risorse, sfere, status e abilità passive. **Classi, razze, titoli e talenti no**: non portano né flag né modificatori, concedono entità. Lo rifiuta il servizio dei flag.
- Il motore chiede "questa voce ha il flag X?" con una sola funzione, che per gli status risale anche il `parent_id` (D4).
- I modificatori di `status_catalog.MODIFIERS` diventano questi flag.
- **Il nucleo magico** (D398, revisione `0098`): il flag `nucleo_magico` sta su una skill (la sola eccezione alle passive: `abilita.FLAG_DI_TIPO`). Il grado dell'abilità del portatore con quel flag abbassa il divisore del moltiplicatore magico; i numeri del divisore sono le regole `magia_divisore_base`, `_passo`, `_minimo`.
- **Le fasce del backlash** (D395, revisione `0097`): il valore del flag `backlash_<fascia>` sullo status della fascia è `{lancio, danno, a_terra}`: il fattore degli effetti dell'incantesimo (1 va a segno, 0 fallisce, in mezzo ridotto), il moltiplicatore della gravità per il danno a chi lancia, se chi lancia va a terra. Lo cambia il Master come ogni dato.

### Richieste: la tabella `tickets` esistente, estesa (D13)
Niente tabella nuova per le proposte: il canale unico è `tickets`. Le richieste di oggi (proposte di funzione, domande sul regolamento, comunicazioni) restano come sono; le richieste **di decisione** usano le colonne nuove.

| Colonna nuova o modificata | Note |
|---|---|
| author_id, char_id, recipient_id | Diventano FK vere (users, characters). |
| decisione_tipo | TEXT NULL, elenco chiuso: `combinazione_status`, `evoluzione`, `variante`, `specializzazione`, `voce_catalogo`, `miracolo` (D16). Previsto nel contratto, non attivo: `class_up` (D18). NULL = richiesta di oggi, non di decisione. |
| autore_tipo | `giocatore`, `master`, `sistema`, più avanti `modello`. `sistema` è il motore che riconosce una combinazione di status. |
| contenuto | JSON validato con lo schema di `decisione_tipo`, ogni riferimento per id. Contiene tutto il contesto: chi, cosa, su quale portatore, quali alternative. |
| contenuto_versione | INTEGER |
| esito | JSON NULL: la decisione strutturata. Tre forme per ogni tipo: `accettata`, `rifiutata`, `accettata_modificata` con il contenuto finale (D16). |
| deciso_da | FK users NULL; `deciso_da_tipo`: oggi sempre `master` |
| deciso_at | |

- `meta` oggi contiene nomi (`meta.skill`): si migra a `contenuto` con gli id e poi si contrae.
- **Risolvere la richiesta è l'unica via per applicarne l'effetto.** Un solo servizio esegue l'esito per ogni `decisione_tipo` usando le operazioni di base (per gli status: rimuovi, applica).
- Una richiesta aperta non blocca mai il gioco.
- Nessuna rotta e nessuna autenticazione per un modello: il contratto è lo schema di `contenuto` ed `esito`.
- Gli stati: vedi §6, A14.

---

## 3. Tabelle del catalogo

### 3.1 `statistica`  (PK `voce_id`)
| Colonna | Note |
|---|---|
| codice | TEXT, `UNIQUE`. STR, DEX, VIT, INT, FIN, AUT… presi dai dati, senza rinominarli. |
| di_sistema | BOOL. Vero solo per le quattro chiuse: non si eliminano, il codice non si modifica. |

Fede e Fortuna si riconoscono dal flag `fede` / `fortuna` in `voce_flag`, mai dal codice.

### 3.2 `risorsa`, `formula`, `formula_termine`, `risorsa_rigenerazione`
**`risorsa`** (PK `voce_id`): `codice UNIQUE`, `di_sistema` (HP, MP, SP), `colore`, `formula_max_id FK formula`, `aspetto` (`barra` o `tacche`, CHECK; predefinito `barra`).
- `aspetto` è sola presentazione (D43): una risorsa che si accumula e si spende (una «carica») è una risorsa del catalogo con il suo nome, mostrata a tacche.
- Il massimo può essere un numero fisso: una formula con la sola `base`.

**`formula`**: `(id, base REAL)`.
**`formula_termine`**: `(id, formula_id FK, statistica_id FK statistica NULL, risorsa_max_id FK risorsa NULL, moltiplicatore REAL, divisore REAL DEFAULT 1)`, con un CHECK "esattamente uno fra `statistica_id` e `risorsa_max_id`" (D28).
- La formula del massimo di una risorsa non può riferirsi al proprio massimo né creare un ciclo fra risorse (MP che dipende da SP che dipende da MP). Il servizio che salva le formule lo controlla e rifiuta con un errore chiaro.
- Il valore è `base + Σ riferimento × moltiplicatore / divisore`. Il riferimento è una statistica oppure il massimo di una risorsa (D28). Una statistica o una risorsa assente vale zero.
- Il divisore separato evita frazioni inesatte come `1/30`.
- È un dato validato, mai una stringa da interpretare.

**`contesto`** (PK `voce_id`): nessuna colonna oltre a `voce`. È una voce aperta: il Master ne crea di nuove (D15, D26). Seed: `combattimento`, `fuori`, `meditazione` e, dal passo 6c-3, `riposo`.
- Il motore a fine turno passa il contesto che ha il flag `turno_scontro`. Lo cerca per flag, mai per nome, così il Master può rinominarlo.
- Il «Riposo del gruppo» fa passare il tempo nel contesto che ha il flag `riposo` (D56), cercato anche lui per flag. Il valore del flag è la durata proposta al Master, in secondi (seed: 28.800, cioè 8 ore).
- Nessun altro contesto ha un trattamento speciale.

**`risorsa_rigenerazione`**: `(id, risorsa_id FK, contesto_id FK contesto, formula_id FK, ogni_secondi INTEGER)`, `UNIQUE(risorsa_id, contesto_id)`. Senza una riga per il contesto in corso la risorsa non si rigenera; mai oltre il massimo.
- **La regola è un ritmo (D38)**: «formula ogni `ogni_secondi`» si applica al tempo trascorso, `formula × secondi / ogni_secondi`, con i decimali. Il risultato non dipende da come il tempo viene diviso.
- **Può essere negativa (D43)**: la risorsa si disperde. Non scende mai sotto zero.

Tutti i valori sono **seed provvisori** (D26): il Master li corregge dall'editor.

*Aggiunte fatte implementando il passo 4 (scelte tecniche 48 e 52, da rivedere in [DA_RIVEDERE_2026-12-11.md](archivio/DA_RIVEDERE_2026-12-11.md)): `formula.fonte` (da dove viene la regola, mostrato sulla scheda); `risorsa_rigenerazione.chiave`, `etichetta`, `unita` (come la regola compare fra i valori derivati della scheda; senza chiave non compare); `pg_risorsa.attuale` può essere vuoto, che significa «al massimo». Il flag `segue_statistica` (scelta tecnica 49) si aggiunge ai nomi dei flag della §11.*

| Risorsa | Massimo (seed) | Rigenerazione (seed) |
|---|---|---|
| HP (sistema) | 100 + VIT×15 | VIT / 10 ogni 60 s in `fuori` |
| MP (sistema) | 50 + INT×10 | 15% del massimo di MP ogni 6 s in `combattimento` |
| SP (sistema) | 50 + STR×5 + DEX×5 | 25% del massimo di SP ogni 6 s in `combattimento` |
| KI (catalogo) | 100 + KI×8 | VIT / 30 ogni 6 s in `combattimento`; VIT / 15 ogni 60 s in `fuori`; VIT / 5 ogni 60 s in `meditazione` |

Nel contesto `riposo` (D56, passo 6c-3) ogni risorsa che esiste ha la stessa regola di partenza: **un ottavo del proprio massimo ogni 3.600 s**. In 8 ore torna piena. Sono seed provvisori, senza `chiave`: non compaiono fra i valori derivati della scheda. Una risorsa creata dopo non ha una regola per il riposo finché il Master non gliela dà.

**Il tempo (D15).** Nessuna tabella: `avanza_tempo(personaggi, durata_secondi, contesto_id)` è l'unica operazione che fa passare il tempo. Ha un registro di reazioni; ora ne ha tre: rigenerazione, durata degli status e ricariche della plancia (D39). La durata del turno (6 s) è una costante in un solo punto.

Le derivate Python `hp`, `mp`, `sp`, `ki`, `kiCombat`, `kiFuori`, `kiMeditazione` e `regen` passano a questi dati. Le altre derivate (Evasione, Precisione, Carico…) restano funzioni Python (D6).

### 3.3 `sfera`, `dominio` e `dio`  (PK `voce_id`)
**`sfera`**: `note_gradi TEXT NULL`. È una fonte di tipi di danno ed etichette (D3, corretto da D41).
- **Tolte con la revisione 0010**: `analoga_id` e `opposta_id` (D40) e `tipo_danno` (D41: il tipo di danno di una sfera è la sfera stessa).

**`dominio`** (D41, D152): `genitore_id FK dominio NULL` (indice). È il dominio divino, il contraltare divino della sfera. **È un albero (D152)**: `genitore_id` è il dominio da cui deriva (vuoto = da nessuno), e il danno di un dominio derivato è anche danno del genitore (una resistenza alla Luce riduce il danno del Sole). Seed, uno per dio: Luce (Luxor) e Ombra (Umbranis); Sole, Natura, Forgia da Luce; Morte, Tempesta, Sussurro da Ombra. Un dominio nasce con il suo dio, oppure senza (**D340**, revisione `0073`: avere un dio è un pezzo che a un dominio può mancare; `dio.dominio_id` UNIQUE; NULL dalla revisione `0107`, D466, di nuovo NOT NULL dalla `0109`, D475). **D475**: un dominio figlio senza un dio suo risponde, per miracoli e devozione, al dio del dominio padre, risalendo l'albero (`dei.risponde_a`). Seed senza dio: **Maleficium**, radice, l'origine dei malefici e delle maledizioni; il Master ne crea altri dal catalogo (`POST /api/catalogo/domini`). Un dominio senza dio non è il dominio di partenza di un dio nuovo (D157).

**`dio`**: `dominio_id FK dominio NOT NULL UNIQUE` (D152: ogni dominio è di un dio solo; indice unico `ix_dio_dominio_id`; D466, revisione `0107`: era vuoto finché il Master non lo scriveva; D475, revisione `0109`: di nuovo obbligatorio, un dio rimasto senza ne riceve uno con il suo nome), `epiteto`, `tono`, `voti JSON` (testo). Seed: `app/seme/catalogo.json`. I miracoli e il favore puntano al dio per id (D16). **Nessun flag «originario» (D155, revisione 0048)**: è originario il dio il cui dominio non ha genitore, lo dice l'albero. Un dio nuovo deriva da «Luce» (il dominio di Luxor, per chiave) se c'è e non è archiviata, altrimenti dalla prima radice non archiviata (D157); il nome del suo dominio è obbligatorio (D158, tornata con D475 dopo D466). Dio e dominio si archiviano separati (D156). La vecchia colonna di testo `dominio` resta nel database com'era, non più letta, finché non confermi di toglierla.
**D137: il dio è una fonte, come una classe.** Ciò che dà sono righe di `fonte_statistica` (§3.7e) e di `concessione` (§3.7b) con `fonte_id` = il dio, senza colonne nuove; chi lo riceve è chi gli è devoto (`devozione`, §4.5c).

**Tipi di danno (D41).** Nessuna tabella: un tipo di danno è sempre un riferimento.
- È uno dei tre tipi di sistema (`fisico`, `magico`, `puro`: vocabolario chiuso) oppure l'id della voce da cui nasce: una sfera, un dominio divino, uno status.
- Dove si salva sono due colonne: il codice di sistema oppure una FK verso `voce` (§3.6 e §4.6). Nello stato di uno scontro è `fisico` oppure `voce:<id>`.
- L'elenco lo compone un solo punto del programma, dal catalogo. Le `Mech` delle abilità del catalogo indicano il tipo con il riferimento (passo 7a); quelle delle abilità scritte sulle schede lo indicano ancora con il nome, tradotto in un punto solo (D4, «Transizione»), e non si convertono (D59).
- Il tipo di danno di un miracolo deriva dal dominio del suo dio (passo 7d); il dominio porta con sé i suoi antenati (D152).

### 3.4 `abilita`  (PK `voce_id`): le definizioni di base
| Colonna | Note |
|---|---|
| sottotipo | Il tipo è `voce.sottotipo` (D34). Valori `incantesimo`, `miracolo`, `skill`, `passiva`, `attiva`; le ultime due sono le abilità concesse dai titoli (D9). Qui ne sta una copia che il database tiene uguale: FK `(voce_id, sottotipo)` → `voce(id, sottotipo)`. Serve ai CHECK di questa tabella (scelta tecnica 195). |
| dio_id | FK dio NULL. Obbligatorio per i miracoli, vietato per gli altri tipi (CHECK). |
| potenza_a, potenza_b | REAL NULL. Solo i miracoli: `a + b × Fede` (D16). Nessun valore predefinito; il Master li modifica dall'editor con effetto immediato. |
| potenza_c | REAL NULL, ≥ 0 (CHECK). Solo i miracoli (D67): potenza = `(1 + c × (grado − 1)) × (a + b × Fede)`. NULL vale 1, ciò che l'editor propone; 0 = il grado non conta. Revisione `0022`. |
| mech | JSON NULL, validato con `Mech`. NULL = meccanica non ancora definita. Al suo interno ogni entità è un riferimento (`fisico`, `voce:<id>`): tipi di danno, status e, dal passo 7c, la risorsa di un costo, le etichette che sono una sfera, le abilità citate (scelte tecniche 199, 239–241). Da D63 anche la sfera di cui una formula legge il grado (`formula.sfera`, `scaling[].sfera`: scelte 1122–1124). La ricarica (`cooldown`) ha un valore e un'unità: turni oppure tempo di gioco, fino agli anni (D73, scelta 1135). |
| livello_lancio | INTEGER NULL, da 1 in su (dalla revisione `0102`, D417: il tetto è la regola `magia_livello_massimo`, non lo schema). Solo gli incantesimi (CHECK). Serve all'overcast, calcolato al lancio. NULL = non stimato: nessun overcast (scelta tecnica 251). |
| costo_dalla_regola, ricarica_dalla_regola | BOOLEAN NOT NULL, default falso (revisione `0102`, D418). Vero = il costo in Mana al lancio (la ricarica in turni) della meccanica è quello delle regole della magia per il livello, e si ricalcola alla lettura; falso = è un valore del Master e resta suo. Si scrivono creando o cambiando la meccanica (scelte 5372–5373). |
| efficacia | INTEGER NULL, ≥ 1. Il moltiplicatore delle formule «× efficacia». NULL = vale il grado con cui l'abilità viene usata (scelta tecnica 250). |
| mech_versione | INTEGER |
| sfera_id | FK sfera NULL. Valorizzato solo sulla skill "conoscenza della sfera" (D3). `UNIQUE` quando non NULL: una sola per sfera. |
| deriva_da_id | FK abilita NULL. Solo per le skill nate come ramo: "Spada: Iaido" deriva da "Spada". Una sola definizione per ramo (D20). |
| categoria_id | FK categoria_skill NULL. Solo le skill (D60). |
| vale_usando_id | FK abilita NULL, con indice (D112, revisione `0032`). La **condizione d'uso** di un'abilità passiva: vale usando quell'abilità o un suo discendente. NULL = nessuna condizione d'uso: vale sempre. Nessun ON DELETE: un'abilità si archivia, non si cancella. |
| variante_di_id | FK abilita NULL, con indice (**D405**, revisione `0099`). Solo un incantesimo: l'incantesimo di cui è la **variante collegata**, nata da una proposta con lo stesso nome e sfere o meccanica diverse. L'originale non cambia. |

CHECK: `(sottotipo = 'miracolo') = (dio_id IS NOT NULL)`; potenza solo ai miracoli; `sfera_id`, `categoria_id` e `deriva_da_id` solo alle skill; `deriva_da_id <> voce_id`; `vale_usando`: `vale_usando_id` solo su una passiva e mai uguale a `voce_id` (D112); `variante_di`: `variante_di_id` solo su un incantesimo e mai uguale a `voce_id` (D405). Che la condizione non indichi un'altra passiva lo garantisce il servizio (scelta 2303).

### 3.4a `abilita_genitore` (D99)
`(abilita_id FK abilita, genitore_id FK abilita)`, PK su entrambi, ON DELETE CASCADE, CHECK `abilita_id <> genitore_id`. Revisione `0027`.
- Tiene i genitori **in più** di una definizione. `abilita.deriva_da_id` resta il primo: è quello sotto cui sta l'istanza nell'albero del personaggio.
- Una sintesi di due rami ha due genitori: vale dove è richiesto l'uno o l'altro (D64) ed eredita le passive di entrambe le linee (D84).
- Chi risale gli antenati usa `abilita.catena` (su `status.catena_di`): tutti i genitori, per livelli, l'antenato comune una volta sola.
- Il servizio verifica: solo skill, mai sé stessa, mai un ciclo, mai il primo genitore due volte. Solo `app/abilita.py`. Scelte 1725–1731.
- Oggi nasce vuota: D99 chiede solo lo schema.

### 3.4b `categoria_skill`  (PK `voce_id`, D60)
Nessuna colonna oltre a `voce`: nome, descrizione, alias. È un elenco curato dal Master, serve a raggruppare e a filtrare, non ha effetti sulle regole. Seed: dieci categorie (scelta tecnica 197).

### 3.4c `abilita_dato` (D121, revisione `0041`)
`(id, abilita_id FK abilita ON DELETE CASCADE, comportamento TEXT, ogni_tipo BOOL, tipo_danno_sistema TEXT NULL, tipo_danno_voce_id FK voce NULL, statistica_id FK statistica NULL, derivata TEXT NULL)`.
- **Il dato di un comportamento** di un'abilità passiva, per id: una riga per elemento della lista. «Resistenza» e «Vulnerabilità» a un tipo di danno (di sistema o una voce); la resistenza anche a **ogni tipo di danno** (`ogni_tipo`, scelto apposta); «Statistica modificata» su una statistica del catalogo o una derivata.
- CHECK: esattamente uno dei cinque (`un_dato`); `tipo_danno_sistema` nell'elenco chiuso; `ogni_tipo` solo per `resistenza`.
- D127, D128: anche «Danno a turno» e «Danno riflesso» chiedono il loro dato, il tipo del danno che infliggono, **una riga sola** (un danno ha sempre un tipo solo; «puro» si sceglie apposta). Nessuna colonna nuova. Dettagli in [D127_D130.md](archivio/D127_D130.md).
- Un comportamento che chiede un dato ne ha almeno una riga, altrimenti non si salva e, se scritto prima, non agisce. Solo `app/dati_comportamento.py`. Dettagli in [D120_D122.md](archivio/D120_D122.md).

### 3.5 `incantesimo_sfera`
`(abilita_id FK, sfera_id FK, grado_richiesto INTEGER NULL)`, PK `(abilita_id, sfera_id)`. Esattamente come D3: NULL significa "non stimato".
**Quante sfere si vuole** (2026-12-04, revisione `0096`): un incantesimo ha una o più sfere distinte, senza un numero massimo. Il limite di tre stava solo nel programma (la Forgia, la richiesta del giocatore), mai nel database: nessuna tabella cambia. Ogni lettura lavora su N sfere: tutte le coppie di compatibilità e la peggiore, lo scarto della sfera peggiore, la sfera pura, il costo e il tempo della combinazione (×1,5, dal flag `combo`), l'overcast per sfera.

### 3.6 `status`  (PK `voce_id`)
**Lo status abbozzo (D356, revisione `0077`)**: il Master lo crea anche dall'editor delle meccaniche, con nome e polarità; nasce con `voce.stato` = `abbozzo` (D6), come ogni voce nata al volo, e diventa `definita` alla prima modifica del Master. Nessuna colonna nuova. **Nelle meccaniche** (`abilita.mech`, `particolarita.mech`) uno status è sempre un riferimento: `voce:<id>` nei campi `status` e `consuma_status`, l'id nell'applicazione; anche l'editor lo sceglie per id, e la `0077` ha portato agli id i nomi rimasti (scelte 4650–4664).
**Le maledizioni (D341–D343, revisione `0073`)** sono status del ramo «Maledizione» (radice, polarità cattiva, tipo di danno Maleficium, nessuna durata suggerita), senza colonne nuove: lo dicono i flag della radice, ereditati da ogni derivato (`voce_flag`): `maledizione` (la tab Maledizioni della scheda), `persiste_alla_morte`, `non_dissolvibile` (D342: la definizione ha `dispellabile` falso anche se il derivato ha la colonna accesa: un «dissolvi» generico non la toglie). La toglie `status_rimuovi` del ramo, il Master, una missione (`missione_ricompensa.toglie`). Le liste `characters.curses` sono diventate status derivati e istanze addosso; la colonna è tolta.

| Colonna | Note |
|---|---|
| parent_id | FK status NULL: derivazione (D4). Da D122 è **il primo genitore**; gli altri stanno in `status_genitore` (§3.6a). |
| ~~categoria~~ | **Tolta dalla revisione `0042` (D122).** Ogni categoria è diventata uno status capostipite che dichiara `unibile` = no, con gli status della categoria come derivati. Sui dati veri c'era solo `forma`: è diventata l'albero dello status «Forma». La famiglia è l'albero di derivazione. |
| unibile | BOOL NULL (D122, `0042`): gli status che discendono da questo possono stare insieme sullo stesso portatore? NULL = non dichiarato: si eredita, e un capostipite che non dichiara vale «no». |
| priorita | INTEGER NULL (D122): chi resta quando due status del ramo non possono stare insieme; numero più basso, precedenza più alta. NULL = ereditata (1 alla radice). |
| eccezione_priorita | INTEGER NULL (D122): l'eccezione «si unisce comunque», con la sua priorità. NULL = nessuna eccezione. |
| ~~alla_scadenza_status_id, alla_scadenza_secondi~~ | **Tolte dalla revisione `0045` (D131).** Erano «alla scadenza applica» (D113 §6, revisione `0039`): uno status e i suoi secondi. Ora è un'applicazione di status completa nella tabella `status_alla_scadenza` (§3.6d). |
| polarita | `buono`, `cattivo` o `neutro` (D466, revisione `0107`: il predefinito senza polarità né genitore) |
| durata_suggerita_s | INTEGER NULL, in secondi (D15). NULL = perenne. Gli status di partenza ne hanno una (D47, valori provvisori). |
| durata_suggerita_origine | BOOL NULL (D124, revisione `0043`): chi applica lo status a mano si vede proporre «finché l'origine lo mantiene» (vale più di `durata_suggerita_s`). NULL = non dichiarato: si eredita. Solo un suggerimento: la meccanica di un'abilità lo dice da sé (`Azione.finche_origine`). |
| stack_max | INTEGER NULL |
| soglia | INTEGER NULL, con `diventa_id FK status NULL`: la trasformazione a soglia di oggi, che resta automatica (D12) |
| ~~mech~~ | **Tolta dalla revisione `0033` (D112).** Era prevista per gli effetti propri dello status; era vuota per tutti. Uno status non ha effetti suoi. |
| dispellabile | BOOL |
| tipo_danno_sistema | TEXT NULL, `fisico`, `magico` o `puro` (CHECK). Il tipo di danno del danno a turno, del danno riflesso o della resistenza (D41; era `tipo_danno`, testo, aggiunto al passo 6a). D127, D128: uno status che infligge danno (`tick_danno`, `riflesso`, propri o ereditati) lo dichiara, suo o ereditato, o non si salva. |
| tipo_danno_voce_id | FK voce NULL: lo stesso, quando il tipo nasce da una voce (sfera, dominio, status). Al massimo uno dei due (CHECK). Uno status che punta a se stesso è un tipo di danno: Veleno. |

I comportamenti (`salta_turno`, `rivelato`, `legame`…) sono flag in `voce_flag`. **D112 li aveva spostati su abilità passive; D113 (revisione `0036`) li riporta sullo status**: vedi «Com'è adesso (D113, D122)» in fondo a questa sezione. Il seed è `status_catalog.STATUS`, più «Bagnato» (D42) e i due status della morte (D50).

Flag aggiunti al passo 6c-2, ereditati dai derivati come tutti gli altri:
- `termina_con_scontro` (D51): lo status finisce quando lo scontro si chiude. Seed: Legame, Provocato.
- `persiste_alla_morte` (D50): lo status resta addosso quando il portatore muore. Seed: i due status della morte.
- `malus_morte`, `bonus_morte` (D50): lo status che la morte applica come penalità e come bonus. Il programma li trova da qui, non dal nome. Seed: «Debolezza post-mortem» e «Slancio di rinascita».

Passo 6c-3:
- flag `rimosso_dal_riposo` (D56): il riposo del gruppo toglie lo status, dopo aver fatto passare il tempo. Si eredita come gli altri. Nessuno status di partenza lo ha;
- «Debolezza post-mortem» non ha più `stack_max` (D57): una seconda morte la somma. «Slancio di rinascita» resta a 1.

**`status_combinazione`** (D12): `(id, status_a_id FK status, status_b_id FK status, risultato_id FK status, creata_da FK users)`. Dalla revisione `0042` (D122) `risultato_id` può essere vuoto: accettata la combinazione, i due status si tolgono e non nasce nulla (due regole uguali con il risultato vuoto le ferma il servizio).
- L'ordine non conta: si salva con `status_a_id < status_b_id` e `UNIQUE(status_a_id, status_b_id, risultato_id)`.
- Una regola vale anche per i derivati: la ricerca risale i `parent_id`.
- La tabella parte vuota. Quando `applica` trova una o più regole, lo status si applica comunque e si apre **una** richiesta `combinazione_status` con tutte le alternative; il Master ne sceglie al massimo una.

**Com'era con D112 (revisione `0033`), superato da D113 (revisione `0036`): vedi sotto.** Uno status non porta né comportamenti né modificatori propri.
- **Resta sullo status** ciò che lo descrive: nome, da chi deriva, forma, polarità, durata suggerita, stack, soglia, se si dissolve, tipo di danno, regole di combinazione. E dieci flag, quelli che dicono quando finisce e altre regole (`status.FLAG_PROPRI`): `si_rompe_colpito`, `si_rompe_agisce`, `invisibilita`, `valore_negativo`, `termina_con_scontro`, `persiste_alla_morte`, `malus_morte`, `bonus_morte`, `rimosso_dal_riposo`, `avvisa_scadenza`.
- **Passa a un'abilità passiva** ciò che cambia qualcosa per chi lo porta: i 27 comportamenti (`catalogo.COMPORTAMENTI`: `salta_turno`, `scudo`, `tick_danno`…) e ogni riga di `modificatore`. Il flag di un comportamento sta in `voce_flag` sulla **passiva**; lo status la concede in modo vincolato (§3.7b). C'è una passiva per comportamento, non una per status.
- **Nessuna riga di `modificatore` appartiene a uno status** (§3.8). Le tre che ne avevano concedono: «Corpo provato dalla morte» (Debolezza post-mortem), «Esperienza della rinascita» (Slancio di rinascita), «Tutto sul piatto» (All In).
- **Il motore riceve la tabella di sempre**: `status.definizioni` ricompone `flags` e `modificatori` di ogni status dalle passive che concede in modo vincolato, proprie ed ereditate dal genitore (`app/passive.py`).
- Intensità e stack restano sull'istanza (§4.6); la passiva concessa li legge da lì. Restano sull'istanza anche il bersaglio di «Modifica», il tipo di danno e il blocco di D89.
- Sulla copia dei dati veri: 13 righe di modificatore su 3 status → 0; flag sugli status da 44 a 11; 30 passive nuove; 36 concessioni vincolate da uno status.
- Scelte 2360–2386. Dettagli in [D112_C.md](archivio/D112_C.md).

**Com'è adesso (D113, D119, D122; revisioni `0036`, `0039`, `0042`).**
- **Lo status agisce in proprio** (D113, `0036`). I comportamenti sono flag dello status (`status.FLAG_STATUS`), i numeri sono righe di `modificatore` dello status (§3.8). Un derivato eredita gli uni e le altre. La `0036` ha riportato sugli status ciò che la `0033` aveva spostato, e ha cancellato le passive della `0033` rimaste senza uso (riconosciute dalla forma, mai dal solo nome; nel dubbio restano). `app/passive.py` non c'è più.
- **Uno status può anche concedere abilità**, con le regole di ogni concessione (§3.7b). Ciò che concede è del personaggio: una passiva concessa da uno status è un effetto permanente, non scala con gli stack.
- **Alla scadenza applica** (D113 §6, `0039`; D131, `0045`): un'applicazione di status completa, `status_alla_scadenza` (§3.6d). Sui dati la `0039` ha fatto di «All In» uno status che, alla scadenza, applica «Sfortuna» per 86400 secondi (status nuovo, negativo, non dissolvibile); la `0045` ne ha fatto una riga con i campi vuoti (uno stack, intensità 0, probabilità 100%): invariato. Dettagli in [D113_D.md](archivio/D113_D.md) e [D131_D132.md](archivio/D131_D132.md).
- **La regola di ramo** (D122, `0042`): `unibile`, `priorita`, `eccezione_priorita`, più genitori (§3.6a), l'eccezione data da una passiva (§3.6c). Chi resta: il derivato, poi la priorità più alta, poi il nuovo. Via la categoria; via l'operazione `trasforma` della `Mech`: una trasformazione è l'applicazione di uno status derivato da «Forma» (la `0042` elenca nel registro le meccaniche che la usano ancora; sui dati veri nessuna).
- Dettagli in [D113_A.md](archivio/D113_A.md) e [D120_D122.md](archivio/D120_D122.md).

### 3.6a `status_genitore` (D122, revisione `0042`)
`(status_id FK status, genitore_id FK status)`, PK su entrambi, ON DELETE CASCADE, CHECK `status_id <> genitore_id`. Come `abilita_genitore` (§3.4a): i genitori **in più** di uno status; `status.parent_id` resta il primo. Chi risale gli antenati (`status.catena_di`) li percorre tutti e conta una volta sola un antenato comune. Mai un ciclo, mai il primo genitore due volte: lo garantisce `app/status.py`, il solo modulo che la legge e la scrive. Nasce vuota.

### 3.6b `aggiunta_status` e `status_istanza_aggiunta` (D120, revisione `0040`)
- **`aggiunta_status`**: `(id, abilita_id FK abilita, status_id FK status, aggiunge_status_id FK status, valore REAL NULL)`, ON DELETE CASCADE da tutte e tre, CHECK `status_id <> aggiunge_status_id`, `UNIQUE(abilita_id, status_id, aggiunge_status_id)`. Su un'abilità passiva: «quando applico lo status X (o un suo derivato), l'istanza porta anche ciò che fa da sé lo status Y», con un'intensità (`valore` vuoto = quella dell'istanza). Vale con la condizione d'uso della passiva. Solo `app/passive_status.py`.
- **`status_istanza_aggiunta`**: `(id, status_istanza_id FK status_istanza ON DELETE CASCADE, status_id FK status, valore REAL)`. Ciò che un'istanza porta in più (flag, righe, danno e cura a turno dello status Y), scritto **una volta, alla nascita**, con l'intensità già decisa. Finisce con l'istanza. Solo `app/status_istanze.py`.

### 3.6c `eccezione_status` (D122, revisione `0042`)
`(id, abilita_id FK abilita, status_id FK status, priorita INTEGER NOT NULL)`, ON DELETE CASCADE, `UNIQUE(abilita_id, status_id)`. Su un'abilità passiva: «gli status X (e i loro derivati) che applico si uniscono comunque, con questa priorità» (numero più basso, precedenza più alta; la regola di ramo ha 1). Vale con la condizione d'uso della passiva; il numero si scrive sull'istanza (`status_istanza.eccezione_priorita`, §4.6). Solo `app/passive_status.py`.

### 3.6d `status_alla_scadenza` (D131, revisione `0045`)
`(status_id FK status ON DELETE CASCADE, PK; applica_status_id FK status NOT NULL; durata_s INTEGER NULL; perenne BOOL; finche_origine BOOL; stack INTEGER; valore REAL; probabilita REAL)`. **«Alla scadenza applica»** (D113 §6): quando un'istanza dello status `status_id` scade per durata, chi la portava riceve un'**applicazione di status completa**, la stessa forma di ogni veicolo (D4; il modello è `app/applicazione.py`, `Applicazione`): lo status (`applica_status_id`, **anche lo stesso**: D119), la durata dei tre tipi (`durata_s` in secondi, `perenne`, `finche_origine`: al più uno, CHECK `ck_status_alla_scadenza_una_durata`; nessuno = la durata suggerita dello status che arriva, e se non ne ha perenne), `stack` (da 1), `valore` (l'intensità), `probabilita` (in %, maggiore di 0 e al più 100). Vuoti: uno stack, intensità 0, probabilità 100. Lo status che arriva ha l'origine di quello scaduto (D131), che lo mantiene se la durata è «finché l'origine lo mantiene». Una riga per status al più; un derivato senza riga eredita quella dell'antenato più vicino, intera. Una catena si ferma mentre il programma gira: al più `MAX_SCADENZE` (100) passaggi per chiamata. Solo `app/status.py`.

### 3.7 `talento`, `classe`, `razza`, `titolo`  (PK `voce_id`)
- **`talento`** (D18): `rarita NULL`. Gli effetti restano testo descrittivo (`voce.descrizione`). Nel contratto, non ora: cosa concede a ogni rarità.
- **`classe`** (D18): `parent_id FK classe NULL`, `rarita NULL`, `scelta_creazione BOOL NOT NULL` (predefinito falso; D83); **D486 (revisione 0110)**: `ruolo`, `atmosfera`, `adatto_a`, `colore` (`#rrggbb`) e `icona` (vocabolario chiuso `classi.ICONE`), testo NOT NULL con `''` = non scritto: come la classe si presenta a chi la sceglie, non che cosa dà. Albero come skill e status; la specializzazione eredita le concessioni **vincolate** della madre (D80).
- **`razza`**: nessuna colonna oltre a `voce`.
- **`titolo`**: `rarita`, `unico BOOL`.
- Ciò che danno tutte e quattro sono **concessioni** (§3.7b) e, da D113 §3 (revisione `0038`), **statistiche**: un bonus fisso senza condizioni a una statistica è una riga di `fonte_statistica` (§3.7e), non più una passiva. **Nessuna ha modificatori suoi** (D82): un bonus è un'abilità passiva che porta il modificatore, concessa dalla fonte. **Nessuna ha flag di comportamento** (D83): «Incantatore» è un'abilità passiva che porta il flag `incantatore`, concessa dalla classe.
- Sulla voce resta ciò che dice come si mostra o si propone nel catalogo: `rarita`, `unico`, `scelta_creazione`. L'equipaggiamento iniziale (`equip_iniziale`, tolto dalla revisione `0050`) è una concessione di oggetti (D170).

**Rarità**: dalla revisione `0101` (**D413**) è un catalogo, la tabella `rarita` (§3.7f): le colonne `rarita` la indicavano per chiave (foreign key verso `rarita.chiave`, non più un CHECK); dalla revisione `0107` (**D464**) sono `rarita_id`, per id (foreign key verso `rarita.id`), e la chiave resta il nome stabile del gradino. Ogni gradino ha una chiave stabile e un nome mostrato (§10).

**Com'è stato fatto (passo 10).**
- `talento` (`rarita` chiave o NULL), `pg_talento` e `roll_talento` (il talento allegato a un tiro, per id), revisione `0019`. Una sola funzione per tabella: `app/talenti.py`.
- Il catalogo nasce **vuoto**; i talenti scritti sulle schede non si convertono (D18, D59).
- Un talento ha lo stesso meccanismo di un titolo, facoltativo: le righe di `concessione` (scelta tecnica 802; dopo D82 i suoi bonus sono passive concesse). Senza righe è una descrizione.
- Dettagli in [PASSO10.md](archivio/PASSO10.md).

**Com'è stato fatto (passo 11).**
- `classe` (`parent_id`, `rarita` chiave o NULL, e in più `equip_iniziale` JSON: scelta 907), `razza`, `pg_classe` con `UNIQUE(pg_id, classe_id)`, revisione `0020`.
- Una sola funzione per tabella: `app/classi.py` (classe, pg_classe), `app/razze.py` (razza, `characters.razza_id`, `npcs.razza_id`).
- Flag delle classi: `scelta_creazione`, `incantatore`. **Superato da D83**: vedi sotto.
- Una specializzazione eredita le concessioni vincolate della madre. Le concessioni vincolate valgono per la classe attuale e le sue madri; le non vincolate di ogni classe acquisita restano (D79, D80).
- Richiesta `voce_catalogo`: `app/richieste_catalogo.py`.
- Dettagli in [PASSO11.md](archivio/PASSO11.md).

**Com'è stato fatto (D83).**
- Revisione `0029` (D96, D98): il vincolo `bersaglio` di `modificatore` ammette `usi_ricarica` anche su una specializzazione (**superato da D112**: una specializzazione non porta righe; la `0032` riscrive il vincolo, la `0034` toglie la colonna); `ricarica.usi` conta gli usi fatti da quando la ricarica è partita, e le righe senza una ricarica in corso si tolgono.
- Revisione `0026`: `classe.scelta_creazione`; il flag `scelta_creazione` delle classi diventa la colonna; il flag `incantatore` delle classi diventa la concessione (non vincolata) della passiva «Incantatore», che porta il flag.
- Il motore chiede `pg_abilita.ha_flag(portatore, flag)`: il portatore possiede un'abilità con quel flag? Mai la classe.
- I flag di un'abilità (`catalogo.FLAG_PER_TIPO["abilita"]`) li porta solo una passiva.
- Dettagli in [D83.md](archivio/D83.md).

**Dopo D76, D80, D82** (revisione `0021`): dettagli in [D80_D82.md](archivio/D80_D82.md).

### 3.7b `concessione` (D18, D80, D81, D82)
Un unico meccanismo per "una fonte concede un'entità": titoli, talenti, classi, razze e status (D81). È **tutto** ciò che una fonte dà.

| Colonna | Note |
|---|---|
| id | |
| fonte_id | FK voce: chi concede (titolo, talento, classe, razza, status) |
| oggetto_id | FK voce: cosa concede (abilità, status, titolo…). Il tipo di entità è `voce.tipo` dell'oggetto. |
| vincolata | BOOL, predefinito falso (D80, scelta 1000). Vero: vale solo finché il personaggio ha la fonte, calcolato in lettura. Falso: consegnata quando riceve la fonte, e da lì è sua. Sostituisce `modo` (`tratto` / `dotazione`). |
| parametri | JSON NULL validato: per esempio il grado di partenza di un'abilità ("Schermidore": Spada al grado 3). Da D112, per un'abilità, anche `valore`: l'intensità che una riga di modificatore senza valore scritto prende da chi concede (scelta 2375). |
| rarita | NULL: nel contratto, per le concessioni di un talento a una certa rarità; non usata ora |
| limite_consegne | INTEGER NULL, CHECK ≥ 1 (D90, revisione `0024`): quante volte al massimo uno stesso personaggio riceve questa concessione. NULL = senza limite, non zero. Il conto è in `consegna` (§3.7c). |

"Re dei Giochi" concede, vincolate, la passiva "Re dei Giochi" e l'attiva "All In".

**Com'è stato fatto (passo 9).**
- `titolo` (`rarita` chiave o NULL, `unico`), `concessione`, `pg_titolo` (con `unico_blocco`) e `roll_titolo` (il titolo allegato a un tiro, per id), revisione `0018`.
- Una sola funzione per tabella: `app/titoli.py` (titolo, pg_titolo, roll_titolo), `app/concessioni.py` (concessione).
- Il tratto di uno **status** si calcola in lettura, senza righe. Il tratto di un'**abilità** ha un'istanza `pg_abilita` con `concessione_id` (ON DELETE CASCADE), creata e tolta solo da `concessioni.allinea`: un'abilità si usa con la sua istanza (scelta 703).
- `parametri`: grado di partenza per un'abilità; stack, intensità e (solo in dotazione) durata per uno status. `rarita` resta sempre NULL.
- Dettagli in [PASSO9.md](archivio/PASSO9.md).

**Com'è adesso (D80, D82; revisione `0021`).**
- `vincolata` al posto di `modo`. Le concessioni che esistevano sono diventate non vincolate, tranne le abilità di «Re dei Giochi».
- Uno **status** vincolato si calcola in lettura, senza righe e senza durata; non vincolato si applica una volta, con la durata scritta (vuota = perenne).
- Un'**abilità** vincolata ha un'istanza `pg_abilita` con `concessione_id`, creata e tolta solo da `concessioni.allinea`; una consegnata è un'istanza del personaggio, senza `concessione_id`.
- **Classi**: le vincolate valgono per chi ha come classe attuale quella classe o una sua specializzazione. Lasciato l'albero smettono di valere, senza cancellarsi.
- Una concessione non vincolata aggiunta dopo viene consegnata a chi detiene la fonte; tolta, ciò che è stato consegnato resta.
- Da dove viene un'abilità si calcola in lettura (`concessioni.provenienza`): nessun'altra colonna.
- Dettagli in [D80_D82.md](archivio/D80_D82.md).

**Com'è adesso (D81; revisione `0023`).**
- L'istanza vincolata di un'abilità è il **livello concesso**: il suo grado è quello della concessione. Il progresso del personaggio è un'altra istanza, la sua (§4.3).
- Quando la concessione smette di valere `concessioni.allinea` toglie il livello concesso e nulla di personale, tranne l'istanza nata al primo uso ancora senza progresso.
- **Lo status è una fonte.** Lo detiene chi ne ha una riga in `status_istanza` (PG e PNG); `status_istanze.applica` e `rimuovi` avvisano le concessioni. Un derivato porta anche le concessioni dello status da cui deriva. Nessuna colonna nuova: `fonte_id` indica già una voce.
- Dettagli in [D81.md](archivio/D81.md).

**Com'è adesso (D88, D90; revisione `0024`).**
- Una concessione viene **ricevuta** quando una non vincolata è consegnata e quando arriva la fonte che concede un'abilità in modo vincolato. Ogni ricezione si conta (§3.7c); `limite_consegne` le ferma.
- Ricevere un'abilità che il personaggio ha già a un grado non inferiore non la cambia: nasce un insight (§4.3c).
- Nelle risposte ogni concessione porta `limite_consegne` e `avviso` (uno status che consegna un'abilità senza limite).
- Dettagli in [D88_D90.md](archivio/D88_D90.md).

**Com'è adesso (D112; revisioni `0033`, `0034`).** Nessuna colonna nuova in questa tabella. **Il primo punto è superato da D113** (revisione `0036`): lo status agisce in proprio con i suoi flag e le sue righe (§3.6); le concessioni di uno status sono abilità che dà al personaggio, come ogni altra fonte.
- ~~**Lo status concede le sue abilità passive.**~~ Ciò che uno status fa a chi lo porta sono righe di `concessione` **vincolate** verso abilità passive: quelle dei comportamenti e quelle dei numeri (§3.6). Valgono finché lo status è addosso. Un derivato eredita ciò che il genitore concede. Una concessione non vincolata di uno status resta una consegna, come prima, e non entra in ciò che lo status «fa».
- **Per i numeri vale la definizione, non l'istanza dell'abilità**: le righe si leggono dalle passive che lo status concede, con l'intensità e gli stack dell'istanza dello status. Così valgono anche per una creatura, che non ha abilità del catalogo (scelta 2369).
- **`parametri.valore`** sulla concessione di un'abilità, da ogni fonte: un numero, accanto a `grado`. È l'intensità per le righe senza valore quando chi concede non è uno status. Senza, quelle righe tacciono.
- **La specializzazione è una fonte, ma non ha righe qui.** Non è una voce del catalogo: ciò che concede è scritto in `particolarita.abilita_id` (§4.4), e l'istanza concessa è la riga di `pg_abilita` con `particolarita_id` (§4.3). `concessioni.provenienza` la dice con `fonte_tipo: "specializzazione"` e `fonte_id` vuoto.
- **Due fonti, la stessa abilità**: di una passiva o di un'attiva il personaggio ha una sola istanza. Finita la fonte che la teneva, passa a un'altra che la concede ancora: prima le concessioni vincolate del catalogo, poi le specializzazioni (scelta 2322).
- Dettagli in [D112_B.md](archivio/D112_B.md) e [D112_C.md](archivio/D112_C.md).

### 3.7c `consegna` (D90, D95)
**Per una concessione vincolata (D95)** la riga dice che la concessione è già valsa per quel portatore: nasce la prima volta che vale per lui, e da lì l'insight di quella concessione non arriva più, nemmeno se smette di valere e riprende (scelta 1817).

`(id, concessione_id FK concessione ON DELETE CASCADE, pg_id FK characters ON DELETE CASCADE NULL, npc_id FK npcs ON DELETE CASCADE NULL, quante INTEGER ≥ 1, ultima_at)`. Una riga per concessione e portatore: quante volte l'ha ricevuta. `UNIQUE(concessione_id, pg_id)`, `UNIQUE(concessione_id, npc_id)`, esattamente un portatore (CHECK). Solo `app/consegne.py` la legge e la scrive (scelte 1424, 1425).

### 3.7d `regola` (D26, D88, D89)
`(chiave PK, valore REAL > 0)`. I numeri delle regole che il Master può cambiare: una riga per regola. L'elenco delle chiavi è chiuso nel codice, con il valore di partenza e i limiti (`app/regole.py`, il solo modulo che la legge e la scrive). Oggi: `rapporto_gradi` = 1,6, il rapporto fra il peso di un grado e quello del grado prima (`peso(g) = rapporto ^ (g − 1)`, `app/progresso.py`). Scelta 1401. Dalla revisione `0074` (D345) anche `crescita_<rarità>`, una per gradino della scala: quanto la rarità della specie moltiplica la crescita per livello delle sue statistiche (partenza: comune 1, poi +0,25 per gradino, divino 2,75). Scelta 4322.

**Dalla revisione `0101` (D410)** anche i numeri del gioco che erano ancora nel codice: 47 regole (`magia_…`, `miracolo_…`, `morte_…`, `creazione_…`, `livello_…`, `creatura_…`, `taglia_…`, `scala_…`, `difficolta_…`, `bottino_…`, `critico_moltiplicatore`, `colpire_minimo`/`_massimo`, `incantesimo_danno_min`/`_max`), elencate in `regole.NUMERI_DEL_GIOCO` con il valore di prima. Le funzioni pure le leggono dal **quadro della richiesta** (`app/quadro.py`: regole, rarità e derivate lette una volta per richiesta; fuori da una richiesta, il seme). Scelte 5300–5304.

### 3.7g `regola_cambio`: la traccia dei cambi di regola (D419, revisione `0102`)

Una riga per ogni cambio del valore di una regola: `chiave`, `prima` (NULL = la riga non c'era), `dopo`, `utente_id`
FK users ON DELETE SET NULL (NULL = il sistema), `at` (ISO), `sessione` e `ora_gioco` (di quel momento). La scrive solo
`regole.imposta`; la leggono `GET /api/regole/storia` e il racconto della sessione per il Master. Non è catalogo.
Scelta 5375.

### 3.7f `rarita` e `derivata`: la scala e le derivate come catalogo (D412, D413, revisione `0101`)
- **`rarita`** `(id, chiave UNIQUE, nome, ordine ≥ 1, arma_base_min ≥ 0, arma_base_max ≥ 0, molt_creatura ≥ 0, fino_al_livello NULL ≥ 0, valore_oggetto NULL ≥ 0)`: un gradino della scala. `valore_oggetto` (D457, revisione `0105`): il valore in corone di un oggetto della rarità che non scrive il suo; vuoto nel seme. `ordine` non è unico. Le nove colonne `rarita_id` (`creatura`, `titolo`, `concessione`, `talento`, `pg_talento`, `classe`, `missione`, `missione_ricompensa`, `oggetto`; revisione `0107`, D464) hanno una foreign key verso `rarita.id` (prima: `rarita` verso `rarita.chiave`). Una rarità nuova copia i numeri non scritti dalla precedente (D466), e la sua crescita (la regola `crescita_<chiave>`, D478). Il solo modulo che la scrive è `app/rarita.py`. Scelte 5320–5324.
- **`derivata`** `(id, chiave UNIQUE, nome, formato CHECK (kg, pct, mult, int, int1, dec, permin), fonte, ordine, prima_delle_rigenerazioni BOOL, solo_flag NULL, parametri JSON, tetto NULL ≥ 0, formula JSON, testo NULL, coda_formula NULL, coda_spiegazione NULL, nota NULL)`: una statistica derivata della scheda. La formula è un albero di espressione (la grammatica è in `app/derivate.py`: numero, `parametro`, `stat`, `somma`, `per`, `giu`, `se`, `se_flag`, `divisore_magico`), valutato e scritto senza mai eseguire testo. Il solo modulo che la scrive è `app/derivate.py`. Scelte 5310–5314.
- Il seme delle due tabelle è in `app/seme/catalogo.json` (**D414**), lo stesso per il seed e per la revisione.
- **`tabella_nomi`** `(id, chiave UNIQUE, nome, righe JSON)` (**D462**, revisione `0106`): una tabella di nomi del gioco,
  un elenco in ordine per riga: `gradi_di_potere`, `profili_bottino`, `zone_magiche`, `linee_di_potere`, `metamagie`,
  `scala_del_favore`. I campi delle righe di ogni chiave li dice `app/tabelle_nomi.py` (`SCHEMI`), il solo modulo che
  la scrive; il seme è la sezione `tabelle` di `app/seme/catalogo.json`. Scelte 5556–5560.

### 3.7e `fonte_statistica` e `dono_statistica` (D113 §3, revisione `0038`)
- **`fonte_statistica`**: `(id, fonte_id FK voce, statistica_id FK statistica, valore REAL, vincolata BOOL)`, CHECK `valore <> 0`, `UNIQUE(fonte_id, statistica_id)`. Le statistiche che un titolo, una classe, una razza o un talento dà: una riga per statistica, un bonus fisso senza condizioni. `vincolata` come per le concessioni (D80): vera = vale finché il portatore ha la fonte (per le classi: l'attuale e le sue madri), calcolata in lettura; falsa (predefinito) = consegnata come dono. Uno status non ha righe qui: agisce con i suoi modificatori. Tutto ciò che ha una condizione, un innesco o cambia altro resta un'abilità passiva concessa.
- **`dono_statistica`**: `(id, pg_id FK characters NULL, npc_id FK npcs NULL, statistica_id FK statistica, valore REAL, fonte_statistica_id FK fonte_statistica NULL ON DELETE SET NULL, fonte_id FK voce, at)`, esattamente un portatore (CHECK), CASCADE dal portatore. Un bonus non vincolato consegnato: resta suo anche se perde la fonte, o se la riga viene tolta dalla fonte. Ogni acquisizione della fonte consegna di nuovo.
- La `0038` converte in righe le passive che erano **soltanto** bonus fissi a statistiche, concesse solo da titoli, classi, razze o talenti; nel dubbio la passiva resta. Sui dati veri non c'era nulla da convertire. Poi la `0039` dà al titolo «Re dei Giochi» la riga Fortuna +10, vincolata.
- Nel calcolo ogni riga e ogni dono è un `somma` permanente sulla statistica; la colonna «Titoli» conta quelli dei titoli posseduti (non il dono di un titolo perso). Solo `app/statistiche_fonte.py` legge e scrive le due tabelle. Dettagli in [D113_C.md](archivio/D113_C.md).

### 3.8 `modificatore`
Un modo unico per "titoli, razze, passive, status e oggetti modificano statistiche, derivate e risorse" (D9, INVENTARI §3.3). **Una riga appartiene a uno status o a un'abilità passiva del catalogo** (D112, poi D113: con la revisione `0036` gli status riportano le loro righe). Titoli, razze, classi, talenti e specializzazioni cambiano i numeri concedendo una passiva, o con `fonte_statistica` (§3.7e). La tabella qui sotto è aggiornata alla revisione `0042`.

| Colonna | Note |
|---|---|
| id | |
| voce_id | FK voce **NOT NULL** (dalla revisione `0034`): chi lo porta. Uno status (di nuovo da D113, `0036`) o un'abilità passiva. Un titolo, una razza, una classe, un talento non ne hanno: lo rifiuta il servizio (`modificatori.SENZA_MODIFICATORI`). |
| ~~particolarita_id~~ | **Tolta dalla revisione `0034` (D112)**, con la sua foreign key, il suo indice e i vincoli `una_fonte` e `valore`. Una specializzazione non porta righe: concede un'abilità, e le righe sono di quella. |
| bersaglio_tipo | `statistica`, `derivata`, `risorsa_max`, `potenza` (la potenza di un miracolo, D27), `usi_ricarica` (gli usi disponibili per ricarica di un'abilità, D86), e da D112 (revisione `0032`) `costo` (il costo dell'azione in corso) e `intensita_status` (l'intensità di uno status nel momento in cui un'azione lo applica), e da D113 §5 (revisione `0037`) `contributo` (il contributo di una statistica in ogni formula che la legge), e da D391 (revisione `0095`) `rischio_backlash` (i punti di rischio di backlash di chi lancia; senza oggetto: anche il rischio % della meccanica dell'incantesimo entra in quei punti, rischio / `backlash_pct_per_punto`, prima dei modificatori, così un modificatore vale su tutto; lo status «Apoteosi», revisione `0096`, è solo una riga, `tetto 0` dalla revisione `0097`, D395), e da D433 (revisione `0103`) `tempo_lancio` (i turni del tempo di lancio degli incantesimi di chi lancia, senza oggetto; partenza 1 = istantaneo, una passiva «lancio istantaneo» è una riga `imposta 1`), e da D476 (revisione `0109`) `rigenerazione` (quanto rende a ogni scatto ogni regola di rigenerazione della risorsa `risorsa_id`, obbligatoria: «+3 Regen Mana» = `somma 3`) |
| contro_etichetta_id | D477 (revisione `0109`): FK `voce` (un'etichetta), facoltativa. La riga vale solo contro un bersaglio che porta quell'etichetta («+10% contro i non-morti»); oggi sul danno nel motore, sopra il moltiplicatore di chi colpisce. Sulla scheda tace |
| abilita_id | FK abilita NULL: il miracolo di cui si modifica la potenza (vuoto = tutti i miracoli del portatore). Per `usi_ricarica` è l'abilità di cui cambiano gli usi, obbligatoria (CHECK). |
| statistica_id | FK statistica NULL. Obbligatoria per `statistica` e `contributo`. |
| risorsa_id | FK risorsa NULL. Per `risorsa_max` è obbligatoria. Per `costo` è facoltativa: vuota = ogni costo dell'azione. |
| status_id | FK status NULL (D112, revisione `0032`). Obbligatoria per `intensita_status`, vietata per gli altri bersagli (CHECK `status_id`). Vale anche per gli status che ne derivano. |
| derivata | TEXT NULL: la chiave della derivata Python (`bonusFortuna`) |
| parametro | TEXT NULL: il parametro della formula (`divisore`, e per critico e blocco `tetto`: D69). NULL = il valore finale. Per `contributo` è obbligatorio: `fattore` oppure `divisore`. |
| tipo | `imposta`, `somma` (bonus fisso, D25), `aumenta` (percentuale, D17) o, da D395 (revisione `0097`), `tetto` (il valore non supera questo; ultimo passo) |
| ~~fonte~~ | **Tolta dalla revisione `0037` (D113 §2)**, con il vincolo `ck_modificatore_fonte`. Era `passiva` o `attiva` (D17). Se una riga è un **effetto in corso** o un **effetto permanente** lo decide chi la porta: uno status è in corso, un'abilità passiva è permanente (`modificatori.effetto_di`). Scritto in una colonna permetteva dati contraddittori. |
| valore | REAL NULL. Vuoto = vale l'intensità di chi concede l'abilità: l'istanza dello status, oppure `parametri.valore` della concessione (scelta 2374). |
| fattore_intensita | REAL NULL (D395, revisione `0097`): solo su una riga senza valore (CHECK `fattore_intensita`). La riga vale fattore × intensità; vuoto = 1. «Protezione dal backlash» ha −1: toglie un punto per intensità. |

**Da dove la funzione unica raccoglie i modificatori di un portatore** (D17, D112, D113):
- dalle **abilità passive che possiede**, da qualunque fonte le abbia: sue, concesse da titoli, razza, classi, talenti, status, o da una specializzazione. **Effetto permanente**;
- dalle righe di `fonte_statistica` e `dono_statistica` delle fonti che detiene (§3.7e). Effetto permanente;
- dalle **righe degli status che ha addosso**, proprie ed ereditate (`status_istanza` → `status` → `modificatore.voce_id`), con l'intensità e gli stack dell'istanza, più quelle degli effetti aggiunti all'istanza (§3.6b). **Effetto in corso**, attivato quando lo status è stato applicato.
- ~~dalle abilità passive che gli status addosso gli concedono, fonte `attiva`~~: era D112, superato da D113 (revisione `0036`).

**Quando una riga vale (D112).** Ogni riga porta la condizione d'uso della sua abilità (`abilita.vale_usando_id`). Senza condizione vale sempre. Con una condizione vale solo nei valori calcolati per un'azione compiuta con quell'abilità o con un suo discendente; sulla scheda tace, con il motivo. Un solo punto lo decide: `calcolo.nel_contesto`.

~~Una specializzazione ha quindi due parti, entrambe additive: le righe di `modificatore` e la `mech`.~~ **Superato da D112**: una specializzazione non ha né l'una né l'altra. Tutte e due sono dell'abilità che concede (§4.4).

Il momento di attivazione di un modificatore `attivo` è quello dell'istanza che lo porta (`status_istanza.applicata_at`). Il calcolo sta in un'unica funzione per tutte le derivate:
1. base dalla formula;
2. `imposta`: un effetto in corso prevale su uno permanente (era «un attivo prevale su un passivo»; D113 §2); a parità vince l'ultimo attivato;
3. `+` la somma di tutti i bonus fissi `somma` (D25);
4. `×` (1 + la somma di tutte le percentuali `aumenta`), applicata una volta;
5. `tetto` (D395, revisione `0097`): il valore non supera il tetto più basso; gli altri tetti sono scartati.

`explain` elenca applicati e scartati con il motivo. Di una passiva concessa dice anche la fonte che la concede.

**Il tetto (D69).** Critico e blocco hanno un quinto passo: il valore non supera il parametro `tetto` (75). Il tetto si calcola con la stessa funzione, e lo cambia solo un modificatore che viene da un talento, cioè da una passiva concessa da un talento posseduto. Le altre derivate non hanno un tetto.

Un vincolo CHECK richiede esattamente un bersaglio coerente con `bersaglio_tipo`. Per `costo`: `risorsa_id` facoltativo, tutto il resto vuoto. Per `intensita_status`: `status_id` obbligatorio, tutto il resto vuoto. Per `contributo` (D113): `statistica_id` e `parametro` (`fattore` o `divisore`) obbligatori, `risorsa_id`, `derivata` e `abilita_id` vuoti.

**I due bersagli di D112.**
- `costo`: cambia il costo dell'azione in corso, con le regole di D17. Il risultato non scende mai sotto zero. Vale per i costi in una risorsa, al lancio e a turno.
- `intensita_status`: cambia l'intensità di uno status nel momento in cui un'azione di chi possiede l'abilità lo applica. Il numero cambiato resta scritto sull'istanza dello status.
- Su quali azioni valgono lo dice la condizione d'uso dell'abilità che li porta. Scelte 2309, 2310, 2333, 2334.

Le derivate Python dichiarano i propri parametri con il valore predefinito. Per esempio `bonusFortuna(divisore=100)`, e la formula legge il parametro già modificato. Così "Re dei Giochi" era `imposta divisore = 50` e "All In" `imposta divisore = 1`, senza nessun caso speciale. **Da D113 (revisione `0039`)** tutte e due agiscono sul contributo della Fortuna: «Re dei Giochi» è `contributo` Fortuna `fattore imposta 2`; lo status «All In» è `contributo` Fortuna `divisore imposta 1` e `fattore imposta 1`, e alla scadenza applica «Sfortuna» (`divisore imposta 1`, `fattore imposta −1`).

**Com'è stato fatto (passo 8).**
- La tabella è scritta solo da `app/modificatori.py`; la funzione unica è `app/calcolo.py`, senza database; `app/rules.py` la usa per totali, derivate, massimi e potenza, `app/engine.py` per le statistiche di combattimento e la potenza.
- `valore` può essere vuoto, solo su una voce di tipo status: vale l'intensità dell'istanza (scelta tecnica 604).
- `abilita_id` vuoto con `bersaglio_tipo = potenza`: tutti i miracoli del portatore (scelta 607).
- Vincoli CHECK: una fonte sola; `bersaglio_tipo`, `tipo`, `fonte` negli elenchi chiusi; il bersaglio coerente; `valore` obbligatorio per una specializzazione.
- `particolarita_id` ha `ON DELETE CASCADE`: tolta la specializzazione, le sue righe spariscono.
- Le derivate e i loro parametri sono `rules.DERIVATE`. Oggi hanno un parametro (`divisore`) Bonus Fortuna, Evasione, Bonus EXP, Res. veleni e Res. elementi.
- Lo status «Modifica» (flag `stat_mod`) porta bersaglio e valore sull'istanza (`status_istanza.statistica_id` o `chiave`, e `valore`): entra nel calcolo come `aumenta` attivo senza una riga propria (scelta 614).
- ~~Le voci possedute come tratto si agganciano con `modificatori.registra_tratti`~~: tolto con D82. I bonus di una fonte entrano dalle passive che concede.
- Dettagli in [PASSO8.md](archivio/PASSO8.md).

**Com'è adesso (D112; revisioni `0032`, `0033`, `0034`).** Dei punti qui sopra cambiano:
- `valore` vuoto è ammesso su ogni abilità passiva, non più «solo su una voce di tipo status»;
- i vincoli CHECK sono: `bersaglio_tipo`, `tipo`, `fonte` negli elenchi chiusi; il bersaglio coerente; `status_id`. Non ci sono più «una fonte sola» e «`valore` obbligatorio per una specializzazione»;
- `particolarita_id` non c'è più;
- lo status «Modifica» entra ancora nel calcolo dall'istanza; nella spiegazione porta il nome della passiva «Statistica modificata» e, sotto, lo status.

**Com'è adesso (D113; revisioni `0036`, `0037`, `0039`).** Dei punti qui sopra cambiano:
- una riga appartiene di nuovo anche a uno **status** (`0036`): la `0036` ha riportato sugli status, con lo stesso id, le righe che la `0033` aveva messo su passive concesse;
- la colonna `fonte` non c'è più (`0037`): effetto in corso o permanente lo decide chi porta la riga. Il motivo di uno scarto si legge «un effetto in corso prevale su uno permanente»;
- il bersaglio `contributo` (`0037`): il contributo di una statistica vale in ogni formula che la legge, scritta nel codice (`rules.DERIVED`) o come dato (massimi e rigenerazioni delle risorse). Contributo = valore × moltiplicatore del termine × fattore / divisore;
- i vincoli CHECK sono: `bersaglio_tipo` e `tipo` negli elenchi chiusi; il bersaglio coerente (con `contributo`); `status_id`;
- la tabella è ricostruita con `AUTOINCREMENT`: un id già dato non si riusa. Nessun dato è cambiato salendo.
- Dettagli in [D113_B.md](archivio/D113_B.md) e [D113_D.md](archivio/D113_D.md).

I bonus dei titoli di oggi (`{STR: 5, VIT: 10}`) diventano modificatori `somma` su statistica, fonte `passiva` (D25). La colonna `titoli` delle statistiche **si calcola in lettura** e non si salva più (D21). Fatto al passo 9, e cambiato con D82: una **passiva del catalogo** che il personaggio conosce porta le sue righe (scelta 709), e i bonus di un titolo sono passive che il titolo concede; la colonna «Titoli» somma i bonus fissi delle passive concesse dai titoli posseduti. **Da D113 §3** (revisione `0038`) un bonus fisso senza condizioni è una riga di `fonte_statistica` del titolo (§3.7e), e la colonna conta anche quelle. I titoli scritti sulle schede di oggi non si convertono (D59). Lo stesso vale per i bonus fissi degli oggetti quando gli oggetti diventeranno entità (§5).

---

## 4. Tabelle del personaggio (istanze)

Le abilità e gli status esistono anche sui PNG con scheda (`npcs.scheda`) e sulle creature (D19). Le tabelle di istanza hanno quindi un **portatore**: `pg_id FK characters NULL`, `npc_id FK npcs NULL`, `creatura_id FK creatura_istanza NULL`, con un CHECK "esattamente uno dei tre". Nelle tabelle sotto, "portatore" indica queste tre colonne.

### 4.1 `pg_statistica`
`(id, pg_id/npc_id, statistica_id FK, iniziale, creazione, investiti, levelup, altro, note)`, `UNIQUE(portatore, statistica_id)`.
- Sono le colonne di oggi meno `titoli`, che diventa calcolata. La colonna `titoli` è rimasta nel database fino alla revisione `0035`, con il numero scritto a mano prima del passo 9: tolta per D107 (scelte 2225–2228).
- Le quattro di sistema esistono sempre (invariante con test).

### 4.2 `pg_risorsa`
`(id, portatore, risorsa_id FK, attuale REAL)`, `UNIQUE(portatore, risorsa_id)`.
- Il massimo non si salva: si calcola dalla formula e dai modificatori.
- HP, MP e SP esistono sempre. Possedere una risorsa del catalogo significa avere la riga.
- `attuale` è il valore esatto, con i decimali (D38): si arrotonda solo quando si mostra. Non scende mai sotto zero.
- Una risorsa che segue una statistica (flag `segue_statistica`) c'è per chi ha quella statistica, e viceversa (D37): assegnare o togliere l'una assegna o toglie l'altra.

### 4.3 `pg_abilita`: l'istanza (D1, D2)
| Colonna | Note |
|---|---|
| id | È l'id che usano cooldown, usi, cariche, trigger e diario. |
| portatore | `pg_id` / `npc_id` / `creatura_id`: esattamente uno dei tre (CHECK `portatore`). `creatura_id` (FK creatura_istanza, ON DELETE CASCADE; **D346**, revisione `0074`, supera la scelta 213): le abilità sue di un esemplare, che crescono come quelle di un PG; quelle della specie restano concessioni (§3.7b). Le FK composte di `parent_id` e `fuso_in_id` ci sono anche per `creatura_id`, con `UNIQUE(id, creatura_id)`. |
| abilita_id | FK abilita, NOT NULL. **Nessuna unicità su portatore e abilità** (D62, revisione `0022`): chiuso un ciclo l'istanza resta a X e si riapprende con un'istanza nuova, quindi un personaggio può averne più d'una. |
| parent_id | FK pg_abilita NULL: l'albero delle evoluzioni del PG (D2). Due FK composte, `(parent_id, pg_id)` e `(parent_id, npc_id)`, con `UNIQUE(id, pg_id)` e `UNIQUE(id, npc_id)`: il database garantisce che ramo e madre siano dello stesso portatore (scelta tecnica 214). Vuoto se e solo se la definizione non deriva da nulla; la definizione di un ramo deriva da quella della madre: lo garantisce il servizio. |
| grado | INTEGER, da 1 al grado X della definizione. È il grado di **questa** istanza e non scende mai per effetto di un ciclo (D62). Il grado con cui l'abilità si usa è quello di §4.7b. |
| pct | REAL, da 0 a 100 |
| cicli_chiusi | INTEGER DEFAULT 0. Un'istanza chiude un ciclo solo (D62): per le istanze nuove vale 0 o 1 (scelte 1106, 1107). |
| usi | INTEGER DEFAULT 0. Lo scrive l'uso (passo 7c). |
| acquisita_at | |
| concessione_id | FK concessione NULL, ON DELETE CASCADE (passo 9). Con un valore l'istanza è il **livello concesso** da una fonte in modo vincolato (D80, D81): vive finché la concessione vale, il grado è quello della concessione, non conta usi. |
| provvisoria | BOOL, predefinito falso (D81, revisione `0023`). Istanza del personaggio nata dal prestito di un'abilità concessa: al grado I e allo 0% se ne va con la concessione; con un qualsiasi progresso dato dal Master resta e torna falso (D89, scelta 1414). |
| fuso_in_id | FK pg_abilita NULL (D100, revisione `0027`): il nodo padroneggiato con cui questa istanza, arrivata a X, si è fusa. Due FK composte, `(fuso_in_id, pg_id)` e `(fuso_in_id, npc_id)`, ON DELETE CASCADE: stesso portatore del nodo. CHECK: mai sé stessa, mai su un livello concesso. Vuoto = è un nodo o un'istanza in apprendimento. |
| particolarita_id | FK particolarita NULL, ON DELETE CASCADE, con indice (D112, revisione `0032`). Con un valore l'istanza esiste **perché quella specializzazione concede l'abilità**: è come `concessione_id` per le altre fonti. CHECK `una_fonte`: mai insieme a `concessione_id`. D396: un **nodo dell'albero** concesso dalla specializzazione (una skill che deriva dall'abilità del ciclo, la teoria di una sfera) non ha `particolarita_id`: nasce come istanza del personaggio sotto l'istanza che chiude il ciclo, al grado I, e resta se la specializzazione si toglie. |

Non contiene né il nome né la meccanica. L'abilità effettiva si calcola in lettura: base più particolarità.

**Un solo nodo padroneggiato (D100).** Per la stessa abilità: al massimo un nodo padroneggiato, più le istanze in apprendimento.
- Un'istanza del personaggio che arriva a X si fonde con il nodo: la sua riga resta e lo indica (`fuso_in_id`). È un **percorso** del nodo.
- Nulla si sposta: lo storico d'uso, la passiva e i rami restano sulla riga del percorso. `parent_id` di un ramo è il percorso da cui è nato.
- Il grado di una riga resta fra 1 e X. Il grado del nodo è la somma dei suoi percorsi (§4.7b).
- `pg_abilita.riallinea` tiene vera la regola dopo ogni scrittura del grado. `pg_abilita.istanza_in_apprendimento` dice dove va un progresso destinato a un nodo padroneggiato (D92, D93).
- Scelte 1700–1715.

**Più istanze della stessa abilità (D62).** «Tornare ai fondamentali» fa nascere una nuova istanza della stessa definizione, al grado I, accanto a quella di prima (stessa madre, se è un ramo). Ogni istanza ha il suo storico d'uso, il suo ramo e la sua specializzazione. Il servizio è `pg_abilita.riapprendi`.

**Livello concesso e progresso personale (D81).** Sono due righe della stessa abilità e dello stesso portatore: una con `concessione_id` e le istanze del personaggio. L'uso di un'abilità concessa si registra sull'istanza personale (`uso_abilita.istanza_id`), che nasce allo 0% al primo uso (`pg_abilita.personale_di`). Solo incantesimi, miracoli e skill: un'attiva o una passiva ha una sola istanza. Il grado all'uso è in §4.7b.

**Il progresso destinato a un'istanza già a X (D92, D93).** Un insight per chi ha l'abilità solo a X e l'avanzamento oltre il 100% del grado X vanno all'istanza in apprendimento: la più alta sotto X, o una nuova al grado I (`pg_abilita.istanza_in_apprendimento`, `pg_abilita.oltre_x`). Nessuna colonna nuova. Riapprendere matura uno a uno (D94). Chi lo riceve e arriva a X si fonde con il nodo padroneggiato (D100): «oltre X» è oltre il 100% della riga indicata, non del grado sommato del nodo (scelte 1953, 1954).

**Il progresso (D88, D89).** L'istanza personale è l'unico dato di progresso. Un avanzamento dato dal Master (`pg_abilita.avanza`) si scrive su di lei moltiplicato per il cambio fra il grado a cui il personaggio agisce e il suo, ricalcolato a ogni grado raggiunto. Nessuna colonna nuova: il grado a cui agisce si calcola in lettura dal livello concesso (prestito) e dagli status che bloccano l'abilità (§4.6). Specializzazioni e varianti (§4.4) nascono solo su un'istanza del personaggio: sul livello concesso sono rifiutate.

**L'istanza concessa da una specializzazione (D112).** Chiudendo un ciclo la specializzazione concede un'abilità passiva o attiva del catalogo, e il personaggio ne riceve l'istanza, con `particolarita_id`.
- La crea e la toglie un punto solo, `pg_abilita.allinea_specializzazioni`, come `concessioni.allinea` per le concessioni.
- Togliere la specializzazione toglie l'istanza. A mano non si toglie.
- Se il personaggio ha già quell'abilità non nasce una seconda istanza; se la fonte che la teneva finisce, l'istanza passa a un'altra fonte che la concede ancora.
- Non si fonde (D100): è di un'abilità passiva o attiva, che non ha gradi né cicli.
- Scelte 2315, 2322–2325.

### 4.3b `ricarica` (D73, D86, D96, D97, D400)
`(id, pg_id FK characters NULL, npc_id FK npcs NULL, creatura_id FK creatura_istanza NULL, abilita_id FK abilita, secondi REAL ≥ 0, lunga BOOLEAN, usi INTEGER ≥ 0)`, tutte le FK con ON DELETE CASCADE. CHECK: esattamente un portatore (D400, revisione `0098`: anche un esemplare di creatura, che usa le abilità della sua specie); `secondi > 0 OR usi > 0`. UNIQUE su `(pg_id, abilita_id)`, `(npc_id, abilita_id)` e `(creatura_id, abilita_id)`.

**La ricarica è dell'abilità, non dell'istanza (D86)**: una riga per portatore e abilità. Tutte le istanze della stessa abilità la condividono.
- `secondi`: il tempo di gioco che manca (D15). Una riga esiste solo finché la ricarica scorre.
- `usi`: gli usi fatti da quando questa ricarica è partita (D96). La ricarica parte al primo uso fatto con tutti gli usi disponibili; gli altri (gli usi disponibili per ricarica: 1, salvo un modificatore `usi_ricarica`, §3.8) restano disponibili mentre scorre. Quando finisce la riga sparisce: tornano tutti. 0 = una ricarica scritta prima di D96: vale come usi finiti.
- `lunga` = non è nata in turni di scontro (ore, giorni, mesi, anni): «Nuovo scontro» e la morte non la svuotano.
- Scala solo quando per il portatore passa il tempo; nessun uso dell'ora reale.
- Resta al portatore anche se perde l'abilità, con gli usi spesi, e continua a scalare (D97).

Solo `app/ricariche.py` la scrive. I promemoria scritti a mano sulla plancia prima del catalogo restano in `characters.combat.cooldowns` (scelte 1134–1137, 1506–1518, 1900–1914).

### 4.3b-bis `passiva_spesa` (D215, revisione `0056`; D400, revisione `0098`)
`(id, pg_id FK characters NULL, npc_id FK npcs NULL, creatura_id FK creatura_istanza NULL, abilita_id FK abilita, scudo REAL > 0)`, tutte le FK con ON DELETE CASCADE. CHECK: esattamente un portatore (anche un esemplare); `scudo > 0`. UNIQUE su `(pg_id, abilita_id)`, `(npc_id, abilita_id)` e `(creatura_id, abilita_id)`.

Lo scudo di un'abilità passiva assorbito in parte fuori dagli scontri e non ancora tornato (D215). Come la ricarica è dell'abilità, non dell'istanza (D86). La riga si toglie quando lo scudo si esaurisce (è un uso: parte la ricarica) o quando la ricarica di quell'abilità finisce; resta se il portatore perde l'abilità (D97). Solo `app/ricariche.py` la scrive (scelte 3554–3557). Uno scontro la legge quando un PG entra e prima di ogni azione, e la riscrive dopo ogni azione: lo scudo è uno solo (D219, scelta 3600).

### 4.3b-ter `tratto_scatto` (pacchetto F, revisione `0057`)
`(id, pg_id FK characters NULL, npc_id FK npcs NULL, status_id FK status, scatto_s INTEGER > 0)`, tutte le FK con ON DELETE CASCADE. CHECK: esattamente un portatore; `scatto_s > 0`. UNIQUE su `(pg_id, status_id)` e su `(npc_id, status_id)`.

I secondi dall'ultimo scatto di uno status che il portatore ha come tratto, con un danno o una cura a turno (D48, D198, D202): il tratto non ha una riga di `status_istanza`, e fuori dagli scontri scatta ogni 6 secondi finché si ha la fonte; i secondi che avanzano si contano fra un passaggio di tempo e l'altro, come `status_istanza.scatto_s`. 0 = nessuna riga. Solo `app/status_istanze.py` la scrive (scelta 3630).

### 4.3c `insight` (D88, D91, D92)
| Colonna | Note |
|---|---|
| id | |
| portatore | `pg_id` / `npc_id`: esattamente uno (CHECK), ON DELETE CASCADE |
| istanza_id | FK pg_abilita, ON DELETE CASCADE: l'istanza personale che è avanzata |
| abilita_id | FK abilita |
| concessione_id | FK concessione NULL, ON DELETE SET NULL: da dove viene |
| grado_concesso | il grado ricevuto |
| punti | REAL, predefinito 100: l'avanzamento, in punti maturati al grado ricevuto (`verso` = `ricevuto`) o al grado di prima (`verso` = `percorso`) |
| verso | `ricevuto`, `percorso` (CHECK), predefinito `ricevuto` (revisione `0028`). `ricevuto` = la aveva a un grado non inferiore, e il grado ricevuto è diventato avanzamento (D88). `percorso` = la aveva più in basso: è salito a `grado_concesso` e il suo percorso è diventato avanzamento (D91) |
| istanza_nata | BOOL, predefinito falso (revisione `0028`). La aveva solo a X: `istanza_id` è nata per ricevere l'insight (D92) |
| grado_prima, pct_prima, grado_dopo, pct_dopo | l'istanza prima e dopo: servono a cambiarlo e ad annullarlo |
| stato | `applicato`, `annullato`, `riappreso` (CHECK). `riappreso` con `verso = percorso`: le istanze sono state tenute separate (D103) |
| nuova_istanza_id | FK pg_abilita NULL, ON DELETE SET NULL: l'istanza nata se il giocatore ha preferito riapprendere |
| ticket_id | FK tickets NULL, ON DELETE SET NULL: l'avviso al Master |
| creato_at | |

Solo `app/insight.py` la legge e la scrive (scelte 1416–1423, 1800–1810).

### 4.4 `particolarita`
| Colonna | Note |
|---|---|
| id | |
| istanza_id | FK pg_abilita |
| tipo | `variante` o `specializzazione` (D32). Da D112 la specializzazione **concede** un'abilità: non è lei stessa una passiva. |
| abilita_id | FK abilita NULL, con indice (D112, revisione `0032`): l'abilità del catalogo, passiva o attiva, che la specializzazione concede. CHECK `abilita` (revisione `0034`): una specializzazione la ha sempre, una variante mai. Nessun ON DELETE: un'abilità si archivia. |
| mech | JSON NOT NULL, validato: **aggiunge** e basta (D1). È della **variante**: contiene solo `effetti`, `interazioni`, `rider`, `etichette`; il validatore rifiuta ogni altro campo della meccanica, perché riscriverebbe la base (scelte tecniche 219 e 220). Tipi di danno e status sono riferimenti, come nel catalogo. Per una specializzazione è sempre vuota (D112). |
| mech_versione | INTEGER |
| concessa_da | FK users, NOT NULL: chi ha concesso una particolarità non si elimina (scelta tecnica 230) |
| grado_nascita, ciclo | INTEGER: il grado e il ciclo in cui è nata |
| contesto_dio | TEXT NULL: solo per i miracoli, nessuna logica (D2) |
| ticket_id | FK tickets NULL: la richiesta approvata da cui è nata (D13) |

I tipi di richiesta `passiva` e `specializzazione` diventano uno solo: `specializzazione`.

Dal passo 7d una variante o una specializzazione può nascere da una richiesta accettata (`ticket_id`): la concede chi decide. Le richieste sono in `app/richieste_abilita.py`.

**Le due particolarità al tavolo (D32):**
- **Variante**: cambia *come* il personaggio usa la sua versione dell'abilità, aggiungendo qualcosa alla base. Nasce dall'uso prima della chiusura del ciclo. Esempio: il "Dardo Arcano" di Eric che insegue il bersaglio dietro un angolo. Per gli incantesimi la crea il giocatore con l'uso (approvata dal Master con una richiesta); per i miracoli la dona il dio, quindi solo il Master; le skill non ne hanno.
- **Specializzazione**: ciò che il Master assegna quando un ciclo si chiude (grado X), in base a come l'abilità è stata usata. Se ne accumula una per ciclo. **Da D112** non contiene effetti né modificatori: indica un'abilità del catalogo, passiva o attiva, e la concede al personaggio. Che cosa fa e quando vale lo dice quell'abilità.
- **Il ramo evoluto non è una particolarità**: "Spada: Iaido" è un nodo nuovo dell'albero (`pg_abilita.parent_id`), con grado, cicli e specializzazioni propri.

Invarianti verificati nel servizio che scrive la tabella, ciascuno con un test:
- una skill non ha varianti;
- una specializzazione nasce solo alla chiusura di un ciclo, quindi con grado ≥ X; nascendo chiude il ciclo, e l'istanza resta al grado X (D62: sostituisce la scelta tecnica 218). Un'istanza ne riceve una sola;
- una variante di miracolo la crea solo un Master.

**Com'è adesso (D112; revisioni `0032`, `0034`).**
- Il Master sceglie un'abilità del catalogo, oppure la crea lì e la concede nello stesso gesto. Il personaggio riceve l'istanza (§4.3, `pg_abilita.particolarita_id`).
- Una specializzazione non si corregge: si corregge l'abilità nel catalogo (vale subito per chi la ha), oppure si toglie la specializzazione. Togliendola si toglie l'istanza concessa.
- Le righe di `modificatore` non indicano più una particolarità (§3.8).
- **Le varianti non cambiano.**
- **Le specializzazioni di prima** (nei database di prova; nei dati veri non ce n'è nessuna): la revisione `0034` dà a ognuna una passiva «‹Abilità›: maestria del ciclo ‹n›», con la meccanica e le righe di prima e la condizione «usando ‹l'abilità›». Il registro della revisione le elenca.
- Scelte 2320–2329, 2339. Dettagli in [D112_B.md](archivio/D112_B.md).

### 4.5 `pg_titolo`
`(id, pg_id FK, titolo_id FK, acquisito_at, unico_blocco INTEGER NULL)`, `UNIQUE(pg_id, titolo_id)`, `UNIQUE(unico_blocco)`.

`unico_blocco` vale `titolo_id` quando il titolo è unico e NULL altrimenti. In questo modo il DB stesso rifiuta un secondo possessore. Il servizio lo imposta, e un test verifica il rifiuto.

Fatto al passo 9, con in più un vincolo CHECK (`unico_blocco` è NULL oppure uguale a `titolo_id`) e `ON DELETE CASCADE` su `pg_id`.

### 4.5b `pg_talento` e `pg_classe` (D18)
- **`pg_talento`**: `(id, portatore, talento_id FK talento, rarita, acquisito_at)`, `UNIQUE(portatore, talento_id)`. `rarita` è quella a cui il personaggio lo possiede, già pronta per l'evoluzione futura.
- **`pg_classe`**: `(id, pg_id FK, classe_id FK classe, livello_ottenuta INTEGER, acquisita_at)`. È l'elenco delle classi acquisite; la classe attuale è l'ultima. Sostituisce la stringa `characters.classe`.

Fatto al passo 10 per `pg_talento`: il portatore è `pg_id` oppure `npc_id` (CHECK «esattamente uno», `ON DELETE CASCADE`), `UNIQUE(pg_id, talento_id)` e `UNIQUE(npc_id, talento_id)`, `rarita` chiave o NULL (CHECK). La rarità parte da quella della definizione (scelta tecnica 804). **D76**: quella della definizione è la minima; la rarità posseduta non è mai vuota né sotto (scelta 1013).

### 4.5c `devozione` (D137, revisione `0046`)
`(id, pg_id FK characters NULL, npc_id FK npcs NULL, dio_id FK dio, acquisito_at)`. Il portatore è un PG oppure un PNG (CHECK `ck_devozione_portatore`, «esattamente uno», `ON DELETE CASCADE`), `UNIQUE(pg_id, dio_id)` e `UNIQUE(npc_id, dio_id)`: un personaggio può essere devoto di più dei, di ognuno una volta. La scrive solo `app/devozione.py`, che registra il dio come fonte in `app/concessioni.py` come fanno titoli e talenti: finché la riga c'è valgono le concessioni vincolate del dio; le non vincolate si consegnano quando la riga nasce. Dettagli in [D137.md](archivio/D137.md).

### 4.6 `status_istanza` (D4)
| Colonna | Note |
|---|---|
| id | |
| status_id | FK status |
| portatore | `pg_id` / `npc_id` |
| durata_s | INTEGER NULL, secondi rimanenti (D15). NULL = perenne (o «finché l'origine lo mantiene», con `finche_origine`). In combattimento si mostra in turni (÷ 6). |
| finche_origine | BOOL, parte da falso (D124, revisione `0043`): il terzo tipo di durata, «finché l'origine lo mantiene». Con lui `durata_s` è NULL (CHECK `ck_status_istanza_finche_origine`) e il tempo non lo fa scadere. Si toglie da solo, con `rimuovi`, quando l'origine (`usata_da_*`, con l'abilità `origine_pg_abilita_id`/`origine_voce_id`) muore, perde l'abilità, smette di mantenerlo o non è più insieme al portatore (D126). Lo decide `status_istanze.controlla_mantenuti`. |
| stack | INTEGER |
| valore | REAL: l'intensità decisa da chi applica, come oggi |
| statistica_id | FK statistica NULL: per gli status come "Modifica" |
| tipo_danno_voce_id | FK voce NULL (D41): il tipo di danno di un danno a turno, di una resistenza o di una vulnerabilità, quando nasce da una voce. Lo stesso riferimento usato dal danno. |
| origine_voce_id | FK voce NULL: la voce che l'ha causato (abilità, status, e gli oggetti quando diventeranno voci). Non si richiede mai (D4). Oggi lo riempie solo lo status che nasce da una soglia. **Vuoto non vuol dire più «applicato dal Master»** (scelta tecnica 175): lo dice `veicolo`. |
| veicolo | TEXT NULL, CHECK (D55): come è arrivato. `mano` = dato dal Master a mano; `abilita` = da un'abilità usata; `sistema` = dal programma per una sua regola (morte, combinazione accettata, soglia). NULL = non registrato (righe nate prima del passo 6c-3). |
| origine_pg_abilita_id | FK pg_abilita NULL, ON DELETE SET NULL (D55, passo 7c): l'istanza dell'abilità che l'ha causato. Ha preso il posto del nome (`origine_abilita`, tolta). La definizione dell'abilità va in `origine_voce_id`; se lo status nasce per soglia da un altro status, lì resta quello status (scelta tecnica 262). |
| usata_da_pg_id | FK characters NULL, ON DELETE SET NULL (D55): il PG che ha usato l'abilità. Vuoto per un PNG o una creatura. |
| usata_da_npc_id, usata_da_creatura_id | FK npcs / creatura_istanza NULL, ON DELETE SET NULL (D124, revisione `0043`): chi l'ha causato quando non è un PG. Al più uno dei tre `usata_da_*` è pieno. Con `finche_origine` è chi lo mantiene (anche indicato dal Master a mano). |
| applicata_da | FK users NULL: l'utente che ha fatto la richiesta (il Master, o il giocatore che ha usato l'abilità). |
| applicata_at | Il momento di attivazione: decide quale `imposta` attivo vince (D17). |
| visibile_al_giocatore | BOOL, parte da vero (D53). Lo decide il Master quando applica. Uno status nascosto agisce, ma nessuna risposta lo dà a chi non è il Master. |
| scatto_s | INTEGER, parte da 0 (D48): i secondi passati dall'ultimo scatto di un danno o di una cura a turno **perenne**. Uno status a tempo conta gli scatti dalla durata che gli resta e non lo usa. |
| blocco_abilita_id | FK abilita NULL, ON DELETE CASCADE (D89, revisione `0024`): l'abilità del portatore che questo status limita. Vuoto = lo status non è un blocco. |
| blocco_grado | INTEGER NULL, ≥ 1: il grado a cui l'abilità si usa finché lo status dura. C'è se e solo se c'è `blocco_abilita_id` (CHECK). |
| blocco_rami | REAL NULL, da 0 a 1: moltiplicatore del progresso dei rami che discendono dall'abilità. NULL o 1 = nessun effetto, 0 = fermi. |
| eccezione_priorita | INTEGER NULL (D122, revisione `0042`): l'eccezione «si unisce comunque» data all'istanza da un'abilità passiva di chi l'ha applicata (§3.6c), con la sua priorità. NULL = nessuna. Si scrive alla nascita e non cambia. |

Gli **effetti aggiunti** all'istanza (D120) stanno in `status_istanza_aggiunta` (§3.6b) e finiscono con lei; portano ciò che lo status aggiunto fa da sé, mai ciò che concede (D132). Quando un'istanza scade per durata e lo status ha «alla scadenza applica» (§3.6d), chi la portava riceve l'altra applicazione di status, con l'origine dell'istanza scaduta (D113 §6, D131).

Le sole vie di scrittura sono `applica`, `rimuovi` e `modifica`. Lo stato dello scontro conserva solo gli id delle istanze. La durata scala solo dentro `avanza_tempo`, in qualsiasi contesto (D15).

**Chi le usa (D55).** A mano, senza un veicolo, solo il Master: lo verificano le rotte del server. Un giocatore cambia gli status solo usando le abilità del proprio PG, e ciò che viene applicato o tolto lo decide la `Mech` dell'abilità, non la richiesta. Il riposo del gruppo (D56) è costruito su `avanza_tempo` e `rimuovi`: nessun campo suo sulle istanze.

**Il blocco (D89).** Lo applica il Master con `status_istanze.blocca`, che non passa dalle regole degli stack: ogni blocco è un'istanza a sé. Solo PG e PNG. `status_istanze.blocchi_di` è la sola lettura; la usa `app/pg_abilita.py` per il grado a cui si agisce (§4.7b). Scelte 1406–1411.

È **l'unico elenco** di ciò che un portatore ha addosso (D52): la plancia di un PG non ha più «effetti» suoi. Uno scudo è un'istanza di uno status con il flag `scudo`; un danno o una cura a turno è un'istanza con `tick_danno` o `tick_cura`, e agisce quando passa il tempo, dentro e fuori dagli scontri (D48).

### 4.6a ~~`status_istanza_specializzazione`~~ (D106): tolta dalla revisione `0034` (D112)
**La tabella non c'è più.** Ricordava quali specializzazioni portava un'istanza di status. Con D112 non serve: l'effetto è scritto nello status quando nasce (uno status in più, oppure un'intensità più alta), e poi lo status agisce per chi lo porta con le abilità che concede. Tornando indietro dalla `0034` la tabella torna, vuota. Scelta 2340. Il testo qui sotto è com'era, per storia.

`(status_istanza_id FK status_istanza, particolarita_id FK particolarita)`, PK su entrambi, ON DELETE CASCADE da entrambe. Revisione `0030`.
- Dice quali specializzazioni porta un'istanza di status: quelle con cui è stata compiuta l'azione che l'ha creato.
- Finché lo status è addosso a chi le possiede, i loro effetti a evento valgono anche fuori dalle sue azioni.
- La scrive chi salva gli status di uno scontro, da `status.specializzazioni` dello stato. Solo `app/status_istanze.py`. Scelte 2119–2125.
- Nasce vuota.

### 4.6c `gruppo` e `gruppo_membro` (D125, D126, revisione `0043`)

> **Dalla revisione `0070` (D329–D332) le due tabelle non ci sono più**: il gruppo è un'organizzazione (la riga di `regno`) di tipo Party, con i membri in `appartenenza` e il capogruppo come rango (`rango.capo`). Vedi [REGOLE/associazioni.md](REGOLE/associazioni.md) e le scelte 4200–4217. Quel che segue è la storia.
>
> **D359 (revisione `0075`, nessuna colonna nuova)**: sciogliere un gruppo lo **archivia** (`voce.stato = archiviata`), come ogni organizzazione: le righe di `appartenenza` restano (i membri di allora), con `esclusiva_tipo_id` vuoto (non contano più per l'esclusiva); un'organizzazione archiviata non fa «insieme» e non ne entra nessuno. Scelte 4563–4566.

- **`gruppo`**: `(id, nome TEXT, creato_at)`, AUTOINCREMENT. L'elenco di chi viaggia insieme. Non ha altre proprietà (niente inventario comune, gerarchie, regole proprie). Non è una voce del catalogo: è lo stato del mondo, come uno scontro.
- **`gruppo_membro`**: `(id, gruppo_id FK gruppo ON DELETE CASCADE, pg_id | npc_id | creatura_id, entrato_at)`, un portatore per riga (CHECK `ck_gruppo_membro_portatore`), ognuna delle tre colonne UNIQUE: **un portatore sta in un solo gruppo**, o in nessuno. Tolto il portatore la riga se ne va (ON DELETE CASCADE).
- Solo `app/gruppi.py` le scrive; le compone il Master (`/api/gruppi`).
- **A cosa servono.** Fuori dagli scontri «alleati» sono i membri del proprio gruppo (`gruppi.allinea`: le passive «sempre» tengono sui compagni i loro status «finché l'origine lo mantiene»). «Insieme» (D126, `gruppi.insieme`): lo stesso portatore; due combattenti dello scontro in corso finché nessuno dei due esce (`uscito` nello stato); altrimenti lo stesso gruppo. Riposo del gruppo e «Il tempo passa» propongono i PG del gruppo.
- La revisione crea «Gruppo di Alba Chiara» con tutti i PG (per id), se non c'è un gruppo e ci sono personaggi; nessun PNG.

### 4.6e `innesco`: un innesco solo per tutti i sistemi (D358, revisione `0075`)

- **`innesco`**: `(id, azione TEXT(30), regno_id FK regno | vassallaggio_id FK vassallaggio | pg_id FK characters, testo, prossima_ora INT, ogni_s INT NULL, attivo BOOL, missione_id FK missione SET NULL, bersaglio_npc_id | bersaglio_dio_id | bersaglio_regno_id, delta INT NULL, misura_id FK voce, percentuale REAL | quantita REAL)`, AUTOINCREMENT. Chi lo possiede è uno solo (CHECK `proprietario`), CASCADE con lui; il bersaglio al più uno (CHECK `bersaglio`, CASCADE); `delta` vuoto o diverso da zero; `percentuale` e `quantita` non insieme; `ogni_s` vuota (una volta) o positiva.
- **L'effetto è un'azione verso un'entità per id**: `azione` è il nome di un tipo di azione di `app/inneschi.py` (`avviso`, `dovuto`, `reputazione`), che dice di chi può essere l'innesco e quali dati usa; senza CHECK sul nome, così un sistema nuovo (missioni segrete, maledizioni, pet) aggiunge un tipo di azione, non una tabella. I dati che un'azione non usa restano vuoti.
- Sostituisce `innesco_regno` (0067) e `innesco_reputazione` (0071): le righe dei regni con lo stesso id, quelle della reputazione dopo. `regno_evento.innesco_id` indica `innesco` (SET NULL).
- Solo `app/inneschi.py` la scrive (rotta `/api/inneschi`); le viste dei regni e della reputazione la filtrano. Scelte 4550–4562.

### 4.6d Gli oggetti: categorie, definizioni, istanze (D159–D163, D168, revisione `0049`)
Pacchetto A degli oggetti ([OGGETTI_A.md](archivio/OGGETTI_A.md), scelte 3000–3099). Solo `app/oggetti.py` scrive queste tabelle.
- **`categoria_oggetto`** `(voce_id PK FK voce)`: la categoria (D159), voce di tipo `categoria_oggetto` senza altri campi. **Classifica soltanto**: nessun codice la legge per decidere qualcosa.
- **`categoria_oggetto_genitore`** `(categoria_id, genitore_id)`, PK sulla coppia, CHECK `ck_categoria_oggetto_genitore_distinti`, ON DELETE CASCADE: i genitori di una categoria, **tutti in questa tabella** (D160). Nessuna riga = macro categoria. Diversamente da `status_genitore` e `abilita_genitore` non c'è un primo genitore in una colonna: una categoria non eredita nulla (scelta 3001). Niente cicli: lo controlla il modulo.
- **`oggetto`** `(voce_id PK FK voce, valore REAL NULL, peso REAL NULL, durabilita_max INT NULL, impilabile BOOL, livello_richiesto INT NULL)`: la definizione (D163), voce di tipo `oggetto`. Nome e descrizione sono della voce. `valore` è in **corone** e per ora si scrive soltanto (D161). Vuoto = non definito (D6). Essendo una voce, può essere `concessione.fonte_id` (pacchetto B).
- **`oggetto_categoria`** `(oggetto_id, categoria_id)`: le categorie dell'oggetto, una o più (D160).
- **`oggetto_slot`** `(oggetto_id, alternativa ≥ 1, slot)`, PK sulle tre, CHECK `ck_oggetto_slot_slot` sul vocabolario chiuso degli slot (§11): **dove si indossa**, come elenco di alternative, ciascuna un insieme di slot occupati insieme (scelta 3010). Un anello: `{anello1}` oppure `{anello2}`; un'arma a due mani: `{manoPrincipale, manoSecondaria}`. Nessuna riga = non si indossa.
- **`oggetto_requisito`** `(oggetto_id, statistica_id FK statistica, valore > 0)`: i requisiti per id (D6). Il livello è `oggetto.livello_richiesto`. Si calcolano e si mostrano, non vietano (D10, D30: pacchetto B).
- **`oggetto_istanza`** `(id AUTOINCREMENT, oggetto_id FK oggetto, pg_id | npc_id | creatura_id, quantita ≥ 1, durabilita NULL, alternativa NULL, created_at)`: la copia di un portatore (D163), esattamente uno (CHECK `ck_oggetto_istanza_portatore`, come `status_istanza`). `alternativa` = l'alternativa di slot in cui è indossata, vuota = nella borsa (scelta 3021). Tolto il portatore, le istanze se ne vanno con lui.
- **Dare e spostare** (D168, `/api/oggetti`): solo il Master. Un oggetto impilabile si unisce alla pila dello stesso portatore (stessa durabilità, nella borsa); uno che non si impila dà un'istanza per copia. Spostare (tutta o parte della pila) mette nella borsa del nuovo portatore.
- **Seed** (revisione e `app/seme/catalogo.json`): la tassonomia di D159 e D169 (Munizioni sotto Equipaggiamento; Libri), le monete «Corona» (valore 1) e «Scellino» (1/20, seed provvisorio D26) sotto Valori → Monete.

**Pacchetto B** ([OGGETTI_B.md](archivio/OGGETTI_B.md), scelte 3100–3199; revisione `0050`):
- **L'oggetto è una fonte** (D113, D164) con il registro delle fonti di `app/concessioni.py`: le sue righe di `concessione` e `fonte_statistica` hanno `vale_se` = `indossato` o `posseduto` (CHECK `ck_concessione_vale_se`, `ck_fonte_statistica_vale_se`; vuoto per ogni altra fonte). Una fonte che si detiene in più stati li dichiara (`registra_fonte(..., stati=...)`); il portatore detiene l'oggetto «posseduto» se ne ha una copia, e in più «indossato» se una copia è indossata. Una concessione vale solo nello stato che dichiara; una non vincolata si consegna quando quello stato comincia.
- **L'uso** (D165, D166, D174): `oggetto.uso_id` FK `abilita` (un'abilità del catalogo che si usa: attiva, skill o incantesimo), `uso_grado` INT (revisione `0051`: il grado a cui l'oggetto la esegue, vuoto = 1; CHECK: c'è solo con l'uso, ed è almeno 1), `uso_consuma` BOOL, `uso_vale_se` (CHECK: c'è solo con l'uso, ed è uno dei due stati). Lo scontro e la scheda lo eseguono come un'abilità, con la chiave `ogg:<istanza>`; la ricarica è dell'abilità (D86, D176).
- **Indossare** scrive `oggetto_istanza.alternativa`; ciò che occupa uno degli slot torna nella borsa (uno slot, un'istanza).
- **Oggetti concessi** (D170): `concessione.oggetto_id` può essere un oggetto, mai vincolato, con `parametri.quantita`. D458 (revisione `0105`): anche `parametri.quantita_max` (una quantità a caso fra le due) e `parametri.probabilita` (in %, un drop raro).

**Il grimorio** (**D404**, revisione `0099`):
- `oggetto.slot_incantesimi` INT NULL (CHECK ≥ 1): quanti incantesimi si scrivono in **ogni copia** dell'oggetto. Vuoto = nessuno. Il seme dà 2 al «Grimorio Basilare» (D397: il Dardo arcano resta il suo testo, i 2 slot sono liberi).
- `oggetto.rarita_id` INTEGER NULL, FK `rarita.id` (`fk_oggetto_rarita_id_rarita`; D447, revisione `0104`; per id dalla `0107`, D464): la rarità della definizione, come titoli e talenti. Vuota = non detta. Il seme dà `epico` al «Grimorio Basilare». Dalla revisione `0105` (D456, D457) dà il danno base e il valore degli oggetti che non li scrivono.
- `oggetto.danno_base` REAL NULL (CHECK ≥ 0, `ck_oggetto_danno_base`; D456, revisione `0105`): il danno base di un'arma («Base 20»), che l'attacco del suo uso legge (formula «arma»). Vuoto = `arma_base_min`–`arma_base_max` della sua rarità, o l'arma della regola di chi colpisce. Il seme lo dà alle quattro armi delle classi, con l'uso «Colpo d'arma».
- **`slot_grimorio`** `(id AUTOINCREMENT, oggetto_istanza_id FK oggetto_istanza ON DELETE CASCADE, abilita_id FK abilita, uso_id FK uso_abilita NULL ON DELETE SET NULL, scritto_at)`, `UNIQUE(oggetto_istanza_id, abilita_id)`: gli slot pieni di una copia, ciascuno con l'incantesimo per id e l'uso improvvisato da cui viene. Gli slot liberi sono `slot_incantesimi` − righe. Scrivere in uno slot dà l'incantesimo al Grado I, 1% (`app/improvvisati.py`).

### 4.6b Creature: il contratto (D19)
Solo schema per ora; l'uso nello scontro arriva quando lo si implementa.
- **`creatura`** (PK `voce_id`): la voce del bestiario. `livello_base INTEGER NULL`, `rarita NULL`, `cavalcabile BOOL NOT NULL DEFAULT 0` (**D344**, revisione `0074`), `taglia NULL` (Fragile, Normale, Robusta: CHECK `taglia`; **D407**, revisione `0100`), la taglia che la specie propone a una riga d'incontro. Le abilità (e il resto) che la specie dà ai suoi esemplari sono concessioni (§3.7b, fonte `creatura`, D346).
- **`specie_statistica`** (**D345**, revisione `0074`): `(id, creatura_id FK creatura ON DELETE CASCADE, statistica_id FK statistica, base REAL (≥ 0, lo controlla il servizio), crescita REAL, UNIQUE(creatura_id, statistica_id))`. Il valore della statistica al livello di riferimento della specie (`livello_base`; vuoto = 1) e quanto cresce per livello; al livello L vale `max(0, base + crescita × crescita_<rarità> × (L − riferimento))` (`app/famigli.py`). Si calcola in lettura: nessuna riga per esemplare. Le risorse vengono dalle formule di tutti (`rules.owned_resources`).
- **`creatura_istanza`**: `(id, creatura_id FK creatura, nome TEXT NULL, livello INTEGER, scontro_id FK scontri NULL, viva BOOL, created_at, exp_pct REAL NOT NULL DEFAULT 0 (0 ≤ exp_pct < 100), descrizione TEXT NULL)`. È il singolo esemplare: un portatore come un PG. `exp_pct` e `descrizione` dalla revisione `0074` (D347, D349). Le risorse dell'esemplare stanno in `pg_risorsa` con `creatura_id`.
- **Il legame** (**D344**, revisione `0074`): un famiglio, una cavalcatura o un'evocazione è un esemplare con addosso lo status «Legame permanente» (flag `legame_permanente`, `persiste_alla_morte`, `non_dissolvibile`; perenne); `status_istanza.usata_da_pg_id` è il padrone. Nessuna tabella di legame. Il controllo (quanti se ne legano, D350) è la derivata `controllo` della scheda, base 1. La colonna `characters.pets` è tolta (D349).
- Finché lo scontro non usa queste tabelle, le creature restano nello stato dello scontro come oggi, ma i loro status sono già `status_id` del catalogo.

#### Scontro misto se le creature restano nello stato dello scontro
Oggi ogni combattente (PG, PNG, creatura, evocazione) vive nello stato dello scontro; gli status scalano di un turno alla fine del turno di chi li porta e spariscono quando lo scontro finisce. Dal passo 6, se le creature non usano `creatura_istanza`:
- **Durate.** Gli status di PG e PNG stanno in `status_istanza`, in secondi: alla fine del turno di quel combattente il motore chiama `avanza_tempo(lui, 6 s, combattimento)`. Gli status delle creature restano nello stato, in turni, e scalano con il codice di oggi. Al tavolo si vedono uguali (1 turno = 6 s), ma sono **due meccanismi** da tenere allineati. Se il Master fa passare tempo fuori dallo scontro, solo PG e PNG ne risentono.
- **Richieste di combinazione.** Per una creatura il portatore non ha un id stabile: è "il combattente n3 dello scontro 12". La richiesta punta a qualcosa che sparisce a fine scontro; se il Master risponde dopo, va chiusa d'ufficio. Eseguire l'esito vuol dire togliere e applicare status nello stato dello scontro con un secondo esecutore.
- **Applica, rimuovi, modifica.** Vanno scritte **due volte**: sulla tabella per PG e PNG, sullo stato per le creature, con gli stessi controlli (status dal catalogo, stack, soglie, combinazioni). Poi la seconda copia va tolta quando le creature diventano entità.

#### Costo di usare `creatura_istanza` già al passo 6 (id, PV, status)
- Le tabelle `creatura` e `creatura_istanza` esistono già come contratto; i PV stanno in `pg_risorsa` (HP), che arriva al passo 4.
- `creature_combatants` (`scontri.py:208`) crea una riga `creatura_istanza` per ogni esemplare, invece di un id locale `n3`.
- La riga di un incontro deve puntare a una voce del bestiario, non a un nome libero: la Forgia degli incontri sceglie o crea la voce con un solo gesto (D6). **Nei dati non c'è nessun incontro salvato**: niente da convertire.
- Lo scontro continua a lavorare sullo stato per velocità, ma ogni combattente porta l'id della sua istanza; a ogni azione PV e status si salvano sulle tabelle con la stessa sincronizzazione che oggi esiste per i PG (`scontri.py:273`, `286`).
- **Restano escluse le evocazioni** (`engine.py:690`): il loro nome viene dalla `Mech` come testo libero, e diventa un id di creatura solo al passo 7, quando la `Mech` passa agli id. Fino al passo 7 restano nello stato.

**Stima**: un lavoro della dimensione di metà passo (quattro punti del codice più i test), contro il doppio meccanismo sopra, che andrebbe scritto, testato e poi tolto. **Propongo di usare `creatura_istanza` al passo 6** (scelta tecnica 14): il comportamento al tavolo non cambia.

### 4.7 `uso_abilita`: lo storico d'uso (D2) e il paradigma (D10)
`(id, istanza_id FK pg_abilita, scontro_id FK scontri NULL, turno, bersagli JSON, insieme_a JSON, esito TEXT, at)`. Si scrive quando il motore registra un uso. Parte vuota dalla migrazione (D22).

**L'uso improvvisato** (**D401**, revisione `0099`): `istanza_id` è NULL e l'uso porta la `definizione` (JSON: nome, descrizione, sfere per id, livello richiesto, meccanica, fonti e visti citati) e il portatore (`pg_id` | `npc_id` | `creatura_id`, FK ON DELETE CASCADE, con indice). CHECK `improvvisato`: `(istanza_id IS NULL) = (definizione IS NOT NULL)`; CHECK `portatore`: con l'istanza nessun portatore serve, senza esattamente uno. Nessuna abilità nasce: consolidarlo (D404) crea l'incantesimo e lo dà.

Passo 7c, cinque colonne in più (scelta tecnica 254): `grado` (quello usato), `livello_lancio`, `overcast` (ciò che vale, dopo l'eventuale correzione del Master), `overcast_calcolato` (ciò che il programma ha calcolato al lancio), `usata_da` FK users NULL. `turno` è il round dello scontro. D391 (revisione `0095`): `backlash` JSON NULL, il backlash dell'uso (probabilità, gravità, la fascia come id dello status, il d100, `avvenuto` correggibile dal Master, `calcolato`, gli ingressi del calcolo; scelte 5110–5121). Togliendo l'istanza le sue righe spariscono (CASCADE); chiudendo o cancellando lo scontro restano (SET NULL).

**La sessione dell'uso** (**D409**, revisione `0100`): `sessione INTEGER NULL` (il numero della sessione del tavolo) e `ora_gioco INTEGER NULL` (l'orologio della campagna), scritte a ogni uso. Il racconto della sessione legge per sessione.

Il paradigma scelto all'uso si registra per id dei nodi, con FK vere:
- **`uso_nodo`**: `(uso_id FK uso_abilita, istanza_id FK pg_abilita)`, PK su entrambi;
- **`roll_nodo`**: `(roll_id FK rolls, istanza_id FK pg_abilita, mod INTEGER, testo)`, PK su `(roll_id, istanza_id)`, per i tiri. `mod` e `testo` sono il bonus e la nota di quel nodo (scelta tecnica 260).

Un servizio verifica che i nodi siano validi e che, se sono più di uno, ciascuno sia a grado X. Il grado usato è quello del nodo, o la somma dei nodi combinati.

**Nodi validi (D64).** Dove serve un nodo valgono quel nodo e ogni suo discendente, non il contrario: un incantesimo di Vis si lancia con Vis o con una sua specializzazione; «Spada: Iaido» non si esegue con «Spada». La catena dei genitori si risale con la stessa funzione degli status derivati. **Il nodo scelto decide** il grado usato, le passive applicate e dove l'uso si registra: contano un uso i nodi scelti, e lo storico di un'istanza elenca gli usi registrati su di lei (scelte 1117–1121).

**Le passive applicate (D84).** Valgono le passive del nodo scelto e di tutti i suoi antenati, lungo l'intera catena, con ogni istanza che il personaggio ha di quelle discipline. Tacciono per quell'azione le specializzazioni degli altri nodi dello stesso albero: rami fratelli e discendenti. Gli antenati non ricevono storico. Combinare due nodi a X resta distinto: somma i gradi (scelte 1500–1505).

Il servizio è `app/uso.py` (`paradigma`), l'unico che scrive le tre tabelle. Quale albero vale per ogni tipo di abilità, il nodo predefinito e con quale grado agisce l'abilità: scelte tecniche 245–249.

### 4.7a `incantesimo_visto`: ciò che un PG ha visto lanciare (D403, revisione `0099`)
`(id AUTOINCREMENT, pg_id FK characters ON DELETE CASCADE, at, scontro_id FK scontri NULL SET NULL, uso_id FK uso_abilita NULL SET NULL, abilita_id FK abilita NULL SET NULL, chi JSON, nome, descrizione, mech JSON, sfere JSON)`. Una riga per PG che ha visto un incantesimo (del catalogo o improvvisato) e per cui chi lancia esiste nella visione (D354). `mech` è l'effetto visto, senza costi, ricarica, rischio, usi e fusione; `sfere` sono gli id delle sole sfere che il PG ha studiato. Si cita per imitare (`app/improvvisati.py`).

### 4.7c La serata al tavolo (D406, D408, D409, revisione `0100`)
- **`sessione_presenza`** `(id AUTOINCREMENT, sessione_id FK sessione_tavolo ON DELETE CASCADE, pg_id FK characters ON DELETE CASCADE)`, `UNIQUE(sessione_id, pg_id)`: i PG al tavolo in quella sessione (D406). Nessuna riga = la sessione non lo dice, salvo `sessione_tavolo.presenza_dichiarata` (D444, revisione `0103`): vera con nessuna riga = «nessuno al tavolo»; falsa = «tutti» (mai dichiarata). Una sessione nuova copia le righe e la dichiarazione di quella di prima (`app/sessioni.py`); un PG creato a sessione aperta con la presenza dichiarata entra fra i presenti.
- **`ricompensa`** `(id AUTOINCREMENT, pg_id FK characters ON DELETE CASCADE, scontro_id FK scontri NULL SET NULL, incontro_id FK forge_entries NULL SET NULL, exp_pct REAL NULL, oggetto_id FK oggetto NULL, quantita INTEGER NULL, da_creatura_id FK creatura_istanza NULL SET NULL, sessione INTEGER NULL, ora_gioco INTEGER NULL, assegnata_da FK users NULL SET NULL, at)`: l'EXP o un oggetto dato a un PG alla fine di uno scontro o di un incontro della Forgia (D408). CHECK `cosa`: o l'EXP o l'oggetto; `exp_pct ≥ 0`; la quantità c'è con l'oggetto e vale almeno 1. È la memoria per il racconto; l'EXP e gli oggetti stanno sulla scheda e nella borsa (`app/ricompense.py`).
- **`scontri`**: `sessione INTEGER NULL`, `ora_inizio INTEGER NULL`, `ora_fine INTEGER NULL` (l'orologio della campagna all'avvio e alla chiusura).
- **`scontri.state`** (JSON) ha da D450 la chiave `cadute`: `[{r, ev: a_terra|rialzato, chi, da}]` (al più 500), che legge solo il racconto della sessione. Nessuna colonna nuova.

### 4.7d Il tempo asincrono, il primo passo (D468–D474, revisione `0108`)
- **`tempo_vissuto`** (0092, il tempo pigro di PNG ed esemplari) **si estende ai PG**: `pg_id FK characters NULL ON DELETE CASCADE UNIQUE`, `in_conta BOOLEAN NOT NULL DEFAULT 1`. CHECK `portatore`: esattamente uno fra `npc_id`, `creatura_id`, `pg_id`. La riga di un PG è **il suo presente** (D468): l'ora dell'orologio fino a cui ha vissuto; nasce all'ora di adesso. `in_conta` (D470): il PG conta per la frontiera. Solo `app/presenti.py` (e `app/tempo.py` per PNG ed esemplari) la scrive.
- **`tocco_tempo`** `(id AUTOINCREMENT, pg_id FK characters ON DELETE CASCADE, su_pg_id FK characters NULL, su_npc_id FK npcs NULL, su_creatura_id FK creatura_istanza NULL, su_oggetto_id FK oggetto_istanza NULL, su_regno_id FK regno NULL, su_possedimento_id FK possedimento NULL, ora, modo)`, tutte ON DELETE CASCADE; CHECK `entita`: esattamente una entità; `ora ≥ 0`. Che cosa un PG ha toccato e al più avanti di quale suo presente (D473). Revisione `0109` (D481): il luogo (`su_possedimento_id`, indice) e `modo` ∈ {`tocco`, `lettura`} (CHECK `modo`, predefinito `tocco`): è anche il registro minimo delle osservazioni.
- **`contatto_tempo`** `(id AUTOINCREMENT, pg_id FK characters ON DELETE CASCADE, presente, altro_pg_id FK characters ON DELETE CASCADE, presente_altro, su_* come sopra, sessione NULL, at, scelta NULL, fascia NULL, status_istanza_id FK status_istanza NULL SET NULL, nota, decisa_at NULL, decisa_da FK users NULL SET NULL, modo)`: un avviso di contatto (D473; revisione `0109`, D481: anche su un luogo, e `modo` «lettura» se chi è indietro ha solo guardato). CHECK `scelta` ∈ {canone, paradosso, backlash}; `fascia` c'è se e solo se la scelta è `backlash`.
- **`evento_partecipante`** `(id AUTOINCREMENT, innesco_id FK innesco ON DELETE CASCADE, pg_id FK characters ON DELETE CASCADE)`, `UNIQUE(innesco_id, pg_id)`: chi partecipa a un evento (D474).
- **Dati**: la regola `tempo_scarto_massimo_giorni` (D471, seme 0 = solo il Master ferma) e lo status «Fermo nel tempo» (flag `fermo_nel_tempo`, `non_dissolvibile`; neutro, perenne).

### 4.7e Dopo il blocco 3 e il blocco 4 (D475–D484, revisione `0109`)
- **`voce_etichetta`** `(voce_id FK voce ON DELETE CASCADE, etichetta_id FK voce ON DELETE CASCADE)`, chiave primaria la coppia, indice su `etichetta_id`: **le etichette che una voce porta** (D477): una specie, una razza, uno status (con i suoi derivati). Un bersaglio porta quelle della sua specie o razza e degli status che ha addosso. Solo `app/etichette.py` la scrive.
- `modificatore`: il bersaglio `rigenerazione` (D476) e `contro_etichetta_id` (D477), §3.8.
- `dio.dominio_id` di nuovo NOT NULL (D475); `tocco_tempo` e `contatto_tempo` con il luogo e il modo (D481), §4.7d.
- **Dati**: l'etichetta «Non-morto» portata dal Custode d'ossa; le passive «Vesti di Stoffa» (`rigenerazione MP somma 3`) e «Mazza Benedetta» (`derivata moltFis aumenta 10 contro Non-morto`), concesse dai due oggetti mentre sono indossati. Le scrive `semina` della revisione, che il seed dei DB nuovi chiama.

### 4.7b Le letture del grado (D10, D62, D100)
Funzioni separate, senza scorciatoie:
- `grado_nodo(istanza)`: il grado di quella sola istanza. Serve a chiudere il suo ciclo;
- `grado_abilita(istanza)`: **il grado dell'abilità** (D100, che sostituisce la somma di D62). È il grado del nodo padroneggiato, cioè la somma dei gradi dei percorsi fusi in lui; se non c'è un nodo vale l'istanza più alta. Il numero è quello di prima. I rami non entrano. È il grado con cui l'abilità si usa, per ogni tipo. **Il livello concesso (D81) non entra nella somma**: il risultato è il più alto fra lui e il grado delle istanze del personaggio (scelta 1300);
- `grado_complessivo(radice)`: il grado dell'abilità di base più quello di ogni abilità che ne discende, a qualsiasi profondità. Si conta per definizione: una sintesi con due genitori entra una volta sola (D99);
- `padroneggiato(istanza)`: l'abilità ha almeno un'istanza al grado X della sua definizione.

**Il grado a cui si agisce (D88, D89).** `grado_abilita` è il grado a cui il personaggio agisce: quello qui sopra, **mai sotto il livello concesso** (una concessione non abbassa mai) e **mai sopra il grado usabile di un blocco**. `grado_complessivo` e `padroneggiato` non guardano i blocchi.

| Istanze e blocchi | `grado_abilita` |
|---|---|
| Spada II sua, Spada X concessa (prestito) | 10 |
| Spada VI sua, Spada IV concessa | 6 |
| Spada VIII sua, bloccata a III | 3 |
| Spada IV sua, bloccata a IX | 4 |
| Spada IV sua, Spada VII concessa, bloccata a II | 2 |

| Istanze possedute | `grado_abilita` di Spada | `grado_complessivo` |
|---|---|---|
| Spada IV, Spada III | 4 | 4 |
| Spada X, Spada: Iaido II, Spada V | 10 | 12 |
| Spada X, Spada: Iaido V, Spada X | 20 | 25 |
| Spada IV concessa, Spada I sua | 4 | 4 |
| Spada X concessa, Spada X sua | 10 | 10 |
| Spada X concessa, Spada X e Spada X sue | 20 | 20 |

Nessuna concede o vieta qualcosa: le usano le regole solo dove D10 lo dice (padronanza per combinare nodi).

### 4.8 Colonne nuove su tabelle esistenti
- `characters.razza_id FK razza NULL`. **Fatto** (passo 11). Il testo originale (`profile.razza`) è stato tolto con D107 (revisione `0031`).
- La classe non diventa una colonna: va in `pg_classe` (D18). **Fatto** (passo 11). Il testo `characters.classe` è stato tolto con D107 (revisione `0031`).
- `npcs.razza_id FK razza NULL`. **Fatto** (passo 11). Il testo `npcs.race` è stato tolto con D107 (revisione `0031`).

### 4.9 Cosa si contrae alla fine (solo dopo conferma, D5)
**Fatto con D107** (revisione `0031`, [D107.md](archivio/D107.md)). Tolte: `characters.stats`, `resources`, `titles`, `skills`, `active_skills`, `talents`, `classe`; `npcs.race`; la chiave `razza` di `characters.profile`. Nulla è stato convertito (D59): i dati di prima restano solo nella copia del database fatta prima della migrazione.

`npcs.scheda` non contiene abilità né status: lì non c'era nulla da contrarre.

**Oggetti (revisione `0049`, D161, D59).** Tolte `characters.inventory`, `item_bonus`, `equip` (i valori scritti a mano dal Master), `corone` e `scellini`. Nulla si converte: gli inventari si azzerano. `classe.equip_iniziale` si toglie con la revisione `0050`, dopo averlo convertito in definizioni e concessioni di oggetti (D170).

**Aggiunta (revisione `0035`).** Tolta anche `pg_statistica.titoli`, il numero che la colonna «Titoli» aveva prima del passo 9 (nel programma era `titoli_vecchi`). Stesso principio di D107: scelte 2225–2228.

### 4.10 Le revisioni dalla `0031` alla `0051`

| Revisione | Decisione | Che cosa fa | Tornando indietro |
|---|---|---|---|
| `0031_contrazione_dati_vecchi` | D107 | Toglie `characters.classe`, `stats`, `resources`, `titles`, `skills`, `active_skills`, `talents`; `npcs.race`; la chiave `razza` del profilo. | Le colonne tornano vuote. I dati no. |
| `0032_d112_fondamenta` | D112, pacchetto A | Solo aggiunte: `abilita.vale_usando_id`; `particolarita.abilita_id`; `pg_abilita.particolarita_id`; `modificatore.status_id`; i bersagli `costo` e `intensita_status`. | Le colonne spariscono. Si perdono le condizioni d'uso e le righe con i due bersagli nuovi. |
| `0033_d112_status_come_fonte` | D112, pacchetto C | Solo dati, più una colonna tolta: comportamenti e modificatori degli status passano su abilità passive concesse in modo vincolato; toglie `status.mech`. | `status.mech` torna vuota; comportamenti e righe tornano sugli status. Passive e concessioni restano nel catalogo. |
| `0034_d112_specializzazione_fonte` | D112, pacchetto B | Converte le specializzazioni di prima; poi il vincolo `ck_particolarita_abilita`; toglie `modificatore.particolarita_id` (e `voce_id` diventa obbligatorio) e la tabella `status_istanza_specializzazione`. | Colonna e tabella tornano, vuote. Le specializzazioni restano convertite. |
| `0035_contrazione_titoli_scritti` | D107, aggiunta | Toglie `pg_statistica.titoli`. | La colonna torna a 0 su ogni riga. I numeri no. |
| `0036_d113_status_in_proprio` | D113, pacchetto A | `voce` con `AUTOINCREMENT`. Solo dati: comportamenti e righe che la `0033` aveva messo su passive tornano sugli status; le passive e le concessioni della `0033` mai modificate e senza uso si cancellano (nel dubbio restano, e il registro lo dice). | Si riesegue la trasformazione della `0033`: le passive rinascono con id nuovi. `voce` resta `AUTOINCREMENT`. |
| `0037_effetti_e_contributo` | D113, pacchetto B | Toglie `modificatore.fonte` e il suo vincolo; bersaglio nuovo `contributo`; `modificatore` con `AUTOINCREMENT`. Nessun dato cambia. | `fonte` torna, calcolata da chi porta la riga (`attiva` per uno status). Si perdono le righe `contributo`. |
| `0038_d113_statistiche_fonte` | D113, pacchetto C | Tabelle `fonte_statistica` e `dono_statistica`; converte in righe le passive che erano soltanto bonus fissi a statistiche (sui dati veri nessuna). | Ogni fonte con righe torna a concedere una passiva che le porta. Si perde un dono che la passiva non rappresenta. |
| `0039_d113_re_dei_giochi_alla_scadenza` | D113, pacchetto D fase 2 | Colonne `status.alla_scadenza_status_id`, `alla_scadenza_secondi` (CHECK `ck_status_alla_scadenza`). Dati, trovati per struttura: «Re dei Giochi» dà Fortuna +10 e agisce sul `contributo` della Fortuna; «All In» pure, e alla scadenza applica lo status nuovo «Sfortuna». | I dati tornano come li scriveva il seed di prima; «Sfortuna» si cancella se nulla la indica. Si perde ogni «alla scadenza applica». |
| `0040_d120_effetto_aggiunto` | D120 | Tabelle `aggiunta_status` e `status_istanza_aggiunta`. | Le tabelle si tolgono con le loro righe. |
| `0041_d121_dato_comportamento` | D121 | Tabella `abilita_dato`; il registro elenca le abilità con un comportamento senza il suo dato (sui dati veri nessuna). | La tabella si toglie; i comportamenti tornano a valere per ogni tipo (scelta 2413). |
| `0042_d122_regola_di_ramo` | D122 | `status_genitore`, `eccezione_status`; su `status` `unibile`, `priorita`, `eccezione_priorita`; `status_istanza.eccezione_priorita`; `status_combinazione.risultato_id` può essere vuoto. Ogni categoria diventa un albero (capostipite con `unibile` = no), poi toglie `status.categoria`. Elenca le meccaniche che usano ancora `trasforma`. | `categoria` torna, `forma` su ogni capostipite con `unibile` = no; colonne e tabelle nuove si tolgono; una combinazione con il risultato vuoto si toglie. |
| `0043_d124_d126_origine_e_gruppo` | D124, D125, D126 | Su `status_istanza` `finche_origine` (CHECK con `durata_s` vuoto), `usata_da_npc_id`, `usata_da_creatura_id`; su `status` `durata_suggerita_origine`; tabelle `gruppo` e `gruppo_membro`. Dati: «Gruppo di Alba Chiara» con tutti i PG, se non c'è un gruppo. | Colonne e tabelle si tolgono (il registro dice quante righe); un'istanza «finché l'origine lo mantiene» diventa perenne. |
| `0044_d127_danno_con_tipo` | D127, D128 | Solo dati, nessuna colonna: lo status di base del danno riflesso (la prima definizione senza genitore con `riflesso`; sui dati veri «Spine») senza un tipo riceve il tipo di partenza `fisico`. Il registro elenca gli altri status e le passive che infliggono danno senza tipo (sui dati veri nessuno). Scritta con `down_revision = '0042'`: all'unione `'0043'`. | Il tipo di partenza si toglie, se è ancora quello scritto dalla revisione. |
| `0045_d131_alla_scadenza_applicazione` | D131 | Tabella `status_alla_scadenza` (§3.6d): «alla scadenza applica» è un'applicazione di status completa. Ogni coppia delle colonne della `0039` diventa una riga con quella durata in secondi e i campi vuoti (uno stack, intensità 0, probabilità 100%); poi le colonne e `ck_status_alla_scadenza` si tolgono. Sui dati veri: «All In» → «Sfortuna» per 86400 secondi, invariato. | Le colonne tornano con le righe in secondi; si perdono (il registro lo dice) le righe perenni, «finché l'origine lo mantiene» o senza durata, e stack, intensità e probabilità diversi da quelli vuoti. |
| `0046_d137_devozione` | D137 | Tabella `devozione` (§4.5c): un PG o un PNG devoto di un dio, una volta per coppia. Nessun dato si converte: nei dati veri non c'è nessuna devozione e nessun dio concede ancora nulla. | La tabella si toglie; le devozioni si perdono (il registro dice quante). Le righe di `concessione` e `fonte_statistica` scritte su un dio restano, e il programma di prima non le legge. |
| `0047_d152_domini_albero` | D152 | Colonna `dominio.genitore_id`; `dio.dominio_id` obbligatorio e unico. Dati, dei per chiave: un dominio condiviso resta al dio originario, gli altri dei ne ricevono uno loro derivato da quello (Solaria «Sole», Verdania «Natura», Ferrum «Forgia» da Luce; Morteus «Morte», Tempestus «Tempesta», Venenum «Sussurro» da Ombra; «Dominio di <nome>» per gli altri); un dio senza dominio ne riceve uno derivato da quello di Luxor. Le meccaniche non cambiano. | L'indice torna non unico e il dominio facoltativo; si toglie `genitore_id` e si perde la derivazione (il registro dice quali): i domini derivati restano domini a sé con gli stessi id. |
| `0048_d155_d158_dei` | D155 (D156–D158 senza schema) | Toglie `dio.originario`: è originario il dio il cui dominio non ha genitore. Nessun dato si converte; se il flag non coincide con l'albero lo dice il registro, e vale l'albero. | La colonna torna, vera per il dio il cui dominio non ha genitore. Nessun dato si perde. |
| `0049_oggetti_fondamenta` | D159–D163, D168, D169; D161, D59 | `voce.tipo` accetta `categoria_oggetto` e `oggetto`; tabelle `categoria_oggetto`, `categoria_oggetto_genitore`, `oggetto`, `oggetto_categoria`, `oggetto_slot`, `oggetto_requisito`, `oggetto_istanza` (§4.6d). Seed: la tassonomia dell'autore e le monete Corona e Scellino (solo sul catalogo vuoto). Toglie `characters.inventory`, `item_bonus`, `equip`, `corone`, `scellini` senza convertire nulla; il registro dice quante schede avevano qualcosa (sui dati veri: inventario su 4, corone su 4, scellini su 1). | Le colonne tornano vuote (monete a 0), NOT NULL e senza predefinito; le tabelle si tolgono con le istanze (il registro dice quante) e con le voci dei due tipi. |
| `0050_oggetti_comportamenti` | D163–D166, D170 | `concessione.vale_se` e `fonte_statistica.vale_se` (D164: «indossato» o «posseduto», CHECK); `oggetto.uso_id` (FK `abilita`, indice), `uso_consuma`, `uso_vale_se` con i CHECK (D166). Converte `classe.equip_iniziale` in definizioni del catalogo (nome, descrizione, slot, categoria, requisiti, peso; bonus e danno base no, il registro li elenca) e concessioni di oggetti non vincolate, poi toglie la colonna. Idempotente. Sui dati veri: 4 classi, 12 definizioni, 12 concessioni. | `equip_iniziale` torna con gli oggetti che ogni classe concede (i dati di prima per il seed); si tolgono le concessioni di o da oggetti e le statistiche degli oggetti (registro); le definizioni restano; le colonne nuove si tolgono. |
| `0051_oggetti_uso_grado` | D174 | `oggetto.uso_grado` (il grado a cui l'oggetto esegue il suo uso; vuoto = 1) con il CHECK `ck_oggetto_uso_grado`. Idempotente. D171 (il parametro dell'armatura), D172, D173, D177 e D180 non cambiano lo schema. Sui dati veri: nessun oggetto con un uso, nessun `somma` sulle derivate dell'armatura da convertire. | La colonna si toglie: gli usi tornano al grado 1. Il registro dice quanti oggetti avevano un grado diverso da 1 e quanti hanno come uso un'abilità che non è un'attiva (restano). |

Prima di ogni migrazione il programma copia il database accanto all'originale (`…-pre-00NN.db`).

---

## 5. Fuori da questa proposta

Sono entità anche queste, ma propongo di farle dopo, ciascuna con il suo schema: ~~**oggetti** (`inventory`)~~ (fatti dal pacchetto A, revisione `0049`, §4.6d), ~~**famigli** (`pets`)~~ (esemplari legati, revisione `0074`, §4.6b), ~~**maledizioni** (`curses`)~~ (status del ramo «Maledizione», revisione `0073`, §3.6), **missioni**, **reputazione**, **regni**. Dei talenti si migra ora solo l'esistente (D18); punti talento, mercato, evoluzione e class up sono contratto, non codice. Fino ad allora restano JSON e nessuna funzione nuova si appoggia ai loro nomi.

---

## 6. Domande aperte

### Chiuse

A1–A22 hanno avuto risposta o sono diventate scelte tecniche: D10–D31 e "Scelte tecniche" in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md). Per D31 qui restano solo regole del gioco. L'ordine di rilascio per dipendenze è nella §8.

Nessuna domanda aperta: A23 (Grado VII per gli incantesimi combinati) è chiusa in D30. Lo schema attende l'approvazione dell'autore.

---

## 7. Punti che leggono il grado di una sfera (D10, deciso in D30)

`sphere_grade` è chiamata in **un solo punto**, `rules.sphere_reqs`. Da lì il risultato arriva in quattro posti. Oggi il grado si trova cercando "knowledge" nel tipo e il nome della sfera, quindi per Eric (tipo "Sfera della magia") vale sempre 0.

Attenzione: `sphere_reqs` applica **due soglie** che contraddicono D3 e D10 ("nessuna soglia decide da sola", `grado_richiesto` NULL):
- **posseduta** se il grado è ≥ I, oppure ≥ VII (`COMBO_GRADE`) per gli incantesimi combinati;
- **overcast** se il grado è sotto il livello di lancio.

| # | Dove | Cosa fa oggi con il grado | Lettura proposta | Cosa propongo per la soglia |
|---|---|---|---|---|
| 1 | `forge._spell_state` (`forge.py:726`), Forgia → nuovo incantesimo | Calcola "mancante" e "overcast" per ogni sfera; l'overcast automatico aggiunge +2 al backlash. | **Grado di un nodo**: quello del paradigma scelto per la sfera (radice o ramo), o la somma dei nodi combinati se ciascuno è a X. | Il grado e il confronto con il livello di lancio sono solo informazione. **L'overcast resta automatico**, ma si calcola al lancio sul nodo scelto, non qui; il Master può toglierlo o cambiarlo dopo il lancio (D30). |
| 2 | `forge.spell_check` (`forge.py:765`), passo di assegnazione | Blocca l'assegnazione dell'incantesimo al PG se manca una sfera, salvo "forza". | Nessuna: il blocco va tolto. | Togliere il blocco e l'opzione "forza". Resta un avviso: "non ha ancora studiato Aqua". |
| 3 | `forge` → assegnazione dalla Forgia a un PG (`forge.py:1072`) | Aggiunge l'avviso "non possiede Vis Grado I". | **Grado complessivo** della radice, solo come informazione: "Vis: complessivo 22, radice X". | Avviso informativo, nessun effetto. |
| 4 | `routers/incanti.py:114` (scheda dell'incantesimo per la richiesta) e `frontend/src/forge/wizardsMagic.tsx:131` (chip verde/giallo/rosso) | Riportano "mancante" e "overcast" come problemi. | La stessa del punto 1. | "Mancante" sparisce. Il chip mostra il grado e il confronto con il livello di lancio, come informazione (D30). |

La regola "combinazione = Grado VII in ogni sfera" (`COMBO_GRADE`) sparisce come requisito: sotto il livello di lancio un incantesimo combinato conta come overcast, come ogni altro (D30, A23).

**Fatto al passo 7c**, con la colonna «Cosa propongo per la soglia» applicata com'è. `sphere_grade` e `COMBO_GRADE` non esistono più. Il grado in una sfera si legge dall'istanza della skill che ne è la conoscenza (`uso.gradi_sfere`), e l'overcast si calcola al lancio in `uso.paradigma`.

**Dopo D62–D64.** Tre precisazioni, tutte in `uso.paradigma`:
- **Il grado di un nodo è quello della sua abilità** (`grado_abilita`): con più istanze della conoscenza di una sfera, la somma di quelle a X, altrimenti la più alta. Vale per il punto 1 e per l'overcast.
- **Il grado nella sfera è anche una grandezza delle formule** (D63). Una formula di un incantesimo può citarlo come moltiplicatore o come scala, indicando la sfera per id. Il valore è quello del paradigma scelto al lancio. Chi non lo cita non lo sente: nessun effetto implicito. L'overcast non cambia.
- **I nodi fra cui si sceglie** sono la conoscenza della sfera e le sue specializzazioni (D64). Il nodo proposto all'apertura è la radice; se il personaggio la sta riapprendendo, la sua istanza più recente.

---

## 8. Ordine di rilascio per dipendenze (D14)

Ogni passo è un merge, con i suoi tre tempi (espandi, trasforma, contrai) e i suoi test. Nessun passo usa qualcosa che un passo precedente non ha già portato.

| Passo | Contenuto | Ha bisogno di |
|---|---|---|
| 0 | Rimozione dell'import Excel (D7), con i test sostitutivi scritti prima | — |
| 0b | **PATCH completo del Master che conserva gli id** (D35): vedi sotto | — |
| 0c | **Visibilità delle quest per id** (D35): vedi sotto | — |
| 1 | Alembic, revisione iniziale + `stamp`, FK attive, verificatore di integrità; `voce`, `voce_alias`, `voce_flag` | — |
| 2 | Richieste di decisione: colonne nuove di `tickets`, servizio che esegue gli esiti con i tre esiti (ancora senza tipi attivi) | 1 |
| 3 | `statistica`, `pg_statistica` (la colonna `titoli` resta salvata fino al passo 9) | 1 |
| 4 | `contesto`, `avanza_tempo` con il registro delle reazioni; `formula`, `risorsa`, `risorsa_rigenerazione`, `pg_risorsa`; HP/MP/SP/KI come dati; reazione "rigenerazione" | 3 |
| 5 | `sfera`, `dio` | 1 |
| 6 | `status`, `status_istanza` (durate in secondi), `status_combinazione`; reazione "durata degli status"; richiesta `combinazione_status`; `creatura` e `creatura_istanza` usate dallo scontro per id, PV e status (scelta tecnica 14) | 2, 3, 4 |
| 7 | `abilita` (con `dio_id` e potenza dei miracoli), `incantesimo_sfera`, `pg_abilita`, `particolarita`, `uso_abilita`, `uso_nodo`, `roll_nodo`; richieste `evoluzione`, `variante`, `specializzazione`, `miracolo`; le tre letture del grado (§7) | 2, 4, 5, 6 |
| 8 | `modificatore` con la funzione unica di calcolo (D17), comprese le specializzazioni come fonte (D33) | 3, 4, 6, 7 |
| 9 | `concessione`, `titolo`, `pg_titolo`; colonna `titoli` calcolata; "Re dei Giochi" e "All In" | 7, 8 |
| 10 | `talento`, `pg_talento` (solo l'esistente, dopo l'elenco deciso dall'autore) | 9 |
| 11 | `classe` (albero e rarità), `pg_classe`, `razza`, `characters.razza_id`; richiesta `voce_catalogo` | 2, 8, 9 |

### Passo 0b — PATCH completo del Master (D35)
Oggi `PATCH /api/characters/{id}` (`routers/characters.py:148`) **sostituisce per intero** ogni lista inviata: titoli, skill, skill attive, talenti, inventario, famigli, maledizioni, missioni, reputazione. Solo gli oggetti dell'inventario hanno un id, e un oggetto inviato senza id ne riceve uno nuovo (`rules.ensure_item_ids`): così perde il suo.
- Un elemento che esisteva **conserva sempre il suo id**: il server non ne assegna uno nuovo a un elemento esistente e rifiuta un PATCH che manda un elemento esistente senza id.
- Ogni elemento di una lista riceve un id stabile, anche dove oggi manca. Togliere un elemento è un'azione esplicita, non l'effetto collaterale di una lista più corta.
- Un test verifica che modificare un solo campo di un oggetto lasci invariati gli id di tutti gli altri elementi.
- Man mano che le entità migrano (passi 3–11), quelle liste escono dal PATCH e si modificano elemento per elemento.

### Passo 0c — Visibilità delle quest (D35)
Oggi un giocatore vede una quest della campagna se il nome di un suo PG compare nel testo del campo `who` (`routers/journal.py:216`): "Eric, Connor" contiene "Eric". Un PG chiamato "Al" vedrebbe ogni quest con "Al" dentro una parola.
- `who` diventa un elenco di id di PG. La visibilità si decide per id.
- Le quest di oggi sono tre ("Il Wyrm che non brucia": Kelvin; "Taglia su Dante": Dante; "Ambasceria a Qadesh": Eric, Connor). Le converto mostrandoti il risultato da approvare, oppure le riassegni tu (§8b).

### 8b. Dati dei personaggi: cosa trasformo e cosa ricrei tu

Le schede verranno rigenerate dalle entità (D21). Per ogni passo indico i dati dei PG che oggi esistono e cosa propongo. **T** = li trasformo io, in modo meccanico e senza scelte; **R** = li ricrei tu dall'interfaccia, quando l'editor di quel passo è pronto. Nei passi R non serve nessun file di mappatura: la decisione la prendi tu ricreando. Finché non hai ricreato, il dato vecchio resta leggibile (non si contrae prima). **Superato da D107**: i dati vecchi dei passi 7, 9, 10 e 11 sono stati tolti senza aspettare; restano nella copia del database di prima.

| Passo | Dati dei PG oggi | Proposta | Perché |
|---|---|---|---|
| 0c | Campo `who` delle 3 quest | **T** con conferma | Tre righe, nomi identici ai PG. |
| 3 | Statistiche: colonne iniziale, creazione, investiti, level up, altro (8 PG) | **T** | Numeri che passano tali e quali. Le statistiche emergenti (FIN, AUT, CHA, WIS, SHA, KI, LCK) nascono come voci dal loro codice, identico nei dati. La colonna "titoli" non si trasforma (D21). |
| 4 | Risorse attuali (HP, MP, SP, KI di Corax) | **T** | Numeri; il KI segue la statistica KI che Corax ha già. |
| 5 | Nessuno (sfere e dei sono catalogo, dal seed) | — | |
| 6 | Status: nessuno salvato sui PG oggi (vivono solo negli scontri, tutti chiusi) | — | |
| 7 | Skill, skill attive, incantesimi, gradi, %, `evoluzioni[]`, sfere di Eric | **Nessuna** (D59: i dati verranno azzerati; un'abilità fuori dal catalogo non si usa). Prima era **R** | Ogni voce richiede una scelta: a quale definizione appartiene, accorpamenti ("Dardo Magico" / "Dardo Arcano"), rami ("Acqua: Flusso"), specializzazioni. Le meccaniche salvate sono quasi tutte vuote. |
| 9 | Titoli (bonus, rarità; titoli condivisi da Eric e Connor) | **R** | Creare il titolo con i suoi bonus è un atto da Master; i doppioni vanno decisi. Il "Re dei Giochi" di Dante lo assegni come titolo. |
| 10 | Talenti (Corax 8, Kelvin 8, Deniel 1) | **R** | Lo hai già deciso (D18): uno per uno. |
| 11 | Classe e razza (testo), comprese "Faro della Civiltà", "Domatore", "Monaco" | **R** | Scelta dal catalogo, con creazione al volo. |
| — | Inventario, famigli, maledizioni, reputazione, gilda, profilo, combattimento | Nessuna | Restano JSON: non sono in questa migrazione (§5). Dalla revisione `0071` (D333–D336) la reputazione è una riga per bersaglio (`reputazione`, con scale e fasce in `scala_reputazione` e `fascia_reputazione`) e la gilda un'appartenenza: [REGOLE/reputazione.md](REGOLE/reputazione.md), scelte 4220–4234. Dalla revisione `0073` (D340–D343) le maledizioni sono status del ramo «Maledizione» (§3.6): [REGOLE/maledizioni.md](REGOLE/maledizioni.md), scelte 4300–4310. Dalla revisione `0074` (D344–D350) i famigli sono esemplari legati (§4.6b): [REGOLE/famigli.md](REGOLE/famigli.md), scelte 4320–4339. |

Con questa proposta i file di mappatura previsti in D1, D3, D4 e D6 **non servono più**: restano solo il seed del catalogo (dal codice) e i dati T, tutti meccanici.


---

## 9. Potenza dei miracoli (D16): uso attuale e proposta

### Come si usa oggi la Fede
- **`rules.char_fede`** (`rules.py:1376`) cerca la statistica con codice `FED`/`FEDE` o nome "fede". Diventa la lettura per flag `fede`.
- **Forgia, `forge._miracle_state`** (`forge.py:848`):
  - confronta la Fede del PG con la "Fede richiesta" del wizard; il problema "Fede 120 su 300 richiesta" **blocca l'assegnazione** salvo "forza";
  - nello stesso punto `is_cleric(classe)` blocca chi "non è un chierico", riconoscendo la classe per nome;
  - anche il favore del dio sotto quello richiesto blocca;
  - `forge.py:893` restituisce questi valori al frontend.
- **Scontro, `scontri.divine_power`** (`routers/scontri.py:128-145`): calcola un moltiplicatore `(1 + Fede / 100) × moltiplicatore del favore`. Il motore (`engine.py:319-327`) lo applica a **ogni** valore numerico di **ogni** effetto del miracolo (danno, cura, scudo…). Se il favore è troppo basso il moltiplicatore è 0 e il dio "nega il miracolo".

Con D16 cambiano tutti e tre: niente requisito di Fede, niente blocco per classe "non chierico", favore fuori dalla formula (quindi niente "il dio nega il miracolo" automatico), niente moltiplicatore.

### Proposta: la potenza è una base di valore della `Mech`
Le formule numeriche della `Mech` hanno già una "base" (`fisso`, `pct_vita`, `pct_danno`…). Propongo una base nuova, **`potenza`**:
- un effetto con base `potenza` vale `pct% × (a + b × Fede)`, con `pct` = 100 se non indicato;
- `a` e `b` stanno sulla definizione del miracolo (una coppia per miracolo, come in D16);
- gli effetti con altre basi non dipendono dalla Fede.

**Miracolo con più effetti numerici.** Esempio, "Fiamma purificatrice": danno = 100% potenza, Bruciatura = 20% potenza a turno, cura agli alleati = 50% potenza. Ogni effetto sceglie quanta parte della potenza usa, e la Fede scala tutto in proporzione. Il seed Cura ha un solo effetto: cura = 100% potenza.

### Decisione (D27)
- Base `potenza` con percentuale per effetto, una coppia `a`, `b` per miracolo, solo nei miracoli.
- Nessun `moltMag`; valgono i modificatori di D17/D25 sulla potenza e quelli del bersaglio. Il favore esce dalla formula: al massimo è un `aumenta` deciso dal decisore.
- Conversione: valore principale `V` → `a = V`, `b = V / 100`, 100%; ogni altro valore `Vi` → `Vi / V`.

### Dove oggi la Fede scala qualcosa che non è danno o cura
Il moltiplicatore della Fede (`engine.amount`) si applica a cinque usi: danno, cura, scudo, risorsa ripristinata e **valore di uno status applicato** (`engine.py:670`). **Nessuna durata è scalata**: i turni sono numeri fissi della `Mech`, non formule.

Il caso che cambia è il valore di uno status, quando quel valore è un **conteggio**:
- "Azione extra" (+valore azioni principali) e "Reazione extra" (+valore reazioni): oggi, con Fede 200, un miracolo che dà 1 azione extra ne dà 3;
- con D27 i conteggi restano fissi, quindi ne darà 1.

Le percentuali degli status (Marchio, Potenziato, Resistente…) e i danni a turno (Veleno, Bruciatura) restano valori che possono usare la base `potenza`.

Nei dati non c'è oggi nessun miracolo con meccanica: 0 sui PG, 0 nella Forgia. La conversione vale per il modello della Forgia e per quelli che si creeranno.

### Com'è stato fatto (passo 7d)
- La base `potenza` è in `app/mech.py`; la formula in un punto solo, `rules.potenza_miracolo`; il motore la applica in `engine.potenza_effetto`.
- `scontri.divine_power`, il moltiplicatore in `engine.amount` e i controlli di `forge._miracle_state` non ci sono più.
- Un miracolo non accetta le basi «incantesimo» e «arma» né i moltiplicatori magico e fisico.
- Il favore: uno status con il modificatore `potenza_miracoli` aumenta o diminuisce la potenza in percentuale.
- La conversione dei modelli è `mech_templates.per_miracolo`, con un esempio in [PASSO7D.md](archivio/PASSO7D.md).

### Il grado moltiplica la potenza (D67)
- `potenza = (1 + c × (grado − 1)) × (a + b × Fede)`. `c` è `abilita.potenza_c`; vuoto vale 1; con 0 il grado non conta.
- Il grado è quello con cui il miracolo viene usato: `grado_abilita` (D62).
- La formula resta in un punto solo (`rules.potenza_esito`); i modificatori di D27 si applicano dopo il fattore del grado.
- «Cura» è di Luxor (D61), con `a = 50`, `b = 0,1`, `c = 1`.

---

## 10. Rarità (D18): confronto con `RARITY_SCALE`

| # | Decisa (D18) | `RARITY_SCALE` oggi (`rules.py:36`) | Differenza |
|---|---|---|---|
| 1 | Comune | Comune | — |
| 2 | **Non comune** | **Non Comune** | Maiuscola diversa. Nei dati ci sono 10 voci "Non Comune" fra titoli e oggetti. |
| 3 | Raro | Raro | — |
| 4 | Epico | Epico | — |
| 5 | Unico | Unico | — |
| 6 | Leggendario | Leggendario | — |
| 7 | Mitico | Mitico | — |
| 8 | Divino | Divino | — |

Altre differenze:
- **Manca una chiave stabile.** Oggi la rarità si riconosce dal nome mostrato; c'è solo `grade` (1–8) come ordine. D18 vuole una chiave distinta dal nome.
- **`RARITY_SCALE` porta dati di regole**: `weapon_base` (danno base delle armi) e `creature_mult` (1, 8, 27… cioè grado³). Sono regole, non parte del vocabolario.

Proposta:
- chiave stabile minuscola senza spazi: `comune`, `non_comune`, `raro`, `epico`, `unico`, `leggendario`, `mitico`, `divino`; l'ordine è la posizione;
- nome mostrato "Non comune" come in D18; la migrazione converte "Non Comune" nella chiave `non_comune`;
- `weapon_base` e `creature_mult` restano dati di regole indicizzati per chiave, fuori dal vocabolario.

**Com'è stato fatto (passo 9).** Come proposto: `rules.RARITA` (chiave e nome, in ordine), `rules.RARITA_REGOLE` (per chiave), `rules.rarita_chiave` come unico punto che riconosce un nome scritto prima. La chiave si salva in `titolo`, `concessione` e `creatura`, con un vincolo CHECK. I dati che non sono ancora entità (oggetti, missioni, incontri) tengono il nome (scelte 700–702).

**Dalla revisione `0101` (D413).** La scala è la tabella `rarita` (§3.7f), con i numeri di `weapon_base` e `creature_mult` (`arma_base_min`/`_max`, `molt_creatura`) e l'ultimo livello per cui è la rarità tipica di un'arma (`fino_al_livello`). Le costanti `rules.RARITA*` non ci sono più: `rules.scala_rarita()`, `rarita_chiavi()` e `rarita_vocabolario()` leggono il quadro della richiesta. `rules.rarita_chiave` resta il solo punto che riconosce un nome scritto prima.

---

## 11. Elenchi chiusi nello schema (D26, scelta tecnica 10)

Sono chiusi solo i vocabolari **da cui dipende il codice**: il motore o un servizio fa qualcosa di diverso per ciascun valore. Tutti i contenuti del mondo restano voci aperte: statistiche emergenti, risorse emergenti, **contesti**, sfere, dei, abilità, status, talenti, classi, razze, titoli, creature.

| Elenco | Valori | Perché è chiuso |
|---|---|---|
| `voce.tipo` | statistica, risorsa, contesto, sfera, dio, dominio, abilita, categoria_skill, status, talento, classe, razza, titolo, creatura, categoria_oggetto, oggetto | Ogni tipo ha la sua tabella; aggiungere un tipo è un cambio di schema. |
| Tipi di danno di sistema | fisico, magico, puro | Il motore li tratta in modo diverso (il puro ignora resistenze, difese e scudi; il fisico si blocca). Ogni altro tipo di danno è una voce del catalogo (D41). |
| `risorsa.aspetto` | barra, tacche | Il frontend disegna la risorsa in due modi (D43). |
| `status_istanza.veicolo` | mano, abilita, sistema | Come uno status è arrivato (D55): lo scrive il programma, in tre punti diversi. |
| Nomi dei flag (`voce_flag.flag`) | `fede`, `fortuna`, `turno_scontro`, i modificatori degli status di oggi (`salta_turno`, `rivelato`…; non più `potenza_miracoli`, che dal passo 8 è una riga di `modificatore`), `termina_con_scontro`, `persiste_alla_morte`, `malus_morte`, `bonus_morte`, `riposo`, `rimosso_dal_riposo`, `incantatore` (su un'abilità passiva, D83; `scelta_creazione` non è più un flag) | Ogni flag corrisponde a un comportamento scritto nel motore. Un flag senza codice non farebbe nulla. |
| `voce.sottotipo` delle abilità | incantesimo, miracolo, skill, passiva, attiva | Regole diverse per tipo: varianti (D1), potenza e dio (D16), cicli. |
| Rarità | 8 livelli, chiave stabile (§10) | Deciso in D18. |
| Slot (`oggetto_slot.slot`) | testa, collo, spalle, mantello, torso, polsi, mani, cintura, gambe, piedi, anello1, anello2, ninnolo1, ninnolo2, manoPrincipale, manoSecondaria | D6, D9: vocabolario chiuso del motore. Nome e lato del manichino in `rules.SLOTS`; un test confronta le chiavi con `models._SLOT`. |
| `tickets.decisione_tipo` | combinazione_status, evoluzione, variante, specializzazione, voce_catalogo, miracolo; previsto class_up | Ogni tipo ha il suo schema di contenuto e il suo esecutore dell'esito (D13). |
| `autore_tipo`, forme di `esito`, stati | giocatore/master/sistema/modello; accettata/accettata_modificata/rifiutata; stati di oggi | Contratto delle richieste (D13, D16, D24). |
| `modificatore.tipo`, `bersaglio_tipo` | imposta/somma/aumenta; statistica/derivata/risorsa_max/potenza/usi_ricarica/costo/intensita_status/contributo | Ordine di calcolo di D17 e D25. ~~`fonte` passiva/attiva~~: tolta dalla revisione `0037` (D113 §2). |
| Parametri del `contributo` | fattore, divisore | D113 §5: entrano in ogni formula che legge la statistica. || Derivate e parametri dei modificatori | le derivate Python (`carico`, `evasione`, `bonusFortuna`…) e i parametri che la loro formula dichiara (`divisore`) | Sono formule scritte nel programma (D6): un modificatore le indica per chiave. L'elenco è `rules.DERIVATE`. |
| ~~`concessione.modo`~~ | ~~tratto, dotazione~~ | Tolto con D80: c'è `concessione.vincolata`, vero o falso. |
| `particolarita.tipo` | variante, specializzazione | Invarianti di D1, ridotti in D32. |
| `status.polarita` | buono, cattivo, neutro (D466) | Il motore la usa per dissolvi, ruba buff e cure. Resta un campo proprio (scelta tecnica 12). |
| Durata del turno | 6 secondi | Costante unica di D15. |
| `creatura.taglia` | Fragile, Normale, Robusta | Le taglie del motore (`rules.SIZES`, moltiplicatore della vita); D407, revisione `0100`. |

Restano nel codice, fuori dallo schema, due elenchi da togliere durante la migrazione:
- `rules.REGEN` e il suo doppione `engine.py:1305-1309` (15% e 25%): diventano i seed della §3.2;
- i nomi dei dei in `rules.GODS`: diventano il seed della tabella `dio`.

---

## 12. Cosa cambia al tavolo

Ogni differenza di comportamento rispetto a oggi, con la decisione da cui nasce. Tutto il resto resta com'è.

### Tempo, risorse e status
1. **Il tempo passa anche fuori dagli scontri.** Il Master sceglie chi, quanto e facendo cosa (riposo, meditazione…). Prima il tempo esisteva solo a turni in combattimento. (D15)
2. **Gli HP si rigenerano davvero fuori dal combattimento.** Oggi "VIT/10 al minuto" è solo mostrato e nessuno lo applica: quando il Master fa passare un'ora, il PG recupera. Lo stesso vale per il KI fuori combattimento e in meditazione. (D15)
3. **MP e SP si rigenerano a fine turno anche per PNG e creature**, se hanno quella risorsa. Oggi solo i PG. (D29)
4. **Gli status restano addosso dopo lo scontro.** Oggi spariscono quando lo scontro si chiude. Uno status di 3 turni che resta a metà continua a scadere quando il Master fa passare il tempo. (D4, D15)
5. **Uno status può arrivare dal Master in qualsiasi momento**, anche fuori combattimento, scegliendolo dal catalogo. (D4)
6. **Combinazioni di status come "Bagnato + Gelo → Congelato"**: il sistema le riconosce e propone la trasformazione al Master, che accetta o rifiuta. Oggi non esistono. La soglia (3 Gelo → Congelato) resta automatica. (D12)
7. **Non esistono più status inventati al volo**: ogni status è scelto dal catalogo. Chi vuole "Bagnato" lo crea prima nel catalogo. (D4)

### Magia e miracoli
8. **Si può avere un incantesimo senza conoscerne la sfera.** La Forgia non blocca più l'assegnazione, né chiede di "forzarla". (D30)
9. **Gli incantesimi combinati non richiedono più il Grado VII** in ogni sfera: sotto il livello di lancio contano come overcast. (D30)
10. **L'overcast si calcola al momento del lancio**, sul grado del nodo che il giocatore sceglie, non quando si assegna l'incantesimo. Il Master può toglierlo dopo. (D30)
11. **Quando usa un incantesimo o una skill, il giocatore dice con quale nodo lo fa** ("Vis" o "Vis: Fisica quantica"). Due nodi padroneggiati si possono combinare e i gradi si sommano. Vale anche per i bonus allegati ai tiri. (D10)
12. **Il grado di Eric nelle sue sfere smette di valere 0** (oggi il sistema non lo riconosce): tutto ciò che legge il grado, come l'overcast, cambia per lui. (D3)
13. **Miracoli: niente più requisito di Fede, niente blocco "non è un chierico", niente blocco per favore insufficiente.** (D16)
14. **La potenza di un miracolo è `a + b × Fede`**, decisa per ogni miracolo. Oggi la Fede moltiplica tutto per `1 + Fede/100`. Per i miracoli convertiti il risultato non cambia. (D16, D27)
15. **Il favore del dio non moltiplica più il miracolo e il dio non "nega" più in automatico**: il Master, se vuole, aggiunge un bonus o un malus alla potenza. (D27)
16. **"Azione extra" e "Reazione extra" date da un miracolo non crescono più con la Fede.** Oggi con Fede 200 un'azione extra ne diventa 3. (D27)
17. **I miracoli non hanno un costo predefinito in FEDE**: il costo, se c'è, si sceglie alla creazione. (D16)
18. **Un giocatore che crea un miracolo nella Forgia manda una richiesta**: il miracolo esiste solo quando il Master lo accetta, anche in forma modificata. (D16)

### Abilità, cicli e titoli
19. **Le passive nascono solo alla chiusura di un ciclo** (grado X, 10 se non indicato), le decide il Master e restano del personaggio. Varianti ed evoluzioni passano tutte da una richiesta. (D2, D11, D32)
20. **Le skill evolvono ad albero**: per aprire un secondo ramo il personaggio ricomincia il ciclo della skill madre. (D2)
21. **I bonus dei titoli si calcolano dai titoli posseduti.** Se oggi un valore non torna (la STR di Eric ha 213 nella colonna "titoli"), dopo la rigenerazione vale quello calcolato. (D21)
22. **Un titolo unico non si può dare a un secondo personaggio.** (D9)
23. **"Re dei Giochi" diventa un titolo**: il Bonus Fortuna di Dante sui tiri passa da LCK/100 a **LCK/50**, cioè raddoppia. Con "All In" attivo, per 10 turni, diventa LCK/1 su ogni prova; alla scadenza il Master riceve un avviso. (D9)
24. **I bonus in percentuale si sommano** (+20% e +30% = +50%) e un valore "impostato" da uno status vince su quello di una passiva. (D17, D25)
25. **I talenti non hanno effetti automatici**: restano descrizioni. Oggi nessun talento ha una meccanica salvata, quindi in pratica non cambia nulla. (D18)

### Personaggi, schede e campagna
26. **Le schede vengono rigenerate**: skill, titoli, talenti, classe e razza li ricrei tu dal catalogo (§8b).
27. **Un personaggio ha un elenco di classi acquisite**, ciascuna con il livello in cui l'ha ottenuta; la classe attuale è l'ultima. (D18)
28. **Le quest si vedono per personaggio assegnato, non per nome contenuto nel testo.** (D35)
29. **L'import da Excel non esiste più.** (D7)

### Rigenerazione esatta, ricariche e cariche (D36–D43, passo 6c-1)
I numeri sono quelli dei personaggi reali, misurati il 24/11/2026 su una copia del database. A schermo ogni valore resta un numero intero, come prima: cambia ciò che è salvato.

30. **La rigenerazione non si arrotonda più a ogni scatto.** (D38) Si calcola sul tempo trascorso e si salva con i decimali.
    - **HP fuori combattimento, in un'ora** (VIT/10 al minuto; prima ogni minuto era arrotondato):

      | PG | VIT | Prima | Adesso |
      |---|---|---|---|
      | Kelvin | 186 | 1.140 | 1.116 |
      | Eric | 534 | 3.180 | 3.204 |
      | Corax | 505 | 3.060 | 3.030 |
      | Deniel | 510 | 3.060 | 3.060 |
      | Connor | 896 | 5.400 | 5.376 |
      | Dante | 129 | 780 | 774 |
      | Kyle | 20 | 120 | 120 |
      | Lock | 12 | 60 | 72 |

    - **KI di Corax**: a fine turno 16,83 invece di 17 (in dieci turni 168,33 invece di 170); fuori combattimento in un'ora 2.020 invece di 2.040; in meditazione 101 al minuto, come prima.
    - **MP a fine turno** (15% del massimo): Kelvin 136,5 invece di 137; Eric 2.170,5 invece di 2.171; Corax 1.174,5 invece di 1.175; Deniel 187,5 invece di 188; Lock 85,5 invece di 86. Connor (309), Dante (216) e Kyle (30) non cambiano.
    - **SP a fine turno** (25% del massimo): Eric 857,5 invece di 858; Corax 1.591,25 invece di 1.591; Deniel 1.212,5 invece di 1.213; Connor 738,75 invece di 739; Dante 347,5 invece di 348; Kyle 43,75 invece di 44; Lock 42,5 invece di 43. Kelvin (840) non cambia.
    - **Chi ha poca VIT recupera davvero**: con VIT 4 un'ora dà 24 HP; prima 0, perché 0,4 al minuto si arrotondava a zero.
31. **Anche una frazione di minuto conta.** (D38) Prima 59 secondi fuori combattimento non davano nulla; adesso Kelvin recupera 18,29 HP. Sessanta minuti fatti passare uno per volta danno lo stesso risultato di un'ora tutta insieme.
32. **Una barra può mostrare un numero che non basta.** (D38) Con 99,6 KI la barra mostra 100, ma un costo di 100 non si può pagare: il confronto è sul valore esatto. *Risolto da D54 (punto 48): ora si legge 99.*
33. **Statistica e risorsa KI vanno insieme.** (D37) Dare la risorsa KI a un personaggio gli dà anche la statistica KI (a zero), e viceversa; togliendone una si toglie l'altra. Vale per ogni risorsa che segue una statistica.
34. **Il tempo consuma le ricariche della plancia.** (D39) Quando il Master fa passare il tempo, in qualsiasi contesto, le ricariche a turni scalano e le abilità tornano pronte: «Dardo Magico» di Lock (1 turno) torna pronto dopo 6 secondi. Il risultato e il registro lo dicono.
35. **Chi resiste a un tipo di danno resiste anche ai suoi derivati.** (D41) Una resistenza al Veleno vale per il danno di un futuro «Veleno forte». Oggi non esiste nessuno status derivato: al tavolo non cambia nulla.
36. **Le cariche sono risorse.** (D43) Il modello 47 della Forgia, «Costo alternativo», non paga più con 3 stack di «Carica»: paga 30 MP, e chi lo usa sceglie la risorsa. Una risorsa può avere un massimo fisso, disperdersi nel tempo e mostrarsi a tacche.

### Un solo elenco di status (D42, D47–D54, passo 6c-2)
I numeri sono di Kelvin (HP massimi 2.890, VIT 186), misurati il 24/11/2026 su una copia del database.

37. **Veleni, emorragie, bruciature e rigenerazioni agiscono anche fuori dagli scontri.** (D48) Una volta per ogni turno di 6 secondi che passa, fino alla scadenza: 3 turni rimasti = 3 scatti. Prima lo status scadeva senza fare nulla.
    - Kelvin con «Veleno 25, 3 turni» e un'ora fuori combattimento: +1.116 HP di rigenerazione, −75 dal Veleno. Il registro dice «Passano 1 h (Fuori combattimento): HP +1.116, Veleno −75 HP, status terminati: Veleno».
    - Vale anche per la «Fine turno» della plancia: «Sanguinamento: −3 HP».
    - Il calcolo è quello di uno scontro: gli stack moltiplicano, resistenze e «Ferita grave» contano, **lo Scudo assorbe anche il danno a turno** (Sanguinamento 30 per due turni su uno Scudo da 40: lo scudo sparisce e Kelvin perde 20 HP).
    - A zero HP uno status non agisce più. Se gli HP arrivano a zero il registro scrive «HP a zero»: cosa succede lo decide il Master.
38. **Dividere il tempo non cambia il risultato, nemmeno con gli status.** (D38, D48) Kelvin a 1.445 HP con quel Veleno, dopo 18 secondi fuori combattimento, ha 1.375,58 HP: in una volta, in tre turni da 6, in pezzi da 5, 5 e 8 secondi, o un secondo per volta. Uguale partendo da 2.885 (vicino al massimo) e da 20 (arriva a zero).
39. **La plancia non ha più «Effetti attivi».** (D52) C'è un elenco solo, «Status addosso». Uno scudo è lo status Scudo con la sua intensità, un'emorragia è Sanguinamento. Il danno dato a mano consuma prima gli scudi, come prima.
40. **«Aggiungi effetto» è diventato «Applica status», e lo fa il Master.** (D52) Si sceglie dal catalogo, con durata e intensità. Un giocatore non può più scriversi un effetto a mano sulla plancia (DOMANDE_IN_SOSPESO, passo 6c-2).
41. **Un'abilità usata dalla scheda lascia status veri.** (D52) Prima creava «effetti» che lo scontro non vedeva. Adesso:
    - valgono nello scontro successivo, se non sono scaduti. Nel copione di prova Kelvin entra nello scontro con lo Scudo, la forma di lupo e il Salvavita lanciati prima dalla scheda, ed Eric con il Legame: lo scontro va diversamente (Kelvin lo chiude a 2.890 HP invece che a terra);
    - gli stack si sommano come in uno scontro: uno Scudo da 200 più una cura in eccesso di 5.000 sono un solo «Scudo ×2» da 5.200, non due righe;
    - lo Scudo addosso al bersaglio assorbe il colpo;
    - chi è stordito o silenziato non può usare l'abilità, nemmeno fuori dallo scontro: «Kelvin non può agire (Stordito)». Il Master fa passare il tempo o toglie lo status;
    - una combinazione riconosciuta apre la richiesta al Master.
42. **Uno status dato dal Master senza durata dura quanto suggerisce la sua definizione.** (D47) Stordito 1 turno, Veleno 3 turni, Scudo 3 turni… Prima restava finché non veniva tolto. Nella schermata la durata parte già da quel valore; «perenne» resta una scelta. L'elenco delle durate è in [PASSO6C2.md](archivio/PASSO6C2.md).
43. **Legame e Provocato finiscono quando lo scontro si chiude.** (D51) Gli altri status restano addosso, compresi quelli di controllo (D49). Il registro dello scontro lo dice: «Finiscono con lo scontro su Kelvin: Provocato».
44. **Chi muore perde gli status che ha addosso**, benefici compresi, tranne quelli segnati come «restano dopo la morte». (D50) Prima un PG rinasceva ancora avvelenato e con il suo Scudo.
45. **Il malus e il bonus della morte sono due status addosso al personaggio**: «Debolezza post-mortem» (1 ora) e «Slancio di rinascita» (30 minuti). (D50) Si vedono nell'elenco, scadono quando il Master fa passare il tempo, e una seconda morte li riporta alla durata piena. Non cambiano ancora i numeri: fino ai modificatori si applicano a mano, come prima. Chi muore a un livello protetto non li riceve.
46. **«Nuovo scontro» e «Riposo del gruppo» non toccano gli status.** (D50) Azzerano turno e ricariche; il riposo riporta le risorse al massimo. Per togliere gli status dopo uno scontro si fa passare il tempo.
47. **Il Master può dare uno status che il giocatore non vede.** (D53) Agisce comunque: il giocatore vede gli HP scendere e legge «−25 HP» nel registro, senza il nome. In uno scontro legge «Kelvin subisce 25 danni», non «Veleno su Kelvin». Il Master lo mostra o lo nasconde quando vuole.
48. **Il valore di una risorsa si legge per difetto.** (D54) Dopo una fine turno Kelvin ha 776,5 MP: prima si leggeva 777, adesso 776. Con 99,6 HP si legge 99, e un danno di 10 lascia scritto «HP 89». Chiude il punto 32: la barra non promette più di quello che c'è. Nei registri degli scontri molte righe «HP …» hanno un punto in meno di prima, a parità di valore.
49. **«Bagnato» è uno status del catalogo.** (D42) La regola «Bagnato + Gelo → Congelato» ora si può scrivere, e il Congelato che ne nasce dura un turno (D45).
50. **Prima di avviare uno scontro il Master vede gli status che i personaggi hanno già addosso**, con la durata che resta. (D52) Nulla si toglie da solo.

### Chi tocca gli status, il riposo, morire di nuovo (D55–D57, passo 6c-3)
I numeri sono di Kelvin (massimi: 2.890 HP, 910 MP, 3.360 SP), misurati il 25/11/2026 su una copia del database.

51. **«Riposo del gruppo» chiede quanto dura, e fa passare quel tempo.** (D56) Proposto: 8 ore. Prima riportava tutto al massimo in un colpo. Adesso per ogni PG passa il tempo «riposando»: le risorse si rigenerano con le regole del riposo, gli status scalano e scadono, veleni e cure a turno agiscono, le ricariche tornano pronte. Corregge il punto 46.
    - Con 8 ore il risultato è quello di prima: tutti al massimo (provato sugli 8 PG).
    - Con un'ora no. Kelvin a 100 HP, 0 MP e 0 SP, con un Veleno 25 da tre turni: recupera 361 HP, 114 MP e 420 SP (un ottavo del massimo) e il Veleno gliene toglie 83. Il registro: «Riposo di 1 h: HP +361, MP +114, SP +420, Veleno −83 HP, status terminati: Veleno».
52. **Il riposo non toglie gli status, a meno che lo dica lo status.** (D56) Un Marchio perenne resta. Uno Stordito di due ore, dopo un'ora di riposo, dura ancora un'ora. Un Veleno di tre turni fa i suoi tre scatti e finisce. Uno status creato con l'etichetta «tolto dal riposo» sparisce alla fine del riposo, anche se è perenne: oggi nessuno status del catalogo la ha.
53. **Le ricariche non si azzerano più con il riposo: scalano con il tempo.** Con 8 ore tornano tutte pronte. Con un riposo di un minuto una ricarica lunga resta.
54. **«Al massimo» sulla plancia del Master non è più un riposo.** È una correzione a mano: scrive i massimi di quel PG, il tempo non passa, non lascia una riga nel registro.
55. **Morire due volte nell'ora dà due volte il malus.** (D57) «Debolezza post-mortem ×2», e l'ora riparte dall'ultima morte per tutti e due gli stack. Il messaggio dice «−10% a tutte le statistiche (×2) per 1 ora». Prima la seconda morte lo rinnovava soltanto (punto 45). Il bonus EXP resta uno solo (DOMANDE_IN_SOSPESO). Finché non ci sono i modificatori (passo 8) i numeri non cambiano da soli: il −20% si applica a mano.
56. **Ogni status dice da dove viene.** (D55) Passando sopra a uno status sulla plancia si legge «Da «Tossina», usata da Kelvin», «Dato dal Master» oppure «Applicato dal programma». Prima non c'era scritto.
57. **Per i giocatori i permessi non cambiano** (D55): già non potevano dare, togliere o modificare uno status a mano. Possono farlo solo usando le abilità del proprio PG, anche su altri, e solo come dice la meccanica. Ora lo verificano dei test sul server.

### Il catalogo delle abilità (D59, D60, passo 7a)
Misurato il 25/11/2026 su una copia del database.

58. **In «Mondo» c'è una scheda nuova, «Abilità».** È il catalogo delle definizioni: incantesimi, miracoli, skill, passive e attive dei titoli. Il Master le elenca, le crea, le modifica e le archivia, e cura l'elenco delle categorie delle skill. All'inizio contiene dieci categorie e la conoscenza di ognuna delle dieci sfere. I giocatori non lo vedono.
59. **Ciò che crei nella Forgia finisce anche nel catalogo.** (D1) Salvando una skill, un incantesimo o un miracolo la Forgia aggiunge una riga: «…è nel catalogo delle abilità (Mondo → Abilità)», e nella libreria la voce ha l'etichetta «catalogo». Vale anche per una richiesta di incantesimo approvata.
60. **Due abilità dello stesso tipo non possono avere lo stesso nome.** (D34) Il wizard si ferma al passo del nome: «esiste già nel catalogo delle abilità». Per le skill era già così nella libreria; per incantesimi e miracoli prima era solo un avviso. Il nome resta occupato anche se togli la voce dalla libreria o archivi l'abilità. Un miracolo e un incantesimo con lo stesso nome vanno bene.
    - Fa eccezione la richiesta di incantesimo di un giocatore: se l'incantesimo c'è già, l'approvazione usa la definizione che c'è.
61. **Le abilità sulle schede restano com'erano.** (D59) Le 139 di oggi non sono entrate nel catalogo. Si vedono e si usano come prima, in scontro e da «Usa abilità». «Assegna a un PG» nella Forgia scrive ancora la copia sulla scheda.
    - Cambierà con i passi 7b (si assegna dal catalogo) e 7c (si usa solo ciò che viene dal catalogo).
62. **Nient'altro cambia.** Schede, Forgia, simulatore, uso delle abilità e scontri danno le stesse risposte di prima: 835.337 valori confrontati, nessuna differenza.

### Le abilità dei personaggi (D1, D2, D32, D59, passo 7b)
Misurato il 25/11/2026 su una copia del database.

63. **Sulla scheda di un PG c'è una sezione nuova, «Abilità».** Elenca le abilità del catalogo che il personaggio conosce, come un albero: ogni skill con i suoi rami sotto, e di ognuna grado, percentuale, cicli chiusi, varianti e specializzazioni. Passando sopra a una riga si legge il dettaglio; con un clic si apre. La vedono il Master e il proprietario. C'è anche sulla plancia di gioco, e per i PNG in Mondo → PNG.
64. **Il Master dà un'abilità scegliendola dal catalogo**, cercando per nome, tipo o categoria. La toglie, ne corregge grado, percentuale e cicli chiusi, apre un ramo, aggiunge una variante o una specializzazione. Il giocatore non può farlo.
65. **Due personaggi con la stessa abilità hanno la stessa definizione.** (D1) Se la cambi in Mondo → Abilità, cambia subito per tutti e due. Ciò che uno ha di suo sono solo grado, cicli, rami, varianti e specializzazioni.
66. **Un ramo sta sotto la sua skill.** (D2, D20) «Spada: Iaido» si può dare solo a chi conosce «Spada», e compare sotto di lei, con grado e cicli propri. Per togliere «Spada» il programma chiede conferma e toglie anche i rami.
67. **La specializzazione chiude il ciclo.** (D2, D11) Si può assegnare solo con l'abilità al grado X (10 se non indicato). Assegnandola, i cicli chiusi crescono di uno e l'abilità riparte dal grado I. Prima lo faceva «Definisci evoluzione» sulle abilità vecchie, che resta com'è fino al passo 7d.
68. **Una skill non ha varianti; la variante di un miracolo la concede solo il Master.** (D1) Una variante o una specializzazione può solo aggiungere effetti: se prova a cambiare costo, ricarica, durata o altro della base, viene rifiutata.
69. **«Assegna a un PG» nella Forgia dà l'abilità del catalogo.** Il messaggio è lo stesso («…Grado I · 0%»), ma l'abilità compare nella sezione «Abilità» e non più fra le skill della scheda. Vale anche per un incantesimo approvato da una richiesta.
    - **Fino al passo 7c un'abilità data così si vede ma non si usa**: scontri e «Usa abilità» leggono ancora solo le abilità vecchie. Prima di questo passo un'abilità assegnata dalla Forgia era subito usabile.
70. **Le abilità vecchie sono segnate «vecchie» e dalla scheda non si modificano più.** (D59) Le quattro sezioni si chiamano «Skill (vecchie)», «Skill attive (vecchie)», «Incantesimi (vecchi)», «Miracoli (vecchi)» e non hanno più il pulsante «Modifica». Si usano ancora come prima in scontro e da «Usa abilità», fino al passo 7c.
71. **Un'abilità vecchia con lo stesso nome non blocca più.** Prima la Forgia rifiutava di assegnare una skill se sulla scheda ce n'era una con quel nome, e una richiesta di incantesimo veniva respinta per lo stesso motivo. Ora conta solo se il personaggio conosce già quella abilità del catalogo.
72. **Un account che ha concesso varianti o specializzazioni non si può eliminare**: si disattiva.
73. **Nient'altro cambia.** Schede, Forgia, simulatore, uso delle abilità e scontri danno le stesse risposte di prima: 835.337 valori confrontati; la sola differenza è l'elenco nuovo, vuoto, sulle 22 schede lette.

### L'uso delle abilità (D2, D10, D30, D59, passo 7c)
Misurato il 25/11/2026 su una copia del database.

74. **Le abilità scritte sulle schede non si usano più.** (D59) In scontro e da «Usa abilità» compaiono solo quelle della sezione «Abilità». Le quattro sezioni «vecchie» restano leggibili. Kelvin, Eric, Corax, Kyle e Lock oggi non hanno abilità del catalogo: finché non gliele dai, in scontro hanno solo l'attacco base.
75. **Le abilità «solo testo» non esistono più.** Un'abilità senza meccanica si vede sulla scheda e non si usa. Prima pagava il costo e scriveva l'effetto nel registro.
76. **«Usa abilità» non offre più l'attacco base.**
77. **Quando usi un'abilità scegli con quale nodo la esegui.** (D10) Sotto l'abilità compare una riga per albero, con un chip per nodo. Per una skill parte da lei stessa; per un incantesimo dalla radice di ogni sua sfera.
78. **Due nodi padroneggiati si combinano e i gradi si sommano.** Toccando un nodo non padroneggiato prende il posto di quello scelto. Per una skill il grado scelto è quello con cui agisce: «Spada» X con «Spada: Iaido» X colpisce con grado 20.
79. **L'overcast compare al lancio.** (D30) Se il grado nella sfera del nodo scelto è sotto il livello di lancio, lo vedi prima di confermare e nel registro. Si lancia lo stesso.
80. **Il Master toglie l'overcast dopo il lancio**, dalla scheda: «Abilità» → l'incantesimo → «Usata N volte».
81. **Un incantesimo ha il suo livello di lancio nel catalogo.** Quelli creati dalla Forgia lo hanno già; per gli altri lo scrivi in Mondo → Abilità. Senza, non c'è overcast.
82. **La Forgia non blocca più un incantesimo per le sfere e non chiede di forzare.** (D30) Mostra il grado e il livello di lancio, e avvisa: «non ha ancora studiato Aqua».
83. **Il grado nelle sfere viene dalla sezione «Abilità».** (D3) Conta la conoscenza della sfera che il personaggio ha lì. Le skill con il nome della sfera scritte sulle schede non contano più.
84. **Gli incantesimi combinati non richiedono più il Grado VII.** (D30)
85. **A un tiro alleghi le abilità della sezione «Abilità».** Le skill delle schede non compaiono più fra gli allegati. Titoli, talenti e Fortuna restano com'erano.
86. **Ogni uso resta scritto.** Il Master lo legge dalla scheda: quando, con quale nodo, con che grado, con che esito.
87. **Uno status dice da quale abilità viene anche se la rinomini.** Se togli l'abilità al personaggio resta «da un'abilità».
88. **Un'abilità citata dentro un'altra deve esistere nel catalogo.** L'editor rifiuta «dopo Palla di Fuoco» se «Palla di Fuoco» non c'è.
89. **I numeri non cambiano.** Stesse meccaniche, stessi risultati: 115.058 valori confrontati fra il programma di prima e quello nuovo. Le 162 differenze sono tutte nella forma (l'id al posto del nome, i campi nuovi).

### Gli editor del catalogo
Misurato il 25/11/2026 su una copia del database. Dettagli in [EDITOR_CATALOGO.md](EDITOR_CATALOGO.md).

300. **In «Mondo» c'è una scheda nuova, «Catalogo».** Cinque sezioni: Statistiche, Risorse, Magia, Status, Bestiario. In ognuna il Master elenca, crea, modifica, archivia e riporta nel catalogo. La vede solo il Master.
301. **Nell'editor delle meccaniche lo status si sceglie da un elenco.** (D4) Non si può più scriverne uno nuovo lì: si crea prima in Mondo → Catalogo → Status. Se una meccanica arriva con uno status che non c'è, la Forgia si ferma al passo Meccanica: «…non è uno status del catalogo».
    - Le abilità già sulle schede non cambiano. Nei dati di oggi nessuna usa uno status fuori catalogo.
302. **Puoi creare una risorsa e darla a chi vuoi.** (D9, D43) Una barra come il KI o un contatore a tacche, con il massimo che decidi (anche un numero fisso) e una rigenerazione per ogni contesto, anche negativa. Dalla stessa pagina la assegni ai PG: compare sulla loro scheda al massimo.
303. **Formule e rigenerazioni si cambiano senza toccare il programma.** (D26) Cambiare «100 + VIT×15» cambia subito il massimo di Vita di tutti. I valori di partenza sono quelli di prima.
304. **Quale contesto vale a fine turno e quale per il riposo lo decidi tu.** (D15, D56) Anche la durata proposta del riposo. Se archivi il contesto del riposo, «Riposa» risponde che non c'è finché non ne scegli un altro.
305. **Una sfera nuova è subito usabile.** (D3, D41) Compare nella Forgia, è un tipo di danno e ha la sua skill di conoscenza. I giudizi di compatibilità si cambiano sfera per sfera.
306. **Uno status nuovo, o un derivato, agisce da subito.** (D4) I flag che gli dai sono ciò che il motore fa: uno status con «il riposo del gruppo lo toglie» sparisce al prossimo riposo. Un derivato («Veleno forte») eredita tutto dal genitore e chi resiste a Veleno resiste anche a lui.
307. **Le creature degli incontri compaiono nel Bestiario.** (D19) Come abbozzi, finché non le curi. Livello e rarità della specie per ora non cambiano nulla negli incontri. *(Da D68 si propongono nella riga dell'incontro: scelte 1200–1207.)*
308. **Archiviare non toglie nulla a nessuno.** Uno status archiviato resta addosso a chi lo ha, una risorsa archiviata resta sulla scheda, un dio archiviato resta il dio dei suoi miracoli. Semplicemente non si propongono più.

### Richieste sulle abilità e potenza dei miracoli (D2, D13, D16, D27, D32, passo 7d)
Dettagli in [PASSO7D.md](archivio/PASSO7D.md).

400. **Evoluzioni, varianti, specializzazioni e miracoli proposti passano dalle Richieste.** (D13) Tre esiti: accetta, accetta con modifiche, rifiuta. Finché non accetti non esiste nulla.
401. **Quando un'abilità arriva al grado X ti arriva da sola la richiesta di specializzazione.** (D2) La scrivi tu e accetti «con modifiche»; il giocatore la vede e può dire come la vorrebbe.
402. **Il giocatore propone l'evoluzione dalla scheda**, alla chiusura di un ciclo: un ramo che esiste già o una skill nuova. Un ramo per ciclo. (D2)
403. **Il giocatore propone la variante di un incantesimo dalla scheda.** Di un miracolo no: la dona il dio. Di una skill nessuno. (D1, D32)
404. **«Definisci evoluzione» e «Apri evoluzione» sulle skill vecchie non ci sono più.** (D59)
405. **Un giocatore che compone un miracolo manda una richiesta di decisione**, e qualsiasi personaggio può farlo: non serve essere un chierico. (D16) È il punto 18, ora fatto.
406. **La potenza di un miracolo è `a + b × Fede`; ogni effetto ne usa una percentuale.** (D16, D27) Sono i punti 13–16, ora fatti: niente Fede richiesta, niente favore richiesto, niente «il dio nega il miracolo», conteggi fissi.
407. **Un miracolo non usa più il moltiplicatore magico.** (D27) Un effetto è una parte della potenza oppure un valore fisso.
408. **Il danno di un miracolo è del dominio del suo dio.** (D41) Nell'editor non si sceglie.
409. **Per far contare il favore dai uno status** con «potenza dei miracoli»: +25 la alza di un quarto, −50 la dimezza. (D27)
410. **Nel wizard del miracolo scrivi `a` e `b`**, e il costo può essere 0. Scegliendo un modello arrivano i numeri che lo riproducono. (D16, D27)
411. **Sulla scheda ogni miracolo mostra la sua potenza** con la Fede del personaggio.

### I modificatori (D9, D17, D25, D27, D33, D50, D57, passo 8)
Dettagli in [PASSO8.md](archivio/PASSO8.md).

600. **La «Debolezza post-mortem» toglie davvero il 10% a ogni statistica.** (D50) Con lei scendono massimi, derivate e Fede. Due morti nell'ora: −20%. (D57)
601. **Al checkpoint si rinasce con la metà dei massimi da indebolito.** Prima erano la metà dei massimi pieni.
602. **Lo «Slancio di rinascita» alza il Bonus EXP di 50** per mezz'ora. Non si somma. (D58) Il Bonus EXP resta un numero che leggi tu: l'EXP la assegni a mano.
603. **Uno status può cambiare i numeri della scheda**: una statistica, una derivata, un massimo, la potenza dei miracoli. Lo decidi in Mondo → Catalogo → Status, «Cosa cambia ai numeri».
604. **Tre modi**: imposta un valore, somma un bonus fisso, aumenta di una percentuale. Le percentuali si sommano fra loro e si applicano una volta sola. (D17, D25)
605. **Se due effetti impostano lo stesso valore**, quello di uno status prevale su quello sempre attivo; fra due status vince l'ultimo applicato. (D17)
606. **La scheda dice chi ha cambiato un numero.** Il valore è viola; passandoci sopra si legge l'elenco, e che cosa è stato scartato.
607. **Uno status nascosto cambia i numeri senza dire il suo nome al giocatore.** (D53)
608. **Una specializzazione può dare un bonus ai numeri del personaggio**, oltre o invece di un effetto di combattimento. (D33) Sulla potenza agisce solo quella di un miracolo, e solo sul suo.
609. **Il favore del dio si esprime con uno status che ha un modificatore sulla potenza.** (D27) Sostituisce il punto 409: il valore è ancora la percentuale decisa quando lo applichi.
610. **Lo status «Modifica» su una statistica del catalogo ora agisce**: «+10% STR» alza la Forza, e tutto ciò che ne dipende.
611. **A scontro aperto i numeri della scheda si rileggono a ogni azione**: una statistica o un massimo cambiati fuori dallo scontro valgono dall'azione successiva.
612. **Una risorsa non si legge mai sopra il suo massimo.** Se uno status abbassa il massimo sotto il valore di adesso, il valore scende con lui.

### Titoli e concessioni (D6, D9, D18, D21, D59, passo 9)
Dettagli in [PASSO9.md](archivio/PASSO9.md).

700. **I titoli scritti oggi sulle schede non contano più nei numeri.** Restano leggibili, in fondo alla sezione Titoli, come dato di prima. Sui dati reali i totali scendono: la STR di Eric perde 213, e con le statistiche scendono massimi e derivate. (D21, D59)
701. **La colonna «Titoli» si calcola dai titoli del catalogo che il PG possiede.** Non si scrive più a mano. Il numero che c'era resta visibile, in grigio, e non conta. (D21)
702. **I titoli sono un catalogo**: Mondo → Catalogo → Titoli. Un titolo ha rarità, «unico», i bonus (gli stessi dell'editor degli status) e ciò che concede: abilità e status del catalogo. (D9, D18)
703. **Dai e togli un titolo dalla scheda**, sezione Titoli. I suoi bonus valgono subito, con la spiegazione sul numero.
704. **Ciò che un titolo concede come tratto c'è finché c'è il titolo.** Le abilità compaiono fra quelle del PG con «da <titolo>» e non si tolgono a mano; uno status compare addosso, perenne. Togliendo il titolo spariscono. (D9)
705. **Ciò che un titolo dà in dotazione arriva una volta**, quando lo dai, al grado indicato, e resta anche se il titolo se ne va. (D18)
706. **Un titolo unico non si può dare a un secondo PG**, nemmeno con due richieste insieme. (D9)
707. **«Re dei Giochi» è nel catalogo e non lo ha nessuno.** Con il titolo il Bonus Fortuna è Fortuna / 50; usando «All In», per 10 turni, Fortuna / 1; alla fine il Master riceve un avviso fra le richieste. Lo dai tu a chi deve averlo. (D9, D17, D59)
708. **Una passiva del catalogo può cambiare i numeri** di chi la conosce: Mondo → Abilità, sezione «Cosa cambia ai numeri».
709. **I tiri allegano i titoli del catalogo**, non più quelli scritti sulla scheda.
710. **Un titolo creato con la Forgia finisce nel catalogo dei titoli** e assegnarlo è dare quel titolo; l'evoluzione toglie il titolo precedente.
711. **La rarità ha una chiave stabile**: il nome «Non comune» si scrive con la minuscola. (D18)

### Talenti (D6, D18, D59, passo 10)
Dettagli in [PASSO10.md](archivio/PASSO10.md). Misurato il 25/11/2026 su una copia del database.

800. **I talenti sono un catalogo**: Mondo → Catalogo → Talenti. All'inizio è vuoto: li crei tu, uno per uno. (D18)
801. **I talenti scritti oggi sulle schede restano leggibili**, in fondo alla sezione Talenti, come dato di prima. Sono 30, su Corax (20), Kelvin (8), Deniel (1) e Dante (1). Non si modificano più. (D18, D59)
802. **Dai e togli un talento dalla scheda**, sezione Talenti, e scegli a che rarità il personaggio lo possiede. Parte da quella del talento. (D18)
803. **Un talento non ha effetti automatici**: è la sua descrizione. È il punto 25, ora fatto. Se vuoi che cambi un numero o conceda un'abilità, lo scrivi nel talento, come per un titolo: Mondo → Catalogo → Talenti, «Cosa cambia ai numeri» e «Che cosa concede».
804. **I tiri allegano i talenti del catalogo**, non più quelli scritti sulla scheda. Valgono 0: l'effetto sul tiro lo scrivi tu.
805. **«Re dei Giochi» non è più riconosciuto dal nome.** Sulla plancia di Dante il talento scritto sulla scheda non compare più fra gli allegati; il Bonus Fortuna è la voce «Bonus Fortuna sui tiri», con il valore che la scheda calcola in quel momento. Prima era nascosta e il bonus stava sul talento.
806. **Un talento scritto sulla scheda con una meccanica non entra più in uno scontro.** Oggi nessun talento ne ha una: al tavolo non cambia nulla.
807. **Il diario allega i talenti del catalogo.** Una pagina già scritta tiene i suoi allegati; oggi nessuna pagina ha un talento allegato.

### Classi e razze (D6, D13, D18, D59, passo 11)
Dettagli in [PASSO11.md](archivio/PASSO11.md).

900. **Classe e razza scritte oggi sulle schede restano, in grigio.** Nessuna regola le legge e non si modificano più. Finché non assegni una classe del catalogo, negli elenchi la classe è vuota. (D59)
901. **Le classi sono un catalogo**: Mondo → Catalogo → Classi. Una classe ha la classe di cui è la specializzazione, la rarità, i bonus e ciò che concede. All'inizio ci sono Guerriero, Mago, Ladro, Chierico. (D6, D18)
902. **Le razze sono un catalogo**: Mondo → Catalogo → Razze. All'inizio ce ne sono dieci, senza bonus. «Umana» e «Umani» portano a «Umano», «Dragonborn» a «Dragonide». (D6)
903. **Un personaggio ha un elenco di classi**, ognuna con il livello a cui l'ha ottenuta. La classe attuale è l'ultima. È il punto 27, ora fatto. (D18)
904. **Dai classe e razza dalla scheda**, sezione «Classi e razza»: scegli dal catalogo oppure scrivi un nome nuovo, che nasce come abbozzo e viene assegnato subito. (D6)
905. **Una classe e una razza possono cambiare i numeri e concedere abilità e status**, come un titolo. Valgono subito, con la spiegazione sul numero.
906. **Una specializzazione porta con sé ciò che dà la classe madre.** (D18)
907. **Chi ha cambiato classe tiene i bonus di tutte le classi che ha acquisito.** (DOMANDE_IN_SOSPESO)
908. **Un personaggio appena creato non ha più l'abilità iniziale scritta sulla scheda.** Riceve ciò che la sua classe concede nel catalogo; oggi le quattro classi non concedono nulla. L'equipaggiamento iniziale è quello di prima.
909. **Quali classi si scelgono alla creazione lo decidi tu**, con una casella nel catalogo.
910. **I giocatori propongono classe e razza dalla scheda.** La proposta arriva fra le Richieste: accetti, accetti collegandola a una voce che c'è già, o rifiuti. (D6, D13)
911. **La razza di un PNG si sceglie dal catalogo**, dall'archivio dei PNG. Quella scritta prima resta in grigio.
912. **Una classe o una razza create con la Forgia finiscono nel loro catalogo.** Due classi, o due razze, non possono avere lo stesso nome.


### Concessioni vincolate, bonus come passive, tetto, rarità dei talenti (D69, D76, D80, D82)
Dettagli in [D80_D82.md](archivio/D80_D82.md).

1000. **«Tratto» e «dotazione» non ci sono più.** Ogni cosa che un titolo, un talento, una classe o una razza concede ha una casella sola: **vincolata**. Se non la segni, il personaggio la riceve e resta sua. (D80)
1001. **Una classe, una razza, un titolo, un talento non hanno più «Cosa cambia ai numeri».** Al suo posto c'è «Aggiungi un bonus ai numeri»: scrivi «+5 Forza», salvi, e nasce un'abilità passiva che il titolo concede. La trovi fra le concessioni e in Mondo → Abilità, dove ne cambi i numeri. (D82)
1002. **Ogni bonus ha un nome.** Nella spiegazione di un numero leggi la passiva e chi la concede: «Tempra (classe Combattente) +10». Le passive compaiono fra le abilità del personaggio. (D82)
1003. **Un bonus non vincolato resta anche se togli la fonte.** Togli un titolo: i suoi bonus vincolati spariscono, quelli non vincolati restano nel totale (non più nella colonna «Titoli»). (D80)
1004. **I titoli e le razze che salvi dalla Forgia hanno i bonus vincolati**: se togli il titolo, o lo fai evolvere, i bonus di prima vanno via. (scelta 1009)
1005. **Chi cambia classe perde ciò che la classe di prima concedeva in modo vincolato**, e lo ritrova se ci torna. Ciò che aveva ricevuto resta. Una specializzazione tiene il vincolato della madre. (D79, D80)
1006. **Chi riceve una specializzazione senza la classe madre non riceve ciò che la madre consegna.** (D80)
1007. **Aggiungere a una fonte una concessione non vincolata la consegna subito a chi la fonte la ha già.** Prima una dotazione aggiunta dopo non arrivava. (scelta 1000)
1008. **Uno status concesso in modo non vincolato dura quanto scrivi; vuoto = perenne.** Prima, vuoto voleva dire la durata suggerita dello status. (scelta 1006)
1009. **Critico e blocco mostrano il loro tetto**: quanto vale, se ha tagliato il valore, e quale talento lo ha cambiato. Solo un talento lo cambia. (D69)
1010. **In uno scontro uno status non porta più critico o blocco oltre il tetto.** Prima, se arrivava durante lo scontro, lo superava. (D69)
1011. **Un talento si dà alla sua rarità, o più in alto.** Più in basso è rifiutato; se il talento non ha ancora una rarità, la scegli quando lo dai. (D76)
1012. **Se alzi la rarità di un talento, chi lo aveva più in basso sale con lui.** (scelta 1013)

### Istanze multiple, grado nella sfera, potenza dei miracoli, ricariche lunghe (D61–D64, D67, D73)
Dettagli in [D61_D73.md](archivio/D61_D73.md).

1100. **Chiuso un ciclo, l'abilità resta al grado X.** Non torna più al grado I. (D62)
1101. **Per un nuovo ciclo premi «Torna ai fondamentali»**: nasce un'altra «Spada», al grado I, accanto a quella di prima. Lo fa il giocatore per il suo personaggio, senza chiedertelo. (D62)
1102. **Più istanze della stessa abilità contano insieme**: si sommano quelle a X; se nessuna è a X vale la più alta. Due «Dardo Arcano» a X valgono Dardo Arcano 20. (D62)
1103. **Ogni istanza ha il suo ramo e la sua passiva**, nati dal suo solo storico d'uso. Le passive restano tutte attive. (D62)
1104. **Una specializzazione vale dove serve la disciplina madre, non il contrario**: un incantesimo di Vis si lancia con «Vis: Fisica quantica»; «Spada: Iaido» non si esegue con «Spada». (D64)
1105. **Il nodo con cui lanci decide le passive**: con la specializzazione valgono le sue, con la radice quelle della radice. (D64)
1106. **L'uso si registra sul nodo scelto**: è lui a contarlo e a trovarlo nel suo storico. (D64)
1107. **Un incantesimo può dipendere dal grado nella sfera**, se chi lo scrive lo mette nella formula. Quelli che esistono non cambiano. (D63)
1108. **Il grado di un miracolo ne moltiplica la potenza**: al grado X vale dieci volte il grado I, con `c = 1`. Lo cambi dall'editor; con `c = 0` il grado non conta. (D67)
1109. **«Cura» è nel catalogo, ed è di Luxor.** (D61)
1110. **Una ricarica può durare giorni, mesi o anni di gioco.** Scala quando fai passare il tempo, non con l'orologio vero, e resta dopo lo scontro. (D73)
1111. **«All In» si ricarica in un giorno di gioco**, senza costo. (D73)
1112. **«Nuovo scontro» svuota solo le ricariche a turni.** (D73)

### Istanza personale delle abilità concesse e status come fonte (D81)
Dettagli in [D81.md](archivio/D81.md).

1300. **Un'abilità concessa mostra il livello concesso e, a parte, il progresso personale.** (D81)
1301. **Al primo uso nasce il progresso personale, allo 0%.** Gli usi si contano lì. (D81)
1302. **Il progresso lo alzi tu**, con «Progresso personale». Il livello concesso si cambia nella fonte. (D81, D66)
1303. **Persa la fonte resta ciò che il personaggio ha maturato**: con un qualsiasi progresso tiene la sua istanza e il suo storico; al grado I, 0% l'abilità sparisce. (D81, D89)
1304. **Tornando alla classe il livello concesso torna**, e il progresso personale è rimasto com'era. (D80, D81)
1305. **Chi è più in alto del livello concesso usa il suo grado**; un livello concesso a X non raddoppia chi è a X di suo. (scelta 1300)
1306. **Uno status può concedere un'abilità per la sua durata.** Lo scrivi in Mondo → Status, «Che cosa concede». (D81)

### Insight, prestito e blocco, consegne degli status (D88, D89, D90)
Dettagli in [D88_D90.md](archivio/D88_D90.md).

1400. **Il progresso si dà in punti**, con «Avanzamento +%»: il programma fa il cambio fra il grado a cui il personaggio agisce e il suo. (D89)
1401. **Chi usa un'abilità in prestito cresce più in fretta**; chi è limitato da un blocco cresce più piano. (D89)
1402. **Un blocco è uno status** che applichi tu, con la durata e il grado usabile. (D89)
1403. **Durante un prestito o un blocco la scheda mostra il grado a cui si agisce**, non la barra personale. (D89)
1404. **Un blocco può rallentare o fermare i rami** dell'abilità. Con i rami fermi un avanzamento non scrive nulla, e te lo dice. (D89)
1405. **Specializzazioni e varianti solo sull'istanza personale.** (D89)
1406. **L'istanza nata dal prestito resta con un qualsiasi progresso**; si toglie solo al grado I, 0%. (D89)
1407. **Una concessione non abbassa mai un'abilità.** (D88)
1408. **Ricevere di nuovo un'abilità che si ha già è un insight**: I ricevuto al V → 15%; stesso grado → un grado. Resta anche se la fonte si perde. (D88)
1409. **Dell'insight ricevi un avviso**, e lo puoi cambiare o annullare. Il giocatore può preferire riapprendere. (D88)
1410. **Uno status riapplicato consegna di nuovo**, salvo il limite scritto sulla concessione. (D90)
1411. **Il rapporto 1,6 fra i gradi è un numero che cambi tu.** (D26, D88)

### Insight in tutti i versi, progresso oltre X, insight una volta (D91–D95)
Dettagli in [D91_D95.md](archivio/D91_D95.md).

1800. **Ricevere più in alto un'abilità che si ha già fa salire**, e ciò che si era imparato conta: Spada II consegnata al V → V, 24,4%. (D91)
1801. **Chi la aveva già non finisce mai sotto, né alla pari, di chi non la aveva.** (D91)
1802. **Un insight a chi è già al grado X apre un nuovo percorso**, o va a quello che sta riapprendendo. Non c'è più «Insight non applicato». (D92)
1803. **I punti dati oltre X, 100% non tornano indietro**: passano al percorso successivo, e ti viene detto dove. (D93)
1804. **Riapprendere è lungo quanto la prima volta.** (D94)
1805. **Una concessione vincolata dà l'insight una volta sola**: lasciare e riprendere una classe, un titolo o uno status non lo ridà. Se aggiungi la concessione a una fonte che il personaggio ha già, lo riceve subito. (D95)

### Passive degli antenati e ricarica dell'abilità (D84, D86)
Dettagli in [D84_D86.md](archivio/D84_D86.md).

1500. **Lanciando con una specializzazione vale anche la passiva della disciplina madre**, e di ogni antenato. Corregge il punto 1105. (D84)
1501. **Non valgono le passive dei rami fratelli né dei discendenti.** Vale anche per le skill: con «Spada: Iaido» tace «Spada: Kendo». (D84)
1502. **L'uso resta solo sul nodo scelto.** (D84)
1503. **La ricarica è dell'abilità**: due «Dardo Arcano» hanno una ricarica sola. Riapprendere non dà un lancio in più. (D86)
1504. **Per più lanci serve qualcosa che lo dica**: una passiva o uno status con «Usi per ricarica di un'abilità». Senza, è 1. (D86)
1505. **Con più usi la ricarica parte dopo l'ultimo.** (scelta 1513) *Cambiato da D96: vedi 1900.*
1506. **Chi perde un'abilità in ricarica e la riprende la trova in ricarica.** (scelta 1518, confermata da D97)

### Ricarica dal primo uso, ricarica che resta, specializzazioni e usi (D96, D97, D98)
Dettagli in [D96_D98.md](archivio/D96_D98.md).

1900. **Con più usi la ricarica parte dal primo lancio.** Gli altri usi restano disponibili mentre scorre; alla fine tornano tutti. Corregge il punto 1505. (D96)
1901. **Si possono concatenare fino a 2N − 1 lanci**, tenendo un uso fino a ridosso della fine. È voluto. (D96)
1902. **Scheda e scontro mostrano la ricarica che resta e gli usi che restano.** (D96)
1903. **Chi perde un'abilità in ricarica la ritrova in ricarica, con gli usi già spesi**, anche se la perde durante uno scontro. (D97)
1904. **Una specializzazione può dare usi in più**, se la definisci con «Usi per ricarica di un'abilità». Una seconda istanza o un ciclo chiuso, da soli, no. Corregge il punto 1504. (D98)

### Le classi non hanno flag: «Incantatore» è una passiva (D83)
Dettagli in [D83.md](archivio/D83.md).

1600. **«Incantatore» è un'abilità passiva del catalogo.** La trovi in Mondo → Abilità. «Mago» la concede. (D83)
1601. **È incantatore chi possiede quella passiva**, da qualunque parte gli arrivi: una classe, un titolo, una razza, un talento, uno status, o data a mano. La classe non conta più. (D83)
1602. **Dopo un cambio di classe decide la concessione.** Non vincolata: resta incantatore. Vincolata: lo è finché ha la classe. «Mago» la concede non vincolata. (D80, D83)
1603. **Chi prende solo una specializzazione di «Mago» non è incantatore**, finché la concessione non è vincolata. Prima lo era. (D80)
1604. **Una classe non ha più «Che cosa fa il programma».** Ha la casella «Si può scegliere creando un personaggio» e ciò che concede. (D83)
1605. **Puoi creare altre passive che rendono incantatori**: in Mondo → Abilità, su una passiva, «Che cosa è chi la possiede». (D83)
1606. **Il wizard dell'incantesimo scrive «✓ Incantatore»** dove scriveva «✓ Mago». Non blocca nulla, come prima.


### Fusione dei nodi padroneggiati e più genitori (D99, D100)
Dettagli in [D99_D100.md](archivio/D99_D100.md). **I punti 1703–1705 sono rivisti da D112**: una passiva vale secondo la sua condizione d'uso, non secondo il nodo da cui viene. Che cosa cambia al tavolo con D112 è in [PIANO_D112.md](archivio/PIANO_D112.md) §3.

1700. **Due «Spada» a X sono una voce sola, «Spada XX»**, con le passive di tutti e due i percorsi e i rami di entrambi. (D100)
1701. **La nuova istanza si fonde da sola quando arriva a X.** Prima di allora sta accanto al nodo e non dà nulla. (D94, D100)
1702. **Lo storico di ogni percorso resta.** Quello del nodo li comprende tutti. (D100)
1703. **Una passiva vale solo usando il suo nodo o un suo ramo.** Tacciono i rami fratelli e gli altri alberi: con l'Arco non vale una passiva di Spada. (D100)
1704. **Il critico sulla scheda è quello di base.** I bonus delle specializzazioni a precisione, critico e moltiplicatori del danno si vedono nella spiegazione e valgono quando si usa il loro nodo. (D100)
1705. **Gli altri bonus delle specializzazioni restano sempre attivi**: statistiche, massimi, difese. Domanda in DOMANDE_IN_SOSPESO.
1706. **Una definizione può avere due genitori**, ma oggi nessuna schermata li scrive. (D99)

### Ricevere, usi, specializzazioni come fonti (D101–D112)

- **Il progresso assegnato oltre X passa uno a uno** alla nuova istanza; solo l'insight usa il cambio dei pesi. (D101)
- **L'occasione di una concessione vincolata si consuma la prima volta che vale**: lasciare e riprendere la fonte non la riapre. (D102)
- **Chi riceve un'abilità più in alto può tenerla separata** dalla propria istanza, senza insight. (D103)
- **Gli usi disponibili si calcolano sul momento**: un uso in più arriva subito, la ricarica non riparte. (D104)
- **Le colonne scritte prima del catalogo non ci sono più**: vecchie skill, statistiche e risorse in JSON, titoli, talenti, classe e razza scritti a mano. Si riassegnano dal catalogo. (D107)
- **Ogni variazione è un'abilità concessa da una fonte**; la specializzazione è una fonte, e quando un'abilità vale lo dice la sua condizione d'uso. (D112)

### Status in proprio, effetti, contributo, Fortuna (D113–D119)

- **Lo status agisce in proprio**: comportamenti e modificatori stanno sullo status; può anche concedere abilità. (D113)
- **Effetto in corso** (riga di uno status) ed **effetto permanente** (riga di un'abilità passiva o di una fonte). (D113)
- **Il contributo di una statistica** si può modificare (fattore, divisore): «Re dei Giochi» raddoppia il contributo della Fortuna, «All In» lo rende integrale per 60 secondi e alla scadenza lascia «Sfortuna» per 24 ore. (D113)
- **Titolo, talento, classe e razza hanno la lista «Statistiche che dà».** (D113)
- **Uno status potenziato resta com'è nato.** (D114)
- **«Al lancio» su una passiva senza condizione** vale in ogni azione, con un avviso nell'editor. (D115)
- **Il tetto di critico e blocco non guarda la fonte.** (D116)
- **Il Bonus Fortuna entra nel tiro per colpire e nel tiro di critico** di chi agisce. (D117)
- **Un campo tolto dalle API risponde 422.** (D118)

### Pezzi degli status (D120–D122)

- **Una passiva può aggiungere un effetto** all'istanza di uno status che applica. (D120)
- **Il dato di un comportamento** (tipo di danno, statistica) sta sull'abilità ed è obbligatorio. (D121)
- **Niente categorie di status**: se due status possono stare insieme lo decide il ramo da cui discendono; «Forma» non si unisce, le trasformazioni sono suoi derivati. Uno status può avere più genitori. (D122)

### Aure, gruppo, danno con tipo, alla scadenza (D123–D132)

- **«Provocazione» e «Legame» restano status**; «Guardiano» è una passiva che li applica a chi colpisce. (D123)
- **Una durata nuova, «finché l'origine lo mantiene»**: lo status sparisce quando l'origine muore, perde l'abilità, smette o non è più insieme al portatore. (D124)
- **Il gruppo**: chi viaggia insieme, composto dal Master. «Gruppo di Alba Chiara» con gli 8 PG. Il riposo propone i membri. (D125)
- **«Esce dallo scontro»**, nuova azione del Master. Alla chiusura di uno scontro sparisce solo uno status mantenuto da un'origine fuori dal gruppo del portatore. (D126)
- **Nessun danno senza tipo**: il tipo si sceglie sempre, anche «puro». «Spine» ha il tipo `fisico`. (D127, D128)
- **La quota del legame conserva il tipo del colpo** e passa dalle resistenze del legato. (D129)
- **L'esecuzione non è un danno**: porta la vita a zero; «Salvavita» la ferma ancora, «Invulnerabile» no (da rivedere). (D130)
- **«Alla scadenza applica» è un'applicazione completa**: status, durata, stack, intensità, probabilità. (D131)
- **Un effetto aggiunto non porta le concessioni** dello status aggiunto; l'editor lo avvisa. (D132)

### Il dio come fonte e la devozione (D137)

- **Il dio dà come una classe**: statistiche che dà, miracoli, abilità e status concessi, vincolati o no. Si scrive nella scheda del dio, in Mondo → Magia → Dei e domini.
- **La devozione**: il Master rende un PG (scheda, sezione «Devozione») o un PNG (archivio dei PNG) devoto di uno o più dei, e la toglie. Ciò che il dio concede in modo vincolato va e viene con la devozione; il resto si consegna una volta e resta. Sui dati veri nessuno è ancora devoto di nessuno.

### Un dominio per dio, in un albero (D152)

- **Ogni dio ha il suo dominio**: Luxor «Luce», Umbranis «Ombra»; Solaria «Sole», Verdania «Natura», Ferrum «Forgia» derivano da Luce, Morteus «Morte», Tempestus «Tempesta», Venenum «Sussurro» da Ombra. I miracoli di un dio fanno il danno del suo dominio, che è anche danno del dominio da cui deriva: una resistenza alla Luce riduce il danno del Sole, una al Sole non riduce la Luce.
- **Un dio nuovo** nasce con un dominio suo, e il Master deve scriverne il nome: senza, il dio non si salva (D158). Deriva da Luce, o da un'altra radice se Luce è archiviata (D157); il Master lo rinomina e sceglie da quale dominio deriva. Il dominio di un dio non si toglie.
- **Originario** è il dio il cui dominio non deriva da nessuno: non è più un campo da spuntare (D155).
- **Archiviare** un dio non archivia il suo dominio, né il contrario: l'editor lo propone e decide il Master (D156).
