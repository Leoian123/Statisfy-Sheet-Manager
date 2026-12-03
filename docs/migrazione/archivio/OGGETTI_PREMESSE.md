# Oggetti: premesse e inventario del codice

Da leggere solo quando si lavora sugli oggetti. Quando il passo degli oggetti è chiuso va spostato in [archivio/](../archivio/), non cancellato.
Scritto il 27/11/2026 leggendo il codice del ramo `migrazione/entita` (commit `4ca32fa`) e una copia di `backend/statisfy.db`.

Regola di questo documento: su cosa fa il programma oggi ha ragione il codice; su cosa è stato deciso ha ragione
[DECISIONI.md](../DECISIONI.md). «Deciso» contiene ciò che una decisione o SCHEMA dice **nominando gli oggetti**, più
i principi della §3 della [guida](../GUIDA_PER_LE_CONVERSAZIONI.md), che valgono per ogni contenuto (indicazione dell'autore del
27/11/2026, data in conversazione; non è ancora una decisione in DECISIONI.md). Una decisione puntuale che non nomina gli oggetti non vale per analogia: il punto sta in «Aperto».

I numeri di riga di DECISIONI.md si riferiscono al file al commit `4ca32fa`. Le righe oltre la 1864 stanno in «Scelte tecniche»: sono scelte di costruzione, non decisioni dell'autore, e si citano con il loro numero.

---

## 1. Deciso

### Dalle decisioni

| Cosa | Dove |
|---|---|
| Requisiti e bonus degli oggetti puntano alla statistica **per id**. | D6, riga 256 |
| L'equipaggiamento iniziale si riceve una volta all'acquisizione e non si riassegna in automatico. Il termine di D6 («dotazione») non si usa più: una fonte dà solo ciò che concede, e ogni concessione è vincolata o no. | D6, riga 232; D80 |
| Gli **slot** sono un vocabolario chiuso del motore, insieme alle quattro statistiche di sistema e alle tre risorse di sistema. | D6, riga 242; corretto da D9, riga 281 |
| Un'applicazione di status ha la stessa forma `{status_id, durata?, stack?, probabilita?}` anche in **armi e rivestimenti**. | D4, riga 127 |
| L'editor degli oggetti può solo scegliere uno status esistente: niente testo libero, niente creazione al volo. | D4, riga 135 |
| `somma` è un solo meccanismo per titoli, **oggetti**, passive e status. | D25, riga 513 |
| Il tetto del 75% su critico e blocco si applica dopo gli oggetti; ciò che eccede si perde. | D69, riga 808 |
| Il tetto non guarda la fonte: un'abilità che modifica il tetto funziona allo stesso modo chiunque la conceda, **oggetto compreso**; l'editor avvisa senza bloccare. | D116, che corregge D69 riga 813 |
| Un massimo che scende porta giù il valore, per ogni causa, **oggetti** compresi. | D70, riga 827 |
| I **libri abilità** sono oggetti che danno un punto talento; sono ricompense più rare della loro rarità nominale. | D18, riga 485 |
| …ma i libri abilità sono fra le cose «da non fare adesso». | D18, riga 441 |
| L'**inventario** resta fuori dalla contrazione dei dati scritti prima del catalogo. | D107, riga 1415 |
| Il gruppo non ha un inventario comune. | D125, riga 1771 |
| Le categorie degli oggetti sono un albero di voci del catalogo e **classificano soltanto**: nessun comportamento dipende dalla categoria. Tassonomia di partenza in D159. | D159 |
| Una categoria o un oggetto può stare sotto più categorie (più genitori): «spada magica a una mano». | D160 |
| Il **denaro** è un oggetto del catalogo con una quantità (Valori → Monete). Le colonne `corone` e `scellini` spariscono. | D161 |
| Il **valore** di un oggetto è una proprietà della definizione, in un'unità di conto (la corona); è un contratto: si scrive ma il programma non lo legge. | D161 |
| Gli inventari di oggi si azzerano con il resto dei dati dei personaggi; non si convertono. | D161, D59 |
| Tutte le macro categorie entrano nel catalogo; l'uso di Materiali, Reagenti, Strumenti, Arredi e Pet Items arriva con crafting, luoghi e famigli. | D162 |
| **Definizione**: nome, descrizione, categorie, slot, ciò che concede, requisiti, valore, peso, durabilità massima, se si impila. **Istanza**: portatore, quantità, durabilità attuale, slot in cui è indossata. Nome personale, rarità propria e potenziamenti dell'istanza: contratto, con l'incantamento. | D163 |
| Ogni concessione di un oggetto dichiara se vale **mentre è indossato** o **mentre è posseduto**; l'editor propone «indossato». La stessa abilità da più oggetti è una sola istanza. | D164 |
| L'attacco con un'arma è l'**uso** dell'arma, scritto sulla definizione: formula e tipo di danno. Due armi, due attacchi; la seconda mano la regola un'abilità. Senza armi, l'attacco base. | D165 |
| L'**uso** di un oggetto è una meccanica sulla definizione, con le regole di ogni azione; dichiara se consuma («consuma 1»). A quantità zero l'istanza sparisce. Cariche come quantità o come ricarica dell'istanza. | D166 |
| Durabilità e peso: dati mostrati, regole in seguito (contratto). | D167 |
| Il Master dà oggetti del catalogo; un'istanza passa da un portatore all'altro. Bottino che crea oggetti e negozi: contratto. | D168 |
| Munizioni sotto Equipaggiamento; macro categoria Libri. | D169 |
| Una fonte può concedere oggetti (non vincolati, una volta, con la quantità); l'equipaggiamento iniziale è una concessione di oggetti. | D170 |
| I dati dei personaggi verranno azzerati quando il programma sarà ospitato su un server. Non nomina gli oggetti: le conseguenze elencate riguardano abilità, titoli, talenti, classi, razze. | D59, righe 707–711 |

