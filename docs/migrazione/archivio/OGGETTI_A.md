# Oggetti, pacchetto A — Fondamenta

Scelte tecniche del pacchetto A del [piano degli oggetti](../PIANO_OGGETTI.md) (D159–D163, D168, D169; D161 e D59 per
la contrazione), numeri **3000–3099**. Chi unisce le porta in [DECISIONI.md](../DECISIONI.md), «Scelte tecniche».

## Che cosa c'è

- **Le categorie** (D159, D160, D169): voci del catalogo di tipo `categoria_oggetto` in un albero con più genitori.
  Classificano soltanto: nessun codice legge una categoria per decidere. Seed: la tassonomia dell'autore, con Munizioni
  sotto Equipaggiamento e la macro categoria Libri.
- **La definizione** (D163): voce di tipo `oggetto` con categorie, slot che occupa, requisiti per id (statistiche e
  livello), valore in corone (contratto, D161), peso, durabilità massima, se si impila. È una voce, quindi può essere la
  fonte di una concessione: ciò che concede e il suo uso sono il pacchetto B.
- **L'istanza** (D163): la copia di un portatore (PG, PNG o esemplare di creatura, esattamente uno), con quantità,
  durabilità attuale e l'alternativa di slot in cui è indossata (vuota = nella borsa).
- **Dare, spostare, togliere** (D168): solo il Master, da `/api/oggetti` e dalla scheda dell'oggetto in Mondo →
  Catalogo → Oggetti («Dai a un PG»).
- **Il denaro** (D161): «Corona» (valore 1) e «Scellino» (valore 1/20, seed provvisorio) sotto Valori → Monete, oggetti
  impilabili come gli altri.
- **La contrazione** (D161, D59): via `characters.inventory`, `item_bonus`, `equip`, `corone`, `scellini`. Nulla si
  converte.
- **Editor**: Mondo → Catalogo → «Oggetti» e «Categorie oggetti». L'inventario della scheda mostra le istanze in sola
  lettura.

