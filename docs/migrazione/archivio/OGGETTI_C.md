# Oggetti, pacchetto C — Schermate

Scelte del pacchetto C del [piano degli oggetti](../PIANO_OGGETTI.md) (D6, D159–D163, D168; D1 per il diario), numeri
**3200–3299**. Si appoggia al modello e alle rotte del [pacchetto A](OGGETTI_A.md). Chi unisce le porta in
[DECISIONI.md](../DECISIONI.md), «Scelte tecniche». Nessuna revisione nuova: lo schema non cambia.

## Che cosa c'è

- **Mondo → Catalogo → Categorie oggetti**: l'albero delle categorie (una categoria con più genitori compare sotto
  ciascuno, «anche sotto …»), ricerca piatta con il percorso, archiviate a richiesta; la scheda crea, rinomina, sposta
  sotto più genitori, dà altri nomi, archivia; «＋ Sotto categoria» apre una categoria nuova già sotto quella aperta.
- **Mondo → Catalogo → Oggetti**: elenco con ricerca e filtro per categoria (comprese le sotto categorie); la scheda ha
  nome, descrizione, altri nomi, categorie (con ricerca), alternative di slot, requisiti (livello e statistiche per id),
  valore in corone (con la scritta «non ancora usato», D161), peso, durabilità massima, si impila; «Dai a…» dà copie a un
  PG, a un PNG o a una creatura. Sotto la scheda c'è il riquadro **«Ciò che dà e l'uso»**
  (`frontend/src/components/oggetti/ComportamentoOggetto.tsx`): è vuoto, è il posto del pacchetto B.
- **Dare, spostare, togliere** (D168), in `frontend/src/components/oggetti/GestioneOggetti.tsx`:
  - `DaiOggetto` (finestra): con `a` il portatore è fisso e si sceglie l'oggetto (ricerca, filtro per categoria); con
    `oggetto` l'oggetto è fisso e si sceglie il portatore (PG, PNG, esemplari vivi, da `/api/gruppi`); quantità;
  - `SpostaIstanza` (finestra): a chi, e quante copie della pila;
  - `TogliIstanza` (finestra): quante copie; avvisa che non vanno a nessuno;
  - `AzioniIstanza`: i due pulsanti ⇄ (sposta) e ✕ (togli) di una riga, con le loro finestre;
  - `BottoneDaiOggetto`, `ComandiOggetti` («Dai oggetto» + «Sposta / togli»), `OggettiPortatore` (le copie di un
    portatore con i comandi per riga), `OggettiDiChiunque` (si sceglie prima il portatore).
  Montati: **plancia** (riquadro «Oggetti», sezione Assegna sul telefono: `OggettiDiChiunque`), **archivio dei PNG**
  (riquadro «Oggetti» di ogni PNG: `OggettiPortatore`), **scheda del PG**, tab Inventario, solo Master
  (`ComandiOggetti` nell'intestazione del riquadro «Dettagli»), **catalogo** («Dai a…» su una definizione).
- **Forgia → Oggetto** (gruppo Mondo): crea una definizione del catalogo; basta il nome. Quattro passi (Identità, Slot e
  requisiti, Valore/peso/durabilità, Assegna); alla fine, se si sceglie un PG, gli dà le copie.
- **Diario**: un oggetto si allega già per id dell'istanza (pacchetto A, 3047): il compositore manda il `ref` che il
  server dà fra i candidati. Qui solo il commento e i test.
- **Modalità dimostrativa** (`mock.ts`) e tipi: via l'inventario scritto, le monete, `item_bonus`, `equip`, le rotte
  dell'equipaggiamento, l'equipaggiamento iniziale indossato alla creazione.

### Come montare i comandi nell'inventario (per il pacchetto B)

`Inventory.tsx` non è toccato. Per avere sposta e togli su ogni riga basta, dentro la riga di una copia:

```tsx
import { AzioniIstanza } from "./oggetti/GestioneOggetti";
// …
{master && <AzioniIstanza istanza={x} da={{ tipo: "pg", id: c.id, nome: c.name }} onFatto={() => onReload()} />}
```

`onFatto` riceve le copie di adesso dei portatori toccati (`IstanzeDi[]`, quelle che il server rimanda); per la scheda
basta ricaricarla. Quando l'inventario avrà i suoi comandi per riga, i `ComandiOggetti` della scheda possono restare
solo con «Dai oggetto» (`BottoneDaiOggetto a={…}`).

## Scelte tecniche

### Le schermate del catalogo (3200–3209)

**3200 — L'albero mostra una riga per via.** Una categoria con più genitori (D160) compare sotto ciascuno, alla pari,
con «anche sotto …»: nessun genitore è il primo (3001). Le archiviate si nascondono come negli altri editor; chi stava
solo sotto un'archiviata sale fra le radici, per non sparire. Cercando, l'elenco torna piatto con il percorso.

**3201 — Il filtro per categoria comprende le sotto categorie**, per ogni via (`discendenti`). Classifica soltanto (D159):
è un filtro dell'elenco, nessun comportamento.

**3202 — La tendina delle categorie mostra ognuna una volta**, rientrata alla sua prima via (ordine alfabetico).

**3203 — Il posto del pacchetto B è un componente a sé** (`ComportamentoOggetto`), montato sotto la scheda: B lo riempie
senza toccare la scheda né l'editor. Riceve la definizione (`null` per un oggetto non ancora salvato).

**3204 — I requisiti ripetuti e gli slot ripetuti si dicono nel modulo** prima del server (che li rifiuta comunque).
Numeri con la virgola accettati; un campo vuoto resta «non definito».

### Dare, spostare, togliere (3210–3229)

**3210 — Pezzi a sé, non dentro l'inventario.** I comandi stanno in `components/oggetti/` e si montano dove il Master
lavora; l'inventario del PG resta del pacchetto B. Sulla scheda i comandi vanno nell'intestazione del riquadro della
tab Inventario, e «Sposta / togli» apre le copie del PG in una finestra con i comandi per riga.

**3211 — I portatori vengono da `/api/gruppi`** (PG, PNG, esemplari vivi), già per id: è l'elenco che il server usa per
gli stessi tre tipi. Un esemplare morto non c'è (non si dà nulla a chi non c'è).