### Dai principi della guida (§3), che valgono anche per gli oggetti

| Principio | Cosa vuol dire per gli oggetti |
|---|---|
| 2. Niente regole per eccezione (D112) | Nessun comportamento dipende dal nome o dal tipo di un oggetto. |
| 3. Chi agisce e chi concede (D113) | Agiscono solo abilità e status. Un oggetto non agisce: se dà qualcosa, lo concede. |
| 5. Anatomia di una fonte (D113 §3, righe 1535–1537) | Ciò che un oggetto dà sta in una lista di statistiche (per id, solo bonus fissi) e in abilità concesse. Ciò che modifica qualcosa che non è una statistica è un'abilità. |
| 6. Definizione e istanza, riferimenti per id (D1) | Un oggetto ha una definizione nel catalogo e un'istanza sul portatore. Ci si riferisce per id; il nome serve solo a mostrare. |
| 7. Catalogo aperto (D6) | Un oggetto nasce quando il Master lo nomina. Restano chiusi solo gli slot, le quattro statistiche di sistema e le tre risorse di sistema (D6 riga 242, corretto da D9 riga 281). |
| 9. Nessun danno senza tipo, un tipo solo (D121, D127) | Il danno di un'arma ha un tipo, per id. |
| 11. Nessuna soglia concede o vieta da sola (D10, D30) | I requisiti si calcolano e si mostrano; giudica il Master. |
| 13. Modificatori `imposta`, `somma`, `aumenta` (D17, D25) | I bonus degli oggetti seguono lo stesso ordine. |
| 14. Status (D4) | Un oggetto veicolo di uno status sceglie uno status del catalogo. |

### Dalle scelte tecniche (in DECISIONI.md)

| Cosa | Dove |
|---|---|
| I numeri delle armi legati alla rarità restano regole a parte. | scelta 9, riga 1878 |
| L'origine di uno status può puntare alla voce che l'ha causato, un oggetto compreso. | scelta 11, riga 1880 |
| Gli id dell'inventario sono già stati dati dalla migrazione dei dati all'avvio. | scelta 19, riga 1888 |
| Il codice di una statistica non cambia più, perché requisiti e bonus degli oggetti lo scrivono ancora: gli oggetti non sono entità. | scelta 505, riga 2202 |
| I bonus degli oggetti, sulle statistiche e su derivate e massimi, sono `somma`. | scelta 608, riga 2223 |
| Danno base delle armi: dato di regole indicizzato per chiave di rarità (`RARITA_REGOLE`), fuori dal vocabolario. | scelta 700, riga 2245 |
| Gli oggetti non sono ancora entità e **tengono il nome della rarità** («Non Comune»); `rarita_chiave` lo riconosce. | scelta 701, riga 2246 |
| `classe.equip_iniziale` è JSON «come ogni oggetto finché gli oggetti non sono entità»; per ora si legge e basta. | scelta 907, riga 2293 |
| `sheet_errors` tiene i controlli sugli oggetti. | scelta 2212, riga 2836 |