**Cosa cambia al tavolo.** Le schede non hanno più inventario né monete: il Master li ridà dal catalogo. Gli oggetti non
danno più nulla alle statistiche e alle derivate (Difesa, critico, blocco, la base del danno in scontro, la Fede dei
miracoli): tornano con il pacchetto B, dalla stessa via delle altre fonti. Un PG nuovo nasce senza oggetti (prima:
l'equipaggiamento della classe e 20 Corone). Indossare e togliere non ci sono finché non arriva il pacchetto B. Il
wizard Oggetto della Forgia non c'è più.

## Revisione

| Revisione | Che cosa |
|---|---|
| `0049_oggetti_fondamenta` | `voce.tipo` accetta `categoria_oggetto` e `oggetto` (la tabella si ricostruisce, il contatore AUTOINCREMENT resta); tabelle `categoria_oggetto`, `categoria_oggetto_genitore`, `oggetto`, `oggetto_categoria`, `oggetto_slot`, `oggetto_requisito`, `oggetto_istanza`; seed della tassonomia e delle monete sul catalogo vuoto; toglie le cinque colonne di `characters`, con il registro di quante schede avevano qualcosa |

Idempotente (tabelle solo se mancano, seed solo sul catalogo vuoto, colonne solo se ci sono). Il `downgrade` rimette le
cinque colonne vuote (NOT NULL, senza predefinito, come prima), toglie le tabelle (il registro dice quante istanze si
perdono), le voci dei due tipi con i loro alias e flag, e le concessioni e le statistiche di fonte scritte su di loro;
`voce.tipo` torna com'era.

## Sui dati veri (copia in sola lettura, alla 0046)

Migrata la copia dalla `0046` alla `0049`, `verifica`: «Tutto a posto». Poi `0049` → `0048` → `0049`, di nuovo pulita.
- Nascono 73 categorie (10 macro, 45 sotto categorie e 18 del terzo livello di D159, sotto Armi, Armature e Accessori)
  e 2 monete: 75 voci nuove.
- Si perdono (il registro lo dice): `characters.inventory` su 4 schede (Kelvin, Corax, Kyle, Lock: i 73 oggetti di
  OGGETTI_PREMESSE §2.2), `corone` su 4, `scellini` su 1. `item_bonus` ed `equip` non avevano valori. Restano nella copia
  fatta prima della migrazione.
- Nient'altro cambia: `classe.equip_iniziale` resta com'era.

## Scelte tecniche

### Le categorie (3000–3009)

**3000 — Una tabella propria, non `categoria_skill`.** Le categorie delle skill (D60) sono un elenco piatto, con un solo
uso (la categoria di una skill). Le categorie degli oggetti sono un albero con più genitori e classificano sia
categorie sia oggetti: tipo di voce nuovo `categoria_oggetto`, tabella `categoria_oggetto` (solo `voce_id`, come
`categoria_skill`).

**3001 — Più genitori: una tabella di collegamento con tutti i genitori, senza «primo genitore».** Il pezzo è quello di
`status_genitore` e `abilita_genitore` (D99, D122): una riga per genitore, PK sulla coppia, CHECK «non sé stessa», ON
DELETE CASCADE, niente cicli controllati dal modulo, antenati contati una volta (`oggetti.antenati`). Ma là il primo
genitore sta in una colonna (`status.parent_id`, `abilita.deriva_da_id`) perché decide qualcosa: lo status eredita da
lui, l'istanza dell'abilità sta sotto di lui nell'albero del personaggio. Una categoria non eredita e non ha un posto
principale: tutti i genitori stanno in `categoria_oggetto_genitore`, alla pari. L'editor mostra come «percorso» quello
del genitore con l'id più basso, solo per distinguere nomi simili.

**3002 — Le categorie di un oggetto in un'altra tabella di collegamento** (`oggetto_categoria`), non nella stessa dei
genitori: le due colonne hanno foreign key vere verso tabelle diverse (`oggetto`, `categoria_oggetto`). Zero categorie
è ammesso: una voce nasce con id e nome (D6), una categoria vuota vuol dire «non classificato» (vedi «Da rivedere»).

**3003 — La tassonomia scritta con la maiuscola e al plurale come la scrive D159** («Armi a una mano», «Cibo e
bevande»); il terzo livello (le armi, le armature, gli accessori) è figlio della sotto categoria. «Sigilli» (Reliquie),
«Sigilli magici» (Reagenti) e «Sigilli di evocazione» (Pet Items) restano tre voci: hanno nomi diversi. I sottotipi di
Libri sono quelli di D169 (libri abilità, grimori, tomi, diari). Seed: il Master rinomina e sposta.

### La definizione (3010–3029)

**3010 — Gli slot: un elenco di alternative, ciascuna un insieme di slot occupati insieme** (`oggetto_slot`:
`oggetto_id`, `alternativa` 1, 2…, `slot`). Un anello `[{anello1}, {anello2}]`, una spada a una mano
`[{manoPrincipale}, {manoSecondaria}]`, una lancia a due mani `[{manoPrincipale, manoSecondaria}]`, una veste che copre
torso e gambe `[{torso, gambe}]`. Così «due mani» non è un caso: è un'alternativa con due slot, e lo stesso pezzo dice
qualunque oggetto che occupa più posti (D6, D112). Nessuna riga = non si indossa. Il vocabolario degli slot resta
chiuso (D6, D9): CHECK sul database (`models._SLOT`), nomi e lato del manichino in `rules.SLOTS`, un test le confronta.
Due alternative uguali (come insiemi) sono una sola; un'alternativa vuota o con uno slot ripetuto è un errore.

**3011 — I requisiti: righe `oggetto_requisito` (statistica per id, valore > 0) e una colonna `livello_richiesto`.** Il
livello non è una statistica del catalogo, quindi non può essere una riga con una foreign key verso `statistica`.
Valori decimali ammessi (come i totali). Non vietano nulla (D10, D30): calcolarli e mostrarli è il pacchetto B.

**3012 — Il valore è un `REAL` in corone, vuoto = non definito** (D161: «un numero in un'unità di conto»). Nessuna
funzione lo legge: è scritto e mostrato. L'unità di conto fissa o come voce del catalogo resta da decidere (D161).

**3013 — Peso e durabilità massima facoltativi** (vuoto = non definito, D6), peso `REAL` ≥ 0, durabilità intera ≥ 1.
`impilabile` è un booleano obbligatorio, falso se non detto (un oggetto si impila solo se lo si dichiara).

**3014 — Cambiare gli slot di una definizione toglie dalla persona le copie indossate in un'alternativa che non è più
la stessa** (stesso numero e stesso insieme di slot restano). Le copie seguono la definizione (D1, D6): un'istanza non
può restare «indossata» in slot che la definizione non dichiara più.

**3015 — La definizione è una voce, non porta nulla per la concessione.** `concessione.fonte_id` punta già a
`voce.id`: un oggetto può esserne la fonte appena il pacchetto B scrive la condizione «indossato/posseduto» (D164).
Nessuna colonna e nessun flag in più ora.

### L'istanza e il dare (3020–3039)

**3020 — `oggetto_istanza` con il portatore come `status_istanza` e `gruppo_membro`**: tre colonne `pg_id`, `npc_id`,
`creatura_id` e il CHECK `_UN_PORTATORE`; ON DELETE CASCADE dal portatore. AUTOINCREMENT: un id di istanza tolta non
torna (il diario lo cita).

**3021 — «Dove è indossata» è il numero dell'alternativa, non uno slot.** Con le alternative di 3010 un'istanza
indossata occupa tutti gli slot di un'alternativa: scrivere uno slot solo richiederebbe di nuovo una regola per sapere
gli altri. `alternativa` vuota = nella borsa. Gli slot occupati si leggono dalla definizione (`indossata` nelle
risposte). Che due istanze non occupino lo stesso slot lo garantirà il modulo quando arriva «indossa» (pacchetto B):
qui nessuno scrive `alternativa`, salvo 3014 che la svuota.

**3022 — Le copie di un impilabile si uniscono alla pila che il portatore ha nella borsa con la stessa durabilità.**
Due pile con durabilità diverse restano due istanze (la durabilità è dell'istanza, D163; unirle ne perderebbe una).
Una pila indossata non riceve copie (nella borsa arrivano a parte).

**3023 — Un oggetto che non si impila, dato con quantità N, dà N istanze da 1**, al più 100 per volta (un limite di
sicurezza, non una regola). La quantità di un'istanza non impilabile non è vincolata dal database: se il Master cambia
«si impila» dopo, le istanze restano come sono.

**3024 — La durabilità attuale di una copia nuova è la massima della definizione** (vuota se non definita).

**3025 — Spostare** (tutta l'istanza o una parte della pila) mette nella borsa del nuovo portatore: chi la indossava se
la toglie. Spostarla allo stesso portatore è un errore (422); più copie di quante ne ha la pila, pure. Spostando
un'istanza intera impilabile che si unisce a una pila, l'istanza di partenza sparisce e la risposta indica la pila.

**3026 — Togliere** un'istanza o una parte della pila: a zero l'istanza sparisce (D166 detto per il Master). Non è un
«uso»: consumare arriva con il pacchetto B.

**3027 — Un oggetto archiviato non si dà** (422); le copie che esistono restano e si spostano.

**3028 — Le rotte**: il catalogo sotto `/api/catalogo/oggetti` e `/api/catalogo/categorie-oggetti`, le istanze sotto
`/api/oggetti` (`dai`, `istanze/{id}/sposta`, `DELETE istanze/{id}`, `GET {tipo}/{id}`), tutte solo Master. Il portatore
si indica come in `/api/gruppi`: `{tipo: pg|npc|creatura, id}`. Il giocatore vede le copie del suo PG in
`Character.oggetti`.

### La contrazione e i percorsi del codice (3040–3069)

**3040 — Le cinque colonne si tolgono in una revisione sola, con le tabelle nuove**: il piano lo chiede (A = revisione
`0049`). Il registro conta, colonna per colonna, le schede che avevano qualcosa (`equip` solo se uno dei tre valori non
è 0). Tornando indietro tornano vuote, come la `0031`.

**3041 — Un campo tolto risponde 422 a chiunque** (D118, come D107): `inventory`, `item_bonus`, `equip`, `corone`,
`scellini` nel PATCH della scheda (anche dentro `rimossi`), con il messaggio su dove si fa adesso. Lo stesso per
`/api/rules/preview`: lo schema è chiuso (`extra="forbid"`) e `inventory`, `item_bonus`, `equip`, `classe_id` non ci sono
più.

**3042 — Le rotte dell'equipaggiamento** (`/api/characters/{id}/equipment/equip|unequip|move`) **si tolgono**, con
`routers/equipment.py` e le funzioni dell'inventario scritto di `rules.py` (`normalize_item`, `equip_item`,
`apply_equipment`, `item_previews`, `starting_equipment`, `EQUIP_TYPES`, le categorie fisse…). Restano `rules.SLOTS` (il
vocabolario) e `EQUIP_FORMULA_KEYS` (chiavi riservate per i codici delle risorse).

**3043 — Le formule di Difesa, Difesa magica e Blocco restano com'erano** («VIT/10 + Difesa equip × (1 + VIT/100)»,
«Blocco scudo + STR/40»): la «Difesa equip» e il «Blocco scudo» leggono `c["equip"]`, che nessuno scrive più, e valgono
0. Lo stesso per il bonus degli oggetti dopo la formula (`item_bonus` nel dizionario delle regole) e la colonna
«Oggetti» delle statistiche, che resta nella forma delle righe e vale 0. Cambiare le formule è una regola: si decide
con il pacchetto B (vedi «Da rivedere»).

**3044 — Il danno base in scontro e nella stima della Forgia** è la media della rarità del livello (era il valore di
riserva quando il PG non aveva un'arma indossata): D165 lo chiama «attacco base».

**3045 — La Fede dei miracoli** (`pg_abilita.fede_di`) non passa più dalla colonna «Oggetti»: D140 torna con il
pacchetto B, quando un oggetto dà statistiche come ogni fonte.

**3046 — Creazione del personaggio**: nessun oggetto, nessuna moneta. `classe.equip_iniziale` resta (si legge in
`/api/classi/creazione` e nella creazione guidata, con la scritta «in arrivo») e diventa una concessione di oggetti
con il pacchetto B (D170).

**3047 — Diario**: un oggetto si allega **per id dell'istanza** (`ref` = `Character.oggetti[].id`), come titoli, abilità e
talenti (D107, D1); un nome come `ref` → 422. L'allegato resta una fotografia (nome e descrizione della definizione in
quel momento), anche se l'istanza poi sparisce.

**3048 — La Forgia: il wizard Oggetto si toglie** (il kind `items` sparisce da `KIND_LABEL`, `WIZARDS`, `ASSIGNABLE` e
dalla rotta: → 422), con i bonus e i tipi di equipaggiamento di `/api/forge/meta`. È lo sforzo minore che tiene i test
significativi: un wizard che crea una voce del catalogo andrebbe riscritto su campi diversi, ed è il lavoro del
pacchetto C. Nei dati veri non c'è nessuna voce `items` nella libreria.

**3049 — Il seed di sviluppo** (`app/seed.py`) non scrive più oggetti né monete sui PG di esempio; `oggetti.assicura_seed`
semina tassonomia e monete come la revisione (sui DB di test passano entrambe: il seed solo se il catalogo è vuoto).
`seed.migrate` non tocca più l'inventario.

**3050 — Il frontend**: tipi e chiamate dell'inventario di prima tolti; la tab Inventario mostra le istanze in sola
lettura (nome, quantità, dettaglio passando sopra); l'editor delle liste del Master non ha più «Inventario» né le monete;
il wizard Oggetto non c'è più nella Forgia; la modalità dimostrativa (`mock.ts`) tiene il suo inventario solo al suo
interno e la sua scheda esce con `oggetti` vuoto. Editor minimi in Mondo → Catalogo → «Oggetti» (con «Dai a un PG») e
«Categorie oggetti», sugli stessi pezzi degli altri editor.

## Test

`backend/tests/test_oggetti_a.py` (tassonomia, più genitori e niente cicli, categorie senza comportamento, monete,
definizione con slot e requisiti, dati vuoti = non definiti, slot che cambiano, la definizione come voce-fonte, dare con
pila e senza, spostare parte di una pila a PG, PNG, creatura, togliere, permessi, archiviati, un portatore solo, campi
tolti → 422, scheda e creazione senza oggetti, anteprima, revisione avanti e indietro e registro); `test_corner_cases.py`
(quantità e portatori impossibili); `frontend/tests/oggetti.test.ts`.

Test riscritti o tolti perché la decisione toglie il comportamento:
- `test_equipment.py` (20 test): tolto. Equipaggiare, slot per tipo, due mani, anelli, requisiti che bloccano, bonus
  degli oggetti, anteprima con inventario, normalizzazione: tutto sull'inventario scritto, che D161 toglie. Indossare
  torna con il pacchetto B sugli slot della definizione.
- `test_d139_d143.py::test_an_item_with_faith_raises_the_miracle_power` (D140): tolto, torna con il pacchetto B.
- `test_forge.py::test_item_wizard_puts_item_in_bag` → `test_item_wizard_is_gone_items_live_in_the_catalog`.
- `test_ki.py::test_preview_counts_starting_equipment` → `test_preview_gives_the_numbers_of_the_created_character`.
- `test_corner_cases.py::test_equipment_edge_cases` → `test_item_instance_edge_cases`.
- Adattati (stessa regola, senza oggetti): `test_api.py` (creazione senza monete, Difesa e Blocco senza equipaggiamento;
  PATCH con un campo diverso dalle monete), `test_rules.py` (Kelvin senza oggetti: numeri dalla formula),
  `test_master_edit.py` (liste senza inventario, monete e inventario fra i campi tolti), `test_security.py` (rotte
  dell'equipaggiamento tolte; i campi tolti → 422), `test_journal.py` (allegato per id dell'istanza), `test_risorse.py`
  (un massimo che dipende da un altro, con la VIT invece del bonus di un oggetto), `test_passo11.py`, e i conti delle voci
  nelle revisioni vecchie (`test_d80_d82.py`, `test_passo7a.py`, `test_d113_a.py`, `test_d107.py`), che ora vedono le voci
  degli oggetti sparire e tornare.

## Da rivedere

1. **Difesa, Difesa magica e Blocco senza oggetti.** Le formule hanno ancora il termine «Difesa equip» e «Blocco scudo»,
   che ora vale 0 (scelta 3043): senza armatura né scudo la Difesa è solo VIT/10 e il blocco 0. Con il pacchetto B va
   deciso da dove arriva quel termine (una statistica che l'armatura dà? un'abilità passiva concessa con un
   modificatore sul parametro?): è una domanda all'autore. Ipotesi reversibile: le formule restano, il termine vale 0.
2. **Un oggetto senza categorie** è ammesso (D6: bastano id e nome). Il piano dice «una o più»: se l'autore vuole
   almeno una categoria obbligatoria, è un controllo in più nel modulo.
3. **Lo Scellino vale 1/20 di corona** (seed provvisorio, D26): è la frazione che il tiro del bottino usava (0–19
   scellini accanto alle corone). Il Master la corregge dall'editor.
4. **Una pila con durabilità diverse non si unisce** (3022): se l'autore vuole che le monete o le frecce si uniscano
   comunque, la durabilità di un impilabile andrebbe ignorata (o vietata).
5. **Il peso e il valore delle monete sono vuoti** (non definiti): prima le «Monete» pesavano 0.
6. **Il percorso mostrato di una categoria con più genitori** segue il genitore con l'id più basso (solo presentazione).

## Non fatto

- Tutto il pacchetto B: indossare e togliere (con il controllo «uno slot, un'istanza»), ciò che un oggetto concede
  (D164), requisiti calcolati e mostrati, l'uso e il consumo (D165, D166), l'arma che porta il suo attacco, una fonte che
  concede oggetti (D170, `classe.equip_iniziale`), la Fede degli oggetti (D140).
- Tutto il pacchetto C: inventario e manichino sulle istanze, la Forgia che crea una voce del catalogo, la scheda PNG,
  spostare e togliere dall'interfaccia (oggi solo «Dai a un PG» e le rotte).
- Le rotte dell'equipaggiamento della modalità dimostrativa (`mock.ts`) restano sul suo inventario interno.
- Le letture di `item_bonus` ed `equip` dentro le formule di `rules.py` (dizionari, non colonne) restano e valgono 0:
  si tolgono quando il pacchetto B dice che cosa le sostituisce.
- Nessuna verifica nel browser: compilazione e test del frontend sì.
- `DECISIONI.md`, `REGOLE/` (nascerà `REGOLE/oggetti.md`) e `OGGETTI_PREMESSE.md` non toccati, come chiesto.