**3212 — La quantità si controlla nel modulo con i limiti del server**: da 1, al più 100 copie per volta se l'oggetto non
si impila (3023), fino alla pila intera per spostare e togliere. Spostare o togliere tutta la pila manda la richiesta
senza quantità (l'istanza intera), una parte con la quantità.

**3213 — Togliere avvisa che le copie spariscono** e rimanda a «Sposta» per darle a qualcuno. Non chiede una seconda
conferma: la finestra è già la conferma.

**3214 — Sulla plancia** il riquadro «Oggetti» sta nella colonna laterale, nella sezione «Assegna» del telefono:
si sceglie di chi, poi le sue copie con dare, spostare e togliere. Dopo un gesto la plancia ricarica l'elenco dei PG.

**3215 — Nell'archivio dei PNG** il riquadro «Oggetti» c'è anche per le comparse: una comparsa può portare qualcosa.

### La Forgia (3230–3249)

**3230 — Il wizard Oggetto torna** (`kind: "items"`) e crea una definizione del catalogo con `app/oggetti.crea` (l'unico
che la scrive). Basta il nome (D6). Quattro passi: Identità (nome, descrizione, altri nomi, categorie), Slot e requisiti,
Valore/peso/durabilità/si impila, Assegna. Il wizard controlla la forma per dirla al passo giusto (nome già usato anche
come altro nome, categoria che non c'è o archiviata, slot sconosciuto o ripetuto, requisito senza statistica o ≤ 0,
numeri, PG e quantità); il resto lo decide `oggetti.crea`.

**3231 — La voce della libreria indica l'oggetto per id in `data.oggetto_id`, non in una colonna.** Una colonna con foreign
key chiederebbe una revisione; una definizione di oggetto non si cancella (si archivia), quindi l'id resta valido. La
voce non tiene copia dei campi (`oggetto` si toglie prima di scrivere): nome e riepilogo si leggono dal catalogo quando
la voce si mostra, come per le abilità (D1).

**3232 — L'Oggetto non è fra gli `assignable`.** Dare copie più tardi si fa dal catalogo o dalla plancia (`/api/oggetti/dai`),
con la quantità e verso PNG e creature: «Assegna dalla libreria» sa solo di PG e di una copia.

**3233 — Alla fine del wizard si dà solo a un PG** (come gli altri wizard: `meta.characters`). A PNG e creature si dà dopo.

**3234 — Le alternative di slot vuote non contano** nel wizard e nell'editor (l'editor ne aggiunge una vuota da riempire);
due alternative uguali sono una sola, come nel modulo (3010).

### Pulizie (3250–3259)