### Da SCHEMA.md

| Cosa | Dove |
|---|---|
| Gli oggetti **sono entità**, da fare dopo con uno schema proprio. Fino ad allora restano JSON e nessuna funzione nuova si appoggia ai loro nomi. | §5, riga 722 |
| I bonus fissi degli oggetti non si convertono, come quelli dei titoli, quando gli oggetti diventeranno entità. | riga 424 |
| `origine_voce_id` di uno status: punterà agli oggetti «quando diventeranno voci». | riga 578 |
| Inventario: nessuna modifica in questa migrazione, resta JSON. | riga 810 |
| Il PATCH del Master conserva gli id degli oggetti; un test lo verifica. | righe 784–787 |

---

## 2. Fatti dal codice

### 2.1 Dati: i campi di un oggetto

Un oggetto è un dizionario JSON, normalizzato da `normalize_item` ([rules.py:1056](../../../backend/app/rules.py)). Non esiste una tabella né un catalogo degli oggetti.

| Campo | Significato nel codice | Dove |
|---|---|---|
| `id` | `it-` + 10 caratteri esadecimali; dato se manca o è doppio | `rules.py:1088`, `1111` |
| `name` | testo libero; predefinito «Oggetto» | `rules.py:1065` |
| `rarity` | **nome** della rarità («Comune», «Non Comune»); predefinito «Comune» | `rules.py:1066` |
| `type` | testo libero («Arma», «Pozione», «Monete»…) | `rules.py:1067` |
| `category` | `equipaggiamento`, `consumabili`, `materiali`, `altro`; dedotta da `equip_type` o `type` se manca | `rules.py:1008`, `1036` |
| `equip_type` | chiave di `EQUIP_TYPES` (17 tipi) o null; decide gli slot ammessi | `rules.py:984` |
| `slot` | chiave di `SLOTS` (16 slot) se indossato, null se nella borsa | `rules.py:961`, `1068` |
| `stats` | `{codice statistica: n}` → colonna «Oggetti» delle statistiche | `rules.py:1069` |
| `bonus` | `{chiave derivata: n}`: `difesa`, `difesaMagica`, `blocco` entrano nella formula; gli altri si sommano dopo | `rules.py:1006`, `1070` |
| `req` | `{level?: n, codice statistica?: n}` | `rules.py:1071` |
| `durability` | `{cur, max}` o null | `rules.py:1072` |
| `weapon_base` | numero o null: danno base dell'arma | `rules.py:1074` |
| `weight` | kg | `rules.py:1075` |
| `qty` | intero, predefinito 1 | `rules.py:1076` |
| `desc`, `stats_text` | testo | `rules.py:1077–1078` |
| `unmet` | calcolato in uscita, mai salvato | `rules.py:1016`; `serialize.py:57` |

Dove vivono gli oggetti:

| Luogo | Forma | Dove |
|---|---|---|
| Inventario del personaggio | `Character.inventory`, JSON | `models.py:116` |
| Equipaggiamento | non è un campo a sé: è `slot` sull'oggetto; `equipped_map` lo ricava | `rules.py:1123` |
| Equipaggiamento iniziale della classe | `Classe.equip_iniziale`, JSON | `models.py:1536` |
| Dati iniziali delle quattro classi | `rules.CLASSES[*].equip` | `rules.py:116–150` |
| Libreria della Forgia | `forge_entries`, kind `items`, con il dizionario dell'oggetto in `data.item` | `forge.py:1122` |
| Seed | oggetti di Kelvin e degli altri personaggi di prova | `seed.py:113–114` e dintorni |
| Bottino | **nessun oggetto**: il profilo di drop e il tiro producono solo testo | `rules.py:1651`, `1676` |
| Negozi | **non esistono** | — |
| Valuta | colonne `corone` e `scellini` (`models.py:98–99`) **e** oggetti di tipo «Monete» | `seed.py:113–114` |

### 2.2 Dati veri (copia di `statisfy.db` del 27/11/2026)

- **73 oggetti** su 8 personaggi: Kelvin 32, Corax 33, Kyle 4, Lock 4; Eric, Deniel, Connor e Dante nessuno.
- Tutti i 73 hanno tutte le chiavi (normalizzati). Campi valorizzati: `equip_type` 24, `slot` 7, `stats` 13, `bonus` 18, `req` 10, `durability` 13, `weapon_base` 6, `weight` 37, `desc` 10, `stats_text` 50.
- `type`: 21 valori diversi, scritti a mano. Armatura 12, Materiale 12, Arma 9, Accessorio 7, Libro 6, Pozione 4, Monete 4, Strumento 3; Cibo, Consumabile e Kit 2 ciascuno; un solo caso per Scudo, Pergamena, Oggetto quest, Bracciali, Mantello, Stivali, Veste, Amuleto, Munizioni e Casa.
- `rarity`: Comune 41, Raro 14, **Non Comune 10**, Epico 6, Unico 2.
- `category`: equipaggiamento 31, altro 21, materiali 12, consumabili 9.
- `equip_type`: 16 tipi usati su 17; `slot` occupati: manoPrincipale 3, torso 2, spalle 1, manoSecondaria 1.
- `stats`: AUT 4, VIT 3, DEX 3, FIN 2, INT 1, STR 1. Quattro righe su sei codici usano statistiche emergenti (AUT, FIN).
- `bonus`: difesa 9, difesaMagica 5, critico 4, resElementi 2, evasione 1, velocita 1, blocco 1.
- `req`: level 7, STR 3, DEX 1, INT 1.
- `qty`: 56 oggetti a 1; gli altri da 2 a 46.
- `weapon_base`: 6 armi. «Pugnale da scuoiatore», Non Comune, ha 24: fuori dalla fascia 30–60 della sua rarità.
- Valuta: Kelvin ha colonne 25 Corone e 30 Scellini **e** due oggetti «Monete»; Corax ha 80 Corone nelle colonne e nessun oggetto «Monete»; Kyle e Lock hanno 20 Corone nelle colonne e un oggetto «Monete».
- `classe.equip_iniziale`: le quattro classi hanno 3 oggetti ciascuna; tre armi con `req` su STR, INT o DEX.
- `forge_entries`: **nessuna voce** di tipo `items` (solo una di tipo `titles`).
- Diario: nessun allegato salvato.

### 2.3 Comportamenti