**3250 — La modalità dimostrativa perde l'inventario di prima**: tipi, equipaggiamento, anteprime, rotte
`/equipment/*`, monete e equipaggiamento iniziale indossato alla creazione. Mantiene il vocabolario degli slot e le
formule con «Difesa equip»/«Blocco scudo» a 0, come il server (3043). `inventory`, `item_bonus`, `equip`, `corone`,
`scellini` nel PATCH e `inventory`, `item_bonus`, `equip`, `classe_id` nell'anteprima delle regole → 422, come il
server (3041). Il catalogo degli oggetti del mock è vuoto e dare/spostare risponde 422.

**3251 — `ClassDef.equip`** (solo del mock) diventa la forma di `classe.equip_iniziale` (nome, tipo, peso, testo): un testo
da leggere, che il pacchetto B trasforma in concessione (D170).

**3252 — Il diario**: i test usano id di istanza per gli oggetti e un test dice che al server va il `ref` (id), non il nome.

## Test

- `backend/tests/test_oggetti_c.py`: meta del wizard; basta il nome e i campi vuoti restano non definiti; il wizard
  scrive ogni campo (due mani = un'alternativa di due slot, l'anello due alternative, righe vuote ignorate); ogni passo
  dice che cosa non va (14 casi, anche il salvataggio → 422); requisiti a 0 o ripetuti; categoria archiviata; dare alla
  fine (pila impilabile, copie separate con la durabilità, nessuna copia senza PG); la voce per id che segue il nome del
  catalogo e che, tolta, non tocca il catalogo; il giocatore non usa il wizard.
- `backend/tests/test_forge.py::test_item_wizard_creates_a_catalog_definition` (era
  `test_item_wizard_is_gone_items_live_in_the_catalog`: il wizard torna). `test_empty_drafts_never_crash` ora prova anche
  `items`.
- `frontend/tests/oggetti.test.ts`: albero con più genitori e archiviate, ciclo, tendina, filtro per categoria, quantità,
  portatori e chiavi, dettaglio di una copia. `frontend/tests/diario.test.ts`: allegato per id dell'istanza.
- Verifica nel browser su un DB di prova nuovo (seed di sviluppo, porta 8093, mai il DB vero): plancia (dare 25 Corone a
  Kelvin, spostarne 5 a Marta la Locandiera: la pila resta 20), albero delle categorie e scheda, wizard Oggetto (nome,
  alternativa con le due mani, anteprima), tab Inventario della scheda con «Dai oggetto» e «Sposta / togli».

## Da rivedere

1. **Togliere non chiede una seconda conferma** (3213): la finestra mostra l'avviso e il pulsante rosso. Se al tavolo
   succede di togliere per errore, si aggiunge una conferma.
2. **Il wizard dà solo a un PG** (3233). Se il Master vuole dare subito a un PNG o a una creatura, il passo Assegna può
   usare gli stessi portatori della plancia.
3. **`data.oggetto_id` senza foreign key** (3231). Se un giorno una definizione si potrà cancellare, serve una colonna
   (`forge_entries.oggetto_id`, revisione) o la pulizia della voce.
4. **Nella scheda del PG i comandi stanno nell'intestazione** e «Sposta / togli» apre una finestra a parte: quando il
   pacchetto B mette `AzioniIstanza` sulle righe dell'inventario, la finestra diventa superflua.
5. **I portatori di `/api/gruppi`**: se un giorno il gruppo nasconde qualcuno (per esempio i PNG morti), anche il dare lo
   perde. Oggi l'elenco è completo.

## Non fatto

- Tutto il pacchetto B (indossare e togliere, ciò che un oggetto concede, «Statistiche che dà», l'uso e il consumo, i
  requisiti calcolati sulla scheda, la concessione di oggetti): il posto è `ComportamentoOggetto`.
- Manichino e inventario sulle istanze con indossare: `Inventory.tsx` non è toccato (è del pacchetto B), quindi la tab
  Inventario resta in sola lettura e i comandi per riga vanno montati da B.
- La scheda PNG «completa» con l'inventario dentro la scheda semplificata: i PNG hanno il riquadro «Oggetti» accanto.
- Il bottino tirato che produce oggetti veri e i negozi (D168, contratto).
- La modalità dimostrativa non ha il catalogo degli oggetti: le schermate si vedono vuote.
- `DECISIONI.md`, `REGOLE/`, `OGGETTI_PREMESSE.md` non toccati, come chiesto.