| Comportamento | Cosa fa | Dove |
|---|---|---|
| Equipaggiare | Controlla tipo, slot, quantità 1 e requisiti; un'arma a due mani libera entrambe le mani | `rules.py:1215–1250` |
| Requisiti | Se mancano, `equip_item` **rifiuta** («requisiti non soddisfatti») | `rules.py:1233–1235` |
| …ma il Master li scavalca | Il PATCH del Master sull'inventario controlla solo la coerenza degli slot, non i requisiti | `routers/characters.py:237–244`; `rules.py:1292` |
| Requisiti mostrati | `unmet` su ogni oggetto della scheda e nell'anteprima | `serialize.py:57–59`; `rules.py:1327` |
| Togliere, spostare | `unequip_slot`, `move_item` | `rules.py:1253`, `1264` |
| Bonus | Solo gli oggetti **indossati** contano | `rules.py:1134`, `1137–1151` |
| Bonus alle statistiche | Colonna «Oggetti», che entra nel totale come `somma` implicita | `rules.py:1161`, `183`, `216` |
| Bonus alle derivate | `difesa`, `difesaMagica`, `blocco` in formula; gli altri sommati dopo | `rules.py:1006`, `1162–1166` |
| Tetto 75% | Applicato come ultimo passo, dopo i bonus degli oggetti | `rules.py:428–434`, `468–476` |
| Massimi che scendono | Togliendo un oggetto le risorse scendono entro i nuovi massimi | `routers/equipment.py:24–29`; `routers/characters.py:276–278` |
| Fede | Gli oggetti che danno Fede **non** entrano nella potenza dei miracoli: `fede_di` legge le statistiche senza la colonna «Oggetti» | `pg_abilita.py:750–755`; `statistiche.py:95–100` |
| Danno in scontro | Il primo oggetto indossato con `weapon_base` dà il danno, **fissato all'ingresso**; senza arma, la media della rarità del livello | `routers/scontri.py:194–196` |
| Danno dei PNG «personaggio» | Media della fascia della rarità scelta | `png/genera.py:361–363` |
| Fascia di rarità | Solo suggerimento nel wizard e valore di riserva; nessun vincolo | `rules.py:1588–1597`; `forge.py:1118` |
| Creazione del personaggio | Equipaggiamento della classe (rarità Comune) + oggetto «Corone d'Oro» ×20, **e** colonna `corone=20` | `routers/characters.py:49–57`, `118`, `122` |
| Equipaggiamento iniziale | Indossa ciò che ha i requisiti, il resto in borsa | `rules.py:1350` |
| Forgia: wizard Oggetto | Quattro passi; requisiti per codice statistica (regex `[A-Z]{2,5}`); crea una voce di libreria | `forge.py:1025–1135`, `1203` |
| Forgia: assegnare | Una voce di libreria si assegna a un PG: copia l'oggetto con un id nuovo, nella borsa | `forge.py:1130–1133`, `1139`, `1172` |
| Bottino | Tabella d100 di rarità, monete e materiali: **solo testo**, niente oggetti creati | `rules.py:1651–1690` |
| Controlli sulla scheda | Rarità valida e bonus solo a statistiche esistenti | `rules.py:2041–2047` |
| Diario | Allega un oggetto **per nome**, non per id | `routers/journal.py:213–218`, `344` |
| Valuta nella schermata | Gli oggetti «Monete» sono **nascosti** dalla borsa; il pannello mostra le colonne `corone` e `scellini` | `frontend/src/components/Inventory.tsx:69`, `465`, `526–527` |
| Peso | Somma `qty × weight` e avviso «Sovraccarico!» contro la derivata `carico`: **solo nel frontend**, il backend non somma né vieta | `Inventory.tsx:406–414`, `473–474`; `rules.py:384` |
| Durabilità | Salvata e mostrata (barra, tooltip); nulla la fa scendere | `rules.py:1061–1072`; `Inventory.tsx:86`, `335` |
| Consumo (`qty` che scende, usare una pozione) | **Non esiste**: `qty` cambia solo alla creazione o con il PATCH del Master | — |
| Scambio fra personaggi, negozi, compravendita | **Non esistono** (`scambia` in `engine.py:1909` è uno scambio di posizione) | — |
| Bottino nella borsa | **Non esiste**: chiudere un incontro dà solo EXP | `routers/forge.py:609` |
| Conversione fra colonne e oggetti «Monete» | **Non esiste** | — |
| `equip_iniziale` dall'API | `ClasseIn` non ha il campo (e vieta i campi in più): lo scrivono solo il seed e `crea()`; la classe nata dalla Forgia lo ignora | `routers/classi.py:35–40`; `classi.py:207–214`, `311`, `508`, `518` |

### 2.4 Rotte

| Rotta | Cosa fa con gli oggetti | Dove (`backend/app/routers/`) |
|---|---|---|
| `GET /api/characters/{id}` | Inventario con `unmet`, `equipped`, `item_previews` | `characters.py:76`; `serialize.py:57`, `134–136` |
| `POST /api/characters` | Borsa iniziale: `equip_iniziale` + «Corone d'Oro» ×20, indossa ciò che può | `characters.py:81`, `49–57`, `122` |
| `PATCH /api/characters/{id}` | Solo Master: unisce la lista per id con `rimossi`, normalizza, controlla gli slot (non i requisiti), riporta le risorse sotto i massimi | `characters.py:199`, `171–196`, `237–244`, `276` |
| `POST …/equipment/equip`, `/unequip`, `/move` | `equip_item`, `unequip_slot`, `move_item`; poi risorse sotto i massimi | `equipment.py:33`, `39`, `45`, `18` |
| `POST /api/rules/preview` | Calcola le derivate con l'inventario inviato (e la borsa iniziale di una classe) | `rules.py:19`, `31` |
| `GET /api/forge/meta` | Fasce `weapon_base`, opzioni di bonus, tipi di equipaggiamento | `forge.py:149`, `169`, `180–181` |
| `POST /api/forge/preview`, `/entries` | Wizard Oggetto; con `charId` mette l'oggetto nella borsa | `forge.py:195`, `201`, `350–360` |
| `GET …/entries/{id}/assign-preview`, `POST …/assign` | Requisiti mancanti; copia l'oggetto della libreria nella borsa | `forge.py:377`, `402`, `431–432` |
| `POST /api/forge/drop-profile`, `/drop-roll` | Tabella d100 e tiro: solo testo e numeri | `forge.py:296`, `307` |
| `POST /api/scontri`, `…/aggiungi` | Legge `weapon_base` dell'arma indossata all'ingresso | `scontri.py:585`, `794`, `190–196` |
| `POST /api/journal`, `GET /api/journal/attachables` | Allega un oggetto per nome (istantanea); elenca gli oggetti | `journal.py:213`, `328`, `343–344` |
| `GET /api/classi/creazione` | Restituisce l'`equip` di ogni classe | `classi.py:106`; `app/classi.py:286` |

### 2.5 Schermate (`frontend/src/`)

| Schermata | Dove |
|---|---|
| Tipi | `api/types.ts:72–102` (`SlotKey`, `ItemCategory`, `InventoryItem`, `ItemPreview`), `215`, `223`, `195–196`; `api/classi.ts:14`, `21` |
| Chiamate | `api/client.ts:107`, `112`, `116–120`; `api/forge.ts:139–148`; `api/journal.ts:5`, `59` |
| Inventario e manichino | `components/Inventory.tsx:103`, `109` (equipaggia `175`, togli `179`, sposta `182`); montato in `pages/Scheda.tsx:220`, `247` |
| Modifica del Master | `components/edit/sections.tsx:209–227`, `266`, `272`; Corone e Scellini `65–66`; in `Scheda.tsx:234` |
| Wizard Oggetto della Forgia | `forge/wizardsItem.tsx:10`; registrato in `pages/Forgia.tsx:14`, `19` |
| Assegnare dalla libreria | `pages/Plancia.tsx:315`, `334`, `342` |
| Bottino | `forge/wizardsWorld.tsx:133–156`, `238`; `pages/Plancia.tsx:443–448`, `478–481` |
| Equipaggiamento della classe | sola lettura in `pages/catalogo/Classi.tsx:133–135`, `lib/classi.ts:34`; creazione `pages/Crea.tsx:100`, `200`, `275`. Il wizard classe ha una lista testuale (`forge/wizardsPg.tsx:170–184`) che non diventa `equip_iniziale` |
| Diario | `pages/Diario.tsx:552`; `lib/diario.ts:7`, `10` |
| Level up | invia l'inventario all'anteprima: `pages/LevelUp.tsx:57` |
| Mock | `api/mock.ts:118–237`, `755–763`; `mockup/screens/inventario.js` |

### 2.6 Test (`backend/tests/`)

| File | Test sugli oggetti |
|---|---|
| `test_equipment.py` | 20, tutti: slot e tipi, colonna «Oggetti», difesa in formula, scudo e due mani, doppia impugnatura, anelli, **requisiti che bloccano** (`127`, `226`), slot non validi nel PATCH, risorse dopo «togli» (`255`), anteprima, migrazione degli oggetti vecchi, rarità vuota → Comune (`290`) |
| `test_master_edit.py` | 6: liste del Master, id conservati (`153`, `217`) |
| `test_journal.py` | 4: allegati e oggetti allegabili |
| `test_forge.py` | 4: profilo di drop (`76`, `234`), wizard Oggetto nella borsa (`324`), bozze vuote (`312`) |
| `test_security.py` | 3: rotte di equipaggiamento di altri (`206`), drop solo Master (`268`), inventario vietato al giocatore (`286`) |
| `test_passo11.py` | 3: `equip_iniziale` del seed (`72`), borsa alla creazione (`286`), revisioni (`475`) |
| `test_api.py`, `test_corner_cases.py`, `test_d68.py`, `test_d107.py`, `test_migrazioni.py` | 1 ciascuno: creazione con monete (`test_api.py:60`), casi limite di equipaggiamento (`test_corner_cases.py:232`), rarità nel drop, inventario dopo la revisione 0031, colonna in un INSERT |
| Frontend | nessun test sugli oggetti |

---

## 3. Divergenze

Dove una decisione, SCHEMA o un principio della guida dice una cosa e il codice ne fa un'altra. Non risolte.

| Il codice fa | La regola dice | Dove |
|---|---|---|
| Requisiti e bonus puntano al **codice** della statistica (`STR`, `AUT`) o a `level` | Puntano alla statistica **per id** | D6 riga 256 ↔ `rules.py:957`, `1071`, `1178`; `forge.py:1098` (la scelta 505, riga 2202, ne prende atto finché gli oggetti non sono entità) |
| Un oggetto non ha alcun campo per applicare uno status | Armi e rivestimenti portano un'applicazione `{status_id, durata?, stack?, probabilita?}` | D4 riga 127 ↔ `rules.py:1063–1080` |
| Nessuna definizione: ogni oggetto è un dizionario a sé; la libreria della Forgia **copia** l'oggetto nella borsa | Definizione nel catalogo e istanza che la punta per id | principio 6 (D1) ↔ `rules.py:1054`; `forge.py:1130–1133` |
| Il diario allega un oggetto **per nome** | Riferimenti per id; il nome serve solo a mostrare | principio 6 (D1) ↔ `routers/journal.py:213–218`, `344` |
| `equip_item` **rifiuta** l'oggetto se mancano i requisiti | Nessuna soglia vieta da sola; giudica il Master | principio 11 (D10, D30) ↔ `rules.py:1233–1235` |
| Gli oggetti danno bonus a **derivate** (difesa, critico, evasione, resistenze, velocità) direttamente | Ciò che modifica qualcosa che non è una statistica è un'abilità concessa | principi 3 e 5 (D113 §3, riga 1536) ↔ `rules.py:1070`, `1137–1151`; `forge.py:1027` |
| Il danno dell'arma (`weapon_base`) è un numero **senza tipo** | Nessun danno senza tipo | principio 9 (D127) ↔ `rules.py:1074`; `routers/scontri.py:194–196` |
| Il comportamento dipende dal **tipo scritto**: «Monete» nascoste dalla borsa; categoria dedotta da «Pozione», «Materiale»… | Nessun comportamento dipende dal nome o dal tipo di un contenuto | principio 2 (D112) ↔ `frontend/src/components/Inventory.tsx:69`, `465`; `rules.py:1015`, `1036–1046` |
| Elenchi chiusi nel codice: 17 tipi di equipaggiamento, 4 categorie, 5 tipi di consumabile | Restano chiusi solo slot, risorse e le quattro statistiche | principio 7 (D6 riga 242, D9 riga 281) ↔ `rules.py:984`, `1008`, `1015` |

Non sono divergenze, anche se lo sembrano:
- la rarità salvata come nome: la scelta 701 (riga 2246) lo prevede finché gli oggetti non sono entità;
- il diario che allega per nome **rispetto a SCHEMA §5**: esiste dal 21/11, prima della regola del 24/11 («nessuna funzione nuova»). Resta la divergenza con il principio 6.

---

## 4. Aperto e contratti

Tutti i punti aperti di prima hanno risposta in D159–D170. Restano solo contratti, da costruire quando servono:

1. **Incantamento dell'istanza** (D163): nome personale, rarità propria, potenziamenti.
2. **Durabilità e peso** (D167): quando scende la durabilità e che cosa succede a zero; la regola del carico.
3. **Bottino che crea oggetti veri e negozi** (D168).
4. **Libri abilità** (D18, D169): danno un punto talento.
5. **Il valore** (D161): unità di conto fissa o voce del catalogo; un'istanza che vale diversamente dalla definizione; totali, resto, pagamenti.
6. **L'uso di Materiali, Reagenti, Strumenti, Arredi e Pet Items** (D162): con crafting e professioni, luoghi come portatori, famigli e cavalcature come entità.
